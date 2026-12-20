"""Keyframe tracks (at most 16 per layer). The local shell interpolates them at t = frame / fps."""

from __future__ import annotations


def _kf(t: float, easing: str = "", **state) -> dict:
    out: dict = {"t": round(max(0.0, t), 3)}
    for key in ("x", "y"):
        if abs(state.get(key, 0.0)) > 0.04:
            out[key] = round(state[key], 1)
    if abs(state.get("scale", 1.0) - 1.0) > 1e-5:
        out["scale"] = round(state["scale"], 4)
    if state.get("opacity", 1.0) < 0.9995:
        out["opacity"] = round(max(0.0, state["opacity"]), 3)
    clip = state.get("clip")
    if clip and any(abs(v) > 0.004 for v in clip):
        out["clipInset"] = [round(v, 2) for v in clip]
    if easing:
        out["easing"] = easing
    return out


def _box_clip(box: dict, width: int, height: int, pad: float = 0.0) -> list:
    return [(box["y"] - pad) * 100.0 / height, (width - box["x"] - box["w"] - pad) * 100.0 / width,
            (height - box["y"] - box["h"] - pad) * 100.0 / height, (box["x"] - pad) * 100.0 / width]


def _about(box: dict, width: int, height: int, scale: float) -> tuple:
    """Offset that makes a canvas-centre scale behave like a scale about the centre of `box`."""
    px = box["x"] + box["w"] / 2.0 - width / 2.0
    py = box["y"] + box["h"] / 2.0 - height / 2.0
    return (1.0 - scale) * px, (1.0 - scale) * py


def cut_track(index: int) -> list:
    """Wipe panel in the previous field colour: up on even scenes, sideways on odd scenes."""
    gone = [0.0, 0.0, 100.0, 0.0] if index % 2 == 0 else [0.0, 0.0, 0.0, 100.0]
    return [_kf(0.0), _kf(0.36, "easeInOutCubic", clip=gone)]


def bar_track(box: dict, index: int, count: int, length: float, width: int) -> list:
    """Progress line: grows linearly across this card's share of the bar."""
    left = box["x"] * 100.0 / width
    def right(done: float) -> float:
        return (width - box["x"] - box["w"] * done / count) * 100.0 / width
    return [_kf(0.0, clip=[0.0, right(index), 0.0, left]),
            _kf(length, "linear", clip=[0.0, right(index + 1), 0.0, left])]


def line_track(box: dict, k: int, rows: int, clock: dict, scene_index: int, last: bool, width: int, height: int) -> list:
    """Mask reveal, then a slow push with counter-drift and a scale punch on every pulse, then mask out."""
    length = clock["length"]
    start = clock["head"] + k * min(0.14, clock["beat"] * 0.25)
    pad = box["size"] * 0.16
    tight = _box_clip(dict(box, x=0, w=width), width, height, pad)
    settle = start + 0.5
    frames = []
    if scene_index % 2 == 0:
        shift = box["h"] + 2 * pad
        hidden = [tight[0] - shift * 100.0 / height, 0.0, tight[2] + shift * 100.0 / height, 0.0]
        frames.append(_kf(start, y=shift, clip=hidden))
    else:
        shift = -(box["w"] + 40.0)
        side = _box_clip(box, width, height, pad)
        hidden = [side[0], side[1] + shift * 100.0 / width, side[2], side[3] - shift * 100.0 / width]
        tight = side
        frames.append(_kf(start, x=shift, clip=hidden))
    frames.append(_kf(settle, "easeOutExpo", clip=tight))
    frames.append(_kf(settle + 0.03, "linear"))
    out_at = length - 0.26 - (rows - 1 - k) * 0.03
    span = max(0.2, (length if last else out_at) - settle)
    way = -1.0 if k % 2 else 1.0
    amp = 0.062 if box["hasEm"] else 0.034

    def drift(t: float, boost: float = 0.0) -> dict:
        u = max(0.0, min(1.0, (t - settle) / span))
        scale = (1.0 + 0.034 * u) * (1.0 + boost)
        dx, dy = _about(box, width, height, scale)
        return {"scale": scale, "x": dx + way * 16.0 * u, "y": dy}

    limit = (length - 0.2) if last else (out_at - 0.22)
    for pulse in clock["pulses"]:
        if settle + 0.12 <= pulse <= limit:
            frames.append(_kf(pulse, "easeOutCubic", **drift(pulse)))
            frames.append(_kf(pulse + 0.1, "easeOutCubic", **drift(pulse + 0.1, amp)))
    if last:
        frames.append(_kf(length, "easeOutCubic", **drift(length)))
        return frames
    state = drift(out_at)
    loose = _box_clip(dict(box, x=0, w=width), width, height, box["size"] * 0.3)
    frames.append(_kf(out_at, "easeOutCubic", clip=loose, **state))
    closed = [loose[0], 0.0, 100.0 - loose[0], 0.0]
    frames.append(_kf(length - 0.02, "easeInCubic", clip=closed, scale=state["scale"], x=state["x"],
                      y=state["y"] - box["h"] * 0.35))
    return frames


def tile_track(box: dict, clock: dict, last: bool, width: int, height: int) -> list:
    """Image tile: wipes open from the left while settling from 1.1x, breathes on pulses, wipes shut."""
    length = clock["length"]
    start = clock["image"] if clock["image"] is not None else clock["head"]
    tight = _box_clip(box, width, height)
    shut = [tight[0], 100.0 - tight[3], tight[2], tight[3]]
    settle = start + 0.6
    out_at = length - 0.3
    span = max(0.2, (length if last else out_at) - settle)

    def drift(t: float, boost: float = 0.0) -> dict:
        u = max(0.0, min(1.0, (t - settle) / span))
        scale = (1.0 + 0.045 * u) * (1.0 + boost)
        dx, dy = _about(box, width, height, scale)
        return {"scale": scale, "x": dx, "y": dy - 10.0 * u, "clip": tight}

    dx, dy = _about(box, width, height, 1.1)
    frames = [_kf(start, clip=shut, scale=1.1, x=dx, y=dy), _kf(settle, "easeOutExpo", clip=tight)]
    limit = (length - 0.2) if last else (out_at - 0.22)
    for pulse in clock["pulses"]:
        if settle + 0.12 <= pulse <= limit:
            frames.append(_kf(pulse, "easeOutCubic", **drift(pulse)))
            frames.append(_kf(pulse + 0.1, "easeOutCubic", **drift(pulse + 0.1, 0.02)))
    if last:
        frames.append(_kf(length, "easeOutCubic", **drift(length)))
        return frames
    state = drift(out_at)
    frames.append(_kf(out_at, "easeOutCubic", **state))
    gone = [tight[0], tight[1], tight[2], 100.0 - tight[1]]
    frames.append(_kf(length - 0.02, "easeInCubic", scale=state["scale"], x=state["x"], y=state["y"], clip=gone))
    return frames


def row_track(box: dict, start: float, next_start, clock: dict, last: bool, width: int, height: int) -> list:
    """Point or closing row: slides in with a punch on its cue, steps back when the next one speaks."""
    length = clock["length"]
    anchor = dict(box, w=box["w"] * 0.2)
    dx, dy = _about(anchor, width, height, 1.06)
    frames = [_kf(start, opacity=0.0, x=-44.0),
              _kf(start + 0.26, "easeOutCubic", scale=1.06, x=dx, y=dy),
              _kf(start + 0.56, "easeInOutCubic")]
    end = length if last else length - 0.24
    level = 1.0
    if next_start is not None and next_start + 0.3 < end:
        u = (next_start - start) / max(0.2, end - start)
        frames.append(_kf(next_start, "linear", x=12.0 * u))
        frames.append(_kf(next_start + 0.28, "easeOutCubic", x=12.0 * u, opacity=0.5))
        level = 0.5
    frames.append(_kf(end, "linear", x=12.0, opacity=level))
    if not last:
        frames.append(_kf(length - 0.03, "easeInCubic", x=40.0, opacity=0.0))
    return frames
