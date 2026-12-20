# Brief format

The brief is one UTF-8 JSON object, at most 120 KB. Text lengths are counted in layout units: a Chinese, Japanese or Korean character counts as 2, any other character as 1. A text over its limit stops the run with the field name, its length and the limit.

Dates are written `YYYY-MM-DD`. Amounts are plain numbers or strings such as `"1200.50"`; strings are safer for money because every digit is kept as written.

## Top level

| Field | Required | Notes |
|---|---|---|
| `lang` | no | `en`, `zh`, `ja` or `ko`. `--lang` wins over it. |
| `mood` | no | `dusk`, `aurora` or `ember`. `--mood` wins over it. |
| `proposal` | yes | See below. |
| `studio`, `client` | yes | Sender and receiver. |
| `summary`, `problem`, `solution`, `scope`, `milestones`, `pricing`, `nextSteps`, `closing` | yes | One object per slide group. |
| `confirmations` | yes | The three confirmations. |

## proposal, studio, client

| Field | Limit | Notes |
|---|---|---|
| `proposal.title` | 64 | Required. Cover title. |
| `proposal.subtitle` | 150 | |
| `proposal.reference` | 24 | Shown on the cover, in the footer and in the quote sheet. |
| `proposal.date`, `proposal.validUntil` | date | Required. `validUntil` cannot be earlier than `date`. |
| `proposal.note` | 60 | Small line on the cover, for example "Sample data". |
| `studio.name`, `studio.contact` | 36 | Required. |
| `studio.role`, `studio.tagline`, `studio.email`, `studio.phone`, `studio.website` | 44, 70, 50, 30, 44 | Shown on the cover and the closing slide. Web and mail addresses stay plain text. |
| `client.name` | 36 | Required. |
| `client.contact`, `client.role` | 36, 44 | |
| `client.logo` | path | Optional PNG or JPEG, at most 4 MB, inside the brief's folder or the workspace. Used only when `confirmations.clientLogoAuthorized` is `true`. The file stays on this computer. |

## summary, problem, solution

| Field | Limit | Notes |
|---|---|---|
| `summary.headline` | 80 | Required. |
| `summary.body` | 330 | Required. |
| `problem.headline` | 80 | Required. |
| `problem.points[]` | 2-3 | Each `{title (48), body (150)}`. |
| `problem.evidence[]` | 0-3 | Each `{value (9), label (64), source (70)}`. `source` is required for every figure. |
| `solution.headline` | 80 | Required. |
| `solution.summary` | 190 | |
| `solution.pillars[]` | 2-4 | Each `{title (40), body (170)}`. |
| `solution.outcomes[]` | 0-3 | Strings, 60 each. Write them as targets, not promises. |

## scope, milestones, nextSteps, closing

| Field | Limit | Notes |
|---|---|---|
| `scope.headline` | 80 | Required. |
| `scope.included[]` | 2-6 | Each `{title (52), detail (84)}` or a plain string. |
| `scope.excluded[]` | 1-5 | Strings, 84 each. At least one: a proposal says what it leaves out. |
| `scope.assumptions[]` | 0-3 | Strings, 110 each. |
| `milestones.headline` | 80 | Required. |
| `milestones.items[]` | 2-6 | Each `{name (34), deliverable (86), start, end}`. `end` not before `start`; starts in order; the first start not before the proposal date. |
| `nextSteps.headline` | 80 | Required. |
| `nextSteps.steps[]` | 2-4 | Each `{title (46), detail (110), owner (30), due}`. Due dates in order. |
| `closing.headline` | 56 | Required. |
| `closing.message` | 170 | |

## pricing

| Field | Notes |
|---|---|
| `pricing.headline` | Required, 80. Title of the investment slide. |
| `pricing.currency` | Required. One of USD, EUR, GBP, CNY, JPY, KRW, HKD, SGD, AUD, CAD, TWD, CHF. |
| `pricing.items[]` | 1-24 rows. Each `{name (64), detail (90), qty, unit (16), unitPrice, amount}`. `qty` above 0, up to 4 decimals. `unitPrice` with at most the currency's decimals (2, or 0 for JPY and KRW). `amount` is optional; when given it must equal `qty x unitPrice`. |
| `pricing.discount` | Optional. `{label (40), percent}` or `{label, amount}`. Percent 0-100; an amount cannot exceed the subtotal. |
| `pricing.tax` | Optional. `{label (30), ratePercent}`. Tax is computed on the amount after discount. Without it the deck states that tax is not included. |
| `pricing.stated` | `{total}` is required; `subtotal`, `discount` and `tax` are optional. Each stated figure must equal the computed one. This is how the Skill knows the total on the slide is the total the sender means. |
| `pricing.payment[]` | Optional, up to 5. Each `{label (44), when (60), percent}`. Percentages must add up to 100. |
| `pricing.terms[]` | Optional, up to 5 strings, 120 each. |

Rounding: half-up to the currency's decimal places, applied to each line amount, to the discount and to the tax.

## confirmations

| Field | Meaning |
|---|---|
| `pricesAndScopeConfirmed` | Must be `true`: the sender has confirmed every price and scope item. |
| `clientLogoAuthorized` | Must be `true` when `client.logo` is given: the client agreed to the use of their logo. |
| `commitmentsApproved` | Set to `true` only if the sender really offers a guarantee that appears in the text. |

## Messages

A stopped run prints one line per problem: `[CODE] field: message`. Codes: `FIELD_REQUIRED`, `FIELD_TYPE`, `TEXT_TOO_LONG`, `LIST_SIZE`, `DATE_INVALID`, `DATE_ORDER`, `CURRENCY_INVALID`, `NUMBER_INVALID`, `PRICE_MISMATCH`, `TOTAL_MISMATCH`, `DISCOUNT_INVALID`, `TAX_INVALID`, `PAYMENT_SPLIT`, `CONFIRM_REQUIRED`, `LOGO_NOT_AUTHORIZED`, `PROMISE_WORDING`, `SOURCE_MISSING`, `JOB_TOO_LARGE`.
