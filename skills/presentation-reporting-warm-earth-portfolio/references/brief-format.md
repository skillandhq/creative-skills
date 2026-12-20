# Brief format

One UTF-8 JSON object, at most 120 KB. Picture paths are relative to the folder of the brief (or absolute paths inside the folder you run from). Pictures may be JPEG, PNG or WebP. Lengths below count a Chinese, Japanese or Korean character as two.

## Top level

| Field | Required | Meaning |
|---|---|---|
| `lang` | no | `en` (default), `zh`, `ja`, `ko` |
| `mood` | no | `terracotta` (default), `olive-grove`, `kiln-charcoal` |
| `paper` | no | `grain` (default) or `plain` |
| `owner` | yes | `name` (44), `discipline` (64), optional `tagline` (150), `location` (48) |
| `portfolio` | yes | `year` (whole number, the year of this portfolio), optional `label` (56) |
| `cover_image` | no | One picture object (see below). Without it the cover is typographic. |
| `profile` | no | `statement` (560), `facts` (up to 6 pairs of `label` 22 and `value` 84), optional `portrait` |
| `projects` | yes | 1 to 8 works, in the order they should appear |
| `process` | no | `steps`: 2 to 4 objects with `title` (30) and `text` (170) |
| `record` | no | `exhibitions`, `recognition`, `clients` (see below) |
| `contact` | yes | At least `email` or `website`; optional `social`, `phone`, `availability` (120), `closing_line` (72) |
| `declarations` | yes | `content_is_accurate: true` and `rights_confirmed: true` |

## A work (`projects[]`)

| Field | Required | Meaning |
|---|---|---|
| `title` | yes | Up to 56 |
| `year` or `year_start` and `year_end` | yes | Whole years, in order, not after `portfolio.year` |
| `category`, `role`, `materials`, `dimensions`, `location`, `client` | no | Caption rows; empty rows are left out |
| `description` | no | Up to 420. With a wide picture or many caption rows there is room for less; the run then asks you to shorten it. |
| `note` | no | Up to 300. The maker's note shown on the details page |
| `rights` | yes | `status`: `own_work`, `client_work` or `under_nda`. `permission_note` (200) is required for `client_work` and `under_nda`. `under_nda` also needs `nda_cleared: true`. The note is kept in the audit and is not printed on a slide. |
| `images` | no | 0 to 3 picture objects. The first is the plate; the others go on a details page. |

## A picture object

| Field | Required | Meaning |
|---|---|---|
| `path` | yes | The picture file |
| `alt` | yes | A few words describing the picture (160); stored as alternative text |
| `source` | yes | `own`, `client_supplied` or `licensed` |
| `credit` | for `client_supplied` and `licensed` | Shown in the rights line (64) |
| `caption` | no | Shown under pictures on the details page (96) |
| `people` | no | `true` when a recognisable person is shown; then `likeness_consent: true` is required |
| `ai_generated` | no | `true` adds an "AI-generated image" label |
| `focus` | no | `[x, y]` from 0 to 1: the point that stays visible when the picture is cropped to its frame. Default `[0.5, 0.5]`. |

The portrait in `profile.portrait` is a picture object that needs `consent: true`.

## Record

- `exhibitions[]`: `year`, `title` (64), `venue` (60). Up to 6.
- `recognition[]`: `year`, `title` (64), `issuer` (60). Up to 6.
- `clients[]`: `name` (40) and `named_with_permission: true`. Up to 8.

Entries are printed as given. Write only what you can show a source for.

## Which plate a work gets

- Picture at least 1.5 times as wide as high: wide picture across the top, three caption columns below.
- Other pictures: odd-numbered works get a full-height picture on the left, even-numbered works a picture on a slab on the right.
- No picture: a typographic plate with the work number.

## When the run stops

Each message names the field and a code, in the language of the portfolio: `BRIEF_INVALID`, `TEXT_TOO_LONG`, `DECLARATION_REQUIRED`, `RIGHTS_REQUIRED`, `PERMISSION_NOTE_REQUIRED`, `NDA_NOT_CLEARED`, `CONFIDENTIAL_MARKER`, `IMAGE_SOURCE_REQUIRED`, `LIKENESS_CONSENT_REQUIRED`, `ALT_REQUIRED`, `SLOT_INVALID`, `ABSOLUTE_CLAIM`, `UNSUPPORTED_AWARD_CLAIM`, `RECORD_INCOMPLETE`, `CLIENT_NOT_CLEARED`, `YEAR_INVALID`, `DATE_ORDER`, `CONTACT_INVALID`, `JOB_TOO_LARGE`. Correct the brief and run again with the same task id.
