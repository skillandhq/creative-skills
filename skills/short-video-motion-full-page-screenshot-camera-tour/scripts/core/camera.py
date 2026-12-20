"""Camera model and shot recipes.

The camera only trucks (x, y on the page plane), tilts (pitch) and dollies (zoom). Yaw is a pose
that stays constant inside a shot. Every channel carries a handful of keyframes; the local shell
interpolates them at t = frame / fps with the cubic easing family below.
"""

from __future__ import annotations

import math
from typing import Any

from .tokens import r

EASINGS = ("easeInOutCubic", "easeOutCubic", "easeInCubic", "linear")
CHANNELS = ("x", "y", "zoom", "pitch", "yaw")
BASE_SECONDS = {"rise": 2.4, "skim": 2.2, "edge": 2.2, "punch": 3.2, "reveal": 2.8}
MIN_VISIT_SECONDS = 2.6
STOP_TILT_LIMIT = 30.0     # at a reading stop, lines keep at least cos(30 deg) = 87% of their height
SCENIC_PITCH_LIMIT = 80.0
SCENIC_YAW_LIMIT = 68.0
GLYPH_FLOOR_PX = 11.0      # below this a reading stop is refused
GLYPH_GOOD_PX = 15.0       # below this a reading stop gets a warning


def ease(name: str, u: float) -> float:
    u = max(0.0, min(1.0, u))
    if name == "linear":
        return u
    if name == "easeInCubic":
        return u ** 3
    if name == "easeOutCubic":
        return 1.0 - (1.0 - u) ** 3
    return 4.0 * u ** 3 if u < 0.5 else 1.0 - ((-2.0 * u + 2.0) ** 3) / 2.0


def channel_value(keys: list, t: float, log: bool = False) -> float:
    if t <= keys[0]["t"]:
        return keys[0]["v"]
    if t >= keys[-1]["t"]:
        return keys[-1]["v"]
    for a, b in zip(keys, keys[1:]):
        if a["t"] <= t <= b["t"]:
            p = ease(b.get("e", "easeInOutCubic"), (t - a["t"]) / max(1e-6, b["t"] - a["t"]))
            if log:
                return math.exp(math.log(a["v"]) + (math.log(b["v"]) - math.log(a["v"])) * p)
            return a["v"] + (b["v"] - a["v"]) * p
    return keys[-1]["v"]


def pose_at(camera: dict, t: float) -> dict:
    return {name: channel_value(camera[name], t, log=(name == "zoom")) for name in CHANNELS}


def project(pose: dict, canvas: dict, u: float, v: float) -> tuple:
    """Screen position of plane point (u, v); mirrors the CSS chain rotateX rotateY scale translate."""
    qx, qy = (u - pose["x"]) * pose["zoom"], (v - pose["y"]) * pose["zoom"]
    a, b = math.radians(pose["pitch"]), math.radians(pose["yaw"])
    x1, z1 = qx * math.cos(b), -qx * math.sin(b)
    y2, z2 = qy * math.cos(a) - z1 * math.sin(a), qy * math.sin(a) + z1 * math.cos(a)
    den = canvas["d"] - z2
    if den <= 1.0:
        return (None, None)
    return (canvas["ax"] + x1 * canvas["d"] / den, canvas["ay"] + y2 * canvas["d"] / den)


def _k(t: float, v: float, e: str | None = None) -> dict:
    out = {"t": r(t, 3), "v": r(v, 4)}
    if e:
        out["e"] = e
    return out


def _const(v: float, end: float) -> list:
    return [_k(0.0, v), _k(end, v, "linear")]


def allocate(total: float, fps: int, recipes: list) -> tuple:
    """Split the film length over the shots; fixed recipes scale gently, visits share the rest."""
    factor = max(0.82, min(1.3, total / 24.0))
    visits = sum(1 for name in recipes if name == "visit")
    fixed = {name: BASE_SECONDS[name] * factor for name in recipes if name != "visit"}
    per_visit = (total - sum(fixed.values())) / visits if visits else 0.0
    bounds, cursor = [], 0.0
    for name in recipes:
        cursor += per_visit if name == "visit" else fixed[name]
        bounds.append(round(cursor * fps) / fps)
    bounds[-1] = round(total * fps) / fps
    starts = [0.0] + bounds[:-1]
    need = sum(fixed.values()) + visits * MIN_VISIT_SECONDS
    return [(r(s, 4), r(e, 4)) for s, e in zip(starts, bounds)], per_visit, need


def width_zoom(canvas: dict, page: dict, span: float | None = None) -> float:
    return canvas["viewW"] * (span or canvas["pageSpan"]) / page["fw"]


def station(canvas: dict, region: dict, tilt: float, text_px: float) -> dict:
    """Upright (or gently tilted) reading stop that frames one region.

    When fitting the whole region would leave the page text too small (a wide desktop block on
    the vertical canvas), the stop moves closer and reads the region with a slow sideways truck.
    """
    bx, by, bw, bh = region["box"]
    fit = min(canvas["viewW"] * 0.84 / bw, canvas["viewH"] * 0.84 / bh)
    fit = max(0.28, min(2.4, fit))
    need = GLYPH_GOOD_PX / max(1.0, text_px * math.cos(math.radians(tilt)))
    zoom = fit if fit >= need else min(need, fit * 1.7, canvas["viewH"] * 0.9 / bh)
    zoom = max(fit, zoom)
    centre = bx + bw / 2.0
    half = max(0.0, (bw * zoom - canvas["viewW"] * 0.92) / 2.0 / zoom)
    return {"x": centre - half, "x2": centre + half, "y": by + bh / 2.0, "zoom": zoom,
            "pitch": tilt, "yaw": 0.0}


def _hold_pan(xs: list, stop: dict, arrive: float, dur: float) -> list:
    """Sideways reading truck during the hold; returns its time window (or None)."""
    if stop["x2"] - stop["x"] < 1.0 or dur - arrive < 1.4:
        return None
    t0, t1 = arrive + 0.85, dur - 0.12
    xs.append(_k(t0, stop["x"], "linear"))
    xs.append(_k(t1, stop["x2"], "easeInOutCubic"))
    return [r(t0, 3), r(t1, 3)]


def _shot(recipe: str, span: tuple, camera: dict, **extra: Any) -> dict:
    out = {"recipe": recipe, "start": span[0], "end": span[1], "camera": camera}
    out.update(extra)
    return out


def rise(canvas: dict, page: dict, span: tuple) -> dict:
    """The page lies flat on the bench, then stands up until it faces the lens."""
    dur = span[1] - span[0]
    zoom = width_zoom(canvas, page)
    top_y = page["y"] + (canvas["ay"] - canvas["safeZone"]["top"] - 36) / zoom
    flat_y = page["y"] + 0.3 * canvas["viewH"] / zoom
    t0, t1 = 0.14 * dur, 0.9 * dur
    cx = page["x"] + page["fw"] / 2.0
    camera = {
        "x": _const(cx, dur),
        "y": [_k(0, flat_y), _k(t0, flat_y, "linear"), _k(t1, top_y, "easeInOutCubic")],
        "zoom": [_k(0, zoom * 1.18), _k(t0, zoom * 1.16, "linear"), _k(t1, zoom, "easeInOutCubic")],
        "pitch": [_k(0, 74.0), _k(t0, 73.0, "linear"), _k(t1, 0.0, "easeInOutCubic")],
        "yaw": _const(0.0, dur),
    }
    return _shot("rise", span, camera, page=page["index"])


def skim(canvas: dict, page: dict, span: tuple) -> dict:
    """A low pass just above the page, travelling down its length."""
    dur = span[1] - span[0]
    zoom = width_zoom(canvas, page) * 1.75
    cx = page["x"] + page["fw"] / 2.0
    y0, y1 = page["y"] + page["fh"] * 0.1, page["y"] + page["fh"] * min(0.72, 0.1 + 3400.0 / page["fh"])
    camera = {
        "x": [_k(0, cx - page["fw"] * 0.04), _k(dur, cx + page["fw"] * 0.04, "easeInOutCubic")],
        "y": [_k(0, y0), _k(dur, y1, "easeInOutCubic")],
        "zoom": _const(zoom, dur),
        "pitch": [_k(0, 77.0), _k(dur, 70.0, "easeInOutCubic")],
        "yaw": _const(0.0, dur),
    }
    return _shot("skim", span, camera, page=page["index"])


def visit(canvas: dict, region: dict, span: tuple, tilt: float, previous: dict | None, text_px: float) -> dict:
    """Fly to one region, settle upright, and let the pointer mark it."""
    dur = span[1] - span[0]
    stop = station(canvas, region, tilt, text_px)
    move = min(1.25, 0.4 * dur)
    if previous is None:
        start = {"x": stop["x"], "y": stop["y"] - 0.3 * canvas["viewH"] / stop["zoom"], "zoom": stop["zoom"] * 0.5,
                 "pitch": 32.0}
        zoom = [_k(0, start["zoom"]), _k(move, stop["zoom"], "easeInOutCubic")]
        pitch = [_k(0, start["pitch"]), _k(move, tilt, "easeInOutCubic")]
    else:
        start = previous
        travel = math.hypot(stop["x"] - start["x"], stop["y"] - start["y"]) * min(stop["zoom"], start["zoom"])
        dip = 0.62 if travel > 0.6 * canvas["viewH"] else 0.85
        mid = min(stop["zoom"], start["zoom"]) * dip
        zoom = [_k(0, start["zoom"]), _k(move / 2, mid, "easeInOutCubic"), _k(move, stop["zoom"], "easeInOutCubic")]
        pitch = [_k(0, start["pitch"]), _k(move / 2, max(tilt, 22.0), "easeInOutCubic"), _k(move, tilt, "easeInOutCubic")]
    zoom.append(_k(dur, stop["zoom"] * 1.035, "linear"))
    pitch.append(_k(dur, tilt, "linear"))
    xs = [_k(0, start["x"]), _k(move, stop["x"], "easeInOutCubic")]
    pan = _hold_pan(xs, stop, move, dur)
    camera = {
        "x": xs,
        "y": [_k(0, start["y"]), _k(move, stop["y"], "easeInOutCubic")],
        "zoom": zoom, "pitch": pitch, "yaw": _const(0.0, dur),
    }
    return _shot("visit", span, camera, region=region["index"], page=region["page"], arrive=r(move, 3), pan=pan,
                 stop=dict(stop, zoom=stop["zoom"] * 1.035),
                 leave=dict(stop, zoom=stop["zoom"] * 1.035, x=stop["x2"] if pan else stop["x"]))


def edge(canvas: dict, pages: list, span: tuple) -> dict:
    """The page turned on its edge; the camera slides along it."""
    dur = span[1] - span[0]
    first = pages[0]
    if len(pages) == 1:
        zoom = width_zoom(canvas, first) * 1.3
        x = _const(first["x"] + first["fw"] * 0.42, dur)
        y = [_k(0, first["y"] + first["fh"] * 0.16), _k(dur, first["y"] + first["fh"] * min(0.78, 0.16 + 2600.0 / first["fh"]),
                                                      "easeInOutCubic")]
    else:
        last = pages[-1]
        zoom = width_zoom(canvas, first) * 1.05
        x = [_k(0, first["x"] + first["fw"] * 0.3), _k(dur, last["x"] + last["fw"] * 0.5, "easeInOutCubic")]
        y = _const(first["y"] + min(p["fh"] for p in pages) * 0.34, dur)
    camera = {"x": x, "y": y, "zoom": _const(zoom, dur), "pitch": _const(7.0, dur), "yaw": _const(57.0, dur)}
    return _shot("edge", span, camera, page=first["index"])


def punch(canvas: dict, page: dict, region: dict, span: tuple, tilt: float, text_px: float) -> dict:
    """A fast push that stops dead on the last region."""
    dur = span[1] - span[0]
    stop = station(canvas, region, tilt, text_px)
    wide = min(width_zoom(canvas, page) * 0.72, stop["zoom"] * 0.5)
    wide_x = page["x"] + page["fw"] / 2.0
    wide_y = stop["y"] - 0.12 * canvas["viewH"] / wide
    t0 = min(0.3, 0.14 * dur)
    t1, t2 = t0 + 0.4, t0 + 0.62
    xs = [_k(0, wide_x), _k(t0, wide_x, "linear"), _k(t1, stop["x"], "easeInCubic")]
    pan = _hold_pan(xs, stop, t2, dur)
    camera = {
        "x": xs,
        "y": [_k(0, wide_y), _k(t0, wide_y, "linear"), _k(t1, stop["y"], "easeInCubic")],
        "zoom": [_k(0, wide), _k(t0, wide * 1.03, "linear"), _k(t1, stop["zoom"] * 1.075, "easeInCubic"),
                 _k(t2, stop["zoom"], "easeOutCubic"), _k(dur, stop["zoom"] * 1.02, "linear")],
        "pitch": _const(tilt, dur), "yaw": _const(0.0, dur),
    }
    return _shot("punch", span, camera, region=region["index"], page=region["page"], arrive=r(t2, 3), pan=pan,
                 stop=dict(stop, zoom=stop["zoom"] * 1.02),
                 leave=dict(stop, zoom=stop["zoom"] * 1.02, x=stop["x2"] if pan else stop["x"]))


def reveal(canvas: dict, pages: list, span: tuple, start: dict) -> dict:
    """Pull back until every page rests on the bench again."""
    dur = span[1] - span[0]
    left, right = pages[0]["x"], pages[-1]["x"] + pages[-1]["fw"]
    span_w = 0.6 if canvas["ratio"] == "16:9" else 0.88
    zoom = min(canvas["viewW"] * span_w / (right - left), start["zoom"] * 0.55)
    look_y = min(max(p["fh"] for p in pages) * 0.3, 0.72 * canvas["viewH"] / zoom)
    t1 = 0.82 * dur
    camera = {
        "x": [_k(0, start["x"]), _k(t1, (left + right) / 2.0, "easeInOutCubic")],
        "y": [_k(0, start["y"]), _k(t1, pages[0]["y"] + look_y, "easeInOutCubic")],
        "zoom": [_k(0, start["zoom"]), _k(t1, zoom, "easeInOutCubic"), _k(dur, zoom * 0.985, "linear")],
        "pitch": [_k(0, start["pitch"]), _k(t1, 40.0, "easeInOutCubic")],
        "yaw": _const(0.0, dur),
    }
    return _shot("reveal", span, camera, page=pages[0]["index"])


def legibility(shot: dict, canvas: dict, text_px: float) -> dict:
    """Projected size of the page's body text along the shot, and at its reading stop."""
    dur = shot["end"] - shot["start"]
    samples = [pose_at(shot["camera"], dur * i / 12.0) for i in range(13)]
    pitch_max = max(abs(p["pitch"]) for p in samples)
    yaw_max = max(abs(p["yaw"]) for p in samples)
    out = {"pitchMaxDeg": r(pitch_max, 1), "yawDeg": r(yaw_max, 1), "reading": "stop" in shot}
    if "stop" in shot:
        stop = shot["stop"]
        squash = math.cos(math.radians(stop["pitch"]))
        out["stopTiltDeg"] = r(stop["pitch"], 1)
        out["lineHeightKept"] = r(squash, 3)
        out["glyphPx"] = r(text_px * stop["zoom"] * squash, 1)
    return out
