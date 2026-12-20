"""Slide IR primitives for the frosted-glass look.

Element kinds the local writer understands:
  orb    soft-edged ellipse of light behind the content
  pane   rounded glass pane: translucent fill, hairline translucent rim, soft shadow
  shape  plain solid shape (rect, round, ellipse), optional alpha and rotation
  line   straight rule
  text   native text box (the writer fits it and may shrink it down to `mn`)
  table  native table
  pic    picture slot filled on this computer (client logo)
All lengths are points on a 960 x 540 slide.
"""

from __future__ import annotations

from .guards import units
from .tokens import MARGIN, ORBS, SLIDE_H, SLIDE_W, TYPE


def r2(value: float) -> float:
    out = round(float(value), 2)
    return 0.0 if out == 0 else out


class Canvas:
    """One slide under construction."""

    def __init__(self, pal: dict, kind: str, lang: str) -> None:
        self.pal = pal
        self.kind = kind
        self.lang = lang
        self.els: list = []
        self.title = ""
        self.notes = ""
        self._n = 0

    def _name(self, base: str) -> str:
        self._n += 1
        return "%s %d" % (base, self._n)

    # ------------------------------------------------------------------ glass
    def orbs(self, arrangement: str) -> None:
        for cx, cy, d, index, factor, soft in ORBS[arrangement]:
            self.els.append({"t": "orb", "x": r2(cx - d / 2.0), "y": r2(cy - d / 2.0), "w": r2(d), "h": r2(d),
                             "c": self.pal["orbs"][index], "a": round(self.pal["orbAlpha"] * factor, 3),
                             "soft": r2(soft), "nm": self._name("Light orb")})

    def pane(self, x, y, w, h, *, deep: bool = True, radius: float = 16.0, shadow: bool = True, rot: float = 0.0,
             name: str = "Glass pane") -> dict:
        tint = self.pal["glassDeep"] if deep else self.pal["glass"]
        el = {"t": "pane", "x": r2(x), "y": r2(y), "w": r2(w), "h": r2(h), "r": r2(radius), "c": tint[0], "a": tint[1],
              "rc": self.pal["rim"][0], "ra": self.pal["rim"][1], "rw": 0.75, "nm": self._name(name)}
        if shadow:
            el["sh"] = [22.0, 8.0, self.pal["shadow"][0], self.pal["shadow"][1]]
        if rot:
            el["rot"] = r2(rot)
        self.els.append(el)
        return el

    def shape(self, x, y, w, h, colour: str, *, geom: str = "rect", alpha: float = 1.0, radius: float = 0.0,
              name: str = "Shape") -> None:
        el = {"t": "shape", "g": geom, "x": r2(x), "y": r2(y), "w": r2(w), "h": r2(h), "c": colour, "nm": self._name(name)}
        if alpha < 1.0:
            el["a"] = round(alpha, 3)
        if radius:
            el["r"] = r2(radius)
        self.els.append(el)

    def line(self, x1, y1, x2, y2, colour: str = "", width: float = 0.75, alpha: float = 1.0) -> None:
        el = {"t": "line", "x1": r2(x1), "y1": r2(y1), "x2": r2(x2), "y2": r2(y2), "c": colour or self.pal["rule"],
              "sw": width, "nm": self._name("Rule")}
        if alpha < 1.0:
            el["a"] = round(alpha, 3)
        self.els.append(el)

    # ------------------------------------------------------------------ text
    def text(self, x, y, w, h, content, role: str = "body", *, colour: str = "", bold: bool = False, align: str = "l",
             anchor: str = "t", src: str = "", name: str = "Text", lf: float = 1.28, size: float = 0.0,
             minimum: float = 0.0, title: bool = False) -> dict:
        sz, mn = TYPE[role]
        el = {"t": "text", "x": r2(x), "y": r2(y), "w": r2(w), "h": r2(h), "sz": size or sz,
              "mn": minimum or min(mn, size or sz), "c": colour or self.pal["ink"], "al": align, "va": anchor, "lf": lf,
              "nm": self._name(name)}
        if bold:
            el["b"] = True
        if src:
            el["src"] = src
        if title:
            el["ph"] = True
        if isinstance(content, str):
            el["s"] = content
        else:
            el["p"] = content
        self.els.append(el)
        return el

    def dot(self, x, y, d: float, colour: str = "") -> None:
        self.shape(x, y, d, d, colour or self.pal["accent"], geom="ellipse", name="Dot")

    def chip(self, x, y, w, h, label: str, *, src: str = "") -> None:
        self.shape(x, y, w, h, self.pal["accent"], geom="round", radius=h / 2.0, name="Chip")
        self.text(x, y, w, h, label, "kicker", colour=self.pal["onAccent"], bold=True, align="c", anchor="m", src=src,
                  name="Chip label")

    # ------------------------------------------------------------------ chrome
    def page(self, arrangement: str) -> None:
        self.els.append({"t": "bg", "stops": list(self.pal["bg"]), "angle": self.pal["angle"]})
        self.orbs(arrangement)

    def header(self, kicker: str, title: str, src: str) -> float:
        """Kicker and title; returns the y where the content starts."""
        self.shape(MARGIN, 42.0, 18.0, 3.0, self.pal["accent"], geom="round", radius=1.5, name="Kicker mark")
        self.text(MARGIN + 26.0, 33.0, 500.0, 20.0, kicker, "kicker", bold=True, anchor="m", name="Kicker")
        two = units(title) > 50
        height = 74.0 if two else 40.0
        self.text(MARGIN, 58.0, SLIDE_W - 2 * MARGIN, height, title, "title", bold=True, src=src, name="Title", lf=1.12,
                  title=True)
        self.title = title
        return 58.0 + height + (14.0 if two else 18.0)

    def footer(self, left: str) -> None:
        self.text(MARGIN, SLIDE_H - 36.0, 720.0, 18.0, left, "small", anchor="m", name="Footer")
        self.els.append({"t": "text", "x": r2(SLIDE_W - MARGIN - 120.0), "y": r2(SLIDE_H - 36.0), "w": 120.0, "h": 18.0,
                         "sz": TYPE["small"][0], "mn": TYPE["small"][1], "c": self.pal["ink"], "al": "r", "va": "m",
                         "lf": 1.2, "nm": "Page number", "s": "", "pg": True})

    def done(self) -> dict:
        return {"kind": self.kind, "title": self.title, "notes": self.notes, "els": self.els}


def para(*runs, space_before: float = 0.0) -> dict:
    """runs: (text,) or (text, {"b": True, "c": "RRGGBB"})."""
    out = {"r": [[run[0], run[1]] if len(run) > 1 and run[1] else [run[0]] for run in runs]}
    if space_before:
        out["sb"] = space_before
    return out


def columns(x: float, width: float, count: int, gap: float) -> list:
    w = (width - gap * (count - 1)) / count
    return [(x + i * (w + gap), w) for i in range(count)]
