# Framing, Safe Zones, and Green-Screen Keying

## Step 1: Optional Gridded Inspection Frames

When you do not yet know the speaker's head coordinates or whether a clip has a uniform green screen, run inspection first (using the same ):

```text
python "<skill folder>/scripts/render.py" --video talk.mp4 --inspect --out inspect-out ID>" --agent cursor
```

This exports three 100 px gridded PNG frames (`inspect/frame-1-10pct.png`, `frame-2-50pct.png`, `frame-3-90pct.png`) and `inspect/green-screen-hint.json`. Read the speaker's head box including hair as `X,Y,W,H` in source pixels and pass `--face X,Y,W,H` (repeat `--face` if the speaker moves; their union is protected).

## Step 2: Platform Safe Zones

- **9:16 (1080×1920)** for Douyin, WeChat Channels, Xiaohongshu, Reels, Shorts, and TikTok:
  - Right button keep-out: `x >= 936, y in [700, 1520]`
  - Top chrome clearance: `y >= 220`
  - Bottom caption band: `y in [1430, 1650]`
- **16:9 (1920×1080)** for YouTube and landscape feeds:
  - Left/right side stages sit beside a centered speaker (`x in [96, 870]` and `[1050, 1824]`)
  - Bottom caption band: `y in [888, 1024]`

## Step 3: Green-Screen Behind-Subject Banner (`behind-subject`)

Placing an oversized marker headline behind the speaker requires a real green screen so FFmpeg's `chromakey` and `despill` filters can cleanly separate the speaker from the backdrop (or an external matting tool used before compositing the standalone alpha clip):

- **`--green-screen no` (default):** Never guesses or runs fake segmentation. Automatically renders `behind-subject` as a taped foreground paper-strip banner in a clear safe zone and explains the choice in `timeline-report.md` and `render-summary.json`.
- **`--green-screen yes`:** Samples the top corners to verify uniform green (`green_delta >= 32`, `G >= 110`). When confirmed, keys the speaker over a warm studio paper plate (`--plate #RRGGBB` or palette default), places `behind-subject` behind the speaker, and measures residual edge spill (`green_fringe_ratio`). If the footage is not actually a green screen, the skill protects the speaker by automatically falling back to the taped foreground safe-zone banner with an explicit note.
- **`--green-screen auto`:** Keys only when corner detection confirms a uniform green screen.
