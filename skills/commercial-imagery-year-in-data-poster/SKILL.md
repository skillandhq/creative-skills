---
name: commercial-imagery-year-in-data-poster
description: "年度数据回顾海报：给一年的数据，出金色深蓝数据海报（A3 PNG+PDF、3:4、长图、16:9）和数据核对表，合计/占比/同比逐项复算。Year-in-Data Poster with a figure-by-figure data check."
license: Apache-2.0
compatibility: "Python 3.9+ with Pillow 9.1+; Google Chrome, Microsoft Edge or Chromium for local headless rendering; free SIL OFL fonts listed in references/fonts.md. Verified on Windows 11 with Python 3.14, Pillow 13 and Chrome."
metadata:
  pack: commercial-imagery
  version: "0.9.0"
  author: Skilland
---

# Year-in-Data Poster (年度数据回顾海报)

Give one year of figures (twelve monthly values, a few headline numbers, a breakdown, a ranking and three to five milestones) and get a gold-and-navy data poster in four formats, plus a table that shows where every printed number came from.

The look: a large outlined year, one giant headline figure in condensed numerals, a zero-based monthly column chart, a row of stat numbers, a share ring, ranked bars and a solid milestone band with a twelve-month ruler. Three moods stay in the gold-and-navy family: `midnight-gold` (deep navy ground, default), `gilt-paper` (ivory ground for print, navy ink) and `royal-ink` (bright royal blue). Languages: `en`, `zh`, `ja`, `ko`.

## When to use

- Use for: a club, shop, studio, team or channel that wants one year of its own numbers on a poster, slide or long image, with the arithmetic checked.
- Not for: live dashboards, charts with negative values, multi-year trend lines, or figures you cannot source. This skill does not post anything; you publish the files yourself.

## Step 1: check local tools (offline, nothing counted)

```text
python -B "<skill folder>/scripts/render.py" --check-env --lang en
```

## Step 3: render

```text
python -B "<skill folder>/scripts/render.py" --brief brief.json --out out --lang en --mood midnight-gold --formats all
```

Options:

- `--mood midnight-gold|gilt-paper|royal-ink`
- `--lang en|zh|ja|ko` (labels, month names, dates and guard messages follow the language)
- `--formats all|a3|3x4|long|wide`
- `--logo <file>` optional logo inside the workspace (PNG, JPG, WebP or SVG); without it a small square mark is drawn
- `--no-pdf` skip the A3 PDF
- `--preflight` run the figure checks and write only the data-check and audit files
- `--dump-core-io <folder>` write the core input and output JSON for debugging

## The brief

See `references/brief-format.md`. Example briefs: `assets/brief.example.json` (English, the public sample), `assets/brief.example.zh.json`, `assets/brief.example.ja.json`, `assets/brief.example.ko.json`.

Required: `year`, `org.name`, `as_of`, `source`, `basis`, `monthly` (label and 12 values), `stats` (2 to 4), `breakdown` (2 to 6 items), `ranking` (3 to 5 items), `milestones` (3 to 5 dated entries). The headline figure is the sum of the twelve monthly values. If the user has no source or counting basis, ask for it; do not invent one.

## Output

```text
<out>/
  poster-a3.png      3508 x 4960 px, A3 portrait at 300 dpi
  poster-a3.pdf      297 x 420 mm, one page, vector text
  poster-3x4.png     2160 x 2880 px feed poster (no milestone band)
  long-image.png     2160 px wide, height follows the content (adds a month table and a milestone list)
  wide-16x9.png      3840 x 2160 px slide or screen
  data-check.md      every printed figure: source or computed, formula, status
  data-check.csv     the same table for spreadsheets
  audit-report.md    status, axes, pages, warnings to review
  audit-report.json  the structured audit, DOM checks and file sizes
```

## What is checked (see `references/data-integrity.md`)

- Source figures are printed digit for digit; only thousands separators are added.
- Totals, shares and year-on-year changes are recomputed with exact decimal arithmetic. A stated total, share or change that disagrees blocks the poster and names both values (`TOTAL_MISMATCH`, `SHARE_MISMATCH`, `CHANGE_MISMATCH`).
- Bars start at 0 on a linear axis. A request for a truncated axis is refused (`AXIS_NOT_ZERO`); negative values are refused (`NUMBER_NEGATIVE`).
- Source and counting basis are required and printed on every format (`SOURCE_REQUIRED`).
- Dates: the period must sit inside the stated year, `as_of` cannot precede the period end, milestones must fall inside the period (`PERIOD_OUTSIDE_YEAR`, `AS_OF_BEFORE_PERIOD_END`, `MILESTONE_OUTSIDE_PERIOD`).
- Numbers written inside free text (subtitle, notes, milestones) that match no checked figure are listed for a manual check; they are not verified.
- After rendering, each page is checked in the browser for text outside the canvas, overlapping text, overflowing boxes and overlapping chart labels. A failed check stops the run and leaves no partial output.

No end date is built in: the year and all dates come from the brief. Before publishing, check the year, the period and any seasonal wording against that year's calendar. The fixed labels in the four languages are common standard wording; have them reviewed for local convention before you publish.

## Privacy

## Files in this skill

- `scripts/render.py`: the entry point (environment check,  logo path check, browser rendering, DOM audit, PDF check, atomic output).
- `scripts/core/__init__.py`, `scripts/core/assemble.py`: pure-function entry `assemble_year_in_data_poster`.
- `scripts/core/tokens.py`: moods, canvas presets, four-language labels.
- `scripts/core/guards.py`: guard codes with four-language messages, text safety.
- `scripts/core/figures.py`: brief validation and decimal figure checks.
- `scripts/core/charts.py`: SVG column chart, share ring, milestone ruler.
- `scripts/core/layouts.py`: page layouts and styles for the four formats.
- `scripts/core/report.py`: data-check table and audit report text.
- `scripts/_export_snapshots.py`: deterministic golden snapshots (`--export-snapshots <file>`).
- `scripts/_skill_environment.py`: environment check.
- `scripts/sk_env.py`, `scripts/sk_browser.py`, `scripts/sk_fonts.py`, `scripts/sk_assets.py`, `scripts/sk_workspace.py`: browser discovery, headless rendering, font lookup, safe asset slots, staged output.
- `references/brief-format.md`, `references/data-integrity.md`, `references/fonts.md`.
- `assets/brief.example.json`, `assets/brief.example.zh.json`, `assets/brief.example.ja.json`, `assets/brief.example.ko.json`.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
