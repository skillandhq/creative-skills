"""Brief validation and exact Decimal figure checks for the Year-in-Data Poster.

Every figure printed on the poster is either copied from the brief digit for digit or recomputed
here with decimal.Decimal. Stated totals, shares and year-on-year changes must agree with the
recomputed values, otherwise the poster is blocked.
"""

from __future__ import annotations

from datetime import date
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal, InvalidOperation
import re

from .guards import clean_text, error, has_claim, is_unsafe, visual_len, walk_strings, warning
from .tokens import MONTHS, format_date, format_day, label

_NUMBER = re.compile(r"^-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?$")
_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_TOKEN = re.compile(r"\d[\d,]*(?:\.\d+)?")
MINUS = "\u2212"

LIMITS = {
    "org.name": 40, "org.tagline": 64, "title": 40, "subtitle": 150, "closing": 76,
    "source": 150, "basis": 180, "monthly.label": 44, "unit": 8, "prefix": 3,
    "stat.label": 30, "stat.note": 40, "module.title": 40, "breakdown.label": 26,
    "ranking.label": 34, "ranking.note": 30, "milestone.text": 76,
}


class Checker:
    """Collects errors, warnings and the data-check rows while reading the brief."""

    def __init__(self, lang: str):
        self.lang = lang
        self.errors: list[dict] = []
        self.warnings: list[dict] = []
        self.rows: list[dict] = []
        self.known: set[str] = set()

    def err(self, code: str, field: str, **kw) -> None:
        self.errors.append(error(code, field, self.lang, **kw))

    def warn(self, code: str, field: str, **kw) -> None:
        self.warnings.append(warning(code, field, self.lang, **kw))

    def row(self, module: str, item: str, printed: str, kind: str, basis: str, status: str = "ok") -> None:
        self.rows.append({"n": len(self.rows) + 1, "module": module, "item": item, "printed": printed,
                          "kind": kind, "basis": basis, "status": status})
        for token in _TOKEN.findall(printed):
            self.known.add(token.replace(",", ""))

    def text(self, raw, field: str, limit_key: str, required: bool = False) -> str:
        value = clean_text(raw)
        if not value:
            if required:
                self.err("FIELD_REQUIRED", field)
            return ""
        if is_unsafe(value):
            self.err("UNSAFE_TEXT", field)
            return ""
        limit = LIMITS[limit_key]
        got = visual_len(value)
        if got > limit:
            self.err("TEXT_TOO_LONG", field, got=got, limit=limit)
        return value

    def number(self, raw, field: str, required: bool = True, allow_negative: bool = False):
        """Return (Decimal, places) or None. Floats are read through their shortest repr."""
        if raw is None or raw == "":
            if required:
                self.err("FIELD_REQUIRED", field)
            return None
        if isinstance(raw, bool):
            self.err("NUMBER_FORMAT", field)
            return None
        if isinstance(raw, int):
            text = str(raw)
        elif isinstance(raw, float):
            text = repr(raw)
            if text.endswith(".0"):
                text = text[:-2]
        else:
            text = clean_text(raw)
        if not _NUMBER.match(text) or len(text.replace(",", "").split(".")[0].lstrip("-")) > 12:
            self.err("NUMBER_FORMAT", field)
            return None
        try:
            value = Decimal(text.replace(",", ""))
        except InvalidOperation:
            self.err("NUMBER_FORMAT", field)
            return None
        if value < 0 and not allow_negative:
            self.err("NUMBER_NEGATIVE", field)
            return None
        places = len(text.split(".")[1]) if "." in text else 0
        return value, places

    def day(self, raw, field: str, required: bool = True):
        text = clean_text(raw)
        if not text:
            if required:
                self.err("FIELD_REQUIRED", field)
            return None
        if not _ISO.match(text):
            self.err("DATE_FORMAT", field)
            return None
        try:
            return date.fromisoformat(text)
        except ValueError:
            self.err("DATE_FORMAT", field)
            return None


def fmt(value: Decimal, places: int = 0) -> str:
    """Grouped fixed-point text; never rounds away digits the brief supplied."""
    quantum = Decimal(1).scaleb(-places) if places else Decimal(1)
    return "{:,.{p}f}".format(value.quantize(quantum, rounding=ROUND_HALF_UP), p=places)


def fmt_total(value: Decimal, places: int) -> str:
    """Computed totals drop decimals that are all zero (4,647.00 prints as 4,647)."""
    return fmt(value, 0) if value == value.to_integral_value() else fmt(value, places)


def pct1(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def signed_pct(value: Decimal) -> str:
    q = pct1(value)
    if q > 0:
        return "+%s%%" % fmt(q, 1)
    if q < 0:
        return "%s%s%%" % (MINUS, fmt(-q, 1))
    return "0.0%"


def with_unit(text: str, prefix: str, unit: str) -> str:
    out = (prefix or "") + text
    return out + (" " + unit if unit else "")


def _places_of(value: Decimal) -> int:
    exp = value.as_tuple().exponent
    return -exp if isinstance(exp, int) and exp < 0 else 0


def nice_axis(peak: Decimal) -> tuple[Decimal, list[Decimal]]:
    """Zero-based axis: smallest 1/2/2.5/5 x 10^k step that covers `peak` in at most 5 intervals."""
    for k in range(-2, 14):
        for mant in ("1", "2", "2.5", "5"):
            if mant == "2.5" and k < 1:
                continue
            step = Decimal(mant).scaleb(k)
            count = int((peak / step).to_integral_value(rounding=ROUND_CEILING))
            if 1 <= count <= 5:
                return step * count, [step * i for i in range(count + 1)]
    return peak, [Decimal(0), peak]


def _change(chk: Checker, field: str, current: Decimal, prior_raw, stated_raw, places: int, module: str,
            item: str, prior_year: int):
    """Year-on-year change, recomputed. Returns a dict for the poster or None."""
    parsed = chk.number(prior_raw, field + ".prior", required=False)
    if parsed is None:
        if stated_raw not in (None, ""):
            chk.err("FIELD_REQUIRED", field + ".prior")
        return None
    prior, prior_places = parsed
    if prior <= 0:
        chk.err("PRIOR_INVALID", field + ".prior")
        return None
    exact = (current - prior) / prior * 100
    shown = pct1(exact)
    status = "computed"
    if stated_raw not in (None, ""):
        stated = chk.number(stated_raw, field + ".stated_change_pct", allow_negative=True)
        if stated is not None:
            quantum = Decimal(1).scaleb(-stated[1]) if stated[1] else Decimal(1)
            recomputed = exact.quantize(quantum, rounding=ROUND_HALF_UP)
            if recomputed != stated[0]:
                chk.err("CHANGE_MISMATCH", field + ".stated_change_pct", stated=str(stated[0]),
                        computed=str(recomputed if stated[1] else shown), current=fmt(current, places), prior=fmt(prior, prior_places))
                return None
            status = "matches stated"
    text = signed_pct(exact)
    chk.row(module, item + " / change vs %d" % prior_year, text, "computed",
            "(%s - %s) / %s x 100 = %s%%, rounded half-up to 0.1" % (
                fmt(current, places), fmt(prior, prior_places), fmt(prior, prior_places),
                str(exact.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))), status)
    chk.row(module, item + " / %d value" % prior_year, fmt(prior, prior_places), "source", "copied from brief")
    return {"text": text, "prior": fmt(prior, prior_places), "direction": (shown > 0) - (shown < 0)}


def validate_and_compute(brief: dict, lang: str) -> dict:
    chk = Checker(lang)

    # ---- unsafe text anywhere in the brief -------------------------------------------------
    for path, value in walk_strings(brief):
        if is_unsafe(clean_text(value)):
            chk.err("UNSAFE_TEXT", path)
    if chk.errors:
        return _blocked(chk)

    # ---- year, period, dates ---------------------------------------------------------------
    year_raw = brief.get("year")
    year = year_raw if type(year_raw) is int else (int(year_raw) if isinstance(year_raw, str) and re.fullmatch(r"\d{4}", year_raw.strip()) else None)
    if year is None or not 1990 <= year <= 2100:
        chk.err("YEAR_RANGE", "year")
        return _blocked(chk)
    period_in = brief.get("period") if isinstance(brief.get("period"), dict) else {}
    start = chk.day(period_in.get("start") or "%d-01-01" % year, "period.start")
    end = chk.day(period_in.get("end") or "%d-12-31" % year, "period.end")
    as_of = chk.day(brief.get("as_of"), "as_of")
    if start and end:
        if start > end:
            chk.err("PERIOD_ORDER", "period")
        elif start.year != year or end.year != year:
            chk.err("PERIOD_OUTSIDE_YEAR", "period", year=year)
        elif (start.month, start.day, end.month, end.day) != (1, 1, 12, 31):
            chk.warn("PARTIAL_PERIOD", "period")
        if as_of and end and as_of < end:
            chk.err("AS_OF_BEFORE_PERIOD_END", "as_of", as_of=as_of.isoformat(), end=end.isoformat())

    # ---- identity and copy -----------------------------------------------------------------
    org_in = brief.get("org") if isinstance(brief.get("org"), dict) else {}
    org_name = chk.text(org_in.get("name"), "org.name", "org.name", required=True)
    tagline = chk.text(org_in.get("tagline"), "org.tagline", "org.tagline")
    title = chk.text(brief.get("title"), "title", "title") or label("title", lang, year=year)
    subtitle = chk.text(brief.get("subtitle"), "subtitle", "subtitle")
    closing = chk.text(brief.get("closing"), "closing", "closing") or label("closing", lang, next=year + 1)
    source = chk.text(brief.get("source"), "source", "source")
    basis = chk.text(brief.get("basis"), "basis", "basis")
    if not source:
        chk.err("SOURCE_REQUIRED", "source")
    if not basis:
        chk.err("SOURCE_REQUIRED", "basis")
    demo = brief.get("demo_data") is True

    # ---- monthly series and headline total -------------------------------------------------
    monthly_in = brief.get("monthly") if isinstance(brief.get("monthly"), dict) else {}
    if not monthly_in:
        chk.err("FIELD_REQUIRED", "monthly")
    m_label = chk.text(monthly_in.get("label"), "monthly.label", "monthly.label", required=bool(monthly_in))
    m_unit = chk.text(monthly_in.get("unit"), "monthly.unit", "unit")
    m_prefix = chk.text(monthly_in.get("prefix"), "monthly.prefix", "prefix")
    for key in ("axis_min", "axis_start", "baseline"):
        raw = monthly_in.get(key)
        if raw not in (None, "", 0, "0") and not (isinstance(raw, float) and raw == 0):
            chk.err("AXIS_NOT_ZERO", "monthly." + key)
    if monthly_in.get("truncate_axis") is True:
        chk.err("AXIS_NOT_ZERO", "monthly.truncate_axis")
    raw_values = monthly_in.get("values")
    values: list[Decimal] = []
    places = 0
    if monthly_in:
        if not isinstance(raw_values, list) or len(raw_values) != 12:
            chk.err("MONTH_COUNT", "monthly.values", got=len(raw_values) if isinstance(raw_values, list) else 0)
        else:
            for i, raw in enumerate(raw_values):
                parsed = chk.number(raw, "monthly.values[%d]" % i)
                if parsed is not None:
                    values.append(parsed[0])
                    places = max(places, parsed[1])
    monthly = None
    prior_year = year - 1
    if len(values) == 12:
        total = sum(values, Decimal(0))
        if total <= 0:
            chk.err("SERIES_EMPTY", "monthly.values")
        else:
            for i, value in enumerate(values):
                chk.row("monthly", MONTHS["en"][i], fmt(value, places), "source", "copied from brief monthly.values[%d]" % i)
            stated_total = chk.number(monthly_in.get("stated_total"), "monthly.stated_total", required=False)
            status = "computed"
            if stated_total is not None:
                if stated_total[0] != total:
                    chk.err("TOTAL_MISMATCH", "monthly.stated_total", stated=fmt(stated_total[0], stated_total[1]),
                            computed=fmt(total, places))
                else:
                    status = "matches stated"
            chk.row("headline", "total", fmt_total(total, places), "computed", "sum of 12 monthly values", status)
            peak_idx = max(range(12), key=lambda i: (values[i], -i))
            chk.row("monthly", "peak month", "%s %s" % (MONTHS["en"][peak_idx], fmt(values[peak_idx], places)),
                    "computed", "largest monthly value (earliest month wins a tie)")
            average = total / 12
            chk.row("monthly", "monthly average", fmt(average, places), "computed",
                    "%s / 12 = %s, rounded half-up to %d decimal(s)" % (
                        fmt(total, places), str(average.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)), places))
            axis_max, ticks = nice_axis(max(values))
            tick_places = max(_places_of(t.normalize()) for t in ticks)
            chk.row("monthly", "axis", "0 to %s" % fmt(axis_max, tick_places), "computed",
                    "linear axis from 0; largest bar %s" % fmt(max(values), places))
            change = _change(chk, "monthly", total, monthly_in.get("prior_total", monthly_in.get("prior")),
                             monthly_in.get("stated_change_pct"), places, "headline", "total", prior_year)
            if change is None and monthly_in.get("prior_total", monthly_in.get("prior")) in (None, ""):
                chk.warn("NO_PRIOR_YEAR", "monthly.prior_total")
            shares = [pct1(v / total * 100) for v in values]
            monthly = {
                "label": m_label, "unit": m_unit, "prefix": m_prefix, "places": places,
                "values": values, "texts": [fmt(v, places) for v in values], "total": total,
                "total_text": fmt_total(total, places), "peak": peak_idx, "average": average,
                "average_text": fmt(average, places), "axis_max": axis_max,
                "ticks": [{"value": t, "text": fmt(t, tick_places)} for t in ticks],
                "change": change, "shares": [fmt(s, 1) + "%" for s in shares],
            }

    # ---- headline stats --------------------------------------------------------------------
    stats_in = brief.get("stats") if isinstance(brief.get("stats"), list) else []
    if not 2 <= len(stats_in) <= 4:
        chk.err("COUNT_RANGE", "stats", low=2, high=4, got=len(stats_in))
    stats = []
    for i, item in enumerate(stats_in[:4]):
        field = "stats[%d]" % i
        if not isinstance(item, dict):
            chk.err("FIELD_REQUIRED", field)
            continue
        s_label = chk.text(item.get("label"), field + ".label", "stat.label", required=True)
        s_unit = chk.text(item.get("unit"), field + ".unit", "unit")
        s_prefix = chk.text(item.get("prefix"), field + ".prefix", "prefix")
        s_note = chk.text(item.get("note"), field + ".note", "stat.note")
        parsed = chk.number(item.get("value"), field + ".value")
        if parsed is None:
            continue
        value, s_places = parsed
        chk.row("stats", s_label or field, with_unit(fmt(value, s_places), s_prefix, s_unit), "source",
                "copied from brief %s.value" % field)
        change = _change(chk, field, value, item.get("prior"), item.get("stated_change_pct"), s_places,
                         "stats", s_label or field, prior_year)
        stats.append({"label": s_label, "unit": s_unit, "prefix": s_prefix, "note": s_note,
                      "text": fmt(value, s_places), "change": change})

    # ---- breakdown (ring) ------------------------------------------------------------------
    bd_in = brief.get("breakdown") if isinstance(brief.get("breakdown"), dict) else {}
    bd_items_in = bd_in.get("items") if isinstance(bd_in.get("items"), list) else []
    breakdown = None
    if not bd_in:
        chk.err("FIELD_REQUIRED", "breakdown")
    else:
        bd_title = chk.text(bd_in.get("title"), "breakdown.title", "module.title", required=True)
        bd_unit = chk.text(bd_in.get("unit"), "breakdown.unit", "unit")
        if not 2 <= len(bd_items_in) <= 6:
            chk.err("COUNT_RANGE", "breakdown.items", low=2, high=6, got=len(bd_items_in))
        parsed_items = []
        bd_places = 0
        for i, item in enumerate(bd_items_in[:6]):
            field = "breakdown.items[%d]" % i
            if not isinstance(item, dict):
                chk.err("FIELD_REQUIRED", field)
                continue
            b_label = chk.text(item.get("label"), field + ".label", "breakdown.label", required=True)
            parsed = chk.number(item.get("value"), field + ".value")
            if parsed is None:
                continue
            bd_places = max(bd_places, parsed[1])
            parsed_items.append((field, b_label, parsed[0], item.get("stated_pct")))
        if len(parsed_items) == len(bd_items_in[:6]) and len(parsed_items) >= 2:
            bd_total = sum((p[2] for p in parsed_items), Decimal(0))
            if bd_total <= 0:
                chk.err("SERIES_EMPTY", "breakdown.items")
            else:
                stated_total = chk.number(bd_in.get("stated_total"), "breakdown.stated_total", required=False)
                status = "computed"
                if stated_total is not None:
                    if stated_total[0] != bd_total:
                        chk.err("TOTAL_MISMATCH", "breakdown.stated_total",
                                stated=fmt(stated_total[0], stated_total[1]), computed=fmt(bd_total, bd_places))
                    else:
                        status = "matches stated"
                chk.row("breakdown", "total", fmt_total(bd_total, bd_places), "computed", "sum of breakdown items", status)
                out_items = []
                rounded_sum = Decimal(0)
                for field, b_label, value, stated_raw in parsed_items:
                    exact = value / bd_total * 100
                    shown = pct1(exact)
                    rounded_sum += shown
                    status = "computed"
                    if stated_raw not in (None, ""):
                        stated = chk.number(stated_raw, field + ".stated_pct")
                        if stated is not None:
                            quantum = Decimal(1).scaleb(-stated[1]) if stated[1] else Decimal(1)
                            recomputed = exact.quantize(quantum, rounding=ROUND_HALF_UP)
                            if recomputed != stated[0]:
                                chk.err("SHARE_MISMATCH", field + ".stated_pct", stated=str(stated[0]),
                                        computed=str(recomputed if stated[1] else shown), value=fmt(value, bd_places),
                                        total=fmt(bd_total, bd_places))
                            else:
                                status = "matches stated"
                    chk.row("breakdown", b_label or field, fmt(value, bd_places), "source",
                            "copied from brief %s.value" % field)
                    chk.row("breakdown", (b_label or field) + " / share", fmt(shown, 1) + "%", "computed",
                            "%s / %s x 100 = %s%%, rounded half-up to 0.1" % (
                                fmt(value, bd_places), fmt(bd_total, bd_places),
                                str(exact.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))), status)
                    out_items.append({"label": b_label, "text": fmt(value, bd_places),
                                      "pct": fmt(shown, 1) + "%", "fraction": value / bd_total})
                note = ""
                if rounded_sum != Decimal("100.0"):
                    note = label("rounding", lang, sum=fmt(rounded_sum, 1))
                    chk.warn("SHARE_ROUNDING", "breakdown.items", sum=fmt(rounded_sum, 1))
                chk.row("breakdown", "rounded shares add up to", fmt(rounded_sum, 1) + "%", "computed",
                        "sum of the printed shares", "ok" if not note else "rounding note printed")
                breakdown = {"title": bd_title, "unit": bd_unit, "total_text": fmt_total(bd_total, bd_places),
                             "items": out_items, "note": note}

    # ---- ranking ---------------------------------------------------------------------------
    rk_in = brief.get("ranking") if isinstance(brief.get("ranking"), dict) else {}
    rk_items_in = rk_in.get("items") if isinstance(rk_in.get("items"), list) else []
    ranking = None
    if not rk_in:
        chk.err("FIELD_REQUIRED", "ranking")
    else:
        rk_title = chk.text(rk_in.get("title"), "ranking.title", "module.title", required=True)
        rk_unit = chk.text(rk_in.get("unit"), "ranking.unit", "unit")
        for key in ("axis_min", "axis_start", "baseline"):
            raw = rk_in.get(key)
            if raw not in (None, "", 0, "0") and not (isinstance(raw, float) and raw == 0):
                chk.err("AXIS_NOT_ZERO", "ranking." + key)
        if not 3 <= len(rk_items_in) <= 5:
            chk.err("COUNT_RANGE", "ranking.items", low=3, high=5, got=len(rk_items_in))
        parsed_items = []
        rk_places = 0
        for i, item in enumerate(rk_items_in[:5]):
            field = "ranking.items[%d]" % i
            if not isinstance(item, dict):
                chk.err("FIELD_REQUIRED", field)
                continue
            r_label = chk.text(item.get("label"), field + ".label", "ranking.label", required=True)
            r_note = chk.text(item.get("note"), field + ".note", "ranking.note")
            parsed = chk.number(item.get("value"), field + ".value")
            if parsed is None:
                continue
            rk_places = max(rk_places, parsed[1])
            parsed_items.append((i, r_label, r_note, parsed[0], field))
        if len(parsed_items) == len(rk_items_in[:5]) and len(parsed_items) >= 3:
            ordered = sorted(parsed_items, key=lambda p: (-p[3], p[0]))
            if [p[0] for p in ordered] != [p[0] for p in parsed_items]:
                chk.warn("RANKING_REORDERED", "ranking.items")
            top = ordered[0][3]
            if top <= 0:
                chk.err("SERIES_EMPTY", "ranking.items")
            else:
                out_items = []
                rank = 0
                previous = None
                tie = False
                for pos, (_, r_label, r_note, value, field) in enumerate(ordered):
                    if previous is not None and value == previous:
                        tie = True
                    else:
                        rank = pos + 1
                    previous = value
                    chk.row("ranking", "#%d %s" % (rank, r_label or field), fmt(value, rk_places), "source",
                            "copied from brief %s.value; bar length %s / %s of full width, from 0" % (
                                field, fmt(value, rk_places), fmt(top, rk_places)))
                    out_items.append({"rank": rank, "label": r_label, "note": r_note,
                                      "text": fmt(value, rk_places), "fraction": value / top})
                if tie:
                    chk.warn("RANKING_TIE", "ranking.items")
                ranking = {"title": rk_title, "unit": rk_unit, "items": out_items}

    # ---- milestones ------------------------------------------------------------------------
    ms_in = brief.get("milestones") if isinstance(brief.get("milestones"), list) else []
    if not 3 <= len(ms_in) <= 5:
        chk.err("COUNT_RANGE", "milestones", low=3, high=5, got=len(ms_in))
    milestones = []
    for i, item in enumerate(ms_in[:5]):
        field = "milestones[%d]" % i
        if not isinstance(item, dict):
            chk.err("FIELD_REQUIRED", field)
            continue
        m_text = chk.text(item.get("text"), field + ".text", "milestone.text", required=True)
        when = chk.day(item.get("date"), field + ".date")
        if when is None:
            continue
        if start and end and not start <= when <= end:
            chk.err("MILESTONE_OUTSIDE_PERIOD", field + ".date", date=when.isoformat(),
                    start=start.isoformat(), end=end.isoformat())
            continue
        milestones.append((when, i, m_text))
    ordered_ms = sorted(milestones, key=lambda m: (m[0], m[1]))
    if [m[1] for m in ordered_ms] != [m[1] for m in milestones]:
        chk.warn("MILESTONES_REORDERED", "milestones")
    days_in_year = (date(year, 12, 31) - date(year, 1, 1)).days + 1
    ms_out = []
    for when, i, m_text in ordered_ms:
        day_of_year = (when - date(year, 1, 1)).days + 1
        chk.row("milestones", when.isoformat(), format_day(when.month, when.day, "en"), "source",
                "date inside period; ruler position day %d of %d" % (day_of_year, days_in_year))
        ms_out.append({"date_text": format_day(when.month, when.day, lang), "text": m_text,
                       "position": (day_of_year - 0.5) / days_in_year, "month": when.month, "day": when.day})

    if chk.errors:
        return _blocked(chk)

    # ---- free-text numbers and claims (advisory) -------------------------------------------
    chk.known.update({str(year), str(year - 1), str(year + 1)})
    free = [("title", title), ("subtitle", subtitle), ("closing", closing), ("org.tagline", tagline)]
    free += [("stats[%d].note" % i, s["note"]) for i, s in enumerate(stats)]
    free += [("ranking.items[%d].note" % i, r["note"]) for i, r in enumerate(ranking["items"])]
    free += [("milestones[%d].text" % i, m["text"]) for i, m in enumerate(ms_out)]
    unverified_fields = []
    unverified = 0
    for field, text in free:
        if not text:
            continue
        if has_claim(text):
            chk.warn("CLAIM_REVIEW", field)
        for token in _TOKEN.findall(text):
            canon = token.replace(",", "")
            if canon in chk.known or (canon.isdigit() and int(canon) < 10):
                continue
            unverified += 1
            if field not in unverified_fields:
                unverified_fields.append(field)
            chk.row("free text", field, token, "free text", "not derived from the checked figures", "check by hand")
    if unverified:
        chk.warn("FREE_TEXT_NUMBERS", "free text", count=unverified, fields=", ".join(unverified_fields[:6]))
    chk.warn("DATES_REVIEW", "year")

    full_year = (start.month, start.day, end.month, end.day) == (1, 1, 12, 31)
    if lang == "en":
        period_text = "%s \u2013 %s" % (format_day(start.month, start.day, lang), format_date(year, end.month, end.day, lang))
    else:
        period_text = "%s \u2013 %s" % (format_date(year, start.month, start.day, lang), format_day(end.month, end.day, lang))
    data = {
        "year": year, "prior_year": prior_year, "next_year": year + 1,
        "org": {"name": org_name, "tagline": tagline},
        "title": title, "subtitle": subtitle, "closing": closing,
        "source": source, "basis": basis, "demo": demo,
        "period_text": period_text, "full_year": full_year,
        "as_of_text": format_date(as_of.year, as_of.month, as_of.day, lang),
        "monthly": monthly, "stats": stats, "breakdown": breakdown, "ranking": ranking,
        "milestones": ms_out,
    }
    audit = {
        "status": "PASS",
        "year": year,
        "period": {"start": start.isoformat(), "end": end.isoformat(), "full_calendar_year": full_year},
        "as_of": as_of.isoformat(),
        "rows_checked": len(chk.rows),
        "rows_needing_manual_check": sum(1 for r in chk.rows if r["status"] == "check by hand"),
        "axes": {"monthly": "linear from 0 to %s" % monthly["ticks"][-1]["text"],
                 "ranking": "bars from 0; longest bar = largest value",
                 "ring": "segment angle = value / total"},
        "source_stated": True,
        "basis_stated": True,
        "rounding": "ROUND_HALF_UP to 0.1 percentage point; source figures are never rounded",
    }
    return {"ok": True, "data": data, "audit": audit, "rows": chk.rows, "errors": [], "warnings": chk.warnings}


def _blocked(chk: Checker) -> dict:
    return {"ok": False, "data": None,
            "audit": {"status": "BLOCKED", "rows_checked": len(chk.rows), "blocked_by": [e["code"] for e in chk.errors]},
            "rows": chk.rows, "errors": chk.errors, "warnings": chk.warnings}
