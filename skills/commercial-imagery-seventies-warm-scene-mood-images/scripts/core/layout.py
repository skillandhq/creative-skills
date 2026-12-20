"""Canvas geometry: product box (never stretched, never upscaled), text zones, headline fitting."""

from __future__ import annotations

import unicodedata

from .tokens import CANVAS

NO_LINE_START = set("、。，．・：；！？!?,.:;)）」』】〉》”’ゝゞーぁぃぅぇぉっゃゅょァィゥェォッャュョ％%")
NO_LINE_END = set("(（「『【〈《“‘")


SOFT_BREAK_AFTER = set("はのにをがでともへ、。，；：・·的了和与")


def _script(ch: str) -> str:
    code = ord(ch)
    if 0x30A0 <= code <= 0x30FF:
        return "K"
    if 0x3040 <= code <= 0x309F:
        return "H"
    if 0x4E00 <= code <= 0x9FFF:
        return "C"
    return "O"


def char_em(ch: str) -> float:
    """Approximate advance width in em for the rounded display face and its CJK companions."""
    if ch == " ":
        return 0.25
    if ch in "ilI.,:;'!|":
        return 0.31
    if ch in "mwMW":
        return 0.84
    code = ord(ch)
    if code < 0x250:
        if ch.isupper():
            return 0.64
        if ch.isdigit():
            return 0.58
        if ch.isalpha():
            return 0.54
        return 0.42
    if unicodedata.east_asian_width(ch) in ("W", "F"):
        return 1.0
    return 0.62


def text_em(text: str) -> float:
    return sum(char_em(c) for c in text)


def _latin_like(text: str) -> bool:
    return " " in text.strip() and not any(0x3040 <= ord(c) <= 0x9FFF for c in text)


def break_candidates(text: str, lang: str) -> list[tuple[str, str]]:
    """All legal two-line splits. Korean and Latin break at spaces; Chinese and Japanese by kinsoku."""
    text = text.strip()
    out = []
    if lang == "ko" or _latin_like(text):
        for i, ch in enumerate(text):
            if ch == " ":
                a, b = text[:i].strip(), text[i + 1:].strip()
                if a and b:
                    out.append((a, b))
        return out
    for i in range(1, len(text)):
        a, b = text[:i], text[i:]
        if b[0] in NO_LINE_START or a[-1] in NO_LINE_END:
            continue
        # Keep ASCII words and numbers intact inside CJK lines.
        if a[-1].isascii() and b[0].isascii() and a[-1].isalnum() and b[0].isalnum():
            continue
        a, b = a.strip(), b.strip()
        if a and b:
            out.append((a, b))
    preferred = [(a, b) for a, b in out if a[-1] in SOFT_BREAK_AFTER or _script(a[-1]) == "K" != _script(b[0])
                 or (_script(a[-1]) != "K" and _script(b[0]) == "K")]
    if lang == "ja":
        preferred = [(a, b) for a, b in preferred if not (_script(a[-1]) == "K" and _script(b[0]) == "K")]
    return preferred or out


def fit_headline(text: str, lang: str, zone_w: float, max_size: float, min_size: float, max_lines: int):
    """Return (lines, font_size) or None when the headline cannot fit above the minimum size."""
    text = text.replace("\r", "").strip()
    manual = [seg.strip() for seg in text.split("\n") if seg.strip()]
    safety = 1.07
    options = []
    if len(manual) > 1:
        if len(manual) > max_lines:
            return None
        options.append(manual)
    else:
        single = manual[0] if manual else ""
        options.append([single])
        splits = break_candidates(single, lang)
        if splits:
            best = min(splits, key=lambda ab: (max(text_em(ab[0]), text_em(ab[1])), text_em(ab[0])))
            options.append([best[0], best[1]])
            if max_lines >= 3:
                rest = break_candidates(best[1], lang) if text_em(best[1]) >= text_em(best[0]) else []
                first = break_candidates(best[0], lang) if not rest else []
                if rest:
                    b2 = min(rest, key=lambda ab: max(text_em(ab[0]), text_em(ab[1])))
                    options.append([best[0], b2[0], b2[1]])
                elif first:
                    b2 = min(first, key=lambda ab: max(text_em(ab[0]), text_em(ab[1])))
                    options.append([b2[0], b2[1], best[1]])
    chosen = None
    for lines in options:
        widest = max(text_em(line) for line in lines) or 0.5
        size = min(max_size, zone_w / (widest * safety))
        # Prefer the fewest lines that reach a comfortable size.
        if chosen is None or size > chosen[1] * 1.12:
            chosen = (lines, size)
    if chosen is None or chosen[1] < min_size:
        return None
    return chosen[0], int(chosen[1])


def geometry(ratio: str, product: dict, copy_on: bool) -> dict:
    """Shared anchors for one canvas. All values are integer pixels."""
    w, h = CANVAS[ratio]
    u = min(w, h) / 100.0
    wide = ratio == "16x9"
    floor = int(round(h * 0.80))
    cutout = bool(product.get("alpha"))
    if wide:
        margin = int(round(7 * u))
        cx = int(round(w * (0.69 if copy_on else 0.5)))
        text_x0, text_x1 = margin, int(round(w * 0.44))
        top = int(round(5 * u))
        max_w, max_h = w * 0.34, h * 0.52
        side_limit = (cx - text_x1 - 2 * u) if copy_on else w * 0.46
    else:
        margin = int(round(6 * u))
        cx = w // 2
        text_x0, text_x1 = margin, w - margin
        zone = {"1x1": 0.285, "4x5": 0.25, "3x4": 0.25}[ratio]
        top = int(round(h * zone)) if copy_on else int(round(8 * u))
        max_w = w * 0.54
        max_h = min(h * (({"1x1": 0.39}.get(ratio, 0.47)) if copy_on else 0.54), floor + 3.5 * u - (top + 7 * u))
        side_limit = w * 0.47
    nat_w, nat_h = int(product["w"]), int(product["h"])
    border = 0 if cutout else int(round(1.5 * u))
    base = int(round(floor + 3.5 * u)) if cutout else int(round(floor - 5 * u))
    if not cutout:
        max_h = min(max_h, base - (top + 5 * u))
    avail_w, avail_h = max_w - 2 * border, max_h - 2 * border
    scale = min(avail_w / nat_w, avail_h / nat_h, 1.0)
    pw, ph = max(1, int(round(nat_w * scale))), max(1, int(round(nat_h * scale)))
    px = int(round(cx - pw / 2.0))
    py = base - border - ph
    return {
        "ratio": ratio, "w": w, "h": h, "u": u, "wide": wide, "margin": margin, "floor": floor,
        "cx": cx, "top": top, "text_x0": text_x0, "text_x1": text_x1, "side_limit": int(side_limit),
        "cutout": cutout, "border": border, "base": base,
        "px": px, "py": py, "pw": pw, "ph": ph, "scale": scale,
        "fill": max(pw / avail_w, ph / avail_h),
        "nat_w": nat_w, "nat_h": nat_h,
    }
