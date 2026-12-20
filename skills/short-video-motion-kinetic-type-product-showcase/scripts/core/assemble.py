"""Entry point of the pure core: brief text and options in, keyframe timelines and documents out."""

from __future__ import annotations

from typing import Any

from . import docs, rhythm, scenes
from .guards import normalise
from .stage import BASE_CSS, Stage, palette
from .textfit import reading_units
from .tokens import FIT_PROBE, MODE, PLAN_ID, RATIOS, SKILL, VERSION


def _fail(issues: Any) -> dict[str, Any]:
    return {"ok": False, "skill": SKILL, "planId": PLAN_ID, "version": VERSION, "mode": MODE,
            "errors": issues.errors, "warnings": issues.warnings, "checks": issues.checks}


def assemble_kinetic_showcase(payload: dict) -> dict:
    """Build every requested canvas in one call. Deterministic: same input, same bytes."""
    model, issues = normalise(payload)
    if issues.errors:
        return _fail(issues)
    plan = rhythm.plan(model, issues)
    if plan is None or issues.errors:
        return _fail(issues)
    colors = palette(model["mood"], model["accent"])
    if colors["calibrated"]:
        issues.warn("ACCENT_CALIBRATED", "accent", "Accent %s was adjusted to %s so text on it reaches 4.5:1."
                    % (colors["requestedAccent"], colors["accent"]))
    issues.check("contrast", colors["contrastOnAccent"] >= 4.5 and colors["contrastHiOnInk"] >= 4.5,
                 "text on accent %s:1, accent text on ink %s:1, paper on ink %s:1" % (
                     colors["contrastOnAccent"], colors["contrastHiOnInk"], colors["contrastPaperOnInk"]))

    timelines = []
    canvases = []
    metas: dict[str, dict[str, Any]] = {}
    used: list[str] = []
    for ratio in model["ratios"]:
        stage = Stage(ratio, model, colors)
        built = []
        for shot in plan["shots"]:
            scene = scenes.build(stage, shot, model)
            meta = scene.pop("meta")
            metas.setdefault(shot["id"], meta)
            if meta["photo"] and meta["photo"] not in used:
                used.append(meta["photo"])
            built.append(scene)
        for problem in stage.problems:
            issues.error("LAYOUT_OVERFLOW", "layout", problem + ".")
        spec = RATIOS[ratio]
        timelines.append({
            "ratio": ratio, "file": spec["file"], "width": stage.W, "height": stage.H,
            "spec": {
                "width": stage.W, "height": stage.H, "fps": plan["fps"], "duration": plan["duration"],
                "background": colors["ink"], "safeZone": dict(spec["safe"]), "css": BASE_CSS, "scenes": built,
            },
        })
        canvases.append({
            "ratio": ratio, "width": stage.W, "height": stage.H,
            "layers": sum(len(s["layers"]) for s in built),
            "maxKeyframes": max(len(layer["keyframes"]) for s in built for layer in s["layers"]),
            "minLabelPx": stage.min_label if stage.min_label < 10 ** 6 else 0,
            "minDisplayCapPx": int(stage.min_cap) if stage.min_cap < 10 ** 6 else 0,
            "minSafeMarginPx": int(stage.safe_margin) if stage.safe_margin < 10 ** 6 else 0,
        })
    if issues.errors:
        return _fail(issues)
    issues.check("safe-zone", True, "every text block sits inside the platform safe box on %s" % ", ".join(model["ratios"]))
    issues.check("minimum-size", True, "smallest label %d px, smallest display cap height %d px" % (
        min(c["minLabelPx"] for c in canvases), min(c["minDisplayCapPx"] for c in canvases)))
    issues.check("keyframe-budget", all(c["maxKeyframes"] <= 16 for c in canvases),
                 "at most %d keyframes on a track; frames are interpolated locally" % max(c["maxKeyframes"] for c in canvases))

    # Reading time of the main copy (headline and sub line) against each selling-point shot.
    for shot in plan["shots"]:
        if shot["kind"] == "point":
            point = model["points"][shot["index"]]
            need = reading_units(" ".join(point["chunks"]) + " " + point["sub"]) + 0.5
            if need > shot["duration"] * 1.3:
                issues.warn("READING_FAST", "points[%d]" % shot["index"],
                            "Point %d needs about %.1f s to read but its shot lasts %.1f s; shorten the sub line or slow the tempo."
                            % (shot["index"] + 1, need, shot["duration"]))

    cues = docs.caption_lines(model, plan["shots"])
    rows = docs.storyboard_rows(model, plan["shots"], metas, cues)
    claims = []
    for index, point in enumerate(model["points"]):
        if point["basis"]:
            claim = (point["statValue"] + " " + point["statUnit"]).strip() if point["statValue"] else " ".join(point["chunks"])
            claims.append({"field": "points[%d]" % index, "claim": claim, "basis": point["basis"]})
    note_keys = ["note_real", "note_audio_user" if model["hasAudio"] else "note_audio_silent", "note_platform"]
    audit = {
        "skill": SKILL, "version": VERSION, "lang": model["lang"],
        "rhythm": {"duration": plan["duration"], "fps": plan["fps"], "bpm": plan["bpm"], "source": plan["source"],
                   "pattern": plan["pattern"], "shots": len(plan["shots"]),
                   "maxFlashesPerSecond": plan["maxFlashesPerSecond"]},
        "palette": colors, "checks": issues.checks, "canvases": canvases, "claims": claims,
        "price": model["price"], "photosUsed": used,
        "photoKinds": {p["id"]: p["kind"] for p in model["photos"]},
        "audio": "user-licensed" if model["hasAudio"] else "silent",
        "noteKeys": note_keys, "warnings": issues.warnings,
    }
    return {
        "ok": True, "skill": SKILL, "planId": PLAN_ID, "version": VERSION, "mode": MODE,
        "lang": model["lang"], "palette": colors,
        "rhythm": {"duration": plan["duration"], "fps": plan["fps"], "bpm": plan["bpm"], "source": plan["source"],
                   "shots": plan["shots"]},
        "timelines": timelines,
        "fitProbe": FIT_PROBE,
        "assetSlots": used,
        "hasAudio": model["hasAudio"],
        "storyboardMd": docs.storyboard_md(model, plan, rows, colors),
        "storyboardCsv": docs.storyboard_csv(model, rows),
        "captionsSrt": docs.captions_srt(cues),
        "captionsVtt": docs.captions_vtt(cues),
        "audit": audit,
        "auditMd": docs.audit_md(model, audit),
        "errors": [], "warnings": issues.warnings,
    }
