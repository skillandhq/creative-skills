# Data integrity rules

The poster is blocked (non-zero exit, nothing written) when a hard check fails. Messages are given in the poster language (`en`, `zh`, `ja`, `ko`) and name the field.

## Hard checks

| Code | When it fires | How to fix |
| --- | --- | --- |
| `TOTAL_MISMATCH` | `stated_total` differs from the exact sum of the items | Correct the source table or the stated total |
| `CHANGE_MISMATCH` | `stated_change_pct` differs from (current - prior) / prior x 100 at the precision written | Correct the figure or remove the stated value |
| `SHARE_MISMATCH` | `stated_pct` differs from value / total x 100 at the precision written | Correct the figure or remove the stated value |
| `PRIOR_INVALID` | A prior-year value is 0 or below | Remove it; no change can be computed |
| `AXIS_NOT_ZERO` | The brief asks for a non-zero axis start or a truncated axis | Remove the setting |
| `NUMBER_NEGATIVE` | A charted value is negative | This poster cannot show negative values |
| `NUMBER_FORMAT` | A value is not a plain number with up to 2 decimals | Write digits, optional commas |
| `MONTH_COUNT` | `monthly.values` does not have 12 entries | Give January to December; use 0 for an empty month |
| `SERIES_EMPTY` | A series adds up to 0 | Nothing to chart |
| `SOURCE_REQUIRED` | `source` or `basis` is missing | State the source and the counting basis |
| `DATE_FORMAT` | A date is not a real `YYYY-MM-DD` date | Fix the date |
| `YEAR_RANGE` | `year` is not a four-digit year from 1990 to 2100 | Fix the year |
| `PERIOD_ORDER`, `PERIOD_OUTSIDE_YEAR` | The period is reversed or leaves the stated year | Fix the period or the year |
| `AS_OF_BEFORE_PERIOD_END` | The data was taken before the period ended | Use a later extract or shorten the period |
| `MILESTONE_OUTSIDE_PERIOD` | A milestone date is outside the period | Fix the date |
| `COUNT_RANGE`, `FIELD_REQUIRED`, `TEXT_TOO_LONG` | A module has too few or too many entries, a required field is empty, or text will not fit | Follow the limits in `references/brief-format.md` |
| `UNSAFE_TEXT` | Text contains markup or a link-like pattern | Use plain text |

## Advisory warnings (the poster is still made)

`RANKING_REORDERED`, `RANKING_TIE`, `MILESTONES_REORDERED`, `SHARE_ROUNDING`, `PARTIAL_PERIOD`, `NO_PRIOR_YEAR`, `FREE_TEXT_NUMBERS` (numbers in free text that match no checked figure), `CLAIM_REVIEW` (superlative or ranking wording) and `DATES_REVIEW` (always present: check the year and seasonal wording before publishing).

## Rounding

- Source figures are never rounded. Thousands separators are added; a series is printed with one common number of decimals.
- Percentages are rounded half-up to 0.1 percentage point from the exact quotient.
- The monthly average is the total divided by 12, rounded half-up to the decimals of the series.
- A computed total drops decimals only when they are all zero.

## Axes

- Monthly columns: linear, from 0 to the smallest 1 / 2 / 2.5 / 5 x 10^k step that covers the largest month in at most five intervals. Every bar carries its exact value.
- Ranking bars: from 0; the longest bar is the largest value.
- Share ring: segment length is value / total of the full circle.

## The data-check table

`data-check.md` and `data-check.csv` list every figure on the poster with its kind (`source`, `computed` or `free text`), the formula or brief field, and a status (`ok`, `computed`, `matches stated`, `check by hand`). Hand this table to whoever signs off the poster.
