# Japanese Airy Light Minimal Menu Style Spec

## Visual Grammar (`日式清透`)

- **Luminous Breathing Whitespace (`35%+` open paper air):** Wide outer margins, gentle vertical cadence, translucent pale paper grounds with soft corner light wash, and zero heavy dark boxes or ornate lattice borders.
- **Whisper-Thin Structural Hairlines:** `0.75px–1px` borders, `1px dotted` tabular price leaders, and `4.5px` accent micro-dots keep every dish row effortless to scan in print or at arm's length on a counter screen.
- **Restrained Vertical CJK & Editorial Accents:**
  - `zh` and `ja` menus use upright `writing-mode: vertical-rl` seasonal column rails (`初秋旬味` / `旬味・季節の献立`) and CJK chapter markers (`壱`, `弐`, `参`, `肆`).
  - `en` and `ko` menus pair refined vertical micro-caps seasonal side-tags with editorial chapter numerals (`01`, `02`, `03`, `04`); Korean enforces `word-break: keep-all`.
- **Soft Rounded Photo Framing & Line-Art Culinary Motifs:** Local dish photographs (`--dish-photo`, bound via `data-asset-id`) sit inside a `14px` rounded mat frame with a `0.85px` inset hairline. When no photo is provided, choose from three original `1.25px` stroke SVG motifs: `ceramic-bowl`, `matcha-whisk`, or `seasonal-leaf`.

## Curated Palettes (WCAG >= 4.5:1)

All definitions live in `assets/styles/airy-light-menu-themes.json` and `scripts/core/styles.py`. Passing `--accent #RRGGBB` overrides the accent hue with automatic WCAG AA (>= 4.5:1) darkening against the paper ground.

| Palette ID | Name (EN / ZH / JA / KO) | Paper Base | Primary Ink | Secondary Ink | Accent |
|---|---|---|---|---|---|
| `washi-matcha` (default) | Washi & Matcha / 和纸抹茶 / 和紙・抹茶 / 와시 말차 | `#FAF9F6` | `#242926` | `#5A615C` | `#4E6B58` |
| `shio-cerulean` | Shio & Cerulean / 海盐晴蓝 / 海塩・晴藍 / 시오 세룰리안 | `#F7F9FB` | `#1F2A37` | `#4E5E70` | `#3B6B8A` |
| `kinako-sand` | Kinako & Sand / 黄豆暖砂 / きなこ・砂色 / 키나코 샌드 | `#FBF8F3` | `#2D251E` | `#615449` | `#8A5A44` |

## Five Output Formats

| Format Key | Deliverable | Dimensions / Print Spec | Notes |
|---|---|---|---|
| `board-16x9` | `board-16x9.png` | `1920 × 1080 px` | Counter screen / digital menu board & listing hero |
| `print-a4` | `print-a4.pdf` + `print-a4-preview.png` | `216 × 303 mm` (`210 × 297 mm` w/ `--no-bleed`) | 3 mm bleed + 4-corner trim marks; `1200 × 1684 px` proof |
| `mobile-3x4` | `mobile-3x4.png` | `1200 × 1600 px` | Mobile ordering & local-lifestyle merchant card |
| `stand-a5` | `stand-a5.pdf` + `stand-a5-preview.png` | `154 × 216 mm` (`148 × 210 mm` w/ `--no-bleed`) | 3 mm bleed + trim marks; top 6 signature/seasonal picks |
| `print-a3` | `print-a3.pdf` + `print-a3-preview.png` | `426 × 303 mm` (`420 × 297 mm` w/ `--no-bleed`) | Optional (`--print-size a3\|both`); bi-fold spread with center fold guide |
