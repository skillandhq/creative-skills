"""Work plates: one large picture and a quiet caption column per work, plus a details page.

Three plate arrangements keep a rhythm through the deck: a full-height picture on the left, a
picture on a slab on the right, and a wide picture above three caption columns.
"""

from __future__ import annotations

from . import i18n
from .layout import Page, est_height, pick
from .messages import error
from .tokens import MARGIN, PAGE_H, PAGE_W

META_KEYS = ("year", "role", "materials", "dimensions", "location", "client")


def rights_line(lang: str, project: dict, image) -> str:
    parts = [i18n.label(lang, project["rights"])]
    if image is not None:
        if image["credit"]:
            parts.append("%s: %s" % (i18n.label(lang, "photo"), image["credit"]))
        if image["ai"]:
            parts.append(i18n.label(lang, "ai_image"))
    return " \u00b7 ".join(parts)


def _meta_rows(lang: str, project: dict) -> list:
    return [(i18n.label(lang, key), project[key]) for key in META_KEYS if project[key]]


def _meta(page: Page, x: float, y: float, w: float, rows: list, value_size: float = 10.5) -> float:
    """Label and value rows under each other. Returns the y below the last row."""
    pal = page.pal
    label_w = 84.0 if page.lang == "en" else 64.0
    value_w = w - label_w - 8
    for label, value in rows:
        tall = est_height(value, value_size, value_w, 1.3) > value_size * 1.3 + 1
        h = 30.0 if tall else 16.0
        page.text(x, y + 1, label_w, 14, label.upper(), 9, color=pal["muted"], track=60, nowrap=True, kind="Field")
        page.text(x + label_w + 8, y, value_w, h, value, value_size, min_size=9.5, lf=1.3, kind="Value")
        y += h + 5
    return y


def _head(lang: str, project: dict) -> str:
    head = "%02d" % project["n"]
    if project["category"]:
        head += "  \u2014  " + project["category"]
    return head


def _caption_column(page: Page, lang: str, project: dict, x: float, w: float, image, errors: list) -> None:
    pal = page.pal
    page.label(x, MARGIN, w, _head(lang, project))
    size = pick(project["title"], ((16, 30.0), (26, 26.0), (40, 22.0)), 19.0)
    title_h = est_height(project["title"], size, w, 1.14) + 6
    page.text(x, MARGIN + 26, w, title_h, project["title"], size, font="serif", lf=1.14, min_size=18.0, ph="title",
              kind="Title")
    y = MARGIN + 26 + title_h + 12
    page.line(x, y, x + 40, y, pal["accent"], 1.5)
    y = _meta(page, x, y + 16, w, _meta_rows(lang, project))
    credit_y = PAGE_H - 84.0
    if project["description"]:
        top = y + 10
        room = credit_y - 10 - top
        if est_height(project["description"], 9.5, w, 1.45) > room:
            errors.append(error(lang, "TEXT_TOO_LONG", "projects[%d].description" % (project["n"] - 1),
                                "with this many detail rows the column is full"))
        else:
            page.text(x, top, w, room, project["description"], 11.0, min_size=9.5, lf=1.5, kind="Description")
    page.text(x, credit_y, w, 28, rights_line(lang, project, image), 9, color=pal["muted"], lf=1.3, kind="Rights")


def plate(page: Page, lang: str, project: dict, errors: list) -> str:
    """Adds the main plate of one work and returns the arrangement that was used."""
    pal = page.pal
    image = project["images"][0] if project["images"] else None
    col_w = 296.0
    if image is None:
        page.rect(0, 0, 560, PAGE_H, pal["deep"], kind="Panel")
        page.text(MARGIN, 150, 448, 200, "%02d" % project["n"], 168.0, font="serif", color=pal["accent"], lf=1.0,
                  nowrap=True, kind="Number")
        page.text(MARGIN, 372, 448, 16, i18n.label(lang, "image_missing"), 10, color=pal["muted"], nowrap=True)
        _caption_column(page, lang, project, 608.0, col_w, None, errors)
        return "text"
    aspect = image["w"] / float(image["h"])
    if aspect >= 1.5:
        page.picture(0, 0, PAGE_W, 316, image)
        top = 342.0
        page.label(MARGIN, top, 250, _head(lang, project))
        size = pick(project["title"], ((16, 26.0), (30, 22.0)), 19.0)
        page.text(MARGIN, top + 22, 250, 92, project["title"], size, font="serif", lf=1.14, min_size=16.0, ph="title",
                  kind="Title")
        if project["description"]:
            if est_height(project["description"], 9.5, 300, 1.42) > 136:
                errors.append(error(lang, "TEXT_TOO_LONG", "projects[%d].description" % (project["n"] - 1),
                                    "a wide picture leaves room for about half of this"))
            else:
                page.text(340, top, 300, 136, project["description"], 10.5, min_size=9.5, lf=1.48, kind="Description")
        rows = _meta_rows(lang, project)[:5]
        _meta(page, 676, top, PAGE_W - MARGIN - 676, rows, 10.0)
        page.text(MARGIN, PAGE_H - 46, 250, 28, rights_line(lang, project, image), 9, color=pal["muted"], lf=1.3,
                  kind="Rights")
        return "wide"
    if project["n"] % 2 == 1:
        page.picture(0, 0, 560, PAGE_H, image)
        _caption_column(page, lang, project, 608.0, col_w, image, errors)
        return "left"
    page.framed_picture(404, MARGIN, 486, PAGE_H - 2 * MARGIN - 14, image)
    _caption_column(page, lang, project, MARGIN, col_w, image, errors)
    return "right"


def details(page: Page, lang: str, project: dict) -> None:
    """The second and third pictures of a work, with their captions and the maker's note."""
    pal = page.pal
    extras = project["images"][1:3]
    head = "%s  \u2014  %s" % (_head(lang, project).split("  ")[0], i18n.label(lang, "details"))
    page.label(MARGIN, MARGIN, 400, head)
    page.text(MARGIN + 400, MARGIN - 4, PAGE_W - 2 * MARGIN - 400, 22, project["title"], 15.0, font="serif", align="r",
              nowrap=True, min_size=11.0, ph="title", kind="Title")
    top = MARGIN + 34
    full = PAGE_W - 2 * MARGIN
    note = project["note"]
    if len(extras) == 2:
        w = (full - 24) / 2
        h = 292.0 if note else 336.0
        for i, image in enumerate(extras):
            x = MARGIN + i * (w + 24)
            page.picture(x, top, w, h, image)
            page.text(x, top + h + 10, w, 28, image["caption"] or image["alt"], 9.5, color=pal["muted"], lf=1.3,
                      kind="Caption")
        if note:
            page.line(MARGIN, top + h + 48, MARGIN + 40, top + h + 48, pal["accent"], 1.5)
            page.text(MARGIN, top + h + 58, full, 44, note, 12.0, font="serif", italic=True, min_size=10.0, lf=1.4,
                      kind="Note")
        return
    image = extras[0]
    if note:
        w = 548.0
        page.framed_picture(MARGIN, top, w, 348, image)
        x = MARGIN + w + 48
        cw = PAGE_W - MARGIN - x
        page.line(x, top + 8, x + 40, top + 8, pal["accent"], 1.5)
        size = pick(note, ((120, 17.0), (200, 15.0)), 13.0)
        page.text(x, top + 24, cw, 250, note, size, font="serif", italic=True, min_size=11.0, lf=1.45, kind="Note")
        page.text(x, top + 300, cw, 44, image["caption"] or image["alt"], 9.5, color=pal["muted"], lf=1.3,
                  kind="Caption")
    else:
        page.picture(MARGIN, top, full, 348, image)
        page.text(MARGIN, top + 358, full, 16, image["caption"] or image["alt"], 9.5, color=pal["muted"], nowrap=True,
                  kind="Caption")
