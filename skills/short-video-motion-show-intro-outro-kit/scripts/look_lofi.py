"""Lo-fi Studio look: cream sticker cards that pop in gently, a few stickers drifting, grain on the opaque ground.

Imported by render.py through kit_looks. Geometry and timing come from assets/styles/lo-fi-studio.json.
The lower-third card has a dark and a light version, picked once per video from the footage brightness.
"""
from __future__ import annotations

import kit_looks as base
import kit_motion as motion
import kit_styles as styles
from kit_looks import Element, exit_start

M = 36

STICKERS = {
    "sparkle": ("0 0 100 100", 96, 96, "<path d='M50 4C55 35 65 45 96 50C65 55 55 65 50 96C45 65 35 55 4 50C35 45 45 35 "
                "50 4Z' fill='{fill}' stroke='{cream}' stroke-width='12' stroke-linejoin='round' paint-order='stroke'/>"),
    "squiggle": ("0 0 136 60", 136, 60, "<path d='M10 30C22 6 36 6 48 30S76 54 88 30S114 6 126 30' fill='none' "
                 "stroke='{cream}' stroke-width='24' stroke-linecap='round'/><path d='M10 30C22 6 36 6 48 30S76 54 88 "
                 "30S114 6 126 30' fill='none' stroke='{terracotta}' stroke-width='11' stroke-linecap='round'/>"),
    "leaf": ("0 0 100 84", 100, 84, "<path d='M10 74C10 32 40 8 92 8C92 52 62 82 10 74Z' fill='{sage}' stroke='{cream}' "
             "stroke-width='12' stroke-linejoin='round' paint-order='stroke'/><path d='M16 68C40 52 60 36 84 14' "
             "fill='none' stroke='{cream}' stroke-width='3' stroke-linecap='round'/>"),
    "dots": ("0 0 76 76", 76, 76, "<g stroke='{cream}' stroke-width='12' paint-order='stroke'><circle cx='22' cy='22' "
             "r='14' fill='{fill}'/><circle cx='54' cy='32' r='10' fill='{terracotta}'/><circle cx='30' cy='55' r='9' "
             "fill='{sage}'/></g>"),
}


class LofiStudio(base.Look):
    key = "lo-fi-studio"

    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        mo = self.M
        self.pop_ease = motion.bezier(*mo["pop_ease"])
        self.out_ease = motion.bezier(*mo["out_ease"])
        self.sticker_set = self.rhythm.get("stickers", "sparkle-squiggle-leaf").split("-")
        self.tilts = [float(v) for v in self.rhythm.get("tilt", "-3/2/-1").split("/")]
        self.card_kind = self.opt.get("card") or "dark"
        pal = self.pal
        # The hard shadow is the dark card colour, so 4:2:0 video does not tint the card's lower edge.
        r, g, b = (int(pal["dark"][i:i + 2], 16) for i in (1, 3, 5))
        self.shadow = "0 8px 0 rgba(%d,%d,%d,.35)" % (r, g, b)
        self.accent_fill = pal.get("accent_under_text", pal["accent"])
        initials = self.rhythm.get("initials", "accent")
        source = pal["accent"] if initials == "accent" else pal[initials]
        fill, text, _ = styles.fit_fill(source, (pal["cream"], pal["dark"]))
        self.initials_fill, self.initials_text = fill, text

    # ------------------------------------------------------------ card styles
    def card_style(self, kind, radius):
        pal = self.pal
        if kind == "light":
            return "background:%s;border-radius:%dpx;box-shadow:inset 0 0 0 4px %s,%s" % (pal["cream"], radius,
                                                                                         pal["dark"], self.shadow)
        if kind == "dark-keyline":
            return "background:%s;border-radius:%dpx;box-shadow:inset 0 0 0 3px rgba(244,241,222,.45),%s" % (
                pal["dark"], radius, self.shadow)
        return "background:%s;border-radius:%dpx;box-shadow:inset 0 0 0 2px rgba(244,241,222,.30),%s" % (
            pal["dark"], radius, self.shadow)

    def ink(self, kind):
        pal = self.pal
        if kind == "light":
            return pal["indigo"], pal["muted_light"]
        return pal["cream"], pal["muted"]

    # ------------------------------------------------------------ text boxes
    def build_fits(self):
        S, L, tx = self.S, self.L, self.text
        vertical = self.aspect == "9x16"
        card = L["card"]
        inner = 788 if vertical else card[2] - 2 * 72
        show = S["show"]
        self.fit("show", tx["show"], "display", tx["show_lang"], [show, int(show * 0.9), int(show * 0.8), int(show * 0.72)],
                 inner, wrap=[int(show * 0.8), int(show * 0.7), int(show * 0.62)], lines=2, leading=1.08, align="center")
        self.fit("subtitle", tx["subtitle"], "text", tx["subtitle_lang"], [S["subtitle"], S["subtitle"] - 4,
                                                                           S["subtitle"] - 8], L["host"][2] - 64)
        outro = L["outro_card"]
        width = (788 if vertical else outro[2] - 2 * 72)
        if tx["outro_label"]:
            self.fit("outro_label", tx["outro_label"], "text", tx["lang"], [S["tag"] + 6, S["tag"]], width, align="center")
        self.fit("outro_main", tx["outro_main"], "display", tx["outro_lang"],
                 [S["outro_line"], int(S["outro_line"] * 0.86), int(S["outro_line"] * 0.74)], width,
                 wrap=[int(S["outro_line"] * 0.74), int(S["outro_line"] * 0.64)], lines=3 if vertical else 2,
                 leading=1.08, align="center")
        self.fit("outro_small", tx["outro_small"], "text", tx["show_lang"],
                 [S["outro_small"], S["outro_small"] - 4, S["outro_small"] - 8], L["outro_strip"][2] - 64)
        self.fit("bug", tx["show"], "name", tx["show_lang"], [S["tag"], S["tag"] - 2, S["tag"] - 4], 460)
        lt = L["lt"]
        name_w = lt[2] - 24 - 72 - 24 - 32
        for p in tx["people"]:
            i = p["index"]
            names = S["name"]
            self.fit("name%d" % i, p["name"], "name", p["lang"], names, name_w, wrap=[names[-1]], lines=2, leading=1.1)
            if p["title"]:
                self.fit("title%d" % i, p["title"], "text", p["title_lang"], S["title"], name_w, wrap=[S["title"][-1]],
                         lines=2, leading=1.15)
            if p["roman"]:
                self.fit("roman%d" % i, p["roman"], "text", "en", [S["roman"]], name_w)
            self.fit("ini%d" % i, p["initials"], "display", p["lang"], [S["initials"], S["initials"] - 4], 56,
                     align="center")
        for c in tx["chapters"]:
            n = c["n"]
            for key, rect, no_size, title_size in (("c", L["chapter_full"], S["chapter_no"], S["chapter_title"]),
                                                   ("k", L["chapter_corner"], S["corner_no"], S["corner_title"])):
                geo = self.collage_geo(key, rect)
                self.fit("%sno%d" % (key, n), "%d" % n, "display", "en", [no_size, int(no_size * 0.85)],
                         geo["number"][2] - 24, align="center")
                self.fit("%sword%d" % (key, n), c["word"], "text", self.text["lang"], [S["tag"], S["tag"] - 4],
                         geo["number"][2] - 24, align="center")
                gx, gy, gw, gh = geo["title"]
                self.fit("%stitle%d" % (key, n), c["title"], "display", c["lang"],
                         [title_size, int(title_size * 0.86), int(title_size * 0.74)],
                         self.rail_width(gx + 44, gw - 2 * 44, gy, gy + gh + 60),
                         wrap=[int(title_size * 0.74), int(title_size * 0.64)], lines=2, leading=1.08)

    def collage_geo(self, key, rect):
        x, y, w, h = rect
        small = key == "k"
        if self.aspect == "9x16" and not small:
            num = 300
            return {"back": (x + 110, y + 20, w - 130, h - 120), "number": (x + 10, y, num, num),
                    "title": (x, y + num - 40, w, 220)}
        num = 200 if small else 300
        return {"back": (x + num * 0.45, y, w - num * 0.45, h - (40 if small else 60)),
                "number": (x, y + (30 if small else 50), num, num),
                "title": (x + num * 0.78, y + (70 if small else 120), w - num * 0.78, 180 if small else 220)}

    # ------------------------------------------------------------ cells
    def sticker_html(self, name, scale=1.0):
        view, w, h, body = STICKERS[name]
        pal = self.pal
        svg = body.format(fill=pal["accent"], cream=pal["cream"], terracotta=pal["terracotta"], sage=pal["sage"])
        return ("<svg viewBox='%s' width='%d' height='%d' style='position:absolute;"
                "left:%dpx;top:%dpx;overflow:visible;filter:drop-shadow(%s)'>%s</svg>" % (
                    view, w * scale, h * scale, M, M, self.shadow, svg)), int(w * scale), int(h * scale)

    def sticker_cells(self, prefix, card):
        x, y, w, h = card
        slots = [(x + w - 58, y - 44), (x - 40, y + h - 34), (x + 46, y - 52)]
        if self.aspect == "9x16":
            slots = [(x + w - 96, y - 52), (x + 8, y + h - 30), (x + 40, y - 60)]
        self.stickers = getattr(self, "stickers", {})
        placed = []
        for n, (name, (sx, sy)) in enumerate(zip(self.sticker_set, slots)):
            html, sw, sh = self.sticker_html(name, 1.0 if name != "squiggle" else 0.9)
            cid = "%s_st%d" % (prefix, n)
            self.cell(cid, sx - M, sy - M, sw + 2 * M, sh + 2 * M + 10, html)
            placed.append((cid, name))
        self.stickers[prefix] = placed

    def build_cells(self):
        L, pal = self.L, self.pal
        x, y, w, h = L["card"]
        show = self.f["show"]
        self.card_rect = (x, y, w, h)
        inner = self.box(M, M, w, h, self.card_style("light", 40), part=None)
        inner += self.tx("show", M + (w - show.max_w) / 2, M + (h - show.h) / 2, pal["indigo"], part=None)
        self.cell("card", x - M, y - M, w + 2 * M, h + 2 * M + 10, inner)
        hx, hy, hw, hh = L["host"]
        sub = self.f["subtitle"]
        sw = int(sub.w + 64)
        self.host_rect = (hx + (hw - sw) // 2, hy, sw, hh)
        inner = self.box(M, M, sw, hh, self.card_style("dark", 28), part=None)
        inner += self.tx("subtitle", M + 32, M + (hh - sub.h) / 2, pal["cream"], part=None)
        self.cell("host", self.host_rect[0] - M, hy - M, sw + 2 * M, hh + 2 * M + 10, inner)
        self.sticker_cells("intro", self.card_rect)
        self.build_outro()
        self.build_lower_thirds()
        self.build_chapters()
        self.build_bug()

    def build_outro(self):
        L, pal = self.L, self.pal
        x, y, w, h = L["outro_card"]
        main, label = self.f["outro_main"], self.f.get("outro_label")
        block = main.h + (label.h + 10 if label else 0)
        h = max(h, int(block + 120))
        self.outro_rect = (x, y, w, h)
        top = (h - block) / 2
        inner = self.box(M, M, w, h, self.card_style("light", 40), part=None)
        if label:
            inner += self.tx("outro_label", M + (w - label.max_w) / 2, M + top, pal["muted_light"], part=None)
            top += label.h + 10
        inner += self.tx("outro_main", M + (w - main.max_w) / 2, M + top, pal["indigo"], part=None)
        self.cell("outro_card", x - M, y - M, w + 2 * M, h + 2 * M + 10, inner)
        sx, sy, sw, sh = L["outro_strip"]
        sy = max(sy, y + h + 30)
        small = self.f["outro_small"]
        sw = int(small.w + 64)
        self.strip_rect = (x + (w - sw) // 2, sy, sw, sh)
        inner = self.box(M, M, sw, sh, self.card_style("dark", 28), part=None)
        inner += self.tx("outro_small", M + 32, M + (sh - small.h) / 2, pal["cream"], part=None)
        self.cell("outro_strip", self.strip_rect[0] - M, sy - M, sw + 2 * M, sh + 2 * M + 10, inner)
        self.sticker_cells("outro", self.outro_rect)

    def build_lower_thirds(self):
        L, pal = self.L, self.pal
        x, y, w, h = L["lt"]
        bottom = y + h
        kind = self.card_kind
        text_c, muted_c = self.ink(kind)
        self.lt = {}
        for p in self.text["people"]:
            i = p["index"]
            name, title, roman = self.f["name%d" % i], self.f.get("title%d" % i), self.f.get("roman%d" % i)
            body = name.h + (roman.h + 2 if roman else 0) + (title.h + 4 if title else 0)
            ph = max(h, int(body + 40))
            top = bottom - ph
            if top < L["lt_top_min"]:
                self.problems.append("%s: the lower third for \"%s\" needs %d px and would rise above y %d; give a "
                                     "shorter name or title." % (self.aspect, p["name"], ph, L["lt_top_min"]))
            rect = (x, top, w, ph)
            tx0 = M + 24 + 72 + 24
            ty = M + (ph - body) / 2
            inner = self.box(M, M, w, ph, self.card_style(kind, 28), part=None)
            inner += self.tx("name%d" % i, tx0, ty, text_c, part=None)
            ty += name.h + 2
            if roman:
                inner += self.tx("roman%d" % i, tx0, ty, muted_c, part=None)
                ty += roman.h + 2
            if title:
                inner += self.tx("title%d" % i, tx0, ty + 2, muted_c, part=None)
            self.cell("lt%d" % i, x - M, top - M, w + 2 * M, ph + 2 * M + 10, inner)
            ini = self.f["ini%d" % i]
            cx, cy = x + 24, top + (ph - 72) / 2
            sticker = self.box(M, M, 72, 72, "background:%s;border-radius:50%%;box-shadow:0 0 0 6px %s,%s" % (
                self.initials_fill, pal["cream"], self.shadow), part=None)
            sticker += self.tx("ini%d" % i, M + 36 - ini.max_w / 2, M + 36 - ini.h / 2, self.initials_text, part=None)
            self.cell("lt%d_ini" % i, cx - M, cy - M, 72 + 2 * M, 72 + 2 * M + 10, sticker)
            self.lt[i] = {"rect": rect, "ini": (cx, cy, 72, 72)}

    def build_chapters(self):
        L, pal = self.L, self.pal
        self.chap = {}
        for c in self.text["chapters"]:
            n = c["n"]
            for key, rect in (("c", L["chapter_full"]), ("k", L["chapter_corner"])):
                geo = self.collage_geo(key, rect)
                title = self.f["%stitle%d" % (key, n)]
                tx_, ty_, tw, th = geo["title"]
                th = max(th, int(title.h + 72))
                geo["title"] = (tx_, ty_, tw, th)
                bx, by, bw, bh = geo["back"]
                bh = max(bh, int(ty_ + th - by + 30))
                geo["back"] = (bx, by, bw, bh)
                self.cell("ch%s%d_back" % (key, n), bx - M, by - M, bw + 2 * M, bh + 2 * M + 10,
                          self.box(M, M, bw, bh, "background:%s;border-radius:28px;box-shadow:0 0 0 6px %s,%s" % (
                              pal["sage"], pal["cream"], self.shadow), part=None))
                nx, ny, nw, nh = geo["number"]
                no, word = self.f["%sno%d" % (key, n)], self.f["%sword%d" % (key, n)]
                block = word.h + no.h
                inner = self.box(M, M, nw, nh, "background:%s;border-radius:28px;box-shadow:inset 0 0 0 4px %s,%s" % (
                    self.accent_fill, pal["dark"], self.shadow), part=None)
                inner += self.tx("%sword%d" % (key, n), M + (nw - word.max_w) / 2, M + (nh - block) / 2, pal["on_accent"],
                                 part=None)
                inner += self.tx("%sno%d" % (key, n), M + (nw - no.max_w) / 2, M + (nh - block) / 2 + word.h,
                                 pal["on_accent"], part=None)
                self.cell("ch%s%d_num" % (key, n), nx - M, ny - M, nw + 2 * M, nh + 2 * M + 10, inner)
                inner = self.box(M, M, tw, th, self.card_style("light", 28), part=None)
                inner += self.tx("%stitle%d" % (key, n), M + 44, M + (th - title.h) / 2, pal["indigo"], part=None)
                inner += self.box(M + tw - 70, M - 18, 30 if key == "k" else 34, 90,
                                  "background:%s;opacity:.8;transform:rotate(38deg)" % pal["accent"], part=None)
                self.cell("ch%s%d_title" % (key, n), tx_ - M, ty_ - M, tw + 2 * M, th + 2 * M + 10, inner)
                self.chap[(key, n)] = geo

    def build_bug(self):
        pal = self.pal
        fit = self.f["bug"]
        w, h = int(fit.w + 48), 56
        x, y = (96, 54) if self.aspect == "16x9" else (72, 236)
        self.bug_rect = (x, y, w, h)
        inner = self.box(M, M, w, h, self.card_style("dark", 22), part=None)
        inner += self.tx("bug", M + 24, M + (h - fit.h) / 2, pal["cream"], part=None)
        self.cell("bug", x - M, y - M, w + 2 * M, h + 2 * M + 10, inner)

    def background(self) -> str:
        pal = self.pal
        cream = pal["cream"]
        props = ("<svg width='%d' height='%d' style='position:absolute;left:0;top:0;"
                 "opacity:.10' fill='none' stroke='%s' stroke-width='4' stroke-linecap='round' stroke-linejoin='round'>"
                 "<g transform='translate(%d %d)'><rect x='0' y='0' width='120' height='140' rx='18'/>"
                 "<path d='M120 36c40 0 40 70 0 70'/></g>"
                 "<g transform='translate(%d %d)'><rect x='0' y='0' width='200' height='150' rx='12'/>"
                 "<path d='M20 40h160M20 70h160M20 100h120'/></g></svg>" % (
                     self.W, self.H, cream, int(self.W * 0.07), int(self.H * 0.78), int(self.W * 0.8), int(self.H * 0.8)))
        return "<div class=abs style='left:0;top:0;width:%dpx;height:%dpx;background:%s'></div>%s" % (
            self.W, self.H, pal["stage"], props)

    def grain(self) -> bool:
        return True

    # ------------------------------------------------------------ motion helpers
    def pop(self, t, start, length):
        """Scale 0.9 → 1.04 → 1 and rotate −2° → 0 (about 4 % overshoot); alpha ramps in quickly."""
        k = motion.progress(t, start, length)
        if k <= 0:
            return None
        if k < 0.6:
            s = 0.9 + 0.14 * motion.EASE_OUT(k / 0.6)
        else:
            s = 1.04 - 0.04 * motion.bezier(0.45, 0, 0.55, 1)((k - 0.6) / 0.4)
        rot = self.M["pop_rotate"] * (1 - motion.EASE_OUT(k))
        return s, rot, min(1.0, k / 0.3)

    def leave(self, t, start):
        k = self.out_ease(motion.progress(t, start, self.M["out_ms"] / 1000))
        return 1 - 0.1 * k, 1 - k

    def floating(self, t, start, phase, amount=1.0):
        if t <= start:
            return 0.0, 0.0
        ramp = min(1.0, (t - start) / 0.6)
        period = self.M["float_ms"] / 1000
        return (self.M["float_px"] * motion.sine(t - start, period, phase) * ramp * amount,
                self.M["float_deg"] * motion.sine(t - start, period, phase + 1.3) * ramp * amount)

    def show(self, frame, cid, t, pop_start, pop_len, out_start, float_from=None, phase=0.0, tilt=0.0, spin=0.0):
        key = (cid, "all")
        sprite = self.sp.get(key)
        if sprite is None or not self.visible(key):
            return
        state = self.pop(t, pop_start, pop_len)
        if state is None:
            return
        s, rot, alpha = state
        so, ao = self.leave(t, out_start)
        if ao <= 0:
            return
        dy, drot = self.floating(t, float_from, phase) if float_from is not None else (0.0, 0.0)
        motion.draw(frame, sprite.image, sprite.x, sprite.y + dy, alpha=alpha * ao, scale=s * so,
                    rot=rot + drot + tilt + spin)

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
        st_len, st_gap = mo["sticker_ms"] / 1000, mo["sticker_stagger_ms"] / 1000
        pop_len = mo["pop_ms"] / 1000
        gap = mo["out_stagger_ms"] / 1000
        stickers = self.stickers["intro"]
        order = [cid for cid, _ in stickers] + ["host", "card"]
        out_len = mo["out_ms"] / 1000 + gap * (len(order) - 1)
        out0 = exit_start(seconds, out_len)
        outs = {cid: out0 + n * gap for n, cid in enumerate(order)}
        hold0 = 1.8
        spin_len = max(0.1, out0 - hold0)

        def draw(frame, t):
            for n, (cid, name) in enumerate(stickers):
                spin = mo["sparkle_deg"] * motion.clamp((t - hold0) / spin_len) if name == "sparkle" else 0.0
                self.show(frame, cid, t, n * st_gap, st_len, outs[cid], float_from=0.6, phase=n * 2.1, spin=spin)
            self.show(frame, "card", t, 0.6, pop_len, outs["card"])
            self.show(frame, "host", t, 1.3, pop_len, outs["host"], float_from=1.8, phase=0.7)

        story = [(0.0, 0.6, "Three stickers pop onto the corners (%s)" % ", ".join(n for _, n in stickers)),
                 (0.6, 1.8, "The cream show-name card pops in (scale 0.9 → 1.04 → 1, −2° → 0); the host card at 1.3 s"),
                 (hold0, out0, "Hold: stickers and host card drift; the show-name card stays still"),
                 (out0, seconds, "Each element shrinks to 0.9 and fades, 80 ms apart; overlay ends transparent")]
        return Element("intro", "intro", "Intro", seconds, draw, opaque=True, hold=3.0,
                       plates=[(("card",), self.pal["indigo"]), (("host",), self.pal["cream"])],
                       texts=[self.text_rect("card", "show"), self.text_rect("host", "subtitle")],
                       name_rect=self.text_rect("card", "show"), story=story,
                       cids=[cid for cid, _ in stickers] + ["card", "host"],
                       lines=[self.text["show"], self.text["subtitle"]])

    def text_rect(self, cid, fid):
        """Frame rectangle of a text box inside a card cell (for safe-area and still checks)."""
        cell = next((c for c in self.cells if c.cid == cid), None)
        fit = self.f.get(fid)
        if cell is None or fit is None:
            return None
        sprite = self.sp.get((cid, "all"))
        if sprite is None:
            return None
        # the text sits centred in the card; use the card's inner area clipped to the text height
        x0 = cell.x + M + (cell.w - 2 * M - fit.w) / 2 if fit.align == "center" else cell.x + M + 32
        y0 = cell.y + M + (cell.h - 2 * M - 10 - fit.h) / 2
        return (int(x0), int(y0), int(x0 + fit.w), int(y0 + fit.h))

    def outro(self) -> Element:
        mo = self.M
        seconds = float(self.opt.get("outro_seconds", 5))
        stickers = self.stickers["outro"]
        gap = mo["out_stagger_ms"] / 1000
        order = [cid for cid, _ in stickers] + ["outro_strip", "outro_card"]
        out0 = exit_start(seconds, mo["out_ms"] / 1000 + gap * (len(order) - 1))
        outs = {cid: out0 + n * gap for n, cid in enumerate(order)}

        def draw(frame, t):
            for n, (cid, name) in enumerate(stickers):
                spin = mo["sparkle_deg"] * motion.clamp((t - 1.0) / max(0.1, out0 - 1.0)) if name == "sparkle" else 0.0
                self.show(frame, cid, t, n * 0.12, mo["sticker_ms"] / 1000, outs[cid], float_from=0.5, phase=n * 2.1,
                          spin=spin)
            self.show(frame, "outro_card", t, 0.25, mo["pop_ms"] / 1000, outs["outro_card"])
            self.show(frame, "outro_strip", t, 0.55, mo["pop_ms"] / 1000, outs["outro_strip"], float_from=1.0,
                      phase=0.4)

        story = [(0.0, 1.0, "Stickers, the closing card and the show-name strip pop in"),
                 (1.0, out0, "Hold: stickers and strip drift; the closing card stays still"),
                 (out0, seconds, "Elements shrink and fade, 80 ms apart")]
        return Element("outro", "outro", "Outro", seconds, draw, opaque=True, hold=min(3.0, out0 - 0.4),
                       plates=[(("outro_card",), self.pal["indigo"]), (("outro_strip",), self.pal["cream"])],
                       texts=[self.text_rect("outro_card", "outro_main"), self.text_rect("outro_strip", "outro_small")],
                       story=story, cids=[cid for cid, _ in stickers] + ["outro_card", "outro_strip"],
                       lines=[self.text["outro_label"], self.text["outro_main"], self.text["outro_small"]])

    def lower_third(self, p) -> Element:
        mo = self.M
        i = p["index"]
        g = self.lt[i]
        seconds = float(self.opt.get("lt_seconds", 6.0))
        pop_len = mo["lt_pop_ms"] / 1000
        gap = mo["out_stagger_ms"] / 1000
        out0 = exit_start(seconds, mo["out_ms"] / 1000 + gap)
        x, y, w, h = g["rect"]
        text_c = self.ink(self.card_kind)[0]

        def draw(frame, t):
            self.show(frame, "lt%d" % i, t, 0.0, pop_len, out0 + gap, float_from=0.8, phase=0.0)
            self.show(frame, "lt%d_ini" % i, t, 0.12, pop_len, out0, float_from=0.8, phase=1.6)

        story = [(0.0, 0.6, "The %s card pops in; the initials sticker follows 120 ms later" % self.card_kind),
                 (0.6, out0, "Hold: card and sticker drift gently"),
                 (out0, seconds, "Both shrink to 0.9 and fade out")]
        return Element("lower-third-%02d" % i, "lower-third", p["name"], seconds, draw, hold=min(2.5, out0 - 0.3),
                       plates=[(("lt%d" % i,), text_c)], texts=[(x, y, x + w, y + h)], png_default=True, story=story,
                       cids=["lt%d" % i, "lt%d_ini" % i], lines=[p["initials"], p["name"], p["roman"], p["title"]])

    def chapter(self, c) -> list[Element]:
        mo = self.M
        n = c["n"]
        seconds = 3.0
        gap = mo["out_stagger_ms"] / 1000
        out = []
        for key, eid, opaque in (("c", "chapter-%02d" % n, True), ("k", "chapter-%02d-corner" % n, False)):
            names = ["ch%s%d_back" % (key, n), "ch%s%d_num" % (key, n), "ch%s%d_title" % (key, n)]
            out0 = exit_start(seconds, mo["out_ms"] / 1000 + gap * 2)

            def draw(frame, t, names=names, out0=out0):
                for m, cid in enumerate(names):
                    float_from = 0.6 if m < 2 else None
                    self.show(frame, cid, t, m * 0.12, mo["pop_ms"] / 1000, out0 + m * gap, float_from=float_from,
                              phase=m * 1.9, tilt=self.tilts[m])

            geo = self.chap[(key, n)]
            tr = geo["title"]
            title = self.f["%stitle%d" % (key, n)]
            ty = tr[1] + (tr[3] - title.h) / 2
            text_box = (int(tr[0] + 44), int(ty), int(tr[0] + 44 + title.w + 1), int(ty + title.h + 1))
            story = [(0.0, 0.6, "Three cards pop in, tilted %s°" % "/".join("%g" % v for v in self.tilts)),
                     (0.6, out0, "Hold: the back and number cards drift; the title card stays still"),
                     (out0, seconds, "Cards shrink and fade, 80 ms apart")]
            out.append(Element(eid, "chapter" if opaque else "chapter-corner", "%s %s" % (c["label"], c["title"]),
                               seconds, draw, opaque=opaque, overlay=not opaque, hold=1.6,
                               plates=[((names[2],), self.pal["indigo"]), ((names[1],), self.pal["on_accent"])],
                               texts=[text_box], story=story, cids=names,
                               lines=[c["word"], "%d" % n, c["title"]]))
        return out

    def bug(self) -> Element:
        seconds = 10.0
        x, y, w, h = self.bug_rect
        out0 = exit_start(seconds, self.M["out_ms"] / 1000)

        def draw(frame, t):
            self.show(frame, "bug", t, 0.0, 0.6, out0)

        return Element("bug", "bug", "Corner bug", seconds, draw, hold=5.0, plates=[(("bug",), self.pal["cream"])],
                       texts=[(x, y, x + w, y + h)], still=True, cids=["bug"], lines=[self.text["show"]],
                       story=[(0.0, 0.6, "Pops in"), (0.6, out0, "Still (loopable)"), (out0, seconds, "Fades out")])

