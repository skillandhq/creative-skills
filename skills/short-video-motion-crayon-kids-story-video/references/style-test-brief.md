# Crayon Kids Story Video — 12-Point Style Test Brief

Verify every full render against these 12 checkpoints:

1. **Warm paper ground:** Cold-press drawing paper tooth and subtle mottle visible without muddy contrast; 4-color wavy crayon top ribbon cleanly frames the top edge.
2. **Waxy crayon borders:** Every story card uses jittered wax-crayon SVG borders (`#ck-wax-rough`) plus dry-paper stipple overlay — zero sterile plain rectangles.
3. **Typography loaded:** `Fredoka`, `Baloo 2`, `Nunito`, `Patrick Hand` (and `Noto Sans SC/JP/KR` for CJK) load cleanly with zero missing glyphs (`ready: true`).
4. **WCAG contrast & accent calibration:** Body charcoal ink `>= 13:1`; custom `--accent` automatically calibrated to `>= 4.5:1` on paper; `accent_max_share <= 0.24`.
5. **Dual aspect geometry:** Both `16:9` (1920×1080) and `9:16` (1080×1920) keep all text strictly inside safe areas (`pages_with_issues: 0`).
6. **All 6 layouts verified:** `story_cover`, `picture_page`, `wonder_fact`, `two_sides`, `three_steps`, and `story_end` each preserve clean spacing and prop zones.
7. **Original character & prop quality:** Built-in crayon characters and props show friendly shapes, colored-pencil warmth, zero text inside illustrations, and zero overlap with text.
8. **Four-language SRT & CJK typography:** `en`, `zh`, `ja`, and `ko` render with strict kinsoku, Korean `keep-all`, zero single-character CJK orphan lines, and reading-speed-calibrated SRT dwell times.
9. **Fact-source compliance:** Strict MP4 mode blocks unsourced factual claims; `--plan-only` draft stamps `TO CONFIRM` and lists items in `sources.md`; `story_end` holds `>= 4.0 s`.
10. **Child portrait, IP & audio guards:** Real child portrait references, copyrighted third-party characters, unconfirmed custom images, and unconfirmed audio tracks are blocked cleanly before rendering.
11. **Single-scene re-render cache:** Editing scene N and re-running with `--scene N --reuse-from` re-renders only scene N while reusing all unchanged cached scene clips.
12. **Graceful FFmpeg fallback & playback:** `--plan-only` / `--no-video` delivers full storyboard, SRTs, sources, covers, keyframes, and interactive `preview.html`; full MP4s play smoothly at 30 fps H.264 BT.709 with silent default (`has_audio: false`).
