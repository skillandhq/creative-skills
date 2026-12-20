"""Style tokens for the show package: load a look, pick the season palette, keep every text pair at 7:1.

Imported by render.py and the layer and motion modules. Colours and sizes come from assets/styles/<look>.json.
"""
from __future__ import annotations

import colorsys
import json
import math
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
LOOKS = ("marquee-night", "broadcast-desk", "lo-fi-studio")
DEFAULT_LOOK = "broadcast-desk"
TEXT_TARGET = 7.0
FIT_TARGET = 7.25
EDGE_TARGET = 1.6


def load_look(name: str) -> dict:
    return json.loads((SKILL_DIR / "assets" / "styles" / (name + ".json")).read_text(encoding="utf-8"))


def hex_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def rgb_hex(rgb) -> str:
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(round(c)))) for c in rgb[:3])


def is_hex(value) -> bool:
    return (isinstance(value, str) and len(value) == 7 and value.startswith("#")
            and all(c in "0123456789abcdefABCDEF" for c in value[1:]))


def luminance(rgb) -> float:
    def channel(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(c) for c in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b) -> float:
    la = luminance(hex_rgb(a) if isinstance(a, str) else a)
    lb = luminance(hex_rgb(b) if isinstance(b, str) else b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def lab_l(rgb) -> float:
    """CIE L* of an sRGB colour (D65)."""
    y = luminance(rgb)
    return 116 * (y ** (1 / 3)) - 16 if y > 0.008856 else 903.3 * y


def _shift(hex_value: str, lighter: bool, step: float) -> str:
    r, g, b = (c / 255.0 for c in hex_rgb(hex_value))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    l = min(1.0, l + step) if lighter else max(0.0, l - step)
    return rgb_hex(tuple(c * 255 for c in colorsys.hls_to_rgb(h, l, s)))


def fit_fill(fill: str, texts: tuple[str, str], target: float = FIT_TARGET, prefer: str | None = None
             ) -> tuple[str, str, bool]:
    """Choose the text colour with more contrast on `fill` (or the preferred one), then darken or lighten the
    fill (only when the pair is under 7:1) until it reaches the target with a little headroom. Returns (fill, text colour, changed)."""
    light, dark = texts
    text = light if contrast(fill, light) >= contrast(fill, dark) else dark
    if prefer in ("light", "dark"):
        text = light if prefer == "light" else dark
    adjusted = fill
    lighter = text == dark
    if contrast(adjusted, text) < TEXT_TARGET:
        for _ in range(100):
            if contrast(adjusted, text) >= target:
                break
            adjusted = _shift(adjusted, lighter, 0.01)
    return adjusted, text, adjusted.upper() != fill.upper()


def fit_text(text: str, fill: str, target: float = FIT_TARGET) -> tuple[str, bool]:
    """Move a secondary text colour away from its plate until the pair reaches the target."""
    lighter = luminance(hex_rgb(text)) >= luminance(hex_rgb(fill))
    adjusted = text
    if contrast(adjusted, fill) < TEXT_TARGET:
        for _ in range(100):
            if contrast(adjusted, fill) >= target:
                break
            adjusted = _shift(adjusted, lighter, 0.01)
    return adjusted, adjusted.upper() != text.upper()


def season_palette(look: dict, seed: int) -> str:
    order = look["palette_order"]
    return order[seed % len(order)]


def _combo(options: dict, keys: list, index: int) -> dict:
    picks = {}
    for key in reversed(keys):
        values = options[key]
        picks[key] = values[index % len(values)]
        index //= len(values)
    return picks


def _walk_step(options: dict, keys: list, total: int) -> int:
    """The stride through all combinations whose first three seeds differ from each other in the most keys."""
    best, best_score = 1, -1
    for step in range(1, total):
        if math.gcd(step, total) != 1:
            continue
        picks = [_combo(options, keys, (s * step) % total) for s in range(3)]
        score = min(sum(a[k] != b[k] for k in keys) for a, b in ((picks[0], picks[1]), (picks[0], picks[2]),
                                                                 (picks[1], picks[2])))
        if score > best_score:
            best, best_score = step, score
    return best


def season_rhythm(look: dict, seed: int) -> dict:
    options = look["variation"]
    keys = sorted(options)
    total = math.prod(len(options[k]) for k in keys)
    return _combo(options, keys, (seed * _walk_step(options, keys, total)) % total)


def palette_for(look: dict, palette_name: str, accent: str | None, notes: list) -> dict:
    """Resolve the palette, apply a brand accent and enforce 7:1 for every text pair listed in the look."""
    pal = dict(look["palettes"][palette_name])
    if accent:
        pal["accent"] = accent.upper()
    for pair in look["text_pairs"]:
        text_key, fill_key = pair["text"], pair["fill"]
        if pair.get("adjust") == "fill":
            fill, text, changed = fit_fill(pal[fill_key], (pal[pair["light"]], pal[pair["dark"]]),
                                           prefer=pair.get("prefer"))
            pal[fill_key + "_under_text"] = fill
            pal[text_key] = text
            if changed:
                notes.append("%s %s carries text, so it is shown as %s under text to keep 7:1."
                             % (fill_key, pal[fill_key], fill))
        else:
            fixed, changed = fit_text(pal[text_key], pal[fill_key])
            if changed:
                notes.append("%s %s was adjusted to %s to keep 7:1 on %s." % (text_key, pal[text_key], fixed, fill_key))
                pal[text_key] = fixed
    return pal


def contrast_table(look: dict, pal: dict) -> list[dict]:
    rows = []
    for pair in look["text_pairs"]:
        fill = pal.get(pair["fill"] + "_under_text", pal[pair["fill"]])
        rows.append({"text": pair["text"], "fill": pair["fill"], "text_colour": pal[pair["text"]],
                     "fill_colour": fill, "ratio": round(contrast(pal[pair["text"]], fill), 2),
                     "pass": contrast(pal[pair["text"]], fill) >= TEXT_TARGET})
    return rows
