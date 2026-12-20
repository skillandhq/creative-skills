"""Pure-function 4-language SRT & Frosted Glass ASS subtitle generator for VID-227.

Pure-function contract:
- Pure Python only: 0 file I/O, 0 network, 0 PIL/Chrome/FFmpeg imports.
"""

from __future__ import annotations

import re
from typing import Any

ASS_FONT_BY_LANG: dict[str, str] = {
    "en": "Inter",
    "zh": "Noto Sans SC",
    "ja": "Noto Sans JP",
    "ko": "Noto Sans KR",
}


def _hex_to_ass_bgr(hex_color: str, alpha_hex: str = "00") -> str:
    raw = str(hex_color or "#FFFFFF").lstrip("#")
    if len(raw) != 6:
        raw = "FFFFFF"
    r, g, b = raw[0:2].upper(), raw[2:4].upper(), raw[4:6].upper()
    return f"&H{alpha_hex.upper()}{b}{g}{r}"


def wrap_caption(text: str, lang: str, aspect: str) -> str:
    """Wrap launch captions into at most 2 readable lines tailored to 16x9, 9x16, or 1x1."""
    clean = re.sub(r"\s+", " ", (text or "").strip())
    if not clean:
        return ""
    is_cjk = lang in ("zh", "ja", "ko")
    if aspect == "9x16":
        limit = 18 if is_cjk else 34
    elif aspect == "1x1":
        limit = 22 if is_cjk else 42
    else:
        limit = 28 if is_cjk else 58

    if len(clean) <= limit:
        return clean
    if is_cjk:
        mid = min(limit, max(8, len(clean) // 2 + 2))
        for sep in ("\uff0c", "\u3002", "\u3001", "\uff1a", "\uff1b", "\u30fb", " "):
            pos = clean.rfind(sep, 6, limit + 1)
            if pos >= 6:
                mid = pos + (0 if sep == " " else 1)
                break
        l1 = clean[:mid].strip()
        l2 = clean[mid:].strip()
        if len(l2) > limit + 4:
            l2 = l2[: limit + 2].rstrip() + "\u2026"
        return f"{l1}\n{l2}" if l2 else l1

    words = clean.split(" ")
    line1: list[str] = []
    line2: list[str] = []
    for w in words:
        cand = (" ".join(line1 + [w])).strip()
        if not line2 and len(cand) <= limit:
            line1.append(w)
        else:
            line2.append(w)
    s1 = " ".join(line1).strip()
    s2 = " ".join(line2).strip()
    if len(s2) > limit + 6:
        s2 = s2[: limit + 4].rstrip() + "..."
    return f"{s1}\n{s2}" if s2 else s1


def _fmt_srt_time(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    h = ms_total // 3600000
    m = (ms_total % 3600000) // 60000
    s = (ms_total % 60000) // 1000
    ms = ms_total % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _fmt_ass_time(seconds: float) -> str:
    cs_total = max(0, int(round(seconds * 100)))
    h = cs_total // 360000
    m = (cs_total % 360000) // 6000
    s = (cs_total % 6000) // 100
    cs = cs_total % 100
    return f"{h:d}:{m:02d}:{s:02d}.{cs:02d}"


def build_srt(cues: list[dict[str, Any]], lang: str, aspect: str) -> str:
    blocks: list[str] = []
    for idx, cue in enumerate(cues, 1):
        wrapped = wrap_caption(str(cue.get("text") or ""), lang, aspect)
        if not wrapped:
            continue
        blocks.append(
            f"{idx}\n{_fmt_srt_time(float(cue['start']))} --> {_fmt_srt_time(float(cue['end']))}\n{wrapped}"
        )
    return "\n\n".join(blocks) + "\n"


def build_ass(
    cues: list[dict[str, Any]],
    width: int,
    height: int,
    palette: dict[str, str],
    lang: str,
    aspect: str,
    title: str,
) -> str:
    font_name = ASS_FONT_BY_LANG.get(lang, "Inter")
    if aspect == "9x16":
        font_size, margin_l, margin_r, margin_v = 40, 74, 152, 336
    elif aspect == "1x1":
        font_size, margin_l, margin_r, margin_v = 36, 62, 62, 66
    else:
        font_size, margin_l, margin_r, margin_v = 40, 96, 96, 56

    primary = _hex_to_ass_bgr(palette.get("captionInk", "#FFFFFF"), "00")
    accent_bgr = _hex_to_ass_bgr(palette.get("accent", "#1D4ED8"), "00")
    back_bgr = _hex_to_ass_bgr(palette.get("captionBg", "#0F172A"), "26")

    lines = [
        "[Script Info]",
        f"Title: {title}",
        "ScriptType: v4.00+",
        f"PlayResX: {width}",
        f"PlayResY: {height}",
        "WrapStyle: 2",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: GlassPill,{font_name},{font_size},{primary},{accent_bgr},{back_bgr},{back_bgr},"
        f"1,0,0,0,100,100,0,0,3,16,0,2,{margin_l},{margin_r},{margin_v},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for cue in cues:
        wrapped = wrap_caption(str(cue.get("text") or ""), lang, aspect).replace("\n", "\\N")
        if not wrapped:
            continue
        tag = str(cue.get("tag") or "").strip()
        body = f"{{\\c{accent_bgr}&}}[{tag}]{{\\c{primary}&}} {wrapped}" if tag else wrapped
        lines.append(
            f"Dialogue: 0,{_fmt_ass_time(float(cue['start']))},{_fmt_ass_time(float(cue['end']))},GlassPill,,0,0,0,,{body}"
        )
    return "\n".join(lines) + "\n"
