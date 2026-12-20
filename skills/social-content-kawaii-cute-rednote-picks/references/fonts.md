# Free SIL OFL Fonts Required

All fonts used by `Kawaii Cute RedNote Product Picks` are free, open-source **SIL OFL** typefaces. Install them system-wide, place them inside `./fonts/` in your workspace, or pass `--fonts-dir "<folder>"`.

## Core Latin & Numerals (All Languages)

| Role | Font Family | Weights | Source |
|---|---|---|---|
| Chunky Kawaii Display & Prices | **Lilita One** | 400 | `fonts.google.com/specimen/Lilita+One` |
| Clean Rounded-Friendly Body Sans | **DM Sans** | 400, 700 | `fonts.google.com/specimen/DM+Sans` |

## Language-Specific Kawaii CJK Typefaces (Checked Only for `--lang`)

| `--lang` | Cute Display Headline | Legible Body Sans | Source |
|---|---|---|---|
| `zh` | **ZCOOL QingKe HuangYou** (400) | **Noto Sans SC** (700) | `fonts.google.com/specimen/ZCOOL+QingKe+HuangYou` & `fonts.google.com/noto/specimen/Noto+Sans+SC` |
| `ja` | **Mochiy Pop One** (400) | **Noto Sans JP** (400, 700) | `fonts.google.com/specimen/Mochiy+Pop+One` & `fonts.google.com/noto/specimen/Noto+Sans+JP` |
| `ko` | **Do Hyeon** (400) | **Noto Sans KR** (400, 700) | `fonts.google.com/specimen/Do+Hyeon` & `fonts.google.com/noto/specimen/Noto+Sans+KR` |

Run `python scripts/render.py --check-env --lang <zh|en|ja|ko> --fonts-dir "<folder>"` offline (0 usage) to confirm every face resolves cleanly before starting a paid task.
