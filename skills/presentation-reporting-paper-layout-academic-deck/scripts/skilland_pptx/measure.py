"""Text measurement: character classes, advance widths and line breaking.

Widths are the widest of several candidate faces, so an estimate stays safe when a viewer
substitutes a font: the Latin face the deck names (read from the Skill's bundled file or from
metrics.json) plus the faces with Arial and Calibri metrics (Liberation Sans, Carlito).
Chinese, Japanese and Korean characters, full-width forms and, inside East Asian text, the
East-Asian-ambiguous punctuation count as one em. Only bundled files and built-in tables are
read, never the fonts installed on the computer, so the same input measures the same everywhere.

Line breaking follows the conservative rules the writer can promise in every viewer: Latin and
Korean break at spaces only, Chinese and Japanese between characters except where kinsoku rules
forbid it, numbers stay with the CJK character that follows them.
"""

from __future__ import annotations

import json
import unicodedata
from functools import lru_cache
from pathlib import Path

_METRICS = json.loads(Path(__file__).with_name("metrics.json").read_text(encoding="utf-8"))


def _build_index() -> dict[int, int]:
    index = {}
    position = 0
    for start, end in _METRICS["ranges"]:
        for code in range(start, end + 1):
            index[code] = position
            position += 1
    return index


_INDEX = _build_index()
TABLES: dict[str, dict] = _METRICS["tables"]
TABLE_FOR_FAMILY = {entry["family"].lower(): key for key, entry in TABLES.items()}
FALLBACK_TABLES = ("liberation-sans", "carlito")

EA_LANG_PREFIXES = ("zh", "ja", "ko")

# Kinsoku (JIS X 4051, GB/T 15834 style): characters that may not start or end a line.
NO_LINE_START = frozenset(
    "、。，．,.:;？！?!）〕］｝〉》」』】〙〗〟’”｠»"
    "ゝゞーァィゥェォッャュョヮヵヶぁぃぅぇぉっゃゅょゎゕゖㇰㇱㇲㇳㇴㇵㇶㇷㇸㇹㇺㇻㇼㇽㇾㇿ々〻"
    "‐゠–〜～‼⁇⁈⁉・：；%％‰)]}…‥°℃′″｡｣､･"
)
NO_LINE_END = frozenset("（〔［｛〈《「『【〘〖〝‘“｟«([{￥＄＃")
NO_SPLIT_PAIRS = frozenset(("——", "……", "‥‥", "――"))
# Punctuation that may not start a line; small kana, ー and 々 also may not, but they are letters.
CLOSING_PUNCT = frozenset(ch for ch in NO_LINE_START if unicodedata.category(ch).startswith("P"))
PREFIX_BEFORE_NUMBER = frozenset("第約约每共计計近超逾")


def is_ea_lang(lang: str | None) -> bool:
    return bool(lang) and lang.lower().startswith(EA_LANG_PREFIXES)


def is_hangul(ch: str) -> bool:
    code = ord(ch)
    return 0xAC00 <= code <= 0xD7A3 or 0x1100 <= code <= 0x11FF or 0x3130 <= code <= 0x318F or 0xA960 <= code <= 0xA97F


def is_emoji(ch: str) -> bool:
    code = ord(ch)
    return 0x1F300 <= code <= 0x1FAFF or 0x2600 <= code <= 0x27BF or 0x1F000 <= code <= 0x1F2FF


@lru_cache(maxsize=4096)
def is_wide(ch: str) -> bool:
    """Characters every viewer draws with the East Asian font at one em."""
    if is_hangul(ch):
        return True
    return unicodedata.east_asian_width(ch) in ("W", "F")


@lru_cache(maxsize=4096)
def is_ambiguous(ch: str) -> bool:
    """East-Asian-ambiguous characters (curly quotes, ellipsis, middle dot, degree...)."""
    return unicodedata.east_asian_width(ch) == "A"


def is_cjk_breakable(ch: str) -> bool:
    """Chinese and Japanese characters a line may break between (Hangul behaves like Latin)."""
    return is_wide(ch) and not is_hangul(ch) and not is_emoji(ch)


def uses_ea_font(ch: str, ea_run: bool) -> bool:
    """Whether a viewer draws the character with the run's East Asian typeface."""
    if is_wide(ch) and not is_emoji(ch):
        return True
    return ea_run and is_ambiguous(ch)


def _zero_width(ch: str) -> bool:
    return ch in "\u200b\u200c\u200d\u2060\ufeff" or unicodedata.category(ch) in ("Mn", "Me", "Cf")


class WidthSource:
    """Advance widths of one family, regular and bold, in em."""

    def em(self, ch: str, bold: bool) -> float | None:  # pragma: no cover - interface
        raise NotImplementedError


class TableSource(WidthSource):
    def __init__(self, key: str) -> None:
        self.key = key
        self.table = TABLES[key]

    def em(self, ch: str, bold: bool) -> float | None:
        position = _INDEX.get(ord(ch))
        if position is None:
            return None
        value = self.table["bold" if bold else "regular"][position]
        return None if value is None else value / 1000


class FaceSource(WidthSource):
    """Widths read from bundled font files. A missing bold face is estimated from the regular one."""

    BOLD_GROWTH = 1.06

    def __init__(self, regular, bold=None) -> None:
        self.regular = regular
        self.bold = bold

    def em(self, ch: str, bold: bool) -> float | None:
        if bold and self.bold is not None:
            return self.bold.advance_em(ch)
        value = self.regular.advance_em(ch) if self.regular is not None else None
        if value is not None and bold:
            return value * self.BOLD_GROWTH
        return value


class WidthModel:
    """Widest advance among the candidate sources for each Latin family."""

    UNKNOWN_EM = 0.72  # a narrow character no candidate covers
    EMOJI_EM = 1.3

    def __init__(self, faces: dict | None = None) -> None:
        # faces: family name (lower case) -> FaceSource for bundled files
        self.faces = {k.lower(): v for k, v in (faces or {}).items()}
        self._cache: dict[tuple, float] = {}

    def sources(self, family: str) -> list[WidthSource]:
        family = (family or "").lower()
        out: list[WidthSource] = []
        if family in self.faces:
            out.append(self.faces[family])
        elif family in TABLE_FOR_FAMILY:
            out.append(TableSource(TABLE_FOR_FAMILY[family]))
        for key in FALLBACK_TABLES:
            if not any(isinstance(s, TableSource) and s.key == key for s in out):
                out.append(TableSource(key))
        return out

    def em(self, ch: str, family: str, bold: bool, ea_run: bool) -> float:
        key = (ch, family, bold, ea_run)
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        value = self._em(ch, family, bold, ea_run)
        self._cache[key] = value
        return value

    def _em(self, ch: str, family: str, bold: bool, ea_run: bool) -> float:
        if ch == "\n":
            return 0.0
        if _zero_width(ch):
            return 0.0
        if is_emoji(ch):
            return self.EMOJI_EM
        if uses_ea_font(ch, ea_run):
            return 1.0
        widths = [w for w in (s.em(ch, bold) for s in self.sources(family)) if w is not None]
        if widths:
            return max(widths)
        if is_ambiguous(ch):
            return 1.0
        return self.UNKNOWN_EM

    def width(self, text: str, size: float, family: str, bold: bool = False, ea_run: bool = False) -> float:
        """Width in points of an unbroken string."""
        return sum(self.em(ch, family, bold, ea_run) for ch in text) * size


# --------------------------------------------------------------------------- autospace

# Viewers add a little space where East Asian letters meet Latin letters or digits (LibreOffice's
# "space between Asian and non-Asian text", on by default; PowerPoint and WPS have similar
# options). Measured in LibreOffice 25.x at about a quarter em; counted on every such boundary.
AUTOSPACE_EM = 0.25


def _asian_letter(ch: str) -> bool:
    return is_wide(ch) and not is_emoji(ch) and unicodedata.category(ch).startswith("L")


def _latin_alnum(ch: str) -> bool:
    return ch.isascii() and ch.isalnum() or ("\u00c0" <= ch <= "\u024f")


def natural_break(prev: str, nxt: str, spaced: bool) -> bool:
    """A break between prev and nxt that a reader would not notice: at a space, after closing
    punctuation, before an opening bracket, where East Asian text meets Latin letters or digits, or
    at a Japanese katakana / kanji boundary (KANA_BOUNDARIES). A CJK break elsewhere may split a
    word, as in 总 / 结 or チー / ム. Kinsoku still applies:
    never before closing punctuation or a prolonged sound mark, never between a number and its unit."""
    if spaced or prev == "\n" or not nxt:
        return True
    if nxt in NO_LINE_START or prev in NO_LINE_END or (prev + nxt) in NO_SPLIT_PAIRS:
        return False
    if prev in CLOSING_PUNCT or nxt in NO_LINE_END:
        return True
    if not _break_allowed(prev, nxt):
        return False
    if (_japanese_script(prev), _japanese_script(nxt)) in KANA_BOUNDARIES:
        return True
    return (_asian_letter(prev) and _latin_alnum(nxt)) or (_latin_alnum(prev) and _asian_letter(nxt))


def strong_break(prev: str, nxt: str, spaced: bool) -> bool:
    """Of the natural breaks, the ones a reader expects: at a space, after closing punctuation or
    before an opening bracket (not a script boundary such as サポート / 部)."""
    return spaced or prev == "\n" or not nxt or prev in CLOSING_PUNCT or nxt in NO_LINE_END


def _asian_side(ch: str) -> bool:
    return is_wide(ch) and not is_emoji(ch)


def autospace_pairs(text: str) -> list:
    """Indexes i where a gap is added before text[i]: East Asian text (letters, full-width
    punctuation and symbols such as ＝) meets Latin letters or digits. LibreOffice adds the gap even
    across spaces ("y ＝ ax" gets two), treating a space as part of the Latin side, so spaces between
    the two sides are skipped when looking for the boundary (measured 2026-11-30)."""
    out = []
    prev = None
    for i, ch in enumerate(text):
        if ch == " " or ch == NBSP:
            continue
        if ch == "\n":
            prev = None
            continue
        if prev is not None and ((_asian_side(prev) and _latin_alnum(ch)) or (_latin_alnum(prev) and _asian_side(ch))):
            out.append(i)
        prev = ch
    return out


# --------------------------------------------------------------------------- line breaking


class Glyph:
    """One character of a paragraph with its measured width (points) and its run index."""

    __slots__ = ("ch", "width", "run")

    def __init__(self, ch: str, width: float, run: int) -> None:
        self.ch = ch
        self.width = width
        self.run = run


def add_autospace(glyphs: list, sizes: list) -> None:
    """Widen the glyph after each East Asian / Latin boundary by AUTOSPACE_EM of its run's size.
    sizes[i] is the font size of glyphs[i]. The gap at a line start is counted too (safe side)."""
    text = "".join(g.ch for g in glyphs)
    for i in autospace_pairs(text):
        glyphs[i].width += AUTOSPACE_EM * max(sizes[i], sizes[i - 1])


def can_break(prev: str, ch: str) -> bool:
    """Kinsoku and word rules allow a line break between prev and ch (neither a space)."""
    return _break_allowed(prev, ch)


NBSP = "\u00a0"
SEPARATORS = frozenset("·•|–—")


def bind_spaces(text: str) -> str:
    """Spaces no line should break at, written as no-break spaces so every viewer keeps the pieces
    together (and the layout model with them): a number and the CJK word or Korean unit after it
    ("1 项", "2026 年", "2천만 원"), 第/約… and the number after it, and a separator and the word
    before it ("Studio · Team", so "·" never starts a line)."""
    if " " not in text:
        return text
    out = list(text)
    n = len(out)
    for i in range(1, n - 1):
        if out[i] != " ":
            continue
        a, b = out[i - 1], out[i + 1]
        if b in SEPARATORS and (i + 2 >= n or out[i + 2] == " "):
            out[i] = NBSP
        elif (a.isdigit() or a in "%％" or a in KOREAN_NUMBER_ENDS) and _unit_at(text, i + 1):
            out[i] = NBSP
        elif a in PREFIX_BEFORE_NUMBER and b.isdigit():
            out[i] = NBSP
    return "".join(out)


def _unit_at(text: str, j: int) -> bool:
    ch = text[j]
    if is_hangul(ch):
        k = j
        while k < len(text) and is_hangul(text[k]):
            k += 1
        return k - j == 1 and ch in KOREAN_UNITS
    return is_cjk_breakable(ch) and unicodedata.category(ch).startswith("L")


def _japanese_script(ch: str) -> str:
    o = ord(ch)
    if 0x3041 <= o <= 0x309F:
        return "hiragana"
    if 0x30A1 <= o <= 0x30FA or o == 0x30FC or 0xFF66 <= o <= 0xFF9F:
        return "katakana"
    if 0x4E00 <= o <= 0x9FFF or 0x3400 <= o <= 0x4DBF or 0xF900 <= o <= 0xFAFF or ch == "々":
        return "kanji"
    return ""


# Japanese word boundaries that need no dictionary: a katakana word next to kanji
# ("オンラインショップ|開設", "新入社員研修|オリエンテーション") and a particle before katakana ("の|チーム").
KANA_BOUNDARIES = frozenset((("katakana", "kanji"), ("kanji", "katakana"), ("hiragana", "katakana")))


def _break_allowed(prev: str, ch: str) -> bool:
    """A line may break between prev and ch (neither is a space or newline)."""
    if prev == NBSP or ch == NBSP:
        return False  # a no-break space glues both sides (UAX #14 class GL)
    if ch in NO_LINE_START or prev in NO_LINE_END:
        return False
    if (prev + ch) in NO_SPLIT_PAIRS:
        return False
    prev_cjk, ch_cjk = is_cjk_breakable(prev), is_cjk_breakable(ch)
    if not prev_cjk and not ch_cjk:
        return False  # inside a Latin, digit or Hangul word
    if ch_cjk and (prev.isdigit() or prev in "%.,"):
        return False  # keep a number with the CJK unit after it
    if prev in PREFIX_BEFORE_NUMBER and ch.isdigit():
        return False
    return True


class Token:
    __slots__ = ("start", "end", "width", "space", "newline")

    def __init__(self, start: int, end: int, width: float, space: bool = False, newline: bool = False) -> None:
        self.start = start
        self.end = end
        self.width = width
        self.space = space
        self.newline = newline


def tokenize(glyphs: list[Glyph]) -> list[Token]:
    """Unbreakable pieces: words, single CJK characters (with kinsoku neighbours), spaces."""
    tokens: list[Token] = []
    start = None
    width = 0.0
    for i, g in enumerate(glyphs):
        ch = g.ch
        if ch == "\n" or ch == " " or ch == "\u3000" or ch == "\u200b":
            if start is not None:
                tokens.append(Token(start, i, width))
                start, width = None, 0.0
            if ch == "\n":
                tokens.append(Token(i, i + 1, 0.0, newline=True))
            elif ch == "\u200b":
                tokens.append(Token(i, i + 1, 0.0, space=True))
            else:
                tokens.append(Token(i, i + 1, g.width, space=True))
            continue
        if start is not None and _break_allowed(glyphs[i - 1].ch, ch):
            tokens.append(Token(start, i, width))
            start, width = None, 0.0
        if start is None:
            start = i
        width += g.width
    if start is not None:
        tokens.append(Token(start, len(glyphs), width))
    return _glue_number_units(glyphs, tokens)


# Korean writes a space between a number and its unit ("2천만 원", "41 곳"); a line should not
# break there and leave the unit alone on the next line.
KOREAN_UNITS = frozenset("원명개곳일월년건회배위분초시권대번살세장점층호")
KOREAN_NUMBER_ENDS = frozenset("0123456789십백천만억조")


def _glue_number_units(glyphs: list, tokens: list) -> list:
    out: list = []
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if (tok.space and out and not out[-1].space and not out[-1].newline and i + 1 < len(tokens)
                and not tokens[i + 1].space and not tokens[i + 1].newline):
            prev, nxt = out[-1], tokens[i + 1]
            unit = "".join(g.ch for g in glyphs[nxt.start:nxt.end]).rstrip(".,!?)%")
            if glyphs[prev.end - 1].ch in KOREAN_NUMBER_ENDS and len(unit) == 1 and unit in KOREAN_UNITS:
                out[-1] = Token(prev.start, nxt.end, prev.width + tok.width + nxt.width)
                i += 2
                continue
        out.append(tok)
        i += 1
    return out


class LineSpan:
    """A laid-out line: glyph range [start, end) without trailing spaces, and its width."""

    __slots__ = ("start", "end", "width", "forced", "broke_word")

    def __init__(self, start: int, end: int, width: float, forced: bool = False, broke_word: bool = False) -> None:
        self.start = start
        self.end = end
        self.width = width
        self.forced = forced
        self.broke_word = broke_word


def wrap(glyphs: list[Glyph], max_width: float) -> list[LineSpan]:
    """Greedy line filling. Spaces at a break stay at the end of the line and do not count.
    A word wider than the line is broken between characters (reported as broke_word)."""
    tokens = tokenize(glyphs)
    lines: list[LineSpan] = []
    line_start: int | None = None
    line_end = 0  # end of the last non-space token on the line
    width = 0.0  # width up to line_end
    pending = 0.0  # spaces after line_end
    broke = False

    def emit(forced: bool = False) -> None:
        nonlocal line_start, width, pending, broke
        if line_start is None:
            lines.append(LineSpan(line_end, line_end, 0.0, forced, False))
        else:
            lines.append(LineSpan(line_start, line_end, width, forced, broke))
        line_start, width, pending, broke = None, 0.0, 0.0, False

    for tok in tokens:
        if tok.newline:
            emit(forced=True)
            line_end = tok.end
            continue
        if tok.space:
            if line_start is not None:
                pending += tok.width
            continue
        if line_start is not None and width + pending + tok.width > max_width + 1e-9:
            emit()
        if tok.width > max_width + 1e-9:
            # Break the long word between characters.
            for i in range(tok.start, tok.end):
                g = glyphs[i]
                if line_start is not None and width + pending + g.width > max_width + 1e-9 and line_end > line_start:
                    broke = True
                    emit()
                if line_start is None:
                    line_start = i
                width += pending + g.width
                pending = 0.0
                line_end = i + 1
            broke = True
            continue
        if line_start is None:
            line_start = tok.start
            pending = 0.0
        width += pending + tok.width
        pending = 0.0
        line_end = tok.end
    if line_start is not None or not lines or (lines and lines[-1].forced):
        emit()
    return lines
