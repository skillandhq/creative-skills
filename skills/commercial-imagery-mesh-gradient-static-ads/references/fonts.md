# SIL OFL Font Stack & Official Download Sources

All fonts used by Mesh Gradient Static Ad Creative are licensed under **SIL Open Font License 1.1** (commercial advertising permitted). Font binaries are not bundled inside the Skill package; `--check-env` detects installed fonts locally or inside `--fonts-dir` and lists missing items with their official Google Fonts pages. System proprietary fonts (Arial, Helvetica, PingFang, Microsoft YaHei, SF Pro, Segoe UI, DejaVu) are never used as fallbacks.

| Language | Role | Primary Font (SIL OFL 1.1) | Allowed OFL Alternates | Official Download Page |
|---|---|---|---|---|
| English (`en`) | Display & CTA | **Plus Jakarta Sans** (600, 700, 800) | Sora, Outfit, Inter | `https://fonts.google.com/specimen/Plus+Jakarta+Sans` |
| English (`en`) | Body & Subhead | **Inter** (400, 500, 600) | Plus Jakarta Sans, Manrope, Noto Sans | `https://fonts.google.com/specimen/Inter` |
| All (`en`/`zh`/`ja`/`ko`) | Mono Kickers & Specs | **JetBrains Mono** (500, 600) | IBM Plex Mono, DM Mono | `https://fonts.google.com/specimen/JetBrains+Mono` |
| Simplified Chinese (`zh`) | Display & Body | **Noto Sans SC** (400, 500, 700) | — | `https://fonts.google.com/noto/specimen/Noto+Sans+SC` |
| Japanese (`ja`) | Display & Body | **Noto Sans JP** (400, 500, 700) | — | `https://fonts.google.com/noto/specimen/Noto+Sans+JP` |
| Korean (`ko`) | Display & Body | **Noto Sans KR** (400, 500, 700) | — | `https://fonts.google.com/noto/specimen/Noto+Sans+KR` |

## Installing missing fonts

1. Download the required family ZIP from the official Google Fonts URL above (keep `OFL.txt` for your license records).
2. Install into your OS fonts folder, or unpack all `.ttf` files into a single local folder and pass `--fonts-dir "<folder>"` to every `render.py` call.
3. Re-run `python "<skill folder>/scripts/render.py" --check-env --langs <langs>` to confirm readiness.
