"""Unified pure-function assembly entry for VID-164 (Kinetic Type Event Teaser).

Strict pure-function contract:
  - JSON-serializable dict in -> JSON-serializable dict out.
  - ZERO file I/O, ZERO network, ZERO subprocess, ZERO Pillow/Chrome/FFmpeg, ZERO <script>.
  - Emits keyframe-level 5-beat kinetic timeline JSON + static HTML/CSS/SVG + event fact parity sheet.
"""

from __future__ import annotations

from typing import Any

from .docs import VALID_LANGS, build_captions_srt_ass, build_storyboard, resolve_beat_captions
from .kinetic import build_cover_html, build_ratio_timeline, build_shared_css
from .moods import VALID_MOODS, all_mood_tokens, resolve_mood
from .ratios import VALID_RATIOS
from .verify import (
    DEFAULT_BEAT_HZ,
    DEFAULT_BPM,
    MAX_FLASH_HZ,
    MAX_DURATION_SEC,
    MIN_DURATION_SEC,
    verify_brief_and_build_audit,
)


def _resolve_beat_durations(brief: dict[str, Any], target_duration: float | None) -> list[float]:
    raw = brief.get("beat_durations")
    if isinstance(raw, list) and len(raw) == 5:
        try:
            vals = [max(2.2, min(5.0, float(x))) for x in raw]
            total = sum(vals)
            if MIN_DURATION_SEC <= total <= MAX_DURATION_SEC:
                return [round(v, 2) for v in vals]
        except (TypeError, ValueError):
            pass

    total = float(target_duration) if target_duration is not None else 15.0
    total = max(MIN_DURATION_SEC, min(MAX_DURATION_SEC, total))
    # 5-beat kinetic proportions: Opener 19%, Highlights 20%, Lineup 23%, Date/Venue 20%, CTA 18%
    d1 = round(total * 0.19, 2)
    d2 = round(total * 0.20, 2)
    d3 = round(total * 0.23, 2)
    d4 = round(total * 0.20, 2)
    d5 = round(total - d1 - d2 - d3 - d4, 2)
    return [d1, d2, d3, d4, d5]


import json
import re
from datetime import date, datetime


def check_window(label, start, end):
    months = "jan feb mar apr may jun jul aug sep oct nov dec".split()
    for month, name in enumerate(months, 1):
        label = re.sub(r"\b"+name+r"[a-z]*\s+", str(month)+"/", label, flags=re.I)
    years = re.findall(r"\b(?:19|20|21)\d\d", label)
    if any(int(y) not in (start.year, end.year) for y in years):
        raise ValueError("The displayed year disagrees with the event.")
    without_zone = re.split(r"\b(?:GMT|UTC|EST|KST|JST|PST|CST|EDT)\b",label,flags=re.I)[0]
    nums = [int(n) for n in re.findall(r"\d+",re.sub(r"\d{1,2}:\d{2}", "", without_zone)) if len(n)<4]
    valid = [[start.month,start.day,end.month,end.day]]
    if start.month == end.month:
        valid.append([start.month,start.day,end.day])
    if start == end:
        valid.append([start.month,start.day])
    if nums not in valid:
        raise ValueError("DATE_CONFLICT: the display label must match both dates.")


def _build(payload: dict[str, Any]) -> dict[str, Any]:
    """Assemble full pure-JSON kinetic event teaser timelines, fact sheet, captions, and audit."""
    if not isinstance(payload, dict):
        raise ValueError("Assembly payload must be a JSON object.")

    brief = payload.get("brief")
    if not isinstance(brief, dict):
        raise ValueError("Payload must include a `brief` object.")

    mood_id = str(payload.get("mood") or brief.get("mood") or "config-obsidian-volt").strip()
    if mood_id not in VALID_MOODS:
        mood_id = "config-obsidian-volt"

    ratio = str(payload.get("ratio") or brief.get("ratio") or "16:9").strip()
    if ratio not in VALID_RATIOS:
        ratio = "16:9"

    lang = str(payload.get("lang") or brief.get("lang") or "en").strip()
    if lang not in VALID_LANGS:
        lang = "en"

    fps = int(payload.get("fps") or 30)
    if fps not in (24, 30):
        fps = 30

    raw_bpm = payload.get("bpm")
    if raw_bpm is None:
        raw_bpm = brief.get("bpm")
    bpm_val: float | None = None
    if raw_bpm is not None:
        try:
            bpm_val = float(raw_bpm)
        except (TypeError, ValueError):
            bpm_val = None

    raw_hz = payload.get("beatHz")
    if raw_hz is None:
        raw_hz = brief.get("beat_hz")
    try:
        beat_hz = float(raw_hz) if raw_hz is not None else DEFAULT_BEAT_HZ
    except (TypeError, ValueError):
        beat_hz = DEFAULT_BEAT_HZ

    has_venue_photo = bool(payload.get("hasVenuePhoto", False))
    has_event_logo = bool(payload.get("hasEventLogo", False))
    has_qr_image = bool(payload.get("hasQrImage", False))
    has_music = bool(payload.get("hasMusic", False))
    music_license_confirmed = bool(payload.get("musicLicenseConfirmed", False))
    cli_contains_portraits = bool(payload.get("containsPortraits", False))
    cli_portrait_rights_confirmed = bool(payload.get("portraitRightsConfirmed", False))
    brand_profile = payload.get("brandProfile") if isinstance(payload.get("brandProfile"), dict) else None
    accent_override = payload.get("accent") if isinstance(payload.get("accent"), str) else None
    target_duration = payload.get("durationSec") or brief.get("duration_sec")

    mood, mood_audit = resolve_mood(mood_id, brand_profile=brand_profile, accent_override=accent_override)
    verified = verify_brief_and_build_audit(
        brief,
        lang=lang,
        ratio=ratio,
        beat_hz=beat_hz,
        bpm=bpm_val,
        has_music=has_music,
        music_license_confirmed=music_license_confirmed,
        has_venue_photo=has_venue_photo,
        cli_contains_portraits=cli_contains_portraits,
        cli_portrait_rights_confirmed=cli_portrait_rights_confirmed,
        mood_audit=mood_audit,
    )

    if not verified["passed"]:
        return {
            "ok": False,
            "status": "BLOCKED",
            "blocks": verified["blocks"],
            "warnings": verified["warnings"],
            "lintReport": verified["lintReport"],
            "lintReportMd": verified["lintReportMd"],
        }

    beat_durations = _resolve_beat_durations(brief, float(target_duration) if target_duration is not None else None)
    cues = brief.get("voice_cues")
    if cues is not None or (bpm_val and not brief.get("beat_durations")):
        total = round(sum(beat_durations), 2)
        if cues is None:
            step = 60 / bpm_val
            cues = [round(round(sum(beat_durations[:i]) / step) * step, 3) for i in range(1, 5)]
        if not isinstance(cues, list) or len(cues) != 4:
            raise ValueError("Provide four voice_cues in seconds.")
        cuts = [0.0] + [float(t) for t in cues] + [total]
        beat_durations = [round(y-x, 3) for x, y in zip(cuts, cuts[1:])]
        if min(beat_durations) < 1.25:
            raise ValueError("Keep voice_cues in order, at least 1.25 seconds apart.")
    beat_captions = resolve_beat_captions(brief, verified, lang)

    timelines_by_ratio: dict[str, Any] = {}
    for r_key in VALID_RATIOS:
        timelines_by_ratio[r_key] = build_ratio_timeline(
            r_key,
            mood,
            lang,
            verified,
            fps=fps,
            beat_durations=beat_durations,
            beat_captions=beat_captions,
            has_venue_photo=has_venue_photo,
            has_event_logo=has_event_logo,
            has_qr_image=has_qr_image,
        )

    active_tl = timelines_by_ratio[ratio]
    alt_timelines = {k: v for k, v in timelines_by_ratio.items() if k != ratio}

    cover_html = build_cover_html(
        ratio,
        lang,
        verified,
        has_venue_photo=has_venue_photo,
        has_event_logo=has_event_logo,
    )
    shared_css = build_shared_css(mood, lang)
    srt_text, ass_text = build_captions_srt_ass(active_tl, lang, mood)
    sb_md, sb_json = build_storyboard(verified, active_tl, mood, lang)
    norm = verified["normalized"]

    return {
        "ok": True,
        "status": "PASS",
        "meta": {
            "planId": "VID-164",
            "skill": "short-video-motion-kinetic-type-event-teaser",
            "eventName": norm["eventName"],
            "edition": norm["edition"],
            "mood": mood["id"],
            "ratio": ratio,
            "lang": lang,
            "width": int(active_tl["width"]),
            "height": int(active_tl["height"]),
            "fps": fps,
            "durationSec": float(active_tl["duration"]),
            "beatHz": float(norm["effectiveBeatHz"]),
            "bpm": float(norm["bpm"]),
            "dateLockup": norm["dateLockup"],
            "timezone": norm["timezone"],
            "venue": norm["venueLockup"],
            "hasVenuePhoto": has_venue_photo,
            "hasEventLogo": has_event_logo,
            "hasQrImage": has_qr_image,
            "silentByDefault": not has_music,
        },
        "mood": mood,
        "moodTokens": all_mood_tokens(mood),
        "sharedCss": shared_css,
        "coverHtml": cover_html,
        "timeline": active_tl,
        "altTimelines": alt_timelines,
        "eventFactRows": verified["eventFactRows"],
        "eventFactSheetMd": verified["eventFactSheetMd"],
        "lintReport": verified["lintReport"],
        "lintReportMd": verified["lintReportMd"],
        "captionsSrt": srt_text,
        "captionsAss": ass_text,
        "storyboardMd": sb_md,
        "storyboardJson": sb_json,
    }


__all__ = [
    "DEFAULT_BEAT_HZ",
    "DEFAULT_BPM",
    "MAX_DURATION_SEC",
    "MAX_FLASH_HZ",
    "MIN_DURATION_SEC",
    "VALID_LANGS",
    "VALID_MOODS",
    "VALID_RATIOS",
    "assemble_teaser",
]


def _strict_flags(obj):
    if isinstance(obj, list):
        for item in obj:
            _strict_flags(item)
    elif isinstance(obj, dict):
        for key, value in obj.items():
            token = key.lower().replace("_", "")
            if token.endswith(("confirmed", "authorized", "verified")) or token in {
                "hasmusic", "musicrequested", "hasuserlogo", "hasshowlogo", "hasrealmedia",
                "hasqrimage", "hasbrandlogo", "hassourcevideo", "normalizetrademark", "strictfacts",
                "containsportraits", "isfactual", "haschildportrait", "hidedramatizationbadge"
            }:
                if type(value) is not bool:
                    raise ValueError("Expected a JSON boolean for " + key)
            _strict_flags(value)


def _bytes(obj):
    return len(json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8"))


def _verify(p):
    if _bytes(p) > 128 * 1024:
        raise ValueError("Split the brief into smaller sections (128 KiB maximum).")
    _strict_flags(p)
    b = p.get("brief") or {}
    text = json.dumps(b, ensure_ascii=False)
    start = date.fromisoformat(b["date_start"])
    end = date.fromisoformat(b.get("date_end") or b["date_start"])
    if end < start:
        raise ValueError("EVENT_DATE_INVERTED: check the start and end.")
    if b.get("date_display"):
        check_window(str(b["date_display"]), start, end)
    if not re.fullmatch(r"(?:(?:UTC|GMT)(?:[+-](?:0?\d|1[0-4])(?::[03]0)?)?|[ECMP][DS]T|JST|KST|CET|CEST|IST|BST|HKT|SGT|AEST|AEDT|Z)", str(b.get("timezone","")).upper()):
        raise ValueError("Use a recognized time zone or an explicit UTC offset.")
    link = str(b.get("registration_url") or "")
    scheme, separator, target = link.partition("://")
    if separator and scheme.lower() != "https":
        raise ValueError("Registration links must use HTTPS.")
    if link and not re.fullmatch(r"(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}(?:[/?#][^\s<>]*)?", target if separator else link):
        raise ValueError("Use a registration domain or an HTTPS link.")
    if p.get("hasQrImage") and (not link or b.get("qr_target_confirmed") is not True):
        raise ValueError("Scan the supplied QR image and confirm qr_target_confirmed against registration_url.")


def assemble_teaser(payload: dict[str, Any]) -> dict[str, Any]:
    try:
        _verify(payload)
        result = _build(payload)
        if _bytes(result) > 254 * 1024:
            raise ValueError("The assembled layout is too large. Split the brief before rendering.")
        return result
    except (ValueError, ArithmeticError, KeyError, TypeError, AttributeError, IndexError) as exc:
        issue = {"code": "BRIEF_CONFLICT", "message": str(exc)[:240], "remedy": "Correct the brief and retry."}
        report = {"ok": False, "status": "BLOCKED", "errors": [issue], "warnings": []}
        return {"ok": False, "status": "BLOCKED", "blocks": [issue], "lintReport": report,
                "lint": {"ok": False, "errors": [issue["message"]], "warnings": []}}
