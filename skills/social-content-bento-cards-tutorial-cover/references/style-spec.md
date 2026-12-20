# Bento Cards Tutorial Cover — Style Specification

Style family: **Grid & Editorial (`grid-editorial`)**
Style ID: `bento-cards-tutorial-cover`
Tokens file: `assets/styles/bento-cards-tutorial-cover.json`

## 1. Visual principles

1. **Modular Bento Grid Architecture**: The entire canvas is partitioned into asymmetric, rounded rectangular cards (`24–28 px` corners, `16–20 px` uniform grid gutters) over a calm dotted stage. Every piece of tutorial information owns a dedicated tile so viewers scan structure in under one second.
2. **Crisp Hierarchy & Tactile Depth**: Each tile carries a clean `2 px` hairline border and soft layered elevation shadow. High-saturation accent tiles mark step counts or metrics, primary surface tiles anchor the headline, framed media tiles present the tutorial screenshot or structured steps, and a high-contrast dark tile seals the takeaway outcome.
3. **Calm Light & Dark Themes**:
   - `studio-light` (default): cool light-slate stage `#EDF2F8`, pure white cards `#FFFFFF`, cobalt accent `#1D56C8`, deep navy outcome card `#131D33`.
   - `warm-paper`: warm stone stage `#F2EDE4`, ivory cards `#FFFDF9`, terracotta accent `#BA4B24`, charcoal outcome card `#231E1A`.
   - `obsidian-dark`: deep obsidian stage `#0B0F17`, slate-navy cards `#141B29`, sky-cyan accent `#38BDF8` (dark ink `#071525`), elevated dark outcome card `#202C42`.
4. **Contrast Guardrails**: Custom `brand.colors.accent` is automatically shifted until WCAG contrast reaches `>= 4.5:1` on the primary tile; custom `ink` requires `>= 7.0:1`. Measured thumbnail contrast inside the main title box must reach `>= 3.5:1` at the smallest mobile list size.

## 2. Information zones

| Tile | Role | Visual treatment |
|---|---|---|
| Accent Metric Tile | Step count / primary hook (`text.badge`) | Solid accent surface with high-contrast ink and mono typography |
| Identity & Meta Tile | Channel name/logo + duration/tool pills | Tinted secondary card (`card_alt`) |
| Hero Title Tile | Auto-fitted main title + optional highlight chips | Primary card (`card`), `800` display weight, optional accent highlight |
| Preview / Step-Grid Tile | Key tutorial screenshot or 2–4 modular step cards | Window header bar + focused crop or structured step subcards |
| Outcome Tile | Concrete viewer takeaway (`text.outcome`) | High-contrast dark tile (`dark_card`) with directional arrow badge |
| Quiet Safe-Zone Tile (16:9) | Bottom-right YouTube duration clearance | Dashed muted decorative tile containing zero text |

## 3. Cross-format reuse

- **16:9 (YouTube)**: Two-column asymmetric grid (Variant A) or two-row panorama grid (Variant B). Bottom-right `[1416, 828, 504, 252]` is reserved as a text-free decorative tile so YouTube's duration badge never covers content.
- **9:16 (Shorts / Reels / Douyin)**: All interactive text and hero tiles live inside `[128, 296, 752, 944]`, which sits inside both the vertical platform safe zone and the center 3:4 crop (`[0, 240, 1080, 1440]`). Outer margins carry quiet border-only framing tiles so full-screen playback feels cohesive.
- **3:4 (WeChat Channels / RedNote)**: Full-bleed Bento grid seated inside `[78, 78, 924, 1214]`, clearing 72 px rounded corners and the 140 px bottom title/count overlay.
