# Brief format

The brief is one JSON object saved inside the workspace. Paths are relative to the brief file. Text fields are plain words: no markup.

## Top level

| Field | Required | Meaning |
|---|---|---|
| `lang` | no | `en` (default), `zh`, `ja` or `ko`. |
| `brand` | yes | Short brand name; it becomes the corner tag and the end card. |
| `product.name` | yes | Product name, one or two words. It is knocked out of the colour block in the reveal shot. |
| `product.tagline` | no | One short line describing the product. |
| `hook` | yes | Opening line, up to four parts. Separate parts with a vertical bar, for example `NOISE OFF. \| CALM ON.` |
| `hookVoice` | no | Voice-over or caption line for the hook. |
| `points` | yes | One to four selling points, see below. |
| `price` | no | Price block, see below. Leave it out for a film without a price shot. |
| `cta.label`, `cta.detail` | no | Button text and a plain-text line such as a shop name or address. |
| `cta.voice` | no | Voice-over or caption line for the end card. |
| `disclaimer` | no | Small print on the end card, for example that figures are demo data. |
| `photos` | yes | One to six photos, see below. The first one is the hero. |
| `photosShowActualProduct` | yes | Must be `true`: the user confirms every image shows the item being sold. |
| `mood` | no | `volt` (default), `blaze`, `cobalt`. |
| `accent` | no | Brand accent `#RRGGBB`. |
| `ratios` | no | List of `9:16`, `1:1`, `3:4`, `16:9`. Default `9:16`, `1:1`, `16:9`. |
| `rhythm` | no | Tempo, duration or voice cue marks, see below. |
| `audio` | no | `{"file": "voice.mp3", "licenceConfirmed": true}` for the user's own or licensed audio. |

## Selling point

| Field | Required | Meaning |
|---|---|---|
| `headline` | yes | Up to three parts separated by a vertical bar; each part is one giant line and one beat. |
| `kicker` | no | Small category label above the headline. |
| `sub` | no | One supporting sentence, kept short. |
| `stat.value`, `stat.unit` | no | A figure such as `-42` and `dB`. Shown exactly as typed. |
| `basis` | with a figure or comparison | Test condition or source for the figure; printed as small print in the same shot. |
| `photo` | no | Id of the photo for this point. Without it the photos are used in turn. |
| `voice` | no | Voice-over or caption line for this point. |
| `hitTimes` | no | Seconds from the start of the film at which each headline part is spoken; one rising value per part. |

In Chinese and Japanese, mark the parts yourself with the vertical bar so words are not split.

## Price

| Field | Required | Meaning |
|---|---|---|
| `amount` | yes | Selling price as a string such as `"149"` or `"149.90"`. Shown exactly as typed. |
| `currency` | no | `USD` (default), `CNY`, `JPY`, `KRW`, `EUR`, `GBP`. |
| `original` | no | Struck-through price. Must be higher than `amount`. |
| `originalBasis` | with `original` | Where and when the original price applied. |
| `save`, `percentOff` | no | If given they must match the calculated saving and rounded percentage. |
| `label` | no | Label above the price, for example `Launch price`. |
| `note` | no | Validity or condition line. |
| `validFrom`, `validUntil` | no | Dates as `YYYY-MM-DD`; the end may not come before the start. |

## Photos

Each entry: `{"id": "hero", "file": "photos/hero.jpg", "kind": "photo", "focus": [0.5, 0.5]}`.

- `id`: lowercase letters, digits and hyphens.
- `file`: JPG, PNG or WebP inside the workspace, 600 px or more on each side.
- `kind`: `photo` for a real shot, `render` for a drawn or generated image (it gets an on-screen label).
- `focus`: where the subject sits, as fractions of width and height; crops keep this point in view.

Photos are only cropped and scaled. Their colours and content are never changed.

## Rhythm

Use one of:

- `{"bpm": 120}`: tempo between 88 and 152.
- `{"durationSec": 22}`: target length between 15 and 30 seconds.
- `{"cues": [0, 2.4, 5.2, 8.6, 12.0, 15.4, 18.6]}`: start time of every shot in order (hook, product reveal, each selling point, price if present, end card) followed by the end time. Use this to follow a recorded voice-over; each shot must last at least 1.5 seconds.
