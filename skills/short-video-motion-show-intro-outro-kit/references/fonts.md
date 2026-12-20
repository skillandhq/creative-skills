# Fonts

The kit ships no font files. It uses fonts already installed on the computer, a `fonts/` folder in the
workspace, or a folder given with `--fonts-dir`. All families below are free (SIL Open Font License);
download them only from the official pages listed here. Variable and static files both work.

`--check-env --preset <look> --langs <languages>` lists exactly which families are missing for the run.
For Chinese, Japanese and Korean the first family is the look's own choice; when it is missing the Noto
family after it is used and the run says so. When neither is installed, the run stops before reading the
show details and names the missing family.

## Families per look

| Look | Role | Latin | Chinese | Japanese | Korean |
|---|---|---|---|---|---|
| Broadcast Desk | show name, names, labels | IBM Plex Sans Condensed (700, 600) | Noto Sans SC | IBM Plex Sans JP → Noto Sans JP | IBM Plex Sans KR → Noto Sans KR |
| Broadcast Desk | titles, small text | IBM Plex Sans (500) | Noto Sans SC | IBM Plex Sans JP → Noto Sans JP | IBM Plex Sans KR → Noto Sans KR |
| Broadcast Desk | episode number, clock | IBM Plex Mono (600) | Noto Sans SC | Noto Sans JP | Noto Sans KR |
| Marquee Night | show name, chapter titles | Bungee | ZCOOL QingKe HuangYou → Noto Sans SC | Reggae One → Noto Sans JP | Black Han Sans → Noto Sans KR |
| Marquee Night | names, titles | Archivo (700, 500) | Noto Sans SC | Noto Sans JP | Pretendard → Noto Sans KR |
| Lo-fi Studio | everything | Quicksand (700, 600, 500) | LXGW WenKai → Noto Serif SC | Klee One → Noto Sans JP | Gowun Dodum → Noto Sans KR |

## Official download pages

Checked on 2026-12-03.

| Family | Page |
|---|---|
| IBM Plex Sans Condensed | https://fonts.google.com/specimen/IBM+Plex+Sans+Condensed |
| IBM Plex Sans | https://fonts.google.com/specimen/IBM+Plex+Sans |
| IBM Plex Mono | https://fonts.google.com/specimen/IBM+Plex+Mono |
| IBM Plex Sans JP | https://fonts.google.com/specimen/IBM+Plex+Sans+JP |
| IBM Plex Sans KR | https://fonts.google.com/specimen/IBM+Plex+Sans+KR |
| Bungee | https://fonts.google.com/specimen/Bungee |
| Archivo | https://fonts.google.com/specimen/Archivo |
| Quicksand | https://fonts.google.com/specimen/Quicksand |
| Noto Sans SC | https://fonts.google.com/noto/specimen/Noto+Sans+SC |
| Noto Serif SC | https://fonts.google.com/noto/specimen/Noto+Serif+SC |
| Noto Sans JP | https://fonts.google.com/noto/specimen/Noto+Sans+JP |
| Noto Sans KR | https://fonts.google.com/noto/specimen/Noto+Sans+KR |
| ZCOOL QingKe HuangYou | https://fonts.google.com/specimen/ZCOOL+QingKe+HuangYou |
| LXGW WenKai | https://github.com/lxgw/LxgwWenKai |
| Reggae One | https://fonts.google.com/specimen/Reggae+One |
| Klee One | https://fonts.google.com/specimen/Klee+One |
| Black Han Sans | https://fonts.google.com/specimen/Black+Han+Sans |
| Pretendard | https://github.com/orioncactus/pretendard |
| Gowun Dodum | https://fonts.google.com/specimen/Gowun+Dodum |

## Installing

- Windows: right-click the font files → Install (for the current user, no administrator rights needed).
- macOS: double-click the file → Install Font.
- Linux: copy the files to `~/.local/share/fonts` and run `fc-cache -f`.
- Without installing: copy the font files (or the unzipped family folders) into `fonts/` in the workspace,
  or pass `--fonts-dir <folder>`.

Run `--check-env` again afterwards. `FONTS.md` in each output folder lists the files the run actually used.
