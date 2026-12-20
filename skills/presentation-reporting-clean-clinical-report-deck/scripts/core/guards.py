"""Brief validation and hard guards: structure, exact number checks, date order and number tracing.

validate(payload) returns (model, errors, audit_parts). A non-empty error list blocks the deck.
"""

from __future__ import annotations

import datetime
from decimal import Decimal
import re

from . import i18n
from .numbers import (
    FactSet, HUNDRED, derive_kpi, fmt_signed, fmt_value, group, number_tokens, parse_decimal, places_of,
    plain_str, quant, signed,
)
from .tokens import VALID_ASPECTS, VALID_MOODS

_UNSAFE = re.compile(
    r"[<>]|javascript\s*:|\bon[a-z]+\s*=|\bdata\s*:|\burl\s*\(|@import|\b(?:src|href|srcset|xmlns|action|poster|ping)\s*=|\\[0-9a-fA-F]",
    re.IGNORECASE,
)
_CONTROL = re.compile(r"[\u0000-\u0008\u000b-\u001f\u007f\u200b-\u200f\u2028-\u202e\u2060\ufeff]")
_DATE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
CHART_TYPES = ("line", "column", "bar")
SEVERITIES = ("high", "medium", "low")
BASES = ("actual", "forecast", "estimate")
AGGREGATES = ("sum", "average", "none")
MAX_STRING = 420


class _Ctx:
    def __init__(self, lang: str) -> None:
        self.lang = lang
        self.errors = []

    def err(self, code: str, field: str, **kw) -> None:
        self.errors.append({"code": code, "field": field, "message": i18n.message(self.lang, code, field=field, **kw)})


def _clean(value) -> str:
    if value is None or isinstance(value, (dict, list, bool)):
        return ""
    text = _CONTROL.sub("", str(value))
    return " ".join(text.replace("\t", " ").split())


def _echo(value) -> str:
    """A short, inert echo of a rejected value for the error message."""
    return re.sub(r"[^0-9A-Za-z .,%+/_-]", "?", _clean(value))[:40]


def _text(ctx: _Ctx, obj: dict, key: str, field: str, required: bool = False) -> str:
    text = _clean(obj.get(key)) if isinstance(obj, dict) else ""
    if not text:
        if required:
            ctx.err("MISSING_FIELD", field)
        return ""
    if _UNSAFE.search(text):
        ctx.err("UNSAFE_TEXT", field)
        return ""
    if len(text) > MAX_STRING:
        ctx.err("TEXT_TOO_LONG", field, limit=MAX_STRING)
        return text[:MAX_STRING]
    return text


def _unit(suffix: str, raw) -> str:
    """Keep one leading space of a unit suffix such as " min" (at most 12 characters)."""
    suffix = suffix[:12]
    return (" " + suffix) if (suffix and isinstance(raw, str) and raw[:1] == " ") else suffix


def _num(ctx: _Ctx, obj: dict, key: str, field: str, required: bool = False):
    raw = obj.get(key) if isinstance(obj, dict) else None
    if raw is None or raw == "":
        if required:
            ctx.err("MISSING_FIELD", field)
        return None
    value = parse_decimal(raw)
    if value is None:
        ctx.err("INVALID_NUMBER", field, got=_echo(raw))
    return value


def _date(ctx: _Ctx, obj: dict, key: str, field: str):
    raw = _clean(obj.get(key)) if isinstance(obj, dict) else ""
    if not raw:
        return None
    m = _DATE.match(raw)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        try:
            datetime.date(y, mo, d)
            return (y, mo, d)
        except ValueError:
            pass
    ctx.err("DATE_INVALID", field, got=_echo(raw))
    return None


def _iso(ymd) -> str:
    return "%04d-%02d-%02d" % ymd


def _items(ctx: _Ctx, raw, field: str, lo: int, hi: int) -> list:
    if raw is None:
        raw = []
    if not isinstance(raw, list):
        ctx.err("ITEM_COUNT", field, lo=lo, hi=hi, n=0)
        return []
    items = [it for it in raw if isinstance(it, dict)]
    if len(items) != len(raw) or not (lo <= len(items) <= hi):
        if raw or lo > 0:
            ctx.err("ITEM_COUNT", field, lo=lo, hi=hi, n=len(raw))
        return items[:hi]
    return items


def _option(ctx: _Ctx, raw, allowed: tuple, default: str, field: str) -> str:
    text = _clean(raw).lower()
    if not text:
        return default
    if text not in allowed:
        ctx.err("INVALID_OPTION", field, allowed=", ".join(allowed))
        return default
    return text


def _places(ctx: _Ctx, obj: dict, field: str, fallback: int) -> int:
    raw = obj.get("decimals")
    if raw is None:
        return fallback
    if isinstance(raw, bool) or not isinstance(raw, int) or not (0 <= raw <= 4):
        ctx.err("INVALID_OPTION", field + ".decimals", allowed="0, 1, 2, 3, 4")
        return fallback
    return raw


def _stated(ctx: _Ctx, obj: dict, key: str, field: str, computed, unit: str = "") -> None:
    stated = _num(ctx, obj, key, field)
    if stated is None:
        return
    if computed is None:
        ctx.err("NUMBER_MISMATCH", field, stated=plain_str(stated) + unit, computed="n/a")
        return
    places = places_of(stated)
    if quant(computed, places) != quant(stated, places):
        ctx.err("NUMBER_MISMATCH", field, stated=group(stated, places) + unit, computed=group(quant(computed, places), places) + unit)


def _kpis(ctx: _Ctx, brief: dict, facts: FactSet, lang: str, prev_label: str) -> list:
    out = []
    seen = set()
    for i, raw in enumerate(_items(ctx, brief.get("kpis"), "kpis", 2, 8)):
        f = f"kpis[{i}]"
        label = _text(ctx, raw, "label", f + ".label", True)
        prefix = _text(ctx, raw, "prefix", f + ".prefix")
        suffix = _unit(_text(ctx, raw, "suffix", f + ".suffix"), raw.get("suffix"))
        actual = _num(ctx, raw, "actual", f + ".actual", True)
        target = _num(ctx, raw, "target", f + ".target")
        previous = _num(ctx, raw, "previous", f + ".previous")
        nxt = _num(ctx, raw, "next_target", f + ".next_target")
        direction = _option(ctx, raw.get("direction"), ("higher_better", "lower_better"), "higher_better", f + ".direction")
        basis = _option(ctx, raw.get("basis"), BASES, "actual", f + ".basis")
        if actual is None:
            continue
        natural = max(places_of(v) for v in (actual, target, previous) if v is not None)
        places = _places(ctx, raw, f, min(natural, 4))
        percent = suffix == "%" or raw.get("kind") == "percent"
        kid = _clean(raw.get("id")) or f"kpi-{i + 1}"
        if kid in seen:
            kid = f"{kid}-{i + 1}"
        seen.add(kid)
        d = derive_kpi(actual, target, previous, direction == "lower_better")
        _stated(ctx, raw, "stated_variance", f + ".stated_variance", d["variance"])
        _stated(ctx, raw, "stated_attainment_pct", f + ".stated_attainment_pct", d["attainmentPct"], "%")
        _stated(ctx, raw, "stated_change", f + ".stated_change", d["change"])
        _stated(ctx, raw, "stated_change_pct", f + ".stated_change_pct", d["changePct"], "%")
        next_pct = ((nxt - actual) / abs(actual) * HUNDRED) if (nxt is not None and actual != 0) else None
        for v in (actual, target, previous, nxt, d["variance"], d["attainmentPct"], d["change"], d["changePct"], next_pct):
            facts.add(v)
        pts = " " + i18n.label(lang, "pts")
        s = {
            "actual": fmt_value(actual, places, prefix, suffix),
            "target": fmt_value(target, places, prefix, suffix) if target is not None else "",
            "previous": fmt_value(previous, places, prefix, suffix) if previous is not None else "",
            "next": fmt_value(nxt, places, prefix, suffix) if nxt is not None else "",
            "variance": "", "attainment": "", "change": "", "nextChange": "",
        }
        if d["variance"] is not None:
            s["variance"] = (signed(d["variance"], places) + pts) if percent else fmt_signed(d["variance"], places, prefix, suffix)
        if d["attainmentPct"] is not None:
            s["attainment"] = group(d["attainmentPct"], 1) + "%"
        if d["change"] is not None:
            if percent:
                s["change"] = signed(d["change"], places) + pts
            elif d["changePct"] is not None:
                s["change"] = signed(d["changePct"], 1) + "%"
            else:
                s["change"] = fmt_signed(d["change"], places, prefix, suffix)
        if nxt is not None:
            if percent:
                s["nextChange"] = signed(nxt - actual, places) + pts
            elif next_pct is not None:
                s["nextChange"] = signed(next_pct, 1) + "%"
        good_change = None
        if d["change"] is not None and d["change"] != 0:
            good_change = (d["change"] < 0) if direction == "lower_better" else (d["change"] > 0)
        out.append({
            "id": kid, "label": label, "prefix": prefix, "suffix": suffix, "places": places, "percent": percent,
            "lower": direction == "lower_better", "basis": basis, "headline": raw.get("headline") is True,
            "actual": actual, "target": target, "previous": previous, "next": nxt, "d": d, "s": s,
            "goodChange": good_change,
        })
    return out


def _charts(ctx: _Ctx, brief: dict, facts: FactSet) -> list:
    out = []
    for i, raw in enumerate(_items(ctx, brief.get("charts"), "charts", 0, 3)):
        f = f"charts[{i}]"
        ctype = _option(ctx, raw.get("type"), CHART_TYPES, "column", f + ".type")
        title = _text(ctx, raw, "title", f + ".title", True)
        cats_raw = raw.get("categories")
        cats = []
        if isinstance(cats_raw, list):
            for j, c in enumerate(cats_raw):
                cats.append(_text(ctx, {"c": c}, "c", f"{f}.categories[{j}]", True))
        max_cats = 14
        if not (2 <= len(cats) <= max_cats):
            ctx.err("ITEM_COUNT", f + ".categories", lo=2, hi=max_cats, n=len(cats))
            continue
        aggregate = _option(ctx, raw.get("aggregate"), AGGREGATES, "sum", f + ".aggregate")
        prefix = _text(ctx, raw, "prefix", f + ".prefix")
        suffix = _unit(_text(ctx, raw, "suffix", f + ".suffix"), raw.get("suffix"))
        series = []
        natural = 0
        for j, sraw in enumerate(_items(ctx, raw.get("series"), f + ".series", 1, 3)):
            sf = f"{f}.series[{j}]"
            name = _text(ctx, sraw, "name", sf + ".name", True)
            vals_raw = sraw.get("values") if isinstance(sraw.get("values"), list) else []
            if len(vals_raw) != len(cats):
                ctx.err("SERIES_LENGTH", sf + ".values", n=len(vals_raw), m=len(cats))
                continue
            vals = []
            for k, v in enumerate(vals_raw):
                dv = parse_decimal(v)
                if dv is None:
                    ctx.err("INVALID_NUMBER", f"{sf}.values[{k}]", got=_echo(v))
                    dv = Decimal(0)
                vals.append(dv)
                natural = max(natural, places_of(dv))
                facts.add(dv)
            total = sum(vals, Decimal(0))
            _stated(ctx, sraw, "total", sf + ".total", total)
            facts.add(total)
            facts.add(total / len(vals))
            series.append({"name": name, "values": vals, "total": total})
        if not series:
            continue
        places = _places(ctx, raw, f, min(natural, 4))
        if len(series) > 1:
            facts.add(series[0]["total"] - series[1]["total"])
            for a, b in zip(series[0]["values"], series[1]["values"]):
                facts.add(a - b)
        insights = []
        ins_raw = raw.get("insights") if isinstance(raw.get("insights"), list) else []
        for j, t in enumerate(ins_raw[:3]):
            txt = _text(ctx, {"t": t}, "t", f"{f}.insights[{j}]")
            if txt:
                insights.append(txt)
        out.append({
            "id": _clean(raw.get("id")) or f"chart-{i + 1}", "type": ctype, "title": title,
            "unitNote": _text(ctx, raw, "unit_note", f + ".unit_note"), "source": _text(ctx, raw, "source", f + ".source"),
            "prefix": prefix, "suffix": suffix, "places": places, "aggregate": aggregate,
            "categories": cats, "series": series, "insights": insights, "field": f,
        })
    return out


def _pairs(ctx: _Ctx, raw, field: str, lo: int, hi: int, keys: tuple, required: tuple) -> list:
    out = []
    for i, item in enumerate(_items(ctx, raw, field, lo, hi)):
        row = {"_f": f"{field}[{i}]"}
        for key in keys:
            row[key] = _text(ctx, item, key, f"{field}[{i}].{key}", key in required)
        row["_raw"] = item
        out.append(row)
    return out


def _trace(ctx: _Ctx, facts: FactSet, entries: list) -> dict:
    checked = 0
    unsourced = 0
    for field, text in entries:
        if not text:
            continue
        for token, magnitude in number_tokens(text):
            checked += 1
            if not facts.has(magnitude):
                unsourced += 1
                ctx.err("UNSOURCED_NUMBER", field, token=token)
    return {"narrativeNumbersChecked": checked, "unsourced": unsourced, "factsAvailable": facts.count}


def validate(payload: dict) -> tuple:
    brief = payload.get("brief")
    lang_raw = _clean(payload.get("lang") or (brief.get("lang") if isinstance(brief, dict) else "")).lower()
    lang = lang_raw if lang_raw in i18n.VALID_LANGS else "en"
    ctx = _Ctx(lang)
    if lang_raw and lang_raw not in i18n.VALID_LANGS:
        ctx.err("INVALID_OPTION", "lang", allowed=", ".join(i18n.VALID_LANGS))
    if not isinstance(brief, dict):
        ctx.err("BRIEF_NOT_OBJECT", "brief")
        return None, ctx.errors, {"lang": lang}
    mood = _option(ctx, payload.get("mood") or brief.get("mood"), VALID_MOODS, "clear-sky", "mood")
    aspect = _option(ctx, payload.get("aspect") or brief.get("aspect"), VALID_ASPECTS, "16:9", "aspect")

    rep_raw = brief.get("report") if isinstance(brief.get("report"), dict) else {}
    if not rep_raw:
        ctx.err("MISSING_FIELD", "report")
    report = {
        "organization": _text(ctx, rep_raw, "organization", "report.organization", True),
        "title": _text(ctx, rep_raw, "title", "report.title", True),
        "subtitle": _text(ctx, rep_raw, "subtitle", "report.subtitle"),
        "periodLabel": _text(ctx, rep_raw, "period_label", "report.period_label", True),
        "previousLabel": _text(ctx, rep_raw, "previous_label", "report.previous_label") or i18n.label(lang, "prev_default"),
        "nextLabel": _text(ctx, rep_raw, "next_label", "report.next_label") or i18n.label(lang, "next_default"),
        "kicker": _text(ctx, rep_raw, "kicker", "report.kicker") or i18n.label(lang, "kicker"),
        "presenter": _text(ctx, rep_raw, "presenter", "report.presenter"),
        "presenterRole": _text(ctx, rep_raw, "presenter_role", "report.presenter_role"),
        "audience": _text(ctx, rep_raw, "audience", "report.audience"),
        "dataNote": _text(ctx, rep_raw, "data_note", "report.data_note"),
        "periodStart": _date(ctx, rep_raw, "period_start", "report.period_start"),
        "periodEnd": _date(ctx, rep_raw, "period_end", "report.period_end"),
        "reportDate": _date(ctx, rep_raw, "report_date", "report.report_date"),
    }

    facts = FactSet()
    declared = []
    for i, raw in enumerate(_items(ctx, brief.get("facts"), "facts", 0, 24)):
        value = _num(ctx, raw, "value", f"facts[{i}].value", True)
        source = _text(ctx, raw, "source", f"facts[{i}].source")
        label = _text(ctx, raw, "label", f"facts[{i}].label")
        if value is not None and not source:
            ctx.err("FACT_NO_SOURCE", f"facts[{i}]")
        if value is not None:
            facts.add(value, rounded=())
            declared.append({"value": plain_str(value), "label": label, "source": source})

    kpis = _kpis(ctx, brief, facts, lang, report["previousLabel"])
    charts = _charts(ctx, brief, facts)

    summary = None
    if isinstance(brief.get("summary"), dict):
        sraw = brief["summary"]
        summary = {
            "headline": _text(ctx, sraw, "headline", "summary.headline", True),
            "takeaways": _pairs(ctx, sraw.get("takeaways"), "summary.takeaways", 2, 4, ("title", "detail"), ("title",)),
        }
    highlights = _pairs(ctx, brief.get("highlights"), "highlights", 0, 4, ("title", "metric", "metric_label", "detail"), ("title",))
    issues = _pairs(ctx, brief.get("issues"), "issues", 0, 4, ("title", "detail", "owner", "action"), ("title", "owner", "action"))
    for row in issues:
        row["severity"] = _option(ctx, row["_raw"].get("severity"), SEVERITIES, "medium", row["_f"] + ".severity")
        row["due"] = _date(ctx, row["_raw"], "due", row["_f"] + ".due")
    plan = None
    if isinstance(brief.get("plan"), dict):
        praw = brief["plan"]
        milestones = _pairs(ctx, praw.get("milestones"), "plan.milestones", 0, 5, ("title", "detail"), ("title",))
        for row in milestones:
            row["date"] = _date(ctx, row["_raw"], "date", row["_f"] + ".date")
            if row["date"] is None and not _clean(row["_raw"].get("date")):
                ctx.err("MISSING_FIELD", row["_f"] + ".date")
        plan = {"milestones": milestones}
    asks = _pairs(ctx, brief.get("asks"), "asks", 0, 4, ("title", "detail"), ("title",))
    closing = None
    if isinstance(brief.get("closing"), dict):
        craw = brief["closing"]
        closing = {
            "message": _text(ctx, craw, "message", "closing.message"),
            "contact": _text(ctx, craw, "contact", "closing.contact"),
            "nextReview": _date(ctx, craw, "next_review", "closing.next_review"),
        }

    # ---- date guards
    date_checks = []
    ps, pe, rd = report["periodStart"], report["periodEnd"], report["reportDate"]
    if ps and pe:
        date_checks.append("period_start<=period_end")
        if ps > pe:
            ctx.err("DATE_ORDER", "report.period_start", a=_iso(ps), b=_iso(pe))
    if pe and rd:
        date_checks.append("report_date>=period_end or forecast basis")
        if rd < pe and not any(k["basis"] != "actual" for k in kpis):
            ctx.errors.append({"code": "REPORT_BEFORE_PERIOD_END", "field": "report.report_date",
                               "message": i18n.message(lang, "REPORT_BEFORE_PERIOD_END", a=_iso(rd), b=_iso(pe))})
    if plan:
        prev = None
        for row in plan["milestones"]:
            if row["date"] and prev and row["date"] < prev:
                ctx.err("DATE_ORDER", "plan.milestones", a=_iso(prev), b=_iso(row["date"]))
                break
            prev = row["date"] or prev
        if plan["milestones"]:
            date_checks.append("milestones ascending")
    if closing and closing["nextReview"] and rd and closing["nextReview"] < rd:
        ctx.err("DATE_ORDER", "closing.next_review", a=_iso(rd), b=_iso(closing["nextReview"]))

    # ---- narrative number trace
    entries = []
    if summary:
        entries.append(("summary.headline", summary["headline"]))
        for row in summary["takeaways"]:
            entries += [(row["_f"] + ".title", row["title"]), (row["_f"] + ".detail", row["detail"])]
    for row in highlights:
        entries += [(row["_f"] + "." + k, row[k]) for k in ("title", "metric", "detail")]
    for row in issues:
        entries += [(row["_f"] + "." + k, row[k]) for k in ("title", "detail", "action")]
    if plan:
        for row in plan["milestones"]:
            entries += [(row["_f"] + "." + k, row[k]) for k in ("title", "detail")]
    for row in asks:
        entries += [(row["_f"] + "." + k, row[k]) for k in ("title", "detail")]
    for ch in charts:
        entries += [(f"{ch['field']}.insights[{j}]", t) for j, t in enumerate(ch["insights"])]
    trace = _trace(ctx, facts, entries)

    model = {
        "lang": lang, "mood": mood, "aspect": aspect, "report": report, "summary": summary, "kpis": kpis,
        "charts": charts, "highlights": highlights, "issues": issues, "plan": plan, "asks": asks,
        "closing": closing, "facts": declared,
    }
    parts = {"lang": lang, "numberTrace": trace, "dateChecks": date_checks, "declaredFacts": declared}
    return model, ctx.errors, parts
