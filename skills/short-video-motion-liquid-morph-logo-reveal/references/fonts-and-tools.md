# Fonts and Local Tool Setup


## Required Local Tools

| Tool | Purpose | Discovery | Official Download / Install |
|---|---|---|---|
| **Python 3.9+** | Runs the skill scripts | Active interpreter (`python`, `py -3`, or `python3`) | `https://www.python.org/downloads/` |
| **Pillow 9.1+** | Logo integrity checks, metaball liquid-morph compositor, contact sheets | Python import `PIL` | `python -m pip install Pillow` |
| **Google Chrome or Microsoft Edge** | Headless offline rendering of SVG logos, rounded SIL OFL typography, and liquid stage backdrops (optional with `--plan-only`) | Standard OS install paths, `PATH`, or `--browser PATH` | `https://www.google.com/chrome/` or `https://www.microsoft.com/edge` |
| **FFmpeg** (`libx264`, `libvpx-vp9`; optional `prores_ks` for `--mov`) | Encodes H.264 MP4, VP9 alpha WebM, and ProRes 4444 MOV (optional with `--no-video` / `--plan-only`) | `PATH`, common install folders, or `--ffmpeg PATH` | Windows: `winget install --id Gyan.FFmpeg -e`; macOS: `brew install ffmpeg`; Linux: distro `ffmpeg` package |

### If Python Is Not Found on `PATH`
Before installing Python, check if another launcher is already present:
- Windows: `py -3 --version` or `python --version`
- macOS / Linux: `python3 --version`

## SIL Open Font License (OFL 1.1) Fonts

Font files are not bundled in the skill package so installs stay lightweight and CJK fonts stay manageable. Install the required SIL OFL families on your machine or point `--fonts-dir <folder>` to a local folder containing the `.ttf` / `.otf` files.

### Latin Typography (`liquid-morph`)

| Role | Family | Weights | Official SIL OFL 1.1 Download |
|---|---|---|---|
| Brand Display | **Outfit** | `700` | `https://fonts.google.com/specimen/Outfit` |
| Tagline / Body | **Plus Jakarta Sans** | `500`, `600` | `https://fonts.google.com/specimen/Plus+Jakarta+Sans` |
| URL / Capsule Mono | **DM Mono** | `500` | `https://fonts.google.com/specimen/DM+Mono` |

### CJK Fonts (Official Downloads Only — Never Bundled)

| Language | Family | Weights | Official SIL OFL 1.1 Download |
|---|---|---|---|
| Simplified Chinese (`zh`) | **Noto Sans SC** | `500`, `700` | `https://fonts.google.com/noto/specimen/Noto+Sans+SC` |
| Japanese (`ja`) | **Noto Sans JP** | `500`, `700` | `https://fonts.google.com/noto/specimen/Noto+Sans+JP` |
| Korean (`ko`) | **Noto Sans KR** | `500`, `700` | `https://fonts.google.com/noto/specimen/Noto+Sans+KR` |

System fallback fonts (Arial, Helvetica, Microsoft YaHei, PingFang, SimHei, DejaVu) are never used.
