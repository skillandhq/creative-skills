"""Element builders and text estimates shared by every slide of the portfolio.

All coordinates are points on a 960 x 540 page. An element is a small dict; the local writer turns
each one into a native PowerPoint shape, text box or picture.
"""

from __future__ import annotations

import math

from .guards import wlen
from .tokens import MARGIN, MIN_FONT_PT, PAGE_H, PAGE_W


def r2(value: float) -> float:
    return round(float(value), 2)


class Page:
    """Collects the elements of one slide and gives every element a unique name."""

    def __init__(self, pal: dict, lang: str, number: int) -> None:
        self.pal = pal
        self.lang = lang
        self.number = number
        self.elements: list = []
        self.min_size = 99.0
        self._count = 0

    def _name(self, kind: str) -> str:
        self._count += 1
        return "%s %02d-%02d" % (kind, self.number, self._count)

    def rect(self, x, y, w, h, fill, *, alpha: float = 1.0, stroke: str = "", sw: float = 0.75, kind: str = "Block") -> None:
        el = {"t": "rect", "name": self._name(kind), "x": r2(x), "y": r2(y), "w": r2(w), "h": r2(h)}
        if fill:
            el["fill"] = fill
        if alpha < 1.0:
            el["alpha"] = alpha
        if stroke:
            el["stroke"] = stroke
            el["sw"] = sw
        self.elements.append(el)

    def ellipse(self, x, y, d, fill, *, stroke: str = "", sw: float = 0.75) -> None:
        el = {"t": "ellipse", "name": self._name("Seal"), "x": r2(x), "y": r2(y), "w": r2(d), "h": r2(d)}
        if fill:
            el["fill"] = fill
        if stroke:
            el["stroke"] = stroke
            el["sw"] = sw
        self.elements.append(el)

    def line(self, x1, y1, x2, y2, color, sw: float = 0.75) -> None:
        self.elements.append({"t": "line", "name": self._name("Rule"), "x1": r2(x1), "y1": r2(y1), "x2": r2(x2),
                              "y2": r2(y2), "color": color, "sw": sw})

    def text(self, x, y, w, h, text, size, *, font: str = "sans", color: str = "", bold: bool = False,
             italic: bool = False, align: str = "l", valign: str = "t", lf: float = 1.3, track: int = 0,
             min_size: float = 0.0, nowrap: bool = False, ph: str = "", kind: str = "Text") -> None:
        if not text:
            return
        floor = max(MIN_FONT_PT, min_size or size)
        el = {"t": "text", "name": self._name(kind), "x": r2(x), "y": r2(y), "w": r2(w), "h": r2(h), "text": text,
              "size": size, "minSize": min(floor, size), "font": font, "color": color or self.pal["ink"], "lf": lf}
        if bold:
            el["bold"] = True
        if italic and self.lang == "en":
            el["italic"] = True
        if align != "l":
            el["align"] = align
        if valign != "t":
            el["valign"] = valign
        if track:
            el["track"] = track
        if nowrap:
            el["nowrap"] = True
        if ph:
            el["ph"] = ph
        self.min_size = min(self.min_size, el["minSize"])
        self.elements.append(el)

    def label(self, x, y, w, text, *, color: str = "", align: str = "l", ph: str = "") -> None:
        """Small tracked capitals: section names, numbers, field names."""
        self.text(x, y, w, 16, text.upper(), 9.5, color=color or self.pal["accent"], bold=True, track=140,
                  align=align, nowrap=True, ph=ph, kind="Label")

    def picture(self, x, y, w, h, image: dict) -> None:
        self.elements.append({"t": "pic", "name": self._name("Picture"), "x": r2(x), "y": r2(y), "w": r2(w),
                              "h": r2(h), "asset": image["id"], "alt": image["alt"], "focus": image["focus"]})

    def framed_picture(self, x, y, w, h, image: dict, offset: float = 14.0) -> None:
        """A picture on a clay slab that sits a little lower and to the right."""
        self.rect(x + offset, y + offset, w, h, self.pal["slab"], kind="Slab")
        self.picture(x, y, w, h, image)

    def footer(self, owner: str, tag: str, *, left: bool = True, color: str = "") -> None:
        c = color or self.pal["muted"]
        if left:
            self.text(MARGIN, PAGE_H - 36, 520, 14, "%s \u2014 %s" % (owner, tag), 9, color=c, nowrap=True, kind="Footer")
        self.text(PAGE_W - MARGIN - 60, PAGE_H - 36, 60, 14, "%02d" % self.number, 9, color=c, align="r", nowrap=True,
                  kind="Page number")


def pick(text: str, steps, default: float) -> float:
    """Largest size whose length limit the text respects. steps: ((max weighted length, size), ...)."""
    n = wlen(text)
    for limit, size in steps:
        if n <= limit:
            return size
    return default


def est_lines(text: str, size: float, width: float) -> int:
    """Conservative line count of body text at a size in a column."""
    unit = size * 0.54
    total = 0
    for para in text.split("\n"):
        total += max(1, int(math.ceil(wlen(para) * unit / max(width, 1.0))))
    return total + (1 if total > 4 else 0)


def est_height(text: str, size: float, width: float, lf: float) -> float:
    return est_lines(text, size, width) * size * lf


def initials(name: str) -> str:
    parts = [p for p in name.replace("\u00b7", " ").split(" ") if p]
    if not parts:
        return ""
    if wlen(parts[0][0]) == 2:
        return parts[0][0]
    if len(parts) == 1:
        return parts[0][:1].upper()
    return (parts[0][0] + parts[-1][0]).upper()
