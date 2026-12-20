# Brief Format Reference — Dashboard Panels Data Report Deck (PPT-155)

`scripts/render.py` accepts a UTF-8 JSON brief (and an optional `--csv metrics.csv` file to supply/override KPI rows). See `assets/brief.example.json` for a complete 10-slide dataset.

## Top-Level Fields

| Field | Required | Description |
|---|---|---|
| `title` | Yes | Report main title (Cover Slide 1) |
| `subtitle` | No | Concise analytical subtitle |
| `organization` | No | Organization / business unit label |
| `report_code` | No | Short report identifier badge (e.g. `ANA-2026-Q3`) |
| `period` | Recommended | Reporting window (e.g. `FY2026 Q3`). If omitted, explicitly flagged in red on Slide 8 and `data-audit.csv/md`. |
| `source` | Recommended | Authoritative data source. If omitted, explicitly flagged in red with zero silent fabrication. |
| `presenter` | No | Author / analytics team name |
| `output_language` | No | `en` (default) or `zh` |
| `theme` | No | `slate-analytics` (default), `obsidian-terminal`, or `ivory-executive` |
| `size` | No | `16:9` (default) or `4:3` |
| `executive_abstract` | No | 2–3 sentence executive summary shown on Slide 1 |
| `kpi_takeaway` | No | Headline insight banner shown on Slide 2 |
| `metrics` | Yes (≥2) | Array of 2–8 KPI objects (Slide 2 & Slide 8) |
| `trend_chart` | No | Multi-series `line` trend chart config (Slide 3) |
| `structure_chart` | No | `stacked_column` or `column` regional/channel mix chart (Slide 4) |
| `funnel` | No | 2–5 step conversion funnel (Slide 5 left) |
| `retention` | No | Retention cohort heatmap matrix (Slide 5 right) |
| `variance` | No | Positive/negative variance attribution factors (Slide 6) |
| `segments` | No | Dual-panel `left` vs `right` segment deep-dive (Slide 7) |
| `recommendations` | No | Up to 5 prioritized actions with `impact_score` & `feasibility_score` (1–10) for 2×2 matrix (Slide 9) |
| `conclusions` | No | Up to 3 verdict bullets (Slide 10 left) |
| `roadmap` | No | Up to 3 30/60/90-day milestones (Slide 10 top-right) |
| `decisions` | No | Up to 3 decision/approval asks (Slide 10 bottom-right) |

## KPI Object (`metrics[]`)

```json
{
  "id": "return_rate",
  "name": "Return Rate",
  "unit": "%",
  "current": 6.85,
  "prior": 5.50,
  "target": 5.60,
  "decimals": 2,
  "higher_is_better": false,
  "is_rate": true,
  "basis": "Returned units / total shipped units",
  "sparkline": [5.40, 5.50, 5.90, 5.65, 5.80, 6.85],
  "sparkline_labels": ["25Q2", "26Q3"],
  "note": "Ceramic batch #C14 breakage drove Q3 spike.",
  "stated_delta": 1.35
}
```

- Set `higher_is_better: false` for metrics where lower values are favorable (return rate, churn, CAC, defect rate, unit cost).
- Set `is_rate: true` for percentage/rate metrics so deltas display in percentage points (`pp`).
- Optional `stated_delta` or `stated_pct_change` triggers strict arithmetic verification: mismatches exit with code `2` and write zero files.

## Optional `--csv metrics.csv` Columns

`id,name,unit,current,prior,target,decimals,higher_is_better,basis,note`
