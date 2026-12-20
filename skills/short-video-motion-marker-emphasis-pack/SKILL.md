---
name: short-video-motion-marker-emphasis-pack
description: "给口播视频和逐字稿加马克笔手绘风格 6 种强调动效，出 9:16 和 16:9 成片、透明叠加片段、ASS 字幕与四语断行核对报告。Marker sketch emphasis pack: 6 hand-drawn effects, 9:16/16:9 MP4, alpha clips, ASS."
license: Apache-2.0
compatibility: "Python 3.9+ with Pillow 9.1+. Headless Chrome or Edge. FFmpeg with libx264, prores_ks (optional libvpx-vp9), chromakey and despill (optional with --plan-only / --no-video). Free OFL fonts listed in assets/fonts.json. Tested on Windows across en, zh, ja, ko."
metadata:
  pack: short-video-motion
  version: "0.9.0"
  author: Skilland
---

# Marker Sketch Emphasis Motion Pack

Turns the user's own talking-head video and timestamped transcript (SRT, VTT, word-timestamp JSON, or brief JSON) into **six handcrafted Marker Sketch emphasis motion effects** featuring warm tactile paper, thick charcoal marker outlines, mint or butter highlighter swipes, masking tape, sticky notes, and original hand-drawn SVG doodles:

1. **Full-Paper Marker Takeover (`marker-sheet`)** — foreground taped paper hook expanding into a full-frame warm dot-grid notebook takeover with corner tape, mint highlighter underline, an original marker stick-figure doodle, and a framed subline note.
2. **Marker Circle & Highlight Pop (`marker-circle`)** — beat-synced paper word ribbon where an animated hand-drawn oval marker loop draws dynamically around the marked keyword over a bright highlighter swatch.
3. **Sticky-Note Step Checklist (`sticky-checklist`)** — tilted taped sticky note where up to four spoken points appear in sequence, each stamped with a live hand-drawn marker checkmark on its spoken beat.
4. **Hand-Circled Metric Sketch (`number-callout`)** — ruled notebook index card with an original corner star doodle; counts progressively to the user's exact figure (verified verbatim via numeric provenance ledger; zero invented digits) and sweeps a hand-drawn marker oval around the final number.
5. **Cross-Out & Sticky Reversal (`paper-compare`)** — two-card comparison where a vigorous coral-red marker cross-out slashes the old point before the mint-highlighted sticky reversal pops in with a hand-drawn connector arrow.
6. **Behind-Subject Marker Banner (`behind-subject`)** — oversized marker-brush headline on a wide mint band placed behind the speaker via FFmpeg `chromakey` + `despill` over a warm studio paper plate when a green screen is confirmed; without a green screen, clearly explains why and automatically falls back to a taped foreground safe-zone paper banner.

One run delivers `9:16` (1080×1920) and `16:9` (1920×1080) H.264 BT.709 MP4s (original audio preserved, zero background music added), standalone transparent overlay clips per effect (ProRes 4444 `.mov` with alpha and/or VP9 `.webm` with alpha) plus `overlays/overlays.csv`, `captions_9x16.ass` / `captions_16x9.ass`, a four-language (`en`, `zh`, `ja`, `ko`) line-break and timeline audit report (`timeline-report.md`), a beat-by-beat `storyboard.md`, and peak check stills. Without FFmpeg, `--plan-only` / `--no-video` gracefully outputs ASS captions, `storyboard.md`, `timeline-report.md`, static `plan-previews/*.png`, and an offline `plan-preview.html`.

## When to use

- Use: "Add hand-drawn marker sketch emphasis and sticky notes to my talking-head video", "Circle key words and check off my 3 takeaways on a sticky note in both 9:16 and 16:9 plus ProRes alpha clips", "Place a giant marker headline behind me on my green-screen clip", "Audit my Chinese/Japanese/Korean transcript line breaks and preview a marker storyboard in --plan-only mode".
- Not for: transcribing audio (the user supplies the SRT, VTT, or word JSON), translating transcripts, cutting or colour-grading footage, adding background music, poster-slab emphasis (`short-video-motion-talking-head-emphasis`), or dark kinetic-type emphasis (`short-video-motion-kinetic-emphasis-pack`).

## Check the tools first

Needs Python 3.9+ with Pillow 9.1+, Google Chrome or Microsoft Edge (used headless, offline, to render marker typography, paper textures, original SVG doodles, and lossless dual-matte alpha layers), FFmpeg with `libx264`, `prores_ks`, `chromakey`, and `despill` (plus `libvpx-vp9` for `--clip-format webm|both`; optional in `--plan-only` / `--no-video` mode), and the free SIL OFL 1.1 fonts listed in `assets/fonts.json` (`references/fonts-and-delivery.md`). Fonts are not bundled with the skill; install them locally or pass `--fonts-dir`.

If `python` is unavailable, try `py -3 --version` (Windows) or `python3 --version` (macOS/Linux).

Run the offline environment check first. It reads no user video or transcript, sends no licence request, and counts zero tasks:

```text
python "<skill folder>/scripts/render.py" --check-env --lang <en|zh|ja|ko>
```

## What you need from the user

| Item | Required | When missing |
|---|---|---|
| The user's own talking-head video (MP4/MOV/MKV/WebM) | Yes (except `--plan-only` / `--no-video`) | Ask for it. Only edit footage the user owns or has rights to |
| Timestamped transcript (`.srt`, `.vtt`, word `.json`, or `--brief` JSON) | Yes | Ask for a subtitle/timing export (`references/marks-and-inputs.md`). Never transcribe by ear |
| Emphasis marks (`effects` in brief JSON or tags in `--script`) | No | Without marks, the skill writes `proposed-marks.json` and `proposed-marks.md` for user review, or runs with `--auto-propose` |
| Language (`--lang en\|zh\|ja\|ko`) | Yes for CJK | Defaults to `en`; stops and names the detected language if CJK text is passed under `en` |
| Speaker head box (`--face X,Y,W,H`) | Optional | Run `--inspect` first to export 3 gridded frames and read the head box |
| Green screen (`--green-screen no\|yes\|auto`) | Optional | Defaults to `no` (taped foreground safe-zone banner for `behind-subject`); confirm before using `yes` |
| Palette, seed, custom `--accent`, or `--profile` | Optional | Defaults to `mint-paper`, seed `1`; offer `--save-profile` for recurring episodes |

Never invent spoken words, figures, or claims. Metric figures and emphasis text come verbatim from the user's inputs.

## Steps

1. Run `--check-env` (with `--lang`), then `--check-env` to obtain.
2. *(Optional)* Inspect framing and green-screen corners using the same task ID:
   ```text
   python "<skill folder>/scripts/render.py" --video talk.mp4 --inspect --out inspect-out
   ```
   Read the speaker's head box (`X,Y,W,H`) from `inspect/frame-1..3-*.png` and confirm green-screen status with the user.
3. Run the formal render with the same task ID:
   ```text
   python "<skill folder>/scripts/render.py" --video talk.mp4 --brief brief.json --out marker-out --lang en --canvas both --clip-format mov --face 720,80,480,460 --green-screen no
   ```
   Useful flags: `--timing talk.srt --script talk-marked.txt`, `--palette mint-paper|butter-notebook|kraft-chalk`, `--seed 1|2|3`, `--accent #RRGGBB`, `--clip-format mov|webm|both`, `--green-screen yes|no|auto`, `--plate #RRGGBB`, `--fix-overlaps`, `--auto-propose`, `--no-burn-captions`, `--draft`, `--plan-only` / `--no-video`, `--profile FILE`, `--save-profile FILE`.
4. Read the console summary, `timeline-report.md`, `storyboard.md`, and `render-summary.json`. Report any warnings (tight gaps, high reading speed, light-paper custom accent calibration, or green-screen fallback) clearly to the user.
5. Inspect `checks/*_final.png`, `checks/*_alpha.png`, and play both finished MP4s before handing over.
6. Deliver the outputs and offer `--save-profile` so future talking-head episodes keep one consistent marker look.

## Output

In `--out`:

```text
marker_emphasis_9x16.mp4      1080x1920 H.264 BT.709 MP4, original audio preserved, no music
marker_emphasis_16x9.mp4      1920x1080 H.264 BT.709 MP4, original audio preserved, no music
overlays/*.mov / *.webm       standalone transparent overlay clips (ProRes 4444 / VP9 alpha)
overlays/overlays.csv         placement table (file, effect, layer, canvas, start, end, size)
captions_9x16.ass             9:16 styled ASS subtitles checked for 4-language line breaks
captions_16x9.ass             16:9 styled ASS subtitles checked for 4-language line breaks
timeline-report.md            timeline audit, reading speed, kinsoku check, green-screen note
storyboard.md                 beat-by-beat marker visual storyboard table
render-summary.json           structured run manifest, numeric ledger, fonts used, checks
checks/*_final.png            peak-moment stills from each rendered MP4
checks/*_alpha.png            peak-moment transparent RGBA stills of each effect
plan-previews/*.png           (only in --plan-only / --no-video mode) static effect previews
plan-preview.html             (only in --plan-only / --no-video mode) offline HTML preview page
```

## Quality checks (before delivery)

- [ ] `render-summary.json` shows zero blocking errors, `kinsoku_violations == 0`, and expected canvases.
- [ ] All 6 marker effects appear on marked moments without covering the speaker's face, bottom captions, or 9:16 right-hand UI buttons (`checks/*_final.png`).
- [ ] All numbers in `number-callout` match the user's brief verbatim (`number_ledger` in `render-summary.json`).
- [ ] Both MP4s play smoothly to the end with original audio intact and zero added background music.
- [ ] Transparent overlay clips carry genuine alpha (`yuva444p10le` for `.mov`, `yuva420p` for `.webm`) and match `overlays/overlays.csv`.
- [ ] Green-screen `behind-subject`: keyed cleanly with low fringe over the warm paper plate when confirmed green screen; clearly explained taped foreground fallback when not green screen.

## References (read when needed)

- `references/style-spec.md`: written Marker Sketch Emphasis style specification (palettes, motion curves, 6 marker effects, original doodles, safe zones, 4-language rules).
- `references/style-test-brief.md`: 12-item verification brief for cross-episode and cross-format reuse.
- `references/marks-and-inputs.md`: timing inputs, 6 marker tags, CJK `|` phrase boundaries, and automatic proposals.
- `references/framing-and-greenscreen.md`: inspection frames, head box mapping, safe zones, and green-screen chromakey/fallback rules.
- `references/fonts-and-delivery.md`: OFL font downloads, local tool installation, offline `--plan-only` / `--no-video` mode, and editor import workflow.

## Scripts and assets

- `scripts/render.py`: formal entry (`--check-env`, `--check-env`, `--inspect`, `--plan-only` / `--no-video`, full render).
- `scripts/ms_subtitles.py`: SRT/VTT/JSON parser, 6-effect mark parser, proposal generator, 4-language line breaker, timeline/numeric audit, ASS, `timeline-report.md`, and `storyboard.md` writers.
- `scripts/ms_styles.py`: style token loader, 3 warm-paper palettes + seeds, light-paper WCAG accent calibration, font needs, profile save/load.
- `scripts/ms_doodles.py`: original inline hand-drawn marker SVG stick-figures, stars, underlines, and curved arrows.
- `scripts/ms_art.py`: headless Chrome/Edge dual-matte lossless RGBA renderer and face/safe-zone allocator.
- `scripts/ms_motion.py`: sketch/paper/exit curve engine, live marker oval/checkmark/cross-out stroke renderer, ProRes 4444 / VP9 alpha encoder, FFmpeg green-screen chromakey+despill, MP4 muxer, and offline HTML plan previewer.
- `scripts/sk_env.py`, `sk_fonts.py`, `sk_browser.py`, `sk_layout.py`, `sk_numbers.py`, `sk_ffmpeg.py`, `sk_workspace.py`: shared local tool, font, browser, layout, numeric, FFmpeg, and workspace helpers.
- `scripts/_skill_environment.py`: shared environment check and local execution verification components.
- `assets/styles/marker-emphasis.json`: locked Marker Sketch Emphasis design tokens.
- `assets/fonts.json`: SIL OFL 1.1 font catalog and official download pages.
- `assets/example-brief.json`: minimal bundled example for quick `--plan-only` checks.

## Boundaries

- Processes only the user's own footage and transcripts locally; no speech recognition, translation, music generation, or external APIs (only the fixed, endpoint above).
- Does not cut, re-time, or colour-grade the talking-head video.
- Behind-subject keying relies strictly on FFmpeg `chromakey` + `despill` on a confirmed green screen; no unverified matting downloads are used.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
