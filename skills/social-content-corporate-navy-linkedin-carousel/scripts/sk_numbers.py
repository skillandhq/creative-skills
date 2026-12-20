"""Skilland scaffold: number and amount checking (copy into <skill>/scripts/ unchanged).

Purpose
- Read numbers from JSON briefs exactly (Decimal), keep the places the user wrote.
- Format with half-up rounding applied only when shown: grouping, U+2212 minus,
  "±0", percent from the exact ratio, money with each currency's places.
- Parse amounts written with currency marks ("$4,500.00", "4,500 元") and refuse
  a mark of another currency instead of converting.
- Ledger: record every computed number with its formula (for numbers.json),
  compare stated totals with computed ones (stop with both numbers and the
  difference), and trace() every number shown in the output back to the
  input or the ledger.

What to change
- Nothing in this file. Product rules (which totals exist, tax mode, metric
  thresholds) stay in the Skill's own module and use these helpers.
- PPT Skills that already ship skilland_pptx/numbers.py: canonical(),
  numbers_in(), values_from() and trace() here behave the same; keep using one
  of the two, not both.

Limits
- No currency conversion and no locale-specific grouping (Indian lakh etc.).
- trace() compares digits only; it cannot tell that "12" in a date is not a metric.
  Pass such texts through `ignore` or leave them out.
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

MINUS = "\u2212"
HUNDRED = Decimal(100)
NUMBER_RE = re.compile(r"(?<![A-Za-z0-9_.])[-+−]?\d[\d,，]*(?:\.\d+)?")
NUMERIC_TEXT = re.compile(r"^[+\-\u2212]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?$")
CURRENCY = {  # code: (symbol, places)
    "CNY": ("¥", 2), "USD": ("$", 2), "EUR": ("€", 2), "HKD": ("HK$", 2),
    "GBP": ("£", 2), "JPY": ("¥", 0), "KRW": ("₩", 0), "TWD": ("NT$", 0),
}
MARKS = (  # longest first; shared marks list every currency they may mean
    ("HK$", ("HKD",)), ("NT$", ("TWD",)), ("US$", ("USD",)), ("CN¥", ("CNY",)), ("JP¥", ("JPY",)),
    ("RMB", ("CNY",)), ("CNY", ("CNY",)), ("USD", ("USD",)), ("EUR", ("EUR",)), ("JPY", ("JPY",)),
    ("KRW", ("KRW",)), ("TWD", ("TWD",)), ("HKD", ("HKD",)), ("GBP", ("GBP",)),
    ("人民币", ("CNY",)), ("美元", ("USD",)), ("欧元", ("EUR",)), ("日元", ("JPY",)), ("韩元", ("KRW",)),
    ("港币", ("HKD",)), ("港元", ("HKD",)), ("新台币", ("TWD",)), ("新台幣", ("TWD",)),
    ("元", ("CNY", "TWD", "HKD")), ("円", ("JPY",)), ("원", ("KRW",)), ("€", ("EUR",)), ("£", ("GBP",)),
    ("₩", ("KRW",)), ("¥", ("CNY", "JPY")), ("￥", ("CNY", "JPY")), ("$", ("USD", "HKD", "TWD")),
)
TRIVIAL = {"0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "100"}


class NumberError(ValueError):
    """An input number cannot be used, or a stated number disagrees with the computed one."""

    def __init__(self, code: str, message: str, **details):
        super().__init__(message)
        self.code = code
        self.details = details


# ---------------------------------------------------------------- reading

@dataclass
class Value:
    """An input value: a number (dec, with the places as written), text, or missing."""
    dec: Decimal | None = None
    text: str | None = None
    places: int = 0
    raw: object = None

    @property
    def missing(self) -> bool:
        return self.dec is None and self.text is None

    @property
    def is_number(self) -> bool:
        return self.dec is not None


def places_of(value: Decimal) -> int:
    exponent = value.as_tuple().exponent
    return max(0, -exponent) if isinstance(exponent, int) else 0


def read_value(raw, where: str) -> Value:
    """1284, 2.80, "1,284", "−3.5" become numbers; other text stays text; None is missing."""
    if raw is None:
        return Value(raw=raw)
    if isinstance(raw, bool) or isinstance(raw, (list, dict)):
        raise NumberError("not_a_number", "%s: use a number such as 1284 or 2.8, or text in quotes." % where)
    if isinstance(raw, int):
        return Value(dec=Decimal(raw), raw=raw)
    if isinstance(raw, float):
        if math.isnan(raw) or math.isinf(raw):
            raise NumberError("not_finite", "%s: not a finite number." % where)
        dec = Decimal(repr(raw))
        return Value(dec=dec, places=places_of(dec), raw=raw)
    if isinstance(raw, Decimal):
        return Value(dec=raw, places=places_of(raw), raw=raw)
    text = str(raw).strip()
    if not text:
        return Value(raw=raw)
    if NUMERIC_TEXT.match(text):
        try:
            dec = Decimal(text.replace(",", "").replace(MINUS, "-"))
            return Value(dec=dec, places=places_of(dec), raw=raw)
        except InvalidOperation:
            pass
    return Value(text=text, raw=raw)


def _strip_marks(text: str, currency: str, where: str) -> str:
    rest = text
    for mark, codes in MARKS:
        if mark in rest:
            if currency not in codes:
                raise NumberError("currency_mismatch",
                                  "%s: %r names a currency other than %s. Nothing is converted; give the amount "
                                  "in %s or change the currency." % (where, text, currency, currency),
                                  where=where, given=text, currency=currency)
            rest = rest.replace(mark, " ")
    return rest


def parse_amount(raw, where: str, currency: str | None = None, *, allow_negative: bool = False) -> Decimal:
    """4500, 4500.5, "4,500", "$4,500.00" (marks of `currency` only) -> Decimal."""
    if isinstance(raw, bool) or raw is None:
        raise NumberError("not_a_number", "%s: use a number such as 4500 or 4500.00." % where)
    if isinstance(raw, (int, float, Decimal)):
        value = read_value(raw, where).dec
    elif isinstance(raw, str):
        text = raw.strip().replace("\u00a0", " ")
        if currency:
            text = _strip_marks(text, currency, where)
        text = text.replace(" ", "").replace("，", ",")
        value = read_value(text, where).dec
        if value is None:
            raise NumberError("not_a_number", "%s: %r is not a plain number. Write it like 4500, 4500.00 "
                                              "or 4,500.00." % (where, raw))
    else:
        raise NumberError("not_a_number", "%s: use a number such as 4500 or 4500.00." % where)
    if value is None or not value.is_finite():
        raise NumberError("not_finite", "%s: not a finite number." % where)
    if value < 0 and not allow_negative:
        raise NumberError("negative", "%s: use a positive amount (%r)." % (where, raw))
    return value


# ---------------------------------------------------------------- formatting

def quantize(value, places: int) -> Decimal:
    q = Decimal(1).scaleb(-places) if places > 0 else Decimal(1)
    return Decimal(str(value)).quantize(q, rounding=ROUND_HALF_UP)


def group(value, places: int) -> str:
    """Absolute value with thousands separators and fixed decimals."""
    return "{:,.{}f}".format(quantize(abs(Decimal(str(value))), places), places)


def plain(value, places: int, *, prefix: str = "", suffix: str = "", grouping: bool = True) -> str:
    q = quantize(value, places)
    body = group(q, places) if grouping else "{:.{}f}".format(abs(q), places)
    return "%s%s%s%s" % (MINUS if q < 0 else "", prefix, body, suffix)


def signed(value, places: int, *, prefix: str = "", suffix: str = "") -> str:
    """+94, −$0.90, ±0: the sign follows the rounded value that is shown."""
    q = quantize(value, places)
    sign = "+" if q > 0 else (MINUS if q < 0 else "\u00b1")
    return "%s%s%s%s" % (sign, prefix, group(q, places), suffix)


def ratio(part, whole) -> Decimal | None:
    """Exact ratio as Decimal; None when the whole is zero or missing."""
    if part is None or whole in (None, 0) or Decimal(str(whole)) == 0:
        return None
    return Decimal(str(part)) / Decimal(str(whole))


def percent(value_ratio, places: int = 1, *, sign: bool = False) -> str:
    """0.96250 -> 96.3% (from the exact ratio, rounded once)."""
    value = quantize(Decimal(str(value_ratio)) * HUNDRED, places)
    return signed(value, places, suffix="%") if sign else plain(value, places, suffix="%", grouping=False)


def money_places(currency: str) -> int:
    return CURRENCY.get(currency.upper(), ("", 2))[1]


def money(value, currency: str, *, symbol: bool = True, code: bool = False) -> str:
    """Money with the currency's places: ¥12,800.00, ₩1,200,000, −$4.50, 4,500.00 USD."""
    places = money_places(currency)
    prefix = CURRENCY.get(currency.upper(), (currency.upper() + " ", 2))[0] if symbol and not code else ""
    return plain(value, places, prefix=prefix, suffix=(" " + currency.upper()) if code else "")


def plain_number(value: Decimal, places: int | None = None) -> str:
    """Machine form for CSV/JSON: no grouping, no symbol."""
    if places is not None:
        return "{:.{}f}".format(quantize(value, places), places)
    return format(Decimal(str(value)).normalize(), "f")


# ---------------------------------------------------------------- tracing

def canonical(token: str) -> str | None:
    """'1,280' / '−3.50' / '+12' -> '1280' / '-3.5' / '12' for comparison."""
    text = token.replace(",", "").replace("，", "").replace(MINUS, "-").replace("+", "")
    try:
        return format(Decimal(text).normalize(), "f")
    except (InvalidOperation, ValueError):
        return None


def numbers_in(text: str) -> list[str]:
    return [c for c in (canonical(m.group(0)) for m in NUMBER_RE.finditer(text or "")) if c is not None]


def values_from(data) -> set[str]:
    """Every number found in input data (dicts, lists, strings, numbers), canonicalised."""
    found: set[str] = set()

    def walk(item):
        if isinstance(item, bool) or item is None:
            return
        if isinstance(item, (int, float, Decimal)):
            if isinstance(item, float) and (math.isnan(item) or math.isinf(item)):
                return
            c = canonical(repr(item) if isinstance(item, float) else str(item))
            if c is not None:
                found.update({c, c.lstrip("-")})
        elif isinstance(item, str):
            for c in numbers_in(item):
                found.update({c, c.lstrip("-")})
        elif isinstance(item, dict):
            for value in item.values():
                walk(value)
        elif isinstance(item, (list, tuple, set)):
            for value in item:
                walk(value)

    walk(data)
    return found


def trace(texts, sources: set, derived=None, *, ignore=TRIVIAL) -> list[dict]:
    """Numbers in `texts` found neither in `sources` nor in `derived` keys: [{number, text}]."""
    known = set()
    for key in (derived or {}):
        c = canonical(str(key))
        if c:
            known.update({c, c.lstrip("-")})
    pool = set(sources) | known
    missing, seen = [], set()
    for text in texts:
        for c in numbers_in(text):
            bare = c.lstrip("-")
            if c in ignore or bare in ignore or c in pool or bare in pool or c in seen:
                continue
            seen.add(c)
            missing.append({"number": c, "text": text[:80]})
    return missing


@dataclass
class Ledger:
    """Computed numbers with formulas; feeds trace() and numbers.json."""
    entries: list = field(default_factory=list)

    def add(self, display: str, value, formula: str, subject: str = "") -> str:
        """Record a shown number; `value` keeps the places of the Decimal arithmetic (2860.70)."""
        self.entries.append({"display": display, "value": format(Decimal(str(value)), "f"),
                             "formula": formula, "subject": subject})
        return display

    def derived(self) -> dict:
        found = {}
        for entry in self.entries:
            for c in numbers_in(entry["display"]) or [entry["value"]]:
                found[c] = entry["formula"]
        return found

    def check(self, where: str, computed, stated, places: int, unit: str = "") -> None:
        """Stop when a number the user stated differs from the computed one after rounding."""
        if stated is None:
            return
        a, b = quantize(computed, places), quantize(stated, places)
        if a != b:
            raise NumberError("mismatch",
                              "%s: the brief says %s%s but the items add up to %s%s (difference %s%s). "
                              "Nothing was changed; correct the brief or the items."
                              % (where, plain(b, places), unit, plain(a, places), unit,
                                 signed(a - b, places), unit),
                              where=where, computed=str(a), stated=str(b))
        self.entries.append({"display": plain(a, places), "value": plain_number(a),
                             "formula": "stated in brief, matches computed", "subject": where})

    def write(self, path, extra: dict | None = None) -> None:
        payload = dict(extra or {}, numbers=self.entries)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=1)
