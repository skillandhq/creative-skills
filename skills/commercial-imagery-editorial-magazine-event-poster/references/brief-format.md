# Brief format

The brief is one UTF-8 JSON object. Text is printed exactly as written, so write it in the output language. Lengths are counted in units: a Latin letter is 1, a Chinese, Japanese or Korean character is 2.

## event

| Field | Required | Notes |
|---|---|---|
| `title` | yes | up to 36 units. Short titles look best: one to three words, or two to six CJK characters. |
| `title_lines` | no | up to 3 strings to set the line breaks yourself, for example `["Slow", "Light"]`. |
| `title_emphasis` | no | the part of the title set in italic and accent colour. Without it the last line is emphasised. |
| `subtitle` | no | up to 96 units, set in italic under the headline. |
| `kicker` | no | up to 72 units, small capitals line such as `Talks · Darkroom demo · Print swap`. |
| `edition` | no | up to 18 units, for example `No. 07`. |
| `intro` | no | up to 300 units, the narrow-column paragraph on the A3 and 3:4 posters. |
| `quote.text`, `quote.attribution` | no | pull quote on the A3 poster, up to 190 and 48 units. |
| `date` | yes | `YYYY-MM-DD`. |
| `weekday` | no | if given, it must match the date (any of the four languages). |
| `start_time` | yes | `HH:MM`, 24-hour. |
| `end_time`, `doors_time` | no | `HH:MM`, 24-hour. |
| `ends_next_day` | no | `true` when the event runs past midnight. |
| `timezone` | yes | printed after the time, for example `CET`, `UTC+8`, `JST`. |
| `time_format` | no | `"12h"` shows English times as `6:30–9:30 pm`. Other languages always use 24-hour times. |
| `date_style` | no | `"mdy"` shows English dates as `November 18, 2027`. |
| `venue.name` | yes | up to 48 units. |
| `venue.address` | no | up to 84 units. |
| `admission` | no | up to 60 units, for example `€12 · students €8` or `Free`. |

## organizer

| Field | Required | Notes |
|---|---|---|
| `name` | yes | up to 44 units, shown in the masthead. |
| `logo_path` | no | PNG, JPG, WebP or SVG inside the workspace. |
| `logo_rights_confirmed` | with a logo | must be `true`. |

## registration (optional)

| Field | Notes |
|---|---|
| `deadline_date` | `YYYY-MM-DD`; needed for the deadline reminder card. Must not be after the event start. |
| `deadline_time` | `HH:MM`, 24-hour. |
| `condition` | up to 84 units, for example `Booking required · 80 seats`. |
| `link` | up to 52 units. Printed as plain text; a leading scheme is dropped. |

## speakers (optional, up to 4)

`name` (required, up to 30 units), `role` (64), `topic` (84), `bio` (260), `initials` (optional, up to 3 characters; otherwise taken from the name). Each speaker gets one card with an initials monogram. Portrait fields are ignored.

## schedule (optional, up to 8 rows)

`time` (required, `HH:MM`), `title` (required, up to 52 units), `detail` (96), `speaker` (30). Rows must be in time order and inside the event window (doors or start, to end).

## hero (optional)

| Field | Notes |
|---|---|
| `path` | photograph inside the workspace, relative to the brief. `--hero` on the command line overrides it. 2400 px or more on the long side is best for A3. |
| `rights_confirmed` | must be `true` when a photo is used. |
| `credit` | up to 64 units, printed small on the photo. |
| `focus_x`, `focus_y` | 0 to 100, the point of the photo to keep in view when it is cropped (default 50, 50). |

## confirmations

`facts_verified` must be `true`. Set it only after the organiser has checked the date, time, timezone, venue and registration terms.

## labels (optional)

Replace a built-in label, for example `{"programme": "Program"}`. Keys: `date`, `time`, `doors`, `venue`, `admission`, `register_by`, `registration`, `closes`, `programme`, `speaker`, `talk`, `with`, `host`, `when`, `where`.
