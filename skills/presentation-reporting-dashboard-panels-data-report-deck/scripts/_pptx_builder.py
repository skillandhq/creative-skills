"""Local thin-shell PPTX builder for Dashboard Panels Data Report Deck (PPT-155).

Consumes the pure M3-SLIDE-IR JSON dict from _core_assembly.py, writes an editable
.pptx using skilland_pptx 0.1.1, injects real native OOXML charts + embedded .xlsx
workbooks, verifies 100% chart cell parity, and writes speaker-notes.md,
data-audit.json, data-audit.md, and data-audit.csv.
"""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from skilland_pptx import Cell, Deck, Fill, Insets, Paragraph, Run, Shape, Stroke, Table, TypeSpec, check
from skilland_pptx.richtext import TextFrame
from skilland_pptx.slide import NO_LINE
from skilland_pptx.styles import Palette, Style, _roles

from _ooxml_charts import audit_pptx_charts, inject_native_charts


def _build_style(ir: dict) -> Style:
    meta = ir["meta"]
    p = ir["palette"]
    pal = Palette(
        background=p["bg"],
        surface=p["surface"],
        surface_alt=p["surfaceAlt"],
        text=p["text"],
        muted=p["muted"],
        line=p["border"],
        accent=p["primary"],
        accent2=p["primaryMid"],
        accent3=p["secondary"],
        accent4=p["neutral"],
        positive=p["positive"],
        negative=p["negative"],
        warning=p["warning"],
        on_accent="FFFFFF" if not p.get("dark") else "0D1117",
        title=p["text"],
        dark=bool(p.get("dark", False)),
    )
    fam = meta.get("fontFamily", "Noto Sans")
    roles = _roles(pal, fam, fam, "present")
    return Style(
        key=meta.get("theme", "slate-analytics"),
        label=meta.get("theme", "slate-analytics"),
        palette=pal,
        heading_family=fam,
        body_family=fam,
        roles=roles,
    )


def _stroke(color: str | None, width: float = 1.0, dash: str = "solid") -> Stroke:
    if not color or width <= 0:
        return NO_LINE
    return Stroke(color=color, width=float(width), dash=dash)


def _fill(color: str | None) -> Fill:
    return Fill(color=color) if color else Fill(None)


def _add_element(deck: Deck, slide, el: dict, font_family: str) -> None:
    kind = el["t"]
    if kind == "rect":
        r = int(el.get("r") or 0)
        geom = "roundRect" if r > 0 else "rect"
        adj = {"adj": r} if r > 0 else {}
        deck.add_shape(
            slide,
            (el["x"], el["y"], el["w"], el["h"]),
            geom=geom,
            fill=_fill(el.get("fill")),
            stroke=_stroke(el.get("stroke"), el.get("sw", 1.0)),
            adjust=adj,
            name=el.get("name", ""),
        )
    elif kind == "oval":
        deck.add_shape(
            slide,
            (el["x"], el["y"], el["w"], el["h"]),
            geom="ellipse",
            fill=_fill(el.get("fill")),
            stroke=_stroke(el.get("stroke"), el.get("sw", 1.0)),
            name=el.get("name", ""),
        )
    elif kind == "line":
        deck.add_line(
            slide,
            el["x1"],
            el["y1"],
            el["x2"],
            el["y2"],
            stroke=_stroke(el.get("color", "D5DFE9"), el.get("sw", 1.0), el.get("dash", "solid")),
            name=el.get("name", ""),
        )
    elif kind == "text":
        spec = TypeSpec(
            size=float(el.get("size", 11.0)),
            min_size=float(el.get("minSize", 6.5)),
            bold=bool(el.get("bold", False)),
            color=el.get("color", "0D1B2A"),
            family=font_family,
            align=el.get("align", "l"),
            line_factor=1.20,
        )
        pad = el.get("pad") or [2.0, 1.0, 2.0, 1.0]
        insets = Insets(float(pad[0]), float(pad[1]), float(pad[2]), float(pad[3]))
        lines = str(el.get("text", "")).split("\n")
        paras = [Paragraph([Run(ln)], align=spec.align) for ln in lines]
        frame = TextFrame(paras, spec, insets=insets, anchor=el.get("valign", "t"), name=el.get("name", ""))
        frame.fit(el["w"], el["h"], deck.ctx)
        r = int(el.get("r") or 0)
        geom = "roundRect" if r > 0 else "rect"
        adj = {"adj": r} if r > 0 else {}
        ph_raw = el.get("ph")
        ph = (ph_raw, None) if ph_raw else None
        slide.add(
            Shape(
                el["x"],
                el["y"],
                el["w"],
                el["h"],
                name=el.get("name", ""),
                geom=geom,
                fill=_fill(el.get("fill")),
                stroke=_stroke(el.get("stroke"), el.get("sw", 0.0)),
                text=frame,
                adjust=adj,
                placeholder=ph,
                role="title" if ph else "",
            )
        )
    elif kind == "table":
        col_widths = [float(v) for v in el["colWidths"]]
        row_heights = [float(v) for v in el["rowHeights"]]
        rows_obj: list[list[Cell]] = []
        for r_i, row in enumerate(el["rows"]):
            r_cells: list[Cell] = []
            rh = row_heights[r_i]
            for c_i, cell_spec in enumerate(row):
                cw = col_widths[c_i]
                cspec = TypeSpec(
                    size=float(cell_spec.get("size", 8.5)),
                    min_size=6.5,
                    bold=bool(cell_spec.get("bold", False)),
                    color=cell_spec.get("color", "0D1B2A"),
                    family=font_family,
                    align=cell_spec.get("align", "l"),
                    line_factor=1.16,
                )
                cframe = TextFrame(
                    [Paragraph([Run(str(cell_spec.get("text", "")))], align=cspec.align)],
                    cspec,
                    insets=Insets(5.0, 2.5, 5.0, 2.5),
                    anchor="ctr",
                    name=f"Cell r{r_i + 1}c{c_i + 1}",
                )
                cframe.fit(cw, rh, deck.ctx)
                borders = {}
                if cell_spec.get("borderB"):
                    borders["b"] = Stroke(cell_spec["borderB"], 0.75)
                if cell_spec.get("borderL"):
                    borders["l"] = Stroke(cell_spec["borderL"], 3.0)
                r_cells.append(Cell(text=cframe, fill=_fill(cell_spec.get("fill")), borders=borders, anchor="ctr"))
            rows_obj.append(r_cells)
        deck.add_table(
            slide,
            Table(
                el["x"],
                el["y"],
                el["w"],
                el["h"],
                name=el.get("name", "Table"),
                col_widths=col_widths,
                row_heights=row_heights,
                rows=rows_obj,
                header_rows=1,
            ),
        )


def format_data_audit_md(audit: dict) -> str:
    s = audit["summary"]
    lines = [
        f"# Data Audit Report — {audit['title']}",
        "",
        f"- **Organization:** {audit.get('organization', '-')}",
        f"- **Period:** {audit['period']}",
        f"- **Source:** {audit['source']}",
        f"- **Theme / Size / Lang:** `{audit['theme']}` · `{audit['size']}` · `{audit['lang']}`",
        f"- **KPIs Audited:** {s['metricsTotal']} (Met: {s['met']}, Watch: {s['watch']}, At Risk: {s['atRisk']}, Tracked: {s['neutral']})",
        f"- **Native Editable Charts:** {s['nativeCharts']} (Embedded XLSX parity: {'PASS' if s.get('parityOk') else 'FAIL'})",
        f"- **Untraced Numbers:** {s['untracedNumbers']} · **Governance Alerts:** {s.get('alertsCount', 0)}",
        "",
        "## Complete Slide-by-Slide Data Audit Ledger",
        "",
        "| Slide | Type | Name | Current | Prior | Delta / Detail | Unit | Basis / Denominator | Status | Check |",
        "|---:|---|---|---:|---:|---|---|---|---|---|",
    ]
    for row in audit.get("auditRows") or []:
        lines.append(
            f"| {row['slide']} | {row['type']} | {row['name']} | {row['current']} | {row['prior']} | {row['delta']} | {row['unit']} | {row['basis']} | {row['status']} | {row['alert']} |"
        )

    if audit.get("pptxChartParity"):
        lines += [
            "",
            "## Native OOXML Chart Cell Parity (Reopened PPTX Verification)",
            "",
            "| Chart ID | Slide | Type | Chart Part | Embedded XLSX | Cells Checked | Matched | Parity |",
            "|---|---:|---|---|---|---:|---:|---|",
        ]
        for ch in audit["pptxChartParity"].get("charts", []):
            lines.append(
                f"| `{ch['id']}` | {ch['slideNumber']} | `{ch.get('chartType', '-')}` | `{ch['chartPart']}` | `{ch['workbookPart']}` | {ch['cellsChecked']} | {ch['cellsMatched']} | {'PASS' if ch['parityOk'] else 'FAIL'} |"
            )

    alerts = audit.get("alerts") or []
    if alerts:
        lines += ["", "## Governance Alerts (Flagged — Zero Silent Overrides)", ""]
        lines += [f"- **ALERT:** {a}" for a in alerts]
    else:
        lines += ["", "## Governance Status", "", "- All required sources, periods, bases, KPI formulas, and embedded chart cells passed verification with zero silent overrides."]
    return "\n".join(lines) + "\n"


def format_data_audit_csv(audit: dict) -> str:
    """Return UTF-8 CSV ledger of every KPI, chart series, funnel step, and variance item."""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["slide", "type", "name", "current", "prior", "delta", "unit", "basis", "source", "period", "status", "alert"])
    for row in audit.get("auditRows") or []:
        writer.writerow([
            row.get("slide", ""),
            row.get("type", ""),
            row.get("name", ""),
            row.get("current", ""),
            row.get("prior", ""),
            row.get("delta", ""),
            row.get("unit", ""),
            row.get("basis", ""),
            row.get("source", ""),
            row.get("period", ""),
            row.get("status", ""),
            row.get("alert", ""),
        ])
    for ch in (audit.get("pptxChartParity") or {}).get("charts") or []:
        writer.writerow([
            ch.get("slideNumber", ""),
            "ChartParity",
            ch.get("id", ""),
            f"{ch.get('cellsMatched', 0)}/{ch.get('cellsChecked', 0)}",
            "-",
            ch.get("chartType", ""),
            "cells",
            f"{ch.get('chartPart', '')} == {ch.get('workbookPart', '')}",
            audit.get("source", ""),
            audit.get("period", ""),
            "PASS" if ch.get("parityOk") else "FAIL",
            "OK" if ch.get("parityOk") else "; ".join(ch.get("mismatches") or []),
        ])
    return buf.getvalue()


def build_pptx_from_ir(ir: dict, out_dir: Path, *, fonts_dir: Path | None = None) -> dict:
    """Materialize SlideIR into deck.pptx + speaker-notes.md + data-audit.json/md/csv."""
    meta = ir["meta"]
    style = _build_style(ir)
    deck = Deck(
        size=meta["size"],
        style=style,
        lang=meta["langTag"],
        title=meta["title"],
        author=meta.get("presenter") or "Skilland",
        fonts_dir=fonts_dir,
        footer="",
        slide_numbers=False,
    )
    font_family = meta.get("fontFamily", "Noto Sans")

    for s_ir in ir["slides"]:
        slide = deck.new_slide(s_ir.get("layout", "content"), _fill(s_ir.get("bg")))
        slide.title = s_ir.get("title", "")
        slide.info = {"component": s_ir.get("id", ""), "no_footer": True}
        for el in s_ir["elements"]:
            _add_element(deck, slide, el, font_family)
        if s_ir.get("notes"):
            deck.set_notes(slide, s_ir["notes"])

    pptx_path = out_dir / "deck.pptx"
    save_info = deck.save(pptx_path)

    # Inject native OOXML charts + embedded XLSX workbooks and reopen to verify parity
    chart_inject = inject_native_charts(pptx_path, ir.get("charts") or [], lang_tag=meta["langTag"])
    chart_parity = audit_pptx_charts(pptx_path, ir.get("charts") or [])
    deck_report = check.check_file(pptx_path, fonts_dir=fonts_dir, min_size=6.5, require_notes=True)
    deck_check = {
        "passed": deck_report.passed,
        "errors": deck_report.errors,
        "warnings": deck_report.warnings,
        "infos": deck_report.infos,
        "summary": deck_report.summary_en(),
    }

    audit = dict(ir["dataAudit"])
    audit["pptxChartParity"] = chart_parity
    audit["summary"] = dict(audit["summary"])
    audit["summary"]["parityOk"] = bool(chart_parity["allParityOk"])
    audit["summary"]["pptxBytes"] = chart_inject.get("bytes", save_info["bytes"])
    audit["summary"]["pptxContentSha256"] = chart_inject.get("content_sha256", save_info["content_sha256"])

    (out_dir / "speaker-notes.md").write_text(ir["speakerNotesMd"], encoding="utf-8")
    (out_dir / "data-audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "data-audit.md").write_text(format_data_audit_md(audit), encoding="utf-8")
    (out_dir / "data-audit.csv").write_text("\ufeff" + format_data_audit_csv(audit), encoding="utf-8")

    return {
        "pptx": str(pptx_path),
        "slides": len(deck.slides),
        "bytes": chart_inject.get("bytes", save_info["bytes"]),
        "contentSha256": chart_inject.get("content_sha256", save_info["content_sha256"]),
        "chartsInjected": chart_inject["charts_injected"],
        "chartParityOk": chart_parity["allParityOk"],
        "chartCellsMatched": f"{chart_parity['totalCellsMatched']}/{chart_parity['totalCellsChecked']}",
        "deckCheck": deck_check,
        "problems": list(deck.problems),
    }
