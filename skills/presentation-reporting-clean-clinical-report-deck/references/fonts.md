# Fonts

The deck names these font families. All are free under the SIL Open Font License 1.1. They are not bundled with this Skill; install them from the official pages below, or put the font files in a `fonts` folder in your working directory (or pass `--fonts-dir`).

| Family | Used for | Official download page |
|---|---|---|
| Noto Sans (Regular, Bold) | Latin text and all figures | fonts.google.com/noto/specimen/Noto+Sans |
| Noto Sans SC (Regular, Bold) | Simplified Chinese decks | fonts.google.com/noto/specimen/Noto+Sans+SC |
| Noto Sans JP (Regular, Bold) | Japanese decks | fonts.google.com/noto/specimen/Noto+Sans+JP |
| Noto Sans KR (Regular, Bold) | Korean decks | fonts.google.com/noto/specimen/Noto+Sans+KR |

## What happens when a font is missing

- `--check-env` lists the missing family with its purpose and download page and exits with code 2. Nothing is counted towards usage at that point.
- With `--no-preview` fonts are not checked: the PPTX still names the families above, and PowerPoint or LibreOffice substitutes a system font until they are installed.
- The people who open the deck need the same fonts installed to see it exactly as in the PNG previews. The PDF embeds the fonts it was rendered with.

## Licence note

Noto fonts are published by Google under the SIL Open Font License 1.1. The licence text ships with each download. If you redistribute the font files with your own documents, keep that licence file with them.
