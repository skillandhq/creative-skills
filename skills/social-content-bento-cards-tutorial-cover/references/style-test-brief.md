# Style Verification Test Brief (10-Point Checklist)

Use this checklist whenever verifying a new brief or reviewing rendered covers:

1. **Bento Modularity**: Are tiles clearly separated by uniform 16–20 px gutters, 24–28 px rounded corners, and crisp 2 px hairline borders?
2. **Instant Step / Outcome Scan**: Can a viewer identify the step count (`text.badge`) and concrete result (`text.outcome`) in under 1 second at phone list width (`360x202` / `180x320`)?
3. **YouTube Duration Clearance (16:9)**: Is the bottom-right `[1416, 828, 504, 252]` box completely free of text, badges and critical screenshot UI?
4. **Vertical & 3:4 Center Crop Clearance (9:16)**: Do all text tiles stay inside `[128, 296, 752, 944]` and keep `text.main` above the TikTok lower-right rail (`y <= 840`)?
5. **WeChat / RedNote Clearance (3:4)**: Do all cards clear the 72 px outer margins and 140 px bottom strip (`y <= 1300`)?
6. **Theme Integrity**: In both light (`studio-light`, `warm-paper`) and dark (`obsidian-dark`) themes, does the headline achieve `>= 3.5:1` measured small-size contrast?
7. **Screenshot Focus & Redaction**: Is the main UI legible without excessive upscaling (`<= 2.6x`), and are all `redact` and `stranger` boxes visibly blurred?
8. **Four-Language Typography**: Do English, Simplified Chinese, Japanese and Korean render cleanly with zero missing glyphs, zero awkward orphan characters, and balanced line wrapping?
9. **Truthful Tutorial Claims**: Are every cover number traced to `topic`, `steps`, or `facts`, and all clickbait / unverified absolute claims rejected?
10. **Mobile List Simulation**: Does `<slug>_preview-check.png` pass every pixel floor on both light and dark phone list surfaces?
