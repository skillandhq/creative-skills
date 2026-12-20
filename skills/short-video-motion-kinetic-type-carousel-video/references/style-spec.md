# Style specification: poster stack

One signature style in three moods. The rules below hold in every mood, ratio and language, so a series stays recognisable.

## Type

- Headline: heavy condensed sans in capitals (Barlow Condensed Black), stacked in 1 to 4 lines. Each line is sized so that it runs flush from the left to the right margin; a very short line stops at a size cap and stays left-aligned.
- Emphasis: the words between asterisks are set in an italic display serif (DM Serif Display Italic) in lower case and the emphasis colour. In Chinese, Japanese and Korean the emphasis keeps the heavy sans and changes colour only.
- Points, counter, web address and note: Barlow SemiBold. Counter digits are tabular.
- Chinese, Japanese and Korean use Noto Sans SC, JP or KR in Black and Bold.

## Frame

| Ratio | Size | Safe zone top / side / bottom | Point size | Smallest type |
|---|---|---|---|---|
| 9:16 | 1080x1920 | 230 / 64 / 390 px | 48 px | 30 px |
| 4:5 | 1080x1350 | 84 / 64 / 100 px | 44 px | 28 px |
| 1:1 | 1080x1080 | 64 / 64 / 68 px | 40 px | 26 px |

From top to bottom: progress line, counter and kicker with the brand label, the headline stack with the image tile after its first line, then the points. The image tile spans the full text width, has a 5 px frame in the type colour and crops the image from its centre; keep the subject in the middle of the picture.

## Colour

| Mood | Scene 1, 4, 7... | Scene 2, 5, 8... | Scene 3, 6, 9... |
|---|---|---|---|
| `press` | paper #F1ECE2, ink #17171B, emphasis #D9360F | vermilion #E8421B, ink, emphasis #FFF6E8 | ink #17171B, paper type, emphasis #FF6A45 |
| `cobalt` | off-white #F4F3EF, navy #0E1A3D, emphasis #2347E0 | cobalt #2347E0, off-white type, emphasis #D8CCFF | navy #0E1A3D, off-white type, emphasis #93A8FF |
| `dusk` | plum black #1B1420, shell #F3ECE4, emphasis #FF9B6A | peach #FF9B6A, plum type, emphasis #FFF7EE | shell #F3ECE4, plum type, emphasis #B8431A |

Body-size text always uses the type colour, never the emphasis colour. The contrast of both pairs is listed in the audit report.

## Motion

- Cut: a panel in the previous field colour wipes away in 0.36 s (upwards, then sideways, alternating).
- Headline lines: each line enters through a fixed mask (rising on odd scenes, sliding from the left on even scenes), staggered by a quarter beat.
- Image tile: wipes open from the left while settling from 1.1x.
- Points: slide in with a 6 % punch on their cue; the previous point steps back to half strength.
- Until the cut nothing rests: lines push in by 3.4 % and drift 16 px in alternating directions, the tile pushes in by 4.5 %, and every cue or filler beat adds a short scale punch (6.2 % on lines with emphasis, 3.4 % on the others).
- Limits: at most 3 scale hits in any second, no full-frame luminance flashes, at most 16 keyframes per layer.
