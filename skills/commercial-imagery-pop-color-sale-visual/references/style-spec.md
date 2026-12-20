# Pop Color Block (撞色快闪): Sale Key Visual Spec (v1)

This Skill implements Skilland's shared **Pop Color Block (撞色快闪)** visual language (machine-readable tokens in `assets/styles/pop-color-block.json`, base stylesheet `assets/pop-color-block.css`, WCAG contrast auditor `assets/pop-color-block.js`, and sale multi-format extension `assets/sale-pop.css`).

## 1. Three canonical palettes

All three palettes share identical token roles and pass WCAG 2.1 AA (≥ 4.5:1 normal text, ≥ 3.0:1 large text) verified both ahead of rendering and in the rendered DOM via `assets/pop-color-block.js`:

| Role | Token | `volt-cobalt` (default) | `coral-lime` | `cyber-tangerine` | Used for |
|---|---|---|---|---|---|
| Canvas base | `bg` | `#F9F8F2` | `#FFF9F5` | `#111524` | dotted geometric canvas backdrop |
| Primary block | `primary` / `on_primary` | `#1446FF` / `#FFFFFF` | `#D61F48` / `#FFFFFF` | `#FF6B2B` / `#111318` | top/left geometric hero block, coupon bar, item badges |
| Flash accent | `flash` / `on_flash` | `#FFE600` / `#111318` | `#C8FF2E` / `#111318` | `#00E5C3` / `#111318` | diagonal split, store pill, flash burst tile, `-45deg` stripe bar, spend-save perk |
| Pop price block | `pop` / `on_pop` | `#D81B43` / `#FFFFFF` | `#111318` / `#C8FF2E` | `#FFE600` / `#111318` | oversized hero price tag & primary CTA pill |
| Ink / muted | `ink` / `muted` | `#111318` / `#3E4452` | `#111318` / `#473D41` | `#FFFFFF` / `#C8D0E4` | headlines, item names, struck prices and fine print |
| Border & shadow | `border` / `shadow` | `#111318` / `#111318` | `#111318` / `#111318` | `#00E5C3` / `#06080F` | crisp 4–5 px ink borders and hard offset shadows (`6–10 px`, `0 px` blur) |

Optional `brand_accent` (`--brand-accent #RRGGBB` or brief field) overrides `primary` only when its WCAG contrast against `#FFFFFF` or `#111318` is ≥ 4.5:1; `on_primary` automatically picks the higher-contrast ink.

## 2. Geometry & visual motifs

- **Hard-edged color-block framing:** every container (`.sale-hero-box`, `.sale-burst-box`, `.sale-hero-tag`, `.sale-item-card`, `.sale-perk-box`, `.sale-cta-pill`) carries a `4–5 px` solid border and opaque hard offset shadow (`6–10 px`, zero blur). No soft gradients or fuzzy shadows.
- **Diagonal split & `-45deg` flash stripe:** portrait and print posters anchor the top with a primary color block + angled flash split; the 16:9 banner anchors the left with a full-height primary block + corner flash accent; a repeating `-45deg` stripe divider separates the campaign header from the offer grid.
- **Oversized tabular price tag (大字价签):** pairs a high-contrast flash burst tile (e.g. `30% OFF` / `7折` / `SAVE $30`) with the pop price block displaying tabular numerals (`68–96 px`), optional verified struck-through original price (`was`), and limit/eligibility notes.

## 3. Multi-format safe areas & print bleed

| Format | Dimensions | Safe margins (T R B L) | Print bleed & marks |
|---|---|---|---|
| `banner-16x9` | `1600×900` PNG | `32 44 28 44` | Screen |
| `poster-3x4` | `1080×1440` PNG | `40 40 38 40` | Screen |
| `poster-9x16` | `1080×1920` PNG | `116 46 248 46` | Screen (bottom 248 px clear for story UI) |
| `poster-1x1` | `1080×1080` PNG | `30 36 32 36` | Screen |
| `poster-a4` | `1240×1740` PNG + `216×303 mm` PDF | `62 62 58 62` | 3 mm bleed (`210×297 mm` trim) + 4-corner trim marks |
| `poster-a3` | `1240×1744` PNG + `303×426 mm` PDF | `62 62 58 62` | 3 mm bleed (`297×420 mm` trim) + 4-corner trim marks |
