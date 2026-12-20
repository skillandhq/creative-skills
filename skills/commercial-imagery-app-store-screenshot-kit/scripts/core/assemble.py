"""Pure-function entry point for App Store Screenshot Kit (IMG-224, M4-HTML-SVG).

Strictly JSON dict in -> JSON dict out:
- 0 disk I/O, 0 network calls, 0 raw image reading, 0 browser/Pillow calls.
"""

from __future__ import annotations

from .audit import run_compliance_audit
from .composer import compose_pages
from .specs import ALL_FORMATS, DEFAULT_FORMATS, FORMAT_SPECS, LANGS, resolve_localized_brief
from .styles import THEMES, resolve_theme


def _normalize_formats(raw_formats: object) -> list[str]:
    if raw_formats is None:
        return list(DEFAULT_FORMATS)
    if isinstance(raw_formats, list):
        out = [str(f).strip().lower() for f in raw_formats if str(f).strip().lower() in FORMAT_SPECS]
        return list(dict.fromkeys(out))
    return list(DEFAULT_FORMATS)


def assemble_kit(payload: dict) -> dict:
    """Assemble one localized App Store + Google Play screenshot kit from pure JSON payload."""
    if not isinstance(payload, dict):
        return {"status": "blocked", "summary": "Payload must be a JSON object."}

    raw_brief = payload.get("brief")
    if not isinstance(raw_brief, dict):
        return {"status": "blocked", "summary": "Missing or invalid `brief` object in payload."}

    lang = str(payload.get("lang") or "en").strip().lower()
    if lang not in LANGS:
        return {"status": "blocked", "summary": f"Unsupported language '{lang}'. Choose from: {', '.join(LANGS)}."}

    theme_id = str(payload.get("theme") or "clean-editorial").strip().lower()
    if theme_id not in THEMES:
        return {"status": "blocked", "summary": f"Unsupported theme '{theme_id}'. Choose from: {', '.join(THEMES)}."}

    formats = _normalize_formats(payload.get("formats"))
    plan_only = bool(payload.get("plan_only", False))
    strict_compliance = bool(payload.get("strict_compliance", False))
    brand_profile = payload.get("brand_profile") if isinstance(payload.get("brand_profile"), dict) else None
    has_assets_raw = payload.get("has_assets") if isinstance(payload.get("has_assets"), dict) else {}
    has_assets = {str(k): bool(v) for k, v in has_assets_raw.items()}
    asset_meta_raw = payload.get("asset_meta") if isinstance(payload.get("asset_meta"), dict) else {}
    asset_meta = {str(k): v for k, v in asset_meta_raw.items() if isinstance(v, dict)}

    # Allow brand_profile to provide default app_name/developer if omitted
    enriched_brief = dict(raw_brief)
    if brand_profile and isinstance(brand_profile.get("brand"), dict):
        b_name = brand_profile["brand"].get("name")
        if not enriched_brief.get("developer") and b_name:
            enriched_brief["developer"] = b_name

    brief = resolve_localized_brief(enriched_brief, lang)
    tok, contrast_info = resolve_theme(theme_id, brand_profile)

    audit_formats = formats if formats else list(DEFAULT_FORMATS)
    report, report_md = run_compliance_audit(
        brief,
        audit_formats,
        asset_meta,
        contrast_info,
        strict_compliance=strict_compliance,
    )

    if report["status"] == "blocked":
        reasons = "; ".join(b["message"] for b in report["blocking"][:4])
        return {
            "status": "blocked",
            "summary": f"Blocked by store compliance/validation gateway: {reasons}",
            "compliance_report": report,
            "compliance_report_md": report_md,
        }

    if plan_only or not formats:
        return {
            "status": "ok",
            "kit_meta": {
                "app_name": brief["app_name"],
                "theme": tok["id"],
                "lang": lang,
                "formats": audit_formats,
                "slide_count": len(brief["slides"]),
                "tablet_slide_count": len(brief["tablet_slides"]),
            },
            "compliance_report": report,
            "compliance_report_md": report_md,
            "expected_facts": {},
            "common_css": "",
            "page_order": [],
            "pages": {},
            "format_notes": {f: FORMAT_SPECS[f]["platform_note"].get(lang, FORMAT_SPECS[f]["platform_note"]["en"]) for f in audit_formats},
        }

    common_css, page_order, pages, expected_facts = compose_pages(brief, formats, tok, has_assets)
    format_notes = {
        f: FORMAT_SPECS[f]["platform_note"].get(lang, FORMAT_SPECS[f]["platform_note"]["en"])
        for f in formats
    }

    return {
        "status": "ok",
        "kit_meta": {
            "app_name": brief["app_name"],
            "theme": tok["id"],
            "lang": lang,
            "formats": formats,
            "slide_count": len(brief["slides"]),
            "tablet_slide_count": len(brief["tablet_slides"]),
        },
        "compliance_report": report,
        "compliance_report_md": report_md,
        "expected_facts": expected_facts,
        "common_css": common_css,
        "page_order": page_order,
        "pages": pages,
        "format_notes": format_notes,
        "all_formats": list(ALL_FORMATS),
    }
