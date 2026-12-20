"""Storyboard table (Markdown and CSV), caption files (SRT and VTT) and the human-readable audit report."""

from __future__ import annotations

from typing import Any

from .tokens import MOTION_NOTES, SCENE_NAMES, label


def _clock(seconds: float, sep: str) -> str:
    total_ms = int(round(seconds * 1000))
    hours, rest = divmod(total_ms, 3600000)
    minutes, rest = divmod(rest, 60000)
    secs, ms = divmod(rest, 1000)
    return "%02d:%02d:%02d%s%03d" % (hours, minutes, secs, sep, ms)


def _shot_name(shot: dict[str, Any], lang: str) -> str:
    base = SCENE_NAMES[shot["kind"]].get(lang) or SCENE_NAMES[shot["kind"]]["en"]
    return "%s %d" % (base, shot["index"] + 1) if shot["kind"] == "point" else base


def caption_lines(model: dict[str, Any], shots: list[dict[str, Any]]) -> list[dict[str, Any]]:
    lang = model["lang"]
    stop = "。" if lang in ("zh", "ja") else "."
    joiner = "" if lang in ("zh", "ja") else " "

    def sentence(*parts: str) -> str:
        out = []
        for part in parts:
            part = part.strip()
            if part:
                out.append(part if part[-1] in ".!?。！？" else part + stop)
        return joiner.join(out)

    cues = []
    for shot in shots:
        kind = shot["kind"]
        if kind == "hook":
            text = model["hookVoice"] or sentence(" ".join(model["hookChunks"]))
        elif kind == "name":
            text = sentence(model["productName"], model["tagline"])
        elif kind == "point":
            point = model["points"][shot["index"]]
            text = point["voice"] or sentence(point["headline"].replace("|", " ").replace("/", " "), point["sub"])
        elif kind == "price":
            price = model["price"]
            text = sentence("%s %s%s" % (price["label"] or label("price", lang), price["symbol"], price["amountText"]), price["note"])
        else:
            text = model["endVoice"] or sentence(model["ctaLabel"] or label("cta", lang), model["ctaDetail"])
        text = " ".join(text.split())
        if text:
            cues.append({"shot": shot["id"], "start": shot["start"] + 0.04, "end": shot["end"] - 0.06, "text": text})
    return cues


def captions_srt(cues: list[dict[str, Any]]) -> str:
    blocks = []
    for index, cue in enumerate(cues, 1):
        blocks.append("%d\n%s --> %s\n%s\n" % (index, _clock(cue["start"], ","), _clock(cue["end"], ","), cue["text"]))
    return "\n".join(blocks)


def captions_vtt(cues: list[dict[str, Any]]) -> str:
    blocks = ["WEBVTT\n"]
    for index, cue in enumerate(cues, 1):
        blocks.append("%d\n%s --> %s\n%s\n" % (index, _clock(cue["start"], "."), _clock(cue["end"], "."), cue["text"]))
    return "\n".join(blocks)


def storyboard_rows(model: dict[str, Any], shots: list[dict[str, Any]], metas: dict[str, dict[str, Any]],
                    cues: list[dict[str, Any]]) -> list[dict[str, Any]]:
    lang = model["lang"]
    voice = {cue["shot"]: cue["text"] for cue in cues}
    rows = []
    for index, shot in enumerate(shots, 1):
        meta = metas.get(shot["id"]) or {}
        motion = MOTION_NOTES.get(meta.get("motion") or "", {})
        rows.append({
            "no": index,
            "time": "%.2f-%.2f" % (shot["start"], shot["end"]),
            "duration": "%.2f" % shot["duration"],
            "beats": shot["beats"],
            "shot": _shot_name(shot, lang),
            "text": " / ".join(meta.get("texts") or []),
            "photo": meta.get("photo") or "-",
            "hits": ", ".join("%.2f" % h for h in (meta.get("hits") or [])),
            "motion": motion.get(lang) or motion.get("en") or "",
            "voice": voice.get(shot["id"], ""),
        })
    return rows


COLUMNS = (("no", "col_no"), ("time", "col_time"), ("duration", "col_dur"), ("beats", "col_beats"), ("shot", "col_scene"),
           ("text", "col_text"), ("photo", "col_photo"), ("hits", "col_hits"), ("motion", "col_motion"), ("voice", "col_voice"))


def storyboard_md(model: dict[str, Any], plan: dict[str, Any], rows: list[dict[str, Any]], palette: dict[str, Any]) -> str:
    lang = model["lang"]
    lines = ["# %s: %s" % (label("storyboard", lang), model["productName"]), ""]
    lines.append("- %s s, %d fps, %s bpm, mood %s, %s" % (
        ("%.2f" % plan["duration"]), plan["fps"], plan["bpm"], palette["name"], ", ".join(model["ratios"])))
    lines.append("")
    lines.append("| " + " | ".join(label(key, lang) for _, key in COLUMNS) + " |")
    lines.append("|" + "|".join(["---"] * len(COLUMNS)) + "|")
    for row in rows:
        lines.append("| " + " | ".join(str(row[field]).replace("|", "/") for field, _ in COLUMNS) + " |")
    return "\n".join(lines) + "\n"


def storyboard_csv(model: dict[str, Any], rows: list[dict[str, Any]]) -> str:
    lang = model["lang"]

    def cell(value: Any) -> str:
        text = str(value)
        if text[:1] in ("+", "-", "@") and not text[1:2].isdigit():
            text = "'" + text
        return '"' + text.replace('"', '""') + '"'

    out = [",".join(cell(label(key, lang)) for _, key in COLUMNS)]
    for row in rows:
        out.append(",".join(cell(row[field]) for field, _ in COLUMNS))
    return "\r\n".join(out) + "\r\n"


def audit_md(model: dict[str, Any], audit: dict[str, Any]) -> str:
    lang = model["lang"]
    lines = ["# %s: %s" % (label("audit", lang), model["productName"]), ""]
    lines += ["## %s" % label("summary", lang), ""]
    rhythm = audit["rhythm"]
    lines.append("- %.2f s, %d fps, %s bpm (%s), %d shots" % (
        rhythm["duration"], rhythm["fps"], rhythm["bpm"], rhythm["source"], rhythm["shots"]))
    pal = audit["palette"]
    lines.append("- %s: ink %s, paper %s, accent %s; contrast %s:1 (text on accent), %s:1 (accent text on ink)" % (
        pal["name"], pal["ink"], pal["paper"], pal["accent"], pal["contrastOnAccent"], pal["contrastHiOnInk"]))
    if pal["calibrated"]:
        lines.append("- accent %s was adjusted to %s to reach 4.5:1" % (pal["requestedAccent"], pal["accent"]))
    lines += ["", "## %s" % label("guards", lang), ""]
    for check in audit["checks"]:
        lines.append("- [%s] %s: %s" % ("PASS" if check["pass"] else "FAIL", check["name"], check["detail"]))
    lines += ["", "## %s" % label("canvases", lang), ""]
    lines.append("| ratio | px | layers | max keyframes | min label px | min display cap px | min safe margin px |")
    lines.append("|---|---|---|---|---|---|---|")
    for item in audit["canvases"]:
        lines.append("| %s | %dx%d | %d | %d | %s | %s | %s |" % (
            item["ratio"], item["width"], item["height"], item["layers"], item["maxKeyframes"],
            item["minLabelPx"], item["minDisplayCapPx"], item["minSafeMarginPx"]))
    if audit["claims"]:
        lines += ["", "## %s" % label("claims", lang), ""]
        for claim in audit["claims"]:
            lines.append("- %s: %s (%s)" % (claim["field"], claim["claim"], claim["basis"]))
    if audit.get("price"):
        price = audit["price"]
        lines += ["", "## %s" % label("pricing", lang), ""]
        lines.append("- %s%s" % (price["symbol"], price["amountText"]))
        if price["originalText"]:
            lines.append("- %s%s - %s%s: %s%s (%s%%); %s" % (
                price["symbol"], price["originalText"], price["symbol"], price["amountText"], price["symbol"],
                price["saveText"], price["percentOff"], price["basis"]))
        if price["validFrom"] or price["validUntil"]:
            lines.append("- %s .. %s" % (price["validFrom"] or "-", price["validUntil"] or "-"))
    lines += ["", "## %s" % label("notes", lang), ""]
    for key in audit["noteKeys"]:
        lines.append("- " + label(key, lang))
    for warning in audit["warnings"]:
        lines.append("- [%s] %s" % (warning["code"], warning["message"]))
    return "\n".join(lines) + "\n"
