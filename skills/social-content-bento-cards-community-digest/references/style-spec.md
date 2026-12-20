# Bento Cards Visual Style Specification (`SOC-230`)

Built strictly in pure HTML, CSS, and inline vector SVG (zero image generation models).

## Modular Asymmetric Bento Grammar

- **Rounded Bento Tiles:** Crisp `22px` outer card corner radii (`16px` on Kakao Wide, `15px` on Kakao Hero), `14px` nested pill/row radii, subtle `1px` structural card borders, and balanced `12px–14px` gutters.
- **Asymmetric Information Zones:**
  - **Hero Split (`1.82fr : 1fr`):** Left white/elevated hero tile with community identity + headline; right dark/accent spotlight tile with oversized monospace issue number (`NO. 014`), week badge, date range, and dot-matrix SVG.
  - **KPI Stat Bento Row:** 1–3 sourced metric tiles with tabular numerals, semantic delta pills, secondary-accent spotlight on tile #2, and explicit source footer.
  - **Highlights & Spotlight Quote (`1.38fr : 1fr`):** Stacked discussion tiles paired beside a full-height dark spotlight quote tile.
  - **Curated Resources Grid:** 2-column Bento grid where an odd final tile automatically spans 2 columns (`span-2`) to keep the outer rectangle completely flush.
  - **Next Week Schedule & Action Split (`1.42fr : 1fr`):** Nested schedule rows on the left paired with an accent-tinted action & optional QR tile on the right.

## Three Curated Palettes (`assets/styles/bento-digest-themes.json`)

All text/surface color pairs are mathematically checked for WCAG 2.1 `>= 4.5:1` contrast:

1. **`studio-porcelain` (default):** Warm alabaster canvas `#F3F4F6`, crisp white tiles `#FFFFFF`, deep slate spotlight `#0F172A`, cobalt `#2563EB` and emerald `#059669` / `#047857` KPI accents.
2. **`warm-sand`:** Cream-oatmeal canvas `#F6F3EC`, warm ivory tiles `#FFFEFB`, terracotta `#C2410C` and deep olive `#1E3A2F` spotlight tiles.
3. **`midnight-bento`:** Obsidian canvas `#0B0F17`, slate-glass tiles `#141B29`, deep indigo spotlight `#1E1B4B`, luminous indigo `#4F46E5` / `#A5B4FC` and cyan `#22D3EE` metric pills.

Custom `--accent #RRGGBB` and `--community-profile` overrides are automatically contrast-guarded against light and dark tile surfaces.
