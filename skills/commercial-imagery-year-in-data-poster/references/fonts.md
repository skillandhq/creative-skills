# Fonts

All fonts are free under the SIL Open Font License 1.1. They are not bundled. Download them from the official pages below and put the files in `./fonts/` inside your workspace (found automatically) or pass `--fonts-dir "<folder>"`. Installed system copies are also found.

| Role | Family | Weights | Official page |
| --- | --- | --- | --- |
| Display numerals and titles | Big Shoulders Display | 700, 800, 900 | fonts.google.com/specimen/Big+Shoulders+Display |
| Labels and notes | Hanken Grotesk | 400, 600, 700 | fonts.google.com/specimen/Hanken+Grotesk |
| Chart values and tags | JetBrains Mono | 400, 600, 700 | fonts.google.com/specimen/JetBrains+Mono |
| Chinese (`--lang zh`) | Noto Sans SC | 400, 700, 900 | fonts.google.com/noto/specimen/Noto+Sans+SC |
| Japanese (`--lang ja`) | Noto Sans JP | 400, 700, 900 | fonts.google.com/noto/specimen/Noto+Sans+JP |
| Korean (`--lang ko`) | Noto Sans KR | 400, 700, 900 | fonts.google.com/noto/specimen/Noto+Sans+KR |

Only the CJK family for the chosen language is needed. The variable-font downloads cover all listed weights. If a font is missing, `--check-env` names it and nothing is counted.
