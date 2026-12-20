---
name: short-video-motion-frosted-glass-launch-film
description: "磨砂玻璃产品发布宣传片：给产品名、卖点与界面截图，一次交付16:9/9:16/1:1三画幅30-60秒MP4、封面PNG、四语SRT/ASS字幕、分镜、合规核查与可再渲染项目。Frosted Glass Launch Film (16:9, 9:16, 1:1): 30-60s MP4s, covers, 4-lang subtitles & re-renderable project."
license: Apache-2.0
compatibility: "Python 3.9+ with Pillow 9.1+ (FreeType, JPEG), Google Chrome or Microsoft Edge (headless, offline), and FFmpeg with libx264 for H.264 BT.709 MP4 export (optional when using --preview-only, which still delivers Cover PNGs, interactive preview.html, storyboard, 4-language SRT/ASS subtitles, audit report, and project/). Free SIL OFL fonts installed locally or passed via --fonts-dir."
metadata:
  pack: short-video-motion
  version: "0.1.0"
  author: Skilland
---

# Frosted Glass Launch Film

> **Stateless privacy disclosure:** During assembly, only your launch brief text metadata (product name, release version/date, headline, tagline, problem/shift bullets, feature titles/callouts, verified metric values/labels, CTA/URL, theme, language, and timing parameters) is sent over HTTPS to Skilland for stateless in-memory calculation. It is not stored, not logged, and not used for AI training. Your product UI screenshots, brand logo, BGM audio, local fonts, and rendered MP4 videos stay strictly on your computer.

Turn a product launch brief and your own UI screenshots (1–2 crisp captures) into a luminous **Frosted Glass** product launch film across **all three target ratios from one run**—**16:9 (`1920×1080`)**, **9:16 (`1080×1920`)**, and **1:1 (`1080×1080`)**—configurable from **30 to 60 seconds** (default `36s`, `30 fps` or `24 fps`, silent by default, optional user `--bgm` with commercial license notice):

1. **6-Scene Frosted Glass Launch Arc (`launch-16x9.mp4`, `launch-9x16.mp4`, `launch-1x1.mp4`):**
   - **Scene 1 — Opening Reveal (`hero-reveal`):** Luminous mesh-gradient backdrop + slowly drifting ambient light orbs (`orb_drift`) + translucent frosted glass title card with `1 px` top-left specular rim, version/release pills, and floating UI teaser.
   - **Scene 2 — Problem → Shift (`problem-shift`):** Contrast frosted glass cards separating concrete before-state friction from factual after-state improvements (no competitor bashing).
   - **Scene 3 — UI Feature Showcase 1 (`ui-feature-1`):** Your first UI screenshot framed inside a sleek floating frosted-glass app bezel + animated floating glass feature callout chips (`glass_glide` / `prism_rise`).
   - **Scene 4 — UI Feature Showcase 2 (`ui-feature-2`):** Your second UI screenshot (or spotlight view) inside a floating glass bezel + structured capability highlight cards.
   - **Scene 5 — Verified Proof & Numbers (`metrics-proof`):** Translucent frosted KPI tiles showing **only** brief-supplied numbers, 100% cross-verified by `sk_numbers.py` (zero fabricated figures).
   - **Scene 6 — Availability & CTA Outro (`cta-outro`):** Frosted centerpiece card with product mark, release note, accent specular CTA pill, and monospace URL badge.
2. **Hero Cover Frame PNGs (`cover-16x9.png`, `cover-9x16.png`, `cover-1x1.png`):** Clean single-pass hero launch covers rendered with live CSS `backdrop-filter` glass refraction.
3. **Storyboard (`storyboard.json/.md`) & 4-Language Subtitles (`subtitles.srt/.ass` + `subtitles/launch-<aspect>-<lang>.srt/.ass`):** Timed SRT and Frosted Glass styled ASS v4+ subtitles in `en`, `zh`, `ja`, and `ko` respecting per-ratio safe zones.
4. **Compliance, Privacy & Number Audit (`audit-report.json/.md`):** Scans brief copy for leaked secrets, API keys, passwords, emails, unauthorized official-endorsement claims, and third-party trademarks; verifies 100% of on-screen numbers against input; flags AI-visual disclosure reminders when `ai_generated_screens` is enabled.
5. **Interactive Preview & Re-Renderable Project (`preview.html` + `project/`):** Zero-dependency scrubbable multi-ratio `preview.html` (available without FFmpeg via `--preview-only`) plus normalized `project/brief.json`, `project/timeline.json`, `project/render-command.txt`, and `project/assets/` so you can tweak copy, accent colors, or duration and re-render anytime.

## Curated Frosted Glass Palettes (`--theme`, plus `--accent #RRGGBB` override)

- `arctic-glass` (default): Luminous ice-blue mist mesh (`#D5E8FF → #E7E8FF → #E5DBFD`), translucent crisp white frosted glass panels with bright top-left specular rims, and cobalt blue accents (`#1D4ED8`).
- `aurora-obsidian`: Deep midnight aurora canvas (`#050914 → #0C1736 → #1B103A`), smoked obsidian frosted panels, icy cyan/violet specular hairline rims, and aurora sky accents (`#38BDF8`).
- `sunset-prism`: Warm apricot-rose prism backdrop (`#FFE8D4 → #FDE0E4 → #EAE0FD`), ivory translucent frosted panels, and coral-indigo highlights (`#C2410C` / `#4F46E5`).

Custom `--accent #RRGGBB` values are automatically WCAG contrast-calibrated (`>= 4.5:1`) against the glass surface.

## Mandatory execution order

1. **Offline tool check (not counted):**
   ```text
   python -B scripts/render.py --check-env [--lang en|zh|ja|ko] [--preview-only] [--ffmpeg <path>] [--browser <path>] [--fonts-dir <dir>]
   ```

3. **Three-stage launch film delivery:**
   - **Preview & Covers only (no FFmpeg required):**
     ```text
     python -B scripts/render.py --brief brief.json --out preview-out --aspects 16x9,9x16,1x1 --theme arctic-glass --lang en --preview-only
     ```
     ```text
     python -B scripts/render.py --brief brief.json --out launch-out --aspects 16x9,9x16,1x1 --theme arctic-glass --duration 36 --fps 30 --lang en
     ```
   Pass `--strict-privacy` to hard-block on any text secret/PII finding (exit `2`, zero partial files), `--redact-sensitive-text` to auto-mask high-severity secrets, `--bgm music.mp3` to mix licensed workspace audio with fade-out, or `--preview-seconds 18` for a compact 12–20s highlight cut.

## Inputs to collect from the user

Ask only for missing essentials; apply sensible defaults (`theme: arctic-glass`, `aspects: 16x9,9x16,1x1`, `duration: 36`, `fps: 30`, `lang: en`):
- **Product identity:** `product`, `headline`, `tagline`, `url` (optional `version`, `releaseDate`, `logo`).
- **Real UI screenshots (`1–2`):** local workspace image paths (`screens[]` or `--screen`, PNG/JPG/WebP/SVG, `>= 640×360` for raster images). Never invent fake UI screenshots.
- **Launch narrative:** `problemPoints` (1–3 factual pain points), `shiftPoints` (1–3 factual improvements), `features` (2 items with `title`, `detail`, `callouts[]`), `metrics` (2–4 brief-verified figures with `value`, `label`, `note`), and CTA (`ctaTitle`, `ctaLabel`, `availability`).
- Optional: `bgm` (user-licensed local audio inside workspace), `ai_generated_screens: true` (adds AI disclosure reminder), `--accent #RRGGBB`, `--duration 30..60`, `--fps 24|30`.

See `references/brief-format.md`, `references/compliance-and-privacy.md`, and `assets/brief.example.json`.

## Output & supported languages

Delivers `lint-report.json`, `preview.html`, `launch-16x9.mp4`, `launch-9x16.mp4`, `launch-1x1.mp4`, `cover-16x9.png`, `cover-9x16.png`, `cover-1x1.png`, `storyboard.json`, `storyboard.md`, `subtitles.srt`, `subtitles.ass`, `subtitles/launch-<aspect>-<lang>.srt/.ass`, `audit-report.json`, `audit-report.md`, `render-report.json`, and `project/` (`brief.json`, `timeline.json`, `render-command.txt`, `preview.html`, `assets/`, `keyframes/`).

Communicate in the user's language. Verified on Windows in **English (`en`)**, **Simplified Chinese (`zh`)**, **Japanese (`ja`)**, and **Korean (`ko`)**.

## Quality checklist (verify before delivering)

- [ ] `lint-report.json` reports `ok: true` across all ratios, every track has `<= 16` keyframes, and every local file passes `is_relative_to` workspace checks.
- [ ] `audit-report.json` confirms `numbersVerified: true` (0 fabricated numbers via both pure audit and `sk_numbers.trace()`), 0 unredacted secrets, and AI/BGM notices checked.
- [ ] `9x16` layout clears social chrome (`top: 150px`, `right: 140px`, `bottom: 320px`, `left: 64px`).
- [ ] Exported MP4s decode cleanly via `ff.probe` (`1920×1080`, `1080×1920`, `1080×1080`, BT.709 `yuv420p`, silent by default unless `--bgm`).

## References & Scripts

- `references/style-spec.md`: Frosted Glass 3-layer architecture, 3 palettes, motion curves, and 16:9 / 9:16 / 1:1 safe zones.
- `references/brief-format.md`: Complete `brief.json` schema, duration rules, and CLI flags.
- `references/compliance-and-privacy.md`: Privacy/secret rules, trademark & endorsement guardrails, `sk_numbers.py` number lineage, and AI/BGM disclosures.
- `references/fonts-and-tools.md`: Free SIL OFL font setup (including official CJK URLs), Chrome/Edge, FFmpeg, and `--preview-only`.
- `scripts/render.py`: Formal CLI entry (`--check-env`, `--check-env`, `--export-snapshot`, `--preview-only`, full export).
- `scripts/core/__init__.py`, `scripts/core/assembly.py`, `scripts/core/audit.py`, `scripts/core/subtitles.py`: Pure-function `M4-HTML-SVG` core (JSON dict in/out, 0 I/O, 0 scripts).
- `scripts/_export_snapshots.py`: Deterministic golden snapshot exporter.
- `scripts/fg_compositor.py`: Local deterministic `seek(t)` Frosted Glass compositor, Cover PNG renderer, and interactive multi-ratio `preview.html` builder.
- `scripts/sk_env.py`, `scripts/sk_browser.py`, `scripts/sk_fonts.py`, `scripts/sk_ffmpeg.py`, `scripts/sk_layout.py`, `scripts/sk_workspace.py`, `scripts/sk_assets.py`, `scripts/sk_motion.py`, `scripts/sk_numbers.py`: Shared offline helpers.
- `scripts/_skill_environment.py`: Local environment and tool availability check.
- `assets/styles/frosted-glass-launch-themes.json`, `assets/brief.example.json`, `assets/example-screen.svg`: Curated Frosted Glass themes and standalone example brief.

## Boundaries

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
