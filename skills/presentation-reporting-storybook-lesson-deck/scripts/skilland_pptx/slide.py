"""Slides and their elements: text boxes, shapes, lines, pictures and tables, with their XML.

Geometry is in points from the top-left corner of the slide. Every text element is laid out
when it is added (see richtext.TextFrame.fit), so the same element list drives the PPTX, the
HTML preview and the layout report.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .images import ImageData, cover_crop, stored_crop
from .measure import is_ea_lang
from .richtext import Paragraph, TextFrame, TextLayout
from .units import emu, hundredths
from .xmlw import attr, bool_attr, esc

# --------------------------------------------------------------------------- fills and lines


@dataclass
class Fill:
    color: str | None = None  # RRGGBB; None means no fill
    alpha: float = 1.0
    gradient: tuple | None = None  # ((pos 0..1, RRGGBB, alpha), ...) with angle
    angle: float = 90.0  # degrees, 90 = top to bottom

    def xml(self) -> str:
        if self.gradient:
            stops = "".join(
                f'<a:gs pos="{int(round(pos * 100000))}">{_color(c, a)}</a:gs>' for pos, c, a in self.gradient
            )
            return (
                f'<a:gradFill rotWithShape="1"><a:gsLst>{stops}</a:gsLst>'
                f'<a:lin ang="{int(round(self.angle * 60000)) % 21600000}" scaled="0"/></a:gradFill>'
            )
        if self.color is None:
            return "<a:noFill/>"
        return f"<a:solidFill>{_color(self.color, self.alpha)}</a:solidFill>"


def _color(hex_rgb: str, alpha: float = 1.0) -> str:
    value = hex_rgb.lstrip("#").upper()
    if alpha >= 0.999:
        return f'<a:srgbClr val="{value}"/>'
    return f'<a:srgbClr val="{value}"><a:alpha val="{int(round(alpha * 100000))}"/></a:srgbClr>'


def solid(color: str | None, alpha: float = 1.0) -> Fill:
    return Fill(color, alpha)


@dataclass
class Stroke:
    color: str | None = None  # None means no line
    width: float = 1.0  # points
    dash: str = "solid"  # solid, dash, sysDot, sysDash, lgDash
    cap: str = "flat"  # flat, rnd, sq
    head: str | None = None  # arrow head at the end: triangle, stealth, oval
    tail: str | None = None

    def xml(self) -> str:
        if self.color is None:
            return "<a:ln><a:noFill/></a:ln>"
        ends = ""
        if self.tail:
            ends += f'<a:headEnd type="{self.tail}" w="med" len="med"/>'
        if self.head:
            ends += f'<a:tailEnd type="{self.head}" w="med" len="med"/>'
        return (
            f'<a:ln w="{emu(self.width)}" cap="{self.cap}" cmpd="sng" algn="ctr">'
            f"<a:solidFill>{_color(self.color)}</a:solidFill>"
            f'<a:prstDash val="{self.dash}"/><a:round/>{ends}</a:ln>'
        )


NO_LINE = Stroke(None)

# --------------------------------------------------------------------------- elements


@dataclass
class Element:
    x: float
    y: float
    w: float
    h: float
    name: str = ""

    @property
    def box(self) -> tuple[float, float, float, float]:
        return (self.x, self.y, self.w, self.h)


@dataclass
class Shape(Element):
    """A preset shape, optionally with text. geom is an ECMA-376 preset name (rect, roundRect,
    ellipse, homePlate, chevron, rightArrow, triangle, diamond...)."""

    geom: str = "rect"
    fill: Fill = field(default_factory=Fill)
    stroke: Stroke = field(default_factory=lambda: NO_LINE)
    text: TextFrame | None = None
    adjust: dict = field(default_factory=dict)  # preset adjust values, e.g. {"adj": 16667}
    rotation: float = 0.0
    flip_h: bool = False
    descr: str = ""
    placeholder: tuple | None = None  # (type, idx) for title placeholders
    decorative: bool = False
    role: str = ""  # free label for checks: "title", "body", "footer", "bar"...


@dataclass
class Connector(Element):
    """A straight line from (x, y) to (x + w, y + h)."""

    stroke: Stroke = field(default_factory=lambda: Stroke("9CA3AF", 1.0))
    role: str = ""


@dataclass
class Picture(Element):
    image: ImageData | None = None
    crop: tuple = (0.0, 0.0, 0.0, 0.0)  # of the upright picture: left, top, right, bottom
    descr: str = ""
    geom: str = "rect"  # rect, roundRect or ellipse to mask the corners
    adjust: dict = field(default_factory=dict)
    alpha: float = 1.0
    role: str = ""


@dataclass
class Cell:
    text: TextFrame | None = None
    fill: Fill = field(default_factory=Fill)
    borders: dict = field(default_factory=dict)  # "l", "r", "t", "b" -> Stroke
    anchor: str = "ctr"


@dataclass
class Table(Element):
    col_widths: list = field(default_factory=list)
    row_heights: list = field(default_factory=list)
    rows: list = field(default_factory=list)  # list of list of Cell
    header_rows: int = 1
    band_rows: bool = False
    role: str = "table"


@dataclass
class Slide:
    layout: str = "content"
    elements: list = field(default_factory=list)
    background: Fill | None = None
    notes: list = field(default_factory=list)  # Paragraph list
    title: str = ""
    hidden: bool = False
    number: int = 0  # set when the deck is saved
    info: dict = field(default_factory=dict)  # component, continuation index, problems

    def add(self, element):
        self.elements.append(element)
        return element


# --------------------------------------------------------------------------- text XML


class LinkTable:
    """Collects hyperlink targets of one part and hands out relationship ids."""

    def __init__(self, first_free: int) -> None:
        self.next = first_free
        self.links: dict[str, str] = {}

    def rid(self, url: str) -> str:
        if url not in self.links:
            self.links[url] = f"rId{self.next}"
            self.next += 1
        return self.links[url]


def _run_props(tag: str, seg_lang: str, size: float, bold: bool, italic: bool, underline: bool, color: str,
               latin: str, ea: str, link_rid: str | None = None) -> str:
    alt = ' altLang="en-US"' if is_ea_lang(seg_lang) else ""
    u = ' u="sng"' if underline else ""
    link = f'<a:hlinkClick r:id="{link_rid}"/>' if link_rid else ""
    return (
        f'<a:{tag} lang="{attr(seg_lang)}"{alt} sz="{hundredths(size)}" b="{bool_attr(bold)}" i="{bool_attr(italic)}"{u}'
        f' kern="0" dirty="0"><a:solidFill>{_color(color)}</a:solidFill>'
        f'<a:latin typeface="{attr(latin)}"/><a:ea typeface="{attr(ea)}"/><a:cs typeface="{attr(latin)}"/>{link}</a:{tag}>'
    )


def text_body_xml(frame: TextFrame, layout: TextLayout, links: LinkTable | None, *, tag: str = "p:txBody",
                  ctx_lang: str = "en-US", ea_for=None, wrap: bool = True) -> str:
    """txBody for a fitted frame: explicit sizes, exact line pitch, no autofit."""
    ins = frame.insets
    body_pr = (
        f'<a:bodyPr rot="0" spcFirstLastPara="0" vertOverflow="overflow" horzOverflow="overflow" vert="horz" '
        f'wrap="{"square" if wrap else "none"}" lIns="{emu(ins.left)}" tIns="{emu(ins.top)}" rIns="{emu(ins.right)}" '
        f'bIns="{emu(ins.bottom)}" numCol="1" anchor="{frame.anchor}" anchorCtr="0" rtlCol="0"><a:noAutofit/></a:bodyPr>'
    )
    paras = []
    spec = frame.spec
    for pi, p in enumerate(frame.paragraphs):
        psize = layout.para_sizes[pi]
        pitch = layout.para_pitches[pi]
        space = layout.para_space[pi]
        mar_l, hang = layout.para_margins[pi]
        align = p.align or spec.align
        lang = p.lang or ctx_lang
        # Bullet size is left at its default (100 %): the transitional schema and Office disagree on
        # how buSzPct is spelled, and omitting it is valid for both.
        bullet = "<a:buNone/>"
        if p.bullet == "number":
            bullet = '<a:buFont typeface="+mj-lt"/><a:buAutoNum type="arabicPeriod"/>'
        elif p.bullet:
            color = p.bullet_color or spec.bullet_color or spec.color
            bullet = (
                f'<a:buClr>{_color(color)}</a:buClr>'
                f'<a:buFont typeface="{attr(spec.family)}"/><a:buChar char="{attr(p.bullet)}"/>'
            )
        ppr = (
            f'<a:pPr marL="{emu(mar_l)}" marR="0" lvl="{min(max(p.level, 0), 8)}" indent="{emu(hang)}" algn="{align}" '
            f'rtl="0" eaLnBrk="1" fontAlgn="base" latinLnBrk="0" hangingPunct="0">'
            f'<a:lnSpc><a:spcPts val="{hundredths(pitch)}"/></a:lnSpc>'
            f'<a:spcBef><a:spcPts val="{hundredths(space)}"/></a:spcBef><a:spcAft><a:spcPts val="0"/></a:spcAft>'
            f"{bullet}</a:pPr>"
        )
        runs = []
        for ri, r in enumerate(p.runs):
            rlang = r.lang or lang
            size = frame.run_size(p, r, layout.size)
            bold = spec.bold if r.bold is None else r.bold
            color = r.color or spec.color
            latin = r.family or spec.family
            ea = ea_for(rlang) if ea_for else latin
            rid = links.rid(r.link) if (links is not None and r.link) else None
            pieces = r.text.split("\n")
            for k, piece in enumerate(pieces):
                if k > 0:
                    runs.append("<a:br>" + _run_props("rPr", rlang, size, bold, r.italic, False, color, latin, ea) + "</a:br>")
                if piece == "" and len(pieces) > 1:
                    continue
                runs.append(
                    "<a:r>" + _run_props("rPr", rlang, size, bold, r.italic, r.underline, color, latin, ea, rid)
                    + f"<a:t>{esc(piece)}</a:t></a:r>"
                )
        end_latin = spec.family
        end_ea = ea_for(lang) if ea_for else end_latin
        end = (
            f'<a:endParaRPr lang="{attr(lang)}"{" altLang=" + chr(34) + "en-US" + chr(34) if is_ea_lang(lang) else ""} '
            f'sz="{hundredths(psize)}" b="{bool_attr(spec.bold)}" kern="0" dirty="0"><a:solidFill>{_color(spec.color)}</a:solidFill>'
            f'<a:latin typeface="{attr(end_latin)}"/><a:ea typeface="{attr(end_ea)}"/><a:cs typeface="{attr(end_latin)}"/></a:endParaRPr>'
        )
        paras.append(f"<a:p>{ppr}{''.join(runs)}{end}</a:p>")
    return f"<{tag}>{body_pr}<a:lstStyle/>{''.join(paras)}</{tag}>"


# --------------------------------------------------------------------------- element XML


def _xfrm(x: float, y: float, w: float, h: float, *, rot: float = 0.0, flip_h: bool = False, flip_v: bool = False,
          tag: str = "a:xfrm") -> str:
    attrs = ""
    if rot:
        attrs += f' rot="{int(round(rot * 60000)) % 21600000}"'
    if flip_h:
        attrs += ' flipH="1"'
    if flip_v:
        attrs += ' flipV="1"'
    return f'<{tag}{attrs}><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{max(0, emu(w))}" cy="{max(0, emu(h))}"/></{tag}>'


def _geom(name: str, adjust: dict) -> str:
    guides = "".join(f'<a:gd name="{k}" fmla="val {int(v)}"/>' for k, v in sorted(adjust.items()))
    return f'<a:prstGeom prst="{name}"><a:avLst>{guides}</a:avLst></a:prstGeom>'


def shape_xml(el: Shape, sid: int, links: LinkTable, ctx_lang: str, ea_for) -> str:
    name = el.name or (f"Title {sid}" if el.placeholder else (f"TextBox {sid}" if el.text and el.fill.color is None else f"Shape {sid}"))
    descr = f' descr="{attr(el.descr)}"' if el.descr else ""
    if el.placeholder:
        ph_type, ph_idx = el.placeholder
        idx = f' idx="{ph_idx}"' if ph_idx else ""
        nv = f'<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="{ph_type}"{idx}/></p:nvPr>'
    elif el.text is not None and el.geom == "rect" and el.fill.color is None and el.fill.gradient is None:
        nv = '<p:cNvSpPr txBox="1"/><p:nvPr/>'
    else:
        nv = "<p:cNvSpPr/><p:nvPr/>"
    sppr = (
        f"<p:spPr>{_xfrm(el.x, el.y, el.w, el.h, rot=el.rotation, flip_h=el.flip_h)}{_geom(el.geom, el.adjust)}"
        f"{el.fill.xml()}{el.stroke.xml()}</p:spPr>"
    )
    body = ""
    if el.text is not None and el.text.layout is not None:
        body = text_body_xml(el.text, el.text.layout, links, ctx_lang=ctx_lang, ea_for=ea_for)
    elif el.text is None and not el.placeholder:
        body = ""
    return (
        f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="{attr(name)}"{descr}/>{nv}</p:nvSpPr>{sppr}{body}</p:sp>'
    )


def connector_xml(el: Connector, sid: int) -> str:
    x, y, w, h = el.x, el.y, el.w, el.h
    flip_h = w < 0
    flip_v = h < 0
    if flip_h:
        x, w = x + w, -w
    if flip_v:
        y, h = y + h, -h
    name = el.name or f"Straight Connector {sid}"
    return (
        f'<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="{sid}" name="{attr(name)}"/><p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr>'
        f"<p:spPr>{_xfrm(x, y, w, h, flip_h=flip_h, flip_v=flip_v)}{_geom('line', {})}{el.stroke.xml()}</p:spPr></p:cxnSp>"
    )


def picture_geometry(el: Picture) -> tuple[float, float, float, float, float, bool]:
    """Unrotated box and transform that show the upright picture in el's box."""
    img = el.image
    rot = img.rotation if img else 0
    mirror = img.mirror if img else False
    x, y, w, h = el.x, el.y, el.w, el.h
    if rot in (90, 270):
        cx, cy = x + w / 2, y + h / 2
        x, y, w, h = cx - h / 2, cy - w / 2, h, w
    shape_rot = (360 - rot) % 360 if mirror else rot
    return x, y, w, h, shape_rot, mirror


def picture_xml(el: Picture, sid: int, rid: str) -> str:
    img = el.image
    left, top, right, bottom = stored_crop(img, el.crop)
    src = ""
    if any(v > 1e-6 for v in (left, top, right, bottom)):
        src = (
            f'<a:srcRect l="{int(round(left * 100000))}" t="{int(round(top * 100000))}" '
            f'r="{int(round(right * 100000))}" b="{int(round(bottom * 100000))}"/>'
        )
    alpha = ""
    if el.alpha < 0.999:
        alpha = f'<a:alphaModFix amt="{int(round(el.alpha * 100000))}"/>'
    x, y, w, h, rot, mirror = picture_geometry(el)
    name = el.name or f"Picture {sid}"
    return (
        f'<p:pic><p:nvPicPr><p:cNvPr id="{sid}" name="{attr(name)}" descr="{attr(el.descr)}"/>'
        '<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
        f'<p:blipFill><a:blip r:embed="{rid}">{alpha}</a:blip>{src}<a:stretch><a:fillRect/></a:stretch></p:blipFill>'
        f"<p:spPr>{_xfrm(x, y, w, h, rot=rot, flip_h=mirror)}{_geom(el.geom, el.adjust)}</p:spPr></p:pic>"
    )


def _border(tag: str, stroke: Stroke | None) -> str:
    if stroke is None or stroke.color is None:
        return f'<a:{tag} w="0" cap="flat" cmpd="sng" algn="ctr"><a:noFill/></a:{tag}>'
    return (
        f'<a:{tag} w="{emu(stroke.width)}" cap="flat" cmpd="sng" algn="ctr"><a:solidFill>{_color(stroke.color)}</a:solidFill>'
        f'<a:prstDash val="{stroke.dash}"/><a:round/></a:{tag}>'
    )


def table_xml(el: Table, sid: int, links: LinkTable, ctx_lang: str, ea_for) -> str:
    grid = "".join(f'<a:gridCol w="{emu(w)}"/>' for w in el.col_widths)
    rows = []
    for ri, row in enumerate(el.rows):
        cells = []
        for cell in row:
            frame = cell.text
            if frame is not None and frame.layout is not None:
                body = text_body_xml(frame, frame.layout, links, tag="a:txBody", ctx_lang=ctx_lang, ea_for=ea_for)
                ins = frame.insets
                margins = f'marL="{emu(ins.left)}" marR="{emu(ins.right)}" marT="{emu(ins.top)}" marB="{emu(ins.bottom)}"'
            else:
                body = '<a:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="en-US" dirty="0"/></a:p></a:txBody>'
                margins = 'marL="0" marR="0" marT="0" marB="0"'
            borders = "".join(_border(tag, cell.borders.get(key)) for tag, key in (("lnL", "l"), ("lnR", "r"), ("lnT", "t"), ("lnB", "b")))
            cells.append(f'<a:tc>{body}<a:tcPr {margins} anchor="{cell.anchor}">{borders}{cell.fill.xml()}</a:tcPr></a:tc>')
        rows.append(f'<a:tr h="{emu(el.row_heights[ri])}">{"".join(cells)}</a:tr>')
    name = el.name or f"Table {sid}"
    from .xmlw import GRAPHIC_TABLE

    return (
        f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="{sid}" name="{attr(name)}"/>'
        '<p:cNvGraphicFramePr><a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr><p:nvPr/></p:nvGraphicFramePr>'
        f'{_xfrm(el.x, el.y, el.w, el.h, tag="p:xfrm")}<a:graphic><a:graphicData uri="{GRAPHIC_TABLE}">'
        f'<a:tbl><a:tblPr firstRow="{bool_attr(el.header_rows > 0)}" bandRow="{bool_attr(el.band_rows)}"/>'
        f'<a:tblGrid>{grid}</a:tblGrid>{"".join(rows)}</a:tbl></a:graphicData></a:graphic></p:graphicFrame>'
    )


def sp_tree(shapes: list) -> str:
    return (
        '<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
        + "".join(shapes)
        + "</p:spTree>"
    )


def background_xml(fill: Fill | None) -> str:
    if fill is None:
        return ""
    return f"<p:bg><p:bgPr>{fill.xml()}<a:effectLst/></p:bgPr></p:bg>"


def notes_paragraph_text(notes: list) -> str:
    return "\n".join(p.text if isinstance(p, Paragraph) else str(p) for p in notes)


def element_rects(slide: Slide) -> list:
    """(kind, name, x, y, w, h) for checks."""
    out = []
    for el in slide.elements:
        kind = type(el).__name__.lower()
        out.append((kind, el.name, el.x, el.y, el.w, el.h))
    return out


__all__ = [
    "Cell",
    "Connector",
    "Element",
    "Fill",
    "LinkTable",
    "NO_LINE",
    "Picture",
    "Shape",
    "Slide",
    "Stroke",
    "Table",
    "background_xml",
    "connector_xml",
    "cover_crop",
    "picture_xml",
    "shape_xml",
    "solid",
    "sp_tree",
    "table_xml",
    "text_body_xml",
]
