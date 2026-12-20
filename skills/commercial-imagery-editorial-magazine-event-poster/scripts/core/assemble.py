"""Pure-function M4-HTML-SVG assembly entry for the Editorial Magazine event poster kit (IMG-172).

JSON dict in, JSON dict out. No files, no network, no clock, no randomness.
"""

from __future__ import annotations

from html import escape
import json
import re

from . import guards, i18n
from .report import build_audit_md
from .styles import (
    SUPPORTED_COMPLIANCE,
    SUPPORTED_LANGS,
    SUPPORTED_MOODS,
    SUPPORTED_SURFACES,
    SUPPORTED_TREATMENTS,
    palette_vars,
    resolve_mood,
)
from .templates import build_css, render_deadline, render_poster, render_schedule, render_speaker

TAG_RE = re.compile(r"<[^>]+>")
REQUEST_BYTES = 131072
RESPONSE_BYTES = 258048
POSTER_SETS = {
    "posters": ("poster-a3", "poster-3x4"),
    "social": ("story-9x16", "square-1x1", "banner-16x9"),
}


def _size(value) -> int:
    return len(json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8"))


def _reject(code: str, field: str, lang: str, **values) -> dict:
    error = {"code": code, "field": field, "severity": "error",
             "message": i18n.message(code, lang, field=field, **values)}
    return {"ok": False, "errors": [error], "warnings": [], "audit": {"status": "BLOCKED"}}


def _choice(value, allowed: tuple, default: str) -> str:
    text = str(value or default).strip().lower()
    return text if text in allowed else default


def _fact_values(data: dict, key: str) -> list:
    reg = data["registration"] or {}
    if key == "title":
        return [data["title"]] if not data["title_lines"] else list(data["title_lines"])
    if key == "deadline_date":
        return [reg.get("date_long", "")]
    if key == "deadline_day":
        return [reg.get("day_num", ""), reg.get("month", "")]
    if key == "schedule_times":
        return [row["time_text"] for row in data["schedule"]]
    return [data.get(key) or ""]


def _ledger(data: dict, cards: list) -> list:
    rows = []
    for card in cards:
        body = TAG_RE.sub("", card["body_html"])
        for key in card["facts"]:
            values = [v for v in _fact_values(data, key) if v]
            if not values:
                continue
            if key == "title":
                squeezed = body.replace(" ", "")
                present = all(escape(v).replace(" ", "") in squeezed for v in values)
            else:
                present = all(escape(v) in body for v in values)
            rows.append({"surface": card["id"], "fact": key, "present": bool(present)})
    return rows


def _compose(payload: dict) -> dict:
    lang = _choice(payload.get("lang"), SUPPORTED_LANGS, "en")
    mood = _choice(payload.get("mood"), SUPPORTED_MOODS, "ink-paper")
    surfaces = _choice(payload.get("surfaces"), SUPPORTED_SURFACES, "all")
    treatment = _choice(payload.get("photo_treatment"), SUPPORTED_TREATMENTS, "auto")
    compliance = _choice(payload.get("compliance_mode"), SUPPORTED_COMPLIANCE, "strict")
    brief = payload.get("brief")
    if not isinstance(brief, dict):
        return _reject("INVALID_PAYLOAD", "brief", lang)
    assets = payload.get("assets") if isinstance(payload.get("assets"), dict) else {}
    raw = assets.get("slots") if isinstance(assets.get("slots"), dict) else {}
    hero = raw.get("hero") if isinstance(raw.get("hero"), dict) else {}
    logo = raw.get("logo") if isinstance(raw.get("logo"), dict) else {}
    slots = {
        "hero": hero.get("present") is True, "logo": logo.get("present") is True,
        "hero_width": hero.get("width") if type(hero.get("width")) is int else 0,
        "hero_height": hero.get("height") if type(hero.get("height")) is int else 0,
    }
    luma = hero.get("luma") if type(hero.get("luma")) is int and 0 < hero.get("luma") <= 255 else 0

    theme = resolve_mood(mood, treatment, luma)
    checked = guards.validate(brief, lang, compliance, slots, payload.get("auto_publish") is True)
    meta = {"mood": theme["id"], "mood_name": theme["name"][lang], "lang": lang, "surfaces": surfaces,
            "photo_treatment": theme["treatment"], "photo_gain": theme["gain"], "contrast": theme["contrast"]}
    if not checked["ok"]:
        return {"ok": False, "meta": meta, "audit": checked["audit"], "errors": checked["errors"],
                "warnings": checked["warnings"]}

    data = checked["data"]
    palette = palette_vars(theme)
    cards = []
    for group in ("posters", "social"):
        if surfaces in ("all", group):
            for cid in POSTER_SETS[group]:
                cards.append(render_poster(cid, data, theme, lang, palette))
    if surfaces in ("all", "cards"):
        total = len(data["speakers"])
        for n, speaker in enumerate(data["speakers"]):
            cards.append(render_speaker(n, total, speaker, data, theme, lang, palette))
        if data["schedule"]:
            cards.append(render_schedule(data, theme, lang, palette))
        if data["registration"]:
            cards.append(render_deadline(data, theme, lang, palette))
    if not cards:
        return _reject("MISSING_FIELD", "speakers", lang)

    ledger = _ledger(data, cards)
    audit = checked["audit"]
    audit["fact_ledger"] = ledger
    audit["facts_verbatim_on_every_surface"] = all(row["present"] for row in ledger)
    audit["min_font_px"] = 17
    if not audit["facts_verbatim_on_every_surface"]:
        return _reject("INCONSISTENT_FIELDS", "brief", lang)

    meta["card_ids"] = [c["id"] for c in cards]
    meta["timezone"] = data["timezone"]
    facts = {key: data[key] for key in ("title", "date_iso", "date_long", "weekday", "time_text", "doors_text",
                                        "venue_name", "address", "admission", "condition", "link")}
    facts["registration"] = data["registration"]
    result = {
        "ok": True, "meta": meta, "audit": audit, "facts": facts, "warnings": checked["warnings"], "errors": [],
        "common_css": build_css(theme, lang, {c["kind"] for c in cards}),
        "cards": cards,
        "audit_md": build_audit_md(data, audit, checked["warnings"], cards, ledger, meta, lang),
    }
    if _size(result) > RESPONSE_BYTES:
        return _reject("TEXT_TOO_LONG", "brief", lang, size=_size(result), limit=RESPONSE_BYTES)
    return result


def assemble_event_poster_kit(payload: dict) -> dict:
    lang = "en"
    try:
        if not isinstance(payload, dict):
            return _reject("INVALID_PAYLOAD", "root", lang)
        lang = _choice(payload.get("lang"), SUPPORTED_LANGS, "en")
        try:
            if _size(payload) > REQUEST_BYTES:
                return _reject("REQUEST_LIMIT", "brief", lang)
        except (TypeError, ValueError):
            return _reject("INVALID_PAYLOAD", "root", lang)
        return _compose(payload)
    except (AttributeError, IndexError, KeyError, TypeError, ValueError, ArithmeticError):
        return _reject("INCONSISTENT_FIELDS", "brief", lang)
