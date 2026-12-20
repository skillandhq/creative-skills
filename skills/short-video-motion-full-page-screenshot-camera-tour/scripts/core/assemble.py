"""assemble_camera_tour: brief text and screenshot sizes in, keyframe-level tour plan out."""

from __future__ import annotations

import json
from typing import Any

from . import camera as cam
from . import docs, guards, scenes, stills, texts
from .layout import layout_pages, page_item, place_region
from .tokens import CANVASES, VERSION, r, resolve_style

RAW_BUDGET = 236_000
DEFAULT_TEXT_UNITS = {"browser": 14.5, "phone": 16.5}


def _fail(rep: guards.Report) -> dict:
    return {"ok": False, "version": VERSION, "errors": rep.errors, "warnings": rep.warnings}


def _text_units(frame: dict, page: dict) -> float:
    if page["bodyTextPx"]:
        return page["bodyTextPx"] * frame["scale"]
    return DEFAULT_TEXT_UNITS[frame["kind"]]


def _build_shots(job: dict, canvas: dict, frames: list, regions: list, spans: list, text_units: dict) -> list:
    by_page = {f["index"]: f for f in frames}
    shots: list = []
    visit_no = 0
    previous = None
    for recipe, span in zip(job["recipes"], spans):
        if recipe == "rise":
            shot = cam.rise(canvas, frames[0], span)
        elif recipe == "skim":
            shot = cam.skim(canvas, frames[0], span)
        elif recipe == "visit":
            region = regions[visit_no]
            visit_no += 1
            shot = cam.visit(canvas, region, span, job["stopTilt"], previous, text_units[region["page"]])
            previous = shot["leave"]
        elif recipe == "edge":
            shot = cam.edge(canvas, frames, span)
        elif recipe == "punch":
            region = regions[-1]
            shot = cam.punch(canvas, by_page[region["page"]], region, span, job["stopTilt"], text_units[region["page"]])
            previous = shot["leave"]
        else:
            shot = cam.reveal(canvas, frames, span, previous)
        number = len(shots) + 1
        suffix = "-%d" % shot["region"] if "region" in shot else ""
        shot["id"] = "%02d-%s%s" % (number, recipe, suffix)
        shots.append(shot)
    return shots


def _layers(job: dict, canvas: dict, tk: dict, shot: dict, regions: list, first: bool) -> list:
    """Screen-space overlays of one shot: the caption bar, and the pointer at reading stops."""
    lang, cls, dur = job["lang"], canvas["cls"], shot["end"] - shot["start"]
    site, total = job["site"], len(regions)
    layers: list = []
    if "region" in shot:
        region = regions[shot["region"] - 1]
        t_in = max(0.0, shot["arrive"] - 0.3)
        layers.append({"id": "caption", "role": "caption",
                       "html": scenes.caption_bar(cls, region["index"], total, region["title"], region["note"]),
                       "keyframes": [scenes.kf(0, opacity=0, y=26), scenes.kf(t_in, opacity=0, y=26, easing="linear"),
                                     scenes.kf(t_in + 0.42, opacity=1, y=0, easing="easeOutCubic"),
                                     scenes.kf(dur - 0.2, opacity=1, y=0, easing="linear"),
                                     scenes.kf(dur, opacity=0, y=0, easing="easeInCubic")]})
        stop = shot["stop"]
        tx, ty = cam.project(stop, canvas, min(region["x"] + region["w"] * 0.66, stop["x"] + canvas["viewW"] * 0.3 / stop["zoom"]),
                             region["y"] + region["h"] * 0.6)
        dx, dy = tx - canvas["width"] / 2.0, ty - canvas["height"] / 2.0
        t0, t1 = max(0.0, shot["arrive"] - 0.12), shot["arrive"] + 0.42
        frames = [scenes.kf(0, opacity=0, x=dx + 250, y=dy + 190), scenes.kf(t0, opacity=0, x=dx + 250, y=dy + 190, easing="linear"),
                  scenes.kf(t1, opacity=1, x=dx, y=dy, scale=1, easing="easeOutCubic"),
                  scenes.kf(t1 + 0.1, opacity=1, x=dx, y=dy, scale=0.84, easing="easeInOutCubic"),
                  scenes.kf(t1 + 0.24, opacity=1, x=dx, y=dy, scale=1, easing="easeOutCubic")]
        rip = [scenes.kf(0, opacity=0, x=dx, y=dy, scale=0.3), scenes.kf(t1 + 0.1, opacity=0, x=dx, y=dy, scale=0.3, easing="linear"),
               scenes.kf(t1 + 0.14, opacity=0.9, x=dx, y=dy, scale=0.36, easing="linear"),
               scenes.kf(t1 + 0.66, opacity=0, x=dx, y=dy, scale=1.5, easing="easeOutCubic")]
        end_x = dx
        if shot.get("pan"):
            end_x = dx - (stop["x2"] - stop["x"]) * stop["zoom"]
            frames.append(scenes.kf(shot["pan"][0], opacity=1, x=dx, y=dy, easing="linear"))
            frames.append(scenes.kf(shot["pan"][1], opacity=1, x=end_x, y=dy, easing="easeInOutCubic"))
        else:
            frames.append(scenes.kf(dur - 0.2, opacity=1, x=dx, y=dy, easing="linear"))
        frames.append(scenes.kf(dur, opacity=0, x=end_x, y=dy, easing="easeInCubic"))
        layers.append({"id": "ripple", "role": "pointer", "html": scenes.ripple(cls), "keyframes": rip})
        layers.append({"id": "pointer", "role": "pointer", "html": scenes.pointer(cls, tk), "keyframes": frames})
        return layers
    chip = texts.highlights(lang, total)
    line = site["url"] or site["tagline"]
    if shot["recipe"] == "rise":
        line = site["tagline"] or site["url"]
    if shot["recipe"] == "reveal":
        line = site["closing"] or site["url"] or site["tagline"]
    frames = [scenes.kf(0, opacity=1, y=0), scenes.kf(dur, opacity=1, y=0, easing="linear")]
    if first or shot["recipe"] == "reveal":
        t_in = 0.3 if first else 0.35 * dur
        frames = [scenes.kf(0, opacity=0, y=26), scenes.kf(t_in, opacity=0, y=26, easing="linear"),
                  scenes.kf(t_in + 0.45, opacity=1, y=0, easing="easeOutCubic"), scenes.kf(dur, opacity=1, y=0, easing="linear")]
    layers.append({"id": "site", "role": "caption", "html": scenes.site_bar(cls, site["name"], line, chip), "keyframes": frames})
    return layers


def _note_track(shots: list, index: int, total: float) -> list:
    """A note appears on the page when the camera reaches its region and stays to the end."""
    for shot in shots:
        if shot.get("region") == index:
            t = shot["start"] + max(0.0, shot["arrive"] - 0.25)
            return [{"t": 0.0, "v": 0.0}, {"t": r(t, 3), "v": 0.0, "e": "linear"}, {"t": r(t + 0.4, 3), "v": 1.0, "e": "easeOutCubic"},
                    {"t": r(total, 3), "v": 1.0, "e": "linear"}]
    return [{"t": 0.0, "v": 1.0}, {"t": r(total, 3), "v": 1.0, "e": "linear"}]


def _public_shot(shot: dict, layers: list, legible: dict) -> dict:
    out = {"id": shot["id"], "recipe": shot["recipe"], "start": shot["start"], "end": shot["end"], "page": shot["page"],
           "camera": shot["camera"], "layers": layers, "legibility": legible}
    if "region" in shot:
        out["region"] = shot["region"]
        out["arrive"] = shot["arrive"]
    return out


def assemble_camera_tour(payload: Any) -> dict:
    job, rep = guards.normalise(payload)
    if job is None:
        return _fail(rep)
    payload = payload if isinstance(payload, dict) else {}
    brief = payload.get("brief") if isinstance(payload.get("brief"), dict) else {}
    brand = payload.get("brandProfile") if isinstance(payload.get("brandProfile"), dict) else brief.get("brandProfile")
    tk, colour = resolve_style(job["style"], brand if isinstance(brand, dict) else None)
    lang = job["lang"]
    if job["stopTilt"] > cam.STOP_TILT_LIMIT:
        rep.error("STOP_TILT_TOO_STEEP", "stopTiltDeg", deg=("%g" % job["stopTilt"]), limit=int(cam.STOP_TILT_LIMIT))
        return _fail(rep)

    frames = layout_pages(job["pages"])
    by_page = {f["index"]: f for f in frames}
    pages = {p["index"]: p for p in job["pages"]}
    regions = []
    for region in job["regions"]:
        placed = place_region(by_page[region["page"]], region["rect"], region["index"])
        placed.update({"title": region["title"], "note": region["note"]})
        regions.append(placed)
    text_units = {f["index"]: _text_units(f, pages[f["index"]]) for f in frames}

    spans, per_visit, need = cam.allocate(job["duration"], job["fps"], job["recipes"])
    if per_visit < cam.MIN_VISIT_SECONDS:
        rep.error("DURATION_TOO_SHORT", "durationSec", "%d shots need at least %d seconds; raise durationSec or leave out skim or edge."
                  % (len(job["recipes"]), int(need) + 1))
        return _fail(rep)

    canvases: list = []
    shots_by_ratio: dict = {}
    for ratio in job["ratios"]:
        canvas = CANVASES[ratio]
        shots = _build_shots(job, canvas, frames, regions, spans, text_units)
        public: list = []
        for number, shot in enumerate(shots):
            legible = cam.legibility(shot, canvas, text_units[shot["page"]])
            field = "regions[%d]" % shot["region"] if "region" in shot else shot["id"]
            if legible["reading"]:
                hold = (shot["end"] - shot["start"]) - shot["arrive"] + 0.3
                region = regions[shot["region"] - 1]
                want = guards.reading_seconds(region["title"] + " " + region["note"])
                if hold < want:
                    rep.error("CAPTION_TOO_LONG_FOR_HOLD", field, "Caption %d needs about %.1f s on screen but the stop lasts %.1f s; "
                              "shorten it or raise durationSec." % (region["index"], want, hold))
                if legible["glyphPx"] < cam.GLYPH_FLOOR_PX:
                    rep.error("TEXT_TOO_SMALL_AT_STOP", field, px=("%g" % legible["glyphPx"]), ratio=ratio,
                              floor=int(cam.GLYPH_FLOOR_PX))
                elif legible["glyphPx"] < cam.GLYPH_GOOD_PX:
                    rep.warn("TEXT_SMALL_AT_STOP", field, "Page text at stop %d is about %g px tall on %s; a tighter region reads better."
                             % (region["index"], legible["glyphPx"], ratio))
            if legible["pitchMaxDeg"] > cam.SCENIC_PITCH_LIMIT or legible["yawDeg"] > cam.SCENIC_YAW_LIMIT:
                rep.error("TILT_TOO_STEEP", field, "Shot %s tilts past the limit of this kit." % shot["id"])
            public.append(_public_shot(shot, _layers(job, canvas, tk, shot, regions, number == 0), legible))
        shots_by_ratio[ratio] = shots
        canvases.append({"ratio": ratio, "file": canvas["file"], "width": canvas["width"], "height": canvas["height"],
                         "cls": canvas["cls"], "safeZone": canvas["safeZone"], "minFontPx": canvas["minFontPx"],
                         "camera": {"d": canvas["d"], "ax": canvas["ax"], "ay": canvas["ay"]},
                         "bgHtml": scenes.bench(canvas["cls"]), "shots": public})
    if rep.errors:
        return _fail(rep)

    first_shots = shots_by_ratio[job["ratios"][0]]
    items: list = []
    for frame in frames:
        item = page_item(frame)
        item.update({"id": "page-%d" % frame["index"], "kind": "page", "slot": "page-%d" % frame["index"],
                     "plateScale": frame["plateScale"], "html": scenes.page_markup(frame, pages[frame["index"]]),
                     "frame": {"kind": frame["kind"], "x": frame["x"], "y": frame["y"], "w": frame["fw"], "h": frame["fh"],
                               "contentX": frame["cx"], "contentY": frame["cy"], "contentW": frame["cw"], "contentH": frame["ch"]}})
        items.append(item)
    for region in regions:
        items.append({"id": "note-%d" % region["index"], "kind": "note", "x": region["box"][0], "y": region["box"][1],
                      "w": region["box"][2], "h": region["box"][3], "plateScale": 2.0, "html": scenes.note_markup(region),
                      "track": _note_track(first_shots, region["index"], job["duration"])})

    audit = docs.build_audit(job, colour, frames, regions, canvases, rep.warnings)
    result = {
        "ok": True, "version": VERSION, "lang": lang, "style": job["style"], "mode": job["mode"], "fps": job["fps"],
        "duration": r(spans[-1][1], 4), "background": tk["bench"], "haze": {"colour": tk["haze"], "strength": 0.9},
        "css": scenes.build_css(tk, job["ratios"], lang), "plane": {"items": items}, "canvases": canvases,
        "stills": stills.build(job, tk, frames, regions, text_units),
        "regionSheet": {"accent": tk["accent"], "onAccent": tk["onAccent"],
                        "regions": [{"index": g["index"], "page": g["page"], "rect": g["rect"], "title": g["title"]}
                                    for g in job["regions"]],
                        "redact": job["redact"]},
        "redact": job["redact"],
        "srt": docs.build_srt(first_shots, regions, job),
        "storyboardMd": docs.build_storyboard(job, first_shots, regions),
        "auditMd": docs.build_audit_md(job, audit),
        "projectReadmeMd": docs.build_readme(job),
        "audit": audit, "labels": docs.local_labels(lang), "warnings": rep.warnings,
        "rules": {"textOverflowTolerancePx": 2, "glyphFloorPx": cam.GLYPH_FLOOR_PX, "stopTiltLimitDeg": cam.STOP_TILT_LIMIT},
    }
    size = len(json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    if size > RAW_BUDGET:
        rep.error("JOB_TOO_LARGE", "brief", detail="plan of %d bytes, limit %d" % (size, RAW_BUDGET))
        return _fail(rep)
    return result
