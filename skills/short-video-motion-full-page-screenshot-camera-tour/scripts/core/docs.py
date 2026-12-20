"""Text deliverables: subtitles, storyboard, audit report and the project folder note."""

from __future__ import annotations

from typing import Any

from . import texts
from .tokens import VERSION, r


def _clock(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)


def build_srt(shots: list, regions: list, job: dict) -> str:
    blocks: list = []
    for shot in shots:
        if "region" in shot:
            region = regions[shot["region"] - 1]
            start = shot["start"] + max(0.0, shot["arrive"] - 0.3)
            blocks.append((start, shot["end"] - 0.05, "%d. %s\n%s" % (region["index"], region["title"], region["note"])))
        elif shot["recipe"] == "reveal" and job["site"]["closing"]:
            start = shot["start"] + 0.35 * (shot["end"] - shot["start"])
            blocks.append((start, shot["end"], job["site"]["closing"]))
    return "".join("%d\n%s --> %s\n%s\n\n" % (i, _clock(a), _clock(b), text) for i, (a, b, text) in enumerate(blocks, 1))


def _move(lang: str, shot: dict) -> str:
    return texts.recipe(lang, shot["recipe"], shot.get("region", 0))


def build_storyboard(job: dict, shots: list, regions: list) -> str:
    lang = job["lang"]
    d = lambda key: texts.doc(lang, key)  # noqa: E731
    lines = ["# %s - %s" % (job["site"]["name"], d("storyboard")), "",
             "%.1f s, %d fps, %s" % (job["duration"], job["fps"], " + ".join(job["ratios"])), "",
             "| %s | %s | %s | %s |" % (d("shot"), d("time"), d("move"), d("caption")), "|---|---|---|---|"]
    for shot in shots:
        caption = ""
        if "region" in shot:
            region = regions[shot["region"] - 1]
            caption = "%d. %s - %s" % (region["index"], region["title"], region["note"])
        elif shot["recipe"] == "reveal":
            caption = job["site"]["closing"] or job["site"]["url"]
        else:
            caption = job["site"]["name"]
        lines.append("| %s | %.2f-%.2f | %s | %s |" % (shot["id"], shot["start"], shot["end"], _move(lang, shot),
                                                       caption.replace("|", "/")))
    return "\n".join(lines) + "\n"


def build_audit(job: dict, colour: dict, frames: list, regions: list, canvases: list, warnings: list) -> dict:
    return {
        "version": VERSION, "lang": job["lang"], "style": job["style"], "mode": job["mode"], "demo": job["demo"],
        "site": job["site"]["name"], "durationSec": job["duration"], "fps": job["fps"], "ratios": job["ratios"],
        "shotCount": len(job["recipes"]), "recipes": job["recipes"],
        "confirmations": {"ownOrPermitted": True, "thirdPartyCleared": True, "personalDataChecked": True,
                          "regionsConfirmed": job["mode"] == "full" or not any(w["code"] == "REGIONS_PENDING" for w in warnings)},
        "redactions": len(job["redact"]),
        "pages": [{"index": f["index"], "frame": f["kind"], "source": "%dx%d" % (f["sourceWidth"], f["sourceHeight"]),
                   "plateScale": f["plateScale"]} for f in frames],
        "regions": [{"index": g["index"], "page": g["page"], "title": g["title"],
                     "planeRect": [r(g["x"], 1), r(g["y"], 1), r(g["w"], 1), r(g["h"], 1)]} for g in regions],
        "colour": colour,
        "legibility": {c["ratio"]: [dict(s["legibility"], shot=s["id"]) for s in c["shots"]] for c in canvases},
        "cameraMoves": ["truck", "tilt", "dolly"], "easingFamily": "cubic",
        "warnings": warnings,
    }


def build_audit_md(job: dict, audit: dict) -> str:
    lang = job["lang"]
    d = lambda key, **kw: texts.doc(lang, key, **kw)  # noqa: E731
    lines = ["# %s - %s" % (job["site"]["name"], d("audit")), ""]
    if job["demo"]:
        lines += [texts.ui(lang, "demo"), ""]
    lines += ["## %s" % d("inputs"), ""]
    for page in audit["pages"]:
        lines.append("- page %d: %s, %s px, plate x%s" % (page["index"], page["frame"], page["source"], page["plateScale"]))
    for region in audit["regions"]:
        lines.append("- %d. %s (page %d)" % (region["index"], region["title"], region["page"]))
    lines += ["", "## %s" % d("legibility"), ""]
    for ratio, rows in audit["legibility"].items():
        lines.append("**%s**" % ratio)
        lines.append("")
        for row in rows:
            if row["reading"]:
                text = d("glyph", px=("%g" % row["glyphPx"]), pct=int(round(row["lineHeightKept"] * 100)),
                         deg=("%g" % row["stopTiltDeg"]))
            else:
                text = d("scenic", deg=("%g" % row["pitchMaxDeg"]), yaw=("%g" % row["yawDeg"]))
            lines.append("- %s: %s" % (row["shot"], text))
        lines.append("")
    colour = audit["colour"]
    lines += ["## %s" % d("contrast"), "",
              "- accent %s on card: %s:1; on accent: %s:1; ink: %s:1; muted: %s:1"
              % (colour["accent"], colour["accentOnCard"], colour["onAccent"], colour["inkOnCard"], colour["mutedOnCard"])]
    if colour.get("brandApplied") and colour.get("lightnessSteps"):
        lines.append("- brand %s -> %s (%d%%)" % (colour["brandAsked"], colour["brandUsed"], colour["lightnessSteps"]))
    lines += ["", "## %s" % d("reminders"), "", "- " + d("remind_rights"), "- " + d("remind_third"),
              "- " + d("remind_privacy", n=audit["redactions"]), "- " + d("remind_regions"), "- " + d("remind_publish")]
    lines += ["", "## %s" % d("warnings"), ""]
    lines += ["- [%s] %s" % (w["code"], w["message"]) for w in audit["warnings"]] or ["- " + d("none")]
    return "\n".join(lines) + "\n"


def build_readme(job: dict) -> str:
    lang = job["lang"]
    return "# %s - %s\n\n%s\n" % (job["site"]["name"], texts.doc(lang, "project"), texts.doc(lang, "readme"))


def local_labels(lang: str) -> dict[str, Any]:
    return {"local": texts.doc(lang, "local"), "files": texts.doc(lang, "files")}
