# Watercolor Wash style guide

This is the written specification of the house style. The same rules drive the print card and both e-cards, so one brief looks like one painting across formats.

## What makes it read as watercolour

1. Brush-shaped outlines. Petals, leaves, balloons and washes are closed curves with a slightly wandering rim, never perfect circles or rectangles.
2. Wet edge. Each glaze is displaced by two layers of fractal noise (a slow one for the overall wobble, a fast one for the fringe), then a thin darker rim is added where pigment pools as a wash dries.
3. Uneven pigment. A low-frequency noise field varies the density inside every shape; a high-frequency field adds granulation.
4. Transparent mixing. Glazes are multiplied onto the paper and onto each other, so overlapping yellow and blue turn green, as transparent paint does. Nothing is opaque except the reserved "dry paper" under blooms.
5. Dry paper. Leaves are painted as two strokes with a sliver of paper left for the midrib; roses are rings of comma strokes with paper between them; balloons keep a paper highlight.
6. Paper tooth. A lit fractal relief is multiplied over the whole sheet at low strength.
7. Spatter. A few flicked droplets, mostly tiny, sit around the main motif.

The brushwork is seeded from the brief (recipient, occasion, milestone, mood, `--variant`), so reruns are identical and `--variant` gives a fresh painting.

## Moods

| Mood | Paper | Ink | Accent | Character |
|---|---|---|---|---|
| `peony-blush` | `#fbf7ee` | `#43314a` | `#b03a5e` | rose, apricot, sage; soft and romantic |
| `meadow-sun` | `#fbfaf0` | `#2f4239` | `#b3541c` | marigold, coral, leaf green, sky blue; bright and outdoorsy |
| `indigo-dusk` | `#f8f6f1` | `#28304f` | `#8d3470` | indigo, plum, teal, amber; calm and grown-up |

Ink, accent and secondary ink are each checked against the paper colour for a WCAG contrast ratio of at least 4.5:1; the measured ratios are written to the audit.

## Motifs

- `balloons`: a loose bunch tied with a bow, over a pale wet-in-wet wash. Default for birthdays.
- `cake`: a two-tier cake with dripping icing, three candles, a rose and a sprig.
- `bouquet`: foliage first, then a rose, an anemone, a small rose, buds, berries and filler blossoms.
- `wreath`: a ring of leaves with a cluster of blooms. The centre holds the milestone number, a painted heart when there is no number, or the photo. Default for anniversaries.

Small corner sprigs balance the composition on the print front and the 9:16 card.

## Type

- English: headline and name in Caveat Bold, message in Kalam Light, sign-off in Caveat.
- Chinese, Japanese, Korean: a Caveat flourish in English ("Happy Birthday" or "Happy Anniversary"), then salutation, headline and message in Noto Serif. Line breaking follows strict kinsoku; Korean keeps words whole.
- Sizes shrink to fit: first the whole text block, then single lines, never below 6.5 pt in print. Text that still does not fit stops the run and asks for shorter wording.

## Formats and safe areas

| Format | Canvas | Text safe area |
|---|---|---|
| Print 148 x 100 mm | 154 x 106 mm with bleed, 1819 x 1252 px at 300 dpi | 5 mm inside the trim line |
| Print A6 | 154 x 111 mm with bleed, 1819 x 1311 px | 5 mm inside the trim line |
| Print 5 x 7 in | 183.8 x 133 mm with bleed, 2171 x 1571 px | 5 mm inside the trim line |
| E-card 1:1 | 1080 x 1080 px | 56 px on every side |
| E-card 9:16 | 1080 x 1920 px | 250 px top, 290 px bottom, 70 px sides |

## The print PDF

- Sheet: trim size plus 10 mm on every side (168 x 120 mm for the default card). The art fills the bleed box, 3 mm past the trim line.
- Crop marks: eight hairlines at the four corners, starting 3.5 mm outside the trim line so they never touch the bleed.
- `TrimBox` and `BleedBox` are written to both pages; a slug line under the art names the trim size, bleed and mood.
- The painting is embedded as a 300 dpi image; the text is live vector type with embedded font subsets.
- Colour is sRGB. The file is not CMYK and not PDF/X. Most digital presses and photo-print services accept this; ask before sending it to an offset printer.

## Printing advice

- Print at 100% (actual size), never "fit to page". Trim on the crop marks.
- Uncoated or lightly textured stock of 250 to 350 gsm suits the look. On home printers choose the matte or fine-art paper setting.
- The paper texture is part of the image. On heavily textured paper print one test first.
- For a postcard, choose `--back postcard`: message on the left, address lines and a stamp box on the right. Check your postal service's size and layout rules before mailing.
