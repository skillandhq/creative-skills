"""Local writer for the quote sheet: quote.xlsx (live formulas plus cached values) and quote.csv.

The cell plan, the formulas and every figure arrive from the core; this file only serialises them
with the standard library and then reads the saved workbook back to compare its figures, as
decimals, with the figures on the slides.
"""

from __future__ import annotations

from decimal import Decimal
import hashlib
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
import zipfile

_BASE = "http" + "://schemas.openxmlformats.org/"
NS_MAIN = _BASE + "spreadsheetml/2006/main"
NS_REL = _BASE + "officeDocument/2006/relationships"
NS_PKG = _BASE + "package/2006/relationships"
NS_CT = _BASE + "package/2006/content-types"
CT = "application/vnd.openxmlformats-officedocument.spreadsheetml."
STYLE_INDEX = {"text": 0, "title": 1, "muted": 2, "head": 3, "int": 4, "qty": 5, "money": 6, "moneyB": 7, "label": 8,
               "labelB": 9}
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'


class QuoteWriteError(RuntimeError):
    """The quote sheet could not be written or did not read back with the same figures."""


def _col(index: int) -> str:
    return "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[index]


def _styles(money_format: str, family: str) -> str:
    font = '<font><sz val="%s"/><color rgb="%s"/><name val="' + escape(family) + '"/>%s</font>'
    fonts = "".join((font % ("11", "FF1F2333", ""), font % ("11", "FF1F2333", "<b/>"), font % ("15", "FF1B1740", "<b/>"),
                     font % ("10", "FF6B6F86", ""), font % ("11", "FFFFFFFF", "<b/>")))
    fills = ('<fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>'
             '<fill><patternFill patternType="solid"><fgColor rgb="FF2A2770"/><bgColor indexed="64"/></patternFill></fill>')
    borders = ('<border><left/><right/><top/><bottom/><diagonal/></border>'
               '<border><left/><right/><top style="thin"><color rgb="FF2A2770"/></top><bottom/><diagonal/></border>')

    def xf(num=0, font_id=0, fill=0, border=0, align=""):
        flags = ' applyNumberFormat="1"' if num else ""
        inner = '<alignment %s/>' % align if align else ""
        return ('<xf numFmtId="%d" fontId="%d" fillId="%d" borderId="%d" xfId="0" applyFont="1" applyFill="1" '
                'applyBorder="1" applyAlignment="1"%s>%s</xf>' % (num, font_id, fill, border, flags, inner))

    wrap = 'vertical="center" wrapText="1"'
    right = 'horizontal="right" vertical="center"'
    xfs = "".join((xf(align=wrap), xf(font_id=2, align='vertical="center"'), xf(font_id=3, align='vertical="center"'),
                   xf(font_id=4, fill=2, align='vertical="center"'), xf(num=1, align='horizontal="left" vertical="center"'),
                   xf(align=right), xf(num=164, align=right), xf(num=164, font_id=1, border=1, align=right),
                   xf(align=right), xf(font_id=1, border=1, align=right)))
    return (HEAD + '<styleSheet xmlns="%s"><numFmts count="1"><numFmt numFmtId="164" formatCode="%s"/></numFmts>'
            '<fonts count="5">%s</fonts><fills count="3">%s</fills><borders count="2">%s</borders>'
            '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            '<cellXfs count="10">%s</cellXfs></styleSheet>' % (NS_MAIN, escape(money_format), fonts, fills, borders, xfs))


def _sheet(plan: dict) -> str:
    cols = "".join('<col min="%d" max="%d" width="%s" customWidth="1"/>' % (i + 1, i + 1, w)
                   for i, w in enumerate(plan["cols"]))
    rows = []
    for r, row in enumerate(plan["rows"], start=1):
        cells = []
        for c, cell in enumerate(row):
            if cell is None:
                continue
            ref = "%s%d" % (_col(c), r)
            style = STYLE_INDEX[cell["st"]]
            if cell["k"] == "s":
                cells.append('<c r="%s" s="%d" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>'
                             % (ref, style, escape(cell["v"])))
            elif cell["k"] == "n":
                cells.append('<c r="%s" s="%d"><v>%s</v></c>' % (ref, style, escape(cell["v"])))
            else:
                cells.append('<c r="%s" s="%d"><f>%s</f><v>%s</v></c>' % (ref, style, escape(cell["f"]), escape(cell["v"])))
        height = ' ht="26" customHeight="1"' if r == 1 else ""
        rows.append('<row r="%d"%s>%s</row>' % (r, height, "".join(cells)))
    head = int(plan["headerRow"])
    view = ('<sheetViews><sheetView workbookViewId="0" showGridLines="0"><pane ySplit="%d" topLeftCell="A%d" '
            'activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>' % (head, head + 1))
    return (HEAD + '<worksheet xmlns="%s">%s<sheetFormatPr defaultRowHeight="18"/><cols>%s</cols><sheetData>%s</sheetData>'
            '<pageMargins left="0.6" right="0.6" top="0.7" bottom="0.7" header="0.3" footer="0.3"/></worksheet>'
            % (NS_MAIN, view, cols, "".join(rows)))


def write_xlsx(plan: dict, path: Path, family: str = "Noto Sans") -> dict:
    name = re.sub(r"[\[\]:*?/\\]", " ", plan["name"])[:31] or "Quote"
    parts = [
        ("[Content_Types].xml", HEAD + '<Types xmlns="%s"><Default Extension="rels" ContentType="application/vnd.'
         'openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
         '<Override PartName="/xl/workbook.xml" ContentType="%ssheet.main+xml"/><Override PartName="/xl/worksheets/'
         'sheet1.xml" ContentType="%sworksheet+xml"/><Override PartName="/xl/styles.xml" ContentType="%sstyles+xml"/>'
         "</Types>" % (NS_CT, CT, CT, CT)),
        ("_rels/.rels", HEAD + '<Relationships xmlns="%s"><Relationship Id="rId1" Type="%s/officeDocument" '
         'Target="xl/workbook.xml"/></Relationships>' % (NS_PKG, NS_REL)),
        ("xl/workbook.xml", HEAD + '<workbook xmlns="%s" xmlns:r="%s"><sheets><sheet name="%s" sheetId="1" r:id="rId1"/>'
         '</sheets><calcPr fullCalcOnLoad="1"/></workbook>' % (NS_MAIN, NS_REL, escape(name, {'"': "&quot;"}))),
        ("xl/_rels/workbook.xml.rels", HEAD + '<Relationships xmlns="%s"><Relationship Id="rId1" Type="%s/worksheet" '
         'Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="%s/styles" Target="styles.xml"/></Relationships>'
         % (NS_PKG, NS_REL, NS_REL)),
        ("xl/styles.xml", _styles(plan["moneyFormat"], family)),
        ("xl/worksheets/sheet1.xml", _sheet(plan)),
    ]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for part_name, text in parts:
            info = zipfile.ZipInfo(part_name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, text.encode("utf-8"))
    data = path.read_bytes()
    return {"file": path.name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def verify_xlsx(path: Path, plan: dict, quote: dict) -> dict:
    """Read the saved workbook back and compare its cached figures, as decimals, with the quote."""
    with zipfile.ZipFile(path) as archive:
        root = ET.fromstring(archive.read("xl/worksheets/sheet1.xml"))
    values, formulas = {}, 0
    for cell in root.iter("{%s}c" % NS_MAIN):
        value = cell.find("{%s}v" % NS_MAIN)
        if value is not None and value.text:
            values[cell.attrib["r"]] = value.text
        formulas += 1 if cell.find("{%s}f" % NS_MAIN) is not None else 0
    lines = [Decimal(values["F%d" % r]) for r in range(plan["firstItemRow"], plan["lastItemRow"] + 1)]
    expected = [Decimal(item["amount"]) for item in quote["items"]]
    total = Decimal(values[plan["totalCell"]])
    result = {"lineAmountsMatch": lines == expected, "subtotalMatches": sum(lines, Decimal(0)) == Decimal(quote["subtotal"]),
              "totalMatches": total == Decimal(quote["total"]), "formulaCells": formulas, "rows": len(lines)}
    if not (result["lineAmountsMatch"] and result["subtotalMatches"] and result["totalMatches"]):
        raise QuoteWriteError("The saved quote sheet does not carry the same figures as the slides.")
    return result


def write_csv(text: str, path: Path) -> dict:
    data = text.encode("utf-8-sig")
    path.write_bytes(data)
    return {"file": path.name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
