"""Slides, part one: cover, at a glance, problem, approach, scope."""

from __future__ import annotations

from .guards import units
from .i18n import fmt_date, lab, note
from .layout import Canvas, columns, para
from .tokens import MARGIN, SLIDE_H, SLIDE_W

CONTENT_W = SLIDE_W - 2 * MARGIN
BOTTOM = SLIDE_H - 50.0


def kicker(index: int, key: str, lang: str) -> str:
    label = lab(key, lang)
    return "%02d  ·  %s" % (index, label.upper() if lang == "en" else label)


def cover(model: dict, pal: dict, lang: str) -> dict:
    cv = Canvas(pal, "cover", lang)
    cv.page("cover")
    p, studio, client = model["proposal"], model["studio"], model["client"]
    cv.text(MARGIN, 34.0, 420.0, 22.0, studio["name"], "num", bold=True, anchor="m", src="studio.name", name="Sender")
    ref = " · ".join(v for v in ((lab("reference", lang) + " " + p["reference"]) if p["reference"] else "",
                                 fmt_date(p["dateObj"], lang)) if v)
    cv.text(SLIDE_W - MARGIN - 360.0, 34.0, 360.0, 22.0, ref, "small", align="r", anchor="m", name="Reference and date")

    # Decorative glass stack on the right; the front pane carries the client's name or logo.
    cv.pane(652.0, 112.0, 214.0, 286.0, deep=False, radius=22.0, rot=-9.0, name="Back pane")
    cv.pane(706.0, 150.0, 204.0, 262.0, deep=False, radius=22.0, rot=7.0, name="Middle pane")
    fx, fy, fw, fh = 640.0, 176.0, 250.0, 212.0
    cv.pane(fx, fy, fw, fh, radius=22.0, name="Front pane")
    cv.text(fx + 22.0, fy + 20.0, fw - 44.0, 18.0, lab("prepared_for", lang).upper() if lang == "en"
            else lab("prepared_for", lang), "kicker", bold=True, anchor="m", name="Front label")
    if client["logo"]:
        box_w, box_h = fw - 44.0, 74.0
        scale = min(box_w / client["logo"]["w"], box_h / client["logo"]["h"])
        w, h = client["logo"]["w"] * scale, client["logo"]["h"] * scale
        cv.els.append({"t": "pic", "slot": "clientLogo", "x": round(fx + 22.0, 2), "y": round(fy + 50.0 + (box_h - h) / 2, 2),
                       "w": round(w, 2), "h": round(h, 2), "alt": client["name"], "nm": "Client logo"})
    else:
        cv.text(fx + 22.0, fy + 46.0, fw - 44.0, 82.0, client["name"], "title", bold=True, anchor="m", src="client.name",
                name="Client name", size=26.0, minimum=16.0, lf=1.1)
    cv.line(fx + 22.0, fy + 142.0, fx + fw - 22.0, fy + 142.0)
    cv.dot(fx + 22.0, fy + 160.0, 8.0)
    cv.text(fx + 38.0, fy + 152.0, fw - 60.0, 24.0, studio["name"], "small", anchor="m", name="Front sender")
    cv.text(fx + 38.0, fy + 176.0, fw - 60.0, 20.0, "%s %s" % (lab("valid_until", lang), fmt_date(p["validObj"], lang)),
            "small", anchor="m", name="Front validity")

    label = lab("proposal_for", lang) % client["name"]
    cv.shape(MARGIN, 139.0, 18.0, 3.0, pal["accent"], geom="round", radius=1.5, name="Kicker mark")
    cv.text(MARGIN + 26.0, 130.0, 500.0, 20.0, label.upper() if lang == "en" else label, "kicker", bold=True, anchor="m",
            name="Kicker")
    cv.text(MARGIN, 158.0, 560.0, 152.0, p["title"], "cover", bold=True, src="proposal.title", name="Title", lf=1.1,
            title=True)
    cv.title = p["title"]
    if p["subtitle"]:
        cv.text(MARGIN, 318.0, 520.0, 66.0, p["subtitle"], "lead", src="proposal.subtitle", name="Subtitle", lf=1.4)

    # Meta strip.
    mx, my, mw, mh = MARGIN, 412.0, 560.0, 82.0
    cv.pane(mx, my, mw, mh, name="Meta pane")
    cells = [(lab("prepared_for", lang), client["contact"] or client["name"], client["role"] or client["name"]),
             (lab("prepared_by", lang), studio["contact"], studio["role"] or studio["name"]),
             (lab("valid_until", lang), fmt_date(p["validObj"], lang), fmt_date(p["dateObj"], lang))]
    for i, (x, w) in enumerate(columns(mx + 20.0, mw - 40.0, 3, 16.0)):
        head, main, sub = cells[i]
        if i:
            cv.line(x - 8.0, my + 16.0, x - 8.0, my + mh - 16.0)
        cv.text(x, my + 12.0, w, 16.0, head, "small", colour=pal["accent2"], bold=True, anchor="m", name="Meta label")
        cv.text(x, my + 30.0, w, 22.0, main, "num", bold=True, anchor="m", name="Meta value")
        if sub and sub != main:
            text = sub if i < 2 else "%s %s" % (lab("date", lang), sub)
            cv.text(x, my + 52.0, w, 18.0, text, "small", colour=pal["muted"], anchor="m", name="Meta detail")
    if p["note"]:
        cv.text(SLIDE_W - MARGIN - 300.0, SLIDE_H - 36.0, 300.0, 18.0, p["note"], "small", align="r", anchor="m",
                src="proposal.note", name="Note")
    cv.notes = note("cover", lang)
    return cv.done()


def summary(model: dict, pal: dict, lang: str, index: int, foot: str, facts: dict) -> dict:
    cv = Canvas(pal, "summary", lang)
    cv.page("a")
    top = cv.header(kicker(index, "k_summary", lang), model["summary"]["headline"], "summary.headline")
    h = BOTTOM - top
    lw = 508.0
    cv.pane(MARGIN, top, lw, h, name="Summary pane")
    stones = model["milestones"]["items"]
    band = 92.0
    cv.text(MARGIN + 26.0, top + 22.0, lw - 52.0, h - band - 34.0, model["summary"]["body"], "lead", src="summary.body",
            name="Summary", lf=1.5, size=15.0, minimum=12.0)
    by = top + h - band
    cv.line(MARGIN + 26.0, by, MARGIN + lw - 26.0, by)
    head = lab("k_milestones", lang)
    cv.text(MARGIN + 26.0, by + 10.0, 300.0, 18.0, head.upper() if lang == "en" else head, "kicker", bold=True,
            colour=pal["accent2"], anchor="m", name="Roadmap label")
    cols = columns(MARGIN + 26.0, lw - 52.0, len(stones), 8.0)
    named = all(units(s["name"]) * 6.4 <= cols[0][1] - 12.0 for s in stones)
    for i, (x, w) in enumerate(cols):
        cv.dot(x, by + 40.0, 7.0, pal["accent"] if i % 2 == 0 else pal["accent2"])
        cv.text(x + 12.0, by + 33.0, w - 12.0, 20.0, stones[i]["name"] if named else "%02d" % (i + 1), "small", bold=True,
                anchor="m",
                name="Roadmap phase", size=11.0)
        cv.text(x + 12.0, by + 54.0, w - 12.0, 18.0, fmt_date(stones[i]["startObj"], lang, True), "small",
                colour=pal["muted"], anchor="m", name="Roadmap start")
    rx, rw, gap = MARGIN + lw + 18.0, CONTENT_W - lw - 18.0, 14.0
    kh = (h - 2 * gap) / 3.0
    rows = [(lab("total_investment", lang), facts["totalShown"], facts["totalSub"]),
            (lab("timeline", lang), facts["duration"], facts["span"]),
            (lab("kickoff", lang), facts["kickoff"], facts["firstStone"])]
    for i, (head, value, sub) in enumerate(rows):
        y = top + i * (kh + gap)
        cv.pane(rx, y, rw, kh, name="Figure pane")
        cv.text(rx + 22.0, y + 12.0, rw - 44.0, 16.0, head.upper() if lang == "en" else head, "kicker", bold=True,
                colour=pal["accent2"], anchor="m", name="Figure label")
        cv.text(rx + 22.0, y + 28.0, rw - 44.0, kh - 58.0, value, "stat", bold=True, colour=pal["accent"], anchor="m",
                name="Figure", lf=1.05, minimum=18.0)
        cv.text(rx + 22.0, y + kh - 28.0, rw - 44.0, 18.0, sub, "small", colour=pal["muted"], anchor="m",
                name="Figure detail")
    cv.footer(foot)
    cv.notes = note("summary", lang)
    return cv.done()


def problem(model: dict, pal: dict, lang: str, index: int, foot: str) -> dict:
    cv = Canvas(pal, "problem", lang)
    cv.page("b")
    pr = model["problem"]
    top = cv.header(kicker(index, "k_problem", lang), pr["headline"], "problem.headline")
    h = BOTTOM - top
    has_ev = bool(pr["evidence"])
    lw = 520.0 if has_ev else CONTENT_W
    n, gap = len(pr["points"]), 12.0
    ph = (h - gap * (n - 1)) / n
    for i, pt in enumerate(pr["points"]):
        y = top + i * (ph + gap)
        cv.pane(MARGIN, y, lw, ph, name="Problem pane")
        cv.chip(MARGIN + 20.0, y + 18.0, 30.0, 22.0, "%d" % (i + 1))
        cv.text(MARGIN + 64.0, y + 14.0, lw - 86.0, 30.0, pt["title"], "h3", bold=True, anchor="m",
                src="problem.points[%d].title" % i, name="Problem title")
        cv.text(MARGIN + 64.0, y + 46.0, lw - 86.0, ph - 58.0, pt["body"], "body", colour=pal["muted"],
                src="problem.points[%d].body" % i, name="Problem text", lf=1.36)
    if has_ev:
        rx, rw = MARGIN + lw + 18.0, CONTENT_W - lw - 18.0
        m = len(pr["evidence"])
        eh = min(150.0, (h - gap * (m - 1)) / m)
        for i, ev in enumerate(pr["evidence"]):
            y = top + i * (eh + gap)
            cv.pane(rx, y, rw, eh, name="Evidence pane")
            cv.text(rx + 20.0, y + 8.0, 112.0, eh - 48.0, ev["value"], "stat", bold=True, colour=pal["accent"], anchor="m",
                    src="problem.evidence[%d].value" % i, name="Figure", lf=1.0, minimum=18.0)
            cv.text(rx + 138.0, y + 8.0, rw - 156.0, eh - 48.0, ev["label"], "body", anchor="m",
                    src="problem.evidence[%d].label" % i, name="Figure label", lf=1.3)
            cv.text(rx + 20.0, y + eh - 40.0, rw - 40.0, 30.0, lab("source", lang) % ev["source"], "small",
                    colour=pal["muted"], anchor="m", src="problem.evidence[%d].source" % i, name="Source", lf=1.15)
    cv.footer(foot)
    cv.notes = note("problem", lang)
    return cv.done()


def solution(model: dict, pal: dict, lang: str, index: int, foot: str) -> dict:
    cv = Canvas(pal, "solution", lang)
    cv.page("c")
    so = model["solution"]
    top = cv.header(kicker(index, "k_solution", lang), so["headline"], "solution.headline")
    if so["summary"]:
        cv.text(MARGIN, top - 6.0, CONTENT_W - 80.0, 44.0, so["summary"], "lead", src="solution.summary", name="Lead",
                lf=1.38)
        top += 50.0
    bottom = BOTTOM
    if so["outcomes"]:
        oh = 52.0
        bottom -= oh + 14.0
        cv.pane(MARGIN, bottom + 14.0, CONTENT_W, oh, name="Outcomes pane")
        for i, (x, w) in enumerate(columns(MARGIN + 22.0, CONTENT_W - 44.0, len(so["outcomes"]), 18.0)):
            cv.dot(x, bottom + 14.0 + oh / 2.0 - 4.0, 8.0, pal["accent2"])
            cv.text(x + 16.0, bottom + 18.0, w - 16.0, oh - 8.0, so["outcomes"][i], "body", anchor="m",
                    src="solution.outcomes[%d]" % i, name="Outcome", lf=1.2)
    h = bottom - top
    n = len(so["pillars"])
    for i, (x, w) in enumerate(columns(MARGIN, CONTENT_W, n, 16.0)):
        pl = so["pillars"][i]
        cv.pane(x, top, w, h, name="Pillar pane")
        cv.text(x + 22.0, top + 18.0, 60.0, 20.0, "%02d" % (i + 1), "num", bold=True, colour=pal["accent"], anchor="m",
                name="Pillar number")
        cv.line(x + 22.0, top + 46.0, x + w - 22.0, top + 46.0)
        th = 46.0 if units(pl["title"]) * 8.2 > w - 44.0 else 26.0
        cv.text(x + 22.0, top + 58.0, w - 44.0, th, pl["title"], "h3", bold=True, src="solution.pillars[%d].title" % i,
                name="Pillar title", lf=1.2)
        cv.text(x + 22.0, top + 64.0 + th, w - 44.0, h - 82.0 - th, pl["body"], "body", colour=pal["muted"],
                src="solution.pillars[%d].body" % i, name="Pillar text", lf=1.38)
    cv.footer(foot)
    cv.notes = note("solution", lang)
    return cv.done()


def scope(model: dict, pal: dict, lang: str, index: int, foot: str) -> dict:
    cv = Canvas(pal, "scope", lang)
    cv.page("d")
    sc = model["scope"]
    top = cv.header(kicker(index, "k_scope", lang), sc["headline"], "scope.headline")
    h = BOTTOM - top
    lw = 506.0
    cv.pane(MARGIN, top, lw, h, name="Included pane")

    def head(x, y, key, colour):
        text = lab(key, lang)
        cv.text(x, y, 300.0, 18.0, text.upper() if lang == "en" else text, "kicker", bold=True, colour=colour, anchor="m",
                name="Pane label")

    head(MARGIN + 24.0, top + 14.0, "in_scope", pal["accent"])
    n = len(sc["included"])
    rh = min(58.0, (h - 52.0) / n)
    for i, row in enumerate(sc["included"]):
        y = top + 42.0 + i * rh
        if i:
            cv.line(MARGIN + 24.0, y, MARGIN + lw - 24.0, y, alpha=0.6)
        cv.dot(MARGIN + 24.0, y + rh / 2.0 - 4.5, 9.0)
        if row["detail"]:
            cv.text(MARGIN + 44.0, y + 4.0, lw - 68.0, rh - 8.0,
                    [para((row["title"], {"b": True})), para((row["detail"], {"c": pal["muted"], "sz": 11.0}))], "body",
                    anchor="m", src="scope.included[%d]" % i, name="Included item", lf=1.3)
        else:
            cv.text(MARGIN + 44.0, y + 4.0, lw - 68.0, rh - 8.0, row["title"], "body", bold=True, anchor="m",
                    src="scope.included[%d].title" % i, name="Included item", lf=1.3)
    rx, rw = MARGIN + lw + 18.0, CONTENT_W - lw - 18.0
    m, k = len(sc["excluded"]), len(sc["assumptions"])
    xh = h if not k else (h - 14.0) * (m + 1.2) / (m + k + 2.4)
    cv.pane(rx, top, rw, xh, name="Not included pane")
    head(rx + 22.0, top + 14.0, "out_scope", pal["accent2"])
    xr = min(44.0, (xh - 50.0) / m)
    for i, text in enumerate(sc["excluded"]):
        y = top + 42.0 + i * xr
        cv.shape(rx + 22.0, y + xr / 2.0 - 0.75, 9.0, 1.5, pal["muted"], name="Dash")
        cv.text(rx + 40.0, y + 2.0, rw - 62.0, xr - 4.0, text, "body", colour=pal["muted"], anchor="m",
                src="scope.excluded[%d]" % i, name="Not included item", lf=1.22, size=12.0)
    if k:
        ay, ah = top + xh + 14.0, h - xh - 14.0
        cv.pane(rx, ay, rw, ah, name="Assumptions pane")
        head(rx + 22.0, ay + 14.0, "assumptions", pal["accent2"])
        ar = (ah - 50.0) / k
        for i, text in enumerate(sc["assumptions"]):
            y = ay + 42.0 + i * ar
            cv.dot(rx + 23.0, y + ar / 2.0 - 2.5, 5.0, pal["muted"])
            cv.text(rx + 40.0, y + 1.0, rw - 62.0, ar - 2.0, text, "small", colour=pal["muted"], anchor="m",
                    src="scope.assumptions[%d]" % i, name="Assumption", lf=1.22)
    cv.footer(foot)
    cv.notes = note("scope", lang)
    return cv.done()
