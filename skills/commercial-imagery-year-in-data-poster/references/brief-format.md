# Brief format

The brief is one JSON object. Numbers may be JSON numbers or strings with thousands commas (`"1,964,000"`), with up to 2 decimals. Dates are `YYYY-MM-DD`. Text is plain text; markup and link-like patterns are refused.

| Field | Required | Notes |
| --- | --- | --- |
| `year` | yes | Four-digit year, 1990 to 2100. Printed as the large outlined year. |
| `org.name` | yes | Up to 40 width units (a CJK character counts 2). |
| `org.tagline` | no | Up to 64 units; shown in the top strip. |
| `org.logo` | no | Path to a logo file next to the brief or inside the workspace. `--logo` overrides it. |
| `title` | no | Up to 40 units. Default: "The year in data" in the chosen language. |
| `subtitle` | no | Up to 150 units. |
| `period.start`, `period.end` | no | Default 1 January to 31 December of `year`. Must sit inside `year`. |
| `as_of` | yes | Date the data was taken. Cannot be earlier than `period.end`. |
| `source` | yes | Where the figures come from. Up to 150 units. |
| `basis` | yes | How they were counted (what is included and excluded). Up to 180 units. |
| `demo_data` | no | `true` prints a demo-data label. |
| `closing` | no | Closing line, up to 76 units. A neutral default exists in each language. |

## `monthly` (headline figure and column chart)

| Field | Required | Notes |
| --- | --- | --- |
| `label` | yes | What the series measures, up to 44 units. |
| `unit`, `prefix` | no | For example `"km"` or `"$"`. Unit up to 8 units, prefix up to 3. |
| `values` | yes | Exactly 12 non-negative numbers, January to December. |
| `stated_total` | no | If given it must equal the sum of `values` exactly. |
| `prior_total` | no | Last year's total. Enables the year-on-year block. Must be above 0. |
| `stated_change_pct` | no | If given it must equal the recomputed change at the precision you wrote. |

The headline figure on the poster is the sum of `values`. `axis_min`, `axis_start`, `baseline` (non-zero) and `truncate_axis: true` are refused.

## `stats` (2 to 4)

Each entry: `label` (up to 30 units), `value`, optional `unit`, `prefix`, `note` (up to 40 units), `prior` and `stated_change_pct`. On the 3:4 and 16:9 formats a note is hidden when the stat also shows a change.

## `breakdown` (share ring)

`title`, optional `unit`, optional `stated_total`, and `items` (2 to 6), each with `label` (up to 26 units), `value` and optional `stated_pct`. Shares are value / total, rounded half-up to 0.1. If the rounded shares do not add up to 100.0 a rounding note is printed; figures are not adjusted.

## `ranking` (bars)

`title`, optional `unit`, and `items` (3 to 5), each with `label` (up to 34 units), `value`, optional `note` (up to 30 units). Entries are sorted by value; ties share a rank. Bar length is value / largest value, from 0.

## `milestones` (3 to 5)

Each entry: `date` inside the period and `text` (up to 76 units). Sorted by date. On the A3 and 16:9 formats each milestone is a dot on a twelve-month ruler; the long image lists them; the 3:4 format leaves them out.

## Example

```json
{
  "year": 2027,
  "org": {"name": "Northside Riders", "tagline": "Community cycling club"},
  "as_of": "2028-01-08",
  "source": "Club ride log: sign-in sheets matched with the GPS export.",
  "basis": "Club rides only; solo rides are not counted.",
  "monthly": {"label": "Kilometres ridden together", "unit": "km",
              "values": [6480, 7150, 11920, 15340, 19870, 22410, 24960, 23180, 18650, 13270, 8940, 6230],
              "stated_total": 178400, "prior_total": 152800}
}
```

The full version with stats, breakdown, ranking and milestones is `assets/brief.example.json`.
