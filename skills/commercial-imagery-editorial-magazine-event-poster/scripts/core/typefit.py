"""Headline line-breaking and size planning without font files (IMG-172).

Advance widths are estimated per character class for a high-contrast display serif, so the
plan is deterministic and needs no local fonts. The local renderer only shrinks a headline
when real metrics exceed the plan.
"""

from __future__ import annotations

import unicodedata

NARROW = set("iljI.,:;'!|()[]")
SEMI = set("ftr-\u2013\u00b7\"")
WIDE = set("mwMW@%&")
BREAK_AFTER = set("\u00b7\u30fb\uff1a:\u2014\u2013\u3001\uff0c,\u3000 ")


def is_wide(ch: str) -> bool:
    return unicodedata.east_asian_width(ch) in ("W", "F")


def has_cjk(text: str) -> bool:
    return any(is_wide(ch) for ch in text)


def char_em(ch: str) -> float:
    if is_wide(ch):
        return 1.0
    if ch == " ":
        return 0.24
    if ch in NARROW:
        return 0.3
    if ch in SEMI:
        return 0.38
    if ch in WIDE:
        return 0.84
    if ch.isdigit():
        return 0.55
    if ch.isupper():
        return 0.7
    return 0.52


def text_em(text: str) -> float:
    return sum(char_em(ch) for ch in text)


def _split_words(words: list, parts: int) -> list:
    """Split `words` into `parts` consecutive lines minimising the widest line."""
    if parts <= 1 or len(words) <= 1:
        return [" ".join(words)]
    best, best_cost = None, None
    count = len(words)
    if parts == 2:
        for cut in range(1, count):
            lines = [" ".join(words[:cut]), " ".join(words[cut:])]
            cost = max(text_em(x) for x in lines)
            if best_cost is None or cost < best_cost:
                best, best_cost = lines, cost
        return best
    for a in range(1, count - 1):
        for b in range(a + 1, count):
            lines = [" ".join(words[:a]), " ".join(words[a:b]), " ".join(words[b:])]
            cost = max(text_em(x) for x in lines)
            if best_cost is None or cost < best_cost:
                best, best_cost = lines, cost
    return best or [" ".join(words)]


def _split_cjk(text: str, parts: int) -> list:
    if parts <= 1:
        return [text]
    target = len(text) / float(parts)
    lines, rest = [], text
    for remaining in range(parts, 1, -1):
        cut = max(1, min(len(rest) - (remaining - 1), int(round(target))))
        for delta in (0, 1, -1):
            probe = cut + delta
            if 1 <= probe < len(rest) and rest[probe - 1] in BREAK_AFTER:
                cut = probe
                break
        lines.append(rest[:cut].strip())
        rest = rest[cut:].strip()
    lines.append(rest)
    return [x for x in lines if x]


def title_lines(title: str, manual: list) -> list:
    if manual:
        return manual[:3]
    words = title.split(" ")
    total = text_em(title)
    if has_cjk(title) and len(words) < 2:
        count = len(title)
        return _split_cjk(title, 1 if count <= 4 else (2 if count <= 12 else 3))
    if len(words) == 1 or total <= 2.4:
        return [title]
    return _split_words(words, 2 if total <= 9.5 or len(words) == 2 else 3)


def plan_title(lines: list, geo: dict, cjk: bool) -> dict:
    """Size, indent and leading for a headline that crosses the photo edge."""
    leading = 1.04 if cjk else 0.88
    zone_h = geo["title_y1"] - geo["title_y0"]
    avail = geo["w"] - geo["m"] - geo["title_right"]
    widest = max(text_em(x) for x in lines) or 1.0
    ceiling = geo["title_max"] * (1.3 if len(lines) == 1 else 1.0)
    size = min(zone_h / (len(lines) * leading), avail / widest, ceiling)
    size = max(geo["title_min"], int(size))
    indent = 0
    if len(lines) >= 2:
        last = text_em(lines[-1]) * size
        wanted = geo["photo_x"] - geo["m"] - 0.34 * last
        room = avail - last
        indent = int(max(0, min(wanted, room, 1.25 * size)))
    return {"size": size, "indent": indent, "leading": leading, "widest_em": round(widest, 3)}


def bucket(text: str, steps: tuple) -> float:
    """Pick a scale factor from (limit_units, factor) steps by estimated length."""
    length = sum(2 if is_wide(ch) else 1 for ch in text)
    for limit, factor in steps:
        if length <= limit:
            return factor
    return steps[-1][1]
