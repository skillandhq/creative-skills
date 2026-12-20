"""Watercolour paint engine: deterministic brush geometry and SVG filter recipes.

Everything here is pure text generation. A stroke is a hand-jittered closed path;
the filter chain turns it into pigment on paper: a warped edge, a darker wet rim
where pigment pools as the wash dries, uneven pigment density, and fine granulation.
"""

from __future__ import annotations

import hashlib
import math

SVG_NS = "http" + "://www.w3.org/2000/svg"


class Rng:
    """Park-Miller generator seeded from text, so one brief always paints the same card."""

    def __init__(self, seed_text: str) -> None:
        digest = hashlib.sha256(seed_text.encode("utf-8")).hexdigest()
        self.state = (int(digest[:12], 16) % 2147483646) + 1

    def unit(self) -> float:
        self.state = (self.state * 48271) % 2147483647
        return self.state / 2147483647.0

    def span(self, low: float, high: float) -> float:
        return low + (high - low) * self.unit()

    def sign(self) -> float:
        return -1.0 if self.unit() < 0.5 else 1.0

    def pick(self, items):
        return items[min(len(items) - 1, int(self.unit() * len(items)))]

    def whole(self, low: int, high: int) -> int:
        return low + min(high - low, int(self.unit() * (high - low + 1)))


def _n(value: float) -> str:
    return str(int(round(value)))


def closed_path(points) -> str:
    """Smooth closed outline through the midpoints of a control polygon (relative quadratics)."""
    count = len(points)
    mids = []
    for i in range(count):
        ax, ay = points[i]
        bx, by = points[(i + 1) % count]
        mids.append(((ax + bx) / 2.0, (ay + by) / 2.0))
    cx, cy = int(round(mids[-1][0])), int(round(mids[-1][1]))
    parts = ["M%d %d" % (cx, cy)]
    for i in range(count):
        px, py = int(round(points[i][0])), int(round(points[i][1]))
        ex, ey = int(round(mids[i][0])), int(round(mids[i][1]))
        parts.append("q%d %d %d %d" % (px - cx, py - cy, ex - cx, ey - cy))
        cx, cy = ex, ey
    return "".join(parts) + "z"


def open_path(points) -> str:
    """Smooth open stroke through a short list of points."""
    x0, y0 = points[0]
    parts = ["M%s %s" % (_n(x0), _n(y0))]
    if len(points) == 2:
        parts.append("L%s %s" % (_n(points[1][0]), _n(points[1][1])))
        return "".join(parts)
    for i in range(1, len(points) - 1):
        px, py = points[i]
        if i == len(points) - 2:
            ex, ey = points[i + 1]
        else:
            ex, ey = (px + points[i + 1][0]) / 2.0, (py + points[i + 1][1]) / 2.0
        parts.append("Q%s %s %s %s" % (_n(px), _n(py), _n(ex), _n(ey)))
    return "".join(parts)


def rotate(x: float, y: float, angle: float):
    c, s = math.cos(angle), math.sin(angle)
    return x * c - y * s, x * s + y * c


def blob(rng: Rng, cx: float, cy: float, rx: float, ry: float, turn: float = 0.0,
         knots: int = 9, wobble: float = 0.16) -> str:
    """A loaded-brush puddle: an ellipse whose rim wanders like a wet edge."""
    pts = []
    phase = rng.span(0.0, math.tau)
    for i in range(knots):
        a = phase + math.tau * i / knots + rng.span(-0.18, 0.18)
        k = 1.0 + rng.span(-wobble, wobble)
        x, y = rotate(math.cos(a) * rx * k, math.sin(a) * ry * k, turn)
        pts.append((cx + x, cy + y))
    return closed_path(pts)


def petal(rng: Rng, bx: float, by: float, length: float, width: float, angle: float,
          kind: str = "round", wobble: float = 0.10) -> str:
    """One brush-press petal or leaf blade growing from (bx, by) along `angle`."""
    if kind == "round":
        stations = ((0.10, 0.34), (0.38, 0.86), (0.68, 1.0), (0.90, 0.72))
        tip = 1.02
    elif kind == "heart":
        stations = ((0.12, 0.30), (0.42, 0.82), (0.74, 1.0), (0.97, 0.70))
        tip = 0.90
    else:
        stations = ((0.12, 0.42), (0.36, 0.92), (0.62, 0.82), (0.86, 0.38))
        tip = 1.08
    half = width / 2.0
    left, right = [], []
    for t, w in stations:
        lw = half * w * (1.0 + rng.span(-wobble, wobble))
        rw = half * w * (1.0 + rng.span(-wobble, wobble))
        lt = length * (t + rng.span(-0.03, 0.03))
        left.append((lt, -lw))
        right.append((lt, rw))
    outline = [(0.0, 0.0)] + left + [(length * tip, rng.span(-0.08, 0.08) * half)] + right[::-1]
    pts = []
    for x, y in outline:
        rx, ry = rotate(x, y, angle)
        pts.append((bx + rx, by + ry))
    return closed_path(pts)


def leaf_halves(rng: Rng, bx: float, by: float, length: float, width: float, angle: float,
                gap: float = 2.2):
    """A leaf painted as two strokes that leave a sliver of dry paper for the midrib."""
    halves = []
    bend = rng.span(-0.10, 0.10) * length
    for side in (-1.0, 1.0):
        pts_local = [(length * 0.03, side * gap)]
        for t, w in ((0.22, 0.70), (0.48, 1.0), (0.74, 0.66)):
            x = length * (t + rng.span(-0.03, 0.03))
            y = side * (gap + width * 0.5 * w * (1.0 + rng.span(-0.14, 0.14))) + bend * math.sin(math.pi * t)
            pts_local.append((x, y))
        pts_local.append((length * 1.04, bend * 0.1 + side * gap * 0.2))
        for t in (0.72, 0.40):
            pts_local.append((length * t, side * gap + bend * math.sin(math.pi * t)))
        pts = []
        for x, y in pts_local:
            rx, ry = rotate(x, y, angle)
            pts.append((bx + rx, by + ry))
        halves.append(closed_path(pts))
    return halves


def paint(paths, fill: str, grade: str = "m", variant: int = 0, opacity: float = 0.6,
          extra: str = "") -> str:
    """Wrap outlines in one glaze: a single filter pass, multiplied onto the paper."""
    body = "".join('<path d="%s"/>' % d for d in paths) + extra
    return '<g class="wc" filter="url(#w%s%d)" fill="%s" fill-opacity="%s">%s</g>' % (
        grade, variant % 2, fill, ("%.2f" % opacity).rstrip("0").rstrip("."), body)


def stroke(d: str, colour: str, width: float, grade: str = "s", variant: int = 0,
           opacity: float = 0.7) -> str:
    return ('<g class="wc" filter="url(#w%s%d)" fill="none" stroke="%s" stroke-width="%s" '
            'stroke-linecap="round" stroke-opacity="%s"><path d="%s"/></g>') % (
        grade, variant % 2, colour, ("%.1f" % width).rstrip("0").rstrip("."),
        ("%.2f" % opacity).rstrip("0").rstrip("."), d)


# grade: (warp freq, warp scale, fringe freq, fringe scale, soften, rim blur, rim gain,
#         cloud freq, cloud gain, grain gain, margin %)
GRADES = {
    "l": (0.0045, 70, 0.035, 14, 0.6, 6.0, 2.2, 0.0075, 0.8, 0.3, 18, 0.74, 0.5, 0.92),
    "m": (0.011, 20, 0.07, 6, 0.45, 3.0, 2.6, 0.016, 0.7, 0.3, 22, 0.62, 0.9, 0.82),
    "b": (0.008, 9, 0.09, 3, 0.45, 3.2, 2.6, 0.012, 0.7, 0.3, 14, 0.62, 0.9, 0.82),
    "s": (0.03, 7, 0.16, 3, 0.35, 1.5, 2.0, 0.04, 0.6, 0.28, 40, 0.62, 0.9, 0.82),
    "x": (0.006, 46, 0.05, 20, 5.0, 10.0, 0.6, 0.009, 0.9, 0.26, 22, 0.86, 0.35, 0.95),
}


def _filter(fid: str, grade: str, seed: int) -> str:
    """Warp the outline, pool darker pigment along the drying rim, then vary density and grain."""
    f1, s1, f2, s2, soft, rim, gain, fc, gc, gg, pad, dk, g2, dk2 = GRADES[grade]
    return (
        '<filter id="%s" x="-%d%%" y="-%d%%" width="%d%%" height="%d%%" color-interpolation-filters="sRGB">'
        '<feTurbulence type="fractalNoise" baseFrequency="%s" numOctaves="3" seed="%d" result="a"/>'
        '<feDisplacementMap in="SourceGraphic" in2="a" scale="%s" xChannelSelector="R" yChannelSelector="G" result="b"/>'
        '<feTurbulence type="fractalNoise" baseFrequency="%s" numOctaves="2" seed="%d" result="c"/>'
        '<feDisplacementMap in="b" in2="c" scale="%s" xChannelSelector="G" yChannelSelector="B" result="d"/>'
        '<feGaussianBlur in="d" stdDeviation="%s" result="e"/>'
        '<feGaussianBlur in="e" stdDeviation="%s" result="f"/>'
        '<feComposite in="e" in2="f" operator="arithmetic" k2="1" k3="-1"/>'
        '<feColorMatrix values="%s 0 0 0 0 0 %s 0 0 0 0 0 %s 0 0 0 0 0 %s 0" result="r1"/>'
        '<feGaussianBlur in="e" stdDeviation="%s" result="f2"/>'
        '<feComposite in="e" in2="f2" operator="arithmetic" k2="1" k3="-1"/>'
        '<feColorMatrix values="%s 0 0 0 0 0 %s 0 0 0 0 0 %s 0 0 0 0 0 %s 0" result="r2"/>'
        '<feMerge result="g"><feMergeNode in="e"/><feMergeNode in="r2"/><feMergeNode in="r1"/></feMerge>'
        '<feTurbulence type="fractalNoise" baseFrequency="%s" numOctaves="4" seed="%d"/>'
        '<feColorMatrix values="0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 .34 .33 .33 0 0" result="h"/>'
        '<feComposite in="g" in2="h" operator="arithmetic" k1="%s" k2="%s" result="i"/>'
        '<feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed="7"/>'
        '<feColorMatrix values="0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 1 1 1 0 -1" result="j"/>'
        '<feComposite in="i" in2="j" operator="arithmetic" k1="%s" k2="%s"/>'
        "</filter>"
    ) % (
        fid, pad, pad, 100 + 2 * pad, 100 + 2 * pad,
        f1, seed, s1, f2, seed + 3, s2, soft, rim, dk, dk, dk, ("%.1f" % gain), ("%.1f" % (rim * 3.4)),
        dk2, dk2, dk2, g2,
        fc, seed + 5, ("%.2f" % gc), ("%.2f" % (1.05 - gc * 0.5)),
        ("%.2f" % gg), ("%.2f" % (1.0 - gg * 0.4)),
    )


def filter_defs(seed: int, grades=("l", "m", "b", "s", "x")) -> str:
    """Two seeds per grade so stacked glazes never share one noise field."""
    out = []
    for grade in grades:
        for variant in (0, 1):
            out.append(_filter("w%s%d" % (grade, variant), grade, 11 + (seed + variant * 17 + ord(grade)) % 900))
    return "".join(out)


def mask_filter(seed: int) -> str:
    """Ragged, slightly soft edge for a photo laid into the painting."""
    return (
        '<filter id="wk" x="-20%%" y="-20%%" width="140%%" height="140%%">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.014" numOctaves="3" seed="%d" result="a"/>'
        '<feDisplacementMap in="SourceGraphic" in2="a" scale="30" xChannelSelector="R" yChannelSelector="G"/>'
        '<feGaussianBlur stdDeviation="3.5"/></filter>'
        '<filter id="wr" x="-20%%" y="-20%%" width="140%%" height="140%%">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.02" numOctaves="2" seed="%d" result="a"/>'
        '<feDisplacementMap in="SourceGraphic" in2="a" scale="12" xChannelSelector="R" yChannelSelector="G"/>'
        '<feGaussianBlur stdDeviation="2.4"/></filter>'
    ) % (5 + seed % 300, 9 + seed % 300)


def paper_defs(seed: int) -> str:
    """Cold-press paper tooth: lit fractal relief, later multiplied over the whole sheet."""
    return (
        '<filter id="tooth" x="0" y="0" width="100%%" height="100%%" color-interpolation-filters="sRGB">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.55" numOctaves="5" seed="%d" result="t"/>'
        '<feDiffuseLighting in="t" surfaceScale="1.35" diffuseConstant="1.0" lighting-color="#fff" result="lit">'
        '<feDistantLight azimuth="235" elevation="58"/></feDiffuseLighting>'
        '<feComponentTransfer in="lit"><feFuncR type="linear" slope="1.25" intercept="-.08"/>'
        '<feFuncG type="linear" slope="1.25" intercept="-.08"/>'
        '<feFuncB type="linear" slope="1.25" intercept="-.10"/></feComponentTransfer>'
        "</filter>"
    ) % (3 + seed % 90)
