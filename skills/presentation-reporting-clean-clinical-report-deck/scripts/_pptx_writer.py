"""Local writer: turns the Slide IR into an editable PPTX with native charts and speaker notes.

Shapes, text boxes and tables go through skilland_pptx. Each chart element becomes a real
DrawingML chart part linked to an embedded workbook, so the data can be edited in PowerPoint
or LibreOffice. After saving, the file is reopened and every chart value is compared with the IR.
"""

from __future__ import annotations

import hashlib
import io
from pathlib import Path
from xml.etree import ElementTree as ET
import zipfile

from skilland_pptx import Cell, Deck, Fill, Insets, Paragraph, Run, Shape, Stroke, Table, TypeSpec, check
from skilland_pptx.opc import Part, ZIP_DATE
from skilland_pptx.richtext import TextFrame
from skilland_pptx.slide import NO_LINE
from skilland_pptx.styles import Palette, Style, _roles
from skilland_pptx.units import emu
from skilland_pptx.xmlw import NS, XML_DECL, attr

_SCHEMA = "http" + "://schemas.openxmlformats.org/"
C_NS = _SCHEMA + "drawingml/2006/chart"
X_NS = _SCHEMA + "spreadsheetml/2006/main"
PKG_REL_NS = _SCHEMA + "package/2006/relationships"
CT_NS = _SCHEMA + "package/2006/content-types"
DOC_REL = _SCHEMA + "officeDocument/2006/relationships/"
CT_CHART = "application/vnd.openxmlformats-officedocument.drawingml.chart+xml"
CT_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
CT_SHEET_MAIN = CT_XLSX + ".main+xml"
CT_WORKSHEET = "application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"
CT_RELS = "application/vnd.openxmlformats-package.relationships+xml"

FIT_MESSAGES = {
    "en": "Text does not fit its area on slide {n} ({name}). Shorten that text in the brief and run again.",
    "zh": "\u7b2c {n} \u9875\u7684\u6587\u5b57\u653e\u4e0d\u4e0b\uff08{name}\uff09\u3002\u8bf7\u5728\u7b80\u62a5\u4e2d\u7cbe\u7b80\u8be5\u6bb5\u6587\u5b57\u540e\u91cd\u65b0\u8fd0\u884c\u3002",
    "ja": "\u30b9\u30e9\u30a4\u30c9 {n} \u306e\u6587\u5b57\u304c\u67a0\u306b\u53ce\u307e\u308a\u307e\u305b\u3093\uff08{name}\uff09\u3002\u30d6\u30ea\u30fc\u30d5\u306e\u8a72\u5f53\u6587\u3092\u77ed\u304f\u3057\u3066\u518d\u5b9f\u884c\u3057\u3066\u304f\u3060\u3055\u3044\u3002",
    "ko": "{n}\ubc88 \uc2ac\ub77c\uc774\ub4dc\uc758 \uae00\uc774 \uc601\uc5ed\uc5d0 \ub4e4\uc5b4\uac00\uc9c0 \uc54a\uc2b5\ub2c8\ub2e4({name}). \ube0c\ub9ac\ud504\uc5d0\uc11c \ud574\ub2f9 \ubb38\uc7a5\uc744 \uc904\uc778 \ub4a4 \ub2e4\uc2dc \uc2e4\ud589\ud574 \uc8fc\uc138\uc694.",
}


class DeckBuildError(RuntimeError):
    """The deck cannot be written as specified (for example text that cannot fit)."""


def _style(ir: dict) -> Style:
    p = ir["palette"]
    fam = ir["meta"]["fontFamily"]
    pal = Palette(
        background=p["bg"], surface=p["surface"], surface_alt=p["surfaceAlt"], text=p["text"], muted=p["muted"],
        line=p["line"], accent=p["accent"], accent2=p["accentDeep"], accent3=p["highlight"], accent4=p["series2"],
        positive=p["positive"], negative=p["negative"], warning=p["warning"], on_accent="FFFFFF", title=p["text"],
        dark=False,
    )
    return Style(key=ir["meta"]["mood"], label=ir["meta"]["moodLabel"], palette=pal, heading_family=fam,
                 body_family=fam, roles=_roles(pal, fam, fam, "present"))


def _fill(el: dict) -> Fill:
    if el.get("grad"):
        stops = tuple((float(pos), color, 1.0) for pos, color in el["grad"])
        return Fill(None, gradient=stops, angle=float(el.get("angle", 90)))
    if el.get("fill"):
        return Fill(el["fill"], float(el.get("alpha", 1.0)))
    return Fill(None)


def _stroke(el: dict) -> Stroke:
    if not el.get("stroke"):
        return NO_LINE
    return Stroke(el["stroke"], float(el.get("sw", 0.75)))


def _frame(text: str, el: dict, family: str, insets: Insets, anchor: str, name: str) -> TextFrame:
    spec = TypeSpec(
        size=float(el.get("size", 10.0)), min_size=float(el.get("minSize", el.get("size", 10.0))),
        bold=bool(el.get("bold", False)), color=el.get("color", "111111"), family=family,
        align=el.get("align", "l"), line_factor=float(el.get("lf", 1.22)), step=0.5,
        max_lines=1 if el.get("nowrap") else None,
    )
    paras = [Paragraph([Run(line)], align=spec.align) for line in str(text).split("\n")]
    return TextFrame(paras, spec, insets=insets, anchor=anchor, name=name)


def _add(deck: Deck, slide, el: dict, family: str, number: int, problems: list, charts: list) -> None:
    kind = el["t"]
    name = el.get("name", "")
    if kind in ("rect", "ellipse"):
        geom = "ellipse" if kind == "ellipse" else ("roundRect" if el.get("adj") else "rect")
        deck.add_shape(slide, (el["x"], el["y"], el["w"], el["h"]), geom=geom, fill=_fill(el), stroke=_stroke(el),
                       adjust={"adj": el["adj"]} if el.get("adj") and kind == "rect" else {}, name=name)
    elif kind == "line":
        dash = el.get("dash") or "solid"
        deck.add_line(slide, el["x1"], el["y1"], el["x2"], el["y2"],
                      stroke=Stroke(el["color"], float(el.get("sw", 0.75)), dash=dash), name=name)
    elif kind == "text":
        pad = el.get("pad") or [0.0, 0.0, 0.0, 0.0]
        frame = _frame(el["text"], el, family, Insets(*[float(v) for v in pad]), el.get("valign", "t"), name)
        layout = frame.fit(el["w"], el["h"], deck.ctx)
        if not layout.fits:
            problems.append((number, name or "text"))
        ph = el.get("ph")
        slide.add(Shape(
            el["x"], el["y"], el["w"], el["h"], name=name, geom="roundRect" if el.get("adj") else "rect",
            fill=_fill(el), stroke=NO_LINE, text=frame, adjust={"adj": el["adj"]} if el.get("adj") else {},
            placeholder=(ph, None) if ph else None, role="title" if ph else "",
        ))
    elif kind == "table":
        rule = Stroke(el["rule"], 0.75)
        head_rule = Stroke(el["headRule"], 1.25)
        rows = []
        for r_i, row in enumerate(el["rows"]):
            cells = []
            for c_i, spec in enumerate(row):
                frame = _frame(spec["text"], dict(spec, minSize=8.0, lf=1.18), family, Insets(8.0, 2.0, 8.0, 2.0),
                               "ctr", "%s r%dc%d" % (name, r_i + 1, c_i + 1))
                layout = frame.fit(el["colWidths"][c_i], el["rowHeights"][r_i], deck.ctx)
                if not layout.fits:
                    problems.append((number, frame.name))
                cells.append(Cell(text=frame, fill=Fill(spec["fill"]) if spec.get("fill") else Fill(None),
                                  borders={"b": head_rule if r_i == 0 else rule}, anchor="ctr"))
            rows.append(cells)
        deck.add_table(slide, Table(el["x"], el["y"], el["w"], el["h"], name=name,
                                    col_widths=[float(v) for v in el["colWidths"]],
                                    row_heights=[float(v) for v in el["rowHeights"]], rows=rows, header_rows=1))
    elif kind == "chart":
        charts.append((number, el))
    else:
        raise DeckBuildError("Unknown Slide IR element: %s" % kind)


# --------------------------------------------------------------------------- native charts


def _col(index: int) -> str:
    out = ""
    n = index
    while n > 0:
        n, rem = divmod(n - 1, 26)
        out = chr(65 + rem) + out
    return out


def _zip(entries: list) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, data in entries:
            info = zipfile.ZipInfo(name, date_time=ZIP_DATE)
            info.create_system = 0
            info.external_attr = 0
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, data, compresslevel=6)
    return buf.getvalue()


def workbook_bytes(chart: dict) -> bytes:
    """A small workbook: categories in column A, one series per column from B."""
    cats, series = chart["categories"], chart["series"]
    rows = ['<row r="1"><c r="A1" t="inlineStr"><is><t></t></is></c>' + "".join(
        '<c r="%s1" t="inlineStr"><is><t>%s</t></is></c>' % (_col(i + 2), attr(s["name"])) for i, s in enumerate(series)
    ) + "</row>"]
    for r, cat in enumerate(cats, start=2):
        cells = '<c r="A%d" t="inlineStr"><is><t>%s</t></is></c>' % (r, attr(cat))
        cells += "".join('<c r="%s%d"><v>%s</v></c>' % (_col(i + 2), r, s["values"][r - 2]) for i, s in enumerate(series))
        rows.append('<row r="%d">%s</row>' % (r, cells))
    last = "%s%d" % (_col(len(series) + 1), len(cats) + 1)
    sheet = (XML_DECL + '<worksheet xmlns="%s"><dimension ref="A1:%s"/><sheetData>%s</sheetData></worksheet>'
             % (X_NS, last, "".join(rows)))
    workbook = (XML_DECL + '<workbook xmlns="%s" xmlns:r="%s"><sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/>'
                '</sheets></workbook>' % (X_NS, NS["r"]))
    wb_rels = (XML_DECL + '<Relationships xmlns="%s"><Relationship Id="rId1" Type="%sworksheet" '
               'Target="worksheets/sheet1.xml"/></Relationships>' % (PKG_REL_NS, DOC_REL))
    root_rels = (XML_DECL + '<Relationships xmlns="%s"><Relationship Id="rId1" Type="%sofficeDocument" '
                 'Target="xl/workbook.xml"/></Relationships>' % (PKG_REL_NS, DOC_REL))
    types = (XML_DECL + '<Types xmlns="%s"><Default Extension="rels" ContentType="%s"/>'
             '<Default Extension="xml" ContentType="application/xml"/>'
             '<Override PartName="/xl/workbook.xml" ContentType="%s"/>'
             '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="%s"/></Types>'
             % (CT_NS, CT_RELS, CT_SHEET_MAIN, CT_WORKSHEET))
    return _zip([
        ("[Content_Types].xml", types.encode("utf-8")), ("_rels/.rels", root_rels.encode("utf-8")),
        ("xl/workbook.xml", workbook.encode("utf-8")), ("xl/_rels/workbook.xml.rels", wb_rels.encode("utf-8")),
        ("xl/worksheets/sheet1.xml", sheet.encode("utf-8")),
    ])


def _tx(size: float, color: str, latin: str, ea: str, lang: str, bold: bool = False) -> str:
    return (
        '<c:txPr><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr sz="%d" b="%d"><a:solidFill><a:srgbClr val="%s"/>'
        '</a:solidFill><a:latin typeface="%s"/><a:ea typeface="%s"/><a:cs typeface="%s"/></a:defRPr></a:pPr>'
        '<a:endParaRPr lang="%s"/></a:p></c:txPr>'
        % (int(round(size * 100)), 1 if bold else 0, color, attr(latin), attr(ea), attr(latin), attr(lang))
    )


def _line_props(color: str, width: float, dash: str = "") -> str:
    d = '<a:prstDash val="%s"/>' % dash if dash else ""
    return '<a:ln w="%d" cap="rnd"><a:solidFill><a:srgbClr val="%s"/></a:solidFill>%s<a:round/></a:ln>' % (emu(width), color, d)


def chart_xml(chart: dict, meta: dict) -> str:
    kind = chart["chartType"]
    cats, series, col = chart["categories"], chart["series"], chart["colors"]
    latin, ea, lang = meta["fontFamily"], meta["eaFont"], meta["langTag"]
    fmt = attr(chart["numFmt"])
    n = len(cats)
    cat_xml = (
        "<c:cat><c:strRef><c:f>Sheet1!$A$2:$A$%d</c:f><c:strCache><c:ptCount val=\"%d\"/>%s</c:strCache></c:strRef></c:cat>"
        % (n + 1, n, "".join('<c:pt idx="%d"><c:v>%s</c:v></c:pt>' % (i, attr(c)) for i, c in enumerate(cats)))
    )
    sers = []
    for i, s in enumerate(series):
        letter = _col(i + 2)
        tx = ('<c:tx><c:strRef><c:f>Sheet1!$%s$1</c:f><c:strCache><c:ptCount val="1"/><c:pt idx="0"><c:v>%s</c:v></c:pt>'
              "</c:strCache></c:strRef></c:tx>" % (letter, attr(s["name"])))
        val = (
            '<c:val><c:numRef><c:f>Sheet1!$%s$2:$%s$%d</c:f><c:numCache><c:formatCode>%s</c:formatCode>'
            '<c:ptCount val="%d"/>%s</c:numCache></c:numRef></c:val>'
            % (letter, letter, n + 1, fmt, n,
               "".join('<c:pt idx="%d"><c:v>%s</c:v></c:pt>' % (j, v) for j, v in enumerate(s["values"])))
        )
        labels = ""
        if chart.get("labels") and i == 0:
            pos = "t" if kind == "line" else "outEnd"
            labels = (
                '<c:dLbls><c:numFmt formatCode="%s" sourceLinked="0"/><c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>%s'
                '<c:dLblPos val="%s"/><c:showLegendKey val="0"/><c:showVal val="1"/><c:showCatName val="0"/>'
                '<c:showSerName val="0"/><c:showPercent val="0"/><c:showBubbleSize val="0"/></c:dLbls>'
                % (fmt, _tx(9, col["text"], latin, ea, lang, bold=True), pos)
            )
        head = '<c:idx val="%d"/><c:order val="%d"/>%s' % (i, i, tx)
        if kind == "line":
            sp = "<c:spPr>%s</c:spPr>" % _line_props(s["color"], 2.25 if i == 0 else 1.25, "" if i == 0 else "dash")
            marker = (
                '<c:marker><c:symbol val="circle"/><c:size val="%d"/><c:spPr><a:solidFill><a:srgbClr val="%s"/></a:solidFill>'
                "%s</c:spPr></c:marker>" % (6 if i == 0 else 4, col["bg"] if i == 0 else s["color"], _line_props(s["color"], 1.5))
            ) if i == 0 else '<c:marker><c:symbol val="none"/></c:marker>'
            sers.append("<c:ser>%s%s%s%s%s%s<c:smooth val=\"0\"/></c:ser>" % (head, sp, marker, labels, cat_xml, val))
        else:
            sp = '<c:spPr><a:solidFill><a:srgbClr val="%s"/></a:solidFill><a:ln><a:noFill/></a:ln></c:spPr>' % s["color"]
            sers.append('<c:ser>%s%s<c:invertIfNegative val="0"/>%s%s%s</c:ser>' % (head, sp, labels, cat_xml, val))
    ax = '<c:axId val="2071"/><c:axId val="2072"/>'
    if kind == "line":
        plot = ('<c:lineChart><c:grouping val="standard"/><c:varyColors val="0"/>%s<c:marker val="1"/>%s</c:lineChart>'
                % ("".join(sers), ax))
    else:
        plot = (
            '<c:barChart><c:barDir val="%s"/><c:grouping val="clustered"/><c:varyColors val="0"/>%s'
            '<c:gapWidth val="%d"/><c:overlap val="-8"/>%s</c:barChart>'
            % ("bar" if kind == "bar" else "col", "".join(sers), 70 if len(series) > 1 else 110, ax)
        )
    horizontal = kind == "bar"
    cat_ax = (
        '<c:catAx><c:axId val="2071"/><c:scaling><c:orientation val="%s"/></c:scaling><c:delete val="0"/>'
        '<c:axPos val="%s"/><c:numFmt formatCode="General" sourceLinked="0"/><c:majorTickMark val="none"/>'
        '<c:minorTickMark val="none"/><c:tickLblPos val="low"/><c:spPr>%s</c:spPr>%s<c:crossAx val="2072"/>'
        '<c:crosses val="autoZero"/><c:auto val="1"/><c:lblAlgn val="ctr"/><c:lblOffset val="100"/><c:noMultiLvlLbl val="0"/></c:catAx>'
        % ("maxMin" if horizontal else "minMax", "l" if horizontal else "b", _line_props(col["axis"], 0.75),
           _tx(9, col["muted"], latin, ea, lang))
    )
    val_ax = (
        '<c:valAx><c:axId val="2072"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:delete val="0"/>'
        '<c:axPos val="%s"/><c:majorGridlines><c:spPr>%s</c:spPr></c:majorGridlines>'
        '<c:numFmt formatCode="%s" sourceLinked="0"/><c:majorTickMark val="none"/><c:minorTickMark val="none"/>'
        '<c:tickLblPos val="nextTo"/><c:spPr><a:ln><a:noFill/></a:ln></c:spPr>%s<c:crossAx val="2071"/>'
        '<c:crosses val="%s"/><c:crossBetween val="between"/></c:valAx>'
        % ("b" if horizontal else "l", _line_props(col["grid"], 0.6), fmt, _tx(9, col["muted"], latin, ea, lang),
           "max" if horizontal else "autoZero")
    )
    legend = ""
    if chart.get("legend"):
        legend = ('<c:legend><c:legendPos val="t"/><c:overlay val="0"/><c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>%s</c:legend>'
                  % _tx(9.5, col["text"], latin, ea, lang))
    blank = "<c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>"
    return (
        XML_DECL + '<c:chartSpace xmlns:c="%s" xmlns:a="%s" xmlns:r="%s"><c:date1904 val="0"/><c:lang val="%s"/>'
        '<c:roundedCorners val="0"/><c:chart><c:autoTitleDeleted val="1"/><c:plotArea><c:layout/>%s%s%s%s</c:plotArea>%s'
        '<c:plotVisOnly val="1"/><c:dispBlanksAs val="gap"/></c:chart>%s%s'
        '<c:externalData r:id="rId1"><c:autoUpdate val="0"/></c:externalData></c:chartSpace>'
        % (C_NS, NS["a"], NS["r"], attr(lang), plot, cat_ax, val_ax, blank, legend, blank,
           _tx(9, col["muted"], latin, ea, lang))
    )


def _frame_xml(shape_id: int, name: str, rid: str, el: dict) -> str:
    return (
        '<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="%d" name="%s" descr="%s"/><p:cNvGraphicFramePr/><p:nvPr/>'
        '</p:nvGraphicFramePr><p:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></p:xfrm><a:graphic>'
        '<a:graphicData uri="%s"><c:chart xmlns:c="%s" xmlns:r="%s" r:id="%s"/></a:graphicData></a:graphic></p:graphicFrame>'
        % (shape_id, attr(name), attr(name), emu(el["x"]), emu(el["y"]), emu(el["w"]), emu(el["h"]), C_NS, C_NS,
           NS["r"], rid)
    )


def _inject_charts(pkg, charts: list, meta: dict) -> None:
    if not charts:
        return
    pkg.defaults.setdefault("xlsx", CT_XLSX)
    by_name = {p.name: p for p in pkg.parts}
    for index, (number, el) in enumerate(charts, start=1):
        book = pkg.add(Part("ppt/embeddings/Microsoft_Excel_Sheet%d.xlsx" % index, None, workbook_bytes(el)))
        part = pkg.add(Part("ppt/charts/chart%d.xml" % index, CT_CHART, chart_xml(el, meta).encode("utf-8")))
        part.add_rel(DOC_REL + "package", "../embeddings/" + book.name.rsplit("/", 1)[1])
        slide = by_name["ppt/slides/slide%d.xml" % number]
        rid = slide.add_rel(DOC_REL + "chart", "../charts/chart%d.xml" % index)
        xml = slide.data.decode("utf-8")
        marker = "</p:spTree>"
        if xml.count(marker) != 1:
            raise DeckBuildError("Slide %d has an unexpected shape tree." % number)
        slide.data = xml.replace(marker, _frame_xml(9000 + index, el.get("name") or "Chart", rid, el) + marker).encode("utf-8")


def verify_charts(pptx_path: Path, charts: list) -> dict:
    """Reopen the saved file: chart cache and embedded workbook must both equal the IR, value by value."""
    c = "{" + C_NS + "}"
    x = "{" + X_NS + "}"
    checked = matched = 0
    rows = []
    with zipfile.ZipFile(pptx_path) as zf:
        for index, (number, el) in enumerate(charts, start=1):
            root = ET.fromstring(zf.read("ppt/charts/chart%d.xml" % index))
            with zipfile.ZipFile(io.BytesIO(zf.read("ppt/embeddings/Microsoft_Excel_Sheet%d.xlsx" % index))) as book:
                sheet = ET.fromstring(book.read("xl/worksheets/sheet1.xml"))
            cells = {}
            for cell in sheet.iter(x + "c"):
                v = cell.find(x + "v")
                t = cell.find(x + "is/" + x + "t")
                cells[cell.attrib["r"]] = v.text if v is not None else ((t.text or "") if t is not None else "")
            sers = root.findall(".//" + c + "ser")
            ok_chart = len(sers) == len(el["series"])
            for j, cat in enumerate(el["categories"]):
                checked += 1
                good = cells.get("A%d" % (j + 2)) == cat
                matched += good
                ok_chart = ok_chart and good
            for i, s in enumerate(el["series"]):
                cache = [pt.find(c + "v").text for pt in sers[i].findall(c + "val/" + c + "numRef/" + c + "numCache/" + c + "pt")] if i < len(sers) else []
                for j, value in enumerate(s["values"]):
                    checked += 1
                    good = (j < len(cache) and cache[j] == value and cells.get("%s%d" % (_col(i + 2), j + 2)) == value)
                    matched += good
                    ok_chart = ok_chart and good
            rows.append({"id": el["id"], "slide": number, "type": el["chartType"], "series": len(el["series"]),
                         "points": len(el["categories"]), "editableWorkbook": True, "match": bool(ok_chart)})
    return {"charts": rows, "valuesChecked": checked, "valuesMatched": matched, "allMatch": checked == matched}


def build_deck(ir: dict, out_dir: Path, file_stem: str = "report-deck") -> dict:
    meta = ir["meta"]
    lang = meta["lang"]
    deck = Deck(size=meta["aspect"], style=_style(ir), lang=meta["langTag"], title=meta["title"],
                author=meta.get("author") or "Skilland", footer="", slide_numbers=False)
    family = meta["fontFamily"]
    problems: list = []
    charts: list = []
    for number, s in enumerate(ir["slides"], start=1):
        slide = deck.new_slide(s.get("layout", "title_only"), Fill(s["bg"]) if s.get("bg") else None)
        slide.title = s.get("title", "")
        slide.info = {"component": "clean-clinical-report", "no_footer": True}
        for el in s["elements"]:
            _add(deck, slide, el, family, number, problems, charts)
        if s.get("notes"):
            deck.set_notes(slide, s["notes"])
    if problems:
        n, name = problems[0]
        raise DeckBuildError((FIT_MESSAGES.get(lang) or FIT_MESSAGES["en"]).format(n=n, name=name))

    pkg = deck.build_package()
    _inject_charts(pkg, charts, meta)
    path = out_dir / (file_stem + ".pptx")
    data = pkg.save(path)
    report = check.check_file(path, min_size=8.0, require_notes=True)
    chart_report = verify_charts(path, charts)

    lines = ["# %s \u2014 %s" % (meta["title"], meta["notesTitle"]), ""]
    for number, (s, note) in enumerate(zip(ir["slides"], ir["speakerNotes"]), start=1):
        lines += ["## %02d \u00b7 %s" % (number, s.get("title") or ""), "", note, ""]
    notes_path = out_dir / "speaker-notes.md"
    notes_path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return {
        "pptx": path.name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
        "slideCount": len(ir["slides"]), "speakerNotes": notes_path.name,
        "notesSynchronized": len(ir["speakerNotes"]) == len(ir["slides"]),
        "structureCheck": {"passed": bool(report.passed), "errors": report.errors, "warnings": report.warnings},
        "charts": chart_report, "_report": report,
    }
