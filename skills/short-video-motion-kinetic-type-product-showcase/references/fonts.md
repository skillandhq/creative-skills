# Fonts

Fonts are not bundled with this skill. Install them, or put the files in a `fonts` folder inside the workspace, or pass `--fonts-dir <folder>`.

| Role | Family | Weights | Licence | Official page |
|---|---|---|---|---|
| Display | Anton | Regular | SIL Open Font License 1.1 | fonts.google.com/specimen/Anton |
| Labels | Barlow Condensed | SemiBold 600, Bold 700 | SIL Open Font License 1.1 | fonts.google.com/specimen/Barlow+Condensed |
| Chinese | Noto Sans SC | Black 900, Bold 700 | SIL Open Font License 1.1 | fonts.google.com/noto/specimen/Noto+Sans+SC |
| Japanese | Noto Sans JP | Black 900, Bold 700 | SIL Open Font License 1.1 | fonts.google.com/noto/specimen/Noto+Sans+JP |
| Korean | Noto Sans KR | Black 900, Bold 700 | SIL Open Font License 1.1 | fonts.google.com/noto/specimen/Noto+Sans+KR |

The Chinese, Japanese and Korean families are large, so they are downloaded from the official page instead of being shipped here. Only the family for the chosen language is needed.

## When a font is missing

`--check-env` names every missing family together with its download page. If a close substitute is installed (for example Bebas Neue or Oswald for Anton, or the system CJK face), it is used: the widths of the substitute are measured locally, all display lines are re-fitted, and the audit report lists the substitution under `fonts.notes`. The look is closest with the families in the table.
