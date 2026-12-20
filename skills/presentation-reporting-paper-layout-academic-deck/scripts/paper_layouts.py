"""Paper Layout academic slide builder for PPT-110 Paper Layout Academic Deck.

Implements authentic journal/paper typography and grid grammar using skilland_pptx
primitives only (pure standard library, reproducible OOXML, editable text/tables/shapes):
  - Editorial running header (section running head + paper running title) & double/hairline rules
  - Noto Serif titles & subheadings paired with Noto Sans body & booktabs tables
  - Journal Masthead, Abstract Split, and Chinese Degree/Academic Paper covers
  - Two-column academic grids with structured Margin Notes & Reading Notes rails
  - Booktabs three-line tables (caption above, 1.5 pt top/bottom + 0.75 pt midrule, footnote below)
  - Numbered figures (Fig. 1 / 图 1 caption below, optional side reading notes)
  - Findings <-> Paper Evidence traceability matrix, GB/T 7714 / APA 7th references, backup slides
"""

from __future__ import annotations

import re

import paper_text as PT
from paper_model import BackupItem, FigureData, OutlineItem, PaperModel, TableData
from paper_style import Look
from skilland_pptx import components as C
from skilland_pptx.richtext import HEIGHT_FILL, Insets, Paragraph, TextFrame, TypeSpec, para
from skilland_pptx.slide import Cell, Fill, Stroke, Table


NUMERIC_WITH_UNIT_RE = re.compile(r"^[+\-−]?\d[\d,.]*(?:\s*(?:%|ms|s|h|dB|mW|°C|K|km|m|cm|mm|GB|MB|pp))?$")


class PaperLayoutBuilder:
    def __init__(self, deck, look: Look, model: PaperModel):
        self.deck = deck
        self.look = look
        self.model = model
        self.lang = look.lang
        self.meta: list[dict] = []
        self.layout_notes: list[str] = []
        self.artifact_slides: dict[str, int] = {}

    def _record(self, slide, *, part: str, kind: str, notes: str = "") -> int:
        if notes:
            self.deck.set_notes(slide, notes)
        self.meta.append({"part": part, "kind": kind})
        return len(self.deck.slides)

    def _header(self, slide, title: str, kicker: str, *, backup: bool = False) -> None:
        c = self.look.c
        W = self.deck.width
        mx = self.deck.geometry.margin_x
        cw = W - 2 * mx

        # Editorial running header row (left: section running head; right: short paper title)
        run_y = 10.0
        run_h = 20.0
        left_w = cw * 0.48
        right_w = cw - left_w - 10.0
        k_color = c["backup_band"] if backup else c["accent_text"]
        self.deck.add_text(
            slide, (mx, run_y, left_w, run_h), [kicker],
            self.look.spec("kicker", color=k_color),
            insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name="Kicker",
        )
        run_right = self.model.info.running_title
        if self.model.info.venue and self.look.size == "16:9":
            cand = f"{self.model.info.venue} · {run_right}"
            run_right = cand if len(cand) <= 62 else run_right
        self.deck.add_text(
            slide, (mx + left_w + 10.0, run_y, right_w, run_h), [run_right],
            self.look.spec("running_head", align="r", color=c["muted"]),
            insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name="Running Head",
        )
        # Hairline under running header
        self.deck.add_line(slide, mx, 32.0, W - mx, 32.0, Stroke(c["line"], 0.6), name="Running Rule", role="decoration")

        # Noto Serif Slide Title placeholder
        t_spec = self.look.spec("title")
        shape = self.deck.add_text(
            slide, (mx, 36.0, cw, 62.0), [title], t_spec,
            anchor="b", name="Title", placeholder=("title", None),
        )
        slide.title = title

        # Booktabs editorial rule below title + subtle accent tick
        rule_y = shape.y + shape.h + 5.0
        self.deck.add_line(slide, mx, rule_y, W - mx, rule_y, Stroke(c["rule_strong"], 1.35), name="Title Rule", role="decoration")
        tick_color = c["backup_band"] if backup else c["accent"]
        self.deck.add_shape(slide, (mx, rule_y - 1.5, 48.0, 3.0), "rect", fill=Fill(tick_color),
                            name="Title Accent Tick", role="decoration")
        # Subtle bottom folio hairline above footer
        self.deck.add_line(slide, mx, self.deck.height - 44.0, W - mx, self.deck.height - 44.0,
                           Stroke(c["line"], 0.5), name="Footer Rule", role="decoration")

    def _content_rect(self) -> tuple[float, float, float, float]:
        mx = self.deck.geometry.margin_x
        cw = self.deck.width - 2 * mx
        return (mx, 114.0, cw, 374.0)

    def _editorial_panel(self, slide, box, *, fill: str | None = None, top_rule: str | None = None,
                         left_rule: str | None = None, border: bool = True, name: str = "Panel"):
        """Crisp square-cornered academic paper frame (no bulky corporate rounding)."""
        c = self.look.c
        x, y, w, h = box
        self.deck.add_shape(
            slide, box, "rect",
            fill=Fill(fill or c["surface"]),
            stroke=Stroke(c["line"], 0.65) if border else None,
            name=name,
            role="card",
        )
        if top_rule:
            self.deck.add_shape(slide, (x, y, w, 2.5), "rect", fill=Fill(top_rule),
                                name=f"{name} Top Rule", role="decoration")
        if left_rule:
            self.deck.add_shape(slide, (x, y, 3.0, h), "rect", fill=Fill(left_rule),
                                name=f"{name} Left Rule", role="decoration")

    # ------------------------------------------------------------------ 1. Cover

    def build_cover(self) -> None:
        info = self.model.info
        W = self.deck.width
        mx = self.deck.geometry.margin_x
        slide = self.deck.new_slide("title", no_footer=True, component="cover")
        slide.title = info.title

        has_logo = bool(info.logo_path and info.logo_authorized)

        if info.chinese_degree_cover or self.look.cover_variant == "formal-degree":
            self._build_formal_degree_cover(slide, has_logo=has_logo)
        elif self.look.cover_variant == "paper-abstract-split" and self.look.size == "16:9":
            self._build_abstract_split_cover(slide, has_logo=has_logo)
        else:
            self._build_paper_masthead_cover(slide, has_logo=has_logo)

        if has_logo:
            self.deck.add_picture(
                slide, (W - mx - 104, 34, 104, 38), info.logo_path,
                descr=f"{info.institution} logo", fit="contain", name="Institution Logo",
            )

        self._record(slide, part="main", kind="cover", notes=self._cover_notes())

    def _cover_meta_pairs(self) -> list[tuple[str, str]]:
        info = self.model.info
        dept_major = " / ".join(x for x in (info.department, info.major) if x)
        pairs: list[tuple[str, str]] = [
            (PT.cover_label("author", self.lang), info.author),
        ]
        if info.student_id:
            pairs.append((PT.cover_label("student_id", self.lang), info.student_id))
        if info.advisor:
            pairs.append((PT.cover_label("advisor", self.lang), info.advisor))
        if dept_major:
            pairs.append((PT.cover_label("department", self.lang), dept_major))
        if info.venue and not info.chinese_degree_cover:
            pairs.append((PT.cover_label("venue", self.lang), info.venue))
        else:
            pairs.append((PT.cover_label("institution", self.lang), info.institution))
        pairs.append((PT.cover_label("date", self.lang), info.date))
        if info.committee:
            pairs.append((PT.cover_label("committee", self.lang), info.committee))
        return pairs

    def _build_paper_masthead_cover(self, slide, *, has_logo: bool) -> None:
        info = self.model.info
        c = self.look.c
        W, H = self.deck.width, self.deck.height
        mx = self.deck.geometry.margin_x
        cw = W - 2 * mx

        # Classic journal double rule at top
        self.deck.add_line(slide, mx, 22.0, W - mx, 22.0, Stroke(c["rule_strong"], 2.25), name="Masthead Heavy Rule", role="decoration")
        self.deck.add_line(slide, mx, 26.5, W - mx, 26.5, Stroke(c["line"], 0.6), name="Masthead Hairline", role="decoration")

        top_w = cw - (116.0 if has_logo else 0.0)
        masthead_left = " · ".join(x for x in (info.venue or info.degree or PT.t("paper_kicker", self.lang), info.institution) if x)
        self.deck.add_text(
            slide, (mx, 34.0, top_w * 0.76, 26.0), [masthead_left],
            self.look.spec("kicker", size=11.5, min_size=10.0),
            insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name="Paper Masthead",
        )
        if not has_logo:
            self.deck.add_text(
                slide, (mx + top_w * 0.78, 34.0, top_w * 0.22, 26.0), [info.date],
                self.look.spec("running_head", align="r", color=c["muted"]),
                insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name="Cover Date",
            )
        self.deck.add_line(slide, mx, 66.0, W - mx, 66.0, Stroke(c["line"], 0.75), name="Masthead Bottom Rule", role="decoration")

        # Serif Paper Title + Optional Subtitle
        title_h = 120.0 if info.subtitle else 148.0
        t_shape = C.auto_text(
            self.deck, slide, mx, 84.0, cw, title_h, [info.title],
            self.look.spec("cover_title"), name="Title", placeholder=("ctrTitle", None),
        )
        y_cur = t_shape.y + t_shape.h + 6.0
        if info.subtitle:
            s_shape = C.auto_text(
                self.deck, slide, mx, y_cur, cw, 50.0, [info.subtitle],
                self.look.spec("cover_subtitle"), name="Subtitle", placeholder=("subTitle", 1),
            )
            y_cur = s_shape.y + s_shape.h + 10.0

        # Author & Affiliation Block
        affil_parts = [x for x in (info.department, info.major, info.lab, info.institution) if x and not x.startswith(("[", "【"))]
        author_line = info.author + (f"  |  {PT.cover_label('advisor', self.lang)}: {info.advisor}" if info.advisor else "")
        affil_line = " · ".join(dict.fromkeys(affil_parts)) if affil_parts else info.institution
        self.deck.add_text(
            slide, (mx, y_cur, cw, 28.0), [author_line],
            self.look.spec("card_title", size=15.0, min_size=12.0, color=c["title"]),
            insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name="Author Line",
        )
        self.deck.add_text(
            slide, (mx, y_cur + 28.0, cw, 24.0), [affil_line],
            self.look.spec("cover_meta", size=13.0, min_size=11.0, color=c["muted"]),
            insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name="Affiliation Line",
        )
        y_box = max(y_cur + 62.0, 314.0)
        box_h = H - y_box - 28.0

        # Journal Abstract & Keywords Box (booktabs top/bottom framed)
        if info.abstract:
            self.deck.add_shape(slide, (mx, y_box, cw, box_h), "rect", fill=Fill(c["margin_bg"]),
                                name="Abstract Box", role="card")
            self.deck.add_line(slide, mx, y_box, W - mx, y_box, Stroke(c["rule_strong"], 1.25),
                               name="Abstract Top Rule", role="decoration")
            self.deck.add_line(slide, mx, y_box + box_h, W - mx, y_box + box_h, Stroke(c["rule_strong"], 1.25),
                               name="Abstract Bottom Rule", role="decoration")

            has_right = bool(info.keywords or info.contact or info.venue)
            side_by_side = has_right and self.look.size == "16:9"
            if side_by_side:
                abs_w = cw * 0.65
                meta_x = mx + abs_w + 14.0
                meta_w = cw - abs_w - 26.0
                self.deck.add_line(slide, mx + abs_w + 4.0, y_box + 12.0, mx + abs_w + 4.0, y_box + box_h - 12.0,
                                   Stroke(c["line"], 0.75), name="Abstract Divider", role="decoration")
            else:
                abs_w = cw - 24.0

            kw_strip_h = 44.0 if (has_right and not side_by_side) else 0.0
            abs_body_h = box_h - 40.0 - (kw_strip_h + 6.0 if kw_strip_h else 0.0)
            self.deck.add_text(
                slide, (mx + 14.0, y_box + 8.0, abs_w - 16.0, 20.0), [PT.t("abstract_label", self.lang)],
                self.look.spec("kicker", size=11.0, min_size=10.0),
                insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name="Abstract Label",
            )
            self.deck.add_text(
                slide, (mx + 14.0, y_box + 29.0, abs_w - 16.0, abs_body_h), [info.abstract],
                self.look.spec("cover_meta", size=13.0 if side_by_side else 12.0, min_size=10.5, color=c["text"]),
                insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="t", name="Abstract Body",
            )
            if has_right:
                right_lines = []
                if info.keywords:
                    sep = "；" if self.lang in ("zh", "ja") else ", "
                    colon = "：" if self.lang in ("zh", "ja") else ": "
                    right_lines.append(f"{PT.t('keywords_label', self.lang)}{colon}{sep.join(info.keywords)}")
                if info.venue and side_by_side:
                    right_lines.append(f"{PT.cover_label('venue', self.lang)}: {info.venue}")
                if info.contact:
                    right_lines.append(info.contact)
                if not right_lines:
                    right_lines.append(info.date)
                if side_by_side:
                    self.deck.add_text(
                        slide, (meta_x, y_box + 12.0, meta_w, box_h - 24.0), [para(rl) for rl in right_lines],
                        self.look.spec("caption", size=11.5, min_size=10.0, color=c["muted"], space_before=0.30),
                        insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="t", name="Cover Keywords",
                    )
                else:
                    ky = y_box + box_h - kw_strip_h - 4.0
                    self.deck.add_line(slide, mx + 14.0, ky, W - mx - 14.0, ky, Stroke(c["line"], 0.65),
                                       name="Abstract Keywords Rule", role="decoration")
                    self.deck.add_text(
                        slide, (mx + 14.0, ky + 4.0, cw - 28.0, kw_strip_h), [para(" · ".join(right_lines))],
                        self.look.spec("caption", size=11.0, min_size=10.0, color=c["muted"]),
                        insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name="Cover Keywords",
                    )
        else:
            # Compact structured metadata panel if no abstract supplied
            self.deck.add_shape(slide, (mx, y_box, cw, box_h), "rect", fill=Fill(c["margin_bg"]),
                                name="Cover Meta Panel", role="card")
            self.deck.add_line(slide, mx, y_box, W - mx, y_box, Stroke(c["rule_strong"], 1.25),
                               name="Meta Top Rule", role="decoration")
            self.deck.add_line(slide, mx, y_box + box_h, W - mx, y_box + box_h, Stroke(c["rule_strong"], 1.25),
                               name="Meta Bottom Rule", role="decoration")
            pairs = self._cover_meta_pairs()
            col_w = (cw - 36.0) / 2
            rows_n = (len(pairs) + 1) // 2
            row_h = (box_h - 20.0) / max(1, rows_n)
            mspec = self.look.spec("cover_meta", size=13.5, min_size=11.0, color=c["text"])
            for idx, (lbl, val) in enumerate(pairs):
                cx = mx + 14.0 + (idx % 2) * (col_w + 12.0)
                cy = y_box + 10.0 + (idx // 2) * row_h
                sep = "：" if self.lang in ("zh", "ja") else ": "
                self.deck.add_text(slide, (cx, cy, col_w - 4.0, row_h), [f"{lbl}{sep}{val}"], mspec,
                                   anchor="ctr", name=f"Cover Meta {idx + 1}")

    def _build_abstract_split_cover(self, slide, *, has_logo: bool) -> None:
        """Asymmetric journal title page: left editorial title/authors, right vertical margin abstract dossier."""
        info = self.model.info
        c = self.look.c
        W, H = self.deck.width, self.deck.height
        mx = self.deck.geometry.margin_x
        cw = W - 2 * mx

        left_w = cw * 0.62
        right_x = mx + left_w + 20.0
        right_w = cw - left_w - 20.0

        # Right margin abstract dossier column
        self.deck.add_shape(slide, (right_x - 10.0, 0.0, W - right_x + 10.0, H), "rect",
                            fill=Fill(c["margin_bg"]), name="Margin Cover Column", role="decoration")
        self.deck.add_line(slide, right_x - 10.0, 0.0, right_x - 10.0, H, Stroke(c["line"], 1.0),
                           name="Margin Cover Rule", role="decoration")
        self.deck.add_shape(slide, (0.0, 0.0, W, 6.0), "rect", fill=Fill(c["rule_strong"]),
                            name="Top Editorial Bar", role="decoration")

        # Left column: Masthead, Serif Title, Subtitle, Author & Affiliation
        masthead = " · ".join(x for x in (info.venue or info.degree or PT.t("paper_kicker", self.lang), info.date) if x)
        self.deck.add_text(
            slide, (mx, 44.0, left_w, 26.0), [masthead],
            self.look.spec("kicker"), insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name="Paper Masthead",
        )
        self.deck.add_shape(slide, (mx, 76.0, 56.0, 3.0), "rect", fill=Fill(c["accent"]), name="Cover Accent", role="decoration")

        t_shape = C.auto_text(
            self.deck, slide, mx, 96.0, left_w, 175.0, [info.title],
            self.look.spec("cover_title", size=34.0), name="Title", placeholder=("ctrTitle", None),
        )
        y_cur = t_shape.y + t_shape.h + 10.0
        if info.subtitle:
            s_shape = C.auto_text(
                self.deck, slide, mx, y_cur, left_w, 64.0, [info.subtitle],
                self.look.spec("cover_subtitle"), name="Subtitle", placeholder=("subTitle", 1),
            )
            y_cur = s_shape.y + s_shape.h + 12.0

        meta_y = max(y_cur + 14.0, 366.0)
        self.deck.add_line(slide, mx, meta_y, mx + left_w, meta_y, Stroke(c["rule_strong"], 1.2),
                           name="Author Rule", role="decoration")
        auth_lines = [info.author]
        aff = " · ".join(x for x in (info.department, info.major, info.lab, info.institution) if x and not x.startswith(("[", "【")))
        auth_lines.append(aff or info.institution)
        if info.advisor:
            sep = "：" if self.lang in ("zh", "ja") else ": "
            auth_lines.append(f"{PT.cover_label('advisor', self.lang)}{sep}{info.advisor}")
        self.deck.add_text(
            slide, (mx, meta_y + 12.0, left_w, H - meta_y - 32.0), [para(a) for a in auth_lines],
            self.look.spec("cover_meta", size=14.0, min_size=11.0, color=c["text"], space_before=0.25),
            anchor="t", name="Author Meta Block",
        )

        # Right column: Abstract + Keywords + Contact
        ry = 86.0 if has_logo else 44.0
        self.deck.add_text(
            slide, (right_x, ry, right_w, 22.0), [PT.t("abstract_label", self.lang)],
            self.look.spec("kicker", size=11.0), anchor="ctr", name="Abstract Label",
        )
        self.deck.add_line(slide, right_x, ry + 24.0, right_x + right_w, ry + 24.0, Stroke(c["accent"], 1.25),
                           name="Abstract Accent Rule", role="decoration")
        abs_text = info.abstract or ("; ".join(self.model.motivation[:2]) if self.model.motivation else info.title)
        self.deck.add_text(
            slide, (right_x, ry + 34.0, right_w, 240.0), [abs_text],
            self.look.spec("margin_note", size=12.5, min_size=10.5, color=c["text"]),
            anchor="t", name="Abstract Body",
        )
        kw_y = max(ry + 286.0, 354.0)
        self.deck.add_line(slide, right_x, kw_y, right_x + right_w, kw_y, Stroke(c["line"], 0.75),
                           name="Keywords Rule", role="decoration")
        kw_lines = []
        if info.keywords:
            sep = "；" if self.lang in ("zh", "ja") else ", "
            colon = "：" if self.lang in ("zh", "ja") else ": "
            kw_lines.append(f"{PT.t('keywords_label', self.lang)}{colon}{sep.join(info.keywords)}")
        if info.contact:
            kw_lines.append(info.contact)
        if not kw_lines:
            kw_lines.append(f"{PT.cover_label('date', self.lang)}: {info.date}")
        self.deck.add_text(
            slide, (right_x, kw_y + 10.0, right_w, H - kw_y - 26.0), [para(k) for k in kw_lines],
            self.look.spec("caption", size=11.5, min_size=10.5, color=c["muted"], space_before=0.25),
            anchor="t", name="Cover Keywords",
        )

    def _build_formal_degree_cover(self, slide, *, has_logo: bool) -> None:
        """Formal Chinese academic / degree thesis paper cover with booktabs metadata grid."""
        info = self.model.info
        c = self.look.c
        W, H = self.deck.width, self.deck.height
        mx = self.deck.geometry.margin_x
        cw = W - 2 * mx

        # Editorial double top rule & bottom hairline
        self.deck.add_line(slide, mx, 20.0, W - mx, 20.0, Stroke(c["rule_strong"], 2.25), name="Cover Top Heavy", role="decoration")
        self.deck.add_line(slide, mx, 24.5, W - mx, 24.5, Stroke(c["accent"], 1.0), name="Cover Top Accent", role="decoration")
        self.deck.add_line(slide, mx, H - 20.0, W - mx, H - 20.0, Stroke(c["rule_strong"], 1.25), name="Cover Bottom Rule", role="decoration")

        inst_line = " · ".join(x for x in (info.institution, info.lab) if x)
        top_w = cw - (116.0 if has_logo else 0.0)
        self.deck.add_text(
            slide, (mx, 32.0, top_w, 26.0), [inst_line],
            self.look.spec("card_title", size=15.5, min_size=12.0, color=c["title"]),
            insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name="Institution Header",
        )
        degree_badge = info.degree or info.venue or PT.t("paper_kicker", self.lang)
        self.deck.add_text(
            slide, (mx, 58.0, top_w, 22.0), [degree_badge],
            self.look.spec("kicker"), insets=Insets(2.0, 1.0, 2.0, 1.0),
            anchor="ctr", name="Degree Badge",
        )
        self.deck.add_line(slide, mx, 86.0, W - mx, 86.0, Stroke(c["line"], 0.75), name="Header Rule", role="decoration")

        # Main Serif Paper Title & Subtitle
        title_h = 122.0 if info.subtitle else 154.0
        t_shape = C.auto_text(
            self.deck, slide, mx, 102.0, cw, title_h, [info.title],
            self.look.spec("cover_title"), name="Title", placeholder=("ctrTitle", None),
        )
        y_after = t_shape.y + t_shape.h + 8.0
        if info.subtitle:
            s_shape = C.auto_text(
                self.deck, slide, mx, y_after, cw, 50.0, [info.subtitle],
                self.look.spec("cover_subtitle"), name="Subtitle", placeholder=("subTitle", 1),
            )
            y_after = s_shape.y + s_shape.h + 10.0

        # Structured Booktabs Degree/Academic Metadata Panel
        pairs = self._cover_meta_pairs()
        kw_h = 30.0 if info.keywords else 0.0
        card_top = max(y_after + 8.0, 304.0)
        card_h = H - card_top - 30.0 - (kw_h + 8.0 if kw_h else 0.0)
        self._editorial_panel(slide, (mx, card_top, cw, card_h), fill=c["margin_bg"],
                              top_rule=c["rule_strong"], left_rule=c["accent"], name="Academic Meta Card")
        cols = 2
        rows_n = (len(pairs) + 1) // 2
        col_w = (cw - 36.0) / cols
        row_h = (card_h - 18.0) / max(1, rows_n)
        meta_spec = self.look.spec("cover_meta", size=13.5, min_size=11.0, color=c["text"])
        for idx, (lbl, val) in enumerate(pairs):
            col = idx % 2
            row = idx // 2
            cx = mx + 18.0 + col * (col_w + 10.0)
            cy = card_top + 9.0 + row * row_h
            sep = "：" if self.lang in ("zh", "ja") else ": "
            self.deck.add_text(
                slide, (cx, cy, col_w - 6.0, row_h), [f"{lbl}{sep}{val}"], meta_spec,
                insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name=f"Cover Meta {idx + 1}",
            )

        if info.keywords:
            sep = "；" if self.lang in ("zh", "ja") else ", "
            colon = "：" if self.lang in ("zh", "ja") else ": "
            kw_text = f"{PT.t('keywords_label', self.lang)}{colon}{sep.join(info.keywords)}"
            self.deck.add_text(
                slide, (mx, card_top + card_h + 8.0, cw, kw_h), [kw_text],
                self.look.spec("caption", size=12.0, min_size=10.5, color=c["muted"]),
                insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name="Cover Keywords",
            )

    def _cover_notes(self) -> str:
        info = self.model.info
        if self.lang == "zh":
            return (
                f"各位老师、同学好，我是{info.author}，今天以论文版式汇报研究工作《{info.title}》。"
                f"预计用时约 {info.target_duration_min} 分钟，汇报中的所有图表、数值与参考文献均严格对应研究材料。"
            )
        if self.lang == "ja":
            return (
                f"皆様、{info.author}と申します。本日は「{info.title}」について約 {info.target_duration_min} 分で報告いたします。"
                f"図表番号・数値・参考文献はすべて提供研究資料と一致させています。"
            )
        if self.lang == "ko":
            return (
                f"안녕하십니까, {info.author}입니다. 오늘은 '{info.title}'에 대해 약 {info.target_duration_min}분간 발표하겠습니다."
                f"모든 도표 번호, 수치 및 참고문헌은 연구 원자료에 근거합니다."
            )
        return (
            f"Hello everyone. I am {info.author}, presenting \"{info.title}\". "
            f"This paper presentation runs about {info.target_duration_min} minutes; all figures, tables, metrics, and citations are strictly grounded in the research material."
        )

    # ------------------------------------------------------------------ 2. Paper Structure / Contents

    def build_outline(self) -> None:
        items = self.model.outline
        if not items:
            items = [
                OutlineItem(title=PT.t("introduction", self.lang), minutes=None, section="§1"),
                OutlineItem(title=PT.t("methodology", self.lang), minutes=None, section="§2"),
                OutlineItem(title=PT.t("results_headline", self.lang), minutes=None, section="§3"),
                OutlineItem(title=PT.t("findings", self.lang), minutes=None, section="§4"),
                OutlineItem(title=PT.t("discussion", self.lang), minutes=None, section="§5"),
            ]
        if len(items) > 8:
            items = items[:8]
            self.layout_notes.append("outline trimmed to 8 sections for paper contents legibility")

        c = self.look.c
        slide = self.deck.new_slide("title_only", component="outline")
        self._header(slide, PT.t("outline", self.lang), PT.t("outline_kicker", self.lang))
        x, y, w, h = self._content_rect()

        n = len(items)
        cols = 2 if (n > 5 or (n > 4 and self.look.size == "16:9")) else 1
        rows_n = (n + cols - 1) // cols
        gap_x = 28.0
        bar_h = 34.0
        grid_h = h - bar_h - 16.0
        col_w = (w - gap_x * (cols - 1)) / cols
        row_h = min(64.0, grid_h / max(1, rows_n))

        if cols == 2:
            mid_x = x + col_w + gap_x / 2
            self.deck.add_line(slide, mid_x, y + 4.0, mid_x, y + row_h * rows_n - 4.0,
                               Stroke(c["line"], 0.75), name="Contents Divider", role="decoration")

        for idx, oi in enumerate(items):
            col = idx // rows_n
            row = idx % rows_n
            cx = x + col * (col_w + gap_x)
            cy = y + row * row_h
            sec_tag = oi.section or f"§{idx + 1}"
            self.deck.add_text(
                slide, (cx, cy + 4.0, 44.0, row_h - 10.0), [sec_tag],
                self.look.spec("card_title", size=15.0, min_size=12.0, color=c["accent_text"]),
                insets=Insets(2.0, 2.0, 2.0, 2.0), anchor="ctr", name=f"Outline Num {idx + 1}",
            )
            pill_w = 64.0 if oi.minutes is not None else 0.0
            txt_w = col_w - 48.0 - pill_w - 8.0
            self.deck.add_text(
                slide, (cx + 46.0, cy + 4.0, txt_w, row_h - 10.0), [oi.title],
                self.look.spec("body_small", bold=True, color=c["title"]),
                insets=Insets(4.0, 2.0, 4.0, 2.0), anchor="ctr", name=f"Outline Title {idx + 1}",
            )
            if oi.minutes is not None:
                min_txt = f"{oi.minutes} {PT.t('min_unit', self.lang)}"
                self.deck.add_text(
                    slide, (cx + col_w - pill_w, cy + 4.0, pill_w, row_h - 10.0), [min_txt],
                    self.look.spec("caption", bold=True, color=c["muted"], align="r"),
                    insets=Insets(2.0, 2.0, 2.0, 2.0), anchor="ctr", name=f"Outline Time {idx + 1}",
                )
            # Crisp editorial bottom hairline per row
            self.deck.add_line(slide, cx, cy + row_h - 2.0, cx + col_w, cy + row_h - 2.0,
                               Stroke(c["line"], 0.65), name=f"Outline Rule {idx + 1}", role="decoration")

        # Bottom academic folio summary bar
        by = y + h - bar_h
        self.deck.add_shape(slide, (x, by, w, bar_h), "rect", fill=Fill(c["margin_bg"]),
                            name="Pacing Strip", role="decoration")
        self.deck.add_line(slide, x, by, x + w, by, Stroke(c["rule_strong"], 0.9), name="Pacing Top Rule", role="decoration")
        mins_total = self.model.info.target_duration_min
        b_cnt = len(self.model.backups)
        if self.lang == "zh":
            pace_text = f"目标汇报时长：{mins_total} 分钟 · {len(self.model.tables)} 份数据表 · {len(self.model.figures)} 幅编号图 · {len(self.model.findings)} 条核验结论 · {b_cnt} 页备用页"
        elif self.lang == "ja":
            pace_text = f"目標発表時間：{mins_total} 分 · 表 {len(self.model.tables)} 件 · 図 {len(self.model.figures)} 件 · 検証結論 {len(self.model.findings)} 件 · 補足 {b_cnt} 枚"
        elif self.lang == "ko":
            pace_text = f"목표 시간: {mins_total}분 · 표 {len(self.model.tables)}건 · 그림 {len(self.model.figures)}건 · 검증 결론 {len(self.model.findings)}건 · 보충 {b_cnt}장"
        else:
            pace_text = (
                f"Target duration: {mins_total} min · {len(self.model.tables)} table(s) · {len(self.model.figures)} figure(s) · "
                f"{len(self.model.findings)} verified finding(s) · {b_cnt} backup slide(s)"
            )
        self.deck.add_text(slide, (x + 12.0, by, w - 24.0, bar_h), [pace_text],
                           self.look.spec("caption", bold=True, color=c["title"]), anchor="ctr", name="Pacing Text")

        notes = (
            f"Paper roadmap covering {len(items)} sections within {mins_total} minutes, followed by {b_cnt} supplementary backup slides."
            if self.lang == "en"
            else f"本页概述约 {mins_total} 分钟的论文汇报结构，共 {len(items)} 个章节，末尾附 {b_cnt} 页补充备用页。"
        )
        self._record(slide, part="main", kind="outline", notes=notes)

    # ------------------------------------------------------------------ 3. Two-Column Introduction & Margin Note

    def build_introduction(self) -> None:
        c = self.look.c
        slide = self.deck.new_slide("comparison", component="introduction")
        self._header(slide, PT.t("introduction", self.lang), PT.t("introduction_kicker", self.lang))
        x, y, w, h = self._content_rect()

        gap = 24.0 if self.look.size == "16:9" else 18.0
        left_w = (w - gap) * (0.52 if self.look.size == "16:9" else 0.49)
        right_x = x + left_w + gap
        right_w = w - left_w - gap

        # Classic two-column journal vertical hairline divider
        mid_x = x + left_w + gap / 2
        self.deck.add_line(slide, mid_x, y + 4.0, mid_x, y + h - 4.0, Stroke(c["line"], 0.75),
                           name="Two-Column Divider", role="decoration")

        # Left Column: 1.1 Problem Context & Literature Gap (+ optional Margin Note)
        self.deck.add_text(
            slide, (x, y, left_w, 28.0), [PT.t("motivation_heading", self.lang)],
            self.look.spec("card_title", color=c["title"]),
            insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name="Motivation Heading",
        )
        self.deck.add_line(slide, x, y + 32.0, x + left_w, y + 32.0, Stroke(c["rule_strong"], 1.0),
                           name="Motivation Rule", role="decoration")

        has_mn = bool(self.model.background_margin_note)
        mn_h = (88.0 if self.look.size == "4:3" else 74.0) if has_mn else 0.0
        mot_h = h - 42.0 - (mn_h + 12.0 if has_mn else 0.0)
        mot_paras = [para(m, bullet="•") for m in self.model.motivation]
        self.deck.add_text(
            slide, (x, y + 40.0, left_w, mot_h), mot_paras,
            self.look.spec("body_small", space_before=0.35, bullet_color=c["accent"]),
            insets=Insets(2.0, 2.0, 4.0, 2.0), anchor="t", name="Motivation Body",
        )
        if has_mn:
            mn_y = y + h - mn_h
            self._editorial_panel(slide, (x, mn_y, left_w, mn_h), fill=c["margin_bg"],
                                  left_rule=c["accent"], border=True, name="Intro Margin Note Box")
            self.deck.add_text(
                slide, (x + 12.0, mn_y + 5.0, left_w - 20.0, 18.0), [PT.t("margin_note_label", self.lang)],
                self.look.spec("kicker", size=10.5, min_size=10.0),
                insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name="Margin Note Label",
            )
            self.deck.add_text(
                slide, (x + 12.0, mn_y + 24.0, left_w - 20.0, mn_h - 28.0), [self.model.background_margin_note],
                self.look.spec("margin_note", size=12.0, min_size=10.5, color=c["text"]),
                insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="t", name="Margin Note Text",
            )

        # Right Column: 1.2 Research Questions
        self.deck.add_text(
            slide, (right_x, y, right_w, 28.0), [PT.t("questions_heading", self.lang)],
            self.look.spec("card_title", color=c["accent_text"]),
            insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name="RQ Heading",
        )
        self.deck.add_line(slide, right_x, y + 32.0, right_x + right_w, y + 32.0, Stroke(c["accent"], 1.15),
                           name="RQ Rule", role="decoration")

        rqs = self.model.research_questions
        rq_area_h = h - 40.0
        rq_gap = 7.0
        slot_h = (rq_area_h - rq_gap * max(0, len(rqs) - 1)) / max(1, len(rqs))
        for idx, rq in enumerate(rqs):
            ry = y + 38.0 + idx * (slot_h + rq_gap)
            self._editorial_panel(slide, (right_x, ry, right_w, slot_h), fill=c["surface"],
                                  left_rule=c["accent"], border=True, name=f"RQ Box {idx + 1}")
            tag = f"{rq.id}" + (f" · {rq.section}" if rq.section else "")
            self.deck.add_text(
                slide, (right_x + 10.0, ry + 2.0, right_w - 16.0, 18.0), [tag],
                self.look.spec("kicker", size=10.5, min_size=10.0),
                insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name=f"RQ Tag {idx + 1}",
            )
            self.deck.add_text(
                slide, (right_x + 10.0, ry + 20.0, right_w - 16.0, max(32.0, slot_h - 22.0)), [rq.question],
                self.look.spec("body_small", size=13.5, min_size=12.5, line_factor=1.30),
                insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="t", name=f"RQ Text {idx + 1}",
            )

        notes = self.model.background_notes or (
            "Introduction and literature gap: " + "; ".join(self.model.motivation[:2])
            + ". Research questions: " + "; ".join(f"{r.id}: {r.question}" for r in rqs)
        )
        self._record(slide, part="main", kind="introduction", notes=notes)

    # ------------------------------------------------------------------ 4. Methodology & Margin Rail

    def build_methodology(self) -> None:
        pillars = self.model.method_pillars
        c = self.look.c
        slide = self.deck.new_slide("title_only", component="methodology")
        self._header(slide, PT.t("methodology", self.lang), PT.t("methodology_kicker", self.lang))
        x, y, w, h = self._content_rect()

        has_mn = bool(self.model.method_margin_note)
        side_rail = has_mn and self.look.size == "16:9" and len(pillars) <= 2
        if side_rail:
            rail_w = 216.0
            main_w = w - rail_w - 20.0
            main_h = h
        elif has_mn:
            rail_w = 0.0
            main_w = w
            main_h = h - 72.0
        else:
            rail_w = 0.0
            main_w = w
            main_h = h

        n = len(pillars)
        gap = 18.0
        col_w = (main_w - gap * (n - 1)) / n

        for idx, pil in enumerate(pillars):
            cx = x + idx * (col_w + gap)
            self._editorial_panel(slide, (cx, y, col_w, main_h), fill=c["surface"],
                                  top_rule=c["rule_strong"], border=True, name=f"Method Panel {idx + 1}")
            sec_txt = pil.section or f"§2.{idx + 1}"
            self.deck.add_text(
                slide, (cx + 12.0, y + 10.0, col_w - 24.0, 20.0), [sec_txt],
                self.look.spec("kicker", size=11.0, min_size=10.0),
                insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name=f"Step Sec {idx + 1}",
            )
            self.deck.add_text(
                slide, (cx + 12.0, y + 32.0, col_w - 24.0, 52.0), [pil.heading],
                self.look.spec("card_title", min_size=12.5),
                insets=Insets(2.0, 1.5, 2.0, 1.5), anchor="t", name=f"Method Heading {idx + 1}",
            )
            self.deck.add_line(slide, cx + 12.0, y + 88.0, cx + col_w - 12.0, y + 88.0,
                               Stroke(c["line"], 0.75), name=f"Method Rule {idx + 1}", role="decoration")
            body_paras = [para(it, bullet="•") for it in pil.items]
            self.deck.add_text(
                slide, (cx + 12.0, y + 96.0, col_w - 24.0, main_h - 108.0), body_paras,
                self.look.spec("body_small", size=14.0, min_size=12.5, space_before=0.30, bullet_color=c["accent"]),
                insets=Insets(2.0, 1.5, 2.0, 1.5), anchor="t", name=f"Method Body {idx + 1}",
            )

        if has_mn:
            if side_rail:
                rx = x + main_w + 20.0
                self._editorial_panel(slide, (rx, y, rail_w, h), fill=c["margin_bg"],
                                      left_rule=c["accent"], border=True, name="Method Margin Rail")
                self.deck.add_text(
                    slide, (rx + 12.0, y + 12.0, rail_w - 20.0, 22.0), [PT.t("margin_note_label", self.lang)],
                    self.look.spec("kicker", size=10.5, min_size=10.0),
                    insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name="Method Margin Label",
                )
                self.deck.add_line(slide, rx + 12.0, y + 38.0, rx + rail_w - 12.0, y + 38.0,
                                   Stroke(c["line"], 0.75), name="Method Margin Rule", role="decoration")
                self.deck.add_text(
                    slide, (rx + 12.0, y + 46.0, rail_w - 20.0, h - 58.0), [self.model.method_margin_note],
                    self.look.spec("margin_note", size=12.5, min_size=10.5, color=c["text"]),
                    insets=Insets(2.0, 1.5, 2.0, 1.5), anchor="t", name="Method Margin Text",
                )
            else:
                my = y + main_h + 12.0
                mh = h - main_h - 12.0
                self._editorial_panel(slide, (x, my, w, mh), fill=c["margin_bg"],
                                      left_rule=c["accent"], border=True, name="Method Margin Strip")
                self.deck.add_text(
                    slide, (x + 12.0, my + 4.0, w - 24.0, 18.0), [PT.t("margin_note_label", self.lang)],
                    self.look.spec("kicker", size=10.5, min_size=10.0),
                    insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name="Method Margin Label",
                )
                self.deck.add_text(
                    slide, (x + 12.0, my + 22.0, w - 24.0, mh - 26.0), [self.model.method_margin_note],
                    self.look.spec("margin_note", size=12.0, min_size=10.5, color=c["text"]),
                    insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="t", name="Method Margin Text",
                )

        notes = self.model.method_notes or ("Methodology comprises " + ", ".join(p.heading for p in pillars) + ".")
        self._record(slide, part="main", kind="methodology", notes=notes)

    # ------------------------------------------------------------------ 5. Key Quantitative Findings

    def build_metrics(self) -> None:
        metrics = self.model.metrics
        if not metrics:
            return
        show = metrics[:4]
        if len(metrics) > 4:
            self.layout_notes.append(f"results headline shows first 4 of {len(metrics)} metrics; full detail stays in tables")

        c = self.look.c
        slide = self.deck.new_slide("numbers", component="metrics")
        self._header(slide, PT.t("results_headline", self.lang), PT.t("results_kicker", self.lang))
        x, y, w, h = self._content_rect()

        has_mn = bool(self.model.results_margin_note)
        mn_h = 62.0 if has_mn else 0.0
        area_h = h - (mn_h + 14.0 if has_mn else 0.0)

        n = len(show)
        use_strip = (self.look.results_variant == "editorial-strip" and n <= 3) or n <= 2
        if use_strip:
            band_h = min(250.0, area_h - 16.0)
            by = y + max(0.0, (area_h - band_h) / 2)
            self.deck.add_shape(slide, (x, by, w, band_h), "rect", fill=Fill(c["surface"]),
                                name="Editorial Stat Band", role="card")
            self.deck.add_line(slide, x, by, x + w, by, Stroke(c["rule_strong"], 1.5),
                               name="Stat Band Top", role="decoration")
            self.deck.add_line(slide, x, by + band_h, x + w, by + band_h, Stroke(c["rule_strong"], 1.5),
                               name="Stat Band Bottom", role="decoration")
            col_w = w / n
            for idx, m in enumerate(show):
                cx = x + idx * col_w
                if idx > 0:
                    self.deck.add_line(slide, cx, by + 16.0, cx, by + band_h - 16.0,
                                       Stroke(c["line"], 0.75), name=f"Stat Divider {idx}", role="decoration")
                self._fill_metric_slot(slide, m, cx + 16.0, by + 12.0, col_w - 32.0, band_h - 24.0, idx, compact=False)
        else:
            cols = 2
            rows_n = (n + cols - 1) // cols
            gap_x = 18.0
            gap_y = 14.0
            card_w = (w - gap_x * (cols - 1)) / cols
            card_h = (area_h - gap_y * (rows_n - 1)) / rows_n
            for idx, m in enumerate(show):
                col = idx % cols
                row = idx // cols
                cx = x + col * (card_w + gap_x)
                cy = y + row * (card_h + gap_y)
                tone_color = {"positive": c["verified"], "negative": c["limitation"]}.get(m.tone, c["accent"])
                self._editorial_panel(slide, (cx, cy, card_w, card_h), fill=c["surface"],
                                      left_rule=tone_color, border=True, name=f"Metric Card {idx + 1}")
                self._fill_metric_slot(slide, m, cx + 16.0, cy + 6.0, card_w - 28.0, card_h - 12.0, idx, compact=(rows_n > 1))

        if has_mn:
            my = y + h - mn_h
            self._editorial_panel(slide, (x, my, w, mn_h), fill=c["margin_bg"],
                                  left_rule=c["accent"], border=True, name="Results Margin Box")
            self.deck.add_text(
                slide, (x + 12.0, my + 4.0, w - 24.0, 18.0), [PT.t("margin_note_label", self.lang)],
                self.look.spec("kicker", size=10.5, min_size=10.0),
                insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name="Results Margin Label",
            )
            self.deck.add_text(
                slide, (x + 12.0, my + 22.0, w - 24.0, mn_h - 26.0), [self.model.results_margin_note],
                self.look.spec("margin_note", size=12.0, min_size=10.5, color=c["text"]),
                insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="t", name="Results Margin Text",
            )

        notes = self.model.results_notes or (
            "Verified empirical metrics: " + "; ".join(
                f"{m.name} = {m.value_shown}" + (f" ({m.delta_shown} vs {m.baseline_shown})" if m.delta_shown else "") + f" [{m.evidence_ref}]"
                for m in show
            )
        )
        self._record(slide, part="main", kind="results_metrics", notes=notes)

    def _fill_metric_slot(self, slide, m, x: float, y: float, w: float, h: float, idx: int, *, compact: bool) -> None:
        c = self.look.c
        tone_color = {"positive": c["verified"], "negative": c["limitation"]}.get(m.tone, c["accent"])
        self.deck.add_text(
            slide, (x, y, w, 20.0), [m.evidence_ref],
            self.look.spec("kicker", size=11.0, min_size=10.0, color=c["muted"]),
            insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name=f"Metric Evidence {idx + 1}",
        )
        val_h = 44.0 if compact else 60.0
        self.deck.add_text(
            slide, (x, y + 22.0, w, val_h), [m.value_shown],
            self.look.spec("hero_number", size=34.0 if compact else 44.0, min_size=24.0, color=c["title"]),
            insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name=f"Metric Value {idx + 1}",
        )
        name_y = y + 22.0 + val_h + 2.0
        name_h = 30.0 if compact else 42.0
        self.deck.add_text(
            slide, (x, name_y, w, name_h), [m.name],
            self.look.spec("card_title", size=14.0 if compact else 15.5, min_size=12.0, color=c["text"]),
            insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="t", name=f"Metric Name {idx + 1}",
        )
        detail_lines = []
        if m.delta_shown:
            dline = m.delta_shown + (f" ({m.rel_shown})" if m.rel_shown else "")
            if m.baseline_shown:
                dline += f" · {PT.t('baseline_label', self.lang)}: {m.baseline_shown}"
            detail_lines.append(dline)
        elif m.baseline_shown:
            detail_lines.append(f"{PT.t('baseline_label', self.lang)}: {m.baseline_shown}")
        if m.p_value:
            detail_lines.append(m.p_value)
        if detail_lines:
            dy = name_y + name_h + 2.0
            dh = max(24.0, y + h - dy)
            self.deck.add_text(
                slide, (x, dy, w, dh), [para(line) for line in detail_lines],
                self.look.spec("caption", size=12.0, min_size=10.5, bold=True, color=tone_color),
                insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="t", name=f"Metric Detail {idx + 1}",
            )

    # ------------------------------------------------------------------ 6. Booktabs Three-Line Table Slide

    def build_table_slide(self, tb: TableData, *, part: str = "main", backup_code: str = "") -> None:
        c = self.look.c
        prefix = PT.table_prefix(tb.number, self.lang, supplementary=tb.supplementary)
        sep = "  " if self.lang in ("zh", "ja") else ". "
        caption_above = f"{prefix}{sep}{tb.title}"
        if backup_code:
            kicker = f"{PT.t('backup_supp_kicker', self.lang)} · [{backup_code}]" + (f" · {tb.section}" if tb.section else "")
        else:
            kicker = PT.t("evidence_table_kicker", self.lang) + (f" · {tb.section}" if tb.section else "")

        x, y, w, h = self._content_rect()
        cap_above_h = 26.0
        foot_h = 36.0 if tb.footnote else 0.0
        table_top = y + cap_above_h + 6.0
        table_max_h = h - cap_above_h - 8.0 - (foot_h + 8.0 if tb.footnote else 0.0)

        n_cols = len(tb.columns)
        hdr_spec = self.look.spec("table_header", size=13.0 if self.look.size == "4:3" else 13.5, bold=True, color=c["header_text"])
        body_spec = self.look.spec("table_body", size=12.0 if self.look.size == "4:3" else 13.0, color=c["text"])
        body_bold = body_spec.scaled(bold=True, color=c["title"])

        min_widths = []
        pref_weights = []
        for ci in range(n_cols):
            all_cells = [tb.columns[ci]] + [r[ci] for r in tb.rows]
            widest_word = 0.0
            for idx_c, cell_str in enumerate(all_cells):
                sp = hdr_spec if idx_c == 0 else body_bold
                for tok in str(cell_str).split():
                    tw = self.deck.ctx.model.width(tok, sp.size, sp.family, sp.bold)
                    widest_word = max(widest_word, tw)
            min_w = widest_word / 0.92 + 16.0
            min_widths.append(max(50.0, min_w))
            max_len = max(4, min(34, max(len(s) for s in all_cells)))
            pref_weights.append(float(max_len))

        sum_min = sum(min_widths)
        if sum_min >= w:
            col_widths = [w * (mw / sum_min) for mw in min_widths]
        else:
            extra = w - sum_min
            tw_sum = sum(pref_weights) or 1.0
            col_widths = [mw + extra * (pw / tw_sum) for mw, pw in zip(min_widths, pref_weights)]

        def _is_num_col(ci_idx: int) -> bool:
            if ci_idx == 0:
                return False
            vals = [r[ci_idx].strip() for r in tb.rows if r[ci_idx].strip()]
            return bool(vals) and all(bool(C.NUMERIC_CELL.match(v) or NUMERIC_WITH_UNIT_RE.match(v)) for v in vals)

        num_cols = [_is_num_col(ci) for ci in range(n_cols)]

        def measure_row(cells: list[str], spec: TypeSpec) -> float:
            best = 26.0
            for txt, cw_i in zip(cells, col_widths):
                if not txt.strip():
                    best = max(best, 26.0)
                    continue
                fr = TextFrame([para(txt)], spec, insets=Insets(10.0, 5.0, 10.0, 5.0))
                lay = fr.lay_out(cw_i, 200.0, spec.size, self.deck.ctx)
                best = max(best, lay.height / HEIGHT_FILL + 12.0)
            return best

        hdr_h = measure_row(tb.columns, hdr_spec)
        row_heights = [measure_row(r, body_bold if ri in tb.highlight_rows else body_spec) for ri, r in enumerate(tb.rows)]

        pages: list[list[int]] = []
        cur_page: list[int] = []
        used_h = hdr_h
        for ri, rh in enumerate(row_heights):
            if cur_page and used_h + rh > table_max_h:
                pages.append(cur_page)
                cur_page = [ri]
                used_h = hdr_h + rh
            else:
                cur_page.append(ri)
                used_h += rh
        if cur_page:
            pages.append(cur_page)

        for pi, row_indices in enumerate(pages):
            slide = self.deck.new_slide("title_only", component="table")
            stitle = f"{prefix}: {tb.title}" if self.lang == "en" else f"{prefix}：{tb.title}"
            if pi > 0:
                stitle = f"{stitle} {PT.t('continued', self.lang)}"
            self._header(slide, stitle, kicker, backup=(part == "backup"))

            # Authentic academic convention: Table caption line directly above top booktabs rule
            cap_line = caption_above + (f" {PT.t('continued', self.lang)}" if pi > 0 else "")
            if tb.section:
                cap_line += f" ({tb.section})"
            self.deck.add_text(
                slide, (x, y, w, cap_above_h), [cap_line],
                self.look.spec("caption", size=12.0, min_size=10.5, bold=True, color=c["title"]),
                insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="b", name="Table Caption",
            )

            t_rows: list[list[Cell]] = []
            t_heights: list[float] = [hdr_h]

            hdr_cells = []
            for ci, col_txt in enumerate(tb.columns):
                h_sp = hdr_spec.scaled(align="r" if num_cols[ci] else "l")
                fr = TextFrame([para(col_txt)], h_sp, insets=Insets(10.0, 5.0, 10.0, 5.0), anchor="ctr",
                               name=f"H{ci + 1}")
                fr.layout = fr.lay_out(col_widths[ci], hdr_h, h_sp.size, self.deck.ctx)
                hdr_cells.append(Cell(text=fr, fill=Fill(c["header_fill"])))
            t_rows.append(hdr_cells)

            for rpos, ri in enumerate(row_indices):
                raw_row = tb.rows[ri]
                is_hi = ri in tb.highlight_rows
                rh = row_heights[ri]
                t_heights.append(rh)
                row_fill = c["accent_soft"] if is_hi else (c["surface"] if rpos % 2 == 1 else c["bg"])
                row_cells = []
                for ci, cell_txt in enumerate(raw_row):
                    is_num = num_cols[ci] or bool(C.NUMERIC_CELL.match(cell_txt))
                    cspec = (body_bold if is_hi else body_spec).scaled(align="r" if (is_num and ci > 0) else "l")
                    fr = TextFrame([para(cell_txt)], cspec, insets=Insets(10.0, 5.0, 10.0, 5.0), anchor="ctr",
                                   name=f"R{ri + 1}C{ci + 1}")
                    fr.layout = fr.lay_out(col_widths[ci], rh, cspec.size, self.deck.ctx)
                    row_cells.append(Cell(text=fr, fill=Fill(row_fill)))
                t_rows.append(row_cells)

            total_th = sum(t_heights)
            table_obj = Table(
                x=x, y=table_top, w=w, h=total_th, col_widths=col_widths, row_heights=t_heights, rows=t_rows,
                name=f"Table {tb.key}",
            )
            self.deck.add_table(slide, table_obj)

            # Authentic LaTeX Booktabs rules: 1.5 pt toprule, 0.85 pt midrule, 1.5 pt bottomrule
            self.deck.add_line(slide, x, table_top, x + w, table_top, Stroke(c["rule_strong"], 1.5),
                               name="Booktabs Top", role="decoration")
            self.deck.add_line(slide, x, table_top + hdr_h, x + w, table_top + hdr_h, Stroke(c["rule_strong"], 0.85),
                               name="Booktabs Mid", role="decoration")
            self.deck.add_line(slide, x, table_top + total_th, x + w, table_top + total_th, Stroke(c["rule_strong"], 1.5),
                               name="Booktabs Bottom", role="decoration")

            if tb.footnote:
                fy = min(table_top + total_th + 8.0, y + h - foot_h)
                self.deck.add_text(slide, (x, fy, w, foot_h), [tb.footnote],
                                   self.look.spec("caption", size=11.5, min_size=10.5),
                                   insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="t", name="Table Footnote")

            slide_notes = (tb.notes or f"{caption_above} ({len(tb.rows)} rows).") if pi == 0 else PT.t("continued", self.lang)
            snum = self._record(slide, part=part, kind="backup_table" if part == "backup" else "table", notes=slide_notes)
            if pi == 0:
                self.artifact_slides[tb.key] = snum

    # ------------------------------------------------------------------ 7. Academic Figure Slide (Caption Below + Margin Notes)

    def build_figure_slide(self, fg: FigureData, *, part: str = "main", backup_code: str = "") -> None:
        c = self.look.c
        prefix = PT.fig_prefix(fg.number, self.lang, supplementary=fg.supplementary)
        sep = "：" if self.lang in ("zh", "ja") else ": "
        cap_sep = "  " if self.lang in ("zh", "ja") else ". "
        full_title = f"{prefix}{sep}{fg.title}"
        if backup_code:
            kicker = f"{PT.t('backup_supp_kicker', self.lang)} · [{backup_code}]" + (f" · {fg.section}" if fg.section else "")
        else:
            kicker = PT.t("evidence_figure_kicker", self.lang) + (f" · {fg.section}" if fg.section else "")

        slide = self.deck.new_slide("title_only", component="figure")
        self._header(slide, full_title, kicker, backup=(part == "backup"))
        x, y, w, h = self._content_rect()

        cap_h = 40.0
        area_h = h - cap_h - 8.0
        show_notes_col = bool(fg.takeaways) and (fg.kind == "image" or self.look.size == "16:9")

        if show_notes_col:
            fig_w = w * 0.65
            panel_x = x + fig_w + 18.0
            panel_w = w - fig_w - 18.0
        else:
            fig_w = w
            panel_x = x
            panel_w = 0.0

        # Figure Frame
        self.deck.add_shape(slide, (x, y, fig_w, area_h), "rect", fill=Fill(c["surface"]),
                            stroke=Stroke(c["line"], 0.75), name="Figure Frame", role="card")

        if fg.kind == "image":
            self.deck.add_picture(
                slide, (x + 10.0, y + 10.0, fig_w - 20.0, area_h - 20.0), fg.image_path,
                descr=fg.image_alt, fit="contain", name=f"Figure {fg.key}",
            )
            cap_text = f"{prefix}{cap_sep}{fg.caption}"
            if fg.section:
                cap_text += f" ({fg.section})"
        else:
            # Vector horizontal comparison bar chart inside the figure frame
            paired = len(fg.series) == 2
            pad = 12.0
            fx = x + pad
            fy = y + pad
            fw = fig_w - 2 * pad
            fh = area_h - 2 * pad
            legend_h = 24.0 if paired else 0.0
            chart_h = fh - legend_h - 4.0
            n = len(fg.items)
            row_h = min(50.0 if not paired else 56.0, chart_h / max(1, n))
            label_w = fw * 0.30
            value_w = 78.0
            bar_x0 = fx + label_w + 10.0
            bar_w = max(60.0, fw - label_w - 10.0 - value_w - 8.0)

            series0_col = "B0A290" if self.look.preset == "humanities-ivory" else "94A3B8"
            if paired:
                leg_slot = min(176.0, (fw - 8.0) / 2.0)
                leg_x0 = fx + fw - 2.0 * leg_slot
                for k, sname in enumerate(fg.series):
                    scol = series0_col if k == 0 else c["accent"]
                    lx = leg_x0 + k * leg_slot
                    self.deck.add_shape(slide, (lx, fy + 6.0, 12.0, 12.0), "rect", fill=Fill(scol),
                                        name=f"Legend Key {k + 1}", role="legend")
                    self.deck.add_text(slide, (lx + 16.0, fy, leg_slot - 20.0, 24.0), [sname],
                                       self.look.spec("caption", size=11.0, min_size=10.0, bold=True, color=c["text"]),
                                       insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name=f"Legend {k + 1}")

            vals_list = []
            disp_list = []
            for it in fg.items:
                if paired:
                    vs = [float(v) for v in it["values"]]
                    ds = it.get("display") or [f"{v:g}{fg.unit}" for v in vs]
                else:
                    vs = [float(it["value"])]
                    ds = [it.get("display") or f"{vs[0]:g}{fg.unit}"]
                vals_list.append(vs)
                disp_list.append([str(d) for d in ds])

            flat = [v for vs in vals_list for v in vs]
            vmax = max(max(flat), 0.0)
            vmin = min(min(flat), 0.0)
            span = (vmax - vmin) or 1.0
            zero_x = bar_x0 + bar_w * (-vmin / span)
            top = fy + legend_h + max(0.0, (chart_h - row_h * n) / 2)

            self.deck.add_line(slide, zero_x, top, zero_x, top + row_h * n, Stroke(c["rule_strong"], 1.0),
                               name="Chart Axis", role="axis")

            for i, it in enumerate(fg.items):
                ry = top + i * row_h
                self.deck.add_text(
                    slide, (fx, ry, label_w, row_h), [it["label"]],
                    self.look.spec("label", size=12.5, min_size=11.0, color=c["text"]),
                    insets=Insets(2.0, 1.0, 2.0, 1.0), align="r", anchor="ctr", name=f"Bar Label {i + 1}",
                )
                n_bars = len(vals_list[i])
                thick = row_h * (0.50 if n_bars == 1 else 0.28)
                offset = (row_h - thick * n_bars - (4.0 if n_bars == 2 else 0.0)) / 2
                for k, v in enumerate(vals_list[i]):
                    by = ry + offset + k * (thick + 4.0)
                    blen = bar_w * abs(v) / span
                    bx = zero_x if v >= 0 else zero_x - blen
                    if paired:
                        bcol = series0_col if k == 0 else c["accent"]
                    else:
                        bcol = c["accent"] if (fg.highlight is None or fg.highlight == i) else series0_col
                    if blen > 0.5:
                        self.deck.add_shape(slide, (bx, by, blen, thick), "rect", fill=Fill(bcol),
                                            name=f"Bar {i + 1}.{k + 1}", role="bar")
                    vx = (bx + blen + 5.0) if v >= 0 else max(bar_x0, bx - value_w - 4.0)
                    vh = (thick + 4.0) if paired else row_h
                    vy = (by - 2.0) if paired else ry
                    self.deck.add_text(
                        slide, (vx, vy, value_w, vh), [disp_list[i][k]],
                        self.look.spec("caption", size=11.0, min_size=10.0, bold=True, color=c["title"]),
                        insets=Insets(2.0, 1.0, 2.0, 1.0),
                        align="l", anchor="ctr", name=f"Bar Value {i + 1}.{k + 1}",
                    )

            cap_text = f"{prefix}{cap_sep}{fg.caption}"
            if fg.section:
                cap_text += f" ({fg.section})"
            cap_text += f" · {PT.t('chart_note', self.lang)}"

        if show_notes_col:
            self._editorial_panel(slide, (panel_x, y, panel_w, area_h), fill=c["margin_bg"],
                                  left_rule=c["accent"], border=True, name="Figure Takeaways Card")
            self.deck.add_text(
                slide, (panel_x + 12.0, y + 10.0, panel_w - 20.0, 20.0), [PT.t("reading_notes_label", self.lang)],
                self.look.spec("kicker", size=10.5, min_size=10.0),
                insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name="Reading Notes Label",
            )
            self.deck.add_line(slide, panel_x + 12.0, y + 34.0, panel_x + panel_w - 12.0, y + 34.0,
                               Stroke(c["line"], 0.75), name="Reading Notes Rule", role="decoration")
            t_paras = [para(tk, bullet="•") for tk in fg.takeaways]
            self.deck.add_text(
                slide, (panel_x + 12.0, y + 42.0, panel_w - 20.0, area_h - 52.0), t_paras,
                self.look.spec("margin_note", size=13.0, min_size=11.0, color=c["text"], space_before=0.35, bullet_color=c["accent"]),
                insets=Insets(2.0, 1.5, 2.0, 1.5), anchor="t", name="Figure Takeaways",
            )

        # Authentic academic convention: Figure Caption BELOW the figure frame
        self.deck.add_text(
            slide, (x, y + h - cap_h, w, cap_h), [cap_text],
            self.look.spec("caption", size=11.5, min_size=10.0, color=c["muted"]),
            insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name="Figure Caption",
        )

        slide_notes = fg.notes or f"{full_title}. {fg.caption}"
        snum = self._record(slide, part=part, kind="backup_figure" if part == "backup" else "figure", notes=slide_notes)
        self.artifact_slides[fg.key] = snum

    # ------------------------------------------------------------------ 8. Key Findings <-> Paper Evidence Matrix

    def build_findings(self) -> None:
        c = self.look.c
        findings = self.model.findings
        cols = [
            PT.t("col_conclusion_id", self.lang),
            PT.t("col_conclusion_claim", self.lang),
            PT.t("col_conclusion_evidence", self.lang),
            PT.t("col_conclusion_status", self.lang),
        ]
        rows = []
        for item in findings:
            claim_txt = item.claim + (f" ({item.metric_summary})" if item.metric_summary else "")
            ev_txt = "; ".join(item.evidence_refs)
            rows.append([item.id, claim_txt, ev_txt, PT.t("verified_badge", self.lang)])

        x, y, w, h = self._content_rect()
        col_widths = [w * 0.08, w * 0.50, w * 0.27, w * 0.15]
        hdr_spec = self.look.spec("table_header", size=13.0 if self.look.size == "4:3" else 13.5, bold=True, color=c["header_text"])
        body_spec = self.look.spec("table_body", size=12.0 if self.look.size == "4:3" else 13.0, min_size=11.5, color=c["text"])
        id_spec = body_spec.scaled(bold=True, color=c["accent_text"])
        badge_spec = body_spec.scaled(size=11.5 if self.look.size == "4:3" else 12.0, bold=True, color=c["verified"])

        def measure(rvals: list[str], spec: TypeSpec) -> float:
            best = 32.0
            for txt, cw_i in zip(rvals, col_widths):
                fr = TextFrame([para(txt)], spec, insets=Insets(7.0, 6.0, 7.0, 6.0))
                lay = fr.lay_out(cw_i, 220.0, spec.size, self.deck.ctx)
                best = max(best, lay.height / HEIGHT_FILL + 14.0)
            return best

        hdr_h = measure(cols, hdr_spec)
        r_heights = [measure(r, body_spec) for r in rows]

        pages: list[list[int]] = []
        cur: list[int] = []
        used = hdr_h
        for ri, rh in enumerate(r_heights):
            if cur and used + rh > h - 10.0:
                pages.append(cur)
                cur = [ri]
                used = hdr_h + rh
            else:
                cur.append(ri)
                used += rh
        if cur:
            pages.append(cur)

        for pi, r_indices in enumerate(pages):
            slide = self.deck.new_slide("title_only", component="findings")
            stitle = PT.t("findings", self.lang) if pi == 0 else f"{PT.t('findings', self.lang)} {PT.t('continued', self.lang)}"
            self._header(slide, stitle, PT.t("findings_kicker", self.lang))

            t_rows: list[list[Cell]] = []
            t_heights: list[float] = [hdr_h]
            hdr_cells = []
            for ci, ctxt in enumerate(cols):
                h_sp = hdr_spec.scaled(align="ctr" if ci in (0, 3) else "l")
                fr = TextFrame([para(ctxt)], h_sp, insets=Insets(7.0, 6.0, 7.0, 6.0), anchor="ctr",
                               name=f"CH{ci + 1}")
                fr.layout = fr.lay_out(col_widths[ci], hdr_h, h_sp.size, self.deck.ctx)
                hdr_cells.append(Cell(text=fr, fill=Fill(c["header_fill"])))
            t_rows.append(hdr_cells)

            for rpos, ri in enumerate(r_indices):
                rvals = rows[ri]
                rh = r_heights[ri]
                t_heights.append(rh)
                bg_row = c["surface"] if rpos % 2 == 1 else c["bg"]
                rcells = []
                for ci, txt in enumerate(rvals):
                    sp = (id_spec if ci == 0 else (badge_spec if ci == 3 else body_spec)).scaled(
                        align="ctr" if ci in (0, 3) else "l"
                    )
                    cfill = c["verified_bg"] if ci == 3 else bg_row
                    fr = TextFrame([para(txt)], sp, insets=Insets(7.0, 6.0, 7.0, 6.0), anchor="ctr",
                                   name=f"CR{ri + 1}C{ci + 1}")
                    fr.layout = fr.lay_out(col_widths[ci], rh, sp.size, self.deck.ctx)
                    rcells.append(Cell(text=fr, fill=Fill(cfill)))
                t_rows.append(rcells)

            total_th = sum(t_heights)
            self.deck.add_table(slide, Table(x=x, y=y + 4.0, w=w, h=total_th, col_widths=col_widths, row_heights=t_heights,
                                             rows=t_rows, name="Findings Evidence Matrix"))
            self.deck.add_line(slide, x, y + 4.0, x + w, y + 4.0, Stroke(c["rule_strong"], 1.5),
                               name="Matrix Top", role="decoration")
            self.deck.add_line(slide, x, y + 4.0 + hdr_h, x + w, y + 4.0 + hdr_h, Stroke(c["rule_strong"], 0.85),
                               name="Matrix Mid", role="decoration")
            self.deck.add_line(slide, x, y + 4.0 + total_th, x + w, y + 4.0 + total_th, Stroke(c["rule_strong"], 1.5),
                               name="Matrix Bottom", role="decoration")

            slide_notes = (
                self.model.findings_notes
                or "Verified findings mapped to paper evidence: " + "; ".join(f"{it.id} ({', '.join(it.evidence_refs)})" for it in findings)
            ) if pi == 0 else PT.t("continued", self.lang)
            self._record(slide, part="main", kind="findings", notes=slide_notes)

    # ------------------------------------------------------------------ 9. Discussion, Limitations & Future Work

    def build_discussion(self) -> None:
        c = self.look.c
        slide = self.deck.new_slide("comparison", component="discussion")
        self._header(slide, PT.t("discussion", self.lang), PT.t("discussion_kicker", self.lang))
        x, y, w, h = self._content_rect()
        gap = 26.0
        col_w = (w - gap) / 2
        rx = x + col_w + gap

        mid_x = x + col_w + gap / 2
        self.deck.add_line(slide, mid_x, y + 4.0, mid_x, y + h - 4.0, Stroke(c["line"], 0.75),
                           name="Discussion Divider", role="decoration")

        lim_items = self.model.limitations or [PT.tbc(self.lang, "limitations")]
        fut_items = self.model.future_work or [PT.tbc(self.lang, "future_work")]

        # Left column: 5.1 Limitations
        self.deck.add_text(
            slide, (x, y, col_w, 34.0), [PT.t("limitations_heading", self.lang)],
            self.look.spec("card_title", min_size=12.5, color=c["limitation"]),
            insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name="Limitations Heading",
        )
        self.deck.add_line(slide, x, y + 38.0, x + col_w, y + 38.0, Stroke(c["limitation"], 1.25),
                           name="Limitations Rule", role="decoration")
        self.deck.add_text(
            slide, (x, y + 46.0, col_w, h - 52.0), [para(it, bullet="•") for it in lim_items],
            self.look.spec("body_small", min_size=12.5, space_before=0.35, bullet_color=c["limitation"]),
            insets=Insets(2.0, 1.5, 4.0, 1.5), anchor="t", name="Limitations Body",
        )

        # Right column: 5.2 Future Work
        self.deck.add_text(
            slide, (rx, y, col_w, 34.0), [PT.t("future_heading", self.lang)],
            self.look.spec("card_title", min_size=12.5, color=c["accent_text"]),
            insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name="Future Heading",
        )
        self.deck.add_line(slide, rx, y + 38.0, rx + col_w, y + 38.0, Stroke(c["accent"], 1.25),
                           name="Future Rule", role="decoration")
        self.deck.add_text(
            slide, (rx, y + 46.0, col_w, h - 52.0), [para(it, bullet="•") for it in fut_items],
            self.look.spec("body_small", min_size=12.5, space_before=0.35, bullet_color=c["accent"]),
            insets=Insets(2.0, 1.5, 4.0, 1.5), anchor="t", name="Future Body",
        )

        notes = self.model.discussion_notes or (
            f"Discussion of {len(self.model.limitations)} limitation(s) and {len(self.model.future_work)} future research direction(s)."
        )
        self._record(slide, part="main", kind="discussion", notes=notes)

    # ------------------------------------------------------------------ 10. References (GB/T 7714-2015 / APA 7th)

    def build_references(self) -> None:
        refs = self.model.references
        if not refs:
            return
        style_badge = "GB/T 7714-2015" if self.model.info.citation_style == "gbt7714" else "APA 7th"
        kicker = f"{PT.t('references_kicker', self.lang)} · {style_badge}"
        x, y, w, h = self._content_rect()
        spec = self.look.spec("ref_item", space_before=0.35)

        pages: list[list[Paragraph]] = []
        cur: list[Paragraph] = []
        for r in refs:
            p = para(r.formatted)
            trial = cur + [p]
            fr = TextFrame(trial, spec)
            if cur and not fr.lay_out(w, h - 10.0, spec.size, self.deck.ctx).fits:
                pages.append(cur)
                cur = [p]
            else:
                cur = trial
        if cur:
            pages.append(cur)

        for pi, p_list in enumerate(pages):
            slide = self.deck.new_slide("content", component="references")
            stitle = PT.t("references", self.lang) if pi == 0 else f"{PT.t('references', self.lang)} {PT.t('continued', self.lang)}"
            self._header(slide, stitle, kicker)
            self.deck.add_text(slide, (x, y + 4.0, w, h - 10.0), p_list, spec, anchor="t", name="References List")
            notes = (
                f"Bibliography formatted in {style_badge} ({len(refs)} entries, cross-checked against all in-text citations)."
                if pi == 0 else PT.t("continued", self.lang)
            )
            self._record(slide, part="main", kind="references", notes=notes)

    # ------------------------------------------------------------------ 11. Closing

    def build_closing(self) -> None:
        info = self.model.info
        c = self.look.c
        W, H = self.deck.width, self.deck.height
        mx = self.deck.geometry.margin_x
        cw = W - 2 * mx
        slide = self.deck.new_slide("title", no_footer=True, component="closing")
        slide.title = PT.t("closing_title", self.lang)

        self.deck.add_line(slide, mx, 24.0, W - mx, 24.0, Stroke(c["rule_strong"], 2.25), name="Closing Top Heavy", role="decoration")
        self.deck.add_line(slide, mx, 28.5, W - mx, 28.5, Stroke(c["accent"], 0.9), name="Closing Top Accent", role="decoration")
        self.deck.add_line(slide, mx, H - 24.0, W - mx, H - 24.0, Stroke(c["rule_strong"], 1.25), name="Closing Bottom Rule", role="decoration")

        self.deck.add_shape(slide, (mx, 118.0, 52.0, 3.5), "rect", fill=Fill(c["accent"]), name="Closing Accent", role="decoration")
        C.auto_text(
            self.deck, slide, mx, 134.0, cw, 92.0, [PT.t("closing_title", self.lang)],
            self.look.spec("cover_title"), name="Title", placeholder=("ctrTitle", None),
        )
        self.deck.add_text(
            slide, (mx, 232.0, cw, 38.0), [PT.t("closing_subtitle", self.lang)],
            self.look.spec("cover_subtitle", color=c["accent_text"], bold=True), anchor="ctr", name="Closing Subtitle",
        )
        self.deck.add_line(slide, mx, 286.0, W - mx, 286.0, Stroke(c["line"], 1.0), name="Closing Rule", role="decoration")

        meta_lines = [info.title, " · ".join(x for x in (info.author, info.institution, info.contact) if x)]
        self.deck.add_text(
            slide, (mx, 304.0, cw, 82.0), [para(m) for m in meta_lines],
            self.look.spec("cover_meta", size=14.5, min_size=11.5, color=c["muted"]), anchor="t", name="Closing Meta",
        )

        if self.model.backups:
            ptr = PT.t("backup_pointer", self.lang).format(n=len(self.model.backups))
            self._editorial_panel(slide, (mx, 408.0, cw, 42.0), fill=c["margin_bg"],
                                  left_rule=c["accent"], border=True, name="Backup Pointer Box")
            self.deck.add_text(
                slide, (mx + 14.0, 408.0, cw - 28.0, 42.0), [ptr],
                self.look.spec("body_small", size=13.5, min_size=11.5, bold=True, color=c["accent_text"]),
                anchor="ctr", name="Backup Pointer",
            )

        notes = (
            f"Thank the audience and open the floor for questions. {len(self.model.backups)} supplementary backup slides follow."
            if self.lang == "en"
            else f"感谢各位聆听，欢迎交流提问。后续附 {len(self.model.backups)} 页补充材料与备用问答页。"
        )
        self._record(slide, part="main", kind="closing", notes=notes)

    # ------------------------------------------------------------------ 12. Supplementary & Backup Slides

    def build_backups(self) -> None:
        backups = self.model.backups
        if not backups:
            return
        c = self.look.c
        W, H = self.deck.width, self.deck.height
        mx = self.deck.geometry.margin_x
        cw = W - 2 * mx

        div = self.deck.new_slide("section", no_footer=True, component="backup_divider")
        div.title = PT.t("backup_divider_title", self.lang)
        self.deck.add_shape(div, (0, 0, W, H), "rect", fill=Fill(c["backup_band"]), name="Backup Backdrop", role="decoration")
        self.deck.add_shape(div, (0, 0, 12.0, H), "rect", fill=Fill(c["accent"]), name="Backup Spine", role="decoration")

        self.deck.add_text(
            div, (mx, 60.0, cw, 26.0), [PT.t("backup_divider_kicker", self.lang)],
            self.look.spec("kicker", color="CBD5E1"), anchor="ctr", name="Backup Kicker",
        )
        C.auto_text(
            self.deck, div, mx, 96.0, cw, 82.0, [PT.t("backup_divider_title", self.lang)],
            self.look.spec("section_title", color="FFFFFF"), name="Title", placeholder=("title", None),
        )
        self.deck.add_line(div, mx, 192.0, W - mx, 192.0, Stroke("64748B", 1.0), name="Backup Divider Rule", role="decoration")

        idx_paras = [para(f"[{b.code}]  {b.title}") for b in backups[:8]]
        self.deck.add_text(
            div, (mx, 212.0, cw, H - 250.0), idx_paras,
            self.look.spec("body_small", size=15.5, min_size=12.5, color="F1F5F9", space_before=0.35),
            anchor="t", name="Backup Index",
        )
        self._record(div, part="backup", kind="backup_divider", notes="Supplementary and backup slide index for Q&A navigation.")

        for bk in backups:
            if bk.kind == "qa":
                self._build_backup_qa(bk)
            elif bk.kind == "table" and bk.table is not None:
                self.build_table_slide(bk.table, part="backup", backup_code=bk.code)
            elif bk.kind == "figure" and bk.figure is not None:
                self.build_figure_slide(bk.figure, part="backup", backup_code=bk.code)
            else:
                self._build_backup_bullets(bk)

    def _build_backup_qa(self, bk: BackupItem) -> None:
        c = self.look.c
        slide = self.deck.new_slide("content", component="backup_qa")
        kicker = f"{PT.t('backup_qa_kicker', self.lang)} · [{bk.code}]"
        self._header(slide, bk.title, kicker, backup=True)
        x, y, w, h = self._content_rect()

        q_h = 90.0
        self._editorial_panel(slide, (x, y, w, q_h), fill=c["accent_soft"],
                              left_rule=c["accent"], border=True, name="QA Question Card")
        self.deck.add_text(
            slide, (x + 16.0, y + 6.0, w - 30.0, 22.0), [PT.t("question_label", self.lang)],
            self.look.spec("kicker"), insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name="Question Label",
        )
        self.deck.add_text(
            slide, (x + 16.0, y + 30.0, w - 30.0, q_h - 36.0), [bk.question],
            self.look.spec("card_title", size=15.5, min_size=12.5, color=c["title"]),
            insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="t", name="Question Text",
        )

        ev_h = 40.0
        ans_y = y + q_h + 14.0
        ans_h = h - q_h - ev_h - 28.0
        self._editorial_panel(slide, (x, ans_y, w, ans_h), fill=c["surface"],
                              top_rule=c["rule_strong"], border=True, name="QA Answer Card")
        self.deck.add_text(
            slide, (x + 14.0, ans_y + 8.0, w - 28.0, 24.0), [PT.t("answer_label", self.lang)],
            self.look.spec("card_title", size=14.5, min_size=12.5, color=c["accent_text"]),
            insets=Insets(2.0, 1.0, 2.0, 1.0), anchor="ctr", name="Answer Label",
        )
        self.deck.add_text(
            slide, (x + 14.0, ans_y + 36.0, w - 28.0, ans_h - 44.0), [para(a, bullet="•") for a in bk.answer],
            self.look.spec("body_small", size=14.5, min_size=12.5, space_before=0.35, bullet_color=c["accent"]),
            insets=Insets(2.0, 1.5, 2.0, 1.5), anchor="t", name="Answer Body",
        )

        ev_y = y + h - ev_h
        self._editorial_panel(slide, (x, ev_y, w, ev_h), fill=c["verified_bg"],
                              left_rule=c["verified"], border=True, name="QA Evidence Strip")
        ev_txt = f"{PT.t('evidence_label', self.lang)}: " + " · ".join(bk.evidence_refs)
        self.deck.add_text(
            slide, (x + 14.0, ev_y, w - 28.0, ev_h), [ev_txt],
            self.look.spec("caption", size=12.5, min_size=10.5, bold=True, color=c["verified"]),
            anchor="ctr", name="QA Evidence Text",
        )

        notes = bk.notes or f"Q&A Backup [{bk.code}]: {bk.question} Source: {', '.join(bk.evidence_refs)}."
        self._record(slide, part="backup", kind="backup_qa", notes=notes)

    def _build_backup_bullets(self, bk: BackupItem) -> None:
        c = self.look.c
        slide = self.deck.new_slide("content", component="backup_bullets")
        kicker = f"{PT.t('backup_supp_kicker', self.lang)} · [{bk.code}]"
        self._header(slide, bk.title, kicker, backup=True)
        x, y, w, h = self._content_rect()
        ev_h = 38.0 if bk.evidence_refs else 0.0
        body_h = h - (ev_h + 14.0 if ev_h else 0.0)
        self._editorial_panel(slide, (x, y, w, body_h), fill=c["surface"],
                              left_rule=c["backup_band"], border=True, name="Backup Detail Card")
        self.deck.add_text(
            slide, (x + 16.0, y + 14.0, w - 32.0, body_h - 28.0), [para(it, bullet="•") for it in bk.items],
            self.look.spec("body_small", size=14.5, min_size=12.5, space_before=0.35, bullet_color=c["accent"]),
            anchor="t", name="Backup Detail Body",
        )
        if bk.evidence_refs:
            ev_y = y + h - ev_h
            self._editorial_panel(slide, (x, ev_y, w, ev_h), fill=c["margin_bg"],
                                  left_rule=c["accent"], border=True, name="Backup Evidence Strip")
            ev_txt = f"{PT.t('evidence_label', self.lang)}: " + " · ".join(bk.evidence_refs)
            self.deck.add_text(
                slide, (x + 14.0, ev_y, w - 28.0, ev_h), [ev_txt],
                self.look.spec("caption", bold=True, color=c["title"]), anchor="ctr", name="Backup Evidence Text",
            )
        notes = bk.notes or f"Supplementary note [{bk.code}]: {bk.title}."
        self._record(slide, part="backup", kind="backup_bullets", notes=notes)

    # ------------------------------------------------------------------ Build Full Deck

    def build(self) -> None:
        self.build_cover()
        self.build_outline()
        self.build_introduction()
        self.build_methodology()
        if self.model.setup_table is not None:
            self.build_table_slide(self.model.setup_table, part="main")
        self.build_metrics()
        for tb in self.model.tables:
            if self.model.setup_table is not None and tb.key == self.model.setup_table.key:
                continue
            self.build_table_slide(tb, part="main")
        for fg in self.model.figures:
            self.build_figure_slide(fg, part="main")
        self.build_findings()
        self.build_discussion()
        self.build_references()
        self.build_closing()
        self.build_backups()
