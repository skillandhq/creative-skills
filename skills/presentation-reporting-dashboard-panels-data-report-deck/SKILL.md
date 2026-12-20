---
name: presentation-reporting-dashboard-panels-data-report-deck
description: "给数据和结论生成数据看板风数据报告 PPT，含指标卡、迷你图、原生图表与核数表。Build an editable 10-slide Dashboard Panels Data Report PPTX with KPI sparklines, native charts, and CSV/MD audit."
license: Apache-2.0
compatibility: Python 3.9+ (standard library only). Per-slide PNG and PDF previews use LibreOffice headless and Google Chrome or Microsoft Edge plus Noto Sans (and Noto Sans SC for Chinese); without LibreOffice you can still deliver the editable PPTX, speaker notes, and CSV/MD data audit via --no-preview.
metadata:
  pack: presentation-reporting
  version: "0.9.0"
  author: Skilland
---

# Dashboard Panels Data Report Deck

Turn structured business datasets, KPI tables, multi-period trends, channel/regional breakdowns, conversion funnels, retention cohorts, and variance drivers into a 10-slide **Dashboard Panels Data Report** presentation: an editable `.pptx` (`16:9` default 1920×1080 or `4:3` 1440×1080), per-slide high-resolution PNG previews, `preview.pdf`, and a zero-script thumbnail sheet (`preview-sheet.html`) rendered directly from the real PPTX via headless LibreOffice, synchronized speaker notes (`speaker-notes.md` + embedded `notesSlide`), and a complete deterministic audit package (`data-audit.md`, `data-audit.csv`, and `data-audit.json`).

Every slide follows an analytical dashboard architecture anchored by deep-navy chapter badges, left-bar KPI cards with inline vector sparklines, color-blind accessible delta indicators pairing semantic color with directional arrows (`▲`/`▼`/`→`) and status labels (`MET`/`WATCH`/`RISK`), **native editable OOXML charts backed by embedded `.xlsx` workbooks** (multi-series line trends, stacked or clustered composition columns, and dual-polarity positive/negative variance bars), proportional conversion funnels, retention cohort heatmaps, and a 2×2 impact-vs-feasibility priority matrix.

Three built-in analytical themes are included (`assets/styles/analytics-themes.json`):
- `slate-analytics` (default): frost-white analytical canvas anchored by deep navy rails, emerald gain, coral decline, and amber alerts.
- `obsidian-terminal`: dark obsidian terminal canvas with charcoal panels, ice-cyan primary highlights, mint gains, and coral-rose decline signals.
- `ivory-executive`: warm ivory institutional research canvas with deep Prussian teal anchors, pine gains, and terracotta decline markers.

## When to use

- **Use:** Commercial analytics reports, category/region/channel performance reviews, funnel & retention deep-dives, gross-margin or revenue variance attribution decks, and executive data briefings where every slide needs editable PowerPoint charts and a verifiable CSV/Markdown audit trail.
- **Do not use:** Lightweight weekly team status updates without analytical breakdowns, commercial pricing proposals with tax schedules, or photo-first creative portfolios.

## Check local tools before first use

This Skill needs:

| Tool | Purpose | If missing |
|---|---|---|
| Python 3.9+ | Runs the PPTX builder, native OOXML chart generator, and numeric auditor (stdlib only) | Must install Python 3.9+ first |
| LibreOffice (`soffice`) | Headless PPTX → PDF/SVG rendering of real slides and native charts | Still delivers editable `.pptx`, `speaker-notes.md`, and `data-audit.md/csv/json` with `--no-preview` |
| Google Chrome or Microsoft Edge | Rasterizes LibreOffice per-slide SVG previews to crisp PNGs | Same as above (`--no-preview`) |
| Noto Sans (and Noto Sans SC for Chinese) | Crisp tabular analytics typography and accurate previews | Auto-discovers installed fonts and `./fonts/`; or pass `--fonts-dir <dir>` |

Run the offline environment check first. It never opens user materials, never contacts the licence server, and never counts towards usage:

```text
python -B "<installed-skill-dir>/scripts/render.py" --check-env --lang en
```

## Verify the licence online

Before opening user materials, obtain a reusable Task ID from the buyer's personal workspace:

Set `<agent>` to `codex`, `cursor`, `claude-code`, or `unknown`. Reuse the returned across theme switches, aspect-ratio changes (`16:9` ↔ `4:3`), CSV updates, and metric revisions for the same report:

```text
python -B "<installed-skill-dir>/scripts/render.py" brief.json out-q3 --theme slate-analytics --lang en --size 16:9
```

## Inputs & workflow

1. Complete `--check-env` and `--check-env` to obtain a.
2. Prepare a UTF-8 JSON brief matching `references/brief-format.md` (see `assets/brief.example.json`), optionally passing `--csv metrics.csv` to load KPI rows directly from a local CSV table. Copy raw figures verbatim—never fabricate revenue, margins, or data sources.
3. Missing data sources, reporting periods, or KPI basis/denominators are never silently filled in: they are explicitly flagged in red on Slide 8 and recorded in `data-audit.md` and `data-audit.csv`.
4. If the user states explicit deltas or percentage changes (`stated_delta` / `stated_pct_change`), any arithmetic discrepancy halts cleanly with exit code `2` and zero output files.
5. Run `scripts/render.py` into a new or empty output folder. Optional flags: `--theme slate-analytics|obsidian-terminal|ivory-executive`, `--lang en|zh`, `--size 16:9|4:3`, `--accent #RRGGBB`, `--csv metrics.csv`, `--no-preview`, `--fonts-dir DIR`.
6. Inspect `data-audit.md` / `data-audit.csv` (`parityOk: true`, `untracedNumbers: 0`) and visually check `preview-sheet.html` or `slide-01.png`…`slide-10.png` before delivering.

## Outputs

```text
out-q3/
  deck.pptx           Editable 10-slide 16:9 or 4:3 PPTX (text boxes, tables, native XLSX charts, notes)
  slide-01.png …      High-resolution per-slide PNG previews rendered from deck.pptx via LibreOffice
  preview.pdf         Multi-page PDF rendered via LibreOffice headless
  preview-sheet.html  Zero-script static thumbnail inspection grid for all slides
  speaker-notes.md    Slide-by-slide speaker script synchronized with PPTX notesSlide
  data-audit.md       Human-readable KPI, chart parity, basis, and governance alert report
  data-audit.csv      Spreadsheet-ready UTF-8 CSV audit ledger for line-by-line review
  data-audit.json     Machine-readable KPI arithmetic and reopened PPTX chart parity record
  run-summary.json    Run metadata, SHA-256 content digest, warnings, and privacy notices
```

## Quality checklist

- [ ] `data-audit.json` reports `parityOk: true` and `untracedNumbers: 0` (100% cell parity across inputs, DrawingML chart XML cache, and embedded `.xlsx` workbooks).
- [ ] Every KPI card combines semantic color with explicit arrow (`▲`/`▼`/`→`) and status word (`MET`/`WATCH`/`RISK`), honoring `higher_is_better: false` for return rate, CAC, defect rate, or cost metrics.
- [ ] All text boxes, native tables, and embedded chart `.xlsx` workbooks remain directly editable in PowerPoint, Keynote, or LibreOffice Impress.
- [ ] Any missing source, period, target, or denominator basis alerts are surfaced clearly to the user with zero silent overrides.

## Scripts and assets

- `scripts/render.py`: formal entry point (`--check-env`, `--check-env`, `--csv`, `--export-snapshots`, `--export-golden`).
- `scripts/_core_assembly.py`, `scripts/_export_snapshots.py`: pure-function `M3-SLIDE-IR` analytical deck planner and deterministic golden snapshot exporter.
- `scripts/_pptx_builder.py`, `scripts/_ooxml_charts.py`, `scripts/_lo_preview.py`: local PPTX writer, native DrawingML chart + embedded `.xlsx` injector/auditor (line, column, stacked_column, bar, stacked_bar), CSV/MD audit generator, and headless LibreOffice preview renderer.
- `scripts/_skill_environment.py`, `scripts/sk_env.py`, `scripts/sk_fonts.py`, `scripts/sk_numbers.py`, `scripts/sk_workspace.py`: local execution verifier and offline tool/font/workspace helpers.
- `scripts/skilland_pptx/`: bundled `skilland_pptx 0.1.1` PPTX writer and structural checker.
- `assets/styles/analytics-themes.json`, `assets/ooxml_charts.json`, `assets/brief.example.json`, `references/brief-format.md`: three analytical themes, OOXML chart namespace table, sample dataset, and schema reference.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
