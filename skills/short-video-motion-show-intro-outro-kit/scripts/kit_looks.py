"""Shared parts of the three looks: elements, text helpers, and the frame loop contract.

Imported by look_marquee.py, look_broadcast.py, look_lofi.py and render.py. A look turns the show lines into
text boxes (fits), sprite cells, and timed elements; this module holds what they share.
"""
from __future__ import annotations

import math

import kit_motion as motion
import kit_page as page
import kit_styles as styles
from kit_page import Cell, Fit, esc

FPS = 30
ASPECTS = {"16x9": (1920, 1080), "9x16": (1080, 1920)}
# Title-safe area (90 %) and the 9:16 platform-interface margins used by the checks and the layout rules.
SAFE = {"16x9": (96, 54, 1824, 1026), "9x16": (54, 220, 1026, 1440)}
# 9:16 platforms stack their buttons along the right edge; no text there.
RAIL = {"9x16": (940, 700, 1080, 1500)}
# Lower thirds: (default position, limit when long names need more room; they grow upwards, never into the
# caption band below).
LT_ZONES = {"16x9": ((96, 744, 1824, 900), (96, 700, 1824, 900)),
            "9x16": ((72, 980, 912, 1150), (72, 940, 912, 1150))}


class Element:
    """One deliverable clip of one aspect ratio."""

    def __init__(self, eid: str, kind: str, label: str, seconds: float, draw, *, opaque: bool = False,
                 overlay: bool = True, hold: float = 0.0, plates=None, texts=None, name_rect=None, story=None,
                 png_default: bool = False, still=False, cids=(), lines=()):
        self.eid, self.kind, self.label = eid, kind, label
        self.cids = [c for c in cids if c]
        self.lines = [l for l in lines if l]
        self.frames = int(round(seconds * FPS))
        self.seconds = self.frames / FPS
        self.draw = draw
        self.opaque, self.overlay, self.png_default, self.still = opaque, overlay, png_default, still
        self.hold = hold
        self.plates = plates or []
        self.texts = texts or []
        self.name_rect = name_rect
        self.story = story or []

    def frame(self, size, index: int):
        image = motion.blank(size)
        self.draw(image, index / FPS)
        return image


class Look:
    key = ""

    def __init__(self, tokens: dict, palette: dict, rhythm: dict, text: dict, aspect: str, fonts: page.FontPlan,
                 options: dict):
        self.t, self.pal, self.rhythm, self.text = tokens, palette, rhythm, text
        self.aspect, self.fonts, self.opt = aspect, fonts, options
        self.W, self.H = ASPECTS[aspect]
        self.S = tokens["sizes"][aspect]
        self.L = tokens["layout"][aspect]
        self.M = tokens["motion"]
        self.f: dict[str, Fit] = {}
        self.cells: list[Cell] = []
        self.sp: dict = {}
        self.problems: list[str] = []
        self.solo = None

    # -- text boxes
    def fit(self, fid, text, role, lang, sizes, max_w, **kw) -> Fit:
        if kw.get("upper") is None:
            kw.pop("upper", None)
        item = Fit(fid, text, role, lang, sizes, max_w, **kw)
        self.f[fid] = item
        return item

    def tx(self, fid, x, y, color, part="text", extra="") -> str:
        fit = self.f[fid]
        attr = " data-part='%s'" % part if part else ""
        return "<div class=tx%s style='left:%.1fpx;top:%.1fpx;%s'>%s</div>" % (
            attr, x, y, fit.style(self.fonts, color, extra), esc(fit.text))

    def box(self, x, y, w, h, style, part="plate", inner="") -> str:
        attr = " data-part='%s'" % part if part else ""
        return "<div class=abs%s style='left:%.1fpx;top:%.1fpx;width:%.1fpx;height:%.1fpx;%s'>%s</div>" % (
            attr, x, y, w, h, style, inner)

    def cell(self, cid, x, y, w, h, inner, parts=("all",)) -> Cell:
        item = Cell(cid, x, y, w, h, "".join(inner) if isinstance(inner, list) else inner, parts)
        self.cells.append(item)
        return item

    def rail_width(self, x0, width, y0, y1, centred=False) -> int:
        """Width a text box may use so it stays left of the 9:16 platform buttons (layout rule 1)."""
        rail = RAIL.get(self.aspect)
        if not rail or y1 <= rail[1] or y0 >= rail[3]:
            return int(width)
        edge = rail[0] - 12
        if centred:
            return int(min(width, 2 * (edge - (x0 + width / 2))))
        return int(min(width, edge - x0))

    def overflow_check(self):
        for fit in self.f.values():
            if fit.overflow:
                self.problems.append("%s: \"%s\" does not fit within %d lines at %s; give a shorter form." % (
                    self.aspect, fit.text, fit.lines, self.t["name"]["en"]))

    # -- drawing
    def visible(self, key) -> bool:
        """While a plate mask is being measured only that plate's own pixels are drawn."""
        return self.solo is None or (key[0] in self.solo and key[1] in ("plate", "all"))

    def plate_mask(self, element, cids, t):
        self.solo = set(cids)
        try:
            image = motion.blank((self.W, self.H))
            element.draw(image, t)
        finally:
            self.solo = None
        return image.getchannel("A")

    def put(self, frame, key, dx=0.0, dy=0.0, **kw):
        sprite = self.sp.get(key)
        if sprite is None or not self.visible(key):
            return
        anchor = kw.pop("anchor", None)
        motion.draw(frame, sprite.image, sprite.x + dx, sprite.y + dy, anchor=anchor, **kw)

    def rect(self, key):
        sprite = self.sp.get(key)
        if sprite is None:
            return None
        return (sprite.x, sprite.y, sprite.x + sprite.w, sprite.y + sprite.h)

    # -- contract
    def build_fits(self):
        raise NotImplementedError

    def build_cells(self):
        raise NotImplementedError

    def elements(self) -> list[Element]:
        raise NotImplementedError

    def background(self) -> str:
        """Full-frame HTML for the opaque background of the MP4 versions."""
        raise NotImplementedError

    def grain(self) -> bool:
        return False


def plate_edge(fill: str, shadow: bool = True) -> str:
    """Edge of a text plate (layout rule 2): a 2 px inner keyline that contrasts with dark footage on dark
    plates and with bright footage on light plates, plus a drop shadow that separates it from bright footage."""
    light = styles.luminance(styles.hex_rgb(fill)) > 0.18
    keyline = "inset 0 0 0 2px rgba(0,0,0,.30)" if light else "inset 0 0 0 2px rgba(255,255,255,.32)"
    return "box-shadow:%s%s" % (keyline, ",0 6px 18px rgba(0,0,0,.35)" if shadow else "")


def union(*rects):
    rects = [r for r in rects if r]
    if not rects:
        return None
    return (min(r[0] for r in rects), min(r[1] for r in rects), max(r[2] for r in rects), max(r[3] for r in rects))


def stagger(n, total, per):
    return 0.0 if n <= 1 else min(per, total / (n - 1))


def exit_start(seconds, out_len):
    """Second at which an exit of `out_len` must start so that it ends exactly on the last frame."""
    return (int(round(seconds * FPS)) - 1) / FPS - out_len


def pulse(t, start, period):
    return int(math.floor(max(0.0, t - start) / period))
