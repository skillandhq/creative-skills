"""Pure-function M4-HTML-SVG entry point for SOC-297 (Christmas Social Set): dict in, dict out."""

from __future__ import annotations

import json

from . import art
from .copydeck import build_audit_md, build_captions_md
from .guards import validate
from .layout import build_common_css, render_campaign, render_greeting
from .lexicon import LABELS, message
from .tokens import (
    FORMATS,
    MARKETS,
    MOODS,
    SUPPORTED_CLAIMS,
    SUPPORTED_GREETING_STYLES,
    SUPPORTED_KINDS,
    SUPPORTED_LANGS,
    SUPPORTED_MARKETS,
    SUPPORTED_MOODS,
    contrast,
)

REQUEST_LIMIT = 131072
RESPONSE_LIMIT = 258048


def _size(value) -> int:
    return len(json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8"))


def _reject(code: str, field: str, lang: str, **values) -> dict:
    return {"ok": False, "errors": [{"code": code, "field": field, "message": message(code, lang, **values)}],
            "warnings": [], "audit": {"status": "BLOCKED"}}


def _option(payload: dict, key: str, allowed, default: str, lang: str):
    raw = payload.get(key)
    if raw is None or raw == "":
        return default, None
    value = str(raw).strip().lower()
    if value not in allowed:
        return default, _reject("INVALID_OPTION", key, lang, value=value, allowed=", ".join(allowed))
    return value, None


def _contrast_rows(mood: dict, kinds) -> list:
    rows = []
    if "campaign" in kinds:
        pal = mood["campaign"]
        rows += [
            {"pair": "campaign headline", "fg": pal["head"], "bg": pal["ground"], "ratio": contrast(pal["head"], pal["ground"])},
            {"pair": "ribbon text", "fg": pal["ribbon_text"], "bg": pal["ribbon"], "ratio": contrast(pal["ribbon_text"], pal["ribbon"])},
            {"pair": "label card text", "fg": pal["panel_text"], "bg": pal["panel"], "ratio": contrast(pal["panel_text"], pal["panel"])},
            {"pair": "label card accent", "fg": pal["panel_accent"], "bg": pal["panel"], "ratio": contrast(pal["panel_accent"], pal["panel"])},
            {"pair": "label card muted", "fg": pal["panel_muted"], "bg": pal["panel"], "ratio": contrast(pal["panel_muted"], pal["panel"])},
        ]
    if "greeting" in kinds:
        pal = mood["greeting"]
        rows += [
            {"pair": "greeting headline", "fg": pal["head"], "bg": pal["ground"], "ratio": contrast(pal["head"], pal["ground"])},
            {"pair": "greeting message", "fg": pal["sub"], "bg": pal["ground"], "ratio": contrast(pal["sub"], pal["ground"])},
            {"pair": "brand strip", "fg": pal["strip_text"], "bg": pal["strip"], "ratio": contrast(pal["strip_text"], pal["strip"])},
        ]
    return rows


def _compose(payload: dict) -> dict:
    lang_raw = str(payload.get("lang") or "en").strip().lower()
    lang = lang_raw if lang_raw in SUPPORTED_LANGS else "en"
    if lang_raw not in SUPPORTED_LANGS:
        return _reject("INVALID_OPTION", "lang", "en", value=lang_raw, allowed=", ".join(SUPPORTED_LANGS))
    brief = payload.get("brief")
    if not isinstance(brief, dict):
        return _reject("REQUEST_TYPE", "brief", lang)

    options = {}
    for key, allowed, default in (
        ("mood", SUPPORTED_MOODS, "holly-red"), ("market", SUPPORTED_MARKETS, "global"),
        ("kind", SUPPORTED_KINDS, "both"), ("claims", SUPPORTED_CLAIMS, "strict"),
    ):
        options[key], failure = _option(payload, key, allowed, default, lang)
        if failure:
            return failure
    style_default = str(brief.get("greeting_style") or "christmas").strip().lower()
    if style_default not in SUPPORTED_GREETING_STYLES:
        return _reject("INVALID_OPTION", "brief.greeting_style", lang, value=style_default, allowed=", ".join(SUPPORTED_GREETING_STYLES))
    style, failure = _option(payload, "greeting_style", SUPPORTED_GREETING_STYLES, style_default, lang)
    if failure:
        return failure

    format_ids = list(MARKETS[options["market"]])
    custom = payload.get("formats")
    if isinstance(custom, list) and custom:
        format_ids = []
        for raw in custom:
            fid = str(raw).strip().lower()
            if fid not in FORMATS:
                return _reject("INVALID_OPTION", "formats", lang, value=fid, allowed=", ".join(FORMATS))
            if fid not in format_ids:
                format_ids.append(fid)

    kinds = ("campaign", "greeting") if options["kind"] == "both" else (options["kind"],)
    checked = validate(brief, lang, kinds, style, options["claims"])
    mood = MOODS[options["mood"]]
    meta = {
        "mood": mood["id"], "mood_name": mood["name"][lang], "lang": lang, "market": options["market"],
        "kind": options["kind"], "greeting_style": style, "claims": options["claims"], "formats": format_ids,
    }
    if not checked["ok"]:
        return {"ok": False, "meta": meta, "audit": checked["audit"], "errors": checked["errors"], "warnings": checked["warnings"]}

    data = checked["data"]
    data["labels"] = {"code": LABELS[lang]["code"]}
    assets_in = payload.get("assets") if isinstance(payload.get("assets"), dict) else {}
    slots = assets_in.get("slots") if isinstance(assets_in.get("slots"), dict) else {}
    has_logo = bool(slots.get("logo"))

    seed = str(payload.get("seed") or "").strip() or "%s|%s" % (data["brand"]["name"], data["year"])
    flakes = art.build_flakes(seed)

    warnings = list(checked["warnings"])
    cards = []
    for kind in kinds:
        for fid in format_ids:
            card = render_campaign(data, fid, mood, has_logo) if kind == "campaign" else render_greeting(data, fid, mood, has_logo)
            if card["trimmed"]:
                warnings.append({"code": "ITEMS_TRIMMED", "field": "campaign.rows", "message": message(
                    "ITEMS_TRIMMED", lang, file=card["filename"], shown=card["rows_shown"], total=card["rows_total"])})
            cards.append(card)

    def warn(code: str, field: str, **values) -> None:
        warnings.append({"code": code, "field": field, "message": message(code, lang, **values)})

    if data.get("campaign"):
        data["campaign"]["code_label"] = LABELS[lang]["code"]
    captions_md = build_captions_md(data, cards, warn)
    contrast_rows = _contrast_rows(mood, kinds)
    audit = dict(checked["audit"])
    audit["contrast"] = contrast_rows
    audit["snowflakes"] = {"seed": seed, "symmetry": "six-fold (one arm repeated at 60 degree steps)",
                           "archetypes": [spec["archetype"] for spec in flakes["specs"].values()]}
    audit["min_font_ok"] = all(card["min_font_ok"] for card in cards)
    audit_md = build_audit_md(data, meta, audit, cards, warnings, contrast_rows)
    families = sorted({FORMATS[fid][3] for fid in format_ids})
    meta["card_ids"] = [card["id"] for card in cards]
    meta["year"] = data["year"]
    meta["brand"] = data["brand"]["name"]
    return {
        "ok": True, "meta": meta, "audit": audit, "warnings": warnings, "errors": [],
        "common_css": build_common_css(lang, families, kinds),
        "svg_defs": flakes["svg_defs"],
        "cards": cards,
        "captions_md": captions_md,
        "audit_md": audit_md,
    }


def assemble_christmas_social_set(payload: dict) -> dict:
    """Validate the brief and bake the requested images, captions and audit. Never raises."""
    if not isinstance(payload, dict):
        return _reject("REQUEST_TYPE", "brief", "en")
    try:
        if _size(payload) > REQUEST_LIMIT:
            return _reject("REQUEST_LIMIT", "brief", "en")
    except (TypeError, ValueError):
        return _reject("INCONSISTENT_FIELDS", "brief", "en")
    lang = str(payload.get("lang") or "en").strip().lower()
    lang = lang if lang in SUPPORTED_LANGS else "en"
    try:
        result = _compose(payload)
        if result.get("ok") and _size(result) > RESPONSE_LIMIT:
            return _reject("LAYOUT_LIMIT", "formats", lang)
        return result
    except (AttributeError, IndexError, KeyError, TypeError, ValueError, ArithmeticError):
        return _reject("INCONSISTENT_FIELDS", "brief", lang)
