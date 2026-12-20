# SIL OFL 1.1 Font Sources (`IMG-224`)

All fonts used by `commercial-imagery-app-store-screenshot-kit` are open-source under the **SIL Open Font License 1.1**. Place `.ttf`/`.otf` files in `./fonts/` inside your workspace or pass `--fonts-dir "<folder>"`. Large CJK font families are not bundled in the skill package; download them directly from Google Fonts below when rendering `--lang zh`, `--lang ja`, `--lang ko`, or `--lang all`.

## Latin & Tabular Numerals (Required for all languages)

- **Barlow** (700, 800) — High-contrast headlines (`clean-editorial` & `dark-glass-pro`): `https://fonts.google.com/specimen/Barlow`
- **DM Serif Display** (400) — Editorial lifestyle headlines (`warm-consumer`): `https://fonts.google.com/specimen/DM+Serif+Display`
- **IBM Plex Sans** (400, 500, 600, 700) — Subheadlines, feature bullets & callout chips: `https://fonts.google.com/specimen/IBM+Plex+Sans`
- **IBM Plex Mono** (400, 500, 600, 700) — Store metrics, eyebrow pills & platform tags: `https://fonts.google.com/specimen/IBM+Plex+Mono`

## CJK Extensions (Required only for the selected `--lang`)

- **Simplified Chinese (`--lang zh`):**
  - **Noto Sans SC** (400, 700): `https://fonts.google.com/noto/specimen/Noto+Sans+SC`
  - **Noto Serif SC** (600): `https://fonts.google.com/noto/specimen/Noto+Serif+SC`
- **Japanese (`--lang ja`):**
  - **Noto Sans JP** (400, 700): `https://fonts.google.com/noto/specimen/Noto+Sans+JP`
  - **Noto Serif JP** (400, 700): `https://fonts.google.com/noto/specimen/Noto+Serif+JP`
- **Korean (`--lang ko`):**
  - **Noto Sans KR** (400, 700): `https://fonts.google.com/noto/specimen/Noto+Sans+KR`
  - **Noto Serif KR** (400, 700): `https://fonts.google.com/noto/specimen/Noto+Serif+KR`

Run `python -B scripts/render.py --check-env --lang <en|zh|ja|ko|all> --fonts-dir "<folder>"` offline before starting a task to confirm every required font resolves cleanly.
