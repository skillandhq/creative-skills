# Guards and what to do about them

These checks run before anything is rendered. A refused plan writes no files. They are a self-check that keeps obvious problems out of the film, not legal advice; advertising and marketplace rules differ by country and platform and change over time.

## Picture matches the product

| Code | Meaning | Fix |
|---|---|---|
| `PRODUCT_PHOTO_REQUIRED` | No photo was supplied. | Add at least one real photo of the item. |
| `PHOTO_AUTHENTICITY_UNCONFIRMED` | `photosShowActualProduct` is not `true`. | Ask the user to confirm, then set it. |
| `PHOTO_TOO_SMALL`, `PHOTO_ID`, `PHOTO_KIND`, `PHOTO_UNKNOWN`, `PHOTO_COUNT` | A photo entry is unusable. | Follow the message. |

Images marked `kind: "render"` carry an on-screen label in the language of the film. Photos are never recoloured or redrawn.

## Advertising wording

| Code | Meaning | Fix |
|---|---|---|
| `ABSOLUTE_CLAIM` | Absolute or superlative wording such as best, No. 1, the only, guaranteed, 最佳, 第一, 顶级, 最高, 業界初, 최고, 유일. | Replace it with a specific statement the seller can prove. |
| `EFFICACY_CLAIM` | Medical or efficacy wording such as cures, treats, 治疗, 疗效, 治療, 치료. | Remove it. |
| `CLAIM_BASIS_REQUIRED` | A figure, a 100% statement or a comparison has no `basis`. | Add the test condition or source; it is printed in the same shot. |

The wording lists cover English, Chinese, Japanese and Korean and are applied to every on-screen line and voice line whatever the film language.

## Price

| Code | Meaning |
|---|---|
| `PRICE_FORMAT` | Amounts must be plain numbers with at most two decimals. |
| `ORIGINAL_NOT_HIGHER` | The struck-through price is not higher than the selling price. |
| `PRICE_MISMATCH` | `save` or `percentOff` differs from the calculated value. |
| `STRIKE_PRICE_BASIS_REQUIRED` | A struck-through price has no `originalBasis`. |
| `DATE_INVALID`, `DATE_ORDER` | A date is not a real day, or the end comes before the start. |
| `CURRENCY_UNSUPPORTED` | Use USD, CNY, JPY, KRW, EUR or GBP. |

Amounts are shown exactly as typed. Savings are computed with decimal arithmetic; percentages are rounded half up.

## Audio

| Code | Meaning |
|---|---|
| `AUDIO_LICENCE_UNCONFIRMED` | An audio file was given without the licence confirmation. |

The film is silent by default. Only the user's own recordings or audio with a commercial licence may be added.

## Time, tempo and comfort

| Code | Meaning |
|---|---|
| `DURATION_OUT_OF_RANGE` | The film must run 15 to 30 seconds. |
| `BPM_OUT_OF_RANGE` | Tempo must stay between 88 and 152 bpm. |
| `CUES_INVALID`, `CUT_TOO_FAST` | Cue marks are missing, not rising, or leave a shot under 1.5 seconds. |
| `HIT_TIMES_INVALID` | `hitTimes` needs one rising value per headline part. |
| `FLASH_RATE` | More than three full-frame changes in one second. |
| `RHYTHM_CONFLICT` | Both `bpm` and `durationSec` were given. |

## Text and layout

| Code | Meaning |
|---|---|
| `TEXT_TOO_LONG`, `LAYOUT_OVERFLOW` | A line cannot be set at the minimum size inside the safe box. Shorten it or split it with a vertical bar. |
| `TEXT_UNSAFE_PATTERN` | The text contains markup-like characters. Use plain words. |
| `STAT_FORMAT` | A figure is at most eight characters, for example `40`, `-42`, `4.8`. |

Notes that do not stop the run: `READING_FAST` (a shot has more copy than its length comfortably allows) and `ACCENT_CALIBRATED` (the brand accent was adjusted for contrast).

After rendering, a local layout audit measures every text block in the browser with the fonts actually found. If a block leaves the canvas or the safe box the run stops and nothing is delivered.

## Before posting

- Check the platform's current video specification (length, ratio, file size) before upload.
- Label generated or synthetic content where the platform or local rules require it.
- The user publishes by hand; this skill never posts, schedules or sends anything.
