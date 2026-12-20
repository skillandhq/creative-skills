# Brand Profile & Anchor Layout Specification (`IMG-224`)

`commercial-imagery-app-store-screenshot-kit` is the **Anchor (L-tier)** Skill for the App Store & Google Play screenshot product line. Child style Skills in this product line inherit its store pixel dimensions, 5-layout phone carousel grammar, real screenshot `data-asset-id` slot contract, 4-language copy swap schema, compliance audit gateway, and `skilland.brand-profile/1` override protocol.

## 1. Three Built-In Anchor Base Styles (`scripts/core/styles.py`)

| Theme ID | Visual Character | Target App Categories | Body Contrast (Ink / Bg) |
|---|---|---|---|
| `clean-editorial` | Luminous porcelain `#F6F8FC` to `#E8EEF7` studio backdrop, crisp subtle hairline grid, royal indigo `#2563EB` accent, pure white cards & dark titanium bezel | Productivity, SaaS, finance, utilities, reading, calendar & notes apps | `16.9:1` (AAA) |
| `dark-glass-pro` | Deep midnight obsidian `#070B14` canvas, subtle dot/grid glow, frosted glass chips with specular borders, neon cyan `#38BDF8` & violet `#818CF8` accents | AI tools, developer utilities, audio/video editors, fintech & hardware companion apps | `18.8:1` (AAA) |
| `warm-consumer` | Sunlit warm sand `#FBF5EC` to `#F2E5D2`, editorial serif display headlines (`DM Serif Display` / `Noto Serif`), terracotta `#D9532F` & sage `#2B7A58` accents, soft geometric arcs | Habits, wellness, recipes, travel, language learning, journaling & lifestyle apps | `16.3:1` (AAA) |

## 2. `skilland.brand-profile/1` Override Schema (Compatible with `IMG-198`)

Pass `--brand-profile <file.json>` (validated strictly inside the writable workspace via `Path.resolve().is_relative_to()`):

```json
{
  "schema": "skilland.brand-profile/1",
  "brand": {
    "name": { "en": "Northwind Craft Apps", "zh": "北风造物应用" }
  },
  "colors": {
    "accent": "#0EA5E9",
    "accent_2": "#10B981"
  },
  "logo_file": "assets/logo.png"
}
```

Both `colors.secondary` and `IMG-198`'s `colors.accent_2` are recognized automatically, and `accent_text` / `secondary_text` are automatically lightened or darkened to satisfy WCAG 2.1 ≥ `4.5:1` contrast against the canvas ground.

## 3. Store Dimensions & Safe-Zone Contract

| Format ID | Store Platform | Exact Pixels | Aspect | Safe Zone & Purpose |
|---|---|---|---|---|
| `ios-iphone-69` | Apple App Store | `1320 × 2868` | `9:19.5` | Primary iPhone 6.9" portrait carousel (2–8 slides) |
| `ios-iphone-65` | Apple App Store | `1284 × 2778` | `9:19.5` | Optional secondary iPhone 6.5" portrait carousel |
| `ios-ipad-13` | Apple App Store | `2064 × 2752` | `3:4` | iPad Pro 13" portrait dashboard showcase |
| `play-phone` | Google Play Store | `1080 × 1920` | `9:16` | Google Play phone portrait carousel (2–8 slides) |
| `play-feature` | Google Play Store | `1024 × 500` | `1024:500` | Mandatory Feature Graphic landscape banner (safe-zone padded) |
| `share-og` | Launch Share / Press | `1200 × 630` | `1.91:1` | Open Graph link preview / launch announcement banner |
