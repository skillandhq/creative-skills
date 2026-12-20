# Brief & Brand Profile Schema (`liquid-morph`)

All inputs are local files read **only after** `--check-env` passes and `--check-env` obtains a licensed .

## JSON Brief Fields

| Field | Type | Required | Default | Limits / Notes |
|---|---|---|---|---|
| `brand_name` | string | Yes (or via `brand_profile`) | — | Max 42 Latin chars or 20 CJK chars |
| `logo` | path string | Yes (unless `logo_dark`/`logo_light` or `brand_profile`) | — | User's own `.svg`, `.png`, `.webp`, or `.jpg` (relative to brief file) |
| `logo_dark` | path string | Optional | — | Dedicated mark used verbatim on dark stage and `alpha-for-dark` |
| `logo_light` | path string | Optional | — | Dedicated mark used verbatim on light stage and `alpha-for-light` |
| `tagline` | string | Optional | `""` | Max 72 Latin chars or 32 CJK chars |
| `url` | string | Optional | `""` | Max 48 Latin chars or 36 CJK chars; rendered in a rounded glass capsule |
| `accent` | `#RRGGBB` | Optional | Style theme default | Auto-calibrated along hue if WCAG contrast < `4.6:1` |
| `accent_secondary` | `#RRGGBB` | Optional | Auto `+32°` hue companion | Second hue for two-tone liquid metaball gradient |
| `brand_profile` | path string | Optional | — | Path to a `skilland.brand-profile/1` JSON file (CLI/brief fields override) |
| `usage` | `"intro" \| "outro" \| "both"` | Optional | `"intro"` | Role hint recorded in storyboard and report |
| `ending` | `"auto" \| "exit" \| "hold"` | Optional | `"auto"` | `auto` uses symmetrical liquid exit (`alpha_max == 0` at final frame); `hold` freezes final brand hold |
| `duration_sec` | number | Optional | `4.0` | Strictly `3.0` to `6.0` seconds (90–180 frames @ 30 fps) |
| `ratios` | array or CSV string | Optional | `["16:9", "1:1"]` | Any combination of `16:9`, `1:1`, `9:16` |
| `themes` | array or CSV string | Optional | `["dark", "light"]` | `dark`, `light`, or both |
| `alpha` | boolean | Optional | `true` | Export transparent-background video overlays |
| `alpha_format` | `"webm" \| "mov" \| "both"` | Optional | `"webm"` | `webm` = VP9 `yuva420p`; `mov` = ProRes 4444 `yuva444p10le` |
| `logo_adapt` | `"auto" \| "plate" \| "monochrome" \| "none"` | Optional | `"auto"` | `auto` inverts low-contrast monochrome marks and places a rounded contrast plate under low-contrast multicolor marks |
| `logo_has_name` | `"auto" \| true \| false` | Optional | `"auto"` | `auto` treats logos with `width/height >= 2.15` as horizontal wordmarks |
| `show_brand_name` | `"auto" \| true \| false` | Optional | `"auto"` | `auto` hides duplicate text when `logo_has_name` is true |
| `language` | `"en" \| "zh" \| "ja" \| "ko"` | Optional | `"en"` | Stops if CJK text is passed under `"en"` so CJK fonts are explicitly verified |
| `seed` | integer `0–9999` | Optional | `0` | Deterministically varies droplet orbital angles and stage blob composition |

Unrecognized fields in `brief.json` are safely ignored and reported in `reveal-report.json` (`notes`).

## `skilland.brand-profile/1` Precedence

When `--profile` or `brand_profile` is provided:
1. CLI flags (`--brand-name`, `--accent`, `--logo`, ...) take highest precedence.
2. Explicit fields in `brief.json` override the profile.
3. Profile fields fill any remaining gaps:
   - `brand.name.<lang>` -> `brand.name.en` -> `brand_name`
   - `brand.tagline.<lang>` -> `brand.tagline.en`
   - `colors.accent` -> `accent` -> `brand_accent`
   - `signature.url` -> `url`
   - `logo_file` -> `logo` -> `wordmark.files.svg` -> `wordmark.files.png_1024` (and `wordmark.files.svg_reversed` -> `logo_dark`), resolved relative to the profile directory.
