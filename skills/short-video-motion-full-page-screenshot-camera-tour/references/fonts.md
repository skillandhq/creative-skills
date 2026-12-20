# Fonts

Fonts are not bundled. Install them, put the files in `./fonts` inside the workspace, or pass `--fonts-dir <folder>`. All are under the SIL Open Font License.

| Role | Family | Used for | Official download |
|---|---|---|---|
| Sans | Instrument Sans (500, 700) | caption bar, showcase titles | fonts.google.com/specimen/Instrument+Sans |
| Mono | IBM Plex Mono (500, 700) | numbers, web address, chips | fonts.google.com/specimen/IBM+Plex+Mono |
| Chinese | Noto Sans SC (700) | `--lang zh` | fonts.google.com/noto/specimen/Noto+Sans+SC |
| Japanese | Noto Sans JP (700) | `--lang ja` | fonts.google.com/noto/specimen/Noto+Sans+JP |
| Korean | Noto Sans KR (700) | `--lang ko` | fonts.google.com/noto/specimen/Noto+Sans+KR |

Accepted alternates when the first choice is missing: Inter, Hanken Grotesk or DM Sans for the sans; JetBrains Mono or Space Mono for the mono; Source Han Sans or the system CJK font (Microsoft YaHei, Yu Gothic, Malgun Gothic) for Chinese, Japanese and Korean. The environment check names any missing family, and the audit report records which files were used.

The fonts inside your screenshots are part of the picture and need no installation.
