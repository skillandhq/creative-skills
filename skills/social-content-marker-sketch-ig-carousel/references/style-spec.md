# Marker Sketch Style Specification (Instagram & Threads Explainer Carousel)

This document defines the written **Marker Sketch** visual specification implemented in `assets/styles/marker-sketch.json`, `assets/marker-sketch.css`, `scripts/ms_doodles.py`, and `scripts/ms_html.py`. Keeping the visual tokens declarative allows the same handmade aesthetic to be reused consistently across weekly carousel series and adjacent formats.

## 1. Four Built-In Palettes

| Palette ID | Vibe | Paper / Canvas | Ink | Primary Marker Accent | Highlighter / Sticky |
|---|---|---|---|---|---|
| `mint-paper` (default) | Warm sketchbook + mint marker | `#FAF6EE` (dot `#DDD4C3`) | `#1C2321` | `#0F7A5A` (mint green) | `#AEEFD0` / `#FFF4B8` |
| `sunny-notepad` | Ivory notepad + cobalt marker | `#FFFDF6` (dot `#E0D9C8`) | `#1D2230` | `#1D52C4` (cobalt blue) | `#FFE36E` / `#FFE3C2` |
| `kraft-studio` | Warm kraft paper + terracotta | `#F3E9D8` (dot `#D3C2A6`) | `#261D17` | `#B34022` (terracotta) | `#C7E8B5` / `#FFF1AC` |
| `chalk-marker` | Slate board + bright mint chalk | `#1B2226` (dot `#313D44`) | `#F6F4EC` | `#5CE1B8` (bright mint) | `#245C4C` / `#FFF2A6` |

Custom `--accent "#RRGGBB"` overrides are automatically checked against WCAG 2.1 contrast floors (`ink` >= 7.0:1, `muted`/`accent`/`on_accent`/`highlight` >= 4.5:1, sticky-note text >= 7.0:1).

## 2. Handmade Geometry & Original Artwork

- **Sketchbook paper:** 28 px radial dot grid plus subtle dashed margin lines and corner marker sparkles positioned outside all Instagram UI keepout zones.
- **Double-pass marker frames:** Quadratic slightly curved box edges with natural corner overshoots (`3.2–3.4 px` round-cap strokes) cast over an offset flat pastel wash polygon (`+9 px` down-right).
- **Highlighter swipes:** Any phrase wrapped in `*stars*` receives a slightly slanted (`176deg`) translucent highlighter band (`ms-hi` or `ms-hi-alt`), preserving full contrast.
- **Circled stamps & step badges:** Hand-drawn eccentric ink loops with slight start/end overlap around numbered step badges (`01`–`0N`) and short callout stamps (`circle_word`).
- **Taped sticky notes:** Gently rotated (`±1.1 deg`) pastel note boxes anchored by translucent washi/masking tape strips and crisp drop shadows.
- **Original stick-figure characters (`ms_doodles.py`):** 8 procedural minimalist poses (`pointing`, `lightbulb`, `magnifying`, `checklist`, `building`, `compare`, `celebrate`, `waving`) drawn purely with round-cap vector paths and a pastel accent scarf/prop.
- **24 marker doodle icons:** Single-stroke 56 × 56 vector icons sitting over an offset pastel marker dot.
- **Seeded determinism:** Every wobble curve uses a CRC-32 seed derived from `--seed` (default `marker-01`), so rerunning the same brief and seed produces identical SVG paths.

## 3. Typography & Mobile Readability Floors

- **Western display / marker titles:** `Caveat Brush` 400 (alternates: `Caveat`, `Kalam`).
- **Handwritten sticky notes / pills:** `Patrick Hand` 400 (alternates: `Caveat`, `Kalam`, `Gochi Hand`).
- **Body copy / recap lines:** `Nunito` 400/600/700 (alternates: `Plus Jakarta Sans`, `Inter`).
- **CJK (`zh`, `ja`, `ko`):** `Noto Sans SC` / `Noto Sans JP` / `Noto Sans KR` (400 & 700), with strict kinsoku line-breaking (`sk_layout.CJK_CSS`) and balanced headlines.
- **Zero system font fallbacks:** Arial, Helvetica, Microsoft YaHei, PingFang, and DejaVu never appear in any stylesheet.
- **Mobile readability floors (1080 px canvas):**
  - Headlines `>= 50 px` (`>= 16.7 px` on a 360 px phone)
  - Body text `>= 30 px` (`>= 10.0 px` on a 360 px phone)
  - Sticky notes `>= 28 px`
  - Labels, handles, pills `>= 24 px`

## 4. Reusing Across Formats

To extend this exact Marker Sketch look to another visual format, copy `assets/styles/marker-sketch.json`, `assets/marker-sketch.css`, and `scripts/ms_doodles.py`. Preserve the four palette roles, seeded double-pass strokes, original stick-figure vocabulary, and mobile readability floors.
