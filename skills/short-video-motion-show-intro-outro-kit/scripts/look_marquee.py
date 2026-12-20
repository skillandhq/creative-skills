"""Marquee Night look: a red-framed sign ringed with chasing bulbs; the show name lights letter by letter.

Imported by render.py through kit_looks. Geometry and timing come from assets/styles/marquee-night.json.
Glow is plain transparency (not a blend mode), so it survives in the transparent files; legibility comes
from the plates, never from the glow.
"""
from __future__ import annotations

import math

import kit_looks as base
import kit_motion as motion
from kit_looks import Element, exit_start

M = 32
FRAME_INSET = 34
CONTENT_PAD = FRAME_INSET + 4 + 28


class MarqueeNight(base.Look):
    key = "marquee-night"

    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        mo = self.M
        self.drop_ease = motion.bezier(*mo["drop_ease"])
        self.rise_ease = motion.bezier(*mo["rise_ease"])
        self.lt_ease = motion.bezier(*mo["lt_ease"])
        self.B = self.t["bulbs"]
        on, off = self.rhythm.get("chase", "3-2").split("-")
        self.chase = (int(on), int(off))
        self.flicker_every = 4 if self.rhythm.get("flicker", "every-4th") == "every-4th" else 3
        self.from_left = self.rhythm.get("drop_side") == "top-left"
        self.ticket_fill = self.pal.get("accent_under_text", self.pal["accent"])
        self.signs = {}

    # ------------------------------------------------------------ text boxes
    def build_fits(self):
        S, L, tx = self.S, self.L, self.text
        vertical = self.aspect == "9x16"
        sign = L["sign"]
        inner = sign[2] - 2 * (FRAME_INSET + 4 + 40)
        if vertical:
            inner = 788
        show = S["show"]
        self.fit("show", tx["show"], "display", tx["show_lang"], [show, int(show * 0.9), int(show * 0.8), int(show * 0.72)],
                 inner, wrap=[int(show * 0.8), int(show * 0.72), int(show * 0.64)], lines=2, leading=1.05, upper=True,
                 align="center", letters=True)
        self.fit("subtitle", tx["subtitle"], "text", tx["subtitle_lang"], [S["subtitle"], S["subtitle"] - 4,
                                                                           S["subtitle"] - 8], L["host"][2] - 56)
        outro = L["outro_sign"]
        width = outro[2] - 2 * CONTENT_PAD
        if tx["outro_label"]:
            self.fit("outro_label", tx["outro_label"], "text", tx["lang"], [S["tag"] + 4, S["tag"]], width,
                     upper=True, tracking=0.08, align="center")
        self.fit("outro_main", tx["outro_main"], "display", tx["outro_lang"],
                 [S["outro_line"], int(S["outro_line"] * 0.86), int(S["outro_line"] * 0.74)], width,
                 wrap=[int(S["outro_line"] * 0.74), int(S["outro_line"] * 0.64)], lines=3 if vertical else 2,
                 leading=1.05, upper=True, align="center")
        self.fit("outro_small", tx["outro_small"], "text", tx["show_lang"],
                 [S["outro_small"], S["outro_small"] - 4, S["outro_small"] - 6], L["outro_strip"][2] - 56)
        self.fit("bug", tx["show"], "display", tx["show_lang"], [S["tag"], S["tag"] - 2, S["tag"] - 4], 460, upper=True)
        lt = L["lt"]
        name_w = lt[2] - 12 - 28 - 28
        for p in tx["people"]:
            i = p["index"]
            names = S["name"]
            self.fit("name%d" % i, p["name"], "name", p["lang"], names, name_w, wrap=[names[-1]], lines=2, leading=1.1)
            if p["title"]:
                self.fit("title%d" % i, p["title"], "text", p["title_lang"], S["title"], name_w, wrap=[S["title"][-1]],
                         lines=2, leading=1.15)
            if p["roman"]:
                self.fit("roman%d" % i, p["roman"], "text", "en", [S["roman"]], name_w)
        full, corner = L["chapter_full"], L["chapter_corner"]
        for c in tx["chapters"]:
            n = c["n"]
            for key, rect, size, tag in (("c", full, S["chapter_title"], S["tag"] + 8),
                                         ("k", corner, S["corner_title"], S["tag"])):
                width = self.rail_width(rect[0] + CONTENT_PAD, rect[2] - 2 * CONTENT_PAD, rect[1], rect[1] + rect[3],
                                        centred=True)
                self.fit("%sno%d" % (key, n), c["label"], "display", c["lang"] if c["lang"] != "en" else tx["lang"],
                         [tag, tag - 2], width - 40, upper=True, align="center")
                self.fit("%stitle%d" % (key, n), c["title"], "display", c["lang"], [size, int(size * 0.86),
                                                                                    int(size * 0.74)], width,
                         wrap=[int(size * 0.74), int(size * 0.64)], lines=3 if vertical else 2, leading=1.05,
                         upper=True, align="center")

    # ------------------------------------------------------------ cells
    def ring(self, w, h, size=None, pitch=None, inset=None):
        size = size or self.B["size"]
        pitch = pitch or self.B["pitch"]
        inset = (inset if inset is not None else self.B["inset"]) + size / 2
        x0, y0, x1, y1 = inset, inset, w - inset, h - inset
        sides = [(x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)]
        perimeter = 2 * (x1 - x0) + 2 * (y1 - y0)
        count = max(8, int(round(perimeter / pitch)))
        step = perimeter / count
        points, walked = [], 0.0
        for n in range(count):
            d = n * step
            for ax, ay, bx, by in sides:
                length = abs(bx - ax) + abs(by - ay)
                if d <= length:
                    k = d / length if length else 0
                    points.append((ax + (bx - ax) * k, ay + (by - ay) * k))
                    break
                d -= length
        del walked
        return points

    def bulb_html(self, x, y, size):
        pal = self.pal
        return self.box(x - size / 2, y - size / 2, size, size,
                        "border-radius:50%%;background:%s;box-shadow:inset 0 0 0 1px %s" % (pal["bulb_off"],
                                                                                           pal["bulb_rim"]))

    def sign_cell(self, cid, rect, content, hanging=False):
        """Plate, red inner frame, unlit bulbs and chains in part `plate`; `content` HTML in part `text`."""
        pal = self.pal
        x, y, w, h = rect
        top = y if hanging else 0
        html = []
        if hanging:
            for cx in (int(w * 0.18), int(w * 0.82)):
                html.append(self.box(M + cx - 1, 0, 2, top + 6, "background:%s" % pal["muted"]))
        html.append(self.box(M, M + top, w, h, "background:%s;border-radius:12px;%s" % (pal["plate"],
                                                                                       base.plate_edge(pal["plate"]))))
        html.append(self.box(M + FRAME_INSET, M + top + FRAME_INSET, w - 2 * FRAME_INSET, h - 2 * FRAME_INSET,
                             "border:4px solid %s;border-radius:6px" % pal["accent"]))
        bulbs = self.ring(w, h)
        for bx, by in bulbs:
            html.append(self.bulb_html(M + bx, M + top + by, self.B["size"]))
        html.append(content)
        self.cell(cid, x - M, y - M - top, w + 2 * M, h + 2 * M + top, html, ("plate", "text"))
        self.signs[cid] = {"rect": rect, "bulbs": [(x + bx, y + by) for bx, by in bulbs], "hanging": hanging,
                           "pivot": (x + w / 2, 0 if hanging else y)}

    def bulb_sprites(self):
        pal = self.pal
        for cid, size in (("bulb", self.B["size"]), ("bulb_s", self.B["row_size"])):
            r = size * self.B["halo"]
            box = 48
            glow = ("radial-gradient(circle closest-side,rgba(255,232,163,.6) 0,rgba(255,232,163,.25) 55%%,"
                    "rgba(255,232,163,0) 100%%)")
            html = self.box(box / 2 - r, box / 2 - r, 2 * r, 2 * r, "border-radius:50%%;background:%s" % glow, part=None)
            html += self.box(box / 2 - size / 2, box / 2 - size / 2, size, size,
                             "border-radius:50%%;background:%s" % pal["bulb_on"], part=None)
            self.cell(cid, -10000, -10000, box, box, html)

    def text_block(self, fid, cx, cy, color, top=None):
        fit = self.f[fid]
        y = cy - fit.h / 2 if top is None else top
        return self.tx(fid, cx - fit.max_w / 2, y, color), y

    def build_cells(self):
        L, pal = self.L, self.pal
        self.bulb_sprites()
        sign = L["sign"]
        x, y, w, h = sign
        show = self.f["show"]
        html, ty = self.text_block("show", M + w / 2, M + h / 2, pal["text"])
        self.show_origin = (x - M + M + w / 2 - show.max_w / 2, y - M + ty)
        self.sign_cell("sign", sign, html)
        hx, hy, hw, hh = L["host"]
        sub = self.f["subtitle"]
        sw = int(sub.w + 56)
        self.host_rect = (hx + (hw - sw) // 2, hy, sw, hh)
        self.plate_cell("host", self.host_rect, self.tx("subtitle", M + 28, M + (hh - sub.h) / 2, pal["text"]))
        self.build_outro()
        self.build_lower_thirds()
        self.build_chapters()
        self.build_bug()

    def plate_cell(self, cid, rect, inner, parts=("plate", "text"), tab=False):
        pal = self.pal
        x, y, w, h = rect
        html = [self.box(M, M, w, h, "background:%s;border-radius:8px;%s" % (pal["plate"], base.plate_edge(pal["plate"])))]
        if tab:
            html.append(self.box(M, M, 12, h, "background:%s;border-radius:8px 0 0 8px" % pal["accent"]))
        html.append(inner)
        self.cell(cid, x - M, y - M, w + 2 * M, h + 2 * M, html, parts)

    def build_outro(self):
        L, pal = self.L, self.pal
        x, y, w, h = L["outro_sign"]
        main = self.f["outro_main"]
        label = self.f.get("outro_label")
        need = main.h + (label.h + 12 if label else 0) + 2 * (FRAME_INSET + 30)
        h = max(h, int(need))
        self.outro_sign = (x, y, w, h)
        block = main.h + (label.h + 12 if label else 0)
        top = y + (h - block) / 2
        html = ""
        if label:
            html += self.tx("outro_label", M + w / 2 - label.max_w / 2, M + y + (top - y), pal["muted"])
            top += label.h + 12
        html += self.tx("outro_main", M + w / 2 - main.max_w / 2, M + top, pal["text"])
        self.sign_cell("outro_sign", self.outro_sign, html, hanging=True)
        sx, sy, sw, sh = L["outro_strip"]
        sy = max(sy, y + h + 34)
        small = self.f["outro_small"]
        self.outro_strip = (sx, sy, int(small.w + 56), sh)
        self.plate_cell("outro_strip", self.outro_strip, self.tx("outro_small", M + 28, M + (sh - small.h) / 2,
                                                                 pal["text"]), tab=False)

    def build_lower_thirds(self):
        L, pal = self.L, self.pal
        x, y, w, h = L["lt"]
        bottom = y + h
        self.lt = {}
        for p in self.text["people"]:
            i = p["index"]
            name, title, roman = self.f["name%d" % i], self.f.get("title%d" % i), self.f.get("roman%d" % i)
            body = name.h + (roman.h + 2 if roman else 0) + (title.h + 4 if title else 0)
            ph = max(h, int(24 + 6 + body + 14))
            top = bottom - ph
            if top < L["lt_top_min"]:
                self.problems.append("%s: the lower third for \"%s\" needs %d px and would rise above y %d; give a "
                                     "shorter name or title." % (self.aspect, p["name"], ph, L["lt_top_min"]))
            rect = (x, top, w, ph)
            tx0 = M + 12 + 28
            ty = M + 24 + 6 + (ph - 24 - 6 - 14 - body) / 2
            inner = self.tx("name%d" % i, tx0, ty, pal["text"])
            ty += name.h + 2
            if roman:
                inner += self.tx("roman%d" % i, tx0, ty, pal["muted"])
                ty += roman.h + 2
            if title:
                inner += self.tx("title%d" % i, tx0, ty + 2, pal["muted"])
            row = []
            size, pitch = self.B["row_size"], self.B["row_pitch"]
            bx = 12 + 22
            while bx <= w - 16:
                row.append((bx, 13))
                bx += pitch
            offs = "".join(self.bulb_html(M + bx, M + by, size) for bx, by in row)
            self.plate_cell("lt%d" % i, rect, offs + inner, tab=True)
            self.lt[i] = {"rect": rect, "bulbs": [(x + bx, top + by) for bx, by in row],
                          "fill": (x + 16, top + 28, w - 20, ph - 32)}

    def build_chapters(self):
        L, pal = self.L, self.pal
        self.chap = {}
        for c in self.text["chapters"]:
            n = c["n"]
            for key, rect, hanging in (("c", L["chapter_full"], True), ("k", L["chapter_corner"], True)):
                x, y, w, h = rect
                no, title = self.f["%sno%d" % (key, n)], self.f["%stitle%d" % (key, n)]
                ticket_h = int(no.h + 16)
                block = ticket_h + 18 + title.h
                h = max(h, int(block + 2 * (FRAME_INSET + 24)))
                rect = (x, y, w, h)
                top = (h - block) / 2
                tw = int(no.w + 64)
                ticket = self.box(M + (w - tw) / 2, M + y + top, tw, ticket_h,
                                  "background:%s;clip-path:polygon(0 0,100%% 0,100%% 32%%,calc(100%% - 10px) 50%%,"
                                  "100%% 68%%,100%% 100%%,0 100%%,0 68%%,10px 50%%,0 32%%)" % self.ticket_fill,
                                  part="text")
                html = ticket + self.tx("%sno%d" % (key, n), M + w / 2 - no.max_w / 2, M + y + top + 8, pal["on_accent"])
                html += self.tx("%stitle%d" % (key, n), M + w / 2 - title.max_w / 2, M + y + top + ticket_h + 18,
                                pal["text"])
                self.sign_cell("ch%s%d" % (key, n), rect, html, hanging=hanging)
                self.chap[(key, n)] = {"rect": rect, "ticket": (x + (w - tw) / 2, y + top, tw, ticket_h)}

    def build_bug(self):
        L, pal = self.L, self.pal
        fit = self.f["bug"]
        w = int(12 + 20 + fit.w + 24)
        h = 56
        x, y = (96, 54) if self.aspect == "16x9" else (72, 236)
        self.bug_rect = (x, y, w, h)
        self.plate_cell("bug", self.bug_rect, self.tx("bug", M + 32, M + (h - fit.h) / 2, pal["text"]), parts=("all",),
                        tab=True)

    def background(self) -> str:
        pal = self.pal
        stripes = "repeating-linear-gradient(90deg,%s 0 40px,%s 40px 80px)" % (pal["spot"], pal["stage"])
        spot = "radial-gradient(ellipse 60%% 55%% at 50%% 42%%,%s 0,%s 100%%)" % (pal["spot"], pal["stage"])
        floor = "radial-gradient(ellipse 45%% 9%% at 50%% 92%%,rgba(255,232,163,.10) 0,rgba(255,232,163,0) 100%%)"
        return ("<div class=abs style='left:0;top:0;width:%dpx;height:%dpx;background:%s'></div>"
                "<div class=abs style='left:0;top:0;width:%dpx;height:%dpx;background:%s;opacity:.35'></div>"
                "<div class=abs style='left:0;top:0;width:%dpx;height:%dpx;background:%s'></div>" % (
                    self.W, self.H, spot, self.W, self.H, stripes, self.W, self.H, floor))

    # ------------------------------------------------------------ drawing helpers
    def letters(self):
        """Cut the show-name sprite into one image per letter, using the browser's letter boxes."""
        if hasattr(self, "_letters"):
            return self._letters
        sprite = self.sp.get(("sign", "text"))
        boxes = self.f["show"].result.get("letters") or []
        out = []
        if sprite is None or not boxes:
            self._letters = out
            return out
        ox, oy = self.show_origin
        for n, (lx, ly, lw, lh) in enumerate(boxes):
            right = lx + lw
            if n + 1 < len(boxes) and abs(boxes[n + 1][1] - ly) < 1:
                right = boxes[n + 1][0]
            x0, y0 = int(math.floor(ox + lx)) - (2 if n == 0 else 0), int(math.floor(oy + ly)) - 4
            x1, y1 = int(math.ceil(ox + right)), int(math.ceil(oy + ly + lh)) + 4
            if n + 1 == len(boxes) or abs(boxes[n + 1][1] - ly) >= 1:
                x1 += 12
            cx0, cy0 = max(x0, sprite.x), max(y0, sprite.y)
            cx1, cy1 = min(x1, sprite.x + sprite.w), min(y1, sprite.y + sprite.h)
            if cx1 <= cx0 or cy1 <= cy0:
                continue
            out.append((sprite.image.crop((cx0 - sprite.x, cy0 - sprite.y, cx1 - sprite.x, cy1 - sprite.y)), cx0, cy0))
        self._letters = out
        return out

    def bulbs_on(self, layer, ox, oy, points, lit, small=False):
        key = ("bulb_s" if small else "bulb", "all")
        sprite = self.sp.get(key)
        if sprite is None or not self.visible(key):
            return
        for (px, py), on in zip(points, lit):
            if on:
                motion.blit(layer, sprite.image, int(round(px - ox - 24 + (sprite.x + 10000))),
                            int(round(py - oy - 24 + (sprite.y + 10000))))

    def chase_state(self, n_bulbs, step):
        on, off = self.chase
        period = on + off
        return [((i - step) % period) < on for i in range(n_bulbs)]

    def sign_layer(self, cid, lit, text_alpha=1.0, letter_alpha=None):
        """Compose one sign (plate, bulbs, text) into its own transparent layer; returns (layer, x, y)."""
        plate = self.sp[(cid, "plate")]
        layer = motion.blank((plate.w + 64, plate.h + 64))
        ox, oy = plate.x - 32, plate.y - 32
        if self.visible((cid, "plate")):
            motion.blit(layer, plate.image, 32, 32)
        self.bulbs_on(layer, ox, oy, self.signs[cid]["bulbs"], lit)
        if not self.visible((cid, "text")):
            pass
        elif letter_alpha is not None:
            for (image, x, y), alpha in zip(self.letters(), letter_alpha):
                motion.draw(layer, image, x - ox, y - oy, alpha=alpha)
        else:
            text = self.sp.get((cid, "text"))
            if text is not None:
                motion.draw(layer, text.image, text.x - ox, text.y - oy, alpha=text_alpha)
        return layer, ox, oy

    def swing(self, t, start, length=0.8):
        if t < start or t > start + length:
            return 0.0
        k = (t - start) / length
        return self.M["swing_deg"] * math.sin(2 * math.pi * k * 1.5) * (1 - k) ** 1.5

    def drop_offset(self, rect, k, hanging):
        x, y, w, h = rect
        dy = -(y + h + 80) * (1 - k)
        dx = -(x + w * 0.4) * (1 - k) * 0.35 if self.from_left else 0.0
        return dx, dy

    # ------------------------------------------------------------ elements
    def elements(self) -> list[Element]:
        out = [self.intro(), self.outro()]
        out += [self.lower_third(p) for p in self.text["people"]]
        for c in self.text["chapters"]:
            out += self.chapter(c)
        if self.opt.get("bug"):
            out.append(self.bug())
        return out

    def intro(self) -> Element:
        mo = self.M
        seconds = 5.0
        rect = self.signs["sign"]["rect"]
        n_bulbs = len(self.signs["sign"]["bulbs"])
        drop, ring = mo["drop_ms"] / 1000, mo["ring_ms"] / 1000
        letters_start, window = mo["letters_start_ms"] / 1000, mo["letters_window_ms"] / 1000
        rise = mo["rise_ms"] / 1000
        rise0 = exit_start(seconds, rise)
        flash0 = rise0 - 0.4
        hold0 = mo["hold_from_ms"] / 1000
        count = max(1, len(self.f["show"].result.get("letters") or [1]))
        each = mo["letter_ms"] / 1000
        gap = base.stagger(count, window - each - 0.2, mo["letter_stagger_ms"] / 1000)
        pivot = self.signs["sign"]["pivot"]

        def letter_alpha(t):
            values = []
            for n in range(count):
                start = letters_start + n * gap
                a = 0.25 + 0.75 * motion.progress(t, start, each)
                end = start + each
                if n % self.flicker_every == self.flicker_every - 1 and end + 0.2 <= hold0:
                    f = motion.progress(t, end, 0.2)
                    if 0 < f < 1:
                        a *= 1 - 0.4 * math.sin(math.pi * f)
                values.append(a)
            return values

        def lit_state(t):
            if t < drop:
                return [False] * n_bulbs
            if t < drop + ring:
                k = (t - drop) / ring
                return [i / n_bulbs < k for i in range(n_bulbs)]
            if t >= flash0:
                phase = int((t - flash0) / 0.1)
                return [phase % 2 == 0 and phase < 4] * n_bulbs
            if t >= hold0:
                return self.chase_state(n_bulbs, base.pulse(t, hold0, mo["chase_step_ms"] / 1000))
            return [True] * n_bulbs

        def draw(frame, t):
            k = self.drop_ease(motion.progress(t, 0.0, drop))
            if k <= 0:
                return
            dx, dy = self.drop_offset(rect, k, False)
            kr = self.rise_ease(motion.progress(t, rise0, rise))
            if kr >= 1:
                return
            dy -= (rect[1] + rect[3] + 120) * kr
            layer, ox, oy = self.sign_layer("sign", lit_state(t), letter_alpha=letter_alpha(t))
            rot = self.swing(t, drop)
            motion.draw(frame, layer, ox + dx, oy + dy, rot=rot, anchor=(pivot[0] + dx, pivot[1] + dy))
            kh = self.lt_ease(motion.progress(t, hold0, 0.4))
            if kh > 0:
                self.put(frame, ("host", "plate"), 0, 24 * (1 - kh) - (rect[1] + rect[3] + 120) * kr, alpha=kh)
                self.put(frame, ("host", "text"), 0, 24 * (1 - kh) - (rect[1] + rect[3] + 120) * kr, alpha=kh)

        plates = [(("sign",), self.pal["text"]), (("host",), self.pal["text"])]
        story = [(0.0, drop, "The sign drops in from above with a slight overshoot and swings 2° before settling"),
                 (drop, drop + ring, "Border bulbs light clockwise"),
                 (letters_start, hold0, "The show name lights letter by letter (some letters flicker once)"),
                 (hold0, flash0, "Hold: bulbs chase %d on / %d off; the host line rises in" % self.chase),
                 (flash0, seconds, "All bulbs flash twice, then the sign rises out; overlay ends transparent")]
        return Element("intro", "intro", "Intro", seconds, draw, opaque=True, hold=3.4, plates=plates,
                       texts=[self.rect(("sign", "text")), self.rect(("host", "text"))],
                       name_rect=self.rect(("sign", "text")), story=story, cids=["sign", "host"],
                       lines=[self.text["show"].upper(), self.text["subtitle"]])

    def hanging(self, cid, seconds, t, draw_extra=None):
        """Shared motion of a hanging sign: drop and swing, bulbs light, chase, flash, rise out."""
        mo = self.M
        info = self.signs[cid]
        rect, pivot = info["rect"], info["pivot"]
        n_bulbs = len(info["bulbs"])
        drop = mo["drop_ms"] / 1000
        rise = mo["rise_ms"] / 1000
        rise0 = exit_start(seconds, rise)
        flash0 = rise0 - 0.4
        k = self.drop_ease(motion.progress(t, 0.0, drop))
        if k <= 0:
            return None
        kr = self.rise_ease(motion.progress(t, rise0, rise))
        if kr >= 1:
            return None
        dx, dy = self.drop_offset(rect, k, True)
        dy -= (rect[1] + rect[3] + 120) * kr
        light = 0.4
        if t < drop:
            lit = [False] * n_bulbs
        elif t < drop + light:
            lit = [i / n_bulbs < (t - drop) / light for i in range(n_bulbs)]
        elif t >= flash0:
            phase = int((t - flash0) / 0.1)
            lit = [phase % 2 == 0 and phase < 4] * n_bulbs
        else:
            lit = self.chase_state(n_bulbs, base.pulse(t, drop + light, mo["chase_step_ms"] / 1000))
        text_alpha = 0.25 + 0.75 * motion.progress(t, drop * 0.8, 0.3)
        layer, ox, oy = self.sign_layer(cid, lit, text_alpha=text_alpha)
        return layer, ox + dx, oy + dy, self.swing(t, drop), (pivot[0] + dx, pivot[1] + dy), kr

    def outro(self) -> Element:
        seconds = float(self.opt.get("outro_seconds", 5))
        rise0 = exit_start(seconds, self.M["rise_ms"] / 1000)
        strip = self.outro_strip

        def draw(frame, t):
            got = self.hanging("outro_sign", seconds, t)
            if got is None:
                return
            layer, x, y, rot, anchor, kr = got
            motion.draw(frame, layer, x, y, rot=rot, anchor=anchor)
            k = self.lt_ease(motion.progress(t, 0.7, 0.5))
            if k > 0:
                dx = -(strip[0] + strip[2] + M) * (1 - k)
                dy = -(strip[1] + strip[3] + 120) * kr
                self.put(frame, ("outro_strip", "plate"), dx, dy)
                self.put(frame, ("outro_strip", "text"), dx, dy, alpha=k)

        plates = [(("outro_sign",), self.pal["text"]), (("outro_strip",), self.pal["text"])]
        story = [(0.0, 0.6, "The hanging sign drops in on its chains and swings"),
                 (0.6, 1.2, "Bulbs light; the strip with the show name and handle slides in"),
                 (1.2, rise0 - 0.4, "Hold with a bulb chase"),
                 (rise0 - 0.4, seconds, "Bulbs flash twice, the sign rises out")]
        return Element("outro", "outro", "Outro", seconds, draw, opaque=True, hold=min(3.0, rise0 - 0.6), plates=plates,
                       texts=[self.rect(("outro_sign", "text")), self.rect(("outro_strip", "text"))], story=story,
                       cids=["outro_sign", "outro_strip"],
                       lines=[self.text["outro_label"], self.text["outro_main"], self.text["outro_small"]])

    def lower_third(self, p) -> Element:
        mo = self.M
        i = p["index"]
        g = self.lt[i]
        rect = g["rect"]
        seconds = float(self.opt.get("lt_seconds", 6.0))
        slide = mo["lt_in_ms"] / 1000
        bulbs_t = mo["lt_bulbs_ms"] / 1000
        out_slide = mo["lt_out_ms"] / 1000
        out0 = exit_start(seconds, out_slide)
        off0 = out0 - 0.2
        points = g["bulbs"]
        n = len(points)
        x, y, w, h = rect

        def draw(frame, t):
            k = self.lt_ease(motion.progress(t, 0.0, slide))
            if k <= 0:
                return
            ko = motion.bezier(0.55, 0, 1, 0.45)(motion.progress(t, out0, out_slide))
            if ko >= 1:
                return
            dx = -(x + w + M) * (1 - k) - (x + w + M) * ko
            self.put(frame, ("lt%d" % i, "plate"), dx)
            if off0 > t >= slide:
                lit_k = (t - slide) / bulbs_t
                if lit_k < 1:
                    lit = [j / n < lit_k for j in range(n)]
                else:
                    lit = self.chase_state(n, base.pulse(t, slide + bulbs_t, mo["lt_chase_ms"] / 1000))
                self.bulbs_on(frame, -dx, 0, points, lit, small=True)
            kt = self.lt_ease(motion.progress(t, slide * 0.6, mo["lt_text_ms"] / 1000))
            clip = (x + dx, y, x + dx + w, y + h)
            self.put(frame, ("lt%d" % i, "text"), dx - 24 * (1 - kt), alpha=kt, clip=clip)

        story = [(0.0, slide, "The plate slides in from the left; name and title slide 24 px inside it"),
                 (slide, slide + bulbs_t, "The top row of bulbs lights in sequence"),
                 (slide + bulbs_t, off0, "Hold with a slow bulb chase"),
                 (off0, seconds, "Bulbs switch off, then the plate slides back out to the left")]
        return Element("lower-third-%02d" % i, "lower-third", p["name"], seconds, draw, hold=min(2.5, off0 - 0.3),
                       plates=[(("lt%d" % i,), self.pal["text"])], texts=[(x, y, x + w, y + h)], png_default=True,
                       story=story, cids=["lt%d" % i], lines=[p["name"], p["roman"], p["title"]])

    def chapter(self, c) -> list[Element]:
        n = c["n"]
        seconds = 3.0
        out = []
        for key, eid, opaque in (("c", "chapter-%02d" % n, True), ("k", "chapter-%02d-corner" % n, False)):
            cid = "ch%s%d" % (key, n)

            def draw(frame, t, cid=cid):
                got = self.hanging(cid, seconds, t)
                if got is None:
                    return
                layer, x, y, rot, anchor, _ = got
                motion.draw(frame, layer, x, y, rot=rot, anchor=anchor)

            rise0 = exit_start(seconds, self.M["rise_ms"] / 1000)
            plates = [((cid,), self.pal["text"])]
            story = [(0.0, 0.6, "The sign drops in on its chains"), (0.6, rise0 - 0.4, "Hold with a bulb chase"),
                     (rise0 - 0.4, seconds, "Bulbs flash, the sign rises out")]
            out.append(Element(eid, "chapter" if opaque else "chapter-corner",
                               "%s %s" % (c["label"], c["title"]), seconds, draw, opaque=opaque, overlay=not opaque,
                               hold=1.6, plates=plates, texts=[self.rect((cid, "text"))], story=story, cids=[cid],
                               lines=[c["label"].upper(), c["title"].upper()]))
        return out

    def bug(self) -> Element:
        seconds = 10.0
        x, y, w, h = self.bug_rect
        out0 = exit_start(seconds, 0.4)

        def draw(frame, t):
            k = self.lt_ease(motion.progress(t, 0.0, 0.6))
            if k <= 0:
                return
            ko = motion.progress(t, out0, 0.4)
            if ko >= 1:
                return
            self.put(frame, ("bug", "all"), -(x + w + M) * (1 - k), alpha=1 - ko)

        return Element("bug", "bug", "Corner bug", seconds, draw, hold=5.0, plates=[(("bug",), self.pal["text"])],
                       texts=[(x, y, x + w, y + h)], still=True, cids=["bug"], lines=[self.text["show"].upper()],
                       story=[(0.0, 0.6, "Slides in"), (0.6, out0, "Still (loopable)"), (out0, seconds, "Fades out")])
