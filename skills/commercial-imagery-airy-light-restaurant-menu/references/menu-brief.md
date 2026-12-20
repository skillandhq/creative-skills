# Menu Brief JSON Schema (`menu.json`)

Write the normalized restaurant menu brief to a UTF-8 JSON file (see `assets/brief.example.json` for a complete bilingual sample).

## Top-Level Fields

| Field | Type | Required | Description |
|---|---|---|---|
| `restaurant_name` | string | Yes | Primary venue name. Add optional localized pairs: `restaurant_name_zh`, `restaurant_name_ja`, `restaurant_name_ko`, `restaurant_name_en`. |
| `menu_title` | string | Recommended | Menu heading (e.g. `"Early Autumn Seasonal Menu"`). Optional localized variants (`menu_title_zh`, `menu_title_ja`, `menu_title_ko`). |
| `subtitle` | string | No | Short culinary positioning line beneath the menu title. |
| `season_tag` | string | No | Kicker above the venue name (e.g. `"EARLY AUTUMN · 初秋"`). |
| `vertical_tag` | string | No | Short text for the vertical column accent rail (`writing-mode: vertical-rl` in `zh`/`ja`). |
| `market` | string | Recommended | Market code (`US`, `CN`, `JP`, `KR`, `EU`, `UK`, `HK`, `TW`, `SG`). Drives default currency and allergen formatting. |
| `currency` | string | Recommended | `USD`, `CNY`, `JPY`, `KRW`, `EUR`, `GBP`, `HKD`, `TWD`, or `SGD`. |
| `require_allergens` | boolean | No | When `true`, hard-blocks (exit 2) if any dish omits an explicit `allergens` array (same enforcement as `--strict-allergens`). |
| `service_note`, `hours`, `address` | string | No | Compact footer service line, opening hours, and venue address. |
| `sample_note` | string | No | Optional small footnote tag (e.g. `"Fictional sample menu"`). |
| `categories` | array | Yes | One or more section objects (`name`, optional `name_zh`/`name_ja`/`name_ko`/`name_en`, and `items[]`). |
| `combos` | array | No | Optional set menus (`name`, `includes[]`, `regular_total`, `price`, `note`). Verified mathematically against matched dish prices. |

## Dish Item Fields (`categories[].items[]`)

| Field | Type | Required | Description |
|---|---|---|---|
| `name` | string | Yes | Dish name; supports localized subtitle pairs (`name_ja`, `name_zh`, `name_ko`, `name_en`). |
| `price` | string \| number | Yes (unless `sizes`) | Non-negative confirmed price (e.g. `"18.00"` or `128`). Ambiguous strings (`MP`, `时价`, `時価`, `싯가`) are hard-blocked. |
| `sizes` | array | No | Multi-option pricing array: `[{"label": "Cup", "price": 9}, {"label": "Pot", "price": 16}]`. |
| `portion` | string | No | Serving size (e.g. `"150 g"`, `"6 slices"`, `"2 bowls"`). |
| `spice` | integer | No | `0` (none), `1` (mild), `2` (medium), `3` (spicy). |
| `allergens` | array of strings | Recommended | Confirmed allergen keys (`[]` if none). Never guessed when omitted. |
| `tags` | array of strings | No | Optional pills from `signature`, `seasonal`, `new`, `vegetarian`, `vegan`. |
| `note` | string | No | Concise factual description of ingredients, origin, and preparation. |

## Local Images (Optional)

Pass `--dish-photo <path>` and/or `--logo <path>` on the command line (or `dish_photo` / `logo` relative paths inside the workspace). Both files must reside inside the active workspace or brief directory (`is_relative_to` boundary enforced); they are never transmitted to the network and are bound locally into `data-asset-id` slots.
