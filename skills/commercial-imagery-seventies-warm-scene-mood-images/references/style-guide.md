# Seventies Warm: written style specification

This is the rule set the scenes follow. It also serves as a checklist when the same look is reused in other formats.

## Palette

Three moods share one stripe family (cocoa brown, rust, burnt orange, mustard, cream) and differ in the wall colour.

| Mood | Wall | Tabletop | Headline | Feel |
|---|---|---|---|---|
| `mustard-sun` | mustard `#E8AE35` | amber `#C4791C` | cocoa `#4A2110` | bright morning, outdoors |
| `tangerine-glow` | burnt orange `#DC6426` | rust `#A83C14` | cream `#FFF1D6` | lively, youthful, retro |
| `cocoa-dusk` | cocoa `#43220F` | dark cocoa `#2B140A` | honey `#F8D987` | evening, cosy, gifting |

Small text keeps a contrast of 4.5:1 or more against its background; headlines keep 3:1 or more. The measured values are listed in each audit report.

## Motifs

- `sun-halo`: five concentric rings and a pale sun disc that sets behind the tabletop.
- `rainbow-arc`: a five-stripe arch with straight legs standing on the tabletop.
- `wave-band`: five nested wave stripes crossing the frame in front of a sun disc.
- `arch-stage`: three nested arches with a low round plinth under the product.

Stripes are flat colour with no gradients. A fine print grain lies over the background only, never over the product.

## Type

- Headlines: a rounded heavy display face, sentence case, at most two lines on portrait and square canvases and three on 16:9.
- Brand line: wide letter-spacing with a three-stripe pill mark. The brand text keeps the case the user typed.
- Taglines and labels: a geometric sans at medium to bold weight.

## Layout

- Portrait and square: brand and badge on the top row, headline centred above the scene, product centred on the tabletop, tagline on the tabletop.
- 16:9: copy in a left column, product and motif on the right.
- With `--copy off` the product and motif are centred and larger.
- The product never exceeds its own pixel size. Text never overlaps the product.

## Image handling

- The product photo is the only photographic element by default and is never filtered, tinted or reshaped.
- A cut-out gets a soft contact shadow drawn under it. A photo with a background gets a cream print frame.
- An optional backdrop picture fills the scene window (sun disc or inner arch) behind the product.

## Test brief

`assets/brief.example.json` is the reference brief: the fictional brand SUNDAZE and its Sunset Stripe enamel mug, four headline and tagline pairs, one badge.
