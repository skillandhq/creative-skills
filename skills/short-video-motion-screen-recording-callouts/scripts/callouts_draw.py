"""HTML for every output frame, the step cards and the recap, one class per preset.

render.py captures these pages with a headless browser; colours and sizes come from assets/styles/*.json.
"""
from __future__ import annotations

import html
import math
import sys

sys.dont_write_bytecode = True
import callouts_plan as P  # noqa: E402

FPS = P.FPS
STR = {
    "steps": {"en": "STEPS", "zh": "步骤", "ja": "手順", "ko": "단계"},
    "procedure": {"en": "PROCEDURE", "zh": "操作步骤", "ja": "手順", "ko": "절차"},
    "how": {"en": "Steps", "zh": "操作步骤", "ja": "手順", "ko": "단계"},
    "recap": {"en": "What you did", "zh": "完成的步骤", "ja": "今回の手順", "ko": "완료한 단계"},
    "agenda": {"en": "In this video", "zh": "本视频的步骤", "ja": "この動画の手順", "ko": "이 영상의 단계"},
    "step": {"en": "STEP", "zh": "步骤", "ja": "手順", "ko": "단계"},
    "of": {"en": "OF", "zh": "/", "ja": "/", "ko": "/"},
    "tip": {"en": "Tip", "zh": "提示", "ja": "ヒント", "ko": "팁"},
    "product": {"en": "PRODUCT", "zh": "产品", "ja": "製品", "ko": "제품"},
    "guide": {"en": "GUIDE", "zh": "指南", "ja": "ガイド", "ko": "가이드"},
    "detail": {"en": "DETAIL", "zh": "局部", "ja": "詳細", "ko": "상세"},
    "click": {"en": "Click", "zh": "点击", "ja": "クリック", "ko": "클릭"},
    "type": {"en": "Type", "zh": "输入", "ja": "入力", "ko": "입력"},
    "shortcut": {"en": "Press", "zh": "按键", "ja": "キー", "ko": "키"},
    "drag": {"en": "Drag", "zh": "拖动", "ja": "ドラッグ", "ko": "드래그"},
    "scroll": {"en": "Scroll", "zh": "滚动", "ja": "スクロール", "ko": "스크롤"},
}
CHECK = [(0.24, 0.53), (0.43, 0.72), (0.78, 0.31)]


def esc(text) -> str:
    # keep separators such as "·" and "—" on the line of the word before them
    text = str(text).replace(" · ", "\u00a0· ").replace(" — ", "\u00a0— ").replace(" – ", "\u00a0– ")
    return html.escape(text, quote=True)


def r(v) -> str:
    return f"{v:.1f}"


def box(x, y, w, h) -> str:
    return f"left:{r(x)}px;top:{r(y)}px;width:{r(w)}px;height:{r(h)}px"


def check_svg(x, y, size, color, p, width=3.0) -> str:
    if p <= 0:
        return ""
    pts = [(x + a * size, y + b * size) for a, b in CHECK]
    length = P.poly_len(pts)
    return (f'<path d="{P.poly_d(pts)}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" '
            f'stroke-linejoin="round" stroke-dasharray="{r(length)}" stroke-dashoffset="{r(length * (1 - p))}"/>')


def drawn(pts, color, width, p, extra="") -> str:
    if p <= 0 or len(pts) < 2:
        return ""
    length = P.poly_len(pts)
    return (f'<path d="{P.poly_d(pts)}" fill="none" stroke="{color}" stroke-width="{r(width)}" stroke-linecap="round" '
            f'stroke-linejoin="round" stroke-dasharray="{r(length + 1)}" stroke-dashoffset="{r((length + 1) * (1 - p))}" {extra}/>')


def text_lines(text: str, width: float, size: float, em: float) -> int:
    """Rough line count for wrapped text: Latin glyphs average `em` of the size, CJK glyphs a full em."""
    wide = sum(1 for ch in text if ord(ch) >= 0x2E80)
    length = (len(text) - wide) * em * size + wide * size
    return max(1, math.ceil(length * 1.12 / max(1.0, width)))


def fit_font(text: str, width: float, height: float, size: int, smallest: int, line_height: float, em: float) -> int:
    """Largest size from `size` down to `smallest` whose wrapped lines fit the box (checked again in the browser)."""
    for sz in range(int(size), int(smallest) - 1, -1):
        if text_lines(text, width, sz, em) * sz * line_height <= height:
            return sz
    return int(smallest)


def mmss(t) -> str:
    t = max(0, int(round(t)))
    return f"{t // 60}:{t % 60:02d}"


def crop_aspect(target, aspect, rec, min_w, pad=1.1):
    """Recording rectangle with the given aspect around the target, at least min_w wide, inside the recording."""
    x, y, w, h = target
    cw = max(min_w, w * (1 + 2 * pad), h * (1 + 2 * pad) * aspect)
    ch = cw / aspect
    if ch > rec["height"]:
        ch = rec["height"]
        cw = ch * aspect
    if cw > rec["width"]:
        cw = rec["width"]
        ch = cw / aspect
    cx, cy = x + w / 2, y + h / 2
    vx = max(0.0, min(rec["width"] - cw, cx - cw / 2))
    vy = max(0.0, min(rec["height"] - ch, cy - ch / 2))
    return (vx, vy, cw, ch)


class Scene:
    """Shared state for one canvas. Subclasses draw the preset."""

    smooth = True

    def __init__(self, ctx: dict, canvas: str):
        self.ctx = ctx
        self.canvas = canvas
        self.W, self.H = P.CANVASES[canvas]
        self.style = ctx["style"]
        self.choice = ctx["choices"][canvas]
        self.variant = self.choice["variant"]
        self.pal = ctx["palette"][canvas]
        self.rec = ctx["rec"]
        self.lang = ctx["brief"]["lang"]
        self.steps = [dict(s) for s in ctx["steps"]]
        self.motion = self.style["motion"]
        self.curve = P.bezier(*self.motion["curve"])
        self.enter_curve = P.bezier(*self.motion["enter_curve"])
        self.exit_curve = P.bezier(*self.motion["exit_curve"])
        self.type = self.style["type"][canvas]
        self.cues = ctx["cues"][canvas]
        self.burn = ctx["brief"]["captions"]["burn"]
        self.intro = self.style["agenda_seconds"] if self.choice["agenda"] else 0.0
        self.outro = self.style["recap_seconds"] if self.choice["recap_on"] else 0.0
        self.duration = self.rec["duration"]
        self.total = int(round((self.intro + self.duration + self.outro) * FPS))
        self.n = len(self.steps)
        self.uid = 0
        self.overview_mode = False
        self.layout()
        self.plan = P.plan_camera(self.steps, self.rec, {"win": self.win, "focus": self.focus}, self.motion, self.smooth)
        self.after_plan()

    # ---- hooks
    def layout(self):
        raise NotImplementedError

    def after_plan(self):
        pass

    def s(self, key):
        return STR[key].get(self.lang, STR[key]["en"])

    # ---- timing
    def current(self, t):
        cur = -1
        for i, s in enumerate(self.steps):
            if t >= s["focus_t0"]:
                cur = i
        return cur

    def done_p(self, i, t, dur=None):
        s = self.steps[i]
        return P.progress(t, round(s["t_result"] * FPS) / FPS, dur if dur is not None else self.motion["tick_draw"])

    def click_p(self, i, t, dur):
        s = self.steps[i]
        t0 = math.ceil(s["t_click"] * FPS - 1e-6) / FPS
        if t < t0:
            return -1.0
        return (t - t0) / dur

    def view(self, t):
        return P.view_at(self.plan, t, self.curve)

    def out(self, rect, view, win=None):
        return P.to_out(rect, view, win or self.win)

    def spot_rect(self, t):
        """Target highlighted at time t (recording px), moving with the focus curve between steps."""
        i = self.current(t)
        if i < 0:
            return None, -1
        s = self.steps[i]
        if i > 0 and s["focus_t1"] > s["focus_t0"] and t < s["focus_t1"]:
            p = P.progress(t, s["focus_t0"], s["focus_t1"] - s["focus_t0"], self.curve)
            return P.lerp_rect(self.steps[i - 1]["target"], s["target"], p), i
        return s["target"], i

    def spot_alpha(self, t):
        if not self.steps:
            return 0.0
        first = self.steps[0]["focus_t0"]
        end = self.steps[-1]["t_result"] + 0.6
        if t < first:
            return 0.0
        a = P.progress(t, first, self.motion["enter"], self.enter_curve)
        if t >= end:
            a *= 1 - P.progress(t, end, self.motion["exit"], self.exit_curve)
        return a

    def cue_at(self, t):
        for c in self.cues:
            if c["start"] <= t < c["end"]:
                return c
        return None

    # ---- frame pieces
    def window(self, uri, view, win=None, radius=0, bg=None) -> str:
        win = win or self.win
        s = win[2] / view[2]
        img = box(-view[0] * s, -view[1] * s, self.rec["width"] * s, self.rec["height"] * s)
        rad = f"border-radius:{radius}px;" if radius else ""
        return (f'<div class="win" style="{box(*win)};{rad}background:{bg or "transparent"}">'
                f'<img src="{uri}" style="{img}"></div>')

    def keycaps(self, i, t, view, color_bg, color_fg, border, font) -> str:
        s = self.steps[i]
        if s["kind"] != "shortcut" or not s["keys"]:
            return ""
        t0 = math.ceil(s["t_click"] * FPS - 1e-6) / FPS
        hold = self.motion["keycap_hold"]
        if t < t0 or t > t0 + 0.24 + hold + 0.24:
            return ""
        a = P.progress(t, t0, 0.24, self.enter_curve)
        if t > t0 + 0.24 + hold:
            a = 1 - P.progress(t, t0 + 0.24 + hold, 0.24, self.exit_curve)
        tb = self.out(s["target"], view)
        size = self.type["keycap"]
        hgt = 44 if self.canvas == "16x9" else 52
        y = tb[1] + tb[3] + 18
        if y + hgt > self.win[1] + self.win[3] - 10:
            y = tb[1] - hgt - 18
        caps = "".join(f'<span style="display:inline-block;height:{hgt}px;line-height:{hgt - 2}px;padding:0 16px;margin:0 4px;'
                       f'border-radius:10px;background:{color_bg};color:{color_fg};border:1px solid {border};'
                       f'font:600 {size}px {font}">{esc(k)}</span>' for k in s["keys"])
        return (f'<div style="position:absolute;left:{r(tb[0] + tb[2] / 2)}px;top:{r(y + (1 - a) * 10)}px;'
                f'transform:translateX(-50%);white-space:nowrap;opacity:{a:.3f}">{caps}</div>')

    def caret(self, i, t, view, color) -> str:
        s = self.steps[i]
        if s["kind"] != "type" or not (s["t_click"] <= t < s["t_result"]):
            return ""
        if int((t - s["t_click"]) / self.motion["caret_blink"]) % 2:
            return ""
        tb = self.out(s["target"], view)
        hh = 24 if self.canvas == "16x9" else 28
        return f'<div style="position:absolute;{box(tb[0] + tb[2] + 10, tb[1] + tb[3] / 2 - hh / 2, 3, hh)};background:{color}"></div>'

    def drag(self, i, t, view, color) -> str:
        s = self.steps[i]
        if s["kind"] != "drag" or not s.get("from") or t < s["t_click"] or t > s["t_result"] + 0.6:
            return ""
        a = self.out(s["from"], view)
        b = self.out(s["target"], view)
        p = P.progress(t, s["t_click"], max(0.2, s["t_result"] - s["t_click"]))
        x0, y0 = a[0] + a[2] / 2, a[1] + a[3] / 2
        x1, y1 = b[0] + b[2] / 2, b[1] + b[3] / 2
        xe, ye = P.lerp(x0, x1, p), P.lerp(y0, y1, p)
        self.uid += 1
        wx, wy, ww, wh = self.win
        return (f'<svg class="ov" width="{self.W}" height="{self.H}"><clipPath id="dc{self.uid}"><rect x="{r(wx)}" y="{r(wy)}" '
                f'width="{r(ww)}" height="{r(wh)}"/></clipPath><g clip-path="url(#dc{self.uid})">'
                f'<line x1="{r(x0)}" y1="{r(y0)}" x2="{r(xe)}" y2="{r(ye)}" '
                f'stroke="{color}" stroke-width="3" stroke-dasharray="10 8" stroke-linecap="round"/>'
                f'<circle cx="{r(x0)}" cy="{r(y0)}" r="6" fill="{color}"/></g></svg>')

    def captions_html(self, t, rect, cls) -> str:
        if not self.burn:
            return ""
        c = self.cue_at(t)
        if not c:
            return ""
        lines = "<br>".join(esc(line) for line in c["lines"])
        return f'<div class="cap-wrap" style="{box(*rect)}"><span class="{cls}">{lines}</span></div>'

    # ---- whole frames
    def frame(self, n: int, uri_for) -> str:
        t_out = n / FPS
        t = t_out - self.intro
        if t < 0:
            return self.agenda_frame(t_out, uri_for(0.0))
        if t >= self.duration:
            return self.recap_frame(t - self.duration, uri_for(self.duration - 1 / FPS), uri_for)
        return self.draw(t, uri_for(t))

    def draw(self, t, uri) -> str:
        raise NotImplementedError

    def agenda_frame(self, t_out, uri) -> str:
        return self.list_card(uri, t_out, self.intro, agenda=True, uri_for=None)

    def recap_frame(self, t, uri, uri_for) -> str:
        return self.list_card(uri, t, self.outro, agenda=False, uri_for=uri_for)

    def card_time(self, i) -> float:
        """Frame for a step's card: the result for typing, shortcuts and dragging, just before the click otherwise."""
        s = self.steps[i]
        if s["kind"] in ("type", "shortcut", "drag"):
            return min(s["t_result"] + 0.15, s["t_end"] - 0.05)
        return max(0.0, s["t_click"] - 0.1)

    def thumb(self, i, rect, uri_for, radius=12) -> str:
        s = self.steps[i]
        aspect = rect[2] / rect[3]
        view = crop_aspect(s["target"], aspect, self.rec, rect[2] / P.MAX_RATIO)
        uri = uri_for(self.card_time(i))
        sc = rect[2] / view[2]
        img = box(-view[0] * sc, -view[1] * sc, self.rec["width"] * sc, self.rec["height"] * sc)
        return (f'<div class="win" style="{box(*rect)};border-radius:{radius}px"><img src="{uri}" style="{img}"></div>')

    def list_card(self, uri, t, length, agenda, uri_for) -> str:
        raise NotImplementedError

    def fade(self, t, length):
        a = P.progress(t, 0, self.motion["enter"], self.enter_curve)
        if length and t > length - self.motion["exit"]:
            a *= 1 - P.progress(t, length - self.motion["exit"], self.motion["exit"], self.exit_curve)
        return a

    def recap_style(self):
        return self.choice["recap"]


# =============================================================== P1 Studio Spotlight

class Spotlight(Scene):
    smooth = True

    def layout(self):
        L = self.style["layout"][self.canvas]
        self.L = L
        if self.canvas == "16x9":
            self.win = tuple(L["win"])
            if self.variant == "A":
                self.side = self.choice["side_pref"]
                self.focus = tuple(L["focus_left_rail"] if self.side == "left" else L["focus_right_rail"])
            else:
                self.focus = tuple(L["focus_free"])
        else:
            self.win = tuple(L["c_win"] if self.variant == "C" else L["win"])
            self.focus = (self.win[0] + 72, self.win[1] + 40, self.win[2] - 144, self.win[3] - 80)

    def rail_rect(self, side=None):
        R = self.L["rail"]
        x = R["x_left"] if (side or self.side) == "left" else R["x_right"]
        rows = min(self.n, R["visible"])
        return (x, R["y"], R["w"], R["head"] + rows * R["row"] + R["foot"])

    def after_plan(self):
        if self.canvas == "16x9" and self.variant == "A":
            # Choose the rail side that covers fewer targets; the seed breaks a tie.
            def conflicts(side):
                focus = tuple(self.L["focus_left_rail"] if side == "left" else self.L["focus_right_rail"])
                steps = [dict(s) for s in self.ctx["steps"]]
                plan = P.plan_camera(steps, self.rec, {"win": self.win, "focus": focus}, self.motion, True)
                rail = self.rail_rect(side)
                hits = 0
                for s in steps:
                    view = P.view_at(plan, s["t_click"], self.curve)
                    if P.inter_area(P.to_out(s["target"], view, self.win), rail) > 0:
                        hits += 1
                return hits, steps, plan, focus

            options = {side: conflicts(side) for side in ("left", "right")}
            best = min(("left", "right"), key=lambda sd: (options[sd][0], sd != self.choice["side_pref"]))
            self.side = best
            self.rail_hits, self.steps, self.plan, self.focus = options[best]
            rail = self.rail_rect()
            for s in self.steps:
                view = P.view_at(self.plan, s["t_click"], self.curve)
                s["fold"] = P.inter_area(P.to_out(s["target"], view, self.win), rail) > 0
        if self.variant == "C" or not self.plan["can_zoom"]:
            self.mag_size = self.L["magnifier"]["size"] if self.canvas == "16x9" else None

    def css(self):
        p = self.pal
        return (f".cv{{background:{p['canvas']}}}.card{{position:absolute;background:{P.rgba(p['card'], 0.88)};"
                f"border:1px solid {p['line']};border-radius:20px;box-shadow:0 24px 48px rgba(0,0,0,.35);"
                "backdrop-filter:blur(16px)}"
                f".t{{color:{p['text']}}}.m{{color:{p['muted']}}}.a{{color:{p['accent']}}}"
                ".cap-wrap{position:absolute;display:flex;align-items:center;justify-content:center;text-align:center}"
                f".cap{{background:{P.rgba(p['card'], 0.88)};color:{p['text']};font:{self.style['weights']['caption']} "
                f"{self.type['caption']}px/1.16 var(--f-text);padding:6px 22px;border-radius:14px;"
                "-webkit-box-decoration-break:clone;box-decoration-break:clone}")

    def ring_svg(self, rect, alpha, uid, clip=None):
        p, d = self.pal, self.style["dim"]
        x, y, w, h = P.expand(rect, d["pad"])
        clip = clip or self.win
        return (f'<svg class="ov" width="{self.W}" height="{self.H}"><defs><filter id="fb{uid}" x="-20%" y="-20%" '
                f'width="140%" height="140%"><feGaussianBlur stdDeviation="{d["feather"] / 2}"/></filter>'
                f'<mask id="mk{uid}"><rect x="{r(clip[0])}" y="{r(clip[1])}" width="{r(clip[2])}" height="{r(clip[3])}" fill="white"/>'
                f'<rect x="{r(x)}" y="{r(y)}" width="{r(w)}" height="{r(h)}" rx="{d["radius"]}" fill="black" filter="url(#fb{uid})"/></mask></defs>'
                f'<rect x="{r(clip[0])}" y="{r(clip[1])}" width="{r(clip[2])}" height="{r(clip[3])}" fill="{P.rgba(p["canvas"], d["alpha"])}" '
                f'mask="url(#mk{uid})" opacity="{alpha:.3f}"/>'
                f'<rect x="{r(x - 4.5)}" y="{r(y - 4.5)}" width="{r(w + 9)}" height="{r(h + 9)}" rx="{d["radius"] + 4.5}" fill="none" '
                f'stroke="{P.rgba(p["accent"], d["halo_alpha"])}" stroke-width="{d["halo"]}" opacity="{alpha:.3f}"/>'
                f'<rect x="{r(x)}" y="{r(y)}" width="{r(w)}" height="{r(h)}" rx="{d["radius"]}" fill="none" stroke="{p["accent"]}" '
                f'stroke-width="{d["ring"]}" opacity="{alpha:.3f}"/></svg>')

    def click_ring(self, i, t, view):
        p = self.click_p(i, t, self.motion["click_ring"])
        if not 0 <= p <= 1:
            return ""
        tb = self.out(self.steps[i]["target"], view)
        cx, cy = tb[0] + tb[2] / 2, tb[1] + tb[3] / 2
        rad = self.motion["ring_size"] / 2 * p
        return (f'<svg class="ov" width="{self.W}" height="{self.H}"><circle cx="{r(cx)}" cy="{r(cy)}" r="{r(max(1, rad))}" '
                f'fill="none" stroke="{self.pal["accent"]}" stroke-width="3" opacity="{0.9 * (1 - p):.3f}"/></svg>')

    def leader_label(self, i, t, view):
        if self.choice["marks"] != "ring-leader":
            return ""
        s = self.steps[i]
        if t < s["focus_t1"]:
            return ""
        nxt = self.steps[i + 1]["focus_t0"] if i + 1 < self.n else s["t_result"] + 0.6
        a = P.progress(t, s["focus_t1"], self.motion["enter"], self.enter_curve)
        if t > nxt:
            a *= 1 - P.progress(t, nxt, self.motion["exit"], self.exit_curve)
        if a <= 0:
            return ""
        tb = self.out(s["target"], view)
        label = s["label"] or self.s(s["kind"])
        x0, y0 = tb[0] + tb[2], tb[1]
        y1 = max(self.win[1] + 40, y0 - 48)
        size = self.type["label"]
        wide = sum(1 for ch in label if ord(ch) >= 0x2E80)
        pill_w = (len(label) - wide) * 0.62 * size + wide * size + 34
        lo, hi = 12, self.W - 12
        right = x0 + 170 < self.focus[0] + self.focus[2] and x0 + 64 + pill_w <= hi
        sx = tb[0] + tb[2] if right else tb[0]
        if right:
            x1 = x0 + 64
        elif tb[0] - 64 - pill_w >= lo:
            x1 = tb[0] - 64
        else:
            # a wide target near both edges: the pill sits above it, inside the canvas
            right = True
            x1 = max(lo, min(tb[0] + 24, hi - pill_w))
            sx = min(max(x1 + pill_w / 2, tb[0]), tb[0] + tb[2])
        pill = (f'<div style="position:absolute;left:{r(x1)}px;top:{r(y1 - 22)}px;height:44px;line-height:44px;padding:0 16px;'
                f'border-radius:22px;background:{P.rgba(self.pal["card"], 0.92)};border:1px solid {self.pal["line"]};'
                f'color:{self.pal["text"]};font:600 {size}px var(--f-text);white-space:nowrap;opacity:{a:.3f};'
                f'{"" if right else "transform:translateX(-100%)"}">{esc(label)}</div>')
        return (f'<svg class="ov" width="{self.W}" height="{self.H}" opacity="{a:.3f}"><line x1="{r(sx)}" y1="{r(y0)}" '
                f'x2="{r(x1)}" y2="{r(y1)}" stroke="{self.pal["accent"]}" stroke-width="2"/>'
                f'<circle cx="{r(sx)}" cy="{r(y0)}" r="5" fill="{self.pal["accent"]}"/></svg>' + pill)

    def dot(self, cx, cy, state, p_tick, size=32):
        pa = self.pal
        rad = size / 2
        if state == "done":
            scale = 0.6 + 0.4 * min(1.0, p_tick / 0.55 if p_tick < 1 else 1)
            body = (f'<circle cx="{r(cx)}" cy="{r(cy)}" r="{r(rad * scale)}" fill="{pa["accent"]}"/>'
                    + check_svg(cx - rad * 0.8, cy - rad * 0.8, size * 0.8, pa["card"], P.progress(p_tick, 0.25, 0.75), 3))
            return body
        if state == "current":
            return f'<circle cx="{r(cx)}" cy="{r(cy)}" r="{r(rad - 1.5)}" fill="none" stroke="{pa["accent"]}" stroke-width="3"/>'
        return f'<circle cx="{r(cx)}" cy="{r(cy)}" r="{r(rad - 1)}" fill="none" stroke="{pa["line"]}" stroke-width="2"/>'

    def states(self, t):
        cur = self.current(t)
        out = []
        for i, s in enumerate(self.steps):
            tick_t = round(s["t_result"] * FPS) / FPS
            if t >= tick_t:
                out.append(("done", (t - tick_t) / (self.motion["tick_dot"] + self.motion["tick_draw"])))
            elif i == cur:
                out.append(("current", 0.0))
            else:
                out.append(("todo", 0.0))
        return out, cur

    def rail(self, t):
        R = self.L["rail"]
        x0, y0, w, h = self.rail_rect()
        states, cur = self.states(t)
        pa = self.pal
        size = self.type["step"]
        rows = []
        vis = min(self.n, R["visible"])
        scroll = 0
        if self.n > vis and cur >= 0:
            scroll = max(0, min(self.n - vis, cur - vis + 2))
        svg = []
        for i, s in enumerate(self.steps):
            k = i - scroll
            if not 0 <= k < vis:
                continue
            top = y0 + R["head"] + k * R["row"]
            state, pt = states[i]
            fade = P.progress(t, round(s["t_result"] * FPS) / FPS, self.motion["row_fade"]) if state == "done" else 0
            color = pa["muted"] if fade >= 1 else pa["text"]
            opacity = 1 - 0.0 * fade
            detail = ""
            if i == cur and s["detail"]:
                detail = (f'<div class="fit" data-id="rail-detail-{i + 1}" style="font:500 {self.type["detail"]}px/1.3 var(--f-text);'
                          f'color:{pa["muted"]};white-space:nowrap;overflow:hidden">{esc(s["detail"])}</div>')
            weight = 600 if i != cur else 700
            rows.append(f'<div class="fit" data-id="rail-{i + 1}" style="position:absolute;{box(x0 + 84, top + 8, w - 108, R["row"] - 16)};'
                        f'display:flex;flex-direction:column;justify-content:center;overflow:hidden;color:{color};'
                        f'opacity:{opacity:.3f};transition:none"><div style="font:{weight} {size}px/1.22 var(--f-display)">'
                        f'{esc(s["title"])}</div>{detail}</div>')
            svg.append(self.dot(x0 + 48, top + R["row"] / 2, state, pt))
        # current-step bar slides with the camera curve
        bar = ""
        if cur >= 0:
            s = self.steps[cur]
            k = cur - scroll
            prev_k = (cur - 1 - scroll) if cur > 0 else k
            p = P.progress(t, s["focus_t0"], max(1e-6, s["focus_t1"] - s["focus_t0"]), self.curve) if s["focus_t1"] > s["focus_t0"] else 1
            kk = P.lerp(prev_k, k, p)
            by = y0 + R["head"] + kk * R["row"] + 12
            bar = f'<div style="position:absolute;{box(x0, by, 4, R["row"] - 24)};background:{pa["accent"]};border-radius:2px"></div>'
        done = sum(1 for st, _ in states if st == "done")
        prog_from = done - 1 if done else 0
        last_tick = max([round(s["t_result"] * FPS) / FPS for s in self.steps if t >= round(s["t_result"] * FPS) / FPS] or [0])
        pg = P.progress(t, last_tick, self.motion["progress"], self.curve) if done else 0
        frac = (prog_from + pg) / self.n if done else 0
        bw = w - 64
        foot_y = y0 + R["head"] + vis * R["row"] + 10
        counter = f"{max(cur + 1, done, 0)}/{self.n}" if cur >= 0 else f"0/{self.n}"
        head = (f'<div style="position:absolute;left:{x0 + 32}px;top:{y0 + 22}px;font:600 {self.type["label"]}px var(--f-text);'
                f'letter-spacing:.08em;color:{pa["muted"]}">{esc(self.s("steps"))}</div>'
                f'<div style="position:absolute;left:{x0 + w - 32}px;top:{y0 + 22}px;transform:translateX(-100%);'
                f'font:600 {self.type["label"]}px var(--f-text);font-variant-numeric:tabular-nums;color:{pa["text"]}">{counter}</div>')
        foot = (f'<div style="position:absolute;{box(x0 + 32, foot_y, bw, 4)};background:{pa["line"]};border-radius:2px"></div>'
                f'<div style="position:absolute;{box(x0 + 32, foot_y, bw * frac, 4)};background:{pa["accent"]};border-radius:2px"></div>')
        return (f'<div class="card" style="{box(x0, y0, w, h)}"></div>{head}' + "".join(rows) + bar
                + f'<svg class="ov" width="{self.W}" height="{self.H}">{"".join(svg)}</svg>' + foot)

    def pill(self, t, x=None, y=None, align_right=False):
        states, cur = self.states(t)
        if cur < 0:
            cur = 0
        s = self.steps[cur]
        pa = self.pal
        state, pt = states[cur]
        size = 24 if self.canvas == "16x9" else 26
        R = self.L.get("rail", {"x_left": 96})
        x = R["x_left"] if x is None else x
        y = self.L.get("pill", {"y": 54})["y"] if y is None else y
        dot = (f'<svg width="32" height="32" style="vertical-align:-9px;margin-right:12px">'
               f'{self.dot(16, 16, state, pt, 26).replace(chr(10), "")}</svg>')
        tr = "transform:translateX(-100%);" if align_right else ""
        return (f'<div class="fit" data-id="pill" style="position:absolute;left:{r(x)}px;top:{r(y)}px;height:64px;line-height:62px;'
                f'padding:0 26px 0 18px;border-radius:32px;background:{P.rgba(pa["card"], 0.88)};border:1px solid {pa["line"]};'
                f'box-shadow:0 12px 30px rgba(0,0,0,.3);white-space:nowrap;{tr}color:{pa["text"]};font:600 {size}px var(--f-text);'
                f'max-width:900px;overflow:hidden">{dot}<span style="font-variant-numeric:tabular-nums">{cur + 1}/{self.n}</span>'
                f' · {esc(s["title"])}</div>')

    def chip(self, t, view):
        cur = self.current(t)
        if cur < 0:
            return ""
        s = self.steps[cur]
        if t < s["focus_t1"] - 0.001:
            if cur == 0:
                return ""
        nxt = self.steps[cur + 1]["focus_t0"] if cur + 1 < self.n else s["t_result"] + 0.6
        a = P.progress(t, s["focus_t1"], self.motion["enter"], self.enter_curve)
        if cur + 1 >= self.n and t > nxt:
            a *= 1 - P.progress(t, nxt, self.motion["exit"], self.exit_curve)
        if a <= 0:
            return ""
        states, _ = self.states(t)
        state, pt = states[cur]
        pa = self.pal
        tb = self.out(s["target"], view)
        text = f"{cur + 1}/{self.n} · {s['title']}"
        est = len(text) * self.type["label"] * 0.56 + 96
        cx = max(self.win[0] + 24 + est / 2, min(self.win[0] + self.win[2] - 24 - est / 2, tb[0] + tb[2] / 2))
        above = tb[1] - 16 - 56 - 12 > self.win[1] + 20
        y = tb[1] - 16 - 56 - 12 if above else tb[1] + tb[3] + 16 + 12
        tip_y = y + 56 if above else y - 12
        tri = (f'<svg class="ov" width="{self.W}" height="{self.H}" opacity="{a:.3f}"><path d="M{r(tb[0] + tb[2] / 2 - 12)} {r(tip_y if above else tip_y + 12)} '
               f'L{r(tb[0] + tb[2] / 2 + 12)} {r(tip_y if above else tip_y + 12)} L{r(tb[0] + tb[2] / 2)} {r(tip_y + 12 if above else tip_y)} Z" '
               f'fill="{P.rgba(pa["card"], 0.92)}"/></svg>')
        dot = f'<svg width="30" height="30" style="vertical-align:-8px;margin-right:10px">{self.dot(15, 15, state, pt, 24)}</svg>'
        return tri + (f'<div class="fit" data-id="chip-{cur + 1}" style="position:absolute;left:{r(cx)}px;top:{r(y + (1 - a) * 8)}px;'
                      f'transform:translateX(-50%);height:56px;line-height:54px;padding:0 22px 0 14px;border-radius:16px;'
                      f'background:{P.rgba(pa["card"], 0.92)};border:1px solid {pa["line"]};white-space:nowrap;opacity:{a:.3f};'
                      f'color:{pa["text"]};font:600 {self.type["label"]}px var(--f-text);max-width:1100px;overflow:hidden">'
                      f'{dot}<span style="font-variant-numeric:tabular-nums">{cur + 1}/{self.n}</span> · {esc(s["title"])}</div>')

    def magnifier(self, t, spot, uri, alpha):
        if spot is None or alpha <= 0:
            return ""
        pa = self.pal
        rec = self.rec
        r0 = self.plan["r0"]
        if self.canvas == "16x9":
            size = self.L["magnifier"]["size"]
            tb = self.out(spot, self.plan["wide"])
            cx, cy = tb[0] + tb[2] / 2, tb[1] + tb[3] / 2
            left = cx > self.W / 2
            top = cy > (self.H * 0.42)
            mx = 96 if left else self.W - 96 - size
            my = 140 if top else 360
            rect = (mx, my, size, size)
            rad = self.L["magnifier"]["radius"]
        else:
            rect = tuple(self.L["c_strip"])
            rad = 20
            tb = self.out(spot, self.plan["wide"])
        m = min(2 * r0, 2.25, 0.9 * min(rect[2] / spot[2], rect[3] / spot[3]))
        m = max(m, r0 * 1.25)
        vw, vh = rect[2] / m, rect[3] / m
        vx = spot[0] + spot[2] / 2 - vw / 2
        vy = spot[1] + spot[3] / 2 - vh / 2
        view = (vx, vy, vw, vh)
        inner = self.window(uri, view, rect, rad, pa["canvas"])
        # leader from the nearest target corner to the nearest magnifier corner
        corners = [(tb[0], tb[1]), (tb[0] + tb[2], tb[1]), (tb[0], tb[1] + tb[3]), (tb[0] + tb[2], tb[1] + tb[3])]
        mcorners = [(rect[0], rect[1]), (rect[0] + rect[2], rect[1]), (rect[0], rect[1] + rect[3]), (rect[0] + rect[2], rect[1] + rect[3])]
        a, b = min(((c, d) for c in corners for d in mcorners), key=lambda cd: math.dist(cd[0], cd[1]))
        line = (f'<svg class="ov" width="{self.W}" height="{self.H}" opacity="{alpha:.3f}"><line x1="{r(a[0])}" y1="{r(a[1])}" '
                f'x2="{r(b[0])}" y2="{r(b[1])}" stroke="{pa["accent"]}" stroke-width="2"/>'
                f'<rect x="{r(rect[0])}" y="{r(rect[1])}" width="{r(rect[2])}" height="{r(rect[3])}" rx="{rad}" fill="none" '
                f'stroke="{pa["accent"]}" stroke-width="3"/></svg>')
        return (f'<div style="position:absolute;left:0;top:0;width:{self.W}px;height:{self.H}px;opacity:{alpha:.3f}">'
                f'<div style="position:absolute;{box(*rect)};border-radius:{rad}px;box-shadow:0 24px 48px rgba(0,0,0,.45)"></div>'
                f'{inner}</div>{line}')

    def step_card_916(self, t, rect, compact=False):
        states, cur = self.states(t)
        pa = self.pal
        if cur < 0:
            cur = 0
        s = self.steps[cur]
        state, pt = states[cur]
        x, y, w, h = rect
        # the card follows the current-step indicator: it changes on the camera's first frame
        a = P.progress(t, s["focus_t0"], self.motion["enter"], self.enter_curve) if cur > 0 or t >= s["focus_t0"] else 1
        num_size = 48 if compact else self.type["number"]
        title = self.type["card_title"]
        num = (f'<svg width="{num_size + 8}" height="{num_size + 8}" style="position:absolute;left:{x + 28}px;top:{r(y + h / 2 - num_size / 2 - 4)}px">'
               f'{self.dot((num_size + 8) / 2, (num_size + 8) / 2, "done", pt, num_size) if state == "done" else ""}'
               f'</svg>')
        number_text = "" if state == "done" and pt > 0.3 else (
            f'<div style="position:absolute;left:{x + 28}px;top:{r(y + h / 2 - num_size / 2 - 4)}px;width:{num_size + 8}px;'
            f'text-align:center;font:700 {num_size}px/{num_size + 8}px var(--f-display);color:{pa["accent"]};'
            f'font-variant-numeric:tabular-nums">{cur + 1}</div>')
        detail = "" if compact or not s["detail"] else (
            f'<div style="font:500 {self.type["detail"]}px/1.3 var(--f-text);color:{pa["muted"]};margin-top:6px">{esc(s["detail"])}</div>')
        tx = x + 28 + num_size + 36
        body = (f'<div class="fit" data-id="card916-{cur + 1}" style="position:absolute;{box(tx, y + 14, x + w - tx - 28, h - 28)};'
                f'display:flex;flex-direction:column;justify-content:center;overflow:hidden;opacity:{a:.3f}">'
                f'<div style="font:700 {title}px/1.2 var(--f-display);color:{pa["text"]}">{esc(s["title"])}</div>{detail}</div>')
        return f'<div class="card" style="{box(*rect)}"></div>{num}{number_text}{body}'

    def dots_916(self, t, y):
        states, cur = self.states(t)
        pa = self.pal
        gap = 28
        widths = [28 if i == cur and st != "done" else 12 for i, (st, _) in enumerate(states)]
        total = sum(widths) + gap * (self.n - 1)
        x = self.W / 2 - total / 2
        out = []
        for i, (st, _) in enumerate(states):
            color = pa["accent"] if st in ("done", "current") else pa["line"]
            out.append(f'<div style="position:absolute;{box(x, y, widths[i], 12)};border-radius:6px;background:{color}"></div>')
            x += widths[i] + gap
        return "".join(out)

    def draw(self, t, uri):
        pa = self.pal
        view = self.view(t)
        spot, cur = self.spot_rect(t)
        alpha = self.spot_alpha(t)
        self.uid += 1
        parts = [f'<div class="cv" style="position:absolute;{box(0, 0, self.W, self.H)}"></div>',
                 self.window(uri, view, bg=pa["canvas"])]
        magnify = self.variant == "C"
        if spot is not None and alpha > 0:
            parts.append(self.ring_svg(self.out(spot, view), alpha, self.uid))
        if cur >= 0:
            parts.append(self.click_ring(cur, t, view))
            parts.append(self.caret(cur, t, view, pa["accent"]))
            parts.append(self.drag(cur, t, view, pa["accent"]))
            if not magnify:
                parts.append(self.leader_label(cur, t, view))
        if magnify:
            parts.append(self.magnifier(t, spot, uri, alpha))
        if self.canvas == "16x9":
            if self.variant == "A":
                parts.append(self.rail_or_pill(t))
            elif self.variant == "B":
                parts.append(self.chip(t, view))
            else:
                parts.append(self.pill_c(t, spot))
            if cur >= 0:
                parts.append(self.keycaps(cur, t, view, pa["card"], pa["text"], pa["line"], "var(--f-text)"))
            parts.append(self.captions_html(t, self.L["captions"], "cap"))
        else:
            H = self.L["header"]
            parts.append(f'<div class="fit" data-id="header" style="position:absolute;{box(*H)};display:flex;align-items:center;'
                         f'justify-content:center;font:600 26px var(--f-text);color:{pa["muted"]};white-space:nowrap;overflow:hidden">'
                         f'{esc(self.header_text())}</div>')
            if cur >= 0:
                parts.append(self.keycaps(cur, t, view, pa["card"], pa["text"], pa["line"], "var(--f-text)"))
            if self.variant == "C":
                parts.append(self.dots_916(t, self.L["c_win"][1] + self.L["c_win"][3] + 14))
                parts.append(self.step_card_916(t, tuple(self.L["c_card"]), compact=True))
            else:
                parts.append(self.dots_916(t, self.L["dots_y"]))
                parts.append(self.step_card_916(t, tuple(self.L["card"])))
            parts.append(self.captions_html(t, self.L["captions"], "cap"))
        return "".join(parts)

    def header_text(self):
        b = self.ctx["brief"]
        return " · ".join(x for x in (b["product_name"], b["guide_title"]) if x)

    def rail_or_pill(self, t):
        cur = self.current(t)
        folded = bool(cur >= 0 and self.steps[cur].get("fold"))
        prev = bool(cur > 0 and self.steps[cur - 1].get("fold"))
        if cur >= 0 and folded != prev:
            t0 = self.steps[cur]["focus_t0"]
            p = P.progress(t, t0, self.motion["exit"] if folded else self.motion["enter"])
        else:
            p = 1.0
        rail_a = (1 - p) if folded else p
        if cur >= 0 and folded == prev:
            rail_a = 0.0 if folded else 1.0
        out = ""
        if rail_a > 0:
            out += f'<div style="position:absolute;left:0;top:0;width:{self.W}px;height:{self.H}px;opacity:{rail_a:.3f}">{self.rail(t)}</div>'
        if rail_a < 1:
            x = self.rail_rect()[0]
            out += f'<div style="position:absolute;left:0;top:0;width:{self.W}px;height:{self.H}px;opacity:{1 - rail_a:.3f}">{self.pill(t, x=x)}</div>'
        return out

    def pill_c(self, t, spot):
        if spot is None:
            return self.pill(t, x=96)
        tb = self.out(spot, self.plan["wide"])
        left = (tb[0] + tb[2] / 2) > self.W / 2
        return self.pill(t, x=96) if left else self.pill(t, x=self.W - 96, align_right=True)

    # ---- agenda and recap
    def list_card(self, uri, t, length, agenda, uri_for):
        pa = self.pal
        a = self.fade(t, length if agenda else 0)
        view = self.plan["wide"]
        bg = (f'<div class="cv" style="position:absolute;{box(0, 0, self.W, self.H)}"></div>' + self.window(uri, view, bg=pa["canvas"])
              + f'<div style="position:absolute;{box(0, 0, self.W, self.H)};background:{P.rgba(pa["canvas"], 0.72)};opacity:{a:.3f}"></div>')
        style = "ticks" if agenda else self.recap_style()
        title = self.s("agenda") if agenda else self.s("recap")
        sub = self.ctx["brief"]["guide_title"]
        portrait = self.canvas == "9x16"
        if style == "thumbs" and uri_for is not None:
            body = self.recap_thumbs(uri_for, portrait)
        elif style == "timeline" and not portrait:
            body = self.recap_timeline()
        else:
            body = self.recap_ticks(agenda, portrait)
        logo = self.logo_html()
        card = (f'<div style="position:absolute;left:0;top:0;width:{self.W}px;height:{self.H}px;opacity:{a:.3f};'
                f'transform:translateY({(1 - a) * 16:.1f}px)">'
                f'<div style="position:absolute;left:{self.W / 2}px;top:{250 if portrait else 120}px;transform:translateX(-50%);'
                f'text-align:center;width:{self.W - 192}px"><div style="font:600 {self.type["label"]}px var(--f-text);'
                f'letter-spacing:.08em;color:{pa["accent"]};text-transform:uppercase">{esc(title)}</div>'
                f'<div class="fit" data-id="recap-title" style="font:700 {56 if not portrait else 60}px/1.15 var(--f-display);'
                f'color:{pa["text"]};margin-top:14px;max-height:140px;overflow:hidden">{esc(sub)}</div></div>{body}{logo}</div>')
        return bg + card

    def logo_html(self):
        logo = self.ctx.get("logo_uri")
        if not logo:
            return ""
        return f'<img src="{logo}" style="position:absolute;right:96px;bottom:{90 if self.canvas == "16x9" else 480}px;height:48px">'

    def recap_ticks(self, agenda, portrait):
        pa = self.pal
        rows = []
        n = self.n
        row_h = 74 if not portrait else 96
        top = 300 if not portrait else 520
        width = 1000 if not portrait else 900
        x = (self.W - width) / 2
        svg = []
        for i, s in enumerate(self.steps):
            y = top + i * row_h
            state = "todo" if agenda else "done"
            svg.append(self.dot(x + 22, y + row_h / 2, state, 1.0, 34))
            rows.append(f'<div class="fit" data-id="recap-row-{i + 1}" style="position:absolute;{box(x + 70, y, width - 70, row_h)};'
                        f'display:flex;align-items:center;font:600 {self.type["step"] + (4 if portrait else 2)}px/1.2 var(--f-display);'
                        f'color:{pa["text"] if agenda else pa["text"]};overflow:hidden">'
                        f'<span style="color:{pa["muted"]};font-variant-numeric:tabular-nums;margin-right:18px">{i + 1:02d}</span>'
                        f'{esc(s["title"])}</div>')
        card = (f'<div class="card" style="{box(x - 40, top - 30, width + 80, n * row_h + 60)}"></div>')
        return card + "".join(rows) + f'<svg class="ov" width="{self.W}" height="{self.H}">{"".join(svg)}</svg>'

    def recap_thumbs(self, uri_for, portrait):
        pa = self.pal
        cols = 3 if not portrait else 2
        rows_n = math.ceil(self.n / cols)
        tw = 480 if not portrait else 420
        th = tw * 9 / 16
        gap = 40 if not portrait else 36
        cell_h = th + 64
        total_w = cols * tw + (cols - 1) * gap
        x0 = (self.W - total_w) / 2
        y0 = 300 if not portrait else 520
        if not portrait and rows_n > 2:
            tw, th = 400, 225
            cell_h = th + 56
            total_w = cols * tw + (cols - 1) * gap
            x0 = (self.W - total_w) / 2
            y0 = 270
        out = []
        for i, s in enumerate(self.steps):
            c, rr = i % cols, i // cols
            x = x0 + c * (tw + gap)
            y = y0 + rr * (cell_h + 20)
            out.append(self.thumb(i, (x, y, tw, th), uri_for, 14))
            out.append(f'<svg class="ov" width="{self.W}" height="{self.H}">{self.dot(x + 22, y + th + 30, "done", 1.0, 30)}</svg>')
            out.append(f'<div class="fit" data-id="thumb-{i + 1}" style="position:absolute;{box(x + 46, y + th + 10, tw - 46, 44)};'
                       f'font:600 {self.type["detail"] + 2}px/44px var(--f-display);color:{pa["text"]};white-space:nowrap;overflow:hidden">'
                       f'{esc(s["title"])}</div>')
        return "".join(out)

    def recap_timeline(self):
        pa = self.pal
        x0, x1 = 200, self.W - 200
        y = 560
        out = [f'<div style="position:absolute;{box(x0, y - 2, x1 - x0, 4)};background:{pa["line"]}"></div>']
        svg = []
        step_w = (x1 - x0) / max(1, self.n - 1) if self.n > 1 else 0
        for i, s in enumerate(self.steps):
            x = x0 + i * step_w if self.n > 1 else (x0 + x1) / 2
            svg.append(self.dot(x, y, "done", 1.0, 36))
            up = i % 2 == 0
            out.append(f'<div class="fit" data-id="tl-{i + 1}" style="position:absolute;left:{r(x)}px;top:{r(y - 150 if up else y + 40)}px;'
                       f'width:{r(min(320, step_w + 40) if self.n > 1 else 400)}px;height:110px;transform:translateX(-50%);text-align:center;overflow:hidden">'
                       f'<div style="font:600 {self.type["label"]}px var(--f-text);color:{pa["muted"]};font-variant-numeric:tabular-nums">'
                       f'{mmss(s["t_click"])}</div><div style="font:600 {self.type["step"] - 2}px/1.2 var(--f-display);color:{pa["text"]};'
                       f'margin-top:6px">{esc(s["title"])}</div></div>')
        return "".join(out) + f'<svg class="ov" width="{self.W}" height="{self.H}">{"".join(svg)}</svg>'

    # ---- cards (1920x1080)
    def step_card(self, i, uri_for):
        pa = self.pal
        s = self.steps[i]
        panel = (96, 96, 1248, 702)
        view = crop_aspect(s["target"], panel[2] / panel[3], self.rec, panel[2] / P.MAX_RATIO, pad=0.8)
        uri = uri_for(self.card_time(i))
        tb = P.to_out(s["target"], view, panel)
        self.uid += 1
        ring = self.ring_svg(tb, 1.0, f"c{self.uid}", clip=panel)
        cx, cy = tb[0] + tb[2] / 2, tb[1] + tb[3] / 2
        click = (f'<svg class="ov" width="1920" height="1080"><circle cx="{r(cx)}" cy="{r(cy)}" r="20" fill="none" '
                 f'stroke="{pa["accent"]}" stroke-width="3" opacity=".9"/></svg>')
        T = self.style["type"]["16x9"]
        detail = f'<div style="font:500 {T["detail"] + 4}px/1.4 var(--f-text);color:{pa["muted"]};margin-top:22px">{esc(s["detail"])}</div>' if s["detail"] else ""
        text = (f'<div class="fit" data-id="card-{i + 1}" style="position:absolute;{box(1392, 140, 432, 640)};overflow:hidden">'
                f'<div style="font:700 {T["number"] + 24}px/1 var(--f-display);color:{pa["accent"]};font-variant-numeric:tabular-nums">{i + 1:02d}</div>'
                f'<div style="font:600 {T["label"]}px var(--f-text);letter-spacing:.08em;color:{pa["muted"]};margin-top:18px">'
                f'{esc(self.s("step"))} {i + 1} {esc(self.s("of"))} {self.n}</div>'
                f'<div style="font:700 {T["card_title"] + 4}px/1.18 var(--f-display);color:{pa["text"]};margin-top:26px">{esc(s["title"])}</div>'
                f'{detail}</div>')
        foot = (f'<div class="fit" data-id="card-foot" style="position:absolute;{box(96, 850, 1248, 40)};font:600 24px var(--f-text);'
                f'color:{pa["muted"]};white-space:nowrap;overflow:hidden">{esc(self.header_text())}</div>')
        dots = []
        x = 1392
        for k in range(self.n):
            color = pa["accent"] if k <= i else pa["line"]
            wdt = 36 if k == i else 14
            dots.append(f'<div style="position:absolute;{box(x, 863, wdt, 14)};border-radius:7px;background:{color}"></div>')
            x += wdt + 14
        return (f'<div class="cv" style="position:absolute;{box(0, 0, 1920, 1080)}"></div>'
                + self.window(uri, view, panel, 20, pa["canvas"]) + ring + click + text + foot + "".join(dots))

    def overview_card(self, uri_for):
        pa = self.pal
        head = (f'<div class="cv" style="position:absolute;{box(0, 0, 1920, 1080)}"></div>'
                f'<div style="position:absolute;left:96px;top:72px;font:600 24px var(--f-text);letter-spacing:.08em;color:{pa["accent"]}">'
                f'{esc(self.ctx["brief"]["product_name"].upper() if self.lang == "en" else self.ctx["brief"]["product_name"])}</div>'
                f'<div class="fit" data-id="ov-title" style="position:absolute;{box(96, 110, 1728, 80)};font:700 60px/1.2 var(--f-display);'
                f'color:{pa["text"]};white-space:nowrap;overflow:hidden">{esc(self.ctx["brief"]["guide_title"])}</div>')
        return head + self.grid_cells(uri_for, 240, lambda i, x, y, tw: self.dot(x + 20, y, "done", 1.0, 30))

    def grid_cells(self, uri_for, top, marker):
        pa = self.pal
        cols = 3
        rows_n = math.ceil(self.n / cols)
        gap = 48
        tw = (1728 - 2 * gap) / 3
        th = tw * 9 / 16
        cell = th + 70
        if rows_n == 3:
            th = 190
            tw = th * 16 / 9
            cell = th + 62
        total = cols * tw + (cols - 1) * gap
        x0 = (1920 - total) / 2
        out, svg = [], []
        for i, s in enumerate(self.steps):
            c, rr = i % cols, i // cols
            x, y = x0 + c * (tw + gap), top + rr * (cell + 18)
            out.append(self.thumb(i, (x, y, tw, th), uri_for, 14))
            svg.append(marker(i, x, y + th + 30, tw))
            out.append(f'<div class="fit" data-id="ov-{i + 1}" style="position:absolute;{box(x + 46, y + th + 10, tw - 46, 44)};'
                       f'font:600 26px/44px var(--f-display);color:{pa["text"]};white-space:nowrap;overflow:hidden">'
                       f'<span style="color:{pa["muted"]};font-variant-numeric:tabular-nums">{i + 1:02d}</span>&nbsp; {esc(s["title"])}</div>')
        return "".join(out) + f'<svg class="ov" width="1920" height="1080">{"".join(svg)}</svg>'


# =============================================================== P2 Blueprint Annotator

class Blueprint(Scene):
    smooth = True

    def layout(self):
        L = self.style["layout"][self.canvas]
        self.L = L
        if self.canvas == "16x9":
            V = L[self.variant]
            self.V = V
            self.win = tuple(V["plate"])
        else:
            self.V = L
            self.win = tuple(L["plate"])
        self.focus = (self.win[0] + 24, self.win[1] + 24, self.win[2] - 48, self.win[3] - 48)

    def css(self):
        p = self.pal
        return (f".cv{{background-color:{p['paper']};background-image:"
                f"linear-gradient({p['grid']} 1px,transparent 1px),linear-gradient(90deg,{p['grid']} 1px,transparent 1px),"
                f"linear-gradient({P.rgba(p['grid'], 0.6)} 1px,transparent 1px),linear-gradient(90deg,{P.rgba(p['grid'], 0.6)} 1px,transparent 1px);"
                "background-size:120px 120px,120px 120px,24px 24px,24px 24px;background-position:-1px -1px}"
                ".cap-wrap{position:absolute;display:flex;align-items:center;justify-content:center;text-align:center}"
                f".cap{{color:{p['ink']};font:{self.style['weights']['caption']} {self.type['caption']}px/1.16 var(--f-text)}}"
                f".mono{{font-family:var(--f-mono);text-transform:uppercase;letter-spacing:.1em}}")

    def plate(self):
        p = self.pal
        m = self.V["mat"] if "mat" in self.V else self.L["mat"]
        reg = self.L["reg"] if "reg" in self.L else 16
        x, y, w, h = self.win
        mx, my, mw, mh = x - m, y - m, w + 2 * m, h + 2 * m
        marks = []
        for cx, cy, dx, dy in ((mx, my, -1, -1), (mx + mw, my, 1, -1), (mx, my + mh, -1, 1), (mx + mw, my + mh, 1, 1)):
            ox, oy = cx + dx * 8, cy + dy * 8
            marks.append(f'<path d="M{r(ox)} {r(oy + -dy * reg)} L{r(ox)} {r(oy)} L{r(ox + -dx * reg)} {r(oy)}" fill="none" '
                         f'stroke="{p["ink"]}" stroke-width="1.5"/>')
        return (f'<div style="position:absolute;{box(mx, my, mw, mh)};background:{p["mat"]};border:1.5px solid {p["ink"]};'
                f'box-sizing:border-box"></div>', f'<svg class="ov" width="{self.W}" height="{self.H}">{"".join(marks)}</svg>')

    def title_block(self, rect=None):
        p = self.pal
        b = self.ctx["brief"]
        if self.canvas == "16x9":
            x, y, w, h = rect or self.V["title_block"]
        else:
            x, y, w, h = self.L["header"]
        cells = [(self.s("product"), b["product_name"] or "—"), (self.s("guide"), b["guide_title"]),
                 ("REV", b["doc_version"] or "—")]
        size = 18 if self.canvas == "16x9" else 22
        out = [f'<div style="position:absolute;{box(x, y, w, h)};border:1px solid {p["ink"]};background:{p["mat"]};box-sizing:border-box"></div>']

        def cell(k, cx, cy, cw, ch, label, value, lines):
            value_h = ch - 12 - 18
            sz = fit_font(value, cw - 20, value_h if lines > 1 else size * 1.3, size, 12, 1.3, 0.56)
            wrap = "normal" if lines > 1 else "nowrap"
            out.append(f'<div style="position:absolute;{box(cx + 10, cy + 6, cw - 20, ch - 12)};overflow:hidden">'
                       f'<div class="mono" style="font-size:12px;line-height:18px;color:{p["muted"]}">{esc(label)}</div>'
                       f'<div class="fit" data-id="title-block-{k + 1}" style="font:600 {sz}px/1.3 var(--f-text);color:{p["ink"]};'
                       f'white-space:{wrap};overflow:hidden;max-height:{value_h:.0f}px">{esc(value)}</div></div>')

        if h > w:
            shares = [0.26, 0.48, 0.26]
            cy = y
            for k, ((label, value), share) in enumerate(zip(cells, shares)):
                ch = h * share
                cell(k, x, cy, w, ch, label, value, 3 if k == 1 else 1)
                if cy > y:
                    out.append(f'<div style="position:absolute;{box(x, cy, w, 1)};background:{p["ink"]}"></div>')
                cy += ch
            return "".join(out)
        wide = [sum(1 for c in v if ord(c) >= 0x2E80) for _, v in cells]
        need = [max(70.0, (len(v) - n) * 0.56 * size + n * size + 24) for (_, v), n in zip(cells, wide)]
        widths = [w * n / sum(need) for n in need]
        cx = x
        for k, ((label, value), cw) in enumerate(zip(cells, widths)):
            cell(k, cx, y, cw, h, label, value, 1)
            if cx > x:
                out.append(f'<div style="position:absolute;{box(cx, y, 1, h)};background:{p["ink"]}"></div>')
            cx += cw
        return "".join(out)

    def rows_geom(self):
        if self.canvas == "16x9":
            cx, cy, cw, ch = self.V["column"]
            head = 64
            row = min(110, (ch - head - 12) / max(1, self.n))
            return cx, cy, cw, ch, head, row, self.n
        cx, cy, cw, ch = self.L["column"]
        row = self.L["row"]
        return cx, cy, cw, ch, 0, row, min(self.n, int(ch // row))

    def row_y(self, i, t):
        cx, cy, cw, ch, head, row, vis = self.rows_geom()
        cur = max(0, self.current(t))
        scroll = 0
        if self.n > vis:
            scroll = max(0, min(self.n - vis, cur - vis + 2))
        return cy + head + (i - scroll) * row, row, scroll, vis

    def column(self, t):
        p = self.pal
        cx, cy, cw, ch, head, row, vis = self.rows_geom()
        cur = self.current(t)
        out = [f'<div style="position:absolute;{box(cx, cy, cw, ch)};background:{p["mat"]};border:1.5px solid {p["ink"]};box-sizing:border-box"></div>']
        if head:
            out.append(f'<div class="mono" style="position:absolute;left:{cx + 22}px;top:{cy + 20}px;font-size:{self.type["label"]}px;'
                       f'color:{p["ink"]}">{esc(self.s("procedure"))}</div>'
                       f'<div style="position:absolute;{box(cx, cy + head - 1, cw, 1)};background:{p["ink"]}"></div>')
        svg = []
        _, _, scroll, vis = self.row_y(0, t)
        for i, s in enumerate(self.steps):
            k = i - scroll
            if not 0 <= k < vis:
                continue
            y = cy + head + k * row
            done = t >= round(s["t_result"] * FPS) / FPS
            on = i == cur
            num_color = p["accent"] if (on or done) else p["muted"]
            title_size = self.type["step"]
            detail = "" if not s["detail"] or self.canvas == "9x16" else (
                f'<div style="font:400 {self.type["detail"]}px/1.3 var(--f-text);color:{p["muted"]};margin-top:4px">{esc(s["detail"])}</div>')
            out.append(f'<div class="mono" style="position:absolute;left:{cx + 22}px;top:{r(y + (16 if self.canvas == "16x9" else 18))}px;'
                       f'font-size:{self.type["number"]}px;font-weight:500;color:{num_color}">{i + 1:02d}</div>')
            out.append(f'<div class="fit" data-id="row-{i + 1}" style="position:absolute;{box(cx + 84, y + 10, cw - 84 - 60, row - 16)};'
                       f'overflow:hidden"><div style="font:{600 if on else 500} {title_size}px/1.22 var(--f-display);color:{p["ink"]}">'
                       f'{esc(s["title"])}</div>{detail}</div>')
            bx, by = cx + cw - 44, y + row / 2 - 11
            svg.append(f'<rect x="{r(bx)}" y="{r(by)}" width="22" height="22" fill="{p["mat"]}" stroke="{p["ink"]}" stroke-width="1.5"/>')
            if done:
                svg.append(check_svg(bx - 2, by - 4, 28, p["accent"], self.done_p(i, t), 3))
            if k < vis - 1:
                out.append(f'<div style="position:absolute;{box(cx + 22, y + row, cw - 44, 1)};background:{p["grid"]}"></div>')
        if cur >= 0:
            s = self.steps[cur]
            k = cur - scroll
            prev = (cur - 1 - scroll) if cur > 0 else k
            pp = P.progress(t, s["focus_t0"], max(1e-6, s["focus_t1"] - s["focus_t0"]), self.curve) if s["focus_t1"] > s["focus_t0"] else 1
            y = cy + head + P.lerp(prev, k, pp) * row
            out.append(f'<div style="position:absolute;{box(cx, y + 8, 4, row - 16)};background:{p["accent"]}"></div>')
        return "".join(out) + f'<svg class="ov" width="{self.W}" height="{self.H}">{"".join(svg)}</svg>'

    def stations(self, t):
        p = self.pal
        x0, x1 = self.V["route_x"]
        y = self.V["route_y"]
        cur = self.current(t)
        out = [f'<div style="position:absolute;{box(x0, y - 0.75, x1 - x0, 1.5)};background:{p["ink"]}"></div>']
        svg = []
        step = (x1 - x0) / max(1, self.n - 1) if self.n > 1 else 0
        for i, s in enumerate(self.steps):
            x = x0 + i * step if self.n > 1 else (x0 + x1) / 2
            done = t >= round(s["t_result"] * FPS) / FPS
            fill = P.progress(t, s["focus_t1"], self.motion["station_fill"]) if (i == cur or done) else 0
            color = p["accent"] if fill > 0 else p["mat"]
            svg.append(f'<circle cx="{r(x)}" cy="{y}" r="14" fill="{p["mat"]}" stroke="{p["accent"] if i <= cur else p["ink"]}" stroke-width="2"/>')
            if fill > 0:
                svg.append(f'<circle cx="{r(x)}" cy="{y}" r="{r(12 * fill)}" fill="{color}"/>')
            if done:
                svg.append(check_svg(x - 10, y - 11, 20, p["mat"], self.done_p(i, t), 2.6))
            else:
                svg.append(f'<text x="{r(x)}" y="{y + 5}" text-anchor="middle" font-family="var(--f-mono)" font-size="13" '
                           f'fill="{p["mat"] if fill > 0.5 else p["ink"]}">{i + 1}</text>')
            label_w = min(320, max(120, step - 16)) if self.n > 1 else 320
            label_h = self.win[1] - (y + 20) - 4
            size = fit_font(s["title"], label_w, label_h, 18, 12, 1.2, 0.56)
            out.append(f'<div class="fit" data-id="station-{i + 1}" style="position:absolute;left:{r(x)}px;top:{y + 20}px;'
                       f'transform:translateX(-50%);width:{r(label_w)}px;max-height:{r(label_h)}px;text-align:center;overflow:hidden;'
                       f'font:{600 if i == cur else 400} {size}px/1.2 var(--f-text);color:{p["ink"] if i <= cur else p["muted"]}">'
                       f'{esc(s["title"])}</div>')
        return "".join(out) + f'<svg class="ov" width="{self.W}" height="{self.H}">{"".join(svg)}</svg>'

    def annotation(self, i, t, view):
        p = self.pal
        s = self.steps[i]
        tb = self.out(s["target"], view)
        nxt = self.steps[i + 1]["focus_t0"] if i + 1 < self.n else s["t_result"] + 0.8
        settle = s["focus_t1"]
        if t < settle:
            return ""
        a = 1.0
        if t > nxt:
            a = 1 - P.progress(t, nxt, self.motion["exit"], self.exit_curve)
            if a <= 0:
                return ""
        svg = []
        out = []
        lp = P.progress(t, settle, self.motion["leader"])
        if self.canvas == "16x9" and self.variant == "A":
            cx, cy, cw, ch, head, row, vis = self.rows_geom()
            ry, rh, _, _ = self.row_y(i, t)
            px = self.win[0] + self.win[2] + 8 + 24
            sx, sy = tb[0] + tb[2], tb[1] + tb[3] / 2
            pts = [(sx, sy), (px, sy), (px, ry + rh / 2), (cx + 14, ry + rh / 2)]
        elif self.canvas == "9x16":
            cx, cy, cw, ch, head, row, vis = self.rows_geom()
            ry, rh, _, _ = self.row_y(i, t)
            sx, sy = tb[0] + tb[2] / 2, tb[1] + tb[3]
            ly = self.win[1] + self.win[3] + 8 + 14
            pts = [(sx, sy), (sx, ly), (cx + 12, ly), (cx + 12, ry + rh / 2), (cx + 18, ry + rh / 2)]
        else:
            pts = []
        if pts:
            svg.append(f'<circle cx="{r(pts[0][0])}" cy="{r(pts[0][1])}" r="3.5" fill="{p["ink"]}"/>')
            svg.append(drawn(pts, p["ink"], 1.5, lp))
        # number circle at the target corner, drawn after the leader
        np_ = P.progress(t, settle + self.motion["leader"] * 0.6, self.motion["number_draw"])
        if np_ > 0:
            ncx = max(self.win[0] + 22, tb[0] - 4)
            ncy = max(self.win[1] + 22, tb[1] - 22)
            done = t >= round(s["t_result"] * FPS) / FPS
            circ = 2 * math.pi * 17
            svg.append(f'<circle cx="{r(ncx)}" cy="{r(ncy)}" r="17" fill="{p["accent"] if done else p["mat"]}" stroke="{p["accent"]}" '
                       f'stroke-width="2" stroke-dasharray="{r(circ)}" stroke-dashoffset="{r(circ * (1 - np_))}"/>')
            svg.append(f'<text x="{r(ncx)}" y="{r(ncy + 7)}" text-anchor="middle" font-family="var(--f-mono)" font-size="20" '
                       f'font-weight="500" fill="{p["mat"] if done else p["accent"]}" opacity="{np_:.3f}">{i + 1}</text>')
        if self.choice["marks"] == "crosshair-dimension":
            dp = P.progress(t, settle, self.motion["leader"])
            y = tb[1] - 14
            if y > self.win[1] + 30 and dp > 0:
                x0, x1 = tb[0], tb[0] + tb[2]
                svg.append(drawn([(x0, y), (x1, y)], p["ink"], 1, dp))
                for xx in (x0, x1):
                    svg.append(f'<line x1="{r(xx - 4)}" y1="{r(y + 4)}" x2="{r(xx + 4)}" y2="{r(y - 4)}" stroke="{p["ink"]}" stroke-width="1.2" opacity="{dp:.3f}"/>')
                tx, ty = s["target"][0], s["target"][1]
                label = f"X {int(tx):04d} · Y {int(ty):04d}"
                out.append(f'<div class="mono" style="position:absolute;left:{r(x0 + 30)}px;top:{r(y - 26)}px;font-size:14px;'
                           f'color:{p["ink"]};background:{P.rgba(p["mat"], 0.9)};padding:0 6px;white-space:nowrap;opacity:{dp:.3f}">'
                           f'{esc(label)}</div>')
        if self.canvas == "16x9" and self.variant == "B":
            # current-step tag on the plate
            ta = P.progress(t, settle, self.motion["enter"], self.enter_curve)
            text = s["title"]
            above = tb[1] - 70 > self.win[1] + 10
            y = tb[1] - 62 if above else tb[1] + tb[3] + 14
            x = max(self.win[0] + 16, min(tb[0], self.win[0] + self.win[2] - 520))
            out.append(f'<div class="fit" data-id="tag-{i + 1}" style="position:absolute;left:{r(x)}px;top:{r(y)}px;height:46px;'
                       f'line-height:44px;padding:0 16px;background:{p["mat"]};border:1.5px solid {p["ink"]};white-space:nowrap;'
                       f'font:600 {self.type["step"] - 4}px var(--f-display);color:{p["ink"]};opacity:{ta:.3f};max-width:640px;overflow:hidden">'
                       f'<span class="mono" style="color:{p["accent"]};margin-right:12px;font-size:{self.type["number"] - 4}px">{i + 1:02d}</span>'
                       f'{esc(text)}</div>')
        return f'<div style="position:absolute;left:0;top:0;opacity:{a:.3f}">' + "".join(out) + \
            f'<svg class="ov" width="{self.W}" height="{self.H}">{"".join(svg)}</svg></div>'

    def crosshair(self, i, t, view):
        p = self.pal
        s = self.steps[i]
        g = self.click_p(i, t, self.motion["crosshair"])
        if g < 0:
            return ""
        end = (s["t_result"] - s["t_click"]) + 0.6
        if g * self.motion["crosshair"] > end + 0.2:
            return ""
        a = 1.0 if g * self.motion["crosshair"] < end else 1 - (g * self.motion["crosshair"] - end) / 0.2
        L = 14 * min(1.0, g)
        tb = self.out(s["target"], view)
        cx, cy = tb[0] + tb[2] / 2, tb[1] + tb[3] / 2
        lines = []
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            lines.append(f'<line x1="{r(cx + dx * 5)}" y1="{r(cy + dy * 5)}" x2="{r(cx + dx * (5 + L))}" y2="{r(cy + dy * (5 + L))}" '
                         f'stroke="{p["accent"]}" stroke-width="1.8"/>')
        return (f'<svg class="ov" width="{self.W}" height="{self.H}" opacity="{a:.3f}">{"".join(lines)}'
                f'<circle cx="{r(cx)}" cy="{r(cy)}" r="{r(6 * min(1.0, g))}" fill="none" stroke="{p["accent"]}" stroke-width="1.8"/></svg>')

    def draw(self, t, uri):
        p = self.pal
        view = self.view(t)
        cur = self.current(t)
        mat, regs = self.plate()
        parts = [f'<div class="cv" style="position:absolute;{box(0, 0, self.W, self.H)}"></div>', mat,
                 self.window(uri, view, bg=p["mat"]), regs]
        if self.canvas == "16x9":
            parts.append(self.title_block())
            parts.append(self.column(t) if self.variant == "A" else self.stations(t))
        else:
            parts.append(self.title_block())
            parts.append(self.column(t))
        if cur >= 0:
            parts.append(self.annotation(cur, t, view))
            parts.append(self.crosshair(cur, t, view))
            parts.append(self.caret(cur, t, view, p["accent"]))
            parts.append(self.drag(cur, t, view, p["accent"]))
            parts.append(self.keycaps(cur, t, view, p["mat"], p["ink"], p["ink"], "var(--f-mono)"))
        parts.append(self.captions_html(t, self.L["captions"] if self.canvas == "9x16" else self.style["layout"]["16x9"]["captions"], "cap"))
        return "".join(parts)

    def list_card(self, uri, t, length, agenda, uri_for):
        p = self.pal
        a = self.fade(t, length if agenda else 0)
        portrait = self.canvas == "9x16"
        style = "ticks" if agenda else self.recap_style()
        out = [f'<div class="cv" style="position:absolute;{box(0, 0, self.W, self.H)}"></div>']
        title = self.s("steps") if self.overview_mode else (self.s("agenda") if agenda else self.s("recap"))
        out.append(f'<div style="position:absolute;left:0;top:0;width:{self.W}px;height:{self.H}px;opacity:{a:.3f}">')
        out.append(self.title_block((96, 54, 1728, 76) if not portrait else None))
        out.append(f'<div class="mono" style="position:absolute;left:96px;top:{180 if not portrait else 260}px;font-size:{self.type["label"]}px;'
                   f'color:{p["accent"]}">{esc(title)}</div>'
                   f'<div class="fit" data-id="recap-title" style="position:absolute;{box(96, 214 if not portrait else 296, self.W - 192, 150)};'
                   f'font:600 {56 if not portrait else 60}px/1.15 var(--f-display);color:{p["ink"]};overflow:hidden">'
                   f'{esc(self.ctx["brief"]["guide_title"])}</div>')
        if style == "thumbs" and uri_for is not None:
            cols = 3 if not portrait else 2
            gap = 36
            tw = (self.W - 192 - (cols - 1) * gap) / cols
            th = tw * 9 / 16
            if not portrait and math.ceil(self.n / cols) > 2:
                th = 200
                tw = th * 16 / 9
            for i, s in enumerate(self.steps):
                c, rr = i % cols, i // cols
                x = 96 + c * (tw + gap)
                y = (330 if not portrait else 470) + rr * (th + 78)
                out.append(f'<div style="position:absolute;{box(x - 6, y - 6, tw + 12, th + 12)};background:{p["mat"]};border:1.5px solid {p["ink"]};box-sizing:border-box"></div>')
                out.append(self.thumb(i, (x, y, tw, th), uri_for, 0))
                out.append(f'<div class="fit" data-id="thumb-{i + 1}" style="position:absolute;{box(x, y + th + 14, tw, 44)};white-space:nowrap;overflow:hidden;'
                           f'font:600 24px/44px var(--f-display);color:{p["ink"]}"><span class="mono" style="color:{p["accent"]};margin-right:12px">'
                           f'{i + 1:02d}</span>{esc(s["title"])}</div>')
        elif style == "timeline" and not portrait:
            x0, x1, y = 200, self.W - 200, 640
            out.append(f'<div style="position:absolute;{box(x0, y, x1 - x0, 1.5)};background:{p["ink"]}"></div>')
            step = (x1 - x0) / max(1, self.n - 1)
            svg = []
            for i, s in enumerate(self.steps):
                x = x0 + i * step
                svg.append(f'<circle cx="{r(x)}" cy="{y}" r="16" fill="{p["accent"]}"/>' + check_svg(x - 11, y - 12, 22, p["mat"], 1, 2.6))
                up = i % 2 == 0
                out.append(f'<div class="fit" data-id="tl-{i + 1}" style="position:absolute;left:{r(x)}px;top:{y - 140 if up else y + 34}px;'
                           f'transform:translateX(-50%);width:{r(min(320, step + 20))}px;height:110px;text-align:center;overflow:hidden">'
                           f'<div class="mono" style="font-size:16px;color:{p["muted"]}">{mmss(s["t_click"])}</div>'
                           f'<div style="font:600 24px/1.2 var(--f-display);color:{p["ink"]};margin-top:6px">{esc(s["title"])}</div></div>')
            out.append(f'<svg class="ov" width="{self.W}" height="{self.H}">{"".join(svg)}</svg>')
        else:
            row = 78 if not portrait else 100
            top = 380 if not portrait else 500
            svg = []
            for i, s in enumerate(self.steps):
                y = top + i * row
                out.append(f'<div class="mono" style="position:absolute;left:96px;top:{y + 20}px;font-size:24px;color:{p["accent"]}">{i + 1:02d}</div>'
                           f'<div class="fit" data-id="recap-row-{i + 1}" style="position:absolute;{box(176, y + 8, self.W - 176 - 180, row - 16)};'
                           f'font:600 {32 if not portrait else 36}px/1.2 var(--f-display);color:{p["ink"]};overflow:hidden;display:flex;align-items:center">'
                           f'{esc(s["title"])}</div><div style="position:absolute;{box(96, y + row, self.W - 192, 1)};background:{p["grid"]}"></div>')
                bx = self.W - 96 - 26
                svg.append(f'<rect x="{bx}" y="{y + row / 2 - 13}" width="26" height="26" fill="{p["mat"]}" stroke="{p["ink"]}" stroke-width="1.5"/>')
                if not agenda:
                    svg.append(check_svg(bx - 2, y + row / 2 - 17, 32, p["accent"], 1, 3))
            out.append(f'<svg class="ov" width="{self.W}" height="{self.H}">{"".join(svg)}</svg>')
        out.append("</div>")
        return "".join(out)

    def step_card(self, i, uri_for):
        p = self.pal
        s = self.steps[i]
        plate = (96, 150, 1200, 675)
        view = crop_aspect(s["target"], plate[2] / plate[3], self.rec, plate[2] / P.MAX_RATIO, pad=0.8)
        uri = uri_for(self.card_time(i))
        tb = P.to_out(s["target"], view, plate)
        saved = self.win
        self.win = plate
        mat, regs = self.plate()
        self.win = saved
        cx, cy = tb[0] + tb[2] / 2, tb[1] + tb[3] / 2
        svg = [f'<rect x="{r(tb[0] - 6)}" y="{r(tb[1] - 6)}" width="{r(tb[2] + 12)}" height="{r(tb[3] + 12)}" fill="none" '
               f'stroke="{p["accent"]}" stroke-width="2"/>']
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            svg.append(f'<line x1="{r(cx + dx * 5)}" y1="{r(cy + dy * 5)}" x2="{r(cx + dx * 19)}" y2="{r(cy + dy * 19)}" stroke="{p["accent"]}" stroke-width="1.8"/>')
        ty = 360
        pts = [(tb[0] + tb[2] + 6, cy), (1296 + 8 + 24, cy), (1296 + 32, ty), (1344, ty)]
        svg.append(drawn(pts, p["ink"], 1.5, 1))
        svg.append(f'<circle cx="{r(pts[0][0])}" cy="{r(cy)}" r="3.5" fill="{p["ink"]}"/>')
        T = self.style["type"]["16x9"]
        detail = f'<div style="font:400 {T["detail"] + 4}px/1.4 var(--f-text);color:{p["muted"]};margin-top:18px">{esc(s["detail"])}</div>' if s["detail"] else ""
        text = (f'<div class="fit" data-id="card-{i + 1}" style="position:absolute;{box(1366, 300, 458, 520)};overflow:hidden">'
                f'<div class="mono" style="font-size:22px;color:{p["accent"]}">{esc(self.s("step"))} {i + 1:02d} / {self.n:02d}</div>'
                f'<div style="font:600 {T["card_title"]}px/1.2 var(--f-display);color:{p["ink"]};margin-top:18px">{esc(s["title"])}</div>{detail}</div>')
        return (f'<div class="cv" style="position:absolute;{box(0, 0, 1920, 1080)}"></div>' + mat + self.window(uri, view, plate, 0, p["mat"])
                + regs + self.title_block((1344, 54, 480, 76)) + f'<svg class="ov" width="1920" height="1080">{"".join(svg)}</svg>' + text)

    def overview_card(self, uri_for):
        saved = self.canvas, self.W, self.H, self.type, self.choice
        self.canvas, self.W, self.H, self.type = "16x9", 1920, 1080, self.style["type"]["16x9"]
        self.choice = dict(self.choice, recap="thumbs")
        self.overview_mode = True
        try:
            return self.list_card("", 1.0, 0, False, uri_for)
        finally:
            self.canvas, self.W, self.H, self.type, self.choice = saved
            self.overview_mode = False


# =============================================================== P3 Marker Coach

class Marker(Scene):
    smooth = False

    def layout(self):
        L = self.style["layout"][self.canvas]
        self.L = L
        if self.canvas == "16x9":
            self.V = L[self.variant]
            self.win = tuple(self.V["plate"])
            if self.variant == "B":
                self.focus = (96, 250, 1728, 500)
            else:
                self.focus = (self.win[0] + 40, self.win[1] + 40, self.win[2] - 80, self.win[3] - 80)
        else:
            self.V = L
            self.win = tuple(L["plate"])
            self.focus = (self.win[0] + 40, self.win[1] + 30, self.win[2] - 80, self.win[3] - 60)
        self.hand = "var(--f-hand)"
        self.mw = self.style["marker"]["width_cjk_fallback"] if self.ctx.get("hand_fallback") else self.style["marker"]["width"]

    def after_plan(self):
        # mark windows: when each step's marks start and are wiped
        cuts = [m["t0"] for m in self.plan["moves"]]
        for i, s in enumerate(self.steps):
            start = s["focus_t0"]
            nxt = self.steps[i + 1]["focus_t0"] if i + 1 < self.n else s["t_result"] + 1.0
            later_cuts = [c for c in cuts if c > start + 1e-6]
            end = min([nxt] + later_cuts)
            s["mark_start"], s["mark_end"] = start, end
            s["seed"] = self.choice["seed"] * 100 + i

    def css(self):
        p = self.pal
        paper = self.ctx.get("paper_uri")
        noise = f"background-image:url('{paper}');background-size:cover;" if paper else ""
        return (f".cv{{background-color:{p['cream']};{noise}}}"
                ".cap-wrap{position:absolute;display:flex;align-items:center;justify-content:center;text-align:center}"
                f".cap{{color:{p['ink']};font:{self.style['weights']['caption']} {self.type['caption']}px/1.16 var(--f-text)}}"
                f".capb{{background:{P.rgba(p['ink'], 0.92)};color:{p['cream']};font:{self.style['weights']['caption']} "
                f"{self.type['caption']}px/1.16 var(--f-text);padding:6px 22px;border-radius:10px;-webkit-box-decoration-break:clone;"
                "box-decoration-break:clone}"
                f".note{{position:absolute;background:{p['note']};box-shadow:0 6px 14px rgba(0,0,0,.12);"
                "background-image:linear-gradient(135deg,transparent 88%,rgba(0,0,0,.12) 100%)}"
                ".tape{position:absolute;height:30px;background:rgba(255,255,255,.6);"
                "clip-path:polygon(0 8%,4% 0,8% 10%,12% 0,88% 0,92% 8%,96% 0,100% 10%,100% 92%,96% 100%,92% 90%,88% 100%,12% 100%,8% 92%,4% 100%,0 90%)}")

    def marks(self, i, t, view):
        p = self.pal
        s = self.steps[i]
        if t < s["mark_start"] or t >= s["mark_end"]:
            return ""
        M = self.style["marker"]
        tb = self.out(s["target"], view)
        svg = []
        wipe = 1.0
        w0 = s["mark_end"] - self.motion["wipe"]
        if t >= w0:
            wipe = 1 - P.progress(t, w0, self.motion["wipe"])
        rng_w = self.mw * (1 + ((s["seed"] * 37) % 30 - 15) / 100)
        ease = P.bezier(*self.motion["curve"])
        if self.choice["marks"] == "loop":
            pts = P.loop_path(tb, M["clearance"], s["seed"])
            dur = P.stroke_time(P.poly_len(pts), M) if P.stroke_time(P.poly_len(pts), M) else self.motion["loop"]
            svg.append(drawn(pts, p["accent"], rng_w, P.progress(t, s["mark_start"], dur, ease), 'opacity="0.95"'))
        else:
            space = {"left": tb[0] - self.win[0], "right": self.win[0] + self.win[2] - tb[0] - tb[2],
                     "above": tb[1] - self.win[1], "below": self.win[1] + self.win[3] - tb[1] - tb[3]}
            side = max(space, key=space.get)
            pts, head = P.arrow_path(tb, side, s["seed"])
            dur = P.stroke_time(P.poly_len(pts), M)
            pa = P.progress(t, s["mark_start"], dur, ease)
            svg.append(drawn(pts, p["accent"], rng_w, pa))
            if pa >= 1:
                svg.append(drawn(head, p["accent"], rng_w, P.progress(t, s["mark_start"] + dur, 0.12)))
            under = P.underline_path(tb, s["seed"])
            svg.append(drawn(under, p["accent"], rng_w * 0.8, P.progress(t, s["mark_start"] + dur + 0.1, self.motion["underline"], ease)))
        clip = f"clip-path:inset(0 0 0 {(1 - wipe) * 100:.1f}%)" if wipe < 1 else ""
        return f'<svg class="ov" width="{self.W}" height="{self.H}" style="{clip}">{"".join(svg)}</svg>'

    def note_html(self, i, t, rect, rot, current, show_detail=True, data="note"):
        p = self.pal
        s = self.steps[i]
        x, y, w, h = rect
        a = 1.0
        dx, drot = 0.0, 0.0
        if current:
            pp = P.progress(t, s["mark_start"], self.motion["enter"])
            e = P.bezier(*self.motion["enter_curve"])(pp)
            dx, drot = (1 - e) * 60, (1 - e) * 4
            a = min(1.0, pp * 3)
        done = t >= round(s["t_result"] * FPS) / FPS
        opacity = 0.7 if (done and not current) else 1.0
        narrow = w < 600
        num_size = self.type["number"] if current else int(self.type["number"] * 0.7)
        if narrow:
            num_size = int(num_size * 0.8)
        title_size = self.type["card_title"] if current else self.type["step"]
        tape = f'<div class="tape" style="left:{w / 2 - 60}px;top:-14px;width:120px"></div>' if current else ""
        cs = (64 if current else 44) if not narrow else (40 if current else 30)
        tx = 16 + num_size * 0.75 + 12
        text_w = w - tx - (cs + 18 if done or current else 20)
        detail = ""
        detail_h = 0.0
        if current and show_detail and s["detail"]:
            dsize = fit_font(s["detail"], text_w, 2 * self.type["detail"] * 1.3, self.type["detail"], 16, 1.3, 0.55)
            detail_h = 8 + dsize * 1.3 * min(2, text_lines(s["detail"], text_w, dsize, 0.55))
            detail = (f'<div style="font:400 {dsize}px/1.3 var(--f-text);color:{p["ink"]};margin-top:8px">'
                      f'{esc(s["detail"])}</div>')
        title_size = fit_font(s["title"], text_w, h - 20 - detail_h, title_size, 18, 1.2, 0.5)
        hl = ""
        if current:
            hp = P.progress(t, s["mark_start"] + 0.2, self.motion["highlight"])
            if hp > 0:
                hl = (f'<span style="position:absolute;left:0;bottom:{title_size * 0.1:.0f}px;height:{title_size * 0.55:.0f}px;'
                      f'width:{hp * 100:.1f}%;background:{P.rgba(p["highlight"], 0.7)};mix-blend-mode:multiply;'
                      f'border-radius:4px 10px 6px 12px"></span>')
        tick = ""
        if done:
            tp = self.done_p(i, t)
            tick = (f'<svg width="{cs}" height="{cs}" style="position:absolute;right:12px;top:{(h - cs) / 2:.0f}px;overflow:visible">'
                    + check_svg(0, 0, cs, p["accent"], tp, 6 if current else 5) + "</svg>")
        num = (f'<div style="position:absolute;left:16px;top:{(h - num_size * 1.25) / 2:.0f}px;font:700 {num_size}px/1.25 {self.hand};'
               f'color:{p["accent"] if current else p["ink"]}">{i + 1}</div>')
        return (f'<div class="note" style="{box(x + dx, y, w, h)};transform:rotate({rot + drot:.2f}deg);opacity:{opacity * a:.3f}">'
                f'{tape}{num}<div class="fit" data-id="{data}-{i + 1}" style="position:absolute;{box(tx, 10, text_w, h - 20)};'
                f'display:flex;flex-direction:column;justify-content:center;overflow:hidden">'
                f'<div style="position:relative;font:700 {title_size}px/1.2 {self.hand};color:{p["ink"]}">{hl}'
                f'<span style="position:relative">{esc(s["title"])}</span></div>{detail}</div>{tick}</div>')

    def notes_column(self, t):
        V = self.V
        x, y, w, h = V["notes"]
        nw, nh = V["note"]
        cw, ch = V["current"]
        gap = V["gap"]
        cur = max(0, self.current(t))
        heights = [ch if i == cur else nh for i in range(self.n)]
        total = sum(heights) + gap * (self.n - 1)
        offset = 0.0
        if total > h:
            top_of_cur = sum(heights[:cur]) + gap * cur
            offset = max(0.0, min(total - h, top_of_cur - (h - ch) / 2))
        out = []
        yy = y - offset
        tilt = self.choice["tilt"]
        for i in range(self.n):
            hh = heights[i]
            if yy + hh > y - 30 and yy < y + h + 30:
                rot = (-1.5 if (i % 2 == 0) else 1.2) * tilt
                out.append(self.note_html(i, t, (x + 16, yy, nw, hh), rot, i == self.current(t)))
            yy += hh + gap
        return "".join(out)

    def progress_row(self, t, y):
        p = self.pal
        out = []
        size = 44
        gap = 22
        total = self.n * size + (self.n - 1) * gap
        x = self.W / 2 - total / 2
        cur = self.current(t)
        svg = []
        for i, s in enumerate(self.steps):
            done = t >= round(s["t_result"] * FPS) / FPS
            color = p["accent"] if (done or i == cur) else p["muted"]
            svg.append(f'<circle cx="{r(x + size / 2)}" cy="{r(y + size / 2)}" r="{size / 2 - 3}" fill="none" stroke="{color}" stroke-width="3"/>')
            if done:
                svg.append(check_svg(x + 4, y + 2, size - 8, p["accent"], self.done_p(i, t), 4))
            else:
                out.append(f'<div style="position:absolute;{box(x, y, size, size)};text-align:center;font:700 26px/{size}px {self.hand};color:{color}">{i + 1}</div>')
            x += size + gap
        return "".join(out) + f'<svg class="ov" width="{self.W}" height="{self.H}">{"".join(svg)}</svg>'

    def plate_frame(self):
        if self.canvas == "16x9" and self.variant == "B":
            return ""
        f = self.L["frame"]
        x, y, w, h = self.win
        return f'<div style="position:absolute;{box(x - f, y - f, w + 2 * f, h + 2 * f)};background:#FFFFFF;box-shadow:0 8px 20px rgba(34,34,34,.14)"></div>'

    def draw(self, t, uri):
        p = self.pal
        view = self.view(t)
        cur = self.current(t)
        parts = [f'<div class="cv" style="position:absolute;{box(0, 0, self.W, self.H)}"></div>', self.plate_frame(),
                 self.window(uri, view, bg=p["cream"])]
        if cur >= 0:
            parts.append(self.marks(cur, t, view))
            parts.append(self.caret(cur, t, view, p["accent"]))
            parts.append(self.drag(cur, t, view, p["accent"]))
            parts.append(self.keycaps(cur, t, view, p["ink"], p["cream"], p["ink"], "var(--f-text)"))
        if self.canvas == "16x9":
            if self.variant == "A":
                parts.append(self.notes_column(t))
                parts.append(self.captions_html(t, self.L["captions"], "cap"))
            else:
                if cur >= 0:
                    nx, ny, nw, nh = self.V["note"]
                    parts.append(self.note_html(cur, t, (nx, ny, nw, nh), -2.0 * self.choice["tilt"], True, show_detail=False))
                    parts.append(self.mini_progress(t, nx + 18, ny + nh + 18))
                parts.append(self.captions_html(t, self.L["captions"], "capb"))
        else:
            H = self.L["header"]
            b = self.ctx["brief"]
            parts.append(f'<div class="fit" data-id="header" style="position:absolute;{box(*H)};display:flex;align-items:center;justify-content:center;'
                         f'font:700 34px {self.hand};color:{p["ink"]};white-space:nowrap;overflow:hidden">{esc(b["guide_title"])}</div>')
            if cur >= 0:
                parts.append(self.note_html(cur, t, tuple(self.L["note"]), -1.5 * self.choice["tilt"], True))
            parts.append(self.progress_row(t, self.L["progress_y"]))
            parts.append(self.captions_html(t, self.L["captions"], "cap"))
        return "".join(parts)

    def mini_progress(self, t, x, y):
        p = self.pal
        svg = []
        for i, s in enumerate(self.steps):
            cx = x + i * 30 + 11
            done = t >= round(s["t_result"] * FPS) / FPS
            svg.append(f'<circle cx="{r(cx)}" cy="{y + 11}" r="9" fill="{p["cream"]}" stroke="{p["accent"] if done or i == self.current(t) else p["muted"]}" stroke-width="2.5"/>')
            if done:
                svg.append(check_svg(cx - 8, y + 2, 17, p["accent"], self.done_p(i, t), 3))
        return f'<svg class="ov" width="{self.W}" height="{self.H}">{"".join(svg)}</svg>'

    def wall(self, uri_for, agenda, top, area_w, portrait):
        p = self.pal
        cols = 2 if portrait else 3
        if portrait:
            nw, nh, gx, gy = 450, 330, 36, 34
        else:
            nw, nh, gx, gy = 540, 360, 48, 40
            if self.n > 6:
                nw, nh = 420, 270
        total = cols * nw + (cols - 1) * gx
        x0 = (self.W - total) / 2
        out = []
        tilt = self.choice["tilt"]
        for i, s in enumerate(self.steps):
            c, rr = i % cols, i // cols
            x, y = x0 + c * (nw + gx), top + rr * (nh + gy)
            rot = (-1.5 if (i % 2 == 0) else 1.2) * tilt
            th = nh - 124
            tw = min(nw - 40, th * 16 / 9)
            thumb = self.thumb(i, ((nw - tw) / 2, 30, tw, th), uri_for, 4) if uri_for else ""
            tick = "" if agenda else (f'<svg width="52" height="52" style="position:absolute;right:14px;bottom:14px;overflow:visible">'
                                      + check_svg(0, 0, 52, p["accent"], 1, 6) + "</svg>")
            text_w, text_h = nw - 96, nh - th - 50
            size = fit_font(f"{i + 1}  {s['title']}", text_w, text_h, 30, 20, 1.15, 0.5)
            out.append(f'<div class="note" style="{box(x, y, nw, nh)};transform:rotate({rot:.2f}deg)">'
                       f'<div class="tape" style="left:{nw / 2 - 55}px;top:-12px;width:110px"></div>{thumb}'
                       f'<div class="fit" data-id="wall-{i + 1}" style="position:absolute;{box(22, 30 + th + 10, text_w, text_h)};'
                       f'overflow:hidden;font:700 {size}px/1.15 {self.hand};color:{p["ink"]}">'
                       f'<span style="color:{p["accent"]}">{i + 1}</span>&nbsp; {esc(s["title"])}</div>{tick}</div>')
        return "".join(out)

    def list_card(self, uri, t, length, agenda, uri_for):
        p = self.pal
        a = self.fade(t, length if agenda else 0)
        portrait = self.canvas == "9x16"
        style = "ticks" if agenda else self.recap_style()
        title = self.s("steps") if self.overview_mode else (self.s("agenda") if agenda else self.s("recap"))
        out = [f'<div class="cv" style="position:absolute;{box(0, 0, self.W, self.H)}"></div>',
               f'<div style="position:absolute;left:0;top:0;width:{self.W}px;height:{self.H}px;opacity:{a:.3f}">',
               f'<div style="position:absolute;left:96px;top:{60 if not portrait else 240}px;font:700 {self.type["label"] + 6}px {self.hand};'
               f'color:{p["accent"]}">{esc(title)}</div>'
               f'<div class="fit" data-id="recap-title" style="position:absolute;{box(96, 100 if not portrait else 280, self.W - 192, 100)};'
               f'font:700 {56 if not portrait else 60}px/1.15 {self.hand};color:{p["ink"]};overflow:hidden">{esc(self.ctx["brief"]["guide_title"])}</div>']
        if style == "thumbs" and uri_for is not None and self.n <= (6 if portrait else 9):
            out.append(self.wall(uri_for, agenda, 250 if not portrait else 440, self.W, portrait))
        elif style == "timeline" and not portrait:
            x0, x1, y = 200, self.W - 200, 600
            pts = [(x0 + (x1 - x0) * k / 40, y + math.sin(k * 0.9) * 2) for k in range(41)]
            svg = [drawn(pts, p["ink"], 4, 1)]
            step = (x1 - x0) / max(1, self.n - 1)
            for i, s in enumerate(self.steps):
                x = x0 + i * step
                svg.append(f'<circle cx="{r(x)}" cy="{y}" r="22" fill="{p["note"]}" stroke="{p["accent"]}" stroke-width="5"/>')
                svg.append(check_svg(x - 15, y - 17, 30, p["accent"], 1, 5))
                up = i % 2 == 0
                out.append(f'<div class="fit" data-id="tl-{i + 1}" style="position:absolute;left:{r(x)}px;top:{y - 150 if up else y + 40}px;'
                           f'transform:translateX(-50%);width:{r(min(320, step + 20))}px;height:110px;text-align:center;overflow:hidden;'
                           f'font:700 28px/1.15 {self.hand};color:{p["ink"]}">{esc(s["title"])}</div>')
            out.append(f'<svg class="ov" width="{self.W}" height="{self.H}">{"".join(svg)}</svg>')
        else:
            nw = 900 if not portrait else 860
            nh = min(96, (self.H - (300 if not portrait else 460) - (140 if not portrait else 560)) / max(1, self.n))
            x = (self.W - nw) / 2
            for i, s in enumerate(self.steps):
                y = (260 if not portrait else 440) + i * (nh + 12)
                rot = (-1.0 if i % 2 == 0 else 0.8) * self.choice["tilt"]
                tick = "" if agenda else (f'<svg width="48" height="48" style="position:absolute;right:14px;top:{(nh - 48) / 2:.0f}px;overflow:visible">'
                                          + check_svg(0, 0, 48, p["accent"], 1, 5) + "</svg>")
                out.append(f'<div class="note" style="{box(x, y, nw, nh)};transform:rotate({rot:.2f}deg)">'
                           f'<div class="fit" data-id="recap-row-{i + 1}" style="position:absolute;{box(24, 0, nw - 100, nh)};display:flex;align-items:center;'
                           f'overflow:hidden;font:700 {32 if not portrait else 36}px/1.15 {self.hand};color:{p["ink"]}">'
                           f'<span style="color:{p["accent"]};margin-right:18px">{i + 1}</span>{esc(s["title"])}</div>{tick}</div>')
        out.append("</div>")
        return "".join(out)

    def step_card(self, i, uri_for):
        p = self.pal
        s = self.steps[i]
        plate = (96, 120, 1180, 742)
        view = crop_aspect(s["target"], plate[2] / plate[3], self.rec, plate[2] / P.MAX_RATIO, pad=0.8)
        uri = uri_for(self.card_time(i))
        tb = P.to_out(s["target"], view, plate)
        M = self.style["marker"]
        loop = drawn(P.loop_path(tb, M["clearance"], self.choice["seed"] * 100 + i), p["accent"], self.mw, 1)
        f = self.style["layout"]["16x9"]["frame"]
        T = self.style["type"]["16x9"]
        detail = f'<div style="font:400 {T["detail"] + 2}px/1.35 var(--f-text);color:{p["ink"]};margin-top:16px">{esc(s["detail"])}</div>' if s["detail"] else ""
        note = (f'<div class="note" style="{box(1330, 260, 494, 440)};transform:rotate({-1.5 * self.choice["tilt"]:.2f}deg)">'
                f'<div class="tape" style="left:187px;top:-14px;width:120px"></div>'
                f'<div style="position:absolute;left:34px;top:30px;font:700 96px/1 {self.hand};color:{p["accent"]}">{i + 1}</div>'
                f'<div class="fit" data-id="card-{i + 1}" style="position:absolute;{box(34, 150, 426, 260)};overflow:hidden">'
                f'<div style="font:700 {T["card_title"] + 4}px/1.15 {self.hand};color:{p["ink"]}">{esc(s["title"])}</div>{detail}</div></div>')
        return (f'<div class="cv" style="position:absolute;{box(0, 0, 1920, 1080)}"></div>'
                f'<div style="position:absolute;{box(plate[0] - f, plate[1] - f, plate[2] + 2 * f, plate[3] + 2 * f)};background:#fff;'
                f'box-shadow:0 8px 20px rgba(34,34,34,.14)"></div>' + self.window(uri, view, plate, 0, p["cream"])
                + f'<svg class="ov" width="1920" height="1080">{loop}</svg>' + note
                + f'<div class="fit" data-id="card-foot" style="position:absolute;{box(96, 900, 1180, 60)};font:700 34px {self.hand};'
                f'color:{p["ink"]};white-space:nowrap;overflow:hidden">{esc(self.ctx["brief"]["guide_title"])}</div>')

    def overview_card(self, uri_for):
        saved = self.canvas, self.W, self.H, self.type, self.choice
        self.canvas, self.W, self.H, self.type = "16x9", 1920, 1080, self.style["type"]["16x9"]
        self.choice = dict(self.choice, recap="thumbs")
        self.overview_mode = True
        try:
            return self.list_card("", 1.0, 0, False, uri_for)
        finally:
            self.canvas, self.W, self.H, self.type, self.choice = saved
            self.overview_mode = False


SCENES = {"studio-spotlight": Spotlight, "blueprint-annotator": Blueprint, "marker-coach": Marker}


def page(scene: Scene, fonts_css: str, body: str, width: int, height: int, script: str = "") -> str:
    return ("<!doctype html><html><head><meta charset='utf-8'><style>" + fonts_css
            + f"html,body{{margin:0;padding:0;width:{width}px;height:{height}px;overflow:hidden;background:#000}}"
            ".tile{position:absolute;overflow:hidden}.win{position:absolute;overflow:hidden}.win img{position:absolute;max-width:none}"
            ".ov{position:absolute;left:0;top:0;overflow:visible;pointer-events:none}.fit{text-wrap:balance}"
            + scene.css() + "</style></head><body>" + body + script + "</body></html>")
