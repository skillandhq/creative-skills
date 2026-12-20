# The three looks

Each look is locked: colours, fonts, sizes, layout and motion come from `assets/styles/<id>.json`. What a
run may change is the palette and motion variation (`--seed`), the brand accent (`--accent` or
`brand.accent`) and, for Lo-fi Studio, the card version. All three follow `references/layout-rules.md`.

| | Broadcast Desk (`broadcast-desk`, default) | Marquee Night (`marquee-night`) | Lo-fi Studio (`lo-fi-studio`) |
|---|---|---|---|
| Feel | a news or interview desk: precise, serious | a late-night show sign: warm, playful | a desk with a mug and stickers: relaxed, friendly |
| Good for | interviews, explainers, business and tech shows, panels | comedy, talk shows, culture and entertainment | study, craft, book, music and chat podcasts |
| Plates | solid blue and white bars, red accent blocks, a thin progress line | dark sign with a red frame and a ring of bulbs; red ticket tabs | cream and ink rounded cards with small die-cut stickers |
| Type | IBM Plex Sans Condensed, IBM Plex Mono for numbers | Bungee capitals for the show name, Archivo for names | Quicksand |
| Motion | bars push in from the left, text slides inside, exit wipes | sign drops in and swings, bulbs light, letters flicker on, chase | cards pop with a small overshoot, stickers drift, cards float |
| Background (full-frame parts) | deep navy | dark curtain stripes with a spotlight | indigo with soft line drawings and fine film grain |
| Corner bug | yes, by default (`--no-bug` to skip) | with `--bug` | with `--bug` |

## Broadcast Desk

- Intro: the bars push in from the left (red lead bar, blue panel with the show name, white bar with the
  host line, the episode block); during the hold a thin red progress line runs across under the panel.
- Lower third: small red tag (Host / Guest), blue name bar, white title bar; each pushes in 80 ms after the
  last, text 60 ms after its bar.
- Chapter: a blue sweep reveals a full-frame band with the red number block and the title; the corner
  version (number block and title bar) is for overlays.
- Variations (seed): palettes main (red accent), orange, forest; bar order, chevron on or off, bug corner.

## Marquee Night

- Intro: the sign drops in from above and swings to rest, the bulb ring lights in 0.8 s, the letters of the
  show name flicker on one by one, the bulbs chase during the hold and flash once; the sign rises out. The
  host line rises in under the sign.
- Lower third: a dark plate with a row of bulbs on top and a red side tab; slides in, bulbs light, a short
  chase, then everything turns off and slides out.
- Chapter: the sign hangs from two cords with a red ticket label ("PART 2") above the title.
- Variations (seed): palettes main (red), amber, midnight; chase pattern, flicker rhythm, drop side.
- The show name is set in capitals; the red is darkened under text to keep 7 : 1.

## Lo-fi Studio

- Intro: three small stickers pop into the corners, the cream card with the show name pops in, the dark
  host card follows; stickers and the host card float gently, the sparkle turns slowly; everything shrinks
  slightly and fades out.
- Lower third: one card with the name and title plus a round initials sticker, popped in and floating.
- Chapter: a coloured back card, a number card ("Part 2") and a title card with a strip of tape, slightly
  tilted.
- Card version for lower thirds: `dark` (cream text on ink, for bright footage), `light` (ink text on cream,
  for dark footage) or `dark-keyline` (dark card with a wider, brighter cream outline, for mid-tone footage). Picked
  from `--footage` when given (layout rules section 3), otherwise dark; saved in `show.json` so one season
  does not switch back and forth.
- Variations (seed): palettes main (sand), aqua, cocoa; sticker set, tilt pattern, initials colour.

## Picking a look

- Ask the user about the show's tone if it is not clear; otherwise suggest one look in a sentence and use
  it. Do not render all three unless the user asks to compare.
- A brand colour replaces the look's accent. It is kept as given on lines and shapes without text, and
  darkened or lightened in small steps where text sits on it; the run reports the value it used.
- Seeds 0, 1 and 2 give three clearly different variations of the same look: each has its own palette
  and differs from the other two in at least two motion variations. Higher seeds repeat the combinations
  in another order.
