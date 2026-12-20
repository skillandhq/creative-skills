"""Pure-function multi-ratio layout & safe-zone specifications for VID-164.

Supports all three target formats:
  - 16:9 (1920x1080) — Keynote / YouTube / Conference widescreen
  - 9:16 (1080x1920) — Reels / TikTok / Shorts / Douyin vertical
  - 1:1  (1080x1080) — Instagram / LinkedIn / WeChat square
"""

from __future__ import annotations

from typing import Any

VALID_RATIOS = ("16:9", "9:16", "1:1")

RATIO_SPECS: dict[str, dict[str, Any]] = {
    "16:9": {
        "ratio": "16:9",
        "label": "16:9 Widescreen (1920x1080)",
        "width": 1920,
        "height": 1080,
        "padX": 96,
        "padTop": 74,
        "padBottom": 82,
        "marqueeH": 48,
        "safeTop": 56,
        "safeBottom": 88,
        "safeLeft": 84,
        "safeRight": 84,
        "openerDisplayPx": 146,
        "openerCjkPx": 130,
        "openerSubPx": 32,
        "statNumPx": 134,
        "statLblPx": 26,
        "pillPx": 24,
        "sectionTitlePx": 68,
        "cardTitlePx": 34,
        "cardMetaPx": 21,
        "dateBigPx": 168,
        "dateCjkPx": 142,
        "venuePx": 56,
        "tzPx": 28,
        "ctaTitlePx": 98,
        "ctaCjkPx": 86,
        "ctaBtnPx": 32,
        "ctaUrlPx": 28,
        "captionPx": 28,
        "captionBottom": 62,
        "captionMaxW": 1440,
        "qrSize": 188,
        "isVertical": False,
        "isSquare": False,
    },
    "9:16": {
        "ratio": "9:16",
        "label": "9:16 Vertical (1080x1920)",
        "width": 1080,
        "height": 1920,
        "padX": 68,
        "padTop": 148,
        "padBottom": 210,
        "marqueeH": 54,
        "safeTop": 140,
        "safeBottom": 260,
        "safeLeft": 56,
        "safeRight": 110,
        "openerDisplayPx": 116,
        "openerCjkPx": 114,
        "openerSubPx": 32,
        "statNumPx": 116,
        "statLblPx": 26,
        "pillPx": 24,
        "sectionTitlePx": 64,
        "cardTitlePx": 34,
        "cardMetaPx": 22,
        "dateBigPx": 132,
        "dateCjkPx": 122,
        "venuePx": 50,
        "tzPx": 28,
        "ctaTitlePx": 84,
        "ctaCjkPx": 78,
        "ctaBtnPx": 30,
        "ctaUrlPx": 26,
        "captionPx": 30,
        "captionBottom": 240,
        "captionMaxW": 920,
        "qrSize": 180,
        "isVertical": True,
        "isSquare": False,
    },
    "1:1": {
        "ratio": "1:1",
        "label": "1:1 Square (1080x1080)",
        "width": 1080,
        "height": 1080,
        "padX": 68,
        "padTop": 74,
        "padBottom": 82,
        "marqueeH": 44,
        "safeTop": 56,
        "safeBottom": 86,
        "safeLeft": 60,
        "safeRight": 60,
        "openerDisplayPx": 106,
        "openerCjkPx": 100,
        "openerSubPx": 28,
        "statNumPx": 98,
        "statLblPx": 22,
        "pillPx": 21,
        "sectionTitlePx": 54,
        "cardTitlePx": 28,
        "cardMetaPx": 19,
        "dateBigPx": 122,
        "dateCjkPx": 112,
        "venuePx": 42,
        "tzPx": 24,
        "ctaTitlePx": 74,
        "ctaCjkPx": 68,
        "ctaBtnPx": 26,
        "ctaUrlPx": 23,
        "captionPx": 24,
        "captionBottom": 58,
        "captionMaxW": 920,
        "qrSize": 152,
        "isVertical": False,
        "isSquare": True,
    },
}


def get_ratio_spec(ratio: str) -> dict[str, Any]:
    key = ratio if ratio in RATIO_SPECS else "16:9"
    return dict(RATIO_SPECS[key])


_SVG_NS = "http" + "://www.w3.org/2000/svg"


def build_safe_zone_svg(spec: dict[str, Any]) -> str:
    """Build lightweight declarative safe-zone overlay SVG for offline preview.html."""
    w = int(spec["width"])
    h = int(spec["height"])
    sl = int(spec["safeLeft"])
    sr = int(spec["safeRight"])
    st = int(spec["safeTop"])
    sb = int(spec["safeBottom"])
    sw = w - sl - sr
    sh = h - st - sb
    return (
        f'<svg xmlns="{_SVG_NS}" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'style="width:100%;height:100%;display:block">'
        f'<rect x="{sl}" y="{st}" width="{sw}" height="{sh}" fill="none" stroke="#22C55E" '
        f'stroke-width="2" stroke-dasharray="10 8" />'
        f'<text x="{sl + 12}" y="{st + 24}" fill="#22C55E" font-family="monospace" font-size="16" font-weight="700">'
        f'SAFE ZONE {spec["ratio"]} ({sw}x{sh})</text>'
        f'</svg>'
    )
