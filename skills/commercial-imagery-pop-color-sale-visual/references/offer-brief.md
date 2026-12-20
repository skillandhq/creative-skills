# Offer Brief Schema (`offer.json`)

Write the confirmed sale details to a UTF-8 JSON file in the buyer's workspace (see `assets/brief.example.json` for a complete sample).

## Required fields

| Field | Type | Notes |
|---|---|---|
| `store_name` | string (≤ 48 chars) | Shop or brand name shown in the top flash pill. |
| `event_name` | string (≤ 60 chars) | Sale title in the hero color-block headline box. Use `11·11` / `12·12` instead of `Double 11` / `双十一`. |
| `market` | `"US" \| "UK" \| "EU" \| "CN"` | Controls date format, 12/24h clock and reference-price rules. |
| `currency` | `"USD" \| "GBP" \| "EUR" \| "CNY"` | Must match `market`. |
| `start` | `YYYY-MM-DDTHH:MM` | Local start date and time. |
| `end` | `YYYY-MM-DDTHH:MM` | Local end date and time; must be after `start` and not in the past. |
| `utc_offset` | `±HH:MM` | Time zone offset, e.g. `-05:00` or `+08:00`. |
| `items` | array (1–8 items) | Products in the sale; posters highlight the hero deal plus up to 3 featured items. |

## Optional campaign fields

- `tagline` (≤ 80 chars): one-line subtitle under the headline (omitted on 1:1 to keep prices prominent).
- `cta` (≤ 56 chars): action line on the bottom pop pill (defaults to contact or store availability).
- `brand_accent`: optional 6-digit hex color (e.g. `#0F52BA`) to override the palette's `primary` block when WCAG contrast against `#FFFFFF` or `#111318` is ≥ 4.5:1.
- `timezone_label` (≤ 10 chars): short label such as `ET`, `PT`, `GMT`, `CET`, `北京时间`.
- `audience`: `"all"` (default) or `"members"`.
- `rounding`: `{"mode": "half_up"|"down"|"up", "unit": "0.01"|"0.1"|"1"}`.
- `hero_item`: item `id` to feature in the oversized pop price tag (defaults to highest verified discount).
- `spend_save`: list of `{"threshold", "amount", "mode": "once"|"every", "cap"?, "basis": "discounted"|"regular"}`.
- `coupons`: list of `{"code", "threshold", "amount" | "percent", "scope"?, "member_only"?}`.
- `stacking`: `{"coupon_with_spend_save": true | false}` — required whenever both `spend_save` and `coupons` are present.
- `excluded`: list of short strings (e.g. `["Gift cards", "Open-box units"]`).
- `refund_policy`, `contact`: strings included in `rules-<lang>.md`.
- `stock_confirmed`: set `true` only if the user confirmed real stock counts before using scarcity wording.
- `worked_example`: list of `{"item": "<id>", "qty": 1}` to override the default cart in `rules-<lang>.md`.
- `stated_example_total`: optional cross-check against the computed best cart total; mismatches stop the run.

## Item fields

| Field | Required | Notes |
|---|---|---|
| `id` | No | Unique short ID (defaults to `item1`, `item2`, ...). |
| `name` | Yes (≤ 56 chars) | Product name. |
| `regular_price` | Yes (unless `fixed_price`) | Non-negative decimal string or number (max 2 decimal places). |
| `regular_price_verified` | For struck prices | Must be `true` with a real `price_basis` to show a struck price and discount badge. |
| `show_struck_price` | No | If `true` without `regular_price_verified: true` and `price_basis`, the run stops. |
| `price_basis` | If verified | Where and when the regular price was charged. |
| `price_basis_type` | No | `"prior_price"` (default), `"msrp"`, `"lowest_30_days"` (required in EU), or `"lowest_7_days"`. |
| `offer` | Yes | `{"type": "percent"|"zhe"|"amount_off"|"fixed_price"|"bogo"|"second_half"|"none", "value"?: ...}`. |
| `limit_per_customer` | No | Whole number ≥ 1. |
| `member_only` | No | `true` to mark item as members-only. |
| `stated_sale_price` / `stated_saving` | No | Optional user-stated numbers checked by `sk_numbers.Ledger.check()`; mismatches stop the run. |
