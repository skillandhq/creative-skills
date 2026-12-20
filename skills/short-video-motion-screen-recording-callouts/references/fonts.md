# Fonts

The fonts are not bundled. `render.py` looks for them in the system font folders, in `fonts/` inside the workspace and in every `--fonts-dir`, by file name. If a style's font is missing, `--check-env` lists it as a missing tool before anything is counted, and `--render` stops and lists it too (install it, then run again with the same task ID); neither switches to a different font, so every video in a style looks the same. All fonts below are free under the SIL Open Font License; download them only from the official pages.

| Used by | Font | Official download | File names it finds |
|---|---|---|---|
| Studio Spotlight (all text) | Inter | https://github.com/rsms/inter/releases (or https://fonts.google.com/specimen/Inter) | `Inter-*.ttf`, `InterVariable.ttf`, `Inter[opsz,wght].ttf` |
| Blueprint Annotator (text) | IBM Plex Sans | https://github.com/IBM/plex/releases (or https://fonts.google.com/specimen/IBM+Plex+Sans) | `IBMPlexSans-*.ttf` / `.otf` |
| Blueprint Annotator (coordinates, numbers) | IBM Plex Mono | https://github.com/IBM/plex/releases (or https://fonts.google.com/specimen/IBM+Plex+Mono) | `IBMPlexMono-*.ttf` |
| Marker Coach (handwriting) | Kalam | https://fonts.google.com/specimen/Kalam | `Kalam-*.ttf` |
| Marker Coach (text) | Lexend | https://fonts.google.com/specimen/Lexend | `Lexend-*.ttf`, `Lexend-VariableFont_wght.ttf` |

## Chinese, Japanese and Korean

Needed only when `lang` is `zh`, `ja` or `ko`. One of the listed fonts is enough.

| Language | Styles | Font (first found is used) | Official download |
|---|---|---|---|
| zh | all | Noto Sans SC, or Source Han Sans SC | https://fonts.google.com/noto/specimen/Noto+Sans+SC · https://github.com/notofonts/noto-cjk/releases · https://github.com/adobe-fonts/source-han-sans/releases |
| ja | Studio Spotlight, Marker Coach | Noto Sans JP, or Source Han Sans JP | https://fonts.google.com/noto/specimen/Noto+Sans+JP · https://github.com/notofonts/noto-cjk/releases |
| ja | Blueprint Annotator | IBM Plex Sans JP, or Noto Sans JP | https://github.com/IBM/plex/releases · https://fonts.google.com/specimen/IBM+Plex+Sans+JP |
| ko | Studio Spotlight, Marker Coach | Pretendard, or Noto Sans KR | https://github.com/orioncactus/pretendard/releases · https://fonts.google.com/noto/specimen/Noto+Sans+KR |
| ko | Blueprint Annotator | IBM Plex Sans KR, or Noto Sans KR | https://github.com/IBM/plex/releases · https://fonts.google.com/specimen/IBM+Plex+Sans+KR |

Use the per-language files (`NotoSansSC-*.otf`, `NotoSansCJKsc-*.otf`, `NotoSansJP-*`, `NotoSansKR-*`); the all-in-one `NotoSansCJK-*.ttc` is not picked up.

Marker Coach can also use a handwriting face for CJK headings: ZCOOL KuaiLe (zh, https://fonts.google.com/specimen/ZCOOL+KuaiLe), Yusei Magic (ja, https://fonts.google.com/specimen/Yusei+Magic), Gaegu (ko, https://fonts.google.com/specimen/Gaegu). These are optional: without them the CJK text font is used for headings and the marker strokes get 1 px thicker to keep the hand-drawn feel; `delivery-notes.md` does not list this as a problem.

## Installing

- Windows: open the downloaded `.ttf`/`.otf` and choose "Install" (no admin rights needed; it goes to `%LOCALAPPDATA%\Microsoft\Windows\Fonts`), or copy the files into `fonts\` in the workspace.
- macOS: double-click and "Install Font", or copy into `~/Library/Fonts` or `fonts/` in the workspace.
- Then run `--check-env` again with the same `--preset` and `--lang`.
