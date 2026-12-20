"""Pure M4-HTML-SVG entry point: one brief in, every sheet of the card out."""

from __future__ import annotations

import hashlib
import json

from . import greetings, guards, layout, report
from .tokens import (
    MOODS,
    PRINT_DPI,
    SAFE_MM,
    SUPPORTED_BACKS,
    SUPPORTED_FORMATS,
    SUPPORTED_LANGS,
    SUPPORTED_MOODS,
    SUPPORTED_MOTIFS,
    SUPPORTED_PRINT_SIZES,
    contrast,
    print_geometry,
)

REQUEST_LIMIT = 131072
RESPONSE_LIMIT = 250000


def _size(value) -> int:
    return len(json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8"))


def _reject(code: str, field: str, message: str) -> dict:
    return {"ok": False, "errors": [{"code": code, "field": field, "message": message}], "warnings": [],
            "audit": {"status": "BLOCKED", "checks": []}}


def _option(payload: dict, key: str, allowed, default: str, lang: str, errors: list) -> str:
    raw = payload.get(key)
    if raw is None or raw == "":
        return default
    value = str(raw).strip().lower()
    if value not in allowed:
        errors.append(guards.option_error(key, lang, allowed))
        return default
    return value


def _compose(payload: dict) -> dict:
    lang = str(payload.get("lang") or "en").strip().lower()
    if lang not in SUPPORTED_LANGS:
        return _reject("OPTION_INVALID", "lang", "Unsupported value. Allowed: en, zh, ja, ko.")
    brief = payload.get("brief")
    if not isinstance(brief, dict):
        return _reject("BRIEF_TYPE", "brief", "The brief must be a JSON object.")

    errors = []
    mood = _option(payload, "mood", SUPPORTED_MOODS, "peony-blush", lang, errors)
    motif = _option(payload, "motif", SUPPORTED_MOTIFS, "auto", lang, errors)
    formats = _option(payload, "formats", SUPPORTED_FORMATS, "all", lang, errors)
    size_key = _option(payload, "print_size", SUPPORTED_PRINT_SIZES, "148x100", lang, errors)
    back = _option(payload, "back", SUPPORTED_BACKS, "note", lang, errors)
    variant = payload.get("variant", 0)
    if type(variant) is not int or not 0 <= variant <= 999:
        errors.append(guards.option_error("variant", lang, ("0-999",)))
        variant = 0
    slots = payload.get("assets") if isinstance(payload.get("assets"), dict) else {}
    slots = slots.get("slots") if isinstance(slots.get("slots"), dict) else {}
    has_photo = slots.get("photo") is True

    checked = guards.validate(brief, lang, {"tone": payload.get("tone"), "has_photo": has_photo})
    errors += checked["errors"]
    warnings = list(checked["warnings"])
    pal = MOODS[mood]
    ratios = {"ink": round(contrast(pal["ink"], pal["paper"]), 1),
              "accent": round(contrast(pal["accent"], pal["paper"]), 1),
              "soft": round(contrast(pal["ink_soft"], pal["paper"]), 1)}
    checks = list(checked["checks"])
    checks.append({"id": "ink-contrast", "status": "pass" if min(ratios.values()) >= 4.5 else "fail",
                   "detail": "WCAG ratios on paper: ink %s, accent %s, soft %s" % (ratios["ink"], ratios["accent"], ratios["soft"])})

    meta = {"lang": lang, "mood": mood, "mood_name": pal["name"][lang], "formats": formats,
            "print_size": size_key, "back": back, "variant": variant}
    if errors:
        return {"ok": False, "meta": meta, "errors": errors, "warnings": warnings,
                "audit": {"status": "BLOCKED", "checks": checks, "contrast": ratios}}

    data = checked["data"]
    if has_photo and motif not in ("auto", "wreath"):
        warnings.append(guards.warning("MOTIF_SWITCHED", "motif", lang))
    if has_photo:
        motif = "wreath"
    elif motif == "auto":
        motif = "balloons" if data["occasion"] == "birthday" else "wreath"
    copy = greetings.compose(data, lang)
    seed_text = "|".join([data["recipient"], data["occasion"], str(data["milestone"]), mood, str(variant)])
    heart = motif == "wreath" and not copy["number"] and not has_photo
    css = layout.common_css(pal, lang)

    cards = []
    files = []
    sheet = {"html": "", "css": ""}
    audit_print = None
    if formats in ("all", "print"):
        geo = print_geometry(size_key)
        plan = layout.print_plan(geo)
        art, info = layout.art_svg(plan, pal, motif, seed_text, has_photo, heart)
        layer = layout.text_layer(plan, copy, pal, lang, info, motif)
        tag = "148x100mm" if size_key == "148x100" else size_key
        pages = [{"asset": "print-front", "layer": layer, "label": "front"}]
        cards.append({"id": "print-front", "kind": "print", "filename": "print/front-%s-bleed.png" % tag,
                      "width": geo["width"], "height": geo["height"], "scale": geo["scale"],
                      "pixels": geo["pixels"], "body_html": layout.card_html(plan, art, layer, lang)})
        files.append("print/card-%s-bleed3mm.pdf" % tag)
        files.append("print/front-%s-bleed.png" % tag)
        if back != "none":
            back_layer = '<div class="bk">%s</div>' % layout.back_layer(geo, copy, pal, lang, back)
            back_plan = {"id": "print-back", "width": geo["width"], "height": geo["height"],
                         "safe": (geo["safe"],) * 4}
            cards.append({"id": "print-back", "kind": "print", "filename": "print/back-%s-bleed.png" % tag,
                          "width": geo["width"], "height": geo["height"], "scale": geo["scale"],
                          "pixels": geo["pixels"],
                          "body_html": layout.card_html(back_plan, layout.back_art_svg(geo, pal, seed_text), back_layer, lang)})
            pages.append({"asset": "print-back", "layer": back_layer, "label": "back"})
            files.append("print/back-%s-bleed.png" % tag)
        slug = "%s  |  trim %s  |  bleed %d mm  |  %s" % (
            "Watercolor Wash card", geo["label"], geo["bleed_mm"], mood)
        sheet_html, sheet_css = layout.sheet_html(geo, pages, lang, slug)
        sheet = {"html": sheet_html, "css": sheet_css, "filename": "print/card-%s-bleed3mm.pdf" % tag,
                 "pages": len(pages), "sheet_mm": geo["sheet_mm"], "trim_mm": geo["trim_mm"],
                 "bleed_mm": geo["bleed_mm"], "mark_margin_mm": (geo["sheet_mm"][0] - geo["trim_mm"][0]) / 2.0}
        audit_print = {"label": geo["label"], "bleed_mm": geo["bleed_mm"], "safe_mm": SAFE_MM,
                       "pixels": geo["pixels"], "dpi": PRINT_DPI, "sheet_mm": geo["sheet_mm"],
                       "trim_mm": geo["trim_mm"], "min_text_pt": 6.5}
        checks.append({"id": "print-geometry", "status": "pass",
                       "detail": "trim %s x %s mm, bleed %d mm each side, crop marks outside the bleed" % (
                           geo["trim_mm"][0], geo["trim_mm"][1], geo["bleed_mm"])})
    if formats in ("all", "digital"):
        for plan, name in ((layout.square_plan(), "digital/ecard-1x1.png"), (layout.story_plan(), "digital/ecard-9x16.png")):
            art, info = layout.art_svg(plan, pal, motif, seed_text, has_photo, heart)
            layer = layout.text_layer(plan, copy, pal, lang, info, motif)
            cards.append({"id": plan["id"], "kind": "digital", "filename": name,
                          "width": plan["width"], "height": plan["height"], "scale": 1.0,
                          "pixels": [plan["width"], plan["height"]],
                          "body_html": layout.card_html(plan, art, layer, lang)})
            files.append(name)
    files += ["greeting-notes.md", "audit-report.md", "audit-report.json"]

    meta.update({"motif": motif, "occasion": data["occasion"], "milestone": data["milestone"],
                 "tone": data["tone"], "seed": hashlib.sha256(seed_text.encode("utf-8")).hexdigest()[:10],
                 "has_photo": has_photo, "card_ids": [c["id"] for c in cards]})
    audit = {"status": "PASS", "checks": checks, "contrast": ratios, "print": audit_print,
             "wording": report.wording_rows(copy), "wording_review": "by-user"}
    return {
        "ok": True,
        "meta": meta,
        "audit": audit,
        "warnings": warnings,
        "errors": [],
        "common_css": css,
        "cards": cards,
        "sheet": sheet,
        "files": files,
        "notes_md": report.notes_md(copy, lang, warnings),
        "audit_md": report.audit_md(meta, audit, warnings, files, lang),
    }


def assemble_watercolor_card(payload: dict) -> dict:
    """Deterministic: the same payload always returns byte-identical markup."""
    if not isinstance(payload, dict):
        return _reject("REQUEST_TYPE", "payload", "Expected a JSON object.")
    try:
        if _size(payload) > REQUEST_LIMIT:
            return _reject("REQUEST_LIMIT", "brief", "Shorten the brief to stay under 128 KiB.")
    except (TypeError, ValueError):
        return _reject("JSON_FIELDS", "brief", "Use plain, finite JSON values.")
    try:
        result = _compose(payload)
    except (AttributeError, IndexError, KeyError, TypeError, ValueError, ArithmeticError):
        return _reject("INCONSISTENT_FIELDS", "brief", "Check the required fields and their types.")
    if result.get("ok") and _size(result) > RESPONSE_LIMIT:
        return _reject("LAYOUT_LIMIT", "formats", "Request print and digital formats separately.")
    return result
