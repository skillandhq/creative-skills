"""Sale pricing, discount verification, reference-price rules and ad-wording checks.

All monetary arithmetic uses Decimal via sk_numbers and is recorded in a Ledger.
Blocking problems stop the run before any image or PDF is rendered.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_CEILING, ROUND_DOWN, ROUND_HALF_UP, ROUND_UP
from pathlib import Path

import sk_numbers

HERE = Path(__file__).resolve().parent
WORDING = json.loads((HERE.parent / "assets/wording.json").read_text(encoding="utf-8"))

MARKETS = {
    "US": {"currency": "USD", "clock": 12, "dates": "us"},
    "UK": {"currency": "GBP", "clock": 24, "dates": "uk"},
    "EU": {"currency": "EUR", "clock": 24, "dates": "uk"},
    "CN": {"currency": "CNY", "clock": 24, "dates": "cn"},
}
SYMBOLS = {"USD": "$", "GBP": "£", "EUR": "€", "CNY": "¥"}
OFFER_TYPES = ("percent", "zhe", "amount_off", "fixed_price", "bogo", "second_half", "none")
BASIS_TYPES = ("prior_price", "msrp", "lowest_30_days", "lowest_7_days")
ROUNDING_MODES = ("half_up", "down", "up")
WEEKDAYS_EN = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
WEEKDAYS_ZH = ("周一", "周二", "周三", "周四", "周五", "周六", "周日")
MONTHS_EN = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
HUNDRED = Decimal(100)
TEN = Decimal(10)
HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


class Problems:
    """Blocking problems halt rendering; notes travel with offer-check.md."""

    def __init__(self) -> None:
        self.blocks: list[dict] = []
        self.notes: list[dict] = []

    def block(self, field: str, en: str, zh: str) -> None:
        self.blocks.append({"field": field, "en": en, "zh": zh})

    def note(self, field: str, en: str, zh: str) -> None:
        self.notes.append({"field": field, "en": en, "zh": zh})


# ---------------------------------------------------------------- money helpers

def parse_money(raw, field: str, currency: str, problems: Problems, *, required: bool = True) -> Decimal | None:
    if raw is None or raw == "":
        if required:
            problems.block(field, "Missing amount.", "缺少金额。")
        return None
    try:
        dec = sk_numbers.parse_amount(raw, field, currency=currency, allow_negative=False)
    except sk_numbers.NumberError as err:
        problems.block(field, str(err), "金额格式错误或币种不符：%s" % str(err))
        return None
    if sk_numbers.places_of(dec) > 2:
        problems.block(field, "Amounts can have at most two decimal places.", "金额最多两位小数。")
        return None
    return dec


def round_amount(amount: Decimal, unit: Decimal, mode: str) -> Decimal:
    steps = amount / unit
    rounding = {"down": ROUND_DOWN, "up": ROUND_UP}.get(mode, ROUND_HALF_UP)
    whole = steps.to_integral_value(rounding=rounding)
    return (whole * unit).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def format_money(value: Decimal, currency: str, *, short: bool = False) -> str:
    q = sk_numbers.quantize(value, 2)
    if short and q == q.to_integral_value():
        sym = SYMBOLS.get(currency, currency + " ")
        return sk_numbers.plain(q, 0, prefix=sym)
    return sk_numbers.money(q, currency)


def floor_percent(regular: Decimal, sale: Decimal) -> int:
    ratio = (regular - sale) * HUNDRED / regular
    return int(ratio.to_integral_value(rounding=ROUND_DOWN))


def ceil_zhe(regular: Decimal, sale: Decimal) -> Decimal:
    """Chinese 折 rounded up to 0.1 so the headline never overstates the discount."""
    tenths = (sale * HUNDRED / regular).to_integral_value(rounding=ROUND_CEILING)
    return tenths / TEN


def zhe_text(value: Decimal) -> str:
    if value == value.to_integral_value():
        return str(int(value))
    return format(value.quantize(Decimal("0.1")), "f")


# ---------------------------------------------------------------- time helpers

def parse_offset(text, problems: Problems) -> timedelta | None:
    if not isinstance(text, str):
        problems.block(
            "utc_offset",
            "Give the UTC offset of the sale time zone, e.g. -05:00 or +08:00.",
            "请提供活动时区的 UTC 偏移，例如 -05:00 或 +08:00。",
        )
        return None
    match = re.fullmatch(r"(?:UTC|GMT)?\s*([+-])(\d{1,2})(?::?(\d{2}))?", text.strip(), re.I)
    if not match or int(match.group(2)) > 14 or int(match.group(3) or 0) >= 60:
        problems.block("utc_offset", "Write the UTC offset like -05:00 or +08:00.", "UTC 偏移格式如 -05:00 或 +08:00。")
        return None
    delta = timedelta(hours=int(match.group(2)), minutes=int(match.group(3) or 0))
    return -delta if match.group(1) == "-" else delta


def parse_local(text, field: str, problems: Problems) -> datetime | None:
    if not isinstance(text, str):
        problems.block(field, "Give the date and time as YYYY-MM-DDTHH:MM.", "日期时间请写成 YYYY-MM-DDTHH:MM。")
        return None
    try:
        return datetime.strptime(text.strip(), "%Y-%m-%dT%H:%M")
    except ValueError:
        problems.block(field, "Give the date and time as YYYY-MM-DDTHH:MM.", "日期时间请写成 YYYY-MM-DDTHH:MM。")
        return None


def offset_text(delta: timedelta) -> str:
    minutes = int(delta.total_seconds() // 60)
    sign = "+" if minutes >= 0 else "-"
    hours, rest = divmod(abs(minutes), 60)
    return "UTC%s%d%s" % (sign, hours, ":%02d" % rest if rest else "")


def clock_text(moment: datetime, style: int) -> str:
    if style == 24:
        return moment.strftime("%H:%M")
    hour = moment.hour % 12 or 12
    return "%d:%02d %s" % (hour, moment.minute, "AM" if moment.hour < 12 else "PM")


def day_text(day: date, dates: str, lang: str, *, weekday: bool = False) -> str:
    if lang == "zh":
        text = "%d月%d日" % (day.month, day.day)
        return text + ("（%s）" % WEEKDAYS_ZH[day.weekday()] if weekday else "")
    text = ("%s %d" % (MONTHS_EN[day.month - 1], day.day)) if dates == "us" else ("%d %s" % (day.day, MONTHS_EN[day.month - 1]))
    return (WEEKDAYS_EN[day.weekday()] + " " + text) if weekday else text


def range_text(first: date, last: date, dates: str, lang: str) -> str:
    if lang == "zh":
        if first == last:
            return day_text(first, dates, lang)
        if first.month == last.month:
            return "%d月%d日–%d日" % (first.month, first.day, last.day)
        return day_text(first, dates, lang) + "–" + day_text(last, dates, lang)
    if first == last:
        return day_text(first, dates, lang)
    if first.month == last.month and first.year == last.year:
        if dates == "us":
            return "%s %d–%d" % (MONTHS_EN[first.month - 1], first.day, last.day)
        return "%d–%d %s" % (first.day, last.day, MONTHS_EN[first.month - 1])
    return day_text(first, dates, lang) + " – " + day_text(last, dates, lang)


# ---------------------------------------------------------------- wording compliance

def wording_hits(text: str, stock_confirmed: bool) -> list[tuple[str, str]]:
    hits: list[tuple[str, str]] = []
    if not text:
        return hits
    lower = text.lower()
    for table in ("en", "zh"):
        for entry in WORDING[table]:
            if entry["phrase"].lower() in lower:
                hits.append((entry["phrase"], entry["suggest"]))
    if not stock_confirmed:
        for table in ("en", "zh"):
            match = re.search(WORDING["stock_patterns"][table], text, re.I)
            if match:
                hits.append((match.group(0), "only use scarcity wording with confirmed stock (set stock_confirmed: true)"))
    free = re.search(WORDING["free_pattern"], text, re.I)
    if free and not re.search(WORDING["free_condition"], text[free.start():free.start() + 60], re.I):
        hits.append((free.group(0), "state the condition, e.g. free shipping on orders over $60"))
    return hits


def text_field(raw: dict, key: str, field: str, problems: Problems, *, required: bool = False, limit: int = 120) -> str:
    value = raw.get(key)
    if value is None or (isinstance(value, str) and not value.strip()):
        if required:
            problems.block(field, "This field is required.", "这一项必填。")
        return ""
    if not isinstance(value, str):
        problems.block(field, "Write this field as text.", "这一项必须写成文字。")
        return ""
    value = " ".join(value.split())
    if len(value) > limit:
        problems.block(field, "Shorten this to %d characters or fewer." % limit, "请缩短到 %d 字以内。" % limit)
    return value


# ---------------------------------------------------------------- item computation

def compute_item(raw: dict, index: int, ctx: dict, ledger: sk_numbers.Ledger, problems: Problems) -> dict:
    where = "items[%d]" % index
    name = text_field(raw, "name", where + ".name", problems, required=True, limit=56)
    item = {
        "id": str(raw.get("id") or "item%d" % (index + 1)),
        "name": name,
        "unit": text_field(raw, "unit", where + ".unit", problems, limit=20),
        "note": text_field(raw, "note", where + ".note", problems, limit=60),
        "limit_per_customer": None,
        "member_only": raw.get("member_only") is True,
    }
    limit = raw.get("limit_per_customer")
    if limit is not None:
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            problems.block(where + ".limit_per_customer", "Use a whole number of 1 or more.", "限购数量须为大于等于 1 的整数。")
        else:
            item["limit_per_customer"] = limit

    offer = raw.get("offer") if isinstance(raw.get("offer"), dict) else {"type": "none"}
    kind = offer.get("type", "none")
    if kind not in OFFER_TYPES:
        problems.block(where + ".offer.type", "Use one of: " + ", ".join(OFFER_TYPES) + ".", "优惠类型不支持。")
        kind = "none"

    cur = ctx["currency"]
    regular = parse_money(raw.get("regular_price"), where + ".regular_price", cur, problems, required=kind != "fixed_price")
    verified = raw.get("regular_price_verified") is True
    force_struck = raw.get("show_struck_price") is True
    basis = text_field(raw, "price_basis", where + ".price_basis", problems, limit=200)
    basis_type = raw.get("price_basis_type", "prior_price")
    if basis_type not in BASIS_TYPES:
        problems.block(where + ".price_basis_type", "Use one of: " + ", ".join(BASIS_TYPES) + ".", "原价依据类型不支持。")
        basis_type = "prior_price"

    if force_struck and (not verified or not basis or regular is None):
        problems.block(
            where + ".show_struck_price",
            "Cannot show a struck-through regular price without regular_price_verified=true and a real price_basis.",
            "未经核实原价并写明依据，不能显示划线价。",
        )
    if verified and not basis:
        problems.block(where + ".price_basis", "A verified regular price requires price_basis (where and when it was sold).", "已核实原价必须写明依据。")
    if verified and ctx["market"] == "EU" and basis_type != "lowest_30_days":
        problems.block(
            where + ".price_basis_type",
            "EU price reductions require price_basis_type='lowest_30_days'.",
            "欧盟市场划线价须提供降价前 30 天内最低价（lowest_30_days）。",
        )
    if verified and ctx["market"] == "CN" and basis_type == "prior_price":
        problems.note(
            where + ".price_basis_type",
            "China market: confirm the reference price does not exceed the lowest transaction price of the prior 7 days unless explained in detail.",
            "中国大陆市场：未标明被比较价格详细信息的，不得高于活动前 7 日内最低成交价，请确认。",
        )

    unit_dec = ctx["unit"]
    mode = ctx["rounding"]
    sale: Decimal | None = regular
    value = offer.get("value")
    formula = "regular_price"

    if kind == "percent":
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not (0 < value < 100):
            problems.block(where + ".offer.value", "Percent offer needs a value between 0 and 100.", "百分比优惠需在 0 到 100 之间。")
        elif regular is not None:
            pct = Decimal(str(value))
            sale = round_amount(regular * (HUNDRED - pct) / HUNDRED, unit_dec, mode)
            formula = "%s * (100 - %s) / 100" % (regular, pct)
    elif kind == "zhe":
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not (0 < value < 10):
            problems.block(where + ".offer.value", "Zhe offer needs a value between 0 and 10, e.g. 7.5.", "折数需在 0 到 10 之间，例如 7.5。")
        elif regular is not None:
            z = Decimal(str(value))
            sale = round_amount(regular * z / TEN, unit_dec, mode)
            formula = "%s * %s / 10" % (regular, z)
    elif kind == "amount_off":
        off = parse_money(value, where + ".offer.value", cur, problems)
        if off is not None and regular is not None:
            sale = (regular - off).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            formula = "%s - %s" % (regular, off)
    elif kind == "fixed_price":
        sale = parse_money(value, where + ".offer.value", cur, problems)
        formula = "fixed_price"
        if sale is not None and regular is not None and verified and sale >= regular:
            problems.block(where + ".offer.value", "Fixed offer price must be lower than the verified regular price.", "一口价须低于已核实原价。")

    if sale is not None and sale <= Decimal(0):
        problems.block(where + ".offer", "Calculated sale price is zero or negative.", "计算出的活动价小于或等于 0。")

    if sale is not None and raw.get("stated_sale_price") is not None:
        stated_sale = parse_money(raw.get("stated_sale_price"), where + ".stated_sale_price", cur, problems)
        if stated_sale is not None:
            try:
                ledger.check(where + ".stated_sale_price", sale, stated_sale, 2, " " + cur)
            except sk_numbers.NumberError as err:
                problems.block(where + ".stated_sale_price", str(err), "手填折后价与计算结果不符：%s" % str(err))

    comparable = (
        verified and regular is not None and sale is not None and Decimal(0) < sale < regular
        and kind in ("percent", "zhe", "amount_off", "fixed_price")
    )
    saving = (regular - sale).quantize(Decimal("0.01")) if comparable and regular is not None and sale is not None else None
    rate_floor = floor_percent(regular, sale) if comparable and regular is not None and sale is not None else None
    zhe_ceil = zhe_text(ceil_zhe(regular, sale)) if comparable and regular is not None and sale is not None else None

    if saving is not None and raw.get("stated_saving") is not None:
        stated_saving = parse_money(raw.get("stated_saving"), where + ".stated_saving", cur, problems)
        if stated_saving is not None:
            try:
                ledger.check(where + ".stated_saving", saving, stated_saving, 2, " " + cur)
            except sk_numbers.NumberError as err:
                problems.block(where + ".stated_saving", str(err), "手填立减金额与计算结果不符：%s" % str(err))

    if kind in ("percent", "zhe", "amount_off") and not verified and regular is not None:
        problems.note(
            where,
            "Regular price not verified: showing the current offer price only, with no struck-through price and no discount badge.",
            "原价未核实：仅展示现价，不画划线价，不标折扣。",
        )

    if sale is not None:
        ledger.add(format_money(sale, cur), sale, formula, where + ".sale_price")
        ledger.add(format_money(sale, cur, short=True), sale, formula + " (short)", where + ".sale_price_short")
    if comparable and regular is not None and saving is not None and rate_floor is not None and zhe_ceil is not None:
        ledger.add(format_money(regular, cur), regular, "verified regular_price", where + ".regular_price")
        ledger.add(format_money(saving, cur), saving, "%s - %s" % (regular, sale), where + ".saving")
        ledger.add(format_money(saving, cur, short=True), saving, "%s - %s (short)" % (regular, sale), where + ".saving_short")
        ledger.add("%d%%" % rate_floor, Decimal(rate_floor), "floor((%s - %s) / %s * 100)" % (regular, sale, regular), where + ".rate_floor")
        ledger.add("%s折" % zhe_ceil, Decimal(zhe_ceil), "ceil(%s / %s * 100) / 10" % (sale, regular), where + ".zhe_ceil")

    item.update(
        regular=str(regular) if regular is not None else None,
        regular_verified=verified,
        price_basis=basis,
        price_basis_type=basis_type,
        offer_type=kind,
        offer_value=value,
        sale=str(sale) if sale is not None else None,
        shows_was=comparable,
        saving=str(saving) if saving is not None else None,
        rate_floor=rate_floor,
        zhe_ceil=zhe_ceil,
        formula=formula,
    )
    return item


# ---------------------------------------------------------------- campaign calculation

def apply_spend_save(subtotal: Decimal, rule: dict) -> Decimal:
    threshold = Decimal(rule["threshold"])
    amount = Decimal(rule["amount"])
    if subtotal < threshold:
        return Decimal("0.00")
    if rule["mode"] == "every":
        times = int((subtotal // threshold))
        saving = amount * times
        if rule["cap"] is not None:
            saving = min(saving, Decimal(rule["cap"]))
        return saving.quantize(Decimal("0.01"))
    return amount.quantize(Decimal("0.01"))


def apply_coupon(subtotal: Decimal, coupon: dict, unit_dec: Decimal, mode: str) -> Decimal:
    threshold = Decimal(coupon["threshold"])
    if subtotal < threshold:
        return Decimal("0.00")
    if coupon["percent"] is not None:
        return round_amount(subtotal * Decimal(str(coupon["percent"])) / HUNDRED, unit_dec, mode)
    return min(Decimal(coupon["amount"]), subtotal).quantize(Decimal("0.01"))


def line_total(item: dict, qty: int, unit_dec: Decimal, mode: str) -> Decimal:
    price = Decimal(item["sale"])
    if item["offer_type"] == "bogo":
        return (price * ((qty + 1) // 2)).quantize(Decimal("0.01"))
    if item["offer_type"] == "second_half":
        pairs, single = divmod(qty, 2)
        half = round_amount(price / Decimal(2), unit_dec, mode)
        return (pairs * (price + half) + single * price).quantize(Decimal("0.01"))
    return (price * qty).quantize(Decimal("0.01"))


def build_worked_example(cart: list, spend_save: list, coupons: list, stack: bool, ctx: dict, ledger: sk_numbers.Ledger) -> dict:
    cur = ctx["currency"]
    unit_dec, mode = ctx["unit"], ctx["rounding"]
    lines = []
    subtotal = Decimal("0.00")
    regular_subtotal = Decimal("0.00")
    for item, qty in cart:
        total = line_total(item, qty, unit_dec, mode)
        subtotal += total
        reg_unit = Decimal(item["regular"]) if item["regular"] is not None else Decimal(item["sale"])
        regular_subtotal += (reg_unit * qty).quantize(Decimal("0.01"))
        lines.append({"item": item["id"], "name": item["name"], "qty": qty, "unit": item["sale"], "total": str(total)})
        ledger.add(format_money(total, cur), total, "%s x %d (%s)" % (item["sale"], qty, item["offer_type"]), "example." + item["id"])

    ledger.add(format_money(subtotal, cur), subtotal, "sum(example lines)", "example.subtotal")
    rule = spend_save[0] if spend_save else None
    coupon = coupons[0] if coupons else None
    save = apply_spend_save(regular_subtotal if rule and rule["basis"] == "regular" else subtotal, rule) if rule else Decimal("0.00")
    paths = []
    if rule:
        tot = (subtotal - save).quantize(Decimal("0.01"))
        paths.append({"uses": ["spend_save"], "spend_save": str(save), "coupon": "0.00", "total": str(tot)})
        ledger.add(format_money(save, cur), save, "spend_save(%s)" % subtotal, "example.spend_save")
        ledger.add(format_money(tot, cur), tot, "%s - %s" % (subtotal, save), "example.total_spend_save")
    if coupon:
        base = (subtotal - save) if (rule and stack) else subtotal
        off = apply_coupon(base, coupon, unit_dec, mode)
        tot = (base - off).quantize(Decimal("0.01"))
        uses = ["spend_save", "coupon"] if (rule and stack) else ["coupon"]
        paths.append({
            "uses": uses,
            "spend_save": str(save if (rule and stack) else Decimal("0.00")),
            "coupon": str(off),
            "total": str(tot),
        })
        ledger.add(format_money(off, cur), off, "coupon(%s)" % base, "example.coupon")
        ledger.add(format_money(tot, cur), tot, "%s - %s" % (base, off), "example.total_coupon")
    if not paths:
        paths.append({"uses": [], "spend_save": "0.00", "coupon": "0.00", "total": str(subtotal)})
    best = min(range(len(paths)), key=lambda i: (Decimal(paths[i]["total"]), i))
    return {
        "lines": lines,
        "subtotal": str(subtotal),
        "regular_subtotal": str(regular_subtotal),
        "paths": paths,
        "best": best,
        "best_total": paths[best]["total"],
        "stacked": bool(rule and coupon and stack),
    }


def build(raw: dict, today: date | None = None) -> tuple[dict, sk_numbers.Ledger, Problems]:
    """Validate offer brief and calculate every price, discount and rule."""
    problems = Problems()
    ledger = sk_numbers.Ledger()
    if not isinstance(raw, dict):
        problems.block("offer", "Brief must be a JSON object.", "简报必须是 JSON 对象。")
        return {}, ledger, problems

    market = raw.get("market")
    if market not in MARKETS:
        problems.block("market", "Choose market: US, UK, EU or CN.", "请选择市场：US、UK、EU 或 CN。")
        market = "US"
    currency = raw.get("currency", MARKETS[market]["currency"])
    if currency != MARKETS[market]["currency"]:
        problems.block(
            "currency",
            "Currency %s does not match market %s (expected %s)." % (currency, market, MARKETS[market]["currency"]),
            "币种 %s 与市场 %s 不符（应为 %s）。" % (currency, market, MARKETS[market]["currency"]),
        )
        currency = MARKETS[market]["currency"]

    rounding_raw = raw.get("rounding") if isinstance(raw.get("rounding"), dict) else {}
    mode = rounding_raw.get("mode", "half_up")
    unit_text = str(rounding_raw.get("unit", "0.01"))
    units = {"0.01": Decimal("0.01"), "0.1": Decimal("0.1"), "1": Decimal("1")}
    if mode not in ROUNDING_MODES or unit_text not in units:
        problems.block("rounding", "rounding.mode is half_up/down/up; rounding.unit is 0.01/0.1/1.", "尾数规则错误。")
        mode, unit_text = "half_up", "0.01"
    ctx = {"market": market, "currency": currency, "rounding": mode, "unit": units[unit_text]}

    store = text_field(raw, "store_name", "store_name", problems, required=True, limit=48)
    event = text_field(raw, "event_name", "event_name", problems, required=True, limit=60)
    tagline = text_field(raw, "tagline", "tagline", problems, limit=80)
    cta = text_field(raw, "cta", "cta", problems, limit=56)
    contact = text_field(raw, "contact", "contact", problems, limit=80)
    refund = text_field(raw, "refund_policy", "refund_policy", problems, limit=280)
    tz_label = text_field(raw, "timezone_label", "timezone_label", problems, limit=10)
    brand_accent = raw.get("brand_accent")
    if brand_accent is not None:
        if not isinstance(brand_accent, str) or not HEX_RE.fullmatch(brand_accent.strip()):
            problems.block("brand_accent", "brand_accent must be a 6-digit hex color like #1446FF.", "brand_accent 须为 6 位十六进制色值，如 #1446FF。")
            brand_accent = None
        else:
            brand_accent = brand_accent.strip().upper()
    audience = raw.get("audience", "all")
    if audience not in ("all", "members"):
        problems.block("audience", "audience must be 'all' or 'members'.", "audience 须为 all 或 members。")
        audience = "all"

    offset = parse_offset(raw.get("utc_offset"), problems)
    start = parse_local(raw.get("start"), "start", problems)
    end = parse_local(raw.get("end"), "end", problems)
    if start and end and end <= start:
        problems.block("end", "Sale end must be after start.", "结束时间须晚于开始时间。")
    if start and end and (end - start).days > 92:
        problems.block("end", "Campaigns longer than 92 days are outside this kit; check the dates.", "活动超过 92 天，请核对日期。")
    if end and offset is not None:
        now = datetime.now(timezone.utc) if today is None else datetime(today.year, today.month, today.day, tzinfo=timezone.utc)
        if end.replace(tzinfo=timezone(offset)) < now:
            problems.block("end", "The sale ended before today; check the year.", "活动结束时间早于今天，请核对年份。")

    items_raw = raw.get("items")
    if not isinstance(items_raw, list) or not items_raw:
        problems.block("items", "List at least one item with its price and offer.", "至少提供一件商品及其价格和优惠。")
        items_raw = []
    if len(items_raw) > 8:
        problems.block("items", "Up to 8 items per visual kit; pick the top 3-4 for posters.", "每套视觉最多支持 8 件商品，海报主推前 4 件。")
    items = [compute_item(entry if isinstance(entry, dict) else {}, i, ctx, ledger, problems) for i, entry in enumerate(items_raw)]
    ids = [item["id"] for item in items]
    if len(set(ids)) != len(ids):
        problems.block("items", "Item ids must be unique.", "商品 id 不能重复。")

    spend_save = []
    for i, rule in enumerate(raw.get("spend_save") or []):
        where = "spend_save[%d]" % i
        rule = rule if isinstance(rule, dict) else {}
        thr = parse_money(rule.get("threshold"), where + ".threshold", currency, problems)
        amt = parse_money(rule.get("amount"), where + ".amount", currency, problems)
        cap = parse_money(rule.get("cap"), where + ".cap", currency, problems, required=False)
        rmode = rule.get("mode", "once")
        basis = rule.get("basis", "discounted")
        if rmode not in ("once", "every") or basis not in ("discounted", "regular"):
            problems.block(where, "mode is once or every; basis is discounted or regular.", "满减 mode 或 basis 无效。")
        if thr is not None and amt is not None and amt >= thr:
            problems.block(where, "Spend-and-save saving must be smaller than threshold.", "满减金额须小于门槛。")
        if thr is not None and amt is not None:
            ledger.add(format_money(thr, currency, short=True), thr, "spend_save threshold", where + ".threshold")
            ledger.add(format_money(amt, currency, short=True), amt, "spend_save amount", where + ".amount")
            if cap is not None:
                ledger.add(format_money(cap, currency, short=True), cap, "spend_save cap", where + ".cap")
        spend_save.append({
            "threshold": str(thr) if thr is not None else None,
            "amount": str(amt) if amt is not None else None,
            "mode": rmode,
            "cap": str(cap) if cap is not None else None,
            "basis": basis,
        })

    coupons = []
    for i, coupon in enumerate(raw.get("coupons") or []):
        where = "coupons[%d]" % i
        coupon = coupon if isinstance(coupon, dict) else {}
        code = coupon.get("code")
        if not isinstance(code, str) or not re.fullmatch(r"[A-Z0-9-]{3,16}", code):
            problems.block(where + ".code", "Coupon code uses 3-16 uppercase letters, digits or hyphens.", "券码须为 3-16 位大写字母、数字或连字符。")
        thr = parse_money(coupon.get("threshold", "0"), where + ".threshold", currency, problems)
        pct = coupon.get("percent")
        amt = None
        if pct is not None:
            if isinstance(pct, bool) or not isinstance(pct, (int, float)) or not (0 < pct < 100):
                problems.block(where + ".percent", "Percent coupon needs a value between 0 and 100.", "百分比券需在 0 到 100 之间。")
                pct = None
            else:
                ledger.add("%s%%" % pct, Decimal(str(pct)), "coupon percent", where + ".percent")
        else:
            amt = parse_money(coupon.get("amount"), where + ".amount", currency, problems)
            if amt is not None and thr is not None and thr > 0 and amt >= thr:
                problems.block(where, "Coupon amount must be smaller than minimum spend.", "券面金额须小于使用门槛。")
            if amt is not None:
                ledger.add(format_money(amt, currency, short=True), amt, "coupon amount", where + ".amount")
        if thr is not None and thr > 0:
            ledger.add(format_money(thr, currency, short=True), thr, "coupon threshold", where + ".threshold")
        coupons.append({
            "code": code if isinstance(code, str) else "",
            "threshold": str(thr) if thr is not None else "0.00",
            "amount": str(amt) if amt is not None else None,
            "percent": pct,
            "member_only": coupon.get("member_only") is True,
            "scope": text_field(coupon, "scope", where + ".scope", problems, limit=60),
        })

    stacking_raw = raw.get("stacking") if isinstance(raw.get("stacking"), dict) else {}
    stack = stacking_raw.get("coupon_with_spend_save")
    if spend_save and coupons and not isinstance(stack, bool):
        problems.block(
            "stacking.coupon_with_spend_save",
            "Specify whether the coupon can be combined with spend-and-save (true or false).",
            "同时有满减和优惠券时，必须写明 stacking.coupon_with_spend_save（true 或 false）。",
        )
        stack = False

    excluded = [text_field({"x": x}, "x", "excluded", problems, limit=60) for x in (raw.get("excluded") or []) if isinstance(x, str)]

    copy_fields = [
        ("store_name", store), ("event_name", event), ("tagline", tagline),
        ("cta", cta), ("contact", contact), ("refund_policy", refund),
    ]
    copy_fields += [("items[%d].name" % i, item["name"]) for i, item in enumerate(items)]
    copy_fields += [("items[%d].note" % i, item["note"]) for i, item in enumerate(items)]
    copy_fields += [("coupons[%d].scope" % i, c["scope"]) for i, c in enumerate(coupons)]
    copy_fields += [("excluded", x) for x in excluded]
    stock_ok = raw.get("stock_confirmed") is True
    for field_name, text in copy_fields:
        for phrase, suggest in wording_hits(text, stock_ok):
            problems.block(field_name, "Blocked wording \"%s\" — %s." % (phrase, suggest), "违规词「%s」——%s。" % (phrase, suggest))

    hero_id = raw.get("hero_item")
    candidates = [item for item in items if item.get("shows_was")]
    hero = next((item for item in items if item["id"] == hero_id), None)
    if hero_id is not None and hero is None:
        problems.block("hero_item", "hero_item must match one of the item ids.", "hero_item 须为某个商品的 id。")
    if hero is None and items:
        hero = max(candidates, key=lambda x: x["rate_floor"]) if candidates else items[0]

    campaign = {
        "schema": 1,
        "store_name": store,
        "event_name": event,
        "tagline": tagline,
        "cta": cta,
        "contact": contact,
        "refund_policy": refund,
        "brand_accent": brand_accent,
        "audience": audience,
        "market": market,
        "currency": currency,
        "rounding": {"mode": mode, "unit": unit_text},
        "items": items,
        "spend_save": spend_save,
        "coupons": coupons,
        "coupon_with_spend_save": bool(stack) if isinstance(stack, bool) else False,
        "excluded": excluded,
        "hero_item": hero["id"] if hero else None,
        "sample_label": raw.get("sample_label") is True,
    }
    if problems.blocks or not (start and end and offset is not None):
        return campaign, ledger, problems

    tz = timezone(offset)
    campaign["time"] = {
        "start_local": start.strftime("%Y-%m-%dT%H:%M"),
        "end_local": end.strftime("%Y-%m-%dT%H:%M"),
        "utc_offset": offset_text(offset),
        "label": tz_label,
        "start_utc": start.replace(tzinfo=tz).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "end_utc": end.replace(tzinfo=tz).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "calendar_days": (end.date() - start.date()).days + 1,
    }
    ledger.add(str(campaign["time"]["calendar_days"]), Decimal(campaign["time"]["calendar_days"]), "calendar days", "time.calendar_days")

    cart_raw = raw.get("worked_example")
    cart = []
    if isinstance(cart_raw, list) and cart_raw:
        for entry in cart_raw:
            ident, qty = (entry, 1) if isinstance(entry, str) else (entry.get("item"), entry.get("qty", 1)) if isinstance(entry, dict) else (None, 0)
            found = next((x for x in items if x["id"] == ident), None)
            if found is None or isinstance(qty, bool) or not isinstance(qty, int) or qty < 1:
                problems.block("worked_example", "Each entry needs a valid item id and qty >= 1.", "示例订单项须填写有效商品 id 与数量。")
                continue
            cart.append((found, qty))
    else:
        cart = [(item, 2 if item["offer_type"] in ("bogo", "second_half") else 1) for item in items]
    if problems.blocks:
        return campaign, ledger, problems

    example = build_worked_example(cart, spend_save, coupons, bool(stack), ctx, ledger)
    if raw.get("stated_example_total") is not None:
        stated_tot = parse_money(raw.get("stated_example_total"), "stated_example_total", currency, problems)
        if stated_tot is not None:
            try:
                ledger.check("stated_example_total", Decimal(example["best_total"]), stated_tot, 2, " " + currency)
            except sk_numbers.NumberError as err:
                problems.block("stated_example_total", str(err), "手填示例订单总额与计算结果不符：%s" % str(err))
    campaign["example"] = example
    return campaign, ledger, problems


def audit_rendered_numbers(
    texts: list[str],
    raw_brief: dict,
    ledger: sk_numbers.Ledger,
    campaign: dict | None = None,
    extra_known: set[str] | None = None,
) -> list[dict]:
    """Use sk_numbers.trace to verify every number shown on rendered posters traces to input or ledger."""
    sources = sk_numbers.values_from(raw_brief)
    if campaign and campaign.get("time"):
        for key in ("start_local", "end_local", "utc_offset"):
            for tok in re.findall(r"\d+", str(campaign["time"].get(key) or "")):
                c = sk_numbers.canonical(tok)
                if c:
                    sources.add(c)
        for key in ("start_local", "end_local"):
            val = campaign["time"].get(key)
            if isinstance(val, str) and "T" in val:
                hh = int(val.split("T")[1].split(":")[0])
                sources.add(str(hh % 12 or 12))
    if extra_known:
        for token in extra_known:
            c = sk_numbers.canonical(token)
            if c:
                sources.update({c, c.lstrip("-")})
    ignore = set(sk_numbers.TRIVIAL)
    if campaign:
        basis_types = {it.get("price_basis_type") for it in campaign.get("items") or [] if it.get("shows_was")}
        if "lowest_30_days" in basis_types:
            ignore.add("30")
        if "lowest_7_days" in basis_types:
            ignore.add("7")
    return sk_numbers.trace(texts, sources, ledger.derived(), ignore=ignore)
