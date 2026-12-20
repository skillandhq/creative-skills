"""Slides, part three: next steps and the closing slide."""

from __future__ import annotations

from .guards import units
from .i18n import fmt_date, lab, note
from .layout import Canvas, columns, para
from .slides import BOTTOM, CONTENT_W, kicker
from .tokens import MARGIN, SLIDE_H, SLIDE_W


def next_steps(model: dict, pal: dict, lang: str, index: int, foot: str) -> dict:
    cv = Canvas(pal, "next", lang)
    cv.page("d")
    nx = model["next"]
    top = cv.header(kicker(index, "k_next", lang), nx["headline"], "nextSteps.headline")
    n = len(nx["steps"])
    h = min(300.0, BOTTOM - top)
    cols = columns(MARGIN, CONTENT_W, n, 16.0)
    for i, (x, w) in enumerate(cols):
        st = nx["steps"][i]
        cv.pane(x, top, w, h, name="Step pane")
        cv.chip(x + 22.0, top + 20.0, 78.0 if lang != "ja" else 96.0, 22.0, lab("step", lang) % (i + 1))
        th = 48.0 if units(st["title"]) * 8.2 > w - 44.0 else 26.0
        cv.text(x + 22.0, top + 56.0, w - 44.0, th, st["title"], "h3", bold=True, src="nextSteps.steps[%d].title" % i,
                name="Step title", lf=1.2)
        if st["detail"]:
            cv.text(x + 22.0, top + 62.0 + th, w - 44.0, h - 150.0 - th, st["detail"], "body", colour=pal["muted"],
                    src="nextSteps.steps[%d].detail" % i, name="Step text", lf=1.36)
        cv.line(x + 22.0, top + h - 76.0, x + w - 22.0, top + h - 76.0)
        half = (w - 44.0 - 10.0) / 2.0
        for j, (head, value, src) in enumerate(((lab("owner", lang), st["owner"], "owner"),
                                                (lab("due", lang), fmt_date(st["dueObj"], lang), "due"))):
            bx = x + 22.0 + j * (half + 10.0)
            cv.text(bx, top + h - 66.0, half, 16.0, head.upper() if lang == "en" else head, "kicker", bold=True,
                    colour=pal["accent2"], anchor="m", name="Step label")
            cv.text(bx, top + h - 48.0, half, 34.0, value, "body", bold=True, anchor="t",
                    src="nextSteps.steps[%d].%s" % (i, src), name="Step value", lf=1.15, size=12.0)
    sy = top + h + 14.0
    if BOTTOM - sy >= 40.0:
        studio, p = model["studio"], model["proposal"]
        cv.pane(MARGIN, sy, CONTENT_W, 44.0, name="Contact pane")
        reach = "   ·   ".join(v for v in (studio["contact"], studio["email"], studio["phone"]) if v)
        cv.text(MARGIN + 22.0, sy, CONTENT_W - 300.0, 44.0,
                [para((lab("contact", lang) + "   ", {"b": True, "c": pal["accent2"]}), (reach,))], "body", anchor="m",
                name="Contact")
        cv.text(MARGIN + CONTENT_W - 262.0, sy, 240.0, 44.0,
                [para((lab("valid_until", lang) + "  ",), (fmt_date(p["validObj"], lang), {"b": True, "c": pal["accent"]}))],
                "body", align="r", anchor="m", name="Validity")
    cv.footer(foot)
    cv.notes = note("next", lang)
    return cv.done()


def payment(model: dict, pal: dict, lang: str, index: int, foot: str) -> dict:
    cv = Canvas(pal, "payment", lang)
    cv.page("c")
    quote = model["quote"]
    title = "%s · %s %s" % (lab("payment_schedule", lang), lab("total", lang), quote["totalShown"])
    top = cv.header(kicker(index, "k_payment", lang), title, "pricing.payment")
    h = BOTTOM - top
    pays, terms = quote["payment"], quote["terms"]
    lw = 520.0 if (pays and terms) else CONTENT_W
    if pays:
        n, gap = len(pays), 12.0
        rh = min(118.0, (h - gap * (n - 1)) / n)
        for i, pay in enumerate(pays):
            y = top + i * (rh + gap)
            cv.pane(MARGIN, y, lw, rh, name="Payment pane")
            cv.text(MARGIN + 22.0, y, 84.0, rh, pay["percent"] + "%", "stat", bold=True, colour=pal["accent"], anchor="m",
                    name="Share", size=24.0, minimum=16.0, src="pricing.payment[%d].percent" % i)
            body = [para((pay["label"], {"b": True}))]
            if pay["when"]:
                body.append(para((pay["when"], {"c": pal["muted"], "sz": 11.0})))
            cv.text(MARGIN + 112.0, y + 6.0, lw - 290.0, rh - 12.0, body, "num", anchor="m",
                    src="pricing.payment[%d].label" % i, name="Instalment", lf=1.3)
            cv.text(MARGIN + lw - 172.0, y, 150.0, rh, pay["amountShown"], "h3", bold=True, align="r", anchor="m",
                    name="Instalment amount")
        h = n * rh + (n - 1) * gap
    if terms:
        rx = MARGIN + lw + 18.0 if pays else MARGIN
        rw = CONTENT_W - lw - 18.0 if pays else CONTENT_W
        k = len(terms)
        if not pays:
            h = min(h, 52.0 + k * 64.0)
        cv.pane(rx, top, rw, h, name="Terms pane")
        text = lab("terms", lang)
        cv.text(rx + 22.0, top + 14.0, rw - 44.0, 18.0, text.upper() if lang == "en" else text, "kicker", bold=True,
                colour=pal["accent2"], anchor="m", name="Pane label")
        rh = (h - 52.0) / k
        for i, term in enumerate(terms):
            y = top + 42.0 + i * rh
            if i:
                cv.line(rx + 22.0, y, rx + rw - 22.0, y, alpha=0.6)
            cv.text(rx + 22.0, y + 3.0, rw - 44.0, rh - 6.0, term, "body", colour=pal["muted"], anchor="m",
                    src="pricing.terms[%d]" % i, name="Term", lf=1.28, size=12.0)
    cv.footer(foot)
    cv.notes = note("payment", lang)
    return cv.done()


def closing(model: dict, pal: dict, lang: str) -> dict:
    cv = Canvas(pal, "closing", lang)
    cv.page("close")
    cl, studio, p = model["closing"], model["studio"], model["proposal"]
    pw, ph = 620.0, 316.0
    px, py = (SLIDE_W - pw) / 2.0, (SLIDE_H - ph) / 2.0 - 8.0
    cv.pane(px - 24.0, py - 24.0, pw + 48.0, ph + 48.0, deep=False, radius=30.0, shadow=False, rot=-3.0,
            name="Back pane")
    cv.pane(px, py, pw, ph, radius=24.0, name="Closing pane")
    label = lab("k_closing", lang)
    cv.text(px + 40.0, py + 26.0, pw - 80.0, 18.0, label.upper() if lang == "en" else label, "kicker", bold=True,
            colour=pal["accent2"], align="c", anchor="m", name="Kicker")
    cv.text(px + 40.0, py + 50.0, pw - 80.0, 80.0, cl["headline"], "title", bold=True, align="c", anchor="m",
            src="closing.headline", name="Title", lf=1.14, size=30.0, minimum=20.0, title=True)
    cv.title = cl["headline"]
    if cl["message"]:
        cv.text(px + 60.0, py + 134.0, pw - 120.0, 58.0, cl["message"], "lead", colour=pal["muted"], align="c", anchor="m",
                src="closing.message", name="Message", lf=1.4, size=13.5)
    cv.line(px + 60.0, py + 204.0, px + pw - 60.0, py + 204.0)
    who = studio["contact"] + (" · " + studio["role"] if studio["role"] else "")
    cv.text(px + 40.0, py + 214.0, pw - 80.0, 26.0, who, "h3", bold=True, align="c", anchor="m", src="studio.contact",
            name="Contact")
    reach = "   ·   ".join(v for v in (studio["email"], studio["phone"], studio["website"]) if v)
    if reach:
        cv.text(px + 40.0, py + 242.0, pw - 80.0, 22.0, reach, "body", align="c", anchor="m",
                src="studio.email", name="Contact details")
    cv.text(px + 40.0, py + 272.0, pw - 80.0, 20.0, "%s %s" % (lab("valid_until", lang), fmt_date(p["validObj"], lang)),
            "small", colour=pal["muted"], align="c", anchor="m", name="Validity")
    tag = studio["name"] + (" — " + studio["tagline"] if studio["tagline"] else "")
    cv.text(MARGIN, SLIDE_H - 36.0, CONTENT_W, 18.0, tag, "small", align="c", anchor="m", src="studio.tagline",
            name="Sender line")
    cv.notes = note("closing", lang)
    return cv.done()
