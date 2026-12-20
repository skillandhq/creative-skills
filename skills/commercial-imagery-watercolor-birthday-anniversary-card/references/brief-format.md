# Brief format

The brief is one JSON object saved as UTF-8. Only `occasion` and `recipient` are required; everything else has a sensible default. Text is plain text: no markup, no angle brackets, no links to scripts.

## Fields

| Field | Type | Meaning |
|---|---|---|
| `occasion` | `"birthday"` or `"anniversary"` | Required. |
| `recipient` | text | Required. The name as it should appear, for example `Lina` or `Noor & Elias`. Up to 28 width units. |
| `milestone` | whole number | Age (1 to 130) or years (1 to 90). Optional. Shown in the headline, and inside the wreath. |
| `event_date` | `YYYY-MM-DD` | The day being celebrated. Printed as the date line in the card language. |
| `birth_date` | `YYYY-MM-DD` | Birthdays only. Used to check or derive `milestone`. Never printed. |
| `since_date` | `YYYY-MM-DD` | Anniversaries only. The wedding day or first day. Used to check or derive `milestone`. Never printed. |
| `anniversary_kind` | `"wedding"` (default), `"together"`, `"general"` | Chooses the built-in headline wording. |
| `show_tradition` | `true` or `false` | Wedding anniversaries: adds the traditional name for years 1, 5, 10, 15, 20, 25, 30, 40, 50, 60. |
| `headline` | text | Replaces the built-in headline. Up to 44 width units. Any digits must equal `milestone`. |
| `message` | text | Replaces the built-in message. Up to 150 width units. |
| `sender` | text | Used in the built-in sign-off, for example "With love, Mara & Jo". Up to 36 width units. |
| `signoff` | text | Replaces the whole sign-off line. Up to 48 width units. |
| `back_message` | text | Longer note for the back page. Up to 420 width units. Without it the back shows writing lines. |
| `tone` | `"warm"` (default) or `"formal"` | Register of the built-in wording. `--tone` on the command line wins. |
| `photo` | path | Optional photo inside the workspace, relative to the brief. `--photo` on the command line wins. |
| `photo_authorized` | `true` | Required with a photo: you confirm you may use it. |
| `subject_is_minor` | `true` or `false` | Set to `true` when the photo shows a minor. |
| `guardian_consent` | `true` | Required when `subject_is_minor` is `true`. |

A width unit is one Latin letter; a Chinese, Japanese or Korean character counts as two.

## How dates and the milestone work together

- Both dates and a milestone: the number of full years between the start date and `event_date` must equal `milestone`, otherwise the run stops with `DATE_MISMATCH`. A 29 February start celebrated on 28 February is accepted.
- Both dates and no milestone: the milestone is derived from the dates.
- `event_date` must be later than the start date (`DATE_ORDER`); both must be real calendar dates (`DATE_INVALID`).
- The year always comes from the brief. Nothing in the skill expires or assumes a year.

## What is refused

Keys such as `recipients`, `mailing_list`, `send_to`, `contacts`, `schedule_send`, `auto_post`, `auto_send: true`, and wording that asks for automatic or bulk sending stop the run with `MANUAL_ONLY`. The skill makes one card; you print or send it yourself.

## Example

`assets/brief.example.json` is the brief behind the public sample:

```json
{
  "occasion": "birthday",
  "recipient": "Lina",
  "milestone": 30,
  "birth_date": "1997-10-18",
  "event_date": "2027-10-18",
  "message": "Thirty looks wonderful on you. Here is to slow mornings, loud laughter and a year that is entirely yours.",
  "sender": "Mara & Jo"
}
```

An anniversary in Chinese:

```json
{
  "occasion": "anniversary",
  "anniversary_kind": "wedding",
  "recipient": "知夏与闻舟",
  "milestone": 10,
  "since_date": "2017-11-06",
  "event_date": "2027-11-06",
  "show_tradition": true,
  "sender": "小姨一家"
}
```

Names, places and dates in the examples are demo data.
