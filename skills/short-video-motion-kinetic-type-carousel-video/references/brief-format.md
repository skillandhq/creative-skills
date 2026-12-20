# Brief format

The brief is one JSON object in a file inside the workspace. Image paths are relative to the brief file and must stay inside the workspace.

## Top level

| Field | Required | Meaning |
|---|---|---|
| `title` | no | Working title, used in the storyboard and preview page. |
| `brand` | no | Short label in the top right of every scene (up to 22 characters). |
| `lang` | no | `en` (default), `zh`, `ja`, `ko`. `--lang` overrides it. |
| `mood` | no | `press` (default), `cobalt`, `dusk`. `--mood` overrides it. |
| `ratios` | no | Any of `"9:16"`, `"4:5"`, `"1:1"`; default all three. |
| `bpm` | no | 60 to 140, default 100. Used only when no `voice` timestamps are given. |
| `fps` | no | 30 (default) or 24. |
| `cards` | yes | 2 to 12 cards, in posting order. |
| `closing` | no | End card. |
| `rights` | with images | The user's answers about image rights. |

Do not add a `music` field: the skill adds no music and stops when it finds one.

## Card

| Field | Required | Meaning |
|---|---|---|
| `headline` | yes | The big type. Mark emphasis with `*asterisks*`; force a line break with a vertical bar. Up to 64 characters in English, 26 in Chinese, 28 in Japanese, 34 in Korean. |
| `kicker` | no | Small label beside the card counter, for example `Step 1`. |
| `points` | no | Up to 3 short lines. Each must fit two lines of the frame. |
| `image` | no | PNG, JPG or WebP, at least 640x400 px. Shown as a tile between the headline lines. |
| `image_alt` | no | What the image shows; used in the storyboard. |
| `voice` | no | Sentence timestamps of the narration for this card (see below). |

## Closing

`headline` (required), `url` (shown as plain text in a pill, never a link), `note` (one small line, for example a disclaimer), and `voice` when the other cards have it.

## Voice timestamps

```json
"voice": [
  {"start": 0.4, "end": 2.0, "text": "Find skills by task."},
  {"start": 2.3, "end": 3.9, "text": "Browse by the work you need done."}
]
```

- Seconds from the start of the narration. Give them for every card and the closing, or for none.
- Sentences must ascend without overlap, and starts must be at least 0.4 s apart.
- The first sentence of a card drives the headline; the following sentences drive the points in order. Extra sentences add a pulse; points without a sentence are spread over the rest of the card.
- The caption file carries `text` and the times as written.

## Rights

```json
"rights": {"images_cleared": true, "people_in_images": false, "people_consent": false, "contains_ai_imagery": false}
```

- `images_cleared`: the user holds the right to publish every image. Required as `true` when any card has an image.
- `people_in_images`: must be answered `true` or `false`. When `true`, `people_consent` must be `true`.
- `contains_ai_imagery`: when `true`, the run adds a reminder to label the post as each platform requires.
