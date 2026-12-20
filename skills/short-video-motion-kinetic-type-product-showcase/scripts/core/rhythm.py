"""Beat grid and shot planning: bpm, target duration or voice cue marks drive every cut and word hit."""

from __future__ import annotations

from typing import Any

from .guards import Issues
from .tokens import (
    DEFAULT_BPM,
    MAX_BPM,
    MAX_DURATION,
    MAX_FLASHES_PER_SEC,
    MIN_BPM,
    MIN_DURATION,
    MIN_SCENE_SEC,
    PATTERNS,
)


def _num(value: Any) -> float | None:
    if type(value) in (int, float) and not isinstance(value, bool):
        return float(value)
    return None


def _order(model: dict[str, Any]) -> list[tuple[str, int]]:
    order: list[tuple[str, int]] = [("hook", 0), ("name", 0)]
    order += [("point", i) for i in range(len(model["points"]))]
    if model.get("price"):
        order.append(("price", 0))
    order.append(("end", 0))
    return order


def _beats(order: list[tuple[str, int]], pattern: str) -> list[int]:
    return [PATTERNS[pattern][kind] for kind, _ in order]


def plan(model: dict[str, Any], issues: Issues) -> dict[str, Any] | None:
    fps = model["fps"]
    order = _order(model)
    rhythm = model["rhythm"]
    cues = rhythm.get("cues")
    bpm = _num(rhythm.get("bpm"))
    target = _num(rhythm.get("durationSec"))

    def snap(t: float) -> float:
        return round(round(t * fps) / fps, 4)

    starts: list[float]
    pattern = "compact"
    if cues not in (None, []):
        want = len(order) + 1
        if not isinstance(cues, list) or len(cues) != want or any(_num(c) is None for c in cues):
            issues.error("CUES_INVALID", "rhythm.cues",
                         "`rhythm.cues` needs %d rising times in seconds: one start per shot (%s) plus the end time."
                         % (want, ", ".join(kind if kind != "point" else "point %d" % (i + 1) for kind, i in order)))
            return None
        starts = [snap(float(c)) for c in cues]
        if starts[0] != 0.0 or any(starts[i + 1] - starts[i] < MIN_SCENE_SEC for i in range(len(starts) - 1)):
            issues.error("CUT_TOO_FAST", "rhythm.cues",
                         "Cue marks must start at 0 and leave at least %.1f s per shot." % MIN_SCENE_SEC)
            return None
        beats = _beats(order, "compact")
        total = starts[-1]
        bpm_eff = round(sum(beats) * 60.0 / total, 2)
        source = "voice-cues"
    else:
        if bpm is not None and target is not None:
            issues.error("RHYTHM_CONFLICT", "rhythm", "Give `bpm` or `durationSec`, not both.")
            return None
        if target is not None:
            if not (MIN_DURATION <= target <= MAX_DURATION):
                issues.error("DURATION_OUT_OF_RANGE", "rhythm.durationSec",
                             "The film runs %.0f to %.0f seconds; %.1f was requested." % (MIN_DURATION, MAX_DURATION, target))
                return None
            options = []
            for name in ("compact", "extended"):
                candidate = sum(_beats(order, name)) * 60.0 / target
                if MIN_BPM <= candidate <= MAX_BPM:
                    options.append((abs(candidate - DEFAULT_BPM), name, candidate))
            if not options:
                issues.error("DURATION_OUT_OF_RANGE", "rhythm.durationSec",
                             "%.1f s does not fit %d selling point(s) at a readable tempo; change the duration or the number of points."
                             % (target, len(model["points"])))
                return None
            _, pattern, bpm = sorted(options)[0]
            source = "duration"
        else:
            source = "bpm" if bpm is not None else "default"
            bpm = DEFAULT_BPM if bpm is None else bpm
            if not (MIN_BPM <= bpm <= MAX_BPM):
                issues.error("BPM_OUT_OF_RANGE", "rhythm.bpm",
                             "Tempo must stay between %.0f and %.0f bpm so words remain readable." % (MIN_BPM, MAX_BPM))
                return None
            if sum(_beats(order, "compact")) * 60.0 / bpm < MIN_DURATION:
                pattern = "extended"
        beats = _beats(order, pattern)
        beat_sec = 60.0 / bpm
        starts, acc = [0.0], 0.0
        for count in beats:
            acc += count * beat_sec
            starts.append(snap(acc))
        total = starts[-1]
        bpm_eff = round(bpm, 2)
    if not (MIN_DURATION - 0.01 <= total <= MAX_DURATION + 0.01):
        issues.error("DURATION_OUT_OF_RANGE", "rhythm",
                     "The plan runs %.2f s; the film must run %.0f to %.0f seconds. Adjust tempo, duration or points."
                     % (total, MIN_DURATION, MAX_DURATION))
        return None

    shots = []
    for index, (kind, sub) in enumerate(order):
        start, end = starts[index], starts[index + 1]
        shots.append({
            "id": kind if kind != "point" else "point-%d" % (sub + 1),
            "kind": kind, "index": sub, "start": start, "end": end,
            "duration": round(end - start, 4), "beats": beats[index],
            "beatSec": round((end - start) / beats[index], 5),
        })
    # Photosensitivity: count full-frame brightness changes (cuts and wipes) inside any one-second window.
    marks = sorted(starts[1:-1] + [s["end"] - 0.2 for s in shots if s["kind"] in ("hook", "price")]
                   + [s["start"] + 1.5 * s["beatSec"] for s in shots if s["kind"] == "name"])
    worst = 0
    for i, mark in enumerate(marks):
        worst = max(worst, sum(1 for other in marks[i:] if other - mark < 1.0))
    if worst > MAX_FLASHES_PER_SEC:
        issues.error("FLASH_RATE", "rhythm",
                     "%d full-frame changes fall inside one second; the limit is %d. Slow the tempo or spread the cue marks."
                     % (worst, MAX_FLASHES_PER_SEC))
        return None
    issues.check("flash-rate", True, "at most %d full-frame change(s) in any second (limit %d)" % (worst, MAX_FLASHES_PER_SEC))
    issues.check("duration", True, "%.2f s, %d shots, %s bpm (%s)" % (total, len(shots), bpm_eff, source))
    return {"fps": fps, "duration": total, "bpm": bpm_eff, "pattern": pattern, "source": source,
            "shots": shots, "maxFlashesPerSecond": worst}
