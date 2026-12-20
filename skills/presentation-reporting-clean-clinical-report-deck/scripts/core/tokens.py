"""Clean Clinical style tokens: three clear moods, type scale, grid and WCAG contrast audit.

Pure constants and arithmetic only. Every colour is RRGGBB without a leading hash.
"""

from __future__ import annotations

VALID_MOODS = ("clear-sky", "aqua-mint", "polar-indigo")
VALID_ASPECTS = ("16:9", "4:3")

MOODS = {
    "clear-sky": {
        "bg": "FFFFFF",
        "surface": "F4F8FC",
        "surfaceAlt": "E8F1FA",
        "ice": "D9E9F7",
        "line": "D2E0EE",
        "lineSoft": "E6EEF6",
        "text": "10283F",
        "muted": "566B7E",
        "accent": "1668C7",
        "accentDeep": "0C3F7A",
        "highlight": "46BFEF",
        "series2": "A9C4DE",
        "positive": "0A7662",
        "positiveTint": "E3F4F0",
        "negative": "C2334A",
        "negativeTint": "FBE9EC",
        "warning": "9A5B00",
        "warningTint": "FFF2D9",
    },
    "aqua-mint": {
        "bg": "FFFFFF",
        "surface": "F3FAF9",
        "surfaceAlt": "E4F4F2",
        "ice": "D3EDEA",
        "line": "CDE2E0",
        "lineSoft": "E2EFEE",
        "text": "0F2E33",
        "muted": "526C6C",
        "accent": "0B7C83",
        "accentDeep": "0A4A52",
        "highlight": "4FD1C5",
        "series2": "A4CFCB",
        "positive": "2F6F1E",
        "positiveTint": "E8F3E3",
        "negative": "BF3653",
        "negativeTint": "FBE9EE",
        "warning": "94580A",
        "warningTint": "FDF1DC",
    },
    "polar-indigo": {
        "bg": "FFFFFF",
        "surface": "F5F7FD",
        "surfaceAlt": "E9EDFB",
        "ice": "DCE3F8",
        "line": "D3DAEE",
        "lineSoft": "E6EAF6",
        "text": "141B3D",
        "muted": "596183",
        "accent": "3F51C8",
        "accentDeep": "232C73",
        "highlight": "7FA4FF",
        "series2": "B4BFE6",
        "positive": "0B7466",
        "positiveTint": "E2F3F0",
        "negative": "B5304A",
        "negativeTint": "FBE9EC",
        "warning": "97590A",
        "warningTint": "FFF2D9",
    },
}

MOOD_LABELS = {
    "clear-sky": "Clear Sky",
    "aqua-mint": "Aqua Mint",
    "polar-indigo": "Polar Indigo",
}

# Text colours that sit on white or on the pale surfaces must reach WCAG AA for body text.
CONTRAST_PAIRS = (
    ("text", "bg"), ("text", "surface"), ("text", "ice"),
    ("muted", "bg"), ("muted", "surfaceAlt"),
    ("accent", "bg"), ("accent", "surface"),
    ("accentDeep", "surfaceAlt"), ("accentDeep", "ice"),
    ("muted", "surface"),
    ("positive", "bg"), ("positive", "surface"),
    ("negative", "bg"), ("negative", "surface"), ("negative", "negativeTint"),
    ("warning", "bg"), ("warning", "warningTint"),
)

MIN_FONT_PT = 8.0
FONT_LATIN = "Noto Sans"
EA_FONTS = {"en": "Noto Sans", "zh": "Noto Sans SC", "ja": "Noto Sans JP", "ko": "Noto Sans KR"}
LANG_TAGS = {"en": "en-US", "zh": "zh-CN", "ja": "ja-JP", "ko": "ko-KR"}


def _lin(channel: int) -> float:
    c = channel / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hex_rgb: str) -> float:
    r, g, b = (int(hex_rgb[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast(fg: str, bg: str) -> float:
    a, b = luminance(fg), luminance(bg)
    hi, lo = (a, b) if a >= b else (b, a)
    return (hi + 0.05) / (lo + 0.05)


def contrast_audit(pal: dict) -> dict:
    rows = []
    worst = 99.0
    for fg, bg in CONTRAST_PAIRS:
        ratio = contrast(pal[fg], pal[bg])
        worst = min(worst, ratio)
        rows.append({"fg": fg, "bg": bg, "ratio": round(ratio, 2), "pass": ratio >= 4.5})
    return {"minRatio": round(worst, 2), "allPass": all(r["pass"] for r in rows), "pairs": rows}


def grid(aspect: str) -> dict:
    """Slide size, margins and the 12-column grid in points."""
    wide = aspect != "4:3"
    width = 960.0 if wide else 720.0
    margin = 48.0 if wide else 38.0
    gutter = 16.0 if wide else 12.0
    cw = width - 2 * margin
    col = (cw - 11 * gutter) / 12.0
    return {
        "wide": wide, "W": width, "H": 540.0, "M": margin, "G": gutter, "CW": cw, "COL": col,
        "top": 110.0, "bottom": 492.0,
    }


def span(g: dict, start: int, count: int) -> tuple:
    """(x, w) of `count` grid columns starting at column `start` (0-based)."""
    x = g["M"] + start * (g["COL"] + g["G"])
    w = count * g["COL"] + (count - 1) * g["G"]
    return (round(x, 2), round(w, 2))
