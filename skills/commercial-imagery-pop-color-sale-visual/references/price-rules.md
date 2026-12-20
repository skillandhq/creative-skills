# Price, Reference-Price & Ad-Wording Rules

Every calculation runs in `scripts/pricing.py` using `Decimal` arithmetic and `scripts/sk_numbers.py` (`Ledger` and `trace`).

## 1. Calculation invariants

- **Exact decimals:** All prices are parsed with `sk_numbers.parse_amount` (rejects wrong currency marks, negatives and > 2 decimals) and rounded according to `rounding.mode` (`half_up`, `down`, `up`) and `rounding.unit` (`0.01`, `0.1`, `1`).
- **No overstated discounts:** English percentage badges are rounded **down** (`floor((regular - sale) / regular * 100)`). Chinese 折 badges are rounded **up** to 0.1 折 (`ceil(sale / regular * 100) / 10`).
- **Contradiction guard:** If the brief supplies `stated_sale_price`, `stated_saving`, or `stated_example_total`, `Ledger.check()` compares it against the computed figure and stops with both values and the exact difference if they disagree.
- **Stacking clarity:** If both `spend_save` and `coupons` are present, `stacking.coupon_with_spend_save` must be explicitly `true` or `false`; omitting it blocks rendering.
- **Post-render readback & trace:** After headless rendering, every `[data-price]` value in the rendered DOM is read back and matched against `campaign.json`, and all visible poster copy is passed through `sk_numbers.trace()` to confirm zero untraced numbers.

## 2. Struck-through reference prices

- A struck-through regular price and discount badge appear **only** when `regular_price_verified` is `true` and `price_basis` states a real prior selling price.
- Requesting `show_struck_price: true` without verification and basis stops the run.
- Unverified items without `show_struck_price: true` show only their current offer price (no struck price, no discount badge) and add a note in `offer-check.md`.
- **EU market:** Verified struck prices must use `price_basis_type: "lowest_30_days"`.
- **CN market:** Verified `prior_price` entries attach a reminder to confirm the price does not exceed the lowest transaction price of the prior 7 days unless explained in detail.

## 3. Wording, efficacy & trademark checks (`assets/wording.json`)

The script blocks rendering before drawing if copy contains:
- Absolute claims in English or Chinese (e.g. `lowest price ever`, `best price anywhere`, `#1`, `unbeatable`, `100% guaranteed`, `全网最低`, `史上最低`, `最低价`, `第一`, `唯一`, `顶级`, `极致`, `最终解释权`).
- Unsubstantiated efficacy or competitor comparison claims (e.g. `guaranteed results`, `clinically proven`, `outperforms all`, `根治`, `特效`, `吊打同行`, `碾压竞品`).
- Unconfirmed scarcity phrases (`only N left`, `limited stock`, `仅剩`, `限量`, `售完即止`) unless `stock_confirmed: true`.
- Unconditional `free` without a qualifying condition nearby.
- Trademark-risk phrases (`Double 11`, `Double Eleven`, `双十一`, `双11`, `Double 12`, `双十二`): replace with `11·11` or `12·12`.

These checks are a practical drafting aid, not legal advice; the store remains responsible for genuine offers and local compliance.
