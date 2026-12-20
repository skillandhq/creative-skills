"""Theme, slide master, slide layouts and the notes master.

Slides carry their own positions and formatting, so these parts mainly make the deck pleasant
to edit: the master and layouts use the style's colours, fonts and geometry, and new slides a
user adds look like the generated ones.
"""

from __future__ import annotations

import json
from pathlib import Path

from .styles import Style, geometry
from .units import NOTES_SIZE, emu, hundredths
from .xmlw import XML_DECL, attr, esc, xmlns

_ALLOW = json.loads(Path(__file__).with_name("allowlist.json").read_text(encoding="utf-8"))
SCRIPT_FONTS = (("Hans", "Noto Sans SC"), ("Hant", "Noto Sans TC"), ("Jpan", "Noto Sans JP"), ("Hang", "Noto Sans KR"))

# key -> (layout name, layout type, placeholder kinds)
LAYOUTS = [
    ("title", "Title Slide", "title"),
    ("content", "Title and Content", "obj"),
    ("section", "Section Header", "secHead"),
    ("two", "Two Content", "twoObj"),
    ("comparison", "Comparison", "twoTxTwoObj"),
    ("title_only", "Title Only", "titleOnly"),
    ("blank", "Blank", "blank"),
    ("picture", "Picture with Caption", "picTx"),
    ("numbers", "Key Numbers", "cust"),
]
LAYOUT_INDEX = {key: i + 1 for i, (key, _n, _t) in enumerate(LAYOUTS)}


def cjk_font_for(lang: str) -> str:
    table = _ALLOW["cjk_by_lang"]
    if lang in table:
        return table[lang]
    prefix = lang.split("-")[0]
    for key, family in table.items():
        if key.split("-")[0] == prefix:
            return family
    return ""


def theme_xml(style: Style, lang: str, name: str = "Skilland") -> bytes:
    p = style.palette
    if p.dark:
        dk1, lt1, dk2, lt2 = p.background, p.text, p.surface, p.muted
    else:
        dk1, lt1, dk2, lt2 = p.text, p.background, p.title, p.surface
    colors = [
        ("dk1", dk1), ("lt1", lt1), ("dk2", dk2), ("lt2", lt2),
        ("accent1", p.accent), ("accent2", p.accent2), ("accent3", p.accent3), ("accent4", p.accent4),
        ("accent5", p.positive), ("accent6", p.negative), ("hlink", p.accent), ("folHlink", p.accent4),
    ]
    clr = "".join(f'<a:{k}><a:srgbClr val="{v}"/></a:{k}>' for k, v in colors)
    ea = cjk_font_for(lang)
    scripts = "".join(f'<a:font script="{s}" typeface="{attr(f)}"/>' for s, f in SCRIPT_FONTS)

    def font(latin: str) -> str:
        return f'<a:latin typeface="{attr(latin)}"/><a:ea typeface="{attr(ea)}"/><a:cs typeface="{attr(latin)}"/>{scripts}'

    fills = (
        '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
        '<a:solidFill><a:schemeClr val="phClr"><a:tint val="50000"/></a:schemeClr></a:solidFill>'
        '<a:solidFill><a:schemeClr val="phClr"><a:shade val="80000"/></a:schemeClr></a:solidFill>'
    )
    lines = "".join(
        f'<a:ln w="{w}" cap="flat" cmpd="sng" algn="ctr"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
        f'<a:prstDash val="solid"/></a:ln>'
        for w in (6350, 12700, 19050)
    )
    effects = "<a:effectStyle><a:effectLst/></a:effectStyle>" * 3
    return (
        XML_DECL + f'<a:theme {xmlns("a")} name="{attr(name)}"><a:themeElements>'
        f'<a:clrScheme name="{attr(style.label)}">{clr}</a:clrScheme>'
        f'<a:fontScheme name="{attr(style.label)}"><a:majorFont>{font(style.heading_family)}</a:majorFont>'
        f"<a:minorFont>{font(style.body_family)}</a:minorFont></a:fontScheme>"
        f'<a:fmtScheme name="{attr(style.label)}"><a:fillStyleLst>{fills}</a:fillStyleLst><a:lnStyleLst>{lines}</a:lnStyleLst>'
        f"<a:effectStyleLst>{effects}</a:effectStyleLst><a:bgFillStyleLst>{fills}</a:bgFillStyleLst></a:fmtScheme>"
        "</a:themeElements><a:objectDefaults/><a:extraClrSchemeLst/></a:theme>"
    ).encode("utf-8")


def clr_map(dark: bool) -> str:
    if dark:
        base = 'bg1="dk1" tx1="lt1" bg2="dk2" tx2="lt2"'
    else:
        base = 'bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2"'
    return (
        base + ' accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" '
        'accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"'
    )


def _level(n: int, size: float, major: bool, mar: float = 0.0, bullet: bool = False, color: str = "tx1",
           factor: float = 1.25, space: float = 0.0) -> str:
    f = "mj" if major else "mn"
    bu = '<a:buFont typeface="+mn-lt"/><a:buChar char="&#8226;"/>' if bullet else "<a:buNone/>"
    indent = f' indent="{-emu(mar / max(n, 1))}"' if bullet else ""
    return (
        f'<a:lvl{n}pPr marL="{emu(mar)}"{indent} algn="l" rtl="0" eaLnBrk="1" latinLnBrk="0" hangingPunct="0">'
        f'<a:lnSpc><a:spcPts val="{hundredths(round(size * factor * 2) / 2)}"/></a:lnSpc>'
        f'<a:spcBef><a:spcPts val="{hundredths(space)}"/></a:spcBef>{bu}'
        f'<a:defRPr sz="{hundredths(size)}" kern="0"><a:solidFill><a:schemeClr val="{color}"/></a:solidFill>'
        f'<a:latin typeface="+{f}-lt"/><a:ea typeface="+{f}-ea"/><a:cs typeface="+{f}-cs"/></a:defRPr></a:lvl{n}pPr>'
    )


def _sp_tree(shapes: list) -> str:
    return (
        '<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
        + "".join(shapes)
        + "</p:spTree>"
    )


def _placeholder(sid: int, name: str, ph: str, box, prompt: str | None, lang: str, anchor: str = "t") -> str:
    x, y, w, h = box
    sppr = f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm></p:spPr>'
    body = ""
    if prompt is not None:
        body = (
            f'<p:txBody><a:bodyPr anchor="{anchor}"><a:noAutofit/></a:bodyPr><a:lstStyle/>'
            f'<a:p><a:r><a:rPr lang="{attr(lang)}" dirty="0"/><a:t>{esc(prompt)}</a:t></a:r></a:p></p:txBody>'
        )
    return (
        f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="{attr(name)}"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
        f"<p:nvPr>{ph}</p:nvPr></p:nvSpPr>{sppr}{body}</p:sp>"
    )


def _boxes(style: Style, size: str, width: float, height: float) -> dict:
    g = geometry(size)
    mx = g.margin_x
    cw = width - 2 * mx
    half = (cw - g.gutter) / 2
    content_h = g.content_bottom - g.content_y
    return {
        "title": (mx, g.title_y, cw, g.title_h),
        "content": (mx, g.content_y, cw, content_h),
        "left": (mx, g.content_y, half, content_h),
        "right": (mx + half + g.gutter, g.content_y, half, content_h),
        "left_head": (mx, g.content_y, half, 40.0),
        "right_head": (mx + half + g.gutter, g.content_y, half, 40.0),
        "left_body": (mx, g.content_y + 48, half, content_h - 48),
        "right_body": (mx + half + g.gutter, g.content_y + 48, half, content_h - 48),
        "cover_title": (mx, height * 0.30, cw * 0.82, height * 0.34),
        "cover_sub": (mx, height * 0.66, cw * 0.82, height * 0.12),
        "section_title": (mx, height * 0.40, cw * 0.80, height * 0.30),
        "section_sub": (mx, height * 0.72, cw * 0.80, height * 0.12),
        "pic": (mx, g.content_y, half, content_h),
        "pic_text": (mx + half + g.gutter, g.content_y, half, content_h),
    }


def master_xml(style: Style, size: str, width: float, height: float, layout_rids: list, lang: str) -> bytes:
    b = _boxes(style, size, width, height)
    title = _placeholder(2, "Title Placeholder 1", '<p:ph type="title"/>', b["title"], "Title", lang, anchor="b")
    body = _placeholder(3, "Text Placeholder 2", '<p:ph type="body" idx="1"/>', b["content"], "Text", lang)
    ids = "".join(f'<p:sldLayoutId id="{2147483649 + i}" r:id="{rid}"/>' for i, rid in enumerate(layout_rids))
    r = style.roles
    t, bd, bs = r["title"], r["body"], r["body_small"]
    indent = bd.size * bd.indent
    bg = f'<p:bg><p:bgPr><a:solidFill><a:srgbClr val="{style.palette.background}"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>'
    return (
        XML_DECL + f'<p:sldMaster {xmlns("a", "r", "p")}><p:cSld>{bg}{_sp_tree([title, body])}</p:cSld>'
        f"<p:clrMap {clr_map(style.palette.dark)}/><p:sldLayoutIdLst>{ids}</p:sldLayoutIdLst>"
        f"<p:txStyles><p:titleStyle>{_level(1, t.size, True, factor=t.line_factor)}</p:titleStyle>"
        f"<p:bodyStyle>{_level(1, bd.size, False, indent, True, factor=bd.line_factor, space=round(bd.size * bd.space_before * 2) / 2)}"
        f"{_level(2, bs.size, False, indent * 2, True, factor=bs.line_factor)}"
        f"{_level(3, bs.size, False, indent * 3, True, factor=bs.line_factor)}</p:bodyStyle>"
        f"<p:otherStyle>{_level(1, 18, False)}</p:otherStyle></p:txStyles></p:sldMaster>"
    ).encode("utf-8")


def layout_xml(key: str, style: Style, size: str, width: float, height: float, lang: str) -> bytes:
    name, kind = next((n, t) for k, n, t in LAYOUTS if k == key)
    b = _boxes(style, size, width, height)
    shapes = []
    if key == "title":
        shapes.append(_placeholder(2, "Title 1", '<p:ph type="ctrTitle"/>', b["cover_title"], "Title", lang, "b"))
        shapes.append(_placeholder(3, "Subtitle 2", '<p:ph type="subTitle" idx="1"/>', b["cover_sub"], "Subtitle", lang))
    elif key == "section":
        shapes.append(_placeholder(2, "Title 1", '<p:ph type="title"/>', b["section_title"], "Section title", lang, "b"))
        shapes.append(_placeholder(3, "Text Placeholder 2", '<p:ph type="body" idx="1"/>', b["section_sub"], "Text", lang))
    elif key == "content":
        shapes.append(_placeholder(2, "Title 1", '<p:ph type="title"/>', b["title"], "Title", lang, "b"))
        shapes.append(_placeholder(3, "Content Placeholder 2", '<p:ph idx="1"/>', b["content"], "Text", lang))
    elif key == "two":
        shapes.append(_placeholder(2, "Title 1", '<p:ph type="title"/>', b["title"], "Title", lang, "b"))
        shapes.append(_placeholder(3, "Content Placeholder 2", '<p:ph sz="half" idx="1"/>', b["left"], "Text", lang))
        shapes.append(_placeholder(4, "Content Placeholder 3", '<p:ph sz="half" idx="2"/>', b["right"], "Text", lang))
    elif key == "comparison":
        shapes.append(_placeholder(2, "Title 1", '<p:ph type="title"/>', b["title"], "Title", lang, "b"))
        shapes.append(_placeholder(3, "Text Placeholder 2", '<p:ph type="body" idx="1"/>', b["left_head"], "Heading", lang))
        shapes.append(_placeholder(4, "Content Placeholder 3", '<p:ph sz="half" idx="2"/>', b["left_body"], "Text", lang))
        shapes.append(_placeholder(5, "Text Placeholder 4", '<p:ph type="body" sz="quarter" idx="3"/>', b["right_head"], "Heading", lang))
        shapes.append(_placeholder(6, "Content Placeholder 5", '<p:ph sz="quarter" idx="4"/>', b["right_body"], "Text", lang))
    elif key in ("title_only", "numbers"):
        shapes.append(_placeholder(2, "Title 1", '<p:ph type="title"/>', b["title"], "Title", lang, "b"))
    elif key == "picture":
        shapes.append(_placeholder(2, "Title 1", '<p:ph type="title"/>', b["title"], "Title", lang, "b"))
        shapes.append(_placeholder(3, "Picture Placeholder 2", '<p:ph type="pic" idx="1"/>', b["pic"], None, lang))
        shapes.append(_placeholder(4, "Text Placeholder 3", '<p:ph type="body" sz="half" idx="2"/>', b["pic_text"], "Text", lang))
    return (
        XML_DECL + f'<p:sldLayout {xmlns("a", "r", "p")} type="{kind}" preserve="1">'
        f'<p:cSld name="{attr(name)}">{_sp_tree(shapes)}</p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>'
    ).encode("utf-8")


def notes_master_xml(style: Style, slide_w: float, slide_h: float, lang: str) -> bytes:
    nw, nh = NOTES_SIZE
    img_w = nw - 90
    img_h = img_w * slide_h / slide_w
    img = _placeholder(2, "Slide Image Placeholder 1", '<p:ph type="sldImg" idx="2"/>', (45, 54, img_w, img_h), None, lang)
    body = _placeholder(3, "Notes Placeholder 2", '<p:ph type="body" sz="quarter" idx="3"/>', (54, 72 + img_h, nw - 108, nh - 126 - img_h), "Notes", lang)
    return (
        XML_DECL + f'<p:notesMaster {xmlns("a", "r", "p")}><p:cSld>'
        '<p:bg><p:bgPr><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>'
        f"{_sp_tree([img, body])}</p:cSld><p:clrMap {clr_map(False)}/>"
        f'<p:notesStyle>{_level(1, 12, False, color="tx1", factor=1.4)}</p:notesStyle></p:notesMaster>'
    ).encode("utf-8")
