# Fonts & Local Tools (`VID-227`)

## Local Tools Required

1. **Python 3.9+** with **Pillow 9.1+** (`FreeType`, `JPEG` support).
2. **Google Chrome or Microsoft Edge** (executed headless and offline to rasterize Frosted Glass HTML/CSS/SVG scenes and Cover PNGs). Pass `--browser <path>` if installed in a non-standard location.
3. **FFmpeg with `libx264`** for H.264 BT.709 `yuv420p` MP4 encoding and optional `--bgm` audio muxing. Pass `--ffmpeg <path>` if not on `PATH`, or pass `--preview-only` to deliver Cover PNGs, interactive `preview.html`, storyboard, 4-language subtitles, audit report, and `project/` without FFmpeg.

## Free SIL OFL Fonts (Not Bundled)

Place downloaded `.ttf`/`.otf` files in a local folder and pass `--fonts-dir <folder>` (or put them in `./fonts/` inside your workspace for automatic discovery):

- **Latin Headlines & UI (`en`):**
  - Inter — `https://fonts.google.com/specimen/Inter` (fallback: IBM Plex Sans, DM Sans, Segoe UI)
- **Tabular Metrics & Badges (all languages):**
  - JetBrains Mono — `https://github.com/JetBrains/JetBrainsMono` (fallback: IBM Plex Mono, Cascadia Mono, Consolas)
- **Simplified Chinese (`zh`):**
  - Noto Sans SC — `https://fonts.google.com/noto/specimen/Noto+Sans+SC` (fallback: Microsoft YaHei, PingFang SC)
- **Japanese (`ja`):**
  - Noto Sans JP — `https://fonts.google.com/noto/specimen/Noto+Sans+JP` (fallback: Yu Gothic, Hiragino Sans)
- **Korean (`ko`):**
  - Noto Sans KR — `https://fonts.google.com/noto/specimen/Noto+Sans+KR` (fallback: Malgun Gothic, Apple SD Gothic Neo)
