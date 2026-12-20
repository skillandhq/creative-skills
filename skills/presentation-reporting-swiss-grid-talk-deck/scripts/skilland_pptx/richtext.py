"""Rich text and the text part of the layout model.

A TextFrame holds paragraphs of runs and a TypeSpec (size, minimum size, line pitch factor,
fonts). fit() chooses the largest size whose lines fit the box with the safety margins, laying
out every line (position, width, pieces of runs). The PPTX writer stores the chosen sizes and
the exact line pitch; the HTML preview draws the same lines; the checker re-measures the file
with the same rules.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field, replace

from .measure import (
    NO_LINE_END,
    NO_LINE_START,
    Glyph,
    WidthModel,
    add_autospace,
    bind_spaces,
    can_break,
    is_cjk_breakable,
    is_ea_lang,
    natural_break,
    strong_break,
    tokenize,
    wrap,
)
from .units import round_half
from .xmlw import clean

# Safety margins: lines wrap at this share of the available width, and the text block may use
# this share of the box height. They absorb wider substitute fonts and viewer rounding.
WIDTH_SAFETY = 0.95
HEIGHT_FILL = 0.92


class FitError(ValueError):
    """Text that does not fit even at its minimum size and cannot move to another slide."""

    def __init__(self, message: str, *, where: str = "", text: str = "", needed: float = 0.0, available: float = 0.0):
        super().__init__(message)
        self.where = where
        self.text = text
        self.needed = needed
        self.available = available


@dataclass
class Run:
    text: str
    lang: str | None = None
    bold: bool | None = None
    italic: bool = False
    underline: bool = False
    color: str | None = None
    scale: float = 1.0
    link: str | None = None
    family: str | None = None  # Latin family override


@dataclass
class Paragraph:
    runs: list
    level: int = 0
    bullet: str | None = None  # None, a bullet character such as "•", or "number"
    align: str | None = None  # l, ctr, r
    scale: float = 1.0
    space_before: float | None = None  # em of the paragraph size; None uses the TypeSpec
    line_factor: float | None = None
    lang: str | None = None
    bullet_color: str | None = None

    @property
    def text(self) -> str:
        return "".join(r.text for r in self.runs)


def para(text_or_runs, **kwargs) -> Paragraph:
    """Paragraph from a string or a list of runs/strings."""
    if isinstance(text_or_runs, Paragraph):
        return replace(text_or_runs, **kwargs) if kwargs else text_or_runs
    if isinstance(text_or_runs, str):
        runs = [Run(text_or_runs)]
    else:
        runs = [r if isinstance(r, Run) else Run(str(r)) for r in text_or_runs]
    return Paragraph(runs, **kwargs)


@dataclass
class TypeSpec:
    """Concrete text formatting for one role (title, body, caption...)."""

    size: float
    min_size: float
    line_factor: float = 1.25
    bold: bool = False
    color: str = "1F2937"
    family: str = "Noto Sans"
    align: str = "l"
    space_before: float = 0.0  # em, between paragraphs
    indent: float = 1.1  # em per bullet level
    max_lines: int | None = None
    bullet_color: str | None = None
    step: float = 1.0
    balance: bool = False  # headings: even out a short last line (TextFrame.balance)
    orphans: bool = False  # body text: no CJK last line of one or two characters (TextFrame.avoid_orphans)

    def scaled(self, **kwargs) -> "TypeSpec":
        return replace(self, **kwargs)


@dataclass
class TextContext:
    """What text measurement needs from the deck."""

    model: WidthModel
    lang: str = "en-US"
    ea_fonts: dict = field(default_factory=dict)  # language tag -> East Asian family
    default_ea: str = "Noto Sans SC"

    def ea_family(self, lang: str | None) -> str:
        lang = lang or self.lang
        if lang in self.ea_fonts:
            return self.ea_fonts[lang]
        prefix = lang.split("-")[0] if lang else ""
        for key, family in self.ea_fonts.items():
            if key.split("-")[0] == prefix:
                return family
        return self.ea_fonts.get(self.lang, self.default_ea)


@dataclass
class Segment:
    """A piece of one run on one line, with everything needed to draw it."""

    text: str
    run: int
    size: float
    bold: bool
    italic: bool
    underline: bool
    color: str
    link: str | None
    lang: str
    latin: str
    ea: str


@dataclass
class LaidLine:
    para: int
    index: int  # line number inside the paragraph
    y: float  # top of the line box, from the top of the text area (points)
    pitch: float
    x: float  # left edge of the text, from the left of the text area
    width: float  # measured width
    avail: float  # width the line could use
    align: str
    segments: list
    bullet: str | None = None
    bullet_x: float = 0.0
    bullet_size: float = 0.0
    bullet_color: str | None = None
    broke_word: bool = False
    natural_end: bool = True  # the break after this line is at a space, punctuation or script change
    strong_end: bool = True  # ... and at a space or punctuation (measure.strong_break)

    @property
    def text(self) -> str:
        return "".join(s.text for s in self.segments)


@dataclass
class TextLayout:
    size: float
    lines: list
    height: float  # used height of the text block
    inner_w: float
    inner_h: float
    fits: bool
    para_sizes: list
    para_pitches: list
    para_space: list
    para_margins: list  # (marL, indent) in points
    shrunk: bool = False
    problems: list = field(default_factory=list)

    @property
    def fill(self) -> float:
        return self.height / self.inner_h if self.inner_h > 0 else 9.99

    @property
    def width_fill(self) -> float:
        if not self.lines:
            return 0.0
        return max((ln.width / ln.avail) if ln.avail > 0 else 9.99 for ln in self.lines)

    def line_count(self, para: int | None = None) -> int:
        return sum(1 for ln in self.lines if para is None or ln.para == para)


def _normalized(p: Paragraph) -> Paragraph:
    """Line breaks as \\n (Windows \\r\\n and lone \\r would come back as extra lines when the file
    is read), tabs as spaces, characters XML cannot store removed, and spaces no line should break
    at made no-break spaces (measure.bind_spaces), before anything is measured."""
    runs = []
    changed = False
    for r in p.runs:
        text = bind_spaces(clean(r.text.replace("\r\n", "\n").replace("\r", "\n")))
        if text != r.text:
            changed = True
            r = replace(r, text=text)
        runs.append(r)
    return replace(p, runs=runs) if changed else p


@dataclass
class Insets:
    left: float = 7.2
    top: float = 3.6
    right: float = 7.2
    bottom: float = 3.6


class TextFrame:
    """Paragraphs to place in a box, with how they may shrink."""

    def __init__(
        self,
        paragraphs,
        spec: TypeSpec,
        *,
        insets: Insets | None = None,
        anchor: str = "t",
        name: str = "",
    ) -> None:
        self.paragraphs = [_normalized(para(p)) for p in (paragraphs if isinstance(paragraphs, list) else [paragraphs])]
        self.spec = spec
        self.insets = insets or Insets()
        self.anchor = anchor
        self.name = name
        self.layout: TextLayout | None = None
        self.auto_height = False  # the box was sized to this text (layout reports leave it out of "fullest")

    @property
    def text(self) -> str:
        return "\n".join(p.text for p in self.paragraphs)

    # ----------------------------------------------------------------- layout

    def para_size(self, p: Paragraph, size: float) -> float:
        return round_half(size * p.scale)

    def run_size(self, p: Paragraph, r: Run, size: float) -> float:
        return round_half(size * p.scale * r.scale)

    def lay_out(self, width: float, height: float, size: float, ctx: TextContext) -> TextLayout:
        spec = self.spec
        inner_w = max(0.0, width - self.insets.left - self.insets.right)
        inner_h = max(0.0, height - self.insets.top - self.insets.bottom)
        lines: list[LaidLine] = []
        y = 0.0
        problems: list[str] = []
        para_sizes, pitches, spaces, margins = [], [], [], []
        for pi, p in enumerate(self.paragraphs):
            psize = self.para_size(p, size)
            factor = p.line_factor or spec.line_factor
            pitch = round_half(psize * factor)
            space = 0.0
            if pi > 0:
                em = spec.space_before if p.space_before is None else p.space_before
                space = round_half(psize * em)
            indent_unit = round_half(psize * spec.indent)
            if p.bullet:
                mar_l = indent_unit * (p.level + 1)
                hang = -indent_unit
            else:
                mar_l = indent_unit * p.level
                hang = 0.0
            para_sizes.append(psize)
            pitches.append(pitch)
            spaces.append(space)
            margins.append((mar_l, hang))
            y += space
            avail = max(1.0, inner_w - mar_l)
            lang = p.lang or ctx.lang
            glyphs = self._glyphs(p, size, ctx)
            spans = wrap(glyphs, avail * WIDTH_SAFETY)
            align = p.align or spec.align
            for li, span in enumerate(spans):
                segs = self._segments(p, glyphs, span.start, span.end, size, ctx, lang)
                if span.broke_word:
                    problems.append(f"paragraph {pi + 1}: a word is longer than the line and was broken")
                natural = strong = True
                if li + 1 < len(spans) and span.end > span.start:
                    nxt = spans[li + 1].start
                    pair = (glyphs[span.end - 1].ch, glyphs[nxt].ch if nxt < len(glyphs) else "", nxt > span.end)
                    natural = span.forced or natural_break(*pair)
                    strong = span.forced or (natural and strong_break(*pair))
                x = mar_l
                lines.append(
                    LaidLine(
                        para=pi,
                        index=li,
                        y=y,
                        pitch=pitch,
                        x=x,
                        width=span.width,
                        avail=avail,
                        align=align,
                        segments=segs,
                        bullet=(p.bullet if li == 0 and p.bullet else None),
                        bullet_x=mar_l + hang,
                        bullet_size=psize,
                        bullet_color=p.bullet_color or spec.bullet_color,
                        broke_word=span.broke_word,
                        natural_end=natural,
                        strong_end=strong,
                    )
                )
                y += pitch
        fits = y <= inner_h * HEIGHT_FILL + 1e-6
        if spec.max_lines is not None:
            for pi in range(len(self.paragraphs)):
                n = sum(1 for ln in lines if ln.para == pi)
                if n > spec.max_lines:
                    fits = False
                    problems.append(f"paragraph {pi + 1}: {n} lines, at most {spec.max_lines}")
        if any(ln.broke_word for ln in lines):
            fits = False
        return TextLayout(
            size=size,
            lines=lines,
            height=y,
            inner_w=inner_w,
            inner_h=inner_h,
            fits=fits,
            para_sizes=para_sizes,
            para_pitches=pitches,
            para_space=spaces,
            para_margins=margins,
            problems=problems,
        )

    def _glyphs(self, p: Paragraph, size: float, ctx: TextContext) -> list:
        spec = self.spec
        lang = p.lang or ctx.lang
        glyphs: list[Glyph] = []
        sizes: list[float] = []
        for ri, r in enumerate(p.runs):
            ea_run = is_ea_lang(r.lang or lang)
            bold = spec.bold if r.bold is None else r.bold
            family = r.family or spec.family
            rsize = self.run_size(p, r, size)
            for ch in r.text:
                glyphs.append(Glyph(ch, ctx.model.em(ch, family, bold, ea_run) * rsize, ri))
                sizes.append(rsize)
        add_autospace(glyphs, sizes)
        return glyphs

    def longest_word(self, size: float, ctx: TextContext) -> float:
        """Width of the widest piece that cannot be broken (a word, a number with its unit)."""
        widths = [tok.width for p in self.paragraphs for tok in tokenize(self._glyphs(p, size, ctx))
                  if not tok.space and not tok.newline]
        return max(widths, default=0.0)

    def _segments(self, p: Paragraph, glyphs, start: int, end: int, size: float, ctx: TextContext, lang: str) -> list:
        segs: list[Segment] = []
        spec = self.spec
        i = start
        while i < end:
            ri = glyphs[i].run
            j = i
            while j < end and glyphs[j].run == ri:
                j += 1
            r = p.runs[ri]
            rlang = r.lang or lang
            text = "".join(g.ch for g in glyphs[i:j]).replace("\n", "")
            segs.append(
                Segment(
                    text=text,
                    run=ri,
                    size=self.run_size(p, r, size),
                    bold=spec.bold if r.bold is None else r.bold,
                    italic=r.italic,
                    underline=r.underline,
                    color=r.color or spec.color,
                    link=r.link,
                    lang=rlang,
                    latin=r.family or spec.family,
                    ea=ctx.ea_family(rlang),
                )
            )
            i = j
        return segs

    def sizes(self) -> list:
        """Candidate sizes from the preferred size down to the minimum."""
        spec = self.spec
        out = []
        size = spec.size
        while size >= spec.min_size - 1e-9:
            out.append(round_half(size))
            step = spec.step if size > 14 else min(spec.step, 0.5)
            size -= step
        if not out or out[-1] > spec.min_size:
            out.append(round_half(spec.min_size))
        return out

    def fit(self, width: float, height: float, ctx: TextContext) -> TextLayout:
        """Largest size that fits; the layout at the minimum size (fits=False) when none does."""
        last = None
        for size in self.sizes():
            layout = self.lay_out(width, height, size, ctx)
            layout.shrunk = size < self.spec.size
            if layout.fits:
                self.layout = layout
                return layout
            last = layout
        self.layout = last
        return last

    def fit_or_raise(self, width: float, height: float, ctx: TextContext, where: str = "") -> TextLayout:
        layout = self.fit(width, height, ctx)
        if not layout.fits:
            raise FitError(
                f"{where or self.name or 'text'}: does not fit at the minimum size {self.spec.min_size:g} pt "
                f"(needs {layout.height:.0f} pt of {layout.inner_h * HEIGHT_FILL:.0f} pt"
                + (f"; {'; '.join(layout.problems)}" if layout.problems else "")
                + "). Shorten the text.",
                where=where or self.name,
                text=self.text[:120],
                needed=layout.height,
                available=layout.inner_h * HEIGHT_FILL,
            )
        return layout

    def balance(self, width: float, height: float, ctx: TextContext, *, shrink: bool = True) -> None:
        """Even out a heading whose last line is short ("...合作的开 / 始。") by widening the side
        insets: the box stays put, the size and the number of lines of every paragraph stay the
        same. The most even wrap is used when its breaks are natural (measure.natural_break);
        otherwise the most even wrap with natural breaks whose last lines keep half the longest
        ("2026 年度工作总结与 / 2027 年计划", not "...总 / 结与..."). 1 pt is given back so the
        EMU-rounded insets read by other tools wrap the same. A heading that still breaks between
        two CJK letters then gets explicit breaks at natural points (_natural_split); shrink=False
        keeps the size (headings that share one size). Finally every line end is written as a line
        break and the insets go back (_pin_breaks). Running it again changes nothing."""
        layout = self.layout
        if layout is None or not layout.fits or self._pinned():
            return
        base = self.insets
        if _ragged(layout, BALANCE_BELOW) and not (
            all(ln.natural_end for ln in layout.lines) and not _ragged(layout, NATURAL_BELOW)
        ):
            self._even_out(width, height, ctx)
        self._natural_split(width, height, ctx, base, shrink)
        self._pin_breaks(width, height, ctx, base)

    def _pinned(self) -> bool:
        """Every line of every paragraph already ends in a line break (or ends the paragraph)."""
        layout = self.layout
        return all(layout.line_count(pi) == p.text.count("\n") + 1 for pi, p in enumerate(self.paragraphs))

    def _pin_breaks(self, width: float, height: float, ctx: TextContext, base: Insets) -> None:
        """Write each heading line end as a line break (a:br) and give back insets widened for
        balancing. Viewers that fit a little more on a line than the model (WPS and PowerPoint add
        no CJK-Latin autospace, all of them use the full width rather than 95 %, substitute fonts
        can be narrower) then still break where the model does: in WPS (2026-11-30) balanced and
        natural heading breaks were otherwise lost in 63 of 802 headings, in LibreOffice in some
        too. Kept only when the lines come out exactly the same; nothing changes otherwise."""
        layout = self.layout
        paras, changed = [], False
        for pi, p in enumerate(self.paragraphs):
            text = p.text
            avail = max(1.0, layout.inner_w - layout.para_margins[pi][0])
            spans = wrap(self._glyphs(p, layout.size, ctx), avail * WIDTH_SAFETY)
            cuts = []
            for prev, span in zip(spans, spans[1:]):
                if prev.forced:
                    continue
                gap = text[prev.end:span.start]
                if gap not in ("", " "):
                    return
                cuts.append(prev.end if gap else span.start)
            for index in sorted(cuts, reverse=True):
                p = _with_break(p, index)
                changed = True
            paras.append(p)
        if not changed and self.insets == base:
            return
        old = (self.paragraphs, self.insets)
        self.paragraphs, self.insets = paras, base
        out = self.lay_out(width, height, layout.size, ctx)
        if out.fits and [(ln.para, ln.text) for ln in out.lines] == [(ln.para, ln.text) for ln in layout.lines]:
            out.shrunk = layout.shrunk
            self.layout = out
        else:
            self.paragraphs, self.insets = old

    def _even_out(self, width: float, height: float, ctx: TextContext) -> None:
        layout = self.layout
        counts = _line_counts(layout)
        base = self.insets
        aligns = {ln.align for ln in layout.lines}

        def widened(d: float) -> Insets:
            return _widened(base, aligns, d)

        def trial(d: float) -> TextLayout | None:
            self.insets = widened(d)
            out = self.lay_out(width, height, layout.size, ctx)
            return out if out.fits and _line_counts(out) == counts else None

        lo, hi = 0.0, layout.inner_w * 0.6
        for _ in range(16):
            mid = (lo + hi) / 2
            if trial(mid) is not None:
                lo = mid
            else:
                hi = mid
        d = int(max(0.0, lo - 1.0) * 10) / 10
        # Candidates: the most even wrap and every wider one down to the current wrap (d = 0). Natural
        # wraps win (most breaks at spaces or punctuation first, then the most even); the current
        # wrap is a candidate too, so running this again changes nothing.
        step = max(0.5, layout.size * 0.25)
        best = None
        k = d
        while k >= 0.0:
            out = trial(k)
            if out is not None and all(ln.natural_end for ln in out.lines) and not _ragged(out, NATURAL_MIN):
                at = max(0.0, k - 1.0)
                wider = trial(at) if k > 0 else out
                if wider is not None and [ln.text for ln in wider.lines] == [ln.text for ln in out.lines]:
                    score = (sum(ln.strong_end for ln in wider.lines), _evenness(wider), -at)
                    if best is None or score > best[0]:
                        best = (score, at, wider)
            if k == 0.0:
                break
            k = max(0.0, k - step)
        if best is not None:
            d, chosen = best[1], best[2]
        else:
            chosen = trial(d) if d > 0 else None
        if chosen is None or d <= 0:
            self.insets = base
            return
        self.insets = widened(d)
        chosen.shrunk = layout.shrunk
        self.layout = chosen

    def _natural_split(self, width: float, height: float, ctx: TextContext, base: Insets, shrink: bool = True) -> None:
        """A heading that still breaks between two CJK letters ("…花园：城 / 市更新…", "小さなチー /
        ム…") gets explicit line breaks at natural points (after punctuation, at a space or a script
        change): the same number of lines, each fitting, the last at least half the longest. When
        no such breaks exist at the chosen size, sizes down to 15 % smaller are tried. Insets go
        back to base; nothing changes when no natural breaks work."""
        layout = self.layout
        if all(ln.natural_end for ln in layout.lines):
            return
        counts = _line_counts(layout)
        floor = max(self.spec.min_size, layout.size * 0.85) if shrink else layout.size
        for size in [s for s in self.sizes() if floor - 1e-9 <= s <= layout.size + 1e-9] or [layout.size]:
            paras, changed = [], False
            for pi, p in enumerate(self.paragraphs):
                lines = [ln for ln in layout.lines if ln.para == pi]
                if all(ln.natural_end for ln in lines) or "\n" in p.text:
                    paras.append(p)
                    continue
                cuts = self._natural_cuts(p, len(lines), size, width, base, ctx, layout.para_margins[pi][0])
                if cuts is None:
                    break
                for index in sorted(cuts, reverse=True):
                    p = _with_break(p, index)
                paras.append(p)
                changed = True
            if len(paras) != len(self.paragraphs) or not changed:
                continue
            old = (self.paragraphs, self.insets)
            self.paragraphs, self.insets = paras, base
            out = self.lay_out(width, height, size, ctx)
            if out.fits and _line_counts(out) == counts and all(ln.natural_end for ln in out.lines):
                out.shrunk = size < self.spec.size
                self.layout = out
                return
            self.paragraphs, self.insets = old

    def _natural_cuts(self, p: Paragraph, n_lines: int, size: float, width: float, base: Insets, ctx: TextContext,
                      margin: float) -> list | None:
        """Character indexes for n_lines - 1 breaks at natural points, the most even that fit."""
        text = p.text
        glyphs = self._glyphs(p, size, ctx)
        avail = (max(0.0, width - base.left - base.right) - margin) * WIDTH_SAFETY
        edge = [0.0]
        for g in glyphs:
            edge.append(edge[-1] + g.width)
        points = []
        for i in range(1, len(text)):
            spaced = text[i] == " "
            prev, nxt = text[i - 1], (text[i + 1] if spaced and i + 1 < len(text) else text[i])
            if prev == " " or nxt in NO_LINE_START or prev in NO_LINE_END or not natural_break(prev, nxt, spaced):
                continue
            points.append((i, spaced, strong_break(prev, nxt, spaced)))
        if len(points) > 24:
            return None
        best = None
        for combo in itertools.combinations(points, n_lines - 1):
            starts = [0] + [i + (1 if spaced else 0) for i, spaced, _strong in combo]
            ends = [i for i, _spaced, _strong in combo] + [len(text)]
            widths = [edge[e] - edge[s] for s, e in zip(starts, ends)]
            top = max(widths)
            if top > avail or min(widths) <= 0 or widths[-1] < NATURAL_MIN * top or min(widths) < 0.3 * top:
                continue
            score = (sum(strong for _i, _spaced, strong in combo), min(widths) / top)
            if best is None or score > best[0]:
                best = (score, [i for i, _spaced, _strong in combo])
        return best[1] if best else None

    def avoid_orphans(self, width: float, height: float, ctx: TextContext) -> None:
        """CJK text whose paragraph ends in a line of one or two characters ("……转化成有机 / 物")
        gets a slightly wider inset so one more character moves down; size, line counts and box
        stay the same. Used for body roles (TypeSpec.orphans) in Deck.finish_text."""
        layout = self.layout
        if layout is None or not layout.fits:
            return
        targets = _orphans(layout)
        if not targets:
            return
        counts = _line_counts(layout)
        base = self.insets
        aligns = {ln.align for ln in layout.lines}

        def state(d: float):
            self.insets = _widened(base, aligns, d)
            out = self.lay_out(width, height, layout.size, ctx)
            if not out.fits or _line_counts(out) != counts:
                return "worse", None
            # No orphan anywhere in the box, so a second pass (another save) changes nothing.
            return ("fixed", out) if not _orphans(out) else ("orphan", None)

        step = max(0.5, layout.size * 0.25)
        lo, hi, d = 0.0, None, step
        while d <= layout.inner_w * 0.3:
            kind, _out = state(d)
            if kind == "fixed":
                hi = d
                break
            if kind == "worse":
                break
            lo, d = d, d + step
        if hi is not None:
            for _ in range(10):
                mid = (lo + hi) / 2
                if state(mid)[0] == "fixed":
                    hi = mid
                else:
                    lo = mid
            for d in (math.ceil((hi + 0.5) * 10) / 10, hi):
                kind, out = state(d)
                if kind == "fixed" and state(d + 1.0)[0] != "worse":
                    self.insets = _widened(base, aligns, d)
                    out.shrunk = layout.shrunk
                    self.layout = out
                    return
        self.insets = base
        self._orphan_breaks(width, height, ctx, targets, counts)

    def _orphan_breaks(self, width: float, height: float, ctx: TextContext, targets: set, counts: list) -> None:
        """When a wider inset would add a line elsewhere in the box (another paragraph fills its
        line), break the orphan's paragraph before the last two or three characters of its
        second-to-last line instead, as a designer would with a soft return."""
        layout = self.layout
        paras = list(self.paragraphs)
        for pi in sorted(targets):
            p = paras[pi]
            text = p.text
            if "\n" in text:
                continue
            last = [ln for ln in layout.lines if ln.para == pi][-1].text
            start = len(text.rstrip()) - len(last)
            for k in (2, 3, 1):
                i = start - k
                if i <= 0 or " " in text[i:start]:
                    continue
                prev, nxt = text[i - 1], text[i]
                if nxt in NO_LINE_START or prev in NO_LINE_END or not can_break(prev, nxt):
                    continue
                paras[pi] = _with_break(p, i)
                break
        if paras == self.paragraphs:
            return
        old = self.paragraphs
        self.paragraphs = paras
        out = self.lay_out(width, height, layout.size, ctx)
        if out.fits and _line_counts(out) == counts and not _orphans(out):
            out.shrunk = layout.shrunk
            self.layout = out
        else:
            self.paragraphs = old

    def needed_height(self, width: float, size: float, ctx: TextContext) -> float:
        """Box height that holds the text at `size` with the safety margin."""
        layout = self.lay_out(width, 10_000.0, size, ctx)
        return layout.height / HEIGHT_FILL + self.insets.top + self.insets.bottom


BALANCE_BELOW = 0.6  # balance when a paragraph's last line is shorter than this share of its longest
NATURAL_BELOW = 0.5  # a wrap with natural breaks needs no balancing when its last lines keep this share
NATURAL_MIN = 0.35  # rather than split a word, a natural wrap may keep a last line down to this share


def _line_counts(layout: TextLayout) -> list:
    counts: dict = {}
    for ln in layout.lines:
        counts[ln.para] = counts.get(ln.para, 0) + 1
    return [counts[k] for k in sorted(counts)]


def _ragged(layout: TextLayout, below: float) -> bool:
    by_para: dict = {}
    for ln in layout.lines:
        by_para.setdefault(ln.para, []).append(ln.width)
    return any(len(w) > 1 and w[-1] < below * max(w) for w in by_para.values())


def _evenness(layout: TextLayout) -> float:
    """Shortest line over longest, across paragraphs with more than one line (1.0 when none)."""
    by_para: dict = {}
    for ln in layout.lines:
        by_para.setdefault(ln.para, []).append(ln.width)
    shares = [min(w) / max(w) for w in by_para.values() if len(w) > 1 and max(w) > 0]
    return min(shares) if shares else 1.0


def _widened(base: Insets, aligns: set, d: float) -> Insets:
    """Insets narrowed by d points on the side the text does not hang from."""
    if aligns == {"ctr"}:
        return replace(base, left=base.left + d / 2, right=base.right + d / 2)
    if aligns == {"r"}:
        return replace(base, left=base.left + d)
    return replace(base, right=base.right + d)


def _orphans(layout: TextLayout) -> set:
    """Paragraphs whose last line is one or two CJK characters (closing punctuation not counted)."""
    last: dict = {}
    count: dict = {}
    for ln in layout.lines:
        last[ln.para] = ln
        count[ln.para] = count.get(ln.para, 0) + 1
    out = set()
    for pi, ln in last.items():
        core = "".join(ch for ch in ln.text.strip() if ch not in NO_LINE_START)
        if count[pi] > 1 and 0 < len(core) <= 2 and all(is_cjk_breakable(ch) for ch in core):
            out.add(pi)
    return out


def _with_break(p: Paragraph, index: int) -> Paragraph:
    """p with a line break before character index; a space there becomes the break."""
    runs, pos = [], 0
    for r in p.runs:
        end = pos + len(r.text)
        if pos <= index < end:
            k = index - pos
            rest = r.text[k + 1:] if r.text[k] == " " else r.text[k:]
            runs.append(replace(r, text=r.text[:k] + "\n" + rest))
        else:
            runs.append(r)
        pos = end
    return replace(p, runs=runs)


def first_line_baseline(pitch: float, size: float) -> float:
    """Where the baseline sits inside an exact-pitch line box (points from its top).
    LibreOffice 25.x puts it at pitch - 0.2 x size for every size from 12 to 88 pt (measured
    2026-11-30, within 0.04 pt); see premium/framework/pptx-writer.md."""
    return pitch - (pitch - size) * BASELINE_SHARE - size * DESCENT_SHARE


# Calibration constants (LibreOffice measurements, premium/tests/pptx-writer/tools/lo_measure.py).
BASELINE_SHARE = 0.0
DESCENT_SHARE = 0.2
