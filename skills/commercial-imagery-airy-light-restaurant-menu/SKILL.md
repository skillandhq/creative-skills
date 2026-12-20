---
name: commercial-imagery-airy-light-restaurant-menu
description: "日式清透餐饮菜单：和纸抹茶/海盐晴蓝/黄豆暖砂配色与竖排旬味点缀，输出16:9水牌、A4/A5/A3出血PDF、3:4手机卡，附四语价格过敏原核对与功效拦截。Japanese Airy Light menus in 16:9, A4/A5/A3 bleed PDFs & 3:4."
license: Apache-2.0
compatibility: "Python 3.9+ and an installed Google Chrome, Microsoft Edge or Chromium (used headless). Free SIL OFL fonts listed in references/fonts.md must be installed, placed in ./fonts/, or passed via --fonts-dir. Windows, macOS or Linux."
metadata:
  pack: commercial-imagery
  version: "0.9.0"
  author: Skilland
---

# Airy Light Minimal Restaurant Menu (`日式清透 · 餐饮菜单`)

Transforms one structured menu brief (`menu.json`: dish names across `en`, `zh`, `ja`, `ko` or bilingual subtitle pairs, exact prices, portions, spice levels, confirmed allergens, optional set menus, and optional local dish photo or venue logo) into an unmistakable **Japanese Airy Light Minimal** (`日式清透`) restaurant menu suite in pure HTML/CSS/SVG with zero image-generation models:

- **16:9 Widescreen Digital Menu Board** (`board-16x9.png`, `1920 × 1080` counter screen & local-listing hero)
- **Print-Ready A4 Main Menu PDF** (`print-a4.pdf`, `216 × 303 mm` with 3 mm bleed & four-corner trim marks; `210 × 297 mm` with `--no-bleed`, plus `print-a4-preview.png`)
- **3:4 Mobile Ordering & Merchant Card** (`mobile-3x4.png`, `1200 × 1600`)
- **A5 Tabletop Stand / Specials PDF** (`stand-a5.pdf`, `154 × 216 mm` with 3 mm bleed & trim marks; `148 × 210 mm` with `--no-bleed`, plus `stand-a5-preview.png`)
- **Optional A3 Landscape Bi-Fold Spread PDF** (`print-a3.pdf`, `426 × 303 mm` with 3 mm bleed, four-corner trim marks & center fold guide via `--print-size a3|both`, plus `print-a3-preview.png`)
- **Menu Audit Ledger & Print Guide** (`menu-audit.json` and `print-guide.md`)

Crafted for luminous calm: generous `35%+` open paper whitespace, whisper-thin `0.75px–1px` hairline structural rules, restrained `writing-mode: vertical-rl` CJK seasonal column accents (refined vertical micro-caps for EN/KO), soft rounded dish-photo framing (or three original line-art culinary SVG motifs: `ceramic-bowl`, `matcha-whisk`, `seasonal-leaf`), and crisp `tabular-nums` price rows with subtle dot-leaders. Three WCAG >= 4.5:1 palettes are built in (`washi-matcha`, `shio-cerulean`, `kinako-sand`) plus optional `--accent #RRGGBB` automatic WCAG contrast protection across `en`, `zh`, `ja`, and `ko` (with Korean `word-break: keep-all`).

## When to use

- Use: "Create a Japanese Airy Light Minimal restaurant menu kit in `washi-matcha` for Sora Table's Early Autumn menu with bilingual EN/JA dish names, exact USD prices, allergen tags, and a tasting set—export 16:9 counter board, A4 3 mm bleed PDF, 3:4 mobile card, A5 tabletop stand, and print guide", "用「海盐晴蓝」日式清透风格为素空小厨排一套中文菜单（CNY 标价、开启过敏原强检、绑定本机菜品实拍图与店标），一次输出 16:9 水牌、A4 与 A3 对折出血 PDF、3:4 手机点单卡与印前色差指南", "Generate a `kinako-sand` Japanese or Korean menu with custom `--accent` and `--no-bleed`".
- Do not use: ornate Neo-Chinese menus with key-fret corners and vermilion seals (`commercial-imagery-neo-chinese-restaurant-menu`), chalkboard bistro boards (`commercial-imagery-chalkboard-restaurant-menu`), or e-commerce product detail pages (`commercial-imagery-detail-page-builder`).

## First use: check local tools (offline)

Run the offline environment check before reading any menu brief or local images. It makes zero licence requests, reads zero user files.:

```text
python -B "<skill folder>/scripts/render.py" --check-env --lang en
```

Pass `--lang zh`, `--lang ja`, or `--lang ko` for CJK menus, `--browser "<path>"` for a custom Chrome/Edge path, and `--fonts-dir "<folder>"` for local SIL OFL fonts (workspace `./fonts/` is detected automatically).

## Run locally

Reuse the printed across `--plan` preflight, palette/accent/motif adjustments, `--no-bleed` or `--print-size a3|both` reruns, and edits to the same menu so the project counts once:

```text
python -B "<skill folder>/scripts/render.py" --menu menu.json --out menu-out --lang en --palette washi-matcha
```

## Information needed

Write the menu brief to `menu.json` (`references/menu-brief.md` documents every field; `assets/brief.example.json` is a runnable bilingual sample).

| Field / Flag | Required | Default / Guardrail |
|---|---|---|
| `restaurant_name`, `categories[].items[]` (`name`, `price`) | Yes | Hard-blocks (exit 2, zero partial outputs) on missing venue name, empty menu, missing/negative/invalid/ambiguous prices (`MP` / `时价` / `時価` / `싯가`), or currency symbol mismatch. |
| `combos[]` (`includes`, `regular_total`, `price`) | No | Exact Decimal check; hard-blocks if `regular_total` disagrees with matched dish sum or `price > regular_total`. |
| `items[].allergens`, `require_allergens` / `--strict-allergens` | Recommended | Never guessed; hard-blocks (exit 2) when omitted under `require_allergens: true` or `--strict-allergens`. |
| Food health/medicinal claim screening | Always active | Hard-blocks prohibited ZH/EN/JA/KO claims (`抗癌`, `降血压`, `治失眠`, `排毒养颜`, `cures`, `lowers blood pressure`, `detoxes organs`, `抗がん`, `항암`) with factual culinary rewrite tips. |
| `--palette`, `--accent`, `--motif`, `--lang` | No | `washi-matcha` / `shio-cerulean` / `kinako-sand`; optional `--accent #RRGGBB` auto-guarded to WCAG >= 4.5:1; `auto` / `ceramic-bowl` / `matcha-whisk` / `seasonal-leaf`; `en` / `zh` / `ja` / `ko`. |
| `--dish-photo`, `--logo` | No | Optional local workspace images bound via `data-asset-id` + `is_relative_to`; out-of-workspace paths hard-block (exit 2). |
| `--formats`, `--print-size`, `--no-bleed`, `--plan` | No | Default renders `board-16x9`, `print-a4`, `mobile-3x4`, `stand-a5`; add `--print-size a3|both` for A3 bi-fold spread; `--plan` audits without browser rendering. |

## Steps

1. Run `--check-env --lang <en|zh|ja|ko>`. When exit code is `0`, run `--check-env --lang <lang>` to obtain.
2. Optional preflight: run `--plan --menu menu.json --out menu-plan --lang <lang>` to review `print-guide.md` and `menu-audit.json` before rendering.
3. Run full generation into a new or empty `--out` directory using the same, choosing `--palette`, optional `--accent`, `--motif`, `--print-size a4|a3|both`, `--no-bleed`, `--strict-allergens`, and optional `--dish-photo` / `--logo`.
4. Confirm `menu-audit.json` reports `"passed": true`, `blocking_count: 0`, `untraced_numbers: []`, `contrast_all_pass: true`, and `price_match: true` across every format, then visually inspect all PNGs and print PDF proofs.
5. If a guardrail halts execution (exit code `2`, zero partial outputs), fix the cited brief field or path and re-run with the same.

## Output

```text
menu-out/
  board-16x9.png         1920x1080 widescreen digital menu board
  print-a4.pdf           216x303 mm A4 print PDF w/ 3 mm bleed & trim marks (210x297 mm w/ --no-bleed)
  print-a4-preview.png   1200x1684 PNG proof of the A4 print menu
  mobile-3x4.png         1200x1600 vertical mobile ordering & merchant card
  stand-a5.pdf           154x216 mm A5 tabletop stand PDF w/ 3 mm bleed & trim marks (148x210 mm w/ --no-bleed)
  stand-a5-preview.png   1100x1556 PNG proof of the A5 tabletop stand
  print-a3.pdf           426x303 mm A3 landscape bi-fold spread PDF (when --print-size a3|both)
  print-a3-preview.png   1688x1200 PNG proof of the A3 bi-fold spread
  print-guide.md         Verified dish/allergen ledger, RGB-to-CMYK shift notice & washi stock guide
  menu-audit.json        Exact Decimal price, allergen, health-claim, WCAG & DOM readback audit
  menu.json              Normalized menu data
  numbers.json           Exact Decimal ledger for sk_numbers traceability
  run-meta.json          Palette, motif, fonts used, bound asset slots & format metadata
```

## References, assets & scripts

- `references/style-spec.md` — Japanese Airy Light Minimal visual grammar, three WCAG >= 4.5:1 palettes, and five print/screen format specs.
- `references/menu-brief.md` — Complete `menu.json` schema, bilingual subtitle pairs, multi-size pricing, set menus, and local image flags.
- `references/menu-rules.md` — Decimal pricing rules, allergen standards, 4-language food health-claim hard-blocks, and RGB→CMYK print notes.
- `references/fonts.md` — Free SIL OFL Latin and CJK font list and official download links.
- `assets/brief.example.json` — Runnable bilingual sample menu brief (`Sora Table · 素空テーブル`); `assets/styles/airy-light-menu-themes.json` — Declarative palette, format, and paper-stock spec.
- `scripts/render.py` — Formal CLI entry, local asset binding, headless PNG/PDF rendering, and DOM price readback; `scripts/_export_snapshots.py` — Deterministic golden snapshot exporter for pure core contract checks.
- `scripts/core/__init__.py`, `scripts/core/assemble.py`, `scripts/core/styles.py`, `scripts/core/validator.py`, `scripts/core/compliance.py`, `scripts/core/menu_svg.py`, `scripts/core/templates.py` — Pure JSON-in/JSON-out M4-HTML-SVG assembly core (zero file I/O, zero network, zero media reads).

## Boundaries

- Built-in 4-language food health/medicinal-claim screening is a pre-print self-check aid rather than formal legal advice.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
