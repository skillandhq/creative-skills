# Style Specification — Storybook Lesson Deck (`PPT-079`)

## 1. Visual Identity

- **Metaphor:** An open, hand-bound illustrated children's watercolor picture book placed gently on a warm classroom reading table.
- **Paper & Watercolor Ground:** Subtle cotton-paper grain, soft corner watercolor washes (never distracting behind text), a bound left book-spine strip (`x = 0..14 pt`) with delicate binding stitch (`x = 25 pt`), a top-right swallowtail bookmark ribbon (`x = 918..942 pt`), and a rolling meadow footer line clear of slide numbers.
- **Story Frames:** Rounded illustration frames (`18–22 pt` radius) with warm offset paper shadow, fine inner storybook hairline, and optional folded page-corner ear or top bookmark ribbon tab.
- **Original Artwork:** 24 100% original procedural characters and props drawn with soft bead eyes, rosy cheeks, warm ink outlines and zero embedded text. Never imitates external picture-book, cartoon or film franchises.

## 2. Three Built-In Warm Eye-Care Palettes

All 15 text/background contrast pairs per palette are checked on every build (`text` on paper/card ≥ 7.0:1; muted/accent/pill ink ≥ 4.5:1):

| Palette Key | English / Chinese Name | Paper Ground | Primary Ink | Signature Accent |
|---|---|---|---|---|
| `warm-cream` (default) | Warm Cream Watercolor / 暖奶油水彩 | `#FDF8EE` | `#35271E` | Terracotta Coral `#B6422A` + Sage `#24684B` |
| `forest-tale` | Forest Storybook / 森林故事书 | `#F6F9F2` | `#223228` | Forest Moss `#246648` + Fox Chestnut `#B24522` |
| `sunny-picnic` | Sunny Picnic Book / 晴空野餐 | `#F7FAFD` | `#253042` | Picnic Sky `#1E5C94` + Berry Red `#B23244` |

Custom `brand.accent` hex values are automatically lightness-adjusted when needed to preserve ≥ 4.5:1 classroom contrast.

## 3. Typography & Classroom Readability

- **Editable PPTX (`16:9`):** Uses `Noto Sans` (Latin) and `Noto Sans SC` / `Noto Sans JP` / `Noto Sans KR` (CJK) so every box matches `skilland_pptx` 0.1.0 metrics with zero overflow across PowerPoint, Keynote and LibreOffice Impress.
- **Projection Size Rule:** `S_min = max(24, ceil(3.8 * D / H))` pt (default ratio `6.0` → `24 pt`, hard ceiling `32 pt`). Age bands scale default body size (`k2`: 32 pt, `g35`: 28 pt, `g68`: 28/24 pt, `g9`: 26/24 pt).
- **A4 Portrait Handout & Answer Key:** White-ground ink-saving print layout (`16 mm` margins, `595.28 × 841.89 pt`). Automatically loads handwritten/friendly SIL OFL Latin faces (`Patrick Hand` or `Kalam` headings, `Nunito` or `Quicksand` body) when available locally or via `--fonts-dir`, falling back cleanly to `Noto Sans` + CJK `Noto Sans`.
