# Style Test Brief (Verification Checklist)

Use this checklist whenever validating a new topic, palette, custom `--accent`, or delivery language:

1. **Both ratios from one brief:** Run `--ratios 3x4,4x5` and verify `3x4/` (`1080×1440`) and `4x5/` (`1080×1350`) have identical slide counts, identical wording, and native vertical spacing.
2. **All 4 point layouts:** Include `sticky-callout`, `compare-notes`, `sketch-steps`, and `annotated-card` across a carousel and confirm zero overlap or clipped boxes.
3. **Marker Sketch character:** Check warm dot-grid paper, double-pass marker frames, slanted highlighter swipes, hand-drawn arrows, taped sticky notes, and original stick-figure doodles.
4. **Profile grid & mobile readability:** Inspect `grid-preview.png` and `check-report.md` to confirm `3:4 PROFILE CROP: PASS`, empty Instagram UI keepouts, and font sizes meeting all floors (`>= 50 px` headline, `>= 30 px` body, `>= 28 px` sticky, `>= 24 px` label).
5. **Four languages:** Test `en`, `zh`, `ja`, and `ko` briefs with OFL fonts and verify zero missing glyphs (`tofu`), clean kinsoku / keep-all line breaks, and natural pacing.
6. **Companion deliverables:** Verify `caption-and-alt.md` has a hook line `<= 125` chars, 3–5 hashtags, Threads draft `<= 500` chars, exact per-slide alt text count, and Meta AI disclosure / manual publishing notes.
7. **Error boundaries:** Confirm missing handle, over-length caption, engagement bait, unverified statistics, or low-contrast `--accent` fail with exit code `1` and leave zero partial output files.
