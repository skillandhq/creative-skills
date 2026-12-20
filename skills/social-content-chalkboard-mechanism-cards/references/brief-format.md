# Brief JSON Format & Mechanism Integrity Rules

Write your input brief as UTF-8 JSON inside your personal workspace. Pass it to `scripts/render.py` only after `--check-env` and `--check-env`.

## Top-Level Fields

| Field | Type | Required | Description |
|---|---|---|---|
| `title` | string | Yes | Main chalkboard title explaining the mechanism. |
| `subtitle` | string | No | Concise one-line subtitle shown beneath the chalk underline. |
| `lang` | string | No | `en` (default), `zh`, `ja`, or `ko`. |
| `theme` | string | No | `classic-slate` (default), `charcoal-studio`, or `midnight-lecture`. |
| `ratios` | string[] | No | Subset of `["16x9", "3x4", "4x5", "1x1"]` (default all four). |
| `series` | object | No | `{"name": "Series Name", "issue": 1}` shown in top eyebrow and issue chip. |
| `handle` | string | No | Footer handle/domain shown on the bottom right of the legend bar. |
| `logo` | string | No | Optional local PNG/JPG/SVG logo path inside your workspace (bound locally via `data-asset-id`). |
| `source_text` | string | No | Full reference explanation. When provided, every part name (or `aka` alias) must appear in it. |
| `sources` | array | Yes | At least 1 object: `{"id": 1, "title": "...", "publisher": "...", "date": "YYYY-MM"}`. |
| `parts` | array | Yes | 3 to 8 component objects (see below). |
| `links` | array | Yes | 2 to 10 causal or feedback edge objects (see below). |
| `recap` | string[] | No | 2 to 4 concise key takeaways for the closing card. |
| `cta` | string | No | Optional closing call-to-action banner on the recap card. |

## `parts[]` Object

- `id` (required, unique): stable identifier referenced by `links[].from` and `links[].to`.
- `name` (required): exact component display name verified in the SVG and `mechanism-audit.json`.
- `aka` (optional string[]): accepted aliases when matching against `source_text` or `quote`.
- `role` (required): concise description of what this component does.
- `kind` (optional): `input`, `process`, `control`, `output`, or `store` (controls chalk color and legend group).
- `icon` (optional): one of `repo`, `shield`, `globe`, `folder`, `sensor`, `gear`, `valve`, `bolt`, `cpu`, `database`, `loop`, `spark`.
- `source_ids` (optional int[]): citation IDs referencing `sources[].id`.

## `links[]` Object

- `from` / `to` (required): must match declared `parts[].id` (unknown IDs fail with `[dangling_node]`).
- `label` or `verb` (required): short action phrase drawn on the chalk arrow pill.
- `condition` (optional): trigger or guard condition shown on the pill / mini-diagram.
- `detail` (optional): full sentence shown on the step-by-step breakdown card.
- `kind` (optional): `causal` (solid arrow) or `feedback` (dashed coral arrow; auto-inferred when `to` precedes `from`).
- `self_loop` (optional bool): must be explicitly `true` whenever `from == to`, otherwise blocked with `[undeclared_self_loop]`.
- `quote` (optional): supporting sentence checked against passive-voice reversals (`A is driven by B` / `A由B驱动` when edge says `A -> B` fails with `[reversed_causal_direction]`).
- `source_ids` (optional int[]): citation IDs referencing `sources[].id`.
