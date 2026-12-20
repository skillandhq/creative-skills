"""Local frame compositor: projects the page plane through the planned camera at t = frame / fps.

The plan (from the local core module, passed in by render.py) carries a few camera keyframes
per shot. This module only evaluates them and draws: no templates, styles or wording live here.
"""

from __future__ import annotations

import math
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops, ImageDraw

import sk_motion

CHANNELS = ("x", "y", "zoom", "pitch", "yaw")
NEAR = 0.1          # fraction of the perspective distance kept in front of the lens
WORKERS = 4


def _ease(name: str, u: float) -> float:
    u = max(0.0, min(1.0, u))
    if name == "linear":
        return u
    if name == "easeInCubic":
        return u ** 3
    if name == "easeOutCubic":
        return 1.0 - (1.0 - u) ** 3
    return 4.0 * u ** 3 if u < 0.5 else 1.0 - ((-2.0 * u + 2.0) ** 3) / 2.0


def channel(keys: list, t: float, log: bool = False) -> float:
    if t <= keys[0]["t"]:
        return float(keys[0]["v"])
    if t >= keys[-1]["t"]:
        return float(keys[-1]["v"])
    for a, b in zip(keys, keys[1:]):
        if a["t"] <= t <= b["t"]:
            p = _ease(b.get("e", "easeInOutCubic"), (t - a["t"]) / max(1e-6, b["t"] - a["t"]))
            if log:
                return math.exp(math.log(a["v"]) + (math.log(b["v"]) - math.log(a["v"])) * p)
            return a["v"] + (b["v"] - a["v"]) * p
    return float(keys[-1]["v"])


def pose_at(camera: dict, t: float) -> dict:
    return {name: channel(camera[name], t, log=(name == "zoom")) for name in CHANNELS}


def _mul(a: list, b: list) -> list:
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def _inv(m: list) -> list:
    a, b, c = m[0]
    d, e, f = m[1]
    g, h, i = m[2]
    det = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
    return [[(e * i - f * h) / det, (c * h - b * i) / det, (b * f - c * e) / det],
            [(f * g - d * i) / det, (a * i - c * g) / det, (c * d - a * f) / det],
            [(d * h - e * g) / det, (b * g - a * h) / det, (a * e - b * d) / det]]


def plane_matrix(pose: dict, lens: dict) -> list:
    """Homography from plane units to screen pixels (same chain as rotateX rotateY scale translate)."""
    k, x, y = pose["zoom"], pose["x"], pose["y"]
    sa, ca = math.sin(math.radians(pose["pitch"])), math.cos(math.radians(pose["pitch"]))
    sb, cb = math.sin(math.radians(pose["yaw"])), math.cos(math.radians(pose["yaw"]))
    d, ax, ay = float(lens["d"]), float(lens["ax"]), float(lens["ay"])
    row_x = [k * cb, 0.0, -k * cb * x]
    row_y = [k * sb * sa, k * ca, -k * (sb * sa * x + ca * y)]
    row_z = [-k * sb * ca, k * sa, k * (sb * ca * x - sa * y)]
    den = [-row_z[0], -row_z[1], d - row_z[2]]
    return [[row_x[j] * d + ax * den[j] for j in range(3)], [row_y[j] * d + ay * den[j] for j in range(3)], den]


class Plate:
    """A premultiplied RGBA picture of one plane item with a small mip chain."""

    def __init__(self, image: Image.Image, x: float, y: float, scale: float, track: list | None = None) -> None:
        self.x, self.y, self.scale, self.track = x, y, scale, track
        base = image if image.mode == "RGBa" else image.convert("RGBa")
        self.levels = [base]
        while min(self.levels[-1].size) > 256 and len(self.levels) < 6:
            self.levels.append(self.levels[-1].reduce(2))


def _clip_near(points: list, floor: float) -> tuple:
    """Clip a homogeneous polygon against w >= floor."""
    out, clipped = [], False
    for index, cur in enumerate(points):
        prev = points[index - 1]
        cur_in, prev_in = cur[2] >= floor, prev[2] >= floor
        if cur_in != prev_in:
            u = (floor - prev[2]) / (cur[2] - prev[2])
            out.append(tuple(prev[i] + (cur[i] - prev[i]) * u for i in range(3)))
            clipped = True
        if cur_in:
            out.append(cur)
    return out, clipped


def draw_plate(frame: Image.Image, plate: Plate, matrix: list, lens: dict, pose: dict, ss: int, opacity: float = 1.0) -> None:
    """Project one plate onto `frame` (RGBA) with supersampling `ss`."""
    if opacity <= 0.003:
        return
    width, height = frame.size
    minify = plate.scale / max(1e-6, pose["zoom"] * ss * max(0.4, math.sqrt(
        abs(math.cos(math.radians(pose["pitch"])) * math.cos(math.radians(pose["yaw"]))))))
    level = max(0, min(len(plate.levels) - 1, int(math.floor(math.log2(max(1.0, minify)) + 0.35))))
    source = plate.levels[level]
    step = plate.scale / (2 ** level)
    to_plane = [[1.0 / step, 0.0, plate.x], [0.0, 1.0 / step, plate.y], [0.0, 0.0, 1.0]]
    full = _mul(matrix, to_plane)
    sw, sh = source.size
    corners = [tuple(full[i][0] * px + full[i][1] * py + full[i][2] for i in range(3))
               for px, py in ((0, 0), (sw, 0), (sw, sh), (0, sh))]
    poly, clipped = _clip_near(corners, float(lens["d"]) * NEAR)
    if len(poly) < 3:
        return
    screen = [(p[0] / p[2], p[1] / p[2]) for p in poly]
    left = max(0, int(math.floor(min(p[0] for p in screen))))
    top = max(0, int(math.floor(min(p[1] for p in screen))))
    right = min(width, int(math.ceil(max(p[0] for p in screen))))
    bottom = min(height, int(math.ceil(max(p[1] for p in screen))))
    if right - left < 1 or bottom - top < 1:
        return
    to_out = [[ss, 0.0, -left * ss], [0.0, ss, -top * ss], [0.0, 0.0, 1.0]]
    inverse = _inv(_mul(to_out, full))
    norm = inverse[2][2]
    coeffs = [inverse[0][0] / norm, inverse[0][1] / norm, inverse[0][2] / norm, inverse[1][0] / norm, inverse[1][1] / norm,
              inverse[1][2] / norm, inverse[2][0] / norm, inverse[2][1] / norm]
    size = ((right - left) * ss, (bottom - top) * ss)
    piece = source.transform(size, Image.Transform.PERSPECTIVE, coeffs,
                             resample=Image.Resampling.BILINEAR if ss > 1 else Image.Resampling.BICUBIC)
    if clipped:
        mask = Image.new("L", size, 0)
        ImageDraw.Draw(mask).polygon([((px - left) * ss, (py - top) * ss) for px, py in screen], fill=255)
        piece = ImageChops.multiply(piece, Image.merge("RGBa", (mask, mask, mask, mask)))
    if ss > 1:
        piece = piece.reduce(ss)
    if opacity < 0.997:
        piece = piece.point(lambda v: int(v * opacity + 0.5))
    frame.alpha_composite(piece.convert("RGBA"), dest=(left, top))


def draw_plane(frame: Image.Image, plates: list, pose: dict, lens: dict, ss: int, t: float, notes: bool = True) -> None:
    matrix = plane_matrix(pose, lens)
    for plate in plates:
        if plate.track is None:
            draw_plate(frame, plate, matrix, lens, pose, ss)
        elif notes:
            draw_plate(frame, plate, matrix, lens, pose, ss, channel(plate.track, t))


class Overlay:
    """A screen-space layer cropped to its ink, drawn with sk_motion's 2D keyframe semantics."""

    def __init__(self, image: Image.Image) -> None:
        self.size = image.size
        box = image.getbbox()
        self.box = box or (0, 0, 1, 1)
        self.image = image.crop(self.box)

    def draw(self, frame: Image.Image, state: dict) -> None:
        opacity = float(state.get("opacity", 1.0))
        if opacity <= 0.003:
            return
        scale = float(state.get("scale", 1.0))
        cx, cy = self.size[0] / 2.0, self.size[1] / 2.0
        piece = self.image
        left = cx + (self.box[0] - cx) * scale + float(state.get("x", 0.0))
        top = cy + (self.box[1] - cy) * scale + float(state.get("y", 0.0))
        if abs(scale - 1.0) > 1e-3:
            piece = piece.resize((max(1, int(round(piece.width * scale))), max(1, int(round(piece.height * scale)))),
                                 Image.Resampling.BICUBIC)
        if opacity < 0.997:
            alpha = piece.getchannel("A").point(lambda v: int(v * opacity + 0.5))
            piece = piece.copy()
            piece.putalpha(alpha)
        x0, y0 = int(round(left)), int(round(top))
        crop = (max(0, -x0), max(0, -y0), min(piece.width, frame.width - x0), min(piece.height, frame.height - y0))
        if crop[2] > crop[0] and crop[3] > crop[1]:
            frame.alpha_composite(piece.crop(crop), dest=(max(0, x0), max(0, y0)))


def shot_supersample(shot: dict) -> int:
    """Upright shots are drawn 1:1; any tilt or side angle is drawn at twice the size and reduced."""
    flat = all(abs(key["v"]) < 0.5 for name in ("pitch", "yaw") for key in shot["camera"][name])
    return 1 if flat else 2


def compose(canvas: dict, shot: dict, plates: list, bench: Image.Image, overlays: dict, t: float, clean: bool) -> tuple:
    """One film frame at time t; returns (full RGB bytes, caption-free RGB bytes or None)."""
    local = max(0.0, t - shot["start"])
    frame = bench.copy()
    draw_plane(frame, plates, pose_at(shot["camera"], local), canvas["camera"], shot_supersample(shot), t)
    states = [(layer, sk_motion.eval_track(layer["keyframes"], local)) for layer in shot["layers"]]
    bare = None
    if clean:
        bare = frame.copy()
        for layer, state in states:
            if layer["role"] != "caption":
                overlays[layer["html"]].draw(bare, state)
        bare = bare.convert("RGB").tobytes()
    for layer, state in states:
        overlays[layer["html"]].draw(frame, state)
    return frame.convert("RGB").tobytes(), bare


def render_film(canvas: dict, fps: int, duration: float, plates: list, bench: Image.Image, overlays: dict, ffmpeg: Any,
                out_mp4: Path, clips_dir: Path | None, crf: int, shots_only: list | None = None) -> dict:
    """Encode the full tour and, in the same pass, one caption-free clip per shot."""
    width, height = canvas["width"], canvas["height"]
    shots = [s for s in canvas["shots"] if shots_only is None or s["id"] in shots_only]
    jobs = []
    for shot in shots:
        first, last = int(round(shot["start"] * fps)), int(round(shot["end"] * fps))
        jobs += [(shot, index) for index in range(first, last)]
    clips: list = []
    state: dict[str, Any] = {"shot": None, "enc": None}

    def work(job: tuple) -> tuple:
        return compose(canvas, job[0], plates, bench, overlays, job[1] / float(fps), clips_dir is not None)

    def close_clip() -> None:
        if state["enc"] is not None:
            state["enc"].__exit__(None, None, None)
            state["enc"] = None

    try:
        with ffmpeg.encoder(out_mp4, width, height, fps, crf=crf, preset="medium") as master:
            with ThreadPoolExecutor(max_workers=WORKERS) as pool:
                for start in range(0, len(jobs), WORKERS * 4):
                    chunk = jobs[start:start + WORKERS * 4]
                    for (shot, _index), (full, bare) in zip(chunk, pool.map(work, chunk)):
                        master.write(full)
                        if clips_dir is None:
                            continue
                        if state["shot"] != shot["id"]:
                            close_clip()
                            state["shot"] = shot["id"]
                            path = clips_dir / (shot["id"] + ".mp4")
                            state["enc"] = ffmpeg.encoder(path, width, height, fps, crf=crf, preset="medium")
                            state["enc"].__enter__()
                            clips.append(path)
                        state["enc"].write(bare)
    finally:
        close_clip()
    return {"frames": len(jobs), "clips": clips}


def render_view(view: dict, plates: list, background: Image.Image, ss: int = 3) -> Image.Image:
    """One still view (used by the showcase images): the plane seen through a fixed pose."""
    x, y, w, h = (int(v) for v in view["rect"])
    frame = background.crop((x, y, x + w, y + h)).convert("RGBA")
    draw_plane(frame, plates, view["pose"], view["camera"], ss, 1e9, notes=bool(view.get("notes")))
    radius = int(view.get("radius") or 0)
    if radius:
        mask = Image.new("L", (w * 2, h * 2), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1), radius * 2, fill=255)
        frame.putalpha(mask.resize((w, h), Image.Resampling.LANCZOS))
    return frame
