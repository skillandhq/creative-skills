"""Broadcast Desk look: solid red, blue and white bars pushing in from the left; captions like an on-air desk.

Imported by render.py through kit_looks. Geometry and timing come from assets/styles/broadcast-desk.json.
"""
from __future__ import annotations

import kit_motion as motion
import kit_looks as base
from kit_looks import Element, exit_start

M = 32  # room around each plate for its drop shadow
T0 = 0.0


class BroadcastDesk(base.Look):
    key = "broadcast-desk"

    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        mo = self.M
        self.push = mo["push_ms"] / 1000
        self.ease_in = motion.bezier(*mo["push_ease"])
        self.ease_out = motion.bezier(*mo["out_ease"])
        self.gap = mo["stagger_ms"] / 1000
        self.text_delay = mo["text_delay_ms"] / 1000
        self.shift = mo["text_shift"]
        self.out = mo["out_ms"] / 1000
        self.out_gap = mo["out_stagger_ms"] / 1000
        self.chevron = self.rhythm.get("chevron") == "on"
        self.lead_first = self.rhythm.get("bar_order", "red-blue-white").startswith("red")
        self.bug_right = self.rhythm.get("bug_corner") == "right"
        self.accent_fill = self.pal.get("accent_under_text", self.pal["accent"])

    # ------------------------------------------------------------ text boxes
    def build_fits(self):
        S, L, tx = self.S, self.L, self.text
        lang = tx["lang"]
        vertical = self.aspect == "9x16"
        panel = L["panel"]
        reserve = 260 if self.chevron and not vertical else 0
        show_w = panel[2] - 96 - reserve
        sizes = [S["show"], int(S["show"] * 0.9), int(S["show"] * 0.8), int(S["show"] * 0.72)]
        self.fit("show", tx["show"], "display", tx["show_lang"], sizes, show_w, wrap=sizes[1:] if vertical else
                 [int(S["show"] * 0.72), int(S["show"] * 0.64)], lines=2, leading=1.04)
        white = L["whitebar"]
        subtitle = tx["subtitle_host"] if self.opt.get("episode") else tx["subtitle"]
        self.fit("subtitle", subtitle, "text", tx["subtitle_lang"], [S["subtitle"], S["subtitle"] - 4,
                                                                      S["subtitle"] - 8], white[2] - 64)
        if self.opt.get("episode"):
            self.fit("ep", "EP %s" % self.opt["episode"], "mono", "en", [S["subtitle"], S["subtitle"] - 6],
                     L["epblock"][2] - 32)
        if tx["outro_label"]:
            self.fit("outro_label", tx["outro_label"], "label", tx["lang"], [S["tag"], S["tag"] - 2], 560,
                     upper=True, tracking=0.06)
        self.fit("outro_main", tx["outro_main"], "display", tx["outro_lang"],
                 [S["outro_line"], int(S["outro_line"] * 0.88), int(S["outro_line"] * 0.76)], panel[2] - 96 - reserve,
                 wrap=[int(S["outro_line"] * 0.76), int(S["outro_line"] * 0.66)], lines=2, leading=1.04)
        self.fit("outro_small", tx["outro_small"], "text", tx["show_lang"],
                 [S["outro_small"], S["outro_small"] - 4, S["outro_small"] - 8], white[2] - 64)
        self.fit("bug", tx["show"], "label", tx["show_lang"], [S["bug"], S["bug"] - 2, S["bug"] - 4], 460,
                 upper=True, tracking=0.06)
        name_w = L["namebar"][2] - 48
        for p in tx["people"]:
            i = p["index"]
            names = S["name"]
            self.fit("name%d" % i, p["name"], "name", p["lang"], names, name_w, wrap=[names[-1]], lines=2, leading=1.1)
            if p["title"]:
                titles = S["title"]
                self.fit("title%d" % i, p["title"], "text", p["title_lang"], titles, name_w, wrap=[titles[-1]],
                         lines=2, leading=1.15)
            if p["roman"]:
                self.fit("roman%d" % i, p["roman"], "text", "en", [S["roman"]], name_w)
            self.fit("tag%d" % i, p["label"], "label", lang, [S["tag"], S["tag"] - 2], 420, upper=True,
                     tracking=0.06)
        block = L["chapter_block"]
        title_x = L["panel"][0] + block + 48
        full = L["chapter_full"]
        title_w = self.rail_width(title_x, self.W - title_x - 96, full[1], full[1] + full[3])
        corner = L["chapter_corner"]
        for c in tx["chapters"]:
            n = c["n"]
            self.fit("cno%d" % n, "%02d" % n, "mono", "en", [S["chapter_no"], 100], block - 24)
            self.fit("ctitle%d" % n, c["title"], "display", c["lang"],
                     [S["chapter_title"], int(S["chapter_title"] * 0.88), int(S["chapter_title"] * 0.76)], title_w,
                     wrap=[int(S["chapter_title"] * 0.7), int(S["chapter_title"] * 0.6)], lines=2, leading=1.04)
            self.fit("kno%d" % n, "%02d" % n, "mono", "en", [S["corner_no"], 56], corner[3] - 24)
            self.fit("ktitle%d" % n, c["title"], "display", c["lang"],
                     [S["corner_title"], int(S["corner_title"] * 0.86), int(S["corner_title"] * 0.75)],
                     corner[2] - corner[3] - 48, wrap=[int(S["corner_title"] * 0.75), int(S["corner_title"] * 0.66)],
                     lines=2, leading=1.04)

    # ------------------------------------------------------------ cells
    def plate(self, cid, rect, fill, inner_html="", parts=("plate", "text"), extra=""):
        x, y, w, h = rect
        style = "background:%s;%s;%s" % (fill, base.plate_edge(fill), extra)
        html = [self.box(M, M, w, h, style)]
        html.append(inner_html)
        return self.cell(cid, x - M, y - M, w + 2 * M, h + 2 * M, html, parts)

    def text_in(self, fid, rect, color, pad=48, valign="center"):
        x, y, w, h = rect
        fit = self.f[fid]
        top = (h - fit.h) / 2 if valign == "center" else valign
        return self.tx(fid, M + pad, M + top, color)

    def chevrons(self, rect):
        if not self.chevron or self.aspect == "9x16":
            return ""
        x, y, w, h = rect
        size = int(h * 0.42)
        out = []
        for n in range(2):
            left = M + w - 72 - size * 1.6 + n * size * 0.62
            out.append(self.box(left, M + (h - size) / 2, size * 0.7, size,
                                "background:%s;clip-path:polygon(0 0,45%% 0,100%% 50%%,45%% 100%%,0 100%%,55%% 50%%)"
                                % self.pal["accent"], part="plate"))
        return "".join(out)

    def build_cells(self):
        L, pal = self.L, self.pal
        lead = L["lead"]
        self.cell("lead", lead[0], lead[1], lead[2], lead[3], self.box(0, 0, lead[2], lead[3],
                                                                       "background:%s" % pal["accent"], part=None))
        panel = L["panel"]
        self.plate("panel", panel, pal["blue"], self.text_in("show", panel, pal["white"]) + self.chevrons(panel))
        self.plate("outro_panel", panel, pal["blue"],
                   self.text_in("outro_main", panel, pal["white"]) + self.chevrons(panel))
        white = L["whitebar"]
        self.plate("white", white, pal["white"], self.text_in("subtitle", white, pal["ink"], pad=32))
        self.plate("outro_white", white, pal["white"], self.text_in("outro_small", white, pal["ink"], pad=32))
        prog = (white[0], white[1] + white[3] + 6, white[2], 4)
        self.progress_rect = prog
        self.cell("progress", prog[0], prog[1], prog[2], prog[3], self.box(0, 0, prog[2], prog[3],
                                                                          "background:%s" % pal["accent"], part=None))
        if "ep" in self.f:
            ep = L["epblock"]
            self.plate("ep", ep, self.accent_fill, self.text_in("ep", ep, pal["on_accent"], pad=16))
        if "outro_label" in self.f:
            fit = self.f["outro_label"]
            w = int(fit.w + 40)
            self.outro_tag = (panel[0], panel[1] - 52, w, 40)
            self.plate("outro_tag", self.outro_tag, self.accent_fill,
                       self.text_in("outro_label", self.outro_tag, pal["on_accent"], pad=20))
        self.build_bug()
        self.build_lower_thirds()
        self.build_chapters()

    def build_bug(self):
        L, pal = self.L, self.pal
        x, y, _, h = L["bug"]
        fit = self.f["bug"]
        w = max(300, int(8 + 20 + fit.w + 24))
        if self.bug_right:
            x = self.W - L["bug"][0] - w
        self.bug_rect = (x, y, w, h)
        inner = self.box(M, M, 8, h, "background:%s" % pal["accent"]) + self.tx("bug", M + 28, M + (h - fit.h) / 2,
                                                                                pal["white"])
        self.plate("bug", self.bug_rect, pal["blue"], inner, parts=("all",))

    def build_lower_thirds(self):
        L, pal = self.L, self.pal
        x, _, w, _ = L["namebar"]
        bottom = L["titlebar"][1] + L["titlebar"][3]
        self.lt = {}
        for p in self.text["people"]:
            i = p["index"]
            name, title = self.f["name%d" % i], self.f.get("title%d" % i)
            roman = self.f.get("roman%d" % i)
            content_h = name.h + (roman.h + 2 if roman else 0)
            name_h = max(L["namebar"][3], int(content_h + 4 + 1) // 2 * 2)
            title_h = max(L["titlebar"][3], int(title.h + 4 + 1) // 2 * 2) if title else 0
            tag_h = 40
            top = bottom - title_h - name_h - tag_h
            if top < L["lt_top_min"]:
                self.problems.append("%s: the lower third for \"%s\" needs %d px and would rise above y %d; "
                                     "give a shorter name or title." % (self.aspect, p["name"], bottom - top,
                                                                         L["lt_top_min"]))
            tag_w = int(self.f["tag%d" % i].w + 40)
            tag = (x, top, tag_w, tag_h)
            nb = (x, top + tag_h, w, name_h)
            tb = (x, top + tag_h + name_h, w, title_h) if title else None
            self.plate("lt%d_tag" % i, tag, self.accent_fill, self.text_in("tag%d" % i, tag, pal["on_accent"], pad=20))
            ty = M + (name_h - content_h) / 2
            inner = self.tx("name%d" % i, M + 24, ty, pal["white"])
            if roman:
                inner += self.tx("roman%d" % i, M + 24, ty + name.h + 2, pal["white"])
            self.plate("lt%d_name" % i, nb, pal["blue"], inner)
            if tb:
                self.plate("lt%d_title" % i, tb, pal["titlebar"], self.text_in("title%d" % i, tb, pal["ink"], pad=24))
            last = tb or nb
            bar = (x, last[1] + last[3] + 6, w, 4)
            self.cell("lt%d_bar" % i, bar[0], bar[1], bar[2], bar[3],
                      self.box(0, 0, bar[2], bar[3], "background:%s" % pal["accent"], part=None))
            self.lt[i] = {"tag": tag, "name": nb, "title": tb, "bar": bar, "lang": p["lang"]}

    def build_chapters(self):
        L, pal = self.L, self.pal
        full = L["chapter_full"]
        block = L["chapter_block"]
        bx = L["panel"][0]
        self.chap = {}
        for c in self.text["chapters"]:
            n = c["n"]
            bar = (full[0], full[1], full[2], full[3])
            title = self.f["ctitle%d" % n]
            inner = self.tx("ctitle%d" % n, M + bx + block + 48, M + (full[3] - title.h) / 2, pal["white"])
            self.plate("ch%d_bar" % n, bar, pal["blue"], inner)
            blk = (bx, full[1], block, full[3])
            no = self.f["cno%d" % n]
            self.plate("ch%d_block" % n, blk, self.accent_fill,
                       self.tx("cno%d" % n, M + (blk[2] - no.w) / 2, M + (blk[3] - no.h) / 2, pal["on_accent"]))
            corner = L["chapter_corner"]
            cx, cy, cw, ch = corner
            ktitle = self.f["ktitle%d" % n]
            kh = max(ch, int(ktitle.h + 28))
            kblock = (cx, cy, kh, kh)
            kbar = (cx + kh, cy, cw - kh, kh)
            kno = self.f["kno%d" % n]
            self.plate("ck%d_block" % n, kblock, self.accent_fill,
                       self.tx("kno%d" % n, M + (kh - kno.w) / 2, M + (kh - kno.h) / 2, pal["on_accent"]))
            self.plate("ck%d_bar" % n, kbar, pal["blue"],
                       self.tx("ktitle%d" % n, M + 28, M + (kh - ktitle.h) / 2, pal["white"]))
            line = (bx, bar[1] + bar[3] + 8, self.W - 2 * bx, 4)
            kline = (cx, cy + kh + 6, cw, 4)
            for cid, r in (("ch%d_line" % n, line), ("ck%d_line" % n, kline)):
                self.cell(cid, r[0], r[1], r[2], r[3], self.box(0, 0, r[2], r[3], "background:%s" % pal["accent"],
                                                                part=None))
            self.chap[n] = {"bar": bar, "block": blk, "kblock": kblock, "kbar": kbar, "line": line, "kline": kline}
        self.cell("sweep", 0, 0, self.W, self.H, self.box(0, 0, self.W, self.H, "background:%s" % pal["blue"],
                                                         part=None))

    def background(self) -> str:
        return "<div class=abs style='left:0;top:0;width:%dpx;height:%dpx;background:%s'></div>" % (
            self.W, self.H, self.pal["stage"])

    # ------------------------------------------------------------ motion
    def bar_in(self, frame, cid, rect, t, start, out_start=None, has_text=True, out_index=0):
        """Push a plate out from behind its own left edge, slide its text inside the plate mask, wipe it out to the
        right. The travel is the plate's width, so the first frame after `start` already shows part of it."""
        x, y, w, h = rect
        k = self.ease_in(motion.progress(t, start, self.push))
        if k <= 0:
            return
        dx = -(w + M) * (1 - k)
        clip = None
        if out_start is not None:
            ko = self.ease_out(motion.progress(t, out_start + out_index * self.out_gap, self.out))
            if ko >= 1:
                return
            clip = (x + (w + M) * ko, -1e4, 1e5, 1e5)
        sprites_plate = (cid, "plate")
        if sprites_plate not in self.sp:
            self.put(frame, (cid, "all"), dx, clip=clip)
            return
        self.put(frame, sprites_plate, dx, clip=clip)
        if has_text:
            kt = self.ease_in(motion.progress(t, start + self.text_delay, self.push))
            plate_clip = (x + dx, y, x + dx + w, y + h)
            if clip:
                plate_clip = (max(plate_clip[0], clip[0]), y, plate_clip[2], y + h)
            self.put(frame, (cid, "text"), dx - self.shift * (1 - kt), alpha=kt, clip=plate_clip)

    def strip(self, frame, cid, rect, t, start, length, out_start, out_index):
        """A thin accent line: grows from the left over `length`, then wipes out with the bars."""
        x, y, w, h = rect
        k = motion.progress(t, start, length)
        if k <= 0:
            return
        ko = self.ease_out(motion.progress(t, out_start + out_index * self.out_gap, self.out))
        if ko >= 1:
            return
        self.put(frame, (cid, "all"), clip=(x + w * ko, y - 2, x + w * k, y + h + 2))

    def elements(self) -> list[Element]:
        out = [self.intro(), self.outro()]
        out += [self.lower_third(p) for p in self.text["people"]]
        for c in self.text["chapters"]:
            out += self.chapter(c)
        out.append(self.bug())
        return out

    def intro(self) -> Element:
        L = self.L
        seconds = 5.0
        has_ep = "ep" in self.f
        order = ["lead", "panel", "white"] if self.lead_first else ["panel", "lead", "white"]
        starts = {name: T0 + n * self.gap for n, name in enumerate(order)}
        starts["ep"] = starts["white"] + self.gap
        n_out = 4 if has_ep else 3
        out0 = exit_start(seconds, self.out + (n_out - 1) * self.out_gap)
        built = max(starts.values()) + self.push + self.text_delay
        prog = self.progress_rect

        def draw(frame, t):
            self.strip(frame, "lead", L["lead"], t, starts["lead"], self.M["lead_ms"] / 1000, out0, order.index("lead"))
            self.bar_in(frame, "panel", L["panel"], t, starts["panel"], out0, out_index=order.index("panel"))
            self.bar_in(frame, "white", L["whitebar"], t, starts["white"], out0, out_index=2)
            if has_ep:
                self.bar_in(frame, "ep", L["epblock"], t, starts["ep"], out0, out_index=3)
            self.strip(frame, "progress", prog, t, built, out0 - built, out0, 2)

        plates = [(("panel",), self.pal["white"]), (("white",), self.pal["ink"])]
        if has_ep:
            plates.append((("ep",), self.pal["on_accent"]))
        story = [(0.0, built, "Bars push in from the left (%s), show name slides in on the blue panel"
                  % " → ".join(order)),
                 (built, out0, "Hold: show name and host line still; red progress line runs across"),
                 (out0, seconds, "Bars wipe out to the right; overlay ends fully transparent")]
        return Element("intro", "intro", "Intro", seconds, draw, opaque=True, hold=min(3.0, out0 - 0.3),
                       plates=plates, texts=[self.rect(("panel", "text")), self.rect(("white", "text"))],
                       name_rect=self.rect(("panel", "text")), story=story,
                       cids=["lead", "panel", "white", "ep" if has_ep else None, "progress"],
                       lines=[self.text["show"], self.f["subtitle"].text,
                              self.f["ep"].text if has_ep else None])

    def outro(self) -> Element:
        L = self.L
        seconds = float(self.opt.get("outro_seconds", 5))
        has_tag = "outro_label" in self.f
        order = (["outro_tag"] if has_tag else []) + ["outro_panel", "lead", "outro_white"]
        starts = {name: T0 + n * self.gap for n, name in enumerate(order)}
        last = len(order) - 1
        out0 = exit_start(seconds, self.out + last * self.out_gap)
        built = max(starts.values()) + self.push + self.text_delay
        prog = self.progress_rect
        idx = order.index

        def draw(frame, t):
            if has_tag:
                self.bar_in(frame, "outro_tag", self.outro_tag, t, starts["outro_tag"], out0, out_index=0)
            self.bar_in(frame, "outro_panel", L["panel"], t, starts["outro_panel"], out0, out_index=idx("outro_panel"))
            self.strip(frame, "lead", L["lead"], t, starts["lead"], self.M["lead_ms"] / 1000, out0, idx("lead"))
            self.bar_in(frame, "outro_white", L["whitebar"], t, starts["outro_white"], out0,
                        out_index=idx("outro_white"))
            self.strip(frame, "progress", prog, t, built, out0 - built, out0, last)

        plates = [(("outro_panel",), self.pal["white"]), (("outro_white",), self.pal["ink"])]
        if has_tag:
            plates.append((("outro_tag",), self.pal["on_accent"]))
        story = [(0.0, built, "Tag, panel, lead bar and white bar push in"),
                 (built, out0, "Hold: closing line, show name and handle; progress line runs"),
                 (out0, seconds, "Bars wipe out to the right")]
        return Element("outro", "outro", "Outro", seconds, draw, opaque=True, hold=min(3.0, out0 - 0.3),
                       plates=plates, texts=[self.rect(("outro_panel", "text")), self.rect(("outro_white", "text"))],
                       story=story, cids=["outro_tag" if has_tag else None, "outro_panel", "lead", "outro_white",
                                          "progress"],
                       lines=[self.text["outro_label"], self.text["outro_main"], self.text["outro_small"]])

    def lower_third(self, p) -> Element:
        i = p["index"]
        g = self.lt[i]
        seconds = float(self.opt.get("lt_seconds", 6.0))
        parts = [("lt%d_tag" % i, g["tag"]), ("lt%d_name" % i, g["name"])]
        if g["title"]:
            parts.append(("lt%d_title" % i, g["title"]))
        starts = [T0 + n * self.gap for n in range(len(parts))]
        out0 = exit_start(seconds, self.out + (len(parts) - 1) * self.out_gap)
        built = starts[-1] + self.push + self.text_delay

        def draw(frame, t):
            for n, (cid, rect) in enumerate(parts):
                self.bar_in(frame, cid, rect, t, starts[n], out0, out_index=n)
            self.strip(frame, "lt%d_bar" % i, g["bar"], t, built, out0 - built, out0, len(parts) - 1)

        plates = [(("lt%d_tag" % i,), self.pal["on_accent"]), (("lt%d_name" % i,), self.pal["white"])]
        if g["title"]:
            plates.append((("lt%d_title" % i,), self.pal["ink"]))
        story = [(0.0, built, "Tag, name bar and title bar push in from the left, 80 ms apart"),
                 (built, out0, "Hold; thin red line runs under the bars"),
                 (out0, seconds, "Bars wipe out to the right")]
        box = base.union(*[(r[0], r[1], r[0] + r[2], r[1] + r[3]) for _, r in parts])
        return Element("lower-third-%02d" % i, "lower-third", "%s %s" % (p["label"], p["name"]), seconds, draw,
                       hold=min(2.5, out0 - 0.3), plates=plates, texts=[box], png_default=True, story=story,
                       cids=[cid for cid, _ in parts] + ["lt%d_bar" % i],
                       lines=[p["label"], p["name"], p["roman"], p["title"]])

    def chapter(self, c) -> list[Element]:
        n = c["n"]
        g = self.chap[n]
        seconds = 3.0
        sweep = self.M["sweep_ms"] / 1000
        ease = motion.bezier(0.65, 0, 0.35, 1)
        out0 = exit_start(seconds, self.out + self.out_gap)

        def draw_full(frame, t):
            k = ease(motion.progress(t, T0, sweep))
            front = -self.W + 2 * self.W * k
            if k > 0:
                reveal = (-1e4, -1e4, front, 1e5)
                ko = self.ease_out(motion.progress(t, out0, self.out))
                if ko < 1:
                    clip = (self.W * ko, -1e4, reveal[2], 1e5)
                    self.put(frame, ("ch%d_bar" % n, "plate"), clip=clip)
                    kt = self.ease_in(motion.progress(t, T0 + sweep * 0.6, self.push))
                    self.put(frame, ("ch%d_bar" % n, "text"), -self.shift * (1 - kt), alpha=kt, clip=clip)
                self.bar_in(frame, "ch%d_block" % n, g["block"], t, T0 + sweep * 0.5, out0, out_index=1)
                self.strip(frame, "ch%d_line" % n, g["line"], t, 0.6, out0 - 0.6, out0, 1)
                if k < 1:
                    self.put(frame, ("sweep", "all"), front)

        def draw_corner(frame, t):
            self.bar_in(frame, "ck%d_block" % n, g["kblock"], t, T0, out0, out_index=0)
            self.bar_in(frame, "ck%d_bar" % n, g["kbar"], t, T0 + self.gap, out0, out_index=1)
            self.strip(frame, "ck%d_line" % n, g["kline"], t, 0.6, out0 - 0.6, out0, 1)

        story = [(0.0, 0.6, "A blue bar sweeps across and reveals the chapter bar; number block pushes in"),
                 (0.6, out0, "Hold on the chapter number and title"),
                 (out0, seconds, "Bars wipe out to the right")]
        full = Element("chapter-%02d" % n, "chapter", "%s %s" % (c["label"], c["title"]), seconds, draw_full,
                       opaque=True, overlay=False, hold=1.6, plates=[(("ch%d_bar" % n,), self.pal["white"]),
                                                                     (("ch%d_block" % n,), self.pal["on_accent"])],
                       texts=[self.rect(("ch%d_bar" % n, "text"))], story=story,
                       cids=["sweep", "ch%d_bar" % n, "ch%d_block" % n, "ch%d_line" % n],
                       lines=["%02d" % n, c["title"]])
        kb = g["kblock"]
        kr = g["kbar"]
        corner = Element("chapter-%02d-corner" % n, "chapter-corner", "%s (corner)" % c["title"], seconds, draw_corner,
                         hold=1.6, plates=[(("ck%d_block" % n,), self.pal["on_accent"]),
                                           (("ck%d_bar" % n,), self.pal["white"])],
                         texts=[(kb[0], kb[1], kr[0] + kr[2], kr[1] + kr[3])],
                         story=[(0.0, 0.6, "Number block and title bar push in"), (0.6, out0, "Hold"),
                                (out0, seconds, "Wipe out to the right")],
                         cids=["ck%d_block" % n, "ck%d_bar" % n, "ck%d_line" % n], lines=["%02d" % n, c["title"]])
        return [full, corner]

    def bug(self) -> Element:
        seconds = 10.0
        x, y, w, h = self.bug_rect
        out0 = exit_start(seconds, 0.4)

        def draw(frame, t):
            k = self.ease_in(motion.progress(t, T0, 0.6 - T0))
            if k <= 0:
                return
            ko = self.ease_out(motion.progress(t, out0, 0.4))
            if ko >= 1:
                return
            span = (self.W - x + M) if self.bug_right else (x + w + M)
            dx = span * (1 - k) * (1 if self.bug_right else -1)
            self.put(frame, ("bug", "all"), dx, alpha=1 - ko)

        return Element("bug", "bug", "Corner bug", seconds, draw, hold=5.0, plates=[(("bug",), self.pal["white"])],
                       texts=[(x, y, x + w, y + h)], still=True,
                       story=[(0.0, 0.6, "Bug pushes in from the edge"), (0.6, out0, "Still (loopable)"),
                              (out0, seconds, "Fades out")], cids=["bug"], lines=[self.text["show"]])
