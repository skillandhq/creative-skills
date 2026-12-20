"""Text measurement, beat chunking and four-language line breaking (pure, deterministic)."""

from __future__ import annotations

import html
import re
import unicodedata

from .tokens import (
    CJK_BOX,
    DISPLAY_ADV,
    FALLBACK_ADV,
    HANGUL_ADV,
    LABEL_ADV,
    LATIN_BOX,
    WIDE_ADV,
)

NO_LINE_START = set("、。，．,.！？!?：；:;）」』】〉》〕］｝)]}ー々ゝゞっゃゅょァィゥェォッャュョ%％°")
NO_LINE_END = set("（「『【〈《〔［｛([{$¥€£₩＄￥")
SPLIT_MARKS = re.compile(r"\s*[|｜/／]\s*")
RUN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9.,+\-%'’&]*")
UNSAFE_RE = re.compile(r"[<>{}\\`]|\bon[a-z]+\s*=|javascript\s*:|url\s*\(|@import|data\s*:|\b(?:src|href|xmlns)\s*=", re.I)
CONTROL_RE = re.compile(r"[\u0000-\u0008\u000b-\u001f\u007f\u200b-\u200f\u2028-\u202e\u2060-\u2064\ufeff]")


def clean(value: object) -> str:
    text = unicodedata.normalize("NFC", str(value if value is not None else ""))
    text = CONTROL_RE.sub("", text).replace("\t", " ").replace("\r", " ").replace("\n", " ")
    return re.sub(r" {2,}", " ", text).strip()


def unsafe(text: str) -> bool:
    return bool(UNSAFE_RE.search(text))


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def is_wide(ch: str) -> bool:
    code = ord(ch)
    return (0x2E80 <= code <= 0x9FFF or 0x3000 <= code <= 0x30FF or 0xF900 <= code <= 0xFAFF
            or 0xFF00 <= code <= 0xFF60 or 0xFFE0 <= code <= 0xFFE6)


def is_hangul(ch: str) -> bool:
    code = ord(ch)
    return 0xAC00 <= code <= 0xD7AF or 0x1100 <= code <= 0x11FF or 0x3130 <= code <= 0x318F


def has_cjk(text: str) -> bool:
    return any(is_wide(ch) or is_hangul(ch) for ch in text)


def width_em(text: str, face: str = "display", spacing: float = 0.0, adjust: float = 1.0) -> float:
    """Advance width in em. `adjust` scales Latin advances when the shell reports a substitute face."""
    table = DISPLAY_ADV if face == "display" else LABEL_ADV
    total = 0.0
    for ch in text:
        if is_wide(ch):
            total += WIDE_ADV
        elif is_hangul(ch):
            total += HANGUL_ADV
        elif ch in table:
            total += table[ch] * adjust
        else:
            total += FALLBACK_ADV * adjust
        total += spacing
    return total


def glyph_box(text: str) -> dict:
    return CJK_BOX if has_cjk(text) else LATIN_BOX


def display_text(text: str, lang: str) -> str:
    return text.upper() if lang == "en" or not has_cjk(text) else text


def _tokens(text: str) -> list[str]:
    """Unbreakable units: Latin or digit runs stay whole, CJK characters stand alone, kinsoku merges."""
    units: list[str] = []
    pos = 0
    while pos < len(text):
        ch = text[pos]
        match = RUN_RE.match(text, pos)
        if match:
            units.append(match.group(0))
            pos = match.end()
        elif ch == " ":
            if units and not units[-1].endswith(" "):
                units[-1] += " "
            pos += 1
        else:
            units.append(ch)
            pos += 1
    merged: list[str] = []
    for unit in units:
        head = unit.strip()[:1]
        if merged and (head in NO_LINE_START or merged[-1].strip()[-1:] in NO_LINE_END):
            merged[-1] += unit
        else:
            merged.append(unit)
    return merged


def chunk_beats(text: str, lang: str, max_chunks: int) -> list[str]:
    """Split a headline into beat chunks. Explicit `|` or `/` marks win; otherwise words or balanced CJK runs."""
    text = clean(text)
    if not text:
        return []
    if SPLIT_MARKS.search(text):
        parts = [part.strip() for part in SPLIT_MARKS.split(text) if part.strip()]
    elif lang in ("zh", "ja") and has_cjk(text) and " " not in text:
        units = _tokens(text)
        total = sum(width_em(unit) for unit in units)
        want = 1 if total <= 4.2 else (2 if total <= 9.0 else 3)
        want = max(1, min(want, max_chunks, len(units)))
        parts, current, acc = [], "", 0.0
        target = total / want
        for index, unit in enumerate(units):
            current += unit
            acc += width_em(unit)
            left = len(units) - index - 1
            if len(parts) < want - 1 and left >= (want - 1 - len(parts)) and acc >= target * 0.93:
                parts.append(current.strip())
                current, acc = "", 0.0
        if current.strip():
            parts.append(current.strip())
    else:
        parts = [part for part in text.split(" ") if part]
    while len(parts) > max_chunks:
        best = min(range(len(parts) - 1), key=lambda i: (width_em(parts[i]) + width_em(parts[i + 1]), i))
        joiner = "" if (lang in ("zh", "ja") and has_cjk(parts[best] + parts[best + 1])) else " "
        parts[best:best + 2] = [parts[best] + joiner + parts[best + 1]]
    return parts


def halve(text: str) -> list[str]:
    """Split one unspaced CJK chunk into two balanced lines without breaking runs or kinsoku pairs."""
    units = _tokens(text)
    if len(units) < 2:
        return [text]
    total = sum(width_em(unit) for unit in units)
    best, best_gap, acc = 1, total, 0.0
    for index in range(1, len(units)):
        acc += width_em(units[index - 1])
        if abs(total - 2 * acc) < best_gap:
            best, best_gap = index, abs(total - 2 * acc)
    return ["".join(units[:best]).strip(), "".join(units[best:]).strip()]


def wrap_label(text: str, size: float, max_width: float, max_lines: int, adjust: float = 1.0,
               spacing: float = 0.0) -> list[str] | None:
    """Greedy label wrap with kinsoku; returns None when the text needs more than `max_lines`."""
    text = clean(text)
    if not text:
        return []
    lines: list[str] = []
    current = ""
    for unit in _tokens(text):
        trial = current + unit
        if current and width_em(trial.rstrip(), "label", spacing, adjust) * size > max_width:
            lines.append(current.rstrip())
            current = unit.lstrip()
        else:
            current = trial
    if current.strip():
        lines.append(current.rstrip())
    if len(lines) == 2 and max_lines >= 2:
        total = width_em(text, "label", spacing, adjust) * size
        balanced = wrap_label(text, size, min(max_width, total * 0.56), 2, adjust, spacing) if total * 0.56 < max_width else None
        if balanced and len(balanced) == 2:
            lines = balanced
    if len(lines) > max_lines:
        return None
    if any(width_em(line, "label", spacing, adjust) * size > max_width for line in lines):
        return None
    return lines


def reading_units(text: str) -> float:
    """Seconds a viewer needs: about 7 CJK characters or 3.8 Latin words per second."""
    wide = sum(1 for ch in text if is_wide(ch) or is_hangul(ch))
    words = len(re.findall(r"[A-Za-z0-9]+", text))
    return wide / 9.0 + words / 3.8
