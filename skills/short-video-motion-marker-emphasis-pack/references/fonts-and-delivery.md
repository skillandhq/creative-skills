# Fonts, Local Tools, and Editor Delivery Guide

## Required Local Tools (Checked Offline by `--check-env`)

1. **Python 3.9+ with Pillow 9.1+** — runs scripts and composites RGBA marker animations.
2. **Google Chrome or Microsoft Edge** — runs headless with networking disabled to render crisp marker typography, paper textures, original SVG doodles, and lossless dual-matte RGBA layers.
3. **FFmpeg** (optional in `--plan-only` / `--no-video` mode) — requires `libx264` for H.264 BT.709 MP4, `prores_ks` for ProRes 4444 alpha `.mov`, `libvpx-vp9` when `--clip-format webm|both` is requested, and `chromakey` / `despill` for green-screen behind-subject compositing.
   - Windows: `winget install --id Gyan.FFmpeg -e` or download a build from `https://ffmpeg.org/download.html`.
   - macOS: `brew install ffmpeg`.
   - Linux: install `ffmpeg` via your system package manager.
   - Pass `--ffmpeg PATH` if FFmpeg is not on PATH or in a standard install folder.

## Fonts (SIL OFL 1.1 — Not Bundled With the Skill)

Install these free open-source fonts into your system or user font folder, or place their `.ttf`/`.otf` files in a local folder and pass `--fonts-dir FOLDER`:

- **English / Latin (always required):**
  - `Caveat Brush` (400): `https://fonts.google.com/specimen/Caveat+Brush`
  - `Patrick Hand` (400): `https://fonts.google.com/specimen/Patrick+Hand`
  - `Plus Jakarta Sans` (500, 700): `https://fonts.google.com/specimen/Plus+Jakarta+Sans`
- **Simplified Chinese (`--lang zh`):**
  - `Noto Sans SC` (400, 700, 900): `https://fonts.google.com/noto/specimen/Noto+Sans+SC`
  - Optional handwritten alternate: `ZCOOL KuaiLe` (`https://fonts.google.com/specimen/ZCOOL+KuaiLe`)
- **Japanese (`--lang ja`):**
  - `Noto Sans JP` (400, 700, 900): `https://fonts.google.com/noto/specimen/Noto+Sans+JP`
  - Optional marker alternate: `Yusei Magic` (`https://fonts.google.com/specimen/Yusei+Magic`)
- **Korean (`--lang ko`):**
  - `Noto Sans KR` (400, 700, 900): `https://fonts.google.com/noto/specimen/Noto+Sans+KR`
  - Optional handwritten alternate: `Gaegu` (`https://fonts.google.com/specimen/Gaegu`)

## Graceful Degradation Without FFmpeg (`--plan-only` / `--no-video`)

When FFmpeg is not installed yet—or when you want to verify wording, timing, and line breaks before encoding video—run with `--plan-only` (alias `--no-video`). The skill delivers:
- `captions_9x16.ass` / `captions_16x9.ass`
- `timeline-report.md` (4-language line-break & timing audit)
- `storyboard.md` (shot-by-shot marker cue table)
- `plan-previews/*.png` (peak static previews for every effect)
- `plan-preview.html` (offline browser preview page)
- `render-summary.json`

## Using Transparent Overlay Clips in Editing Apps

- **`overlays/*.mov` (ProRes 4444, `yuva444p10le`)**: native alpha support in Premiere Pro, DaVinci Resolve, Final Cut Pro, and CapCut / Jianying desktop.
- **`overlays/*.webm` (VP9 Alpha, `yuva420p`)**: lightweight alpha overlays for web compositors, OBS, and editors supporting VP9 alpha.
- **`overlays/overlays.csv`**: lists exact `start`, `end`, `canvas`, `layer` (`foreground` or `behind-subject`), and file path for every clip.
- **`captions_9x16.ass` / `captions_16x9.ass`**: ready for Aegisub, FFmpeg `ass` filter, or caption import.
