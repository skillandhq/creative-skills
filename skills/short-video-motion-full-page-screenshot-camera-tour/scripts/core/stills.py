"""Three showcase stills: hero angle, numbered map of the page, close-ups of every stop."""

from __future__ import annotations

from html import escape

from . import scenes, texts
from .tokens import r

W, H, D = 1920, 1080, 1700


def _view(rect: list, ax: float, ay: float, pose: dict, notes: bool, radius: int = 0) -> dict:
    return {"rect": rect, "radius": radius, "notes": notes, "camera": {"d": D, "ax": r(ax, 2), "ay": r(ay, 2)},
            "pose": {key: r(pose[key], 4) for key in ("x", "y", "zoom", "pitch", "yaw")}}


def build(job: dict, tk: dict, frames: list, regions: list, text_units: dict) -> list:
    lang = job["lang"]
    first = frames[0]
    chip = texts.highlights(lang, len(regions))
    if len(frames) > 1:
        chip += " / " + texts.ui(lang, "pages", n=len(frames))
    bench = scenes.bench("")

    hero_zoom = 800.0 / first["fw"] if first["kind"] == "browser" else 560.0 / first["fw"]
    hero_pose = {"x": first["x"] + first["fw"] * 0.5, "y": min(first["fh"] * 0.3, 600.0 / hero_zoom), "zoom": hero_zoom,
                 "pitch": 46.0, "yaw": -20.0}
    hero = {"file": "showcase-01-hero.png", "width": W, "height": H, "bgHtml": bench,
            "views": [_view([0, 0, W, H], 1340, 610, hero_pose, True)],
            "overlayHtml": scenes.hero_overlay(job, tk, chip)}

    left, right = first["x"] - 130.0, frames[-1]["x"] + frames[-1]["fw"] + 30.0
    tall = max(f["fh"] for f in frames)
    box = [110, 40, 800, 1000]
    zoom = min(box[2] * 0.96 / (right - left), box[3] * 0.97 / tall)
    map_pose = {"x": (left + right) / 2.0, "y": tall / 2.0, "zoom": zoom, "pitch": 0.0, "yaw": 0.0}
    legend_left = 1010
    page_map = {"file": "showcase-02-map.png", "width": W, "height": H, "bgHtml": bench,
                "views": [_view(box, box[2] / 2.0, box[3] / 2.0, map_pose, True)],
                "overlayHtml": scenes.map_overlay(job, legend_left, W - legend_left - 110)}

    count = len(regions)
    if count == 4:
        cells = [[96 + (i % 2) * 888, 170 + (i // 2) * 450, 840, 340] for i in range(4)]
    else:
        gap = 54
        width = (1728 - gap * (count - 1)) // count
        cells = [[96 + i * (width + gap), 190, width, 720] for i in range(count)]
    views = []
    for cell, region in zip(cells, regions):
        zoom = min(cell[2] * 0.9 / region["w"], cell[3] * 0.86 / region["h"], 2.2)
        pose = {"x": region["x"] + region["w"] / 2.0, "y": region["y"] + region["h"] / 2.0, "zoom": zoom, "pitch": 0.0, "yaw": 0.0}
        views.append(_view(cell, cell[2] / 2.0, cell[3] / 2.0, pose, False, 22))
    heading = ('<div class="ct"><div class="ct-h" style="left:96px;top:62px;font-size:50px" data-ct="title">%s</div>'
               '<div class="ct-mono" style="right:96px;top:84px;text-align:right">%s</div></div>'
               % (escape(job["site"]["name"]), escape(job["site"]["url"] or chip)))
    stops = {"file": "showcase-03-stops.png", "width": W, "height": H, "bgHtml": bench, "views": views,
             "overlayHtml": heading + scenes.cells_overlay(job, cells)}
    return [hero, page_map, stops]
