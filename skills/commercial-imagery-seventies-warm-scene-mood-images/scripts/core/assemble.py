"""Pure assembly entry point: brief and slot facts in, baked cards and audit out."""

from __future__ import annotations

import json

from .guards import validate
from .report import build_audit_md
from .templates import build_common_css, floor_ink, render_card
from .tokens import (
    AUDIENCE_MOOD_HINTS, MAX_IMAGES_PER_JOB, MOODS, RESPONSE_BUDGET_BYTES, SUPPORTED_COMPLIANCE, SUPPORTED_COPY,
    SUPPORTED_LANGS, SUPPORTED_MOODS, SUPPORTED_RATIOS, SUPPORTED_SCENES, SUPPORTED_USAGE, contrast,
)


def _fail(errors: list[dict], warnings=None, meta=None) -> dict:
    return {"ok": False, "meta": meta or {}, "errors": errors, "warnings": warnings or [], "audit": {"status": "BLOCKED"}}


def _one(code: str, field: str, message: str) -> dict:
    return _fail([{"code": code, "field": field, "message": message}])


def _size(value) -> int:
    return len(json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8"))


def _choice(payload: dict, key: str, allowed: tuple, default: str):
    value = payload.get(key)
    if value is None or value == "":
        return default, None
    value = str(value).strip().lower()
    if value not in allowed:
        return None, {"code": "INVALID_OPTION", "field": key, "message": "Use one of: %s." % ", ".join(allowed)}
    return value, None


def _listing(value, allowed: tuple, field: str):
    if value is None or value == "" or value == "all" or value == []:
        return list(allowed), None
    if isinstance(value, str):
        value = [part.strip() for part in value.split(",") if part.strip()]
    if not isinstance(value, list):
        return None, {"code": "INVALID_OPTION", "field": field, "message": "Use a list of: %s." % ", ".join(allowed)}
    out = []
    for item in value:
        item = str(item).strip().lower().replace(":", "x")
        if item not in allowed:
            return None, {"code": "INVALID_OPTION", "field": field, "message": "Unknown value \"%s\". Use: %s." % (
                item[:24], ", ".join(allowed))}
        if item not in out:
            out.append(item)
    return out, None


def _auto_mood(audience: str) -> str:
    low = audience.lower()
    best, score = "mustard-sun", 0
    for mood, words in AUDIENCE_MOOD_HINTS:
        hits = sum(1 for word in words if word in low)
        if hits > score:
            best, score = mood, hits
    return best


def _compose(payload: dict) -> dict:
    brief = payload.get("brief")
    if not isinstance(brief, dict):
        return _one("BRIEF_TYPE", "brief", "Expected a brief object.")
    errors = []
    lang, e = _choice(payload, "lang", SUPPORTED_LANGS, "en")
    errors += [e] if e else []
    copy, e = _choice(payload, "copy", SUPPORTED_COPY, "on")
    errors += [e] if e else []
    compliance, e = _choice(payload, "compliance_mode", SUPPORTED_COMPLIANCE, "strict")
    errors += [e] if e else []
    usage, e = _choice({"usage": payload.get("usage") or brief.get("usage")}, "usage", SUPPORTED_USAGE, "secondary")
    errors += [e] if e else []
    scenes, e = _listing(payload.get("scenes") or brief.get("scenes"), SUPPORTED_SCENES, "scenes")
    errors += [e] if e else []
    ratios, e = _listing(payload.get("ratios") or brief.get("ratios"), SUPPORTED_RATIOS, "ratios")
    errors += [e] if e else []
    mood_in = payload.get("mood") or brief.get("mood") or "mustard-sun"
    mood_auto = isinstance(mood_in, str) and mood_in.strip().lower() == "auto"
    moods = None
    if not mood_auto:
        moods, e = _listing(mood_in, SUPPORTED_MOODS, "mood")
        errors += [e] if e else []
    if payload.get("auto_publish") or brief.get("auto_publish"):
        errors.append({"code": "MANUAL_ONLY", "field": "auto_publish", "message": "Images are never uploaded or posted for you."})
    if errors:
        return _fail(errors)

    slots = payload.get("assets") if isinstance(payload.get("assets"), dict) else {}
    checked = validate(brief, slots, {"compliance_mode": compliance, "usage": usage, "copy": copy})
    if not checked["ok"]:
        return _fail(checked["errors"], checked["warnings"], {"lang": lang})
    data = checked["data"]
    if mood_auto:
        moods = [_auto_mood(data["audience"])]

    count = len(moods) * len(scenes) * len(ratios)
    if count > MAX_IMAGES_PER_JOB:
        return _one("JOB_TOO_LARGE", "mood", "This job asks for %d images; one job makes up to %d. "
                    "Pick one mood, or fewer scenes or ratios, and run again." % (count, MAX_IMAGES_PER_JOB))

    copy_on = copy == "on"
    cards = []
    for mood in moods:
        for si, scene in enumerate(scenes):
            line = data["lines"][si % len(data["lines"])] if data["lines"] else {}
            for ratio in ratios:
                stem = "%s-%s" % (scene, ratio)
                if len(moods) > 1:
                    stem = "%s-%s" % (mood, stem)
                card = render_card(stem, stem + ".png", mood, scene, ratio, lang, data, line, copy_on)
                if card is None:
                    field = "copy.lines[%d].headline" % (si % len(data["lines"])) if len(data["lines"]) > 1 else "copy.headline"
                    return _one("COPY_TOO_LONG", field, "This headline cannot stay legible on the %s canvas. "
                                "Shorten it or add a manual line break." % ratio)
                cards.append(card)

    contrast_rows = []
    for mood in moods:
        pal = MOODS[mood]
        contrast_rows.append({"mood": mood, "headline": contrast(pal["head"], pal["field"]),
                              "text": contrast(pal["ink"], pal["field"]),
                              "floor_text": contrast(floor_ink(pal), pal["floor"])})
    audit = {
        "status": "PASS",
        "product_fidelity": {"aspect_locked": True, "upscaled": False, "filters": "none",
                             "max_scale_pct": max(c["product_box"]["scale_pct"] for c in cards)},
        "ai_scene": data["ai_scene"], "ai_label_printed": data["ai_scene"], "people": "none",
        "usage": usage, "contrast": contrast_rows, "image_count": len(cards),
    }
    meta = {
        "lang": lang, "moods": moods, "mood_auto": mood_auto, "scenes": scenes, "ratios": ratios, "copy": copy,
        "usage": usage, "compliance_mode": compliance, "card_ids": [c["id"] for c in cards],
    }
    result = {
        "ok": True, "meta": meta, "audit": audit, "warnings": checked["warnings"], "errors": [],
        "common_css": build_common_css(moods, lang), "cards": cards,
        "audit_md": build_audit_md(data, meta, audit, checked["warnings"], cards, lang),
    }
    if _size(result) > RESPONSE_BUDGET_BYTES:
        return _one("JOB_TOO_LARGE", "brief", "This job is too large for one run. Ask for fewer scenes or ratios.")
    return result


def assemble_scene_mood_images(payload: dict) -> dict:
    if not isinstance(payload, dict):
        return _one("REQUEST_TYPE", "brief", "Expected a JSON object.")
    try:
        if _size(payload) > 131072:
            return _one("REQUEST_LIMIT", "brief", "Shorten the brief to 128 KiB.")
        return _compose(payload)
    except (AttributeError, IndexError, KeyError, TypeError, ValueError, ArithmeticError):
        return _one("INCONSISTENT_FIELDS", "brief", "Check the required fields and their types.")
