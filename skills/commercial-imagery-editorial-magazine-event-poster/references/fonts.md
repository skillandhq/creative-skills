# Fonts

All fonts are free under the SIL Open Font License. They are not bundled. Install them for the current user, or put the font files in a `fonts/` folder inside the workspace (found automatically), or pass `--fonts-dir "<folder>"`.

| Role | Family | Weights | Official download |
|---|---|---|---|
| Headline | DM Serif Display | Regular, Italic | fonts.google.com/specimen/DM+Serif+Display |
| Text | Newsreader | 400, 600 (the variable file covers both) | fonts.google.com/specimen/Newsreader |
| Labels | Instrument Sans | 500, 600 (the variable file covers both) | fonts.google.com/specimen/Instrument+Sans |

Needed only for the matching `--lang`:

| Language | Families | Weights | Official download |
|---|---|---|---|
| `zh` | Noto Serif SC, Noto Sans SC | serif 400, 600, 900; sans 500, 600 | fonts.google.com/noto/specimen/Noto+Serif+SC and fonts.google.com/noto/specimen/Noto+Sans+SC |
| `ja` | Noto Serif JP, Noto Sans JP | serif 400, 600, 900; sans 500, 600 | fonts.google.com/noto/specimen/Noto+Serif+JP and fonts.google.com/noto/specimen/Noto+Sans+JP |
| `ko` | Noto Serif KR, Noto Sans KR | serif 400, 600, 900; sans 500, 600 | fonts.google.com/noto/specimen/Noto+Serif+KR and fonts.google.com/noto/specimen/Noto+Sans+KR |

The variable font files from these pages cover every listed weight. `--check-env --lang <code>` names any family or weight that is still missing and nothing is counted while fonts are missing. Chinese, Japanese and Korean fonts are large, which is why the skill links to the official pages instead of shipping them.
