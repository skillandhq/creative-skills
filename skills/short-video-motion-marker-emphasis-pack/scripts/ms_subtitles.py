"""Transcript parsing, 6 marker effect marks, 4-language line breaking, timeline & numeric audit, ASS and storyboard writers."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import sk_layout
import sk_numbers

SUPPORTED_LANGS = ("en", "zh", "ja", "ko")
EFFECT_TYPES = (
    "marker-sheet",
    "marker-circle",
    "sticky-checklist",
    "number-callout",
    "paper-compare",
    "behind-subject",
)

JA_NO_START = set("っゃゅょゎぁぃぅぇぉッャュョヮァィゥェォー〜・々")
NO_START = set(sk_layout.NO_START) | JA_NO_START
NO_END = set(sk_layout.NO_END)

TIME_SRT_RE = re.compile(
    r"(\d{1,2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{1,2}):(\d{2}):(\d{2})[,.](\d{3})"
)
TIME_VTT_SHORT_RE = re.compile(
    r"(\d{2}):(\d{2})\.(\d{3})\s*-->\s*(\d{2}):(\d{2})\.(\d{3})"
)
MARK_TAG_RE = re.compile(r"\{\{(sheet|circle|checklist|number|compare|behind)\s*:\s*([^}]+)\}\}", re.IGNORECASE)
BOLD_MARK_RE = re.compile(r"\*\*([^*]{2,60})\*\*")
NUMBER_RE = re.compile(
    r"(?<![A-Za-z0-9])([+-]?\d+(?:[.,]\d+)?%?(?:\s*(?:x|X|ms|s|min|hr|hrs|KB|MB|GB|K|M|B|%|倍|秒|分钟|小时|天|款|种|个|万|억|만|배|초|분))?)"
)

CJK_PUNCT_BREAK_AFTER = set("，。！？、；：）】》」』”’")
CJK_OPEN_BREAK_BEFORE = set("（【《「『“‘")
CJK_PARTICLE_BREAK_AFTER = set("的了在是有和与及并而就都让把给对从向以到能会要可もがをにはでとへからまでより")


@dataclass
class WordTiming:
    text: str
    start: float
    end: float


@dataclass
class Cue:
    index: int
    start: float
    end: float
    text: str
    words: list[WordTiming] = field(default_factory=list)
    lines: list[str] = field(default_factory=list)
    cps: float = 0.0


@dataclass
class EffectSpec:
    index: int
    effect_type: str
    start: float
    end: float
    text: str = ""
    subtext: str = ""
    keyword: str = ""
    words: list[str] = field(default_factory=list)
    word_times: list[tuple[float, float]] = field(default_factory=list)
    items: list[str] = field(default_factory=list)
    value: str = ""
    unit: str = ""
    label: str = ""
    left_text: str = ""
    right_text: str = ""
    left_label: str = ""
    right_label: str = ""
    source: str = "brief"
    raw_meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class TimelineAudit:
    ok: bool
    errors: list[str]
    warnings: list[str]
    fixed_overlaps: int
    cues_count: int
    effects_count: int
    language: str
    max_cps: float
    kinsoku_violations: int
    number_ledger: dict[str, Any]


def _ts_to_seconds(h: int, m: int, s: int, ms: int) -> float:
    return round(h * 3600 + m * 60 + s + ms / 1000.0, 3)


def parse_srt_vtt(raw_text: str) -> list[Cue]:
    text = raw_text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    blocks = re.split(r"\n{2,}", text.strip())
    cues: list[Cue] = []
    idx = 1
    for block in blocks:
        lines = [ln.strip() for ln in block.split("\n") if ln.strip()]
        if not lines:
            continue
        if lines[0].upper().startswith("WEBVTT") or lines[0].upper().startswith("NOTE"):
            continue
        time_idx = -1
        start = end = 0.0
        for i, ln in enumerate(lines):
            m = TIME_SRT_RE.search(ln)
            if m:
                h1, m1, s1, ms1, h2, m2, s2, ms2 = (int(x) for x in m.groups())
                start = _ts_to_seconds(h1, m1, s1, ms1)
                end = _ts_to_seconds(h2, m2, s2, ms2)
                time_idx = i
                break
            m2 = TIME_VTT_SHORT_RE.search(ln)
            if m2:
                mm1, ss1, ms1, mm2, ss2, ms2 = (int(x) for x in m2.groups())
                start = _ts_to_seconds(0, mm1, ss1, ms1)
                end = _ts_to_seconds(0, mm2, ss2, ms2)
                time_idx = i
                break
        if time_idx < 0:
            continue
        body = " ".join(lines[time_idx + 1:]).strip()
        body = re.sub(r"<[^>]+>", "", body).strip()
        if not body:
            continue
        cues.append(Cue(index=idx, start=start, end=end, text=body))
        idx += 1
    return cues


def parse_timing_file(path: str | Path) -> tuple[list[Cue], list[WordTiming], dict[str, Any]]:
    p = Path(path)
    if not p.is_file():
        raise ValueError("Timing file not found: %s" % p)
    suffix = p.suffix.lower()
    raw = p.read_text(encoding="utf-8-sig")
    if suffix in (".srt", ".vtt"):
        cues = parse_srt_vtt(raw)
        if not cues:
            raise ValueError("No valid cues found in timing file: %s" % p.name)
        return cues, _distribute_words(cues), {}
    if suffix == ".json":
        data = json.loads(raw)
        cues, words = parse_timing_json(data)
        return cues, words, data if isinstance(data, dict) else {}
    raise ValueError("Unsupported timing format '%s'. Use .srt, .vtt, or .json." % suffix)


def parse_timing_json(data: Any) -> tuple[list[Cue], list[WordTiming]]:
    cues: list[Cue] = []
    words: list[WordTiming] = []
    if isinstance(data, dict):
        if "cues" in data and isinstance(data["cues"], list):
            for idx, item in enumerate(data["cues"], start=1):
                c_words = []
                for w in item.get("words", []):
                    wt = WordTiming(str(w.get("word", w.get("text", ""))).strip(), float(w["start"]), float(w["end"]))
                    if wt.text:
                        c_words.append(wt)
                        words.append(wt)
                cue = Cue(
                    index=idx,
                    start=float(item["start"]),
                    end=float(item["end"]),
                    text=str(item.get("text", "")).strip(),
                    words=c_words,
                )
                cues.append(cue)
        elif "words" in data and isinstance(data["words"], list):
            for w in data["words"]:
                wt = WordTiming(str(w.get("word", w.get("text", ""))).strip(), float(w["start"]), float(w["end"]))
                if wt.text:
                    words.append(wt)
            cues = _group_words_into_cues(words)
    elif isinstance(data, list):
        for idx, item in enumerate(data, start=1):
            if "text" in item:
                cues.append(Cue(index=idx, start=float(item["start"]), end=float(item["end"]), text=str(item["text"]).strip()))
            elif "word" in item:
                words.append(WordTiming(str(item["word"]).strip(), float(item["start"]), float(item["end"])))
        if words and not cues:
            cues = _group_words_into_cues(words)
    if not cues:
        raise ValueError("No cues or word timestamps found in JSON input.")
    if not words:
        words = _distribute_words(cues)
    return cues, words


def _group_words_into_cues(words: list[WordTiming], max_words: int = 8) -> list[Cue]:
    cues: list[Cue] = []
    buf: list[WordTiming] = []
    for w in words:
        if buf and (len(buf) >= max_words or w.start - buf[-1].end > 0.65):
            cues.append(Cue(index=len(cues) + 1, start=buf[0].start, end=buf[-1].end,
                            text=" ".join(x.text for x in buf), words=list(buf)))
            buf = []
        buf.append(w)
    if buf:
        cues.append(Cue(index=len(cues) + 1, start=buf[0].start, end=buf[-1].end,
                        text=" ".join(x.text for x in buf), words=list(buf)))
    return cues


def _split_tokens(text: str, lang: str = "en") -> list[str]:
    clean = text.replace("|", " | ").strip()
    if "|" in clean:
        parts = [p.strip() for p in text.split("|") if p.strip()]
        if len(parts) > 1:
            return parts
    if lang in ("zh", "ja"):
        raw_parts = re.findall(r"[A-Za-z0-9][A-Za-z0-9._%+-]*|[\u4e00-\u9fff\u3040-\u30ff]+|[^\s]", text)
        tokens: list[str] = []
        for part in raw_parts:
            if re.match(r"^[\u4e00-\u9fff\u3040-\u30ff]+$", part) and len(part) > 4:
                step = 3 if len(part) >= 6 else 2
                for i in range(0, len(part), step):
                    chunk = part[i:i + step]
                    if len(chunk) == 1 and tokens:
                        tokens[-1] += chunk
                    else:
                        tokens.append(chunk)
            else:
                if part in NO_START and tokens:
                    tokens[-1] += part
                else:
                    tokens.append(part)
        return [t for t in tokens if t.strip()]
    return [t for t in text.split() if t.strip()]


def _distribute_words(cues: list[Cue], lang: str = "en") -> list[WordTiming]:
    all_words: list[WordTiming] = []
    for cue in cues:
        if cue.words:
            all_words.extend(cue.words)
            continue
        toks = _split_tokens(cue.text, lang)
        if not toks:
            continue
        dur = max(0.1, cue.end - cue.start)
        weights = [max(1, len(t)) for t in toks]
        total = sum(weights)
        cursor = cue.start
        c_words: list[WordTiming] = []
        for tok, w in zip(toks, weights):
            seg = dur * (w / total)
            wt = WordTiming(tok, round(cursor, 3), round(min(cue.end, cursor + seg), 3))
            c_words.append(wt)
            all_words.append(wt)
            cursor += seg
        cue.words = c_words
    return all_words


def detect_language_hint(text: str) -> str:
    if re.search(r"[\uac00-\ud7af]", text):
        return "ko"
    if re.search(r"[\u3040-\u30ff]", text):
        return "ja"
    if re.search(r"[\u4e00-\u9fff]", text):
        return "zh"
    return "en"


def _visual_len(text: str, lang: str) -> float:
    total = 0.0
    for ch in text:
        if ord(ch) > 0x2E7F:
            total += 1.0
        elif lang in ("zh", "ja", "ko"):
            total += 0.58
        else:
            total += 1.0
    return total


def _has_kinsoku_issue(line1: str, line2: str) -> bool:
    if not line1 or not line2:
        return False
    if line2[0] in NO_START:
        return True
    if line1[-1] in NO_END:
        return True
    return False


def count_kinsoku_violations(lines: list[str]) -> int:
    count = 0
    for i in range(len(lines) - 1):
        if _has_kinsoku_issue(lines[i], lines[i + 1]):
            count += 1
    return count


def wrap_caption_lines(text: str, lang: str, max_chars: int, max_lines: int = 2) -> list[str]:
    """Four-language balanced line breaker with kinsoku, Japanese small-kana, and Korean eojeol keep-all."""
    explicit = [p.strip() for p in text.split("|") if p.strip()]
    clean = "".join(explicit) if lang in ("zh", "ja") else " ".join(explicit)
    if not clean:
        return []
    if _visual_len(clean, lang) <= max_chars:
        return [clean]

    if lang in ("en", "ko"):
        words = clean.split()
        if len(words) <= 1:
            return [clean]
        best_lines: list[str] | None = None
        best_score = 1e9
        if max_lines == 2:
            for split_i in range(1, len(words)):
                l1 = " ".join(words[:split_i])
                l2 = " ".join(words[split_i:])
                w1, w2 = _visual_len(l1, lang), _visual_len(l2, lang)
                if w1 <= max_chars and w2 <= max_chars:
                    score = abs(w1 - w2) + (6.0 if len(words[split_i:]) == 1 and w2 < 5 else 0.0)
                    if score < best_score:
                        best_score = score
                        best_lines = [l1, l2]
            if best_lines:
                return best_lines
        lines: list[str] = []
        cur = ""
        for w in words:
            cand = (cur + " " + w).strip() if cur else w
            if cur and _visual_len(cand, lang) > max_chars and len(lines) + 1 < max_lines:
                lines.append(cur)
                cur = w
            else:
                cur = cand
        if cur:
            lines.append(cur)
        return lines

    if len(explicit) >= 2 and max_lines == 2:
        for i in range(1, len(explicit)):
            l1 = "".join(explicit[:i])
            l2 = "".join(explicit[i:])
            if _visual_len(l1, lang) <= max_chars and _visual_len(l2, lang) <= max_chars:
                if not _has_kinsoku_issue(l1, l2):
                    return [l1, l2]

    atoms = re.findall(r"[A-Za-z0-9][A-Za-z0-9._%+-]*|.", clean)
    if len(atoms) <= 1:
        return [clean]
    best_pair: list[str] | None = None
    best_cost = 1e9
    for idx in range(1, len(atoms)):
        l1 = "".join(atoms[:idx]).strip()
        l2 = "".join(atoms[idx:]).strip()
        if not l1 or not l2:
            continue
        if _has_kinsoku_issue(l1, l2):
            continue
        v1, v2 = _visual_len(l1, lang), _visual_len(l2, lang)
        overflow = max(0.0, v1 - max_chars) * 8.0 + max(0.0, v2 - max_chars) * 8.0
        bonus = 0.0
        if l1[-1] in CJK_PUNCT_BREAK_AFTER:
            bonus = -7.0
        elif l2[0] in CJK_OPEN_BREAK_BEFORE:
            bonus = -5.0
        elif l1[-1] in CJK_PARTICLE_BREAK_AFTER:
            bonus = -2.2
        # Penalize breaking inside an open CJK quote or bracket pair
        inside_quote = (
            l1.count("「") > l1.count("」")
            or l1.count("（") > l1.count("）")
            or l1.count("《") > l1.count("》")
        )
        quote_pen = 6.0 if inside_quote else 0.0
        orphan = 5.0 if v2 < 2.5 else 0.0
        cost = abs(v1 - v2) + overflow + bonus + quote_pen + orphan
        if cost < best_cost:
            best_cost = cost
            best_pair = [l1, l2]
    if best_pair:
        return best_pair
    mid = max(1, len(atoms) // 2)
    return ["".join(atoms[:mid]).strip(), "".join(atoms[mid:]).strip()]


def _default_compare_labels(lang: str) -> tuple[str, str]:
    return {
        "zh": ("旧做法", "新方式"),
        "ja": ("従来", "これから"),
        "ko": ("기존", "새로운 방식"),
    }.get(lang, ("BEFORE", "AFTER"))


def _allocate_word_times(
    words: list[str], start: float, end: float, cues: list[Cue]
) -> list[tuple[float, float]]:
    if not words:
        return []
    pool = [w for c in cues for w in c.words if w.end >= start - 0.25 and w.start <= end + 0.25]
    if len(pool) >= len(words):
        matched: list[tuple[float, float]] = []
        cursor = 0
        for target in words:
            norm_t = re.sub(r"[^\w\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]", "", target.lower())
            found = None
            for j in range(cursor, len(pool)):
                norm_p = re.sub(r"[^\w\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]", "", pool[j].text.lower())
                if norm_t and norm_p and (norm_t in norm_p or norm_p in norm_t):
                    found = (max(start, pool[j].start), min(end, pool[j].end))
                    cursor = j + 1
                    break
            if found:
                matched.append(found)
        if len(matched) == len(words):
            return matched
    dur = max(0.2, (end - start) * 0.68)
    step = dur / len(words)
    return [(round(start + i * step, 3), round(min(end, start + (i + 1) * step), 3)) for i in range(len(words))]


def parse_effects_from_brief(data: dict[str, Any], cues: list[Cue], lang: str) -> list[EffectSpec]:
    raw_effects = data.get("effects")
    if not isinstance(raw_effects, list):
        return []
    result: list[EffectSpec] = []
    for idx, item in enumerate(raw_effects, start=1):
        if not isinstance(item, dict):
            raise ValueError("Effect #%d must be an object." % idx)
        etype = str(item.get("type", "")).strip().lower()
        if etype not in EFFECT_TYPES:
            raise ValueError(
                "Unknown effect type '%s' at effect #%d. Supported: %s."
                % (etype, idx, ", ".join(EFFECT_TYPES))
            )
        start = float(item["start"])
        end = float(item["end"])
        text = str(item.get("text", item.get("title", ""))).strip()
        subtext = str(item.get("subtext", "")).strip()
        keyword = str(item.get("keyword", "")).strip()
        raw_words = item.get("words")
        if isinstance(raw_words, list) and raw_words:
            words = [str(w).strip() for w in raw_words if str(w).strip()]
        else:
            words = _split_tokens(text, lang) if text else []
        raw_items = item.get("items")
        items = [str(x).strip() for x in raw_items if str(x).strip()] if isinstance(raw_items, list) else []
        value = str(item.get("value", "")).strip()
        unit = str(item.get("unit", "")).strip()
        label = str(item.get("label", "")).strip()
        left_text = str(item.get("left", item.get("before", ""))).strip()
        right_text = str(item.get("right", item.get("after", ""))).strip()
        lbl_l, lbl_r = _default_compare_labels(lang)
        left_label = str(item.get("left_label", lbl_l)).strip()
        right_label = str(item.get("right_label", lbl_r)).strip()
        ef = EffectSpec(
            index=idx,
            effect_type=etype,
            start=round(start, 3),
            end=round(end, 3),
            text=text,
            subtext=subtext,
            keyword=keyword,
            words=words,
            word_times=_allocate_word_times(words, start, end, cues),
            items=items[:4],
            value=value,
            unit=unit,
            label=label,
            left_text=left_text,
            right_text=right_text,
            left_label=left_label,
            right_label=right_label,
            source="brief",
            raw_meta=dict(item),
        )
        result.append(ef)
    return result


def parse_marked_transcript(script_text: str, cues: list[Cue], lang: str) -> list[EffectSpec]:
    """Parse {{sheet:...}}, {{circle:...}}, {{checklist:...}}, {{number:...}}, {{compare:...}}, {{behind:...}}, **phrase**."""
    effects: list[EffectSpec] = []
    tag_map = {
        "sheet": "marker-sheet",
        "circle": "marker-circle",
        "checklist": "sticky-checklist",
        "number": "number-callout",
        "compare": "paper-compare",
        "behind": "behind-subject",
    }
    lines = [ln.strip() for ln in script_text.splitlines() if ln.strip()]
    cue_cursor = 0

    def find_cue_window(anchor_text: str) -> tuple[float, float]:
        nonlocal cue_cursor
        needle = re.sub(r"[^\w\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]", "", anchor_text.lower())[:10]
        for i in range(cue_cursor, len(cues)):
            hay = re.sub(r"[^\w\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]", "", cues[i].text.lower())
            if needle and needle in hay:
                cue_cursor = min(len(cues) - 1, i + 1)
                return cues[i].start, cues[i].end
        if cue_cursor < len(cues):
            c = cues[cue_cursor]
            cue_cursor = min(len(cues) - 1, cue_cursor + 1)
            return c.start, c.end
        return cues[-1].start, cues[-1].end

    for ln in lines:
        for m in MARK_TAG_RE.finditer(ln):
            kind = tag_map[m.group(1).lower()]
            parts = [p.strip() for p in m.group(2).split("|")]
            st, en = find_cue_window(parts[0])
            idx = len(effects) + 1
            if kind == "marker-sheet":
                ef = EffectSpec(idx, kind, st, en, text=parts[0], subtext=parts[1] if len(parts) > 1 else "", source="marks")
            elif kind == "marker-circle":
                words = _split_tokens(parts[0], lang)
                ef = EffectSpec(
                    idx, kind, st, en, text=parts[0],
                    keyword=parts[1] if len(parts) > 1 else (words[-1] if words else ""),
                    words=words, word_times=_allocate_word_times(words, st, en, cues), source="marks"
                )
            elif kind == "sticky-checklist":
                title = parts[0] if len(parts) > 1 else ("Checklist" if lang == "en" else "要点清单")
                raw_list = parts[1] if len(parts) > 1 else parts[0]
                items = [x.strip() for x in re.split(r"[;；]", raw_list) if x.strip()][:4]
                ef = EffectSpec(idx, kind, st, en, text=title, items=items, source="marks")
            elif kind == "number-callout":
                ef = EffectSpec(
                    idx, kind, st, en, value=parts[0],
                    unit=parts[1] if len(parts) > 1 else "",
                    label=parts[2] if len(parts) > 2 else "", source="marks"
                )
            elif kind == "paper-compare":
                lbl_l, lbl_r = _default_compare_labels(lang)
                ef = EffectSpec(
                    idx, kind, st, en, left_text=parts[0],
                    right_text=parts[1] if len(parts) > 1 else parts[0],
                    left_label=parts[2] if len(parts) > 2 else lbl_l,
                    right_label=parts[3] if len(parts) > 3 else lbl_r, source="marks"
                )
            else:
                ef = EffectSpec(idx, kind, st, en, text=parts[0], subtext=parts[1] if len(parts) > 1 else "", source="marks")
            effects.append(ef)
        if not MARK_TAG_RE.search(ln):
            for bm in BOLD_MARK_RE.finditer(ln):
                phrase = bm.group(1).strip()
                st, en = find_cue_window(phrase)
                words = _split_tokens(phrase, lang)
                effects.append(
                    EffectSpec(
                        index=len(effects) + 1,
                        effect_type="marker-circle",
                        start=st,
                        end=en,
                        text=phrase,
                        keyword=words[-1] if words else phrase,
                        words=words,
                        word_times=_allocate_word_times(words, st, en, cues),
                        source="marks",
                    )
                )
    return effects


def propose_effects(cues: list[Cue], lang: str) -> list[EffectSpec]:
    """Generate a deterministic, non-overlapping marker proposal using only user transcript text."""
    proposals: list[EffectSpec] = []
    if not cues:
        return proposals
    cycle = ["marker-sheet", "marker-circle", "sticky-checklist", "number-callout", "paper-compare", "behind-subject"]
    last_end = -1.0
    for cue in cues:
        if len(proposals) >= 6:
            break
        if cue.start < last_end + 0.3:
            continue
        if cue.end - cue.start < 0.75:
            continue
        clean = cue.text.replace("|", "").strip()
        num_m = NUMBER_RE.search(clean)
        etype = cycle[len(proposals) % len(cycle)]
        if etype == "number-callout" and not num_m:
            etype = "marker-circle"
        idx = len(proposals) + 1
        words = _split_tokens(clean, lang)[:5]
        if etype == "number-callout" and num_m:
            val = num_m.group(1).strip()
            ef = EffectSpec(idx, etype, cue.start, cue.end, value=val, unit="", label=clean[:28], source="proposed")
        elif etype == "sticky-checklist":
            chunks = [p.strip() for p in re.split(r"[,，、;；]", clean) if p.strip()][:3]
            if len(chunks) < 2:
                chunks = words[:3] if len(words) >= 2 else [clean[:24]]
            ef = EffectSpec(idx, etype, cue.start, cue.end, text="Key Steps" if lang == "en" else "核心步骤", items=chunks, source="proposed")
        elif etype == "paper-compare":
            lbl_l, lbl_r = _default_compare_labels(lang)
            mid = max(1, len(words) // 2)
            sep = "" if lang in ("zh", "ja") else " "
            ef = EffectSpec(
                idx, etype, cue.start, cue.end,
                left_text=sep.join(words[:mid]), right_text=sep.join(words[mid:]) or clean,
                left_label=lbl_l, right_label=lbl_r, source="proposed"
            )
        elif etype == "marker-circle":
            ef = EffectSpec(
                idx, etype, cue.start, cue.end, text=clean[:36],
                keyword=words[-1] if words else clean, words=words,
                word_times=_allocate_word_times(words, cue.start, cue.end, cues), source="proposed"
            )
        else:
            ef = EffectSpec(idx, etype, cue.start, cue.end, text=clean[:32], source="proposed")
        proposals.append(ef)
        last_end = cue.end
    return proposals


def write_proposal_files(stage: Path, proposals: list[EffectSpec], lang: str) -> tuple[Path, Path]:
    json_path = stage / "proposed-marks.json"
    md_path = stage / "proposed-marks.md"
    payload = {
        "schema": 1,
        "language": lang,
        "note": "Review, edit, keep, or drop these proposed marker effects, then re-run with --brief proposed-marks.json.",
        "effects": [
            {
                "type": e.effect_type,
                "start": e.start,
                "end": e.end,
                "text": e.text,
                "subtext": e.subtext,
                "keyword": e.keyword,
                "items": e.items,
                "value": e.value,
                "unit": e.unit,
                "label": e.label,
                "left": e.left_text,
                "right": e.right_text,
                "left_label": e.left_label,
                "right_label": e.right_label,
            }
            for e in proposals
        ],
    }
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    lines = [
        "# Proposed Marker Sketch Emphasis Marks",
        "",
        "No emphasis marks were supplied. Review the proposed moments below, edit `proposed-marks.json`, or re-run with `--auto-propose` using the same ``.",
        "",
        "| # | Type | Start (s) | End (s) | Content |",
        "|---|---|---:|---:|---|",
    ]
    for e in proposals:
        if e.effect_type == "sticky-checklist":
            summary = "%s: %s" % (e.text, "; ".join(e.items))
        else:
            summary = e.text or ("%s %s" % (e.value, e.unit)).strip() or ("%s -> %s" % (e.left_text, e.right_text))
        lines.append("| %d | `%s` | %.2f | %.2f | %s |" % (e.index, e.effect_type, e.start, e.end, summary))
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return json_path, md_path


def audit_timeline(
    cues: list[Cue],
    effects: list[EffectSpec],
    lang: str,
    style_spec: dict[str, Any],
    duration: float | None = None,
    fix_overlaps: bool = False,
) -> TimelineAudit:
    errors: list[str] = []
    warnings: list[str] = []
    fixed_overlaps = 0
    limits = style_spec["line_limits"][lang]
    motion = style_spec["motion"]
    min_dur = float(motion.get("min_effect_seconds", 0.70))
    max_dur = float(motion.get("max_effect_seconds", 6.50))
    min_gap = float(motion.get("min_gap_seconds", 0.25))

    if not cues:
        errors.append("Transcript contains zero subtitle cues.")

    max_cps = 0.0
    kinsoku_total = 0
    for i, cue in enumerate(cues):
        if cue.end <= cue.start:
            errors.append("Cue #%d has non-positive duration (%.3fs -> %.3fs)." % (cue.index, cue.start, cue.end))
        if duration is not None and cue.end > duration + 0.15:
            errors.append("Cue #%d ends at %.2fs, exceeding video duration %.2fs." % (cue.index, cue.end, duration))
        if i > 0:
            prev = cues[i - 1]
            overlap = prev.end - cue.start
            if overlap > 0.001:
                if fix_overlaps and overlap <= 0.25:
                    prev.end = round(cue.start, 3)
                    fixed_overlaps += 1
                    warnings.append("Trimmed %.0fms cue overlap between #%d and #%d." % (overlap * 1000, prev.index, cue.index))
                else:
                    errors.append(
                        "Cue #%d (ends %.3fs) overlaps cue #%d (starts %.3fs) by %.0fms."
                        % (prev.index, prev.end, cue.index, cue.start, overlap * 1000)
                    )
        dur = max(0.05, cue.end - cue.start)
        clean_len = len(cue.text.replace("|", "").replace(" ", ""))
        cue.cps = round(clean_len / dur, 2)
        if cue.cps > max_cps:
            max_cps = cue.cps
        if cue.cps > float(limits["max_cps"]):
            warnings.append(
                "Cue #%d reading speed is %.1f chars/s (recommended <= %.0f for %s)."
                % (cue.index, cue.cps, limits["max_cps"], lang)
            )
        cue.lines = wrap_caption_lines(cue.text, lang, int(limits["max_chars_9x16"]), 2)
        kinsoku_total += count_kinsoku_violations(cue.lines)

    ledger = sk_numbers.Ledger()
    sorted_effects = sorted(effects, key=lambda e: (e.start, e.end))
    for i, ef in enumerate(sorted_effects):
        ef.index = i + 1
        if ef.end <= ef.start:
            errors.append("Effect #%d (%s) has invalid times %.3fs -> %.3fs." % (ef.index, ef.effect_type, ef.start, ef.end))
            continue
        dur = ef.end - ef.start
        if dur < 0.40:
            errors.append("Effect #%d (%s) lasts %.2fs (minimum 0.40s)." % (ef.index, ef.effect_type, dur))
        elif dur < min_dur:
            warnings.append("Effect #%d (%s) lasts %.2fs (recommended >= %.2fs)." % (ef.index, ef.effect_type, dur, min_dur))
        if dur > max_dur:
            warnings.append("Effect #%d (%s) lasts %.2fs (recommended <= %.2fs)." % (ef.index, ef.effect_type, dur, max_dur))
        if duration is not None and ef.end > duration + 0.15:
            errors.append(
                "Effect #%d (%s) ends at %.2fs, exceeding video duration %.2fs."
                % (ef.index, ef.effect_type, ef.end, duration)
            )
        if i > 0:
            prev = sorted_effects[i - 1]
            if ef.start < prev.end - 0.001:
                errors.append(
                    "Effect #%d (%s, %.2f-%.2fs) overlaps effect #%d (%s, %.2f-%.2fs)."
                    % (prev.index, prev.effect_type, prev.start, prev.end, ef.index, ef.effect_type, ef.start, ef.end)
                )
            elif ef.start - prev.end < min_gap:
                warnings.append(
                    "Tight gap (%.2fs) between effect #%d and #%d (recommended >= %.2fs)."
                    % (ef.start - prev.end, prev.index, ef.index, min_gap)
                )

        if ef.effect_type == "number-callout":
            if not ef.value:
                errors.append("Effect #%d (number-callout) is missing 'value'." % ef.index)
            else:
                m_num = re.search(r"-?\d+(?:[.,]\d+)?", ef.value)
                if not m_num:
                    errors.append("Effect #%d (number-callout) value '%s' contains no digits." % (ef.index, ef.value))
                else:
                    num_val = float(m_num.group(0).replace(",", ""))
                    ledger.add(ef.value, num_val, "user input verbatim", subject="number_%d" % ef.index)
        elif ef.effect_type == "sticky-checklist":
            if not ef.items:
                errors.append("Effect #%d (sticky-checklist) requires at least 1 item in 'items'." % ef.index)
        elif ef.effect_type == "paper-compare":
            if not ef.left_text or not ef.right_text:
                errors.append("Effect #%d (paper-compare) requires both 'left' and 'right' text." % ef.index)
        else:
            if not ef.text:
                errors.append("Effect #%d (%s) is missing 'text'." % (ef.index, ef.effect_type))

    effects[:] = sorted_effects
    ledger_report = {
        "recorded_metrics": len(ledger.entries),
        "items": ledger.entries,
    }
    return TimelineAudit(
        ok=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        fixed_overlaps=fixed_overlaps,
        cues_count=len(cues),
        effects_count=len(effects),
        language=lang,
        max_cps=max_cps,
        kinsoku_violations=kinsoku_total,
        number_ledger=ledger_report,
    )


def _ass_time(seconds: float) -> str:
    cs = max(0, int(round(seconds * 100)))
    h = cs // 360000
    cs %= 360000
    m = cs // 6000
    cs %= 6000
    s = cs // 100
    rem = cs % 100
    return "%d:%02d:%02d.%02d" % (h, m, s, rem)


def _ass_color(hex_color: str, alpha: int = 0) -> str:
    h = hex_color.lstrip("#")
    r, g, b = h[0:2], h[2:4], h[4:6]
    return "&H%02X%s%s%s" % (alpha, b, g, r)


def write_ass_file(
    path: Path,
    cues: list[Cue],
    canvas_name: str,
    style_spec: dict[str, Any],
    theme: dict[str, Any],
    lang: str,
    font_family: str,
) -> Path:
    canvas = style_spec["canvases"][canvas_name]
    w, h = canvas["width"], canvas["height"]
    cap_box = canvas["caption_box"]
    margin_l = cap_box[0]
    margin_r = w - cap_box[2]
    margin_v = max(24, h - cap_box[3])
    font_size = int(canvas["caption_font_size"])
    limits = style_spec["line_limits"][lang]
    max_chars = int(limits["max_chars_9x16"] if canvas_name == "9x16" else limits["max_chars_16x9"])

    primary = _ass_color(theme["colors"]["ink"], 0)
    secondary = _ass_color(theme["colors"]["accent"], 0)
    outline = _ass_color(theme["colors"]["paper"], 0)
    back = _ass_color(theme["colors"]["paper"], 40)

    header = [
        "[Script Info]",
        "; Generated by Skilland Marker Sketch Emphasis Motion Pack",
        "ScriptType: v4.00+",
        "PlayResX: %d" % w,
        "PlayResY: %d" % h,
        "WrapStyle: 2",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: Default,%s,%d,%s,%s,%s,%s,-1,0,0,0,100,100,0,0,1,3,0,2,%d,%d,%d,1"
        % (font_family, font_size, primary, secondary, outline, back, margin_l, margin_r, margin_v),
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for cue in cues:
        wrapped = wrap_caption_lines(cue.text, lang, max_chars, int(canvas["caption_max_lines"]))
        escaped = "\\N".join(ln.replace("{", "(").replace("}", ")") for ln in wrapped)
        header.append(
            "Dialogue: 0,%s,%s,Default,,0,0,0,,%s"
            % (_ass_time(cue.start), _ass_time(cue.end), escaped)
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(header) + "\n", encoding="utf-8")
    return path


def _effect_summary_text(ef: EffectSpec) -> str:
    if ef.effect_type == "sticky-checklist":
        return "%s (%s)" % (ef.text or "Checklist", "; ".join(ef.items))
    if ef.effect_type == "number-callout":
        return ("%s %s (%s)" % (ef.value, ef.unit, ef.label)).strip()
    if ef.effect_type == "paper-compare":
        return "%s -> %s" % (ef.left_text, ef.right_text)
    return ef.text


def write_timeline_report(
    path: Path,
    audit: TimelineAudit,
    cues: list[Cue],
    effects: list[EffectSpec],
    theme: dict[str, Any],
    green_screen_note: str,
    canvases: list[str],
    style_spec: dict[str, Any],
) -> Path:
    lines = [
        "# Marker Sketch Emphasis Timeline & Line-Break Audit Report",
        "",
        "## Summary",
        "",
        "- **Language:** `%s`" % audit.language,
        "- **Palette / Seed:** `%s` (seed `%s`, accent contrast on paper `%.2f:1`)" % (
            theme["palette_id"], theme["seed"], theme["accent_contrast"]
        ),
        "- **Canvases:** %s" % ", ".join("`%s`" % c for c in canvases),
        "- **Cues / Effects:** %d cues, %d marker emphasis effects" % (audit.cues_count, audit.effects_count),
        "- **Max Reading Speed:** %.1f chars/s (recommended <= %.0f)" % (
            audit.max_cps, style_spec["line_limits"][audit.language]["max_cps"]
        ),
        "- **Kinsoku / Line-Break Violations:** %d" % audit.kinsoku_violations,
        "- **Green-Screen Handling:** %s" % green_screen_note,
        "- **Timeline Status:** %s" % ("PASSED" if audit.ok else "BLOCKED"),
        "",
        "## Marker Emphasis Schedule",
        "",
        "| # | Code | Type | Start (s) | End (s) | Duration (s) | Content |",
        "|---:|---|---|---:|---:|---:|---|",
    ]
    for ef in effects:
        code = style_spec["effects"][ef.effect_type]["code"]
        lines.append(
            "| %d | %s | `%s` | %.2f | %.2f | %.2f | %s |"
            % (ef.index, code, ef.effect_type, ef.start, ef.end, ef.end - ef.start, _effect_summary_text(ef))
        )

    lines += ["", "## Four-Language Caption Line-Break Check", "", "| Cue | Time (s) | CPS | 9:16 Wrapped Lines |", "|---:|---|---:|---|"]
    for cue in cues:
        joined = " / ".join(cue.lines) if cue.lines else cue.text
        lines.append("| %d | %.2f–%.2f | %.1f | %s |" % (cue.index, cue.start, cue.end, cue.cps, joined))

    if audit.warnings or theme.get("notes"):
        lines += ["", "## Notes & Warnings", ""]
        for note in theme.get("notes", []):
            lines.append("- %s" % note)
        for w in audit.warnings:
            lines.append("- %s" % w)
    if audit.errors:
        lines += ["", "## Blocking Errors", ""]
        for err in audit.errors:
            lines.append("- %s" % err)

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def write_storyboard_md(
    path: Path,
    cues: list[Cue],
    effects: list[EffectSpec],
    theme: dict[str, Any],
    canvases: list[str],
    style_spec: dict[str, Any],
) -> Path:
    lines = [
        "# Marker Sketch Emphasis Storyboard",
        "",
        "- **Palette:** `%s` (`%s`), seed `%s`" % (theme["palette_id"], theme["palette_name"], theme["seed"]),
        "- **Canvases:** %s" % ", ".join("`%s`" % c for c in canvases),
        "",
        "| Beat | Time (s) | Code | Effect | Marker Visual | Content |",
        "|---:|---|---|---|---|---|",
    ]
    visual_map = {
        "marker-sheet": "Taped warm dot-grid paper takeover + mint swipe + stick-figure doodle",
        "marker-circle": "Word ribbon + animated oval marker circle around keyword",
        "sticky-checklist": "Tilted taped sticky note + beat-synced marker checkmarks",
        "number-callout": "Sketched index card + verbatim counter + live hand-drawn circle",
        "paper-compare": "Notebook old card + coral cross-out + mint sticky reversal",
        "behind-subject": "Oversized brush headline + mint band (behind green-screen or taped strip)",
    }
    for ef in effects:
        code = style_spec["effects"][ef.effect_type]["code"]
        lines.append(
            "| %d | %.2f–%.2f | %s | `%s` | %s | %s |"
            % (ef.index, ef.start, ef.end, code, ef.effect_type, visual_map.get(ef.effect_type, ""), _effect_summary_text(ef))
        )
    lines += ["", "## Spoken Cues", ""]
    for cue in cues:
        lines.append("- `[%.2fs–%.2fs]` %s" % (cue.start, cue.end, cue.text.replace("|", "")))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path
