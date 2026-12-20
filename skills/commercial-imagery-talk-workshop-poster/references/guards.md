# Checks and how to clear them

A run that fails a check writes nothing. Fix the brief and run again again. Use `--preflight` to see the result of every brief check without rendering.

## Calendar and order

| Code | Meaning | Fix |
|---|---|---|
| `DATE_FORMAT`, `DATE_INVALID`, `TIME_FORMAT` | A date is not `YYYY-MM-DD`, is not a real day, or a time is not 24-hour `HH:MM`. | Rewrite the value. |
| `DATE_WEEKDAY_MISMATCH` | The stated weekday differs from the calendar. The message names the real weekday. | Correct the date or the weekday; ask the organiser which one is right. |
| `WEEKDAY_UNRECOGNIZED` | The weekday could not be read. | Write it in full. |
| `TIME_ORDER` | The end is not after the start. | Fix the times, or set `event.ends_next_day` for a session past midnight. |
| `AGENDA_ORDER`, `AGENDA_OUTSIDE_EVENT` | Agenda rows overlap, run backwards or leave the event hours. | Reorder or correct the rows. |
| `DEADLINE_AFTER_EVENT` | Registration closes after the event starts. | Correct the deadline. |
| `MISSING_TIMEZONE` | No time zone. | Add `event.timezone`. |

The date is computed from the proleptic Gregorian calendar; public holidays and local calendar customs are outside this check.

## Facts printed as written

Start and end time, time zone, venue, address, deadline time, fee, capacity, sign-up route and every condition are traced after assembly: each must appear unchanged on at least one card, and the report lists which cards carry it. Text that cannot fit returns `FIELD_TOO_LONG`; lists that are too long return `JOB_TOO_LARGE`. 

`UNSAFE_TEXT` is narrow. Ordinary text with symbols is accepted and printed as written: `k=3`, `lr=0.01`, `a < b`, `p<0.05`, `R&D`, quotation marks. Three things are refused:

- Markup: a complete HTML-style tag such as a bold or image tag, a closing tag, a comment opener, or the word "javascript" followed by a colon. Write the text without tags.
- A few words directly followed by an equals sign or an opening bracket, which the delivery channel refuses even as plain text: any word that starts with "on" before an equals sign (so "online = offline" is refused, while "Online: offline" or "online equals offline" is fine), the words src, href, srcset, action, poster, ping and xmlns before an equals sign, and "url" before an opening bracket. The message names the word; put a colon or the word "equals" there instead.
- Hidden or control characters (zero-width spaces, byte-order marks). Retype the text.

## Inclusive wording

`DISCRIMINATORY_WORDING` flags phrases in the title, subtitle, conditions, biographies, topics and agenda that exclude people by age, gender, nationality or origin, marital or family status, disability, religion or appearance. The scan covers English, Chinese, Japanese and Korean phrasing such as "men only", "under 35", "仅限男性", "35 岁以下", "男性限定", "외국인 불가".

Prefer describing what a participant needs to do or know ("comfortable reading Python") over who they must be. When a limit is lawful and necessary, for example an age floor set by the venue or a programme funded for a specific group, state the reason in `registration.eligibility_basis`. The phrase is then kept, the run continues with the warning `EXCLUSIONARY_WORDING_JUSTIFIED`, and the reason is recorded in the audit report. The lexicon is a pattern list, not legal advice; rules differ by country, so have the wording checked locally when in doubt.

## Rights

| Code | Meaning | Fix |
|---|---|---|
| `PORTRAIT_UNAUTHORIZED` | A portrait file was passed without `portrait_authorized: true` and `portrait_owner`. | Obtain written consent and record it, or drop the file to use the drawn placeholder. |
| `LOGO_UNAUTHORIZED` | A logo file was passed without `organizer.logo_authorized: true`. | Confirm with the owner of the mark, or drop the file. |
| `PARTNER_UNAUTHORIZED` | `partners` is filled without `partners_authorized: true`. | Confirm with each organisation, or remove the names. |

The confirmations are your statement; keep the written consent yourself.

## Colour

`BRAND_COLOR_INVALID`: use six-digit hex. `CONTRAST_UNREACHABLE`: the colour cannot reach 4.5:1 in that style even after tuning; choose another style or shade. Tuned colours are listed in the report with the original value.

## After rendering

Each page is measured in the browser. `outside-canvas`, `text-overlap`, `content-overflow`, `top-safe-zone`, `bottom-safe-zone` (9:16 story), `text-too-small` and `image-not-loaded` stop the run and name the text block; shorten that text and rerun. The print PDF must be one page of the requested size and contain live text.

## Always manual

`MANUAL_ONLY`: the kit makes files. Posting, mailing and messaging are done by you. `DETAILS_NOT_CONFIRMED`: set `confirmations.details_verified` to `true` only after checking the facts with the organiser.
