# Guards and checks

Guards run before anything is laid out. When one fails, nothing is rendered; the message names the field and says how to fix it, in the language chosen with `--lang`. Fix the brief and run again with the same task ID.

## Facts

| Code | Stops when |
|---|---|
| `MISSING_FIELD` | a required field is empty. |
| `FACTS_UNVERIFIED` | `confirmations.facts_verified` is not `true`. |
| `BAD_DATE`, `BAD_TIME` | a date is not a real calendar date in `YYYY-MM-DD`, or a time is not `HH:MM`. |
| `WEEKDAY_MISMATCH` | `event.weekday` disagrees with the weekday computed from the date. |
| `TIME_ORDER` | the end is not after the start and `ends_next_day` is not set (or is set when not needed). |
| `DOORS_AFTER_START` | doors open later than the start. |
| `MISSING_TIMEZONE` | no timezone is given. |
| `DEADLINE_AFTER_EVENT` | the registration deadline falls after the event starts. |
| `SCHEDULE_ORDER`, `SCHEDULE_OUTSIDE_WINDOW` | programme rows are out of order or outside doors/start to end. |
| `COPY_TIME_CONFLICT` | free text mentions an `HH:MM` time that is not in the brief. |
| `COPY_DATE_CONFLICT` | free text mentions a day and month that is neither the event date nor the deadline. |

Facts are printed word for word. The audit's fact ledger records, for every file, that the title, date, time, venue, admission, deadline, registration terms and link appear exactly as checked. The only derived wording is the weekday, the localised date and the "closes N days before the event" line, all computed from the dates in the brief. A link is shown as plain text without its scheme.

## Rights

| Code | Stops when |
|---|---|
| `HERO_RIGHTS_UNCONFIRMED` | a hero photo is supplied without `hero.rights_confirmed: true`. |
| `LOGO_RIGHTS_UNCONFIRMED` | a logo is supplied without `organizer.logo_rights_confirmed: true`. |

Confirm only when you hold a licence for the image and, if a recognisable person appears, their consent. Speaker cards use initials monograms; portrait fields are ignored with the note `SPEAKER_PORTRAIT_IGNORED`. Image files must be inside the workspace; paths outside it are refused.

## Inclusive wording

`DISCRIMINATORY_TERM` flags audience limits by gender, nationality, origin, age, marital status, disability or appearance in English, Chinese, Japanese and Korean (for example "men only", "no foreigners", "仅限男性", "外国人不可", "용모 단정"). Describe who the event is for by interest or skill instead. When a restriction is lawful and necessary, state the reason in the text and rerun with `--compliance-mode warn`; the term is then reported in the audit instead of stopping the run. The list is a screening aid, not legal advice.

## Manual use

`MANUAL_ONLY` stops any request to post or message automatically. The skill writes files; the user posts and prints them.

## Capacity

`TEXT_TOO_LONG` and `TOO_MANY_ITEMS` report the field, its size and the limit. Limits are listed in `references/brief-format.md`.

## Checks on the device after layout

| Check | Meaning |
|---|---|
| headline fit | the headline is reduced only if real font metrics exceed the plan; the scale is recorded. |
| `outside-canvas`, `text-overlap`, `zone-overflow` | no text leaves the surface, overlaps other text or overflows its zone. Text zones shrink by up to 28 % first. |
| `outside-safe-zone` | story text stays inside the safe zone. |
| `small-text` | no text is under 16.5 px (design minimum 17 px). |
| `image-not-loaded` | the hero and logo decoded correctly. |
| pixel size, PDF page | each PNG has its exact size; the PDF is one 297 x 420 mm page. |

If a check fails, the run ends with exit code 1 and writes nothing. Shorten the named field or reduce programme rows, then rerun.

## Notes that do not stop the run

`NO_HERO_TYPOGRAPHIC`, `HERO_LOW_RES_FOR_PRINT` (long side under 2400 px), `NO_REGISTRATION` (no deadline card), `LINK_SCHEME_STRIPPED`, `SPEAKER_PORTRAIT_IGNORED`.
