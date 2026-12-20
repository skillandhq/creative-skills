---
name: commercial-imagery-app-store-screenshot-kit
description: "应用商店截图套件：用真实 App 截图和卖点生成 Apple App Store 与 Google Play 最新尺寸截图组与横幅，支持四语切换与合规自查。App Store Screenshot Kit: multi-store iOS & Google Play suites with 4-language swap."
license: Apache-2.0
compatibility: "Python 3.9+ with Pillow 9.1+; Google Chrome or Microsoft Edge for headless PNG/JPG rendering; SIL OFL 1.1 fonts (references/fonts.md). Verified on Windows 11 with Python 3.14, Pillow 13 and Chrome."
metadata:
  pack: commercial-imagery
  version: "0.9.0"
  author: Skilland
---

# App Store Screenshot Kit

Anchor (L-tier) Skill for the **Apple App Store & Google Play screenshot and launch visual product line**. Turns your real app screenshots and structured selling points into a coordinated, latest-dimension multi-store screenshot suite with one-command 4-language localization (`en`, `zh`, `ja`, `ko`):

- **Apple App Store (`ios-iphone-69`, `1320 × 2868` & optional `ios-iphone-65`, `1284 × 2778`):** 5–8 cohesive carousel slides in crisp vector iPhone bezels with five storyboard compositions — Hero Value Proposition (`hero`), Feature Callout with floating safe-zone chips (`callout`), Editorial Split (`split`), Dual-Device Comparison/Workflow (`dual`), and Metric Highlight (`metric`).
- **Apple App Store iPad Pro 13" (`ios-ipad-13`, `2064 × 2752`):** Spacious 3:4 vertical tablet showcase with clean iPad bezel, headline, feature chips, and full-fidelity dashboard screen binding.
- **Google Play Store Phone (`play-phone`, `1080 × 1920`):** Dedicated 9:16 portrait typography & Android punch-hole device framing scaled cleanly to Google Play aspect ratios (no stretched iPhone templates).
- **Google Play Feature Graphic (`play-feature`, `1024 × 500`):** Safe-zone padded landscape promotional banner with app icon, punchy headline, concise tagline, and angled device preview.
- **App Launch Share / Press OG Card (`share-og`, `1200 × 630`):** High-impact 1.91:1 launch announcement card with dual-device cascade and platform availability pills.
- **4-Language Swappable Copy (`--lang en|zh|ja|ko|all`):** Author localized strings once in `brief.locales` and render organized `<lang>/<platform>/` suites with CJK/Latin line-wrap hygiene and zero layout re-authoring.
- **Real Screenshot Binding & Store Compliance Audit (`size-manifest.json/.md`, `compliance-report.json/.md`):** Binds local PNG/JPG/WebP screenshots strictly inside workspace boundaries (`data-asset-id` + `HTMLParser` + `Path.resolve().is_relative_to`) with `object-fit: cover`/`contain` (zero distortion). Audits screenshot upscaling (`> 1.35×` warning), aspect mismatch, prohibited ad-law superlatives (`#1`, `Best app`, `100% free`, etc.), cross-store trademark conflicts, unverified store ratings, and DOM text-area coverage (`--strict-compliance` hard-blocks cleanly with zero partial outputs).

Three built-in Anchor base styles are defined in `scripts/core/styles.py` — `clean-editorial` (luminous porcelain studio with royal indigo accent), `dark-glass-pro` (midnight obsidian with luminous specular glass & neon cyan/violet glow), and `warm-consumer` (sunlit warm sand with serif display headlines & terracotta/sage pills) — plus `--brand-profile` overrides (`skilland.brand-profile/1`, compatible with `IMG-198`) with automatic WCAG 2.1 contrast calibration.

## When to use

- Use: "Generate an Apple App Store (iPhone 6.9" + iPad 13") and Google Play (9:16 + 1024×500 Feature Graphic) screenshot kit for our focus timer app in `clean-editorial`, binding our 5 local iPhone and 2 iPad screenshots and swapping copy into `en`, `zh`, `ja`, and `ko`", "把我们的效率 App 实机截图排成深色磨砂风（`dark-glass-pro`）两大应用商店全套截图和 1200×630 发布分享图，并做严格合规自查（`--strict-compliance`）", "Build a `warm-consumer` store screenshot set reading our `brand-profile.json` and exporting both PNG and progressive JPG".
- Do not use: fabricating fake 5-star store ratings or Apple/Google official awards, distorting screenshots to misrepresent actual app UI, or bypassing platform review policies.

## First use: check local tools (offline)

Always run the offline environment check first. It reads no brief, makes zero licence requests.:

```text
python -B "<skill folder>/scripts/render.py" --check-env --lang en
```

## Run locally

Each render task requires an active internet connection to verify your licence with `https://skilland.app`. If the service is unreachable or refuses the request, stop without producing partial outputs.

Pass `codex`, `cursor`, `claude-code`, or `unknown` for `--agent`. Reuse the printed across `--plan` preflight, theme switches, 4-language iterations, and final rendering for the same app launch:

```text
python -B "<skill folder>/scripts/render.py" --brief "<brief.json>" --out "<output folder>" --theme clean-editorial --lang en,zh --strict-compliance --jpg
```

## Information needed

| Field | Required | Default / Handling |
|---|---|---|
| `app_name` | Yes | Stops cleanly if missing |
| `slides[]` (1–8 slides, each with `headline`) | Yes | Auto-assigns balanced layouts (`hero`, `callout`, `split`, `dual`, `metric`) if `layout` omitted |
| `screenshots` (`{slot_id: "path.png"}`) | Recommended | Validated strictly inside workspace via `is_relative_to`; missing slots render labeled placeholder frames and log warnings |
| `locales` (`{en, zh, ja, ko}`) | No | Optional localized copy map for one-command `--lang en\|zh\|ja\|ko\|all` swapping |
| `--theme` (`clean-editorial`, `dark-glass-pro`, `warm-consumer`) | No | Defaults to `clean-editorial` |
| `--formats` (`default`, `all`, or comma list) | No | Default: `ios-iphone-69,ios-ipad-13,play-phone,play-feature,share-og` (optional `ios-iphone-65`) |
| `--brand-profile`, `--app-icon`, `--logo` | No | Workspace-validated via `is_relative_to` + `HTMLParser` + `data-asset-id` |
| `--jpg`, `--strict-compliance`, `--plan` | No | PNG default; `--jpg` adds progressive JPGs; `--strict-compliance` blocks policy hits with exit 2 |

See `references/brief-format.md` for the full schema and `assets/brief.example.json` for a ready-to-run 4-language brief.

## Workflow steps

1. Run `--check-env --lang <en|zh|ja|ko|all>`. Once exit code is 0, run `--check-env --lang <lang>`.
2. Optional preflight: run with `--plan --brief "<brief.json>" --out "<plan folder>" --strict-compliance` to inspect superlatives, cross-store trademarks, unverified ratings, and screenshot resolution upscaling before rendering.
3. Run full rendering into a new or empty `--out` folder with the same, selecting `--theme`, `--lang`, `--formats`, optional `--jpg`, `--brand-profile`, and `--app-icon`.
4. Review `size-manifest.md/.json` and `compliance-report.md/.json` (confirm exact pixel dimensions, `overflow: false`, acceptable upscale ratios, and measured text coverage), then visually inspect all exported PNG/JPG sets.
5. If `--strict-compliance` blocks on a prohibited superlative, cross-store trademark, or unverified store rating (exit code 2), revise `brief.json` and re-run with the same.

## Output layout

```text
<out>/
  <lang>/
    ios-iphone-69/01-hero.png ...            1320x2868 Apple App Store iPhone 6.9" slides (+ .jpg)
    ios-iphone-65/01-hero.png ...            1284x2778 Apple App Store iPhone 6.5" slides (optional)
    ios-ipad-13/t01-ipad-13.png ...          2064x2752 Apple App Store iPad Pro 13" slides
    play-phone/01-hero.png ...               1080x1920 Google Play 9:16 phone slides
    play-feature/feature-graphic-1024x500.png 1024x500 Google Play Feature Graphic banner
    share-og/share-og-1200x630.png           1200x630 App launch link share / press OG banner
  size-manifest.json / .md                   exact pixel dimensions, KiB weights & store mapping
  compliance-report.json / .md               store policy, superlative, resolution & DOM coverage audit
  run-meta.json                              theme, locales, fonts used, pages rendered & bound assets
```

## References & scripts

- `references/brand-profile.md` — `skilland.brand-profile/1` schema (compatible with `IMG-198`), WCAG 2.1 contrast calibration, and store safe-zone specifications
- `references/brief-format.md` — Full 4-language brief schema, storyboard layouts, and compliance rules
- `references/fonts.md` — SIL OFL 1.1 font sources for EN / ZH / JA / KO (CJK fonts downloaded directly from Google Fonts)

## Boundaries

- Store-policy, superlative, cross-store trademark, and rating-claim checks are automated pre-publish self-checks and do not constitute formal legal advice; developers remain responsible for complying with Apple App Store Review Guidelines, Google Play Developer Program Policies, and local advertising regulations.
- The Skill faithfully frames your real app screenshots without stretching or inventing UI features; supply high-resolution native captures to avoid upscaling warnings (`> 1.35×`).

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
