# Frosted Glass: style rules

One page of rules so the same look can be rebuilt in another format (a one-pager, a web page, a social card).

## The glass recipe

Three layers, back to front:

1. **Page.** A three-stop linear gradient, dark to less dark, at 40-55 degrees. Never flat, never light.
2. **Orbs.** Three or four circles of saturated colour, 260-700 pt wide, each with a soft edge of 64-110 pt and 30-58 % opacity. They sit partly off the slide and never under a title. Each slide kind has its own arrangement so neighbouring slides do not look copied.
3. **Panes.** Rounded rectangles (corner radius 16 pt, 22-30 pt on the cover and closing slide) with:
   - a smoked translucent fill: the page's darkest hue at 26-28 % opacity for panes that carry text; white at 10 % for decorative panes;
   - a 0.75 pt white rim at 44-46 % opacity;
   - a soft shadow: 22 pt blur, 8 pt down, the mood's shadow colour at 34-36 % opacity.

Text sits on panes or directly on the page, never on an orb without a pane.

All of this is written as native shape properties. Real background blur does not exist in presentation files; the frosted look comes from the soft orbs showing through the translucent panes.

## Colour roles

| Role | dusk | aurora | ember |
|---|---|---|---|
| Page stops | 1A1A5E, 3B2A96, 6E3BA8 | 052A3A, 0A5560, 1F3F98 | 2E0F3A, 6E1B52, 9A3A2C |
| Orbs | D83A93, 2E8BE6, E8703A, 7A5BFF | 10A87C, 2A8CE8, 7DAE2B, 6A58F0 | E8552F, D2801C, D0338A, 7A3FC8 |
| Text | FFFFFF | FFFFFF | FFFFFF |
| Secondary text | E3E4F8 | DFF1F1 | F6E4E6 |
| Accent (figures, chips) | FFD08F | A5F8D3 | FFD98C |
| Second accent (labels) | 9BE4FF | FFE08A | FFD3DE |

Accent is for figures and step chips only; the second accent is for small labels. One slide never uses more than these two.

Contrast is computed for the worst case (the lightest page stop under the centre of the brightest orb, under the pane tint) and must reach 4.5:1 for every text role. The audit report lists the ratios.

## Type

Noto Sans throughout, with Noto Sans SC, JP or KR for Chinese, Japanese and Korean.

| Role | Size (pt) | Weight |
|---|---|---|
| Cover title | 40 | Bold |
| Slide title | 27 | Bold |
| Key figure | 30 | Bold, accent |
| Lead | 14-15 | Regular |
| Card title | 15 | Bold |
| Body | 12.5 | Regular |
| Label, footer | 11 | Bold for labels |

Nothing is set below 11 pt. Titles may shrink one or two steps to fit; body text does not shrink below 11 pt, the run asks for shorter text instead.

## Layout

- 960 x 540 pt slide, 48 pt side margins, 16-18 pt between panes, 20-26 pt padding inside a pane.
- Every content slide: a small accent dash and numbered label, the title, then panes. Footer with sender x client and the page number.
- One idea per pane. Rules inside panes are hairlines in the mood's rule colour.
- The milestone slide draws time to scale: each phase bar starts and ends at its real dates.
