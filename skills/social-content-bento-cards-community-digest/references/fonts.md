# Required SIL OFL Fonts (Not Bundled)

No font files are bundled inside this Skill. `--check-env` searches `--fonts-dir`, workspace `./fonts`, and standard OS/user font folders.

| Role | Primary Family | Accepted Alternates | Weights | Official Download Page |
|---|---|---|---|---|
| Display & UI | Manrope | Inter, DM Sans | 400, 600, 700, 800 | `fonts.google.com/specimen/Manrope` |
| Monospace (KPIs/Dates) | JetBrains Mono | IBM Plex Mono | 400, 600, 700 | `fonts.google.com/specimen/JetBrains+Mono` |
| Chinese (`--lang zh`) | Noto Sans SC | Source Han Sans SC | 400, 700 | `fonts.google.com/noto/specimen/Noto+Sans+SC` |
| Japanese (`--lang ja`) | Noto Sans JP | — | 400, 700 | `fonts.google.com/noto/specimen/Noto+Sans+JP` |
| Korean (`--lang ko`) | Noto Sans KR | — | 400, 700 | `fonts.google.com/noto/specimen/Noto+Sans+KR` |

## Zero-Admin Installation

If you do not have OS admin permissions, unzip the TTF/OTF files into `./fonts` inside your current workspace (discovered automatically) or pass `--fonts-dir "<path>"`.
