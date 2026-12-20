# Price Verification, Allergen Accuracy & Compliance Rules

## 1. Exact Decimal Pricing & Set-Menu Math

- Every dish price, size option, and set-menu total is parsed with Python `decimal.Decimal` (never floating-point arithmetic) and recorded in `numbers.json`.
- **Hard-blocked (exit code 2, zero partial outputs):**
  - Missing, boolean, non-numeric, or negative prices.
  - Ambiguous price phrases (`MP`, `market price`, `时价`, `時價`, `時価`, `싯가`, `TBD`, `TBC`).
  - Currency symbol conflicts (e.g., `$18` inside a `CNY` or `EUR` menu).
  - Set-menu `regular_total` mismatching the exact Decimal sum of matched `includes[]` dishes, or `price > regular_total` (negative saving).
- After browser rendering, every `[data-price]` element is read back from the live DOM and cross-checked against `expected_prices`, and `sk_numbers.py` verifies `untraced_numbers == []`.

## 2. Allergen Inventory & Disclosure

- Standard allergen keys supported across `en`, `zh`, `ja`, and `ko` (plus EU 1–14 numbering when `market` is `EU` or `UK`):
  `peanuts`, `tree_nuts`, `gluten`, `buckwheat`, `shellfish`, `fish`, `dairy`, `eggs`, `soy`, `sesame`, `celery`, `mustard`, `sulfites`.
- Allergens are **never guessed**. If a dish omits `allergens`, it is flagged as a warning in `menu-audit.json` and left blank; when `require_allergens: true` is set in the brief OR `--strict-allergens` is passed on the CLI, missing allergen arrays hard-block execution (exit code 2).

## 3. Prohibited Food Health & Medicinal Efficacy Claims (ZH / EN / JA / KO)

Food menus must describe factual ingredients, origin, cooking technique, and flavor rather than medical or physiological efficacy. The built-in pre-print screen hard-blocks (exit code 2, zero partial outputs) phrases including:

- **Chinese (`zh`):** `抗癌`, `防癌`, `降血压`, `降血糖`, `降血脂`, `治失眠`, `治愈`, `治疗`, `药效`, `疗效`, `保健功效`, `排毒养颜`, `排毒`, `增强免疫力`, `抗衰老`, `延年益寿`, `减肥燃脂`.
- **English (`en`):** `anti-cancer`, `cures`, `heals`, `treats insomnia/disease/diabetes`, `lowers blood pressure/cholesterol/blood sugar`, `detoxes organs`, `detoxify`, `boosts immunity`, `anti-aging`, `burns fat`, `medicinal benefit`.
- **Japanese (`ja`):** `抗がん`, `がん予防`, `血圧を下げる`, `血糖値を下げる`, `不眠を治す`, `治癒`, `薬効`, `デトックス`, `免疫力アップ`, `アンチエイジング`, `脂肪燃焼`.
- **Korean (`ko`):** `항암`, `혈압을 낮추는`, `혈당을 낮추는`, `불면증 치료`, `치료 효과`, `약효`, `디톡스`, `면역력 강화`, `노화 방지`, `체지방 분해`.

*Note: This pre-print compliance screen is a self-check aid and does not constitute formal legal advice.*

## 4. RGB → CMYK Print Color-Shift & Paper Guidance

Headless Chromium exports sRGB PDFs and PNG proofs. Pale washi paper tints and muted sage/cerulean/terracotta accents lose slight chroma when converted to CMYK on uncoated paper. Always review the CMYK reference values and recommended 160–250 gsm uncoated stock in `print-guide.md`, and approve a physical press proof before bulk printing.
