# Layout and timing rules

The fixed rules every look of this kit follows. The renderer checks each rule on every element and writes the
result into `kit-report.json`; an element that breaks a rule is reported as failed, never handed over
silently. Section 9 describes how a new look plugs into the same rules.

## 1. Canvas and frames

| | 16:9 | 9:16 |
|---|---|---|
| Size | 1920 × 1080 | 1080 × 1920 |
| Frame rate | 30 fps, constant | 30 fps, constant |
| Safe area (all text) | x 96–1824, y 54–1026 | x 54–1026, y 220–1440 |
| No text (platform buttons) | — | x 940–1080, y 700–1500 |
| Caption band kept free | y 900–1010 | y 1180–1400 |
| Lower third, default position | x 96–1824, y 744–900 | x 72–912, y 980–1150 |
| Lower third, limit for long names | y 700–900 | y 940–1150 |
| Corners kept clear (overlays) | 160 × 90 in each corner | 160 × 90 in each corner |

- 16:9 safe area: 5 % at the sides, 5 % top and bottom.
- 9:16 safe area: the top 220 px stay free for the platform's account line and status bar, the bottom
  480 px for the description and buttons, 54 px at each side; the right-hand button column (x ≥ 940
  between y 700 and 1500) carries no text. Every text box that crosses those rows ends left of x 940
  (chapter titles are narrowed to end 12 px before it and wrap or step down in size); the run checks this
  on every element.
- Lower thirds sit above the caption band. When a two-line name or a romanized line needs more room they
  grow upwards, up to the limit in the table, never down into the captions; the run stops with the name
  when even that is not enough. `kit-report.json` records whether each lower third stayed in the default
  position (`lower_third_default_zone`).
- Corner bugs are the one exception to the clear corners: they sit inside the safe area in a top corner.
- Timing starts at frame 0. Every exit is placed so it ends exactly on the last frame:
  `exit_start = (round(seconds × 30) − 1) / 30 − exit_length`.
- Overlays start and end fully transparent (alpha 0 in the first and last frame) so they can be cut in
  anywhere. The first two and last two frames already move, so there is no dead frame at either end.

## 2. Durations

| Element | Length | On screen |
|---|---|---|
| Intro | 5.0 s | full frame (MP4) plus a transparent copy |
| Outro | 5, 10 or 20 s (`options.outro_seconds`) | full frame plus a transparent copy |
| Lower third | 6.0 s default, 4.2–11.2 s (`options.lower_third_seconds`) | transparent |
| Chapter card | 3.0 s | full frame, plus a 3.0 s transparent corner version |
| Corner bug | 10.0 s, loopable hold | transparent |

## 3. Plates and contrast

- Text never sits directly on footage: every word is on a plate (bar, sign, card, ticket).
- Text against its plate: at least 7 : 1 (WCAG contrast ratio), measured on the rendered hold frame as the
  text colour against the median plate fill.
- Plate edge against any footage: at least 1.6 : 1 on black, mid grey, white and a black-and-white
  checkerboard. The edge is measured in three bands around the plate's alpha mask (the outer 0–2 px, a band
  8–12 px inside, a band 2–5 px outside); the best band counts. Every plate therefore carries a keyline or
  shadow that separates it from footage of either brightness:
  - dark plates: a 2 px inner line of white at 32 % plus a soft shadow `0 6px 18px` black at 35 %;
  - light plates (relative luminance above 0.18): a 2 px inner line of black at 30 % plus the same shadow;
  - a look may use its own stronger edge (Lo-fi Studio: a 4 px ink line on light cards, a cream line on
    dark cards and a hard drop shadow) as long as the measured edge passes.
- Brand or accent colours under text are adjusted (darker or lighter in small steps, hue kept) until the
  text on them reaches 7.25 : 1 (headroom so the measured pixels stay above 7 : 1); colours already at
  7 : 1 are left alone. The adjusted value is reported in `kit-report.json` → `contrast`.
- Lo-fi Studio picks its card from the footage still: average lightness (L*) under the lower-third area
  of 60 or more → dark card, 40 or less → light card, in between → dark card with a wider, brighter keyline.

## 4. Type

- Text is set and measured in the browser with the look's fonts. A text that does not fit stops the run
  with the element and the text named; the kit never squeezes letters or drops below the size table.
- Names: up to 2 lines, three size steps per look (16:9 Broadcast Desk 56 / 48 / 44 px); titles one line,
  two size steps; show names up to 2 lines.
- Minimum sizes on 1080 px: 26 px for small labels, 30 px for titles, 44 px for names.
- Chinese, Japanese and Korean text uses the language's own font; every character is checked against the
  font's character map before rendering, and a missing glyph stops the run.
- Latin text in all caps only where the look says so (Marquee Night show names); names and titles keep
  the user's spelling and case.

## 5. Motion

- Entrances 360–600 ms with an ease-out (or a small overshoot for pop and drop moves); exits 280–400 ms
  with an ease-in.
- Parts arrive staggered 60–120 ms, plate first, text 60 ms later.
- In the intro the show name is fully visible and holds completely still for at least 1.6 s (measured on
  the show-name area of the frames).
- Lower thirds are fully in and readable for at least 3 s; a look may let them drift by a few pixels
  (Lo-fi Studio: ±4 px, ±1°, 3 s period), never more.
- During the hold something small keeps moving (a sweeping line, a bulb chase, a drifting card) so a held
  frame never looks frozen; corner bugs hold still.
- At most one full-plate flash per element; no strobing.
- Silent: the kit never adds music or sound.

## 6. Delivery formats

- Full-frame parts: H.264 MP4, yuv420p, CRF 18, no audio.
- Overlays: VP9 WebM with alpha (yuva420p, CRF 12, speed 2), PNG sequence (RGBA, straight alpha, numbered from
  0001), and with `--mov` Apple ProRes 4444 MOV with alpha.
- Alpha edges: the decoded WebM is laid over white and black and compared with the source frame on the
  pixels within 2 px of every edge; the 95th percentile colour difference (CIE76 ΔE) must be 6 or less.
  4:2:0 video shares colour between neighbouring pixels, so where an edge line meets a drop shadow the two
  should be close in colour: a shadow takes the colour of the card's dark fill, and a light keyline next to a
  hard shadow stays at 45 % or less (at 75 % the ΔE was 5.3 with lossless VP9 and 6.2 at CRF 12).

## 7. Season consistency

- A season keeps one look, one variation (seed) and, for Lo-fi Studio, one card; all are written back to
  `show.json` and reused when that file is given again.
- Each look has three palettes and a few motion variations; the seed picks one of each. Seeds 0, 1 and 2
  always differ in palette and in at least two of the motion variations; seed 0 is the look as designed.

## 8. Checks written to kit-report.json

| Key | Rule |
|---|---|
| `first_alpha_max`, `last_alpha_max` | 0 (section 1) |
| `moving_first_last_two_frames` | true (section 1) |
| `inside_safe_area`, `clear_of_right_buttons` (9:16), `corners_clear`, `lower_third_zone` | true (section 1) |
| `plates[].edge_min`, `plates[].text_min` | ≥ 1.6 and ≥ 7 (section 3) |
| `name_still_seconds` | ≥ 1.6 for the intro's show name (section 5) |
| `hold_moves` | true except corner bugs (section 5) |
| `webm_edge_delta_e_p95` | ≤ 6 (section 6) |
| `probe` | duration within one frame, no audio stream, alpha present, PNG count equals frames |

## 9. Adding a look

A look is two files: a token file `assets/styles/<id>.json` and a class in `scripts/look_<name>.py`.

- Token file: `id`, `name` (en, zh), `palettes` (three, same keys), `palette_order`, `text_pairs` (every
  text colour on every fill it is used on; `"adjust": "fill"` for accent fills), `fonts` (roles `display`,
  `name`, `text`, optional `label`, `mono`; per role a Latin family and weight plus one or more families per
  `zh`, `ja`, `ko` with a Noto fallback last), `sizes` and `layout` per aspect, `motion` (milliseconds and
  cubic-bezier easings), `variation` (lists the seed walks through), `accent_under_text`.
- Class: subclass `kit_looks.Look` and implement `build_fits` (every text with its role, size steps, maximum
  width and lines), `build_cells` (HTML and CSS of each plate, drawn by the browser), `elements` (one
  `Element` per deliverable with its length, hold time, plates, text areas, name area and storyboard
  lines) and `background`.
- Plates must follow section 3; layouts must stay inside the boxes of section 1; motion must follow
  section 5. Run the kit on bright, dark and checker backgrounds and both aspects; every check in section
  8 must pass before the look ships.
