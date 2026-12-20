# Allowed Fonts & Official Download Pages (SIL OFL Only)

No font binaries are bundled inside this Skill package. All fonts are discovered offline on the user's machine (system font folders, user font folders, or `--fonts-dir <folder>`). System fonts such as Arial, Helvetica, Microsoft YaHei, PingFang, and DejaVu are intentionally excluded.

## Western Fonts (Required for All Languages)

| Role | Primary Family | Weights | Allowed Alternates | License | Official Download |
|---|---|---|---|---|---|
| `marker` (Headlines, badges, stamps) | **Caveat Brush** | 400 | Caveat, Kalam | SIL OFL 1.1 | https://fonts.google.com/specimen/Caveat+Brush |
| `note` (Sticky notes, tags, handles) | **Patrick Hand** | 400 | Caveat, Kalam, Gochi Hand | SIL OFL 1.1 | https://fonts.google.com/specimen/Patrick+Hand |
| `body` (Readable explanations, recaps) | **Nunito** | 400, 600, 700 | Plus Jakarta Sans, Inter | SIL OFL 1.1 | https://fonts.google.com/specimen/Nunito |

## CJK Fonts (Required Only for the Matching Delivery Language)

| Language | Primary Family | Weights | Expressive OFL Alternates | License | Official Download |
|---|---|---|---|---|---|
| Simplified Chinese (`zh`) | **Noto Sans SC** | 400, 700 | LXGW WenKai, ZCOOL KuaiLe | SIL OFL 1.1 | https://fonts.google.com/noto/specimen/Noto+Sans+SC |
| Japanese (`ja`) | **Noto Sans JP** | 400, 700 | Yusei Magic, Zen Maru Gothic | SIL OFL 1.1 | https://fonts.google.com/noto/specimen/Noto+Sans+JP |
| Korean (`ko`) | **Noto Sans KR** | 400, 700 | Gaegu, Jua | SIL OFL 1.1 | https://fonts.google.com/noto/specimen/Noto+Sans+KR |

## Installing Without Admin Rights

Download the TTF/OTF files from the official Google Fonts pages above into any folder (for example `<workspace>/fonts/`), then pass `--fonts-dir "<workspace>/fonts"` to `scripts/render.py`. When a primary family is missing and an allowed OFL alternate is present, `check-report.md` records the exact resolved family and weights.
