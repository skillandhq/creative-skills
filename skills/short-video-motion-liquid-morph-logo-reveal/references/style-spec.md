# Liquid Morph Logo Reveal — Written Style Specification (VID-283)

This written specification defines the locked **Liquid Morph (`liquid-morph`)** visual language, metaball field transition math, rounded color-block palette rules, typography pairing, and invariant checks for `short-video-motion-liquid-morph-logo-reveal`. It inherits the shared canvas grid, zero-distortion logo integrity gate, WCAG 2.1 contrast engine, 4-phase timeline, and `skilland.brand-profile/1` contract from product-line anchor `VID-218` (`short-video-motion-logo-reveal-studio`) while replacing all geometric motifs and shaders with an original fluid-morph visual system.

---

## 1. Visual Identity & Core Motif

- **Style Family:** Dynamic & Transition (`liquid-morph`)
- **Visual Essence:** Rounded organic metaball color blocks and translucent liquid-glass droplets converge from orbital trajectories, merge with smooth viscous necks into a luminous rounded liquid cushion, and seamlessly morph outward to unveil the user's unaltered brand mark.
- **Hard Boundary on Brand Mark:** Organic fluid deformation applies **exclusively** to the surrounding liquid blobs, droplet bridges, and transition veil. The user's logo itself scales strictly uniformly (`scale_x == scale_y`), with zero warping, zero skew, zero clipping, and `aspect_error <= 0.005` on every hold frame.

---

## 2. Color System & Automatic Dual-Tone Liquid Derivation

Every render derives a harmonized two-tone liquid gradient from the user's primary brand accent (`--accent`) so the fluid blocks feel dimensional on both dark and light stages:

| Token | Dark Stage (`dark`) | Light Stage (`light`) | Rule |
|---|---|---|---|
| **Backdrop Gradient** | `#0A1022 -> #131F3A` | `#F5F8FD -> #E7EEF9` | Deep liquid indigo (dark) / airy cloud mist (light); never pure flat `#000000` |
| **Ambient Stage Blobs** | Soft layered radial organic washes (`alpha 0.24`) | Pastel translucent organic washes (`alpha 0.18`) | Positioned off-axis so center lockup stays crisp |
| **Primary Liquid Accent** | User `--accent` (default `#4F8BFF`), WCAG calibrated `>= 4.6:1` vs. stage mid | User `--accent` (default `#2454B3`), WCAG calibrated `>= 4.6:1` vs. stage mid | Luminance adjusted along brand hue if contrast falls short |
| **Secondary Liquid Hue** | User `--accent-secondary` or auto `+32°` hue-shifted luminous companion (default `#9B6BFF`) | User `--accent-secondary` or auto `+32°` hue-shifted companion (default `#6D4FD8`) | Drives smooth gradient transition across merging metaballs |
| **Specular Glass Rim** | `#E0F2FE` soft edge rim along metaball isosurface | `#FFFFFF` crisp luminous glass rim | Highlights the curved viscous boundary without harsh outlines |
| **Primary / Muted Ink** | `#F8FAFC` / `#CBD5E1` (`>= 10:1` / `>= 7:1`) | `#0F172A` / `#475569` (`>= 12:1` / `>= 5.5:1`) | WCAG 2.1 AA guaranteed on all lockup text |
| **Contrast Backing Plate** | `#F8FAFC` rounded pill (`#DBEAFE` rim) when a multicolor mark has `< 3.0:1` contrast | `#0F172A` rounded pill (`#334155` rim) when a multicolor mark has `< 3.0:1` contrast | Rounded organic cushion (`radius >= 28 px`) matching the liquid aesthetic |

---

## 3. Rounded Typography Pairing (SIL OFL 1.1)

No system fallback fonts (Arial, Helvetica, Microsoft YaHei, PingFang, SimHei, DejaVu) are ever used.

| Role | Latin Family (Official SIL OFL Download) | CJK Family (`zh` / `ja` / `ko`) | Weight & Tracking |
|---|---|---|---|
| **Brand Display** | `Outfit` (`700`) | `Noto Sans SC` / `Noto Sans JP` / `Noto Sans KR` (`700`) | Geometric soft-curve terminals, `-0.015 em` tracking |
| **Tagline / Subtitle** | `Plus Jakarta Sans` (`500`, `600`) | `Noto Sans SC` / `Noto Sans JP` / `Noto Sans KR` (`500`) | Warm rounded legibility, max 2 lines |
| **URL / Handle Pill** | `DM Mono` (`500`) | Same CJK sans | Set inside a rounded glass capsule (`border-radius: 999px`) |

---

## 4. Analytical Metaball Field & 4-Phase Motion Choreography (3.0–6.0 s @ 30 fps)

All reveals run at **30 fps**, progressive, square pixels, silent (`0` audio streams), default `4.0 s` (`120` frames).

| Phase | Normalized `u = t / T` | Liquid Morph Choreography | Hard Invariant |
|---|---|---|---|
| **P1 · Droplet Convergence** | `0.00 – 0.18` | 6 deterministic seeded droplets spiral inward from orbital radii (`0.72 × stage_r`); scalar potential fields add smoothly (`sum(exp(-d^2 / r_i^2))`) and form viscous bridges as droplets approach center. | Frame 0 strictly `alpha_max == 0` for seamless alpha overlay fade-in. |
| **P2 · Fusion Cushion & Mark Unveil** | `0.18 – 0.48` | Droplets fuse at `u ≈ 0.27` into a glossy rounded liquid color block with specular rim (`rim_lut`) and inner caustic glow (`core_lut`). From `u = 0.24 -> 0.46`, the cushion morphs outward into a soft organic radial dissolve ring, unveiling the user's logo via strictly uniform scaling (`sx == sy`). A rounded liquid-pill accent rule stretches outward from a center drop, followed by staggered lift of `brand_name`, `tagline`, and `url` glass pill. | Logo reaches `scale = 1.0` cleanly before `u = 0.48`; zero distortion (`aspect_error <= 0.005`), zero clipping. |
| **P3 · Brand Hold & Gentle Flow** | `0.48 – 0.82` | Logo sits stationary and razor-sharp (`>= 1.0 s` at `T = 3.0 s`, `>= 1.36 s` at `T = 4.0 s`). Three subtle orbital micro-droplets drift calmly outside the logo's 8% clear-space ring while a soft specular bead glides across the liquid-pill divider. | Zero overlap with logo clear space; mark pixels remain 100% locked. |
| **P4 · Liquid Resolve / Exit** | `0.82 – 1.00` | In `exit` mode (default for `outro` and alpha overlays), orbital droplets pull softly inward as the lockup floats gently upward and dissolves to `0%` opacity. In `hold` mode (`--ending hold`), the brand hold stays crisp to the final frame. | Final frame `alpha_max == 0` in `exit` mode; decoded WebM/MOV alpha matches hold frame. |

---

## 5. Canvas Safe-Zone Grid (Inherited from VID-218 Anchor)

| Ratio | Resolution | Safe Margins (T / R / B / L px) | Logo Stage Box | Lockup Center Y |
|---|---|---|---|---|
| `16x9` | `1920 × 1080` | `84 / 120 / 84 / 120` | `44% × 36%` emblem (`54% × 26%` wordmark) | `44%` with text / `50%` mark only |
| `1x1` | `1080 × 1080` | `92 / 92 / 92 / 92` | `54% × 34%` emblem (`64% × 24%` wordmark) | `43%` with text / `50%` mark only |
| `9x16` | `1080 × 1920` | `210 / 150 / 320 / 90` | `62% × 23%` emblem (`70% × 16%` wordmark) | `42%` with text / `46%` mark only |

---

## 6. Reference Test Brief (Cross-Format Reuse Baseline)

The canonical smoke brief bundled at `assets/brief.example.json` exercises the complete Liquid Morph contract:

```json
{
  "brand_name": "Dewdrop Studio (Sample)",
  "tagline": "Fluid motion systems for modern teams",
  "url": "dewdrop.example",
  "logo": "sample-mark.svg",
  "accent": "#2454B3",
  "usage": "intro",
  "duration_sec": 4.0,
  "ratios": ["16:9", "1:1"],
  "themes": ["dark", "light"],
  "alpha": true,
  "language": "en"
}
```
