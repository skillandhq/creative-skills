# Fonts

All fonts are free under the SIL Open Font License and are not bundled. Install them, or put the files in a `fonts/` folder in the workspace, or pass `--fonts-dir <folder>`. `--check-env --style <style> --lang <lang>` lists exactly what the chosen style and language still need.

| Use | Family | Needed for | Official download |
|---|---|---|---|
| Body, names, information band; titles in `marquee` | Hanken Grotesk (400 to 800) | every run | fonts.google.com/specimen/Hanken+Grotesk |
| Dates, times, small labels | IBM Plex Mono (500, 600) | every run | fonts.google.com/specimen/IBM+Plex+Mono |
| Titles and numerals in `lecture-hall` | Newsreader (400 to 600) | `--style lecture-hall` | fonts.google.com/specimen/Newsreader |
| Titles and numerals in `night-signal` | Archivo (800) | `--style night-signal` | fonts.google.com/specimen/Archivo |
| Chinese text | Noto Sans SC (400, 700, 900) | `--lang zh` | fonts.google.com/noto/specimen/Noto+Sans+SC |
| Chinese serif titles | Noto Serif SC (600) | `--lang zh --style lecture-hall` | fonts.google.com/noto/specimen/Noto+Serif+SC |
| Japanese text | Noto Sans JP (400, 700, 900) | `--lang ja` | fonts.google.com/noto/specimen/Noto+Sans+JP |
| Japanese serif titles | Noto Serif JP (600) | `--lang ja --style lecture-hall` | fonts.google.com/noto/specimen/Noto+Serif+JP |
| Korean text | Noto Sans KR (400, 700, 900) | `--lang ko` | fonts.google.com/noto/specimen/Noto+Sans+KR |
| Korean serif titles | Noto Serif KR (600) | `--lang ko --style lecture-hall` | fonts.google.com/noto/specimen/Noto+Serif+KR |

Chinese, Japanese and Korean font files are large, so only the download pages are given. If a Noto Sans weight is missing, an installed system font of the same script is used for that weight (Microsoft YaHei or PingFang SC, Yu Gothic or Hiragino Sans, Malgun Gothic or Apple SD Gothic Neo); the environment check reports a gap only when neither is present.

The print PDF embeds the fonts it uses. Check each font's licence if you redistribute the files themselves.
