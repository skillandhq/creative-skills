---
name: short-video-motion-full-page-screenshot-camera-tour
description: "网页长图运镜巡览片：给 1–4 张整页长截图和 3–4 个要点，出 15–40 秒 16:9/9:16 运镜短片、6–8 段镜头、字幕和 3 张展示图。Full-Page Screenshot Camera Tour: a camera tour film from page screenshots."
license: Apache-2.0
metadata:
  pack: short-video-motion
  version: "0.9.0"
  author: Skilland
---

# Full-Page Screenshot Camera Tour / 网页长图运镜巡览片

Give 1–4 full-page screenshots of your own website (desktop or phone captures), mark 3–4 regions worth showing, and write one short title and one sentence for each. Get a 15–40 second camera tour of the page on a light grey workbench, without recording the screen:

| Shot | Recipe id | What the camera does |
|---|---|---|
| 1 | `rise` | The page lies flat on the bench, then stands up until it faces the lens |
| 2 | `skim` | A low pass just above the page, travelling down its length (optional) |
| 3–5 | `visit` | Flies to each region, settles upright, a numbered outline appears and a pointer clicks it |
| 6 | `edge` | The page is turned on its edge and the camera slides along it (optional) |
| 7 | `punch` | A fast push that stops dead on the last region |
| 8 | `reveal` | Pulls back until every page rests on the bench again |

With 3 regions the tour has 7 shots, with 4 regions 8 shots; leaving out `skim` or `edge` gives 6–7. The camera only trucks, tilts and dollies, every move uses the same cubic easing family, and the caption with its number always sits in the lower safe area. Pages get a thin-stroke browser frame, or a phone frame when the capture is narrow.

**Stateless privacy disclosure / 无状态隐私披露：** Only the text of the brief (site name, address, captions, region and mask rectangles as numbers, options) plus the pixel size of each screenshot are sent over HTTPS to Skilland, processed in memory and returned; they are not stored, not logged and not used for AI training. The screenshots, fonts and every rendered file stay on this computer. 简报中的必要文字、矩形坐标与截图尺寸经 HTTPS 加密发往 Skilland，仅在内存即时计算，不存储、不写日志、不用于 AI 训练；截图原件、字体和全部成片始终留在本机。

## Run order

Each task needs a connection to check your local execution at skilland.app. If the check is refused or the network is unavailable, the run stops and leaves no partial files.

1. **Environment check** (offline, reads no material, not counted):

   ```text
   python -B scripts/render.py --check-env [--lang en|zh|ja|ko] [--fonts-dir <dir>] [--ffmpeg <path>] [--browser <path>]
   ```

2. **Start one task** and keep the printed task id:

3. **Frame the regions and let the user confirm them.** Write the brief (see `references/brief-format.md`, sample in `assets/brief.example.json`) with `"regionsConfirmed": false`, then:

   ```text
   python -B scripts/render.py --brief brief.json --out out-preview --preview-only
   ```

   Show `region-check.png` (numbered outlines on the screenshots) and one `preview-timeline-*.html` to the user. Adjust rectangles and captions until the user agrees, then set `"regionsConfirmed": true`.

4. **Render** with the same task id:

   ```text
   python -B scripts/render.py --brief brief.json --out out
   ```

Options: `--lang`, `--style studio|drafting|graphite`, `--ratios 16:9,9:16`, `--duration 15-40` (default 24), `--fps 30|24`, `--skip-shots skim,edge`, `--stop-tilt 0-30`, `--brand-profile <json>` (a `primary` colour, calibrated to at least 4.5:1 on the caption card), `--no-clips`, `--crf 14-28`, `--dump-core-io <dir>`. Dragging the preview, changing playback speed, re-encoding with another `--crf` and cutting the delivered MP4 files do not start a new task.

## What you get

- `tour-16x9.mp4` (1920×1080) and `tour-9x16.mp4` (1080×1920): H.264, yuv420p, 30 fps, silent, captions burnt into the lower safe area.
- `shots/16x9/*.mp4` and `shots/9x16/*.mp4`: the 6–8 shots as separate clips, with numbered outlines and pointer but without the caption bar, ready to post alone or cut into a launch film.
- `captions.srt`: one cue per region (and the closing line), timed to the tour.
- `showcase-01-hero.png`, `showcase-02-map.png`, `showcase-03-stops.png` (1920×1080): hero angle, numbered map with legend, close-ups of every stop.
- `preview-timeline-16x9.html`, `preview-timeline-9x16.html`: single-file interactive previews (scrub, speed, frame step, shot jump, safe-area toggle).
- `region-check.png`, `storyboard.md`, `audit-report.json`, `audit-report.md`.
- `project/`: the brief, working copies of the screenshots (with privacy masks already applied), the camera keyframes per canvas and a short note on rendering again.

## Checks that stop a run

- **Rights:** `rights.ownOrPermitted` and `rights.thirdPartyCleared` must be true. Use your own site or work you may show; photos, logos and fonts inside the page may belong to others. The audit report repeats this reminder.
- **Personal data:** `privacy.personalDataChecked` must be true. List `redact` rectangles for names, emails, phone numbers, order numbers and avatars; they are covered with mosaic on a working copy on this computer before anything is drawn.
- **Region confirmation:** a full render needs `regionsConfirmed: true`; `--preview-only` works without it so the user can look first.
- **Legible text at every stop:** reading stops are upright by default. A stop tilt above 30 degrees, or page text that would land under 11 px on a canvas, stops the run with the region to fix; 11–15 px gives a note. On the vertical canvas a wide desktop region is read with a slow sideways truck instead of being shrunk. Moving shots (up to 77 degrees of tilt) never carry reading tasks; the audit lists tilt and text size for every shot.
- **Caption fit and time:** captions must fit their budget and their time on screen; the browser then measures every caption in the real fonts (no overflow, inside the safe area, at least 24 px on 16:9 and 28 px on 9:16).
- **Size:** more than 160 megapixels of screenshots, a page more than 12 times taller than wide, or a plan above the byte budget returns `JOB_TOO_LARGE` or `PAGE_TOO_TALL` with what to split.

The kit makes files only; uploading and posting stay with you. Details: `references/camera-and-shots.md`, `references/rights-and-privacy.md`.

## Languages

`--lang en|zh|ja|ko` sets the built-in labels (highlight count, document headings, messages). Captions are shown exactly as you write them; line breaking follows each language (strict rules for Chinese and Japanese, word-keeping for Korean). Fonts are not bundled; see `references/fonts.md`.

## How it is rendered

The licensed step returns shot-level camera keyframes and static HTML/CSS/SVG with image slots. On this computer the framed pages, outlines and captions are drawn once in headless Chrome or Edge, then every frame is projected through the camera at `t = frame / fps` and piped to FFmpeg. The interactive preview uses the same keyframes with CSS 3D transforms; the final film adds supersampling, so tilted text is cleaner than in the preview. This kit was checked with headless Chrome and FFmpeg on Windows.

## Files

- `scripts/render.py`: the only entry point.
- `scripts/tour_stage.py`, `scripts/tour_camera.py`, `scripts/tour_extras.py`: local reading of screenshots, privacy masks, region check sheet, plates, frame projection, preview camera, showcase stills.
- `scripts/core/__init__.py`, `scripts/core/assemble.py`, `scripts/core/camera.py`, `scripts/core/layout.py`, `scripts/core/guards.py`, `scripts/core/scenes.py`, `scripts/core/stills.py`, `scripts/core/docs.py`, `scripts/core/texts.py`, `scripts/core/tokens.py`: the licensed planning step (camera recipes, layout, checks, styles, wording).
- `scripts/_export_snapshots.py`: exports reference cases of the planning step for maintenance.
- `scripts/_skill_environment.py`: and environment check.
- `scripts/sk_assets.py`, `scripts/sk_browser.py`, `scripts/sk_env.py`, `scripts/sk_ffmpeg.py`, `scripts/sk_fonts.py`, `scripts/sk_motion.py`, `scripts/sk_workspace.py`: shared helpers (image slots, browser, tool discovery, FFmpeg, fonts, timeline lint and preview, safe output).
- `references/brief-format.md`, `references/camera-and-shots.md`, `references/rights-and-privacy.md`, `references/fonts.md`.
- `assets/brief.example.json`: the brief of the public sample (the Sorrel demo site is fictional; supply your own screenshots).

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
