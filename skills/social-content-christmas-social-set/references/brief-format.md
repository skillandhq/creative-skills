# Brief format

The brief is one JSON object. Write its text in the language you pass to `--lang`. Lengths are counted in units: a Chinese, Japanese or Korean character counts 2, any other character 1.

## Top level

| Field | Required | Notes |
|---|---|---|
| `brand.name` | yes | up to 40 units |
| `brand.tagline` | no | up to 60 units; shown on greeting images when it fits |
| `brand.handle` | no | up to 32 units, for example `@yourshop` |
| `year` | yes | four-digit number. Every date must fall between November of this year and January of the next |
| `greeting_style` | no | `christmas` (default) or `neutral`; `--greeting-style` overrides it |
| `time_format` | no | `12h` or `24h`; English defaults to `12h`, other languages to `24h` |
| `hashtags` | no | up to 8, without `#` |
| `assets.logo` | no | path to a logo inside the workspace or next to the brief; `--logo` overrides it |
| `rights.licensed_terms` | no | third-party names you hold a licence for |
| `confirm.facts_checked` | yes | set to `true` after checking dates, times and prices against your own records |

## `campaign`

| Field | Required | Notes |
|---|---|---|
| `type` | yes | `preorder`, `hours` or `offer` |
| `headline` | yes | up to 56 units |
| `subline` | no | up to 120 units; dropped on canvases where it does not fit |
| `list_title` | no | up to 36 units; a standard title is used when empty |
| `currency` | no | `USD` (default), `EUR`, `GBP`, `CAD`, `AUD`, `SGD`, `HKD`, `CNY`, `TWD`, `JPY`, `KRW` |
| `items[]` | `preorder` | up to 4: `name` (44 units), `note` (64), `price`, optional `was_price` and `percent_off` |
| `dates.order_by` | `preorder` | `YYYY-MM-DD` |
| `dates.order_open`, `dates.pickup_from`, `dates.pickup_to` | no | `YYYY-MM-DD` |
| `dates.valid_from`, `dates.valid_to` | `valid_to` for `offer` | `YYYY-MM-DD` |
| `stated_weekdays` | no | for example `{"order_by": "Sunday"}`; checked against the calendar |
| `hours[]` | `hours` | up to 5: `date`, optional `date_to`, `open` and `close` as `HH:MM`, or `"closed": true`; optional `label` (28 units) and `weekday` |
| `timezone` | no | up to 16 units, shown with the hours |
| `offer` | `offer` | `percent_off` (1 to 90) or `label` (40 units); optional `code` (16 units); `applies_to_items: true` checks every item's `was_price` against the percentage |
| `cta` | no | up to 76 units |
| `fine_print` | no | up to 150 units |

Prices are positive numbers with at most two decimals (none for `JPY`, `KRW`, `TWD`). Write them as text (`"28.50"`) to keep trailing zeros.

## `greeting`

| Field | Required | Notes |
|---|---|---|
| `headline` | no | up to 40 units; the standard line for the language and style when empty |
| `message` | no | up to 200 units; a standard wish when empty |
| `signoff` | no | up to 64 units; a standard sign-off with the brand name when empty |
| `note` | no | up to 84 units, for example closing days; shown where it fits |

## Example

`assets/brief.example.json` is the brief behind the public samples: a pre-order campaign and a greeting for the fictional Juniper Bakehouse, year 2027.
