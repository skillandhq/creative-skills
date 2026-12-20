"""SVG scene backgrounds: sun halo rings, rainbow arc band, wave band, nested arch stage."""

from __future__ import annotations

import hashlib

SVG_NS = "http" + "://www.w3.org/2000/svg"


def _n(value: float) -> str:
    return str(int(round(value)))


def _seed(card_id: str) -> int:
    return int(hashlib.sha256(card_id.encode("utf-8")).hexdigest()[:6], 16) % 900 + 1


def _arch_path(x0: float, x1: float, top: float, floor: float) -> str:
    r = min((x1 - x0) / 2.0, max(floor - top, 1))
    return "M%s,%s L%s,%s A%s,%s 0 0 1 %s,%s L%s,%s Z" % (
        _n(x0), _n(floor), _n(x0), _n(top + r), _n(r), _n(r), _n(x1), _n(top + r), _n(x1), _n(floor))


def _sun_halo(g: dict, pal: dict) -> tuple[str, dict]:
    u, cx, floor = g["u"], g["cx"], g["floor"]
    cy = floor - g["ph"] * 0.44
    if g["wide"]:
        radius = min(g["side_limit"], g["h"] * 0.60)
    else:
        radius = min(cy - (g["top"] + 2 * u), g["side_limit"])
    radius = max(radius, 20 * u)
    step = radius * 0.11
    parts = []
    for i, colour in enumerate(pal["bands"]):
        parts.append('<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (_n(cx), _n(cy), _n(radius - i * step), colour))
    inner = radius - 5 * step
    parts.append('<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (_n(cx), _n(cy), _n(inner), pal["sun"]))
    window = {"shape": "circle", "x": cx - inner, "y": cy - inner, "w": 2 * inner, "h": 2 * inner}
    return "".join(parts), window


def _rainbow_arc(g: dict, pal: dict) -> tuple[str, dict]:
    u, cx, floor = g["u"], g["cx"], g["floor"]
    sw = 3.3 * u
    count = len(pal["bands"])
    outer = max(g["pw"] / 2.0 + 3.5 * u + count * sw, 30 * u)
    outer = min(outer, g["side_limit"])
    apex = max(g["py"] - 8 * u, g["top"] + 1.5 * u)
    ya = apex + outer
    parts = []
    for i, colour in enumerate(pal["bands"]):
        r = outer - (i + 0.5) * sw
        parts.append(
            '<path d="M%s,%s L%s,%s A%s,%s 0 0 1 %s,%s L%s,%s" fill="none" stroke="%s" stroke-width="%s"/>'
            % (_n(cx - r), _n(floor), _n(cx - r), _n(ya), _n(r), _n(r), _n(cx + r), _n(ya), _n(cx + r), _n(floor),
               colour, _n(sw + 1)))
    inner = outer - count * sw
    parts.append('<path d="%s" fill="%s"/>' % (_arch_path(cx - inner, cx + inner, ya - inner, floor), pal["sun"]))
    window = {"shape": "arch", "x": cx - inner, "y": ya - inner, "w": 2 * inner, "h": floor - (ya - inner)}
    return "".join(parts), window


def _wave_band(g: dict, pal: dict) -> tuple[str, dict]:
    u, cx, floor, w = g["u"], g["cx"], g["floor"], g["w"]
    sw = (3.0 if g["wide"] else 3.5) * u
    amp = (2.8 if g["wide"] else 3.6) * u
    count = len(pal["bands"])
    disc_r = max(g["pw"] * 0.60, 17 * u)
    disc_cy = floor - g["ph"] * 0.50 - 2 * u
    if not g["wide"]:
        disc_r = min(disc_r, disc_cy - (g["top"] + 2 * u))
    else:
        disc_r = min(disc_r, g["side_limit"])
    parts = ['<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (_n(cx), _n(disc_cy), _n(disc_r), pal["sun"])]
    half = w / 3.0
    first = floor - 2 * u - amp - (count - 0.5) * sw
    start = cx - half * 0.5 - 4 * half
    for i, colour in enumerate(pal["bands"]):
        y = first + i * sw
        d = "M%s,%s q%s,%s %s,0" % (_n(start), _n(y), _n(half / 2.0), _n(-2 * amp), _n(half))
        d += (" t%s,0" % _n(half)) * 9
        parts.append('<path d="%s" fill="none" stroke="%s" stroke-width="%s"/>' % (d, colour, _n(sw + 1)))
    window = {"shape": "circle", "x": cx - disc_r, "y": disc_cy - disc_r, "w": 2 * disc_r, "h": 2 * disc_r,
              "cut": first - amp - sw * 0.5}
    return "".join(parts), window


def _arch_stage(g: dict, pal: dict) -> tuple[str, dict]:
    u, cx, floor = g["u"], g["cx"], g["floor"]
    step = 3.6 * u
    outer_w = max(g["pw"] + 17 * u, 46 * u)
    outer_w = min(outer_w, 2 * g["side_limit"])
    top = max(g["py"] - 12 * u, g["top"] + (2 * u if not g["wide"] else 0))
    colours = [pal["bands"][0], pal["bands"][1], pal["bands"][2], pal["sun"]]
    parts = []
    window = {}
    for i, colour in enumerate(colours):
        x0, x1, t = cx - outer_w / 2.0 + i * step, cx + outer_w / 2.0 - i * step, top + i * step
        parts.append('<path d="%s" fill="%s"/>' % (_arch_path(x0, x1, t, floor), colour))
        window = {"shape": "arch", "x": x0, "y": t, "w": x1 - x0, "h": floor - t}
    return "".join(parts), window


def _pedestal(g: dict, pal: dict) -> str:
    u, cx, floor = g["u"], g["cx"], g["floor"]
    rx, ry, cy, depth = g["pw"] * 0.60, 2.6 * u, floor + 2.6 * u, 3.6 * u
    return (
        '<path d="M%s,%s L%s,%s A%s,%s 0 0 0 %s,%s L%s,%s Z" fill="%s"/>'
        '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="%s"/>'
        % (_n(cx - rx), _n(cy), _n(cx - rx), _n(cy + depth), _n(rx), _n(ry), _n(cx + rx), _n(cy + depth),
           _n(cx + rx), _n(cy), pal["bands"][1], _n(cx), _n(cy), _n(rx), _n(ry), pal["floor_edge"]))


BUILDERS = {
    "sun-halo": _sun_halo,
    "rainbow-arc": _rainbow_arc,
    "wave-band": _wave_band,
    "arch-stage": _arch_stage,
}


def build_scene(scene: str, g: dict, pal: dict, card_id: str, has_backdrop: bool) -> tuple[str, dict]:
    """Return (svg markup, window box). The window is where an optional backdrop photo is placed."""
    w, h, u, floor, cx = g["w"], g["h"], g["u"], g["floor"], g["cx"]
    motif, window = BUILDERS[scene](g, pal)
    glow_cy = floor - g["ph"] * 0.5
    defs = (
        '<defs><clipPath id="wall"><rect x="0" y="0" width="%d" height="%d"/></clipPath>'
        '<radialGradient id="glow" gradientUnits="userSpaceOnUse" cx="%s" cy="%s" r="%s">'
        '<stop offset="0" stop-color="#fff" stop-opacity=".16"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>'
        '</radialGradient>'
        '<linearGradient id="fl" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#000" stop-opacity="0"/>'
        '<stop offset="1" stop-color="#000" stop-opacity=".2"/></linearGradient>'
        '<filter id="gr" x="0" y="0" width="100%%" height="100%%">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed="%d"/>'
        '<feColorMatrix type="matrix" values="0 0 0 0 %s 0 0 0 0 %s 0 0 0 0 %s 0 0 0 1.5 -0.62"/></filter></defs>'
        % ((w, floor, _n(cx), _n(glow_cy), _n(max(w, h) * 0.62), _seed(card_id)) + tuple(pal["grain"].split()))
    )
    floor_part = (
        '<rect x="0" y="%d" width="%d" height="%d" fill="%s"/><rect x="0" y="%d" width="%d" height="%d" fill="url(#fl)"/>'
        '<rect x="0" y="%d" width="%d" height="%s" fill="%s"/><rect x="0" y="%s" width="%d" height="%s" fill="%s" opacity=".55"/>'
        % (floor, w, h - floor, pal["floor"], floor, w, h - floor,
           floor, w, _n(max(0.45 * u, 3)), pal["floor_edge"], _n(floor + 1.3 * u), w, _n(max(0.2 * u, 2)), pal["floor_edge"])
    )
    extra = _pedestal(g, pal) if scene == "arch-stage" and g["cutout"] else ""
    svg = (
        '<svg class="scene" xmlns="%s" viewBox="0 0 %d %d" width="%d" height="%d" aria-hidden="true">%s'
        '<rect width="%d" height="%d" fill="%s"/><rect width="%d" height="%d" fill="url(#glow)"/>'
        '<g clip-path="url(#wall)">%s</g>%s%s'
        '<rect width="%d" height="%d" filter="url(#gr)" opacity=".5"/></svg>'
        % (SVG_NS, w, h, w, h, defs, w, h, pal["field"], w, h, motif, floor_part, extra, w, h)
    )
    # The backdrop window never reaches below the tabletop line.
    limit = min(floor, window.get("cut", floor))
    box = {
        "shape": window["shape"], "x": int(round(window["x"])), "y": int(round(window["y"])),
        "w": int(round(window["w"])), "full_h": int(round(window["h"])),
        "h": int(round(min(window["h"], limit - window["y"]))),
    }
    return svg, box
