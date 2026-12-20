"""Entry point of the pure core: validate the brief, then bake only the pages and rules this run needs."""

from __future__ import annotations

import json
from typing import Any

from .blocks import build_css
from .cards import build_main
from .detail import build_detail
from .guards import validate
from .reports import build_audit_md, build_copy_md, build_sheet, sheet_css
from .tokens import (SUPPORTED_COMPLIANCE, SUPPORTED_DETAIL_WIDTHS, SUPPORTED_LANGS, SUPPORTED_MARKETS, SUPPORTED_MOODS,
                     SUPPORTED_PARTS, SUPPORTED_SIZES, resolve_theme)

REQUEST_LIMIT = 131072
RESPONSE_LIMIT = 258048


def _reject(code: str, field: str, message: str) -> dict[str, Any]:
    return {"ok": False, "errors": [{"code": code, "field": field, "message": message}], "warnings": [],
            "audit": {"status": "BLOCKED"}}


def _size(data: Any) -> int:
    return len(json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8"))


def _choice(payload: dict[str, Any], key: str, allowed: tuple, default: Any, errors: list[dict[str, str]]) -> Any:
    value = payload.get(key, default)
    if isinstance(value, str):
        value = value.strip().lower()
    if value is None or value == "":
        return default
    if value not in allowed:
        errors.append({"code": "OPTION_UNSUPPORTED", "field": key,
                       "message": "Use one of: %s." % ", ".join(str(a) for a in allowed)})
        return default
    return value


def _compose(payload: dict[str, Any]) -> dict[str, Any]:
    option_errors: list[dict[str, str]] = []
    mood = _choice(payload, "mood", SUPPORTED_MOODS, "cyan-trace", option_errors)
    lang = _choice(payload, "lang", SUPPORTED_LANGS, "zh", option_errors)
    market = _choice(payload, "market", SUPPORTED_MARKETS, "cn", option_errors)
    mode = _choice(payload, "compliance_mode", SUPPORTED_COMPLIANCE, "strict", option_errors)
    parts = _choice(payload, "parts", SUPPORTED_PARTS, "all", option_errors)
    size = _choice(payload, "size", SUPPORTED_SIZES, 1600, option_errors)
    detail_width = _choice(payload, "detail_width", SUPPORTED_DETAIL_WIDTHS, 750, option_errors)
    if market in ("amazon", "coupang") and size < 1600:
        option_errors.append({"code": "SIZE_TOO_SMALL", "field": "size",
                              "message": "This marketplace profile needs main images of 1600 px or more."})

    theme, palette, theme_warnings = resolve_theme(mood, payload.get("accent"))
    checked = validate(payload, lang, market, mode)
    errors = option_errors + checked["errors"]
    warnings = theme_warnings + checked["warnings"]
    audit = dict(checked["audit"])
    audit["palette"] = palette
    meta = {"mood": mood, "mood_name": theme["name"][lang], "lang": lang, "market": market, "parts": parts,
            "size": size, "detail": parts in ("all", "detail"), "detail_width": detail_width}
    if errors:
        audit["status"] = "BLOCKED"
        return {"ok": False, "meta": meta, "audit": audit, "errors": errors, "warnings": warnings}

    data = checked["data"]
    want_main = parts in ("all", "main")
    want_detail = parts in ("all", "detail")
    cards: list[dict[str, Any]] = []
    main_cards = build_main(data, lang)
    if want_main:
        cards += main_cards
        cards.append(build_sheet(data, main_cards, lang))
    if want_detail:
        cards.append(build_detail(data, lang, detail_width))
    css = build_css(theme, lang, {"main": want_main, "detail": want_detail})
    if want_main:
        css += "\n" + sheet_css(theme)
    audit["status"] = "PASS" if not warnings else "PASS_WITH_WARNINGS"
    audit["scale"] = {"main_logical": 800, "main_output": size, "main_scale": size / 800.0,
                      "detail_logical": 750, "detail_output": detail_width}
    slots = sorted({s for s in ("hero", "top", "detail") if data["photos"][s]["present"]})
    return {
        "ok": True, "meta": meta, "audit": audit, "warnings": warnings, "errors": [],
        "asset_slots": slots,
        "common_css": css,
        "cards": cards,
        "listing_copy_md": build_copy_md(data, main_cards if want_main else [], lang),
        "audit_report_md": build_audit_md(data, audit, warnings, cards, meta),
    }


def assemble_tech_dark_main_images(payload: dict) -> dict:
    """Validate and assemble. Never raises: every problem comes back as {"ok": false, "errors": [...]}"""
    if not isinstance(payload, dict):
        return _reject("REQUEST_TYPE", "payload", "Expected a JSON object.")
    try:
        if _size(payload) > REQUEST_LIMIT:
            return _reject("REQUEST_LIMIT", "brief", "Shorten the brief: the request must stay under 128 KiB.")
    except (TypeError, ValueError):
        return _reject("JSON_FIELDS", "brief", "Use plain JSON values only.")
    if not isinstance(payload.get("brief"), dict):
        return _reject("BRIEF_TYPE", "brief", "The brief must be a JSON object.")
    try:
        result = _compose(payload)
    except (AttributeError, IndexError, KeyError, TypeError, ValueError, ArithmeticError, StopIteration):
        return _reject("INCONSISTENT_FIELDS", "brief", "Check the brief against references/brief-format.md: a field has an unexpected shape.")
    if result.get("ok") and _size(result) > RESPONSE_LIMIT:
        return _reject("LAYOUT_LIMIT", "brief", "The assembled pages are too large; shorten the lists in the brief.")
    return result
