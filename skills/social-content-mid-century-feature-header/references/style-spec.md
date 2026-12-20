# Mid-Century Poster Style Specification (v1.0)

This written specification governs `social-content-mid-century-feature-header` (SOC-139) and defines a reusable visual system for cross-format mid-century modern poster layouts.

## 1. Visual Principles

1. **Flat geometric colour blocking:** Every decorative form is built from solid SVG primitives (rectangles, circles, semi-circles, quarter-circles, triangles, and ruled lines). Gradients, drop shadows, blurs, photographic textures, and 3D bevels are forbidden.
2. **Warm archival paper ground:** Layouts sit on warm cream or oatmeal paper (`#F5EFE2`, `#F4EEDF`, or `#F5F1E8`) paired with deep charcoal or indigo ink (`#1D1B18`, `#1F1C17`, `#171C28`), never pure `#000000` on `#FFFFFF`.
3. **Simulated print overprint:** Overlapping geometric fills use CSS `mix-blend-mode: multiply` (`.overprint`) to evoke 1950s–1960s screenprint and lithograph poster ink registration.
4. **Strict separation of text and illustration:** Geometric art panels live inside dedicated framed zones marked with `data-keepout`. Automated layout checks reject any run where text collides with a geometric art block.
5. **High-contrast geometric typography:** Bold geometric sans-serif headlines carry visual weight; standfirsts and metadata stay light, crisp, and widely spaced.

## 2. Colour Palettes and Contrast Rules

Every palette defines 11 semantic tokens in `assets/styles/mid-century-poster.json`:

| Palette | Paper | Surface | Ink | Primary | Secondary | Tertiary | Accent text (≥ 4.5:1) |
|---|---|---|---|---|---|---|---|
| `terracotta` (default) | `#F5EFE2` | `#EAE0CC` | `#1D1B18` | `#C84B31` | `#DDA032` | `#2E6860` | `#A63A22` |
| `ochre` | `#F4EEDF` | `#E6DCC4` | `#1F1C17` | `#C95B24` | `#4A683C` | `#E0A62B` | `#A14315` |
| `cobalt` | `#F5F1E8` | `#E6E1D4` | `#171C28` | `#2455B8` | `#D95938` | `#DF9F2B` | `#1D469B` |

- **Custom brand `accent`:** Replaces `accent` and `primary` when provided as `#RRGGBB`. If contrast against `paper` is below `1.6:1`, the run stops with exit code 2. If contrast is between `1.6:1` and `4.5:1`, small accent labels automatically darken to at least `4.5:1` (`accent_text`) and record a note in `report.json`.
- **Top poster band:** Every canvas opens with a full-width three-segment geometric colour stripe (`primary` 50%, `secondary` 30%, `tertiary` 20%).

## 3. Typography Matrix

All fonts belong to the SIL OFL 1.1 allowlist and are never bundled with the Skill. System fallback fonts are excluded from every font stack.

| Language | Role | Preferred Font | Weights | Fallback (Allowlist Only) | Official Download Page |
|---|---|---|---|---|---|
| English (`en`) | Headline & labels | Montserrat | 700, 800 | — | `fonts.google.com/specimen/Montserrat` |
| English (`en`) | Standfirst & byline | Work Sans | 400, 600 | — | `fonts.google.com/specimen/Work+Sans` |
| Simplified Chinese (`zh`) | All roles | Noto Sans SC | 400, 600, 800 | Source Han Sans SC | `fonts.google.com/noto/specimen/Noto+Sans+SC` |
| Japanese (`ja`) | All roles | Noto Sans JP | 400, 600, 800 | Source Han Sans JP | `fonts.google.com/noto/specimen/Noto+Sans+JP` |
| Korean (`ko`) | All roles | Noto Sans KR | 400, 600, 800 | Source Han Sans K / Pretendard | `fonts.google.com/noto/specimen/Noto+Sans+KR` |

- **CJK line-breaking and kinsoku:** Chinese (`zh`) uses `line-break: strict`, Japanese (`ja`) uses `line-break: strict`, Korean (`ko`) uses `word-break: keep-all`. `mcp_cards.py` wraps closing punctuation and the last two CJK characters of titles and standfirsts in non-breaking spans, and `AUDIT_JS` fails the run if any CJK line starts with forbidden punctuation or ends with a single orphan character.

## 4. Simplified Geometric Motif Library

Four motifs are available via `--motif` or `"motif"` in `brief.json`, each defined across vertical panels, square corners, and tall flanking strips:

1. `arch` (default): Architectural semi-circular arch, nested cream portal, overprinted mustard sun disc, and teal plinth bar.
2. `sunburst`: Rising semi-circular sun with dark geometric rays over a banded horizon plinth.
3. `blocks`: Staggered Bauhaus-inspired primary/secondary/tertiary rectangles with multiply overprint and punched circles.
4. `orbit`: Mid-century atomic concentric rings, intersecting axes, and planetary solid discs.

## 5. Cross-Platform Canvas Mapping

| Canvas | Output File | Dimensions | Safe Area (t/r/b/l px) | Centre-Square Lock | Composition |
|---|---|---|---|---|---|
| WeChat 2.35:1 | `wechat-cover-2.35x1.png` | 1800×766 (900×383 @2x) | 16/20/16/20 | x=258..641 (383 px wide) | Left surface summary band + centred headline poster + right geometric motif panel |
| WeChat 1:1 preview | `wechat-cover-centre-square.png` | 766×766 | — | Exact centre crop of 2.35:1 | Verifies default 1:1 WeChat feed thumbnail |
| WeChat 1:1 standalone | `wechat-cover-1x1.png` | 900×900 | 44/48/44/48 | — | Full-width bold headline above split lower row (standfirst left, motif frame right) |
| note header | `note-header.png` | 1280×670 | 38/44/38/44 | — | 62% left typography column + 38% framed geometric poster panel |
| Naver Blog header | `naver-header.png` | 1080×720 | 36/44/36/44 | x=180..900 (720 px wide) | Symmetrical flanking motif strips outside centre square + centred poster core |
| In-article quote | `quote-card.png` | 1080×720 | 44/56/44/56 | — | Left geometric poster column + geometric quotation mark and balanced quote body |

## 6. Reusing This Style Across Formats

To port the Mid-Century Poster system to another format (such as carousels, posters, or slides) without cross-Skill imports:

1. Copy `assets/styles/mid-century-poster.json`, `assets/cards/mid-century.css` (shared tokens and typography rules), and the SVG motif generators from `scripts/mcp_cards.py` into the target Skill.
2. Preserve the 3-colour stripe ratio (5:3:2), the `2px solid var(--rule)` framing lines, and the `data-keepout` boundary between text boxes and flat geometric art.
3. Run the 12-item verification suite in `references/style-test-brief.md` on the new canvas ratios before shipping.
