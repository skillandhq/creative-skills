"""Scene clock: sentence timestamps when given, otherwise a beat grid. All times snap to frames."""

from __future__ import annotations

from .messages import issue
from .textfit import strip_marks
from .tokens import MAX_DURATION, MIN_CARD_SECONDS

MAX_PULSES = 5


def _snap(value: float, fps: int) -> float:
    return round(round(value * fps) / fps, 4)


def _thin(times: list, limit: int) -> list:
    if len(times) <= limit:
        return times
    step = (len(times) - 1) / float(limit - 1)
    return [times[int(round(k * step))] for k in range(limit)]


def _fill(hits: list, start: float, end: float, beat: float) -> list:
    """Hit times plus filler beats so no stretch longer than about two beats goes without a pulse."""
    marks = sorted(set(round(h, 4) for h in hits if start <= h < end))
    out: list = []
    cursor = start
    for mark in marks + [end]:
        gap = mark - cursor
        if gap > beat * 2.4:
            count = int(gap / (beat * 1.6))
            for k in range(1, count + 1):
                out.append(round(cursor + gap * k / (count + 1), 4))
        if mark < end:
            out.append(mark)
        cursor = mark
    return _thin(sorted(set(out)), MAX_PULSES)


def _grid(job: dict) -> list:
    fps, beat = job["fps"], 60.0 / job["bpm"]
    plans, clock = [], 0.0
    for scene in job["scenes"]:
        head = 0.5 * beat
        cursor = head
        image = None
        if scene["image"]:
            cursor += beat
            image = cursor
        points = []
        for _point in scene["points"]:
            cursor += 2 * beat
            points.append(cursor)
        url = None
        if scene["kind"] == "closing" and (scene["url"] or scene["note"]):
            cursor += 2 * beat
            url = cursor
        beats = max(6, int((cursor + 2.5 * beat) / beat + 0.999))
        length = beats * beat
        plans.append({"start": clock, "end": clock + length, "head": head, "image": image, "points": points,
                      "url": url, "extra": []})
        clock += length
    return [_finish(p, fps, beat) for p in plans]


def _voiced(job: dict) -> list:
    fps, beat = job["fps"], 60.0 / job["bpm"]
    scenes = job["scenes"]
    starts = []
    for i, scene in enumerate(scenes):
        first = scene["voice"][0]["start"]
        if i == 0:
            starts.append(0.0)
        else:
            prev_last = scenes[i - 1]["voice"][-1]
            starts.append(max(first - 0.35, min(first - 0.1, prev_last["start"] + 0.6), prev_last["end"] - 0.2))
    plans = []
    for i, scene in enumerate(scenes):
        start = starts[i]
        end = starts[i + 1] if i + 1 < len(scenes) else scene["voice"][-1]["end"] + 1.0
        cues = [c["start"] - start for c in scene["voice"]]
        head = max(0.0, cues[0])
        rest = cues[1:]
        slots = len(scene["points"]) + (1 if scene["kind"] == "closing" and (scene["url"] or scene["note"]) else 0)
        hits = rest[:slots]
        if len(hits) < slots:
            base = hits[-1] if hits else head
            room = max(0.2, (end - start) - 0.8 - base)
            missing = slots - len(hits)
            hits += [base + room * (k + 1) / (missing + 1) for k in range(missing)]
        url = None
        if slots > len(scene["points"]):
            url = hits[-1]
            hits = hits[:-1]
        image = None
        if scene["image"]:
            nxt = hits[0] if hits else (end - start)
            image = head + min(0.45, max(0.12, (nxt - head) * 0.5))
        plans.append({"start": start, "end": end, "head": head, "image": image, "points": hits, "url": url,
                      "extra": rest[slots:]})
    return [_finish(p, fps, beat) for p in plans]


def _finish(plan: dict, fps: int, beat: float) -> dict:
    start, end = _snap(plan["start"], fps), _snap(plan["end"], fps)
    length = round(end - start, 4)
    hits = [plan["head"]] + list(plan["points"]) + list(plan["extra"])
    if plan["image"] is not None:
        hits.append(plan["image"])
    if plan["url"] is not None:
        hits.append(plan["url"])
    return {
        "start": start, "end": end, "length": length, "beat": round(beat, 4),
        "head": round(plan["head"], 3), "image": None if plan["image"] is None else round(plan["image"], 3),
        "points": [round(p, 3) for p in plan["points"]],
        "url": None if plan["url"] is None else round(plan["url"], 3),
        "pulses": [round(p, 3) for p in _fill(hits, plan["head"] + 0.5, length - 0.45, beat)],
    }


def plan_clock(job: dict) -> tuple:
    """Return (scene clocks, captions, errors)."""
    lang = job["lang"]
    clocks = _voiced(job) if job["voiced"] else _grid(job)
    errors = []
    for scene, clock in zip(job["scenes"], clocks):
        if clock["length"] < MIN_CARD_SECONDS:
            errors.append(issue("CARD_TOO_SHORT", lang, scene["field"], sec=round(clock["length"], 2)))
    total = clocks[-1]["end"] if clocks else 0.0
    if total > MAX_DURATION:
        errors.append(issue("DURATION_TOO_LONG", lang, "cards", sec=round(total, 1)))
    captions = []
    for scene, clock in zip(job["scenes"], clocks):
        if job["voiced"]:
            for cue in scene["voice"]:
                captions.append({"start": cue["start"], "end": cue["end"], "text": strip_marks(cue["text"]),
                                 "scene": scene["id"]})
            continue
        marks = [clock["head"]] + clock["points"]
        texts = [strip_marks(scene["headline"])] + [strip_marks(p) for p in scene["points"]]
        for k, text in enumerate(texts):
            begin = clock["start"] + marks[k]
            finish = clock["start"] + (marks[k + 1] if k + 1 < len(marks) else clock["length"]) - 0.08
            captions.append({"start": round(begin, 3), "end": round(finish, 3), "text": text, "scene": scene["id"]})
    for k in range(len(captions) - 1):
        if captions[k]["end"] > captions[k + 1]["start"]:
            captions[k]["end"] = captions[k + 1]["start"]
    return clocks, captions, errors
