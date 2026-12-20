"""Procedural Storybook Watercolor paper, bound book-spine stitch, folded-corner story
frames, watercolor underlines, leafy medallions, and 24 100% original zero-text
storybook characters & props (Python stdlib only).

All artwork is deterministic, smooth, anti-aliased and contains zero letters or digits:
every heading, bullet, table cell, question and answer remains native editable text in
PowerPoint and LibreOffice Impress. Never imitates any third-party picture-book, cartoon
or film character.
"""

from __future__ import annotations

import math
import struct
import zlib

from skilland_pptx import ImageData

_CACHE: dict = {}


def _rgb(hex_rgb: str) -> tuple[int, int, int]:
    h = hex_rgb.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _mix(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return (
        int(a[0] * (1.0 - t) + b[0] * t),
        int(a[1] * (1.0 - t) + b[1] * t),
        int(a[2] * (1.0 - t) + b[2] * t),
    )


def _png_bytes(width: int, height: int, raw_rows: bytes, color_type: int = 6) -> bytes:
    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw_rows, 6)) + chunk(b"IEND", b"")


# --------------------------------------------------------------------------- RGBA vector canvas


class _Canvas:
    """Fast anti-aliased RGBA canvas (pure stdlib) for original storybook illustrations."""

    def __init__(self, w: int, h: int) -> None:
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 4)

    def put(self, x: int, y: int, col: tuple[int, int, int], alpha: float) -> None:
        if x < 0 or x >= self.w or y < 0 or y >= self.h or alpha <= 0.002:
            return
        a = min(1.0, alpha)
        idx = (y * self.w + x) * 4
        da = self.buf[idx + 3] / 255.0
        out_a = a + da * (1.0 - a)
        if out_a <= 1e-6:
            return
        inv = da * (1.0 - a)
        self.buf[idx] = int((col[0] * a + self.buf[idx] * inv) / out_a)
        self.buf[idx + 1] = int((col[1] * a + self.buf[idx + 1] * inv) / out_a)
        self.buf[idx + 2] = int((col[2] * a + self.buf[idx + 2] * inv) / out_a)
        self.buf[idx + 3] = int(min(255, round(out_a * 255)))

    def circle(self, cx: float, cy: float, r: float, fill: tuple[int, int, int] | None = None,
               stroke: tuple[int, int, int] | None = None, sw: float = 0.0, alpha: float = 1.0) -> None:
        pad = r + sw * 0.5 + 2.0
        x0 = max(0, int(math.floor(cx - pad)))
        x1 = min(self.w - 1, int(math.ceil(cx + pad)))
        y0 = max(0, int(math.floor(cy - pad)))
        y1 = min(self.h - 1, int(math.ceil(cy + pad)))
        r_out = r + sw * 0.5
        r_in = max(0.0, r - sw * 0.5)
        for y in range(y0, y1 + 1):
            dy = y + 0.5 - cy
            for x in range(x0, x1 + 1):
                d = math.hypot(x + 0.5 - cx, dy)
                if fill is not None and d < r + 0.8:
                    cov = max(0.0, min(1.0, r + 0.5 - d))
                    if cov > 0:
                        self.put(x, y, fill, alpha * cov)
                if stroke is not None and sw > 0 and r_in - 0.8 < d < r_out + 0.8:
                    cov = max(0.0, min(1.0, min(r_out + 0.5 - d, d - (r_in - 0.5))))
                    if cov > 0:
                        self.put(x, y, stroke, alpha * cov)

    def soft_wash(self, cx: float, cy: float, rx: float, ry: float, col: tuple[int, int, int], alpha: float = 0.25) -> None:
        x0 = max(0, int(math.floor(cx - rx - 1)))
        x1 = min(self.w - 1, int(math.ceil(cx + rx + 1)))
        y0 = max(0, int(math.floor(cy - ry - 1)))
        y1 = min(self.h - 1, int(math.ceil(cy + ry + 1)))
        irx = 1.0 / max(1.0, rx)
        iry = 1.0 / max(1.0, ry)
        for y in range(y0, y1 + 1):
            dy = (y + 0.5 - cy) * iry
            dy2 = dy * dy
            for x in range(x0, x1 + 1):
                dx = (x + 0.5 - cx) * irx
                d2 = dx * dx + dy2
                if d2 < 1.0:
                    fall = (1.0 - d2) ** 1.7
                    self.put(x, y, col, alpha * fall)

    def ellipse(self, cx: float, cy: float, rx: float, ry: float, fill: tuple[int, int, int] | None = None,
                stroke: tuple[int, int, int] | None = None, sw: float = 0.0, alpha: float = 1.0, angle: float = 0.0) -> None:
        rad = math.radians(angle)
        ca, sa = math.cos(rad), math.sin(rad)
        reach = max(rx, ry) + sw + 2.5
        x0 = max(0, int(math.floor(cx - reach)))
        x1 = min(self.w - 1, int(math.ceil(cx + reach)))
        y0 = max(0, int(math.floor(cy - reach)))
        y1 = min(self.h - 1, int(math.ceil(cy + reach)))
        s_scale = min(rx, ry)
        for y in range(y0, y1 + 1):
            dy0 = y + 0.5 - cy
            for x in range(x0, x1 + 1):
                dx0 = x + 0.5 - cx
                lx = dx0 * ca + dy0 * sa
                ly = -dx0 * sa + dy0 * ca
                v = math.hypot(lx / max(0.5, rx), ly / max(0.5, ry))
                dist_px = (v - 1.0) * s_scale
                if fill is not None and dist_px < 0.8:
                    cov = max(0.0, min(1.0, 0.5 - dist_px))
                    if cov > 0:
                        self.put(x, y, fill, alpha * cov)
                if stroke is not None and sw > 0 and abs(dist_px) < sw * 0.5 + 0.8:
                    cov = max(0.0, min(1.0, sw * 0.5 + 0.5 - abs(dist_px)))
                    if cov > 0:
                        self.put(x, y, stroke, alpha * cov)

    def rrect(self, x: float, y: float, w: float, h: float, r: float, fill: tuple[int, int, int] | None = None,
              stroke: tuple[int, int, int] | None = None, sw: float = 0.0, alpha: float = 1.0, dashed: bool = False) -> None:
        r = min(r, w * 0.5, h * 0.5)
        cx, cy = x + w * 0.5, y + h * 0.5
        hw, hh = w * 0.5 - r, h * 0.5 - r
        pad = sw + 2.0
        x0 = max(0, int(math.floor(x - pad)))
        x1 = min(self.w - 1, int(math.ceil(x + w + pad)))
        y0 = max(0, int(math.floor(y - pad)))
        y1 = min(self.h - 1, int(math.ceil(y + h + pad)))
        # Fast interior bounds (strictly inside fill, outside border/corners)
        margin = max(r, sw * 0.5 + 2.0)
        ix0 = max(x0, int(math.ceil(x + margin)))
        ix1 = min(x1, int(math.floor(x + w - margin)))
        iy0 = max(y0, int(math.ceil(y + margin)))
        iy1 = min(y1, int(math.floor(y + h - margin)))
        has_fast = ix0 < ix1 and iy0 < iy1
        if has_fast and fill is not None:
            if alpha >= 0.99:
                pix = bytes((fill[0], fill[1], fill[2], 255))
                span = pix * (ix1 - ix0 + 1)
                for yy in range(iy0, iy1 + 1):
                    base = (yy * self.w + ix0) * 4
                    self.buf[base:base + len(span)] = span
            else:
                for yy in range(iy0, iy1 + 1):
                    for xx in range(ix0, ix1 + 1):
                        self.put(xx, yy, fill, alpha)
        for yy in range(y0, y1 + 1):
            dy = abs(yy + 0.5 - cy) - hh
            in_iy = has_fast and iy0 <= yy <= iy1
            x_ranges = ((x0, ix0 - 1), (ix1 + 1, x1)) if in_iy else ((x0, x1),)
            for rx0, rx1 in x_ranges:
                for xx in range(rx0, rx1 + 1):
                    dx = abs(xx + 0.5 - cx) - hw
                    sd = math.hypot(max(dx, 0.0), max(dy, 0.0)) + min(max(dx, dy), 0.0) - r
                    if fill is not None and sd < 0.8:
                        cov = max(0.0, min(1.0, 0.5 - sd))
                        if cov > 0:
                            self.put(xx, yy, fill, alpha * cov)
                    if stroke is not None and sw > 0 and abs(sd) < sw * 0.5 + 0.8:
                        if dashed and ((xx + yy) % 18) > 10:
                            continue
                        cov = max(0.0, min(1.0, sw * 0.5 + 0.5 - abs(sd)))
                        if cov > 0:
                            self.put(xx, yy, stroke, alpha * cov)

    def line(self, x1: float, y1: float, x2: float, y2: float, col: tuple[int, int, int],
             sw: float = 3.0, alpha: float = 1.0) -> None:
        pad = sw * 0.5 + 2.0
        bx0 = max(0, int(math.floor(min(x1, x2) - pad)))
        bx1 = min(self.w - 1, int(math.ceil(max(x1, x2) + pad)))
        by0 = max(0, int(math.floor(min(y1, y2) - pad)))
        by1 = min(self.h - 1, int(math.ceil(max(y1, y2) + pad)))
        vx, vy = x2 - x1, y2 - y1
        l2 = vx * vx + vy * vy
        half = sw * 0.5
        for y in range(by0, by1 + 1):
            py = y + 0.5
            for x in range(bx0, bx1 + 1):
                px = x + 0.5
                t = 0.0 if l2 < 1e-6 else max(0.0, min(1.0, ((px - x1) * vx + (py - y1) * vy) / l2))
                d = math.hypot(px - (x1 + t * vx), py - (y1 + t * vy))
                if d < half + 0.8:
                    cov = max(0.0, min(1.0, half + 0.5 - d))
                    self.put(x, y, col, alpha * cov)

    def poly(self, pts: list[tuple[float, float]], fill: tuple[int, int, int] | None = None,
             stroke: tuple[int, int, int] | None = None, sw: float = 0.0, alpha: float = 1.0) -> None:
        if len(pts) < 3:
            return
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        pad = sw + 2.0
        x0 = max(0, int(math.floor(min(xs) - pad)))
        x1 = min(self.w - 1, int(math.ceil(max(xs) + pad)))
        y0 = max(0, int(math.floor(min(ys) - pad)))
        y1 = min(self.h - 1, int(math.ceil(max(ys) + pad)))
        n = len(pts)
        if fill is not None:
            for y in range(y0, y1 + 1):
                py = y + 0.5
                nodes = []
                for i in range(n):
                    ax, ay = pts[i]
                    bx, by = pts[(i + 1) % n]
                    if (ay <= py < by) or (by <= py < ay):
                        nodes.append(ax + (py - ay) * (bx - ax) / (by - ay))
                nodes.sort()
                for j in range(0, len(nodes) - 1, 2):
                    sx = max(x0, int(math.floor(nodes[j])))
                    ex = min(x1, int(math.ceil(nodes[j + 1])))
                    for x in range(sx, ex + 1):
                        cov = max(0.0, min(1.0, min(x + 1.0 - nodes[j], nodes[j + 1] - x)))
                        if cov > 0:
                            self.put(x, y, fill, alpha * cov)
        if stroke is not None and sw > 0:
            for i in range(n):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % n]
                self.line(ax, ay, bx, by, stroke, sw, alpha)

    def arc(self, cx: float, cy: float, r: float, a0: float, a1: float, col: tuple[int, int, int],
            sw: float = 3.5, alpha: float = 1.0) -> None:
        steps = max(12, int(abs(a1 - a0) / 6))
        prev = None
        for i in range(steps + 1):
            ang = math.radians(a0 + (a1 - a0) * i / steps)
            pt = (cx + math.cos(ang) * r, cy + math.sin(ang) * r)
            if prev is not None:
                self.line(prev[0], prev[1], pt[0], pt[1], col, sw, alpha)
            prev = pt

    def to_image(self) -> ImageData:
        rows = bytearray()
        row_bytes = self.w * 4
        for y in range(self.h):
            rows.append(0)
            start = y * row_bytes
            rows += self.buf[start:start + row_bytes]
        return ImageData(data=_png_bytes(self.w, self.h, bytes(rows), color_type=6), kind="png", width=self.w, height=self.h)


# --------------------------------------------------------------------------- watercolor storybook paper (960x540)


def storybook_paper(palette: dict, palette_key: str = "warm-cream", seed: int = 1) -> ImageData:
    """960x540 warm cotton watercolor storybook page with subtle paper fiber texture,
    soft corner watercolor washes, left bound book-spine stitch, top bookmark ribbon
    and rolling hand-drawn hill footer line (clear of slide number)."""
    key = ("sb_paper", palette_key, palette["bg"], palette["spine"], palette["wash_a"], seed)
    if key in _CACHE:
        return _CACHE[key]

    w, h = 960, 540
    br, bg_c, bb = _rgb(palette["bg"])
    c_wash_a = _rgb(palette["wash_a"])
    c_wash_b = _rgb(palette["wash_b"])
    c_wash_c = _rgb(palette["wash_c"])
    c_spine = _rgb(palette["spine"])
    c_coral = _rgb(palette["coral_fill"])
    c_sage = _rgb(palette["sage_fill"])
    c_honey = _rgb(palette["honey_fill"])
    c_sky = _rgb(palette["sky_fill"])
    c_rule = _rgb(palette["rule"])
    c_outline = _rgb(palette["outline"])
    c_white = (255, 255, 255)

    # Pre-fill base paper with very gentle deterministic cotton grain (+/- 2 RGB) using tiled 64px rows
    tile_w = 64
    tile_h = 32
    tile_rows = []
    for ty in range(tile_h):
        tr_b = bytearray(tile_w * 3)
        for tx in range(tile_w):
            n = ((tx * 37 + ty * 59 + seed * 13) ^ (tx * 17 - ty * 23)) & 7
            delta = (n - 3) // 2
            idx = tx * 3
            tr_b[idx] = max(0, min(255, br + delta))
            tr_b[idx + 1] = max(0, min(255, bg_c + delta))
            tr_b[idx + 2] = max(0, min(255, bb + delta))
        tile_rows.append((bytes(tr_b) * (w // tile_w + 1))[:w * 3])
    rows = bytearray()
    stride = w * 3 + 1
    for y in range(h):
        rows.append(0)
        rows += tile_rows[y % tile_h]

    def blend(xx: int, yy: int, col: tuple[int, int, int], alpha: float) -> None:
        if xx < 0 or xx >= w or yy < 0 or yy >= h or alpha <= 0.002:
            return
        idx = yy * stride + 1 + xx * 3
        rr, gg, bb_v = col
        if alpha >= 0.99:
            rows[idx], rows[idx + 1], rows[idx + 2] = rr, gg, bb_v
        else:
            inv = 1.0 - alpha
            rows[idx] = int(rr * alpha + rows[idx] * inv)
            rows[idx + 1] = int(gg * alpha + rows[idx + 1] * inv)
            rows[idx + 2] = int(bb_v * alpha + rows[idx + 2] * inv)

    def wash(cx: float, cy: float, rx: float, ry: float, col: tuple[int, int, int], peak: float) -> None:
        x0 = max(0, int(cx - rx))
        x1 = min(w - 1, int(cx + rx))
        y0 = max(0, int(cy - ry))
        y1 = min(h - 1, int(cy + ry))
        irx, iry = 1.0 / max(1.0, rx), 1.0 / max(1.0, ry)
        for yy in range(y0, y1 + 1):
            dy = (yy - cy) * iry
            dy2 = dy * dy
            for xx in range(x0, x1 + 1):
                dx = (xx - cx) * irx
                d2 = dx * dx + dy2
                if d2 < 1.0:
                    blend(xx, yy, col, peak * ((1.0 - d2) ** 1.65))

    def disc(cx: float, cy: float, r: float, col: tuple[int, int, int], alpha: float = 1.0) -> None:
        x0 = max(0, int(math.floor(cx - r - 1)))
        x1 = min(w - 1, int(math.ceil(cx + r + 1)))
        y0 = max(0, int(math.floor(cy - r - 1)))
        y1 = min(h - 1, int(math.ceil(cy + r + 1)))
        for yy in range(y0, y1 + 1):
            dy = yy + 0.5 - cy
            for xx in range(x0, x1 + 1):
                d = math.hypot(xx + 0.5 - cx, dy)
                if d < r + 0.8:
                    blend(xx, yy, col, alpha * max(0.0, min(1.0, r + 0.5 - d)))

    # Soft watercolor corner washes (gentle, eye-friendly, keeps center paper clean)
    wash(76, 46, 175, 118, c_wash_a, 0.34)
    wash(895, 58, 165, 112, c_wash_c, 0.32)
    wash(885, 495, 170, 100, c_wash_b, 0.30)
    wash(96, 498, 155, 92, c_wash_b, 0.24)

    # Left storybook hardbound spine band (x = 0..14) + soft fold shadow (x = 14..22)
    for yy in range(h):
        for xx in range(14):
            blend(xx, yy, c_spine, 0.62)
        for xx in range(14, 22):
            blend(xx, yy, c_outline, 0.10 * (1.0 - (xx - 14) / 8.0))
        # Subtle stitched binding dashes along x = 26
        if (yy % 16) < 7 and 20 <= yy <= 520:
            blend(25, yy, c_rule, 0.85)
            blend(26, yy, c_rule, 0.65)

    # Top thin watercolor storybook trim ribbon (x = 14..960, y = 0..6)
    trim_cols = (c_coral, c_honey, c_sage, c_sky)
    seg = 120
    for xx in range(14, w):
        ci = ((xx - 14) // seg + seed) % 4
        col = trim_cols[ci]
        for yy in range(0, 6):
            blend(xx, yy, col, 0.72 * (1.0 - yy / 9.0))

    # Top-right bookmark ribbon tail (x = 918..942, y = 0..38, clear of title/pill area)
    for yy in range(0, 36):
        for xx in range(918, 942):
            notch = 36 - abs(xx - 930) * 0.75
            if yy <= notch:
                blend(xx, yy, c_coral, 0.86)
                if xx in (921, 938) and yy < notch - 4 and (yy % 5) < 3:
                    blend(xx, yy, c_white, 0.75)

    # Bottom gentle hand-drawn hill wave line (x = 46..850, clear of slide number on far right)
    for xx in range(46, 850):
        wy = 523.5 + math.sin(xx * 0.022 + seed) * 2.2
        yi = int(round(wy))
        blend(xx, yi, c_rule, 0.80)
        blend(xx, yi + 1, c_rule, 0.45)

    # Tiny storybook watercolor meadow dots on bottom-left (x = 46..102)
    disc(52, 521, 4.5, c_sage, 0.85)
    disc(66, 523, 3.8, c_honey, 0.88)
    disc(79, 521, 4.2, c_coral, 0.82)

    img = ImageData(data=_png_bytes(w, h, bytes(rows), color_type=2), kind="png", width=w, height=h)
    _CACHE[key] = img
    return img


# --------------------------------------------------------------------------- story frames & decorative strokes


def story_frame(
    w_pt: float,
    h_pt: float,
    fill_hex: str,
    border_hex: str,
    shadow_hex: str,
    *,
    fold_hex: str | None = None,
    ribbon_hex: str | None = None,
    dashed: bool = False,
    radius: float = 18.0,
) -> ImageData:
    """Storybook rounded illustration card with warm paper shadow, gentle double-ring feel,
    and optional folded page-corner ear or top bookmark ribbon tab."""
    key = ("sb_frame", round(w_pt), round(h_pt), fill_hex, border_hex, shadow_hex, fold_hex, ribbon_hex, dashed, round(radius))
    if key in _CACHE:
        return _CACHE[key]

    pad_l, pad_r, pad_b = 4, 8, 8
    pad_t = 12 if ribbon_hex else 4
    w = max(48, int(round(w_pt)) + pad_l + pad_r)
    h = max(48, int(round(h_pt)) + pad_t + pad_b)
    c = _Canvas(w, h)
    c_fill = _rgb(fill_hex)
    c_border = _rgb(border_hex)
    c_shadow = _rgb(shadow_hex)
    c_inner = _mix(c_border, (255, 255, 255), 0.55)

    # Warm offset book-page shadow
    c.rrect(pad_l + 3.5, pad_t + 4.0, w_pt, h_pt, radius, fill=c_shadow, alpha=0.58)
    # Main card surface + storybook border
    c.rrect(pad_l, pad_t, w_pt, h_pt, radius, fill=c_fill, stroke=c_border, sw=2.3, dashed=dashed)
    # Subtle inner hand-ruled storybook hairline
    if w_pt > 80 and h_pt > 60 and not dashed:
        c.rrect(pad_l + 5.5, pad_t + 5.5, w_pt - 11.0, h_pt - 11.0, max(6.0, radius - 4.0), stroke=c_inner, sw=1.0, alpha=0.65)

    # Optional folded page-corner accent (top-right inside frame corner)
    if fold_hex:
        f_col = _rgb(fold_hex)
        f_dark = _mix(f_col, (60, 42, 30), 0.25)
        fx = pad_l + w_pt - 24.0
        fy = pad_t + 3.0
        c.poly([(fx, fy), (fx + 20.0, fy + 20.0), (fx, fy + 20.0)], fill=f_col, stroke=f_dark, sw=1.4, alpha=0.92)
        c.line(fx, fy + 20.0, fx + 20.0, fy + 20.0, c_shadow, sw=2.0, alpha=0.55)

    # Optional top centered bookmark ribbon tab
    if ribbon_hex:
        r_col = _rgb(ribbon_hex)
        r_edge = _mix(r_col, (255, 255, 255), 0.40)
        rw = min(96.0, max(52.0, w_pt * 0.14))
        rx = pad_l + w_pt * 0.5 - rw * 0.5
        c.rrect(rx, 2.0, rw, 15.0, 5.5, fill=r_col, alpha=0.88)
        c.line(rx + 8.0, 9.5, rx + rw - 8.0, 9.5, r_edge, sw=1.4, alpha=0.85)

    img = c.to_image()
    _CACHE[key] = img
    return img


def watercolor_underline(w_pt: float, main_hex: str, sub_hex: str) -> ImageData:
    """Gentle multi-pass watercolor brush underline with tiny sparkle droplets."""
    key = ("sb_ul", round(w_pt), main_hex, sub_hex)
    if key in _CACHE:
        return _CACHE[key]
    w = max(80, int(round(w_pt)))
    h = 18
    c = _Canvas(w, h)
    c_main = _rgb(main_hex)
    c_sub = _rgb(sub_hex)
    end_x = w - 26
    # Soft wide watercolor under-wash
    prev = None
    for x in range(4, end_x, 6):
        y = 10.5 + math.sin(x * 0.045) * 1.8
        if prev:
            c.line(prev[0], prev[1], x, y, c_sub, sw=6.2, alpha=0.45)
        prev = (x, y)
    # Main expressive watercolor stroke
    prev = None
    for x in range(4, end_x, 5):
        y = 8.2 + math.sin(x * 0.055 + 0.4) * 2.0
        if prev:
            c.line(prev[0], prev[1], x, y, c_main, sw=3.6, alpha=0.90)
        prev = (x, y)
    # Three watercolor droplets at tip
    c.circle(end_x + 7, 8.5, 3.0, fill=c_main, alpha=0.90)
    c.circle(end_x + 15, 7.0, 2.2, fill=c_sub, alpha=0.90)
    c.circle(end_x + 21, 9.5, 1.7, fill=c_main, alpha=0.78)
    img = c.to_image()
    _CACHE[key] = img
    return img


def storybook_medallion(size_pt: float, border_hex: str, tint_hex: str, leaf_hex: str, double: bool = True) -> ImageData:
    """Watercolor storybook medallion wreath with twin leaf accents."""
    key = ("sb_med", round(size_pt), border_hex, tint_hex, leaf_hex, double)
    if key in _CACHE:
        return _CACHE[key]
    s = max(48, int(round(size_pt)))
    c = _Canvas(s, s)
    cx = cy = s * 0.5
    r = s * 0.43
    c_border = _rgb(border_hex)
    c_tint = _rgb(tint_hex)
    c_leaf = _rgb(leaf_hex)
    c_white = (255, 255, 255)

    c.soft_wash(cx, cy, s * 0.48, s * 0.48, c_tint, 0.72)
    c.circle(cx, cy, r, fill=c_white, stroke=c_border, sw=max(2.2, s * 0.022), alpha=0.96)
    c.circle(cx, cy, r - max(4.5, s * 0.04), fill=c_tint, alpha=0.55)
    if double:
        dots = 24
        dr = r + max(3.5, s * 0.032)
        for i in range(dots):
            ang = 2 * math.pi * i / dots
            c.circle(cx + math.cos(ang) * dr, cy + math.sin(ang) * dr, max(1.3, s * 0.011), fill=c_border, alpha=0.70)
    # Twin small storybook leaves at top-right rim
    lx, ly = cx + r * 0.68, cy - r * 0.68
    ls = max(4.0, s * 0.055)
    c.ellipse(lx, ly, ls * 1.1, ls * 0.62, fill=c_leaf, angle=-32, alpha=0.92)
    c.ellipse(lx + ls * 0.7, ly + ls * 0.65, ls * 0.9, ls * 0.5, fill=c_border, angle=18, alpha=0.88)
    img = c.to_image()
    _CACHE[key] = img
    return img


def storybook_arrow(w_pt: float, h_pt: float, fill_hex: str, outline_hex: str) -> ImageData:
    key = ("sb_arr", round(w_pt), round(h_pt), fill_hex, outline_hex)
    if key in _CACHE:
        return _CACHE[key]
    w, h = max(24, int(round(w_pt))), max(18, int(round(h_pt)))
    c = _Canvas(w, h)
    cy = h * 0.5
    c_fill = _rgb(fill_hex)
    c_out = _rgb(outline_hex)
    # Hand-drawn gently arched storybook arrow
    c.line(4, cy, w - 12, cy, c_fill, sw=5.5, alpha=0.90)
    c.line(4, cy, w - 12, cy, c_out, sw=1.8, alpha=0.82)
    head = [(w - 14, cy - 7.5), (w - 3, cy), (w - 14, cy + 7.5)]
    c.poly(head, fill=c_fill, stroke=c_out, sw=1.8)
    img = c.to_image()
    _CACHE[key] = img
    return img


def storybook_tick(size_pt: float, deep_hex: str, fill_hex: str) -> ImageData:
    key = ("sb_tick", round(size_pt), deep_hex, fill_hex)
    if key in _CACHE:
        return _CACHE[key]
    s = max(22, int(round(size_pt)))
    c = _Canvas(s, s)
    c.circle(s * 0.5, s * 0.5, s * 0.42, fill=_rgb(fill_hex), stroke=_rgb(deep_hex), sw=max(1.8, s * 0.065))
    c.line(s * 0.27, s * 0.53, s * 0.44, s * 0.69, _rgb(deep_hex), sw=max(2.6, s * 0.11))
    c.line(s * 0.44, s * 0.69, s * 0.74, s * 0.34, _rgb(deep_hex), sw=max(2.6, s * 0.11))
    img = c.to_image()
    _CACHE[key] = img
    return img


def storybook_star(size_pt: float, fill_hex: str, outline_hex: str) -> ImageData:
    key = ("sb_star", round(size_pt), fill_hex, outline_hex)
    if key in _CACHE:
        return _CACHE[key]
    s = max(20, int(round(size_pt)))
    c = _Canvas(s, s)
    cx = cy = s * 0.5
    pts = []
    for i in range(10):
        ang = math.radians(-90 + i * 36)
        rr = s * (0.42 if i % 2 == 0 else 0.19)
        pts.append((cx + math.cos(ang) * rr, cy + math.sin(ang) * rr))
    c.poly(pts, fill=_rgb(fill_hex), stroke=_rgb(outline_hex), sw=max(1.5, s * 0.045))
    img = c.to_image()
    _CACHE[key] = img
    return img


def dotted_divider(w_pt: float, color_hex: str) -> ImageData:
    key = ("sb_div", round(w_pt), color_hex)
    if key in _CACHE:
        return _CACHE[key]
    w = max(40, int(round(w_pt)))
    h = 10
    c = _Canvas(w, h)
    col = _rgb(color_hex)
    for x in range(6, w - 6, 12):
        c.circle(x, 5.0, 2.0, fill=col, alpha=0.82)
    img = c.to_image()
    _CACHE[key] = img
    return img


# --------------------------------------------------------------------------- 24 original storybook characters & props (256x256)


def _face(c: _Canvas, cx: float, cy: float, eye_dx: float, eye_r: float, ink: tuple[int, int, int],
          cheek: tuple[int, int, int], smile_r: float = 8.0) -> None:
    """Gentle warm storybook face: soft bead eyes with sparkle highlight, rosy cheeks, kind smile."""
    white = (255, 255, 255)
    for sign in (-1, 1):
        ex = cx + sign * eye_dx
        c.circle(ex, cy, eye_r, fill=ink)
        c.circle(ex - eye_r * 0.30, cy - eye_r * 0.32, max(1.6, eye_r * 0.36), fill=white)
        c.ellipse(ex + sign * eye_r * 1.15, cy + eye_r * 1.45, eye_r * 1.35, eye_r * 0.85, fill=cheek, alpha=0.58)
    c.arc(cx, cy + eye_r * 0.85, smile_r, 25, 155, ink, sw=3.2)


def _draw_art(c: _Canvas, name: str, p: dict) -> None:
    ink = _rgb(p["outline"])
    coral = _rgb(p["coral_fill"])
    coral_d = _rgb(p["coral_deep"])
    sage = _rgb(p["sage_fill"])
    sage_d = _rgb(p["sage_deep"])
    sky = _rgb(p["sky_fill"])
    sky_d = _rgb(p["sky_deep"])
    honey = _rgb(p["honey_fill"])
    plum = _rgb(p["plum_fill"])
    cream = (255, 250, 240)
    white = (255, 255, 255)
    cheek = (244, 158, 146)
    warm_fur = (229, 133, 76)
    chestnut = (156, 102, 68)
    bark = (118, 78, 52)
    sw = 4.6

    # Soft watercolor paper halo behind every original storybook figure
    c.soft_wash(128, 132, 106, 104, _rgb(p["wash_a"]), 0.45)

    if name == "little-fox":
        # Fluffy curved tail with white tip
        c.ellipse(196, 168, 36, 22, fill=warm_fur, stroke=ink, sw=sw, angle=-26)
        c.ellipse(216, 156, 14, 11, fill=cream, angle=-26)
        # Body + tiny sage storybook scarf
        c.ellipse(124, 178, 44, 38, fill=warm_fur, stroke=ink, sw=sw)
        c.ellipse(124, 184, 24, 24, fill=cream)
        c.rrect(88, 148, 72, 18, 9, fill=sage, stroke=ink, sw=3.8)
        c.rrect(136, 156, 16, 30, 7, fill=sage, stroke=ink, sw=3.6)
        # Pointed ears
        c.poly([(78, 102), (72, 46), (112, 80)], fill=warm_fur, stroke=ink, sw=sw)
        c.poly([(82, 92), (80, 62), (102, 82)], fill=cream)
        c.poly([(174, 102), (180, 46), (140, 80)], fill=warm_fur, stroke=ink, sw=sw)
        c.poly([(170, 92), (172, 62), (150, 82)], fill=cream)
        # Round storybook fox head + cream cheek mask
        c.ellipse(126, 112, 54, 44, fill=warm_fur, stroke=ink, sw=sw)
        c.ellipse(104, 128, 28, 20, fill=cream)
        c.ellipse(148, 128, 28, 20, fill=cream)
        c.ellipse(126, 134, 26, 18, fill=cream)
        _face(c, 126, 114, 22, 6.2, ink, cheek, 7.0)
        c.circle(126, 122, 4.8, fill=ink)

    elif name == "paper-plane":
        # Sky watercolor swoosh trail
        c.arc(76, 180, 48, 190, 295, sky, sw=6.0, alpha=0.65)
        c.circle(46, 198, 5.5, fill=honey, alpha=0.9)
        c.circle(64, 212, 4.0, fill=coral, alpha=0.85)
        # Origami folded paper airplane body
        c.poly([(36, 122), (218, 66), (126, 152)], fill=cream, stroke=ink, sw=sw)
        c.poly([(126, 152), (218, 66), (182, 184)], fill=white, stroke=ink, sw=sw)
        c.poly([(106, 144), (126, 152), (124, 182)], fill=sky, stroke=ink, sw=3.8)
        c.line(126, 152, 218, 66, ink, sw=3.4)
        # Cheerful little face on main wing
        _face(c, 136, 116, 12, 4.4, ink, cheek, 5.2)

    elif name == "book-sprite":
        # Open hardcover storybook wings
        c.rrect(40, 84, 88, 108, 14, fill=coral, stroke=ink, sw=sw)
        c.rrect(128, 84, 88, 108, 14, fill=coral, stroke=ink, sw=sw)
        c.rrect(50, 92, 76, 92, 10, fill=cream, stroke=ink, sw=3.4)
        c.rrect(130, 92, 76, 92, 10, fill=cream, stroke=ink, sw=3.4)
        # Soft page lines on left page
        for ly in (112, 128, 144, 160):
            c.line(64, ly, 112, ly, _rgb(p["rule"]), sw=3.2)
        # Red bookmark ribbon dangling below spine
        c.poly([(120, 182), (136, 182), (136, 224), (128, 212), (120, 224)], fill=coral_d, stroke=ink, sw=3.2)
        # Floating golden sparkle above book
        c.circle(128, 56, 14, fill=honey, stroke=ink, sw=3.4)
        _face(c, 168, 136, 14, 5.0, ink, cheek, 6.0)

    elif name == "cloud-floater":
        # Soft fluffy sky-cream cloud
        c.circle(84, 138, 36, fill=white, stroke=ink, sw=sw)
        c.circle(172, 138, 36, fill=white, stroke=ink, sw=sw)
        c.circle(128, 108, 46, fill=white, stroke=ink, sw=sw)
        c.rrect(76, 124, 104, 48, 22, fill=white)
        c.line(78, 174, 178, 174, ink, sw=sw)
        # Three hanging watercolor raindrop charms
        for dx, col in ((-34, sky), (0, honey), (34, sage)):
            c.line(128 + dx, 176, 128 + dx, 198, ink, sw=2.6)
            c.circle(128 + dx, 206, 9, fill=col, stroke=ink, sw=3.0)
        _face(c, 128, 132, 20, 5.6, ink, cheek, 7.0)

    elif name == "hedge-pal":
        # Scalloped chestnut quill coat
        for ang in range(-155, -20, 22):
            rad = math.radians(ang)
            c.circle(124 + math.cos(rad) * 58, 136 + math.sin(rad) * 52, 22, fill=chestnut, stroke=ink, sw=3.8)
        c.ellipse(122, 144, 66, 52, fill=chestnut, stroke=ink, sw=sw)
        # Cream tummy and friendly snout
        c.ellipse(134, 154, 48, 38, fill=cream, stroke=ink, sw=3.8)
        # Tiny berry & leaf on top of quills
        c.circle(96, 86, 10, fill=coral_d, stroke=ink, sw=3.0)
        c.ellipse(112, 82, 12, 6, fill=sage, stroke=ink, sw=2.8, angle=-25)
        _face(c, 142, 148, 16, 5.2, ink, cheek, 6.2)
        c.circle(142, 155, 4.0, fill=ink)

    elif name == "acorn-owl":
        # Rounded woodland owl body
        c.ellipse(128, 148, 56, 62, fill=chestnut, stroke=ink, sw=sw)
        c.ellipse(128, 168, 36, 36, fill=cream)
        # Acorn beret cap & ear tufts
        c.poly([(80, 94), (74, 58), (104, 80)], fill=bark, stroke=ink, sw=4.0)
        c.poly([(176, 94), (182, 58), (152, 80)], fill=bark, stroke=ink, sw=4.0)
        # Heart-shaped facial discs
        c.circle(108, 120, 24, fill=cream, stroke=ink, sw=3.6)
        c.circle(148, 120, 24, fill=cream, stroke=ink, sw=3.6)
        c.circle(108, 120, 7.5, fill=ink)
        c.circle(105, 117, 2.5, fill=white)
        c.circle(148, 120, 7.5, fill=ink)
        c.circle(145, 117, 2.5, fill=white)
        # Honey beak & scholar bow tie
        c.poly([(121, 126), (135, 126), (128, 140)], fill=honey, stroke=ink, sw=3.2)
        c.poly([(110, 150), (128, 158), (110, 166)], fill=sage, stroke=ink, sw=3.0)
        c.poly([(146, 150), (128, 158), (146, 166)], fill=sage, stroke=ink, sw=3.0)

    elif name == "snail-post":
        # Honey spiral shell
        c.circle(110, 134, 50, fill=honey, stroke=ink, sw=sw)
        c.arc(110, 134, 32, 0, 310, ink, sw=3.6)
        c.arc(110, 134, 16, 40, 320, ink, sw=3.2)
        # Soft cream body
        c.rrect(64, 164, 136, 32, 16, fill=cream, stroke=ink, sw=sw)
        c.circle(182, 154, 24, fill=cream, stroke=ink, sw=sw)
        # Cute antennae
        c.line(174, 132, 166, 108, ink, sw=3.6)
        c.line(190, 132, 200, 108, ink, sw=3.6)
        c.circle(166, 104, 6.5, fill=coral, stroke=ink, sw=3.0)
        c.circle(200, 104, 6.5, fill=coral, stroke=ink, sw=3.0)
        # Tiny mail envelope on shell
        c.rrect(86, 74, 46, 30, 6, fill=white, stroke=ink, sw=3.4)
        c.line(88, 78, 109, 92, coral_d, sw=3.0)
        c.line(130, 78, 109, 92, coral_d, sw=3.0)
        _face(c, 184, 156, 8, 3.8, ink, cheek, 4.5)

    elif name == "sprout-deer":
        # Woodland fawn head + neck
        c.rrect(108, 154, 40, 48, 16, fill=warm_fur, stroke=ink, sw=sw)
        c.ellipse(82, 98, 22, 13, fill=warm_fur, stroke=ink, sw=4.0, angle=26)
        c.ellipse(174, 98, 22, 13, fill=warm_fur, stroke=ink, sw=4.0, angle=-26)
        c.ellipse(128, 126, 48, 44, fill=warm_fur, stroke=ink, sw=sw)
        c.ellipse(128, 146, 26, 18, fill=cream)
        # Little cream fawn spots
        c.circle(102, 102, 5.5, fill=cream)
        c.circle(154, 102, 5.5, fill=cream)
        c.circle(128, 94, 4.5, fill=cream)
        # Twin green sprout leaves on top of head
        c.line(128, 84, 128, 56, sage_d, sw=4.2)
        c.ellipse(112, 54, 18, 10, fill=sage, stroke=ink, sw=3.4, angle=-24)
        c.ellipse(144, 54, 18, 10, fill=sage, stroke=ink, sw=3.4, angle=24)
        _face(c, 128, 126, 18, 5.5, ink, cheek, 6.2)
        c.circle(128, 136, 4.5, fill=ink)

    elif name == "lantern-firefly":
        # Glowing honey lantern aura
        c.soft_wash(128, 174, 56, 46, honey, 0.55)
        # Translucent sky-tinted fairy wings
        c.ellipse(82, 114, 38, 20, fill=sky, stroke=ink, sw=3.8, angle=-28, alpha=0.85)
        c.ellipse(174, 114, 38, 20, fill=sky, stroke=ink, sw=3.8, angle=28, alpha=0.85)
        # Glowing abdomen + head
        c.ellipse(128, 168, 34, 34, fill=honey, stroke=ink, sw=sw)
        c.circle(128, 112, 34, fill=cream, stroke=ink, sw=sw)
        c.line(114, 80, 104, 60, ink, sw=3.4)
        c.line(142, 80, 152, 60, ink, sw=3.4)
        c.circle(104, 56, 5.5, fill=honey, stroke=ink, sw=2.8)
        c.circle(152, 56, 5.5, fill=honey, stroke=ink, sw=2.8)
        _face(c, 128, 112, 13, 4.8, ink, cheek, 5.5)

    elif name == "kite-bird":
        # Colorful ribbon tail
        c.line(74, 166, 42, 204, ink, sw=3.4)
        c.circle(58, 186, 8, fill=coral, stroke=ink, sw=2.8)
        c.circle(44, 202, 7, fill=honey, stroke=ink, sw=2.8)
        # Plump sky-blue songbird body
        c.ellipse(132, 138, 54, 46, fill=sky, stroke=ink, sw=sw)
        c.ellipse(140, 150, 32, 26, fill=cream)
        # Wing + crest
        c.ellipse(104, 144, 26, 16, fill=sky_d, stroke=ink, sw=3.6, angle=-18)
        c.ellipse(128, 86, 14, 9, fill=coral, stroke=ink, sw=3.0, angle=-20)
        # Beak
        c.poly([(180, 126), (206, 134), (180, 144)], fill=honey, stroke=ink, sw=3.6)
        _face(c, 150, 124, 12, 4.8, ink, cheek, 5.0)

    elif name == "turtle-boat":
        # Soft sky water ripples beneath
        c.line(48, 186, 208, 186, sky, sw=5.5, alpha=0.85)
        c.line(66, 200, 190, 200, sky, sw=4.2, alpha=0.65)
        # Domed sage storybook shell
        c.ellipse(118, 142, 58, 46, fill=sage, stroke=ink, sw=sw)
        c.circle(118, 134, 18, fill=sage_d, stroke=ink, sw=3.0, alpha=0.65)
        c.rrect(58, 156, 120, 22, 10, fill=honey, stroke=ink, sw=4.0)
        # Happy turtle head on right
        c.circle(186, 140, 24, fill=sage, stroke=ink, sw=sw)
        _face(c, 190, 140, 8, 4.0, ink, cheek, 4.8)

    elif name == "moon-bear":
        # Round ears + warm oat-honey bear
        c.circle(86, 78, 22, fill=honey, stroke=ink, sw=sw)
        c.circle(86, 78, 11, fill=cream)
        c.circle(170, 78, 22, fill=honey, stroke=ink, sw=sw)
        c.circle(170, 78, 11, fill=cream)
        c.circle(128, 116, 48, fill=honey, stroke=ink, sw=sw)
        c.ellipse(128, 130, 22, 16, fill=cream)
        c.ellipse(128, 178, 46, 36, fill=honey, stroke=ink, sw=sw)
        # Holding a glowing crescent moon pillow
        c.circle(128, 176, 24, fill=cream, stroke=ink, sw=3.6)
        c.circle(138, 170, 18, fill=honey)
        _face(c, 128, 114, 18, 5.4, ink, cheek, 6.2)
        c.circle(128, 124, 4.5, fill=ink)

    elif name == "compass-star":
        c.circle(128, 128, 72, fill=cream, stroke=ink, sw=sw)
        c.circle(128, 128, 58, stroke=sky, sw=3.5)
        c.poly([(128, 58), (144, 128), (128, 198), (112, 128)], fill=coral, stroke=ink, sw=3.6)
        c.poly([(58, 128), (128, 112), (198, 128), (128, 144)], fill=honey, stroke=ink, sw=3.6)
        c.circle(128, 128, 12, fill=white, stroke=ink, sw=3.6)

    elif name == "watering-can":
        c.arc(92, 140, 32, 90, 270, sage_d, sw=7.0)
        c.rrect(88, 108, 78, 76, 16, fill=sage, stroke=ink, sw=sw)
        c.line(164, 148, 206, 108, ink, sw=10.0)
        c.line(164, 148, 206, 108, sage, sw=5.5)
        c.circle(210, 104, 12, fill=honey, stroke=ink, sw=3.6)
        for dx, dy in ((216, 134), (226, 152), (206, 156)):
            c.circle(dx, dy, 6.0, fill=sky, stroke=ink, sw=2.4)
        c.circle(126, 146, 14, fill=cream, stroke=ink, sw=3.0)

    elif name == "feather-quill":
        c.ellipse(134, 104, 34, 68, fill=sky, stroke=ink, sw=sw, angle=32)
        c.line(74, 204, 174, 64, ink, sw=5.0)
        c.line(110, 128, 146, 118, white, sw=3.2)
        c.line(122, 106, 156, 98, white, sw=3.2)
        c.rrect(58, 184, 38, 30, 8, fill=coral, stroke=ink, sw=3.8)

    elif name == "magic-seed":
        c.ellipse(128, 186, 62, 18, fill=chestnut, stroke=ink, sw=4.0)
        c.ellipse(128, 154, 26, 32, fill=honey, stroke=ink, sw=sw)
        c.line(128, 122, 128, 72, sage_d, sw=5.5)
        c.ellipse(98, 86, 28, 14, fill=sage, stroke=ink, sw=4.0, angle=-26)
        c.ellipse(158, 86, 28, 14, fill=sage, stroke=ink, sw=4.0, angle=26)
        c.circle(128, 56, 8, fill=coral, stroke=ink, sw=3.0)

    elif name == "rainbow-arch":
        for r, col in ((74, coral), (58, honey), (42, sage), (26, sky)):
            c.arc(128, 166, r, 180, 360, col, sw=14.0)
        c.circle(64, 168, 22, fill=white, stroke=ink, sw=4.0)
        c.circle(192, 168, 22, fill=white, stroke=ink, sw=4.0)

    elif name == "magnifying-leaf":
        c.line(156, 156, 204, 204, bark, sw=14.0)
        c.line(156, 156, 204, 204, honey, sw=7.0)
        c.circle(114, 114, 58, fill=cream, stroke=ink, sw=sw)
        c.circle(114, 114, 46, fill=sky, alpha=0.25)
        c.ellipse(114, 114, 26, 16, fill=sage, stroke=ink, sw=3.4, angle=-32)
        c.line(96, 128, 132, 100, sage_d, sw=2.8)

    elif name == "sun-clock":
        for i in range(12):
            ang = math.radians(i * 30)
            c.line(128 + math.cos(ang) * 62, 128 + math.sin(ang) * 62,
                   128 + math.cos(ang) * 82, 128 + math.sin(ang) * 82, honey, sw=6.5)
        c.circle(128, 128, 56, fill=cream, stroke=ink, sw=sw)
        c.line(128, 128, 128, 92, ink, sw=4.8)
        c.line(128, 128, 156, 140, coral_d, sw=4.2)
        c.circle(128, 128, 6.5, fill=ink)

    elif name == "campfire-glow":
        c.soft_wash(128, 134, 72, 68, honey, 0.45)
        c.line(74, 186, 182, 166, bark, sw=14.0)
        c.line(74, 166, 182, 186, chestnut, sw=14.0)
        c.poly([(128, 60), (168, 148), (128, 174), (88, 148)], fill=coral, stroke=ink, sw=sw)
        c.poly([(128, 92), (150, 146), (128, 166), (106, 146)], fill=honey)

    elif name == "telescope-sky":
        c.line(128, 148, 86, 206, ink, sw=5.5)
        c.line(128, 148, 170, 206, ink, sw=5.5)
        c.line(128, 148, 128, 208, ink, sw=5.0)
        c.line(72, 150, 192, 96, sky_d, sw=28.0)
        c.line(72, 150, 192, 96, sky, sw=18.0)
        c.circle(196, 94, 14, fill=honey, stroke=ink, sw=3.6)
        c.circle(204, 58, 9, fill=honey)

    elif name == "picnic-basket":
        c.arc(128, 122, 46, 180, 360, bark, sw=7.0)
        c.rrect(62, 122, 132, 74, 14, fill=honey, stroke=ink, sw=sw)
        for lx in (88, 114, 140, 166):
            c.line(lx, 124, lx, 194, chestnut, sw=3.4)
        for ly in (146, 170):
            c.line(64, ly, 192, ly, chestnut, sw=3.4)
        c.rrect(56, 114, 144, 18, 8, fill=coral, stroke=ink, sw=4.0)

    elif name == "story-ribbon":
        c.poly([(96, 150), (80, 214), (112, 196), (122, 150)], fill=coral, stroke=ink, sw=3.8)
        c.poly([(160, 150), (176, 214), (144, 196), (134, 150)], fill=coral, stroke=ink, sw=3.8)
        c.circle(128, 112, 54, fill=honey, stroke=ink, sw=sw)
        c.circle(128, 112, 38, fill=cream, stroke=ink, sw=3.0)
        pts = []
        for i in range(10):
            ang = math.radians(-90 + i * 36)
            rr = 26 if i % 2 == 0 else 12
            pts.append((128 + math.cos(ang) * rr, 112 + math.sin(ang) * rr))
        c.poly(pts, fill=coral_d)

    else:  # maple-bookmark (default fallback)
        c.rrect(86, 48, 84, 162, 12, fill=cream, stroke=ink, sw=sw)
        c.poly([(86, 198), (128, 176), (170, 198), (170, 212), (86, 212)], fill=_rgb(p["bg"]))
        c.line(86, 206, 128, 182, ink, sw=4.0)
        c.line(170, 206, 128, 182, ink, sw=4.0)
        c.circle(128, 68, 8, fill=honey, stroke=ink, sw=3.0)
        c.ellipse(128, 126, 26, 20, fill=coral, stroke=ink, sw=3.6, angle=-18)
        c.line(128, 148, 128, 108, ink, sw=3.0)


def storybook_art(name: str, palette: dict, seed: int = 1) -> ImageData:
    """Return a cached 256x256 100% original zero-text watercolor storybook character or prop."""
    key = ("sb_art", name, palette["coral_fill"], palette["sage_fill"], palette["sky_fill"], seed % 3)
    if key in _CACHE:
        return _CACHE[key]
    c = _Canvas(256, 256)
    _draw_art(c, name, palette)
    img = c.to_image()
    _CACHE[key] = img
    return img
