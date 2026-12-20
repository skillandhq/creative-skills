"""Page sequence of the portfolio: cover, about, list of works, plates, process, record, contact."""

from __future__ import annotations

from . import i18n
from .layout import Page, est_height, initials, pick
from .plates import details, plate, rights_line
from .tokens import MARGIN, PAGE_H, PAGE_W

FULL = PAGE_W - 2 * MARGIN


def _cover(page: Page, m: dict) -> None:
    pal, lang, owner = page.pal, page.lang, m["owner"]
    page.label(MARGIN, MARGIN, 380, "%s  %s" % (i18n.label(lang, "portfolio"), m["year"] or ""))
    size = pick(owner["name"], ((10, 60.0), (14, 52.0), (20, 44.0), (28, 36.0)), 30.0)
    page.text(MARGIN, 130, 392, 150, owner["name"], size, font="serif", lf=1.06, valign="b", min_size=26.0,
              ph="ctrTitle", kind="Title")
    page.line(MARGIN, 300, MARGIN + 48, 300, pal["accent"], 1.5)
    page.text(MARGIN, 316, 392, 30, owner["discipline"], 18.0, font="serif", italic=True, min_size=13.0, lf=1.2,
              kind="Discipline")
    page.text(MARGIN, 356, 350, 62, owner["tagline"], 12.0, color=pal["muted"], lf=1.5, min_size=10.0, kind="Tagline")
    meta = "  \u00b7  ".join(v for v in (owner["location"], m["label"]) if v)
    page.text(MARGIN, PAGE_H - 70, 380, 14, meta, 9.5, color=pal["muted"], nowrap=True, kind="Meta")
    mark = initials(owner["name"])
    if m["cover"]:
        page.framed_picture(496, 40, 408, 428, m["cover"], 16.0)
        page.ellipse(452, 394, 88, pal["accent"])
        page.text(452, 394, 88, 88, mark, 28.0, font="serif", color=pal["onAccent"], align="ctr", valign="ctr",
                  nowrap=True, kind="Seal mark")
    else:
        page.rect(560, 0, 400, PAGE_H, pal["deep"], kind="Panel")
        page.ellipse(630, 140, 260, pal["accent"])
        page.text(630, 140, 260, 260, mark, 92.0, font="serif", color=pal["onAccent"], align="ctr", valign="ctr",
                  nowrap=True, kind="Seal mark")


def _about(page: Page, m: dict) -> None:
    pal, lang, prof = page.pal, page.lang, m["profile"]
    page.label(MARGIN, MARGIN, 300, i18n.label(lang, "about"), ph="title")
    portrait = prof["portrait"]
    w = 344.0 if portrait else 500.0
    steps = ((90, 24.0), (170, 20.0), (260, 17.0), (380, 15.0)) if portrait else ((150, 26.0), (260, 23.0), (400, 20.0))
    size = pick(prof["statement"], steps, 13.5 if portrait else 17.0)
    page.text(MARGIN, 92, w, 360, prof["statement"], size, font="serif", lf=1.42, min_size=12.0, kind="Statement")
    if portrait:
        page.framed_picture(432, 96, 144, 186, portrait, 10.0)
    x, cw, y = 632.0, PAGE_W - MARGIN - 632.0, 96.0
    for label, value in prof["facts"]:
        page.line(x, y, x + cw, y, pal["line"], 0.75)
        page.text(x, y + 10, cw, 14, label.upper(), 9, color=pal["accent"], bold=True, track=120, nowrap=True, kind="Field")
        tall = est_height(value, 12.0, cw, 1.35) > 18
        page.text(x, y + 26, cw, 34 if tall else 18, value, 12.0, min_size=10.0, lf=1.35, kind="Value")
        y += 76 if tall else 60
    if prof["facts"]:
        page.line(x, y, x + cw, y, pal["line"], 0.75)


def _works(page: Page, m: dict) -> None:
    pal, lang, rows = page.pal, page.lang, m["projects"]
    page.label(MARGIN, MARGIN, 300, i18n.label(lang, "portfolio"))
    page.text(MARGIN, 80, 560, 44, i18n.label(lang, "works"), 32.0, font="serif", lf=1.1, nowrap=True, ph="title",
              kind="Title")
    if m["label"]:
        page.text(PAGE_W - MARGIN - 300, 98, 300, 16, m["label"], 10.5, color=pal["muted"], align="r", nowrap=True)
    top = 152.0
    pitch = min(54.0, 328.0 / len(rows))
    size = 18.0 if pitch >= 46 else 15.5
    for i, p in enumerate(rows):
        y = top + i * pitch
        mid = y + (pitch - 24) / 2
        page.line(MARGIN, y, PAGE_W - MARGIN, y, pal["line"], 0.75)
        page.text(MARGIN, mid, 44, 24, "%02d" % p["n"], size - 2, font="serif", color=pal["accent"], valign="ctr",
                  nowrap=True, kind="Number")
        page.text(MARGIN + 52, mid, 396, 24, p["title"], size, font="serif", valign="ctr", nowrap=True, min_size=11.0,
                  kind="Work")
        page.text(516, mid, 170, 24, p["category"], 10.5, color=pal["muted"], valign="ctr", nowrap=True, min_size=9.0)
        page.text(694, mid, 140, 24, p["location"], 10.5, color=pal["muted"], valign="ctr", nowrap=True, min_size=9.0)
        page.text(PAGE_W - MARGIN - 66, mid, 66, 24, p["year"], 10.5, valign="ctr", align="r", nowrap=True)
    end = top + len(rows) * pitch
    page.line(MARGIN, end, PAGE_W - MARGIN, end, pal["line"], 0.75)


def _process(page: Page, m: dict) -> None:
    pal, lang, steps = page.pal, page.lang, m["steps"]
    page.label(MARGIN, MARGIN, 300, i18n.label(lang, "portfolio"))
    page.text(MARGIN, 80, 560, 44, i18n.label(lang, "process"), 32.0, font="serif", lf=1.1, nowrap=True, ph="title",
              kind="Title")
    gap = 36.0
    w = (FULL - gap * (len(steps) - 1)) / len(steps)
    for i, (title, text) in enumerate(steps):
        x = MARGIN + i * (w + gap)
        page.text(x, 186, w, 70, "%02d" % (i + 1), 54.0, font="serif", color=pal["accent"], lf=1.0, nowrap=True,
                  kind="Number")
        page.line(x, 272, x + w, 272, pal["line"], 0.75)
        page.ellipse(x - 3, 269, 6, pal["accent"])
        page.text(x, 292, w, 52, title, 20.0, font="serif", lf=1.2, min_size=13.0, kind="Step")
        page.text(x, 350, w, 130, text, 12.0, color=pal["muted"], lf=1.55, min_size=9.5, kind="Step text")


def _record(page: Page, m: dict) -> None:
    pal, lang, rec = page.pal, page.lang, m["record"]
    page.label(MARGIN, MARGIN, 300, i18n.label(lang, "portfolio"))
    page.text(MARGIN, 80, 560, 44, i18n.label(lang, "record"), 32.0, font="serif", lf=1.1, nowrap=True, ph="title",
              kind="Title")
    cols = [k for k in ("exhibitions", "recognition", "clients") if rec[k]]
    gap = 40.0
    w = (FULL - gap * (len(cols) - 1)) / len(cols)
    for i, key in enumerate(cols):
        x = MARGIN + i * (w + gap)
        page.label(x, 160, w, i18n.label(lang, key))
        page.line(x, 184, x + w, 184, pal["line"], 0.75)
        y = 198.0
        if key == "clients":
            for name in rec[key]:
                page.text(x, y, w, 24, name, 15.0, font="serif", nowrap=True, min_size=10.0, kind="Client")
                y += 38
            continue
        for row in rec[key]:
            page.text(x, y + 2, 40, 16, str(row["year"]), 10.5, color=pal["accent"], bold=True, nowrap=True, kind="Year")
            page.text(x + 48, y, w - 48, 22, row["title"], 15.0, font="serif", nowrap=True, min_size=10.0, kind="Entry")
            page.text(x + 48, y + 24, w - 48, 16, row["where"], 10.5, color=pal["muted"], nowrap=True, min_size=9.0)
            y += 58


def _closing(page: Page, m: dict) -> None:
    pal, lang, c, owner = page.pal, page.lang, m["contact"], m["owner"]
    ink, soft = pal["closingInk"], pal["closingMuted"]
    page.label(MARGIN, MARGIN, 300, i18n.label(lang, "contact"), color=soft)
    line = c["closing_line"] or i18n.label(lang, "closing_default")
    size = pick(line, ((24, 46.0), (40, 38.0), (56, 32.0)), 27.0)
    page.text(MARGIN, 96, 640, 150, line, size, font="serif", color=ink, lf=1.12, valign="b", min_size=22.0,
              ph="title", kind="Title")
    page.line(MARGIN, 270, MARGIN + 48, 270, ink, 1.5)
    page.text(MARGIN, 286, 400, 24, "%s  \u00b7  %s" % (owner["name"], owner["discipline"]), 13.0, font="serif",
              color=ink, italic=True, nowrap=True, min_size=10.0, kind="Signature")
    rows = [(k, c[k]) for k in ("email", "website", "social", "phone") if c[k]]
    for i, (key, value) in enumerate(rows):
        x = MARGIN + (i % 2) * 250
        y = 346 + (i // 2) * 54
        page.text(x, y, 230, 14, i18n.label(lang, key).upper(), 9, color=soft, bold=True, track=120, nowrap=True,
                  kind="Field")
        page.text(x, y + 16, 230, 20, value, 13.0, color=ink, nowrap=True, min_size=9.5, kind="Value")
    if c["availability"]:
        x = 600.0
        page.text(x, 346, 304, 14, i18n.label(lang, "availability").upper(), 9, color=soft, bold=True, track=120,
                  nowrap=True, kind="Field")
        page.text(x, 362, 304, 76, c["availability"], 12.0, color=ink, lf=1.5, min_size=10.0, kind="Value")
    page.ellipse(PAGE_W - MARGIN - 88, MARGIN - 8, 88, pal["closingInk"])
    page.text(PAGE_W - MARGIN - 88, MARGIN - 8, 88, 88, initials(owner["name"]), 28.0, font="serif", color=pal["closing"],
              align="ctr", valign="ctr", nowrap=True, kind="Seal mark")
    page.text(MARGIN, PAGE_H - 50, FULL - 80, 14, i18n.label(lang, "closing_rights").format(name=owner["name"]), 9,
              color=soft, nowrap=True, kind="Rights")


def build_slides(m: dict, pal: dict):
    """Returns (slides, speaker notes, layout errors, smallest font size used)."""
    lang, owner = m["lang"], m["owner"]["name"]
    tag = "%s %s" % (i18n.label(lang, "portfolio"), m["year"]) if m["year"] else i18n.label(lang, "portfolio")
    slides, notes, errors, sizes = [], [], [], []

    def done(page: Page, title: str, note: str, layout: str = "title_only", bg: str = "", kind: str = "") -> None:
        slide = {"layout": layout, "kind": kind, "title": title, "notes": note, "elements": page.elements}
        if bg:
            slide["bg"] = bg
        slides.append(slide)
        notes.append(note)
        sizes.append(page.min_size)

    def new() -> Page:
        return Page(pal, lang, len(slides) + 1)

    page = new()
    _cover(page, m)
    done(page, m["owner"]["name"], i18n.note(lang, "cover", n=len(m["projects"])), "title", kind="cover")
    if m["profile"]["statement"] or m["profile"]["facts"]:
        page = new()
        _about(page, m)
        page.footer(owner, tag)
        done(page, i18n.label(lang, "about"), i18n.note(lang, "about"), kind="about")
    if len(m["projects"]) >= 3:
        page = new()
        _works(page, m)
        page.footer(owner, tag)
        done(page, i18n.label(lang, "works"), i18n.note(lang, "works"), kind="works")
    for p in m["projects"]:
        page = new()
        used = plate(page, lang, p, errors)
        page.footer(owner, tag, left=False)
        image = p["images"][0] if p["images"] else None
        done(page, p["title"], i18n.note(lang, "project", title=p["title"], role=p["role"] or "\u2014",
                                         rights=rights_line(lang, p, image)), kind="plate-" + used)
        if len(p["images"]) > 1:
            page = new()
            details(page, lang, p)
            page.footer(owner, tag)
            done(page, "%s \u2014 %s" % (p["title"], i18n.label(lang, "details")),
                 i18n.note(lang, "details", title=p["title"]), kind="details")
    if m["steps"]:
        page = new()
        _process(page, m)
        page.footer(owner, tag)
        done(page, i18n.label(lang, "process"), i18n.note(lang, "process"), kind="process")
    if any(m["record"].values()):
        page = new()
        _record(page, m)
        page.footer(owner, tag)
        done(page, i18n.label(lang, "record"), i18n.note(lang, "record"), kind="record")
    page = new()
    _closing(page, m)
    done(page, i18n.label(lang, "contact"), i18n.note(lang, "contact"), bg=pal["closing"], kind="closing")
    return slides, notes, errors, min(sizes)
