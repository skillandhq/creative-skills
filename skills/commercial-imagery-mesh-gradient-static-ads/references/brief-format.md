# Campaign Brief Format (`brief.json`)

The formal entry script reads one UTF-8 JSON brief locally offline after `--check-env` passes.

## Top-level schema

| Field | Type | Required | Notes |
|---|---|---|---|
| `campaign_slug` | string | no | Lowercase filename prefix (defaults to slugified `product_name`) |
| `brand_name` | string | yes | Displayed in the brand pill |
| `product_name` | string | yes | Used for alt text, keep-together wrapping and audit headers |
| `product_image` | string | yes | Relative (to `brief.json`) or absolute path to `.svg`, `.png`, `.jpg`, `.jpeg` or `.webp` |
| `palette` | string | no | `aurora-violet` (default), `sunset-coral`, or `mint-cobalt` |
| `brand_accent` | string | no | Optional `#RRGGBB` hex. Applied to CTA pill and primary aura orb only when WCAG contrast passes (`>= 3.2:1` on canvas audit tone and `>= 4.5:1` for CTA label); otherwise falls back cleanly to palette default and logs the decision |
| `grain` | boolean | no | Default `true` (subtle SVG fractal film grain prevents 8-bit gradient banding) |
| `rights` | object | yes | Must include `product_image: "owned"` or `"licensed"`. If `has_portrait: true`, requires `portrait_release: "confirmed"` |
| `copy` | object | yes | Map of language keys (`en`, `zh`, `ja`, `ko`) requested via `--langs` |

## Language entry (`copy.<lang>`)

| Field | Type | Required | Notes |
|---|---|---|---|
| `headline` | string | yes | Single crisp core selling point |
| `short_headline` | string | recommended | Short version for `300x250` and `728x90` (`<= 28` EN, `<= 12` ZH, `<= 14` JA/KO); auto-drafted and flagged in `copy.md` if omitted |
| `subhead` | string | no | One concise supporting sentence |
| `kicker` | string | no | Short category/release pill |
| `cta` | string | no | Action pill label (`<= 4` words EN, `<= 6` chars ZH, `<= 8` chars JA/KO) |
| `specs` | string[] | no | Up to 3 short feature chips (extras trimmed with warning) |
| `landing_domain` | string | no | Clean display domain (e.g. `skilland.app`) |
| `price` | object | no | Optional verified offer pricing: `{ "currency": "USD", "regular": 49, "sale": 39, "label": "Launch Offer", "offer_terms": "Valid Dec 1–15, 2026 UTC" }` |
| `confirmed_claims` | array | no | List of `{ "term": "...", "source": "dated verifiable source" }` for any legitimately substantiated claim |

See `assets/examples/brief.example.json` for a complete four-language working example.
