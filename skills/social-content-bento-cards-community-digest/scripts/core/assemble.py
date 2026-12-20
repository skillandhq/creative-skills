"""Pure-function M4-HTML-SVG assembly entrypoint for Bento Cards Community Weekly Digest (SOC-230).

Strict JSON dict in -> JSON dict out:
- Zero filesystem I/O, zero network, zero Chrome/Pillow/FFmpeg/LibreOffice.
- Deterministic output across repeated runs.
"""

from __future__ import annotations

from typing import Any

from .compliance import build_compliance_report, build_copy_markdown
from .styles import DEFAULT_THEME, resolve_theme_and_profile
from .templates import build_digest_kit
from .validator import BriefValidationError, validate_and_normalize


def assemble_bento_community_digest(payload: dict[str, Any]) -> dict[str, Any]:
    """Assemble Bento Cards community weekly digest kit, contrast audit, compliance, and copy draft."""
    if not isinstance(payload, dict):
        return {"ok": False, "error": "Payload must be a JSON object.", "code": "invalid_payload"}

    try:
        theme_id = payload.get("theme") or payload.get("palette") or DEFAULT_THEME
        palette, profile, contrast = resolve_theme_and_profile(
            theme_id=theme_id,
            accent_override=payload.get("accent"),
            community_profile=payload.get("community_profile"),
        )
        normalized = validate_and_normalize(payload, profile)
    except BriefValidationError as exc:
        return {"ok": False, "error": str(exc), "code": exc.code}
    except ValueError as exc:
        return {"ok": False, "error": str(exc), "code": "invalid_style"}

    compliance = build_compliance_report(normalized, contrast)
    copy_md = build_copy_markdown(normalized)
    kit = build_digest_kit(normalized, palette, contrast)

    # Save updated community profile for recurring weekly editions
    updated_profile = {
        "community_name": normalized["community"]["name"],
        "community_handle": normalized["community"]["handle"],
        "tagline": normalized["community"]["tagline"],
        "footer_note": normalized["community"]["footer_note"],
        "timezone": normalized["issue"]["timezone"],
        "theme": palette["id"],
        "accent": palette["accent"],
    }

    return {
        "ok": True,
        "skill": "social-content-bento-cards-community-digest",
        "plan_id": "SOC-230",
        "theme": palette["id"],
        "mode": palette["mode"],
        "lang": normalized["lang"],
        "card_formats": [] if normalized["only_long"] else normalized["card_formats"],
        "only_long": normalized["only_long"],
        "has_logo": normalized["has_logo"],
        "has_qr": normalized["has_qr"],
        "community_profile": updated_profile,
        "normalized": {
            "community": normalized["community"],
            "issue": normalized["issue"],
            "headline": normalized["headline"],
            "subtitle": normalized["subtitle"],
            "metrics": normalized["metrics"],
            "highlights_count": len(normalized["highlights"]),
            "resources_count": len(normalized["resources"]),
            "upcoming_events_count": len(normalized["upcoming_events"]),
            "quote_author": normalized["quote"]["author"],
        },
        "contrast": contrast,
        "compliance": compliance,
        "copy_md": copy_md,
        "kit": kit,
    }
