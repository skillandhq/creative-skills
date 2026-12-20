"""Width estimation, title sizing and four-language line-break rules (no font files needed)."""

from __future__ import annotations

import html
import re
import unicodedata

# Characters that must not start a line (closing punctuation) - a chunk never begins with one.
_CLOSERS = "，。、：；！？）】」』》〉’”,.:;!?)]}%"
_BREAK_AFTER = "，。、：；！？—–·・|｜/／：:"


def esc(text) -> str:
    return html.escape(str(text if text is not None else ""), quote=True)


def is_wide(ch: str) -> bool:
    if unicodedata.east_asian_width(ch) in ("W", "F"):
        return True
    code = ord(ch)
    return 0x1100 <= code <= 0x11FF or 0xAC00 <= code <= 0xD7AF


def units(text: str, bold: bool = True) -> float:
    """Approximate advance width in em for a grotesk or serif display face."""
    total = 0.0
    for ch in str(text):
        if is_wide(ch):
            total += 1.0
        elif ch == " ":
            total += 0.27
        elif ch.isupper():
            total += 0.68 if bold else 0.64
        elif ch.isdigit():
            total += 0.58
        elif ch in "ilj.,:;'|!":
            total += 0.29
        elif ch in "mw":
            total += 0.86
        elif ch in "-–·":
            total += 0.42
        else:
            total += 0.56 if bold else 0.52
    return total


def longest_word_units(text: str) -> float:
    words = [w for w in re.split(r"\s+", str(text)) if w]
    widest = 0.0
    for word in words:
        if any(is_wide(ch) for ch in word):
            continue
        widest = max(widest, units(word))
    return widest


def fit_size(text: str, box_em: float, max_lines: int, largest: float, smallest: float) -> float:
    """Largest size (em of the card unit) at which `text` fits `max_lines` lines of `box_em` width."""
    total = max(units(text), 0.1)
    word = longest_word_units(text)
    size = largest
    while size > smallest:
        per_line = box_em / size
        # 0.86: ragged-right lines never fill completely.
        if total <= per_line * max_lines * 0.86 and word <= per_line:
            break
        size -= 0.25
    return round(max(size, smallest), 2)


def _cjk_chunks(text: str) -> list:
    """Split CJK copy into phrase chunks: after punctuation, at spaces and at script changes."""
    chunks = []
    current = ""
    previous_wide = None
    for ch in text:
        if ch == " ":
            if current:
                chunks.append(current)
            chunks.append(" ")
            current = ""
            previous_wide = None
            continue
        wide = is_wide(ch)
        punctuation = ch in _CLOSERS or ch in _BREAK_AFTER
        if current and previous_wide is not None and wide != previous_wide and not punctuation:
            chunks.append(current)
            current = ""
        current += ch
        if ch in _BREAK_AFTER:
            chunks.append(current)
            current = ""
            previous_wide = None
        elif not punctuation:
            previous_wide = wide
    if current:
        chunks.append(current)
    # Keep runs of Latin words ("Agent Skill") together as one phrase.
    merged = []
    for chunk in chunks:
        if (len(merged) >= 2 and merged[-1] == " " and chunk != " " and not any(is_wide(c) for c in chunk)
                and not any(is_wide(c) for c in merged[-2]) and merged[-2] != " "):
            merged.pop()
            merged[-1] = merged[-1] + " " + chunk
        else:
            merged.append(chunk)
    return merged


def title_markup(text: str, lang: str, keep_em: float = 9.0) -> str:
    """Escaped title markup. Manual line breaks are kept; CJK phrases stay together when short."""
    lines = [part.strip() for part in re.split(r"\r?\n", str(text)) if part.strip()]
    rendered = []
    for line in lines:
        if lang in ("zh", "ja"):
            parts = []
            for chunk in _cjk_chunks(line):
                if chunk == " ":
                    parts.append(" ")
                elif units(chunk) <= keep_em and len(chunk) > 1:
                    parts.append('<span class="nb">%s</span>' % esc(chunk))
                else:
                    parts.append(esc(chunk))
            rendered.append("".join(parts))
        else:
            rendered.append(esc(line))
    return "<br>".join(rendered)


def plain_title(text: str) -> str:
    return " ".join(part.strip() for part in re.split(r"\r?\n", str(text)) if part.strip())


def initials(name: str) -> str:
    words = [w for w in re.split(r"[\s·・]+", str(name).strip()) if w]
    if not words:
        return "?"
    if any(is_wide(ch) for ch in words[0]):
        return words[0][:1]
    if len(words) == 1:
        return words[0][:1].upper()
    return (words[0][:1] + words[-1][:1]).upper()
