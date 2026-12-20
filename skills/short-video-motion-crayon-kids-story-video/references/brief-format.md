# Brief JSON Format (`brief.json`)

Top-level fields:

| Field | Type | Required | Description |
|---|---|---|---|
| `title` | string | Yes | Story title (shown on cover, storyboard, and HTML preview). |
| `series` | string | No | Series or show badge in top-left pill (default: `Crayon Story Time`). |
| `dateline` | string | No | Short uppercase storybook tag on the cover (default: `STORYBOOK`). |
| `lang` | string | No | Primary language: `en`, `zh`, `ja`, or `ko` (default: `en`). |
| `palette` | string | No | `drawing-pad` (default), `cream-sketch`, or `sky-notebook`. |
| `accent` | string | No | Optional 6-digit hex accent color override (auto-calibrated to `>= 4.5:1` on paper). |
| `seed` | integer | No | Deterministic seed for crayon stroke wobble and card tilt (default: `0`). |
| `allow_short` | boolean | No | Allow total duration `< 30 s` for quick drafts or short clips (default: `false`). |
| `audio` | object | No | Optional `{"file": "music.mp3", "license_confirmed": true}`. Silent by default; `license_confirmed: true` is mandatory if `file` is set. |
| `sources` | array | For facts | List of `{"id": "S1", "title": "...", "author": "...", "year": "2024", "reference": "..."}`. |
| `scenes` | array | Yes | 3 to 8 scene objects totaling 30–90 seconds (unless `allow_short: true`). |

## Scene Object Fields

| Field | Type | Description |
|---|---|---|
| `id` | string | Short unique scene ID (e.g. `cover`, `rain`, `steps`, `end`). |
| `layout` | string | One of `story_cover`, `picture_page`, `wonder_fact`, `two_sides`, `three_steps`, `story_end`. |
| `kicker` | string | Short chapter or page label (e.g. `PAGE 02`). |
| `heading` | string | Required scene headline. |
| `accent_word` | string | Optional exact word/phrase inside `heading` highlighted in the crayon accent color. |
| `subtitle` | string | Subheadline (cover) or illustration caption (`picture_page`). |
| `body` | string | On-screen story paragraph (`picture_page`, `wonder_fact`). |
| `narration` | string | Required spoken/subtitle narration text in primary language. |
| `subtitles` | object | Optional translations for extra SRT export, e.g. `{"zh": "...", "ja": "...", "ko": "..."}`. |
| `props` | array | 1 to 3 prop keys from `references/props.md` (default: `["open_storybook"]`). |
| `image` | string | Optional local original illustration path; requires `original_confirmed: true` and must never contain real child portraits or copyrighted IP. |
| `margin_note` | string | Short hand-lettered crayon remark beside a yellow star. |
| `duration` | number | Optional duration in seconds (auto-estimated from narration reading speed; `story_end` minimum `4.0 s`). |
| `facts` | array | `[{"claim": "...", "source_id": "S1"}]` mapping factual claims to `sources`. |
| `fictional_story` | boolean | Set `true` on purely imaginative story scenes that mention numbers/ages without external facts. |

### Layout-Specific Fields

- `wonder_fact`: `stat_value` (e.g. `"80%"`, `"365"`), `stat_unit` (e.g. `"DAYS"`), `stat_label`, `chips` (up to 3 short badges).
- `two_sides`: `left_title`, `left_points` (up to 3 strings), `right_title`, `right_points` (up to 3 strings), `mid_badge` (default `"VS"`), `winner_side` (`"left"` or `"right"`).
- `three_steps`: `steps` (up to 3 objects `{"title": "...", "text": "..."}` or strings).
- `story_end`: `takeaway` (closing one-line lesson or moral). Automatically displays up to 4 registered `sources`.
