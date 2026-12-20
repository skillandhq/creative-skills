# Fonts & Licensing (SIL OFL 1.1)

No font files are bundled inside this Skill package. All fonts belong to the free **SIL Open Font License 1.1** allowlist. Run `render.py --check-env --language <en|zh|ja|ko>` offline to verify installed fonts and see official download pages for any missing family.

## Search Order

1. Extra folders passed via `--fonts-dir <folder>` (repeatable).
2. `./fonts/` inside your current working directory (no admin permissions needed).
3. Installed system and user font folders.

## Font Roles

| Role | Preferred Family (Weights) | Approved SIL OFL Alternates | Official Download Page |
|---|---|---|---|
| `chalk-head` | Kalam (400, 700) | Patrick Hand, IBM Plex Sans, Noto Sans | https://fonts.google.com/specimen/Kalam |
| `chalk-body` | IBM Plex Sans (400, 600, 700) | Inter, Noto Sans, DejaVu Sans | https://fonts.google.com/specimen/IBM+Plex+Sans |
| `chalk-mono` | Cascadia Mono (400, 700) | JetBrains Mono, IBM Plex Mono, DejaVu Sans Mono, Liberation Mono | https://github.com/microsoft/cascadia-code |
| `zh-sans` | Noto Sans SC (400, 700) | Source Han Sans SC | https://fonts.google.com/noto/specimen/Noto+Sans+SC |
| `ja-sans` | Noto Sans JP (400, 700) | Source Han Sans JP | https://fonts.google.com/noto/specimen/Noto+Sans+JP |
| `ko-sans` | Noto Sans KR (400, 700) | Source Han Sans KR | https://fonts.google.com/noto/specimen/Noto+Sans+KR |

Any fallback to an approved alternate is recorded cleanly in `mechanism-audit.json` under `fonts.notes`. If no matching font is installed for the requested language, `--check-env` exits with code `2` before any task usage is counted.
