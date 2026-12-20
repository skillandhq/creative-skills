# Marker Sketch Emphasis — Style Test Brief

Use this 12-item verification brief to check that any new episode, palette seed, custom accent, or companion format remains faithful to the Marker Sketch Emphasis specification (`references/style-spec.md`).

## Test Scenario

- **Canvas coverage:** Render both `9:16` (1080×1920) and `16:9` (1920×1080) from a single brief.
- **All 6 effects in one run:** Include one `marker-sheet`, one `marker-circle` (with explicit `keyword`), one `sticky-checklist` (3 items), one `number-callout` (verbatim number + unit + label), one `paper-compare` (before -> after), and one `behind-subject`.
- **Default sound rule:** Keep the source audio track untouched (or silent when testing synthetic footage); add zero background music.

## 12 Verification Checks

1. **Handcrafted paper & marker look:** Cards show warm paper stock, thick charcoal borders, hard offset paper shadows, masking tape strips, and original hand-drawn SVG doodles—distinct from dark kinetic or poster-slab packs.
2. **Full-sheet takeover clean:** `marker-sheet` opens with the foreground taped hook badge and flips cleanly to the full-frame dot-grid paper sheet without bottom captions bleeding over it.
3. **Live marker oval draw-on:** `marker-circle` builds words beat-by-beat and draws an animated hand-drawn oval marker loop around the exact keyword.
4. **Sequential sticky checkmarks:** `sticky-checklist` reveals each step and draws a crisp marker checkmark on each row's beat without overflowing the sticky note.
5. **Numeric fidelity:** `number-callout` lands on the exact user figure (`sk_numbers` ledger matches verbatim; zero invented digits) and frames it with a hand-drawn circle and double underline.
6. **Coral cross-out reversal:** `paper-compare` draws a bold coral-red cross-out across the old card before popping in the mint-highlighted sticky reversal.
7. **Green-screen honesty:** With `--green-screen yes` on confirmed green footage, `behind-subject` composites behind the keyed speaker over a warm studio paper plate with low fringe (`<= 0.02`); without green screen, falls back cleanly to a foreground taped paper banner and logs why.
8. **Face & platform safe zones:** On 9:16, no non-fullscreen effect enters `x >= 936` button keep-out, bottom caption band (`y >= 1430`), or the speaker's `--face` box.
9. **Alpha channel integrity:** ProRes 4444 `.mov` reports `yuva444p10le` (and optional `.webm` reports VP9 alpha / `yuva420p`) in `ffprobe`, with genuine transparent backgrounds.
10. **Four-language line breaking:** Test `en`, `zh`, `ja`, and `ko` cues; confirm `kinsoku_violations == 0` in `timeline-report.md` and crisp glyphs with zero tofu boxes.
11. **Light-paper WCAG accent calibration:** Passing an overly pale accent such as `#C8F5E0` triggers automatic darkening to `>= 4.5:1` contrast against warm paper and logs the exact before/after hex.
12. **Offline `--plan-only` / `--no-video` degradation & profile reuse:** Without FFmpeg, `--plan-only` / `--no-video` delivers ASS captions, `timeline-report.md`, `storyboard.md`, `plan-previews/*.png`, and `plan-preview.html`; `--save-profile` / `--profile` reproduces style settings cleanly on a second brief.
