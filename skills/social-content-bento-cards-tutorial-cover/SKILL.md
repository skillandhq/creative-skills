---
name: social-content-bento-cards-tutorial-cover
description: "便当格卡片教程视频封面：给标题、步骤和截图，一次出 16:9、9:16、3:4 三画幅便当格封面，避开角标与按钮，附小图可读性报告。Make Bento-grid tutorial covers (16:9, 9:16, 3:4) with safe zones and mobile readability checks."
license: Apache-2.0
compatibility: "Python 3.9+ with Pillow, Microsoft Edge or Google Chrome, and the free SIL OFL fonts in references/fonts.md. Windows, macOS and Linux. The local execution check makes one HTTPS call per task."
metadata:
  pack: social-content
  version: "0.9.0"
  author: Skilland
---

# Bento Cards Tutorial Video Cover

Turns a tutorial title, step count or outcome summary, and one or two key screenshots into a modular Bento Grid set of video covers across three ratios: 16:9 for YouTube (`1920x1080`, or `3840x2160` 4K with `--scale 2`), 9:16 for YouTube Shorts, Reels and Douyin (`1080x1920`, or `2160x3840`, with core cards seated inside the center 3:4 crop), and 3:4 for WeChat Channels and RedNote (`1080x1440`, or `2160x2880`). Each cover arranges asymmetric rounded tiles — hero headline tile, accent step-count tile, framed screenshot or step-grid tile, dark outcome bar, and highlight/tool chips — inside verified platform safe zones, then exports a combined `preview-check.png` and `readability-check.md` verifying phone list legibility on light and dark backgrounds.

## When to use

- Use: "Make Bento-card tutorial covers in 16:9, 9:16 and 3:4 from this app screenshot", "Create a YouTube 4K and Shorts Bento cover set for my 3-step workflow walkthrough", "给这期软件教程做便当格卡片风横竖封面，突出步骤数和结果，避开角标和按钮", "把这两张工具截图做成深色便当格教程封面，并检查手机小图可读性".
- Use: recurring tutorial channels reusing one `channel-profile.json` across episodes, or screenshot-free typographic step-grid covers (`no_screenshot: true`) with 2 to 4 numbered workflow steps.
- Not for: frosted-glass bokeh covers (use `social-content-frosted-glass-tutorial-cover`), multi-style vertical-only covers (`social-content-vertical-video-covers`), YouTube-only A/B/C ideation (`social-content-youtube-thumbnail-studio`), or video editing.

## Check tools on first use

Run the offline environment check first. It runs 100% locally offline with no network or account required.

```text
python "<skill folder>/scripts/render.py" --check-env --lang en
```

Pass `--lang zh`, `ja` or `ko` when rendering Chinese, Japanese or Korean covers, `--browser "<path>"` when Chrome or Edge is installed in a custom path, and `--fonts-dir "<folder>"` for fonts stored outside OS font directories.

| Tool | Used for | How it is found |
|---|---|---|
| Python 3.9+ | runs the Skill | the interpreter running the command |
| Pillow | loads, redacts and crops screenshots, measures small-size contrast, exports JPG | the same interpreter |
| Microsoft Edge or Google Chrome | renders HTML/CSS/SVG Bento grids to PNG offline in a throwaway profile | standard install locations and `PATH`; override with `--browser` |
| Free SIL OFL fonts in `references/fonts.md` | four-language headlines, badges, chips and reports | `--fonts-dir`, workspace `./fonts`, then OS font folders |

After the user agrees, install missing items in a separate step while reusing existing installations:

- Missing Python: check `py -3 --version` (Windows) or `python3 --version` (macOS/Linux); otherwise guide the user to python.org or Microsoft Store.
- Missing Pillow: run `python -m pip install --user Pillow` with the same interpreter.
- Missing browser: Edge ships with Windows; elsewhere install Chrome or Edge from the vendor site.
- Missing fonts: download the needed family from the official Google Fonts page listed by the check. Without admin rights, unzip into `./fonts` inside the workspace or install for the current user only.

Rerun `--check-env` in the same workspace and continue once all tools are reported ready.

## Run locally

Help, static previews may be opened directly. Before reading the brief, screenshots or any user material, start one task from the user's writable workspace:

Supported and tested first: Codex and Cursor on Windows. macOS and native Claude Code on Windows are still to be verified.

Reuse the printed task ID across every run for the same video cover (brief check, initial render, theme or variant tweaks, `--scale 2` 4K export):

```text
python "<skill folder>/scripts/render.py" brief.json --out covers-out --lang en
```

## Information needed

| Information | Required | Default / If missing |
|---|---|---|
| Exact tutorial video title (`topic`) | yes | Ask. Do not invent or exaggerate the title |
| Cover headline (`text.main`) | yes (if `topic` exceeds limits) | Up to 7 English words or 14 CJK chars; use `|` for manual breaks |
| Step count or outcome (`text.badge` / `text.outcome`) | at least one | Ask for the step count (e.g. `3 STEPS`) or clear outcome summary |
| Duration, highlights or tools (`text.duration`, `highlights`, `tools`) | no | Optional modular Bento chips (up to 4 highlights, 3 tool badges) |
| Tutorial screenshot(s) (`screenshots`) | yes, unless `no_screenshot: true` | Ask for 1-2 crisp UI/app screenshots (>= 450 px short side), or confirm `no_screenshot: true` with 2-4 `steps` |
| Screenshot source (`source`) | yes (with screenshots) | Must be `own`, `licensed`, or `permitted`. Refuse film/TV stills, game clips and other creators' videos |
| People, marks & private info (`people`, `redact`, `cutout`) | when present | Confirm consent (`self`/`consented`) for people; mark strangers, third-party trademarks and private emails/keys to blur |
| Formats (`--formats`) | no | `16x9,9x16,3x4` (all three) |
| Theme (`--theme`) | no | `studio-light` (light); also `warm-paper` (warm light) and `obsidian-dark` (dark) |
| Layout variant (`--variant`) | no | `A` (left narrative + right preview); `B` (top headline + wide lower preview) |
| Language (`--lang`) | no | Auto-detected from text (`en`, `zh`, `ja`, `ko`) |
| Resolution (`--scale`) | no | `1` (`1920x1080` / `1080x1920` / `1080x1440`); `2` for YouTube 4K (`3840x2160`) and Shorts `2160x3840` |

Ask for all missing items in a single concise message with recommended defaults.

## Steps

1. Run `--check-env` with the target `--lang`. Resolve any missing tools or fonts before continuing.
2. Run `--check-env` and keep the returned. Only after approval, read the user's brief and screenshots.
3. Author the JSON brief following `references/brief-format.md`. Set `focus` around the key tutorial UI, mark `redact` boxes over private data or third-party logos, and tag every visible person (`self`, `consented`, or `stranger`).
4. Run `--check-brief` to validate word limits, clickbait/absolute-claim guards, backed numbers, rights declarations, glyph coverage and screenshot dimensions before rendering.
5. Run the render with ` --out <folder>`. The engine renders every requested format, verifies zero keepout/safe-area overlaps, measures contrast (`>= 3.5:1`) and text height at mobile list sizes, exports PNG and JPG (`<= 2 MB`), and generates `<slug>_preview-check.png`, `readability-check.md`, `cover-run.json`, and `channel-profile.json`.
6. If any format fails layout or readability checks (exit 1), nothing is published. Shorten `text.main`, refine `|` line breaks, try `--variant B`, or supply a sharper screenshot, then rerun with the same.
7. Open `<slug>_preview-check.png`, `readability-check.md`, and each rendered cover at target size to confirm Bento card balance, step/outcome legibility, and clear keepouts.
8. Deliver the output folder and clearly note that these are drafts for manual upload in YouTube Studio, Shorts, Reels, Douyin, WeChat Channels or RedNote, reminding the user to confirm portrait consent and platform overlay placement before publishing.

## Output

```text
covers-out/
  <slug>_16x9_<lang>.png         1920x1080 (or 3840x2160 with --scale 2)
  <slug>_16x9_<lang>.jpg         JPG <= 2 MB
  <slug>_9x16_<lang>.png         1080x1920 (or 2160x3840 with --scale 2)
  <slug>_9x16_<lang>.jpg         JPG <= 2 MB
  <slug>_3x4_<lang>.png          1080x1440 (or 2160x2880 with --scale 2)
  <slug>_3x4_<lang>.jpg          JPG <= 2 MB
  <slug>_preview-check.png       all formats with keepout overlays + light/dark mobile list previews
  readability-check.md           contrast/font-size readability table, redaction log and pre-publish checklist
  cover-run.json                 structured metrics and browser run log
  channel-profile.json           reusable profile for consistent future episodes
```

## Quality checks

- Step count or outcome card is immediately legible on mobile feed thumbnails (`360x202` / `180x320`).
- Main headline passes mobile list pixel floors (`>= 10.5 px` on 16:9 & 3:4, `>= 9.0 px` Latin / `10.0 px` CJK on 9:16 3:4 grid crop) and `>= 3.5:1` measured contrast.
- Zero text enters red hard keepout zones (including YouTube's bottom-right duration tile) or clips inside Bento cards.
- Every number on the cover traces to `topic`, `steps`, or `facts`; no bait words or unconfirmed absolute claims appear.
- Any `stranger`, private email/key, or third-party trademark box is visibly pixelated and blurred.

## References

- `references/brief-format.md`: brief JSON fields, rights/redaction boxes, limits per language, and channel profile format.
- `references/style-spec.md`: written Bento Cards visual system (themes, grid geometry, elevation, contrast guardrails, and cross-format reuse).
- `references/style-test-brief.md`: 10-point style verification brief for visual and layout checks.
- `references/platform-surfaces.md`: official sizes, keepout boxes, center 3:4 grid crop, and list readability targets for 16:9, 9:16 and 3:4.
- `references/fonts.md`: four-language SIL OFL fonts with official Google Fonts download pages and no-admin install instructions.

## Assets

- `assets/styles/bento-cards-tutorial-cover.json`: Bento Cards design tokens (`studio-light`, `warm-paper`, `obsidian-dark`), grid spacing, radii, typography and four-language font roles.
- `assets/platforms.json`: logical canvases, scale multipliers, safe margins, hard/soft keepout zones, and mobile list sizes.
- `assets/claim-words.json`: clickbait and absolute-claim guard lists across `en`, `zh`, `ja` and `ko`.
- `assets/fonts.json`: official download pages (scheme-free) for every supported font family.
- `assets/brief.example.json`: minimal typographic Bento step-grid example brief for quick smoke checks.

## Scripts

- `scripts/render.py`: formal CLI entry (`--check-env`, `--check-env`, `<brief> / `--check-brief`).
- `scripts/bc_engine.py`: orchestrates brief/font loading, image redaction and cropping, multi-format rendering, readability verification, PNG/JPG export and report generation.
- `scripts/bc_brief.py`: parses briefs and channel profiles, validates word limits, claim words, backed numbers and image rights.
- `scripts/bc_color.py`: WCAG contrast helpers and automatic contrast-safe brand colour adaptation.
- `scripts/bc_crop.py`: Pillow image loader, EXIF transpose, privacy/stranger blur redaction, smart focus cropping and cutout trimming.
- `scripts/bc_layouts.py`: HTML/CSS/SVG Bento Grid layouts (Variants A and B) across 16:9, 9:16 and 3:4.
- `scripts/bc_check.py`: layout audit aggregation, mobile list readability checks, small-size contrast measurement and combined `preview-check.png` sheet generator.
- `scripts/sk_browser.py`, `scripts/sk_env.py`, `scripts/sk_fonts.py`, `scripts/sk_layout.py`, `scripts/sk_workspace.py`: shared helpers for offline headless rendering, tool discovery, font lookup, CJK layout fitting/audit and staged output publishing.
- `scripts/_skill_environment.py`: shared offline tool-check formatter invoked by `--check-env`.

## Boundaries

- This Skill does not invent clickbait titles, generate photos, remove backgrounds, upload to platforms or predict click-through rates. All covers are delivered as local drafts for review and manual upload.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
