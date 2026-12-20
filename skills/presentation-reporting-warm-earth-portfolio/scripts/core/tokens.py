"""Style tokens of Warm Earth Neutral Portfolio: moods, type, page geometry, paper grain.

Pure constants and small colour helpers. Everything a slide needs is copied from here into the
Slide IR, so only the mood that a brief selects ever leaves this module.
"""

from __future__ import annotations

VALID_MOODS = ("terracotta", "olive-grove", "kiln-charcoal")
VALID_LANGS = ("en", "zh", "ja", "ko")
VALID_PAPERS = ("grain", "plain")
DEFAULT_MOOD = "terracotta"

PAGE_W = 960.0
PAGE_H = 540.0
MARGIN = 56.0
MIN_FONT_PT = 9.0
MAX_PROJECTS = 8
MAX_IMAGES_PER_PROJECT = 3
MAX_RAW_BYTES = 236000

SERIF = "Noto Serif"
SANS = "Noto Sans"
EA_SANS = {"en": "Noto Sans SC", "zh": "Noto Sans SC", "ja": "Noto Sans JP", "ko": "Noto Sans KR"}
EA_SERIF = {"en": "Noto Serif SC", "zh": "Noto Serif SC", "ja": "Noto Serif JP", "ko": "Noto Serif KR"}
LANG_TAGS = {"en": "en-US", "zh": "zh-CN", "ja": "ja-JP", "ko": "ko-KR"}

MOOD_LABELS = {
    "terracotta": "Terracotta",
    "olive-grove": "Olive Grove",
    "kiln-charcoal": "Kiln Charcoal",
}

# paper: page ground; deep: quiet panels; slab: block behind pictures; ink: text; muted: captions;
# line: hairlines; accent: labels, seal, numbers; second: small counter-accent; closing: last page.
MOODS = {
    "terracotta": {
        "paper": "F3EBDD", "deep": "E9DDC9", "slab": "DCC6A6", "ink": "2D2925", "muted": "6A5F53",
        "line": "CDBDA3", "accent": "A6461F", "second": "5F6238", "onAccent": "FBF4E8",
        "closing": "A6461F", "closingInk": "FBF4E8", "closingMuted": "FAEADD", "dark": False,
    },
    "olive-grove": {
        "paper": "F1ECDD", "deep": "E3DEC6", "slab": "CFCBA6", "ink": "2B2A22", "muted": "63604F",
        "line": "C6C2A2", "accent": "596027", "second": "A04A24", "onAccent": "F8F5E6",
        "closing": "4A5122", "closingInk": "F8F5E6", "closingMuted": "DDE0BE", "dark": False,
    },
    "kiln-charcoal": {
        "paper": "2A2622", "deep": "35302B", "slab": "4A4038", "ink": "F1E7D6", "muted": "BDB09D",
        "line": "574C42", "accent": "E39A72", "second": "B9BC84", "onAccent": "2A2622",
        "closing": "D9C3A0", "closingInk": "2A2622", "closingMuted": "4E443A", "dark": True,
    },
}

# Grain of the paper ground. The local writer turns these numbers into one small tile image.
PAPER_GRAIN = {
    "terracotta": {"tile": 256, "amp": 7, "fibre": 5, "seed": 17801},
    "olive-grove": {"tile": 256, "amp": 7, "fibre": 5, "seed": 17802},
    "kiln-charcoal": {"tile": 256, "amp": 5, "fibre": 3, "seed": 17803},
}


def _lin(channel: int) -> float:
    c = channel / 255.0
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hex_rgb: str) -> float:
    r, g, b = int(hex_rgb[0:2], 16), int(hex_rgb[2:4], 16), int(hex_rgb[4:6], 16)
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast(fg: str, bg: str) -> float:
    a, b = luminance(fg), luminance(bg)
    hi, lo = (a, b) if a >= b else (b, a)
    return (hi + 0.05) / (lo + 0.05)


def contrast_audit(pal: dict) -> list:
    pairs = (
        ("ink", "paper"), ("muted", "paper"), ("accent", "paper"), ("second", "paper"),
        ("ink", "deep"), ("muted", "deep"), ("accent", "deep"),
        ("onAccent", "accent"), ("closingInk", "closing"), ("closingMuted", "closing"),
    )
    rows = []
    for fg, bg in pairs:
        ratio = contrast(pal[fg], pal[bg])
        rows.append({"text": fg, "ground": bg, "ratio": round(ratio, 2), "pass": ratio >= 4.5})
    return rows
