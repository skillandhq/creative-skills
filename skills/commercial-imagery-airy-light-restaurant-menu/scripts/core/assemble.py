"""Pure-function M4-HTML-SVG assembly entry for Airy Light Minimal Restaurant Menu (IMG-140).

Pure-function contract:
- Pure JSON dict in -> JSON dict out.
- 0 file I/O, 0 network, 0 Pillow/Chrome/subprocess.
- 0 <script>, 0 inline on*= handlers, 0 javascript:, 0 external URLs.
- Local dish photos & venue logo use `data-asset-id` placeholder slots bound locally via sk_assets.py.
"""

from __future__ import annotations

from typing import Any

from .styles import ALL_FORMATS, MOTIF_NAMES
from .templates import common_css, render_pages
from .validator import build_print_guide_md, normalize_and_validate

STEP_NAME = "airy-light-restaurant-menu-html"
STEP_VERSION = 1

_DEFAULT_MOTIF_BY_PALETTE = {
    "washi-matcha": "matcha-whisk",
    "shio-cerulean": "ceramic-bowl",
    "kinako-sand": "seasonal-leaf",
}


def _resolve_motif(raw_motif: str, palette_id: str) -> str:
    m = (raw_motif or "auto").strip().lower()
    if m in MOTIF_NAMES:
        return m
    return _DEFAULT_MOTIF_BY_PALETTE.get(palette_id, "ceramic-bowl")


def assemble_airy_light_menu(payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        return {
            "status": "blocked",
            "summary": "Payload must be a JSON object.",
            "menu_audit": {"passed": False, "blocking_count": 1, "blocking_issues": []},
        }

    menu, audit, pal = normalize_and_validate(payload)
    if menu is None:
        first_reasons = []
        lang = audit.get("lang", "en")
        for iss in audit["blocking_issues"][:4]:
            msg = iss["reason_zh"] if lang == "zh" else iss["reason_en"]
            first_reasons.append(f"[{iss['code']}] {msg}")
        return {
            "status": "blocked",
            "summary": "Menu blocked by verification/compliance guardrails: " + " | ".join(first_reasons),
            "menu_audit": audit,
        }

    raw_formats = payload.get("formats")
    if isinstance(raw_formats, list):
        formats = [f for f in raw_formats if f in ALL_FORMATS]
    else:
        formats = []

    motif = _resolve_motif(str(payload.get("motif", "auto")), pal["id"])
    has_dish_photo = bool(payload.get("has_dish_photo", False))
    has_logo = bool(payload.get("has_logo", False))
    bleed = bool(payload.get("bleed", True))

    pages = render_pages(
        menu,
        pal,
        formats,
        motif=motif,
        has_dish_photo=has_dish_photo,
        has_logo=has_logo,
        bleed=bleed,
    )
    guide_md = build_print_guide_md(menu, audit, pal, formats)

    # Known non-price structural numbers (EU allergen codes 1..14, chapter numerals 01..08)
    trace_ignore = [str(n) for n in range(1, 15)] + [f"{n:02d}" for n in range(1, 9)]

    return {
        "status": "ok",
        "step": STEP_NAME,
        "step_version": STEP_VERSION,
        "palette": pal["id"],
        "motif": motif,
        "lang": menu["lang"],
        "bleed": bleed,
        "common_css": common_css(pal, menu["lang"]) if formats else "",
        "pages": pages,
        "menu": menu,
        "numbers": {"currency": menu["currency"], "numbers": menu["numbers_ledger"]},
        "expected_prices": menu["expected_prices"],
        "trace_ignore": trace_ignore,
        "menu_audit": audit,
        "print_guide_md": guide_md,
        "contrast": audit["contrast"],
    }
