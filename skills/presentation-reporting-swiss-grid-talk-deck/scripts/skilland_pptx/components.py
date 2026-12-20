"""Slide builders shared by the PPT Skills: cover, section, agenda, bullets, two columns,
comparison cards, key numbers, bar chart, progress bars, table, timeline, schedule bars,
quote, picture with text, statement and closing.

Every builder fits its text when it is called. Lists, tables, timelines and schedules that do
not fit at the minimum size continue on extra slides ("(cont.)"); titles, covers, numbers and
cards raise FitError so the Skill can ask for shorter text. Each builder returns the slides it
added; a builder that raises leaves no slide behind.
"""

from __future__ import annotations

import functools
import re

from . import i18n
from .images import ImageData, load_image
from .richtext import HEIGHT_FILL, WIDTH_SAFETY, FitError, Insets, Paragraph, Run, TextFrame, TypeSpec, para
from .slide import Cell, Fill, Stroke, Table

NUMERIC_CELL = re.compile(r"^[\s(（]*[-+−±]?[¥$€£₩]?\s?[-+−]?\d[\d,，]*(?:\.\d+)?\s?(?:%|％|pt|万|億|亿|千|元|円|원|x|×)?[)）]?\s*$")


# --------------------------------------------------------------------------- helpers


def _whole_slides(build):
    """Remove the slides (and problems) a builder added before it raised, so the Skill can shorten
    the text and call it again without a half-built slide left in the deck."""

    @functools.wraps(build)
    def wrapper(deck, *args, **kwargs):
        slides, problems = len(deck.slides), len(deck.problems)
        try:
            return build(deck, *args, **kwargs)
        except Exception:
            del deck.slides[slides:]
            del deck.problems[problems:]
            raise

    return wrapper


def _mx(deck) -> float:
    return deck.geometry.margin_x


def _cw(deck) -> float:
    return deck.width - 2 * deck.geometry.margin_x


def content_box(deck) -> tuple[float, float, float, float]:
    g = deck.geometry
    return (g.margin_x, g.content_y, _cw(deck), g.content_bottom - g.content_y)


def _paras(items, *, bullet: str | None = None, lang: str | None = None) -> list:
    """Strings, dicts {"text": ..., "level": n} or Paragraphs -> Paragraphs."""
    out = []
    for item in items or []:
        if isinstance(item, Paragraph):
            out.append(item)
        elif isinstance(item, dict):
            level = int(item.get("level", 0) or 0)
            runs = item.get("runs")
            p = para(runs if runs else str(item.get("text", "")), level=level, bullet=item.get("bullet", bullet), lang=item.get("lang", lang))
            out.append(p)
        else:
            out.append(para(str(item), bullet=bullet, lang=lang))
    return out


def fit_box(deck, frame: TextFrame, w: float, max_h: float, *, where: str, required: bool = True):
    """Fit in w x max_h; return (layout, needed height)."""
    layout = deck.fit(frame, w, max_h, where=where, required=required)
    need = layout.height / HEIGHT_FILL + frame.insets.top + frame.insets.bottom
    return layout, min(max_h, need)


def auto_text(deck, slide, x: float, y: float, w: float, max_h: float, paragraphs, role, *, align: str | None = None,
              anchor: str = "t", name: str = "", insets: Insets | None = None, color: str | None = None,
              required: bool = True, placeholder: tuple | None = None, size: float | None = None):
    """Add text whose box is only as tall as the text needs (at most max_h). Returns the shape."""
    spec = deck.spec(role)
    if color:
        spec = spec.scaled(color=color)
    frame = deck.frame(paragraphs, spec, insets=insets, anchor=anchor, align=align, name=name)
    if size is not None:
        layout = frame.lay_out(w, max_h, size, deck.ctx)
        if not layout.fits and required:
            raise FitError(f"{name}: does not fit at {size:g} pt. Shorten the text.", where=name, text=frame.text[:120])
        frame.layout = layout
    else:
        layout = deck.fit(frame, w, max_h, where=name, required=required)
    need = layout.height / HEIGHT_FILL + frame.insets.top + frame.insets.bottom
    h = min(max_h, max(need, frame.insets.top + frame.insets.bottom + 1))
    frame.layout = frame.lay_out(w, h, layout.size, deck.ctx)
    frame.layout.shrunk = layout.shrunk
    if not frame.layout.fits:  # rounding at the boundary: keep the original box
        h = max_h
        frame.layout = frame.lay_out(w, h, layout.size, deck.ctx)
    if frame.spec.balance:
        frame.balance(w, h, deck.ctx)
    frame.auto_height = h < max_h
    from .slide import Shape, NO_LINE

    shape = Shape(x, y, w, h, name=name, text=frame, fill=Fill(None), stroke=NO_LINE, placeholder=placeholder,
                  role=role if isinstance(role, str) else "")
    slide.add(shape)
    return shape


def shared_size(deck, frames_boxes, *, where: str) -> float:
    """Largest size (from the first frame's spec) at which every frame fits its (w, h) box."""
    if not frames_boxes:
        return 0.0
    sizes = frames_boxes[0][0].sizes()
    for size in sizes:
        if all(f.lay_out(w, h, size, deck.ctx).fits for f, w, h in frames_boxes):
            for f, w, h in frames_boxes:
                f.layout = f.lay_out(w, h, size, deck.ctx)
                f.layout.shrunk = size < f.spec.size
            return size
    worst = max(frames_boxes, key=lambda fb: fb[0].lay_out(fb[1], fb[2], sizes[-1], deck.ctx).fill)
    raise FitError(
        f"{where}: text does not fit at the minimum size {sizes[-1]:g} pt: \u201c{worst[0].text[:60]}\u201d. Shorten it.",
        where=where,
        text=worst[0].text[:120],
    )


def heading(deck, slide, title, *, kicker: str | None = None):
    """Slide title (title placeholder, bottom-aligned in the title band), an optional small label
    just above the title text, and the style's accent: a short bar above, or a rule below."""
    style = deck.style
    p = style.palette
    g = deck.geometry
    mx = _mx(deck)
    cw = _cw(deck)
    top = g.title_y + (22 if kicker else 0)
    shape = deck.add_title(slide, title, box=(mx, top, cw, g.title_h - (top - g.title_y)))
    frame = shape.text
    layout = frame.layout
    text_top = shape.y + shape.h - frame.insets.bottom - layout.height
    if kicker:
        # Shrink the bottom-aligned title box to its text so the label sits above it, not inside it.
        need = layout.height / HEIGHT_FILL + frame.insets.top + frame.insets.bottom + 0.5
        if need < shape.h:
            shape.y, shape.h = shape.y + shape.h - need, need
            frame.layout = frame.lay_out(shape.w, need, layout.size, deck.ctx)
            frame.layout.shrunk = layout.shrunk
            frame.auto_height = True
        k_top = max(6.0, shape.y - 24)
        deck.add_text(slide, (mx, k_top, cw, 22), [kicker], "kicker", anchor="b", name="Kicker")
        text_top = k_top + 4
    if style.key == "editorial":
        y = shape.y + shape.h + 6
        deck.add_line(slide, mx + 7.2, y, deck.width - mx - 7.2, y, Stroke(p.line, 0.75), name="Title Rule", role="decoration")
    else:
        deck.add_shape(slide, (mx + 7.2, max(6.0, text_top - 12), 36, 4), "rect", fill=Fill(p.accent), name="Title Accent", role="decoration")
    return shape


def _notes(deck, slide, notes) -> None:
    if notes:
        deck.set_notes(slide, notes)


def _continued_notes(deck, slide, page: int) -> None:
    deck.set_notes(slide, i18n.continued("", deck.lang).strip() or "(cont.)")


def _card(deck, slide, box, *, fill: str | None = None, stroke: Stroke | None = None, name: str = "Card"):
    x, y, w, h = box
    radius = deck.style.card_radius
    adj = int(min(50000, radius * 100000 * 1.0))
    return deck.add_shape(slide, box, "roundRect", fill=Fill(fill or deck.style.palette.surface), stroke=stroke,
                          adjust={"adj": adj}, name=name, role="card")


# --------------------------------------------------------------------------- cover and dividers


@_whole_slides
def cover(deck, title, *, subtitle=None, meta=None, kicker=None, image=None, image_alt=None, image_mode="side",
          focus=(0.5, 0.5), notes=None) -> list:
    """Opening slide. meta: lines such as presenter, organisation and date. image_mode "side" puts
    the picture on the right; "full" fills the slide and darkens it so white text stays legible."""
    style = deck.style
    p = style.palette
    W, H = deck.width, deck.height
    mx = _mx(deck)
    slide = deck.new_slide("title", no_footer=True, component="cover")
    full = image is not None and image_mode == "full"
    light_text = full or p.dark
    text_w = _cw(deck) * 0.80
    if image is not None and not full:
        img_x = W * 0.58
        deck.add_picture(slide, (img_x, 0, W - img_x, H), image, descr=image_alt or "", focus=focus, name="Cover Picture")
        text_w = img_x - mx - 28
    if full:
        deck.add_picture(slide, (0, 0, W, H), image, descr=image_alt or "", focus=focus, name="Cover Picture")
        deck.add_shape(slide, (0, 0, W, H), "rect", fill=Fill("0B1220", 0.58), name="Cover Overlay", role="overlay")
    title_color = "FFFFFF" if full else None
    sub_color = "E5E7EB" if full else None
    if style.cover == "block" and not full:
        deck.add_shape(slide, (0, 0, 14, H), "rect", fill=Fill(p.accent), name="Cover Strip", role="decoration")
    y = H * 0.20
    if kicker:
        auto_text(deck, slide, mx, y, text_w, 34, [kicker], "kicker", name="Kicker", color="FFFFFF" if full else None)
        y += 36
    if style.cover == "rule":
        deck.add_line(slide, mx + 7.2, y + 4, mx + text_w - 7.2, y + 4, Stroke("FFFFFF" if light_text else p.text, 1.0), name="Cover Rule", role="decoration")
        y += 18
    else:
        deck.add_shape(slide, (mx + 7.2, y + 2, 56, 6), "rect", fill=Fill(p.accent), name="Cover Accent", role="decoration")
        y += 20
    meta_lines = [m for m in (meta or []) if str(m).strip()]
    meta_h = 0.0
    if meta_lines:
        meta_h = 24 + 21 * len(meta_lines)
    title_max = H - y - (meta_h + 40) - (60 if subtitle else 0)
    shape = auto_text(deck, slide, mx, y, text_w, max(80.0, title_max), [title], "cover_title", name="Title",
                      placeholder=("ctrTitle", None), color=title_color)
    slide.title = title if isinstance(title, str) else ""
    y = shape.y + shape.h + 6
    if subtitle:
        sub_max = H - y - meta_h - 36
        auto_text(deck, slide, mx, y, text_w, max(40.0, sub_max), [subtitle], "cover_subtitle", name="Subtitle",
                  placeholder=("subTitle", 1), color=sub_color)
    if meta_lines:
        top = H - 36 - meta_h
        frame_paras = [para(str(m)) for m in meta_lines]
        deck.add_text(slide, (mx, top, text_w, meta_h), frame_paras, deck.spec("cover_meta").scaled(color=sub_color or p.muted),
                      anchor="b", name="Meta")
    _notes(deck, slide, notes)
    return [slide]


@_whole_slides
def section(deck, title, *, number=None, subtitle=None, label=None, image=None, image_alt=None, focus=(0.5, 0.5),
            notes=None) -> list:
    """Chapter divider with a large number. label defaults to "Chapter 01" / "第 1 章"..."""
    style = deck.style
    p = style.palette
    W, H = deck.width, deck.height
    mx = _mx(deck)
    slide = deck.new_slide("section", no_footer=True, component="section")
    num_text = i18n.two_digit(number) if number is not None else None
    if label is None and number is not None:
        label = i18n.chapter(number, deck.lang)
    if style.section == "band" and image is None:
        band_w = W * 0.34
        deck.add_shape(slide, (0, 0, band_w, H), "rect", fill=Fill(p.accent), name="Section Band", role="decoration")
        if num_text:
            deck.add_text(slide, (24, H * 0.30, band_w - 48, 120), [num_text], deck.spec("section_number").scaled(color=p.on_accent),
                          align="ctr", anchor="ctr", name="Section Number")
        if label:
            deck.add_text(slide, (24, H * 0.30 - 34, band_w - 48, 28), [label], deck.spec("kicker").scaled(color=p.on_accent),
                          align="ctr", name="Kicker")
        tx = band_w + 44
        tw = W - tx - mx
        frame_title = deck.frame([title], "section_title", anchor="t", name="Title")
        layout, title_h = fit_box(deck, frame_title, tw, H * 0.55, where="section title")
        sub_h = 0.0
        sub_frame = None
        if subtitle:
            sub_frame = deck.frame([subtitle], "section_subtitle", name="Subtitle")
            _l, sub_h = fit_box(deck, sub_frame, tw, H * 0.25, where="section subtitle")
        block = title_h + (8 + sub_h if subtitle else 0)
        top = (H - block) / 2
        auto_text(deck, slide, tx, top, tw, title_h, [title], "section_title", name="Title", placeholder=("title", None))
        if subtitle:
            auto_text(deck, slide, tx, top + title_h + 8, tw, sub_h, [subtitle], "section_subtitle", name="Subtitle")
    else:
        text_w = _cw(deck) * 0.82
        if image is not None:
            img_x = W * 0.56
            deck.add_picture(slide, (img_x, 0, W - img_x, H), image, descr=image_alt or "", focus=focus, name="Section Picture")
            text_w = img_x - mx - 28
        y = H * 0.20
        if label:
            auto_text(deck, slide, mx, y, text_w, 30, [label], "kicker", name="Kicker")
            y += 30
        if num_text:
            shape = auto_text(deck, slide, mx, y, text_w, 120, [num_text], "section_number", name="Section Number")
            y = shape.y + shape.h
        if style.key == "editorial":
            deck.add_line(slide, mx + 7.2, y + 6, mx + min(text_w, 220), y + 6, Stroke(p.accent, 1.5), name="Section Rule", role="decoration")
        else:
            deck.add_shape(slide, (mx + 7.2, y + 4, 48, 5), "rect", fill=Fill(p.accent), name="Section Accent", role="decoration")
        y += 20
        shape = auto_text(deck, slide, mx, y, text_w, H - y - 90, [title], "section_title", name="Title", placeholder=("title", None))
        y = shape.y + shape.h + 6
        if subtitle:
            auto_text(deck, slide, mx, y, text_w, max(40.0, H - y - 40), [subtitle], "section_subtitle", name="Subtitle")
    slide.title = title if isinstance(title, str) else ""
    _notes(deck, slide, notes)
    return [slide]


@_whole_slides
def agenda(deck, items, *, title=None, current=None, notes=None) -> list:
    """Numbered agenda. current (0-based) highlights one item for a transition slide."""
    items = [str(i) for i in items]
    if not items:
        raise ValueError("agenda needs at least one item")
    if len(items) > 10:
        raise FitError("agenda: at most 10 items fit on one slide; group them into sections", where="agenda")
    p = deck.style.palette
    slide = deck.new_slide("title_only", component="agenda")
    heading(deck, slide, title or i18n.text("agenda", deck.lang))
    x, y, w, h = content_box(deck)
    cols = 2 if len(items) > 5 else 1
    per_col = (len(items) + cols - 1) // cols
    col_w = (w - deck.geometry.gutter * (cols - 1)) / cols
    row_h = min(64.0, h / per_col)
    num_w = 58.0
    frames = []
    for i, text in enumerate(items):
        is_current = current is not None and i == current
        muted = current is not None and not is_current
        spec = deck.spec("agenda_item").scaled(bold=is_current, color=p.muted if muted else deck.spec("agenda_item").color)
        f = TextFrame([para(text)], spec, anchor="ctr", name=f"Agenda Item {i + 1}")
        frames.append((f, col_w - num_w - 12, row_h - 6))
    size = shared_size(deck, frames, where="agenda")
    num_spec = deck.spec("agenda_number").scaled(size=min(size, deck.spec("agenda_number").size))
    for i, (f, fw, fh) in enumerate(frames):
        col = i // per_col
        row = i % per_col
        cx = x + col * (col_w + deck.geometry.gutter)
        cy = y + row * row_h
        is_current = current is not None and i == current
        if is_current:
            deck.add_shape(slide, (cx, cy + 3, col_w, row_h - 6), "rect", fill=Fill(p.surface_alt), name=f"Agenda Highlight {i + 1}", role="decoration")
            deck.add_shape(slide, (cx, cy + 3, 5, row_h - 6), "rect", fill=Fill(p.accent), name=f"Agenda Marker {i + 1}", role="decoration")
        number_color = p.accent if (current is None or is_current) else p.muted
        deck.add_text(slide, (cx + 8, cy + 3, num_w, row_h - 6), [i18n.two_digit(i + 1)], num_spec.scaled(color=number_color),
                      anchor="ctr", name=f"Agenda Number {i + 1}")
        from .slide import Shape, NO_LINE

        f.layout = f.lay_out(fw, fh, size, deck.ctx)
        slide.add(Shape(cx + num_w + 12, cy + 3, fw, fh, name=f"Agenda Item {i + 1}", text=f, fill=Fill(None), stroke=NO_LINE, role="agenda_item"))
    _notes(deck, slide, notes)
    return [slide]


# --------------------------------------------------------------------------- text slides


def _groups(paras: list) -> list:
    """Top-level items with their sub-items, which must stay on the same slide."""
    groups: list = []
    for p in paras:
        if p.level == 0 or not groups:
            groups.append([p])
        else:
            groups[-1].append(p)
    return groups


def _split_paragraphs(deck, paras, role, w: float, h: float, where: str) -> list:
    """Split paragraphs over as few boxes as possible at the minimum size, balanced, then use the
    largest size every page can share. Returns a list of (paragraphs, size)."""
    spec = deck.spec(role)
    groups = _groups(paras)
    min_size = TextFrame(paras, spec).sizes()[-1]

    def fits(group_list, size):
        flat = [p for g in group_list for p in g]
        if not flat:
            return True
        return TextFrame(flat, spec).lay_out(w, h, size, deck.ctx).fits

    for g in groups:
        if not fits([g], min_size):
            raise FitError(f"{where}: one item does not fit on a slide even at {min_size:g} pt: \u201c{g[0].text[:60]}\u201d. "
                           "Split it into shorter points.", where=where, text=g[0].text[:120])
    # Greedy count of pages at the minimum size.
    pages = 1
    current: list = []
    for g in groups:
        if fits(current + [g], min_size):
            current.append(g)
        else:
            pages += 1
            current = [g]
    # Balanced partition into `pages` parts by total weight (line counts at the minimum size).
    weights = [TextFrame([p for p in g], spec).lay_out(w, 10_000, min_size, deck.ctx).height for g in groups]
    parts = _balanced(groups, weights, pages, lambda part: fits(part, min_size))
    sizes = []
    for part in parts:
        frame = TextFrame([p for g in part for p in g], spec)
        sizes.append(frame.fit(w, h, deck.ctx).size)
    common = min(sizes)
    return [([p for g in part for p in g], common) for part in parts]


def _balanced(items: list, weights: list, k: int, ok) -> list:
    """Contiguous partition of items into k parts, as even as possible, each satisfying ok()."""
    n = len(items)
    if k <= 1:
        return [items]
    total = sum(weights)
    target = total / k
    parts = []
    start = 0
    acc = 0.0
    for i in range(n):
        acc += weights[i]
        remaining_parts = k - len(parts) - 1
        remaining_items = n - i - 1
        if remaining_parts > 0 and (acc >= target or remaining_items == remaining_parts):
            part = items[start:i + 1]
            if not ok(part) and i > start:
                part = items[start:i]
                parts.append(part)
                start = i
                acc = weights[i]
                continue
            parts.append(part)
            start = i + 1
            acc = 0.0
    parts.append(items[start:])
    # Repair any part that does not fit by moving items forward.
    fixed: list = []
    carry: list = []
    for part in parts:
        part = carry + part
        carry = []
        while len(part) > 1 and not ok(part):
            carry.insert(0, part.pop())
        fixed.append(part)
    while carry:
        part = []
        while carry and ok(part + [carry[0]]):
            part.append(carry.pop(0))
        if not part:
            part = [carry.pop(0)]
        fixed.append(part)
    return [p for p in fixed if p]


@_whole_slides
def bullets(deck, title, items, *, kicker=None, callout=None, notes=None, role="body", bullet="•") -> list:
    """Title and a bulleted list; long lists continue on extra slides."""
    x, y, w, h = content_box(deck)
    paras = _paras(items, bullet=bullet)
    callout_h = 0.0
    if callout:
        frame = deck.frame([callout], deck.spec("body_small").scaled(bold=True), insets=Insets(16, 8, 16, 8), anchor="ctr")
        _layout, callout_h = fit_box(deck, frame, w, 96, where="callout")
        callout_h = max(callout_h, 52.0)
    body_h = h - (callout_h + 14 if callout else 0)
    frame = deck.frame(paras, role)
    layout = frame.fit(w, body_h, deck.ctx)
    pages = [(paras, layout.size)] if layout.fits else _split_paragraphs(deck, paras, role, w, body_h, f"{title}: list")
    slides = []
    for k, (page, size) in enumerate(pages):
        slide = deck.new_slide("content", component="bullets", page=k + 1, pages=len(pages))
        heading(deck, slide, title if k == 0 else i18n.continued(title, deck.lang), kicker=kicker)
        f = TextFrame(page, deck.spec(role), name="Body")
        f.layout = f.lay_out(w, body_h, size, deck.ctx)
        f.layout.shrunk = size < deck.spec(role).size
        from .slide import Shape, NO_LINE

        slide.add(Shape(x, y, w, body_h, name="Body", text=f, fill=Fill(None), stroke=NO_LINE, role=role))
        if callout and k == len(pages) - 1:
            p = deck.style.palette
            box = (x, y + h - callout_h, w, callout_h)
            deck.add_text(slide, box, [callout], deck.spec("body_small").scaled(bold=True, color=p.title),
                          insets=Insets(16, 8, 16, 8), anchor="ctr", fill=Fill(p.surface_alt), geom="roundRect",
                          adjust={"adj": 12000}, name="Callout")
            deck.add_shape(slide, (x, y + h - callout_h, 5, callout_h), "rect", fill=Fill(p.accent), name="Callout Marker", role="decoration")
        if k == 0:
            _notes(deck, slide, notes)
        else:
            _continued_notes(deck, slide, k)
        slides.append(slide)
    return slides


@_whole_slides
def statement(deck, text, *, kicker=None, notes=None) -> list:
    """One large sentence: a conclusion, a question for the class, a promise."""
    W, H = deck.width, deck.height
    mx = _mx(deck)
    p = deck.style.palette
    slide = deck.new_slide("title_only", component="statement")
    tw = _cw(deck) * 0.86
    tx = (W - tw) / 2
    frame = deck.frame([text], "section_title", align="ctr", anchor="ctr", name="Title")
    _l, need = fit_box(deck, frame, tw, H * 0.6, where="statement")
    top = (H - need) / 2
    if kicker:
        auto_text(deck, slide, tx, top - 40, tw, 34, [kicker], "kicker", align="ctr", name="Kicker")
    deck.add_shape(slide, (W / 2 - 28, top - (52 if kicker else 18), 56, 5), "rect", fill=Fill(p.accent), name="Statement Accent", role="decoration")
    auto_text(deck, slide, tx, top, tw, need, [text], "section_title", align="ctr", anchor="ctr", name="Title", placeholder=("title", None))
    slide.title = text if isinstance(text, str) else ""
    del mx
    _notes(deck, slide, notes)
    return [slide]


def _column_block(deck, slide, box, *, card: bool, highlight: bool = False, tag: str | None = None, idx: int = 1):
    """Card background and optional tag pill of one comparison column; returns (content top, padding)."""
    p = deck.style.palette
    x, y, w, h = box
    pad = 18.0 if card else 0.0
    if card:
        stroke = Stroke(p.accent, 2.0) if highlight else None
        _card(deck, slide, box, stroke=stroke, name=f"Card {idx}")
    cy = y + pad
    if tag:
        tag_frame = deck.frame([tag], deck.spec("kicker").scaled(color=p.on_accent), insets=Insets(10, 2, 10, 2), anchor="ctr", align="ctr")
        tag_w = min(w - 2 * pad, deck.ctx.model.width(tag, deck.spec("kicker").size, deck.spec("kicker").family, True) + 28)
        deck.fit(tag_frame, tag_w, 24, where="tag")
        from .slide import Shape, NO_LINE

        slide.add(Shape(x + pad, cy, tag_w, 24, name=f"Card {idx} Tag", text=tag_frame, fill=Fill(p.accent), stroke=NO_LINE,
                        geom="roundRect", adjust={"adj": 50000}, role="tag"))
        cy += 32
    return cy, pad


@_whole_slides
def two_column(deck, title, left, right, *, notes=None, cards=True) -> list:
    """Two columns, each {"heading": ..., "items": [...]}."""
    return comparison(deck, title, [left, right], notes=notes, cards=cards)


@_whole_slides
def comparison(deck, title, columns, *, highlight=None, notes=None, cards=True, kicker=None) -> list:
    """Two or three cards side by side: options, plans, before and after.
    columns: [{"heading": str, "items": [...], "tag": optional str, "footer": optional str}]."""
    if not 2 <= len(columns) <= 3:
        raise ValueError("comparison takes two or three columns")
    p = deck.style.palette
    slide = deck.new_slide("comparison" if len(columns) == 2 else "title_only", component="comparison")
    heading(deck, slide, title, kicker=kicker)
    x, y, w, h = content_box(deck)
    gap = deck.geometry.gutter
    n = len(columns)
    col_w = (w - gap * (n - 1)) / n
    pad = 18.0 if cards else 0.0
    inner_w = col_w - 2 * pad
    has_tag = any(c.get("tag") for c in columns) or highlight is not None
    tag_h = 32.0 if has_tag else 0.0
    head_frames, body_frames, foot_frames = [], [], []
    for i, col in enumerate(columns):
        hf = TextFrame([para(str(col.get("heading", "")))], deck.spec("card_title"), name=f"Card {i + 1} Title")
        head_frames.append((hf, inner_w, 64.0))
    head_size = shared_size(deck, head_frames, where=f"{title}: card headings")
    head_h = max(fit_box(deck, f, fw, fh, where="card heading")[1] for f, fw, fh in head_frames)
    foot_h = 0.0
    if any(c.get("footer") for c in columns):
        for i, col in enumerate(columns):
            ff = TextFrame([para(str(col.get("footer") or ""))], deck.spec("card_title").scaled(color=p.accent), name=f"Card {i + 1} Footer")
            foot_frames.append((ff, inner_w, 56.0))
        shared_size(deck, foot_frames, where=f"{title}: card footers")
        foot_h = max(fit_box(deck, f, fw, fh, where="card footer")[1] for f, fw, fh in foot_frames)
    body_h = h - 2 * pad - tag_h - head_h - 8 - (foot_h + 8 if foot_h else 0)
    for i, col in enumerate(columns):
        bf = TextFrame(_paras(col.get("items", []), bullet="•"), deck.spec("card_body"), name=f"Card {i + 1} Body")
        body_frames.append((bf, inner_w, body_h))
    body_size = shared_size(deck, body_frames, where=f"{title}: card text")
    # Cards only as tall as their text plus about a line (at least 45 % of the room), centred like
    # the number cards, so a few short points do not sit in large empty cards.
    text_h = max(f.layout.height for f, _w, _h in body_frames)
    used = min(body_h, max(text_h / HEIGHT_FILL + 7.2 + body_size * 1.4, body_h * 0.45))
    card_h = h - (body_h - used)
    top = y + (h - card_h) / 2
    body_h = used
    from .slide import Shape, NO_LINE

    for i, col in enumerate(columns):
        cx = x + i * (col_w + gap)
        is_hi = highlight == i
        tag = col.get("tag") or (i18n.text("recommended", deck.lang) if is_hi else None)
        cy, _pad = _column_block(deck, slide, (cx, top, col_w, card_h), card=cards, highlight=is_hi, tag=tag, idx=i + 1)
        if has_tag and not tag:
            cy += tag_h
        hf = head_frames[i][0]
        hf.layout = hf.lay_out(inner_w, head_h, head_size, deck.ctx)
        slide.add(Shape(cx + pad, cy, inner_w, head_h, name=f"Card {i + 1} Title", text=hf, fill=Fill(None), stroke=NO_LINE, role="card_title"))
        cy += head_h
        deck.add_line(slide, cx + pad + 7.2, cy + 2, cx + col_w - pad - 7.2, cy + 2, Stroke(p.accent if is_hi else p.line, 1.0), name=f"Card {i + 1} Rule", role="decoration")
        cy += 8
        bf = body_frames[i][0]
        bf.layout = bf.lay_out(inner_w, body_h, body_size, deck.ctx)
        slide.add(Shape(cx + pad, cy, inner_w, body_h, name=f"Card {i + 1} Body", text=bf, fill=Fill(None), stroke=NO_LINE, role="card_body"))
        if foot_frames and str(col.get("footer") or "").strip():
            ff = foot_frames[i][0]
            ff.layout = ff.lay_out(inner_w, foot_h, ff.layout.size if ff.layout else ff.spec.size, deck.ctx)
            slide.add(Shape(cx + pad, top + card_h - pad - foot_h, inner_w, foot_h, name=f"Card {i + 1} Footer", text=ff, fill=Fill(None), stroke=NO_LINE, role="card_title"))
    _notes(deck, slide, notes)
    return [slide]


# --------------------------------------------------------------------------- numbers and charts


DIRECTION_MARK = {"up": "▲", "down": "▼", "none": ""}
SIGNED = re.compile(r"([+\-−–])\s?\d")


def _direction(stat: dict) -> str:
    """Arrow for a change: "direction" if given, else the sign of the first signed number in delta."""
    given = stat.get("direction")
    if given in DIRECTION_MARK:
        return DIRECTION_MARK[given]
    m = SIGNED.search(str(stat.get("delta", "")))
    if not m:
        return ""
    return "▲" if m.group(1) == "+" else "▼"


@_whole_slides
def big_numbers(deck, title, stats, *, caption=None, notes=None, kicker=None) -> list:
    """One to four key numbers in cards: [{"value": "12.5%", "label": "...", "delta": "+2.1 pt",
    "tone": "positive" | "negative" | "neutral", "direction": optional "up" | "down" | "none"}].
    The arrow shows which way the number moved (from the sign in delta unless direction is given);
    the colour shows whether that is good: a cost that rose is ▲ in the negative colour.
    Values must fit on one line."""
    if not 1 <= len(stats) <= 4:
        raise ValueError("big_numbers takes one to four numbers")
    p = deck.style.palette
    slide = deck.new_slide("numbers", component="big_numbers")
    heading(deck, slide, title, kicker=kicker)
    x, y, w, h = content_box(deck)
    cap_h = 0.0
    if caption:
        cap_frame = deck.frame([caption], "caption")
        _l, cap_h = fit_box(deck, cap_frame, w, 60, where="caption")
    gap = deck.geometry.gutter
    n = len(stats)
    cols = n
    if n == 4 and (w - gap * 3) / 4 < 180:
        cols = 2  # two rows of two on narrow (4:3) slides
    rows_n = (n + cols - 1) // cols
    card_w = (w - gap * (cols - 1)) / cols
    pad = 18.0 if rows_n == 1 else 12.0
    accent_gap = 12.0 if rows_n == 1 else 9.0
    inner = card_w - 2 * pad
    avail_all = h - (cap_h + 10 if caption else 0)
    card_room = (avail_all - (rows_n - 1) * gap) / rows_n - 2 * pad - accent_gap - 10
    delta_room = max(24.0, min(56.0, card_room * 0.2)) if any(s.get("delta") for s in stats) else 0.0
    value_room = min(90.0, (card_room - delta_room) * 0.56)
    label_room = min(110.0, (card_room - delta_room) * 0.44)
    value_frames = [(TextFrame([para(str(s.get("value", "")))], deck.spec("big_number"), name=f"Value {i + 1}"), inner, value_room) for i, s in enumerate(stats)]
    value_size = shared_size(deck, value_frames, where=f"{title}: numbers")
    value_h = max(fit_box(deck, f, fw, fh, where="number")[1] for f, fw, fh in value_frames)
    label_frames = [(TextFrame([para(str(s.get("label", "")))], deck.spec("big_label"), name=f"Label {i + 1}"), inner, label_room) for i, s in enumerate(stats)]
    label_size = shared_size(deck, label_frames, where=f"{title}: number labels")
    label_h = max(fit_box(deck, f, fw, fh, where="label")[1] for f, fw, fh in label_frames)
    delta_frames = []
    for i, s in enumerate(stats):
        delta = s.get("delta")
        if delta:
            tone = s.get("tone", "neutral")
            color = {"positive": p.positive, "negative": p.negative}.get(tone, p.muted)
            mark = _direction(s)
            delta_frames.append((TextFrame([para(f"{mark} {delta}".strip())], deck.spec("big_delta").scaled(color=color), name=f"Delta {i + 1}"), inner, delta_room))
        else:
            delta_frames.append(None)
    present = [d for d in delta_frames if d]
    delta_h = 0.0
    if present:
        shared_size(deck, present, where=f"{title}: changes")
        delta_h = max(fit_box(deck, f, fw, fh, where="change")[1] for f, fw, fh in present)
    card_h = pad + accent_gap + value_h + 4 + label_h + (6 + delta_h if delta_h else 0) + pad
    avail = h - (cap_h + 10 if caption else 0)
    block = rows_n * card_h + (rows_n - 1) * gap
    if block > avail:
        raise FitError(f"{title}: the number cards need {block:.0f} pt of {avail:.0f} pt; shorten the labels", where=title)
    top0 = y + (avail - block) / 2
    from .slide import Shape, NO_LINE

    for i in range(n):
        cx = x + (i % cols) * (card_w + gap)
        top = top0 + (i // cols) * (card_h + gap)
        _card(deck, slide, (cx, top, card_w, card_h), name=f"Card {i + 1}")
        deck.add_shape(slide, (cx + pad + 7.2, top + pad, 32, 4), "rect", fill=Fill(p.accent), name=f"Card {i + 1} Accent", role="decoration")
        cy = top + pad + accent_gap
        vf = value_frames[i][0]
        vf.layout = vf.lay_out(inner, value_h, value_size, deck.ctx)
        slide.add(Shape(cx + pad, cy, inner, value_h, name=f"Value {i + 1}", text=vf, fill=Fill(None), stroke=NO_LINE, role="big_number"))
        cy += value_h + 4
        lf = label_frames[i][0]
        lf.layout = lf.lay_out(inner, label_h, label_size, deck.ctx)
        slide.add(Shape(cx + pad, cy, inner, label_h, name=f"Label {i + 1}", text=lf, fill=Fill(None), stroke=NO_LINE, role="big_label"))
        cy += label_h + 6
        if delta_frames[i]:
            df = delta_frames[i][0]
            df.layout = df.lay_out(inner, delta_h, df.layout.size, deck.ctx)
            slide.add(Shape(cx + pad, cy, inner, delta_h, name=f"Delta {i + 1}", text=df, fill=Fill(None), stroke=NO_LINE, role="big_delta"))
    if caption:
        deck.add_text(slide, (x, y + h - cap_h, w, cap_h), [caption], "caption", name="Caption")
    _notes(deck, slide, notes)
    return [slide]


def _label_column(deck, labels, w: float, row_h: float, role: str, where: str):
    frames = [(TextFrame([para(str(t))], deck.spec(role), anchor="ctr", name=f"Label {i + 1}"), w, row_h) for i, t in enumerate(labels)]
    size = shared_size(deck, frames, where=where)
    return frames, size


@_whole_slides
def bar_chart(deck, title, items, *, unit: str = "", series=None, highlight=None, caption=None, notes=None,
              kicker=None, value_text=None) -> list:
    """Horizontal bars drawn with shapes (editable, no chart data).
    items: [{"label": str, "value": number, "display": optional str}] or, with series=["2025", "2026"],
    [{"label": str, "values": [a, b], "display": optional [str, str]}]. The axis starts at zero."""
    if not items:
        raise ValueError("bar_chart needs items")
    if len(items) > 10:
        raise FitError(f"{title}: at most 10 bars fit on one slide; use a table or group the rest", where=title)
    p = deck.style.palette
    slide = deck.new_slide("title_only", component="bar_chart")
    heading(deck, slide, title, kicker=kicker)
    x, y, w, h = content_box(deck)
    paired = series is not None and len(series) == 2
    legend_h = 26.0 if paired else 0.0
    cap_h = 0.0
    if caption:
        _l, cap_h = fit_box(deck, deck.frame([caption], "caption"), w, 56, where="caption")
    area_h = h - legend_h - (cap_h + 8 if caption else 0)
    n = len(items)
    row_h = min(52.0 if not paired else 60.0, area_h / n)
    label_w = w * 0.28
    value_w = 96.0
    bar_x0 = x + label_w + 10
    bar_w = w - label_w - 10 - value_w - 8
    labels = [str(it.get("label", "")) for it in items]
    label_frames, label_size = _label_column(deck, labels, label_w, row_h, "chart_label", f"{title}: bar labels")
    values = []
    displays = []
    for it in items:
        if paired:
            vals = [float(v) for v in it.get("values", [0, 0])]
            if len(vals) != 2:
                raise ValueError(f"{title}: with two series every bar needs two values ({it.get('label', '')!r})")
            disp = it.get("display") or [f"{v:g}{unit}" for v in vals]
        else:
            vals = [float(it.get("value", 0))]
            disp = [it.get("display") or (value_text(vals[0]) if value_text else f"{vals[0]:g}{unit}")]
        values.append(vals)
        displays.append([str(d) for d in disp])
    flat = [v for vs in values for v in vs]
    vmax = max(max(flat), 0.0)
    vmin = min(min(flat), 0.0)
    span = (vmax - vmin) or 1.0
    zero_x = bar_x0 + bar_w * (-vmin / span)
    top = y + legend_h + max(0.0, (area_h - row_h * n) / 2)
    from .slide import Shape, NO_LINE

    if paired:
        for k, name in enumerate(series):
            color = p.muted if k == 0 else p.accent
            lx = x + w - 220 + k * 110
            deck.add_shape(slide, (lx, y + 6, 14, 14), "rect", fill=Fill(color), name=f"Legend {k + 1} Key", role="legend")
            deck.add_text(slide, (lx + 18, y, 90, 26), [str(name)], "chart_label", anchor="ctr", name=f"Legend {k + 1}", required=False)
    value_spec = deck.spec("chart_value")
    # Paired bars: each value sits beside its own bar in a box as tall as the bar plus half the 4 pt
    # gap on each side, so the two boxes of a row touch without overlapping.
    pair_h = row_h * 0.32 + 4
    value_ins = Insets(4.0, 0.0, 4.0, 0.0) if paired else Insets()
    value_frames = []
    for i, ds in enumerate(displays):
        for k, d in enumerate(ds):
            value_frames.append((TextFrame([para(d)], value_spec, insets=value_ins, anchor="ctr", name=f"Value {i + 1}.{k + 1}"),
                                 value_w, pair_h if paired else row_h))
    value_size = shared_size(deck, value_frames, where=f"{title}: bar values")
    deck.add_line(slide, zero_x, top, zero_x, top + row_h * n, Stroke(p.line, 1.0), name="Axis", role="axis")
    vi = 0
    for i, it in enumerate(items):
        ry = top + i * row_h
        lf = label_frames[i][0]
        lf.spec = lf.spec.scaled(align="r")
        lf.layout = lf.lay_out(label_w, row_h, label_size, deck.ctx)
        slide.add(Shape(x, ry, label_w, row_h, name=f"Bar Label {i + 1}", text=lf, fill=Fill(None), stroke=NO_LINE, role="chart_label"))
        n_bars = len(values[i])
        thickness = row_h * (0.56 if n_bars == 1 else 0.32)
        offset = (row_h - thickness * n_bars - (4 if n_bars == 2 else 0)) / 2
        for k, v in enumerate(values[i]):
            by = ry + offset + k * (thickness + 4)
            length = bar_w * abs(v) / span
            bx = zero_x if v >= 0 else zero_x - length
            if paired:
                color = p.muted if k == 0 else p.accent
            else:
                color = p.accent if (highlight is None or highlight == i) else p.surface_alt
                if highlight is not None and highlight != i and p.dark:
                    color = p.line
            if length > 0.5:
                deck.add_shape(slide, (bx, by, length, thickness), "rect", fill=Fill(color), name=f"Bar {i + 1}.{k + 1}", role="bar")
            vf = value_frames[vi][0]
            vi += 1
            vh = pair_h if paired else row_h
            vy = by - 2 if paired else ry
            if v >= 0:
                vx = bx + length + 6
            else:
                # Negative bars grow left towards the labels; their value goes right of the axis.
                vx = zero_x + 6
                vf.spec = vf.spec.scaled(color=p.negative)
            vf.spec = vf.spec.scaled(align="l")
            vw = value_w
            vx = min(vx, x + w - vw)
            vf.layout = vf.lay_out(vw, vh, value_size, deck.ctx)
            slide.add(Shape(vx, vy, vw, vh, name=f"Bar Value {i + 1}.{k + 1}", text=vf, fill=Fill(None), stroke=NO_LINE, role="chart_value"))
    if caption:
        deck.add_text(slide, (x, y + h - cap_h, w, cap_h), [caption], "caption", name="Caption")
    _notes(deck, slide, notes)
    return [slide]


STATUS_COLORS = ("positive", "warning", "negative")


@_whole_slides
def progress(deck, title, items, *, caption=None, notes=None, kicker=None) -> list:
    """Progress bars: [{"label": str, "ratio": 0.82, "display": "82%", "status": "ok"|"watch"|"risk",
    "detail": optional str}]. Ratios above 1 fill the bar and show the real percentage."""
    if not items:
        raise ValueError("progress needs items")
    if len(items) > 8:
        raise FitError(f"{title}: at most 8 progress bars fit on one slide", where=title)
    p = deck.style.palette
    slide = deck.new_slide("title_only", component="progress")
    heading(deck, slide, title, kicker=kicker)
    x, y, w, h = content_box(deck)
    cap_h = 0.0
    if caption:
        _l, cap_h = fit_box(deck, deck.frame([caption], "caption"), w, 56, where="caption")
    area_h = h - (cap_h + 8 if caption else 0)
    n = len(items)
    row_h = min(62.0, area_h / n)
    label_w = w * 0.30
    status_w = 84.0 if any(it.get("status") for it in items) else 0.0
    pct_w = 76.0
    track_x = x + label_w + 12
    track_w = w - label_w - 12 - pct_w - 8 - (status_w + 8 if status_w else 0)
    from .slide import Shape, NO_LINE

    label_paras = []
    for it in items:
        ps = [para(str(it.get("label", "")))]
        if it.get("detail"):
            ps.append(para([Run(str(it["detail"]), scale=0.78, color=p.muted)], space_before=0.1))
        label_paras.append(ps)
    label_frames = [(TextFrame(ps, deck.spec("chart_label").scaled(max_lines=2), anchor="ctr", name=f"Label {i + 1}"), label_w, row_h) for i, ps in enumerate(label_paras)]
    label_size = shared_size(deck, label_frames, where=f"{title}: progress labels")
    pct_frames = [(TextFrame([para(str(it.get("display") or f"{float(it.get('ratio', 0)) * 100:.0f}%"))], deck.spec("chart_value").scaled(align="r"), anchor="ctr", name=f"Percent {i + 1}"), pct_w, row_h) for i, it in enumerate(items)]
    pct_size = shared_size(deck, pct_frames, where=f"{title}: percentages")
    status_frames = []
    if status_w:
        for i, it in enumerate(items):
            st = it.get("status")
            word = {"ok": i18n.text("on_track", deck.lang), "watch": i18n.text("watch", deck.lang), "risk": i18n.text("risk", deck.lang)}.get(st, "")
            status_frames.append((TextFrame([para(word)], deck.spec("kicker").scaled(color=p.on_accent if st else p.muted, align="ctr"), anchor="ctr", insets=Insets(4, 1, 4, 1), name=f"Status {i + 1}"), status_w, 24.0))
        shared_size(deck, status_frames, where=f"{title}: status")
    track_h = min(16.0, row_h * 0.3)
    rows_top = y + max(0.0, (area_h - row_h * n) / 2)
    for i, it in enumerate(items):
        ry = rows_top + i * row_h
        lf = label_frames[i][0]
        lf.layout = lf.lay_out(label_w, row_h, label_size, deck.ctx)
        slide.add(Shape(x, ry, label_w, row_h, name=f"Progress Label {i + 1}", text=lf, fill=Fill(None), stroke=NO_LINE, role="chart_label"))
        ty = ry + (row_h - track_h) / 2
        deck.add_shape(slide, (track_x, ty, track_w, track_h), "roundRect", fill=Fill(p.surface_alt), adjust={"adj": 50000}, name=f"Track {i + 1}", role="track")
        ratio = max(0.0, float(it.get("ratio", 0) or 0))
        status = it.get("status")
        color = {"ok": p.positive, "watch": p.warning, "risk": p.negative}.get(status, p.accent)
        fill_w = track_w * min(ratio, 1.0)
        if fill_w > 0.5:
            fill_w = max(fill_w, track_h)
            deck.add_shape(slide, (track_x, ty, fill_w, track_h), "roundRect", fill=Fill(color), adjust={"adj": 50000}, name=f"Fill {i + 1}", role="bar")
        pf = pct_frames[i][0]
        pf.layout = pf.lay_out(pct_w, row_h, pct_size, deck.ctx)
        slide.add(Shape(track_x + track_w + 8, ry, pct_w, row_h, name=f"Percent {i + 1}", text=pf, fill=Fill(None), stroke=NO_LINE, role="chart_value"))
        if status_w and status:
            sf = status_frames[i][0]
            sf.layout = sf.lay_out(status_w, 24.0, sf.layout.size, deck.ctx)
            slide.add(Shape(x + w - status_w, ry + (row_h - 24) / 2, status_w, 24.0, name=f"Status {i + 1}", text=sf, fill=Fill(color),
                            stroke=NO_LINE, geom="roundRect", adjust={"adj": 50000}, role="status"))
    if caption:
        deck.add_text(slide, (x, y + h - cap_h, w, cap_h), [caption], "caption", name="Caption")
    _notes(deck, slide, notes)
    return [slide]


# --------------------------------------------------------------------------- table


NEUTRAL_CELLS = {"", "—", "–", "-", "−", "/", "N/A", "n/a", "NA", "无", "なし", "없음", "…"}


SHORT_CELL = 8  # cells of at most this many characters are kept on one line when the table allows
EMPTY_CELL_LINE = 22.0  # points; LibreOffice's line height for an empty cell (default 18 pt text)


def _with_floors(widths: list, floors: list) -> list:
    """Raise columns below their floor and take the difference from the others in proportion to
    their slack; the total stays the same (sum(floors) must not exceed it)."""
    deficit = sum(max(0.0, f - wd) for wd, f in zip(widths, floors))
    if deficit <= 0:
        return list(widths)
    raised = [max(wd, f) for wd, f in zip(widths, floors)]
    slack = [wd - f for wd, f in zip(raised, floors)]
    total = sum(slack)
    return [wd - deficit * s / total for wd, s in zip(raised, slack)] if total > 0 else raised


def _is_numeric(text: str) -> bool:
    return bool(NUMERIC_CELL.match(text or "")) and any(ch.isdigit() for ch in text)


@_whole_slides
def table(deck, title, columns, rows, *, align=None, weights=None, highlight_rows=(), total_row=False, caption=None,
          notes=None, kicker=None, header_fill=None) -> list:
    """A native table. Numeric columns are right-aligned. Long tables continue on extra slides with
    the header repeated; row heights are computed from the wrapped text, since viewers grow rows to
    fit their text."""
    columns = [str(c) for c in columns]
    rows = [[("" if v is None else str(v)) for v in r] for r in rows]
    ncol = len(columns)
    if ncol == 0 or any(len(r) != ncol for r in rows):
        raise ValueError("every row needs one value per column")
    if ncol > 7:
        raise FitError(f"{title}: at most 7 columns fit on a slide; split the table", where=title)
    p = deck.style.palette
    x, y, w, h = content_box(deck)
    cap_h = 0.0
    if caption:
        _l, cap_h = fit_box(deck, deck.frame([caption], "caption"), w, 56, where="caption")
    avail_h = h - (cap_h + 8 if caption else 0)
    if align is None:
        align = []
        for c in range(ncol):
            body = [r[c].strip() for r in rows if r[c].strip() not in NEUTRAL_CELLS]
            if total_row and rows and c == 0:
                body = body[:-1] if body else body
            align.append("r" if body and all(_is_numeric(v) for v in body) else "l")
    head_spec = deck.spec("table_header")
    body_spec = deck.spec("table_body")
    ins = Insets(8, 5, 8, 5)
    # Column widths: by weight or by the longest single-line text, within limits.
    if weights is None:
        natural = []
        for c in range(ncol):
            texts = [columns[c]] + [r[c] for r in rows]
            widest = max(deck.ctx.model.width(t, body_spec.size, body_spec.family, c == 0 and False) for t in texts)
            head_w = deck.ctx.model.width(columns[c], head_spec.size, head_spec.family, True)
            natural.append(min(max(widest, head_w) + ins.left + ins.right + 4, w * 0.55))
        weights = natural
    total_weight = sum(weights) or 1.0
    col_w = [max(56.0, w * wt / total_weight) for wt in weights]
    scale = w / sum(col_w)
    col_w = [cw * scale for cw in col_w]
    # Column floors, taking the room from columns with slack: every column holds its longest word
    # at the minimum sizes (or FitError), and short cells ("【要確認】") stay on one line when the
    # table is wide enough, at the preferred size if possible.
    def cell_need(text: str, spec, size: float, whole: bool) -> float:
        f = TextFrame([para(text)], spec)
        need = f.longest_word(size, deck.ctx)
        if whole and len(text.strip()) <= SHORT_CELL:
            need = max([need] + [ln.width for ln in f.lay_out(10_000.0, 10_000.0, size, deck.ctx).lines])
        return need

    def floors_at(size_body: float, whole: bool) -> list:
        size_head = max(head_spec.min_size, min(head_spec.size, size_body + 1))
        out = []
        for c in range(ncol):
            need = cell_need(columns[c], head_spec, size_head, whole)
            for r in rows:
                need = max(need, cell_need(r[c], body_spec.scaled(bold=True), size_body, whole))
            out.append(need / WIDTH_SAFETY + ins.left + ins.right + 1.0)
        return out

    floors = floors_at(body_spec.min_size, False)
    if sum(floors) > w + 1e-6:
        worst = max(range(ncol), key=lambda c: floors[c] - col_w[c])
        raise FitError(
            f"{title}: the longest words of the {ncol} columns need {sum(floors):.0f} pt but the table is {w:.0f} pt wide; "
            f"shorten long words (for example in the column {columns[worst]!r}) or use fewer columns",
            where=title,
        )
    for candidate in (floors_at(body_spec.size, True), floors_at(body_spec.min_size, True), floors):
        if sum(candidate) <= w + 1e-6:
            col_w = _with_floors(col_w, candidate)
            break

    def build_rows(size_body: float, size_head: float):
        heights = []
        frames = []
        head = []
        hh = 0.0
        broke = False
        for c in range(ncol):
            f = TextFrame([para(columns[c])], head_spec.scaled(align=align[c]), insets=ins, anchor="ctr", name="Header")
            lay = f.lay_out(col_w[c], 10_000.0, size_head, deck.ctx)
            broke = broke or any(ln.broke_word for ln in lay.lines)
            hh = max(hh, lay.height / HEIGHT_FILL + ins.top + ins.bottom)
            head.append(f)
        heights.append(max(hh, size_head * 2.0))
        frames.append(head)
        for ri, r in enumerate(rows):
            line = []
            rh = 0.0
            is_total = total_row and ri == len(rows) - 1
            for c in range(ncol):
                spec = body_spec.scaled(align=align[c], bold=is_total or body_spec.bold)
                f = TextFrame([para(r[c])], spec, insets=ins, anchor="ctr", name="Cell")
                lay = f.lay_out(col_w[c], 10_000.0, size_body, deck.ctx)
                broke = broke or any(ln.broke_word for ln in lay.lines)
                rh = max(rh, lay.height / HEIGHT_FILL + ins.top + ins.bottom)
                line.append(f)
            floor = size_body * 1.9
            if any(not v.strip() for v in r):
                # LibreOffice gives an empty cell the natural line height of the presentation's
                # default 18 pt text, not the exact pitch or the cell's size (measured: +2 pt at
                # 14 pt, +0.86 pt at 12.5 pt; 18 pt x 1.2 = 21.6 pt), so leave room for it.
                floor = max(floor, size_body * 1.5 + ins.top + ins.bottom + 2.0, EMPTY_CELL_LINE + ins.top + ins.bottom)
            heights.append(max(rh, floor))
            frames.append(line)
        return frames, heights, broke

    sizes = TextFrame([para("x")], body_spec).sizes()
    chosen = None
    for size in sizes:
        hsize = max(head_spec.min_size, min(head_spec.size, size + 1))
        frames, heights, broke = build_rows(size, hsize)
        if not broke and sum(heights) <= avail_h:
            chosen = (size, hsize, frames, heights, [list(range(len(rows)))])
            break
    if chosen is None:
        size = sizes[-1]
        hsize = max(head_spec.min_size, min(head_spec.size, size + 1))
        frames, heights, _broke = build_rows(size, hsize)
        head_h = heights[0]
        if any(head_h + rh > avail_h for rh in heights[1:]):
            raise FitError(f"{title}: a table row is taller than the slide even at {size:g} pt; shorten the cell text", where=title)
        pages = []
        current: list = []
        used = head_h
        for ri, rh in enumerate(heights[1:]):
            if used + rh > avail_h and current:
                pages.append(current)
                current = []
                used = head_h
            current.append(ri)
            used += rh
        if current:
            pages.append(current)
        k = len(pages)
        weights_rows = heights[1:]
        parts = _balanced(list(range(len(rows))), weights_rows, k, lambda part: head_h + sum(weights_rows[i] for i in part) <= avail_h)
        chosen = (size, hsize, frames, heights, parts)
    size, hsize, frames, heights, parts = chosen
    slides = []
    from .slide import Shape  # noqa: F401

    for k, part in enumerate(parts):
        slide = deck.new_slide("title_only", component="table", page=k + 1, pages=len(parts))
        heading(deck, slide, title if k == 0 else i18n.continued(title, deck.lang), kicker=kicker)
        row_idx = [0] + [i + 1 for i in part]
        cells = []
        rheights = []
        for ri in row_idx:
            line = []
            for c in range(ncol):
                frame = frames[ri][c]
                fresh = TextFrame(frame.paragraphs, frame.spec, insets=frame.insets, anchor="ctr", name=frame.name)
                fresh.layout = fresh.lay_out(col_w[c], heights[ri], hsize if ri == 0 else size, deck.ctx)
                fresh.layout.shrunk = (size < body_spec.size)
                if ri == 0:
                    fill = Fill(header_fill or p.accent)
                    borders = {}
                else:
                    data_index = ri - 1
                    is_total = total_row and data_index == len(rows) - 1
                    banded = (data_index % 2 == 1)
                    fill_color = p.surface if banded else p.background
                    if data_index in highlight_rows:
                        fill_color = p.surface_alt
                    fill = Fill(fill_color)
                    borders = {"b": Stroke(p.line, 0.75)}
                    if is_total:
                        borders = {"t": Stroke(p.text, 1.25), "b": Stroke(p.line, 0.75)}
                line.append(Cell(text=fresh, fill=fill, borders=borders, anchor="ctr"))
            cells.append(line)
            rheights.append(heights[ri])
        tbl = Table(x, y, sum(col_w), sum(rheights), name="Table", col_widths=list(col_w), row_heights=rheights, rows=cells,
                    header_rows=1, band_rows=False)
        deck.add_table(slide, tbl)
        if caption and k == len(parts) - 1:
            deck.add_text(slide, (x, y + h - cap_h, w, cap_h), [caption], "caption", name="Caption")
        if k == 0:
            _notes(deck, slide, notes)
        else:
            _continued_notes(deck, slide, k)
        slides.append(slide)
    return slides


# --------------------------------------------------------------------------- time


@_whole_slides
def timeline(deck, title, events, *, notes=None, kicker=None, max_per_slide: int = 5) -> list:
    """Milestones along a horizontal line: [{"time": "2027-03", "label": "...", "detail": optional}]."""
    if not events:
        raise ValueError("timeline needs events")
    pages = (len(events) + max_per_slide - 1) // max_per_slide
    per = (len(events) + pages - 1) // pages
    chunks = [events[i:i + per] for i in range(0, len(events), per)]
    p = deck.style.palette
    slides = []
    from .slide import Shape, NO_LINE

    for k, chunk in enumerate(chunks):
        slide = deck.new_slide("title_only", component="timeline", page=k + 1, pages=len(chunks))
        heading(deck, slide, title if k == 0 else i18n.continued(title, deck.lang), kicker=kicker)
        x, y, w, h = content_box(deck)
        n = len(chunk)
        col_w = w / n
        time_frames = [(TextFrame([para(str(e.get("time", "")))], deck.spec("kicker").scaled(align="ctr"), anchor="b", name=f"Time {i + 1}"), col_w - 12, 52.0) for i, e in enumerate(chunk)]
        tsize = shared_size(deck, time_frames, where=f"{title}: dates")
        label_frames = [(TextFrame([para(str(e.get("label", "")))], deck.spec("card_title").scaled(align="ctr"), name=f"Event {i + 1}"), col_w - 12, 90.0) for i, e in enumerate(chunk)]
        lsize = shared_size(deck, label_frames, where=f"{title}: milestones")
        label_h = max(fit_box(deck, f, fw, fh, where="milestone")[1] for f, fw, fh in label_frames)
        detail_room = h - 70 - 18 - label_h - 6
        detail_frames = [(TextFrame([para(str(e.get("detail", "")))], deck.spec("card_body").scaled(align="ctr", color=p.muted), name=f"Detail {i + 1}"), col_w - 12, detail_room) for i, e in enumerate(chunk) if e.get("detail")]
        dsize = shared_size(deck, detail_frames, where=f"{title}: details") if detail_frames else 0
        detail_h = max([fit_box(deck, f, fw, fh, where="detail")[1] for f, fw, fh in detail_frames] or [0.0])
        for f, fw, fh in detail_frames:
            f.layout = f.lay_out(fw, detail_h, dsize, deck.ctx)
        block = 70 + 18 + label_h + (6 + detail_h if detail_h else 0)
        axis_y = y + max(0.0, (h - block) / 2) + 70
        deck.add_line(slide, x, axis_y, x + w, axis_y, Stroke(p.line, 2.0), name="Timeline Axis", role="axis")
        di = 0
        for i, e in enumerate(chunk):
            cx = x + i * col_w
            center = cx + col_w / 2
            tf = time_frames[i][0]
            tf.layout = tf.lay_out(col_w - 12, 52.0, tsize, deck.ctx)
            slide.add(Shape(cx + 6, axis_y - 60, col_w - 12, 52.0, name=f"Time {i + 1}", text=tf, fill=Fill(None), stroke=NO_LINE, role="kicker"))
            deck.add_shape(slide, (center - 8, axis_y - 8, 16, 16), "ellipse", fill=Fill(p.accent), stroke=Stroke(p.background, 2.0), name=f"Marker {i + 1}", role="marker")
            lf = label_frames[i][0]
            lf.layout = lf.lay_out(col_w - 12, label_h, lsize, deck.ctx)
            slide.add(Shape(cx + 6, axis_y + 18, col_w - 12, label_h, name=f"Event {i + 1}", text=lf, fill=Fill(None), stroke=NO_LINE, role="card_title"))
            if e.get("detail"):
                df = detail_frames[di][0]
                di += 1
                df.layout = df.lay_out(col_w - 12, detail_h, dsize, deck.ctx)
                slide.add(Shape(cx + 6, axis_y + 18 + label_h + 6, col_w - 12, detail_h, name=f"Detail {i + 1}", text=df, fill=Fill(None), stroke=NO_LINE, role="card_body"))
        if k == 0:
            _notes(deck, slide, notes)
        else:
            _continued_notes(deck, slide, k)
        slides.append(slide)
    return slides


@_whole_slides
def gantt(deck, title, periods, tasks, *, notes=None, kicker=None, max_rows: int = 9, caption=None) -> list:
    """Schedule bars: periods are column labels (weeks, months); tasks are
    [{"name": str, "start": index, "end": index (inclusive), "milestone": bool, "owner": optional}]."""
    periods = [str(pd) for pd in periods]
    if not periods or not tasks:
        raise ValueError("gantt needs periods and tasks")
    if len(periods) > 16:
        raise FitError(f"{title}: at most 16 periods fit; use months instead of weeks", where=title)
    for t in tasks:
        s, e = int(t.get("start", 0)), int(t.get("end", t.get("start", 0)))
        if not (0 <= s <= e < len(periods)):
            raise ValueError(f"task {t.get('name')!r}: start and end must be period indexes within 0..{len(periods) - 1}")
    p = deck.style.palette
    pages = (len(tasks) + max_rows - 1) // max_rows
    per = (len(tasks) + pages - 1) // pages
    chunks = [tasks[i:i + per] for i in range(0, len(tasks), per)]
    slides = []
    from .slide import Shape, NO_LINE

    for k, chunk in enumerate(chunks):
        slide = deck.new_slide("title_only", component="gantt", page=k + 1, pages=len(chunks))
        heading(deck, slide, title if k == 0 else i18n.continued(title, deck.lang), kicker=kicker)
        x, y, w, h = content_box(deck)
        cap_h = 0.0
        if caption:
            _l, cap_h = fit_box(deck, deck.frame([caption], "caption"), w, 48, where="caption")
        name_w = w * 0.27
        grid_x = x + name_w + 8
        grid_w = w - name_w - 8
        col_w = grid_w / len(periods)
        head_h = 34.0
        rows_h = h - head_h - (cap_h + 8 if caption else 0)
        row_h = min(40.0, rows_h / max(len(chunk), 1))
        head_frames = [(TextFrame([para(pd)], deck.spec("caption").scaled(align="ctr", bold=True), anchor="ctr", insets=Insets(2, 2, 2, 2), name=f"Period {i + 1}"), col_w, head_h) for i, pd in enumerate(periods)]
        hsize = shared_size(deck, head_frames, where=f"{title}: periods")
        for i, (f, fw, fh) in enumerate(head_frames):
            f.layout = f.lay_out(fw, fh, hsize, deck.ctx)
            slide.add(Shape(grid_x + i * col_w, y, col_w, head_h, name=f"Period {i + 1}", text=f, fill=Fill(p.surface if i % 2 == 0 else p.surface_alt), stroke=NO_LINE, role="caption"))
        deck.add_shape(slide, (grid_x, y + head_h, grid_w, row_h * len(chunk)), "rect", fill=Fill(None), stroke=Stroke(p.line, 0.75), name="Schedule Grid", role="grid")
        for i in range(1, len(periods)):
            gx = grid_x + i * col_w
            deck.add_line(slide, gx, y + head_h, gx, y + head_h + row_h * len(chunk), Stroke(p.line, 0.5, dash="sysDot"), name=f"Grid {i}", role="grid")
        name_frames = [(TextFrame([para(str(t.get("name", "")))], deck.spec("chart_label").scaled(max_lines=2), anchor="ctr", name=f"Task {i + 1}"), name_w, row_h) for i, t in enumerate(chunk)]
        nsize = shared_size(deck, name_frames, where=f"{title}: task names")
        for i, t in enumerate(chunk):
            ry = y + head_h + i * row_h
            nf = name_frames[i][0]
            nf.layout = nf.lay_out(name_w, row_h, nsize, deck.ctx)
            slide.add(Shape(x, ry, name_w, row_h, name=f"Task {i + 1}", text=nf, fill=Fill(None), stroke=NO_LINE, role="chart_label"))
            s, e = int(t.get("start", 0)), int(t.get("end", t.get("start", 0)))
            if t.get("milestone"):
                size = min(row_h * 0.55, 20.0)
                cx = grid_x + (e + 0.5) * col_w
                deck.add_shape(slide, (cx - size / 2, ry + (row_h - size) / 2, size, size), "diamond", fill=Fill(p.accent2), name=f"Milestone {i + 1}", role="bar")
            else:
                bh = row_h * 0.46
                bx = grid_x + s * col_w + 3
                bw = (e - s + 1) * col_w - 6
                deck.add_shape(slide, (bx, ry + (row_h - bh) / 2, bw, bh), "roundRect", fill=Fill(t.get("color") or p.accent), adjust={"adj": 30000}, name=f"Task Bar {i + 1}", role="bar")
        if caption:
            deck.add_text(slide, (x, y + h - cap_h, w, cap_h), [caption], "caption", name="Caption")
        if k == 0:
            _notes(deck, slide, notes)
        else:
            _continued_notes(deck, slide, k)
        slides.append(slide)
    return slides


# --------------------------------------------------------------------------- other slides


@_whole_slides
def quote(deck, text, *, attribution=None, notes=None) -> list:
    W, H = deck.width, deck.height
    mx = _mx(deck)
    p = deck.style.palette
    slide = deck.new_slide("title_only", component="quote")
    tw = _cw(deck) * 0.84
    tx = mx + _cw(deck) * 0.08
    frame = deck.frame([text], "quote", name="Title")
    _l, need = fit_box(deck, frame, tw, H * 0.5, where="quote")
    top = max(H * 0.30, (H - need) / 2 - 20)
    deck.add_text(slide, (tx - 6, top - 116, 150, 112), ["\u201c"], deck.spec("section_number").scaled(color=p.accent, size=100, min_size=72, line_factor=1.0, family=deck.style.heading_family),
                  name="Quote Mark", required=False, insets=Insets(4, 0, 4, 0))
    auto_text(deck, slide, tx, top, tw, need, [text], "quote", name="Title", placeholder=("title", None))
    slide.title = text if isinstance(text, str) else ""
    if attribution:
        auto_text(deck, slide, tx, top + need + 10, tw, 60, ["— " + str(attribution)], "attribution", name="Attribution")
    _notes(deck, slide, notes)
    return [slide]


@_whole_slides
def image_text(deck, title, image, alt, items, *, side="left", heading_text=None, notes=None, focus=(0.5, 0.5), kicker=None) -> list:
    """A picture on one side, points on the other."""
    slide = deck.new_slide("picture", component="image_text")
    heading(deck, slide, title, kicker=kicker)
    x, y, w, h = content_box(deck)
    gap = deck.geometry.gutter
    img_w = (w - gap) * 0.5
    text_w = w - gap - img_w
    img_x = x if side == "left" else x + text_w + gap
    text_x = x + img_w + gap if side == "left" else x
    deck.add_picture(slide, (img_x, y, img_w, h), image, descr=alt, focus=focus, name="Picture",
                     geom="roundRect", adjust={"adj": 4000})
    ty = y
    if heading_text:
        shape = auto_text(deck, slide, text_x, ty, text_w, 80, [heading_text], "card_title", name="Picture Heading")
        ty = shape.y + shape.h + 4
    deck.add_text(slide, (text_x, ty, text_w, y + h - ty), _paras(items, bullet="•"), "body_small", name="Body")
    _notes(deck, slide, notes)
    return [slide]


@_whole_slides
def closing(deck, title=None, *, subtitle=None, contact=None, notes=None) -> list:
    W, H = deck.width, deck.height
    p = deck.style.palette
    slide = deck.new_slide("title", no_footer=True, component="closing")
    tw = _cw(deck) * 0.8
    tx = (W - tw) / 2
    text = title or i18n.text("thanks", deck.lang)
    frame = deck.frame([text], "closing_title", align="ctr", name="Title")
    _l, need = fit_box(deck, frame, tw, H * 0.45, where="closing title")
    sub_need = 0.0
    if subtitle:
        _l2, sub_need = fit_box(deck, deck.frame([subtitle], "cover_subtitle", align="ctr"), tw, 90, where="closing subtitle")
    block = need + (10 + sub_need if subtitle else 0)
    top = (H - block) / 2 - (20 if contact else 0)
    deck.add_shape(slide, (W / 2 - 28, top - 22, 56, 6), "rect", fill=Fill(p.accent), name="Closing Accent", role="decoration")
    auto_text(deck, slide, tx, top, tw, need, [text], "closing_title", align="ctr", name="Title", placeholder=("ctrTitle", None))
    slide.title = text
    if subtitle:
        auto_text(deck, slide, tx, top + need + 10, tw, sub_need, [subtitle], "cover_subtitle", align="ctr", name="Subtitle", placeholder=("subTitle", 1))
    if contact:
        lines = contact if isinstance(contact, list) else [contact]
        deck.add_text(slide, (tx, H - 40 - 22 * len(lines), tw, 22 * len(lines) + 8), [para(str(c)) for c in lines], "cover_meta",
                      align="ctr", anchor="b", name="Contact")
    _notes(deck, slide, notes)
    return [slide]


__all__ = [
    "agenda",
    "auto_text",
    "bar_chart",
    "big_numbers",
    "bullets",
    "closing",
    "comparison",
    "content_box",
    "cover",
    "gantt",
    "heading",
    "image_text",
    "progress",
    "quote",
    "section",
    "shared_size",
    "statement",
    "table",
    "timeline",
    "two_column",
]
