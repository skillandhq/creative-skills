"""12-column asymmetric Swiss Grid slide layout engine for PPT-136 (Swiss Grid Talk Deck).

Implements International Typographic Style layouts tailored for live talks, keynotes and
product launches: oversized bold sans-serif titles, prominent section numerals (01/02/03),
hairline grid dividers, strictly one high-saturation accent color, stage safe zones
(subtitles / 21:9 / 32:9), portrait-rights-safe geometric monograms, asymmetric comparisons,
timelines, architecture blocks, milestone big numbers and QR closing frames.
"""

from __future__ import annotations

from dataclasses import replace

from skilland_pptx import FitError
from skilland_pptx.richtext import Insets, Paragraph, Run, TextFrame, TypeSpec
from skilland_pptx.slide import Fill, NO_LINE, Shape, Stroke

import sg_style as S

INS = Insets(6.0, 3.0, 6.0, 3.0)
TIGHT_INS = Insets(3.0, 1.5, 3.0, 1.5)
ZERO_INS = Insets(0.0, 0.0, 0.0, 0.0)


class TitleFit(ValueError):
    """Raised when a headline, claim or field cannot fit at its minimum legible stage size."""

    def __init__(self, field: str, message: str, advice: str = "") -> None:
        super().__init__(f"{field}: {message} {advice}".strip())
        self.field = field
        self.advice = advice


def _plain(value) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, Paragraph):
        return value.text
    if isinstance(value, list):
        return " ".join(_plain(v) for v in value)
    return str(value)


def _monogram(name: str) -> str:
    cleaned = "".join(ch for ch in (name or "").strip() if ch.isalnum())
    if not cleaned:
        return "S"
    stop = {"the", "a", "an", "dr", "prof", "mr", "ms", "mrs"}
    raw_parts = [p.strip(".") for p in (name or "").replace("-", " ").split() if p.strip(".")]
    parts = [p for p in raw_parts if p.lower() not in stop] or raw_parts
    if len(parts) >= 2 and all(ord(p[0]) < 128 for p in parts[:2]):
        return (parts[0][0] + parts[1][0]).upper()
    return parts[0][0].upper()


class SwissTalkBuilder:
    """Builds a complete Swiss Grid keynote / talk deck on a skilland_pptx.Deck."""

    def __init__(self, deck, pal: dict, choice: dict, info: dict, safe_mode: str = "none") -> None:
        self.deck = deck
        self.pal = pal
        self.choice = choice
        self.variant = choice["variant"]
        self.info = info
        self.lang = deck.lang
        self.lk = S.lang_code(deck.lang)
        self.cjk = self.lk in ("zh", "ja", "ko")
        self.W, self.H = deck.width, deck.height
        self.wide = deck.size == "16:9"
        self.safe_mode = safe_mode
        self.g = S.make_grid(self.W, self.H, self.wide, safe_mode)
        self.shrunk: list[dict] = []
        self.stage_warnings: list[dict] = []
        self.slide_notes: list[dict] = []
        self.slide_types: list[str] = []
        self.n_chapters = len(info["chapters"])
        self.total_slides_planned = self._estimate_total_slides()

    def _estimate_total_slides(self) -> int:
        count = 2  # cover + agenda
        for idx, ch in enumerate(self.info["chapters"]):
            if self.info["transitions"] and idx > 0:
                count += 1
            count += 1  # divider
            count += len(ch["slides"])
        if self.info["closing"] is not None:
            count += 1
        return count

    # ------------------------------------------------------------------ typography

    def spec(
        self,
        role: str,
        *,
        color: str | None = None,
        bold: bool | None = None,
        align: str = "l",
        max_lines: int | None = None,
        size: float | None = None,
        space_before: float = 0.0,
        bullet_color: str | None = None,
    ) -> TypeSpec:
        pref, minimum, factor = S.TOKENS["typography"][role]
        # Compact vertical room slightly when safe-zone bands are active.
        band_scale = 0.88 if self.safe_mode in ("ultrawide-21x9", "ultrawide-32x9") else (0.94 if self.safe_mode == "subtitles" else 1.0)
        if not self.wide:
            if role in ("cover_title", "divider_title", "thesis_headline", "closing_title"):
                pref *= 0.84
                minimum = max(22.0, round(minimum * 0.82))
            elif role in ("divider_numeral", "metric_value", "quote_mark"):
                pref *= 0.78
                minimum = max(28.0, round(minimum * 0.78))
            elif role == "spread_title":
                pref *= 0.88
                minimum = max(19.0, round(minimum * 0.88))
            elif role in ("quote_text", "col_head", "agenda_item", "speaker_name"):
                pref *= 0.88
                minimum = max(13.0, round(minimum * 0.88))
        if band_scale < 1.0 and role in (
            "cover_title",
            "divider_title",
            "divider_numeral",
            "thesis_headline",
            "spread_title",
            "closing_title",
            "metric_value",
            "quote_text",
        ):
            pref *= band_scale
            minimum = max(14.0, round(minimum * band_scale))

        if self.cjk:
            if role in ("cover_title", "divider_title", "thesis_headline", "spread_title", "closing_title"):
                pref *= 0.90
                factor = max(factor, 1.18)
            elif role in ("quote_text", "cover_sub", "thesis_support", "divider_prompt"):
                pref *= 0.92
                factor = max(factor, 1.38)
            elif role in ("body", "card_body", "speaker_meta", "agenda_deck", "metric_detail", "caption"):
                factor = max(factor, 1.46)

        if size is not None:
            pref = size
        pref = max(minimum, round(pref * 2) / 2)

        default_bold = role in (
            "cover_title",
            "divider_numeral",
            "divider_title",
            "spread_title",
            "thesis_headline",
            "quote_mark",
            "metric_value",
            "col_head",
            "agenda_num",
            "agenda_item",
            "kicker",
            "speaker_name",
            "closing_title",
        )
        lines = max_lines
        if lines is None:
            lines = {
                "cover_title": 3,
                "divider_numeral": 1,
                "divider_title": 3,
                "spread_title": 2 if self.wide else 3,
                "thesis_headline": 4,
                "closing_title": 3,
                "cover_sub": 3,
                "divider_prompt": 3,
                "thesis_support": 3,
                "quote_text": 5 if self.wide else 6,
                "agenda_num": 1,
                "agenda_item": 2,
                "agenda_deck": 2,
                "kicker": 1,
                "folio": 1,
                "col_head": 2,
                "metric_value": 1,
                "metric_label": 2,
                "speaker_name": 2,
            }.get(role)

        is_title = role in ("cover_title", "divider_title", "spread_title", "thesis_headline", "closing_title", "quote_text")
        is_body = role in ("body", "card_body", "cover_sub", "divider_prompt", "thesis_support", "metric_detail", "speaker_meta")
        return TypeSpec(
            size=pref,
            min_size=max(10.0, minimum),
            line_factor=factor,
            bold=default_bold if bold is None else bold,
            color=color or self.pal["ink"],
            family=S.LATIN_HEADING if default_bold else S.LATIN_BODY,
            align=align,
            space_before=space_before,
            bullet_color=bullet_color or self.pal["accent_text"],
            max_lines=lines,
            balance=is_title,
            orphans=is_body,
        )

    def place_text(
        self,
        slide,
        box,
        paragraphs,
        role: str,
        *,
        field: str,
        name: str = "",
        color: str | None = None,
        bold: bool | None = None,
        align: str = "l",
        anchor: str = "t",
        insets: Insets = ZERO_INS,
        max_lines: int | None = None,
        size: float | None = None,
        space_before: float = 0.0,
        fill: Fill | None = None,
        stroke: Stroke | None = None,
        placeholder: tuple | None = None,
        element_role: str = "",
        advice: str = "",
    ) -> Shape:
        x, y, w, h = box
        spec = self.spec(
            role,
            color=color,
            bold=bold,
            align=align,
            max_lines=max_lines,
            size=size,
            space_before=space_before,
        )
        paras = paragraphs if isinstance(paragraphs, list) else [paragraphs]
        try:
            shape = self.deck.add_text(
                slide,
                (x, y, w, h),
                paras,
                spec,
                anchor=anchor,
                insets=insets,
                fill=fill,
                stroke=stroke,
                name=name or field,
                placeholder=placeholder,
                element_role=element_role or role,
            )
        except FitError:
            tip = advice or "Shorten the wording or split secondary details into speaker notes."
            raise TitleFit(field, f"exceeds the Swiss Grid budget for {_plain(paras)!r}.", tip) from None

        lay = shape.text.layout if shape.text is not None else None
        if lay is not None and lay.size < spec.size:
            self.shrunk.append(
                {
                    "slide": len(self.deck.slides),
                    "field": field,
                    "role": role,
                    "preferred": spec.size,
                    "size": lay.size,
                }
            )
        floor = S.STAGE_FLOORS.get(role)
        if lay is not None and floor is not None and lay.size < floor and self.wide and self.safe_mode == "none":
            self.stage_warnings.append(
                {
                    "slide": len(self.deck.slides),
                    "field": field,
                    "role": role,
                    "size": lay.size,
                    "recommended_floor": floor,
                }
            )
        return shape

    def _fit_height(self, paragraphs, role: str, w: float, max_h: float, *, color: str | None = None, bold: bool | None = None, align: str = "l", max_lines: int | None = None, size: float | None = None, space_before: float = 0.0, insets: Insets = ZERO_INS) -> tuple[float, float]:
        """Measure actual laid-out height of a text block so vertical stacking never overlaps."""
        spec = self.spec(role, color=color, bold=bold, align=align, max_lines=max_lines, size=size, space_before=space_before)
        paras = paragraphs if isinstance(paragraphs, list) else [paragraphs]
        frame = self.deck.frame(paras, spec, insets=insets)
        lay = frame.fit(w, max_h, self.deck.ctx)
        if lay is None or not lay.fits:
            return max_h, spec.min_size
        return min(max_h, lay.height + insets.top + insets.bottom + 4.0), lay.size

    # ------------------------------------------------------------------ Swiss Grid chrome

    def _new_slide(self, layout: str, kind: str, title_for_outline: str) -> object:
        slide = self.deck.new_slide(layout, background=Fill(self.pal["paper"]), no_footer=True, component=kind)
        slide.title = title_for_outline
        self.slide_types.append(kind)
        return slide

    def _draw_safe_guides(self, slide) -> None:
        if not self.g.show_guides:
            return
        guide_stroke = Stroke(self.pal["hair"], 0.6, dash="dash")
        # Horizontal safe-zone boundary lines
        if self.g.pad_top > 0:
            self.deck.add_line(slide, 16.0, self.g.pad_top, self.W - 16.0, self.g.pad_top, guide_stroke, name="Safe Top")
        if self.g.pad_bottom > 0:
            by = self.H - self.g.pad_bottom
            self.deck.add_line(slide, 16.0, by, self.W - 16.0, by, guide_stroke, name="Safe Bottom")
        if self.g.pad_x > 0:
            self.deck.add_line(slide, self.g.pad_x, 12.0, self.g.pad_x, self.H - 12.0, guide_stroke, name="Safe Left")
            self.deck.add_line(slide, self.W - self.g.pad_x, 12.0, self.W - self.g.pad_x, self.H - 12.0, guide_stroke, name="Safe Right")

    def _draw_chrome(self, slide, left_header: str, *, accent_header: bool = False, show_footer: bool = True) -> None:
        g = self.g
        idx = len(self.deck.slides)
        total = max(self.total_slides_planned, idx)
        self._draw_safe_guides(slide)

        # Top hairline + single-accent index mark
        self.deck.add_line(slide, g.left, g.header_rule_y, g.right, g.header_rule_y, Stroke(self.pal["hair"], 0.75), name="Top Hairline")
        self.deck.add_shape(slide, (g.left, g.header_rule_y - 2.0, 26.0, 2.5), "rect", fill=Fill(self.pal["accent"]), name="Top Accent Mark")

        header_color = self.pal["accent_text"] if accent_header else self.pal["muted"]
        left_span = 7 if self.safe_mode != "none" else 9
        right_start = left_span + 1
        right_span = 12 - left_span
        self.place_text(
            slide,
            (g.col_x(1), g.header_y, g.col_w(left_span), 18.0),
            left_header,
            "kicker",
            field="header_left",
            name="Header Left",
            color=header_color,
            anchor="b",
        )
        coord = f"{idx:02d} / {total:02d}"
        if self.safe_mode != "none":
            coord = f"{S.label('safe_zone_label', self.lang)}  |  {coord}"
        self.place_text(
            slide,
            (g.col_x(right_start), g.header_y, g.col_w(right_span), 18.0),
            coord,
            "folio",
            field="header_right",
            name="Header Coord",
            color=self.pal["muted"],
            align="r",
            anchor="b",
        )

        if show_footer:
            self.deck.add_line(slide, g.left, g.footer_rule_y, g.right, g.footer_rule_y, Stroke(self.pal["hair"], 0.75), name="Footer Hairline")
            foot_left = self.info["event"] or self.info["organization"] or self.info["title"]
            if len(foot_left) > 58:
                foot_left = foot_left[:55].rstrip() + "..."
            self.place_text(
                slide,
                (g.col_x(1), g.footer_y, g.col_w(9), 18.0),
                foot_left,
                "folio",
                field="footer_left",
                name="Footer Left",
                color=self.pal["muted"],
                anchor="ctr",
            )
            self.place_text(
                slide,
                (g.col_x(10), g.footer_y, g.col_w(3), 18.0),
                f"{idx:02d}",
                "folio",
                field="footer_num",
                name="Slide Index",
                color=self.pal["accent_text"],
                bold=True,
                align="r",
                anchor="ctr",
            )

    def _record_notes(self, slide, title: str, lines: list[str]) -> None:
        clean = [ln.strip() for ln in lines if ln and ln.strip()]
        if not clean:
            clean = [title]
        self.deck.set_notes(slide, clean)
        self.slide_notes.append({"slide": len(self.deck.slides), "title": title, "notes": clean})

    def _draw_monogram_box(self, slide, box, name: str) -> None:
        """Draw a clean Swiss geometric monogram placeholder when no authorized portrait is given."""
        x, y, w, h = box
        self.deck.add_shape(
            slide,
            (x, y, w, h),
            "rect",
            fill=Fill(self.pal["surface"]),
            stroke=Stroke(self.pal["hair"], 0.85),
            name="Monogram Frame",
        )
        # Single-accent corner bar & Swiss crosshair lines
        self.deck.add_shape(slide, (x, y, w, 4.0), "rect", fill=Fill(self.pal["accent"]), name="Monogram Accent Bar")
        cx, cy = x + w * 0.5, y + h * 0.46
        self.deck.add_line(slide, x + 12.0, cy, x + w - 12.0, cy, Stroke(self.pal["hair"], 0.6), name="Monogram Cross H")
        self.deck.add_line(slide, cx, y + 14.0, cx, y + h - 26.0, Stroke(self.pal["hair"], 0.6), name="Monogram Cross V")
        mono = _monogram(name)
        mono_sz = min(56.0, max(30.0, min(w, h) * 0.34))
        self.place_text(
            slide,
            (x + 8.0, y + 12.0, w - 16.0, h - 34.0),
            mono,
            "divider_numeral",
            field="speaker_monogram",
            name="Speaker Monogram",
            color=self.pal["ink"],
            bold=True,
            align="ctr",
            anchor="ctr",
            size=mono_sz,
        )
        self.place_text(
            slide,
            (x + 8.0, y + h - 22.0, w - 16.0, 16.0),
            S.label("portrait_placeholder", self.lang),
            "folio",
            field="monogram_label",
            name="Monogram Label",
            color=self.pal["muted"],
            align="ctr",
            anchor="ctr",
        )

    # ------------------------------------------------------------------ slides

    def build_cover(self) -> None:
        info = self.info
        g = self.g
        slide = self._new_slide("title", "cover", info["title"])
        header_txt = info["kicker"] or info["event"] or "KEYNOTE PRESENTATION"
        self._draw_chrome(slide, header_txt.upper() if header_txt.isascii() else header_txt, accent_header=True, show_footer=False)

        # Optional organizer logo top right inside body top
        logo_reserve = 0.0
        if info["logo"] is not None:
            lw, lh = (88.0, 28.0) if self.wide else (72.0, 24.0)
            self.deck.add_picture(
                slide,
                (g.right - lw, g.body_top, lw, lh),
                info["logo"],
                descr=info["logo_alt"],
                fit="contain",
                name="Organizer Logo",
            )
            logo_reserve = lh + 10.0

        speaker_lines = [info["speaker_name"]]
        role_org = " · ".join(p for p in (info["speaker_role"], info["organization"]) if p)
        if role_org:
            speaker_lines.append(role_org)

        if self.variant == "B":
            # Variant B: Full-width bold headline band + asymmetric 5+7 bottom grid
            top_y = g.body_top + (logo_reserve if logo_reserve else 4.0)
            title_h = min(190.0, g.body_h * 0.48)
            self.place_text(
                slide,
                (g.col_x(1), top_y, g.col_w(12), title_h),
                info["title"],
                "cover_title",
                field="talk_title",
                name="Title",
                placeholder=("ctrTitle", None),
                element_role="title",
                anchor="t",
            )
            mid_y = top_y + title_h + 14.0
            self.deck.add_line(slide, g.left, mid_y, g.right, mid_y, Stroke(self.pal["hair"], 1.0), name="Cover Mid Hairline")
            self.deck.add_shape(slide, (g.left, mid_y - 2.0, g.col_w(4), 3.0), "rect", fill=Fill(self.pal["accent"]), name="Cover Accent Bar")

            bot_y = mid_y + 18.0
            bot_h = max(84.0, g.footer_rule_y - bot_y)
            # Left 5 columns: event & date
            meta_left = [p for p in (info["event"], info["date"]) if p]
            if meta_left:
                self.place_text(
                    slide,
                    (g.col_x(1), bot_y, g.col_w(5), bot_h),
                    meta_left,
                    "speaker_meta",
                    field="event_date",
                    name="Event Meta",
                    color=self.pal["muted"],
                    space_before=0.25,
                )
            # Vertical divider between col 5 and 6
            vx = g.col_x(6) - g.gutter * 0.5
            self.deck.add_line(slide, vx, mid_y + 8.0, vx, g.footer_rule_y, Stroke(self.pal["hair"], 0.75), name="Cover Split V")
            # Right 7 columns: subtitle + speaker
            cur_y = bot_y
            if info["subtitle"]:
                sub_h = min(bot_h * 0.52, 74.0)
                self.place_text(
                    slide,
                    (g.col_x(6), cur_y, g.col_w(7), sub_h),
                    info["subtitle"],
                    "cover_sub",
                    field="subtitle",
                    name="Subtitle",
                    color=self.pal["ink"],
                )
                cur_y += sub_h + 8.0
            self.place_text(
                slide,
                (g.col_x(6), cur_y, g.col_w(7), max(38.0, g.footer_rule_y - cur_y)),
                speaker_lines,
                "speaker_meta",
                field="speaker_name",
                name="Speaker Info",
                color=self.pal["muted"],
                bold=False,
                space_before=0.15,
            )

        elif self.variant == "C":
            # Variant C: Bold single-accent signal rail on columns 1-3 + columns 4-12 headline stage
            rail_x, rail_w = g.col_x(1), g.col_w(3)
            rail_y, rail_h = g.body_top, g.footer_rule_y - g.body_top
            self.deck.add_shape(slide, (rail_x, rail_y, rail_w, rail_h), "rect", fill=Fill(self.pal["accent_fill"]), name="Signal Rail")
            self.place_text(
                slide,
                (rail_x + 14.0, rail_y + 18.0, rail_w - 28.0, 96.0),
                "00",
                "divider_numeral",
                field="cover_index",
                name="Cover Numeral",
                color=self.pal["on_accent"],
                size=64.0 if self.wide else 50.0,
            )
            rail_meta = [p for p in (info["event"], info["date"]) if p]
            if rail_meta:
                self.place_text(
                    slide,
                    (rail_x + 14.0, rail_y + rail_h - 110.0, rail_w - 28.0, 96.0),
                    rail_meta,
                    "col_head",
                    field="event_date",
                    name="Rail Event Meta",
                    color=self.pal["on_accent"],
                    size=15.0,
                    bold=True,
                    anchor="b",
                    space_before=0.2,
                )

            main_x, main_w = g.col_x(4) + 6.0, g.col_w(9) - 6.0
            title_y = g.body_top + (logo_reserve if logo_reserve else 8.0)
            title_h = min(220.0, rail_h * 0.56)
            self.place_text(
                slide,
                (main_x, title_y, main_w, title_h),
                info["title"],
                "cover_title",
                field="talk_title",
                name="Title",
                placeholder=("ctrTitle", None),
                element_role="title",
            )
            rule_y = g.footer_rule_y - 108.0
            self.deck.add_line(slide, main_x, rule_y, g.right, rule_y, Stroke(self.pal["hair"], 0.85), name="Cover Info Rule")
            if info["subtitle"]:
                self.place_text(
                    slide,
                    (main_x, title_y + title_h + 6.0, main_w, max(44.0, rule_y - (title_y + title_h + 14.0))),
                    info["subtitle"],
                    "cover_sub",
                    field="subtitle",
                    name="Subtitle",
                    color=self.pal["muted"],
                )
            self.place_text(
                slide,
                (main_x, rule_y + 14.0, main_w, 84.0),
                speaker_lines,
                "speaker_meta",
                field="speaker_name",
                name="Speaker Info",
                color=self.pal["ink"],
                bold=True,
                space_before=0.2,
            )

        else:
            # Variant A (default): Classic asymmetric 4 + 8 Swiss poster grid
            vx = g.col_x(5) - g.gutter * 0.5
            self.deck.add_line(slide, vx, g.body_top, vx, g.footer_rule_y, Stroke(self.pal["hair"], 0.85), name="Cover Grid Split")

            # Left 4 columns: accent index square + optional portrait/monogram + speaker/event metadata
            lx, lw = g.col_x(1), g.col_w(4)
            cur_y = g.body_top
            self.deck.add_shape(slide, (lx, cur_y, 58.0, 26.0), "rect", fill=Fill(self.pal["accent_fill"]), name="Cover Badge Box")
            self.place_text(
                slide,
                (lx, cur_y, 58.0, 26.0),
                f"{self.n_chapters:02d} PT",
                "col_head",
                field="cover_parts",
                name="Cover Badge Text",
                color=self.pal["on_accent"],
                size=14.0,
                bold=True,
                align="ctr",
                anchor="ctr",
            )
            cur_y += 38.0

            avail_left_h = g.footer_rule_y - cur_y
            if info["portrait"] is not None:
                ph = min(168.0, avail_left_h * 0.48)
                pw = min(lw, ph * 0.92)
                self.deck.add_picture(
                    slide,
                    (lx, cur_y, pw, ph),
                    info["portrait"],
                    descr=f"Speaker portrait of {info['speaker_name']}",
                    focus=info["portrait_focus"],
                    fit="cover",
                    name="Speaker Portrait",
                )
                cur_y += ph + 16.0
            elif avail_left_h > 190.0:
                mh = min(132.0, avail_left_h * 0.40)
                self._draw_monogram_box(slide, (lx, cur_y, min(lw, mh * 1.15), mh), info["speaker_name"])
                cur_y += mh + 16.0

            self.deck.add_line(slide, lx, cur_y, lx + lw - 4.0, cur_y, Stroke(self.pal["hair"], 0.75), name="Left Meta Rule")
            cur_y += 12.0
            meta_block = [info["speaker_name"]]
            if role_org:
                meta_block.append(role_org)
            if info["date"]:
                meta_block.append(info["date"])
            self.place_text(
                slide,
                (lx, cur_y, lw - 2.0, max(54.0, g.footer_rule_y - cur_y)),
                meta_block,
                "speaker_meta",
                field="speaker_name",
                name="Speaker Metadata",
                color=self.pal["ink"],
                space_before=0.22,
            )

            # Right 8 columns: massive bold sans title + single-accent rule + subtitle
            rx, rw = g.col_x(5) + 4.0, g.col_w(8) - 4.0
            ry = g.body_top + (logo_reserve if logo_reserve else 8.0)
            max_title_h = min(240.0, (g.footer_rule_y - ry) * 0.58)
            title_h, _ = self._fit_height(info["title"], "cover_title", rw, max_title_h)
            title_h = max(title_h, 76.0)
            self.place_text(
                slide,
                (rx, ry, rw, title_h),
                info["title"],
                "cover_title",
                field="talk_title",
                name="Title",
                placeholder=("ctrTitle", None),
                element_role="title",
            )
            accent_y = ry + title_h + 20.0
            self.deck.add_shape(slide, (rx, accent_y, 72.0, 4.0), "rect", fill=Fill(self.pal["accent"]), name="Title Accent Rule")
            if info["subtitle"]:
                sub_y = accent_y + 20.0
                self.place_text(
                    slide,
                    (rx, sub_y, rw, max(48.0, g.footer_rule_y - sub_y)),
                    info["subtitle"],
                    "cover_sub",
                    field="subtitle",
                    name="Subtitle",
                    color=self.pal["muted"],
                )

        notes = [info["cover_notes"]] if info["cover_notes"] else [S.note_text("cover", self.lang, speaker=info["speaker_name"], title=info["title"])]
        self._record_notes(slide, info["title"], notes)

    def build_agenda(self) -> None:
        info = self.info
        g = self.g
        heading = info["agenda_title"] or S.label("agenda", self.lang)
        slide = self._new_slide("content", "agenda", heading)
        self._draw_chrome(slide, S.label("agenda_kicker", self.lang))

        # Asymmetric 4 + 8 split
        vx = g.col_x(5) - g.gutter * 0.5
        self.deck.add_line(slide, vx, g.body_top, vx, g.body_bottom, Stroke(self.pal["hair"], 0.85), name="Agenda Split")

        lx, lw = g.col_x(1), g.col_w(4)
        self.place_text(
            slide,
            (lx, g.body_top, lw, 92.0),
            "00",
            "divider_numeral",
            field="agenda_num",
            name="Agenda Numeral",
            color=self.pal["accent_text"],
            size=68.0 if self.wide else 54.0,
        )
        self.place_text(
            slide,
            (lx, g.body_top + 92.0, lw, 64.0),
            heading,
            "spread_title",
            field="agenda_title",
            name="Title",
            placeholder=("title", None),
            element_role="title",
        )
        sub_meta = [p for p in (info["event"], info["date"]) if p]
        if sub_meta:
            self.place_text(
                slide,
                (lx, g.body_bottom - 76.0, lw, 72.0),
                sub_meta,
                "caption",
                field="agenda_meta",
                name="Agenda Meta",
                color=self.pal["muted"],
                anchor="b",
                space_before=0.2,
            )

        # Right 8 columns: numbered rows with hairline rules (2 cols if > 5 chapters)
        chapters = info["chapters"]
        rx, rw = g.col_x(5) + 4.0, g.col_w(8) - 4.0
        two_cols = len(chapters) > 5
        if two_cols:
            per_col = (len(chapters) + 1) // 2
            col_gap = 18.0
            cw = (rw - col_gap) / 2.0
            row_h = min(92.0, g.body_h / max(1, per_col))
            for idx, ch in enumerate(chapters):
                col_i = idx // per_col
                row_i = idx % per_col
                cx = rx + col_i * (cw + col_gap)
                cy = g.body_top + row_i * row_h
                self.deck.add_line(slide, cx, cy, cx + cw, cy, Stroke(self.pal["hair"], 0.75), name=f"Agenda Rule {idx + 1}")
                self.place_text(
                    slide,
                    (cx, cy + 8.0, 42.0, row_h - 14.0),
                    f"{idx + 1:02d}",
                    "agenda_num",
                    field=f"chapters[{idx}].num",
                    name=f"Agenda Num {idx + 1}",
                    color=self.pal["accent_text"],
                    size=17.0,
                )
                self.place_text(
                    slide,
                    (cx + 44.0, cy + 8.0, cw - 44.0, row_h - 14.0),
                    ch["title"],
                    "agenda_item",
                    field=f"chapters[{idx}].title",
                    name=f"Agenda Item {idx + 1}",
                    size=15.5,
                )
        else:
            row_h = min(92.0, g.body_h / max(1, len(chapters)))
            for idx, ch in enumerate(chapters):
                cy = g.body_top + idx * row_h
                self.deck.add_line(slide, rx, cy, rx + rw, cy, Stroke(self.pal["hair"], 0.75), name=f"Agenda Rule {idx + 1}")
                self.place_text(
                    slide,
                    (rx, cy + 10.0, 56.0, row_h - 16.0),
                    f"{idx + 1:02d}",
                    "agenda_num",
                    field=f"chapters[{idx}].num",
                    name=f"Agenda Num {idx + 1}",
                    color=self.pal["accent_text"],
                )
                show_prompt = bool(ch["prompt"]) and row_h >= 74.0
                title_box_h = 30.0 if show_prompt else row_h - 18.0
                self.place_text(
                    slide,
                    (rx + 60.0, cy + 10.0, rw - 60.0, title_box_h),
                    ch["title"],
                    "agenda_item",
                    field=f"chapters[{idx}].title",
                    name=f"Agenda Item {idx + 1}",
                )
                if show_prompt:
                    self.place_text(
                        slide,
                        (rx + 60.0, cy + 10.0 + title_box_h + 2.0, rw - 60.0, max(32.0, row_h - title_box_h - 16.0)),
                        ch["prompt"],
                        "agenda_deck",
                        field=f"chapters[{idx}].prompt",
                        name=f"Agenda Deck {idx + 1}",
                        color=self.pal["muted"],
                        max_lines=2,
                    )

        items_str = "; ".join(c["title"] for c in chapters)
        self._record_notes(slide, heading, [S.note_text("agenda", self.lang, n=len(chapters), items=items_str)])

    def build_transition(self, ch_idx: int) -> None:
        g = self.g
        chapters = self.info["chapters"]
        cur = chapters[ch_idx]
        slide = self._new_slide("content", "transition", cur["title"])
        self._draw_chrome(slide, S.label("up_next", self.lang), accent_header=True)

        self.place_text(
            slide,
            (g.col_x(1), g.body_top, g.col_w(12), 54.0),
            f"{ch_idx + 1:02d}  /  {cur['title']}",
            "spread_title",
            field=f"chapters[{ch_idx}].title",
            name="Title",
            placeholder=("title", None),
            element_role="title",
        )

        # Horizontal numbered Swiss progress strip
        n = len(chapters)
        strip_y = g.body_top + 96.0
        gap = 12.0
        card_w = (g.content_w - (n - 1) * gap) / n
        card_h = min(176.0, g.body_bottom - strip_y - 16.0)
        for i, ch in enumerate(chapters):
            cx = g.left + i * (card_w + gap)
            is_cur = i == ch_idx
            is_done = i < ch_idx
            fill = Fill(self.pal["surface"]) if is_cur else Fill(self.pal["paper"])
            stroke = Stroke(self.pal["accent"], 1.5) if is_cur else Stroke(self.pal["hair"], 0.75)
            self.deck.add_shape(slide, (cx, strip_y, card_w, card_h), "rect", fill=fill, stroke=stroke, name=f"Step Box {i + 1}")
            if is_cur:
                self.deck.add_shape(slide, (cx, strip_y, card_w, 4.0), "rect", fill=Fill(self.pal["accent"]), name="Active Step Bar")
            num_color = self.pal["accent_text"] if is_cur else self.pal["muted"]
            txt_color = self.pal["ink"] if is_cur else self.pal["muted"]
            self.place_text(
                slide,
                (cx + 10.0, strip_y + 14.0, card_w - 20.0, 32.0),
                f"{i + 1:02d}",
                "agenda_num",
                field=f"transition[{i}].num",
                name=f"Trans Num {i + 1}",
                color=num_color,
                size=20.0 if n <= 5 else 16.0,
            )
            self.place_text(
                slide,
                (cx + 10.0, strip_y + 52.0, card_w - 20.0, card_h - 64.0),
                ch["title"],
                "card_body",
                field=f"transition[{i}].title",
                name=f"Trans Title {i + 1}",
                color=txt_color,
                bold=is_cur,
                size=14.0 if n <= 5 else 12.0,
                max_lines=4,
            )
            if is_done:
                self.deck.add_line(slide, cx + 10.0, strip_y + card_h - 14.0, cx + card_w - 10.0, strip_y + card_h - 14.0, Stroke(self.pal["hair"], 1.0), name=f"Done Line {i + 1}")

        self._record_notes(
            slide,
            f"Transition: {cur['title']}",
            [S.note_text("transition", self.lang, prev=ch_idx, i=ch_idx + 1, title=cur["title"])],
        )

    def build_divider(self, ch_idx: int, ch: dict) -> None:
        g = self.g
        part_label = S.label("part", self.lang, i=ch_idx + 1, t=self.n_chapters)
        slide = self._new_slide("section", "divider", ch["title"])
        self._draw_chrome(slide, part_label, accent_header=True)

        lx, lw = g.col_x(1), g.col_w(4)
        rx, rw = g.col_x(5) + 6.0, g.col_w(8) - 6.0
        vx = g.col_x(5) - g.gutter * 0.5

        if self.choice["accent_block_divider"]:
            # Variant C: bold high-saturation accent block holding oversized numeral
            self.deck.add_shape(slide, (lx, g.body_top, lw, g.body_h), "rect", fill=Fill(self.pal["accent_fill"]), name="Divider Accent Block")
            self.place_text(
                slide,
                (lx + 14.0, g.body_top + 16.0, lw - 28.0, 140.0),
                f"{ch_idx + 1:02d}",
                "divider_numeral",
                field=f"chapters[{ch_idx}].num",
                name="Section Numeral",
                color=self.pal["on_accent"],
            )
            self.place_text(
                slide,
                (lx + 14.0, g.body_bottom - 44.0, lw - 28.0, 30.0),
                part_label,
                "col_head",
                field=f"chapters[{ch_idx}].part",
                name="Section Part Label",
                color=self.pal["on_accent"],
                size=14.0,
                bold=True,
                anchor="b",
            )
        else:
            self.deck.add_line(slide, vx, g.body_top, vx, g.body_bottom, Stroke(self.pal["hair"], 0.85), name="Divider Vertical Hairline")
            self.place_text(
                slide,
                (lx, g.body_top + 10.0, lw, 140.0),
                f"{ch_idx + 1:02d}",
                "divider_numeral",
                field=f"chapters[{ch_idx}].num",
                name="Section Numeral",
                color=self.pal["accent_text"],
            )
            self.deck.add_shape(slide, (lx, g.body_top + 160.0, 48.0, 4.0), "rect", fill=Fill(self.pal["accent"]), name="Divider Short Bar")

        # Right 8 columns: huge bold sans chapter title + hairline + prompt
        max_title_h = min(196.0, g.body_h * 0.54)
        title_h, _ = self._fit_height(ch["title"], "divider_title", rw, max_title_h)
        title_h = max(title_h, 68.0)
        self.place_text(
            slide,
            (rx, g.body_top + 16.0, rw, title_h),
            ch["title"],
            "divider_title",
            field=f"chapters[{ch_idx}].title",
            name="Title",
            placeholder=("title", None),
            element_role="title",
        )
        if ch["prompt"]:
            rule_y = g.body_top + 16.0 + title_h + 24.0
            self.deck.add_line(slide, rx, rule_y, g.right, rule_y, Stroke(self.pal["hair"], 0.85), name="Divider Prompt Rule")
            self.place_text(
                slide,
                (rx, rule_y + 18.0, rw, max(48.0, g.body_bottom - rule_y - 18.0)),
                ch["prompt"],
                "divider_prompt",
                field=f"chapters[{ch_idx}].prompt",
                name="Chapter Prompt",
                color=self.pal["muted"],
            )

        notes = [ch["notes"]] if ch["notes"] else [S.note_text("divider", self.lang, i=ch_idx + 1, t=self.n_chapters, title=ch["title"])]
        if ch["prompt"] and not ch["notes"]:
            notes.append(S.note_text("prompt", self.lang, prompt=ch["prompt"]))
        self._record_notes(slide, ch["title"], notes)

    def build_thesis(self, ch_idx: int, s_idx: int, sp: dict) -> None:
        g = self.g
        kicker = sp["kicker"] or f"{ch_idx + 1:02d}  /  {S.label('thesis_kicker', self.lang)}"
        slide = self._new_slide("content", "thesis", sp["title"])
        self._draw_chrome(slide, kicker, accent_header=True)

        # Vertical 6 pt single-accent bar anchoring left edge of the thesis claim
        bar_y = g.body_top + 18.0
        claim_h = min(230.0, g.body_h * 0.62)
        self.deck.add_shape(slide, (g.col_x(1), bar_y, 6.0, claim_h - 12.0), "rect", fill=Fill(self.pal["accent"]), name="Thesis Signal Bar")

        self.place_text(
            slide,
            (g.col_x(1) + 22.0, bar_y - 4.0, g.col_w(11) - 10.0, claim_h),
            sp["title"],
            "thesis_headline",
            field=f"chapters[{ch_idx}].slides[{s_idx}].title",
            name="Title",
            placeholder=("title", None),
            element_role="title",
            anchor="ctr",
        )

        # Lower hairline + concise supporting line
        support_y = g.body_bottom - 94.0
        if sp["support"] or sp["footnote"]:
            self.deck.add_line(slide, g.left, support_y, g.right, support_y, Stroke(self.pal["hair"], 0.85), name="Thesis Support Rule")
            if sp["support"]:
                self.place_text(
                    slide,
                    (g.col_x(1), support_y + 14.0, g.col_w(8), 76.0),
                    sp["support"],
                    "thesis_support",
                    field=f"chapters[{ch_idx}].slides[{s_idx}].support",
                    name="Thesis Support",
                    color=self.pal["ink"],
                )
            if sp["footnote"]:
                self.place_text(
                    slide,
                    (g.col_x(9), support_y + 14.0, g.col_w(4), 76.0),
                    sp["footnote"],
                    "caption",
                    field=f"chapters[{ch_idx}].slides[{s_idx}].footnote",
                    name="Thesis Footnote",
                    color=self.pal["muted"],
                    align="r",
                )

        notes = [sp["notes"]] if sp["notes"] else [S.note_text("thesis", self.lang, title=sp["title"])]
        self._record_notes(slide, sp["title"], notes)

    def build_speaker(self, ch_idx: int, s_idx: int, sp: dict) -> None:
        g = self.g
        kicker = sp["kicker"] or f"{ch_idx + 1:02d}  /  {S.label('speaker_kicker', self.lang)}"
        name_txt = sp["speaker_name"] or sp["title"]
        slide = self._new_slide("content", "speaker", name_txt)
        self._draw_chrome(slide, kicker, accent_header=True)

        vx = g.col_x(5) - g.gutter * 0.5
        self.deck.add_line(slide, vx, g.body_top, vx, g.body_bottom, Stroke(self.pal["hair"], 0.85), name="Speaker Split V")

        # Left 4 columns: authorized portrait OR geometric monogram placeholder + role
        lx, lw = g.col_x(1), g.col_w(4)
        photo_h = min(206.0, g.body_h * 0.55)
        if sp["image"] is not None:
            self.deck.add_picture(
                slide,
                (lx, g.body_top, lw, photo_h),
                sp["image"],
                descr=sp["image_alt"],
                focus=(0.5, 0.35),
                fit="cover",
                name="Guest Portrait",
            )
        else:
            self._draw_monogram_box(slide, (lx, g.body_top, lw, photo_h), name_txt)

        meta_y = g.body_top + photo_h + 16.0
        self.place_text(
            slide,
            (lx, meta_y, lw, 48.0),
            name_txt,
            "speaker_name",
            field=f"chapters[{ch_idx}].slides[{s_idx}].speaker_name",
            name="Title",
            placeholder=("title", None),
            element_role="title",
        )
        role_txt = " · ".join(p for p in (sp["speaker_role"], sp["organization"]) if p)
        if role_txt:
            self.place_text(
                slide,
                (lx, meta_y + 50.0, lw, max(36.0, g.body_bottom - (meta_y + 50.0))),
                role_txt,
                "speaker_meta",
                field=f"chapters[{ch_idx}].slides[{s_idx}].speaker_role",
                name="Speaker Role",
                color=self.pal["muted"],
            )

        # Right 8 columns: optional heading + numbered bio rows + bottom quote strip
        rx, rw = g.col_x(5) + 6.0, g.col_w(8) - 6.0
        cur_y = g.body_top
        if sp["title"] and sp["title"] != name_txt:
            th, _ = self._fit_height(sp["title"], "spread_title", rw, 78.0)
            self.place_text(
                slide,
                (rx, cur_y, rw, th),
                sp["title"],
                "spread_title",
                field=f"chapters[{ch_idx}].slides[{s_idx}].title",
                name="Speaker Headline",
                size=26.0 if self.wide else 22.0,
            )
            cur_y += th + 12.0

        quote_reserve = 88.0 if sp["quote"] else 0.0
        bio_items = sp["points"] or sp["body"]
        bio_avail = max(80.0, g.body_bottom - cur_y - quote_reserve)
        row_h = min(68.0, bio_avail / max(1, len(bio_items)))
        for bi, item in enumerate(bio_items):
            ry = cur_y + bi * row_h
            self.deck.add_line(slide, rx, ry, rx + rw, ry, Stroke(self.pal["hair"], 0.75), name=f"Bio Rule {bi + 1}")
            self.place_text(
                slide,
                (rx, ry + 8.0, 38.0, row_h - 12.0),
                f"{bi + 1:02d}",
                "col_head",
                field=f"chapters[{ch_idx}].slides[{s_idx}].points[{bi}].num",
                name=f"Bio Num {bi + 1}",
                color=self.pal["accent_text"],
                size=16.0,
            )
            self.place_text(
                slide,
                (rx + 42.0, ry + 8.0, rw - 42.0, row_h - 12.0),
                item,
                "body",
                field=f"chapters[{ch_idx}].slides[{s_idx}].points[{bi}]",
                name=f"Bio Item {bi + 1}",
                size=16.0 if self.wide else 14.5,
            )

        if sp["quote"]:
            qy = g.body_bottom - 76.0
            self.deck.add_shape(slide, (rx, qy, 4.0, 70.0), "rect", fill=Fill(self.pal["accent"]), name="Speaker Quote Bar")
            self.place_text(
                slide,
                (rx + 14.0, qy + 2.0, rw - 14.0, 68.0),
                sp["quote"],
                "speaker_meta",
                field=f"chapters[{ch_idx}].slides[{s_idx}].quote",
                name="Speaker Quote",
                color=self.pal["ink"],
                bold=True,
                anchor="ctr",
            )

        notes = [sp["notes"]] if sp["notes"] else [S.note_text("speaker", self.lang, name=name_txt)]
        self._record_notes(slide, name_txt, notes)

    def build_quote(self, ch_idx: int, s_idx: int, sp: dict) -> None:
        g = self.g
        kicker = sp["kicker"] or f"{ch_idx + 1:02d}  /  {S.label('quote_kicker', self.lang)}"
        title_outline = sp["title"] or sp["attribution"] or sp["quote"][:40]
        slide = self._new_slide("content", "quote", title_outline)
        self._draw_chrome(slide, kicker, accent_header=True)

        # Left 2 columns: large Swiss quotation mark + vertical hairline
        self.place_text(
            slide,
            (g.col_x(1), g.body_top + 12.0, g.col_w(2), 84.0),
            "“",
            "quote_mark",
            field="quote_mark",
            name="Quote Mark",
            color=self.pal["accent_text"],
        )
        vx = g.col_x(3) - g.gutter * 0.5
        self.deck.add_line(slide, vx, g.body_top + 10.0, vx, g.body_bottom, Stroke(self.pal["hair"], 0.85), name="Quote Split V")

        rx, rw = g.col_x(3) + 8.0, g.col_w(10) - 8.0
        quote_h = min(240.0, g.body_h * 0.66)
        self.place_text(
            slide,
            (rx, g.body_top + 16.0, rw, quote_h),
            sp["quote"],
            "quote_text",
            field=f"chapters[{ch_idx}].slides[{s_idx}].quote",
            name="Title",
            placeholder=("title", None),
            element_role="title",
            bold=True,
            anchor="ctr",
        )

        attr_y = g.body_bottom - 76.0
        self.deck.add_line(slide, rx, attr_y, g.right, attr_y, Stroke(self.pal["hair"], 0.85), name="Quote Attribution Rule")
        self.deck.add_shape(slide, (rx, attr_y - 2.0, 44.0, 3.0), "rect", fill=Fill(self.pal["accent"]), name="Quote Accent Tick")
        attr_lines = [p for p in (sp["attribution"], sp["context"]) if p]
        if attr_lines:
            self.place_text(
                slide,
                (rx, attr_y + 12.0, rw, 60.0),
                attr_lines,
                "speaker_meta",
                field=f"chapters[{ch_idx}].slides[{s_idx}].attribution",
                name="Quote Attribution",
                color=self.pal["muted"],
                space_before=0.18,
            )

        notes = [sp["notes"]] if sp["notes"] else [S.note_text("quote", self.lang, attribution=sp["attribution"] or "speaker")]
        self._record_notes(slide, title_outline, notes)

    def build_compare(self, ch_idx: int, s_idx: int, sp: dict) -> None:
        g = self.g
        kicker = sp["kicker"] or f"{ch_idx + 1:02d}  /  {S.label('compare_kicker', self.lang)}"
        slide = self._new_slide("comparison", "compare", sp["title"])
        self._draw_chrome(slide, kicker, accent_header=True)

        th, _ = self._fit_height(sp["title"], "spread_title", g.col_w(12), 84.0)
        self.place_text(
            slide,
            (g.col_x(1), g.body_top, g.col_w(12), th),
            sp["title"],
            "spread_title",
            field=f"chapters[{ch_idx}].slides[{s_idx}].title",
            name="Title",
            placeholder=("title", None),
            element_role="title",
        )

        cols = sp["columns"]
        top_y = g.body_top + th + 16.0
        box_h = g.body_bottom - top_y
        # Asymmetric 5 + 7 grid (highlighted/focus column gets 7 columns of visual gravity)
        hi_idx = sp["highlight_index"]
        if hi_idx == 0:
            spans = [(1, 7), (8, 5)]
        else:
            spans = [(1, 5), (6, 7)]

        for ci, col in enumerate(cols[:2]):
            sc, span = spans[ci]
            cx, cw = g.col_x(sc), g.col_w(span)
            is_hi = (ci == hi_idx)
            bg_fill = Fill(self.pal["surface"]) if not is_hi else Fill(self.pal["paper"])
            border = Stroke(self.pal["accent"], 1.4) if is_hi else Stroke(self.pal["hair"], 0.85)
            self.deck.add_shape(slide, (cx, top_y, cw, box_h), "rect", fill=bg_fill, stroke=border, name=f"Compare Col {ci + 1}")
            bar_color = self.pal["accent"] if is_hi else self.pal["ink"]
            self.deck.add_shape(slide, (cx, top_y, cw, 4.0 if is_hi else 2.5), "rect", fill=Fill(bar_color), name=f"Compare Bar {ci + 1}")

            pad = 16.0
            iy = top_y + 14.0
            col_tag = col.get("number") or f"{ci + 1:02d}"
            if is_hi:
                col_tag = f"{col_tag}  ·  {S.label('featured_badge', self.lang)}"
            self.place_text(
                slide,
                (cx + pad, iy, cw - 2 * pad, 18.0),
                col_tag,
                "kicker",
                field=f"chapters[{ch_idx}].slides[{s_idx}].columns[{ci}].tag",
                name=f"Compare Tag {ci + 1}",
                color=self.pal["accent_text"] if is_hi else self.pal["muted"],
            )
            iy += 22.0
            self.place_text(
                slide,
                (cx + pad, iy, cw - 2 * pad, 44.0),
                col["heading"],
                "col_head",
                field=f"chapters[{ch_idx}].slides[{s_idx}].columns[{ci}].heading",
                name=f"Compare Head {ci + 1}",
            )
            iy += 48.0
            self.deck.add_line(slide, cx + pad, iy, cx + cw - pad, iy, Stroke(self.pal["hair"], 0.75), name=f"Compare Rule {ci + 1}")
            iy += 10.0

            items = col["body"]
            avail_h = max(48.0, top_y + box_h - iy - 12.0)
            row_h = min(56.0, avail_h / max(1, len(items)))
            for bi, item in enumerate(items):
                ry = iy + bi * row_h
                if bi > 0:
                    self.deck.add_line(slide, cx + pad, ry, cx + cw - pad, ry, Stroke(self.pal["hair"], 0.5), name=f"Compare Item Rule {ci}_{bi}")
                self.place_text(
                    slide,
                    (cx + pad, ry + 6.0, 22.0, row_h - 10.0),
                    "→" if is_hi else "—",
                    "card_body",
                    field=f"compare_mark_{ci}_{bi}",
                    name=f"Compare Mark {ci}_{bi}",
                    color=self.pal["accent_text"] if is_hi else self.pal["muted"],
                    bold=True,
                )
                self.place_text(
                    slide,
                    (cx + pad + 24.0, ry + 6.0, cw - 2 * pad - 24.0, row_h - 10.0),
                    item,
                    "card_body",
                    field=f"chapters[{ch_idx}].slides[{s_idx}].columns[{ci}].body[{bi}]",
                    name=f"Compare Item {ci}_{bi}",
                )

        notes = [sp["notes"]] if sp["notes"] else [S.note_text("compare", self.lang, title=sp["title"])]
        self._record_notes(slide, sp["title"], notes)

    def build_timeline(self, ch_idx: int, s_idx: int, sp: dict) -> None:
        g = self.g
        kicker = sp["kicker"] or f"{ch_idx + 1:02d}  /  {S.label('timeline_kicker', self.lang)}"
        slide = self._new_slide("content", "timeline", sp["title"])
        self._draw_chrome(slide, kicker, accent_header=True)

        th, _ = self._fit_height(sp["title"], "spread_title", g.col_w(12), 82.0)
        self.place_text(
            slide,
            (g.col_x(1), g.body_top, g.col_w(12), th),
            sp["title"],
            "spread_title",
            field=f"chapters[{ch_idx}].slides[{s_idx}].title",
            name="Title",
            placeholder=("title", None),
            element_role="title",
        )

        steps = sp["steps"]
        n = len(steps)
        axis_y = g.body_top + th + 96.0
        self.deck.add_line(slide, g.left, axis_y, g.right, axis_y, Stroke(self.pal["ink"], 1.2), name="Timeline Axis")

        gap = 14.0 if self.wide else 10.0
        col_w = (g.content_w - (n - 1) * gap) / n
        for i, st in enumerate(steps):
            cx = g.left + i * (col_w + gap)
            # Upper coordinate & date/phase label
            self.place_text(
                slide,
                (cx, axis_y - 76.0, col_w, 34.0),
                f"{i + 1:02d}",
                "agenda_num",
                field=f"chapters[{ch_idx}].slides[{s_idx}].steps[{i}].num",
                name=f"Step Num {i + 1}",
                color=self.pal["accent_text"],
            )
            if st["date"]:
                self.place_text(
                    slide,
                    (cx, axis_y - 36.0, col_w, 24.0),
                    st["date"],
                    "kicker",
                    field=f"chapters[{ch_idx}].slides[{s_idx}].steps[{i}].date",
                    name=f"Step Date {i + 1}",
                    color=self.pal["muted"],
                    anchor="b",
                )
            # Crisp Swiss square node on axis
            self.deck.add_shape(slide, (cx, axis_y - 5.0, 10.0, 10.0), "rect", fill=Fill(self.pal["accent"]), name=f"Timeline Node {i + 1}")
            # Vertical hairline drop + title + detail
            self.deck.add_line(slide, cx + 5.0, axis_y + 5.0, cx + 5.0, axis_y + 24.0, Stroke(self.pal["hair"], 0.85), name=f"Drop Line {i + 1}")
            self.place_text(
                slide,
                (cx, axis_y + 28.0, col_w, 48.0),
                st["heading"],
                "col_head",
                field=f"chapters[{ch_idx}].slides[{s_idx}].steps[{i}].heading",
                name=f"Step Head {i + 1}",
                size=17.5 if n <= 4 else 15.0,
            )
            if st["detail"]:
                self.place_text(
                    slide,
                    (cx, axis_y + 82.0, col_w, max(54.0, g.body_bottom - (axis_y + 82.0))),
                    st["detail"],
                    "card_body",
                    field=f"chapters[{ch_idx}].slides[{s_idx}].steps[{i}].detail",
                    name=f"Step Detail {i + 1}",
                    color=self.pal["muted"],
                    size=14.0 if n <= 4 else 12.5,
                )

        notes = [sp["notes"]] if sp["notes"] else [S.note_text("timeline", self.lang, title=sp["title"], n=n)]
        self._record_notes(slide, sp["title"], notes)

    def build_architecture(self, ch_idx: int, s_idx: int, sp: dict) -> None:
        g = self.g
        kicker = sp["kicker"] or f"{ch_idx + 1:02d}  /  {S.label('architecture_kicker', self.lang)}"
        slide = self._new_slide("content", "architecture", sp["title"])
        self._draw_chrome(slide, kicker, accent_header=True)

        th, _ = self._fit_height(sp["title"], "spread_title", g.col_w(12), 78.0)
        self.place_text(
            slide,
            (g.col_x(1), g.body_top, g.col_w(12), th),
            sp["title"],
            "spread_title",
            field=f"chapters[{ch_idx}].slides[{s_idx}].title",
            name="Title",
            placeholder=("title", None),
            element_role="title",
        )

        cur_y = g.body_top + th + 10.0
        if sp["support"]:
            sh, _ = self._fit_height(sp["support"], "speaker_meta", g.col_w(10), 40.0)
            self.place_text(
                slide,
                (g.col_x(1), cur_y, g.col_w(10), sh),
                sp["support"],
                "speaker_meta",
                field=f"chapters[{ch_idx}].slides[{s_idx}].support",
                name="Arch Lead",
                color=self.pal["muted"],
            )
            cur_y += sh + 12.0

        blocks = sp["blocks"]
        n = len(blocks)
        found_reserve = 52.0 if sp["footnote"] else 0.0
        avail_h = g.body_bottom - cur_y - found_reserve
        use_grid_2x2 = (not self.wide and n == 4)

        if use_grid_2x2:
            gap_x, gap_y = 16.0, 14.0
            bw = (g.content_w - gap_x) / 2.0
            bh = (avail_h - gap_y) / 2.0
            for i, blk in enumerate(blocks):
                bx = g.left + (i % 2) * (bw + gap_x)
                by = cur_y + (i // 2) * (bh + gap_y)
                self._draw_arch_block(slide, (bx, by, bw, bh), i, blk, ch_idx, s_idx)
        else:
            gap_x = 22.0 if self.wide else 16.0
            bw = (g.content_w - (n - 1) * gap_x) / n
            bh = min(260.0, avail_h)
            for i, blk in enumerate(blocks):
                bx = g.left + i * (bw + gap_x)
                self._draw_arch_block(slide, (bx, cur_y, bw, bh), i, blk, ch_idx, s_idx)
                if i < n - 1:
                    ay = cur_y + bh * 0.48
                    ax1 = bx + bw + 3.0
                    ax2 = bx + bw + gap_x - 5.0
                    self.deck.add_line(slide, ax1, ay, ax2, ay, Stroke(self.pal["accent"], 1.5), name=f"Arch Arrow {i + 1}")
                    self.deck.add_shape(slide, (ax2 - 3.0, ay - 3.0, 6.0, 6.0), "rect", fill=Fill(self.pal["accent"]), name=f"Arch Dot {i + 1}")

        if sp["footnote"]:
            fy = g.body_bottom - 38.0
            self.deck.add_shape(slide, (g.left, fy, g.content_w, 34.0), "rect", fill=Fill(self.pal["surface"]), stroke=Stroke(self.pal["hair"], 0.75), name="Foundation Strip")
            self.deck.add_shape(slide, (g.left, fy, 4.0, 34.0), "rect", fill=Fill(self.pal["accent"]), name="Foundation Accent")
            self.place_text(
                slide,
                (g.left + 14.0, fy + 4.0, g.content_w - 24.0, 26.0),
                sp["footnote"],
                "caption",
                field=f"chapters[{ch_idx}].slides[{s_idx}].footnote",
                name="Architecture Foundation",
                color=self.pal["ink"],
                bold=True,
                anchor="ctr",
            )

        notes = [sp["notes"]] if sp["notes"] else [S.note_text("architecture", self.lang, title=sp["title"])]
        self._record_notes(slide, sp["title"], notes)

    def _draw_arch_block(self, slide, box, idx: int, blk: dict, ch_idx: int, s_idx: int) -> None:
        bx, by, bw, bh = box
        is_hi = bool(blk.get("highlight"))
        self.deck.add_shape(
            slide,
            (bx, by, bw, bh),
            "rect",
            fill=Fill(self.pal["surface"] if not is_hi else self.pal["paper"]),
            stroke=Stroke(self.pal["accent"] if is_hi else self.pal["hair"], 1.25 if is_hi else 0.85),
            name=f"Arch Card {idx + 1}",
        )
        self.deck.add_shape(
            slide,
            (bx, by, bw, 4.0 if is_hi else 2.5),
            "rect",
            fill=Fill(self.pal["accent"] if is_hi else self.pal["ink"]),
            name=f"Arch Top {idx + 1}",
        )
        pad = 12.0
        tag = blk.get("number") or f"{idx + 1:02d}"
        self.place_text(
            slide,
            (bx + pad, by + 12.0, bw - 2 * pad, 20.0),
            tag,
            "kicker",
            field=f"chapters[{ch_idx}].slides[{s_idx}].blocks[{idx}].number",
            name=f"Arch Num {idx + 1}",
            color=self.pal["accent_text"],
        )
        self.place_text(
            slide,
            (bx + pad, by + 34.0, bw - 2 * pad, 46.0),
            blk["heading"],
            "col_head",
            field=f"chapters[{ch_idx}].slides[{s_idx}].blocks[{idx}].heading",
            name=f"Arch Head {idx + 1}",
            size=17.0 if self.wide else 15.0,
        )
        self.deck.add_line(slide, bx + pad, by + 84.0, bx + bw - pad, by + 84.0, Stroke(self.pal["hair"], 0.65), name=f"Arch Rule {idx + 1}")
        body_lines = blk["body"]
        self.place_text(
            slide,
            (bx + pad, by + 92.0, bw - 2 * pad, max(36.0, bh - 102.0)),
            body_lines,
            "card_body",
            field=f"chapters[{ch_idx}].slides[{s_idx}].blocks[{idx}].body",
            name=f"Arch Body {idx + 1}",
            color=self.pal["muted"],
            size=13.5 if self.wide else 12.5,
            space_before=0.25,
        )

    def build_metrics(self, ch_idx: int, s_idx: int, sp: dict) -> None:
        g = self.g
        kicker = sp["kicker"] or f"{ch_idx + 1:02d}  /  {S.label('metrics_kicker', self.lang)}"
        slide = self._new_slide("numbers", "metrics", sp["title"])
        self._draw_chrome(slide, kicker, accent_header=True)

        th, _ = self._fit_height(sp["title"], "spread_title", g.col_w(12), 82.0)
        self.place_text(
            slide,
            (g.col_x(1), g.body_top, g.col_w(12), th),
            sp["title"],
            "spread_title",
            field=f"chapters[{ch_idx}].slides[{s_idx}].title",
            name="Title",
            placeholder=("title", None),
            element_role="title",
        )

        stats = sp["metrics"]
        n = len(stats)
        band_top = g.body_top + th + 24.0
        foot_reserve = 40.0 if sp["footnote"] else 0.0
        band_h = g.body_bottom - band_top - foot_reserve
        self.deck.add_line(slide, g.left, band_top, g.right, band_top, Stroke(self.pal["hair"], 1.0), name="Metrics Top Rule")

        col_w = g.content_w / n
        for i, st in enumerate(stats):
            cx = g.left + i * col_w
            if i > 0:
                self.deck.add_line(slide, cx, band_top + 10.0, cx, band_top + band_h - 10.0, Stroke(self.pal["hair"], 0.85), name=f"Metrics Split {i}")
            pad_l = 0.0 if i == 0 else 18.0
            pad_r = 16.0 if i < n - 1 else 0.0
            iw = col_w - pad_l - pad_r
            ix = cx + pad_l
            is_hi = bool(st.get("highlight")) or (i == 0 and not any(m.get("highlight") for m in stats))

            if is_hi:
                self.deck.add_shape(slide, (ix, band_top - 2.0, min(64.0, iw), 3.5), "rect", fill=Fill(self.pal["accent"]), name=f"Metric Accent {i + 1}")
            self.place_text(
                slide,
                (ix, band_top + 14.0, iw, 20.0),
                f"M-{i + 1:02d}",
                "kicker",
                field=f"chapters[{ch_idx}].slides[{s_idx}].metrics[{i}].code",
                name=f"Metric Code {i + 1}",
                color=self.pal["accent_text"] if is_hi else self.pal["muted"],
            )
            self.place_text(
                slide,
                (ix, band_top + 42.0, iw, 88.0),
                st["value"],
                "metric_value",
                field=f"chapters[{ch_idx}].slides[{s_idx}].metrics[{i}].value",
                name=f"Metric Value {i + 1}",
                color=self.pal["accent_text"] if is_hi else self.pal["ink"],
                size=(62.0 if n <= 3 else 46.0) if self.wide else (48.0 if n <= 3 else 36.0),
            )
            self.place_text(
                slide,
                (ix, band_top + 138.0, iw, 48.0),
                st["label"],
                "metric_label",
                field=f"chapters[{ch_idx}].slides[{s_idx}].metrics[{i}].label",
                name=f"Metric Label {i + 1}",
                bold=True,
            )
            if st["detail"]:
                self.place_text(
                    slide,
                    (ix, band_top + 190.0, iw, max(40.0, band_h - 200.0)),
                    st["detail"],
                    "metric_detail",
                    field=f"chapters[{ch_idx}].slides[{s_idx}].metrics[{i}].detail",
                    name=f"Metric Detail {i + 1}",
                    color=self.pal["muted"],
                )

        if sp["footnote"]:
            self.place_text(
                slide,
                (g.left, g.body_bottom - 28.0, g.content_w, 24.0),
                sp["footnote"],
                "caption",
                field=f"chapters[{ch_idx}].slides[{s_idx}].footnote",
                name="Metrics Footnote",
                color=self.pal["muted"],
                anchor="b",
            )

        notes = [sp["notes"]] if sp["notes"] else [S.note_text("metrics", self.lang, title=sp["title"])]
        self._record_notes(slide, sp["title"], notes)

    def build_closing(self) -> None:
        closing = self.info["closing"]
        if closing is None:
            return
        g = self.g
        title = closing.get("title") or S.label("closing_default", self.lang)
        slide = self._new_slide("title", "closing", title)
        self._draw_chrome(slide, S.label("closing_kicker", self.lang), accent_header=True)

        # Asymmetric 8 + 4 closing: left CTA & contact, right Swiss QR frame
        vx = g.col_x(9) - g.gutter * 0.5
        self.deck.add_line(slide, vx, g.body_top, vx, g.body_bottom, Stroke(self.pal["hair"], 0.85), name="Closing Split V")

        lx, lw = g.col_x(1), g.col_w(8) - 4.0
        title_top = g.body_top + 8.0
        max_title_h = min(168.0, g.body_h * 0.44)
        title_h, _ = self._fit_height(title, "closing_title", lw, max_title_h)
        title_h = max(title_h, 64.0)
        self.place_text(
            slide,
            (lx, title_top, lw, title_h),
            title,
            "closing_title",
            field="closing.title",
            name="Title",
            placeholder=("ctrTitle", None),
            element_role="title",
        )
        accent_y = title_top + title_h + 16.0
        self.deck.add_shape(slide, (lx, accent_y, 68.0, 4.0), "rect", fill=Fill(self.pal["accent"]), name="Closing Accent Rule")

        cur_y = accent_y + 14.0
        rem_h = max(60.0, g.body_bottom - cur_y)
        if closing.get("subtitle"):
            sub_h = min(64.0, rem_h * 0.46)
            self.place_text(
                slide,
                (lx, cur_y, lw, sub_h),
                closing["subtitle"],
                "cover_sub",
                field="closing.subtitle",
                name="Closing Subtitle",
                color=self.pal["ink"],
            )
            cur_y += sub_h + 8.0

        contact_lines = []
        if closing.get("cta"):
            contact_lines.append(closing["cta"])
        if closing.get("contact"):
            contact_lines.append(closing["contact"])
        if not contact_lines:
            contact_lines.append(self.info["speaker_name"])
        contact_h = max(36.0, min(78.0, g.body_bottom - cur_y))
        contact_y = g.body_bottom - contact_h
        self.place_text(
            slide,
            (lx, contact_y, lw, contact_h),
            contact_lines,
            "speaker_meta",
            field="closing.contact",
            name="Closing Contact",
            color=self.pal["muted"],
            bold=True,
            anchor="b",
            space_before=0.18,
        )

        # Right 4 columns: QR code image or Swiss geometric QR placeholder
        rx, rw = g.col_x(9) + 6.0, g.col_w(4) - 6.0
        qr_side = min(rw, g.body_h - 76.0, 210.0)
        qx = rx + (rw - qr_side) * 0.5
        qy = g.body_top + 20.0

        if closing.get("qr_image") is not None:
            self.deck.add_shape(slide, (qx - 6.0, qy - 6.0, qr_side + 12.0, qr_side + 12.0), "rect", fill=Fill("FFFFFF"), stroke=Stroke(self.pal["hair"], 0.85), name="QR Backing")
            self.deck.add_picture(
                slide,
                (qx, qy, qr_side, qr_side),
                closing["qr_image"],
                descr=closing.get("qr_alt") or "Event resource QR code",
                fit="contain",
                name="QR Code Image",
            )
        else:
            self.deck.add_shape(
                slide,
                (qx, qy, qr_side, qr_side),
                "rect",
                fill=Fill(self.pal["surface"]),
                stroke=Stroke(self.pal["hair"], 1.0),
                name="QR Placeholder Frame",
            )
            # Four Swiss corner brackets in single accent
            arm = 16.0
            tk = 2.5
            for cx0, cy0, dx, dy in (
                (qx, qy, 1, 1),
                (qx + qr_side - arm, qy, -1, 1),
                (qx, qy + qr_side - tk, 1, -1),
                (qx + qr_side - arm, qy + qr_side - tk, -1, -1),
            ):
                self.deck.add_shape(slide, (cx0, cy0, arm, tk), "rect", fill=Fill(self.pal["accent"]), name="QR Bracket H")
            for cx0, cy0 in (
                (qx, qy),
                (qx + qr_side - tk, qy),
                (qx, qy + qr_side - arm),
                (qx + qr_side - tk, qy + qr_side - arm),
            ):
                self.deck.add_shape(slide, (cx0, cy0, tk, arm), "rect", fill=Fill(self.pal["accent"]), name="QR Bracket V")
            self.place_text(
                slide,
                (qx + 12.0, qy + qr_side * 0.34, qr_side - 24.0, 32.0),
                S.label("qr_placeholder_title", self.lang),
                "col_head",
                field="closing.qr_title",
                name="QR Placeholder Title",
                color=self.pal["ink"],
                align="ctr",
                anchor="ctr",
                size=16.0,
            )
            self.place_text(
                slide,
                (qx + 12.0, qy + qr_side * 0.54, qr_side - 24.0, 44.0),
                closing.get("qr_label") or S.label("qr_placeholder_hint", self.lang),
                "caption",
                field="closing.qr_hint",
                name="QR Placeholder Hint",
                color=self.pal["muted"],
                align="ctr",
                anchor="t",
            )

        if closing.get("qr_url"):
            self.place_text(
                slide,
                (rx, qy + qr_side + 16.0, rw, 40.0),
                closing["qr_url"],
                "caption",
                field="closing.qr_url",
                name="QR URL Label",
                color=self.pal["accent_text"],
                bold=True,
                align="ctr",
            )

        notes = [closing["notes"]] if closing.get("notes") else [S.note_text("closing", self.lang)]
        self._record_notes(slide, title, notes)

    # ------------------------------------------------------------------ driver

    def build_all(self) -> "SwissTalkBuilder":
        self.build_cover()
        self.build_agenda()
        dispatch = {
            "thesis": self.build_thesis,
            "speaker": self.build_speaker,
            "quote": self.build_quote,
            "compare": self.build_compare,
            "timeline": self.build_timeline,
            "architecture": self.build_architecture,
            "metrics": self.build_metrics,
        }
        for ch_idx, ch in enumerate(self.info["chapters"]):
            if self.info["transitions"] and ch_idx > 0:
                self.build_transition(ch_idx)
            self.build_divider(ch_idx, ch)
            for s_idx, sp in enumerate(ch["slides"]):
                dispatch[sp["type"]](ch_idx, s_idx, sp)
        self.build_closing()
        return self


def build_deck(deck, pal: dict, choice: dict, info: dict, safe_mode: str = "none") -> SwissTalkBuilder:
    return SwissTalkBuilder(deck, pal, choice, info, safe_mode=safe_mode).build_all()
