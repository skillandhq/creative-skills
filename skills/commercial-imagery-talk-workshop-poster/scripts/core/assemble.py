"""Pure-function M4-HTML-SVG entry point for the talk and workshop poster kit (IMG-168)."""

from __future__ import annotations

import json

from . import guards
from .art import shared_defs
from .cards import render_poster, view_model
from .cards_social import (render_agenda, render_banner, render_deadline, render_speaker, render_square,
                           render_story)
from .css import build_css, print_css
from .i18n import LANGS
from .lexicon import PATTERNS
from .report import audit_markdown, trace_facts
from .styles import SUPPORTED_FORMATS, SUPPORTED_PAPER, SUPPORTED_STYLES, resolve_style

REQUEST_LIMIT = 131072
RESPONSE_BUDGET = 236000
PAPER_MM = {"a3": (297, 420), "a4": (210, 297)}
POSTER_PX = (1240, 1754)


def _size(value) -> int:
    return len(json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8"))


def _reject(code: str, field: str, message: str, meta=None) -> dict:
    return {"ok": False, "errors": [{"code": code, "field": field, "message": message}], "warnings": [],
            "meta": meta or {}, "audit": {"status": "BLOCKED"}}


def _option(payload: dict, key: str, allowed: tuple, default: str):
    raw = payload.get(key)
    value = default if raw in (None, "") else str(raw).strip().lower()
    return value if value in allowed else None


def _compose(payload: dict) -> dict:
    style = _option(payload, "style", SUPPORTED_STYLES, "marquee")
    lang = _option(payload, "lang", LANGS, "en")
    formats = _option(payload, "formats", SUPPORTED_FORMATS, "all")
    paper = _option(payload, "paper", SUPPORTED_PAPER, "a3")
    for key, value, allowed in (("style", style, SUPPORTED_STYLES), ("lang", lang, LANGS),
                                ("formats", formats, SUPPORTED_FORMATS), ("paper", paper, SUPPORTED_PAPER)):
        if value is None:
            return _reject("UNSUPPORTED_OPTION", key, "Use one of: %s." % ", ".join(allowed))
    meta = {"style": style, "lang": lang, "formats": formats, "paper": paper}
    brief = payload.get("brief")
    if not isinstance(brief, dict):
        return _reject("BRIEF_TYPE", "brief", "The brief must be a JSON object.", meta)
    assets = payload.get("assets") if isinstance(payload.get("assets"), dict) else {}
    slots = assets.get("slots") if isinstance(assets.get("slots"), dict) else {}
    profile = payload.get("brand_profile")
    if profile is not None and not isinstance(profile, dict):
        return _reject("BRAND_PROFILE_TYPE", "brand_profile", "The brand profile must be a JSON object.", meta)

    theme, brand, brand_errors = resolve_style(style, profile)
    checked = guards.validate(brief, slots, lang)
    errors = brand_errors + checked["errors"]
    audit = checked["audit"]
    audit["lexicon_size"] = len(PATTERNS)
    audit["contrast"] = theme["contrast"]
    if not all(row["pass"] for row in theme["contrast"]):
        errors.append({"code": "CONTRAST_UNREACHABLE", "field": "brand_profile.primary",
                       "message": "This brand colour cannot reach 4.5:1 in the chosen style. Try another style or a darker or lighter shade."})
    if errors:
        audit["status"] = "BLOCKED"
        return {"ok": False, "errors": errors, "warnings": checked["warnings"], "meta": meta, "brand": brand, "audit": audit}

    data = checked["data"]
    view = view_model(data, lang)
    cards = []
    if formats in ("all", "posters"):
        cards.append(render_poster("poster-" + paper, "poster-%s.png" % paper, POSTER_PX[0], POSTER_PX[1], 2,
                                   data, view, theme, lang))
        cards.append(render_poster("poster-3x4", "poster-3x4.png", 1080, 1440, 1, data, view, theme, lang))
    if formats in ("all", "social"):
        cards += [render_speaker(n, data, view, theme, lang) for n in range(len(data["speakers"]))]
        if data["agenda"]:
            cards.append(render_agenda(data, view, theme, lang))
        cards += [render_deadline(data, view, theme, lang), render_story(data, view, theme, lang),
                  render_square(data, view, theme, lang), render_banner(data, view, theme, lang)]

    rows, missing = trace_facts(data, cards)
    audit["facts"] = rows
    if missing:
        return _reject("FACT_NOT_PRINTED", missing[0], "These facts fit no card in the chosen formats: %s. Use formats `all` or shorten them." % ", ".join(missing), meta)
    printing = None
    if formats in ("all", "posters"):
        printing = {"card_id": "poster-" + paper, "filename": "poster-%s.pdf" % paper,
                    "page_mm": list(PAPER_MM[paper]), "css": print_css(PAPER_MM[paper], POSTER_PX)}
    audit["status"] = "PASS"
    meta.update({"style_name": theme["name"].get(lang) or theme["name"]["en"], "card_ids": [c["id"] for c in cards],
                 "event_date": data["day"].isoformat(), "deadline_date": data["dl_day"].isoformat()})
    result = {
        "ok": True, "errors": [], "warnings": checked["warnings"], "meta": meta, "brand": brand, "audit": audit,
        "common_css": build_css(theme, lang, {c["kind"] for c in cards}),
        "svg_defs": shared_defs(style, theme["palette"], view["title_plain"]),
        "cards": cards, "print": printing,
        "audit_md": audit_markdown(meta, audit, brand, checked["warnings"], cards, printing, lang),
    }
    if _size(result) > RESPONSE_BUDGET:
        return _reject("JOB_TOO_LARGE", "brief", "This kit is larger than one run can carry. Render `posters` and `social` in two runs, or shorten biographies and agenda rows.", meta)
    return result


def assemble_talk_workshop_poster(payload: dict) -> dict:
    """dict in, dict out. Never raises on bad input; problems come back as `errors`."""
    if not isinstance(payload, dict):
        return _reject("REQUEST_TYPE", "root", "Expected a JSON object.")
    try:
        if _size(payload) > REQUEST_LIMIT:
            return _reject("REQUEST_LIMIT", "brief", "Shorten the brief to stay under 128 KiB.")
    except (ValueError, TypeError):
        return _reject("JSON_FIELDS", "brief", "Use plain, finite JSON values.")
    try:
        return _compose(payload)
    except (AttributeError, IndexError, KeyError, TypeError, ValueError, ArithmeticError):
        return _reject("INCONSISTENT_FIELDS", "brief", "Check the required fields and their types against references/brief-format.md.")
