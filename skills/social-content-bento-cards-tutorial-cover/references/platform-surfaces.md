# Platform Surfaces, Safe Zones & Mobile List Sizes

Exact coordinates are defined in `assets/platforms.json`. All keepout rectangles are audited automatically in headless Chromium before any image is published.

## 1. YouTube 16:9 (`16x9`)

- **Logical canvas**: `1920x1080` (`--scale 1`), `3840x2160` 4K (`--scale 2`, recommended by YouTube Help 72431).
- **Hard keepouts**:
  - Bottom-right duration badge: `[1416, 828, 504, 252]` (occupied only by a text-free decorative Bento tile).
  - Bottom watched progress bar: `[0, 1046, 1920, 34]`.
- **Soft keepout**: Top-right desktop hover icons `[1749, 0, 171, 342]` (main title never enters).
- **Mobile list check sizes**: Phone home feed `360x202`, channel/tablet grid `246x138`, compact search / up next `168x94`. Minimum title pixel floor at smallest width: `10.5 px`.

## 2. Shorts / Reels / Douyin 9:16 (`9x16`)

- **Logical canvas**: `1080x1920` (`--scale 1`), `2160x3840` (`--scale 2`).
- **Hard keepouts**: Top `288 px`, bottom `672 px`, right `192 px`, left `120 px`.
- **Soft keepout**: TikTok lower-right avatar rail `[780, 840, 300, 1080]` (main headline stays above `y = 840`).
- **Center 3:4 crop**: `[0, 240, 1080, 1440]` — ensures the same 9:16 cover works cleanly as a WeChat Channels or profile grid 3:4 crop.
- **Mobile list check sizes**: Feed card `180x320`, 3:4 grid crop `120x160`. Minimum title pixel floor: `9.0 px` Latin / `10.0 px` CJK.

## 3. WeChat Channels / RedNote 3:4 (`3x4`)

- **Logical canvas**: `1080x1440` (`--scale 1`), `2160x2880` (`--scale 2`).
- **Hard keepouts**: `72 px` left/right/top rounded-corner margins; `140 px` bottom count/title strip (`y >= 1300`).
- **Mobile list check sizes**: Two-column feed `180x240`, profile grid tile `120x160`. Minimum title pixel floor: `10.5 px`.
