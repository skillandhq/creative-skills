# Supported SIL OFL Fonts

Font files are **not bundled** inside this Skill. The Skill searches `--fonts-dir`, workspace `./fonts`, and standard OS font directories before rendering. Only SIL Open Font License 1.1 fonts below are used; system fallback fonts (Arial, Helvetica, Microsoft YaHei, PingFang, DejaVu) are never used.

## Four-language font roles

- **English / Latin (`--lang en`)**:
  - Headline (`700`, `800`): **Plus Jakarta Sans** (`https://fonts.google.com/specimen/Plus+Jakarta+Sans`) → alternates: **Hanken Grotesk** (`https://fonts.google.com/specimen/Hanken+Grotesk`), **Inter** (`https://fonts.google.com/specimen/Inter`)
  - Body / Chips (`500`, `600`): **Inter** (`https://fonts.google.com/specimen/Inter`) → alternates: **Plus Jakarta Sans**, **Hanken Grotesk**
  - Badges / Mono (`600`, `700`): **JetBrains Mono** (`https://fonts.google.com/specimen/JetBrains+Mono`) → alternates: **Inter**, **Plus Jakarta Sans**
- **Simplified Chinese (`--lang zh`)**:
  - Headline (`700`, `800`) & Body (`500`, `600`): **Noto Sans SC** (`https://fonts.google.com/noto/specimen/Noto+Sans+SC`)
  - Badges / Mono (`600`, `700`): **JetBrains Mono** → fallback **Noto Sans SC**
- **Japanese (`--lang ja`)**:
  - Headline (`700`, `800`) & Body (`500`, `600`): **Noto Sans JP** (`https://fonts.google.com/noto/specimen/Noto+Sans+JP`)
  - Badges / Mono (`600`, `700`): **JetBrains Mono** → fallback **Noto Sans JP**
- **Korean (`--lang ko`)**:
  - Headline (`700`, `800`) & Body (`500`, `600`): **Noto Sans KR** (`https://fonts.google.com/noto/specimen/Noto+Sans+KR`)
  - Badges / Mono (`600`, `700`): **JetBrains Mono** → fallback **Noto Sans KR**

## Installing without admin rights

1. Download the ZIP for the missing family from the official Google Fonts page above.
2. Either install the `.ttf`/`.otf` files for the current user, or unzip them into a `./fonts` folder inside your workspace.
3. Alternatively pass `--fonts-dir "<path-to-fonts>"` on the command line and rerun `--check-env`.
