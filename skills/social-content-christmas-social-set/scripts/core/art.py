"""Original cut-paper art, generated as SVG text: six-fold snowflakes, ribbons, bows, parcels, repeats.

Every snowflake is built from one arm (a handful of straight-edged polygons, as if cut with
scissors from a folded sheet) that is repeated at 60 degree steps, so six-fold symmetry holds by
construction. Arm proportions come from a seed derived from the brief, which makes the set
repeatable for one account and different between accounts and years.
"""

from __future__ import annotations

import hashlib
import math

SVG_NS = "http" + "://www.w3.org/2000/svg"


def num(value: float) -> str:
    text = "%.1f" % (round(float(value) * 10.0) / 10.0)
    if text.endswith(".0"):
        text = text[:-2]
    return "0" if text == "-0" else text


def pts(points) -> str:
    return " ".join("%s,%s" % (num(x), num(y)) for x, y in points)


class Dice:
    """Deterministic integer generator (64-bit LCG seeded from SHA-256 of the seed text)."""

    def __init__(self, seed_text: str):
        self.state = int(hashlib.sha256(seed_text.encode("utf-8")).hexdigest()[:16], 16)

    def roll(self) -> int:
        self.state = (self.state * 6364136223846793005 + 1442695040888963407) % 18446744073709551616
        return (self.state >> 33) % 1000

    def between(self, low: float, high: float) -> float:
        return low + (high - low) * self.roll() / 999.0

    def pick(self, options):
        return options[self.roll() % len(options)]


def _arm_point(x: float, along: float):
    return (x, -along)


def _mirror(points):
    return [(-x, y) for x, y in reversed(points)]


def _poly_path(points) -> str:
    return "M" + " L".join("%s %s" % (num(x), num(y)) for x, y in points) + "Z"


def _branch(at: float, length: float, angle_deg: float, thick: float, pointed: bool):
    a = math.radians(angle_deg)
    half = thick / (2.0 * math.sin(a))
    dx, dy = math.sin(a) * length, math.cos(a) * length
    shape = [_arm_point(0, at - half), _arm_point(0, at + half), _arm_point(dx, at + half + dy)]
    if pointed:
        shape.append(_arm_point(dx + math.sin(a) * thick * 0.9, at + dy + math.cos(a) * thick * 0.9))
    shape.append(_arm_point(dx, at - half + dy))
    return shape


def _regular(radius: float, sides: int, turn_deg: float, cx: float = 0.0, cy: float = 0.0):
    out = []
    for k in range(sides):
        a = math.radians(turn_deg + 360.0 * k / sides)
        out.append((cx + radius * math.sin(a), cy - radius * math.cos(a)))
    return out


def flake_spec(archetype: str, dice: Dice) -> dict:
    """Arm recipe for one snowflake. Three archetypes keep the set varied; the dice tune each."""
    if archetype == "star":
        return {
            "archetype": "star",
            "spine": (round(dice.between(8.5, 10.5), 1), round(dice.between(4.6, 5.8), 1), 12.0, 80.0),
            "branches": [
                (round(dice.between(38, 44), 1), round(dice.between(27, 33), 1), round(dice.between(52, 60), 1), 8.4),
                (round(dice.between(60, 65), 1), round(dice.between(15, 19), 1), round(dice.between(52, 60), 1), 7.4),
            ],
            "pointed": bool(dice.roll() % 2),
            "tip": ("diamond", round(dice.between(10.5, 13.5), 1), round(dice.between(19, 23), 1)),
            "hole": (27.0, 3.4, 8.5),
            "core": ("star", round(dice.between(25, 29), 1), round(dice.between(13, 15.5), 1), 6.5),
        }
    if archetype == "fern":
        return {
            "archetype": "fern",
            "spine": (4.8, 3.4, 8.0, 86.0),
            "branches": [
                (round(dice.between(26, 30), 1), round(dice.between(26, 31), 1), round(dice.between(46, 54), 1), 6.2),
                (round(dice.between(46, 50), 1), round(dice.between(20, 24), 1), round(dice.between(46, 54), 1), 5.8),
                (round(dice.between(64, 68), 1), round(dice.between(13, 16), 1), round(dice.between(46, 54), 1), 5.4),
            ],
            "pointed": True,
            "tip": ("arrow", round(dice.between(8.5, 10.5), 1), round(dice.between(14, 17), 1)),
            "hole": None,
            "core": ("hex", round(dice.between(15, 18), 1), 0.0, round(dice.between(5.5, 7.5), 1)),
        }
    return {
        "archetype": "crystal",
        "spine": (6.6, 5.0, 20.0, 78.0),
        "branches": [
            (round(dice.between(50, 56), 1), round(dice.between(20, 25), 1), round(dice.between(58, 64), 1), 7.6),
        ],
        "pointed": False,
        "tip": ("hex", round(dice.between(11.5, 13.5), 1), 0.0),
        "hole": None,
        "core": ("plate", round(dice.between(30, 34), 1), round(dice.between(15, 18), 1), 0.0),
    }


def flake_symbol(symbol_id: str, spec: dict) -> str:
    """One <symbol> (viewBox -104..104) holding the arm and its five rotated copies."""
    w0, w1, r0, r1 = spec["spine"]
    spine = [_arm_point(-w0, r0), _arm_point(w0, r0), _arm_point(w1, r1), _arm_point(-w1, r1)]
    spine_d = _poly_path(spine)
    if spec["hole"]:
        at, hw, hl = spec["hole"]
        spine_d += _poly_path([_arm_point(0, at - hl), _arm_point(hw, at), _arm_point(0, at + hl), _arm_point(-hw, at)])
    arm = ['<path fill-rule="evenodd" d="%s"/>' % spine_d]
    for at, length, angle, thick in spec["branches"]:
        right = _branch(at, length, angle, thick, spec["pointed"])
        arm.append('<polygon points="%s"/>' % pts(right))
        arm.append('<polygon points="%s"/>' % pts(_mirror(right)))
    kind, a, b = spec["tip"]
    if kind == "diamond":
        tip = [_arm_point(0, r1 - b * 0.55), _arm_point(a, r1 + b * 0.1), _arm_point(0, 100.0), _arm_point(-a, r1 + b * 0.1)]
    elif kind == "arrow":
        tip = [_arm_point(0, 100.0), _arm_point(a, 100.0 - b), _arm_point(a * 0.34, 100.0 - b),
               _arm_point(-a * 0.34, 100.0 - b), _arm_point(-a, 100.0 - b)]
    else:
        tip = _regular(a, 6, 0.0, 0.0, -(100.0 - a))
    arm.append('<polygon points="%s"/>' % pts(tip))
    arm_id = symbol_id + "-arm"
    parts = ['<symbol id="%s" viewBox="-104 -104 208 208">' % symbol_id, '<g id="%s">%s</g>' % (arm_id, "".join(arm))]
    for k in range(1, 6):
        parts.append('<use href="#%s" transform="rotate(%d)"/>' % (arm_id, 60 * k))
    ckind, c1, c2, c3 = spec["core"]
    if ckind == "star":
        star = []
        for k in range(12):
            radius = c1 if k % 2 == 0 else c2
            a = math.radians(30.0 * k)
            star.append((radius * math.sin(a), -radius * math.cos(a)))
        core_d = _poly_path(star) + _poly_path(_regular(c3, 6, 30.0))
    elif ckind == "hex":
        core_d = _poly_path(_regular(c1, 6, 30.0)) + _poly_path(_regular(c3, 6, 0.0))
    else:
        core_d = _poly_path(_regular(c1, 6, 0.0))
        for k in range(6):
            a = math.radians(30.0 + 60.0 * k)
            cx, cy = c2 * math.sin(a), -c2 * math.cos(a)
            core_d += _poly_path(_regular(5.2, 3, 30.0 + 60.0 * k + 180.0, cx, cy))
    parts.append('<path fill-rule="evenodd" d="%s"/>' % core_d)
    parts.append("</symbol>")
    return "".join(parts)


def build_flakes(seed_text: str) -> dict:
    """Three snowflakes per set: a (star, hero), b (fern), c (crystal)."""
    dice = Dice(seed_text)
    specs = {
        "cs-fa": flake_spec("star", dice),
        "cs-fb": flake_spec("fern", dice),
        "cs-fc": flake_spec("crystal", dice),
    }
    defs = "".join(flake_symbol(key, spec) for key, spec in specs.items())
    markup = '<svg xmlns="%s" width="0" height="0" style="position:absolute" aria-hidden="true"><defs>%s</defs></svg>' % (SVG_NS, defs)
    return {"svg_defs": markup, "specs": specs}


def flake(symbol_id: str, cx: float, cy: float, size: float, fill: str, turn: float = 0.0,
          shadow: str = "", lift: float = 0.0, opacity: float = 1.0) -> str:
    """Place a snowflake by centre and diameter; an optional hard offset shadow reads as cut paper."""
    half = size / 2.0
    out = ""
    spin = ' transform="rotate(%s %s %s)"' % (num(turn), num(cx), num(cy)) if turn else ""
    if shadow and lift:
        out += '<use href="#%s" x="%s" y="%s" width="%s" height="%s" fill="%s" opacity="0.38"%s/>' % (
            symbol_id, num(cx - half), num(cy - half + lift), num(size), num(size), shadow,
            ' transform="rotate(%s %s %s)"' % (num(turn), num(cx), num(cy + lift)) if turn else "")
    alpha = ' opacity="%s"' % num(opacity) if opacity < 1.0 else ""
    out += '<use href="#%s" x="%s" y="%s" width="%s" height="%s" fill="%s"%s%s/>' % (
        symbol_id, num(cx - half), num(cy - half), num(size), num(size), fill, alpha, spin)
    return out


def wrap_pattern(pattern_id: str, tone: str, tile: float = 240.0) -> str:
    """Tone-on-tone wrapping-paper repeat: two small flakes on a half-drop grid, dots and lozenges."""
    t, h = tile, tile / 2.0
    bits = [
        flake("cs-fb", h * 0.5, h * 0.5, t * 0.3, tone),
        flake("cs-fc", h * 1.5, h * 1.5, t * 0.24, tone, 30.0),
    ]
    for x, y in ((h * 1.5, h * 0.5), (h * 0.5, h * 1.5)):
        bits.append('<polygon points="%s" fill="%s"/>' % (pts([(x, y - 9), (x + 7, y), (x, y + 9), (x - 7, y)]), tone))
    for x, y in ((0, 0), (t, 0), (0, t), (t, t), (h, h), (h, 0), (h, t), (0, h), (t, h)):
        bits.append('<circle cx="%s" cy="%s" r="5" fill="%s"/>' % (num(x), num(y), tone))
    return '<pattern id="%s" width="%s" height="%s" patternUnits="userSpaceOnUse">%s</pattern>' % (
        pattern_id, num(t), num(t), "".join(bits))


def box_pattern(pattern_id: str, kind: str, tone: str) -> str:
    if kind == "stripe":
        body = '<rect x="0" y="0" width="14" height="28" fill="%s"/>' % tone
        return ('<pattern id="%s" width="28" height="28" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">%s</pattern>'
                % (pattern_id, body))
    if kind == "dot":
        body = '<circle cx="9" cy="9" r="5" fill="%s"/><circle cx="27" cy="27" r="5" fill="%s"/>' % (tone, tone)
        return '<pattern id="%s" width="36" height="36" patternUnits="userSpaceOnUse">%s</pattern>' % (pattern_id, body)
    body = flake("cs-fc", 26, 26, 34, tone) + '<circle cx="0" cy="0" r="4" fill="%s"/><circle cx="52" cy="52" r="4" fill="%s"/>' % (tone, tone)
    body += '<circle cx="52" cy="0" r="4" fill="%s"/><circle cx="0" cy="52" r="4" fill="%s"/>' % (tone, tone)
    return '<pattern id="%s" width="52" height="52" patternUnits="userSpaceOnUse">%s</pattern>' % (pattern_id, body)


def _bow_shapes(cx: float, cy: float, s: float):
    loops, tails = [], []
    for side in (-1, 1):
        loops.append("M%s %s L%s %s Q%s %s %s %s Z" % (
            num(cx), num(cy), num(cx + side * s * 1.02), num(cy - s * 0.66),
            num(cx + side * s * 1.42), num(cy + s * 0.02), num(cx + side * s * 0.94), num(cy + s * 0.5)))
        tails.append([
            (cx + side * s * 0.06, cy), (cx + side * s * 0.36, cy),
            (cx + side * s * 0.98, cy + s * 1.22), (cx + side * s * 0.74, cy + s * 1.04),
            (cx + side * s * 0.56, cy + s * 1.34),
        ])
    return loops, tails


def bow(cx: float, cy: float, s: float, fill: str, deep: str, shadow: str, lift: float = 8.0) -> str:
    """Folded-paper bow: two teardrop loops, two notched tails and a knot."""
    loops, tails = _bow_shapes(cx, cy, s)
    low_loops, low_tails = _bow_shapes(cx, cy + lift, s)
    out = ['<g opacity="0.36" fill="%s">' % shadow]
    out += ['<polygon points="%s"/>' % pts(t) for t in low_tails]
    out += ['<path d="%s"/>' % d for d in low_loops]
    out.append("</g>")
    out += ['<polygon points="%s" fill="%s"/>' % (pts(t), deep) for t in tails]
    out += ['<path d="%s" fill="%s"/>' % (d, fill) for d in loops]
    for side in (-1, 1):
        out.append('<path d="M%s %s L%s %s Q%s %s %s %s Z" fill="%s"/>' % (
            num(cx), num(cy), num(cx + side * s * 0.6), num(cy - s * 0.3),
            num(cx + side * s * 0.84), num(cy + s * 0.03), num(cx + side * s * 0.56), num(cy + s * 0.24), deep))
    k = s * 0.25
    out.append('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s"/>' % (
        num(cx - k), num(cy - k * 1.12), num(k * 2), num(k * 2.24), num(k * 0.42), fill))
    out.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (
        num(cx - k * 0.46), num(cy - k * 1.12), num(k * 0.2), num(k * 2.24), deep))
    out.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (
        num(cx + k * 0.26), num(cy - k * 1.12), num(k * 0.2), num(k * 2.24), deep))
    return "".join(out)


def band(x: float, y: float, w: float, h: float, fill: str, shadow: str, vertical: bool = False, lift: float = 8.0) -> str:
    """One ribbon: flat strip, two pale woven edge lines and a hard shadow."""
    out = []
    if lift:
        if vertical:
            out.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s" opacity="0.32"/>' % (num(x + lift), num(y), num(w), num(h), shadow))
        else:
            out.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s" opacity="0.32"/>' % (num(x), num(y + lift), num(w), num(h), shadow))
    out.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (num(x), num(y), num(w), num(h), fill))
    edge = max(3.0, (w if vertical else h) * 0.045)
    inset = (w if vertical else h) * 0.11
    for offset in (inset, (w if vertical else h) - inset - edge):
        if vertical:
            out.append('<rect x="%s" y="%s" width="%s" height="%s" fill="#FFFFFF" opacity="0.2"/>' % (num(x + offset), num(y), num(edge), num(h)))
        else:
            out.append('<rect x="%s" y="%s" width="%s" height="%s" fill="#FFFFFF" opacity="0.2"/>' % (num(x), num(y + offset), num(w), num(edge)))
    return "".join(out)


def parcel(x: float, y: float, w: float, h: float, body: str, ribbon: str, ribbon_deep: str,
           pattern_id: str, shadow: str, with_bow: bool = True) -> str:
    """Flat parcel seen from the front: patterned body, overhanging lid, ribbon and a small bow."""
    lid_h = max(18.0, h * 0.2)
    over = w * 0.05
    rw = w * 0.17
    out = [
        '<rect x="%s" y="%s" width="%s" height="%s" fill="%s" opacity="0.3"/>' % (num(x + 10), num(y + lid_h + 10), num(w), num(h - lid_h), shadow),
        '<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (num(x), num(y + lid_h), num(w), num(h - lid_h), body),
    ]
    if pattern_id:
        out.append('<rect x="%s" y="%s" width="%s" height="%s" fill="url(#%s)"/>' % (num(x), num(y + lid_h), num(w), num(h - lid_h), pattern_id))
    out.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (num(x + w / 2 - rw / 2), num(y + lid_h), num(rw), num(h - lid_h), ribbon))
    out.append('<rect x="%s" y="%s" width="%s" height="%s" fill="#000000" opacity="0.2"/>' % (num(x), num(y + lid_h), num(w), num(max(5.0, h * 0.035))))
    out.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (num(x - over), num(y), num(w + over * 2), num(lid_h), body))
    out.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (num(x + w / 2 - rw / 2), num(y), num(rw), num(lid_h), ribbon))
    if with_bow:
        out.append(bow(x + w / 2, y - w * 0.02, w * 0.2, ribbon, ribbon_deep, shadow, 0.0))
    return "".join(out)


def pinked_card(x: float, y: float, w: float, h: float, fill: str, shadow: str, tooth: float = 22.0, lift: float = 10.0) -> str:
    """Label card with a pinking-shear (zigzag) lower edge and a punched hole."""
    count = max(6, int(round(w / tooth)))
    step = w / count
    depth = step * 0.5

    def outline(dy: float):
        shape = [(x, y + dy), (x + w, y + dy), (x + w, y + h - depth + dy)]
        for k in range(count):
            right = x + w - k * step
            shape.append((right - step / 2.0, y + h + dy))
            shape.append((right - step, y + h - depth + dy))
        return shape

    out = '<polygon points="%s" fill="%s" opacity="0.34"/>' % (pts(outline(lift)), shadow)
    out += '<polygon points="%s" fill="%s"/>' % (pts(outline(0.0)), fill)
    return out
