---
name: commercial-imagery-mesh-gradient-static-ads
description: "弥散渐变广告静态图：给产品图和一句卖点，一键出弥散光斑多尺寸广告图及安全区、文字占比与合规核查。 Mesh Gradient Static Ad Creative: multi-size mesh aura ad suite with safe-zone, text-share and policy audit."
license: Apache-2.0
compatibility: "Python 3.9+ with Pillow 9.1+ (FreeType, JPEG); Google Chrome, Microsoft Edge or Chromium for headless rendering; SIL OFL fonts in references/fonts.md. Verified on Windows 11 with Python 3.14, Pillow 13 and Chrome."
metadata:
  pack: commercial-imagery
  version: "0.9.0"
  author: Skilland
---

# Mesh Gradient Static Ad Creative

Turns one product screenshot, vector UI preview or transparent cutout and a single clear selling point—plus an optional CTA pill, verified offer price, spec chips and brand accent hex—into a coordinated **Mesh Gradient** static ad suite. Every canvas combines multi-layered organic aura orbs, subtle anti-banding film grain, oversized selling-point typography, high-contrast CTA pills and softly grounded floating product framing. One run delivers core feed sizes (`1080×1080` 1:1, `1080×1350` 4:5, `1080×1920` 9:16), wide formats (`1920×1080` 16:9, `1200×630` link share) and display banners (`300×250`, `728×90`), a 1600×1000 contact sheet, `sizes.csv`, and `ad-policy-and-sizing-audit.md` covering ad-law/platform policies, text share, CTA legibility, safe zones, numeric integrity, asset rights and SIL OFL font licensing.

## When to use

- Use: "turn this product mockup and launch selling point into 1:1, 4:5 and 9:16 mesh gradient static ads", "render a multi-size mesh aura ad suite in Aurora Violet, Sunset Coral or Mint Cobalt with English, Chinese, Japanese and Korean copy", "generate feed, 16:9 hero, 1200×630 share card and 300×250 / 728×90 display banners and audit ad wording, 9:16 safe zones and 20% text area".
- Do not use: resizing an already-finished campaign poster via focal-box cropping (use `commercial-imagery-ad-creative-resizer`); studio cyclorama photography ads with floor reflections (use `commercial-imagery-studio-static-ads`); high-energy pop color-block flash ads (use `commercial-imagery-pop-color-static-ads`); AI image generation or retouching; animated video ads; uploading directly to ad networks.

## First use: check the tools

Run the offline tool check first. It runs 100% locally offline with no network or account required. Pass `--langs` for the actual languages needed so the required SIL OFL fonts are verified.

```text
python "<skill folder>/scripts/render.py" --check-env --langs en,zh,ja,ko
```

- Pillow: `python -m pip install --user "Pillow>=9.1"`.
- Browser: install Google Chrome or Microsoft Edge from the vendor's official site, or pass an existing executable with `--browser "<path>"`.
- Fonts: download the SIL OFL fonts listed in `references/fonts.md` from their official Google Fonts pages and install them, or place them in a folder and pass `--fonts-dir "<folder>"` on every command.

Keep the original request, workspace and tool paths, re-run `--check-env` after installing, and proceed once it passes. The bundled scripts go online only to verify the local execution.

## Run locally

Use `codex`, `cursor` or `claude-code` for the current agent, or `unknown` when unavailable. First release is verified on Windows with Codex and Cursor; macOS and native Windows Claude Code are still being verified.

Reuse the printed task ID across preflight, rendering, palette or size adjustments and copy fixes for the same job:

```text
python "<skill folder>/scripts/render.py" --brief "<brief.json>" --out "<output folder>" --sizes all --langs en
```

## Information needed

| Information | Required | If missing |
|---|---|---|
| Product image (transparent PNG/SVG cutout, UI mockup, or opaque product photo) | yes | Ask; transparent assets float with aura halo and layered drop shadow; opaque photos/screenshots are framed in frosted glass |
| Asset & portrait rights (`rights.product_image`: `owned` or `licensed`, plus `has_portrait` / `portrait_release`) | yes | Ask the user to confirm before generating |
| Brand name, product name and core selling-point headline per requested language | yes | Ask; never invent claims, specs or prices |
| Short headline (`<= 28` EN, `<= 12` ZH, `<= 14` JA/KO) for `300×250` and `728×90` | recommended | Auto-drafted from headline and marked in `copy.md` for user confirmation |
| CTA pill label, subhead, kicker, up to 3 spec chips, verified offer price (`regular`, `sale`, `offer_terms`), landing domain | no | Omitted cleanly; never fabricated to fill empty space |
| Mesh palette (`aurora-violet`, `sunset-coral`, `mint-cobalt`) and optional `brand_accent` hex | no | Defaults to `aurora-violet`; `brand_accent` applies to CTA pill and primary aura orb only when WCAG contrast passes (>= 3.2:1 on canvas, >= 4.5:1 for CTA label) |
| Sizes (`all`, `feed`, `wide`, `display` or comma-separated IDs) and languages (`en`, `zh`, `ja`, `ko`) | no | Defaults to `--sizes all --langs en` |

Write the campaign brief as JSON following `references/brief-format.md`.

## Ad-law and major ad-platform policy check

Before writing the brief, review the user's copy against Meta, Google Ads, TikTok and Ocean Engine policies and flag:

- Absolute superlatives and guarantees: "best", "#1", "guaranteed", "100%", "risk-free", 「最佳」「第一」「唯一」「顶级」「零风险」「日本一」「絶対」「최고」「1위」;
- Exaggerated efficacy claims: "miracle", "instant cure", "zero side effects", 「包治」「奇效」「立竿见影」「副作用ゼロ」「즉시 완치」;
- Disparaging or unsubstantiated comparisons: "better than", "beats any", "vs.", 「比……更好」「秒杀」「吊打」「他社より」「타사보다」;
- False countdowns and artificial micro-urgency: "only 5 minutes left", "countdown ends in", 「倒计时5分钟」「仅剩最后10分钟」「马上涨价」「あと5分」「5분 남음」;
- Misleading fake-editorial prefixes: "Breaking:", "News:", 「快讯」「突发」「速報」「속보」.

Suggest factual rewrites preserving the product's core selling point. Keep a flagged term only if the user provides dated verifiable evidence in `confirmed_claims` with a `source`. Blocked wording halts rendering until resolved. See `references/compliance.md`.

## Steps

1. Run `--check-env --langs <langs>` and resolve any missing tools or SIL OFL fonts.
2. Run `--check-env` to obtain a task ID.
3. Assemble `brief.json` with the user's facts and confirmed asset rights. Run `--preflight` first with the task ID to inspect blockers in `preflight.md` and `ad-policy-and-sizing-audit.md`.
4. Run without `--preflight` using the same to render all requested sizes, `contact-sheet_<lang>.png`, `ad-policy-and-sizing-audit.md`, `sizes.csv`, `copy.md`, `numbers.json`, `style_run.json` and `report.md`.
5. Inspect `contact-sheet_<lang>.png` and actual-size images (`1080×1920` safe zones, `300×250` and `728×90` legibility, anti-banding mesh smoothness) against the Quality Bar before delivery.

## Output

```text
<out>/
  en/<campaign>_1080x1080_en.png ... <campaign>_728x90_en.png (or .jpg under KB cap)
  zh/, ja/, ko/ (when requested)
  contact-sheet_<lang>.png       1600x1000 Mesh Gradient multi-size overview board
  ad-policy-and-sizing-audit.md  ad-law/platform check, safe-zone, text-share, CTA contrast, rights & OFL font registry
  sizes.csv                      machine-readable size, KB, text-share, contrast and pass/fail table
  copy.md                        exact copy rendered per language, flagging any drafted short headline
  numbers.json                   sk_numbers ledger of verified prices, discounts and DOM trace
  style_run.json                 palette, accent decision, resolved fonts and per-size metrics
  preflight.md, report.md
  _work/                         local HTML pages and browser logs (not for ad upload)
```

Exit codes: `0` all sizes passed; `1` one or more sizes or preflight checks flagged; `2` missing tools, invalid command, invalid brief, or blocked input.

## Mesh gradient palettes

Three coordinated aura palettes defined in `assets/styles/mesh-gradient.json`:

- `aurora-violet` (default): deep indigo-night canvas (`#0A0D1E`) layered with electric violet, aurora cyan, orchid magenta and cobalt orbs, ivory typography and high-contrast white CTA pill.
- `sunset-coral`: warm apricot-cream canvas (`#FFF6F0`) layered with coral orange, soft peach-rose, amber gold and lilac mist orbs, obsidian ink and high-contrast charcoal CTA pill.
- `mint-cobalt`: crisp ice-white canvas (`#F4F8FF`) layered with cobalt blue, mint teal, periwinkle lavender and sky cyan orbs, slate-navy ink and cobalt CTA pill.

## Quality bar (check before delivery)

- [ ] `ad-policy-and-sizing-audit.md` and `report.md` report `PASS` for every requested size and language with zero open policy blockers.
- [ ] Feed sizes (`1:1`, `4:5`, `9:16`) keep text bounding area `<= 20%`; `9:16` keeps top 14% (269 px) and bottom 35% (672 px) free of text and CTA; `1200×630` keeps bottom-left 480×90 free of text.
- [ ] CTA pill contrast is `>= 4.5:1` across all sizes; display banners (`300×250`, `728×90`) stay under 150 KB and stay sharp at 100% scale.
- [ ] Multi-layered mesh orbs transition smoothly with anti-banding grain active and zero clipping or overlap.
- [ ] `numbers.json` reports `0` untraced numbers and verified price/discount arithmetic.
- [ ] Owned/licensed asset rights and any auto-drafted `short_headline` in `copy.md` are confirmed by the user.

## References

- `references/brief-format.md`: JSON brief schema, minimal example and `brand_accent` WCAG guardrail.
- `references/sizes.md`: all 7 ad sizes, safe zones, text-share limits and KB caps.
- `references/compliance.md`: EN/ZH/JA/KO ad-law & platform policy rules, confirmed claims and asset/portrait rights.
- `references/fonts.md`: SIL OFL 1.1 font stack for EN/ZH/JA/KO and official download links.
- `references/style-spec.md`: Mesh Gradient orb layering, anti-banding grain, floating product shadows and palette tokens.

## Scripts and assets

- `scripts/render.py`: formal licensed entry (`--check-env`, `--check-env`, `--preflight`, render).
- `scripts/ad_brief.py`, `scripts/ad_layout.py`, `scripts/ad_report.py`: brief/rights/policy validation, multi-size Mesh Gradient HTML/CSS builder and audit/report writers.
- `scripts/sk_env.py`, `scripts/sk_fonts.py`, `scripts/sk_browser.py`, `scripts/sk_layout.py`, `scripts/sk_numbers.py`, `scripts/sk_workspace.py`: offline tool/font finders, headless browser wrapper, CJK/safe-area audit, exact Decimal ledger and atomic staging helpers.
- `scripts/_skill_environment.py`: framework environment check and local execution verification components.
- `assets/styles/mesh-gradient.json`, `assets/mesh-gradient.css`, `assets/mesh-gradient.js`: Mesh Gradient palettes, aura orb & anti-banding grain CSS and live browser text-share/contrast audit.
- `assets/sizes.json`, `assets/compliance/terms.txt`: placement dimensions/caps and EN/ZH/JA/KO ad-policy rules.
- `assets/examples/brief.example.json` and `assets/examples/skilland-portal-preview.svg`: runnable example campaign.

## Boundaries

- Works locally on the supplied brief, product image and output folder; runs 100% locally offline.
- No AI image generation, photo retouching or direct ad-network upload.
- The wording audit is a pre-upload checklist, not legal advice; confirm regulated-category and platform rules before launching paid campaigns.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
