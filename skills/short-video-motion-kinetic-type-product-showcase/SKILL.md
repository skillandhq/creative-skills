---
name: short-video-motion-kinetic-type-product-showcase
description: 动态大字商品展示动效：给商品实拍和卖点，出 15–30 秒大字卡点短视频（9:16/1:1/3:4/16:9）、分镜表和字幕。Kinetic-type product films from your photos and selling points, with storyboard and captions.
license: Apache-2.0
compatibility: Python 3.9+ with Pillow 9.1+. MP4 export needs Google Chrome or Microsoft Edge and FFmpeg with libx264; without them --preview-only still gives storyboard, captions and the interactive preview. Fonts Anton and Barlow Condensed (plus Noto Sans SC, JP or KR for zh, ja, ko) installed or in ./fonts. Each task needs an internet connection to Skilland.
metadata:
  pack: short-video-motion
  version: "0.9.0"
  author: Skilland
---

# Kinetic Type Product Showcase Motion

Turns real product photos and one to four selling points into a fast kinetic-type film: giant bold words slam, rise and wipe in on the beat, and the product photo shows through, between and behind the type. One run gives 15 to 30 second MP4 files in up to four ratios, a storyboard, caption files and an audit report.

Use it when a seller has a new product, a few photos and a price, and wants a loud, typographic showcase film for short-video feeds or a marketplace listing. It does not invent product images, write voice-over audio, add music by itself, or publish anything; the user uploads the files by hand.

## Run it in three steps

Run every command from the user's workspace folder, with the path to this skill's `scripts/render.py`.

1. Check tools (offline, reads no material, sends nothing, not counted):

   `python -B scripts/render.py --check-env --lang en`

   `python -B scripts/render.py --check-env --lang en`

3. Build the films with the same task id:

   `python -B scripts/render.py --brief brief.json --out out/kumo-q1`

The, needs a connection every time. If the check is refused or the network is down, the run stops before any material is read and nothing is written. Fixing a brief and running again with the same does not count again.

To review before the long render, add `--preview-only`: it writes the storyboard, captions, audit and one `preview-timeline-<ratio>.html` per canvas (drag, change speed, step frames, toggle the safe zone) and needs neither browser nor FFmpeg. When the user is happy, rerun without the flag and with the same task id.

## What you need from the user

- At least one real photo of the product (JPG, PNG or WebP, 600 px or more per side), up to six. The first photo is the hero.
- Brand, product name, a hook line, one to four selling points (headline, optional sub line, optional figure with its basis), optional price, optional call to action.
- Confirmation that the photos show the item being sold (`photosShowActualProduct: true`). Drawn or generated images must be marked `kind: "render"`; they get an on-screen label.

Write the brief as JSON; every field is described in `references/brief-format.md`, and `assets/brief.example.json` is the brief behind the public sample. Ask only for what is missing and changes the result: photos, the figures' basis lines, the price basis. Do not make up figures, prices or test conditions.

## Options

| Option | Meaning |
|---|---|
| `--lang en\|zh\|ja\|ko` | Language of the film and documents. Pass it to `--check-env` and `--check-env` too so the right fonts are checked. |
| `--mood volt\|blaze\|cobalt` | Three moods of the one Kinetic Type style: acid lime on black, hot orange on black, cobalt blue with white. |
| `--ratios 9:16,1:1,16:9` | Any of `9:16`, `1:1`, `3:4`, `16:9`, or `all`. Each ratio has its own layout, not a crop. |
| `--bpm 120` | Tempo, 88 to 152. Cuts and word hits sit on the beat. |
| `--duration 22` | Target length in seconds (15 to 30) instead of `--bpm`. |
| `--accent #RRGGBB` | Brand accent; it is adjusted when needed so text on it reaches 4.5:1. |
| `--audio file --audio-licence-confirmed` | The user's own or licensed voice-over or music. Default is a silent film. |
| `--fps 30\|24`, `--crf 18` | Frame rate and H.264 quality. Re-exporting is local. |
| `--browser`, `--ffmpeg`, `--fonts-dir` | Paths when tools or fonts are not found automatically. |
| `--dump-core-io <dir>` | Saves the exact plan request and reply for support. |

To follow a recorded voice-over, put the shot start times in `rhythm.cues` and, per selling point, the moment each headline part is spoken in `hitTimes`; see `references/brief-format.md`.

## What you deliver

In the output folder:

- `kinetic-9x16.mp4`, `kinetic-1x1.mp4`, `kinetic-3x4.mp4`, `kinetic-16x9.mp4` (the requested ratios): H.264, yuv420p, 30 or 24 fps, silent unless the user supplied audio.
- `storyboard.md` and `storyboard.csv`: shot table with times, beats, on-screen text, photo slot, word hits, motion and voice-over line.
- `captions.srt` and `captions.vtt`: one caption per shot, from the voice lines in the brief or the on-screen copy.
- `preview-timeline-<ratio>.html`: self-contained interactive preview.
- `stills/<ratio>/`: one PNG per shot for quick review.
- `audit-report.json` and `audit-report.md`: guards, contrast, safe-zone and size figures, claims with their basis, price maths, layout audit and video facts.

After the run, open at least one still per ratio and the audit report, tell the user what was produced, and pass on every note the command printed. Remind the user to check the marketplace's current video rules before uploading.

## Guards that stop a run

The plan is refused, with a code and the field to fix, when:

- no product photo is supplied, or the user has not confirmed the photos show the real item;
- copy uses absolute wording (best, No. 1, 最佳, 第一, 最高, 최고 and similar) or medical and efficacy claims;
- a figure or a comparison has no `basis` line, or a struck-through price has no `originalBasis`;
- price maths do not add up (saving, percentage, original not higher), or dates are invalid or out of order;
- audio is supplied without the licence confirmation;
- the film would run outside 15 to 30 seconds, the tempo is outside 88 to 152 bpm, cuts fall closer than 1.5 seconds, or more than three full-frame changes land in one second;
- text cannot be set at the minimum size inside the platform safe box.

Report the codes and messages to the user in their language and fix the brief together; never reword a claim to slip past a guard. Details are in `references/compliance.md`; the look is specified in `references/style-spec.md`.

## Fonts

Display type is Anton, labels are Barlow Condensed, and Chinese, Japanese and Korean use Noto Sans SC, JP or KR. Fonts are not bundled. `references/fonts.md` lists the official download pages; put the files in `./fonts` inside the workspace or pass `--fonts-dir`. When a substitute face is used, sizes are re-fitted and the audit report says so.

## Privacy

The text of the brief (brand, copy, figures, price) and the pixel size of each photo are sent over HTTPS to Skilland to compute the plan. They are processed in memory only, not stored, not logged and not used for AI training. Photos, audio and rendered video never leave the computer; all drawing and encoding is local.

## Files in this skill

- `scripts/render.py`: the entry described above.
- `scripts/core/__init__.py`, `scripts/core/assemble.py`, `scripts/core/guards.py`, `scripts/core/rhythm.py`, `scripts/core/scenes.py`, `scripts/core/stage.py`, `scripts/core/textfit.py`, `scripts/core/tokens.py`, `scripts/core/docs.py`: the planning core (guards, beat grid, layouts, keyframes, documents).
- `scripts/_export_snapshots.py`: exports reference cases of the planning core for maintenance.
- `scripts/sk_motion.py`: lint, interactive preview and frame-exact compositing.
- `scripts/sk_assets.py`, `scripts/sk_browser.py`, `scripts/sk_env.py`, `scripts/sk_ffmpeg.py`, `scripts/sk_fonts.py`, `scripts/sk_workspace.py`: local helpers for photo slots, the browser, tool discovery, FFmpeg, fonts and safe output folders.
- `scripts/_skill_environment.py`: and environment check.
- `references/brief-format.md`, `references/style-spec.md`, `references/compliance.md`, `references/fonts.md`: brief fields, style rules, guard details, font sources.
- `assets/brief.example.json`: the sample brief.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
