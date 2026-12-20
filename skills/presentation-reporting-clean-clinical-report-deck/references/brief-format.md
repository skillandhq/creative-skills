# Brief format

The brief is one UTF-8 JSON object. Text fields are plain text (no markup), at most 420 characters each. Numbers are JSON numbers or numeric strings (`4820`, `"4820"`, `"4,820"`, `"81.4"`); units go in `prefix` and `suffix`, never inside the number. The whole file must stay under 120 KB.

## Top level

| Field | Required | Notes |
|---|---|---|
| `lang` | no | `en` (default), `zh`, `ja`, `ko`. `--lang` overrides it. |
| `mood` | no | `clear-sky` (default), `aqua-mint`, `polar-indigo`. `--mood` overrides it. |
| `aspect` | no | `16:9` (default) or `4:3`. `--aspect` overrides it. |
| `report` | yes | See below. |
| `kpis` | yes | 2 to 8 items. |
| `summary`, `charts`, `highlights`, `issues`, `plan`, `asks`, `facts`, `closing` | no | Each one adds its slide (or supports the checks) when present. |

## report

| Field | Required | Notes |
|---|---|---|
| `organization`, `title`, `period_label` | yes | Shown on the cover, in the footer and in the period chip. |
| `subtitle`, `presenter`, `presenter_role`, `audience`, `data_note`, `kicker` | no | Cover details. Use `data_note` for the data source or a sample-data notice. |
| `previous_label`, `next_label` | no | Names of the comparison period and the next period, for example `Q3 2027` and `Q1 2028`. |
| `period_start`, `period_end`, `report_date` | no | `YYYY-MM-DD`. Start must not be after end. A report date before the period end needs at least one KPI with `basis` set to `forecast` or `estimate`. |

## kpis[]

| Field | Required | Notes |
|---|---|---|
| `label`, `actual` | yes | |
| `target`, `previous`, `next_target` | no | Enable attainment and variance, change against the previous period, and the next-period target strip. |
| `prefix`, `suffix` | no | For example `"$"` and `"K"`, `"%"`, `" min"` (a leading space in the suffix is kept). With suffix `%`, variance and change are shown in percentage points. |
| `direction` | no | `higher_better` (default) or `lower_better`. |
| `basis` | no | `actual` (default), `forecast` or `estimate`; the last two are labelled on the slides. |
| `decimals` | no | 0 to 4. Default: the most decimals used in actual, target and previous. |
| `headline` | no | `true` puts this KPI in the cover lens. Default: the first KPI. |
| `stated_variance`, `stated_attainment_pct`, `stated_change`, `stated_change_pct` | no | Your own figures. Each is compared with the calculated value at the precision you wrote; a difference stops the run. |

Calculated: variance = actual - target; attainment = actual / target (target / actual when lower is better); change = actual - previous; change % = change / |previous|.

## charts[] (0 to 3)

| Field | Required | Notes |
|---|---|---|
| `type` | no | `line`, `column` (default) or `bar`. |
| `title` | yes | Becomes the slide title; write the takeaway. |
| `categories` | yes | 2 to 14 labels. |
| `series` | yes | 1 to 3 items: `name`, `values` (one per category) and optional `total` (checked against the sum). |
| `prefix`, `suffix`, `decimals` | no | Number format of the axis and labels. |
| `aggregate` | no | `sum` (default), `average` or `none`: which reading is shown beside the chart. |
| `unit_note`, `source` | no | Small lines above and below the chart. |
| `insights` | no | Up to 3 sentences beside the chart. |

## summary, highlights, issues, plan, asks, closing

- `summary`: `headline` (required) and `takeaways` (2 to 4 items with `title`, optional `detail`).
- `highlights` (up to 4): `title`, optional `metric`, `metric_label`, `detail`.
- `issues` (up to 4): `title`, `owner`, `action` (required), optional `detail`, `severity` (`high`, `medium`, `low`), `due` (`YYYY-MM-DD`).
- `plan.milestones` (up to 5): `date` (`YYYY-MM-DD`, ascending), `title`, optional `detail`.
- `asks` (up to 4): `title`, optional `detail`.
- `closing`: optional `message`, `contact`, `next_review` (`YYYY-MM-DD`, not before the report date).

## facts[] and number tracing

Numbers in narrative text are checked against the data. A number passes when it equals a KPI or chart value, a series total or average, a calculated variance, attainment, change or gap (also when rounded to 0, 1 or 2 decimals), or a declared fact. Whole numbers up to 12, calendar years and ISO dates are not checked.

Declare any other figure you want to cite:

```json
{"facts": [{"value": "180", "label": "Capital request, $K", "source": "FY2028 capital plan, line 14"}]}
```

`value` and `source` are required; `label` is optional. Declared facts are listed in the audit report.

## Error codes

`BRIEF_NOT_OBJECT`, `MISSING_FIELD`, `INVALID_OPTION`, `INVALID_NUMBER`, `ITEM_COUNT`, `SERIES_LENGTH`, `NUMBER_MISMATCH`, `UNSOURCED_NUMBER`, `FACT_NO_SOURCE`, `DATE_INVALID`, `DATE_ORDER`, `REPORT_BEFORE_PERIOD_END`, `TEXT_TOO_LONG`, `UNSAFE_TEXT`. Each message names the field and is written in the deck language.
