# Fonts

The images use free fonts under the SIL Open Font License. They are not bundled with this skill. Install them for the current user, or put the files in a `fonts/` folder in the workspace, or pass `--fonts-dir <folder>`.

| Role | Family | Weights | Needed for | Official download |
|---|---|---|---|---|
| Display | Archivo | 900 | every language | fonts.google.com/specimen/Archivo |
| Body | Instrument Sans | 500, 700 | every language | fonts.google.com/specimen/Instrument+Sans |
| Chinese | Noto Sans SC | 700, 900 | `--lang zh` | fonts.google.com/noto/specimen/Noto+Sans+SC |
| Japanese | Noto Sans JP | 500, 700, 900 | `--lang ja` | fonts.google.com/noto/specimen/Noto+Sans+JP |
| Korean | Noto Sans KR | 500, 700, 900 | `--lang ko` | fonts.google.com/noto/specimen/Noto+Sans+KR |

`--check-env --lang <code>` lists exactly which families and weights are missing for that language. Variable font files cover all listed weights.

If a font is missing, the run stops at the tool check and nothing is counted. No substitute font is used, because a different font would change line breaks and could push text outside its area.
