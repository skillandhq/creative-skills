"""Pure-function entry point for SOC-011 Kawaii Cute RedNote Product Picks."""

from __future__ import annotations

from typing import Any

from .compliance import normalize_and_audit
from .styles import resolve_palette
from .templates import build_slides_and_copy


def _compose(payload: dict[str, Any]) -> dict[str, Any]:
    """Assemble kawaii cute 3:4 RedNote slides, copy, and compliance audit from structured JSON."""
    if not isinstance(payload, dict):
        return {
            "ok": False,
            "errors": [{"code": "INVALID_PAYLOAD", "field": "payload", "message": "Payload must be a JSON object."}],
            "warnings": [],
        }

    mood = str(payload.get("mood") or "strawberry-cream").strip().lower()
    brand_profile = payload.get("brand_profile") if isinstance(payload.get("brand_profile"), dict) else None
    if not payload.get("mood") and brand_profile and brand_profile.get("default_mood"):
        mood = str(brand_profile.get("default_mood")).strip().lower()

    pal, brand_info, calibrations = resolve_palette(mood, brand_profile)
    norm, errors, warnings, compliance = normalize_and_audit(payload)

    if errors or norm is None:
        return {
            "ok": False,
            "meta": {
                "mood": brand_info["mood"],
                "lang": str(payload.get("lang") or "zh"),
                "ad_mode": compliance.get("ad_mode", "strict"),
            },
            "brand": brand_info,
            "calibrations": calibrations,
            "compliance": compliance,
            "warnings": warnings,
            "errors": errors,
        }

    common_css, svg_defs, pages, titles, post_copy_md = build_slides_and_copy(
        norm, pal, brand_info, compliance, warnings
    )

    return {
        "ok": True,
        "meta": {
            "mood": brand_info["mood"],
            "lang": norm["lang"],
            "ad_mode": norm["ad_mode"],
            "slide_count": len(pages),
            "item_count": len(norm["items"]),
            "include_summary": norm["include_summary"],
            "ai_generated_content": norm["ai_generated_content"],
            "disclosure_type": norm["disclosure_type"],
            "manual_publish_only": True,
        },
        "brand": brand_info,
        "pricing": norm["pricing"],
        "titles": titles,
        "compliance": compliance,
        "calibrations": calibrations,
        "warnings": warnings,
        "errors": [],
        "common_css": common_css,
        "svg_defs": svg_defs,
        "pages": pages,
        "post_copy_md": post_copy_md,
    }


def assemble_kawaii_rednote_picks(payload: dict) -> dict:
    from .publication import preflight, finish, reject

    try:
        failure = preflight(payload)
        if failure:
            return failure
        return finish(payload, _compose(payload))
    except (AttributeError, IndexError, KeyError, TypeError, ValueError, ArithmeticError):
        return reject("INCONSISTENT_FIELDS", "brief", "Check the required fields and their types.")
