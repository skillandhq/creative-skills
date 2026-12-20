"""Brief validation for the Christmas Social Set: prices (Decimal), dates, wording and rights guards.

Only facts that pass these checks reach the templates. Every blocking message is written in the
run language (en, zh, ja, ko).
"""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
import re
import unicodedata

from .lexicon import (
    ABSOLUTE_CLAIMS,
    AUTOMATION_TERMS,
    DEFAULT_TAGS,
    DEVOTIONAL_TERMS,
    EXPECTED_WORDS,
    FIELD_WORDS,
    GREETINGS,
    HOLIDAY_NAME_TERMS,
    MONTHS_EN,
    NATIONAL_SYMBOL_TERMS,
    THIRD_PARTY_TERMS,
    WEEKDAY_ALIASES,
    WEEKDAYS,
    label,
    message,
)
from .tokens import CAMPAIGN_TYPES, CURRENCIES, LIMITS, MAX_HASHTAGS, MAX_HOURS, MAX_ITEMS

ISO_DATE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
CLOCK = re.compile(r"([01]\d|2[0-3]):([0-5]\d)")
PRICE = re.compile(r"\d{1,9}(?:\.\d{1,2})?")
FLAG_EMOJI = re.compile("[\U0001F1E6-\U0001F1FF]{2}")
EN_DASH = "\u2013"


class Report:
    def __init__(self, lang: str):
        self.lang = lang
        self.errors: list = []
        self.warnings: list = []
        self.ledger: list = []

    def error(self, code: str, field: str, **values) -> None:
        self.errors.append({"code": code, "field": field, "message": message(code, self.lang, **values)})

    def warn(self, code: str, field: str, **values) -> None:
        self.warnings.append({"code": code, "field": field, "message": message(code, self.lang, **values)})


def weight(text: str) -> int:
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in text)


def clean(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return ""
    if isinstance(value, (int, float)):
        value = str(value)
    if not isinstance(value, str):
        return ""
    text = unicodedata.normalize("NFC", value)
    text = "".join(" " if ch in "\r\n\t" else ch for ch in text if ch >= " " or ch in "\r\n\t")
    text = re.sub(r"[\u200b-\u200f\u2060\ufeff]", "", text)
    return re.sub(r" {2,}", " ", text).strip()


def _text(report: Report, node: dict, key: str, field: str, limit_key: str, required: bool = False) -> str:
    raw = node.get(key) if isinstance(node, dict) else None
    if raw is not None and not isinstance(raw, (str, int, float)) or isinstance(raw, bool):
        report.error("FIELD_TYPE", field, expected=EXPECTED_WORDS["text"][report.lang])
        return ""
    text = clean(raw)
    if not text:
        if required:
            report.error("FIELD_REQUIRED", field)
        return ""
    limit = LIMITS[limit_key]
    have = weight(text)
    if have > limit:
        report.error("TEXT_TOO_LONG", field, have=have, limit=limit)
    return text


def walk_strings(node, root=""):
    if isinstance(node, dict):
        for key, value in node.items():
            yield from walk_strings(value, "%s.%s" % (root, key) if root else str(key))
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from walk_strings(value, "%s[%d]" % (root, index))
    elif isinstance(node, str):
        yield root, node


def _find_term(text_low: str, terms):
    for term in terms:
        if term.isascii() and term.replace(" ", "").replace("-", "").replace(".", "").replace("#", "").isalnum():
            if re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", text_low):
                return term
        elif term in text_low:
            return term
    return None


def _scan_wording(report: Report, brief: dict, style: str, claims_mode: str) -> dict:
    rights = brief.get("rights") if isinstance(brief.get("rights"), dict) else {}
    licensed_raw = rights.get("licensed_terms") if isinstance(rights.get("licensed_terms"), list) else []
    licensed = {unicodedata.normalize("NFKC", clean(t)).lower() for t in licensed_raw if clean(t)}
    seen = {"third_party": [], "licensed": [], "claims": [], "holiday_names": []}
    if brief.get("auto_publish") is True or brief.get("manual_publish_only") is False:
        report.error("AUTO_PUBLISH", "auto_publish")
    for path, raw in walk_strings(brief):
        if path.startswith("rights."):
            continue
        low = unicodedata.normalize("NFKC", raw).lower()
        if FLAG_EMOJI.search(raw):
            report.error("NATIONAL_SYMBOL", path, term="flag emoji")
        term = _find_term(low, NATIONAL_SYMBOL_TERMS)
        if term:
            report.error("NATIONAL_SYMBOL", path, term=term)
        term = _find_term(low, AUTOMATION_TERMS)
        if term:
            report.error("AUTO_PUBLISH", path)
        term = _find_term(low, THIRD_PARTY_TERMS)
        if term:
            if term in licensed:
                if term not in seen["licensed"]:
                    seen["licensed"].append(term)
                    report.warn("LICENSED_TERM_NOTICE", path, term=term)
            else:
                seen["third_party"].append(term)
                report.error("THIRD_PARTY_IP", path, term=term)
        term = _find_term(low, ABSOLUTE_CLAIMS)
        if term:
            seen["claims"].append(term)
            if claims_mode == "warn":
                report.warn("ABSOLUTE_CLAIM", path, term=term)
            else:
                report.error("ABSOLUTE_CLAIM", path, term=term)
        if style == "neutral":
            term = _find_term(low + " ", [t.strip(" .,!") for t in DEVOTIONAL_TERMS])
            if term:
                report.error("NEUTRAL_DEVOTIONAL_TERM", path, term=term)
            else:
                name = next((t for t in HOLIDAY_NAME_TERMS if t in low), None)
                if name and name not in seen["holiday_names"]:
                    seen["holiday_names"].append(name)
                    report.warn("NEUTRAL_HOLIDAY_NAME", path, term=name)
    return seen


def parse_day(report: Report, raw, field: str, year: int):
    text = clean(raw)
    match = ISO_DATE.fullmatch(text)
    if not match:
        report.error("DATE_INVALID", field, value=text or "?")
        return None
    try:
        day = date(int(match[1]), int(match[2]), int(match[3]))
    except ValueError:
        report.error("DATE_INVALID", field, value=text)
        return None
    if year and not (date(year, 11, 1) <= day <= date(year + 1, 1, 31)):
        report.error("YEAR_MISMATCH", field, value=text, year=year, next=year + 1)
        return None
    return day


def show_day(day: date, lang: str, weekday: bool = True) -> str:
    wd = WEEKDAYS[lang][day.weekday()]
    if lang == "en":
        core = "%s %d" % (MONTHS_EN[day.month - 1], day.day)
        return "%s, %s" % (wd, core) if weekday else core
    if lang == "zh":
        core = "%d月%d日" % (day.month, day.day)
        return "%s %s" % (core, wd) if weekday else core
    if lang == "ja":
        core = "%d月%d日" % (day.month, day.day)
        return "%s(%s)" % (core, wd) if weekday else core
    core = "%d월 %d일" % (day.month, day.day)
    return "%s(%s)" % (core, wd) if weekday else core


def show_range(first: date, last: date, lang: str) -> str:
    if first == last:
        return show_day(first, lang)
    if first.month == last.month and first.year == last.year:
        if lang == "en":
            return "%s %d%s%d" % (MONTHS_EN[first.month - 1], first.day, EN_DASH, last.day)
        if lang == "zh":
            return "%d月%d日%s%d日" % (first.month, first.day, EN_DASH, last.day)
        if lang == "ja":
            return "%d月%d日\u301c%d日" % (first.month, first.day, last.day)
        return "%d월 %d일%s%d일" % (first.month, first.day, EN_DASH, last.day)
    joiner = "\u301c" if lang == "ja" else " %s " % EN_DASH
    return show_day(first, lang, False) + joiner + show_day(last, lang, False)


def show_clock(text: str, lang: str, twelve: bool) -> str:
    hour, minute = int(text[:2]), int(text[3:])
    if not twelve:
        return "%d:%02d" % (hour, minute)
    half = "am" if hour < 12 else "pm"
    base = hour % 12 or 12
    return ("%d%s" % (base, half)) if minute == 0 else ("%d:%02d%s" % (base, minute, half))


def _weekday_index(text: str):
    low = unicodedata.normalize("NFKC", clean(text)).lower().strip(" .()（）")
    for index, names in enumerate(WEEKDAY_ALIASES):
        if low in names:
            return index
    return None


def _check_weekday(report: Report, day, stated, field: str) -> None:
    if day is None or not clean(stated):
        return
    index = _weekday_index(stated)
    if index is None or index != day.weekday():
        report.error("WEEKDAY_MISMATCH", field, value=day.isoformat(),
                     actual=WEEKDAYS[report.lang][day.weekday()], stated=clean(stated))


def parse_price(report: Report, raw, field: str, places: int):
    if isinstance(raw, bool) or raw is None:
        report.error("PRICE_INVALID", field, value="?")
        return None
    text = clean(raw).replace(",", "")
    if not PRICE.fullmatch(text):
        report.error("PRICE_INVALID", field, value=clean(raw) or "?")
        return None
    try:
        value = Decimal(text)
    except InvalidOperation:
        report.error("PRICE_INVALID", field, value=text)
        return None
    if value <= 0 or (places == 0 and value != value.to_integral_value()):
        report.error("PRICE_INVALID", field, value=text)
        return None
    return value


def show_price(value: Decimal, currency: str) -> str:
    symbol, places = CURRENCIES[currency]
    if value == value.to_integral_value():
        body = "{:,}".format(int(value))
    else:
        body = "{:,.2f}".format(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if places else "{:,}".format(int(value))
    return symbol + body


def parse_percent(report: Report, raw, field: str):
    if isinstance(raw, bool):
        report.error("PERCENT_INVALID", field)
        return None
    text = clean(raw).rstrip("%")
    if not re.fullmatch(r"\d{1,2}(?:\.\d)?", text):
        report.error("PERCENT_INVALID", field)
        return None
    value = Decimal(text)
    if value < 1 or value > 90:
        report.error("PERCENT_INVALID", field)
        return None
    return value


def show_percent(value: Decimal) -> str:
    return str(int(value)) if value == value.to_integral_value() else str(value.normalize())


def show_fold(value: Decimal) -> str:
    fold = (Decimal(100) - value) / Decimal(10)
    text = format(fold.normalize(), "f")
    return text


def off_text(lang: str, pct: Decimal) -> str:
    return label(lang, "off").replace("{pct}", show_percent(pct)).replace("{fold}", show_fold(pct))


def _order(report: Report, days: dict, earlier: str, later: str, root: str) -> None:
    a, b = days.get(earlier), days.get(later)
    if a and b and b < a:
        report.error("DATE_ORDER", "%s.%s" % (root, later),
                     later=FIELD_WORDS[later][report.lang], later_value=b.isoformat(),
                     earlier=FIELD_WORDS[earlier][report.lang], earlier_value=a.isoformat())


def _campaign(report: Report, brief: dict, lang: str, year: int, twelve: bool) -> dict:
    node = brief.get("campaign")
    if not isinstance(node, dict):
        report.error("FIELD_REQUIRED", "campaign")
        return {}
    ctype = clean(node.get("type")).lower() or "preorder"
    if ctype not in CAMPAIGN_TYPES:
        report.error("INVALID_OPTION", "campaign.type", value=ctype, allowed=", ".join(CAMPAIGN_TYPES))
        return {}
    currency = clean(node.get("currency")).upper() or "USD"
    if currency not in CURRENCIES:
        report.error("CURRENCY_UNSUPPORTED", "campaign.currency", value=currency, allowed=", ".join(sorted(CURRENCIES)))
        currency = "USD"
    places = CURRENCIES[currency][1]
    out = {
        "type": ctype,
        "currency": currency,
        "eyebrow": "%s \u00b7 %d" % (label(lang, "type." + ctype), year) if year else label(lang, "type." + ctype),
        "headline": _text(report, node, "headline", "campaign.headline", "campaign.headline", True),
        "subline": _text(report, node, "subline", "campaign.subline", "campaign.subline"),
        "list_title": _text(report, node, "list_title", "campaign.list_title", "campaign.list_title") or label(lang, "list." + ctype),
        "cta": _text(report, node, "cta", "campaign.cta", "campaign.cta"),
        "fine": _text(report, node, "fine_print", "campaign.fine_print", "campaign.fine_print"),
        "tz": _text(report, node, "timezone", "campaign.timezone", "campaign.timezone"),
        "rows": [], "facts": [], "offer": None, "key": None,
    }

    dates_node = node.get("dates") if isinstance(node.get("dates"), dict) else {}
    stated = node.get("stated_weekdays") if isinstance(node.get("stated_weekdays"), dict) else {}
    days = {}
    for key in ("order_open", "order_by", "pickup_from", "pickup_to", "valid_from", "valid_to"):
        if dates_node.get(key) not in (None, ""):
            days[key] = parse_day(report, dates_node.get(key), "campaign.dates." + key, year)
            _check_weekday(report, days[key], stated.get(key), "campaign.stated_weekdays." + key)
            if days[key]:
                report.ledger.append({"field": "campaign.dates." + key, "input": days[key].isoformat(),
                                      "shown": show_day(days[key], lang), "check": "calendar date; weekday computed"})
    for earlier, later in (("order_open", "order_by"), ("order_by", "pickup_from"), ("order_by", "pickup_to"),
                           ("pickup_from", "pickup_to"), ("valid_from", "valid_to")):
        _order(report, days, earlier, later, "campaign.dates")

    offer_pct = None
    offer_node = node.get("offer") if isinstance(node.get("offer"), dict) else None
    if offer_node is not None:
        offer_label = _text(report, offer_node, "label", "campaign.offer.label", "offer.label")
        code = _text(report, offer_node, "code", "campaign.offer.code", "offer.code")
        if offer_node.get("percent_off") not in (None, ""):
            offer_pct = parse_percent(report, offer_node.get("percent_off"), "campaign.offer.percent_off")
        if offer_pct is None and not offer_label:
            report.error("FIELD_REQUIRED", "campaign.offer.percent_off")
        big = off_text(lang, offer_pct) if offer_pct is not None else offer_label
        out["offer"] = {"big": big, "text": offer_label if offer_pct is not None else "", "code": code,
                        "percent": show_percent(offer_pct) if offer_pct is not None else ""}
        if offer_pct is not None:
            report.ledger.append({"field": "campaign.offer.percent_off", "input": show_percent(offer_pct) + "%",
                                  "shown": big, "check": "1 to 90 percent"})
    applies = bool(offer_node.get("applies_to_items")) if offer_node else False

    items = node.get("items") if node.get("items") is not None else []
    if not isinstance(items, list):
        report.error("FIELD_TYPE", "campaign.items", expected=EXPECTED_WORDS["list"][lang])
        items = []
    if len(items) > MAX_ITEMS:
        report.error("TOO_MANY", "campaign.items", have=len(items), limit=MAX_ITEMS)
        items = items[:MAX_ITEMS]
    item_rows = []
    for index, item in enumerate(items):
        field = "campaign.items[%d]" % index
        if not isinstance(item, dict):
            report.error("FIELD_TYPE", field, expected=EXPECTED_WORDS["object"][lang])
            continue
        row = {"kind": "item", "name": _text(report, item, "name", field + ".name", "item.name", True),
               "note": _text(report, item, "note", field + ".note", "item.note"), "right": "", "strike": ""}
        price = was = None
        if item.get("price") not in (None, ""):
            price = parse_price(report, item.get("price"), field + ".price", places)
        if item.get("was_price") not in (None, ""):
            was = parse_price(report, item.get("was_price"), field + ".was_price", places)
        if price is not None:
            row["right"] = show_price(price, currency)
            entry = {"field": field + ".price", "input": clean(item.get("price")), "shown": row["right"], "check": "positive amount"}
            if was is not None:
                if was <= price:
                    report.error("PRICE_ORDER", field + ".was_price", was=show_price(was, currency), price=row["right"])
                else:
                    row["strike"] = show_price(was, currency)
                    pct = None
                    if item.get("percent_off") not in (None, ""):
                        pct = parse_percent(report, item.get("percent_off"), field + ".percent_off")
                    elif applies and offer_pct is not None:
                        pct = offer_pct
                    if pct is not None:
                        quantum = Decimal(1) if places == 0 else Decimal("0.01")
                        expected = (was * (Decimal(100) - pct) / Decimal(100)).quantize(quantum, rounding=ROUND_HALF_UP)
                        if expected != price.quantize(quantum, rounding=ROUND_HALF_UP):
                            report.error("PRICE_MISMATCH", field + ".price", pct=show_percent(pct),
                                         was=row["strike"], expected=show_price(expected, currency), price=row["right"])
                        entry["check"] = "%s x (100 - %s)%% = %s" % (row["strike"], show_percent(pct), show_price(expected, currency))
                    else:
                        entry["check"] = "earlier price %s is higher" % row["strike"]
            report.ledger.append(entry)
        item_rows.append(row)

    hours = node.get("hours") if node.get("hours") is not None else []
    if not isinstance(hours, list):
        report.error("FIELD_TYPE", "campaign.hours", expected=EXPECTED_WORDS["list"][lang])
        hours = []
    if len(hours) > MAX_HOURS:
        report.error("TOO_MANY", "campaign.hours", have=len(hours), limit=MAX_HOURS)
        hours = hours[:MAX_HOURS]
    hour_rows, hour_days = [], []
    previous_end = None
    for index, entry in enumerate(hours):
        field = "campaign.hours[%d]" % index
        if not isinstance(entry, dict):
            report.error("FIELD_TYPE", field, expected=EXPECTED_WORDS["object"][lang])
            continue
        first = parse_day(report, entry.get("date"), field + ".date", year)
        last = first
        if entry.get("date_to") not in (None, ""):
            last = parse_day(report, entry.get("date_to"), field + ".date_to", year)
            if first and last and last < first:
                report.error("DATE_INVALID", field + ".date_to", value=clean(entry.get("date_to")))
                last = first
        _check_weekday(report, first, entry.get("weekday"), field + ".weekday")
        closed = entry.get("closed") is True
        time_text = label(lang, "closed")
        if not closed:
            op, cl = clean(entry.get("open")), clean(entry.get("close"))
            if not CLOCK.fullmatch(op) or not CLOCK.fullmatch(cl) or op >= cl:
                report.error("HOURS_INVALID", field)
            else:
                time_text = show_clock(op, lang, twelve) + EN_DASH + show_clock(cl, lang, twelve)
        if first and last:
            if previous_end and first <= previous_end:
                report.error("DATE_ORDER", field + ".date", later=first.isoformat(), later_value=first.isoformat(),
                             earlier=previous_end.isoformat(), earlier_value=previous_end.isoformat())
            previous_end = last
            hour_days += [first, last]
            day_text = show_range(first, last, lang)
            hour_rows.append({"kind": "hours", "name": day_text,
                              "note": _text(report, entry, "label", field + ".label", "hours.label"),
                              "right": time_text, "strike": "", "closed": closed})
            report.ledger.append({"field": field, "input": first.isoformat() + ("/" + last.isoformat() if last != first else ""),
                                  "shown": day_text + " " + time_text, "check": "calendar date; open before close"})

    if ctype == "preorder":
        if not days.get("order_by"):
            if "order_by" not in days:
                report.error("FIELD_REQUIRED", "campaign.dates.order_by")
        else:
            out["key"] = {"label": label(lang, "order_by"), "value": show_day(days["order_by"], lang)}
        if not item_rows and not report.errors:
            report.error("FIELD_REQUIRED", "campaign.items")
        out["rows"] = item_rows
    elif ctype == "hours":
        if not hour_rows:
            if not hours:
                report.error("FIELD_REQUIRED", "campaign.hours")
        else:
            out["key"] = {"label": label(lang, "hours.range"), "value": show_range(min(hour_days), max(hour_days), lang)}
        out["rows"] = hour_rows
    else:
        if out["offer"] is None:
            report.error("FIELD_REQUIRED", "campaign.offer")
        if not days.get("valid_to"):
            if "valid_to" not in days:
                report.error("FIELD_REQUIRED", "campaign.dates.valid_to")
        elif days.get("valid_from"):
            out["key"] = {"label": label(lang, "valid"), "value": show_range(days["valid_from"], days["valid_to"], lang)}
        else:
            out["key"] = {"label": label(lang, "through"), "value": show_day(days["valid_to"], lang)}
        out["rows"] = item_rows

    facts = []
    if ctype != "preorder" and days.get("order_by"):
        facts.append({"label": label(lang, "order_by"), "value": show_day(days["order_by"], lang)})
    if days.get("pickup_from") or days.get("pickup_to"):
        first = days.get("pickup_from") or days.get("pickup_to")
        last = days.get("pickup_to") or first
        facts.append({"label": label(lang, "pickup"), "value": show_range(first, last, lang)})
    if ctype == "preorder" and days.get("order_open"):
        facts.append({"label": label(lang, "open"), "value": show_day(days["order_open"], lang)})
    if ctype != "offer" and out["offer"]:
        facts.append({"label": out["offer"]["big"], "value": (label(lang, "code") + " " + out["offer"]["code"]) if out["offer"]["code"] else out["offer"]["text"]})
    if ctype != "hours" and hour_rows:
        facts.append({"label": hour_rows[0]["name"], "value": hour_rows[0]["right"]})
    out["facts"] = [f for f in facts if f["value"]][:3]
    out["all_hours"] = hour_rows
    out["all_items"] = item_rows
    out["tz_text"] = label(lang, "tz").replace("{tz}", out["tz"]) if out["tz"] and (hour_rows) else ""
    return out


def _greeting(report: Report, brief: dict, lang: str, style: str, brand_name: str) -> dict:
    node = brief.get("greeting") if isinstance(brief.get("greeting"), dict) else {}
    default_head, default_message = GREETINGS[style][lang]
    headline = _text(report, node, "headline", "greeting.headline", "greeting.headline")
    text = _text(report, node, "message", "greeting.message", "greeting.message")
    signoff = _text(report, node, "signoff", "greeting.signoff", "greeting.signoff")
    return {
        "headline": headline or default_head,
        "headline_source": "brief" if headline else "built-in",
        "message": text or default_message,
        "message_source": "brief" if text else "built-in",
        "signoff": signoff or label(lang, "from_us").replace("{brand}", brand_name),
        "note": _text(report, node, "note", "greeting.note", "greeting.note"),
    }


def validate(brief: dict, lang: str, kinds: tuple, style: str, claims_mode: str) -> dict:
    report = Report(lang)
    seen = _scan_wording(report, brief, style, claims_mode)

    brand_node = brief.get("brand") if isinstance(brief.get("brand"), dict) else {}
    brand = {
        "name": _text(report, brand_node, "name", "brand.name", "brand.name", True),
        "tagline": _text(report, brand_node, "tagline", "brand.tagline", "brand.tagline"),
        "handle": _text(report, brand_node, "handle", "brand.handle", "brand.handle"),
    }

    year = brief.get("year")
    if isinstance(year, bool) or not isinstance(year, int) or not (2000 <= year <= 2100):
        report.error("YEAR_REQUIRED", "year")
        year = 0

    confirm = brief.get("confirm") if isinstance(brief.get("confirm"), dict) else {}
    if confirm.get("facts_checked") is not True:
        report.error("FACTS_NOT_CONFIRMED", "confirm.facts_checked")

    time_format = clean(brief.get("time_format")).lower()
    twelve = time_format == "12h" or (time_format != "24h" and lang == "en")

    tags_raw = brief.get("hashtags") if isinstance(brief.get("hashtags"), list) else []
    tags = []
    for index, raw in enumerate(tags_raw[:MAX_HASHTAGS]):
        tag = re.sub(r"[\s#]+", "", clean(raw))
        if tag and weight(tag) <= LIMITS["hashtag"]:
            tags.append(tag)
        elif tag:
            report.error("TEXT_TOO_LONG", "hashtags[%d]" % index, have=weight(tag), limit=LIMITS["hashtag"])
    if len(tags_raw) > MAX_HASHTAGS:
        report.error("TOO_MANY", "hashtags", have=len(tags_raw), limit=MAX_HASHTAGS)
    for tag in DEFAULT_TAGS[style][lang]:
        if tag not in tags and len(tags) < MAX_HASHTAGS:
            tags.append(tag)

    data = {"lang": lang, "brand": brand, "year": year, "style": style, "hashtags": tags,
            "campaign": None, "greeting": None}
    if "campaign" in kinds:
        data["campaign"] = _campaign(report, brief, lang, year, twelve)
    if "greeting" in kinds:
        data["greeting"] = _greeting(report, brief, lang, style, brand["name"])

    audit = {
        "status": "BLOCKED" if report.errors else "PASS",
        "year": year,
        "greeting_style": style,
        "claims_mode": claims_mode,
        "facts_checked_by_user": confirm.get("facts_checked") is True,
        "manual_publish_only": True,
        "third_party_terms": seen["third_party"],
        "licensed_terms": seen["licensed"],
        "absolute_claims": seen["claims"],
        "ledger": report.ledger,
    }
    return {"ok": not report.errors, "errors": report.errors, "warnings": report.warnings, "data": data, "audit": audit}
