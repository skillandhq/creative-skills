"""Clean Clinical slide layouts: every slide of the report as Slide IR elements on a 12-column grid.

Element kinds: rect, ellipse, line, text, table, chart. Geometry is in points from the top-left
corner. The local writer turns each element into a native, editable PowerPoint object.
"""

from __future__ import annotations

import math

from . import i18n
from .numbers import fmt_signed, fmt_value, plain_str
from .tokens import MIN_FONT_PT, grid, span


def _em(ch: str) -> float:
    code = ord(ch)
    if code >= 0x2E80:
        return 1.0
    if ch == " ":
        return 0.27
    if ch.isdigit():
        return 0.57
    if ch.isupper():
        return 0.67
    if ch.isalpha():
        return 0.54
    return 0.34


def text_width(text: str, size: float, bold: bool = False) -> float:
    return sum(_em(c) for c in text) * size * (1.06 if bold else 1.0)


def est_lines(text: str, width: float, size: float, bold: bool = False) -> int:
    lines = 0
    for part in text.split("\n"):
        w = text_width(part, size, bold)
        lines += 1 if w <= width else int(math.ceil(w * 1.1 / width))
    return max(lines, 1)


def est_fits(text: str, w: float, h: float, size: float, lf: float, bold: bool = False) -> bool:
    return est_lines(text, w, size, bold) * size * lf <= h * 0.97 + 0.5


def _half(value: float) -> float:
    """Round a type size to the nearest half point."""
    return math.floor(value * 2 + 0.5) / 2.0


class Deck:
    """Collects slides, notes and layout errors while the report is laid out."""

    def __init__(self, model: dict, pal: dict) -> None:
        self.m = model
        self.lang = model["lang"]
        self.p = pal
        self.g = grid(model["aspect"])
        self.slides = []
        self.notes = []
        self.errors = []
        self.cur = None
        self.min_size = 99.0

    def L(self, key: str, **kw) -> str:
        return i18n.label(self.lang, key, **kw)

    def U(self, text: str) -> str:
        return i18n.upper(self.lang, text)

    def paren(self, text: str) -> str:
        return ("\uff08%s\uff09" if self.lang in ("zh", "ja") else " (%s)") % text

    # ------------------------------------------------------------ primitives

    def new(self, layout: str, title: str, note: str) -> None:
        self.cur = {"layout": layout, "title": title, "bg": self.p["bg"], "elements": [], "notes": note}
        self.slides.append(self.cur)
        self.notes.append(note)

    def add(self, el: dict) -> dict:
        self.cur["elements"].append(el)
        return el

    def rect(self, x, y, w, h, fill=None, stroke=None, sw=0.75, r=0.0, name="", alpha=None, grad=None, angle=90):
        el = {"t": "rect", "x": round(x, 2), "y": round(y, 2), "w": round(w, 2), "h": round(h, 2)}
        if fill:
            el["fill"] = fill
        if stroke:
            el["stroke"] = stroke
            el["sw"] = sw
        if r:
            el["adj"] = int(min(50000, round(r / max(min(w, h), 0.01) * 100000)))
        if alpha is not None:
            el["alpha"] = alpha
        if grad:
            el["grad"] = grad
            el["angle"] = angle
        if name:
            el["name"] = name
        return self.add(el)

    def ellipse(self, cx, cy, r, fill=None, stroke=None, sw=1.0, alpha=None, name=""):
        el = {"t": "ellipse", "x": round(cx - r, 2), "y": round(cy - r, 2), "w": round(2 * r, 2), "h": round(2 * r, 2)}
        if fill:
            el["fill"] = fill
        if stroke:
            el["stroke"] = stroke
            el["sw"] = sw
        if alpha is not None:
            el["alpha"] = alpha
        if name:
            el["name"] = name
        return self.add(el)

    def line(self, x1, y1, x2, y2, color=None, sw=0.75, dash=None, name=""):
        el = {"t": "line", "x1": round(x1, 2), "y1": round(y1, 2), "x2": round(x2, 2), "y2": round(y2, 2),
              "color": color or self.p["line"], "sw": sw}
        if dash:
            el["dash"] = dash
        if name:
            el["name"] = name
        return self.add(el)

    def text(self, x, y, w, h, text, size, color=None, bold=False, align="l", valign="t", min_size=None,
             lf=1.22, field=None, name="", ph=None, pad=None, fill=None, r=0.0):
        text = str(text)
        lo = min_size if min_size is not None else max(MIN_FONT_PT, math.floor(size * 0.8 * 2) / 2.0)
        lo = min(lo, size)
        self.min_size = min(self.min_size, lo)
        inner_w = w - ((pad[0] + pad[2]) if pad else 0)
        inner_h = h - ((pad[1] + pad[3]) if pad else 0)
        if field and not est_fits(text, inner_w, inner_h, lo, lf, bold):
            per_line = inner_w / (lo * (1.0 if self.lang != "en" else 0.56))
            limit = int(per_line * max(1, int(inner_h / (lo * lf))) * 0.85)
            self.errors.append({"code": "TEXT_TOO_LONG", "field": field,
                                "message": i18n.message(self.lang, "TEXT_TOO_LONG", field=field, limit=max(limit, 8))})
        el = {"t": "text", "x": round(x, 2), "y": round(y, 2), "w": round(w, 2), "h": round(h, 2), "text": text,
              "size": size, "minSize": lo, "color": color or self.p["text"]}
        if bold:
            el["bold"] = True
        if align != "l":
            el["align"] = align
        if valign != "t":
            el["valign"] = valign
        if lf != 1.22:
            el["lf"] = lf
        if pad:
            el["pad"] = pad
        if fill:
            el["fill"] = fill
        if r:
            el["adj"] = int(min(50000, round(r / max(min(w, h), 0.01) * 100000)))
        if ph:
            el["ph"] = ph
        if name:
            el["name"] = name
        return self.add(el)

    # ------------------------------------------------------------ shared furniture

    def card(self, x, y, w, h, fill=None, name="Card", glint=True):
        p = self.p
        self.rect(x, y, w, h, fill=fill or p["surface"], r=7, name=name)
        if glint:
            self.line(x + 9, y + 0.7, x + w - 9, y + 0.7, p["highlight"], 1.25, name=name + " highlight")

    def label(self, x, y, w, text, color=None, align="l", size=8.5, field=None):
        self.text(x, y, w, 14, self.U(text), size, color or self.p["muted"], bold=True, align=align, valign="ctr",
                  min_size=8.0, field=field, lf=1.15)

    def chrome(self, key: str, title: str, note: str, title_field=None) -> None:
        g, p, rep = self.g, self.p, self.m["report"]
        self.new("title_only", title, note)
        n = len(self.slides)
        M, W, CW = g["M"], g["W"], g["CW"]
        self.rect(M, 37, 24, 3, fill=p["highlight"], r=1.5, name="Highlight tick")
        self.text(M + 32, 30, CW * 0.6, 17, self.U("%02d" % n + self.L("sep") + self.L(key)), 9.5, p["accent"],
                  bold=True, valign="ctr", min_size=8.5, lf=1.15, name="Section label")
        chip_w = min(max(text_width(rep["periodLabel"], 9.5, True) + 26, 64), 190)
        self.text(M + CW - chip_w, 28, chip_w, 21, rep["periodLabel"], 9.5, p["accentDeep"], bold=True, align="ctr",
                  valign="ctr", min_size=8.0, fill=p["surfaceAlt"], r=10.5, pad=[8, 2, 8, 2], lf=1.15, name="Period chip")
        self.text(M, 52, CW, 40, title, 25 if g["wide"] else 22, p["text"], bold=True, valign="ctr",
                  min_size=17, lf=1.12, field=title_field, name="Title", ph="title")
        self.line(M, 508, M + CW, 508, p["lineSoft"], 0.75, name="Footer rule")
        foot = rep["organization"] + self.L("sep") + rep["title"]
        self.text(M, 513, CW - 90, 14, foot, 8.5, p["muted"], valign="ctr", min_size=8.0, lf=1.15, name="Footer")
        self.text(M + CW - 80, 513, 80, 14, "%02d / {total}" % n, 8.5, p["accentDeep"], bold=True, align="r",
                  valign="ctr", min_size=8.0, lf=1.15, name="Page number")

    def motif(self, x0: float, hero=None) -> None:
        """The soft blue field with highlight rings used on the cover and the closing slide."""
        g, p = self.g, self.p
        W, H = g["W"], g["H"]
        pw = W - x0
        self.rect(x0, 0, pw, H, grad=[[0, p["surfaceAlt"]], [1, p["surface"]]], angle=90, name="Soft field")
        self.line(x0, 0, x0, H, p["highlight"], 1.25, name="Field highlight")
        cx, cy = x0 + pw * 0.5, H * 0.47
        r = min(pw * 0.36, 132)
        ir_ = r * 0.95
        self.ellipse(min(cx + r * 0.52, W - ir_ - 2), cy - r * 0.62, ir_, fill=p["ice"], alpha=0.7, name="Ice disc")
        self.ellipse(cx - r * 0.40, cy + r * 0.66, r * 0.62, fill=p["highlight"], alpha=0.16, name="Glow disc")
        self.ellipse(cx, cy, r * 1.22, stroke=p["highlight"], sw=0.9, name="Highlight ring")
        self.ellipse(cx, cy, r, fill="FFFFFF", name="Lens")
        self.ellipse(cx, cy, r - 7, stroke=p["lineSoft"], sw=0.75, name="Lens rim")
        ang = -0.82
        self.ellipse(cx + r * 1.22 * math.cos(ang), cy + r * 1.22 * math.sin(ang), 4.2, fill=p["accent"], name="Ring marker")
        self.ellipse(cx - r * 1.22 * math.cos(0.5), cy + r * 1.22 * math.sin(0.5), 2.6, fill=p["highlight"], name="Ring marker small")
        if hero:
            tw = r * 1.5
            self.text(cx - tw / 2, cy - 44, tw, 16, self.U(hero["label"]), 9, p["muted"], bold=True, align="ctr",
                      valign="ctr", min_size=8.0, lf=1.15, name="Hero label")
            self.text(cx - tw / 2, cy - 26, tw, 48, hero["s"]["actual"], 36 if g["wide"] else 30, p["accentDeep"],
                      bold=True, align="ctr", valign="ctr", min_size=18, lf=1.1, name="Hero value")
            sub = self.L("of_target", v=hero["s"]["attainment"]) if hero["s"]["attainment"] else hero["s"]["change"]
            if sub:
                good = hero["d"]["onTarget"] if hero["d"]["onTarget"] is not None else True
                self.text(cx - tw / 2, cy + 26, tw, 16, sub, 10, p["positive"] if good else p["negative"], bold=True,
                          align="ctr", valign="ctr", min_size=8.0, lf=1.15, name="Hero status")

    # ------------------------------------------------------------ slides

    def cover(self) -> None:
        g, p, rep, lang = self.g, self.p, self.m["report"], self.lang
        who = ""
        if rep["presenter"]:
            who = i18n.note(lang, "who", p=rep["presenter"])
        note = i18n.note(lang, "cover", title=rep["title"], org=rep["organization"], period=rep["periodLabel"], who=who)
        self.new("title", rep["title"], note)
        M, W = g["M"], g["W"]
        x0 = round(W * (0.615 if g["wide"] else 0.60), 1)
        kp = self.m["kpis"]
        hero = next((k for k in kp if k["headline"]), kp[0] if kp else None)
        self.motif(x0, hero)
        lw = x0 - M - 40
        self.text(M, 44, lw, 18, rep["organization"], 12, p["accentDeep"], bold=True, valign="ctr", min_size=9.5,
                  field="report.organization", lf=1.15, name="Organization")
        self.rect(M, 152, 30, 3, fill=p["highlight"], r=1.5, name="Highlight tick")
        self.text(M + 40, 144, lw - 40, 18, self.U(rep["kicker"] + self.L("sep") + rep["periodLabel"]), 10, p["accent"],
                  bold=True, valign="ctr", min_size=8.5, field="report.period_label", lf=1.15, name="Kicker")
        ts = 40 if g["wide"] else 32
        tl = min(est_lines(rep["title"], lw, ts, True), 2)
        th = 60 if tl == 1 else 118
        self.text(M, 172, lw, th, rep["title"], ts, p["text"], bold=True, valign="t", min_size=24,
                  lf=1.12, field="report.title", name="Title", ph="ctrTitle")
        if rep["subtitle"]:
            self.text(M, 172 + th + 10, lw, 50, rep["subtitle"], 14, p["muted"], min_size=11, lf=1.3,
                      field="report.subtitle", name="Subtitle")
        meta = []
        if rep["presenter"]:
            val = rep["presenter"] + (self.L("sep") + rep["presenterRole"] if rep["presenterRole"] else "")
            meta.append((self.L("presented_by"), val, "report.presenter"))
        if rep["audience"]:
            meta.append((self.L("audience"), rep["audience"], "report.audience"))
        if rep["reportDate"]:
            meta.append((self.L("report_date"), i18n.fmt_date(lang, rep["reportDate"]), None))
        meta = meta[:3]
        if meta:
            self.line(M, 410, M + lw, 410, p["line"], 0.75, name="Meta rule")
            widths = [max(text_width(val, 11.5, True), text_width(self.U(lab), 8.5, True), lw * 0.16) + 14
                      for lab, val, _f in meta]
            unit = min(lw / sum(widths), 1.6)
            x = M
            for (lab, val, field), wt in zip(meta, widths):
                cw = unit * wt
                self.label(x, 422, cw - 12, lab)
                self.text(x, 438, cw - 12, 34, val, 11.5, p["text"], bold=True, min_size=9, lf=1.25, field=field,
                          name="Meta value")
                x += cw
        if rep["dataNote"]:
            self.text(M, 496, lw, 24, rep["dataNote"], 8.5, p["muted"], min_size=8.0, lf=1.25, field="report.data_note",
                      valign="b", name="Data note")

    def summary(self) -> None:
        s = self.m["summary"]
        if not s:
            return
        g, p, lang = self.g, self.p, self.lang
        pts = " ".join(f"({i + 1}) {t['title']}" + (f": {t['detail']}" if t["detail"] else "") for i, t in enumerate(s["takeaways"]))
        self.chrome("sec_summary", self.L("t_summary"), i18n.note(lang, "summary", headline=s["headline"], points=pts))
        M, CW = g["M"], g["CW"]
        self.card(M, 112, CW, 104, name="Headline card")
        self.rect(M + 22, 136, 3, 56, fill=p["accent"], r=1.5, name="Headline bar")
        self.text(M + 42, 122, CW - 70, 84, s["headline"], 19 if g["wide"] else 16.5, p["accentDeep"], bold=True,
                  valign="ctr", min_size=13, lf=1.3, field="summary.headline", name="Headline")
        items = s["takeaways"]
        n = len(items)
        if not n:
            return
        gap = 28 if g["wide"] else 18
        cw = (CW - gap * (n - 1)) / n
        one = all(est_lines(it["title"], cw, 14, True) == 1 for it in items)
        dy = 328 if one else 346
        for i, it in enumerate(items):
            x = M + i * (cw + gap)
            self.line(x, 246, x + cw, 246, p["line"], 0.75, name="Column rule")
            self.line(x, 246, x + 30, 246, p["accent"], 1.75, name="Column accent")
            self.text(x, 258, 60, 30, "%02d" % (i + 1), 22, p["accent"], bold=True, valign="ctr", min_size=22, lf=1.1,
                      name="Takeaway number")
            self.text(x, 296, cw, dy - 296 - 6, it["title"], 14, p["text"], bold=True, min_size=11, lf=1.25,
                      field=it["_f"] + ".title", name="Takeaway title")
            if it["detail"]:
                self.text(x, dy, cw, 484 - dy, it["detail"], 11, p["muted"], min_size=9, lf=1.42,
                          field=it["_f"] + ".detail", name="Takeaway detail")

    def scorecard(self) -> None:
        kp = self.m["kpis"]
        if not kp:
            return
        g, p, lang, rep = self.g, self.p, self.lang, self.m["report"]
        lines = []
        for k in kp:
            chg = i18n.note(lang, "kpi_chg", v=k["s"]["change"], p=rep["previousLabel"]) if k["s"]["change"] else ""
            if k["s"]["target"]:
                lines.append(i18n.note(lang, "kpi_line", label=k["label"], actual=k["s"]["actual"], target=k["s"]["target"],
                                       att=k["s"]["attainment"] or "-", chg=chg))
            else:
                lines.append(i18n.note(lang, "kpi_line_nt", label=k["label"], actual=k["s"]["actual"], chg=chg))
        self.chrome("sec_kpis", self.L("t_kpis"), i18n.note(lang, "kpis", lines=" ".join(lines)))
        M, CW = g["M"], g["CW"]
        n = len(kp)
        max_cols = 4 if g["wide"] else 3
        rows = int(math.ceil(n / max_cols))
        cols = int(math.ceil(n / rows))
        gap = 16 if g["wide"] else 12
        top, bottom = 112.0, 490.0
        ch = min((bottom - top - gap * (rows - 1)) / rows, 216.0)
        y0 = top + ((bottom - top) - (ch * rows + gap * (rows - 1))) * 0.3 if rows == 1 else top
        if rows == 3:
            ch = (bottom - top - gap * 2) / 3
        cw = (CW - gap * (cols - 1)) / cols
        compact = ch < 150
        for i, k in enumerate(kp):
            r_i, c_i = divmod(i, cols)
            x, y = M + c_i * (cw + gap), y0 + r_i * (ch + gap)
            pad = 16 if cw > 170 else 12
            iw = cw - 2 * pad
            self.card(x, y, cw, ch, name="KPI card %d" % (i + 1))
            lab = k["label"] + (self.paren(self.L("lower_better")) if k["lower"] and not compact else "")
            tag_w = 0.0
            if k["basis"] != "actual":
                tag = self.U(self.L(k["basis"]))
                tag_w = text_width(tag, 8, True) + 14
                self.text(x + cw - pad - tag_w, y + 12, tag_w, 15, tag, 8, p["warning"], bold=True, align="ctr",
                          valign="ctr", min_size=8.0, fill=p["warningTint"], r=7.5, pad=[4, 1, 4, 1], lf=1.1, name="Basis tag")
                tag_w += 6
            self.text(x + pad, y + 11, iw - tag_w, 17 if compact else 28, lab, 10, p["muted"], bold=True,
                      valign="ctr" if compact else "t", min_size=8.5, lf=1.2, field="kpis[%d].label" % i, name="KPI label")
            vy = y + (30 if compact else 42)
            vh = 34 if compact else 42
            self.text(x + pad, vy, iw, vh, k["s"]["actual"], 24 if compact else 29, p["text"], bold=True, valign="ctr",
                      min_size=15, lf=1.1, name="KPI value")
            d = k["d"]
            ty = vy + vh + (5 if compact else 10)
            if d["attainmentPct"] is not None:
                ok = bool(d["onTarget"])
                col = p["positive"] if ok else p["negative"]
                frac = min(max(float(d["attainmentPct"]) / 100.0, 0.0), 1.0)
                self.rect(x + pad, ty, iw, 5, fill=p["ice"], r=2.5, name="Attainment track")
                if frac > 0.02:
                    self.rect(x + pad, ty, round(iw * frac, 2), 5, fill=p["accent"] if ok else col, r=2.5, name="Attainment fill")
                half = iw * 0.56
                self.text(x + pad, ty + 10, half, 15, self.L("of_target", v=k["s"]["attainment"]), 9.5, col, bold=True,
                          valign="ctr", min_size=8.0, lf=1.15, name="Attainment")
                self.text(x + pad + half, ty + 10, iw - half, 15, k["s"]["variance"], 9.5, col, bold=True, align="r",
                          valign="ctr", min_size=8.0, lf=1.15, name="Variance")
            else:
                self.text(x + pad, ty + 2, iw, 15, self.L("no_target"), 9.5, p["muted"], valign="ctr", min_size=8.0,
                          lf=1.15, name="No target")
            rows_meta = []
            if k["s"]["target"]:
                rows_meta.append((self.L("target"), k["s"]["target"], p["text"]))
            if k["s"]["change"]:
                col = p["muted"] if k["goodChange"] is None else (p["positive"] if k["goodChange"] else p["negative"])
                rows_meta.append((self.L("vs_prev", p=rep["previousLabel"], v="").strip(), k["s"]["change"], col))
            if rows_meta:
                rh = 16 if compact else 18
                my = y + ch - 11 - rh * len(rows_meta)
                self.line(x + pad, my - 6, x + cw - pad, my - 6, p["line"], 0.6, name="Card rule")
                for j, (lab2, val, col) in enumerate(rows_meta):
                    self.text(x + pad, my + j * rh, iw * 0.5, rh, lab2, 9, p["muted"], valign="ctr", min_size=8.0,
                              lf=1.15, name="Meta label")
                    self.text(x + pad + iw * 0.5, my + j * rh, iw * 0.5, rh, val, 9.5, col, bold=True, align="r",
                              valign="ctr", min_size=8.0, lf=1.15, name="Meta value")

    def _chart_stats(self, ch: dict) -> list:
        """(label, value text, note key, note args) tiles derived from the chart data."""
        s0 = ch["series"][0]
        pl, pre, suf = ch["places"], ch["prefix"], ch["suffix"]
        vals = s0["values"]
        tiles = []
        avg = s0["total"] / len(vals)
        if ch["aggregate"] == "sum":
            v = fmt_value(s0["total"], pl, pre, suf)
            tiles.append((self.L("total", s=s0["name"]), v, "stat_total", {"s": s0["name"], "v": v}, None))
        elif ch["aggregate"] == "average":
            v = fmt_value(avg, max(pl, 1), pre, suf)
            tiles.append((self.L("average", s=s0["name"]), v, "stat_avg", {"s": s0["name"], "v": v}, None))
        hi = max(range(len(vals)), key=lambda i: (vals[i], -i))
        v = fmt_value(vals[hi], pl, pre, suf)
        tiles.append((self.L("peak", c=ch["categories"][hi]), v, "stat_peak", {"c": ch["categories"][hi], "v": v}, None))
        if len(ch["series"]) > 1 and ch["aggregate"] != "none":
            s1 = ch["series"][1]
            if ch["aggregate"] == "sum":
                gap = s0["total"] - s1["total"]
                gp = pl
            else:
                gap = avg - s1["total"] / len(s1["values"])
                gp = max(pl, 1)
            v = fmt_signed(gap, gp, pre, (" " + self.L("pts")) if suf == "%" else suf)
            tiles.append((self.L("gap_vs", s=s1["name"]), v, "stat_gap", {"s": s1["name"], "v": v}, None))
        else:
            lo = min(range(len(vals)), key=lambda i: (vals[i], i))
            tiles.append((self.L("lowest", c=ch["categories"][lo]), fmt_value(vals[lo], pl, pre, suf), None, None, None))
        if len(tiles) < 3 and ch["aggregate"] == "sum":
            v = fmt_value(avg, max(pl, 1), pre, suf)
            tiles.insert(1, (self.L("average", s=s0["name"]), v, "stat_avg", {"s": s0["name"], "v": v}, None))
        return tiles[:3]

    def chart(self, ch: dict, index: int) -> None:
        g, p, lang = self.g, self.p, self.lang
        tiles = self._chart_stats(ch)
        stats = "".join(i18n.note(lang, t[2], **t[3]) + (" " if lang == "en" else "") for t in tiles if t[2])
        note = i18n.note(lang, "chart", title=ch["title"], stats=stats.strip() + (" " if lang == "en" else ""),
                         insights=" ".join(ch["insights"])).strip()
        self.chrome("sec_trend" if ch["type"] == "line" else "sec_compare", ch["title"], note,
                    title_field=ch["field"] + ".title")
        M, CW = g["M"], g["CW"]
        x, w = span(g, 0, 8)
        top, bottom = 112.0, 490.0
        self.rect(x, top, w, bottom - top, fill=p["bg"], stroke=p["line"], sw=0.75, r=7, name="Chart frame")
        self.line(x + 9, top + 0.7, x + w - 9, top + 0.7, p["highlight"], 1.25, name="Chart frame highlight")
        cy = top + 12
        if ch["unitNote"]:
            self.text(x + 16, top + 10, w - 32, 15, ch["unitNote"], 9, p["muted"], valign="ctr", min_size=8.0, lf=1.15,
                      field=ch["field"] + ".unit_note", name="Unit note")
            cy = top + 28
        cb = bottom - 10
        if ch["source"]:
            self.text(x + 16, bottom - 22, w - 32, 14, ch["source"], 8.5, p["muted"], valign="ctr", min_size=8.0, lf=1.15,
                      field=ch["field"] + ".source", name="Chart source")
            cb = bottom - 26
        colors = [p["accent"], p["series2"], p["highlight"]]
        if ch["type"] == "line":
            colors = [p["accent"], p["muted"], p["highlight"]]
        pl = ch["places"]
        fmt = "#,##0" + ("." + "0" * pl if pl else "")
        if ch["prefix"]:
            fmt = '"' + ch["prefix"].replace('"', "") + '"' + fmt
        if ch["suffix"]:
            fmt = fmt + '"' + ch["suffix"].replace('"', "") + '"'
        self.add({
            "t": "chart", "id": ch["id"], "name": "Chart %d" % (index + 1),
            "x": round(x + 10, 2), "y": round(cy, 2), "w": round(w - 20, 2), "h": round(cb - cy, 2),
            "chartType": ch["type"], "categories": list(ch["categories"]),
            "series": [{"name": s["name"], "values": [plain_str(v) for v in s["values"]], "color": colors[i]}
                       for i, s in enumerate(ch["series"])],
            "numFmt": fmt, "legend": len(ch["series"]) > 1, "labels": len(ch["categories"]) <= 8,
            "colors": {"text": p["text"], "muted": p["muted"], "grid": p["lineSoft"], "axis": p["line"], "bg": p["bg"]},
        })
        rx, rw = span(g, 8, 4)
        self.label(rx, top + 2, rw, self.L("readings"), color=p["accent"])
        ty = top + 24
        th = 58.0
        for lab, val, _k, _a, good in tiles:
            self.card(rx, ty, rw, th, name="Reading tile", glint=False)
            self.text(rx + 14, ty + 8, rw - 28, 14, lab, 9, p["muted"], valign="ctr", min_size=8.0, lf=1.15, name="Reading label")
            col = p["text"] if good is None else (p["positive"] if good else p["negative"])
            self.text(rx + 14, ty + 24, rw - 28, 28, val, 19, col, bold=True, valign="ctr", min_size=12, lf=1.1, name="Reading value")
            ty += th + 8
        if ch["insights"]:
            ty += 8
            self.line(rx, ty, rx + rw, ty, p["line"], 0.75, name="Insight rule")
            self.line(rx, ty, rx + 30, ty, p["accent"], 1.75, name="Insight accent")
            self.label(rx, ty + 10, rw, self.L("insights"), color=p["accent"])
            iy = ty + 30
            avail = bottom - iy
            n = len(ch["insights"])
            ih = avail / n
            for j, t in enumerate(ch["insights"]):
                self.ellipse(rx + 3, iy + j * ih + 7, 2.2, fill=p["highlight"], name="Insight dot")
                self.text(rx + 14, iy + j * ih, rw - 14, ih - 4, t, 10.5, p["text"], min_size=8.5, lf=1.36,
                          field="%s.insights[%d]" % (ch["field"], j), name="Insight")

    def ledger(self) -> None:
        kp = self.m["kpis"]
        if not kp:
            return
        g, p, lang = self.g, self.p, self.lang
        with_t = [k for k in kp if k["d"]["onTarget"] is not None]
        on = sum(1 for k in with_t if k["d"]["onTarget"])
        self.chrome("sec_ledger", self.L("t_ledger"), i18n.note(lang, "ledger", n=len(kp), on=on))
        M, CW = g["M"], g["CW"]
        heads = [self.L("metric"), self.L("actual"), self.L("target"), self.L("variance"), self.L("attainment"),
                 self.m["report"]["previousLabel"], self.L("change")]
        keys = ("actual", "target", "variance", "attainment", "previous", "change")
        size = 10.5
        col_w = []
        for size in (10.5, 9.5, 8.5):
            col_w = []
            for j, key in enumerate(keys):
                need = max([text_width(k["s"][key] or "-", size, True) for k in kp]
                           + [text_width(self.U(heads[j + 1]), 8.5, True)])
                col_w.append(round(need + 22, 2))
            if CW - sum(col_w) >= CW * 0.24:
                break
        spare = CW - sum(col_w) - CW * 0.34
        if spare > 0:
            col_w = [round(w + spare / 6 * 0.6, 2) for w in col_w]
        col_w = [round(max(CW - sum(col_w), CW * 0.16), 2)] + col_w
        col_w[-1] = round(col_w[-1] + CW - sum(col_w), 2)
        top = 114.0
        avail = 458.0 - top
        hh = 28.0
        rh = min(42.0, (avail - hh) / len(kp))
        rows = [[{"text": self.U(h), "size": 8.5, "bold": True, "color": p["accentDeep"], "fill": p["surfaceAlt"],
                  "align": "l" if i == 0 else "r", "nowrap": i > 0} for i, h in enumerate(heads)]]
        for k in kp:
            s, d = k["s"], k["d"]
            good = d["onTarget"]
            vcol = p["muted"] if good is None else (p["positive"] if good else p["negative"])
            ccol = p["muted"] if k["goodChange"] is None else (p["positive"] if k["goodChange"] else p["negative"])
            name = k["label"]
            extra = []
            if k["lower"]:
                extra.append(self.L("lower_better"))
            if k["basis"] != "actual":
                extra.append(self.L(k["basis"]))
            if extra:
                name += self.paren(", ".join(extra))
            cells = [
                {"text": name, "size": min(size, 10.5), "bold": True, "color": p["text"], "align": "l"},
                {"text": s["actual"], "size": size, "bold": True, "color": p["text"], "align": "r", "nowrap": True},
                {"text": s["target"] or "\u2013", "size": size, "color": p["text"], "align": "r", "nowrap": True},
                {"text": s["variance"] or "\u2013", "size": size, "bold": True, "color": vcol, "align": "r", "nowrap": True},
                {"text": s["attainment"] or "\u2013", "size": size, "bold": True, "color": vcol, "align": "r", "nowrap": True},
                {"text": s["previous"] or "\u2013", "size": size, "color": p["muted"], "align": "r", "nowrap": True},
                {"text": s["change"] or "\u2013", "size": size, "bold": True, "color": ccol, "align": "r", "nowrap": True},
            ]
            rows.append(cells)
        self.add({"t": "table", "name": "KPI ledger", "x": M, "y": top, "w": CW, "h": round(hh + rh * len(kp), 2),
                  "colWidths": col_w, "rowHeights": [hh] + [round(rh, 2)] * len(kp), "rows": rows,
                  "rule": p["lineSoft"], "headRule": p["highlight"]})
        self.text(M, 466, CW, 26, self.L("ledger_note"), 8.5, p["muted"], min_size=8.0, lf=1.3, name="Ledger note")

    def highlights(self) -> None:
        items = self.m["highlights"]
        if not items:
            return
        g, p, lang = self.g, self.p, self.lang
        pts = " ".join(f"({i + 1}) {t['title']}" + (f": {t['detail']}" if t["detail"] else "") for i, t in enumerate(items))
        self.chrome("sec_highlights", self.L("t_highlights"), i18n.note(lang, "highlights", points=pts))
        M, CW = g["M"], g["CW"]
        n = len(items)
        gap = 16 if g["wide"] else 12
        cw = (CW - gap * (n - 1)) / n
        pad = 20 if cw > 170 else 13
        iw = cw - 2 * pad
        bigs = [it["metric"] or "%02d" % (i + 1) for i, it in enumerate(items)]
        labs = [it["metric_label"] for it in items if it["metric_label"]]
        dets = [it["detail"] for it in items if it["detail"]]
        # Few or short highlights: step the type up, then size the cards to the content and centre them.
        region_top, region_h, max_h = 112.0, 378.0, 366.0
        ms = ls = ts = ds = 0.0
        mh = y_lab = lab_h = y_rule = y_title = t_h = y_det = need = 0.0
        for s in ((1.5, 1.3, 1.15, 1.0) if n <= 2 else (1.3, 1.15, 1.0)):
            ms = _half((40 if n <= 3 else 30) * s)
            ls, ts, ds = _half(10 * s), _half(14 * s), _half(11 * s)
            mh = float(round(ms * 1.45))
            lab_h = (max(est_lines(t, iw, ls, True) for t in labs) * ls * 1.25 + 5) if labs else 0.0
            t_h = max(est_lines(it["title"], iw, ts, True) for it in items) * ts * 1.25 + 8
            d_h = (max(est_lines(t, iw, ds) for t in dets) * ds * 1.45 + 6) if dets else 0.0
            y_lab = 22 + mh + 6
            y_rule = y_lab + lab_h + (12 if labs else 4)
            y_title = y_rule + 16
            y_det = y_title + t_h + 6
            need = y_det + d_h + 20 if dets else y_title + t_h + 16
            if s == 1.0 or (need <= max_h and all(text_width(b, ms, True) <= iw for b in bigs)):
                break
        h = round(min(max(need, 236.0), max_h), 2)
        top = round(region_top + (region_h - h) * 0.42, 2)
        for i, it in enumerate(items):
            x = M + i * (cw + gap)
            self.card(x, top, cw, h, name="Highlight card %d" % (i + 1))
            self.text(x + pad, top + 22, iw, mh, bigs[i], ms, p["accent"], bold=True, valign="ctr",
                      min_size=18, lf=1.1, field=it["_f"] + ".metric", name="Highlight metric")
            if it["metric_label"]:
                self.text(x + pad, top + y_lab, iw, lab_h, it["metric_label"], ls, p["muted"], bold=True, min_size=8.0,
                          lf=1.25, field=it["_f"] + ".metric_label", name="Highlight metric label")
            self.line(x + pad, top + y_rule, x + cw - pad, top + y_rule, p["line"], 0.75, name="Card rule")
            self.text(x + pad, top + y_title, iw, t_h, it["title"], ts, p["text"], bold=True, min_size=11, lf=1.25,
                      field=it["_f"] + ".title", name="Highlight title")
            if it["detail"]:
                self.text(x + pad, top + y_det, iw, h - y_det - 18, it["detail"], ds, p["muted"], min_size=8.5, lf=1.45,
                          field=it["_f"] + ".detail", name="Highlight detail")

    def issues(self) -> None:
        items = self.m["issues"]
        if not items:
            return
        g, p, lang = self.g, self.p, self.lang
        lines = []
        for it in items:
            due = i18n.note(lang, "issue_due", d=i18n.fmt_date(lang, it["due"])) if it["due"] else ""
            lines.append(i18n.note(lang, "issue_line", title=it["title"], sev=self.L("sev_" + it["severity"]),
                                   owner=it["owner"], action=it["action"], due=due))
        self.chrome("sec_issues", self.L("t_issues"), i18n.note(lang, "issues", points=" ".join(lines)))
        M, CW = g["M"], g["CW"]
        c_issue = span(g, 0, 5)
        c_act = span(g, 5, 4)
        c_own = span(g, 9, 3)
        top = 112.0
        self.label(c_issue[0], top, c_issue[1], self.L("sec_issues"))
        self.label(c_act[0], top, c_act[1], self.L("action"))
        self.label(c_own[0], top, c_own[1], self.L("owner") + " / " + self.L("due"))
        y = top + 20
        self.line(M, y, M + CW, y, p["highlight"], 1.25, name="Header rule")
        n = len(items)
        rh = min(98.0, (490.0 - y) / n)
        tint = {"high": (p["negative"], p["negativeTint"]), "medium": (p["warning"], p["warningTint"]),
                "low": (p["accentDeep"], p["surfaceAlt"])}
        for i, it in enumerate(items):
            ry = y + i * rh
            fg, bg = tint[it["severity"]]
            sev = self.U(self.L("sev_" + it["severity"]))
            sw_ = max(text_width(sev, 8.5, True) + 18, 42)
            self.text(c_issue[0], ry + 14, sw_, 17, sev, 8.5, fg, bold=True, align="ctr", valign="ctr", min_size=8.0,
                      fill=bg, r=8.5, pad=[5, 1, 5, 1], lf=1.1, name="Severity")
            tx = c_issue[0] + sw_ + 12
            tw = c_issue[1] - sw_ - 12 - 8
            compact = rh < 80 or est_lines(it["title"], tw, 12.5, True) == 1
            self.text(tx, ry + 13, tw, 18 if compact else 34, it["title"], 12.5, p["text"], bold=True, min_size=10,
                      lf=1.22, field=it["_f"] + ".title", name="Issue title")
            if it["detail"]:
                dy = ry + (37 if compact else 53)
                self.text(tx, dy, tw, ry + rh - 8 - dy, it["detail"], 10, p["muted"], min_size=8.5, lf=1.38,
                          field=it["_f"] + ".detail", name="Issue detail")
            self.text(c_act[0], ry + 13, c_act[1] - 10, rh - 22, it["action"], 10.5, p["text"], min_size=8.5, lf=1.38,
                      field=it["_f"] + ".action", name="Issue action")
            self.text(c_own[0], ry + 13, c_own[1], 18, it["owner"], 10.5, p["text"], bold=True, min_size=8.5, lf=1.2,
                      field=it["_f"] + ".owner", name="Issue owner")
            if it["due"]:
                self.text(c_own[0], ry + 33, c_own[1], 16, i18n.fmt_date(lang, it["due"]), 10, p["accent"], bold=True,
                          min_size=8.5, lf=1.2, name="Issue due")
            self.line(M, ry + rh, M + CW, ry + rh, p["lineSoft"], 0.75, name="Row rule")

    def plan(self) -> None:
        plan = self.m["plan"]
        nexts = [k for k in self.m["kpis"] if k["next"] is not None][:4]
        ms = plan["milestones"] if plan else []
        if not ms and not nexts:
            return
        g, p, lang, rep = self.g, self.p, self.lang, self.m["report"]
        pts = " ".join(f"{i18n.fmt_date(lang, m['date'])}: {m['title']}." for m in ms if m["date"])
        tg = ""
        if nexts:
            tg = i18n.note(lang, "plan_targets", p=rep["nextLabel"],
                           t=", ".join(f"{k['label']} {k['s']['next']}" for k in nexts))
        self.chrome("sec_plan", self.L("t_plan"), i18n.note(lang, "plan", points=pts, targets=tg).strip())
        M, CW = g["M"], g["CW"]
        strip_h = 124.0 if nexts else 0.0
        bottom = 490.0 - (strip_h + 22 if nexts else 0)
        if ms:
            n = len(ms)
            cw = CW / n
            ly = 172.0 if nexts else 200.0
            one = all(est_lines(m["title"], cw - 16, 13, True) == 1 for m in ms)
            self.line(M, ly, M + CW, ly, p["line"], 1.25, name="Timeline")
            for i, m in enumerate(ms):
                x = M + i * cw
                self.text(x, ly - 30, cw - 14, 18, i18n.fmt_date(lang, m["date"]) if m["date"] else "", 10.5, p["accent"],
                          bold=True, valign="ctr", min_size=8.5, lf=1.15, name="Milestone date")
                self.ellipse(x + 6, ly, 6, fill=p["accent"] if i == 0 else p["bg"], stroke=p["accent"], sw=1.75,
                             name="Milestone dot")
                if i == 0:
                    self.ellipse(x + 6, ly, 10.5, stroke=p["highlight"], sw=0.9, name="Milestone halo")
                self.text(x, ly + 22, cw - 16, 20 if one else 38, m["title"], 13, p["text"], bold=True, min_size=10,
                          lf=1.25, field=m["_f"] + ".title", name="Milestone title")
                if m["detail"]:
                    oy = ly + (50 if one else 68)
                    self.text(x, oy, cw - 16, bottom - oy, m["detail"], 10.5, p["muted"], min_size=8.5,
                              lf=1.4, field=m["_f"] + ".detail", name="Milestone detail")
        if nexts:
            sy = 490.0 - strip_h if ms else 160.0
            self.card(M, sy, CW, strip_h, name="Next targets")
            lw = 132.0 if g["wide"] else 104.0
            self.text(M + 20, sy + 16, lw - 20, strip_h - 32, self.U(self.L("next_targets", p=rep["nextLabel"])), 10,
                      p["accent"], bold=True, valign="ctr", min_size=8.5, lf=1.3, name="Next targets label")
            n = len(nexts)
            tw = (CW - lw - 20) / n
            for i, k in enumerate(nexts):
                x = M + lw + i * tw
                self.line(x, sy + 20, x, sy + strip_h - 20, p["line"], 0.75, name="Target divider")
                self.text(x + 16, sy + 20, tw - 26, 16, k["label"], 9.5, p["muted"], bold=True, valign="ctr",
                          min_size=8.0, lf=1.15, name="Target label")
                self.text(x + 16, sy + 42, tw - 26, 36, k["s"]["next"], 24, p["text"], bold=True, valign="ctr",
                          min_size=13, lf=1.1, name="Target value")
                if k["s"]["nextChange"]:
                    self.text(x + 16, sy + 86, tw - 26, 16, self.L("vs_actual", v=k["s"]["nextChange"]), 9, p["muted"],
                              valign="ctr", min_size=8.0, lf=1.15, name="Target change")

    def asks(self) -> None:
        items = self.m["asks"]
        if not items:
            return
        g, p, lang = self.g, self.p, self.lang
        pts = " ".join(f"({i + 1}) {t['title']}" + (f": {t['detail']}" if t["detail"] else "") for i, t in enumerate(items))
        self.chrome("sec_asks", self.L("t_asks"), i18n.note(lang, "asks", points=pts))
        M, CW = g["M"], g["CW"]
        n = len(items)
        c_t = span(g, 1, 5)
        c_d = span(g, 6, 6)
        tx = max(c_t[0], M + 70)
        tw = c_t[0] + c_t[1] - tx
        full_w = CW - (tx - M) - 24
        dw = c_d[1] - 30
        gap, s, ts, ds = 14.0, 1.0, 15.0, 11.0
        ch = min((376.0 - gap * (n - 1)) / n, 148.0)
        lift = 0.28
        if n <= 2:
            # One or two decisions: step the type up, grow the cards with the content and centre the group.
            gap, lift = 18.0, 0.45
            lo, hi = (156.0, 180.0) if n == 2 else (176.0, 236.0)
            for s in ((1.4, 1.25, 1.1, 1.0) if n == 1 else (1.25, 1.1, 1.0)):
                ts, ds = _half(15 * s), _half(11 * s)
                need = 0.0
                for it in items:
                    need = max(need, est_lines(it["title"], tw if it["detail"] else full_w, ts, True) * ts * 1.28)
                    if it["detail"]:
                        need = max(need, est_lines(it["detail"], dw, ds) * ds * 1.45)
                ch = min(max(need + 100, lo), hi)
                if s == 1.0 or need + 44 <= ch:
                    break
        top = 114.0 + (376.0 - (ch * n + gap * (n - 1))) * lift
        rr = round(17 * min(s, 1.25), 1)
        for i, it in enumerate(items):
            y = top + i * (ch + gap)
            self.card(M, y, CW, ch, name="Decision card %d" % (i + 1))
            cy = y + ch / 2
            self.ellipse(M + 38, cy, rr, fill=p["bg"], stroke=p["highlight"], sw=1.25, name="Decision ring")
            self.text(M + 38 - rr, cy - 14, 2 * rr, 28, "%d" % (i + 1), _half(14 * min(s, 1.25)), p["accent"], bold=True,
                      align="ctr", valign="ctr", min_size=14, lf=1.1, name="Decision number")
            if it["detail"]:
                self.text(tx, y + 12, tw, ch - 24, it["title"], ts, p["text"], bold=True, valign="ctr", min_size=11,
                          lf=1.28, field=it["_f"] + ".title", name="Decision title")
                self.line(c_d[0] - 12, y + 22, c_d[0] - 12, y + ch - 22, p["line"], 0.75, name="Decision divider")
                self.text(c_d[0] + 8, y + 12, dw, ch - 24, it["detail"], ds, p["muted"], valign="ctr",
                          min_size=8.5, lf=1.45, field=it["_f"] + ".detail", name="Decision detail")
            else:
                self.text(tx, y + 12, full_w, ch - 24, it["title"], ts, p["text"], bold=True, valign="ctr",
                          min_size=11, lf=1.28, field=it["_f"] + ".title", name="Decision title")

    def closing(self) -> None:
        c = self.m["closing"]
        if not c:
            return
        g, p, lang, rep = self.g, self.p, self.lang, self.m["report"]
        msg = c["message"] or self.L("thanks")
        self.new("title", self.L("thanks"), i18n.note(lang, "closing", msg=msg))
        M, W = g["M"], g["W"]
        x0 = round(W * (0.615 if g["wide"] else 0.60), 1)
        self.motif(x0, None)
        lw = x0 - M - 40
        self.text(M, 44, lw, 18, rep["organization"], 12, p["accentDeep"], bold=True, valign="ctr", min_size=9.5,
                  lf=1.15, name="Organization")
        self.rect(M, 178, 30, 3, fill=p["highlight"], r=1.5, name="Highlight tick")
        self.text(M, 194, lw, 56, self.L("thanks"), 40 if g["wide"] else 32, p["text"], bold=True, valign="ctr",
                  min_size=24, lf=1.1, name="Title", ph="ctrTitle")
        if c["message"]:
            self.text(M, 262, lw, 84, c["message"], 14, p["muted"], min_size=10.5, lf=1.4, field="closing.message",
                      name="Closing message")
        meta = []
        if c["nextReview"]:
            meta.append((self.L("next_review"), i18n.fmt_date(lang, c["nextReview"]), None))
        if c["contact"]:
            meta.append((self.L("contact"), c["contact"], "closing.contact"))
        if meta:
            self.line(M, 410, M + lw, 410, p["line"], 0.75, name="Meta rule")
            cw = lw / len(meta) if len(meta) > 1 else lw
            if len(meta) == 2:
                widths = [lw * 0.36, lw * 0.64]
            else:
                widths = [cw]
            x = M
            for (lab, val, field), wd in zip(meta, widths):
                self.label(x, 422, wd - 12, lab)
                self.text(x, 438, wd - 12, 34, val, 11.5, p["text"], bold=True, min_size=9, lf=1.25, field=field,
                          name="Meta value")
                x += wd


def build_slides(model: dict, pal: dict) -> tuple:
    deck = Deck(model, pal)
    deck.cover()
    deck.summary()
    deck.scorecard()
    for i, ch in enumerate(model["charts"]):
        deck.chart(ch, i)
    deck.ledger()
    deck.highlights()
    deck.issues()
    deck.plan()
    deck.asks()
    deck.closing()
    total = "%02d" % len(deck.slides)
    for s in deck.slides:
        for el in s["elements"]:
            if el.get("name") == "Page number":
                el["text"] = el["text"].replace("{total}", total)
    return deck.slides, deck.notes, deck.errors, deck.min_size
