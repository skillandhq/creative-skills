# Required Free SIL OFL Fonts

No font files are bundled with this Skill. Install the free SIL OFL 1.1 fonts below in your system font directory, place them inside `./fonts/` in your active workspace, or pass `--fonts-dir <folder>` (repeatable).

## Latin (`--lang en` and bilingual labels)

| Role | Primary Family | Weights | Fallbacks | Official Source |
|---|---|---|---|---|
| Display / Editorial Serif | **Newsreader** | 400, 600 | EB Garamond, DM Serif Display, Noto Serif | `fonts.google.com/specimen/Newsreader` |
| Body / Tabular Numerals Sans | **IBM Plex Sans** | 400, 600 | Inter, DM Sans, Noto Sans | `fonts.google.com/specimen/IBM+Plex+Sans` |

## CJK Languages (Checked only for the chosen `--lang`)

| Language | Role | Primary Family | Weights | Fallbacks | Official Source |
|---|---|---|---|---|---|
| `--lang zh` | Serif | **Noto Serif SC** | 400, 600 | Noto Sans SC | `fonts.google.com/noto/specimen/Noto+Serif+SC` |
| `--lang zh` | Sans | **Noto Sans SC** | 400, 700 | — | `fonts.google.com/noto/specimen/Noto+Sans+SC` |
| `--lang ja` | Serif | **Noto Serif JP** | 400, 600 | Zen Old Mincho, Noto Sans JP | `fonts.google.com/noto/specimen/Noto+Serif+JP` |
| `--lang ja` | Sans | **Noto Sans JP** | 400, 600 | — | `fonts.google.com/noto/specimen/Noto+Sans+JP` |
| `--lang ko` | Serif | **Noto Serif KR** | 400, 600 | Gowun Batang, Noto Sans KR | `fonts.google.com/noto/specimen/Noto+Serif+KR` |
| `--lang ko` | Sans | **Noto Sans KR** | 400, 600 | — | `fonts.google.com/noto/specimen/Noto+Sans+KR` |

## Verification

Run the offline check before starting a task:

```text
python -B "<skill folder>/scripts/render.py" --check-env --lang en --fonts-dir "<optional font folder>"
```

If any required family is missing, the script exits with code `2`, lists each missing family with its purpose and official source, and confirms zero usage was counted.
