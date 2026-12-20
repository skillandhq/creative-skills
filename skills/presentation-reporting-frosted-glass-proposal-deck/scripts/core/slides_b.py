"""Slides, part two: milestones (proportional timeline) and investment (quote table)."""

from __future__ import annotations

import math

from .guards import units
from .i18n import duration, fmt_date, lab, month_label, note
from .layout import Canvas, columns, para
from .slides import BOTTOM, CONTENT_W, kicker
from .tokens import MARGIN

UNIT_PT = 5.9  # average advance of one layout unit at 12 pt


def milestones(model: dict, pal: dict, lang: str, index: int, foot: str, facts: dict) -> dict:
    cv = Canvas(pal, "milestones", lang)
    cv.page("a")
    ms = model["milestones"]
    top = cv.header(kicker(index, "k_milestones", lang), ms["headline"], "milestones.headline")
    rows = ms["items"]
    n = len(rows)
    start, finish = rows[0]["startObj"], max(r["endObj"] for r in rows)
    total = float((finish - start).days + 1)

    # Proportional timeline: one bar per phase on a shared time axis, month ticks underneath.
    gh = 36.0 + n * 18.0 + 26.0
    cv.pane(MARGIN, top, CONTENT_W, gh, name="Timeline pane")
    label = lab("timeline", lang)
    cv.text(MARGIN + 22.0, top + 10.0, 200.0, 18.0, label.upper() if lang == "en" else label, "kicker", bold=True,
            colour=pal["accent2"], anchor="m", name="Pane label")
    accent = {"b": True, "c": pal["accent"]}
    cv.text(MARGIN + 240.0, top + 10.0, CONTENT_W - 262.0, 18.0,
            [para((facts["kickoff"], {"b": True}), ("   →   ",), (facts["finish"], {"b": True}), ("   ·   ",),
                  (facts["duration"], accent))], "small", align="r", anchor="m", name="Span")
    tx, tw, ty = MARGIN + 22.0, CONTENT_W - 44.0, top + 36.0

    def at(day) -> float:
        return tx + tw * (day - start).days / total

    base = ty + n * 18.0 + 2.0
    cv.line(tx, base, tx + tw, base, alpha=0.7)
    ticks = []
    year, month = start.year, start.month
    while True:
        month += 1
        if month > 12:
            year, month = year + 1, 1
        first = start.replace(year=year, month=month, day=1)
        if first > finish:
            break
        ticks.append(first)
    marks = [(tx, start)] + [(at(d), d) for d in ticks]
    for k, (x, day) in enumerate(marks):
        nxt = marks[k + 1][0] if k + 1 < len(marks) else tx + tw
        if k:
            cv.line(x, ty, x, base, alpha=0.45)
        if nxt - x >= 44.0 and len(marks) <= 14:
            cv.text(x + 4.0, base + 2.0, min(80.0, nxt - x - 4.0), 16.0, month_label(day, lang), "small",
                    colour=pal["muted"], anchor="m", name="Month")
    for i, row in enumerate(rows):
        x0, x1 = at(row["startObj"]), at(row["endObj"]) + tw / total
        cv.shape(x0, ty + i * 18.0 + 4.0, max(8.0, x1 - x0), 10.0, pal["accent"] if i % 2 == 0 else pal["accent2"],
                 geom="round", radius=5.0, name="Phase bar")

    small = n > 4
    cols = columns(MARGIN, CONTENT_W, n, 12.0 if small else 16.0)
    py = top + gh + 14.0
    ph = BOTTOM - py
    pad = 14.0 if small else 20.0
    for i, (x, w) in enumerate(cols):
        row = rows[i]
        cv.pane(x, py, w, ph, name="Milestone pane")
        cv.dot(x + pad, py + 17.0, 8.0, pal["accent"] if i % 2 == 0 else pal["accent2"])
        cv.text(x + pad + 14.0, py + 12.0, w - 2 * pad - 14.0, 18.0, lab("phase", lang) % (i + 1), "small",
                colour=pal["muted"], bold=True, anchor="m", name="Phase")
        cv.text(x + pad, py + 34.0, w - 2 * pad, 40.0, row["name"], "h3", bold=True, src="milestones.items[%d].name" % i,
                name="Milestone", lf=1.15, size=13.0 if small else 15.0, minimum=11.0)
        span = "%s – %s" % (fmt_date(row["startObj"], lang, True), fmt_date(row["endObj"], lang, True))
        cv.text(x + pad, py + 76.0, w - 2 * pad, 18.0, span, "small", bold=True, anchor="m", name="Dates",
                src="milestones.items[%d].start" % i)
        days = (row["endObj"] - row["startObj"]).days + 1
        cv.text(x + pad, py + 94.0, w - 2 * pad, 18.0, duration(days, lang), "small", bold=True, colour=pal["accent"],
                anchor="m", name="Duration")
        cv.line(x + pad, py + 120.0, x + w - pad, py + 120.0)
        cv.text(x + pad, py + 128.0, w - 2 * pad, ph - 140.0, row["deliverable"], "body", colour=pal["muted"],
                src="milestones.items[%d].deliverable" % i, name="Deliverable", lf=1.3, size=11.5 if small else 12.5)
    cv.footer(foot)
    cv.notes = note("milestones", lang)
    return cv.done()


def _lines(text: str, width: float, size: float) -> int:
    return max(1, int(math.ceil(units(text) * UNIT_PT * size / 12.0 / max(20.0, width))))


def _row_height(item: dict, item_w: float) -> float:
    h = 10.0 + _lines(item["name"], item_w - 14.0, 12.0) * 16.0
    if item["detail"]:
        h += _lines(item["detail"], item_w - 14.0, 11.0) * 14.5
    return max(30.0, h)


def _paginate(items: list, item_w: float, cap: float, last_cap: float) -> list:
    pages, current, used = [], [], 0.0
    for item in items:
        h = _row_height(item, item_w)
        if current and used + h > cap:
            pages.append(current)
            current, used = [], 0.0
        current.append((item, h))
        used += h
    pages.append(current)
    if sum(h for _, h in pages[-1]) > last_cap and len(pages[-1]) > 1:
        moved = []
        while sum(h for _, h in pages[-1]) > last_cap and len(pages[-1]) > 1:
            moved.insert(0, pages[-1].pop())
        pages.append(moved)
    return pages


def _table(cv: Canvas, x, y, w, rows, widths, pal, lang) -> None:
    heads = [lab(k, lang) for k in ("th_no", "th_item", "th_qty", "th_unit", "th_price", "th_amount")]
    aligns = ["l", "l", "r", "l", "r", "r"]
    out = [{"h": 28.0, "head": True,
            "cells": [{"s": heads[i], "al": aligns[i], "b": True, "c": pal["accent2"], "sz": 11.0} for i in range(6)]}]
    for item, h in rows:
        name = [para((item["name"], {"b": True}))]
        if item["detail"]:
            name.append(para((item["detail"], {"c": pal["muted"], "sz": 11.0})))
        out.append({"h": round(h, 2), "cells": [
            {"s": "%02d" % item["no"], "al": "l", "c": pal["muted"], "sz": 11.0},
            {"p": name, "al": "l", "sz": 12.0},
            {"s": item["qty"], "al": "r", "sz": 12.0, "mn": 11.0},
            {"s": item["unit"], "al": "l", "c": pal["muted"], "sz": 11.0},
            {"s": item["unitPriceShown"], "al": "r", "sz": 12.0, "mn": 11.0},
            {"s": item["amountShown"], "al": "r", "b": True, "sz": 12.0, "mn": 11.0}]})
    cv.els.append({"t": "table", "x": round(x, 2), "y": round(y, 2), "w": round(w, 2), "cols": widths, "rows": out,
                   "c": pal["ink"], "rule": pal["rule"], "nm": "Quote table", "src": "pricing.items"})


def _total_rows(quote: dict, lang: str) -> list:
    rows = [(lab("subtotal", lang), quote["subtotalShown"])]
    if quote["discount"]:
        d = quote["discount"]
        rows.append(("%s (%s%%)" % (d["label"], d["percent"]) if d["percent"] else d["label"], d["amountShown"]))
    if quote["tax"]:
        t = quote["tax"]
        rows.append(("%s (%s%%)" % (t["label"], t["rate"]), t["amountShown"]))
    return rows


def investment(model: dict, pal: dict, lang: str, index: int, foot: str) -> list:
    quote = model["quote"]
    title = model["pricingHeadline"]
    two = units(title) > 50
    h = BOTTOM - (58.0 + (74.0 if two else 40.0) + (14.0 if two else 18.0))
    narrow_w = 604.0
    side_w = CONTENT_W - narrow_w - 18.0
    narrow = [36.0, 232.0, 40.0, 76.0, 90.0, 102.0]
    wide = [36.0, 452.0, 60.0, 80.0, 100.0, 108.0]
    single = sum(_row_height(i, narrow[1]) for i in quote["items"]) <= h - 56.0
    if single:
        pages = [[(i, _row_height(i, narrow[1])) for i in quote["items"]]]
    else:
        pages = _paginate(quote["items"], wide[1], h - 56.0, h - 56.0 - 84.0)
    note_text = lab("prices_note", lang) % (model["studio"]["name"], fmt_date(model["proposal"]["validObj"], lang))
    if not quote["tax"]:
        note_text += " " + lab("tax_excluded", lang)
    total_label = "%s (%s)" % (lab("total", lang), quote["currency"])
    if lang == "en":
        total_label = total_label.upper()
    slides = []
    for number, rows in enumerate(pages, start=1):
        cv = Canvas(pal, "investment", lang)
        cv.page("b" if number % 2 else "d")
        shown = title if number == 1 else lab("continued", lang) % (title, number, len(pages))
        top = cv.header(kicker(index, "k_investment", lang), shown, "pricing.headline")
        h = BOTTOM - top
        last = number == len(pages)
        if single:
            cv.pane(MARGIN, top, narrow_w, h, name="Quote pane")
            _table(cv, MARGIN + 14.0, top + 12.0, narrow_w - 28.0, rows, narrow, pal, lang)
            sx = MARGIN + narrow_w + 18.0
            cv.pane(sx, top, side_w, h, name="Total pane")
            y = top + 18.0
            for label, value in _total_rows(quote, lang):
                cv.text(sx + 22.0, y, side_w - 44.0 - 100.0, 34.0, label, "small", colour=pal["muted"], anchor="m",
                        name="Sum label", lf=1.2)
                cv.text(sx + side_w - 22.0 - 96.0, y, 96.0, 34.0, value, "body", bold=True, align="r", anchor="m",
                        name="Sum")
                y += 38.0
            cv.line(sx + 22.0, y + 6.0, sx + side_w - 22.0, y + 6.0)
            cv.text(sx + 22.0, y + 20.0, side_w - 44.0, 18.0, total_label, "kicker", bold=True, colour=pal["accent2"],
                    anchor="m", name="Total label")
            cv.text(sx + 22.0, y + 40.0, side_w - 44.0, 50.0, quote["totalShown"], "total", bold=True,
                    colour=pal["accent"], anchor="m", name="Total", lf=1.0, size=30.0, minimum=18.0)
            cv.text(sx + 22.0, top + h - 86.0, side_w - 44.0, 70.0, note_text, "small", colour=pal["muted"], anchor="b",
                    name="Price note", lf=1.3)
        else:
            th = h - (84.0 if last else 0.0)
            cv.pane(MARGIN, top, CONTENT_W, th, name="Quote pane")
            _table(cv, MARGIN + 14.0, top + 12.0, CONTENT_W - 28.0, rows, wide, pal, lang)
            if last:
                sy = top + th + 14.0
                cv.pane(MARGIN, sy, CONTENT_W, 70.0, name="Total pane")
                cells = _total_rows(quote, lang)
                cw = (CONTENT_W - 44.0 - 250.0) / max(1, len(cells))
                for i, (label, value) in enumerate(cells):
                    x = MARGIN + 22.0 + i * cw
                    cv.text(x, sy + 12.0, cw - 12.0, 18.0, label, "small", colour=pal["muted"], anchor="m",
                            name="Sum label")
                    cv.text(x, sy + 32.0, cw - 12.0, 24.0, value, "h3", bold=True, anchor="m", name="Sum")
                tx = MARGIN + CONTENT_W - 22.0 - 250.0
                cv.text(tx, sy + 10.0, 250.0, 16.0, total_label, "kicker", bold=True, colour=pal["accent2"], align="r",
                        anchor="m", name="Total label")
                cv.text(tx, sy + 26.0, 250.0, 38.0, quote["totalShown"], "stat", bold=True, colour=pal["accent"],
                        align="r", anchor="m", name="Total", lf=1.0, size=26.0, minimum=18.0)
        cv.footer(note_text if (last and not single) else foot)
        cv.notes = note("investment", lang)
        slides.append(cv.done())
    return slides
