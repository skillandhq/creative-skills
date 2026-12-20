"""Workbench styles, canvases and colour maths for the camera tour (pure data and functions)."""

from __future__ import annotations

import colorsys
import re
from typing import Any

VERSION = "0.9.0"
LANGS = ("en", "zh", "ja", "ko")
STYLES = ("studio", "drafting", "graphite")
HEX_RE = re.compile(r"^#?([0-9a-fA-F]{6})$")

# Each style is one workbench: bench colour, frame strokes, caption card and one accent.
STYLE_SETS: dict[str, dict[str, Any]] = {
    "studio": {
        "bench": "#E7E8EB", "benchHi": "#F4F5F7", "benchLo": "#D5D7DC", "haze": "#E7E8EB",
        "frame": "#FFFFFF", "stroke": "#1B1D22", "strokeSoft": "#B9BCC4", "chrome": "#F2F3F5",
        "card": "#FFFFFF", "ink": "#16181D", "muted": "#5A5F6B", "accent": "#2B50E8",
        "shadow": "rgba(22,24,29,0.22)", "dark": False,
    },
    "drafting": {
        "bench": "#E6E1D8", "benchHi": "#F2EEE6", "benchLo": "#D4CDBF", "haze": "#E6E1D8",
        "frame": "#FFFDF8", "stroke": "#26221C", "strokeSoft": "#B8AF9F", "chrome": "#EFEAE0",
        "card": "#FFFDF8", "ink": "#1F1C17", "muted": "#655D50", "accent": "#C63D22",
        "shadow": "rgba(38,34,28,0.24)", "dark": False,
    },
    "graphite": {
        "bench": "#2B2E34", "benchHi": "#3A3E46", "benchLo": "#1E2025", "haze": "#2B2E34",
        "frame": "#F4F5F7", "stroke": "#E9EBEF", "strokeSoft": "#6B717D", "chrome": "#DFE2E7",
        "card": "#17191D", "ink": "#F3F4F6", "muted": "#A9AFBA", "accent": "#62E3B4",
        "shadow": "rgba(0,0,0,0.5)", "dark": True,
    },
}

# Canvas geometry. `view` is the area the page may use above the caption zone; the camera
# looks at its centre (`ax`, `ay`). `d` is the perspective distance shared by every shot.
CANVASES: dict[str, dict[str, Any]] = {
    "16:9": {
        "ratio": "16:9", "file": "16x9", "width": 1920, "height": 1080, "cls": "c169",
        "safeZone": {"top": 54, "right": 96, "bottom": 54, "left": 96},
        "ax": 960, "ay": 452, "viewW": 1728, "viewH": 800, "d": 1700, "unit": 1.0,
        "minFontPx": 24, "pageSpan": 0.56,
    },
    "9:16": {
        "ratio": "9:16", "file": "9x16", "width": 1080, "height": 1920, "cls": "c916",
        "safeZone": {"top": 150, "right": 64, "bottom": 250, "left": 64},
        "ax": 540, "ay": 760, "viewW": 952, "viewH": 1130, "d": 2300, "unit": 1.18,
        "minFontPx": 28, "pageSpan": 0.9,
    },
}
RATIO_ORDER = ("16:9", "9:16")


def r(value: float, digits: int = 3) -> float:
    """Round without ever producing a negative zero."""
    out = round(float(value), digits)
    return 0.0 if out == 0 else out


def hex_rgb(value: str) -> tuple:
    match = HEX_RE.match(value.strip())
    raw = match.group(1) if match else "000000"
    return tuple(int(raw[i:i + 2], 16) for i in (0, 2, 4))


def rgb_hex(rgb: tuple) -> str:
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(round(c)))) for c in rgb)


def luminance(value: str) -> float:
    def lin(c: float) -> float:
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    red, green, blue = hex_rgb(value)
    return 0.2126 * lin(red) + 0.7152 * lin(green) + 0.0722 * lin(blue)


def contrast(a: str, b: str) -> float:
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def calibrate(colour: str, against: str, target: float = 4.5) -> tuple:
    """Shift lightness of `colour` in 1% steps until it reaches `target` against `against`."""
    if contrast(colour, against) >= target:
        return rgb_hex(hex_rgb(colour)), 0
    red, green, blue = (c / 255.0 for c in hex_rgb(colour))
    hue, light, sat = colorsys.rgb_to_hls(red, green, blue)
    direction = -1 if luminance(against) > 0.4 else 1
    for step in range(1, 101):
        trial = max(0.0, min(1.0, light + direction * step * 0.01))
        candidate = rgb_hex(tuple(c * 255.0 for c in colorsys.hls_to_rgb(hue, trial, sat)))
        if contrast(candidate, against) >= target:
            return candidate, step
    return ("#000000" if direction < 0 else "#FFFFFF"), 100


def on_colour(background: str) -> str:
    """Text colour placed on an accent chip."""
    return "#FFFFFF" if contrast("#FFFFFF", background) >= contrast("#111318", background) else "#111318"


def resolve_style(style: str, brand: dict | None) -> tuple:
    """Tokens for one style, with an optional brand colour calibrated to WCAG 4.5:1."""
    tokens = dict(STYLE_SETS[style])
    notes: dict[str, Any] = {"style": style, "brandApplied": False}
    primary = (brand or {}).get("primary")
    if isinstance(primary, str) and HEX_RE.match(primary.strip()):
        asked = rgb_hex(hex_rgb(primary))
        accent, steps = calibrate(asked, tokens["card"], 4.5)
        tokens["accent"] = accent
        notes.update({"brandApplied": True, "brandAsked": asked, "brandUsed": accent, "lightnessSteps": steps})
    tokens["onAccent"] = on_colour(tokens["accent"])
    notes["accent"] = tokens["accent"]
    notes["accentOnCard"] = r(contrast(tokens["accent"], tokens["card"]), 2)
    notes["onAccent"] = r(contrast(tokens["onAccent"], tokens["accent"]), 2)
    notes["inkOnCard"] = r(contrast(tokens["ink"], tokens["card"]), 2)
    notes["mutedOnCard"] = r(contrast(tokens["muted"], tokens["card"]), 2)
    return tokens, notes
