"""Program-drawn SVG: one hero motif per style (shared symbol) and geometric speaker placeholders."""

from __future__ import annotations

import hashlib
import math

ART_ID = "tw-art"


def _seed(text: str) -> list:
    return list(hashlib.sha256(str(text).encode("utf-8")).digest())


def _n(value: float) -> str:
    text = "%.1f" % value
    return text[:-2] if text.endswith(".0") else text


def _marquee(p: dict, seed: list) -> str:
    cx, cy = 600, 470
    hot = 2 + seed[2] % 3
    parts = []
    for i in range(8):
        radius = 150 + i * 112
        color = p["art1"] if i % 2 == 0 else p["art2"]
        width = 50
        parts.append('<circle cx="%d" cy="%d" r="%d" fill="none" stroke="%s" stroke-width="%d"/>' % (cx, cy, radius, color, width))
    angle = math.radians(250 + seed[3] % 70)
    orbit = 150 + (hot - 2) * 112
    parts.append('<circle cx="%d" cy="%d" r="92" fill="%s"/>' % (cx, cy, p["art3"]))
    parts.append('<circle cx="%s" cy="%s" r="30" fill="%s"/>' % (_n(cx + orbit * math.cos(angle)), _n(cy + orbit * math.sin(angle)), p["art3"]))
    return "".join(parts)


def _lecture(p: dict, seed: list) -> str:
    parts = []
    hot = 2 + seed[0] % 3
    for i in range(17):
        radius = 150 + i * 50
        if i == hot:
            parts.append('<circle cx="1000" cy="0" r="%d" fill="none" stroke="%s" stroke-width="7"/>' % (radius, p["art3"]))
        elif i % 3 == 1:
            parts.append('<circle cx="1000" cy="0" r="%d" fill="none" stroke="%s" stroke-width="13" stroke-dasharray="4 %d"/>' % (radius, p["art1"], 15 + i))
        else:
            parts.append('<circle cx="1000" cy="0" r="%d" fill="none" stroke="%s" stroke-width="1.8"/>' % (radius, p["art1"]))
    for k in range(5):
        angle = math.radians(100 + k * 20 + seed[1] % 8)
        parts.append('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-width="1.8"/>' % (
            _n(1000 + 150 * math.cos(angle)), _n(150 * math.sin(angle)),
            _n(1000 + 950 * math.cos(angle)), _n(950 * math.sin(angle)), p["art1"]))
    parts.append('<circle cx="1000" cy="0" r="96" fill="%s"/>' % p["art3"])
    return "".join(parts)


def _night(p: dict, seed: list) -> str:
    # Halftone disc: dots shrink from the centre (700, 320) out to radius 300, then fade to nothing.
    cx, cy = 700.0, 320.0
    core_r = 90 + seed[0] % 50
    shift = (seed[1] % 2) * 20
    lit, hot = [], []
    pitch = 40
    for row in range(-2, 20):
        for col in range(5, 30):
            x, y = col * pitch + (shift if row % 2 else 0), row * pitch
            dist = math.hypot(x - cx, y - cy)
            if dist > 300:
                continue
            radius = 3.0 + 13.0 * (1.0 - dist / 300.0) ** 0.75
            mark = '<circle cx="%d" cy="%d" r="%s"/>' % (x, y, _n(radius))
            (hot if dist < core_r else lit).append(mark)
    return '<g fill="%s">%s</g><g fill="%s">%s</g>' % (p["art2"], "".join(lit), p["art3"], "".join(hot))


def shared_defs(style: str, palette: dict, seed_text: str) -> str:
    """One hidden SVG holding the hero motif; cards reference it by fragment and crop it."""
    seed = _seed(seed_text)
    drawing = {"marquee": _marquee, "lecture-hall": _lecture, "night-signal": _night}[style](palette, seed)
    return ('<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>'
            '<symbol id="%s" viewBox="0 0 1000 1000" overflow="visible">%s</symbol></defs></svg>' % (ART_ID, drawing))


def art_use(left: float, top: float, size: float) -> str:
    """Place the motif: `left`, `top`, `size` in card units (em)."""
    box = "left:%s;top:%s;width:%s;height:%s" % tuple("calc(var(--u)*%s)" % _n(v) for v in (left, top, size, size))
    return ('<svg class="art" style="%s" viewBox="0 0 1000 1000" overflow="visible" aria-hidden="true">'
            '<use href="#%s"/></svg>' % (box, ART_ID))


def avatar(name: str, palette: dict, css_class: str = "av") -> str:
    """Geometric stand-in for a speaker portrait, varied by a hash of the name."""
    seed = _seed(name)
    plate, body, head, extra = palette["av_plate"], palette["av_body"], palette["av_head"], palette["av_extra"]
    head_x = 50 + (seed[0] % 7) - 3
    head_r = 17 + seed[1] % 4
    shape = seed[2] % 3
    parts = ['<rect width="100" height="100" fill="%s"/>' % plate]
    corner = seed[3] % 4
    cxs, cys = (16, 84, 16, 84)[corner], (18, 18, 82, 20)[corner]
    kind = seed[4] % 3
    if kind == 0:
        parts.append('<circle cx="%d" cy="%d" r="24" fill="%s"/>' % (cxs, cys, extra))
    elif kind == 1:
        parts.append('<rect x="%d" y="%d" width="34" height="34" fill="%s" transform="rotate(%d %d %d)"/>' % (cxs - 17, cys - 17, extra, 12 + seed[5] % 30, cxs, cys))
    else:
        parts.append('<circle cx="%d" cy="%d" r="26" fill="none" stroke="%s" stroke-width="7"/>' % (cxs, cys, extra))
    if shape == 0:
        parts.append('<ellipse cx="50" cy="104" rx="38" ry="40" fill="%s"/>' % body)
    elif shape == 1:
        parts.append('<rect x="14" y="66" width="72" height="60" rx="26" fill="%s"/>' % body)
    else:
        parts.append('<path d="M10 104 L28 66 H72 L90 104 Z" fill="%s"/>' % body)
    parts.append('<circle cx="%d" cy="42" r="%d" fill="%s"/>' % (head_x, head_r, head))
    return '<svg class="%s" viewBox="0 0 100 100" role="img" aria-label="placeholder">%s</svg>' % (css_class, "".join(parts))
