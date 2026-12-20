# Brief Format & CLI Reference (`VID-227`)

## Required & Optional `brief.json` Fields

| Field | Required | Notes |
|---|---|---|
| `product` | Yes | Product or release name (e.g. `"LumenFlow"`). |
| `headline` | Recommended | Keynote opening headline (defaults to `"Introducing <product>"`). |
| `tagline` | Yes | Concise 1-sentence value proposition for Scene 1. |
| `url` | Yes | Release or landing page URL shown in Scene 6 outro badge. |
| `screens` | Yes (or `--screen`) | Array of 1–2 local UI screenshot paths inside the current workspace (PNG/JPG/WebP/SVG; raster images must be `>= 640×360`). |
| `problemPoints` | Yes | 1–3 factual before-state workflow friction points (no competitor bashing). |
| `shiftPoints` | Yes | 1–3 factual after-state improvements delivered by the release. |
| `features` | Yes (2 items) | Two UI showcase objects: `{ badge, title, detail, windowTitle, callouts[1..3], caption }`. |
| `metrics` | Yes (2–4 items) | Strictly brief-supplied verified numbers: `{ value, label, note }`. Verified 100% by `sk_numbers.py`. |
| `version` / `releaseDate` | Optional | Shown as frosted glass metadata pills in Scene 1 and Scene 6. |
| `problemTitle` / `shiftTitle` | Optional | Custom headers for Scene 2 contrast panels. |
| `metricsTitle` / `metricsSub` | Optional | Custom heading and footnote for Scene 5. |
| `ctaTitle` / `ctaLabel` / `availability` | Optional | Scene 6 outro copy and CTA pill label. |
| `sceneCaptions` | Optional | 6 custom subtitle lines (1 per scene); auto-derived from brief fields when omitted. |
| `logo` | Optional (or `--logo`) | Local SVG/PNG/WebP product mark inside workspace. |
| `bgm` | Optional (or `--bgm`) | Local MP3/WAV/M4A/AAC/OGG/FLAC audio inside workspace (user must hold commercial rights). |
| `ai_generated_screens` | Optional | Boolean; when `true`, adds platform AI-visual disclosure notice in `audit-report.md/.json`. |
| `theme` / `accent` / `lang` / `aspects` / `duration` / `fps` | Optional | Overridable via CLI flags. |

## Duration Rules

- Standard launch film `--duration`: strictly `30.0` to `60.0` seconds (default `36.0s`). Values outside `[30, 60]` exit with code `2` and zero partial outputs.
- Optional compact preview `--preview-seconds`: `12.0` to `20.0` seconds for fast review cuts or short portal demos.

## Key CLI Flags (`scripts/render.py`)

- `--check-env`: Offline tool check (0 reads, 0 license calls).
- `--check-env --agent <codex|cursor|claude-code|unknown>`: Verify license online and print .
- `--brief <path> --out <empty-dir> --agent <agent>`: Run formal 3-stage pipeline.
- `--aspects 16x9,9x16,1x1`: Subset or all 3 ratios.
- `--theme arctic-glass|aurora-obsidian|sunset-prism` and `--accent #RRGGBB`.
- `--lang en|zh|ja|ko`, `--fps 24|30`, `--crf 16..28`.
- `--strict-privacy`: Block with exit code `2` and 0 outputs if any high/medium privacy finding appears in brief text.
- `--redact-sensitive-text`: Auto-mask high-severity secrets (`sk-...`, passwords, DB URIs) with `[REDACTED]`.
- `--preview-only`: Skip FFmpeg MP4 encoding; still deliver Cover PNGs, interactive `preview.html`, storyboard, SRT/ASS subtitles, audit report, and `project/`.
- `--export-snapshot <path>`: Export deterministic pure-core golden JSON snapshots offline.
