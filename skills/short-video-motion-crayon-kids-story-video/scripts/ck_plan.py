"""Brief validation, fact-source compliance, safety guards, timing, and text outputs.

Handles:
- Loading and normalizing a Crayon Kids Story Video brief JSON (3-8 scenes, 30-90 s target or --allow-short).
- Enforcing fact-source verification: blocks unsourced factual claims and numeric/date cues in strict MP4 mode;
  stamps [NEEDS SOURCE] / TO CONFIRM markers in --plan-only draft mode.
- Enforcing content safety: blocks real child portraits, third-party copyrighted characters, unconfirmed
  custom images, and unconfirmed audio tracks (silent by default).
- Exporting storyboard.md, storyboard.csv, sources.md, timed SRT subtitles (en, zh, ja, ko) calibrated to
  reading speed and CJK kinsoku breaks, plus project/project.json with per-scene fingerprints for --scene N.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from pathlib import Path

import ck_props
import sk_layout

VALID_LAYOUTS = (
    "story_cover",
    "picture_page",
    "wonder_fact",
    "two_sides",
    "three_steps",
    "story_end",
)
VALID_LANGS = ("en", "zh", "ja", "ko")
VALID_ASPECTS = ("16x9", "9x16")

CHILD_PORTRAIT_PATTERNS = (
    re.compile(
        r"\b(real\s+child|child\s+photo|kid\s+portrait|toddler\s+photo|minor\s+portrait|"
        r"schoolchild\s+photo|child\s+headshot|kid\s+selfie|baby\s+photo)\b",
        re.I,
    ),
    re.compile(r"(child_photo|kid_portrait|minor_face|real_child|toddler_photo)", re.I),
    re.compile(r"(真实儿童|儿童肖像|儿童照片|小孩实拍|未成年人照片|小学生照片|小朋友实拍|真人儿童)"),
)

COPYRIGHT_CHARACTER_PATTERNS = (
    re.compile(
        r"\b(mickey\s+mouse|minnie\s+mouse|pikachu|pokemon|doraemon|hello\s+kitty|totoro|"
        r"spongebob|peppa\s+pig|bluey|paw\s+patrol|elsa|frozen|spider-?man|batman|super\s+mario|"
        r"naruto|winnie\s+the\s+pooh|cocomelon|snoopy|garfield)\b",
        re.I,
    ),
    re.compile(r"(米老鼠|皮卡丘|哆啦A梦|凯蒂猫|龙猫|海绵宝宝|小猪佩奇|汪汪队|布鲁伊|蜘蛛侠|蝙蝠侠|马里奥|鸣人|维尼熊|史努比)"),
)

FACT_TRIGGER_RE = re.compile(
    r"(\b\d+(?:\.\d+)?\s*(?:%|percent|°[CF]?|km|kg|cm|mm|million|billion|years?|centur(?:y|ies)|decades?|hours?|days?)\b"
    r"|\b(?:14|15|16|17|18|19|20)\d{2}s?\b"
    r"|\b(?:proved|studies?\s+show|scientists?\s+found|according\s+to|research\s+shows|data\s+shows)\b"
    r"|\d+(?:\.\d+)?\s*(?:%|％|度|公里|厘米|毫米|万|亿|年|世纪)|研究表明|科学家发现|据统计|证明了|实验表明)",
    re.I,
)

HEX_COLOR_RE = re.compile(r"^#?[0-9A-Fa-f]{6}$")


class PlanError(Exception):
    """Raised when a brief violates required fields, compliance, or safety rules."""


def normalize_hex(value: str) -> str:
    text = (value or "").strip()
    if not HEX_COLOR_RE.match(text):
        raise PlanError(f"Invalid hex color '{value}'. Use a 6-digit hex color like #C8332B.")
    return "#" + text.lstrip("#").upper()


def _srgb_channel(c: int) -> float:
    v = c / 255.0
    return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4


def relative_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return 0.2126 * _srgb_channel(r) + 0.7152 * _srgb_channel(g) + 0.0722 * _srgb_channel(b)


def contrast_ratio(c1: str, c2: str) -> float:
    l1, l2 = relative_luminance(c1), relative_luminance(c2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def calibrate_accent(accent_hex: str, paper_hex: str, min_ratio: float = 4.5) -> tuple[str, dict]:
    """Darken a custom crayon accent if needed so it stays >= 4.5:1 on warm drawing paper."""
    norm = normalize_hex(accent_hex)
    ratio = contrast_ratio(norm, paper_hex)
    if ratio >= min_ratio:
        return norm, {"requested": norm, "used": norm, "adjusted": False, "contrast_on_paper": round(ratio, 2)}
    h = norm.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    best = norm
    for step in range(1, 38):
        factor = max(0.20, 1.0 - step * 0.024)
        cand = "#%02X%02X%02X" % (int(r * factor), int(g * factor), int(b * factor))
        best = cand
        if contrast_ratio(cand, paper_hex) >= min_ratio:
            break
    return best, {
        "requested": norm,
        "used": best,
        "adjusted": best != norm,
        "contrast_on_paper": round(contrast_ratio(best, paper_hex), 2),
    }


def load_style_tokens(skill_root: Path) -> dict:
    path = skill_root / "assets" / "styles" / "crayon-kids-story.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _scan_text_safety(text: str, location: str, errors: list[str]) -> None:
    if not text:
        return
    for pat in CHILD_PORTRAIT_PATTERNS:
        m = pat.search(text)
        if m:
            errors.append(
                f"{location}: references a real child portrait ('{m.group(0)}'). "
                "Real child portraits are strictly prohibited; use built-in original crayon characters instead."
            )
            break
    for pat in COPYRIGHT_CHARACTER_PATTERNS:
        m = pat.search(text)
        if m:
            errors.append(
                f"{location}: references a third-party copyrighted character ('{m.group(0)}'). "
                "Use 100 percent original characters or built-in crayon storybook props only."
            )
            break


def _estimate_duration(narration: str, lang: str, layout: str) -> float:
    text = (narration or "").strip()
    if lang in ("zh", "ja", "ko"):
        units = len(re.sub(r"\s+", "", text))
        rate = 3.8
    else:
        units = len(text.split())
        rate = 2.2
    base = max(4.2, units / rate + 1.5)
    if layout == "story_end":
        base = max(4.2, base)
    return round(min(18.0, base), 2)


def _scene_fingerprint(scene: dict, palette_name: str, accent: str, lang: str, seed: int) -> str:
    payload = json.dumps(
        {"scene": scene, "palette": palette_name, "accent": accent, "lang": lang, "seed": seed},
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def load_and_validate_brief(
    brief_path: Path,
    tokens: dict,
    *,
    lang_override: str | None = None,
    palette_override: str | None = None,
    accent_override: str | None = None,
    seed_override: int | None = None,
    plan_only: bool = False,
    allow_short_cli: bool = False,
    audio_cli: str | None = None,
) -> dict:
    """Parse brief JSON, enforce fact-source & safety invariants, and return normalized plan."""
    try:
        raw = json.loads(brief_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise PlanError(f"Brief JSON is invalid ({exc.msg} at line {exc.lineno}, col {exc.colno}).")
    if not isinstance(raw, dict):
        raise PlanError("Brief JSON must be an object with 'title' and 'scenes'.")

    errors: list[str] = []
    warnings: list[str] = []

    title = str(raw.get("title") or "").strip()
    if not title:
        errors.append("Missing required field 'title'. Provide the story title.")
    series = str(raw.get("series") or "Crayon Story Time").strip()
    dateline = str(raw.get("dateline") or "STORYBOOK").strip()

    lang = (lang_override or raw.get("lang") or "en").strip().lower()
    if lang not in VALID_LANGS:
        errors.append(f"Unsupported language '{lang}'. Choose one of: {', '.join(VALID_LANGS)}.")

    palette_name = (palette_override or raw.get("palette") or "drawing-pad").strip().lower()
    if palette_name not in tokens["palettes"]:
        valid_p = ", ".join(tokens["palettes"].keys())
        errors.append(f"Unknown palette '{palette_name}'. Choose one of: {valid_p}.")
        palette_name = "drawing-pad"

    palette = dict(tokens["palettes"][palette_name])
    accent_report = {
        "requested": palette["accent"],
        "used": palette["accent"],
        "adjusted": False,
        "contrast_on_paper": round(contrast_ratio(palette["accent"], palette["paper"]), 2),
    }
    raw_accent = accent_override or raw.get("accent")
    if raw_accent:
        try:
            cal, accent_report = calibrate_accent(str(raw_accent), palette["paper"])
            palette["accent"] = cal
            palette["accent_fill"] = cal
        except PlanError as exc:
            errors.append(str(exc))

    seed = int(seed_override if seed_override is not None else raw.get("seed", 0))
    allow_short = bool(allow_short_cli or raw.get("allow_short", False))

    # Audio license guard (silent by default)
    audio_cfg = raw.get("audio") or {}
    audio_file = audio_cli or (audio_cfg.get("file") if isinstance(audio_cfg, dict) else None)
    audio_licensed = bool(audio_cfg.get("license_confirmed")) if isinstance(audio_cfg, dict) else False
    resolved_audio: str | None = None
    if audio_file:
        ap = Path(str(audio_file))
        if not ap.is_absolute():
            ap = (brief_path.parent / ap).resolve()
        if not ap.is_file():
            errors.append(f"Audio file not found: {audio_file}. Provide a valid local audio file.")
        if not audio_licensed:
            errors.append(
                "Audio track provided without 'audio.license_confirmed: true'. "
                "Videos are silent by default; confirm commercial music rights before muxing."
            )
        resolved_audio = str(ap)

    # Sources map
    sources_raw = raw.get("sources") or []
    if not isinstance(sources_raw, list):
        errors.append("'sources' must be a list of source objects ({id, title, reference}).")
        sources_raw = []
    sources: list[dict] = []
    source_map: dict[str, dict] = {}
    for idx, src in enumerate(sources_raw, 1):
        if not isinstance(src, dict):
            errors.append(f"sources[{idx}]: must be an object.")
            continue
        sid = str(src.get("id") or f"S{idx}").strip()
        stitle = str(src.get("title") or "").strip()
        sref = str(src.get("reference") or src.get("url") or "").strip()
        sauthor = str(src.get("author") or "").strip()
        syear = str(src.get("year") or "").strip()
        if not stitle or not sref:
            errors.append(f"Source '{sid}' is incomplete: both 'title' and 'reference' are required.")
        entry = {"id": sid, "title": stitle, "author": sauthor, "year": syear, "reference": sref}
        sources.append(entry)
        source_map[sid] = entry

    scenes_raw = raw.get("scenes")
    if not isinstance(scenes_raw, list) or not scenes_raw:
        errors.append("Missing required field 'scenes' (provide 3 to 8 scene objects).")
        scenes_raw = []

    limits = tokens["limits"]
    if scenes_raw and not (limits["min_scenes"] <= len(scenes_raw) <= limits["max_scenes"]):
        errors.append(
            f"Story has {len(scenes_raw)} scenes; supported range is "
            f"{limits['min_scenes']} to {limits['max_scenes']} scenes."
        )

    _scan_text_safety(title, "title", errors)
    _scan_text_safety(series, "series", errors)
    _scan_text_safety(dateline, "dateline", errors)

    normalized_scenes: list[dict] = []
    needs_source: list[dict] = []
    verified_facts: list[dict] = []
    cursor = 0.0

    for idx, sc in enumerate(scenes_raw, 1):
        if not isinstance(sc, dict):
            errors.append(f"scenes[{idx}]: must be an object.")
            continue
        sid = str(sc.get("id") or f"s{idx}").strip()
        layout = str(sc.get("layout") or ("story_cover" if idx == 1 else "picture_page")).strip().lower()
        if layout not in VALID_LAYOUTS:
            errors.append(
                f"Scene {idx} ({sid}): unknown layout '{layout}'. Choose from {', '.join(VALID_LAYOUTS)}."
            )
            layout = "picture_page"
        heading = str(sc.get("heading") or "").strip()
        narration = str(sc.get("narration") or "").strip()
        if not heading:
            errors.append(f"Scene {idx} ({sid}): missing 'heading'.")
        if not narration:
            errors.append(f"Scene {idx} ({sid}): missing 'narration'.")

        for fname in ("kicker", "heading", "subtitle", "body", "narration", "margin_note", "takeaway", "stat_label"):
            _scan_text_safety(str(sc.get(fname) or ""), f"scene {idx}.{fname}", errors)

        # Optional user image safety check
        custom_image = sc.get("image")
        resolved_image = None
        if custom_image:
            img_str = str(custom_image)
            _scan_text_safety(img_str, f"scene {idx}.image", errors)
            if sc.get("contains_child_portrait") is True:
                errors.append(
                    f"Scene {idx} ({sid}): contains_child_portrait is true. "
                    "Real child portraits are strictly prohibited."
                )
            if not sc.get("original_confirmed"):
                errors.append(
                    f"Scene {idx} ({sid}): custom image '{img_str}' requires 'original_confirmed': true "
                    "to confirm original or licensed artwork with no real child portrait or third-party character."
                )
            ip = Path(img_str)
            if not ip.is_absolute():
                ip = (brief_path.parent / ip).resolve()
            if not ip.is_file():
                errors.append(f"Scene {idx} ({sid}): custom image file not found: {img_str}.")
            else:
                resolved_image = str(ip)

        raw_props = sc.get("props") or []
        if isinstance(raw_props, str):
            raw_props = [raw_props]
        clean_props: list[str] = []
        for p in raw_props[:3]:
            p_str = str(p).strip()
            _scan_text_safety(p_str, f"scene {idx}.props", errors)
            key = p_str.lower().replace("-", "_").replace(" ", "_")
            if key not in ck_props.PROP_SPECS:
                warnings.append(f"Scene {idx} ({sid}): unknown prop '{p_str}', using 'open_storybook' fallback.")
                key = "open_storybook"
            clean_props.append(key)
        if not clean_props:
            clean_props = ["open_storybook"]

        # Fact-source checking
        raw_facts = sc.get("facts") or []
        scene_fact_ids: list[str] = []
        for f_idx, fact in enumerate(raw_facts, 1):
            if not isinstance(fact, dict):
                errors.append(f"Scene {idx} ({sid}) facts[{f_idx}]: must be an object.")
                continue
            claim = str(fact.get("claim") or "").strip()
            src_id = str(fact.get("source_id") or "").strip()
            if not claim:
                continue
            if not src_id or src_id not in source_map:
                needs_source.append(
                    {
                        "scene_index": idx,
                        "scene_id": sid,
                        "claim": claim,
                        "reason": f"unknown source_id '{src_id}'" if src_id else "missing source_id",
                    }
                )
            else:
                scene_fact_ids.append(src_id)
                verified_facts.append({"scene_index": idx, "scene_id": sid, "claim": claim, "source_id": src_id})

        combined_text = " ".join([str(sc.get("stat_value") or ""), str(sc.get("body") or ""), narration])
        if layout != "story_end" and not raw_facts and FACT_TRIGGER_RE.search(combined_text):
            m_fact = FACT_TRIGGER_RE.search(combined_text)
            if m_fact and not sc.get("fictional_story"):
                needs_source.append(
                    {
                        "scene_index": idx,
                        "scene_id": sid,
                        "claim": f"Detected factual/numeric cue '{m_fact.group(0)}' in scene {idx} without a 'facts' entry.",
                        "reason": "no facts/source_id entry (add source_id or set fictional_story: true for non-factual fiction)",
                    }
                )

        duration = float(sc.get("duration") or _estimate_duration(narration, lang, layout))
        if layout == "story_end" and duration < limits["sources_min_hold_s"]:
            warnings.append(
                f"Scene {idx} ({sid}): story_end duration raised from {duration:.1f}s to "
                f"{limits['sources_min_hold_s']:.1f}s for readability."
            )
            duration = limits["sources_min_hold_s"]

        raw_subs = sc.get("subtitles") or {}
        subtitles_map: dict[str, str] = {lang: narration}
        if isinstance(raw_subs, dict):
            for s_lang, s_text in raw_subs.items():
                sl = str(s_lang).strip().lower()
                if sl in VALID_LANGS and str(s_text or "").strip():
                    subtitles_map[sl] = str(s_text).strip()

        item = {
            "index": idx,
            "id": sid,
            "layout": layout,
            "kicker": str(sc.get("kicker") or f"PAGE {idx:02d}").strip(),
            "heading": heading,
            "accent_word": str(sc.get("accent_word") or sc.get("highlight_word") or "").strip(),
            "subtitle": str(sc.get("subtitle") or "").strip(),
            "body": str(sc.get("body") or "").strip(),
            "narration": narration,
            "subtitles": subtitles_map,
            "props": clean_props,
            "image": resolved_image,
            "margin_note": str(sc.get("margin_note") or "").strip(),
            "takeaway": str(sc.get("takeaway") or "").strip(),
            "stat_value": str(sc.get("stat_value") or "").strip(),
            "stat_unit": str(sc.get("stat_unit") or "").strip(),
            "stat_label": str(sc.get("stat_label") or "").strip(),
            "chips": [str(x).strip() for x in (sc.get("chips") or []) if str(x).strip()][:3],
            "steps": list(sc.get("steps") or [])[:3],
            "left_title": str(sc.get("left_title") or "").strip(),
            "left_points": list(sc.get("left_points") or [])[:3],
            "right_title": str(sc.get("right_title") or "").strip(),
            "right_points": list(sc.get("right_points") or [])[:3],
            "mid_badge": str(sc.get("mid_badge") or "VS").strip()[:6],
            "winner_side": str(sc.get("winner_side") or "right").strip().lower(),
            "source_ids": sorted(set(scene_fact_ids)),
            "needs_source": any(n["scene_index"] == idx for n in needs_source),
            "duration": round(duration, 2),
            "start": round(cursor, 2),
            "end": round(cursor + duration, 2),
        }
        item["fingerprint"] = _scene_fingerprint(item, palette_name, palette["accent"], lang, seed)
        normalized_scenes.append(item)
        cursor += duration

    total_duration = round(cursor, 2)
    if normalized_scenes and not allow_short:
        if total_duration < limits["min_duration_s"]:
            errors.append(
                f"Total story duration is {total_duration:.1f}s (minimum is {limits['min_duration_s']:.0f}s "
                "for a 30-90 s story; pass --allow-short or add narration/scenes)."
            )
        elif total_duration > limits["max_duration_s"]:
            errors.append(
                f"Total story duration is {total_duration:.1f}s (maximum is {limits['max_duration_s']:.0f}s; "
                "trim narration or split into two episodes)."
            )

    if needs_source and not plan_only:
        summary = "; ".join(f"Scene {n['scene_index']}: {n['claim']} ({n['reason']})" for n in needs_source)
        errors.append(
            "Fact-source check blocked final MP4 render because unsourced factual items were found: "
            f"{summary}. Add matching entries in 'sources' and 'facts', or run with --plan-only to "
            "export a draft storyboard with TO CONFIRM / [NEEDS SOURCE] stamps."
        )

    if errors:
        raise PlanError("Brief validation failed:\n" + "\n".join(f"- {e}" for e in errors))

    return {
        "schema": "skilland.crayon-kids-story-project/1",
        "title": title,
        "series": series,
        "dateline": dateline,
        "lang": lang,
        "palette_name": palette_name,
        "palette": palette,
        "accent_report": accent_report,
        "seed": seed,
        "allow_short": allow_short,
        "audio": resolved_audio,
        "sources": sources,
        "verified_facts": verified_facts,
        "needs_source": needs_source,
        "warnings": warnings,
        "scenes": normalized_scenes,
        "total_duration": total_duration,
    }


def _split_caption_chunks(text: str, lang: str, max_chars: int) -> list[str]:
    """Split narration into clean 1-2 line subtitle chunks respecting CJK kinsoku."""
    clean = re.sub(r"\s+", " ", (text or "").strip())
    if not clean:
        return []
    if lang in ("zh", "ja"):
        clauses = [c.strip() for c in re.split(r"(?<=[。！？；，、])", clean) if c.strip()]
        chunks: list[str] = []
        buf = ""
        for cl in clauses:
            if len(buf) + len(cl) <= max_chars * 2:
                buf += cl
            else:
                if buf:
                    chunks.append(buf)
                buf = cl
        if buf:
            chunks.append(buf)
        formatted = []
        for ch in chunks:
            if len(ch) <= max_chars:
                formatted.append(ch)
            else:
                mid = len(ch) // 2
                while mid < len(ch) - 1 and ch[mid] in sk_layout.NO_START:
                    mid += 1
                formatted.append(ch[:mid] + "\n" + ch[mid:])
        return formatted

    words = clean.split(" ")
    chunks_w: list[str] = []
    cur: list[str] = []
    limit_two = max_chars * 2
    for w in words:
        cand = " ".join(cur + [w])
        if len(cand) <= limit_two or not cur:
            cur.append(w)
        else:
            chunks_w.append(" ".join(cur))
            cur = [w]
    if cur:
        chunks_w.append(" ".join(cur))

    formatted_w = []
    for ch in chunks_w:
        if len(ch) <= max_chars:
            formatted_w.append(ch)
        else:
            ws = ch.split(" ")
            best_i = max(1, len(ws) // 2)
            best_diff = 9999
            for i in range(1, len(ws)):
                a = " ".join(ws[:i])
                b = " ".join(ws[i:])
                diff = abs(len(a) - len(b))
                if max(len(a), len(b)) <= max_chars + 4 and diff < best_diff:
                    best_diff = diff
                    best_i = i
            formatted_w.append(" ".join(ws[:best_i]) + "\n" + " ".join(ws[best_i:]))
    return formatted_w


def build_captions(plan: dict, tokens: dict, aspect: str, lang: str) -> list[dict]:
    """Build reading-speed-weighted timed SRT cue entries for one aspect ratio and language."""
    spec = tokens["aspects"][aspect]
    max_chars = spec["caption_max_chars_cjk"] if lang in ("zh", "ja", "ko") else spec["caption_max_chars_en"]
    cues: list[dict] = []
    cue_no = 1
    for sc in plan["scenes"]:
        text = sc["subtitles"].get(lang) or sc["narration"]
        chunks = _split_caption_chunks(text, lang, max_chars)
        if not chunks:
            continue
        weights = [max(1, len(ch.replace("\n", ""))) for ch in chunks]
        total_w = sum(weights)
        usable_start = sc["start"] + 0.18
        usable_dur = max(0.8, sc["duration"] - 0.34)
        cur_t = usable_start
        for ch, w in zip(chunks, weights):
            seg = max(0.75, usable_dur * (w / total_w))
            end_t = min(sc["end"] - 0.08, cur_t + seg)
            if end_t <= cur_t + 0.1:
                end_t = min(sc["end"] - 0.04, cur_t + 0.5)
            cues.append(
                {
                    "index": cue_no,
                    "scene_index": sc["index"],
                    "start": round(cur_t, 3),
                    "end": round(end_t, 3),
                    "text": ch,
                }
            )
            cue_no += 1
            cur_t = end_t + 0.04
    return cues


def _fmt_srt_time(seconds: float) -> str:
    ms = max(0, int(round(seconds * 1000)))
    hh, rem = divmod(ms, 3600_000)
    mm, rem = divmod(rem, 60_000)
    ss, msec = divmod(rem, 1000)
    return f"{hh:02d}:{mm:02d}:{ss:02d},{msec:03d}"


def format_srt(cues: list[dict]) -> str:
    blocks = [
        f"{cue['index']}\n{_fmt_srt_time(cue['start'])} --> {_fmt_srt_time(cue['end'])}\n{cue['text']}"
        for cue in cues
    ]
    return "\n\n".join(blocks) + "\n"


def write_text_outputs(plan: dict, tokens: dict, out_dir: Path, aspects: list[str], subtitle_langs: list[str]) -> dict:
    """Write SRT captions, sources.md, storyboard.md, storyboard.csv, and project/project.json."""
    srt_files: list[str] = []
    all_captions: dict[str, dict[str, list[dict]]] = {}
    for asp in aspects:
        all_captions[asp] = {}
        for sl in subtitle_langs:
            cues = build_captions(plan, tokens, asp, sl)
            all_captions[asp][sl] = cues
            suffix = f"-{sl}" if sl != plan["lang"] else ""
            srt_name = f"captions-{asp}{suffix}.srt"
            (out_dir / srt_name).write_text(format_srt(cues), encoding="utf-8")
            srt_files.append(srt_name)

    src_lines = [
        f"# Sources & Fact Verification — {plan['title']}",
        "",
        f"- **Series:** {plan['series']} | **Dateline:** {plan['dateline']}",
        f"- **Language:** `{plan['lang']}` | **Palette:** `{plan['palette_name']}`",
        f"- **Verified facts:** {len(plan['verified_facts'])} | **Unsourced items:** {len(plan['needs_source'])}",
        "",
        "## Registered Sources",
        "",
    ]
    if plan["sources"]:
        src_lines.append("| ID | Title | Author / Year | Reference |")
        src_lines.append("|---|---|---|---|")
        for s in plan["sources"]:
            ay = " ".join(p for p in (s["author"], f"({s['year']})" if s["year"] else "") if p) or "—"
            src_lines.append(f"| `{s['id']}` | {s['title']} | {ay} | {s['reference']} |")
    else:
        src_lines.append("_No external sources listed (purely original imaginative story)._")

    src_lines.extend(["", "## Fact Mapping by Scene", ""])
    if plan["verified_facts"]:
        for vf in plan["verified_facts"]:
            src_lines.append(f"- **Scene {vf['scene_index']} (`{vf['scene_id']}`)** — {vf['claim']} [`{vf['source_id']}`]")
    else:
        src_lines.append("- No explicit factual claims registered.")

    if plan["needs_source"]:
        src_lines.extend(["", "## [NEEDS SOURCE] Action Required Before Final MP4", ""])
        for ns in plan["needs_source"]:
            src_lines.append(
                f"- **[NEEDS SOURCE] Scene {ns['scene_index']} (`{ns['scene_id']}`)**: {ns['claim']} — _{ns['reason']}_"
            )

    (out_dir / "sources.md").write_text("\n".join(src_lines) + "\n", encoding="utf-8")

    sb_lines = [
        f"# Storyboard — {plan['title']}",
        "",
        f"- **Series:** {plan['series']} | **Total duration:** {plan['total_duration']:.1f} s | **Aspects:** {', '.join(aspects)}",
        f"- **Style:** Crayon Kids Story (`{plan['palette_name']}`, seed `{plan['seed']}`) | **Audio:** {'User licensed audio' if plan['audio'] else 'Silent by design (voiceover slot)'}",
        "",
        "| # | Scene | Time (s) | Layout | Heading | Props | Sources | Narration |",
        "|---|---|---|---|---|---|---|---|",
    ]
    csv_buf = io.StringIO()
    writer = csv.writer(csv_buf)
    writer.writerow(
        ["index", "id", "start_s", "end_s", "duration_s", "layout", "kicker", "heading", "props", "sources", "margin_note", "narration"]
    )
    for sc in plan["scenes"]:
        src_col = ", ".join(sc["source_ids"]) if sc["source_ids"] else ("[NEEDS SOURCE]" if sc["needs_source"] else "—")
        props_col = ", ".join(sc["props"])
        sb_lines.append(
            f"| {sc['index']} | `{sc['id']}` | {sc['start']:.1f}–{sc['end']:.1f} | `{sc['layout']}` "
            f"| {sc['heading']} | {props_col} | {src_col} | {sc['narration']} |"
        )
        writer.writerow([
            sc["index"], sc["id"], f"{sc['start']:.2f}", f"{sc['end']:.2f}", f"{sc['duration']:.2f}",
            sc["layout"], sc["kicker"], sc["heading"], props_col, src_col, sc["margin_note"], sc["narration"],
        ])
    (out_dir / "storyboard.md").write_text("\n".join(sb_lines) + "\n", encoding="utf-8")
    (out_dir / "storyboard.csv").write_text(csv_buf.getvalue(), encoding="utf-8")

    proj_dir = out_dir / "project"
    proj_dir.mkdir(parents=True, exist_ok=True)
    project_payload = dict(plan)
    project_payload["aspects"] = aspects
    project_payload["subtitle_langs"] = subtitle_langs
    (proj_dir / "project.json").write_text(
        json.dumps(project_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return {"captions": all_captions, "srt_files": srt_files}
