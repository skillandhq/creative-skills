# Mesh Gradient Visual Specification

## 1. Layered Aura Orbs (Organic Mesh Gradient)

Every ad canvas stacks 5 offset radial aura orbs (`mg-orb-1` through `mg-orb-5`) with generous blur radii (84–106 px on large canvases, 36 px on compact display banners) over a calibrated canvas base tone, plus a soft radial readability veil behind the copy region so oversized headlines never fight bright orb cores.

## 2. Anti-Banding Film Grain

Smooth multi-color gradients compressed into 8-bit PNG or JPEG frequently exhibit harsh color banding. By default (`grain: true`), an inline SVG `<feTurbulence type="fractalNoise" baseFrequency="0.72" numOctaves="3">` neutral grain overlay is applied at 4.2%–5.5% opacity between the mesh orbs and the foreground content to dither transitions cleanly. Pass `--no-grain` if flat smooth compression is required.

## 3. Built-In Palettes (`assets/styles/mesh-gradient.json`)

| Palette ID | Mood | Canvas Base | Aura Orbs | Text Ink | Default CTA Pill |
|---|---|---|---|---|---|
| `aurora-violet` (default) | Deep dark aurora tech | `#0A0D1E` | Indigo violet `#604BFF`, cyan `#22D3EE`, orchid `#D946EF`, cobalt `#3B82F6` | `#F8FAFC` / `#D8E1F0` | `#FFFFFF` bg, `#111633` label |
| `sunset-coral` | Warm sunlit lifestyle | `#FFF6F0` | Coral `#FF6B4A`, peach rose `#FFA6C1`, amber `#FBBF24`, lilac `#D8B4FE` | `#1D1418` / `#4B383E` | `#1D1418` bg, `#FFFBF8` label |
| `mint-cobalt` | Airy crisp SaaS light | `#F4F8FF` | Cobalt `#3B82F6`, mint `#2DD4BF`, periwinkle `#A5B4FC`, sky `#7DD3FC` | `#0F172A` / `#36455E` | `#1D4ED8` bg, `#FFFFFF` label |

## 4. Custom Brand Accent Guardrail (`brand_accent`)

When `brand_accent` (`#RRGGBB`) is provided in `brief.json`:
1. Contrast against the palette's representative background audit tone must be `>= 3.2:1`.
2. Label contrast using either `#FFFFFF` or `#0F172A` must be `>= 4.5:1` (WCAG AA).
3. If both pass, the brand accent drives the CTA pill background, CTA glow, brand dot, product aura halo and primary mesh orb (`orb_1`).
4. If either fails, the palette's default CTA accent is retained and the exact contrast numbers are logged in `ad-policy-and-sizing-audit.md`.

## 5. Floating Product Presentation

- **Transparent cutouts & vector UI SVGs (`is_cutout = true`)**: trimmed to 4 px margin (PNG), floated centrally or at golden-ratio right split with a colored aura halo behind and soft multi-layer drop shadows underneath.
- **Opaque photographs & screenshots (`is_cutout = false`)**: wrapped in a translucent frosted-glass bezel (`mg-glass-frame`) with subtle top rim highlight and layered elevation shadow.
