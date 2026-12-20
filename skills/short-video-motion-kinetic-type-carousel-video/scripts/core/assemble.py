"""Entry of the pure core: brief text in, keyframe timelines and documents out."""

from __future__ import annotations

import json

from .docs import build_audit_md, build_srt, build_storyboard
from .guards import normalize
from .messages import issue
from .scenes import build_css, build_timeline
from .timing import plan_clock
from .tokens import MOODS, PLAN_ID, RESPONSE_BUDGET, SKILL, VERSION


def _luminance(hex_color: str) -> float:
    parts = [int(hex_color[i:i + 2], 16) / 255.0 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contrast(a: str, b: str) -> float:
    la, lb = _luminance(a), _luminance(b)
    return round((max(la, lb) + 0.05) / (min(la, lb) + 0.05), 2)


def _tidy(value):
    """Normalise negative zero so every number passes strict JSON validation unchanged."""
    if type(value) is float:
        return value + 0.0 if value == 0 else value
    if isinstance(value, list):
        return [_tidy(item) for item in value]
    if isinstance(value, dict):
        return {key: _tidy(item) for key, item in value.items()}
    return value


def _fail(errors: list, warnings: list) -> dict:
    return {"ok": False, "skill": SKILL, "planId": PLAN_ID, "version": VERSION, "errors": errors,
            "warnings": warnings}


def assemble_carousel_video(payload: dict) -> dict:
    """Validate the brief, plan the clock and bake the timelines for the requested ratios."""
    if not isinstance(payload, dict):
        return _fail([issue("MISSING_FIELD", "en", "brief")], [])
    job, errors, warnings = normalize(payload)
    if errors:
        return _fail(errors, warnings)
    clocks, captions, errors = plan_clock(job)
    if errors:
        return _fail(errors, warnings)
    lang = job["lang"]
    timelines, layout_notes = [], {}
    manifest: list = []
    for ratio in job["ratios"]:
        timeline, texts, notes, problems = build_timeline(job, clocks, ratio)
        errors += problems
        timelines.append(timeline)
        layout_notes[timeline["key"]] = notes
        if not manifest:
            manifest = texts
    if errors:
        return _fail(errors, warnings)

    tones = MOODS[job["mood"]]["tones"]
    contrast = [{"tone": k, "typeOnField": _contrast(t["fg"], t["bg"]), "emphasisOnField": _contrast(t["em"], t["bg"])}
                for k, t in enumerate(tones)]
    hits = sorted(set(round(c["start"] + p, 3) for c in clocks for p in [c["head"]] + c["points"] + c["pulses"]))
    gaps = [round(hits[k + 1] - hits[k], 3) for k in range(len(hits) - 1)]
    peak = 0.0
    for k, start in enumerate(hits):
        peak = max(peak, float(len([h for h in hits[k:] if h < start + 1.0])))
    images = [s["image"]["slot"] for s in job["scenes"] if s["image"]]
    rights = job["rights"]
    checks = [
        {"name": "image rights", "detail": "%d image(s); images_cleared=%s; people_in_images=%s; people_consent=%s" % (
            len(images), str(rights["imagesCleared"]).lower(), str(rights["peopleInImages"]).lower(),
            str(rights["peopleConsent"]).lower())},
        {"name": "music", "detail": "none added; the video has no audio track unless you pass your own voice-over"},
        {"name": "clock", "detail": "%s; %d scene(s); %.2f s; cuts on frame boundaries at %d fps" % (
            "sentence timestamps" if job["voiced"] else "beat grid %g BPM" % job["bpm"], len(clocks),
            clocks[-1]["end"], job["fps"])},
        {"name": "motion rate", "detail": "at most %d scale hit(s) in any second (limit 3); smallest gap %.2f s; "
                                          "no full-frame luminance flashes" % (int(peak), min(gaps) if gaps else 0.0)},
        {"name": "text fidelity", "detail": "%d on-screen text item(s) and %d caption(s) carry the brief wording and "
                                            "digits unchanged (capitals only for Latin display type)" % (
                                                len(manifest), len(captions))},
        {"name": "contrast", "detail": "type on field %s; emphasis on field %s (emphasis is large display type only)" % (
            "/".join("%.1f" % c["typeOnField"] for c in contrast),
            "/".join("%.1f" % c["emphasisOnField"] for c in contrast))},
        {"name": "keyframe budget", "detail": "largest track has %d keyframes (limit 16); no per-frame tables" % max(
            len(layer["keyframes"]) for t in timelines for s in t["scenes"] for layer in s["layers"])},
    ]
    reminders = [w for w in warnings]
    report = {
        "skill": SKILL, "version": VERSION, "lang": lang, "mood": job["mood"], "ratios": job["ratios"],
        "fps": job["fps"], "bpm": job["bpm"], "clockSource": "voice" if job["voiced"] else "grid",
        "durationSec": clocks[-1]["end"], "rights": rights, "contrast": contrast, "checks": checks,
        "reminders": reminders, "textManifest": manifest, "layout": layout_notes,
        "captions": {"count": len(captions), "source": "voice" if job["voiced"] else "grid"},
        "scenes": [{"id": s["id"], "start": c["start"], "end": c["end"], "headline": c["head"],
                    "points": c["points"], "pulses": c["pulses"]} for s, c in zip(job["scenes"], clocks)],
    }
    result = _tidy({
        "ok": True, "skill": SKILL, "planId": PLAN_ID, "version": VERSION,
        "meta": {"lang": lang, "mood": job["mood"], "ratios": job["ratios"], "fps": job["fps"], "title": job["title"],
                 "durationSec": clocks[-1]["end"], "slots": images, "voiced": job["voiced"]},
        "css": build_css(job["mood"], lang), "timelines": timelines,
        "captionsSrt": build_srt(captions), "storyboardMd": build_storyboard(job, clocks),
        "auditReport": report, "auditReportMd": build_audit_md(job, report), "warnings": warnings,
    })
    size = len(json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    if size > RESPONSE_BUDGET:
        return _fail([issue("JOB_TOO_LARGE", lang, "cards", n=size, limit=RESPONSE_BUDGET)], warnings)
    return result
