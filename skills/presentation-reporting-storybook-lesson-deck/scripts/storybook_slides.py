"""16:9 Storybook Lesson Deck slide builder on top of skilland_pptx.

Every heading, bullet, storybook note box, story scene frame, native table cell,
question, choice and answer is native editable text. Warm watercolor paper,
bound book-spine stitch, folded-corner story frames, watercolor underlines,
leafy medallions, hand-drawn arrows, checkmarks and 24 original zero-text
storybook characters/props sit underneath text so slides remain 100% editable.
"""

from __future__ import annotations

import colorsys
import json
import math
import re
from dataclasses import replace
from pathlib import Path

from skilland_pptx import Deck, Fill, FitError, Insets, Paragraph, Run, Stroke, Table, TypeSpec
from skilland_pptx.i18n import continued, normalize
from skilland_pptx.slide import Cell
from skilland_pptx.styles import Palette, Style, _roles, contrast_ratio

import storybook_art as SA
from storybook_plan import letter, tr
from storybook_text import activity_tab, label

ASSETS = Path(__file__).resolve().parents[1] / "assets"
W, H = 960.0, 540.0
FAMILY = "Noto Sans"
FILL = 0.92
KEY = re.compile(r"\*\*(.+?)\*\*")
NO_INSETS = Insets(0, 0, 0, 0)


def plain(text: str) -> str:
    return KEY.sub(r"\1", text)


def load_tokens() -> dict:
    return json.loads((ASSETS / "styles" / "storybook-lesson.json").read_text(encoding="utf-8"))


def _hls(hex_rgb: str):
    h = hex_rgb.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return colorsys.rgb_to_hls(r, g, b)


def _hex(h: float, l: float, s: float) -> str:
    r, g, b = colorsys.hls_to_rgb(h, max(0.0, min(1.0, l)), s)
    return "".join(f"{round(c * 255):02X}" for c in (r, g, b))


def adjust_lightness(color: str, needs: list) -> str:
    color = color.lstrip("#").upper()
    if all(contrast_ratio(color, o) >= r for o, r in needs):
        return color
    h, l, s = _hls(color)
    for step in range(1, 51):
        for d in (-0.02 * step, 0.02 * step):
            c = _hex(h, l + d, s)
            if all(contrast_ratio(c, o) >= r for o, r in needs):
                return c
    raise ValueError("brand.accent cannot reach watercolor-paper classroom contrast; choose a deeper warm terracotta, forest or sky colour.")


def choice_items(ex: dict, lang: str) -> list:
    if ex["type"] == "choice":
        return [(letter(i), c) for i, c in enumerate(ex["choices"])]
    if ex["type"] == "truefalse":
        return [("", tr("true", lang)), ("", tr("false", lang))]
    return []


def correct_index(ex: dict):
    if ex["type"] == "choice":
        return ex["correct"]
    if ex["type"] == "truefalse" and ex["correct"] is not None:
        return 0 if ex["correct"] else 1
    return None


def match_rows(ex: dict) -> list:
    pairs = ex["pairs"]
    n = len(pairs)
    return [(f"{i + 1}. {pairs[i][0]}", f"{letter(i)}. {pairs[(i + 1) % n][1]}") for i in range(n)]


class StorybookKit:
    """Deck state, warm watercolor storybook palette, roles and illustration helpers."""

    def __init__(self, plan: dict) -> None:
        self.plan = plan
        self.lang = plan["lang"]
        self.t = load_tokens()
        self.palette_key = plan["palette"]
        p = dict(self.t["palettes"][self.palette_key])
        self.brand_adjusted = False
        if plan.get("accent"):
            new_accent = adjust_lightness(plan["accent"], [(p["bg"], 4.5), (p["surface"], 4.5), (p["on_accent"], 4.5)])
            self.brand_adjusted = new_accent.upper() != plan["accent"].lstrip("#").upper()
            p["accent"] = new_accent
            p["coral_deep"] = new_accent
            p["doc_heading"] = new_accent
        self.p = p
        self.cjk = self.lang in ("zh", "ja", "ko")
        self.s_min = plan["room"]["s_min"]
        self.body = plan["body"]
        self.body_min = plan["body_min"]
        self.seed = plan["seed"]
        self.pitch = 42.0 if self.body <= 32 else float(math.ceil(self.body * 1.35))
        self.label_size = float(max(self.t["sizes"]["label"], self.s_min))
        self.marker = round(self.label_size * 1.45)
        self.tag_h = float(max(38, math.ceil(self.label_size * 1.18 / FILL) + 2))
        self.title_h = float(max(86, math.ceil(2 * max(32, self.s_min) * 1.15 / FILL + 12)))
        self.variants: list = []
        self.art_used: list = []
        self.storybook_layers: int = 0
        self._paper_img = SA.storybook_paper(self.p, self.palette_key, self.seed)
        self.deck = self._make_deck()

    def _make_deck(self) -> Deck:
        p, t = self.p, self.t
        tf = 0.92 if self.cjk else 1.0
        sizes = t["sizes"]
        pal = Palette(
            background=p["bg"],
            surface=p["surface"],
            surface_alt=p["surface_alt"],
            text=p["text"],
            muted=p["muted"],
            line=p["rule"],
            accent=p["accent"],
            accent2=p["sage_deep"],
            accent3=p["coral_deep"],
            accent4=p["sky_deep"],
            positive=p["sage_deep"],
            negative=p["coral_deep"],
            warning=p["honey_ink"],
            on_accent=p["on_accent"],
            title=p["text"],
            dark=False,
        )
        s_min, b, bmin = self.s_min, float(self.body), float(self.body_min)
        lf = 1.42 if self.cjk else 1.34

        def spec(size, minimum, line_factor, **kw):
            kw.setdefault("color", p["text"])
            kw.setdefault("family", FAMILY)
            return TypeSpec(size=float(size), min_size=float(minimum), line_factor=line_factor, **kw)

        title_pref = max(round(sizes["title"][0] * tf), s_min + 4)
        title_min = max(round(sizes["title"][1] * tf), s_min)
        cover_pref = max(round(sizes["cover_title"][0] * tf), s_min + 8)
        cover_min = max(round(sizes["cover_title"][1] * tf), s_min)
        disc = sizes["discussion"]
        mine = {
            "cover_title": spec(cover_pref, cover_min, 1.14, bold=True, color=p["text"], max_lines=3, balance=True),
            "title": spec(title_pref, title_min, 1.14, bold=True, color=p["text"], max_lines=2, balance=True),
            "body": spec(b, bmin, lf, bullet_color=p["coral_deep"], space_before=0.26, orphans=True),
            "takeaway_body": spec(max(bmin, min(b, 26.0)), bmin, 1.26, bold=True, color=p["text"], orphans=True),
            "scene_body": spec(max(bmin, min(b, 26.0)), bmin, 1.26, color=p["text"], orphans=True),
            "question": spec(b, bmin, lf, color=p["text"], space_before=0.2, orphans=True),
            "answer": spec(b, bmin, self.pitch / b, bold=True, color=p["sage_deep"], space_before=0.0),
            "label": spec(self.label_size, self.label_size, 1.22, bold=True, color=p["text"]),
            "label_coral": spec(self.label_size, self.label_size, 1.22, bold=True, color=p["coral_deep"]),
            "label_sage": spec(self.label_size, self.label_size, 1.22, bold=True, color=p["sage_deep"]),
            "label_sky": spec(self.label_size, self.label_size, 1.22, bold=True, color=p["sky_deep"]),
            "label_on": spec(self.label_size, self.label_size, 1.18, bold=True, color=p["on_accent"], align="ctr"),
            "label_on_honey": spec(self.label_size, self.label_size, 1.18, bold=True, color=p["on_honey"], align="ctr"),
            "discussion": spec(max(disc[0], s_min + 4), max(disc[1], s_min), 1.26, bold=True, color=p["text"], balance=True),
            "divider": spec(max(54, s_min + 18), max(38, s_min), 1.1, bold=True, color=p["sage_deep"], max_lines=2),
            "meta": spec(20, 16, 1.3, color=p["muted"]),
            "caption": spec(14, 12, 1.28, color=p["muted"], max_lines=2),
            "footer": spec(13, 11, 1.2, color=p["muted"], max_lines=1),
            "kicker": spec(19, 17, 1.2, bold=True, color=p["on_accent"], max_lines=1, align="ctr"),
            "kicker_honey": spec(19, 17, 1.2, bold=True, color=p["on_honey"], max_lines=1, align="ctr"),
            "table_header": spec(max(s_min, 24), float(s_min), 1.18, bold=True, color=p["on_sky_deep"]),
            "table_body": spec(max(s_min, 24), float(s_min), 1.22, color=p["text"]),
        }
        roles = _roles(pal, FAMILY, FAMILY, "present")
        roles.update(mine)
        self.style = Style(
            key="storybook-lesson",
            label="Storybook Lesson",
            palette=pal,
            heading_family=FAMILY,
            body_family=FAMILY,
            roles=roles,
        )
        author = self.plan["teacher"] or "Skilland"
        return Deck("16:9", self.style, normalize(self.lang), title=plain(self.plan["title"]), author=author, slide_numbers=True)

    # ------------------------------------------------------------------ text & storybook art helpers

    def runs(self, text: str, *, bold=None, color=None) -> list:
        out, pos = [], 0
        for m in KEY.finditer(text):
            if m.start() > pos:
                out.append(Run(text[pos:m.start()], bold=bold, color=color))
            out.append(Run(m.group(1), bold=True, color=self.p["coral_deep"]))
            pos = m.end()
        if pos < len(text):
            out.append(Run(text[pos:], bold=bold, color=color))
        return out or [Run("")]

    def para(self, text: str, **kw) -> Paragraph:
        bold = kw.pop("bold", None)
        color = kw.pop("color", None)
        return Paragraph(self.runs(text, bold=bold, color=color), **kw)

    def spec(self, role):
        return self.deck.spec(role)

    def role(self, name: str, **changes) -> TypeSpec:
        return replace(self.deck.spec(name), **changes)

    def measure(self, paras, role, w: float, insets: Insets | None = None):
        ins = insets or Insets()
        frame = self.deck.frame(paras, role, insets=ins, name="probe")
        lay = self.deck.fit(frame, w, 4000, required=False)
        return lay.height / FILL + ins.top + ins.bottom + 1.0, lay

    def fits(self, paras, role, w: float, h: float, insets: Insets | None = None) -> bool:
        frame = self.deck.frame(paras, role, insets=insets or Insets(), name="probe")
        return self.deck.fit(frame, w, h, required=False).fits

    def text(self, slide, box, paras, role, name: str, **kw):
        if not isinstance(paras, list):
            paras = [paras]
        paras = [self.para(p) if isinstance(p, str) else p for p in paras]
        return self.deck.add_text(slide, box, paras, role, name=name, **kw)

    def add_art(self, slide, box, img, descr: str, name: str, back: bool = False):
        pic = self.deck.add_picture(slide, box, img, descr=plain(descr), fit="contain", name=name)
        pic.role = "decoration"
        if back:
            slide.elements.remove(pic)
            slide.elements.insert(1, pic)
        self.storybook_layers += 1
        return pic

    def slide(self, layout: str = "title_only", **info):
        s = self.deck.new_slide(layout, background=Fill(self.p["bg"]), **info)
        pic = self.deck.add_picture(s, (0, 0, W, H), self._paper_img, descr="Warm watercolor storybook paper", fit="cover", name="Storybook Paper")
        pic.role = "decoration"
        s.elements.remove(pic)
        s.elements.insert(0, pic)
        return s

    def notes(self, slide, items):
        items = [plain(i) for i in items if i]
        if items:
            self.deck.set_notes(slide, items)

    def cont(self, title: str, k: int) -> str:
        return title if k == 0 else continued(title, normalize(self.lang))

    def chunk(self, items: list, fits_fn, limit: int | None = None) -> list:
        limit = limit or self.plan["rules"]["bullets"]
        out, i = [], 0
        while i < len(items):
            n = min(limit, len(items) - i)
            while n > 1 and not fits_fn(items[i:i + n]):
                n -= 1
            out.append(items[i:i + n])
            i += n
        return out or [[]]

    def logo(self, slide):
        logo = self.plan.get("logo")
        if logo:
            self.deck.add_picture(slide, (W - 60 - 96, 26, 96, 32), logo["path"], descr=logo["alt"], fit="contain")
            logo["record"]["slides"] = logo["record"].get("slides", []) + [len(self.deck.slides)]

    def picture(self, slide, image, box, caption_box):
        self.deck.add_picture(slide, box, image["path"], descr=image["alt"], fit="contain")
        credit = image["credit"] + (" · " + image["license"] if image["license"] else "")
        self.text(slide, caption_box, [Paragraph([Run(credit)])], "caption", "Caption")
        image["record"]["slides"] = image["record"].get("slides", []) + [len(self.deck.slides)]

    def story_art(self, slide, name: str, box, descr: str):
        self.art_used.append(name)
        img = SA.storybook_art(name, self.p, self.seed + len(self.deck.slides))
        return self.add_art(slide, box, img, descr, f"Storybook Art {name}")

    def frame_box(
        self,
        slide,
        box,
        fill_key: str,
        border_key: str,
        name: str,
        *,
        fold_key: str | None = None,
        ribbon_key: str | None = None,
        dashed: bool = False,
        radius: float = 18.0,
    ):
        x, y, w, h = box
        p = self.p
        fold = p[fold_key] if fold_key else None
        ribbon = p[ribbon_key] if ribbon_key else None
        pad_t = 12.0 if ribbon else 4.0
        img = SA.story_frame(
            w, h, p[fill_key], p[border_key], p["shadow"],
            fold_hex=fold, ribbon_hex=ribbon, dashed=dashed, radius=radius,
        )
        return self.add_art(slide, (x - 4.0, y - pad_t, w + 12.0, h + pad_t + 8.0), img, f"{name} storybook frame", name, back=True)

    def pill(self, slide, box, text: str, bg_key: str = "coral_deep", role_name: str = "kicker", name: str = "Kicker"):
        return self.text(
            slide, box, [Paragraph([Run(text)], align="ctr")], role_name, name,
            anchor="ctr", insets=NO_INSETS, fill=Fill(self.p[bg_key]), geom="roundRect",
        )

    def page(
        self,
        title: str,
        cont: int = 0,
        tab: str | None = None,
        accent_key: str = "coral_fill",
        sub_key: str = "honey_fill",
        tab_bg: str = "coral_deep",
        honey_tab: bool = False,
        **info,
    ):
        s = self.slide(**info)
        # Keep x >= 60 to leave generous margin beside the bound book spine
        title_w = 840.0
        if tab:
            tab_role_name = "kicker_honey" if honey_tab else "kicker"
            tab_role = self.role(tab_role_name, align="ctr")
            tw = min(350.0, max(124.0, self.measure([Paragraph([Run(tab)])], tab_role, 2000)[1].lines[0].width + 36))
            th = float(max(36, math.ceil(tab_role.size * 1.2 / FILL) + 6))
            fill_key = "honey_fill" if honey_tab else tab_bg
            self.pill(s, (900 - tw, 40, tw, th), tab, bg_key=fill_key, role_name=tab_role_name, name="Kicker")
            title_w = 840.0 - tw - 18.0
        self.deck.add_title(s, plain(self.cont(title, cont)), box=(60, 114 - self.title_h, title_w, self.title_h), role="title", anchor="b")
        ul_w = min(title_w, 410.0)
        ul = SA.watercolor_underline(ul_w, self.p[accent_key], self.p[sub_key])
        self.add_art(s, (60, 113, ul_w, 18), ul, "Watercolor brush underline", "Watercolor Underline")
        return s

    def _minutes(self) -> str:
        d = self.plan["duration"]
        if d is None:
            return ""
        return label("minutes", self.lang, n=int(d) if float(d).is_integer() else d)


# --------------------------------------------------------------------------- exercise layout


class ExerciseLayout:
    ROW_INSETS = Insets(6.0, 0, 6.0, 0)

    def __init__(self, kit: StorybookKit) -> None:
        self.k = kit

    def _q_role(self, size_pt: float | None = None):
        return "question" if size_pt is None else self.k.role("question", size=float(size_pt))

    def _pick_size(self, ex: dict, w: float, h: float):
        k = self.k
        pref = k.spec("question").size
        if self.need(ex, w, pref) <= h + 0.5:
            return pref
        if k.body_min < pref and self.need(ex, w, float(k.body_min)) <= h + 0.5:
            return float(k.body_min)
        return pref

    def parts(self, ex: dict, w: float, size_pt: float | None = None) -> dict:
        k = self.k
        qrole = self._q_role(size_pt)
        q_h, _ = k.measure([k.para(ex["question"])], qrole, w)
        items = choice_items(ex, k.lang)
        m = k.marker
        gutter = 36.0
        rows = []
        ins = self.ROW_INSETS
        left_w = 0.0
        if items:
            col_w = (w - 2 * gutter) / 2
            text_w2 = col_w - m - 12
            one = k.measure([Paragraph([Run("Ag")])], qrole, 400, ins)[0]

            def tall(t, tw):
                return max(k.measure([k.para(t, bold=b)], qrole, tw, ins)[0] for b in (None, True))

            two_cols = all(tall(t, text_w2) <= one + 0.5 for _l, t in items)
            if two_cols:
                for r in range(0, len(items), 2):
                    rows.append([(i, items[i]) for i in range(r, min(r + 2, len(items)))])
                heights = [max(one, m + 6)] * len(rows)
            else:
                text_w1 = w - gutter - m - 12
                rows = [[(i, it)] for i, it in enumerate(items)]
                heights = [max(tall(it[1], text_w1), m + 6) for it in items]
        elif ex["type"] == "match":
            rows = [[left, right] for left, right in match_rows(ex)]
            natural = max(k.measure([k.para(left)], qrole, 4000, ins)[1].lines[0].width for left, _r in rows)
            left_w = min((w - 24) / 2, natural / 0.95 + 16)
            heights = [
                max(k.measure([k.para(left)], qrole, left_w, ins)[0],
                    k.measure([k.para(right)], qrole, w - 24 - left_w, ins)[0])
                for left, right in rows
            ]
        else:
            heights = []
        a_lines = 0
        if not items or correct_index(ex) is None:
            _a_h, a_lay = k.measure([k.para(ex["answer"])], "answer", w - gutter)
            a_lines = max(1, len(a_lay.lines))
        lines = ex["lines"] if not items and ex["type"] != "match" else 0
        return {
            "q_h": q_h, "rows": rows, "row_heights": heights, "left_w": left_w,
            "two_cols": bool(items) and bool(rows) and len(rows[0]) == 2,
            "a_lines": a_lines, "lines": lines, "gutter": gutter, "qrole": qrole,
        }

    def height(self, ex: dict, w: float, answers: bool, size_pt: float | None = None) -> float:
        parts = self.parts(ex, w, size_pt)
        h = parts["q_h"] + (8 + sum(parts["row_heights"]) if parts["rows"] else 0)
        pitch = self.k.pitch
        if answers and parts["a_lines"]:
            h += 12 + parts["a_lines"] * pitch
        elif not answers and parts["lines"]:
            h += 12 + parts["lines"] * pitch
        return h

    def need(self, ex: dict, w: float, size_pt: float | None = None) -> float:
        return max(self.height(ex, w, False, size_pt), self.height(ex, w, True, size_pt))

    def check(self, ex: dict, w: float, h: float):
        sz = self._pick_size(ex, w, h)
        need = self.need(ex, w, sz)
        if need > h + 0.5:
            raise FitError(
                f"Practice {ex['n']} needs {need:.0f} pt of {h:.0f} pt on one slide at {sz:g} pt; "
                "shorten the question, choices or answer, or split into two exercises",
                where=f"Practice {ex['n']}", needed=need, available=h,
            )
        return sz

    def draw(self, slide, ex: dict, x: float, y: float, w: float, h: float, answers: bool):
        k, p = self.k, self.k.p
        sz = self.check(ex, w, h)
        parts = self.parts(ex, w, sz)
        qrole = parts["qrole"]
        n = ex["n"]
        k.text(slide, (x, y, w, parts["q_h"]), [k.para(ex["question"])], qrole, f"Question {n}")
        cy = y + parts["q_h"] + 8
        m = k.marker
        gutter = parts["gutter"]
        correct = correct_index(ex)
        ins = self.ROW_INSETS
        badge_strokes = (p["coral_fill"], p["sky_fill"], p["honey_fill"], p["sage_fill"])
        badge_tints = (p["tint_coral"], p["tint_sky"], p["tint_honey"], p["tint_sage"])
        if parts["rows"] and ex["type"] != "match":
            col_w = (w - 2 * gutter) / 2 if parts["two_cols"] else w - gutter
            spec = k.spec(qrole)
            pitch_q = round(spec.size * spec.line_factor * 2) / 2
            for row, rh in zip(parts["rows"], parts["row_heights"]):
                for c, (i, (lt, text)) in enumerate(row):
                    cx = x + gutter + c * (col_w + gutter)
                    single = rh <= m + 6.5 or rh <= pitch_q / FILL + 1.5
                    my = cy + (rh - m) / 2 if single else cy + pitch_q / 2 - m / 2
                    chosen = answers and i == correct
                    fill = Fill(p["sage_deep"]) if chosen else Fill(badge_tints[i % 4])
                    stroke = Stroke(p["sage_deep"] if chosen else badge_strokes[i % 4], 2.2)
                    role = "label_on" if chosen else "label"
                    if lt:
                        k.text(slide, (cx, my, m, m), [Paragraph([Run(lt)], align="ctr")], role, f"Label {n}{letter(i)}",
                               anchor="ctr", insets=NO_INSETS, fill=fill, stroke=stroke, geom="ellipse")
                    else:
                        k.deck.add_shape(slide, (cx, my, m, m), "roundRect", fill=fill, stroke=stroke, name=f"Mark {n}{i}")
                    if chosen:
                        tk = SA.storybook_tick(28, p["sage_deep"], p["sage_fill"])
                        k.add_art(slide, (cx - 34, my + (m - 28) / 2, 28, 28), tk, "Watercolor checkmark", f"Tick {n}")
                    name = f"Answer {n}" if chosen else f"Choice {n}{letter(i)}"
                    ans_color = p["sage_deep"] if chosen else None
                    k.text(slide, (cx + m + 12, cy, col_w - m - 12, rh),
                           [k.para(text, bold=True if chosen else None, color=ans_color)], qrole, name,
                           anchor="ctr" if single else "t", insets=ins)
                cy += rh
        elif ex["type"] == "match":
            left_w = parts["left_w"]
            for r, ((left, right), rh) in enumerate(zip(parts["rows"], parts["row_heights"])):
                k.text(slide, (x, cy, left_w, rh), [k.para(left)], qrole, f"Match {n}L{r + 1}", insets=ins)
                k.text(slide, (x + left_w + 24, cy, w - 24 - left_w, rh), [k.para(right)], qrole, f"Match {n}R{r + 1}", insets=ins)
                cy += rh
        pitch = k.pitch
        if answers and parts["a_lines"]:
            first_rule = cy + 12 + pitch - 4
            size = k.spec("answer").size
            ay = first_rule - 2 - (pitch - 0.2 * size) - 3.6
            ah = parts["a_lines"] * pitch / FILL + 8
            k.text(slide, (x + gutter, ay, w - gutter, ah), [k.para(ex["answer"])], "answer", f"Answer {n}")
            for i in range(parts["a_lines"]):
                div = SA.dotted_divider(w - gutter, p["sage_fill"])
                k.add_art(slide, (x + gutter, first_rule + i * pitch + 2, w - gutter, 10), div, "Storybook answer line", f"Rule {n}-{i}")
        elif not answers and parts["lines"]:
            first_rule = cy + 12 + pitch - 4
            for i in range(parts["lines"]):
                ry = first_rule + i * pitch
                if ry > y + h + 4:
                    break
                div = SA.dotted_divider(w - gutter, p["rule"])
                k.add_art(slide, (x + gutter, ry + 2, w - gutter, 10), div, "Storybook writing line", f"Line {n}-{i}")


def _exercise_groups(kit: StorybookKit, exercises: list, ex_layout: ExerciseLayout) -> list:
    groups, i = [], 0
    while i < len(exercises):
        if (i + 1 < len(exercises)
                and ex_layout.need(exercises[i], 362) <= 280
                and ex_layout.need(exercises[i + 1], 362) <= 280):
            groups.append(exercises[i:i + 2])
            i += 2
        else:
            groups.append(exercises[i:i + 1])
            i += 1
    return groups


# --------------------------------------------------------------------------- slide builders


def build_deck(plan: dict) -> StorybookKit:
    k = StorybookKit(plan)
    ex_layout = ExerciseLayout(k)

    _build_cover(k)
    if plan["objectives"]:
        _build_objectives(k, plan["objectives"])
    if plan["warmup"]:
        _build_warmup(k, plan["warmup"], plan.get("warmup_minutes"))
    for i, c in enumerate(plan["concepts"]):
        if c["points"] or c["image"] or c["takeaway"] or c["story_scene"] or not (c["steps"] or c["myth"] or c["table"]):
            _build_concept(k, c, i)
        if c["table"]:
            _build_table_slide(k, c, i)
        if c["steps"]:
            _build_diagram(k, c, i)
        if c["myth"]:
            _build_myth_fact(k, c, i)
    for a in plan["activities"]:
        _build_activity(k, a)
    for i, e in enumerate(plan["examples"], 1):
        _build_example(k, e, i)
    if plan["exercises"]:
        _build_practice(k, ex_layout, plan["exercises"], answers=False)
    if plan["summary"]:
        _build_summary(k, plan["summary"])
    if plan["homework"] or plan.get("family_tip"):
        _build_homework(k, plan["homework"], plan.get("family_tip") or "")
    if plan["exercises"] and plan["answers_in_deck"]:
        _build_divider(k)
        _build_practice(k, ex_layout, plan["exercises"], answers=True)

    return k


def _build_cover(k: StorybookKit):
    p, plan = k.p, k.plan
    s = k.slide("title", no_footer=True, component="cover")
    # Warm bound storybook cover spread with folded corner ear & top ribbon tab
    k.frame_box(s, (50, 44, 862, 444), "surface", "coral_fill", "Cover Frame",
                fold_key="honey_fill", ribbon_key="sage_fill", radius=22.0)

    # Gentle watercolor accent stars near character medallion
    st1 = SA.storybook_star(34, p["honey_fill"], p["outline"])
    st2 = SA.storybook_star(26, p["coral_fill"], p["outline"])
    k.add_art(s, (852, 86, 34, 34), st1, "Storybook sparkle star", "Cover Star 1")
    k.add_art(s, (834, 412, 26, 26), st2, "Storybook accent star", "Cover Star 2")

    kicker = " · ".join(v for v in (plan["subject"], plan["grade"], k._minutes()) if v)
    if kicker:
        tw = min(580.0, max(190.0, k.measure([Paragraph([Run(kicker)])], "kicker_honey", 2000)[1].lines[0].width + 42))
        k.pill(s, (82, 88, tw, k.tag_h), kicker, bg_key="honey_fill", role_name="kicker_honey", name="Kicker")

    k.deck.add_title(s, plain(plan["title"]), box=(82, 148, 566, 174), role="cover_title", anchor="t")
    ul = SA.watercolor_underline(338, p["coral_fill"], p["sage_fill"])
    k.add_art(s, (82, 330, 338, 18), ul, "Watercolor brush underline", "Cover Underline")

    meta_paras = []
    if plan.get("subtitle"):
        meta_paras.append(Paragraph([Run(plan["subtitle"], bold=True, color=p["text"])]))
    meta = " · ".join(v for v in (plan["teacher"], plan["school"], plan["date"]) if v)
    if meta:
        meta_paras.append(Paragraph([Run(meta)]))
    if meta_paras:
        k.text(s, (82, 360, 588, 98), meta_paras, "meta", "Meta")

    # Right-side leafy storybook medallion + original character + companion prop
    char_name = plan.get("character") or "little-fox"
    med = SA.storybook_medallion(202, p["coral_fill"], p["tint_coral"], p["sage_fill"], double=True)
    k.add_art(s, (674, 152, 202, 202), med, "Storybook character medallion", "Cover Medallion")
    k.story_art(s, char_name, (698, 176, 154, 154), f"Original storybook character: {char_name}")

    sub_art = next((c["art"] for c in plan["concepts"] if c.get("art") and c["art"] != char_name), "compass-star")
    k.story_art(s, sub_art, (648, 338, 70, 70), f"Original storybook companion prop: {sub_art}")

    k.logo(s)
    k.variants.append("cover")


def _build_objectives(k: StorybookKit, objectives: list):
    p, lang = k.p, k.lang
    ring_cols = (
        ("coral_fill", "tint_coral", "coral_deep"),
        ("sage_fill", "tint_sage", "sage_deep"),
        ("sky_fill", "tint_sky", "sky_deep"),
        ("plum_fill", "tint_plum", "plum_deep"),
    )
    box_w = 708.0
    box_h = 326.0

    def item_h(text: str) -> float:
        return max(k.marker + 14.0, k.measure([k.para(text)], "body", box_w)[0] + 10.0)

    def fits_chunk(chunk):
        return sum(item_h(t) for t in chunk) + max(0, len(chunk) - 1) * 14.0 <= box_h

    chunks = k.chunk(objectives, fits_chunk)
    offset = 0
    for ci, chunk in enumerate(chunks):
        s = k.page(label("objectives", lang), ci, accent_key="coral_fill", sub_key="sage_fill", component="objectives")
        k.frame_box(s, (56, 140, 848, 344), "surface", "rule", "Objectives Frame",
                    fold_key="tint_honey", ribbon_key="honey_fill", radius=20.0)
        y = 158.0
        for idx, text in enumerate(chunk):
            num = offset + idx + 1
            col_key, tint_key, ink_key = ring_cols[(num - 1) % len(ring_cols)]
            rh = item_h(text)
            m = k.marker
            med = SA.storybook_medallion(m + 12, p[col_key], p[tint_key], p["sage_fill"], double=False)
            k.add_art(s, (76, y + 2, m + 12, m + 12), med, f"Chapter goal {num} medallion", f"Obj Medallion {num}")
            k.text(s, (82, y + 8, m, m), [Paragraph([Run(str(num))], align="ctr")],
                   k.role("label", color=p[ink_key], align="ctr"), f"Label {num}", anchor="ctr", insets=NO_INSETS)
            k.text(s, (146, y + 4, box_w, rh), [k.para(text)], "body", f"Point {num}")
            y += rh + 14.0
        if ci == 0:
            k.story_art(s, "compass-star", (818, 404, 72, 72), "Storybook compass star prop")
        offset += len(chunk)
    k.variants.append("objectives")


def _build_warmup(k: StorybookKit, text: str, minutes):
    lang = k.lang
    tab = label("minutes", lang, n=int(minutes) if float(minutes).is_integer() else minutes) if minutes else None
    s = k.page(label("warmup", lang), tab=tab, accent_key="honey_fill", sub_key="coral_fill", honey_tab=True, component="warmup")
    k.frame_box(s, (62, 158, 836, 294), "tint_honey", "honey_fill", "Warmup Frame",
                fold_key="coral_fill", ribbon_key="coral_fill", dashed=True, radius=22.0)
    k.story_art(s, "book-sprite", (88, 236, 112, 112), "Original storybook sprite character")
    k.text(s, (218, 184, 646, 240), [k.para(text)], "discussion", "Body", anchor="ctr")
    k.variants.append("warmup")


def _build_concept(k: StorybookKit, c: dict, index: int):
    p, lang = k.p, k.lang
    items = c["points"] or [c["title"]]
    note_txt = c.get("takeaway") or c.get("story_scene") or ""
    is_scene = bool(c.get("story_scene")) and not bool(c.get("takeaway"))
    has_note = bool(note_txt)
    text_w = 524.0 if c["image"] else (610.0 if c["art"] else 804.0)
    note_w = 844.0
    note_h = 0.0
    if has_note:
        tw_inner = note_w - 44.0
        n_role = "scene_body" if is_scene else "takeaway_body"
        th_m, _ = k.measure([k.para(note_txt)], n_role, tw_inner)
        note_h = max(86.0, min(156.0, th_m + 34.0))
    box_h = (490.0 - note_h - 32.0 - 140.0) if has_note else 334.0

    def paras(chunk):
        return [k.para(t, bullet="•") for t in chunk]

    chunks = k.chunk(items, lambda ch: k.fits(paras(ch), "body", text_w, box_h - 12.0))
    themes = (
        ("coral_fill", "honey_fill", "tint_coral", "coral_deep"),
        ("sage_fill", "honey_fill", "tint_sage", "sage_deep"),
        ("sky_fill", "coral_fill", "tint_sky", "sky_deep"),
        ("plum_fill", "honey_fill", "tint_plum", "plum_deep"),
    )
    accent_key, sub_key, tint_key, deep_key = themes[index % len(themes)]
    for ci, chunk in enumerate(chunks):
        s = k.page(c["title"], ci, accent_key=accent_key, sub_key=sub_key, component="concept")
        cur_has_note = (ci == 0 and has_note)
        cur_box_h = box_h if cur_has_note else 334.0
        k.frame_box(s, (58, 140, text_w + 32.0, cur_box_h), "surface", accent_key, f"Concept Frame {index + 1}",
                    fold_key=tint_key, radius=18.0)
        k.text(s, (76, 148, text_w, cur_box_h - 12.0), paras(chunk), "body", "Body")

        if cur_has_note:
            ty = 490.0 - note_h
            k.frame_box(s, (58, ty, note_w, note_h), tint_key, accent_key, f"Story Note Frame {index + 1}", dashed=True, radius=16.0)
            tag_txt = label("scene" if is_scene else "takeaway", lang)
            tw_p = min(250.0, max(136.0, k.measure([Paragraph([Run(tag_txt)])], "kicker", 2000)[1].lines[0].width + 30))
            k.pill(s, (78, ty - 15.0, tw_p, 30.0), tag_txt, bg_key=deep_key, role_name="kicker", name="Kicker")
            n_role = "scene_body" if is_scene else "takeaway_body"
            n_name = "Scene Text" if is_scene else "Takeaway Body"
            k.text(s, (80, ty + 22.0, note_w - 44.0, note_h - 26.0), [k.para(note_txt)], n_role, n_name)

        if ci == 0 and c["image"]:
            pic_card_h = cur_box_h
            k.frame_box(s, (622, 140, 280, pic_card_h), "surface", accent_key, "Picture Frame", ribbon_key=sub_key, radius=18.0)
            k.picture(s, c["image"], (638, 154, 248, max(120.0, pic_card_h - 72.0)), (638, 140 + pic_card_h - 52.0, 248, 44.0))
        elif ci == 0 and c["art"]:
            ring_d = min(184.0, max(136.0, cur_box_h - 14.0))
            art_d = ring_d * 0.78
            rx = 716.0 + (186.0 - ring_d) * 0.5
            ry = 140.0 + (cur_box_h - ring_d) * 0.5
            med = SA.storybook_medallion(ring_d, p[accent_key], p[tint_key], p["sage_fill"], double=True)
            k.add_art(s, (rx, ry, ring_d, ring_d), med, "Storybook concept medallion", "Concept Medallion")
            k.story_art(s, c["art"], (rx + (ring_d - art_d) * 0.5, ry + (ring_d - art_d) * 0.5, art_d, art_d), f"Original storybook art: {c['art']}")
        k.notes(s, [c["notes"]])
    k.variants.append("concept")


def _build_table_slide(k: StorybookKit, c: dict, index: int):
    p, tbl = k.p, c["table"]
    cols = tbl["columns"]
    rows = tbl["rows"]
    col_count = len(cols)
    total_w = 838.0
    ins = Insets(8.0, 5.0, 8.0, 5.0)

    min_ws, pref_ws = [], []
    for ci in range(col_count):
        col_texts = [cols[ci]] + [r[ci] for r in rows]
        longest_word = max(
            (k.measure([Paragraph([Run(w)])], "table_body", 4000, ins)[1].lines[0].width
             for txt in col_texts for w in (plain(txt).split() or [plain(txt)])),
            default=40.0,
        )
        nat = max(
            (k.measure([Paragraph([Run(plain(txt))])], "table_body", 4000, ins)[1].lines[0].width
             for txt in col_texts),
            default=60.0,
        )
        min_ws.append(longest_word / 0.92 + ins.left + ins.right + 10.0)
        pref_ws.append(max(min_ws[-1], min(360.0, nat / 0.92 + ins.left + ins.right + 12.0)))

    if sum(min_ws) <= total_w:
        extra = total_w - sum(min_ws)
        gaps = [max(0.0, pw - mw) for pw, mw in zip(pref_ws, min_ws)]
        gsum = sum(gaps) or 1.0
        col_w = [mw + extra * (g / gsum) for mw, g in zip(min_ws, gaps)]
    else:
        col_w = [total_w / col_count] * col_count

    def row_height(cells: list[str], role: str) -> float:
        hs = []
        for cell, cw in zip(cells, col_w):
            h, _lay = k.measure([k.para(cell, bold=(role == "table_header"))], role, cw, ins)
            hs.append(h)
        return max(46.0 if role == "table_header" else 42.0, max(hs) + 6.0)

    hdr_h = row_height(cols, "table_header")
    body_hs = [row_height(r, "table_body") for r in rows]
    cap_reserve = 42.0 if tbl.get("caption") else 0.0
    max_table_h = 336.0 - cap_reserve

    pages, cur_rows, cur_hs = [], [], []
    used = hdr_h
    for r, rh in zip(rows, body_hs):
        if cur_rows and used + rh > max_table_h:
            pages.append((cur_rows, cur_hs))
            cur_rows, cur_hs, used = [r], [rh], hdr_h + rh
        else:
            cur_rows.append(r)
            cur_hs.append(rh)
            used += rh
    if cur_rows:
        pages.append((cur_rows, cur_hs))

    border = Stroke(p["rule"], 1.3)
    hdr_bottom = Stroke(p["coral_fill"], 2.6)
    for pi, (p_rows, p_hs) in enumerate(pages):
        s = k.page(c["title"], pi, tab=label("table_label", k.lang), accent_key="sky_fill", sub_key="coral_fill", tab_bg="sky_deep", component="table")
        all_rows = [cols] + p_rows
        all_hs = [hdr_h] + p_hs
        cell_grid = []
        for r_i, (row, rh) in enumerate(zip(all_rows, all_hs)):
            role = "table_header" if r_i == 0 else "table_body"
            fill = Fill(p["sky_deep"]) if r_i == 0 else Fill(p["surface"] if r_i % 2 == 1 else p["tint_sky"])
            cell_row = []
            for c_i, (cell_txt, cw) in enumerate(zip(row, col_w)):
                txt_color = p["on_sky_deep"] if r_i == 0 else None
                frame = k.deck.frame([k.para(cell_txt, bold=(r_i == 0), color=txt_color)], role, insets=ins, anchor="ctr",
                                     name=f"Cell {r_i + 1},{c_i + 1}")
                k.deck.fit(frame, cw, rh, where=f"Table {index + 1} row {r_i + 1} col {c_i + 1}")
                borders = {"l": border, "r": border, "t": border, "b": hdr_bottom if r_i == 0 else border}
                cell_row.append(Cell(text=frame, fill=fill, borders=borders, anchor="ctr"))
            cell_grid.append(cell_row)
        total_h = sum(all_hs)
        table = Table(
            x=62.0, y=148.0, w=total_w, h=total_h, name=f"Table {index + 1}",
            col_widths=col_w, row_heights=all_hs, rows=cell_grid, header_rows=1,
        )
        k.deck.add_table(s, table)
        if tbl.get("caption") and pi == len(pages) - 1:
            k.text(s, (62.0, 148.0 + total_h + 10.0, total_w, 38.0), [Paragraph([Run(tbl["caption"])])], "caption", "Caption")
        k.notes(s, [c["notes"]])
    k.variants.append("table")


def _build_diagram(k: StorybookKit, c: dict, index: int):
    p, steps = k.p, c["steps"]
    s = k.page(c["title"], tab=label("diagram", k.lang), accent_key="sage_fill", sub_key="honey_fill", tab_bg="sage_deep", component="diagram")
    n = len(steps)
    accents = (
        ("coral_fill", "tint_coral", "coral_deep"),
        ("honey_fill", "tint_honey", "honey_ink"),
        ("sage_fill", "tint_sage", "sage_deep"),
        ("sky_fill", "tint_sky", "sky_deep"),
    )
    lab_role = k.role("label", size=float(max(k.s_min, 22)), min_size=float(k.s_min), align="ctr")

    if n >= 5:
        top_n = (n + 1) // 2
        row_groups = [steps[:top_n], steps[top_n:]]
        d = 84.0
        row_cys = [196.0, 368.0]
        step_idx = 0
        for r_i, grp in enumerate(row_groups):
            gn = len(grp)
            pitch = min(278.0, 834.0 / gn)
            start = (W + 16.0 - pitch * gn) / 2
            cy = row_cys[r_i]
            label_w = pitch - 16.0
            lab_h = min(84.0, max(k.measure([Paragraph([Run(plain(st["label"]))], align="ctr")], lab_role, label_w)[0] for st in grp))
            for i, st in enumerate(grp):
                cx = start + pitch * (i + 0.5)
                col_key, tint_key, ink_key = accents[step_idx % len(accents)]
                med = SA.storybook_medallion(d, p[col_key], p[tint_key], p["sage_fill"], double=False)
                k.add_art(s, (cx - d / 2, cy - d / 2, d, d), med, f"Step {step_idx + 1} storybook badge", f"Step Medallion {step_idx + 1}")
                if st["art"]:
                    k.story_art(s, st["art"], (cx - 31, cy - 31, 62, 62), st["label"])
                else:
                    k.text(s, (cx - 24, cy - 24, 48, 48), [Paragraph([Run(str(step_idx + 1))], align="ctr")],
                           k.role("label", color=p[ink_key], align="ctr"), f"Label {step_idx + 1}N", anchor="ctr", insets=NO_INSETS)
                k.text(s, (cx - label_w / 2, cy + d / 2 + 6, label_w, lab_h),
                       [Paragraph(k.runs(st["label"]), align="ctr")], lab_role, f"Label {step_idx + 1}")
                if i + 1 < gn:
                    aw = max(28.0, pitch - d - 12)
                    arr = SA.storybook_arrow(aw, 22.0, p["honey_fill"], p["outline"])
                    k.add_art(s, (cx + d / 2 + 6, cy - 11, aw, 22), arr, "Storybook arrow", f"Arrow {step_idx + 1}")
                step_idx += 1
        div = SA.dotted_divider(810.0, p["rule"])
        k.add_art(s, (74, 312.0, 810, 10), div, "Storybook dotted divider", "Diagram Rule")
    else:
        x0, x1 = 62.0, 902.0
        pitch = min(214.0, (x1 - x0) / n)
        start = (W + 16.0 - pitch * n) / 2
        d = 118.0
        cy = 232.0
        label_w = pitch - 14
        lab_h = min(144.0, max(k.measure([Paragraph([Run(plain(st["label"]))], align="ctr")], lab_role, label_w)[0] for st in steps))
        for i, st in enumerate(steps):
            cx = start + pitch * (i + 0.5)
            col_key, tint_key, ink_key = accents[i % len(accents)]
            med = SA.storybook_medallion(d, p[col_key], p[tint_key], p["sage_fill"], double=True)
            k.add_art(s, (cx - d / 2, cy - d / 2, d, d), med, f"Step {i + 1} storybook medallion", f"Step Medallion {i + 1}")
            if st["art"]:
                k.story_art(s, st["art"], (cx - 44, cy - 44, 88, 88), st["label"])
            else:
                k.text(s, (cx - 28, cy - 28, 56, 56), [Paragraph([Run(str(i + 1))], align="ctr")],
                       k.role("title", color=p[ink_key], align="ctr"), f"Label {i + 1}N", anchor="ctr", insets=NO_INSETS)
            k.text(s, (cx - label_w / 2, cy + d / 2 + 12, label_w, lab_h), [Paragraph(k.runs(st["label"]), align="ctr")],
                   lab_role, f"Label {i + 1}")
            if i + 1 < n:
                aw = max(28.0, pitch - d - 8)
                arr = SA.storybook_arrow(aw, 24.0, p["honey_fill"], p["outline"])
                k.add_art(s, (cx + d / 2 + 4, cy - 12, aw, 24), arr, "Storybook arrow", f"Arrow {i + 1}")
        div = SA.dotted_divider(810.0, p["rule"])
        k.add_art(s, (74, min(482.0, cy + d / 2 + 12 + lab_h + 14), 810, 10), div, "Storybook dotted divider", "Diagram Rule")
    k.notes(s, [c["notes"]])
    k.variants.append(f"diagram:{n}")


def _build_myth_fact(k: StorybookKit, c: dict, index: int):
    p, lang = k.p, k.lang
    s = k.page(c["title"], accent_key="coral_fill", sub_key="sage_fill", component="myth-fact")
    cards = [
        ((60, 156, 400, 322), "myth", c["myth"], "coral_fill", "coral_deep", "tint_coral", True),
        ((502, 156, 400, 322), "fact", c["fact"], "sage_fill", "sage_deep", "tint_sage", False),
    ]
    for (x, y, w, h), key, text, border_key, pill_key, tint_key, is_dashed in cards:
        k.frame_box(s, (x, y, w, h), tint_key, border_key, f"{key.title()} Frame", dashed=is_dashed, radius=20.0)
        tag = label(key, lang)
        tw = min(w - 36, max(164.0, k.measure([Paragraph([Run(tag)])], "label_on", 2000)[1].lines[0].width + 38))
        k.pill(s, (x + 22, y - 18, tw, k.tag_h), tag, bg_key=pill_key, role_name="label_on", name=f"Label {key.title()}")
        k.text(s, (x + 24, y + 36, w - 48, h - 80), [k.para(text)], "question", f"{key.title()} Text")
        if key == "fact":
            tk = SA.storybook_tick(36, p["sage_deep"], p["sage_fill"])
            k.add_art(s, (x + w - 54, y + h - 52, 36, 36), tk, "Fact watercolor checkmark", "Fact Tick")
    arr = SA.storybook_arrow(36, 24, p["honey_fill"], p["outline"])
    k.add_art(s, (463, 304, 36, 24), arr, "Myth to fact arrow", "Myth Arrow")
    k.notes(s, [c["notes"]])
    k.variants.append("myth-fact")


def _build_activity(k: StorybookKit, a: dict):
    lang = k.lang
    items = [f"{i}. {t}" for i, t in enumerate(a["steps"], 1)]
    if a["materials"]:
        items.append(label("materials", lang, x=", ".join(a["materials"])))
    if not items:
        items = [a["name"]]
    chunks = k.chunk(items, lambda ch: k.fits([k.para(t) for t in ch], "body", 782, 316), limit=5)
    for ci, chunk in enumerate(chunks):
        s = k.page(a["name"], ci, tab=activity_tab(a["type"], a["minutes"], lang), accent_key="sage_fill", sub_key="honey_fill", tab_bg="sage_deep", component="activity")
        k.frame_box(s, (58, 144, 844, 336), "surface", "sage_fill", "Activity Frame",
                    fold_key="tint_sage", ribbon_key="coral_fill", radius=20.0)
        k.text(s, (80, 160, 782, 312), [k.para(t) for t in chunk], "body", "Body")
        k.notes(s, [a["notes"]])
    k.variants.append("activity")


def _build_example(k: StorybookKit, e: dict, n: int):
    lang = k.lang
    s = k.page(label("example", lang, n=n), accent_key="sky_fill", sub_key="honey_fill", component="example")
    q_h, _ = k.measure([k.para(e["question"])], "question", 788)
    q_box_h = max(64.0, q_h + 22.0)
    k.frame_box(s, (60, 140, 840, q_box_h), "tint_sky", "sky_fill", f"Example Frame {n}", radius=18.0)
    k.text(s, (82, 151, 788, q_h + 4), [k.para(e["question"])], "question", f"Example {n}")

    y = 140 + q_box_h + 16
    ans_text = label("answer_is", lang, a=e["answer"])
    ans_h, _ = k.measure([k.para(ans_text)], "answer", 788)
    ans_box_h = max(56.0, ans_h + 18.0)
    avail = max(80.0, 488.0 - y - ans_box_h - 14.0)
    if e["steps"]:
        step_paras = [k.para(f"{i}. {t}") for i, t in enumerate(e["steps"], 1)]
        if k.fits(step_paras, "body", 812, avail):
            k.text(s, (76, y, 812, avail), step_paras, "body", f"Step {n}")
        else:
            s2 = k.page(label("example", lang, n=n), 1, accent_key="sky_fill", sub_key="honey_fill", component="example-steps")
            k.text(s2, (76, 148, 812, 326), step_paras, "body", f"Step {n}")
    ans_y = 488.0 - ans_box_h
    k.frame_box(s, (60, ans_y, 840, ans_box_h), "tint_sage", "sage_fill", f"Example Answer Frame {n}", dashed=True, radius=16.0)
    k.text(s, (82, ans_y + 9, 788, ans_h + 4), [k.para(ans_text)], "answer", f"Example Answer {n}")
    k.notes(s, [e["notes"]])
    k.variants.append("example")


def _build_practice(k: StorybookKit, ex_layout: ExerciseLayout, exercises: list, answers: bool):
    lang = k.lang
    groups = _exercise_groups(k, exercises, ex_layout)
    title = label("answers" if answers else "practice_title", lang)
    accent_key = "sage_fill" if answers else "coral_fill"
    fill_key = "tint_sage" if answers else "surface"
    for g in groups:
        s = k.page(title, accent_key=accent_key, sub_key="honey_fill", component="answers" if answers else "practice")
        boxes = [(60, 154, 840, 330)] if len(g) == 1 else [(60, 154, 408, 330), (492, 154, 408, 330)]
        for ex, (x, y, w, h) in zip(g, boxes):
            k.frame_box(s, (x, y, w, h), fill_key, accent_key, f"Practice Frame {ex['n']}", radius=20.0)
            tab = label("practice", lang, n=ex["n"])
            if ex["generated"]:
                tab += " · " + label("draft_short", lang)
            role_n = "kicker" if answers else "kicker_honey"
            bg_k = "sage_deep" if answers else "honey_fill"
            tw = min(w - 36, max(145.0, k.measure([Paragraph([Run(tab)])], role_n, 2000)[1].lines[0].width + 36))
            th = float(max(36, math.ceil(k.spec(role_n).size * 1.2 / FILL) + 6))
            k.pill(s, (x + 20, y - th / 2, tw, th), tab, bg_key=bg_k, role_name=role_n, name="Kicker")
            ex_layout.draw(s, ex, x + 22, y + 30, w - 44, h - 42, answers)
        if answers:
            k.notes(s, [label("why", lang, x=ex["explanation"]) for ex in g if ex["explanation"]])
    k.variants.append("answers" if answers else "practice")


def _build_summary(k: StorybookKit, items: list):
    lang = k.lang
    chunks = k.chunk(items, lambda ch: k.fits([k.para(t, bullet="•") for t in ch], "body", 672, 290))
    for ci, chunk in enumerate(chunks):
        s = k.page(label("summary", lang), ci, accent_key="sage_fill", sub_key="honey_fill", component="summary")
        k.frame_box(s, (60, 144, 840, 332), "tint_sage", "sage_fill", "Summary Frame",
                    fold_key="honey_fill", ribbon_key="honey_fill", dashed=True, radius=22.0)
        k.text(s, (86, 166, 672, 290), [k.para(t, bullet="•") for t in chunk], "body", "Body")
        k.story_art(s, "story-ribbon", (774, 352, 112, 112), "Storybook ribbon medal prop")
    k.variants.append("summary")


def _build_homework(k: StorybookKit, items: list, family_tip: str):
    lang = k.lang
    use_items = items or [family_tip]
    has_tip = bool(family_tip) and bool(items)
    tip_h = 0.0
    if has_tip:
        th_m, _ = k.measure([k.para(family_tip)], "takeaway_body", 800.0)
        tip_h = max(86.0, min(168.0, th_m + 36.0))
    box_h = (490.0 - tip_h - 30.0 - 144.0) if has_tip else 334.0
    chunks = k.chunk(use_items, lambda ch: k.fits([k.para(t, bullet="•") for t in ch], "body", 608, box_h - 20.0))
    for ci, chunk in enumerate(chunks):
        s = k.page(label("homework", lang), ci, accent_key="coral_fill", sub_key="sky_fill", component="homework")
        cur_tip = (ci == 0 and has_tip)
        cur_h = box_h if cur_tip else 334.0
        k.frame_box(s, (58, 144, 644, cur_h), "surface", "coral_fill", "Homework Frame",
                    ribbon_key="sky_fill", radius=20.0)
        k.text(s, (80, 158, 608, cur_h - 20.0), [k.para(t, bullet="•") for t in chunk], "body", "Body")
        if ci == 0:
            art_sz = min(142.0, max(108.0, cur_h - 24.0))
            k.story_art(s, "paper-plane", (738, 144 + (cur_h - art_sz) * 0.5, art_sz, art_sz), "Original paper-plane storybook character")
        if cur_tip:
            ty = 490.0 - tip_h
            k.frame_box(s, (58, ty, 844, tip_h), "tint_sky", "sky_fill", "Family Tip Frame", dashed=True, radius=16.0)
            tag_txt = label("family_tip", lang)
            tw_p = min(330.0, max(160.0, k.measure([Paragraph([Run(tag_txt)])], "kicker", 2000)[1].lines[0].width + 30))
            k.pill(s, (78, ty - 15.0, tw_p, 30.0), tag_txt, bg_key="sky_deep", role_name="kicker", name="Kicker")
            k.text(s, (80, ty + 22.0, 800.0, tip_h - 26.0), [k.para(family_tip)], "takeaway_body", "Family Tip")
    k.variants.append("homework")


def _build_divider(k: StorybookKit):
    p, lang = k.p, k.lang
    s = k.slide("section", no_footer=True, component="divider")
    k.frame_box(s, (104, 136, 756, 256), "tint_sage", "sage_fill", "Divider Frame",
                fold_key="honey_fill", ribbon_key="honey_fill", dashed=True, radius=24.0)
    st = SA.storybook_star(48, p["honey_fill"], p["outline"])
    k.add_art(s, (458, 106, 48, 48), st, "Answer key storybook star", "Divider Star")
    k.deck.add_title(s, label("answers", lang), box=(134, 184, 696, 100), role="divider", anchor="ctr")
    k.text(s, (134, 294, 696, 56), [Paragraph([Run(label("answers_note", lang))], align="ctr")], "meta", "Meta", anchor="t")
    k.variants.append("divider")
