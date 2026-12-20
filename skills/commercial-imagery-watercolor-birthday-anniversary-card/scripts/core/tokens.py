"""Style tokens of the Watercolor Wash house style: pigments, sheet sizes and type roles."""

from __future__ import annotations

SUPPORTED_LANGS = ("en", "zh", "ja", "ko")
SUPPORTED_MOODS = ("peony-blush", "meadow-sun", "indigo-dusk")
SUPPORTED_MOTIFS = ("auto", "balloons", "cake", "bouquet", "wreath")
SUPPORTED_FORMATS = ("all", "print", "digital")
SUPPORTED_PRINT_SIZES = ("148x100", "a6", "5x7")
SUPPORTED_BACKS = ("note", "postcard", "none")
SUPPORTED_TONES = ("warm", "formal")
OCCASIONS = ("birthday", "anniversary")
ANNIVERSARY_KINDS = ("wedding", "together", "general")

BLEED_MM = 3
MARK_MARGIN_MM = 10
SAFE_MM = 5
UNITS_PER_MM = 10
PRINT_DPI = 300
MIN_PRINT_PT = 6.5

# trim size in millimetres
PRINT_SIZES = {
    "148x100": (148.0, 100.0, "148 x 100 mm"),
    "a6": (148.0, 105.0, "A6 148 x 105 mm"),
    "5x7": (177.8, 127.0, "5 x 7 in (177.8 x 127 mm)"),
}

MOODS = {
    "peony-blush": {
        "name": {"en": "Peony Blush", "zh": "芍药绯", "ja": "ピオニーブラッシュ", "ko": "피오니 블러시"},
        "paper": "#fbf7ee",
        "ink": "#43314a",
        "ink_soft": "#6a5a6c",
        "accent": "#b03a5e",
        "bloom": ("#cf3f6e", "#f58fa0"),
        "bloom2": ("#e8743f", "#f9bf8a"),
        "bloom3": ("#8a63b8", "#c9b0e4"),
        "leaf": ("#5f9e72", "#8db56a", "#3f8478"),
        "berry": "#b2385a",
        "heart": "#e2a13a",
        "wash": ("#f7b3b8", "#f9d49c", "#b9d8c2"),
        "sky": ("#e8587f", "#f29a5a", "#7fb6a2", "#a58bd0", "#f0c04a"),
        "cake": ("#fbe7c8", "#f08aa0", "#8fb7c9"),
        "flame": ("#f6c63a", "#ee7a36"),
        "string": "#6a5a6c",
    },
    "meadow-sun": {
        "name": {"en": "Meadow Sun", "zh": "原野晴", "ja": "メドウサン", "ko": "메도 선"},
        "paper": "#fbfaf0",
        "ink": "#2f4239",
        "ink_soft": "#5a6a60",
        "accent": "#b3541c",
        "bloom": ("#e88a1e", "#f9cf52"),
        "bloom2": ("#e2553f", "#f7a27e"),
        "bloom3": ("#4f8fcc", "#a9cdea"),
        "leaf": ("#6aa84f", "#a3bf4f", "#3d8a72"),
        "berry": "#d9482f",
        "heart": "#7a4a1e",
        "wash": ("#fbe08a", "#bfe0b0", "#a9d3e6"),
        "sky": ("#f2a51e", "#e85f48", "#5fa3d6", "#7dbb5e", "#f27fa0"),
        "cake": ("#fbedc6", "#f4846a", "#7fbf9c"),
        "flame": ("#f9d23c", "#ee6f2e"),
        "string": "#5a6a60",
    },
    "indigo-dusk": {
        "name": {"en": "Indigo Dusk", "zh": "靛蓝暮", "ja": "インディゴダスク", "ko": "인디고 더스크"},
        "paper": "#f8f6f1",
        "ink": "#28304f",
        "ink_soft": "#59607c",
        "accent": "#8d3470",
        "bloom": ("#3f55ae", "#8fa8e6"),
        "bloom2": ("#9c3f86", "#dc9cc4"),
        "bloom3": ("#e38a52", "#f7c9a0"),
        "leaf": ("#3f8f8c", "#6f9fb8", "#4f6f9c"),
        "berry": "#7a4fb0",
        "heart": "#d9a13a",
        "wash": ("#b9c4ee", "#e6bcd8", "#b4dcd9"),
        "sky": ("#4f63bf", "#a04a94", "#3f9c9a", "#e79a5c", "#8f7fd6"),
        "cake": ("#f4eadc", "#8f9be0", "#d98fb4"),
        "flame": ("#f7cf4a", "#ec7a3a"),
        "string": "#59607c",
    },
}

# CSS family stacks; the keys are private @font-face names bound by the local renderer.
FONT_STACKS = {
    "en": {"script": '"wc-script"', "hand": '"wc-hand"', "main": '"wc-script"'},
    "zh": {"script": '"wc-script"', "hand": '"wc-cjk","wc-hand"', "main": '"wc-cjk"'},
    "ja": {"script": '"wc-script"', "hand": '"wc-cjk","wc-hand"', "main": '"wc-cjk"'},
    "ko": {"script": '"wc-script"', "hand": '"wc-cjk","wc-hand"', "main": '"wc-cjk"'},
}


def print_geometry(size_key: str) -> dict:
    """Design-unit geometry (0.1 mm) of the bleed box, trim box and the marked sheet."""
    trim_w, trim_h, label = PRINT_SIZES[size_key]
    unit = UNITS_PER_MM
    bleed = BLEED_MM * unit
    width = int(round(trim_w * unit)) + 2 * bleed
    height = int(round(trim_h * unit)) + 2 * bleed
    scale = PRINT_DPI / 254.0
    return {
        "key": size_key,
        "label": label,
        "trim_mm": [trim_w, trim_h],
        "bleed_mm": BLEED_MM,
        "width": width,
        "height": height,
        "bleed": bleed,
        "safe": bleed + SAFE_MM * unit,
        "scale": scale,
        "pixels": [int(round(width * scale)), int(round(height * scale))],
        "sheet_mm": [trim_w + 2 * MARK_MARGIN_MM, trim_h + 2 * MARK_MARGIN_MM],
    }


def mix(a: str, b: str, t: float) -> str:
    """Blend two #rrggbb pigments."""
    ar, ag, ab = int(a[1:3], 16), int(a[3:5], 16), int(a[5:7], 16)
    br, bg, bb = int(b[1:3], 16), int(b[3:5], 16), int(b[5:7], 16)
    return "#%02x%02x%02x" % (
        int(round(ar + (br - ar) * t)), int(round(ag + (bg - ag) * t)), int(round(ab + (bb - ab) * t)))


def _lin(channel: int) -> float:
    c = channel / 255.0
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def contrast(a: str, b: str) -> float:
    """WCAG contrast ratio of two #rrggbb colours."""
    def lum(h: str) -> float:
        return 0.2126 * _lin(int(h[1:3], 16)) + 0.7152 * _lin(int(h[3:5], 16)) + 0.0722 * _lin(int(h[5:7], 16))
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)
