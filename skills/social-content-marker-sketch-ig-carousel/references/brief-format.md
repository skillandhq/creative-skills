# Brief JSON Format & Copy Budgets

Save your brief as UTF-8 JSON (see `assets/brief.example.json` for a minimal runnable example).

## Top-Level Fields

| Field | Required | Notes |
|---|---|---|
| `lang` | yes | `en`, `zh`, `ja`, or `ko` |
| `palette` | no | `mint-paper` (default), `sunny-notepad`, `kraft-studio`, or `chalk-marker` |
| `handle` | yes | Real account handle such as `@skilland.app` (never invented) |
| `series` | no | Short series label shown on cover sticky note & closing footer |
| `topic` | yes | Core concept title |
| `cover` | yes | Object with `eyebrow`, `title`, `subtitle`, optional `hook_note`, `figure`, `icon` |
| `points` | yes | Array of `3–7` point objects (`0–18` when `--allow-extended` is passed, total `2–20` slides) |
| `summary` | yes | Object with `eyebrow`, `title`, `items` (one recap line per point), `cta_label`, `cta_title`, optional `cta_detail`, `figure` |
| `copy` | yes | Object with `instagram_caption`, `hashtags` (3–5), `threads_post` (<= 500 chars), `alt_texts` (exact length = total slides) |
| `sources` | when stats appear | Source citations backing any quantified figures (`%`, `x`, `k`, `M`, `倍`, `万`, etc.) |
| `allowed_numbers` | optional | Explicit numeric tokens verified by the user |
| `ai_disclosure` | optional | `{ "uses_photorealistic_ai_images": false, "note": "..." }` |

Wrap emphasized phrases in `*single asterisks*` inside titles or body copy to apply a slanted highlighter swipe.

## Point Slide Layouts (`points[].layout`)

1. **`sticky-callout`** (default): Main sketched concept card (`body`, optional `bullets` 1–4, optional circled `circle_word` stamp) + bottom stick figure, curved arrow, and taped sticky note (`sticky_label`, `sticky_note`).
2. **`compare-notes`**: Two side-by-side hand-drawn columns (`avoid_label` + `avoid_items` 1–3 with red X marks vs `prefer_label` + `prefer_items` 1–3 with accent checkmarks) + optional bottom sticky note.
3. **`sketch-steps`**: 2–3 stacked hand-drawn mini step boxes (`steps`: `{ "title", "detail", "icon" }`) connected by downward marker arrows + bottom sticky note & stick figure.
4. **`annotated-card`**: One sketched breakdown card (`card_title` + `annotations`: 2–4 objects `{ "badge", "label", "note" }`) + bottom stick figure and taped sticky note.

## Available Stick-Figure Poses (`figure`)

`pointing`, `lightbulb`, `magnifying`, `checklist`, `building`, `compare`, `celebrate`, `waving`

## Available Doodle Icons (`icon`)

`lightbulb`, `shield`, `checklist`, `folder`, `magnifier`, `rocket`, `compass`, `gear`, `globe`, `clock`, `book`, `sparkle`, `target`, `lock`, `layers`, `chat`, `pen`, `bookmark`, `code`, `chart`, `puzzle`, `arrow_loop`, `flag`, `heart_note`

## Copy Budgets (Enforced by `ms_brief.py`)

| Field | English (`en`) | CJK (`zh`, `ja`, `ko`) |
|---|---|---|
| `cover.title` | <= 72 chars | <= 46 chars |
| `cover.subtitle` | <= 150 chars | <= 90 chars |
| `points[].title` | <= 66 chars | <= 42 chars |
| `points[].body` | <= 230 chars | <= 140 chars |
| `points[].bullets[]` | <= 115 chars | <= 75 chars |
| `points[].sticky_note` | <= 135 chars | <= 85 chars |
| `summary.items[]` | <= 96 chars | <= 62 chars |
| `copy.instagram_caption` | line 1 <= 125 chars; total <= 2,200 chars | same |
| `copy.hashtags` | 3–5 tags, `#tag` format | same |
| `copy.threads_post` | <= 500 chars | <= 500 chars |
| `copy.alt_texts` | exact slide count; <= 140 chars recommended | same |
