# Fonts & Local Tools Setup

Font files are **not** bundled in the Skill package. Install the free SIL OFL 1.1 fonts below locally, or place their `.ttf`/`.otf` files in a folder and pass `--fonts-dir <folder>`.

## Required Open-Source Fonts (SIL OFL 1.1)

### Latin (used for all languages)
- **Fredoka** (weights 600, 700; alternates: Baloo 2, Nunito) — storybook headlines: `https://fonts.google.com/specimen/Fredoka`
- **Baloo 2** (weights 700, 800; alternate: Fredoka) — rounded numerals and badges: `https://fonts.google.com/specimen/Baloo+2`
- **Nunito** (weights 400, 700; alternates: Quicksand, Noto Sans) — story copy and captions: `https://fonts.google.com/specimen/Nunito`
- **Patrick Hand** (weight 400; alternates: Caveat, Kalam) — hand-lettered margin notes: `https://fonts.google.com/specimen/Patrick+Hand`

### CJK (install only for the languages you render)
- **Simplified Chinese (`zh`):** Noto Sans SC (400, 700) — `https://fonts.google.com/noto/specimen/Noto+Sans+SC` (optional playful alternate on SIL OFL allowlist: ZCOOL KuaiLe — `https://fonts.google.com/specimen/ZCOOL+KuaiLe`)
- **Japanese (`ja`):** Noto Sans JP (400, 700) — `https://fonts.google.com/noto/specimen/Noto+Sans+JP` (optional rounded alternate: Zen Maru Gothic — `https://fonts.google.com/specimen/Zen+Maru+Gothic`)
- **Korean (`ko`):** Noto Sans KR (400, 700) — `https://fonts.google.com/noto/specimen/Noto+Sans+KR` (optional rounded alternate: Jua — `https://fonts.google.com/specimen/Jua`)

## Required Local Programs

- **Python 3.9+ with Pillow 9.1+ (FreeType):** `https://www.python.org/downloads/` and `pip install Pillow`
- **Google Chrome or Microsoft Edge** (headless offline rendering): `https://www.google.com/chrome/` or `https://www.microsoft.com/edge` (pass `--browser <path>` if installed in a custom location)
- **FFmpeg with `libx264`** (required for MP4 export; optional with `--plan-only` / `--no-video`): `https://ffmpeg.org/download.html` (pass `--ffmpeg <path>` if not on `PATH`)
