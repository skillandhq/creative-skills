"""Pure-function 4-language SRT/ASS captions & storyboard generators for VID-164."""

from __future__ import annotations

from typing import Any

VALID_LANGS = ("zh", "en", "ja", "ko")


def _fmt_srt_time(sec: float) -> str:
    ms = max(0, int(round(sec * 1000.0)))
    h = ms // 3_600_000
    m = (ms % 3_600_000) // 60_000
    s = (ms % 60_000) // 1000
    rem = ms % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{rem:03d}"


def _fmt_ass_time(sec: float) -> str:
    cs = max(0, int(round(sec * 100.0)))
    h = cs // 360_000
    m = (cs % 360_000) // 6000
    s = (cs % 6000) // 100
    rem = cs % 100
    return f"{h}:{m:02d}:{s:02d}.{rem:02d}"


def _hex_to_ass_bgr(hex_color: str, alpha_hex: str = "00") -> str:
    h = str(hex_color or "#FFFFFF").lstrip("#")
    if len(h) != 6:
        h = "FFFFFF"
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H{alpha_hex}{b}{g}{r}"


def resolve_beat_captions(brief: dict[str, Any], verified: dict[str, Any], lang: str) -> list[str]:
    raw = brief.get("beat_captions") or brief.get("captions")
    if isinstance(raw, list) and len(raw) >= 5:
        out = [str(x).strip() for x in raw[:5]]
        if all(out):
            return out

    norm = verified["normalized"]
    ev = norm["eventName"]
    hi = " · ".join(f"{h['value']} {h['label']}" for h in norm["highlights"][:3])
    top_agenda = " / ".join(x["title"] for x in norm["lineup"][:2])
    dt_str = f"{norm['dateLockup']} ({norm['timezone']}) · {norm['venueLockup']}"
    cta_str = norm["ctaLabel"] + (f" — {norm['registrationUrl']}" if norm.get("registrationUrl") else "")

    if lang == "zh":
        return [
            f"{ev} · {' '.join(norm['openerLines'][:2])}",
            hi,
            f"精选议题：{top_agenda}",
            f"{dt_str}",
            f"{cta_str}",
        ]
    if lang == "ja":
        return [
            f"{ev} · {' '.join(norm['openerLines'][:2])}",
            hi,
            f"注目セッション：{top_agenda}",
            f"{dt_str}",
            f"{cta_str}",
        ]
    if lang == "ko":
        return [
            f"{ev} · {' '.join(norm['openerLines'][:2])}",
            hi,
            f"주요 세션: {top_agenda}",
            f"{dt_str}",
            f"{cta_str}",
        ]
    return [
        f"{ev} — {' '.join(norm['openerLines'][:2])}",
        hi,
        f"On stage: {top_agenda}",
        f"{dt_str}",
        f"{cta_str}",
    ]


def build_captions_srt_ass(timeline: dict[str, Any], lang: str, mood: dict[str, Any]) -> tuple[str, str]:
    srt_lines: list[str] = []
    ass_events: list[str] = []

    w = int(timeline["width"])
    h = int(timeline["height"])
    font_map = {
        "zh": "Noto Sans SC",
        "en": "Inter",
        "ja": "Noto Sans JP",
        "ko": "Noto Sans KR",
    }
    font_name = font_map.get(lang, "Inter")
    font_size = 44 if w >= 1600 else (46 if h >= 1600 else 36)
    margin_v = 68 if h <= 1080 else 210

    for idx, beat in enumerate(timeline.get("beats") or [], start=1):
        cap = beat.get("caption") or {}
        text = str(cap.get("text") or "").strip()
        if not text:
            continue
        t0 = float(cap.get("start", beat["start"]))
        t1 = float(cap.get("end", beat["end"]))
        srt_lines.append(f"{idx}\n{_fmt_srt_time(t0)} --> {_fmt_srt_time(t1)}\n{text}\n")
        clean_ass = text.replace("\n", "\\N")
        ass_events.append(f"Dialogue: 0,{_fmt_ass_time(t0)},{_fmt_ass_time(t1)},Default,,0,0,0,,{clean_ass}")

    primary = _hex_to_ass_bgr(mood.get("captionInk", "#F8FAFC"), "00")
    back = _hex_to_ass_bgr(mood.get("canvasBg", "#090B10"), "24")
    ass_header = "\n".join([
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {w}",
        f"PlayResY: {h}",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,{font_name},{font_size},{primary},{primary},{back},{back},1,0,0,0,100,100,0,0,3,10,0,2,60,60,{margin_v},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
        *ass_events,
        "",
    ])
    return "\n".join(srt_lines).strip() + "\n", ass_header


def build_storyboard(
    verified: dict[str, Any],
    timeline: dict[str, Any],
    mood: dict[str, Any],
    lang: str,
) -> tuple[str, dict[str, Any]]:
    norm = verified["normalized"]
    beats_json: list[dict[str, Any]] = []
    md_lines = [
        f"# Kinetic Type Event Teaser Storyboard — {norm['eventName']}",
        "",
        f"- **Stage Mood:** `{mood['id']}` ({mood['name'].get(lang, mood['name']['en'])})",
        f"- **Canvas:** `{timeline['width']}x{timeline['height']}` (`{timeline['ratio']}`) · `{timeline['fps']} fps` · `{timeline['duration']:.2f}s`",
        f"- **Cadence:** `{norm['effectiveBeatHz']:.2f} Hz` (`{norm['bpm']:.0f} BPM`, photosensitive ceiling `<= 2.5 Hz`)",
        f"- **Verified Date & Timezone:** `{norm['dateLockup']} {norm['year']}` · `{norm['timezone']}`",
        f"- **Verified Venue:** `{norm['venueLockup']}`",
        "",
        "## 5-Beat Kinetic Arc",
        "",
        "| Beat | Timecode | Kinetic Motion | Caption / Key Copy |",
        "|---|---|---|---|",
    ]
    motion_notes = {
        "opener": "Monumental display mask-reveal-up + rhythmic scale-snap + kinetic edge marquee",
        "highlights": "3 rhythmic scale-snap metric blocks + rapid-read topic pills slide-in",
        "lineup": "Alternating horizontal slide-in topic/speaker cards with crisp track tags",
        "datetime": "Oversized architectural date slam + timezone verified badge + venue pin + marquee",
        "cta": "Final event lockup + CTA pill button + URL/QR registration slot + fact-verified footer",
    }
    for b in timeline["beats"]:
        tc = f"{b['start']:.2f}s–{b['end']:.2f}s"
        mn = motion_notes.get(b["type"], "Kinetic transition")
        cap = str((b.get("caption") or {}).get("text") or "")
        md_lines.append(f"| {b['label']} | `{tc}` | {mn} | {cap.replace('|', '/')} |")
        beats_json.append({
            "beatIndex": b["beatIndex"],
            "id": b["id"],
            "type": b["type"],
            "label": b["label"],
            "start": b["start"],
            "end": b["end"],
            "duration": b["duration"],
            "motion": mn,
            "caption": cap,
        })
    md_lines.append("")

    sb_json = {
        "planId": "VID-164",
        "eventName": norm["eventName"],
        "mood": mood["id"],
        "ratio": timeline["ratio"],
        "width": timeline["width"],
        "height": timeline["height"],
        "fps": timeline["fps"],
        "durationSec": timeline["duration"],
        "beatHz": norm["effectiveBeatHz"],
        "dateLockup": norm["dateLockup"],
        "timezone": norm["timezone"],
        "venue": norm["venueLockup"],
        "beats": beats_json,
    }
    return "\n".join(md_lines), sb_json
