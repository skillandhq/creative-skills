# Brief Schema & Compliance Rules (`IMG-224`)

## 1. JSON Brief Structure (`brief.json`)

See `assets/brief.example.json` for a complete 4-language (`en` / `zh` / `ja` / `ko`) template.

- **Top-level fields:**
  - `app_name` *(required)*: App display name.
  - `developer`, `category`, `tagline`, `trust_badge`, `availability`: Optional store metadata.
  - `verified_rating_source`: Optional explicit citation (e.g. `"App Store US snapshot 2026-12-01"`). If omitted, star-rating or editorial award claims in copy are flagged by `compliance-report` and blocked under `--strict-compliance`.
  - `device_frame`: `"dynamic-island"` (default for iPhone), `"clean-bezel"`, or `"android-punch"`.
  - `app_icon` / `logo`: Optional workspace-relative image path.
  - `screenshots`: Optional dictionary mapping slot IDs (`"screen_01"`, `"tablet_01"`, etc.) to workspace-relative PNG/JPG/WebP files.
  - `slides[]` *(required, 1–8 entries)*:
    - `id`: `"01"`..`"08"`
    - `layout`: `"hero"` | `"callout"` | `"split"` | `"dual"` | `"metric"`
    - `eyebrow`, `headline` *(required)*, `subheadline`, `badge`
    - `callouts[]`: up to 3 floating chips (`{label, detail, side: "left"|"right"}`) for `callout` slides
    - `bullets[]`: up to 2 short highlight lines for `split` slides
    - `metrics[]`: up to 3 verified `{value, label}` tiles for `metric` slides
    - `screenshot_slot`, `secondary_screenshot_slot` (for `dual`), `fit` (`"cover"` | `"contain"`), `tilt` (`"none"` | `"left"` | `"right"`)
  - `tablet_slides[]` *(optional, 1–4 entries)*: Dedicated iPad Pro 13" slides (`id`, `eyebrow`, `headline`, `subheadline`, `chips[]`, `screenshot_slot`, `fit`). If omitted, the kit falls back to slides marked `show_on_tablet: true` (or the first 2 slides).
  - `locales`: Optional `{ "en": {...}, "zh": {...}, "ja": {...}, "ko": {...} }` overrides for headlines, subheadlines, callouts, bullets, metrics, and tablet slides. Run `--lang en|zh|ja|ko|all` to swap copy across all requested sizes from one source of truth.

## 2. Store Compliance & Resolution Audit

1. **Prohibited Superlatives (EN/ZH/JA/KO):** Flags unverified `#1`, `No. 1`, `Best app`, `100% free`, `Guaranteed`, `全网第一`, `最佳`, `業界No.1`, `1위`, etc.
2. **Cross-Store Trademark Hygiene:** Flags mentioning Android / Google Play / Apple Official on Apple App Store sets, and mentioning App Store / iPhone / iPad / iOS / Google Official on Google Play sets.
3. **Unverified Store Ratings:** Flags `5.0 ★`, `5-star rated`, `Editor's Choice`, `App of the Day`, `五星好评` unless `verified_rating_source` is explicitly declared.
4. **Screenshot Resolution & Aspect Guard:** Measures original screenshot pixels locally (never uploading raw images), flags upscaling `> 1.35×` into the device frame viewport, and uses `object-fit: cover` or `contain` so UI screenshots are never stretched or squished.
5. **Safe-Zone & Text-Coverage Readback:** Measures rendered DOM text-area coverage and checks for horizontal or header overflow via headless Chromium before saving PNG/JPG deliverables.
