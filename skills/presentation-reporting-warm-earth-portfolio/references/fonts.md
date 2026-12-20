# Fonts

The deck names these families. All are free under the SIL Open Font License 1.1. No font file is bundled with this Skill.

| Use | Family | Official download |
|---|---|---|
| Headings, statements, notes | Noto Serif | fonts.google.com/noto/specimen/Noto+Serif |
| Captions, labels, body text | Noto Sans | fonts.google.com/noto/specimen/Noto+Sans |
| Chinese headings / text | Noto Serif SC / Noto Sans SC | fonts.google.com/noto/specimen/Noto+Serif+SC and fonts.google.com/noto/specimen/Noto+Sans+SC |
| Japanese headings / text | Noto Serif JP / Noto Sans JP | fonts.google.com/noto/specimen/Noto+Serif+JP and fonts.google.com/noto/specimen/Noto+Sans+JP |
| Korean headings / text | Noto Serif KR / Noto Sans KR | fonts.google.com/noto/specimen/Noto+Serif+KR and fonts.google.com/noto/specimen/Noto+Sans+KR |

## Where the Skill looks

1. Fonts installed on the computer.
2. A `fonts` folder in the folder you run from.
3. Any folder given with `--fonts-dir`.

`--check-env --lang <language>` lists a missing family by name. Put the downloaded `.ttf` or `.otf` files into `./fonts` and run the check again.

The slide PNG files always use the font files from `./fonts` or `--fonts-dir`. The PDF is written by LibreOffice, which only uses installed fonts: when a family is only in a folder and not installed, the PDF shows a substitute for it (most visible in Japanese and Korean). Install the families to avoid that.

On Windows there is a second way, `--register-fonts`. It is off by default. With it, font files that are not installed are registered for the current Windows sign-in session (`AddFontResourceW`) while LibreOffice writes the PDF, and unregistered again as soon as LibreOffice has finished. During those seconds other programs of the same session can see the fonts too. Nothing is copied into the system, no setting is written and no administrator rights are needed. A registration visible to this skill alone was tried and does not reach LibreOffice. `--register-fonts` was verified on Windows 11 with LibreOffice; it does nothing on macOS and Linux, where the families have to be installed.

## If a font is missing when the deck is opened

The PPTX stores font names, not font files. A computer without Noto Serif or Noto Sans shows a substitute, and line breaks can move. Install the families above on the computer you present from, or share the PDF, which has the fonts embedded by LibreOffice.

Italic is used for the discipline line and the maker's note in English only. Chinese, Japanese and Korean text is never slanted.
