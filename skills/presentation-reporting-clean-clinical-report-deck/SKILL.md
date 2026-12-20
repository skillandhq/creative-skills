---
name: presentation-reporting-clean-clinical-report-deck
description: "给汇报内容和数据，得清透洁净风格的可编辑汇报 PPT、原生图表、逐页 PNG 与讲稿。Clean Clinical report deck: editable PPTX with native charts, slide PNGs, notes and a figure audit."
license: Apache-2.0
compatibility: Python 3.9+ (standard library only). Slide PNG and PDF previews need LibreOffice and Google Chrome or Microsoft Edge, plus the Noto Sans font (Noto Sans SC, JP or KR for Chinese, Japanese or Korean decks). With --no-preview only Python is needed and you still get the editable PPTX, speaker notes and audit report. Each task needs an internet connection for the, .
metadata:
  pack: presentation-reporting
  version: "0.9.0"
  author: Skilland
---

# Clean Clinical Report Deck (清透洁净 · 汇报 PPT)

Turn one JSON brief (report facts, KPIs, chart data, highlights, issues, next steps) into a weekly, monthly, quarterly or annual report deck in the Clean Clinical style: white pages, soft pale-blue surfaces, cool highlight hairlines, a strict 12-column grid and large, clear figures.

Languages: English (`en`), Simplified Chinese (`zh`), Japanese (`ja`), Korean (`ko`). Slide sizes: 16:9 (default, PNG 1920 x 1080) or 4:3 (PNG 1440 x 1080). Moods: `clear-sky` (white and sky blue), `aqua-mint` (white and teal), `polar-indigo` (white and cool indigo).

## What you get

```text
out/
  report-deck.pptx        Editable deck: native text boxes, shapes, table and charts
  report-deck.pdf         PDF rendered from the PPTX by LibreOffice
  slides/slide-01.png ... One PNG per slide (1920 x 1080, or 1440 x 1080 for 4:3)
  speaker-notes.md        Speaker notes, one section per slide (also stored in the PPTX)
  audit-report.json       Every KPI figure, chart total, guard result and file hash
  audit-report.md         The same audit for people to read
  structure-check.md      PPTX structure and layout check from the bundled writer
  run-summary.json        File list for this run
```

Slides, in order and only when the brief has content for them: cover with the headline KPI, executive summary, KPI scorecard (up to 8), one slide per chart (up to 3), KPI ledger table, highlights, issues and risks, next steps with next-period targets, decisions requested, closing.

Charts are real PowerPoint charts (line, column or bar). Open the deck, right-click a chart and choose Edit Data to change the numbers in its embedded workbook. With `--no-preview` the PDF and PNG files are left out.

## Figures you can trust

The deck only shows figures that come from the brief or are calculated from it with exact decimal arithmetic.

- Variance, attainment, change and next-period change are calculated. For metrics where lower is better, attainment is target divided by actual.
- If the brief states its own variance, attainment, change or series total (`stated_*`, `total`) and it disagrees with the data, the run stops with `NUMBER_MISMATCH`.
- Every number in the narrative text (summary, highlights, issues, next steps, decisions, chart insights) must match a KPI or chart figure, a calculated figure, or an entry under `facts` with its source. Anything else stops the run with `UNSOURCED_NUMBER`.
- Forecasts and estimates must be marked with `basis`; they are labelled on the slides. A report dated before the period ends is refused unless a KPI is marked as forecast or estimate.
- Dates must be real and in order (`DATE_INVALID`, `DATE_ORDER`, `REPORT_BEFORE_PERIOD_END`).
- After the PPTX is saved it is reopened: each chart value in the chart part and in the embedded workbook must equal the brief value.

When a check stops the run, no output folder is produced. The messages name the field and are written in the deck language (en, zh, ja or ko). Fix the brief and run again with the same task id.

## Step 1: check local tools (offline)

```text
python -B scripts/render.py --check-env --lang en
```

## Step 3: build the deck

```text
python -B scripts/render.py --brief brief.json --out out
```

Options: `--mood clear-sky|aqua-mint|polar-indigo`, `--lang en|zh|ja|ko`, `--aspect 16:9|4:3` (each overrides the brief), `--no-preview`, `--fonts-dir DIR`, `--soffice PATH`, `--browser PATH`, `--dump-core-io DIR` (writes the layout step's input and output JSON for review).

Exit codes: 0 done, 1 licence or build problem, 2 local tool, brief file or output folder problem, 3 the brief was stopped by a check.

## The brief

A UTF-8 JSON file. `references/brief-format.md` documents every field; `assets/brief.example.json` is the complete brief behind the public sample (a fictional dental group's Q4 operations report). Required: `report.organization`, `report.title`, `report.period_label` and at least two `kpis` with `label` and `actual`. Write numbers as plain numbers or numeric strings such as `"4820"` or `"81.4"`; put units in `prefix` and `suffix`.

If the user gives notes or a spreadsheet instead of JSON, build the brief from their material without adding figures of your own, show them the KPI list for confirmation when anything is ambiguous, then run the steps above.

## After the run

1. Read `audit-report.md` and confirm the KPI ledger matches the user's source.
2. Look at every image in `slides/` before handing over.
3. Tell the user the charts are editable and where the speaker notes are.

## Privacy

The layout step runs on Skilland's server. The text and numbers of the brief are sent over HTTPS, processed in memory only to compute the slide layout and the audit, and are not stored, not written to logs and not used for AI training. Processing is stateless: nothing is kept after the response is returned. No images, video or audio are sent; this Skill takes text and numbers only, and all files it writes stay on your device. Financial and operating figures in the brief are covered by the same rule.

## Files in this Skill

- `scripts/render.py`: the entry point for the three steps above.
- `scripts/core/__init__.py`: the layout step's entry, `assemble_clean_clinical_report`.
- `scripts/core/tokens.py`: Clean Clinical colours, type scale, grid and contrast check.
- `scripts/core/numbers.py`: decimal parsing, formatting, calculated KPI figures and number tracing.
- `scripts/core/guards.py`: brief validation and the figure, date and text checks.
- `scripts/core/i18n.py`: labels, messages and speaker-note wording in four languages.
- `scripts/core/slide_ir.py`: slide layouts on the 12-column grid.
- `scripts/core/audit.py`: KPI and chart ledgers and the readable audit.
- `scripts/_pptx_writer.py`: writes the PPTX, native charts and embedded workbooks, then verifies chart values.
- `scripts/_preview.py`: PDF and per-slide PNG previews through LibreOffice and the browser.
- `scripts/_export_snapshots.py`: exports reference cases of the layout step for regression checks.
- `scripts/_skill_environment.py`: and tool check components.
- `scripts/sk_env.py`, `scripts/sk_fonts.py`, `scripts/sk_workspace.py`: tool discovery, font lookup and safe output folders.
- `scripts/skilland_pptx`: the bundled PPTX writer and checker, version 0.1.1.
- `references/brief-format.md`, `references/style-spec.md`, `references/fonts.md`: brief fields, the written style specification and font download pages.
- `assets/brief.example.json`: the sample brief.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
