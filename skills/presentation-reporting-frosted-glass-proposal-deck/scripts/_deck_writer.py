"""Local writer: Slide IR -> editable PPTX.

Text boxes, panes, lines and the quote table are written by skilland_pptx as native objects.
Three properties the writer package has no argument for are added to the saved slide XML here,
using only values that arrive in the Slide IR:
  - soft edge on the light orbs            (a:effectLst / a:softEdge)
  - translucent rim on the glass panes     (a:alpha inside the a:ln colour)
  - soft drop shadow under the glass panes (a:effectLst / a:outerShdw)
"""

from __future__ import annotations

import hashlib
from pathlib import Path
import re

from skilland_pptx import Cell, Deck, Fill, Insets, Paragraph, Run, Shape, Stroke, Table, TypeSpec, check
from skilland_pptx.richtext import TextFrame
from skilland_pptx.slide import NO_LINE
from skilland_pptx.styles import Palette, Style, _roles
from skilland_pptx.units import emu

GEOMS = {"rect": "rect", "round": "roundRect", "ellipse": "ellipse"}
ALIGN = {"l": "l", "c": "ctr", "r": "r"}
ANCHOR = {"t": "t", "m": "ctr", "b": "b"}


class DeckWriteError(RuntimeError):
    """The deck cannot be written as planned."""

    def __init__(self, message: str, problems=None):
        super().__init__(message)
        self.problems = problems or []


def _style(ir: dict) -> Style:
    p = ir["palette"]
    latin = ir["meta"]["fonts"]["latin"]
    pal = Palette(
        background=p["bg"][1], surface=p["bg"][1], surface_alt=p["bg"][0], text=p["ink"], muted=p["muted"],
        line=p["rule"], accent=p["accent"], accent2=p["accent2"], accent3=p["orbs"][0], accent4=p["orbs"][1],
        positive=p["accent2"], negative=p["orbs"][0], warning=p["accent"], on_accent=p["onAccent"], title=p["ink"],
        dark=True,
    )
    return Style(key=p["mood"], label=p["mood"], palette=pal, heading_family=latin, body_family=latin,
                 roles=_roles(pal, latin, latin, "present"))


def _paragraphs(el: dict, base: float) -> list:
    if "p" not in el:
        return [Paragraph([Run(str(el.get("s", "")))])]
    out = []
    for item in el["p"]:
        runs = []
        for piece in item["r"]:
            opts = piece[1] if len(piece) > 1 else {}
            runs.append(Run(piece[0], bold=(bool(opts["b"]) if "b" in opts else None), color=opts.get("c"),
                            scale=(float(opts["sz"]) / base if opts.get("sz") else 1.0)))
        out.append(Paragraph(runs, space_before=item.get("sb")))
    return out


def _radius(el: dict) -> dict:
    if not el.get("r"):
        return {}
    return {"adj": int(min(50000, round(float(el["r"]) / max(1.0, min(el["w"], el["h"])) * 100000)))}


def _frame(el: dict, family: str, min_pt: float, name: str, default_colour: str, pad) -> TextFrame:
    size = float(el["sz"])
    spec = TypeSpec(size=size, min_size=max(min_pt, float(el.get("mn", size))), bold=bool(el.get("b")),
                    color=el.get("c", default_colour), family=family, align=ALIGN[el.get("al", "l")],
                    line_factor=float(el.get("lf", 1.25)), step=0.5)
    return TextFrame(_paragraphs(el, size), spec, insets=Insets(*pad), anchor=ANCHOR[el.get("va", "t")], name=name)


def _add_table(deck: Deck, slide, el: dict, family: str, min_pt: float, number: int, problems: list) -> None:
    rule = Stroke(el["rule"], 0.5)
    head_rule = Stroke(el["rule"], 1.0)
    rows, heights = [], []
    for row in el["rows"]:
        cells = []
        for ci, cell in enumerate(row["cells"]):
            frame = _frame(dict(cell, va="m", lf=1.22), family, min_pt, "", el["c"], (6.0, 3.0, 6.0, 3.0))
            layout = frame.fit(el["cols"][ci], row["h"], deck.ctx)
            if not layout.fits:
                problems.append({"slide": number, "name": el["nm"], "field": el.get("src", "")})
            cells.append(Cell(text=frame, fill=Fill(None), borders={"b": head_rule if row.get("head") else rule},
                              anchor="ctr"))
        rows.append(cells)
        heights.append(float(row["h"]))
    deck.add_table(slide, Table(el["x"], el["y"], el["w"], sum(heights), name=el["nm"], col_widths=list(el["cols"]),
                                row_heights=heights, rows=rows, header_rows=1))


def _add(deck: Deck, slide, el: dict, ir: dict, number: int, problems: list, patches: list, assets: dict) -> None:
    kind = el["t"]
    name = el.get("nm", "")
    family = ir["meta"]["fonts"]["latin"]
    min_pt = float(ir["meta"]["minPt"])
    if kind == "bg":
        stops = el["stops"]
        slide.background = Fill(None, gradient=tuple((i / (len(stops) - 1.0), c, 1.0) for i, c in enumerate(stops)),
                                angle=float(el["angle"]))
    elif kind == "orb":
        deck.add_shape(slide, (el["x"], el["y"], el["w"], el["h"]), geom="ellipse", fill=Fill(el["c"], float(el["a"])),
                       name=name, role="decor")
        patches.append((number, name, el))
    elif kind == "pane":
        deck.add_shape(slide, (el["x"], el["y"], el["w"], el["h"]), geom="roundRect", adjust=_radius(el),
                       fill=Fill(el["c"], float(el["a"])), stroke=Stroke(el["rc"], float(el["rw"])), name=name,
                       rotation=float(el.get("rot", 0.0)), role="card")
        patches.append((number, name, el))
    elif kind == "shape":
        deck.add_shape(slide, (el["x"], el["y"], el["w"], el["h"]), geom=GEOMS[el.get("g", "rect")], adjust=_radius(el),
                       fill=Fill(el["c"], float(el.get("a", 1.0))), name=name)
    elif kind == "line":
        deck.add_line(slide, el["x1"], el["y1"], el["x2"], el["y2"], stroke=Stroke(el["c"], float(el.get("sw", 0.75))),
                      name=name)
        if el.get("a") is not None:
            patches.append((number, name, el))
    elif kind == "text":
        frame = _frame(el, family, min_pt, name, ir["palette"]["ink"], (0.0, 0.0, 0.0, 0.0))
        layout = frame.fit(el["w"], el["h"], deck.ctx)
        if not layout.fits:
            problems.append({"slide": number, "name": name or "text", "field": el.get("src", "")})
        slide.add(Shape(el["x"], el["y"], el["w"], el["h"], name=name, text=frame,
                        placeholder=("title", None) if el.get("ph") else None, role="title" if el.get("ph") else ""))
    elif kind == "table":
        _add_table(deck, slide, el, family, min_pt, number, problems)
    elif kind == "pic":
        path = assets.get(el["slot"])
        if path is None:
            raise DeckWriteError("No local file is bound to the picture slot %s." % el["slot"])
        deck.add_picture(slide, (el["x"], el["y"], el["w"], el["h"]), path, descr=el.get("alt") or "Logo", fit="contain",
                         name=name)
    else:
        raise DeckWriteError("Unknown Slide IR element: %s" % kind)


# --------------------------------------------------------------------------- OOXML additions


def _alpha(value: float) -> int:
    return int(round(max(0.0, min(1.0, float(value))) * 100000))


def _patch_shape(xml: str, el: dict) -> str:
    kind = el["t"]
    if kind == "orb":
        effect = '<a:effectLst><a:softEdge rad="%d"/></a:effectLst>' % emu(float(el["soft"]))
        return xml.replace("</p:spPr>", effect + "</p:spPr>", 1)
    if kind == "pane":
        xml, count = re.subn(r'(<a:ln [^>]*><a:solidFill><a:srgbClr val="[0-9A-F]{6}")/>',
                             r'\1><a:alpha val="%d"/></a:srgbClr>' % _alpha(el["ra"]), xml, count=1)
        if count != 1:
            raise DeckWriteError("A glass pane lost its rim while writing.")
        if el.get("sh"):
            blur, dist, colour, alpha = el["sh"]
            effect = ('<a:effectLst><a:outerShdw blurRad="%d" dist="%d" dir="5400000" algn="t" rotWithShape="0">'
                      '<a:srgbClr val="%s"><a:alpha val="%d"/></a:srgbClr></a:outerShdw></a:effectLst>'
                      % (emu(float(blur)), emu(float(dist)), colour, _alpha(alpha)))
            xml = xml.replace("</p:spPr>", effect + "</p:spPr>", 1)
        return xml
    xml, count = re.subn(r'(<a:ln [^>]*><a:solidFill><a:srgbClr val="[0-9A-F]{6}")/>',
                         r'\1><a:alpha val="%d"/></a:srgbClr>' % _alpha(el["a"]), xml, count=1)
    return xml


def _apply_patches(pkg, patches: list) -> dict:
    parts = {p.name: p for p in pkg.parts}
    texts: dict = {}
    counts = {"softEdge": 0, "rimAlpha": 0, "outerShadow": 0, "ruleAlpha": 0}
    for number, name, el in patches:
        part = parts["ppt/slides/slide%d.xml" % number]
        xml = texts.setdefault(number, part.data.decode("utf-8"))
        tag = "p:cxnSp" if el["t"] == "line" else "p:sp"
        nv = "p:nvCxnSpPr" if el["t"] == "line" else "p:nvSpPr"
        found = re.search(r'<%s><%s><p:cNvPr id="\d+" name="%s"/>.*?</%s>' % (tag, nv, re.escape(name), tag), xml, re.S)
        if not found:
            raise DeckWriteError("Slide %d lost the shape %s while writing." % (number, name))
        texts[number] = xml[:found.start()] + _patch_shape(found.group(0), el) + xml[found.end():]
        if el["t"] == "orb":
            counts["softEdge"] += 1
        elif el["t"] == "pane":
            counts["rimAlpha"] += 1
            counts["outerShadow"] += 1 if el.get("sh") else 0
        else:
            counts["ruleAlpha"] += 1
    for number, xml in texts.items():
        parts["ppt/slides/slide%d.xml" % number].data = xml.encode("utf-8")
    return counts


# --------------------------------------------------------------------------- entry


def build_deck(ir: dict, path: Path, assets=None, fonts_dir=None) -> dict:
    meta = ir["meta"]
    deck = Deck(size=meta["aspect"], style=_style(ir), lang=meta["langTag"], title=meta["title"],
                author=meta.get("author") or "Skilland", fonts_dir=fonts_dir, footer="", slide_numbers=False)
    problems: list = []
    patches: list = []
    for number, s in enumerate(ir["slides"], start=1):
        slide = deck.new_slide("title_only", Fill(ir["palette"]["bg"][0]))
        slide.title = s.get("title", "")
        slide.info = {"component": s.get("kind", ""), "no_footer": True}
        for el in s["els"]:
            _add(deck, slide, el, ir, number, problems, patches, assets or {})
        deck.set_notes(slide, s.get("notes") or "")
    if problems:
        raise DeckWriteError("text does not fit", problems)
    shrunk = 0
    smallest = 999.0
    for slide in deck.slides:
        for el in slide.elements:
            frames = [getattr(el, "text", None)]
            if isinstance(el, Table):
                frames = [cell.text for row in el.rows for cell in row]
            for frame in frames:
                if frame is not None and frame.layout is not None:
                    smallest = min(smallest, frame.layout.size)
                    shrunk += 1 if frame.layout.shrunk else 0
    pkg = deck.build_package()
    added = _apply_patches(pkg, patches)
    data = pkg.save(path)
    report = check.check_file(path, fonts_dir=fonts_dir, min_size=float(meta["minPt"]), require_notes=True)
    items = [{"level": i["level"], "code": i["code"], "slide": i.get("slide"), "shape": i.get("shape"),
              "message": i["message"]} for i in report.to_dict().get("items", []) if i["level"] != "info"]
    return {
        "file": path.name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "slides": len(ir["slides"]),
        "ooxmlAdditions": added, "textBoxesShrunk": shrunk, "smallestTextPt": smallest,
        "structureCheck": {"passed": bool(report.passed), "errors": report.errors, "warnings": report.warnings,
                           "items": items[:40]},
    }
