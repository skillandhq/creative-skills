# Brief Format & Data Validation Rules

Every carousel is generated from a UTF-8 JSON brief (`assets/brief.example.json` is a complete 8-page runnable example).

## Top-level fields

- `slug`: URL-safe identifier used in the output PDF filename (`<slug>_<lang>_<size>.pdf`).
- `lang`: `"en"`, `"zh"`, `"ja"`, or `"ko"` (default `"en"`).
- `theme`: `"corporate-navy"` (default), `"slate-executive"`, or `"oxford-gold"`.
- `size`: `"4x5"` (`1080×1350`, default) or `"1x1"` (`1080×1080`).
- `series_label`, `issue`, `organization`: Institutional masthead and footer metadata.
- `sample_notice` (optional): Visible label appended to cover eyebrow when demonstrating fictional or sample datasets.
- `author`: `{ "name", "role", "org", "handle" }` (`name` required).
- `assets` (optional): `{ "org_logo": "relative/path.png", "author_avatar": "relative/path.jpg" }`. Paths are validated strictly within the current workspace or brief directory (`Path.resolve().is_relative_to`) before local base64 binding.
- `sources`: **Required non-empty list** of `{ "id": "S1", "name": "...", "year": "2026", "sample_n": "n = 640" }`. Every entry must contain a non-empty `name` and a `year` containing a 4-digit year.

## Slide sections (6–10 pages total)

1. `cover`: `{ "eyebrow", "title", "subtitle", "metrics": [{ "label", "value", "note" }] }` (up to 3 headline metrics).
2. `summary`: `{ "title", "thesis", "source_id", "insights": [{ "num", "tag", "metric", "headline", "detail" }] }` (2–4 cards, top 3 rendered).
3. `charts`: **2–5 chart objects** (total slides = `4 + len(charts)`, i.e., 6–9 slides). Every chart MUST include:
   - `kind`: one of `"grouped_bar"`, `"trend_line"`, `"share_hbar"`, `"quadrant_matrix"`.
   - `title`, `subtitle`, `takeaway`, `exhibit` (e.g. `"EXHIBIT 01"`).
   - `unit`: **required non-empty string** (`"%"`, `"$M"`, `"days"`, `"index"`, `"pts"`, `"mixed"`).
   - `source_id` (matching `sources[].id`) OR inline `source` + `year` (4-digit year required). Missing attribution immediately blocks rendering.
4. `actions`: `{ "title", "subtitle", "source_id", "items": [{ "priority", "owner", "title", "detail", "target" }] }` (2–4 items).
5. `closing`: `{ "title", "prompt", "cta_note" }` — automatically appends the full registered `sources` compendium.
6. `post`: `{ "document_title", "hook_line_1", "hook_line_2", "body_bullets", "closing_question", "hashtags" }`:
   - Fold hook (`hook_line_1` + `hook_line_2`) ≤ 210 chars; full post ≤ 3,000 chars; 3–5 hashtags; engagement bait and Chinese absolute ad claims are blocked.

## Chart archetypes & exact Decimal checks

- **`grouped_bar`**: `series` (1–3 `{ "name", "role": "primary"|"secondary"|"tertiary" }`) + `categories` (2–6 `{ "label", "values": [...], "stated_delta", "delta_suffix", "focal" }`). Supports negative bars with zero baseline. If `stated_delta` is supplied, `Decimal(values[-1]) - Decimal(values[0])` must match exactly at the stated decimal places.
- **`trend_line`**: `periods` (3–12 labels) + `series` (1–3 `{ "name", "role", "values": [...], "stated_delta" }`) + optional `milestone: { "period_index", "label" }`. Supports negative trends and verifies `stated_delta == values[-1] - values[0]`.
- **`share_hbar`**: `mode: "share"` (`sum_to_100: true`, default) or `"ranked"`, optional `stated_total`, optional `benchmark: { "value", "label" }`, and `items` (2–7 `{ "label", "value", "focal" }`). In `share` mode, item values must sum to `100%` (within `±0.2` rounding tolerance) and match `stated_total` when given.
- **`quadrant_matrix`**:
  - `subtype: "quadrant"`: `x_label`, `y_label`, `quadrants` (4 corner labels: TL, TR, BL, BR), `points` (3–10 `{ "label", "x": 0..100, "y": 0..100, "focal" }`).
  - `subtype: "matrix"`: `columns` (3–5 `{ "label", "align": "left"|"right", "bar": bool, "max": number }`), `rows` (3–6 `{ "cells": [...], "bar_value": number, "focal": bool }`).
