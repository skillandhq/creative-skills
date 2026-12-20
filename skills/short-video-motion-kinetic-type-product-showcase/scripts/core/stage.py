"""Canvas stage: palette calibration, element builders, column layout and keyframe tracks (pure geometry)."""

from __future__ import annotations

import math
from typing import Any

from .textfit import esc, glyph_box, has_cjk, width_em, wrap_label
from .tokens import (
    DISPLAY_ADV,
    FIT_PROBE,
    LABEL_ADV,
    LABEL_CAP,
    MIN_DISPLAY_CAP_PX,
    MIN_LABEL_PX,
    MOODS,
    RATIOS,
    label,
)

LABEL_SPACING = 0.02
BASE_CSS = (
    ".kt{position:absolute;white-space:nowrap;line-height:1;margin:0;padding:0}"
    ".d{font-family:\"kt-display\",\"kt-cjk\",sans-serif;font-weight:900;font-synthesis:none;letter-spacing:0}"
    ".l{font-family:\"kt-label\",\"kt-cjk\",sans-serif;font-weight:600;font-synthesis:none;letter-spacing:.02em;line-height:1.25}"
    ".lb{font-weight:700}"
    ".bx{position:absolute}"
    ".ph{position:absolute;overflow:hidden}"
    ".ph img{position:absolute;display:block;max-width:none}"
    "svg.ko{position:absolute;left:0;top:0;display:block}"
)


def num(value: float, digits: int = 1) -> Any:
    out = round(float(value), digits)
    if out == 0:
        return 0
    return int(out) if out == int(out) else out


def _rgb(color: str) -> tuple[int, int, int]:
    return int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)


def _hex(rgb: tuple[float, float, float]) -> str:
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(round(c)))) for c in rgb)


def luminance(color: str) -> float:
    def lin(c: int) -> float:
        v = c / 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = _rgb(color)
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast(a: str, b: str) -> float:
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def mix(a: str, b: str, amount: float) -> str:
    ra, rb = _rgb(a), _rgb(b)
    return _hex(tuple(ra[i] + (rb[i] - ra[i]) * amount for i in range(3)))


def rgba(color: str, alpha: float) -> str:
    r, g, b = _rgb(color)
    return "rgba(%d,%d,%d,%s)" % (r, g, b, num(alpha, 2))


def palette(mood: str, accent_override: str) -> dict[str, Any]:
    """Mood colours with WCAG calibration: text on the accent block and accent text on ink both reach 4.5:1."""
    base = MOODS[mood]
    ink, paper = base["ink"], base["paper"]
    accent = accent_override or base["accent"]
    requested = accent
    use_ink = contrast(ink, accent) >= contrast(paper, accent)
    on_accent = ink if use_ink else paper
    steps = 0
    while contrast(on_accent, accent) < 4.5 and steps < 40:
        accent = mix(accent, "#FFFFFF" if use_ink else "#000000", 0.05)
        steps += 1
    hi = accent
    lift = 0
    while contrast(hi, ink) < 4.5 and lift < 40:
        hi = mix(hi, paper, 0.06)
        lift += 1
    return {
        "mood": mood, "name": base["name"], "ink": ink, "paper": paper, "accent": accent, "onAccent": on_accent,
        "hi": hi, "requestedAccent": requested, "calibrated": accent != requested,
        "contrastOnAccent": round(contrast(on_accent, accent), 2), "contrastHiOnInk": round(contrast(hi, ink), 2),
        "contrastPaperOnInk": round(contrast(paper, ink), 2),
    }


class Track:
    """Keyframe track for one full-canvas layer; scale and rotation pivot on the element, not the canvas."""

    def __init__(self, stage: "Stage", ax: float | None = None, ay: float | None = None) -> None:
        self.stage = stage
        self.ax = stage.W / 2.0 if ax is None else ax
        self.ay = stage.H / 2.0 if ay is None else ay
        self.state: dict[str, Any] = {"scale": 1.0, "dx": 0.0, "dy": 0.0, "rot": 0.0, "op": 1.0, "clip": (0.0, 0.0, 0.0, 0.0)}
        self.keys: list[dict[str, Any]] = []

    def key(self, t: float, ease: str | None = None, **change: Any) -> "Track":
        self.state.update(change)
        s = self.state
        vx, vy = self.ax - self.stage.W / 2.0, self.ay - self.stage.H / 2.0
        rad = math.radians(s["rot"])
        cos_a, sin_a = math.cos(rad), math.sin(rad)
        x = vx - s["scale"] * (vx * cos_a - vy * sin_a) + s["dx"]
        y = vy - s["scale"] * (vx * sin_a + vy * cos_a) + s["dy"]
        t = max(0.0, min(self.stage.dur, float(t)))
        if self.keys and t <= self.keys[-1]["t"]:
            t = self.keys[-1]["t"] + 0.001
        frame: dict[str, Any] = {"t": num(t, 3)}
        if num(x, 1):
            frame["x"] = num(x, 1)
        if num(y, 1):
            frame["y"] = num(y, 1)
        if abs(s["scale"] - 1.0) > 1e-6:
            frame["scale"] = num(s["scale"], 4)
        if abs(s["rot"]) > 1e-6:
            frame["rotate"] = num(s["rot"], 2)
        if s["op"] < 0.9995:
            frame["opacity"] = num(max(0.0, s["op"]), 3)
        if any(abs(c) > 1e-6 for c in s["clip"]):
            frame["clipInset"] = [num(min(100.0, max(0.0, c)), 3) for c in s["clip"]]
        if ease:
            frame["easing"] = ease
        self.keys.append(frame)
        return self

    def out(self) -> list[dict[str, Any]]:
        return self.keys


class Stage:
    def __init__(self, ratio: str, model: dict[str, Any], colors: dict[str, Any]) -> None:
        spec = RATIOS[ratio]
        self.ratio = ratio
        self.W, self.H = int(spec["w"]), int(spec["h"])
        self.shape = spec["shape"]
        self.safe = dict(spec["safe"])
        self.x0, self.y0 = self.safe["left"], self.safe["top"]
        self.x1, self.y1 = self.W - self.safe["right"], self.H - self.safe["bottom"]
        self.cw, self.ch = self.x1 - self.x0, self.y1 - self.y0
        self.lu = math.sqrt(self.W * self.H) / 1440.0
        self.lang = model["lang"]
        self.c = colors
        self.photos = {p["id"]: p for p in model["photos"]}
        probe = model.get("fontProbe") or {}
        self.adj_d = self._adjust(probe.get("display"), "display")
        self.adj_l = self._adjust(probe.get("label"), "label")
        self.dur = 0.0
        self.min_label = 10 ** 6
        self.min_cap = 10 ** 6
        self.problems: list[str] = []
        self.safe_margin = 10 ** 6

    @staticmethod
    def _adjust(measured: Any, face: str) -> float:
        if not measured:
            return 1.0
        table = DISPLAY_ADV if face == "display" else LABEL_ADV
        baked = sum(table.get(ch, 0.5) for ch in FIT_PROBE)
        ratio = float(measured) / baked
        return 1.0 if abs(ratio - 1.0) < 0.015 else max(0.8, min(1.6, ratio))

    # ---- measuring
    def L(self, px: float) -> int:
        return int(max(MIN_LABEL_PX, round(px * self.lu)))

    def dw(self, text: str) -> float:
        return width_em(text, "display", 0.0, self.adj_d)

    def lw(self, text: str, size: float) -> float:
        return width_em(text, "label", LABEL_SPACING, self.adj_l) * size

    def fit(self, text: str, max_w: float, max_cap: float) -> tuple[float, float, float]:
        box = glyph_box(text)
        fs = min(max_w / max(0.2, self.dw(text)), max_cap / box["height"])
        return fs, self.dw(text) * fs, box["height"] * fs

    def note(self, x: float, y: float, w: float, h: float, what: str, cap: float | None = None,
             label_px: float | None = None) -> None:
        slack = 1.5
        margin = min(x - self.x0, y - self.y0, self.x1 - (x + w), self.y1 - (y + h))
        self.safe_margin = min(self.safe_margin, margin)
        if margin < -slack:
            self.problems.append("%s leaves the %s safe box by %d px" % (what, self.ratio, int(round(-margin))))
        if cap is not None:
            self.min_cap = min(self.min_cap, cap)
            if cap < MIN_DISPLAY_CAP_PX * self.lu:
                self.problems.append("%s would shrink below the minimum display size in %s" % (what, self.ratio))
        if label_px is not None:
            self.min_label = min(self.min_label, label_px)

    # ---- element builders (absolute px on the canvas)
    def disp(self, text: str, x: float, cap_top: float, fs: float, color: str, what: str = "display text",
             check: bool = True, extra: str = "") -> str:
        box = glyph_box(text)
        if check:
            self.note(x, cap_top, self.dw(text) * fs, box["height"] * fs, what, cap=box["height"] * fs)
        return '<div class="kt d" style="left:%spx;top:%spx;font-size:%spx;color:%s%s">%s</div>' % (
            num(x), num(cap_top - box["top"] * fs), num(fs, 2), color, extra, esc(text))

    def lab(self, lines: list[str], x: float, cap_top: float, size: float, color: str, bold: bool = False,
            what: str = "label", check: bool = True, align: str = "left", width: float = 0.0) -> str:
        text = "<br>".join(esc(line) for line in lines)
        off = 0.165 if any(has_cjk(line) for line in lines) else 0.325
        if check:
            widest = max(self.lw(line, size) for line in lines) if lines else 0.0
            left = x if align == "left" else x + width - widest
            self.note(left, cap_top, widest, self.lab_h(lines, size), what, label_px=size)
        style = "left:%spx;top:%spx;font-size:%spx;color:%s" % (num(x), num(cap_top - off * size), num(size, 2), color)
        if align != "left":
            style += ";width:%spx;text-align:%s" % (num(width), align)
        return '<div class="kt l%s" style="%s">%s</div>' % (" lb" if bold else "", style, text)

    @staticmethod
    def lab_h(lines: list[str], size: float) -> float:
        cap = 0.9 if any(has_cjk(line) for line in lines) else LABEL_CAP
        return size * (1.25 * (max(1, len(lines)) - 1) + cap)

    def wrap(self, text: str, size: float, max_w: float, max_lines: int, what: str) -> list[str]:
        if not text:
            return []
        lines = wrap_label(text, size, max_w, max_lines, self.adj_l, LABEL_SPACING)
        if lines is None:
            self.problems.append("%s is too long for %s; shorten it" % (what, self.ratio))
            return [text]
        return lines

    def rect(self, x: float, y: float, w: float, h: float, color: str, extra: str = "") -> str:
        return '<div class="bx" style="left:%spx;top:%spx;width:%spx;height:%spx;background:%s%s"></div>' % (
            num(x), num(y), num(w), num(h), color, extra)

    def chip(self, text: str, x: float, y: float, size: float, bg: str, fg: str, bold: bool = True,
             what: str = "chip", check: bool = True, anchor: str = "left") -> tuple[str, float, float]:
        """Solid label chip; returns (html, width, height). `anchor` right means x is the right edge."""
        pad_x, height = size * 0.5, size * 1.62
        width = self.lw(text, size) + pad_x * 2
        left = x if anchor == "left" else x - width
        cap = 0.9 if has_cjk(text) else LABEL_CAP
        if check:
            self.note(left, y, width, height, what, label_px=size)
        html = self.rect(left, y, width, height, bg) + self.lab([text], left + pad_x, y + (height - cap * size) / 2.0,
                                                               size, fg, bold, check=False)
        return html, width, height

    def photo(self, pid: str, x: float, y: float, w: float, h: float, extra: str = "") -> str:
        p = self.photos[pid]
        scale = max(w / p["width"], h / p["height"])
        iw, ih = p["width"] * scale, p["height"] * scale
        ox = min(0.0, max(w - iw, w / 2.0 - p["fx"] * iw))
        oy = min(0.0, max(h - ih, h / 2.0 - p["fy"] * ih))
        html = ('<div class="ph" style="left:%spx;top:%spx;width:%spx;height:%spx%s">'
                '<img data-asset-id="%s" alt="" style="left:%spx;top:%spx;width:%spx;height:%spx"></div>') % (
                    num(x), num(y), num(w), num(h), extra, esc(pid), num(ox), num(oy), num(iw), num(ih))
        if p["kind"] == "render":
            size = self.L(26)
            cx = max(x + size * 0.4, self.x0)
            cy = max(y + size * 0.4, self.y0)
            if cy < self.y0 + self.hud_h() + size * 0.4 and cx < self.x0 + self.cw * 0.4:
                cy = self.y0 + self.hud_h() + size * 0.4
            html += self.chip(label("render", self.lang), cx, cy, size, self.c["ink"], self.c["paper"], check=False)[0]
        return html

    def hud(self, surface: str, counter: str = "", brand: str = "") -> str:
        """Brand tag and shot counter as solid chips so they read on ink, colour block or photo."""
        bg, fg = (self.c["accent"], self.c["onAccent"]) if surface == "ink" else (self.c["ink"], self.c["paper"])
        size = self.L(32)
        html = self.chip(brand, self.x0, self.y0, size, bg, fg, what="brand tag")[0] if brand else ""
        if counter:
            html += self.chip(counter, self.x1, self.y0, size, bg, fg, what="shot counter", anchor="right")[0]
        return html

    def hud_h(self) -> float:
        return self.L(32) * 1.62

    # ---- column flow layout
    def flow(self, x: float, top: float, width: float, bottom: float, items: list[dict[str, Any]],
             valign: str = "top") -> dict[str, dict[str, Any]]:
        """Stack display lines, stats and labels in a column; display sizes shrink together until the column fits."""
        avail = bottom - top
        factor = 1.0
        placed: list[dict[str, Any]] = []
        for _ in range(8):
            placed = []
            total = flex = 0.0
            for item in items:
                kind = item["k"]
                out = dict(item)
                if kind == "disp":
                    fs, w, cap = self.fit(item["text"], item.get("w", width), item["max_cap"] * factor)
                    out.update(fs=fs, w=w, h=cap)
                    flex += cap
                elif kind == "stat":
                    ratio = 0.46
                    box = glyph_box(item["value"])
                    unit_w = (self.dw(item["unit"]) * ratio + 0.1) if item["unit"] else 0.0
                    fs = min(item.get("w", width) / (self.dw(item["value"]) + unit_w), item["max_cap"] * factor / box["height"])
                    out.update(fs=fs, h=box["height"] * fs, w=(self.dw(item["value"]) + unit_w) * fs,
                               unit_fs=fs * ratio, unit_x=(self.dw(item["value"]) + 0.1) * fs)
                    flex += out["h"]
                elif kind == "label":
                    out.update(h=self.lab_h(item["lines"], item["size"]),
                               w=max(self.lw(line, item["size"]) for line in item["lines"]))
                else:
                    out.update(h=item["h"], w=item.get("w", width))
                gap = item.get("gap", 0.0) * (factor if kind in ("disp", "stat") else 1.0)
                out["gap_px"] = gap
                total += out["h"] + gap
                placed.append(out)
            if placed:
                total -= placed[-1]["gap_px"]
            if total <= avail + 0.5 or flex <= 0:
                break
            factor *= max(0.5, (avail - (total - flex)) / flex) * 0.995
        if total > avail + 0.5:
            self.problems.append("text does not fit the %s layout; shorten headline or sub line" % self.ratio)
        y = top + ((avail - total) / 2.0 if valign == "center" else (avail - total if valign == "bottom" else 0.0))
        result: dict[str, dict[str, Any]] = {}
        for out in placed:
            out["x"], out["y"] = x, y
            y += out["h"] + out["gap_px"]
            result[out["id"]] = out
        return result
