# Guards

Guards run before anything is rendered. A stopped run writes no images. Codes appear in the console and, for notes, in the audit report.

## Stops

| Code | When |
|---|---|
| `PRODUCT_IMAGE_REQUIRED` | No readable product photo. |
| `PRODUCT_RESOLUTION_LOW` | Short side under 500 px. The photo is never upscaled. |
| `PRODUCT_MATCH_UNCONFIRMED` | `product.matches_real_item_confirmed` is not `true`. |
| `PRODUCT_ALTERATION_FORBIDDEN` | The brief asks to recolour, stretch, slim or retouch the product. |
| `AI_FLAG_REQUIRED`, `PEOPLE_FLAG_REQUIRED`, `BACKDROP_RIGHTS_UNCONFIRMED` | A backdrop is supplied without its three declarations. |
| `AI_SCENE_MAIN_IMAGE` | An AI-generated backdrop with `usage: main`. |
| `NO_REAL_PEOPLE` | A request for people, faces or models, or a backdrop that shows a person. |
| `NO_COMPARISON` | Before/after or versus wording, or a comparison against a rival, another brand or the product category (Chinese: "比同类更…", "比 XX 品牌更…"). Everyday wording such as "比昨天更暖一点" is not stopped. |
| `PSEUDO_TEXT` | Placeholder or garbled text. |
| `ABSOLUTE_CLAIM` | Absolute wording such as "best" or "No. 1" in strict mode. |
| `UNSAFE_TEXT` | Markup, links or control characters in a text field. |
| `COPY_TOO_LONG` | Text that cannot stay legible on a requested canvas. |
| `BOOLEAN_REQUIRED` | A confirmation given as a string instead of `true` or `false`. |
| `INVALID_OPTION` | Unknown mood, scene, ratio or other option. |
| `JOB_TOO_LARGE` | More than 16 images in one job. |
| `MANUAL_ONLY` | A request to upload or post automatically. |

## Notes (the run continues)

| Code | Meaning |
|---|---|
| `AI_LABEL_REQUIRED` | An AI label was printed on each image; also apply the platform's own AI-content tag. |
| `MAIN_IMAGE_RULES` | `usage: main` was requested; check the marketplace rule for first images. |
| `PRODUCT_NOT_CUTOUT` | The photo has a background and is shown as a framed print. |
| `ABSOLUTE_CLAIM` | Reported instead of stopped when `--compliance-mode warn` is used. |

## Checks after rendering

- Browser layout audit: text inside the canvas, no text over the product or over other text, text at 22 px or more, product box proportions equal to the photo, no upscaling, no filter, opacity or blend on the product.
- File audit: exact pixel size of every image.
- Colour fidelity probe: up to 49 patches of the product area in each image are compared with the supplied photo. A mean difference above 5 levels (of 255) stops the run. The measured values are written to `audit-report.json`.

The word lists cover common English, Chinese, Japanese and Korean phrasings. They are an aid, not legal advice; advertising and AI-labelling rules differ by platform and country, so the user makes the final check.
