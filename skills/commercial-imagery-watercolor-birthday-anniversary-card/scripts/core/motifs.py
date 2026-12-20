"""Original watercolour motifs painted from brush primitives: blooms, foliage, balloons, cake, wreath."""

from __future__ import annotations

import math

from . import paint as P
from .tokens import mix

TAU = math.tau


class Canvas:
    """Collects glazes in painting order plus the gradients they bleed through."""

    def __init__(self, seed_text: str, pal: dict) -> None:
        self.rng = P.Rng(seed_text)
        self.pal = pal
        self.layers = []
        self.defs = []
        self.turn = 0

    def glaze(self, paths, fill, grade="m", opacity=0.6, rule="") -> None:
        self.turn += 1
        body = "".join('<path d="%s"/>' % d for d in paths)
        attr = ' fill-rule="evenodd"' if rule else ""
        self.layers.append('<g class="wc" filter="url(#w%s%d)" fill="%s" fill-opacity="%s"%s>%s</g>' % (
            grade, self.turn % 2, fill, _f(opacity), attr, body))

    def line(self, d, colour, width, grade="s", opacity=0.7) -> None:
        self.turn += 1
        self.layers.append(P.stroke(d, colour, width, grade, self.turn, opacity))

    def reserve(self, paths, opacity=0.94, tint="") -> None:
        """Keep paper dry under a later stroke, the way a painter paints around a bloom."""
        body = "".join('<path d="%s"/>' % d for d in paths)
        self.layers.append('<g filter="url(#wr)" fill="%s" fill-opacity="%s">%s</g>' % (
            mix(self.pal["paper"], tint, 0.5) if tint else self.pal["paper"], _f(opacity), body))

    def raw(self, markup: str) -> None:
        self.layers.append(markup)

    def _stops(self, stops) -> str:
        return "".join('<stop offset="%s" stop-color="%s"%s/>' % (
            _f(o), c, "" if a >= 1 else ' stop-opacity="%s"' % _f(a)) for o, c, a in stops)

    def radial(self, cx, cy, r, stops) -> str:
        gid = "g%d" % len(self.defs)
        self.defs.append('<radialGradient id="%s" cx="%d" cy="%d" r="%d" gradientUnits="userSpaceOnUse">%s</radialGradient>' % (
            gid, round(cx), round(cy), round(r), self._stops(stops)))
        return "url(#%s)" % gid

    def linear(self, x1, y1, x2, y2, stops) -> str:
        gid = "g%d" % len(self.defs)
        self.defs.append('<linearGradient id="%s" x1="%d" y1="%d" x2="%d" y2="%d" gradientUnits="userSpaceOnUse">%s</linearGradient>' % (
            gid, round(x1), round(y1), round(x2), round(y2), self._stops(stops)))
        return "url(#%s)" % gid


def _f(value: float) -> str:
    text = ("%.2f" % value).rstrip("0").rstrip(".")
    return text[1:] if text.startswith("0.") else text


def _grade(size: float) -> str:
    return "m" if size >= 46 else "s"


# ------------------------------------------------------------------ washes and spatter

def wash(cv: Canvas, cx, cy, rx, ry, cols, strength=1.0) -> None:
    """Wet-in-wet backdrop: soft puddles of neighbouring pigments run into each other."""
    rng = cv.rng
    axis = rng.span(-0.7, 0.7) + (math.pi if rng.unit() < 0.5 else 0.0)
    for i, col in enumerate(cols):
        t = (i - (len(cols) - 1) / 2.0) * 0.56
        px = cx + math.cos(axis) * rx * t + rng.span(-0.08, 0.08) * rx
        py = cy + math.sin(axis) * ry * t + rng.span(-0.12, 0.12) * ry
        cv.glaze([P.blob(rng, px, py, rx * rng.span(0.4, 0.52), ry * rng.span(0.5, 0.66), rng.span(-0.6, 0.6), 9, 0.24)],
                 col, "x", 0.62 * strength)
    cv.glaze([P.blob(rng, cx + rng.span(-0.1, 0.1) * rx, cy + rng.span(-0.1, 0.1) * ry, rx * 0.8, ry * 0.76,
                     rng.span(-0.3, 0.3), 12, 0.2)], cols[rng.whole(0, len(cols) - 1)], "l", 0.22 * strength)


def splatter(cv: Canvas, cx, cy, rx, ry, cols, count=14, scale=1.0) -> None:
    """Flicked-brush droplets: mostly tiny, a few heavier."""
    rng = cv.rng
    for col in cols:
        dots = []
        for _ in range(max(2, count // len(cols))):
            a, d = rng.span(0, TAU), rng.unit() ** 0.6
            size = (2.0 + 9.0 * rng.unit() ** 3) * scale
            dots.append(P.blob(rng, cx + math.cos(a) * rx * d, cy + math.sin(a) * ry * d,
                               size, size * rng.span(0.8, 1.2), 0, 6, 0.22))
        cv.glaze(dots, col, "s", 0.78)


# ------------------------------------------------------------------ foliage

def leaf(cv: Canvas, x, y, length, width, angle, col, split=True, opacity=0.82) -> None:
    rng = cv.rng
    if split and length >= 60:
        tip = (x + math.cos(angle) * length, y + math.sin(angle) * length)
        fill = cv.linear(x, y, tip[0], tip[1], ((0, col, 1), (0.6, mix(col, cv.pal["leaf"][1], 0.5), 0.9),
                                                (1, mix(col, cv.pal["wash"][1], 0.45), 0.75)))
        cv.glaze(P.leaf_halves(rng, x, y, length, width, angle, max(1.6, length * 0.014)), fill,
                 _grade(length), opacity)
    else:
        cv.glaze([P.petal(rng, x, y, length, width, angle, "leaf", 0.14)], col, _grade(length), opacity)


def sprig(cv: Canvas, x, y, angle, length, leaves=6, berries=False) -> None:
    """A curved stem with alternating leaves, optionally ending in berries."""
    rng, pal = cv.rng, cv.pal
    bend = rng.span(0.12, 0.26) * rng.sign()
    pts = []
    for i in range(4):
        t = i / 3.0
        a = angle + bend * t
        pts.append((x + math.cos(a) * length * t, y + math.sin(a) * length * t))
    cv.line(P.open_path(pts), mix(pal["leaf"][2], pal["ink"], 0.25), max(2.0, length * 0.012), "s", 0.62)
    for i in range(leaves):
        t = 0.2 + 0.74 * i / max(1, leaves - 1)
        a = angle + bend * t
        px, py = x + math.cos(a) * length * t, y + math.sin(a) * length * t
        side = -1.0 if i % 2 else 1.0
        size = length * rng.span(0.22, 0.3) * (1.05 - 0.45 * t)
        leaf(cv, px, py, size, size * rng.span(0.34, 0.44), a + side * rng.span(0.6, 0.95),
             pal["leaf"][i % 3], split=size > 70, opacity=rng.span(0.62, 0.82))
    if berries:
        a = angle + bend
        ex, ey = x + math.cos(a) * length, y + math.sin(a) * length
        dots = []
        for i in range(rng.whole(3, 5)):
            r = length * rng.span(0.03, 0.045)
            dots.append(P.blob(rng, ex + rng.span(-1, 1) * length * 0.09, ey + rng.span(-1, 1) * length * 0.09,
                               r, r, 0, 7, 0.14))
        cv.glaze(dots, pal["berry"], "s", 0.72)


# ------------------------------------------------------------------ flowers

def _crescent(rng, cx, cy, radius, start, sweep, thick) -> str:
    outer, inner = [], []
    for i in range(5):
        t = i / 4.0
        a = start + sweep * t
        prof = math.sin(math.pi * (0.07 + 0.86 * t)) ** 0.8
        ro = radius + thick * 0.56 * prof * (1 + rng.span(-0.16, 0.16))
        ri = radius - thick * 0.44 * prof * (1 + rng.span(-0.16, 0.16))
        outer.append((cx + math.cos(a) * ro, cy + math.sin(a) * ro))
        inner.append((cx + math.cos(a) * ri, cy + math.sin(a) * ri))
    return P.closed_path(outer + inner[::-1])


def rose(cv: Canvas, cx, cy, r, hues) -> None:
    """Loose rose: rings of comma strokes that leave dry paper between the petals."""
    rng = cv.rng
    deep, light = hues
    fill = cv.radial(cx, cy, r * 1.15, ((0, mix(deep, cv.pal["ink"], 0.18), 1), (0.3, deep, 1),
                                         (0.72, mix(deep, light, 0.7), 0.95), (1, light, 0.8)))
    cv.reserve([P.blob(rng, cx, cy, r * 0.98, r * 0.98, 0, 7, 0.15)], 0.97, light)
    base = rng.span(0, TAU)
    for k, (frac, count, thick) in enumerate(((0.15, 2, 0.2), (0.37, 3, 0.23), (0.63, 3, 0.27), (0.9, 4, 0.29))):
        arcs = []
        for i in range(count):
            sweep = TAU / count * rng.span(0.6, 0.8)
            start = base + TAU * i / count + k * 0.95 + rng.span(-0.16, 0.16)
            arcs.append(_crescent(rng, cx + rng.span(-0.03, 0.03) * r, cy + rng.span(-0.03, 0.03) * r,
                                  r * frac, start, sweep, r * thick))
        cv.glaze(arcs, fill, _grade(r * 1.4), 0.92 - k * 0.05)
    cv.glaze([P.blob(rng, cx, cy, r * 0.085, r * 0.085, 0, 6, 0.2)], mix(deep, cv.pal["ink"], 0.3), "s", 0.8)


def anemone(cv: Canvas, cx, cy, r, hues, tilt=0.0) -> None:
    """Open five- or six-petalled bloom, painted in two passes so neighbours keep a wet rim."""
    rng, pal = cv.rng, cv.pal
    deep, light = hues
    count = rng.whole(5, 6)
    fill = cv.radial(cx, cy, r * 1.08, ((0, light, 0.5), (0.3, light, 0.9), (0.72, deep, 1), (1, deep, 0.85)))
    base = rng.span(0, TAU)
    groups = ([], [])
    veins = []
    for i in range(count):
        a = base + TAU * i / count + rng.span(-0.1, 0.1)
        squash = 1.0 - 0.24 * math.cos(a - tilt)
        length = r * squash * rng.span(0.92, 1.06)
        width = r * rng.span(0.78, 0.95) * (5.5 / count)
        ox, oy = cx + math.cos(a) * r * 0.12, cy + math.sin(a) * r * 0.12
        groups[i % 2].append(P.petal(rng, ox, oy, length, width, a, "heart" if i % 3 == 0 else "round", 0.12))
        if rng.unit() < 0.75:
            veins.append(P.petal(rng, cx + math.cos(a) * r * 0.2, cy + math.sin(a) * r * 0.2,
                                 length * 0.52, width * 0.2, a + rng.span(-0.12, 0.12), "leaf", 0.2))
    if count % 2:
        groups[1].append(groups[0].pop())
    cv.reserve(groups[0] + groups[1], 0.96, light)
    cv.glaze(groups[0], fill, _grade(r), 0.9)
    cv.glaze(groups[1], fill, _grade(r), 0.82)
    cv.glaze(veins, deep, "s", 0.22)
    cv.glaze([P.blob(rng, cx, cy, r * 0.15, r * 0.14, 0, 7, 0.16)], pal["heart"], "s", 0.78)
    dots = []
    for i in range(9):
        a, d = rng.span(0, TAU), r * rng.span(0.13, 0.24)
        size = r * rng.span(0.022, 0.04)
        dots.append(P.blob(rng, cx + math.cos(a) * d, cy + math.sin(a) * d, size, size, 0, 6, 0.2))
    cv.glaze(dots, mix(pal["ink"], deep, 0.3), "s", 0.8)


def bud(cv: Canvas, x, y, size, angle, hues) -> None:
    rng, pal = cv.rng, cv.pal
    stem_len = size * rng.span(1.6, 2.4)
    bx, by = x - math.cos(angle) * stem_len, y - math.sin(angle) * stem_len
    mid = ((x + bx) / 2 + rng.span(-0.2, 0.2) * size, (y + by) / 2 + rng.span(-0.2, 0.2) * size)
    cv.line(P.open_path([(bx, by), mid, (x, y)]), mix(pal["leaf"][2], pal["ink"], 0.2), max(1.8, size * 0.07), "s", 0.6)
    cv.glaze([P.petal(rng, x, y, size, size * 0.72, angle, "round", 0.1)], hues[0], "s", 0.88)
    cv.glaze([P.petal(rng, x, y, size * 0.5, size * 0.3, angle - 0.5, "leaf", 0.1),
              P.petal(rng, x, y, size * 0.5, size * 0.3, angle + 0.5, "leaf", 0.1)], pal["leaf"][0], "s", 0.68)


def blossom(cv: Canvas, x, y, r, col) -> None:
    """Tiny five-dab filler flower."""
    rng = cv.rng
    base = rng.span(0, TAU)
    dabs = []
    for i in range(5):
        a = base + TAU * i / 5
        dabs.append(P.blob(rng, x + math.cos(a) * r * 0.62, y + math.sin(a) * r * 0.62,
                           r * 0.42, r * 0.36, a, 6, 0.16))
    cv.glaze(dabs, col, "s", 0.82)
    cv.glaze([P.blob(rng, x, y, r * 0.17, r * 0.17, 0, 5, 0.1)], cv.pal["heart"], "s", 0.85)


def bouquet(cv: Canvas, cx, cy, radius, lean=-0.6, rich=True) -> None:
    """Loose spray: foliage first, then blooms on top, berries and filler last."""
    rng, pal = cv.rng, cv.pal
    count = 9 if rich else 6
    for i in range(count):
        a = lean + TAU * i / count + rng.span(-0.2, 0.2)
        start = radius * rng.span(0.12, 0.3)
        length = radius * rng.span(0.52, 0.86)
        leaf(cv, cx + math.cos(a) * start, cy + math.sin(a) * start, length, length * rng.span(0.3, 0.42),
             a + rng.span(-0.15, 0.15), pal["leaf"][i % 3], opacity=rng.span(0.62, 0.82))
    sprig(cv, cx, cy, lean + rng.span(-0.2, 0.2), radius * 1.25, 6)
    sprig(cv, cx, cy, lean + math.pi + rng.span(-0.3, 0.3), radius * 1.1, 5, berries=True)
    if rich:
        sprig(cv, cx, cy, lean + math.pi * 0.55 + rng.span(-0.2, 0.2), radius * 0.95, 4, berries=True)
    a = lean + math.pi * 0.5
    rose(cv, cx - math.cos(a) * radius * 0.24, cy - math.sin(a) * radius * 0.24, radius * 0.4, pal["bloom"])
    anemone(cv, cx + math.cos(a) * radius * 0.36 + math.cos(lean) * radius * 0.2,
            cy + math.sin(a) * radius * 0.36 + math.sin(lean) * radius * 0.2, radius * 0.33, pal["bloom2"], a)
    if rich:
        rose(cv, cx + math.cos(lean + 2.6) * radius * 0.5, cy + math.sin(lean + 2.6) * radius * 0.5,
             radius * 0.22, pal["bloom3"])
    bud(cv, cx + math.cos(lean - 0.5) * radius * 0.92, cy + math.sin(lean - 0.5) * radius * 0.92,
        radius * 0.15, lean - 0.5, pal["bloom"])
    bud(cv, cx + math.cos(lean + 3.6) * radius * 0.86, cy + math.sin(lean + 3.6) * radius * 0.86,
        radius * 0.13, lean + 3.6, pal["bloom2"])
    for i in range(3 if rich else 2):
        a = rng.span(0, TAU)
        blossom(cv, cx + math.cos(a) * radius * rng.span(0.55, 0.8), cy + math.sin(a) * radius * rng.span(0.55, 0.8),
                radius * 0.075, pal["bloom3"][0 if i % 2 else 1])


def corner(cv: Canvas, x, y, angle, size) -> None:
    """Small accent that grows in from a sheet edge."""
    rng, pal = cv.rng, cv.pal
    sprig(cv, x, y, angle + rng.span(-0.18, 0.18), size, 6)
    sprig(cv, x, y, angle + rng.span(0.45, 0.7) * rng.sign(), size * 0.72, 4, berries=True)
    px, py = x + math.cos(angle) * size * 0.3, y + math.sin(angle) * size * 0.3
    rose(cv, px, py, size * 0.17, pal["bloom"])
    blossom(cv, px + math.cos(angle + 1.3) * size * 0.26, py + math.sin(angle + 1.3) * size * 0.26,
            size * 0.06, pal["bloom3"][1])


# ------------------------------------------------------------------ balloons

def _balloon(cv: Canvas, x, y, rx, ry, tilt, hue) -> tuple:
    rng, pal = cv.rng, cv.pal
    pts = []
    for i in range(12):
        a = TAU * i / 12
        s = math.sin(a)
        px = rx * math.cos(a) * (1 - 0.13 * s) * (1 + rng.span(-0.025, 0.025))
        py = ry * s * (1.08 if s > 0 else 1.0) * (1 + rng.span(-0.025, 0.025))
        qx, qy = P.rotate(px, py, tilt)
        pts.append((x + qx, y + qy))
    hx, hy = P.rotate(-rx * 0.42, -ry * 0.44, tilt)
    shine = P.blob(rng, x + hx, y + hy, rx * 0.085, ry * 0.2, tilt + 0.55, 6, 0.1)
    lx, ly = P.rotate(-rx, -ry, tilt)
    dx, dy = P.rotate(rx, ry, tilt)
    fill = cv.linear(x + lx, y + ly, x + dx, y + dy,
                     ((0, mix(hue, "#ffffff", 0.4), 0.7), (0.55, hue, 0.9), (1, mix(hue, pal["ink"], 0.08), 1)))
    outline = P.closed_path(pts)
    cv.reserve([outline], 0.72)
    cv.glaze([outline + shine], fill, "b", 0.84, rule="evenodd")
    kx, ky = P.rotate(0, ry * 1.07, tilt)
    cv.glaze([P.petal(rng, x + kx, y + ky, ry * 0.13, rx * 0.2, tilt + math.pi / 2, "round", 0.1)], hue, "s", 0.8)
    kx, ky = P.rotate(0, ry * 1.18, tilt)
    return x + kx, y + ky


def balloons(cv: Canvas, x, y, w, h) -> dict:
    rng, pal = cv.rng, cv.pal
    cx = x + w / 2.0
    tie = (cx + rng.span(-0.04, 0.04) * w, y + h * 0.9)
    wash(cv, cx, y + h * 0.4, w * 0.5, h * 0.4, pal["wash"], 0.6)
    unit = min(w / 5.4, h / 7.2)
    count = 5 if w > h * 0.95 else 3
    spread = (-0.72, -0.34, 0.04, 0.4, 0.76) if count == 5 else (-0.4, 0.02, 0.42)
    order = sorted(range(count), key=lambda i: abs(spread[i]), reverse=True)
    knots = []
    hues = list(pal["sky"])
    shift = rng.whole(0, 4)
    for i in order:
        a = -math.pi / 2 + spread[i] + rng.span(-0.05, 0.05)
        reach = h * (0.6 - 0.1 * abs(spread[i]) - (0.09 if i % 2 else 0.0)) * rng.span(0.96, 1.04)
        bx, by = tie[0] + math.cos(a) * reach, tie[1] + math.sin(a) * reach
        rx = unit * rng.span(0.9, 1.1)
        knots.append(_balloon(cv, bx, by, rx, rx * rng.span(1.2, 1.3), spread[i] * 0.55, hues[(i + shift) % 5]))
    for kx, ky in knots:
        mid = ((kx + tie[0]) / 2 + rng.span(-0.05, 0.05) * w, (ky + tie[1]) / 2)
        cv.line(P.open_path([(kx, ky), mid, tie]), pal["string"], 2.2, "s", 0.66)
    cv.line(P.open_path([tie, (tie[0] - w * 0.03, tie[1] + h * 0.05), (tie[0] + w * 0.02, tie[1] + h * 0.09)]),
            pal["string"], 2.2, "s", 0.66)
    bow = [P.petal(rng, tie[0], tie[1], unit * 0.5, unit * 0.34, a, "heart", 0.1) for a in (math.pi + 0.35, -0.35)]
    cv.glaze(bow, pal["berry"], "s", 0.72)
    cv.glaze([P.petal(rng, tie[0], tie[1], unit * 0.5, unit * 0.14, a, "leaf", 0.1) for a in (1.2, 1.9)],
             pal["berry"], "s", 0.6)
    splatter(cv, cx, y + h * 0.4, w * 0.56, h * 0.46, (pal["sky"][0], pal["sky"][4], pal["sky"][2]), 18)
    return {"focus": [round(cx), round(y + h * 0.4)]}


# ------------------------------------------------------------------ cake

def _tier(rng, cx, top, w, h) -> str:
    left, right, low = cx - w / 2.0, cx + w / 2.0, top + h
    raw = [(left, top + h * 0.1), (left + w * 0.02, top), (left + w * 0.06, top - h * 0.01),
           (cx, top - h * 0.03), (right - w * 0.06, top - h * 0.01), (right - w * 0.02, top),
           (right, top + h * 0.1), (right, low - h * 0.1), (right - w * 0.02, low), (right - w * 0.06, low + h * 0.01),
           (cx, low + h * 0.03), (left + w * 0.06, low + h * 0.01), (left + w * 0.02, low), (left, low - h * 0.1)]
    return P.closed_path([(px + rng.span(-0.008, 0.008) * w, py + rng.span(-0.02, 0.02) * h) for px, py in raw])


def _icing(rng, cx, top, w, h) -> str:
    left, right = cx - w / 2.0 - w * 0.012, cx + w / 2.0 + w * 0.012
    pts = [(left, top + h * 0.12), (left + w * 0.03, top - h * 0.05), (cx, top - h * 0.1),
           (right - w * 0.03, top - h * 0.05), (right, top + h * 0.12)]
    drips = max(4, int(w / (h * 0.42)))
    step = (right - left) / drips
    for i in range(drips):
        px = right - step * (i + 0.5)
        depth = h * rng.span(0.3, 0.62)
        pts.append((px + step * 0.3, top + h * 0.2))
        pts.append((px + step * 0.12, top + depth))
        pts.append((px - step * 0.12, top + depth))
    pts.append((left + step * 0.1, top + h * 0.22))
    return P.closed_path(pts)


def cake(cv: Canvas, x, y, w, h) -> dict:
    rng, pal = cv.rng, cv.pal
    sponge, icing, plate = pal["cake"]
    cx = x + w / 2.0
    unit = min(w / 5.0, h / 6.4)
    base = y + h * 0.5 + unit * 2.5
    wash(cv, cx, base - unit * 2.4, unit * 3.2, unit * 3.0, pal["wash"], 0.75)
    cv.glaze([P.blob(rng, cx, base + unit * 0.1, unit * 2.6, unit * 0.2, 0, 10, 0.07)],
             cv.linear(cx - unit * 2.6, base, cx + unit * 2.6, base, ((0, plate, 0.8), (0.5, mix(plate, "#ffffff", 0.3), 0.6), (1, plate, 1))),
             "m", 0.8)
    h1, h2, w1, w2 = unit * 1.45, unit * 1.25, unit * 3.7, unit * 2.5
    top1, top2 = base - h1, base - h1 - h2
    grad = cv.linear(cx - w1 / 2, top2, cx + w1 / 2, base,
                     ((0, mix(sponge, "#ffffff", 0.35), 0.7), (0.55, sponge, 0.95), (1, mix(sponge, pal["flame"][1], 0.14), 1)))
    tiers = [_tier(rng, cx, top1, w1, h1), _tier(rng, cx + unit * 0.05, top2, w2, h2)]
    cv.reserve(tiers, 0.9)
    cv.glaze(tiers[:1], grad, "m", 0.88)
    cv.glaze(tiers[1:], grad, "m", 0.88)
    ice = cv.linear(cx - w1 / 2, top2, cx + w1 / 2, base,
                    ((0, mix(icing, "#ffffff", 0.3), 0.8), (0.6, icing, 1), (1, mix(icing, pal["ink"], 0.15), 1)))
    cv.glaze([_icing(rng, cx, top1, w1, h1)], ice, "m", 0.88)
    cv.glaze([_icing(rng, cx + unit * 0.05, top2, w2, h2)], ice, "m", 0.88)
    dots = []
    for i in range(7):
        px = cx - w1 * 0.42 + w1 * 0.84 * i / 6
        dots.append(P.blob(rng, px, base - h1 * 0.2 + rng.span(-3, 3), unit * 0.07, unit * 0.07, 0, 6, 0.15))
    cv.glaze(dots, pal["berry"], "s", 0.66)
    candles = 3
    for i in range(candles):
        px = cx + unit * 0.05 + (i - (candles - 1) / 2.0) * w2 * 0.28
        tall = unit * rng.span(0.82, 1.0)
        foot = top2 - unit * 0.05
        cv.line(P.open_path([(px, foot), (px + rng.span(-3, 3), foot - tall)]), pal["sky"][(i * 2) % 5], unit * 0.13, "s", 0.74)
        tip = foot - tall - unit * 0.1
        cv.glaze([P.petal(rng, px, tip + unit * 0.06, unit * 0.46, unit * 0.26, -math.pi / 2 + rng.span(-0.15, 0.15), "leaf", 0.1)],
                 pal["flame"][0], "s", 0.8)
        cv.glaze([P.blob(rng, px, tip - unit * 0.08, unit * 0.06, unit * 0.1, 0, 6, 0.15)], pal["flame"][1], "s", 0.7)
    jx, jy = cx - w2 / 2 - unit * 0.05, top1 + unit * 0.05
    for a in (math.pi + 0.5, math.pi - 0.35, -math.pi / 2 - 0.5, 0.9 + math.pi / 2):
        leaf(cv, jx, jy, unit * rng.span(0.75, 1.0), unit * 0.34, a, pal["leaf"][rng.whole(0, 2)], opacity=0.8)
    rose(cv, jx, jy, unit * 0.46, pal["bloom"])
    blossom(cv, jx + unit * 0.62, jy + unit * 0.1, unit * 0.15, pal["bloom3"][1])
    sprig(cv, cx + w1 / 2 + unit * 0.2, base, -math.pi / 2 + 0.5, unit * 1.9, 5, berries=True)
    splatter(cv, cx, top2 - unit * 0.9, unit * 2.8, unit * 1.3, (pal["sky"][0], pal["sky"][4], pal["sky"][2]), 15)
    return {"focus": [round(cx), round(base - unit * 2.4)]}


# ------------------------------------------------------------------ wreath

def wreath(cv: Canvas, x, y, w, h, photo=False, heart=False) -> dict:
    rng, pal = cv.rng, cv.pal
    cx, cy = x + w / 2.0, y + h / 2.0
    radius = min(w, h) * 0.4
    wash(cv, cx, cy, radius * 1.2, radius * 1.1, pal["wash"], 0.5)
    if photo:
        inner = radius * 0.8
        mask = P.blob(rng, cx, cy, inner, inner, 0, 12, 0.05)
        cv.raw('<mask id="pm" maskUnits="userSpaceOnUse" x="%d" y="%d" width="%d" height="%d">'
               '<g filter="url(#wk)" fill="#fff"><path d="%s"/></g></mask>'
               '<image data-asset-id="photo" x="%d" y="%d" width="%d" height="%d" '
               'preserveAspectRatio="xMidYMid slice" mask="url(#pm)" opacity=".94"/>' % (
                   round(cx - inner * 1.3), round(cy - inner * 1.3), round(inner * 2.6), round(inner * 2.6), mask,
                   round(cx - inner * 1.08), round(cy - inner * 1.08), round(inner * 2.16), round(inner * 2.16)))
        cv.line(P.blob(rng, cx, cy, inner * 1.0, inner * 1.0, 0, 12, 0.05), pal["wash"][0], radius * 0.07, "m", 0.5)
    elif heart:
        size = radius * 0.5
        lobes = [P.petal(rng, cx, cy + size * 0.5, size * 1.05, size * 0.78, -math.pi / 2 + side * 0.42, "heart", 0.08)
                 for side in (-1.0, 1.0)]
        fill = cv.linear(cx - size, cy - size, cx + size, cy + size,
                         ((0, pal["bloom"][1], 0.8), (1, pal["bloom"][0], 1)))
        cv.glaze(lobes[:1], fill, "m", 0.84)
        cv.glaze(lobes[1:], fill, "m", 0.8)
    ring = P.blob(rng, cx, cy, radius, radius, 0, 14, 0.03)
    cv.line(ring, mix(pal["leaf"][2], pal["ink"], 0.2), 2.4, "m", 0.5)
    count = 30
    flower_at = rng.span(2.0, 2.6)
    for i in range(count):
        a = TAU * i / count + rng.span(-0.05, 0.05)
        near = abs(((a - flower_at + math.pi) % TAU) - math.pi)
        if near < 0.34:
            continue
        outward = 1.0 if i % 2 else -1.0
        px, py = cx + math.cos(a) * radius, cy + math.sin(a) * radius
        heading = a + math.pi / 2 + outward * rng.span(0.5, 0.85)
        length = radius * rng.span(0.3, 0.44) * (1.0 if outward > 0 else 0.72)
        leaf(cv, px, py, length, length * rng.span(0.32, 0.42), heading, pal["leaf"][i % 3],
             split=length > 70, opacity=rng.span(0.62, 0.82))
    fx, fy = cx + math.cos(flower_at) * radius, cy + math.sin(flower_at) * radius
    for off, size, kind, hues in ((0.0, 0.3, "rose", "bloom"), (0.5, 0.23, "anemone", "bloom2"), (-0.44, 0.17, "rose", "bloom3")):
        a = flower_at + off
        px, py = cx + math.cos(a) * radius * 1.02, cy + math.sin(a) * radius * 1.02
        if kind == "rose":
            rose(cv, px, py, radius * size, pal[hues])
        else:
            anemone(cv, px, py, radius * size, pal[hues], a)
    bud(cv, cx + math.cos(flower_at + 0.86) * radius * 1.08, cy + math.sin(flower_at + 0.86) * radius * 1.08,
        radius * 0.1, flower_at + 0.86 + math.pi / 2, pal["bloom"])
    opposite = flower_at + math.pi + rng.span(-0.2, 0.2)
    for off in (-0.2, 0.05, 0.3):
        a = opposite + off
        blossom(cv, cx + math.cos(a) * radius * rng.span(0.98, 1.1), cy + math.sin(a) * radius * rng.span(0.98, 1.1),
                radius * 0.075, pal["bloom3"][0] if off else pal["bloom"][1])
    dots = []
    for i in range(7):
        a = opposite + rng.span(-0.6, 0.6)
        d = radius * rng.span(1.06, 1.22)
        size = radius * rng.span(0.022, 0.034)
        dots.append(P.blob(rng, cx + math.cos(a) * d, cy + math.sin(a) * d, size, size, 0, 6, 0.15))
    cv.glaze(dots, pal["berry"], "s", 0.72)
    splatter(cv, cx, cy, radius * 1.5, radius * 1.45, (pal["bloom"][1], pal["heart"]), 12)
    return {"focus": [round(cx), round(cy)], "inner": round(radius * 0.66), "photo": bool(photo)}


def flower_art(cv: Canvas, x, y, w, h) -> dict:
    cx, cy = x + w / 2.0, y + h / 2.0
    radius = min(w, h) * 0.36
    wash(cv, cx, cy, radius * 1.45, radius * 1.3, cv.pal["wash"], 0.8)
    bouquet(cv, cx, cy, radius, lean=-0.75)
    splatter(cv, cx, cy, radius * 1.7, radius * 1.5, (cv.pal["bloom"][1], cv.pal["heart"], cv.pal["bloom3"][1]), 15)
    return {"focus": [round(cx), round(cy)]}


def paint_scene(seed_text: str, pal: dict, motif: str, box, accents=(), photo=False, heart=False) -> dict:
    """Paint one sheet: main motif inside `box`, then edge accents. Returns markup and anchors."""
    cv = Canvas(seed_text, pal)
    info = {}
    if motif == "balloons":
        info = balloons(cv, *box)
    elif motif == "cake":
        info = cake(cv, *box)
    elif motif == "wreath":
        info = wreath(cv, *box, photo=photo, heart=heart)
    elif motif == "bouquet":
        info = flower_art(cv, *box)
    for ax, ay, angle, size in accents:
        corner(cv, ax, ay, angle, size)
    return {"defs": "".join(cv.defs), "layers": "".join(cv.layers), "info": info}
