# Brief Format (`brief.json`)

Write a UTF-8 JSON file and pass it to `scripts/render.py`. Keep titles crisp and preserve the speaker's exact claims, names, dates and numbers.

## Top-Level Fields

| Field | Type | Required | Notes |
|---|---|---|---|
| `talk_title` | string | Yes | Main talk or launch headline. Wraps cleanly up to 3 lines. |
| `speaker_name` | string | Yes | Primary speaker or team name. Can also come from `--profile`. |
| `chapters` | array (2–8) | Yes | List of chapter title strings or chapter objects. |
| `subtitle` | string | No | Supporting deck subtitle on the cover slide. |
| `kicker` | string | No | Short uppercase coordinate or series label in the top rail. |
| `speaker_role` | string | No | Speaker title or role. |
| `organization` | string | No | Company, studio or conference organization. |
| `event_name` | string | No | Conference, launch event or meetup name (also used in footer). |
| `date_venue` | string | No | Date and city/venue line. |
| `agenda_title` | string | No | Overrides localized `AGENDA` heading. |
| `transitions` | boolean | No | Insert numbered chapter-progress beat slides between chapters (`false` default). |
| `palette` | string | No | `signal-red` (default), `cobalt-dark`, or `warm-orange`. |
| `variant` | string | No | Cover/divider composition: `A` (4+8 asymmetric), `B` (top band + 5+7), or `C` (signal rail). |
| `seed` | integer | No | Deterministic layout seed `1..999999`. |
| `size` | string | No | `16:9` (default), `4:3`, or `both`. |
| `stage_safe` | string | No | `none` (default), `subtitles`, `ultrawide-21x9`, or `ultrawide-32x9`. |
| `output_language` | string | No | `en`, `zh`, `ja`, or `ko`. |
| `brand` | object | No | `{ "accent": "#RRGGBB", "logo": "path.png", "logo_alt": "..." }`. **Strictly one accent color:** multi-accent fields (`secondary_accent`, `accent2`, `extra_colors`, >1 item in `accents`) are rejected; contrast against canvas must be ≥ 3.0:1. |
| `portrait` | string | No | Path to PNG/JPEG speaker portrait. Requires `"portrait_permission": true` confirming written consent; omit to use the clean geometric monogram placeholder. |
| `portrait_permission` | boolean | Conditional | Required (`true`) whenever `portrait` is provided. |
| `portrait_focus` | `[x, y]` | No | Crop focal point from `0.0` to `1.0` (default `[0.5, 0.35]`). |
| `closing` | boolean or object | No | `true` (default), `false` (omit), or object with `title`, `subtitle`, `cta`, `contact`, `qr_label`, `qr_url`, `qr_image`, `qr_alt`, `notes`. |
| `cover_notes` | string | No | Custom speaker notes for slide 1. |

## Chapter Object (`chapters[]`)

```json
{
  "title": "Find Skills by Scene",
  "prompt": "Why should real work start from a scenario instead of a blank prompt?",
  "notes": "Optional custom speaker notes for the chapter divider.",
  "slides": [ ... ]
}
```

Each chapter holds 0 to 6 content slides.

## Content Slide Types (`chapters[].slides[]`)

1. **`thesis`** — Single high-impact core claim:
   - Required: `title`.
   - Optional: `kicker`, `support`, `footnote`, `notes`.
2. **`speaker`** — Speaker or guest profile with portrait rights guard:
   - Required: `speaker_name` (or `title`), `points` (2–4 concise bio bullets).
   - Optional: `speaker_role`, `organization`, `title`, `quote`, `image` + `image_alt` + `image_permission: true` (omit `image` to render the Swiss geometric monogram), `notes`.
3. **`quote`** — Full-grid guest quote:
   - Required: `quote`.
   - Optional: `attribution`, `context`, `kicker`, `notes`.
4. **`compare`** — Asymmetric 5+7 two-column comparison:
   - Required: `title`, `columns` (exactly 2 objects, each with `heading`, `body` of 1–5 items, optional `number`).
   - Optional: `highlight_index` (`0` or `1`, default `1`), `kicker`, `notes`.
5. **`timeline`** — Horizontal Swiss milestone timeline:
   - Required: `title`, `steps` (3–5 objects, each with `heading`, optional `date`, `detail`).
   - Optional: `kicker`, `notes`.
6. **`architecture`** — Modular numbered block diagram with connectors:
   - Required: `title`, `blocks` (2–4 objects, each with `heading`, `body`, optional `number`, `highlight`).
   - Optional: `support`, `footnote` (rendered as bottom foundation strip), `kicker`, `notes`.
7. **`metrics`** — Key milestone big numbers separated by vertical hairlines:
   - Required: `title`, `metrics` (1–4 objects, each with `value`, `label`, optional `detail`, `highlight`).
   - Optional: `footnote`, `kicker`, `notes`.
