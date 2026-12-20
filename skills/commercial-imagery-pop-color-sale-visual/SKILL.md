---
name: commercial-imagery-pop-color-sale-visual
description: "撞色快闪促销主视觉：多比例社媒海报、16:9横幅、A4/A3打印PDF与规则文案，价格折扣合规逐项核对。Pop Color Block sale key visual: social posters, 16:9 banner, A4/A3 print PDFs & verified rules."
license: Apache-2.0
compatibility: "Python 3.9+ and an installed Google Chrome, Microsoft Edge or Chromium (used headless). Free SIL OFL fonts listed in references/fonts.md must be installed or passed via --fonts-dir. Windows, macOS or Linux."
metadata:
  pack: commercial-imagery
  version: "0.9.0"
  author: Skilland
---

# Pop Color Block Sale Key Visual

Turns a confirmed sale offer (store, event theme, dates with time zone, items, regular prices, discounts, spend-and-save rules or coupon codes) into a complete **Pop Color Block** promotional key-visual suite: a 16:9 e-commerce banner, three social posters (3:4, 9:16, 1:1), print-ready A4 and A3 PDF posters with 3 mm bleed and four-corner trim marks (plus PNG proofs), and matching sale rules with a full number-verification report. Every price, discount, threshold and worked cart total is computed in exact `Decimal` arithmetic (`sk_numbers.py`), verified before drawing, and read back from the rendered DOM alongside WCAG 2.1 contrast and layout audits.

All high-saturation color blocks, angled flash splits, `-45deg` hazard stripes, crisp ink borders, hard offset shadows and oversized tabular price tags are drawn locally in HTML/CSS/SVG inside a headless browser—no image generation model and no stock graphics required.

## When to use

- Use: "Make a Pop Color Block sale key visual set for our 11·11 Flash Sound Sale: speaker $80 at 30% off (verified prior price), headphones $149 with $30 off, spend $150 save $25, ends Nov 11 11:59 PM ET", "做一套撞色快闪风的 11·11 促销主视觉（16:9 横幅、3:4/9:16/1:1 和 A4/A3 打印 PDF），便携音箱原价 ¥599 打 7 折，每满 300 减 40".
- Not for: multi-style full campaign kits with daily countdown cards and shelf tag sheets (use `commercial-imagery-sale-poster-studio`), tactile torn-paper collage posters (use `commercial-imagery-torn-paper-sale-visual`), or 5-image marketplace product photography sets (use `commercial-imagery-pop-color-main-images`).

## First use: check the tools

Needs Python 3.9+, Google Chrome / Microsoft Edge / Chromium (run headless with a temporary profile deleted after each render), and the free SIL OFL fonts listed in `references/fonts.md` (not bundled).

Run the offline environment check first. It does not read the brief, does not contact the licence service, and does not count towards usage:

```text
python "<skill folder>/scripts/render.py" --check-env --lang en
```

Pass `--lang zh` for Simplified Chinese artwork, `--browser "<path>"` if Chrome/Edge is in a custom location, and `--fonts-dir "<folder>"` if fonts are kept in a folder rather than installed in the OS.

## Run locally

Keep the printed task ID and reuse it for `--plan`, full rendering, palette/accent tweaks and fixes to the same offer:

```text
python "<skill folder>/scripts/render.py" --offer offer.json --out sale-visual --lang en --palette volt-cobalt
```

## Information needed

Write the offer to `offer.json` in the workspace (`references/offer-brief.md` documents every field; `assets/brief.example.json` is a ready example).

| Information | Required | If missing |
|---|---|---|
| Store name, event name | Yes | Ask once; replace `Double 11` / `双十一` with `11·11`. |
| Market (`US`, `UK`, `EU`, `CN`) & currency | Yes | Ask; determines clock, date format and reference-price rules. |
| Start, end (`YYYY-MM-DDTHH:MM`) & `utc_offset` | Yes | Ask; never guess the year or time zone. |
| Items: name, regular price, offer rule | Yes (1–8 items) | Ask; never invent prices or discounts. |
| `regular_price_verified` & `price_basis` | For struck prices | Without verified basis, only the offer price is shown (no struck price or discount badge). |
| `stacking.coupon_with_spend_save` | If both spend-save and coupon exist | Ask `true` or `false`; the script stops until specified. |
| `tagline`, `cta`, `brand_accent`, `excluded`, `refund_policy`, `contact` | No | Optional; omitted cleanly or defaulted. |

## Steps

1. Run `--check-env`, then `--check-env` to obtain. Read the user's brief only after approval.
2. Convert the user's offer into `offer.json` and run with `--plan` first (`--offer offer.json --out sale-visual-plan --plan`). Review `offer-check.md` and `rules-<lang>.md` with the user so every computed price and worked cart total is confirmed before drawing.
3. Run without `--plan` using the same. Choose `--palette volt-cobalt|coral-lime|cyber-tangerine`, `--lang en|zh`, optional `--brand-accent #RRGGBB`, and optional `--formats` subset (`banner-16x9,poster-3x4,poster-9x16,poster-1x1,poster-a4,poster-a3`).
4. If the script stops on blocking issues (contradictory stated price, unverified `show_struck_price`, blocked ad wording, missing stacking answer, contrast issue or text overflow), fix the listed field(s) and re-run with the same.
5. Inspect the finished PNGs, A4/A3 PDF proofs and `offer-check.md` before delivering.

## Output

```text
sale-visual/
  banner-16x9.png        1600x900 e-commerce / campaign hero banner
  poster-3x4.png         1080x1440 social main poster
  poster-9x16.png        1080x1920 vertical story poster (248 px bottom safe margin)
  poster-1x1.png         1080x1080 square feed poster
  poster-a4.pdf          216x303 mm print-ready A4 poster (3 mm bleed + trim marks)
  poster-a4-preview.png  1240x1740 PNG proof of the A4 print layout
  poster-a3.pdf          303x426 mm print-ready A3 poster (3 mm bleed + trim marks)
  poster-a3-preview.png  1240x1744 PNG proof of the A3 print layout
  rules-en.md / rules-zh.md  Full sale rules, item table, reference basis and worked example
  offer-check.md         Every formula, compliance note, DOM price/contrast readback and sk_numbers trace
  campaign.json          Computed campaign payload
  numbers.json           sk_numbers Ledger of every displayed value and formula
  run-meta.json          Palette, fonts used, contrast checks and layout audit
```

Supported artwork languages: English (`en`) and Simplified Chinese (`zh`). Japanese and Korean artwork are not tested or promised in this version.

## Quality checks (before delivery)

- [ ] `offer-check.md` confirms every format passed price readback (`all match`), `layout issues: 0`, `contrast issues: 0`, and `0 untraced numbers`.
- [ ] Struck prices appear only on items with `regular_price_verified: true` and documented `price_basis`.
- [ ] Discount badges never overstate savings (percent floored, Chinese 折 ceiled to 0.1).
- [ ] Dates, end time, time zone and stacking rule match across all posters and `rules-<lang>.md`.
- [ ] No blocked absolute claims, unsubstantiated efficacy/comparisons, unconfirmed scarcity, or `Double 11` / `双十一` wording.
- [ ] Visually inspect PNGs and A4/A3 PDF proofs: hard borders and offset shadows sharp, oversized price tag dominant, fine print legible, trim marks visible.

## References

- `references/offer-brief.md`: full JSON schema and field defaults.
- `references/price-rules.md`: Decimal calculation, `sk_numbers` tracing, reference-price and ad-wording rules.
- `references/style-spec.md`: Pop Color Block visual spec (three palettes, geometry, oversized price tags, print bleed).
- `references/fonts.md`: required SIL OFL fonts and official download links.
- `assets/brief.example.json`: runnable English sample brief.
- `assets/styles/pop-color-block.json`, `assets/pop-color-block.css`, `assets/pop-color-block.js`, `assets/sale-pop.css`, `assets/wording.json`: style tokens, rendering assets and wording list.

## Scripts

- `scripts/render.py`: formal entry (`--check-env`, `--check-env`, `--offer`, `--out`, `--lang`, `--palette`, `--formats`, `--brand-accent`, `--plan`, `--keep-html`, `--browser`, `--fonts-dir`, `--agent`).
- `scripts/pricing.py`: brief validation, Decimal pricing/discount/stacking calculation, reference-price rules and wording checks (`scripts/sk_numbers.py`).
- `scripts/texts.py`: English and Simplified Chinese sale rules (`rules-<lang>.md`), calculation report (`offer-check.md`) and blocking error reports.
- `scripts/compose.py`: Pop Color Block HTML/SVG composer, WCAG contrast verification, DOM price readback and headless PNG/PDF rendering.
- `scripts/sk_env.py`, `scripts/sk_fonts.py`, `scripts/sk_browser.py`, `scripts/sk_layout.py`, `scripts/sk_numbers.py`, `scripts/sk_workspace.py`: shared offline scaffold modules.
- `scripts/_skill_environment.py`: framework tool-gap reporting.

## Boundaries

- Works completely offline with no network or account required.
- Does not invent offers, reference prices, stock counts or legal advice; the buyer remains responsible for offer accuracy and local law.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
