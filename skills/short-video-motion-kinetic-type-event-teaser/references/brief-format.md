# Event Brief JSON Format (VID-164)

## Required Verified Event Facts
- `event_name` (string): Full event name (non-placeholder).
- `date_start` (string, `YYYY-MM-DD`): Event start date in ISO calendar format.
- `timezone` (string): Explicit timezone (e.g. `EST`, `UTC+8`, `JST`, `KST`, `America/New_York`).
- `venue` or `city` or `format` (string): Physical venue, city, or online stream format.

## Optional Fields
- `date_end` (`YYYY-MM-DD`): Multi-day end date (must be `>= date_start`).
- `date_display` (string): Custom monumental date lockup (e.g. `OCT 14–15`, `10.22–10.24`).
- `time_window` (string): Daily hours (e.g. `09:00–18:00`).
- `edition`, `tagline`, `organizer`, `cta_label`, `registration_url`.
- `hook_lines` (array of 2–3 short punchy lines for Beat 01 monumental display).
- `highlights` (array of up to 3 `{ "value": "24", "label": "SPEAKERS" }` items for Beat 02).
- `topic_pills` (array of up to 4 short tags for Beat 02).
- `lineup` (array of up to 4 `{ "tag": "KEYNOTE", "title": "...", "speaker": "..." }` items for Beat 03).
- `mood` (`config-obsidian-volt` | `keynote-ivory-ink` | `festival-vermilion-cream`), `ratio` (`16:9` | `9:16` | `1:1`), `lang` (`en` | `zh` | `ja` | `ko`), `duration_sec` (`14–20`), `bpm`, `beat_hz` (`<= 2.5`).
- `contains_portraits` (bool) & `portrait_rights_confirmed` (bool) when attaching event/speaker photos.
