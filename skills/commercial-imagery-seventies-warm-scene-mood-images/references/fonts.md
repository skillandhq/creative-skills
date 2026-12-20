# Fonts

All fonts are free under the SIL Open Font License. They are not bundled. Install them, or put the files in a `fonts/` folder in the workspace, or pass `--fonts-dir`.

| Role | Font | Languages | Download |
|---|---|---|---|
| Headlines | Lilita One | all | fonts.google.com/specimen/Lilita+One |
| Brand, taglines, labels | DM Sans (500 to 700) | all | fonts.google.com/specimen/DM+Sans |
| Chinese headlines and text | Noto Sans SC (700, 900) | zh | fonts.google.com/noto/specimen/Noto+Sans+SC |
| Japanese headlines | Mochiy Pop One | ja | fonts.google.com/specimen/Mochiy+Pop+One |
| Japanese text | Noto Sans JP (500, 700) | ja | fonts.google.com/noto/specimen/Noto+Sans+JP |
| Korean headlines | Do Hyeon | ko | fonts.google.com/specimen/Do+Hyeon |
| Korean text | Noto Sans KR (500, 700) | ko | fonts.google.com/noto/specimen/Noto+Sans+KR |

Only the fonts for the chosen `--lang` are required. `--check-env` lists any that are missing before a task is counted.

Chinese headlines use the heaviest weight of Noto Sans SC. It is bold rather than rounded; the rounded look in Chinese sets comes from the Latin brand line, the stripes and the scene shapes.
