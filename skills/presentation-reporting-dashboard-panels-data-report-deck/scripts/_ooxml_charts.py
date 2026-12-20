"""Pure Python stdlib native OOXML chart + embedded XLSX writer and parity verifier
for Dashboard Panels Data Report Deck (PPT-155).

Supports native editable DrawingML charts:
- line (multi-series trend line with markers)
- column (clustered vertical column)
- stacked_column (stacked composition column)
- bar (clustered horizontal bar)
- stacked_bar (stacked / dual-polarity positive-negative variance horizontal bar)

Every chart links via c:externalData to a real editable SpreadsheetML workbook
(ppt/embeddings/chart_data_N.xlsx) and verifies 100% cell parity on reopen.
"""

from __future__ import annotations

import io
import json
import math
from pathlib import Path
from xml.etree import ElementTree as ET
import zipfile

from skilland_pptx.opc import ZIP_DATE, file_content_digest
from skilland_pptx.units import emu
from skilland_pptx.xmlw import XML_DECL, attr

SKILL_DIR = Path(__file__).resolve().parents[1]
OOXML_CHARTS_PATH = SKILL_DIR / "assets" / "ooxml_charts.json"
_OOXML = json.loads(OOXML_CHARTS_PATH.read_text(encoding="utf-8"))
NS = _OOXML["namespaces"]
GD = _OOXML["graphic_data"]
REL = _OOXML["relationships"]
CT = _OOXML["content_types"]


def col_letter(col_idx_1based: int) -> str:
    n = col_idx_1based
    chars: list[str] = []
    while n > 0:
        n, rem = divmod(n - 1, 26)
        chars.append(chr(ord("A") + rem))
    return "".join(reversed(chars))


def _num_str(val: float) -> str:
    if abs(val) < 1e-12:
        return "0"
    if abs(val - round(val)) < 1e-9:
        return str(int(round(val)))
    return f"{val:.6f}".rstrip("0").rstrip(".")


def build_chart_xlsx(chart_ir: dict) -> bytes:
    """Build a valid, deterministic SpreadsheetML .xlsx workbook matching the chart series."""
    categories = chart_ir["categories"]
    series_list = chart_ir["series"]
    num_rows = len(categories) + 1
    num_cols = len(series_list) + 1
    last_ref = f"{col_letter(num_cols)}{num_rows}"

    row_xmls: list[str] = []
    hdr_cells = [f'<c r="A1" t="inlineStr"><is><t>{attr("Category")}</t></is></c>']
    for s_idx, ser in enumerate(series_list, start=2):
        ref = f"{col_letter(s_idx)}1"
        hdr_cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{attr(ser["name"])}</t></is></c>')
    row_xmls.append(f'<row r="1">{"".join(hdr_cells)}</row>')

    for r_idx, cat in enumerate(categories, start=2):
        cells = [f'<c r="A{r_idx}" t="inlineStr"><is><t>{attr(cat)}</t></is></c>']
        for s_idx, ser in enumerate(series_list, start=2):
            ref = f"{col_letter(s_idx)}{r_idx}"
            val = float(ser["values"][r_idx - 2])
            cells.append(f'<c r="{ref}"><v>{_num_str(val)}</v></c>')
        row_xmls.append(f'<row r="{r_idx}">{"".join(cells)}</row>')

    sheet_xml = (
        XML_DECL
        + f'<worksheet xmlns="{NS["xl"]}">'
        + f'<dimension ref="A1:{last_ref}"/>'
        + '<sheetViews><sheetView tabSelected="1" workbookViewId="0"/></sheetViews>'
        + '<sheetFormatPr defaultRowHeight="15"/>'
        + f'<sheetData>{"".join(row_xmls)}</sheetData>'
        + "</worksheet>"
    ).encode("utf-8")

    workbook_xml = (
        XML_DECL
        + f'<workbook xmlns="{NS["xl"]}" xmlns:r="{NS["r"]}">'
        + '<sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets>'
        + "</workbook>"
    ).encode("utf-8")

    wb_rels = (
        XML_DECL
        + f'<Relationships xmlns="{NS["pr"]}">'
        + f'<Relationship Id="rId1" Type="{REL["worksheet"]}" Target="worksheets/sheet1.xml"/>'
        + f'<Relationship Id="rId2" Type="{REL["styles"]}" Target="styles.xml"/>'
        + "</Relationships>"
    ).encode("utf-8")

    root_rels = (
        XML_DECL
        + f'<Relationships xmlns="{NS["pr"]}">'
        + f'<Relationship Id="rId1" Type="{REL["officeDocument"]}" Target="xl/workbook.xml"/>'
        + "</Relationships>"
    ).encode("utf-8")

    styles_xml = (
        XML_DECL
        + f'<styleSheet xmlns="{NS["xl"]}">'
        + '<fonts count="1"><font><sz val="11"/><name val="Noto Sans"/></font></fonts>'
        + '<fills count="2"><fill><patternFill patternType="none"/></fill>'
        + '<fill><patternFill patternType="gray125"/></fill></fills>'
        + '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
        + '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        + '<cellXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/></cellXfs>'
        + '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>'
        + "</styleSheet>"
    ).encode("utf-8")

    ct_xml = (
        XML_DECL
        + f'<Types xmlns="{NS["ct"]}">'
        + f'<Default Extension="rels" ContentType="{CT["rels"]}"/>'
        + f'<Default Extension="xml" ContentType="{CT["xml"]}"/>'
        + f'<Override PartName="/xl/workbook.xml" ContentType="{CT["workbook"]}"/>'
        + f'<Override PartName="/xl/worksheets/sheet1.xml" ContentType="{CT["worksheet"]}"/>'
        + f'<Override PartName="/xl/styles.xml" ContentType="{CT["styles"]}"/>'
        + "</Types>"
    ).encode("utf-8")

    entries = [
        ("[Content_Types].xml", ct_xml),
        ("_rels/.rels", root_rels),
        ("xl/workbook.xml", workbook_xml),
        ("xl/_rels/workbook.xml.rels", wb_rels),
        ("xl/styles.xml", styles_xml),
        ("xl/worksheets/sheet1.xml", sheet_xml),
    ]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, data in entries:
            info = zipfile.ZipInfo(name, date_time=ZIP_DATE)
            info.create_system = 0
            info.external_attr = 0
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, data, compresslevel=6)
    return buf.getvalue()


def _tx_pr(size_pt: float, color: str, font_family: str, ea_font: str, bold: bool = False) -> str:
    sz = int(round(size_pt * 100))
    b = "1" if bold else "0"
    return (
        "<c:txPr><a:bodyPr/><a:lstStyle/><a:p><a:pPr>"
        f'<a:defRPr sz="{sz}" b="{b}"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
        f'<a:latin typeface="{attr(font_family)}"/><a:ea typeface="{attr(ea_font)}"/>'
        f'<a:cs typeface="{attr(font_family)}"/></a:defRPr>'
        "</a:pPr><a:endParaRPr lang=\"en-US\"/></a:p></c:txPr>"
    )


def build_chart_xml(chart_ir: dict, lang_tag: str = "en-US") -> str:
    """Build valid ECMA-376 DrawingML chart XML linked to embedded Sheet1 workbook."""
    ctype = chart_ir["chartType"]
    cats = chart_ir["categories"]
    series_list = chart_ir["series"]
    num_fmt = chart_ir.get("numFmt") or "0.0"
    text_col = chart_ir.get("textColor", "0D1B2A")
    muted_col = chart_ir.get("mutedColor", "5A7184")
    grid_col = chart_ir.get("gridColor", "D9E2EC")
    bg_col = chart_ir.get("bgColor", "FFFFFF")
    font_fam = chart_ir.get("fontFamily", "Noto Sans")
    ea_font = "Noto Sans SC" if lang_tag.startswith("zh") else font_fam
    n_cats = len(cats)

    cat_pts = "".join(f'<c:pt idx="{i}"><c:v>{attr(c)}</c:v></c:pt>' for i, c in enumerate(cats))
    cat_xml = (
        f'<c:cat><c:strRef><c:f>Sheet1!$A$2:$A${n_cats + 1}</c:f>'
        f'<c:strCache><c:ptCount val="{n_cats}"/>{cat_pts}</c:strCache></c:strRef></c:cat>'
    )

    is_stacked = ctype in ("stacked_column", "stacked_bar")
    if ctype in ("column", "bar"):
        dlbl_pos = '<c:dLblPos val="outEnd"/>'
        dlbl_col = text_col
    elif is_stacked:
        dlbl_pos = '<c:dLblPos val="ctr"/>'
        dlbl_col = "FFFFFF"
    else:
        dlbl_pos = '<c:dLblPos val="t"/>'
        dlbl_col = text_col

    dlbls_xml = ""
    if chart_ir.get("showDataLabels", True):
        dlbls_xml = (
            "<c:dLbls>"
            f'<c:numFmt formatCode="{attr(num_fmt)}" sourceLinked="0"/>'
            + _tx_pr(8.2, dlbl_col, font_fam, ea_font, bold=True)
            + dlbl_pos
            + '<c:showLegendKey val="0"/><c:showVal val="1"/><c:showCatName val="0"/>'
            + '<c:showSerName val="0"/><c:showPercent val="0"/><c:showBubbleSize val="0"/>'
            + "</c:dLbls>"
        )

    ser_xmls: list[str] = []
    for idx, ser in enumerate(series_list):
        col_let = col_letter(idx + 2)
        color = ser["color"]
        vals = ser["values"]
        val_pts = "".join(f'<c:pt idx="{i}"><c:v>{_num_str(float(v))}</c:v></c:pt>' for i, v in enumerate(vals))
        val_xml = (
            f'<c:val><c:numRef><c:f>Sheet1!${col_let}$2:${col_let}${n_cats + 1}</c:f>'
            f'<c:numCache><c:formatCode>{attr(num_fmt)}</c:formatCode>'
            f'<c:ptCount val="{len(vals)}"/>{val_pts}</c:numCache></c:numRef></c:val>'
        )
        tx_xml = (
            f'<c:tx><c:strRef><c:f>Sheet1!${col_let}$1</c:f>'
            f'<c:strCache><c:ptCount val="1"/><c:pt idx="0"><c:v>{attr(ser["name"])}</c:v></c:pt></c:strCache></c:strRef></c:tx>'
        )
        # Per-series data labels: hide zero-value labels cleanly on stacked charts
        ser_dlbls = dlbls_xml
        if dlbls_xml and is_stacked:
            zero_dels = "".join(
                f'<c:dLbl><c:idx val="{i}"/><c:delete val="1"/></c:dLbl>'
                for i, v in enumerate(vals)
                if abs(float(v)) < 1e-9
            )
            if zero_dels:
                ser_dlbls = dlbls_xml.replace("<c:dLbls>", "<c:dLbls>" + zero_dels, 1)
        if ctype == "line":
            sp_pr = f'<c:spPr><a:ln w="{emu(2.5)}" cap="rnd"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill><a:round/></a:ln></c:spPr>'
            marker = (
                f'<c:marker><c:symbol val="circle"/><c:size val="6"/>'
                f'<c:spPr><a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
                f'<a:ln w="{emu(1.3)}"><a:solidFill><a:srgbClr val="{bg_col}"/></a:solidFill></a:ln></c:spPr></c:marker>'
            )
            ser_xmls.append(
                f'<c:ser><c:idx val="{idx}"/><c:order val="{idx}"/>{tx_xml}{sp_pr}{marker}{ser_dlbls}{cat_xml}{val_xml}<c:smooth val="0"/></c:ser>'
            )
        else:
            sp_pr = f'<c:spPr><a:solidFill><a:srgbClr val="{color}"/></a:solidFill><a:ln><a:noFill/></a:ln></c:spPr>'
            ser_xmls.append(
                f'<c:ser><c:idx val="{idx}"/><c:order val="{idx}"/>{tx_xml}{sp_pr}<c:invertIfNegative val="0"/>{ser_dlbls}{cat_xml}{val_xml}</c:ser>'
            )

    cat_ax_id = "1001"
    val_ax_id = "1002"
    if ctype == "column":
        chart_body = (
            '<c:barChart><c:barDir val="col"/><c:grouping val="clustered"/><c:varyColors val="0"/>'
            + "".join(ser_xmls)
            + '<c:gapWidth val="80"/><c:overlap val="-15"/>'
            + f'<c:axId val="{cat_ax_id}"/><c:axId val="{val_ax_id}"/></c:barChart>'
        )
        cat_pos, val_pos, is_horiz = "b", "l", False
    elif ctype == "stacked_column":
        chart_body = (
            '<c:barChart><c:barDir val="col"/><c:grouping val="stacked"/><c:varyColors val="0"/>'
            + "".join(ser_xmls)
            + '<c:gapWidth val="75"/><c:overlap val="100"/>'
            + f'<c:axId val="{cat_ax_id}"/><c:axId val="{val_ax_id}"/></c:barChart>'
        )
        cat_pos, val_pos, is_horiz = "b", "l", False
    elif ctype == "bar":
        chart_body = (
            '<c:barChart><c:barDir val="bar"/><c:grouping val="clustered"/><c:varyColors val="0"/>'
            + "".join(ser_xmls)
            + '<c:gapWidth val="70"/><c:overlap val="-15"/>'
            + f'<c:axId val="{cat_ax_id}"/><c:axId val="{val_ax_id}"/></c:barChart>'
        )
        cat_pos, val_pos, is_horiz = "l", "b", True
    elif ctype == "stacked_bar":
        chart_body = (
            '<c:barChart><c:barDir val="bar"/><c:grouping val="stacked"/><c:varyColors val="0"/>'
            + "".join(ser_xmls)
            + '<c:gapWidth val="60"/><c:overlap val="100"/>'
            + f'<c:axId val="{cat_ax_id}"/><c:axId val="{val_ax_id}"/></c:barChart>'
        )
        cat_pos, val_pos, is_horiz = "l", "b", True
    else:
        chart_body = (
            '<c:lineChart><c:grouping val="standard"/><c:varyColors val="0"/>'
            + "".join(ser_xmls)
            + '<c:marker val="1"/><c:smooth val="0"/>'
            + f'<c:axId val="{cat_ax_id}"/><c:axId val="{val_ax_id}"/></c:lineChart>'
        )
        cat_pos, val_pos, is_horiz = "b", "l", False

    scale_parts = ['<c:orientation val="minMax"/>']
    if chart_ir.get("yMin") is not None:
        scale_parts.append(f'<c:min val="{_num_str(float(chart_ir["yMin"]))}"/>')
    if chart_ir.get("yMax") is not None:
        scale_parts.append(f'<c:max val="{_num_str(float(chart_ir["yMax"]))}"/>')
    val_scaling = f"<c:scaling>{''.join(scale_parts)}</c:scaling>"

    cat_orient = "maxMin" if is_horiz else "minMax"
    tick_lbl_pos = "low" if ctype == "stacked_bar" else "nextTo"
    cat_ax = (
        f'<c:catAx><c:axId val="{cat_ax_id}"/><c:scaling><c:orientation val="{cat_orient}"/></c:scaling>'
        f'<c:delete val="0"/><c:axPos val="{cat_pos}"/>'
        f'<c:majorTickMark val="none"/><c:minorTickMark val="none"/><c:tickLblPos val="{tick_lbl_pos}"/>'
        f'<c:spPr><a:ln w="{emu(0.75)}"><a:solidFill><a:srgbClr val="{grid_col}"/></a:solidFill></a:ln></c:spPr>'
        + _tx_pr(8.8, text_col, font_fam, ea_font, bold=False)
        + f'<c:crossAx val="{val_ax_id}"/><c:crosses val="autoZero"/><c:auto val="1"/><c:lblAlgn val="ctr"/><c:lblOffset val="100"/></c:catAx>'
    )
    ax_num_fmt = "0.0" if '""' in num_fmt else num_fmt
    val_ax = (
        f'<c:valAx><c:axId val="{val_ax_id}"/>{val_scaling}'
        f'<c:delete val="0"/><c:axPos val="{val_pos}"/>'
        f'<c:majorGridlines><c:spPr><a:ln w="{emu(0.6)}"><a:solidFill><a:srgbClr val="{grid_col}"/></a:solidFill><a:prstDash val="dash"/></a:ln></c:spPr></c:majorGridlines>'
        f'<c:numFmt formatCode="{attr(ax_num_fmt)}" sourceLinked="0"/>'
        '<c:majorTickMark val="none"/><c:minorTickMark val="none"/><c:tickLblPos val="nextTo"/>'
        '<c:spPr><a:ln><a:noFill/></a:ln></c:spPr>'
        + _tx_pr(8.2, muted_col, font_fam, ea_font, bold=False)
        + f'<c:crossAx val="{cat_ax_id}"/><c:crosses val="autoZero"/><c:crossBetween val="between"/></c:valAx>'
    )

    legend_xml = ""
    if chart_ir.get("showLegend", False):
        legend_xml = (
            '<c:legend><c:legendPos val="t"/><c:overlay val="0"/>'
            '<c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>'
            + _tx_pr(8.8, text_col, font_fam, ea_font, bold=True)
            + "</c:legend>"
        )

    return (
        XML_DECL
        + f'<c:chartSpace xmlns:c="{NS["c"]}" xmlns:a="{NS["a"]}" xmlns:r="{NS["r"]}">'
        + '<c:date1904 val="0"/><c:lang val="' + attr(lang_tag) + '"/><c:roundedCorners val="0"/>'
        + '<c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>'
        + "<c:chart>"
        + '<c:autoTitleDeleted val="1"/>'
        + '<c:plotArea><c:layout/>'
        + chart_body + cat_ax + val_ax
        + '<c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>'
        + "</c:plotArea>"
        + legend_xml
        + '<c:plotVisOnly val="1"/><c:dispBlanksAs val="gap"/><c:showDLblsOverMax val="0"/>'
        + "</c:chart>"
        + '<c:externalData r:id="rId1"><c:autoUpdate val="0"/></c:externalData>'
        + "</c:chartSpace>"
    )


def _graphic_frame_xml(shape_id: int, name: str, rel_id: str, box: list[float]) -> str:
    x, y, w, h = box
    return (
        "<p:graphicFrame>"
        "<p:nvGraphicFramePr>"
        f'<p:cNvPr id="{shape_id}" name="{attr(name)}"/>'
        "<p:cNvGraphicFramePr/>"
        "<p:nvPr/>"
        "</p:nvGraphicFramePr>"
        f'<p:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></p:xfrm>'
        "<a:graphic>"
        f'<a:graphicData uri="{GD["chart"]}">'
        f'<c:chart xmlns:c="{NS["c"]}" xmlns:r="{NS["r"]}" r:id="{rel_id}"/>'
        "</a:graphicData>"
        "</a:graphic>"
        "</p:graphicFrame>"
    )


def _next_shape_id(slide_xml_bytes: bytes) -> int:
    root = ET.fromstring(slide_xml_bytes)
    max_id = 10
    cnv_tag = "{" + NS["p"] + "}cNvPr"
    for el in root.iter(cnv_tag):
        raw = el.attrib.get("id", "")
        if raw.isdigit():
            max_id = max(max_id, int(raw))
    return max_id + 1


def _next_rel_id(rels_bytes: bytes) -> int:
    root = ET.fromstring(rels_bytes)
    max_id = 0
    for el in root:
        rid = el.attrib.get("Id", "")
        if rid.startswith("rId") and rid[3:].isdigit():
            max_id = max(max_id, int(rid[3:]))
    return max_id + 1


def inject_native_charts(pptx_path: Path, charts_ir: list[dict], lang_tag: str = "en-US") -> dict:
    """Inject native OOXML charts and embedded XLSX workbooks into an existing PPTX package."""
    if not charts_ir:
        return {"charts_injected": 0, "content_sha256": file_content_digest(pptx_path)}

    with zipfile.ZipFile(pptx_path, "r") as zin:
        parts = {name: zin.read(name) for name in zin.namelist()}

    ct_text = parts["[Content_Types].xml"].decode("utf-8")
    xlsx_default = f'<Default Extension="xlsx" ContentType="{CT["xlsx"]}"/>'
    if 'Extension="xlsx"' not in ct_text:
        ct_text = ct_text.replace("</Types>", xlsx_default + "</Types>", 1)

    for idx, ch in enumerate(charts_ir, start=1):
        slide_num = int(ch["slideNumber"])
        chart_part = f"ppt/charts/chart{idx}.xml"
        chart_rels_part = f"ppt/charts/_rels/chart{idx}.xml.rels"
        xlsx_part = f"ppt/embeddings/chart_data_{idx}.xlsx"
        slide_part = f"ppt/slides/slide{slide_num}.xml"
        slide_rels_part = f"ppt/slides/_rels/slide{slide_num}.xml.rels"

        parts[xlsx_part] = build_chart_xlsx(ch)
        parts[chart_part] = build_chart_xml(ch, lang_tag=lang_tag).encode("utf-8")
        parts[chart_rels_part] = (
            XML_DECL
            + f'<Relationships xmlns="{NS["pr"]}">'
            + f'<Relationship Id="rId1" Type="{REL["package"]}" Target="../embeddings/chart_data_{idx}.xlsx"/>'
            + "</Relationships>"
        ).encode("utf-8")

        override = f'<Override PartName="/{chart_part}" ContentType="{CT["chart"]}"/>'
        if f'PartName="/{chart_part}"' not in ct_text:
            ct_text = ct_text.replace("</Types>", override + "</Types>", 1)

        rels_bytes = parts[slide_rels_part]
        rid = f"rId{_next_rel_id(rels_bytes)}"
        rel_entry = f'<Relationship Id="{rid}" Type="{REL["chart"]}" Target="../charts/chart{idx}.xml"/>'
        parts[slide_rels_part] = rels_bytes.decode("utf-8").replace("</Relationships>", rel_entry + "</Relationships>", 1).encode("utf-8")

        slide_bytes = parts[slide_part]
        sid = _next_shape_id(slide_bytes)
        gf_xml = _graphic_frame_xml(sid, f"Chart {ch['id']}", rid, ch["box"])
        slide_text = slide_bytes.decode("utf-8")
        if "</p:spTree>" not in slide_text:
            raise RuntimeError(f"Slide {slide_part} missing </p:spTree>.")
        parts[slide_part] = slide_text.replace("</p:spTree>", gf_xml + "</p:spTree>", 1).encode("utf-8")

    parts["[Content_Types].xml"] = ct_text.encode("utf-8")

    ordered = sorted(
        parts.keys(),
        key=lambda n: (0 if n == "[Content_Types].xml" else 1 if n == "_rels/.rels" else 2, n),
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zout:
        for name in ordered:
            data = parts[name]
            info = zipfile.ZipInfo(name, date_time=ZIP_DATE)
            info.create_system = 0
            info.external_attr = 0
            stored = name.lower().endswith((".png", ".jpeg", ".jpg"))
            info.compress_type = zipfile.ZIP_STORED if stored else zipfile.ZIP_DEFLATED
            zout.writestr(info, data, compresslevel=None if stored else 6)

    pptx_path.write_bytes(buf.getvalue())
    return {
        "charts_injected": len(charts_ir),
        "bytes": len(buf.getvalue()),
        "content_sha256": file_content_digest(pptx_path),
    }


def _read_xlsx_table(xlsx_bytes: bytes) -> tuple[list[str], dict[str, list[float]]]:
    with zipfile.ZipFile(io.BytesIO(xlsx_bytes), "r") as zf:
        sheet = ET.fromstring(zf.read("xl/worksheets/sheet1.xml"))
    xl_ns = "{" + NS["xl"] + "}"
    rows = sheet.findall(f".//{xl_ns}sheetData/{xl_ns}row")
    if not rows:
        return [], {}
    headers: list[str] = []
    for cell in rows[0].findall(f"{xl_ns}c"):
        t_el = cell.find(f".//{xl_ns}t")
        headers.append(t_el.text if t_el is not None and t_el.text is not None else "")
    cats: list[str] = []
    series_data: dict[str, list[float]] = {h: [] for h in headers[1:]}
    for row in rows[1:]:
        cells = row.findall(f"{xl_ns}c")
        if not cells:
            continue
        t_el = cells[0].find(f".//{xl_ns}t")
        cats.append(t_el.text if t_el is not None and t_el.text is not None else "")
        for col_i, h in enumerate(headers[1:], start=1):
            v_el = cells[col_i].find(f"{xl_ns}v") if col_i < len(cells) else None
            val = float(v_el.text) if v_el is not None and v_el.text is not None else math.nan
            series_data[h].append(val)
    return cats, series_data


def audit_pptx_charts(pptx_path: Path, charts_ir: list[dict]) -> dict:
    """Reopen the saved PPTX and verify Input == Chart XML Cache == Embedded XLSX cells."""
    c_ns = "{" + NS["c"] + "}"
    results: list[dict] = []
    all_ok = True
    total_checked = 0
    total_matched = 0

    with zipfile.ZipFile(pptx_path, "r") as zf:
        names = set(zf.namelist())
        for idx, ch in enumerate(charts_ir, start=1):
            chart_part = f"ppt/charts/chart{idx}.xml"
            xlsx_part = f"ppt/embeddings/chart_data_{idx}.xlsx"
            mismatches: list[str] = []
            cells_checked = 0
            cells_matched = 0

            if chart_part not in names:
                mismatches.append(f"Missing {chart_part}")
            if xlsx_part not in names:
                mismatches.append(f"Missing {xlsx_part}")

            if not mismatches:
                chart_root = ET.fromstring(zf.read(chart_part))
                xl_cats, xl_series = _read_xlsx_table(zf.read(xlsx_part))

                for c_i, exp_cat in enumerate(ch["categories"]):
                    cells_checked += 1
                    got = xl_cats[c_i] if c_i < len(xl_cats) else None
                    if got == exp_cat:
                        cells_matched += 1
                    else:
                        mismatches.append(f"XLSX category[{c_i}] expected {exp_cat!r}, got {got!r}")

                ser_els = chart_root.findall(f".//{c_ns}ser")
                if len(ser_els) != len(ch["series"]):
                    mismatches.append(f"Chart XML series count {len(ser_els)} != {len(ch['series'])}")

                for s_i, exp_ser in enumerate(ch["series"]):
                    xl_vals = xl_series.get(exp_ser["name"], [])
                    xml_vals: list[float] = []
                    if s_i < len(ser_els):
                        for pt in ser_els[s_i].findall(f".//{c_ns}val/{c_ns}numRef/{c_ns}numCache/{c_ns}pt"):
                            v_el = pt.find(f"{c_ns}v")
                            if v_el is not None and v_el.text is not None:
                                xml_vals.append(float(v_el.text))

                    for v_i, exp_v in enumerate(exp_ser["values"]):
                        cells_checked += 1
                        xl_ok = v_i < len(xl_vals) and abs(xl_vals[v_i] - float(exp_v)) <= 1e-6
                        xml_ok = v_i < len(xml_vals) and abs(xml_vals[v_i] - float(exp_v)) <= 1e-6
                        if xl_ok and xml_ok:
                            cells_matched += 1
                        else:
                            mismatches.append(
                                f"{exp_ser['name']}[{v_i}]: expected {exp_v}, "
                                f"xlsx={xl_vals[v_i] if v_i < len(xl_vals) else None}, "
                                f"xml={xml_vals[v_i] if v_i < len(xml_vals) else None}"
                            )

            parity_ok = not mismatches and cells_checked > 0
            all_ok &= parity_ok
            total_checked += cells_checked
            total_matched += cells_matched
            results.append({
                "id": ch["id"],
                "slideNumber": ch["slideNumber"],
                "chartType": ch["chartType"],
                "chartPart": chart_part,
                "workbookPart": xlsx_part,
                "cellsChecked": cells_checked,
                "cellsMatched": cells_matched,
                "parityOk": parity_ok,
                "mismatches": mismatches,
            })

    return {
        "allParityOk": all_ok,
        "totalCellsChecked": total_checked,
        "totalCellsMatched": total_matched,
        "charts": results,
    }
