# Camera, shots and legibility

## Camera

- Three moves only: truck (slide across the page plane), tilt (pitch) and dolly (closer or farther). A side angle is a pose of a whole shot and never changes inside it.
- One easing family: cubic ease-in-out for travel, cubic ease-out for settling, cubic ease-in for the fast push. Short linear holds keep a stop alive with a 2–3% drift.
- Canvases: 1920×1080 and 1080×1920, 30 or 24 fps. The page uses the area above the caption zone; the caption bar keeps 54 px (16:9) or 250 px (9:16) to the bottom edge and at least 64 px to the sides.

## Shots

| Recipe | Tilt | Notes |
|---|---|---|
| `rise` | 74 degrees to 0 | Opens on the top of the first page lying flat; ends upright |
| `skim` | 77 to 70 degrees | Low pass down the first page; optional |
| `visit` | up to 32 degrees in flight, upright at the stop | One per region except the last; the outline and number fade in on arrival, the pointer clicks once |
| `edge` | 7 degrees, side angle 57 | Slides down a single page, or across the row when there are several pages; optional |
| `punch` | upright | Wide hold, 0.4 s push, hard stop on the last region |
| `reveal` | 0 to 40 degrees | Pulls back to all pages; shows `site.closing` |

Film length is shared out automatically: scenic shots scale gently with the total, the visits share the rest and each needs at least 2.6 s.

## Legibility rules

- Reading happens only at stops. A stop is upright unless you set `stopTiltDeg`; the limit is 30 degrees, which keeps 87% of the line height.
- For every stop the plan computes how tall the page's body text will be on each canvas. Under 11 px the run stops and names the region; 11–15 px adds a note to the audit report.
- When a wide desktop region would be too small on the vertical canvas, the stop moves closer and reads the region with a slow sideways truck; the pointer travels with the page.
- Scenic shots tilt up to 77 degrees. They carry the site name only, never a caption that must be read against the page.
- The audit report lists, per canvas and shot, the maximum tilt, the side angle, and for stops the text size and line height kept.

## Rendering notes

- Framed pages and outlines are drawn once by the browser at up to twice the plane size (limited to 11,000 px on the long side), then projected per frame. Tilted shots are drawn at double size and reduced.
- The interactive preview applies the same keyframes with CSS 3D transforms on a lighter copy of each screenshot, so it loads quickly; judge sharpness on the MP4.
- Shot clips carry the outlines and the pointer but not the caption bar. Use `captions.srt` if the platform should show captions.
