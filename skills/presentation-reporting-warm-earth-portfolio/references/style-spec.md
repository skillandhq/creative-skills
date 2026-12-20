# Warm Earth style

A written description of the style, so that edits made by hand stay in keeping with it.

## Idea

Paper, clay and daylight. The picture does the talking; the type stays quiet. Each plate has one large picture, one serif title and a narrow caption column. Nothing is boxed, nothing has a drop shadow; depth comes from a clay-coloured slab behind a picture and from the grain of the paper.

## Colour

| Role | terracotta | olive-grove | kiln-charcoal |
|---|---|---|---|
| Paper | F3EBDD | F1ECDD | 2A2622 |
| Deep paper (panels) | E9DDC9 | E3DEC6 | 35302B |
| Slab behind pictures | DCC6A6 | CFCBA6 | 4A4038 |
| Ink | 2D2925 | 2B2A22 | F1E7D6 |
| Muted text | 6A5F53 | 63604F | BDB09D |
| Hairline | CDBDA3 | C6C2A2 | 574C42 |
| Accent | A6461F | 596027 | E39A72 |
| Closing page | A6461F | 4A5122 | D9C3A0 |

Use the accent for labels, numbers, the short rule under a title and the round seal. One accent per deck. Text colours keep a contrast of at least 4.5 to 1 against their ground; the audit report lists the figures.

## Type

- Headings, statements and notes: Noto Serif, regular weight. Size carries the hierarchy, not boldness.
- Captions and body: Noto Sans 9.5 to 12 pt, line spacing about 1.5.
- Labels: Noto Sans bold 9 to 9.5 pt, capitals, letter spacing about 1.4 pt.
- Smallest size anywhere: 9 pt.

## Page

- 960 x 540 pt, margin 56 pt.
- Plate with a picture on the left: picture 560 pt wide, full height, no margin; caption column 296 pt wide starting at 608 pt.
- Plate with a picture on the right: picture 486 x 414 pt on a slab shifted 14 pt down and right.
- Wide plate: picture across the full width, 316 pt high; three caption columns below.
- A short accent rule, 40 to 48 pt long and 1.5 pt thick, sits under titles.
- The seal is a circle of 88 pt with the owner's initials.

## Paper grain

The grain is a 256 px tile drawn from a fixed seed for each mood: fine noise, faint mottling and a few short fibres, within a few steps of the paper colour. It is the background of the slide master, so it lies under every page except the closing page, which is a flat colour. `--paper plain` leaves it out.

## Pictures

Pictures are cropped to fill their frame around the `focus` point and are never stretched, tinted or filtered. Large files are scaled to 2400 px on the long side before they are placed.
