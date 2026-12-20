# Fonts

The card uses free fonts under the SIL Open Font License 1.1. They are not bundled with the skill: the Chinese, Japanese and Korean families are large, so each user installs only what their language needs. Download from the official pages below, then either install them system-wide or drop the files into a `fonts/` folder in the workspace (or pass `--fonts-dir "<folder>"`).

| Role | Family | Weights used | Needed for | Official page |
|---|---|---|---|---|
| Handwritten headline, name, sign-off, number in the wreath | Caveat | 500, 700 | every language | fonts.google.com/specimen/Caveat |
| Handwritten message, date line, print slug | Kalam | 300, 400 | every language | fonts.google.com/specimen/Kalam |
| Chinese headline and message | Noto Serif SC | 600 | `--lang zh` | fonts.google.com/noto/specimen/Noto+Serif+SC |
| Japanese headline and message | Noto Serif JP | 400, 700 | `--lang ja` | fonts.google.com/noto/specimen/Noto+Serif+JP |
| Korean headline and message | Noto Serif KR | 400, 700 | `--lang ko` | fonts.google.com/noto/specimen/Noto+Serif+KR |

Notes

- `--check-env --lang <code>` lists exactly which families are missing for that language. Nothing is counted while the check reports gaps.
- Variable font files (for example `Caveat[wght].ttf`) and static files both work.
- The licence of each family is published on its official page. If you redistribute a card file with embedded fonts (the print PDF embeds subsets), the OFL allows it.
- Chinese, Japanese and Korean lines are set in a serif face on purpose: it reads cleanly at small print sizes, and the Caveat flourish above it carries the handwritten feel. Handwriting-style CJK fonts are not required.
