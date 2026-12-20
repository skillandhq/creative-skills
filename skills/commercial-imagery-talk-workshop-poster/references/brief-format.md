# Brief format

The brief is one JSON file. A complete example is `assets/brief.example.json`. Text is printed as written; the numbers in brackets are the longest text each field can hold. Longer text is sent back with `FIELD_TOO_LONG` instead of being cut.

## event

| Field | Required | Notes |
|---|---|---|
| `title` | yes | [110] Sized automatically. Put `\n` where you want a fixed line break. |
| `date` | yes | ISO `YYYY-MM-DD`. |
| `weekday` | no | If given, it must match `date` (any of the four languages, e.g. `Thursday`, `周四`, `木曜日`, `목요일`). |
| `start_time`, `end_time` | yes | 24-hour `HH:MM`. |
| `ends_next_day` | no | `true` for a session that runs past midnight. |
| `timezone` | yes | [24] Printed after the time, e.g. `CET`, `UTC+8`, `北京时间`. |
| `venue` | yes | [80] Room and building, or the platform for an online event. |
| `address` | no | [110] |
| `kind` | no | `talk` (default), `workshop`, `lecture`, `seminar`, `panel`, `meetup`. |
| `series`, `edition` | no | [40], [24] Shown in the top bar, e.g. `Skill Night`, `No. 07`. |
| `subtitle` | no | [200] One or two sentences under the title. |
| `format`, `language` | no | [28] each, e.g. `In person`, `English`; shown beside the kind. |

## organizer

| Field | Required | Notes |
|---|---|---|
| `name` | yes | [60] |
| `contact` | no | [80] Printed in the footer of the print poster. Web addresses appear as plain text. |
| `logo_authorized` | with `--logo` | `true` once the owner of the mark has agreed to this use. |

## speakers (1 to 4)

| Field | Required | Notes |
|---|---|---|
| `name` | yes | [48] |
| `role`, `org` | no | [70], [60] |
| `bio` | no | [300] Speaker card only. |
| `topic` | no | [130] Speaker card, under "In this session". |
| `portrait_authorized`, `portrait_owner` | with `--portrait N=...` | `true` and the name of the rights holder [90] once you hold written consent. |

Without a portrait file each speaker gets a drawn geometric placeholder that is the same on every card.

## agenda (0 to 8 rows)

`start` (required, `HH:MM`), `end`, `title` [80, required], `speaker` [48]. Rows must be in running order and inside the event hours. Without an agenda the agenda card is skipped.

## registration

| Field | Required | Notes |
|---|---|---|
| `deadline_date` | yes | ISO date, not later than the event. |
| `deadline_weekday` | no | Checked against `deadline_date`. |
| `deadline_time` | no | `HH:MM`, printed with the event time zone. |
| `how` | yes | [90] Where or how to sign up. |
| `fee`, `capacity` | no | [44] each, e.g. `Free`, `40 seats`. |
| `conditions` | no | Up to 5 lines, [100] each. |
| `cta` | no | [28] Button wording on the reminder and the story. |
| `eligibility_basis` | no | [200] The lawful reason for a condition that limits who may take part; see `references/guards.md`. |

## Other fields

- `partners` (up to 4 names, [40] each) with `partners_authorized: true`.
- `demo_note` [90]: a note in the poster footer, e.g. for a sample event.
- `confirmations.details_verified`: must be `true`. Set it after the date, time, place and conditions were checked with the organiser.

## Brand profile

A separate JSON file passed with `--brand-profile`, see `assets/brand-profile.example.json`: `name`, `primary` and optional `secondary`, each a six-digit hex colour.
