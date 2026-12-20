"""Deterministic hand-drawn SVG primitives, original minimalist stick-figure characters, and doodle icons.

All artwork is 100% procedural vector math using CRC-32 seeded organic marker jitter.
Zero external assets, zero copied characters.
"""

from __future__ import annotations

import html
import json
import math
import random
import sys
import zlib

sys.dont_write_bytecode = True


def _rng(*parts) -> random.Random:
    payload = json.dumps(parts, default=str).encode("utf-8")
    return random.Random(zlib.crc32(payload))


def _f(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def sketch_rect_path(x0: float, y0: float, x1: float, y1: float, seed, jitter: float = 1.8, passes: int = 2) -> str:
    """Double-pass hand-drawn rectangle outline with gentle curve and corner overshoot."""
    rng = _rng("box", seed)
    segs: list[str] = []
    for p in range(passes):
        j = jitter * (1.0 if p == 0 else 1.35)
        corners = [
            (x0 + rng.uniform(-j, j), y0 + rng.uniform(-j, j)),
            (x1 + rng.uniform(-j, j), y0 + rng.uniform(-j, j)),
            (x1 + rng.uniform(-j, j), y1 + rng.uniform(-j, j)),
            (x0 + rng.uniform(-j, j), y1 + rng.uniform(-j, j)),
        ]
        for k in range(4):
            (ax, ay), (bx, by) = corners[k], corners[(k + 1) % 4]
            length = math.hypot(bx - ax, by - ay) or 1.0
            ux, uy = (bx - ax) / length, (by - ay) / length
            o1, o2 = rng.uniform(0.8, 3.6), rng.uniform(1.4, 4.8)
            sx, sy = ax - ux * o1, ay - uy * o1
            ex, ey = bx + ux * o2, by + uy * o2
            bend = rng.uniform(-j, j) * 1.35
            mx = (sx + ex) / 2.0 - uy * bend
            my = (sy + ey) / 2.0 + ux * bend
            segs.append(f"M{_f(sx)} {_f(sy)}Q{_f(mx)} {_f(my)} {_f(ex)} {_f(ey)}")
    return "".join(segs)


def sketch_box_svg(
    w: float,
    h: float,
    ink: str,
    wash: str,
    seed,
    *,
    card_fill: str = "#FFFFFF",
    stroke_width: float = 3.4,
    dashed: bool = False,
    border_color: str | None = None,
) -> str:
    """Return an overlay SVG with offset pastel marker shadow, crisp card fill, and hand-drawn border."""
    pad = 10.0
    vw, vh = w + pad * 2 + 12.0, h + pad * 2 + 12.0
    rng = _rng("wash", seed)
    dx, dy = 11.0, 11.0
    pts = [
        (pad + dx + rng.uniform(-2.5, 2.5), pad + dy + rng.uniform(-2, 2)),
        (pad + w + dx + rng.uniform(-2.5, 2.5), pad + dy + rng.uniform(-2, 2)),
        (pad + w + dx + rng.uniform(-2, 2), pad + h + dy + rng.uniform(-2.5, 2.5)),
        (pad + dx + rng.uniform(-2, 2), pad + h + dy + rng.uniform(-2.5, 2.5)),
    ]
    poly = " ".join(f"{_f(x)},{_f(y)}" for x, y in pts)
    d = sketch_rect_path(pad, pad, pad + w, pad + h, seed, jitter=1.9, passes=1 if dashed else 2)
    dash_attr = ' stroke-dasharray="12 8"' if dashed else ""
    stroke_col = border_color or ink
    return (
        f'<svg class="ms-card-svg" viewBox="0 0 {_f(vw)} {_f(vh)}" preserveAspectRatio="none" aria-hidden="true">'
        f'<polygon points="{poly}" fill="{wash}" opacity="0.96"/>'
        f'<rect x="{_f(pad)}" y="{_f(pad)}" width="{_f(w)}" height="{_f(h)}" rx="6" fill="{card_fill}"/>'
        f'<path d="{d}" fill="none" stroke="{stroke_col}" stroke-width="{_f(stroke_width)}" '
        f'stroke-linecap="round" stroke-linejoin="round"{dash_attr}/>'
        f"</svg>"
    )


def step_badge_svg(fill: str, ink: str, seed) -> str:
    """Hand-drawn circular marker badge with double ink loop."""
    rng = _rng("badge", seed)
    cx, cy, r = 37.0, 37.0, 31.0
    start = rng.uniform(0, math.tau)
    pts = []
    for k in range(28):
        a = start + k / 26.0 * (math.tau + 0.45)
        rr = r * (1.0 + rng.uniform(-0.045, 0.045))
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    loop = "M" + " L".join(f"{_f(x)} {_f(y)}" for x, y in pts)
    return (
        f'<svg viewBox="0 0 74 74" aria-hidden="true">'
        f'<circle cx="{_f(cx + 2.5)}" cy="{_f(cy + 2.5)}" r="{_f(r - 1.5)}" fill="{fill}"/>'
        f'<path d="{loop}" fill="none" stroke="{ink}" stroke-width="3.6" '
        f'stroke-linecap="round" stroke-linejoin="round"/>'
        f"</svg>"
    )


def marker_oval_stamp_svg(text: str, accent: str, ink: str, fill: str, seed) -> str:
    """Hand-drawn marker oval ring around a short emphasized callout stamp."""
    rng = _rng("oval", seed, text)
    safe = html.escape(text)
    units = sum(1.85 if ord(ch) > 0x2E7F else 1.0 for ch in text)
    w = max(176, min(300, int(60 + units * 18)))
    h = 78
    cx, cy = w / 2.0, h / 2.0
    rx, ry = w / 2.0 - 10.0, h / 2.0 - 9.0
    start = rng.uniform(-0.4, 0.4)
    pts = []
    for k in range(30):
        a = start + k / 27.0 * (math.tau + 0.55)
        jx = rx * (1.0 + rng.uniform(-0.04, 0.04))
        jy = ry * (1.0 + rng.uniform(-0.06, 0.06))
        pts.append((cx + jx * math.cos(a), cy + jy * math.sin(a)))
    ring = "M" + " L".join(f"{_f(x)} {_f(y)}" for x, y in pts)
    return (
        f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" aria-hidden="true">'
        f'<ellipse cx="{_f(cx + 2)}" cy="{_f(cy + 2)}" rx="{_f(rx - 3)}" ry="{_f(ry - 2)}" fill="{fill}" opacity="0.95"/>'
        f'<path d="{ring}" fill="none" stroke="{accent}" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<text x="{_f(cx)}" y="{_f(cy + 10)}" text-anchor="middle" fill="{ink}" '
        f'font-family="var(--font-marker)" font-size="29" font-weight="700">{safe}</text>'
        f"</svg>"
    )


def marker_underline_svg(width: int, color: str, seed) -> str:
    """Expressive hand-drawn double-pass marker underline."""
    rng = _rng("ul", seed, width)
    y1 = 10.0 + rng.uniform(-1.5, 1.5)
    y2 = 9.0 + rng.uniform(-1.5, 1.5)
    cy = 5.0 + rng.uniform(-2.0, 2.0)
    d1 = f"M4 {_f(y1)} Q{_f(width * 0.5)} {_f(cy)} {_f(width - 4)} {_f(y2)}"
    d2 = f"M14 {_f(y1 + 5.5)} Q{_f(width * 0.52)} {_f(cy + 6.5)} {_f(width - 12)} {_f(y2 + 4.5)}"
    return (
        f'<svg width="{width}" height="20" viewBox="0 0 {width} 20" aria-hidden="true">'
        f'<path d="{d1}" fill="none" stroke="{color}" stroke-width="4.6" stroke-linecap="round"/>'
        f'<path d="{d2}" fill="none" stroke="{color}" stroke-width="2.6" stroke-linecap="round" opacity="0.78"/>'
        f"</svg>"
    )


def marker_arrow_svg(w: int, h: int, color: str, seed, direction: str = "right") -> str:
    """Organic hand-drawn curved marker arrow (right, down, or curved-right)."""
    rng = _rng("arr", seed, direction)
    j = rng.uniform(-2.0, 2.0)
    if direction == "down":
        x = w / 2.0
        body = f"M{_f(x + j)} 6 Q{_f(x + 8 + j)} {_f(h * 0.5)} {_f(x - j)} {_f(h - 14)}"
        head = f"M{_f(x - 10)} {_f(h - 24)} L{_f(x - j)} {_f(h - 11)} L{_f(x + 11)} {_f(h - 23)}"
    elif direction == "curved-right":
        body = f"M10 {_f(h * 0.72)} Q{_f(w * 0.45)} {_f(h * 0.12 + j)} {_f(w - 16)} {_f(h * 0.48)}"
        head = f"M{_f(w - 30)} {_f(h * 0.30)} L{_f(w - 13)} {_f(h * 0.49)} L{_f(w - 28)} {_f(h * 0.68)}"
    else:
        y = h / 2.0
        body = f"M8 {_f(y + j)} Q{_f(w * 0.5)} {_f(y - 7 + j)} {_f(w - 14)} {_f(y - j)}"
        head = f"M{_f(w - 26)} {_f(y - 11)} L{_f(w - 11)} {_f(y - j)} L{_f(w - 25)} {_f(y + 11)}"
    return (
        f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" aria-hidden="true">'
        f'<path d="{body}" fill="none" stroke="{color}" stroke-width="4.4" stroke-linecap="round"/>'
        f'<path d="{head}" fill="none" stroke="{color}" stroke-width="4.4" stroke-linecap="round" stroke-linejoin="round"/>'
        f"</svg>"
    )


def marker_check_svg(color: str, seed) -> str:
    rng = _rng("chk", seed)
    j = rng.uniform(-1.0, 1.0)
    return (
        f'<svg class="ms-bullet-mark" viewBox="0 0 28 28" aria-hidden="true">'
        f'<path d="M5 {_f(14.5 + j)} L{_f(11.5 + j)} 21.5 L23.5 {_f(6.5 - j)}" '
        f'fill="none" stroke="{color}" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round"/>'
        f"</svg>"
    )


def marker_cross_svg(color: str, seed) -> str:
    rng = _rng("crs", seed)
    j = rng.uniform(-1.0, 1.0)
    return (
        f'<svg class="ms-bullet-mark" viewBox="0 0 28 28" aria-hidden="true">'
        f'<path d="M6 {_f(6 + j)} L22 {_f(22 - j)} M22 {_f(6 - j)} L6 {_f(22 + j)}" '
        f'fill="none" stroke="{color}" stroke-width="4.0" stroke-linecap="round"/>'
        f"</svg>"
    )


def swipe_arrow_svg(color: str, seed) -> str:
    return marker_arrow_svg(56, 30, color, ("swipe", seed), direction="right")


def page_doodle_accents_svg(w: int, h: int, accent: str, highlight: str, dot: str, seed) -> str:
    """Subtle handmade margin flourishes (notebook corner ticks + tiny marker stars) outside keepout zones."""
    rng = _rng("bg", seed, w, h)
    y_rule = 136 if h >= 1400 else 126
    y_star = y_rule + 28 + rng.uniform(-5, 5)
    return (
        f'<svg class="ms-bg-svg" viewBox="0 0 {w} {h}" aria-hidden="true">'
        # Faint top sketchbook margin rule (cleanly below header & left of top-right 160x100 keepout)
        f'<path d="M60 {y_rule} Q440 {y_rule - 3} 865 {y_rule + 1}" fill="none" stroke="{dot}" stroke-width="2.2" stroke-dasharray="10 9" stroke-linecap="round"/>'
        # Subtle bottom sketchbook margin rule (right of bottom-left 120x120 keepout)
        f'<path d="M150 {h - 94} Q610 {h - 97} {w - 58} {h - 93}" fill="none" stroke="{dot}" stroke-width="2.2" stroke-dasharray="10 9" stroke-linecap="round"/>'
        # Tiny four-point hand-drawn sparkle near upper-right safe margin (below top-right keepout)
        f'<path d="M{w - 72} {_f(y_star - 13)} L{w - 72} {_f(y_star + 13)} M{w - 85} {_f(y_star)} L{w - 59} {_f(y_star)}" '
        f'stroke="{accent}" stroke-width="3.4" stroke-linecap="round" opacity="0.68"/>'
        f'<circle cx="{w - 48}" cy="{_f(y_star + 19)}" r="6" fill="{highlight}" stroke="{accent}" stroke-width="2.2" opacity="0.78"/>'
        f"</svg>"
    )


# ------------------------------------------------------------------ 24 original marker doodle icons

ICON_PATHS: dict[str, str] = {
    "lightbulb": "M28 10 C20 10 15 16 15 23 C15 28 18 31 21 34 L21 39 L35 39 L35 34 C38 31 41 28 41 23 C41 16 36 10 28 10 Z M22 44 L34 44 M28 4 L28 7 M9 22 L12 22 M44 22 L47 22 M14 10 L16 12 M42 10 L40 12",
    "shield": "M28 8 L44 14 L42 30 C41 39 35 45 28 49 C21 45 15 39 14 30 L12 14 Z M21 28 L26 33 L36 22",
    "checklist": "M14 10 L42 10 L42 46 L14 46 Z M20 20 L23 23 L28 17 M31 21 L38 21 M20 31 L23 34 L28 28 M31 32 L38 32 M22 6 L34 6",
    "folder": "M8 15 L23 15 L27 20 L48 20 L46 44 L10 44 Z M16 28 L38 28 M16 35 L32 35",
    "magnifier": "M25 12 C17 12 12 17 12 25 C12 33 17 38 25 38 C33 38 38 33 38 25 C38 17 33 12 25 12 Z M35 35 L46 46",
    "rocket": "M38 10 C30 12 22 19 18 29 L27 38 C37 34 44 26 46 18 Z M18 29 L11 31 L14 37 M27 38 L25 45 L19 42 M33 21 A3 3 0 1 0 33.1 21",
    "compass": "M28 8 C17 8 8 17 8 28 C8 39 17 48 28 48 C39 48 48 39 48 28 C48 17 39 8 28 8 Z M35 20 L24 25 L21 36 L32 31 Z",
    "gear": "M28 19 C23 19 19 23 19 28 C19 33 23 37 28 37 C33 37 37 33 37 28 C37 23 33 19 28 19 Z M28 9 L28 15 M28 41 L28 47 M9 28 L15 28 M41 28 L47 28 M15 15 L19 19 M37 37 L41 41 M41 15 L37 19 M19 37 L15 41",
    "globe": "M28 9 C17 9 9 17 9 28 C9 39 17 47 28 47 C39 47 47 39 47 28 C47 17 39 9 28 9 Z M10 28 L46 28 M28 9 C22 16 22 40 28 47 M28 9 C34 16 34 40 28 47",
    "clock": "M28 9 C17 9 9 17 9 28 C9 39 17 47 28 47 C39 47 47 39 47 28 C47 17 39 9 28 9 Z M28 17 L28 29 L37 33",
    "book": "M10 13 C16 11 23 12 28 16 C33 12 40 11 46 13 L46 43 C40 41 33 42 28 45 C23 42 16 41 10 43 Z M28 16 L28 45",
    "sparkle": "M28 7 L31 23 L47 28 L31 33 L28 49 L25 33 L9 28 L25 23 Z",
    "target": "M28 9 C17 9 9 17 9 28 C9 39 17 47 28 47 C39 47 47 39 47 28 C47 17 39 9 28 9 Z M28 18 C22 18 18 22 18 28 C18 34 22 38 28 38 C34 38 38 34 38 28 C38 22 34 18 28 18 Z M28 26 A2 2 0 1 0 28.1 26",
    "lock": "M15 25 L41 25 L41 46 L15 46 Z M20 25 L20 18 C20 12 24 9 28 9 C32 9 36 12 36 18 L36 25 M28 33 L28 39",
    "layers": "M28 10 L47 20 L28 30 L9 20 Z M10 29 L28 38 L46 29 M10 37 L28 46 L46 37",
    "chat": "M10 13 L46 13 L46 37 L24 37 L14 45 L16 37 L10 37 Z M18 22 L38 22 M18 29 L31 29",
    "pen": "M14 42 L18 30 L38 10 L46 18 L26 38 Z M33 15 L41 23 M12 44 L22 44",
    "bookmark": "M15 9 L41 9 L41 47 L28 38 L15 47 Z",
    "code": "M21 17 L11 28 L21 39 M35 17 L45 28 L35 39 M31 13 L25 43",
    "chart": "M10 44 L46 44 M15 44 L15 29 M24 44 L24 21 M33 44 L33 25 M42 44 L42 13",
    "puzzle": "M12 16 L24 16 C24 11 32 11 32 16 L42 16 L42 26 C47 26 47 34 42 34 L42 44 L12 44 Z",
    "arrow_loop": "M14 26 C14 17 21 11 30 11 C38 11 43 16 45 22 M45 14 L45 23 L36 22 M42 30 C42 39 35 45 26 45 C18 45 13 40 11 34 M11 42 L11 33 L20 34",
    "flag": "M15 47 L15 10 L43 15 L36 23 L43 31 L15 32",
    "heart_note": "M28 44 C15 35 10 26 10 19 C10 13 15 10 20 10 C24 10 27 13 28 16 C29 13 32 10 36 10 C41 10 46 13 46 19 C46 26 41 35 28 44 Z",
}


def draw_icon_svg(name: str, ink: str, highlight: str, size: int = 56) -> str:
    """Single-stroke marker icon sitting over an offset pastel marker dot."""
    path = ICON_PATHS.get(name, ICON_PATHS["lightbulb"])
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 56 56" aria-hidden="true">'
        f'<circle cx="33" cy="31" r="18" fill="{highlight}" opacity="0.92"/>'
        f'<path d="{path}" fill="none" stroke="{ink}" stroke-width="3.2" '
        f'stroke-linecap="round" stroke-linejoin="round"/>'
        f"</svg>"
    )


# ------------------------------------------------------------------ 8 original minimalist marker stick-figure poses

def draw_figure_svg(pose: str, ink: str, accent: str, highlight: str, card: str, seed, width: int = 190, height: int = 210) -> str:
    """Original minimalist hand-drawn stick-figure character with thick round marker strokes.

    100% original procedural vector shapes on a 190x210 viewBox.
    """
    rng = _rng("fig", pose, seed)
    tilt = rng.uniform(-2.0, 2.0)

    # Shared friendly sketched head & grounded shadow ellipse
    ground = f'<ellipse cx="88" cy="196" rx="52" ry="9" fill="{highlight}" opacity="0.85"/>'
    head = (
        f'<circle cx="84" cy="58" r="24" fill="{card}" stroke="{ink}" stroke-width="4.8"/>'
        # Friendly minimalist eyes + smile
        f'<circle cx="77" cy="55" r="2.6" fill="{ink}"/>'
        f'<circle cx="92" cy="55" r="2.6" fill="{ink}"/>'
        f'<path d="M77 65 Q85 72 93 64" fill="none" stroke="{ink}" stroke-width="3.4" stroke-linecap="round"/>'
    )
    torso_legs = (
        f'<path d="M84 82 Q82 114 85 140" fill="none" stroke="{ink}" stroke-width="5.2" stroke-linecap="round"/>'
        f'<path d="M85 140 Q74 166 64 191" fill="none" stroke="{ink}" stroke-width="5.2" stroke-linecap="round"/>'
        f'<path d="M85 140 Q98 166 109 191" fill="none" stroke="{ink}" stroke-width="5.2" stroke-linecap="round"/>'
        # Little pastel scarf / accent knot for warmth & visual identity
        f'<path d="M73 84 Q85 90 96 84" fill="none" stroke="{accent}" stroke-width="7.0" stroke-linecap="round"/>'
    )

    if pose == "lightbulb":
        arms = (
            f'<path d="M83 96 Q60 108 55 128" fill="none" stroke="{ink}" stroke-width="5.0" stroke-linecap="round"/>'
            f'<path d="M85 96 Q112 92 126 74" fill="none" stroke="{ink}" stroke-width="5.0" stroke-linecap="round"/>'
        )
        prop = (
            f'<circle cx="144" cy="40" r="20" fill="{highlight}" stroke="{ink}" stroke-width="4.0"/>'
            f'<path d="M137 59 L151 59 M139 65 L149 65" stroke="{ink}" stroke-width="3.6" stroke-linecap="round"/>'
            f'<path d="M144 10 L144 15 M116 38 L121 38 M167 38 L172 38 M124 19 L128 23 M164 19 L160 23" '
            f'stroke="{accent}" stroke-width="3.6" stroke-linecap="round"/>'
        )
    elif pose == "magnifying":
        arms = (
            f'<path d="M83 98 Q62 114 58 134" fill="none" stroke="{ink}" stroke-width="5.0" stroke-linecap="round"/>'
            f'<path d="M85 98 Q112 104 128 96" fill="none" stroke="{ink}" stroke-width="5.0" stroke-linecap="round"/>'
        )
        prop = (
            f'<circle cx="147" cy="76" r="22" fill="{highlight}" fill-opacity="0.72" stroke="{ink}" stroke-width="4.4"/>'
            f'<path d="M132 92 L119 109" stroke="{accent}" stroke-width="6.4" stroke-linecap="round"/>'
            f'<path d="M140 67 Q147 64 154 69" fill="none" stroke="{card}" stroke-width="3.2" stroke-linecap="round"/>'
        )
    elif pose == "checklist":
        arms = (
            f'<path d="M83 98 Q62 108 58 126" fill="none" stroke="{ink}" stroke-width="5.0" stroke-linecap="round"/>'
            f'<path d="M85 98 Q106 106 118 102" fill="none" stroke="{ink}" stroke-width="5.0" stroke-linecap="round"/>'
        )
        prop = (
            f'<rect x="116" y="74" width="54" height="68" rx="6" fill="{card}" stroke="{ink}" stroke-width="4.0"/>'
            f'<rect x="131" y="67" width="24" height="12" rx="4" fill="{accent}" stroke="{ink}" stroke-width="3.2"/>'
            f'<path d="M124 94 L129 99 L137 90 M142 95 L161 95" fill="none" stroke="{accent}" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="M124 112 L129 117 L137 108 M142 113 L161 113" fill="none" stroke="{accent}" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="M124 129 L157 129" fill="none" stroke="{ink}" stroke-width="3.2" stroke-linecap="round"/>'
        )
    elif pose == "building":
        arms = (
            f'<path d="M83 98 Q66 110 54 104" fill="none" stroke="{ink}" stroke-width="5.0" stroke-linecap="round"/>'
            f'<path d="M85 98 Q108 108 126 104" fill="none" stroke="{ink}" stroke-width="5.0" stroke-linecap="round"/>'
        )
        prop = (
            f'<rect x="122" y="84" width="38" height="32" rx="5" fill="{highlight}" stroke="{ink}" stroke-width="4.0"/>'
            f'<rect x="134" y="54" width="34" height="28" rx="5" fill="{card}" stroke="{accent}" stroke-width="4.0"/>'
            f'<path d="M142 68 L160 68 M132 100 L150 100" stroke="{ink}" stroke-width="3.2" stroke-linecap="round"/>'
        )
    elif pose == "compare":
        arms = (
            f'<path d="M83 98 Q56 102 36 94" fill="none" stroke="{ink}" stroke-width="5.0" stroke-linecap="round"/>'
            f'<path d="M85 98 Q114 96 138 88" fill="none" stroke="{ink}" stroke-width="5.0" stroke-linecap="round"/>'
        )
        prop = (
            f'<rect x="14" y="64" width="34" height="32" rx="5" fill="{card}" stroke="{ink}" stroke-width="3.6" stroke-dasharray="6 4"/>'
            f'<path d="M24 74 L38 88 M38 74 L24 88" stroke="{ink}" stroke-width="3.2" stroke-linecap="round"/>'
            f'<rect x="132" y="56" width="38" height="36" rx="5" fill="{highlight}" stroke="{accent}" stroke-width="4.0"/>'
            f'<path d="M141 75 L148 82 L161 66" fill="none" stroke="{accent}" stroke-width="3.8" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    elif pose == "celebrate":
        arms = (
            f'<path d="M83 96 Q58 80 42 54" fill="none" stroke="{ink}" stroke-width="5.0" stroke-linecap="round"/>'
            f'<path d="M85 96 Q112 78 128 52" fill="none" stroke="{ink}" stroke-width="5.0" stroke-linecap="round"/>'
        )
        prop = (
            f'<path d="M36 30 L36 46 M28 38 L44 38" stroke="{accent}" stroke-width="3.8" stroke-linecap="round"/>'
            f'<path d="M142 28 L142 46 M133 37 L151 37" stroke="{accent}" stroke-width="3.8" stroke-linecap="round"/>'
            f'<circle cx="156" cy="64" r="7" fill="{highlight}" stroke="{ink}" stroke-width="3.0"/>'
        )
    elif pose == "waving":
        arms = (
            f'<path d="M83 98 Q62 114 56 134" fill="none" stroke="{ink}" stroke-width="5.0" stroke-linecap="round"/>'
            f'<path d="M85 96 Q114 82 132 58" fill="none" stroke="{ink}" stroke-width="5.0" stroke-linecap="round"/>'
        )
        prop = (
            f'<path d="M142 44 Q152 54 146 66" fill="none" stroke="{accent}" stroke-width="3.6" stroke-linecap="round"/>'
            f'<path d="M153 38 Q165 54 157 72" fill="none" stroke="{accent}" stroke-width="3.2" stroke-linecap="round" opacity="0.75"/>'
            f'<path d="M132 104 L164 104 L164 148 L148 136 L132 148 Z" fill="{highlight}" stroke="{ink}" stroke-width="3.8" stroke-linejoin="round"/>'
        )
    else:  # pointing
        arms = (
            f'<path d="M83 98 Q62 114 58 134" fill="none" stroke="{ink}" stroke-width="5.0" stroke-linecap="round"/>'
            f'<path d="M85 98 Q116 96 144 86" fill="none" stroke="{ink}" stroke-width="5.0" stroke-linecap="round"/>'
        )
        prop = (
            # Chunky marker pen in hand pointing right
            f'<path d="M136 90 L166 74" stroke="{accent}" stroke-width="8.5" stroke-linecap="round"/>'
            f'<path d="M166 74 L174 70" stroke="{ink}" stroke-width="4.5" stroke-linecap="round"/>'
            f'<circle cx="164" cy="50" r="6" fill="{highlight}" stroke="{accent}" stroke-width="2.6"/>'
        )

    return (
        f'<svg width="{width}" height="{height}" viewBox="0 0 190 210" aria-hidden="true">'
        f'<g transform="rotate({_f(tilt)} 95 105)">'
        f"{ground}{torso_legs}{arms}{head}{prop}"
        f"</g></svg>"
    )
