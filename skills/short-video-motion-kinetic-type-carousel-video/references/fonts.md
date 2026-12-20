# Fonts

Fonts are not bundled. Install them, put the files in a `fonts/` folder in the workspace, or pass `--fonts-dir <folder>`. `--check-env` names any font that is missing for the chosen language.

| Role | Font | Licence | Official download | Used for |
|---|---|---|---|---|
| Big type | Barlow Condensed (Black) | SIL OFL 1.1 | fonts.google.com/specimen/Barlow+Condensed | every language |
| Text | Barlow (SemiBold, Bold) | SIL OFL 1.1 | fonts.google.com/specimen/Barlow | every language |
| Emphasis | DM Serif Display (Italic) | SIL OFL 1.1 | fonts.google.com/specimen/DM+Serif+Display | English |
| Chinese | Noto Sans SC (Black, Bold) | SIL OFL 1.1 | fonts.google.com/noto/specimen/Noto+Sans+SC | `--lang zh` |
| Japanese | Noto Sans JP (Black, Bold) | SIL OFL 1.1 | fonts.google.com/noto/specimen/Noto+Sans+JP | `--lang ja` |
| Korean | Noto Sans KR (Black, Bold) | SIL OFL 1.1 | fonts.google.com/noto/specimen/Noto+Sans+KR | `--lang ko` |

When a font is missing, the check accepts a listed alternate that is already installed (for example Oswald or Anton for the big type, Inter for text, Georgia for emphasis, Source Han Sans or the system CJK font for Chinese, Japanese and Korean). Flush lines keep their exact width with an alternate, but letter shapes are stretched or squeezed a little more, so the look is closest with the fonts above. The audit report lists which font was used for each role.
