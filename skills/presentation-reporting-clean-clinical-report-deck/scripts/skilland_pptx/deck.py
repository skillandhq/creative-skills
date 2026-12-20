"""The deck: slide size, style, language, fonts and slides; save() writes the PPTX package.

    deck = Deck(size="16:9", style=styles.get("clarity"), lang="zh-CN", fonts_dir=skill / "fonts")
    slide = deck.new_slide("title_only")
    deck.add_title(slide, "本季度营收同比增长 12.5%")
    deck.add_text(slide, (48, 140, 864, 300), ["第一段", "第二段"], role="body")
    deck.save(out / "deck.pptx")
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from . import masters
from .fonts import faces_in
from .images import ImageData, cover_crop, load_image
from .measure import FaceSource, WidthModel
from .opc import Package, Part, app_xml, core_xml
from .richtext import FitError, Insets, Paragraph, Run, TextContext, TextFrame, TypeSpec, para
from .slide import (
    Cell,
    Connector,
    Fill,
    LinkTable,
    NO_LINE,
    Picture,
    Shape,
    Slide,
    Stroke,
    Table,
    background_xml,
    connector_xml,
    picture_xml,
    shape_xml,
    sp_tree,
    table_xml,
    text_body_xml,
)
from .styles import Style, geometry, get as get_style
from .units import NOTES_SIZE, emu, slide_size
from .xmlw import CT, REL, XML_DECL, attr, xmlns

DEFAULT_CREATED = "2027-01-01T00:00:00Z"
APPLICATION = "Skilland PPTX writer"


def bundled_faces(folder) -> dict:
    """Family name -> FaceSource for the TTF/OTF files in a Skill's fonts/ folder."""
    if not folder:
        return {}
    folder = Path(folder)
    if not folder.is_dir():
        return {}
    regular: dict[str, object] = {}
    bold: dict[str, object] = {}
    for path in sorted(folder.iterdir()):
        if path.suffix.lower() not in (".ttf", ".otf"):
            continue
        for face in faces_in(path):
            if face.is_italic or face.is_variable or not face.is_ofl():
                continue
            target = bold if face.is_bold else regular
            target.setdefault(face.family, face)
    out = {}
    for family in sorted(set(regular) | set(bold)):
        out[family] = FaceSource(regular.get(family) or bold.get(family), bold.get(family))
    return out


class Deck:
    def __init__(
        self,
        size: str = "16:9",
        style: Style | None = None,
        lang: str = "en-US",
        *,
        title: str = "",
        author: str = "Skilland",
        created: str = DEFAULT_CREATED,
        fonts_dir=None,
        footer: str = "",
        slide_numbers: bool = True,
    ) -> None:
        self.size = size
        self.width, self.height = slide_size(size)
        self.style = style or get_style("clarity")
        self.lang = lang
        self.title = title
        self.author = author
        self.created = created
        self.fonts_dir = Path(fonts_dir) if fonts_dir else None
        self.footer = footer
        self.slide_numbers = slide_numbers
        self.geometry = geometry(size)
        ea_fonts = {}
        for key in ("zh-CN", "zh-TW", "zh-HK", "ja-JP", "ko-KR"):
            ea_fonts[key] = masters.cjk_font_for(key)
        self.ctx = TextContext(
            model=WidthModel(bundled_faces(self.fonts_dir)),
            lang=lang,
            ea_fonts=ea_fonts,
            default_ea=masters.cjk_font_for(lang) or "Noto Sans SC",
        )
        self.slides: list[Slide] = []
        self.problems: list[str] = []
        if footer:
            g = self.geometry
            probe = TextFrame([Paragraph([Run(footer)])], self.style.role("footer"), insets=Insets(0, 0, 0, 0), name="Footer")
            probe.fit_or_raise(self.width - 2 * g.margin_x - 96, self.height - g.footer_y - 10, self.ctx, where="footer")

    # ---------------------------------------------------------------- building

    def new_slide(self, layout: str = "content", background: Fill | None = None, **info) -> Slide:
        if layout not in masters.LAYOUT_INDEX:
            raise ValueError(f"Unknown layout {layout!r}; use one of {', '.join(masters.LAYOUT_INDEX)}")
        slide = Slide(layout=layout, background=background, info=dict(info))
        self.slides.append(slide)
        return slide

    def spec(self, role) -> TypeSpec:
        return role if isinstance(role, TypeSpec) else self.style.role(role)

    def frame(self, paragraphs, role, *, insets: Insets | None = None, anchor: str = "t", align: str | None = None,
              name: str = "") -> TextFrame:
        spec = self.spec(role)
        if align:
            spec = spec.scaled(align=align)
        paras = paragraphs if isinstance(paragraphs, list) else [paragraphs]
        return TextFrame([para(p) for p in paras], spec, insets=insets, anchor=anchor, name=name)

    def fit(self, frame: TextFrame, w: float, h: float, *, where: str = "", required: bool = True):
        if required:
            return frame.fit_or_raise(w, h, self.ctx, where=where)
        return frame.fit(w, h, self.ctx)

    def add_text(self, slide: Slide, box, paragraphs, role="body", *, anchor: str = "t", align: str | None = None,
                 insets: Insets | None = None, fill: Fill | None = None, stroke: Stroke | None = None,
                 geom: str = "rect", adjust: dict | None = None, name: str = "", required: bool = True,
                 placeholder: tuple | None = None, element_role: str = "") -> Shape:
        """Fit text into box (x, y, w, h) and add it. Raises FitError when it cannot fit."""
        x, y, w, h = box
        if not name:
            name = role.replace("_", " ").title() if isinstance(role, str) else "Text"
        frame = self.frame(paragraphs, role, insets=insets, anchor=anchor, align=align, name=name)
        layout = self.fit(frame, w, h, where=name or f"slide {len(self.slides)}", required=required)
        if not layout.fits:
            self.problems.append(f"slide {len(self.slides)}: {name or 'text'} does not fit")
        elif frame.spec.balance:
            frame.balance(w, h, self.ctx)
        shape = Shape(
            x, y, w, h, name=name, geom=geom, fill=fill or Fill(None), stroke=stroke or NO_LINE, text=frame,
            adjust=adjust or {}, placeholder=placeholder, role=element_role or (role if isinstance(role, str) else ""),
        )
        return slide.add(shape)

    def add_title(self, slide: Slide, text, *, box=None, role="title", align: str | None = None, anchor: str = "b") -> Shape:
        """The slide title, written as the title placeholder so outlines and screen readers find it."""
        g = self.geometry
        box = box or (g.margin_x, g.title_y, self.width - 2 * g.margin_x, g.title_h)
        kind = "ctrTitle" if slide.layout == "title" else "title"
        slide.title = text if isinstance(text, str) else "".join(r.text for r in (text if isinstance(text, list) else [text]))
        return self.add_text(slide, box, [text] if not isinstance(text, list) else text, role, anchor=anchor, align=align,
                             name="Title", placeholder=(kind, None), element_role="title")

    def add_shape(self, slide: Slide, box, geom: str = "rect", *, fill: Fill | None = None, stroke: Stroke | None = None,
                  adjust: dict | None = None, name: str = "", role: str = "", rotation: float = 0.0) -> Shape:
        x, y, w, h = box
        return slide.add(Shape(x, y, w, h, name=name, geom=geom, fill=fill or Fill(None), stroke=stroke or NO_LINE,
                               adjust=adjust or {}, role=role, rotation=rotation))

    def add_line(self, slide: Slide, x1: float, y1: float, x2: float, y2: float, stroke: Stroke | None = None,
                 name: str = "", role: str = "") -> Connector:
        return slide.add(Connector(x1, y1, x2 - x1, y2 - y1, name=name, stroke=stroke or Stroke(self.style.palette.line, 1.0), role=role))

    def add_picture(self, slide: Slide, box, image, *, descr: str, focus=(0.5, 0.5), fit: str = "cover",
                    geom: str = "rect", adjust: dict | None = None, alpha: float = 1.0, name: str = "") -> Picture:
        """Place a PNG or JPEG. fit="cover" crops to fill the box; fit="contain" keeps it whole."""
        img = image if isinstance(image, ImageData) else load_image(image)
        if not descr or not descr.strip():
            raise ValueError("every picture needs alternative text (descr)")
        x, y, w, h = box
        crop = (0.0, 0.0, 0.0, 0.0)
        if fit == "cover":
            crop = cover_crop(img, w, h, focus)
        elif fit == "contain":
            aspect = img.aspect
            if w / h > aspect:
                nw = h * aspect
                x, w = x + (w - nw) / 2, nw
            else:
                nh = w / aspect
                y, h = y + (h - nh) / 2, nh
        else:
            raise ValueError("fit is cover or contain")
        return slide.add(Picture(x, y, w, h, name=name, image=img, crop=crop, descr=descr.strip(), geom=geom,
                                 adjust=adjust or {}, alpha=alpha))

    def add_table(self, slide: Slide, table: Table) -> Table:
        return slide.add(table)

    def set_notes(self, slide: Slide, notes) -> None:
        if notes is None:
            slide.notes = []
            return
        items = notes if isinstance(notes, list) else (str(notes).splitlines() or [""])
        slide.notes = [para(p) for p in items if (p.text if isinstance(p, Paragraph) else str(p)).strip() != "" or len(items) == 1]

    # ---------------------------------------------------------------- footer

    def _footer_elements(self, slide: Slide, number: int) -> list:
        if slide.info.get("no_footer") or not (self.slide_numbers or self.footer):
            return []
        g = self.geometry
        spec = self.style.role("footer")
        y = g.footer_y
        h = self.height - y - 10
        out = []
        if self.slide_numbers:
            frame = TextFrame([Paragraph([Run(str(number))], align="r")], spec, insets=Insets(0, 0, 0, 0), anchor="ctr",
                              name="Slide Number")
            frame.fit(72, h, self.ctx)
            frame.field_runs = {(0, 0): "slidenum"}  # paragraph 0, run 0 is the slide number field
            out.append(Shape(self.width - g.margin_x - 72, y, 72, h, name="Slide Number", text=frame, role="slide_number"))
        if self.footer:
            frame = TextFrame([Paragraph([Run(self.footer)])], spec, insets=Insets(0, 0, 0, 0), anchor="ctr", name="Footer")
            width = self.width - 2 * g.margin_x - 96
            frame.fit(width, h, self.ctx)
            out.append(Shape(g.margin_x, y, width, h, name="Footer", text=frame, role="footer"))
        return out

    # ---------------------------------------------------------------- saving

    def _ea_for(self, lang: str) -> str:
        return self.ctx.ea_family(lang)

    def finish_text(self) -> None:
        """Last pass before writing, reporting or previewing: headings placed directly by components
        (card titles, timeline labels) are balanced at their size, and CJK body text that ends in a
        line of one or two characters gets a slightly wider inset (TextFrame.avoid_orphans).
        Repeatable: a second pass changes nothing."""
        for slide in self.slides:
            for el in slide.elements:
                frame = getattr(el, "text", None)
                if frame is None or frame.layout is None:
                    continue
                if frame.spec.balance:
                    frame.balance(el.w, el.h, self.ctx, shrink=False)
                if frame.spec.orphans:
                    frame.avoid_orphans(el.w, el.h, self.ctx)

    def build_package(self) -> Package:
        self.finish_text()
        pkg = Package()
        style = self.style
        lang = self.lang
        pres = pkg.add(Part("ppt/presentation.xml", CT["presentation"]))
        pkg.root_rels = [
            ("rId1", REL["officeDocument"], "ppt/presentation.xml", False),
            ("rId2", REL["coreProperties"], "docProps/core.xml", False),
            ("rId3", REL["extendedProperties"], "docProps/app.xml", False),
        ]
        master = pkg.add(Part("ppt/slideMasters/slideMaster1.xml", CT["slideMaster"]))
        layout_rids = []
        for i, (key, _name, _type) in enumerate(masters.LAYOUTS, 1):
            lp = pkg.add(Part(f"ppt/slideLayouts/slideLayout{i}.xml", CT["slideLayout"],
                              masters.layout_xml(key, style, self.size, self.width, self.height, lang)))
            lp.add_rel(REL["slideMaster"], "../slideMasters/slideMaster1.xml")
            layout_rids.append(master.add_rel(REL["slideLayout"], f"../slideLayouts/slideLayout{i}.xml"))
        master.add_rel(REL["theme"], "../theme/theme1.xml")
        master.data = masters.master_xml(style, self.size, self.width, self.height, layout_rids, lang)
        pkg.add(Part("ppt/theme/theme1.xml", CT["theme"], masters.theme_xml(style, lang, "Skilland " + style.label)))
        notes_style = get_style("clarity")
        pkg.add(Part("ppt/theme/theme2.xml", CT["theme"], masters.theme_xml(notes_style, lang, "Skilland Notes")))
        nmaster = pkg.add(Part("ppt/notesMasters/notesMaster1.xml", CT["notesMaster"],
                               masters.notes_master_xml(style, self.width, self.height, lang)))
        nmaster.add_rel(REL["theme"], "../theme/theme2.xml")

        media: dict[str, str] = {}  # sha256 -> part name
        slide_parts = []
        notes_count = 0
        for number, slide in enumerate(self.slides, 1):
            slide.number = number
            sp = pkg.add(Part(f"ppt/slides/slide{number}.xml", CT["slide"]))
            sp.add_rel(REL["slideLayout"], f"../slideLayouts/slideLayout{masters.LAYOUT_INDEX[slide.layout]}.xml")
            has_notes = any(p.text.strip() for p in slide.notes)
            if has_notes:
                sp.add_rel(REL["notesSlide"], f"../notesSlides/notesSlide{number}.xml")
            images: dict[str, str] = {}
            for el in slide.elements:
                if isinstance(el, Picture) and el.image is not None:
                    digest = el.image.sha256
                    if digest not in media:
                        name = f"ppt/media/image{len(media) + 1}.{el.image.ext}"
                        media[digest] = name
                        pkg.defaults.setdefault(el.image.ext, CT["png"] if el.image.ext == "png" else CT["jpeg"])
                        pkg.add(Part(name, None, el.image.data))
                    if digest not in images:
                        images[digest] = sp.add_rel(REL["image"], "../media/" + media[digest].rsplit("/", 1)[1])
            links = LinkTable(len(sp.rels) + 1)
            shapes = []
            sid = 2
            footer = self._footer_elements(slide, number)
            for el in list(slide.elements) + footer:
                if isinstance(el, Shape):
                    xml = shape_xml(el, sid, links, lang, self._ea_for)
                    fields = getattr(el.text, "field_runs", None) if el.text is not None else None
                    if fields:
                        xml = _apply_fields(xml, number)
                    shapes.append(xml)
                elif isinstance(el, Connector):
                    shapes.append(connector_xml(el, sid))
                elif isinstance(el, Picture):
                    shapes.append(picture_xml(el, sid, images[el.image.sha256]))
                elif isinstance(el, Table):
                    shapes.append(table_xml(el, sid, links, lang, self._ea_for))
                else:
                    raise TypeError(f"unknown element {type(el).__name__}")
                sid += 1
            for url, rid in links.links.items():
                sp.set_rel(rid, REL["hyperlink"], url, external=True)
            show = ' show="0"' if slide.hidden else ""
            sp.data = (
                XML_DECL + f'<p:sld {xmlns("a", "r", "p")}{show}><p:cSld>{background_xml(slide.background)}{sp_tree(shapes)}</p:cSld>'
                "<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>"
            ).encode("utf-8")
            slide_parts.append(sp)
            if has_notes:
                notes_count += 1
                np_ = pkg.add(Part(f"ppt/notesSlides/notesSlide{number}.xml", CT["notesSlide"], self._notes_xml(slide)))
                np_.add_rel(REL["notesMaster"], "../notesMasters/notesMaster1.xml")
                np_.add_rel(REL["slide"], f"../slides/slide{number}.xml")

        m_rid = pres.add_rel(REL["slideMaster"], "slideMasters/slideMaster1.xml")
        s_rids = [pres.add_rel(REL["slide"], f"slides/slide{i}.xml") for i in range(1, len(slide_parts) + 1)]
        n_rid = pres.add_rel(REL["notesMaster"], "notesMasters/notesMaster1.xml")
        pres.add_rel(REL["presProps"], "presProps.xml")
        pres.add_rel(REL["viewProps"], "viewProps.xml")
        pres.add_rel(REL["theme"], "theme/theme1.xml")
        pres.add_rel(REL["tableStyles"], "tableStyles.xml")
        sld_ids = "".join(f'<p:sldId id="{256 + i}" r:id="{rid}"/>' for i, rid in enumerate(s_rids))
        cx, cy = emu(self.width), emu(self.height)
        size_type = ' type="screen4x3"' if self.size == "4:3" else ""
        nx, ny = emu(NOTES_SIZE[0]), emu(NOTES_SIZE[1])
        pres.data = (
            XML_DECL + f'<p:presentation {xmlns("a", "r", "p")} saveSubsetFonts="1">'
            f'<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="{m_rid}"/></p:sldMasterIdLst>'
            f'<p:notesMasterIdLst><p:notesMasterId r:id="{n_rid}"/></p:notesMasterIdLst>'
            f"<p:sldIdLst>{sld_ids}</p:sldIdLst>"
            f'<p:sldSz cx="{cx}" cy="{cy}"{size_type}/><p:notesSz cx="{nx}" cy="{ny}"/>'
            f"<p:defaultTextStyle>{masters._level(1, 18, False)}</p:defaultTextStyle></p:presentation>"
        ).encode("utf-8")
        pkg.add(Part("ppt/presProps.xml", CT["presProps"], (XML_DECL + f'<p:presentationPr {xmlns("a", "r", "p")}/>').encode("utf-8")))
        pkg.add(Part("ppt/viewProps.xml", CT["viewProps"], (
            XML_DECL + f'<p:viewPr {xmlns("a", "r", "p")}><p:normalViewPr><p:restoredLeft sz="15620"/>'
            '<p:restoredTop sz="94660"/></p:normalViewPr><p:gridSpacing cx="76200" cy="76200"/></p:viewPr>'
        ).encode("utf-8")))
        pkg.add(Part("ppt/tableStyles.xml", CT["tableStyles"], (
            XML_DECL + f'<a:tblStyleLst {xmlns("a")} def="{{5C22544A-7EE6-4342-B048-85BDC9FD1C3A}}"/>'
        ).encode("utf-8")))
        titles = [s.title or f"Slide {s.number}" for s in self.slides]
        pkg.add(Part("docProps/core.xml", CT["coreProperties"], core_xml(self.title or (titles[0] if titles else ""), self.author, self.created, lang)))
        fmt = "On-screen Show (4:3)" if self.size == "4:3" else "Widescreen"
        pkg.add(Part("docProps/app.xml", CT["extendedProperties"], app_xml(APPLICATION, len(self.slides), notes_count, fmt, titles)))
        return pkg

    def _notes_xml(self, slide: Slide) -> bytes:
        spec = TypeSpec(size=12, min_size=12, line_factor=1.4, color="1F2937", family=self.style.body_family)
        frame = TextFrame(list(slide.notes), spec, insets=Insets(7.2, 3.6, 7.2, 3.6))
        layout = frame.lay_out(NOTES_SIZE[0] - 108, 10_000, 12, self.ctx)
        frame.layout = layout
        body = text_body_xml(frame, layout, None, ctx_lang=self.lang, ea_for=self._ea_for)
        img = (
            '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Slide Image Placeholder 1"/><p:cNvSpPr><a:spLocks noGrp="1" noRot="1" '
            'noChangeAspect="1"/></p:cNvSpPr><p:nvPr><p:ph type="sldImg"/></p:nvPr></p:nvSpPr><p:spPr/></p:sp>'
        )
        notes = (
            '<p:sp><p:nvSpPr><p:cNvPr id="3" name="Notes Placeholder 2"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
            f'<p:nvPr><p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr><p:spPr/>{body}</p:sp>'
        )
        return (
            XML_DECL + f'<p:notes {xmlns("a", "r", "p")}><p:cSld>{sp_tree([img, notes])}</p:cSld>'
            "<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:notes>"
        ).encode("utf-8")

    def layout_report(self) -> dict:
        """The layout model as plain data: every text element with its box, size, fill and lines.
        Used by the checker report, calibration and Skills that want to show the fullest boxes."""
        self.finish_text()

        def frame_info(frame, box, kind, name, extra=None):
            lay = frame.layout
            info = {
                "kind": kind,
                "name": name,
                "box": [round(v, 2) for v in box],
                "insets": [frame.insets.left, frame.insets.top, frame.insets.right, frame.insets.bottom],
                "anchor": frame.anchor,
                "size": lay.size if lay else None,
                "min_size": frame.spec.min_size,
                "shrunk": bool(lay and lay.shrunk),
                "fill": round(lay.fill, 4) if lay else None,
                "width_fill": round(lay.width_fill, 4) if lay else None,
                "height": round(lay.height, 2) if lay else None,
                "fits": bool(lay and lay.fits),
                # Boxes sized to their text (auto_text, table rows) are always about 92 % full.
                "auto_height": kind == "cell" or bool(getattr(frame, "auto_height", False)),
                "lines": [
                    {"text": ln.text, "para": ln.para, "y": round(ln.y, 2), "pitch": ln.pitch, "width": round(ln.width, 2),
                     "avail": round(ln.avail, 2), "x": round(ln.x, 2), "align": ln.align,
                     "size": max([s.size for s in ln.segments] or [ln.bullet_size])}
                    for ln in (lay.lines if lay else [])
                ],
            }
            if extra:
                info.update(extra)
            return info

        slides = []
        for number, slide in enumerate(self.slides, 1):
            items = []
            for el in list(slide.elements) + self._footer_elements(slide, number):
                if isinstance(el, Shape) and el.text is not None:
                    items.append(frame_info(el.text, el.box, "shape", el.name or el.text.name))
                elif isinstance(el, Table):
                    y = el.y
                    for ri, row in enumerate(el.rows):
                        x = el.x
                        for ci, cell in enumerate(row):
                            w, h = el.col_widths[ci], el.row_heights[ri]
                            if cell.text is not None:
                                items.append(frame_info(cell.text, (x, y, w, h), "cell", f"{el.name or 'Table'} r{ri + 1}c{ci + 1}",
                                                        {"row": ri, "col": ci}))
                            x += w
                        y += el.row_heights[ri]
            slides.append({"number": number, "layout": slide.layout, "title": slide.title,
                           "component": slide.info.get("component", ""), "elements": items})
        fills = [(e["fill"] or 0, s["number"], e["name"]) for s in slides for e in s["elements"]
                 if e["fill"] is not None and not e["auto_height"]]
        fills.sort(reverse=True)
        return {
            "size": self.size,
            "width": self.width,
            "height": self.height,
            "lang": self.lang,
            "style": self.style.key,
            "slides": slides,
            "fullest": [{"slide": n, "name": name, "fill": f} for f, n, name in fills[:8]],
            "problems": list(self.problems),
        }

    def save(self, path) -> dict:
        """Write the PPTX and return a summary (bytes, SHA-256, content digest, slides)."""
        pkg = self.build_package()
        data = pkg.save(Path(path))
        return {
            "file": str(path),
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "content_sha256": pkg.content_digest(),
            "slides": len(self.slides),
            "problems": list(self.problems),
        }


def _apply_fields(xml: str, number: int) -> str:
    """Turn the first run of a slide-number text box into a slidenum field."""
    start = xml.find("<a:r>")
    end = xml.find("</a:r>", start)
    if start < 0 or end < 0:
        return xml
    run = xml[start + 5:end]
    guid = hashlib.sha256(f"slidenum-{number}".encode()).hexdigest().upper()
    gid = f"{{{guid[0:8]}-{guid[8:12]}-4{guid[13:16]}-8{guid[17:20]}-{guid[20:32]}}}"
    return xml[:start] + f'<a:fld id="{gid}" type="slidenum">{run}</a:fld>' + xml[end + 6:]


__all__ = ["Cell", "Deck", "Fill", "FitError", "Insets", "Paragraph", "Picture", "Run", "Shape", "Stroke", "Table"]
