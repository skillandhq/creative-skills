# Fonts

The Skill ships no font files. It uses these families, all under the SIL Open Font License 1.1:

| Family | Used for | Official download |
|---|---|---|
| Noto Sans (Regular, Bold) | Latin text and digits in every language | fonts.google.com/noto/specimen/Noto+Sans |
| Noto Sans SC (Regular, Bold) | Simplified Chinese proposals | fonts.google.com/noto/specimen/Noto+Sans+SC |
| Noto Sans JP (Regular, Bold) | Japanese proposals | fonts.google.com/noto/specimen/Noto+Sans+JP |
| Noto Sans KR (Regular, Bold) | Korean proposals | fonts.google.com/noto/specimen/Noto+Sans+KR |

## Where the Skill looks

1. A `fonts/` folder in the workspace.
2. Every folder passed with `--fonts-dir`.
3. The system font folders.

`--check-env --lang ja` (or `zh`, `ko`) names a missing family before any task is counted.

## What needs which font

- The PPTX names the families and does not embed them. A computer without a family shows a substitute until the font is installed.
- The slide PNG files are laid out by LibreOffice and then drawn by the browser with the font files found above. LibreOffice itself only sees fonts installed in the system: when a family is available only through `--fonts-dir`, line breaks are computed with a substitute and letter shapes come from the real font, so a preview can differ slightly from the deck opened with the font installed. Install the family for exact previews.
- `proposal-deck.pdf` is written by LibreOffice alone and uses system fonts only.
- `quote.xlsx` names Noto Sans; a spreadsheet program without it uses its default font.
