"""Quote arithmetic with decimal.Decimal: line amounts, discount, tax, total, payment split.

Nothing here invents a price. Every figure is either read from the brief or computed from
figures in the brief, and every stated figure is compared with the computed one.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
import re

from .i18n import CURRENCIES, lab, money, plain_number
from .messages import error, warning

_NUMBER = re.compile(r"^\d{1,12}(\.\d{1,4})?$")
MAX_ITEMS = 24
HUNDRED = Decimal(100)


def to_decimal(raw):
    """Plain non-negative number -> Decimal, else None. Strings keep every digit as written."""
    if type(raw) is bool or raw is None:
        return None
    if type(raw) is int:
        return Decimal(raw) if 0 <= raw < 10 ** 12 else None
    if type(raw) is float:
        raw = repr(raw)
    if isinstance(raw, str):
        text = raw.strip().replace(",", "")
        if _NUMBER.match(text):
            try:
                return Decimal(text)
            except InvalidOperation:
                return None
    return None


def _q(value: Decimal, places: int) -> Decimal:
    return value.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def _fits(value: Decimal, places: int) -> bool:
    return value == _q(value, places)


def _text(value: Decimal, places: int) -> str:
    return format(_q(value, places), "f")


def _money_in(raw, field, places, lang, errors, required=True):
    if raw is None or raw == "":
        if required:
            errors.append(error("FIELD_REQUIRED", field, lang))
        return None
    value = to_decimal(raw)
    if value is None:
        errors.append(error("NUMBER_INVALID", field, lang, why="digits only"))
        return None
    if not _fits(value, places):
        errors.append(error("NUMBER_INVALID", field, lang, why="at most %d decimal places for this currency" % places))
        return None
    return value


def compute_quote(pricing, lang: str, errors: list, warnings: list, clean) -> dict:
    """Returns the quote model, or None when it cannot be computed. `clean(text, field, limit)`
    is the shared text check of the guards module."""
    if not isinstance(pricing, dict):
        errors.append(error("FIELD_REQUIRED", "pricing", lang))
        return None
    currency = str(pricing.get("currency") or "").strip().upper()
    if currency not in CURRENCIES:
        errors.append(error("CURRENCY_INVALID", "pricing.currency", lang, allowed=", ".join(sorted(CURRENCIES))))
        return None
    places = CURRENCIES[currency][1]
    raw_items = pricing.get("items")
    if not isinstance(raw_items, list) or not 1 <= len(raw_items) <= MAX_ITEMS:
        have = len(raw_items) if isinstance(raw_items, list) else 0
        code = "JOB_TOO_LARGE" if have > MAX_ITEMS else "LIST_SIZE"
        if code == "JOB_TOO_LARGE":
            errors.append(error(code, "pricing.items", lang, have="%d quote rows" % have, limit="%d rows" % MAX_ITEMS))
        else:
            errors.append(error(code, "pricing.items", lang, min=1, max=MAX_ITEMS, have=have))
        return None
    before = len(errors)
    items = []
    subtotal = Decimal(0)
    for i, raw in enumerate(raw_items):
        base = "pricing.items[%d]" % i
        if not isinstance(raw, dict):
            errors.append(error("FIELD_TYPE", base, lang, want="object"))
            continue
        name = clean(raw.get("name"), base + ".name", 64, True)
        detail = clean(raw.get("detail"), base + ".detail", 90, False)
        unit = clean(raw.get("unit"), base + ".unit", 16, False)
        qty = to_decimal(raw.get("qty"))
        if qty is None or qty <= 0:
            errors.append(error("NUMBER_INVALID", base + ".qty", lang, why="a quantity above 0"))
        price = _money_in(raw.get("unitPrice"), base + ".unitPrice", places, lang, errors)
        if qty is None or qty <= 0 or price is None:
            continue
        amount = _q(qty * price, places)
        if raw.get("amount") not in (None, ""):
            stated = _money_in(raw.get("amount"), base + ".amount", places, lang, errors)
            if stated is not None and stated != amount:
                errors.append(error("PRICE_MISMATCH", base + ".amount", lang, stated=_text(stated, places),
                                    computed=_text(amount, places)))
        subtotal += amount
        items.append({"no": i + 1, "name": name, "detail": detail, "unit": unit, "qty": plain_number(qty),
                      "unitPrice": _text(price, places), "amount": _text(amount, places)})

    discount = None
    disc_amount = Decimal(0)
    raw_disc = pricing.get("discount")
    if isinstance(raw_disc, dict) and (raw_disc.get("percent") not in (None, "") or raw_disc.get("amount") not in (None, "")):
        label = clean(raw_disc.get("label"), "pricing.discount.label", 40, False) or lab("discount", lang)
        if raw_disc.get("percent") not in (None, ""):
            pct = to_decimal(raw_disc.get("percent"))
            if pct is None or pct > HUNDRED:
                errors.append(error("DISCOUNT_INVALID", "pricing.discount.percent", lang))
            else:
                disc_amount = _q(subtotal * pct / HUNDRED, places)
                discount = {"label": label, "percent": plain_number(pct)}
        else:
            amt = _money_in(raw_disc.get("amount"), "pricing.discount.amount", places, lang, errors)
            if amt is not None and amt > subtotal:
                errors.append(error("DISCOUNT_INVALID", "pricing.discount.amount", lang))
            elif amt is not None:
                disc_amount = amt
                discount = {"label": label, "percent": ""}
        if discount is not None:
            discount["amount"] = _text(disc_amount, places)
    net = subtotal - disc_amount

    tax = None
    tax_amount = Decimal(0)
    raw_tax = pricing.get("tax")
    if isinstance(raw_tax, dict) and raw_tax.get("ratePercent") not in (None, ""):
        rate = to_decimal(raw_tax.get("ratePercent"))
        if rate is None or rate > HUNDRED:
            errors.append(error("TAX_INVALID", "pricing.tax.ratePercent", lang))
        else:
            tax_amount = _q(net * rate / HUNDRED, places)
            tax = {"label": clean(raw_tax.get("label"), "pricing.tax.label", 30, False) or lab("tax", lang),
                   "rate": plain_number(rate), "amount": _text(tax_amount, places)}
    else:
        warnings.append(warning("TAX_NOT_STATED", lang))
    total = net + tax_amount

    stated = pricing.get("stated") if isinstance(pricing.get("stated"), dict) else {}
    checks = []
    for key, computed, required in (("subtotal", subtotal, False), ("discount", disc_amount, False),
                                    ("tax", tax_amount, False), ("total", total, True)):
        value = _money_in(stated.get(key), "pricing.stated." + key, places, lang, errors, required)
        if value is None:
            continue
        match = value == computed
        checks.append({"what": key, "stated": _text(value, places), "computed": _text(computed, places), "match": match})
        if not match:
            errors.append(error("TOTAL_MISMATCH", "pricing.stated." + key, lang, what=lab(key, lang),
                                stated=_text(value, places), computed=_text(computed, places)))

    payment = []
    raw_pay = pricing.get("payment")
    if isinstance(raw_pay, list) and raw_pay:
        if len(raw_pay) > 5:
            errors.append(error("LIST_SIZE", "pricing.payment", lang, min=1, max=5, have=len(raw_pay)))
        else:
            share_sum = Decimal(0)
            running = Decimal(0)
            good = True
            for i, raw in enumerate(raw_pay):
                base = "pricing.payment[%d]" % i
                raw = raw if isinstance(raw, dict) else {}
                pct = to_decimal(raw.get("percent"))
                if pct is None or pct <= 0 or pct > HUNDRED:
                    errors.append(error("NUMBER_INVALID", base + ".percent", lang, why="a percent above 0, up to 100"))
                    good = False
                    continue
                share_sum += pct
                amount = _q(total * pct / HUNDRED, places)
                if i == len(raw_pay) - 1:
                    amount = total - running
                running += amount
                payment.append({"label": clean(raw.get("label"), base + ".label", 44, True),
                                "when": clean(raw.get("when"), base + ".when", 60, False),
                                "percent": plain_number(pct), "amount": _text(amount, places)})
            if good and share_sum != HUNDRED:
                errors.append(error("PAYMENT_SPLIT", "pricing.payment", lang, have=plain_number(share_sum)))
    terms = []
    raw_terms = pricing.get("terms") if isinstance(pricing.get("terms"), list) else []
    if len(raw_terms) > 5:
        errors.append(error("LIST_SIZE", "pricing.terms", lang, min=0, max=5, have=len(raw_terms)))
    for i, raw in enumerate(raw_terms[:5]):
        terms.append(clean(raw, "pricing.terms[%d]" % i, 120, True))
    if len(errors) > before:
        return None

    def show(text):
        return money(Decimal(text), currency)

    for row in items:
        row["unitPriceShown"] = show(row["unitPrice"])
        row["amountShown"] = show(row["amount"])
    for row in payment:
        row["amountShown"] = show(row["amount"])
    return {
        "currency": currency, "places": places, "items": items,
        "subtotal": _text(subtotal, places), "subtotalShown": show(_text(subtotal, places)),
        "discount": dict(discount, amountShown="-" + show(discount["amount"])) if discount else None,
        "net": _text(net, places), "netShown": show(_text(net, places)),
        "tax": dict(tax, amountShown=show(tax["amount"])) if tax else None,
        "total": _text(total, places), "totalShown": show(_text(total, places)),
        "payment": payment, "terms": terms, "statedChecks": checks,
        "paymentSumsToTotal": (not payment) or sum((Decimal(p["amount"]) for p in payment), Decimal(0)) == total,
    }
