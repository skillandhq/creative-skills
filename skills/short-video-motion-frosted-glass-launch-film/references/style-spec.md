# Frosted Glass Launch Film Style Specification (`v1`)

This specification defines the Frosted Glass visual, layout, and motion architecture for **VID-227 (`short-video-motion-frosted-glass-launch-film`)**, built on the launch-film product-line cadence and Skilland's cross-format Frosted Glass language.

## 1. Three-Layer Luminous Glass Architecture

1. **Ambient Mesh-Gradient Backdrop + Breathing Light Orbs:**
   - Multi-stop diagonal mesh gradient with a subtle `64 px` architectural hairline grid (`gridLine`).
   - Four soft blurred radial bokeh light orbs (`filter: blur(72px)`) animated smoothly on a dedicated `orbs` layer (`orb_drift` sinusoidal curve) so pastel light visibly shifts behind every translucent glass surface.
2. **Translucent Frosted Glass Surfaces:**
   - Layered semi-translucent glass fills paired with CSS `backdrop-filter: blur(26px) saturate(165%)` (live in Cover PNGs and interactive `preview.html`, and exact-alpha RGBA composited over drifting blurred orbs in H.264 MP4 export).
   - Crisp `1 px` top-left specular hairline rim (`rimTop` / `rimBorder`), subtle `0.22` diagonal top sheen (`::before`), `1 px` outer collar ring, and soft diffused elevation shadow.
3. **Floating Frosted UI Bezels & Callout Chips:**
   - Real user UI screenshots mount inside a frosted glass app bezel with neutral 3-dot chrome bar, monospace window title, and `16:10` inner frame (`object-fit: cover; object-position: top left`) to preserve UI crispness across all ratios.

## 2. Three Curated Palettes (`assets/styles/frosted-glass-launch-themes.json`)

| Theme ID | Mode | Backdrop Gradient | Frosted Surface | Ink | Default Accent |
|---|---|---|---|---|---|
| `arctic-glass` (default) | Light | `#D5E8FF → #E7E8FF → #E5DBFD` | `rgba(255,255,255,0.78 → 0.56)` | `#0F172A` | `#1D4ED8` (Cobalt) |
| `aurora-obsidian` | Dark | `#050914 → #0C1736 → #1B103A` | `rgba(22,34,66,0.74 → 0.56)` | `#F8FAFC` | `#38BDF8` (Aurora Cyan) |
| `sunset-prism` | Light | `#FFE8D4 → #FDE0E4 → #EAE0FD` | `rgba(255,252,248,0.80 → 0.58)` | `#1C1917` | `#C2410C` (Coral / `#4F46E5` Indigo) |

Custom `--accent #RRGGBB` overrides are automatically lightness-calibrated so accent text reaches `>= 4.5:1` WCAG contrast against `cardSolid`.

## 3. Target Ratios & Safe Zones (All 3 from One Brief)

- `16x9` (`1920×1080`): `top: 60, right: 84, bottom: 68, left: 84` — horizontal split hero, side-by-side Problem/Shift, asymmetric glass bezel + feature callouts, single-row KPI cards.
- `9x16` (`1080×1920`): `top: 150, right: 140, bottom: 320, left: 64` — clears vertical social UI chrome; stacked hero card + floating UI bezel, stacked comparison cards, full-width vertical KPI stack.
- `1x1` (`1080×1080`): `top: 54, right: 54, bottom: 62, left: 54` — compact glass header card over centered UI bezel and 2×2 KPI grid.

## 4. Named Frosted Glass Motion Curves (`<= 6` Keyframes / Track)

- `glass_glide`: Quintic ease-out (`1 - (1 - u)^5`) for calm, authoritative panel entrances.
- `prism_rise`: Exponential settle (`1 - 2^(-9u)`) with subtle buoyant lift for UI bezels, KPI grids, and CTA reveals.
- `orb_drift`: Sinusoidal breathing (`0.5 - 0.5 cos(pi * u)`) for ambient background light orbs.
- `glass_settle` / `glass_fade`: Smooth hold and exit transitions.
