# Marker Sketch Emphasis — Written Style Specification

This specification locks the tactile paper surfaces, bold charcoal marker strokes, mint highlighter swipes, original hand-drawn doodle icons, motion curves, safe zones, and four-language rules of **Marker Sketch Emphasis Motion Pack** (`short-video-motion-marker-emphasis-pack`, token file `assets/styles/marker-emphasis.json`). It is written so recurring episodes and companion formats keep one recognizable visual language.

## 1. Visual Character

- **Core idea:** Handcrafted desk-notebook emphasis graphics over a talking-head video—warm paper stock, bold charcoal marker ink (`3.5–5 px` borders with hard offset paper shadows), translucent masking tape, mint or butter highlighter swipes, dynamic hand-drawn oval circles, and original minimal marker stick-figure doodles drawn cleanly in SVG.
- **Typography (SIL OFL 1.1 only; zero system font fallbacks):**
  - Latin marker display: `Caveat Brush` (`400`) for bold brush headlines, circled keywords, and oversized numbers.
  - Latin handwritten body: `Patrick Hand` (`400`) for sticky-note checklist steps, comparison cards, and hand-lettered sublines.
  - Latin clean sans: `Plus Jakarta Sans` (`500`, `700`) for bottom captions, unit stamps, and metadata tags.
  - CJK: `Noto Sans SC` (`zh`), `Noto Sans JP` (`ja`), `Noto Sans KR` (`ko`) in `400/700/900` (with optional SIL OFL handwritten alternates `ZCOOL KuaiLe`, `Yusei Magic`, and `Gaegu` when installed locally).
- **Original doodles:** All minimal marker characters and icons (`lightbulb`, `pointer`, `spark`, `check-star`) are original parametric SVG line drawings in `scripts/ms_doodles.py` using uniform rounded stroke caps (`stroke-linecap="round"`, `stroke-linejoin="round"`).

## 2. Colour Palettes & Light-Paper Contrast Floor

| Palette ID | Paper Stock | Primary Ink | Highlighter Swipe | Accent Ink (on Paper) | Sticky Fill | Contrast Floor |
|---|---|---|---|---|---|---|
| `mint-paper` (default, seed 1) | `#FAF6EE` | `#1C1E21` | `#7CE8B9` | `#0D7A54` | `#FFF0A6` | Ink >= 15:1; Accent >= 5.1:1 |
| `butter-notebook` (seed 2) | `#FDF9F0` | `#1F1B18` | `#FDE047` | `#1D5FA8` | `#CFEFFF` | Ink >= 16:1; Accent >= 6.2:1 |
| `kraft-chalk` (seed 3) | `#F2E9DA` | `#181A1F` | `#6EE7C8` | `#A83A16` | `#FFFDF5` | Ink >= 14:1; Accent >= 5.2:1 |

- Custom `--accent #RRGGBB` values are evaluated against the active **light warm paper** via WCAG 2.x relative luminance. If contrast falls below `4.5:1`, the accent ink is darkened in controlled steps until it passes, and the exact before/after adjustment is logged in `timeline-report.md` and `render-summary.json`.

## 3. Motion Physics & Drawing Rhythm

- **Lead-in:** Effects trigger `2 frames` (~67 ms at 30 fps) before the spoken timestamp so the first paper pop lands right on the vocal attack.
- **Sketch pop (`sketch`):** `cubic-bezier(0.28, 1.38, 0.58, 1.0)` over `220 ms` (crisp tactile bounce settling cleanly onto the frame).
- **Paper settle (`paper`):** `cubic-bezier(0.18, 1.0, 0.32, 1.0)` over `190 ms` for full-sheet takeovers and card slides.
- **Clean exit (`exit`):** `cubic-bezier(0.55, 0.0, 1.0, 0.45)` over `160 ms` (`scale 1.00 -> 0.92`, `alpha 1.0 -> 0.0`).
- **Live marker draw-on:** Highlighter bands wipe left-to-right, oval marker circles trace smoothly around keywords and numbers (`0% -> 100%`), sticky-note checkmarks stroke onto each step beat-by-beat, and coral-red cross-out strokes slash across the old panel before the sticky-note reversal arrives.
- **Spacing:** Minimum effect duration `0.40 s` (recommended `0.70–6.50 s`). Overlapping effects are blocked with an actionable error.

## 4. The Six Marker Sketch Effects

1. **`marker-sheet` (M1 — Full-Paper Marker Takeover):** Opens with a foreground marker-taped hook badge (first 26%), then snaps into a full-frame warm dot-grid paper takeover with corner tape, animated mint highlighter sweep under the headline, an original hand-drawn doodle character, and a framed subline strip. Suppresses bottom captions during full-sheet takeover.
2. **`marker-circle` (M2 — Marker Circle & Highlight Pop):** Places spoken words onto a warm paper ribbon beat-by-beat; when the marked keyword lands, a bold hand-drawn oval marker loop draws dynamically around the keyword over a mint highlighter stroke.
3. **`sticky-checklist` (M3 — Sticky-Note Step Checklist):** A tilted butter/cream sticky note pinned with masking tape. Up to 4 takeaways appear in order, each stamped with a live animated marker checkmark (`✓`) and mint accent underline on its beat.
4. **`number-callout` (M4 — Hand-Circled Metric Sketch):** A thick-outlined notebook index card with an original corner star doodle. Counts cleanly up to the user's exact figure (verified verbatim by `sk_numbers.Ledger`; zero invented digits), then sweeps a bold hand-drawn marker oval and double underline around the final figure alongside the unit badge and context label.
5. **`paper-compare` (M5 — Cross-Out & Sticky Reversal):** Two paper cards (`top/bottom` on 9:16, `left/right` on 16:9). The "before/old" card slides in, gets crossed out by a dynamic coral-red marker `X` / slash stroke, and triggers the mint-highlighted sticky-note reversal card with a hand-drawn connector arrow.
6. **`behind-subject` (M6 — Behind-Subject Marker Banner):** Oversized marker-brush headline backed by a wide mint highlighter stripe placed behind the speaker via FFmpeg `chromakey` + `despill` over a warm studio paper plate when a real green screen is confirmed. Without a green screen, automatically falls back to a taped foreground paper-strip banner in a clear safe zone and logs why.

## 5. Safe Zones & Four-Language Line Breaking

- **9:16 (1080×1920):** Right-side platform UI keep-out `x >= 936, y in [700, 1520]`; top clearance `y >= 220`; bottom caption band `y in [1430, 1650]`.
- **16:9 (1920×1080):** Outer margin `96 px` horizontal / `84 px` vertical; bottom caption band `y in [888, 1024]`; left/right side stages keep effects off a centered speaker's face.
- **Line-break rules (`en` / `zh` / `ja` / `ko`):**
  - `en`: balanced word-boundary wrap keeping numbers and units intact.
  - `zh`: respects explicit `|` boundaries, prefers punctuation and particle breaks, blocks kinsoku opening/closing violations.
  - `ja`: respects `|` and particle breaks plus small-kana (`っゃゅょー`) no-line-start checks.
  - `ko`: space-delimited eojeol (`keep-all`) balanced wrap without splitting words mid-syllable.
