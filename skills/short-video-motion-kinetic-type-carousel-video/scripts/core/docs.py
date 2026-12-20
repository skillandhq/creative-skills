"""Text deliverables: SRT captions, storyboard and the human-readable audit report."""

from __future__ import annotations

from .textfit import strip_marks
from .tokens import MOODS, WORDS


def _stamp(seconds: float) -> str:
    total = int(round(max(0.0, seconds) * 1000))
    hours, rest = divmod(total, 3600000)
    minutes, rest = divmod(rest, 60000)
    secs, millis = divmod(rest, 1000)
    return "%02d:%02d:%02d,%03d" % (hours, minutes, secs, millis)


def build_srt(captions: list) -> str:
    blocks = []
    for k, cue in enumerate(captions):
        blocks.append("%d\n%s --> %s\n%s\n" % (k + 1, _stamp(cue["start"]), _stamp(cue["end"]), cue["text"]))
    return "\n".join(blocks)


def _cell(text: str) -> str:
    return str(text).replace("|", "/").replace("\n", " ")


def build_storyboard(job: dict, clocks: list) -> str:
    words = WORDS[job["lang"]]
    source = words["sourceVoice"] if job["voiced"] else "%s, %g BPM" % (words["sourceGrid"], job["bpm"])
    lines = ["# %s: %s" % (words["storyboard"], _cell(job["title"])), "",
             "- %s" % MOODS[job["mood"]]["label"][job["lang"]],
             "- %s: %s" % (words["time"], source),
             "- %s" % words["silent"], "",
             "| # | %s | %s | %s | %s |" % (words["time"], words["onScreen"], words["image"], words["motion"]),
             "|---|---|---|---|---|"]
    for index, (scene, clock) in enumerate(zip(job["scenes"], clocks)):
        text = [strip_marks(scene["headline"])] + [strip_marks(p) for p in scene["points"]]
        text += [t for t in (scene["url"], scene["note"]) if t]
        motion = [words["wipe"]] if index else []
        motion += [words["rise"], words["punch"]]
        if scene["image"]:
            motion.append(words["tile"])
        motion.append(words["drift"])
        image = (scene["image"]["alt"] or scene["image"]["slot"]) if scene["image"] else words["none"]
        label = words["closing"] if scene["kind"] == "closing" else "%s %d" % (words["card"], index + 1)
        lines.append("| %s | %.2f-%.2f s | %s | %s | %s |" % (
            label, clock["start"], clock["end"], _cell(" / ".join(text)), _cell(image), _cell("; ".join(motion))))
    return "\n".join(lines) + "\n"


def build_audit_md(job: dict, report: dict) -> str:
    words = WORDS[job["lang"]]
    lines = ["# %s: %s" % (words["audit"], _cell(job["title"])), "",
             "| %s | %s |" % (words["check"], words["result"]), "|---|---|"]
    for item in report["checks"]:
        lines.append("| %s | %s: %s |" % (_cell(item["name"]), words["pass"], _cell(item["detail"])))
    lines += ["", "## %s" % words["captions"], ""]
    lines.append("%d; %s" % (report["captions"]["count"], report["captions"]["source"]))
    lines += ["", "## %s" % words["note"], ""]
    for item in report["reminders"]:
        lines.append("- [%s] %s" % (item["code"], item["message"]))
    return "\n".join(lines) + "\n"
