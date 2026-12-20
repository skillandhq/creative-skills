# Crayon Kids Story Video — Style Specification (VID-259)

This document defines the **Crayon Kids Story** visual and motion system shared across `16:9` (1920×1080) and `9:16` (1080×1920) story videos, covers, keyframes, and offline previews, aligned with the cross-format Crayon Kids style family (`PPT-077`).

## 1. Visual Language

- **Warm drawing-pad paper:** Three light paper palettes (`drawing-pad` `#FFFDF7` default, `cream-sketch` `#FBF5E8`, `sky-notebook` `#F5F9FF` with subtle pastel dots), overlaid with deterministic cold-press paper tooth and soft warm mottle so frames feel tactile without distracting from story text.
- **Bright primary crayon palette:** Strawberry red (`#C8332B`), sunflower yellow (`#F7C948` badge fill paired strictly with `#222A3A` charcoal ink; `#8A5300` for yellow-hue text), sky blue (`#1E5FB0`), meadow green (`#1E6E3E`), and warm tangerine (`#AD4E08`) over deep charcoal ink (`#222A3A`, contrast >= 13.7:1 on paper).
- **Waxy crayon craft:**
  - Four-color wavy crayon rainbow ribbon along the top margin.
  - Multi-pass hand-drawn rounded card borders (`assets/crayon-art.js`) using SVG `feTurbulence` + `feDisplacementMap` wax roughness (`#ck-wax-rough`), secondary dry-paper dashed tooth strokes, and soft diagonal colored-pencil washes along card bases.
  - Four tiny resting wax crayons tucked into the bottom-right corner outside all safe zones.
- **Original gentle characters & props:** 28 code-drawn SVG characters and storybook props placed on warm dashed crayon-sticker patches, zero text inside props, zero real child portraits, zero copyrighted third-party characters.

## 2. Verified Contrast Table

| Palette | Paper | Ink (`>= 13:1`) | Crayon Red (`>= 4.5:1`) | Crayon Blue (`>= 4.5:1`) | Crayon Green (`>= 4.5:1`) | Yellow Fill w/ Ink (`>= 9:1`) |
|---|---|---|---|---|---|---|
| `drawing-pad` | `#FFFDF7` | `#222A3A` | `#C8332B` | `#1E5FB0` | `#1E6E3E` | `#F7C948` |
| `cream-sketch` | `#FBF5E8` | `#252422` | `#BE2E26` | `#1B58A6` | `#1B683A` | `#F5C23B` |
| `sky-notebook` | `#F5F9FF` | `#1E2A3B` | `#C22F28` | `#1A5AA8` | `#1C6B3C` | `#F5C742` |

Custom `--accent` hex values are automatically calibrated to maintain `>= 4.5:1` contrast against the chosen paper.

## 3. Typography (SIL OFL Only)

- **Latin:** Headlines `Fredoka` (600/700, fallback `Baloo 2` / `Nunito`), Figures & Badges `Baloo 2` (700/800, fallback `Fredoka`), Story Body & Captions `Nunito` (400/700, fallback `Quicksand` / `Noto Sans`), Hand Notes `Patrick Hand` (400, fallback `Caveat` / `Kalam`).
- **Chinese (`zh`):** `Noto Sans SC` (400, 700). Optional rounded recommendation: `ZCOOL KuaiLe`.
- **Japanese (`ja`):** `Noto Sans JP` (400, 700). Optional rounded recommendation: `Zen Maru Gothic`.
- **Korean (`ko`):** `Noto Sans KR` (400, 700). Optional rounded recommendation: `Jua`.
- No system fallback fonts (Arial, Microsoft YaHei, PingFang, DejaVu) are ever declared.

## 4. Motion Grammar (30 fps H.264 BT.709)

- **Page-turn slide (`0.38 s`):** Gentle cubic ease-out horizontal slide from right to left like turning a picture-book page.
- **Wax-crayon reveal (`0.50 s`):** Base paper and copy appear first, followed by a smooth left-to-right crayon stroke & doodle reveal.
- **Character/prop bounce-in (`0.36 s` + `0.22 s` stagger) & 5 fps boiling-line micro-wobble:** Spring overshoot entrance (`ease_out_back`) followed by gentle 5 fps hand-drawn float (±1.8 px X, ±2.4 px Y, ±1.2° tilt).
- **Captions:** Warm cream rounded pills with charcoal outline and strawberry-red crayon accent stripe, positioned inside platform safe zones (`16:9` bottom 42 px, `9:16` bottom 292 px) with 0.14 s fade-in/out.
