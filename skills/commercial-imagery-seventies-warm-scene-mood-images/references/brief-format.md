# Brief format

The brief is one JSON object. Paths are relative to the brief file and must stay inside the workspace.

| Field | Required | Meaning |
|---|---|---|
| `brand.name` | yes | Printed exactly as written, up to about 14 Latin capitals. Letter case is not changed. |
| `product.name` | yes | Used in the report and as the image description. |
| `product.image` | yes | PNG, JPG or WebP of the real item. Short side 500 px or more. A transparent cut-out stands in the scene; a photo with a background becomes a framed print. |
| `product.matches_real_item_confirmed` | yes | Must be `true`: the photo shows the item as sold, with its real shape, colour and trademark. |
| `audience` | no | One line about who the images are for. Used when `--mood auto` picks a palette, and recorded in the report. |
| `copy.headline`, `copy.tagline` | yes unless `--copy off` | One headline and tagline for every scene. |
| `copy.lines` | no | List of `{ "headline", "tagline" }`, one per scene in order; cycles if shorter than the scene list. Replaces `copy.headline`. |
| `copy.badge` | no | Short pill label, for example "New for autumn". |
| `footnote` | no | Small line in the corner, for example "Demo data". |
| `usage` | no | `secondary` (default) or `main`. |
| `mood`, `scenes`, `ratios` | no | Same values as the command-line options; the command line wins. |
| `backdrop.image` | no | Optional picture for the scene window. |
| `backdrop.ai_generated` | with backdrop | `true` or `false`. |
| `backdrop.contains_real_person` | with backdrop | Must be `false`. |
| `backdrop.rights_confirmed` | with backdrop | Must be `true`. |
| `scene_notes` | no | Free notes. Checked by the guards; requests to add people or alter the product stop the run. |

## Product photo

This skill does not remove backgrounds. It places the file as supplied, so prepare the photo first.

- **To stand the product in the scene**, supply a PNG or WebP with a transparent background, cut out in an editor or a background remover beforehand. The edge of the cut-out is shown exactly as it is: a leftover fringe of the old backdrop, a jagged outline or an unopened gap (for example inside a mug handle) will be visible against the coloured wall. Check the edge on a dark and a bright colour before running.
- Leave the cast shadow out of the cut-out. A soft contact shadow is drawn under it.
- Crop the cut-out close to the product. The 500 px minimum applies to the file after cropping, and the product is never enlarged beyond its own pixels.
- **A photo with a background** (JPG, or PNG without transparency) is shown whole, as a print in a cream frame. Crop it so the product fills most of the picture; empty backdrop around the product stays in the print and makes the product look small. A plain, evenly lit backdrop works best.

## Length guide

- Headline: up to about 30 Latin letters or 14 full-width characters per line, two lines (three on 16:9). Use `\n` for a manual break.
- Tagline: one sentence, up to about 80 Latin letters or 40 full-width characters.
- Badge: up to about 24 Latin letters or 12 full-width characters.

Text that cannot stay legible is stopped with `COPY_TOO_LONG` instead of being shrunk without limit.

## Booleans

`matches_real_item_confirmed`, `ai_generated`, `contains_real_person` and `rights_confirmed` must be JSON `true` or `false`, not strings.
