# Brief format

The brief is one JSON file inside the workspace. Screenshot paths are relative to the brief (or absolute inside the workspace). PNG, JPG and WebP are read.

| Field | Required | Meaning |
|---|---|---|
| `site.name` | yes | Site or project name shown in the caption bar and on the showcase images (up to 40 characters; CJK counts double) |
| `site.url` | no | Address shown as plain text, without the protocol, for example `sorrel.example` |
| `site.tagline` | no | One line shown during the opening shot (up to 120) |
| `site.closing` | no | One line for the last shot and the last subtitle cue (up to 120) |
| `rights.ownOrPermitted` | yes, `true` | You own the site or may show the work |
| `rights.thirdPartyCleared` | yes, `true` | Third-party photos, logos and fonts inside the page may be shown |
| `privacy.personalDataChecked` | yes, `true` | You looked for personal data in every screenshot |
| `redact` | no | Up to 40 items `{"page": 1, "rect": [x, y, width, height]}` in screenshot pixels; covered with mosaic locally |
| `regionsConfirmed` | yes for a full render | Set to `true` after the user has seen `region-check.png` |
| `pages` | yes, 1–4 | `{"file": "...", "label": "...", "url": "...", "frame": "auto", "bodyTextPx": 16}` |
| `regions` | yes, 3–4 | `{"page": 1, "rect": [x, y, width, height], "title": "...", "note": "..."}` |
| `lang` | no | `en` (default), `zh`, `ja`, `ko` |
| `style` | no | `studio` (default), `drafting`, `graphite` |
| `durationSec` | no | 15–40, default 24 |
| `fps` | no | 30 (default) or 24 |
| `ratios` | no | `"all"` (default), `"16:9"`, `"9:16"` |
| `skipShots` | no | `["skim"]`, `["edge"]` or both; the tour must keep 6–8 shots |
| `stopTiltDeg` | no | Tilt kept at reading stops, 0–30, default 0 |
| `brandProfile.primary` | no | Brand colour as `#RRGGBB`; lightness is adjusted until it reaches 4.5:1 on the caption card |
| `demo` | no | `true` marks the audit report as demo data |

## Pages

- A full-page capture at least 320 px wide and no more than 12 times taller than wide. Crop longer pages into two screenshots.
- `frame`: `auto` gives a phone frame to captures up to 900 px wide and a browser frame to wider ones; set `browser` or `phone` to decide yourself.
- `bodyTextPx`: the size of the page's body text measured in screenshot pixels (a 16 px font captured at 2x is 32). It drives the legibility check; when left out, common sizes are assumed.
- Together the screenshots may hold up to 160 megapixels.

## Regions

- `rect` is in screenshot pixels, at least 12% of the page width wide. Frame one block, not the whole page: a tighter region reads larger.
- `title` up to 48 and `note` up to 120 characters (CJK counts double). The caption must also be readable in the time the stop lasts; the message tells you how long it needs.
- The first regions are visited in order; the last region is the target of the fast push.
- Length needed: 7 shots need about 17 s, 8 shots about 19 s; 15 s works with 3 regions and one optional shot left out.

## Confirming regions

Run with `--preview-only` first. `region-check.png` shows every rectangle with its number on small copies of the screenshots, with masks marked by a crossed box. Show it to the user, adjust, then set `regionsConfirmed` to `true`.
