# Fonts

Read this when `--check-env` reports missing fonts. No font files are bundled inside this Skill; every required font is free under SIL OFL from its official distribution page.

## Where `render.py` searches

1. Installed user and system font folders (`C:\Windows\Fonts`, `%LOCALAPPDATA%\Microsoft\Windows\Fonts`, `~/Library/Fonts`, `/Library/Fonts`, `~/.local/share/fonts`, `/usr/share/fonts`).
2. A `./fonts/` folder inside the current workspace.
3. Any extra folders passed with `--fonts-dir` (repeatable).

## Required fonts by language

| Role | Preferred family (weights) | Allowlisted fallback | Official download page |
|---|---|---|---|
| Executive display serif | Noto Serif (400, 700) | IBM Plex Serif / Source Serif 4 / Liberation Serif / DejaVu Serif | `fonts.google.com/noto/specimen/Noto+Serif` |
| Corporate sans & chart labels | IBM Plex Sans (400, 600, 700) | Inter / Source Sans 3 / Noto Sans / Liberation Sans | `fonts.google.com/specimen/IBM+Plex+Sans` |
| Tabular mono tags & counters | Cascadia Mono (400, 700) | IBM Plex Mono / JetBrains Mono / DejaVu Sans Mono / Liberation Mono | `github.com/microsoft/cascadia-code` |
| Simplified Chinese (`--lang zh`) | Noto Sans SC (400, 700) | Source Han Sans SC | `fonts.google.com/noto/specimen/Noto+Sans+SC` |
| Japanese (`--lang ja`) | Noto Sans JP (400, 700) | Source Han Sans JP | `fonts.google.com/noto/specimen/Noto+Sans+JP` |
| Korean (`--lang ko`) | Noto Sans KR (400, 700) | Source Han Sans KR | `fonts.google.com/noto/specimen/Noto+Sans+KR` |

All used font subsets are embedded inside the output LinkedIn PDF so slides render identically across desktop and mobile apps.
