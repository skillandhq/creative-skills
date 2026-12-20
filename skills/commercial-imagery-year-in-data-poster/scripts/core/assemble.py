"""Pure-function M4-HTML-SVG assembly entry point for the Year-in-Data Poster (IMG-270)."""

from __future__ import annotations

from .figures import validate_and_compute
from .guards import REQUEST_LIMIT_BYTES, RESPONSE_LIMIT_BYTES, encoded_size, error
from .layouts import render_page
from .report import build_audit_md, build_check_csv, build_check_md
from .tokens import FORMAT_ORDER, MOODS, SUPPORTED_FORMATS, SUPPORTED_LANGS, SUPPORTED_MOODS, contrast


def _reject(code: str, field: str, lang: str, **kw) -> dict:
    return {"ok": False, "errors": [error(code, field, lang, **kw)], "warnings": [],
            "audit": {"status": "BLOCKED", "blocked_by": [code]}}


def _compose(payload: dict) -> dict:
    lang = str(payload.get("lang") or "en").strip().lower()
    if lang not in SUPPORTED_LANGS:
        return _reject("OPTION_UNSUPPORTED", "lang", "en", allowed=", ".join(SUPPORTED_LANGS))
    mood = str(payload.get("mood") or SUPPORTED_MOODS[0]).strip().lower()
    if mood not in SUPPORTED_MOODS:
        return _reject("OPTION_UNSUPPORTED", "mood", lang, allowed=", ".join(SUPPORTED_MOODS))
    formats = str(payload.get("formats") or "all").strip().lower()
    if formats not in SUPPORTED_FORMATS:
        return _reject("OPTION_UNSUPPORTED", "formats", lang, allowed=", ".join(SUPPORTED_FORMATS))
    brief = payload.get("brief")
    if not isinstance(brief, dict):
        return _reject("REQUEST_TYPE", "brief", lang)
    assets = payload.get("assets") if isinstance(payload.get("assets"), dict) else {}
    slots = assets.get("slots") if isinstance(assets.get("slots"), dict) else {}
    logo = slots.get("logo") is True

    theme = MOODS[mood]
    meta = {"mood": mood, "mood_name": theme["name"][lang], "lang": lang, "formats": formats}
    checked = validate_and_compute(brief, lang)
    if not checked["ok"]:
        return {"ok": False, "meta": meta, "audit": checked["audit"], "errors": checked["errors"],
                "warnings": checked["warnings"]}

    data = checked["data"]
    wanted = FORMAT_ORDER if formats == "all" else (formats,)
    pages = [render_page(fmt, theme, lang, data, logo) for fmt in wanted]
    audit = checked["audit"]
    audit["contrast"] = {
        "ink_on_ground": contrast(theme["ink"], theme["bg"]),
        "muted_on_ground": contrast(theme["mute"], theme["bg"]),
        "accent_on_ground": contrast(theme["gold"], theme["bg"]),
        "band_text_on_band": contrast(theme["band_ink"], theme["band_bg"]),
    }
    audit["asset_slots"] = {"logo": logo}
    meta["page_ids"] = [p["id"] for p in pages]
    return {
        "ok": True, "meta": meta, "audit": audit, "errors": [], "warnings": checked["warnings"],
        "pages": pages,
        "check_rows": checked["rows"],
        "data_check_md": build_check_md(data, checked["rows"], lang),
        "data_check_csv": build_check_csv(checked["rows"]),
        "audit_report_md": build_audit_md(data, audit, checked["warnings"], pages, meta, lang),
    }


def assemble_year_in_data_poster(payload: dict) -> dict:
    """JSON dict in, JSON dict out. Deterministic; never raises on bad input."""
    if not isinstance(payload, dict):
        return _reject("REQUEST_TYPE", "root", "en")
    lang = payload.get("lang") if payload.get("lang") in SUPPORTED_LANGS else "en"
    try:
        if encoded_size(payload) > REQUEST_LIMIT_BYTES:
            return _reject("REQUEST_LIMIT", "brief", lang)
    except (ValueError, TypeError):
        return _reject("INCONSISTENT_FIELDS", "brief", lang)
    try:
        result = _compose(payload)
    except (AttributeError, IndexError, KeyError, TypeError, ValueError, ArithmeticError):
        return _reject("INCONSISTENT_FIELDS", "brief", lang)
    if result.get("ok") and encoded_size(result) > RESPONSE_LIMIT_BYTES:
        return _reject("LAYOUT_LIMIT", "formats", lang)
    return result
