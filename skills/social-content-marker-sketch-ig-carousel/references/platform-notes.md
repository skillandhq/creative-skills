# Instagram & Threads Platform Notes and Compliance

## 1. Canvas Ratios & Slide Counts

- **Instagram tall vertical (3:4, `1080×1440`):** Maximum vertical aspect ratio supported natively in Instagram carousels and matching the 3:4 profile grid tile ratio. Rendered into `3x4/`.
- **Instagram feed & Threads (4:5, `1080×1350`):** Classic portrait ratio for Instagram feed and Threads carousels. Rendered into `4x5/` from the exact same brief with native spacing reflow.
- **Carousel length:** Default is **5–9 slides** (1 cover + 3–7 single-point slides + 1 summary CTA). Passing `--allow-extended` supports **2–20 slides**, matching Instagram's 20-slide carousel maximum and Threads' 2–20 media carousel range.

## 2. Profile Grid Crop & UI Keepout Zones

- **3:4 profile grid crop on 4:5 covers:** When a `4:5` (`1080×1350`) cover appears in Instagram's `3:4` profile grid, Instagram center-crops to `1012×1350` (`x in [34, 1046]`). This Skill enforces a conservative safe band (`x in [54, 1026]`) on Slide 1 and visualizes the crop plus a 3-column mobile thumbnail grid in `grid-preview.png`.
- **UI keepout zones (clear on every slide):**
  - Top-right `160×100 px`: reserved for Instagram's carousel counter badge (`1/7`).
  - Bottom-left `120×120 px`: reserved for Instagram's tag / audio button.

## 3. Meta AI Disclosure & Manual Publishing Rules

- **AI-generated imagery label:** Meta requires creators to apply the **AI info** disclosure label on Instagram and Threads whenever posts include photorealistic AI-generated images or video. This Skill renders slides locally with HTML/CSS/SVG vector code (no image generation model), and `caption-and-alt.md` includes an explicit reminder to toggle **AI info** if the user later adds photorealistic AI visuals.
- **Manual publishing only:** All outputs (`PNG` slides, `caption-and-alt.md`, `check-report.md`) are offline drafts. The user reviews the slides and uploads manually via Instagram or Threads.
- **No prohibited growth automation:** This Skill never logs into social accounts, schedules posts via unofficial APIs, operates bulk accounts, sends mass DMs, or generates engagement-bait prompts.
