---
name: short-video-motion-screen-recording-callouts
description: "把自己的录屏做成带放大、聚光和步骤标注的教程视频，并提醒打码隐私。Turn your own screen recording into a zoomed, spotlighted, step-by-step tutorial video with privacy masks."
license: Apache-2.0
compatibility: "Python 3.9+, FFmpeg with libx264 and AAC, FFprobe, Google Chrome or Microsoft Edge, and the fonts in references/fonts.md. Tested on Windows 11; macOS paths are supported but not yet verified."
metadata:
  pack: short-video-motion
  version: "0.9.1"
  author: Skilland
---

# Screen Recording Zoom & Callouts

Turns a screen recording the user made into a tutorial video: the camera pushes in on each step, the target is spotlighted, the step list ticks off as each action lands, and captions run along the bottom. It also delivers an SRT per canvas, one PNG card per step, an overview card and a Markdown help article. Private details are masked before any zoom, only where the user agreed.

## When to use

- Use: "Turn this recording into a tutorial", "Zoom in on where I click and number the steps", "Make a 9:16 version of my product demo with captions", "Blur my email in this screen capture and add callouts".
- Do not use: recording the screen (the user records it), editing live-action footage, adding music or voiceover (the recording's own sound is kept as is), or translating a voice track.

## First run: check the tools

```text
python "<skill folder>/scripts/render.py" --check-env --preset studio-spotlight --lang en
```

It needs: Python 3.9+ (runs the scripts), FFmpeg with libx264 and AAC (applies masks, reads frames, encodes MP4), FFprobe (reads size, frame rate, length, rotation), Chrome or Edge (draws frames and cards headless), and the style's fonts (see `references/fonts.md`). FFmpeg is also found in common install folders (WinGet, Scoop, Chocolatey, `D:\Programs\*ffmpeg*\bin`, Homebrew); pass `--ffmpeg`, `--ffprobe`, `--browser` or `--fonts-dir` (repeatable) to use a copy elsewhere. Fonts are looked up in the system font folders, in `fonts/` inside the workspace and in each `--fonts-dir`. These options are not remembered: pass the same ones to every later command of the job (`--render` checks the fonts again).

If Python itself is missing, check the rest from the terminal before guiding the install:

```text
Windows:  where python & py -3 --version & where ffmpeg & where ffprobe
          dir "C:\Program Files\Google\Chrome\Application\chrome.exe" "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
          dir C:\Windows\Fonts\Inter* "%LOCALAPPDATA%\Microsoft\Windows\Fonts\Inter*"
macOS:    which python3 ffmpeg ffprobe; ls "/Applications/Google Chrome.app" "/Applications/Microsoft Edge.app"
          ls ~/Library/Fonts /Library/Fonts | grep -i -E "inter|plex|kalam|lexend|noto"
```

## Run locally

Help, the introduction and static previews can be opened directly. Before inspecting the recording or rendering, run this in the buyer's personal workspace (keep the current folder there; point at the installed Skill). Do not read the brief, open the recording or start rendering before it succeeds.

Supported first: Codex and Cursor on Windows; macOS and Claude Code on Windows are not yet verified. Keep the task ID it prints and pass it to every command of this job (inspect, mask preview, plan, stills, render, other canvases, fixes to the same brief):

```text
python "<skill folder>/scripts/render.py" --render brief.json
```

## What you need

| Input | Needed | If missing |
|---|---|---|
| The screen recording (MP4, MOV, MKV or WebM, landscape best) | Yes | Ask for it. Do not record the user's screen. |
| What each step does, in order | Yes | Use the user's notes or narration. If they gave none, propose steps from `--inspect` (scene changes and frames) and show the table for confirmation. |
| When each click happens and where the target is | Yes | Read both from `--inspect` frames (boxes from the 100 px grid). Mark them `"source": "agent_confirmed"` and get one confirmation of the whole table. |
| Product name, guide title, version | Title yes | Suggest a short title from the steps ("Set up a watering reminder"); product and version may stay empty. |
| What must be hidden | Yes, by asking | Always run the privacy pass below. Never assume nothing is private. |
| Style, canvases, caption language | No | Studio Spotlight, both 16:9 and 9:16, English; captions from the step titles. |
| Narration script or SRT | No | Captions use the step titles. A given script or SRT is used verbatim, only split into lines. |
| Brand colour or logo | No | The style's palette. A brand accent keeps its hue and only changes lightness for contrast. |

## Steps

1. Ask what the user wants (recording, steps, style, canvases, language) in one message, then run `--check-env` with that style and language. Then `--check-env`. If the user later switches style or language, run `--check-env` again with the new values; `--render` also stops with exit code 2 and lists the fonts when one is missing, and after installing you run it again with the same task ID.
2. `--inspect RECORDING writes gridded frames (1 per second by default; add `--at 1.4,3.4` for exact moments and `--every 0.5` for fast recordings) and `inspect.json` (size, length, audio, scene changes, whether each style can zoom). Look at the frames. Read each target as `[x, y, w, h]` in recording pixels from the grid, slightly larger than the control. Scene changes only catch big changes (a page or dialog opening or closing); for key presses, drags, typing and small highlights, run `--inspect` again with `--every 0.25` or `--at` around each step. `t_click` is the last frame before the screen reacts, while the control is still visible; `t_result` is the first frame that shows the result. For a drag, give `from` (where it is picked up) and `target` (where it is dropped); the camera keeps both in view.
3. Privacy pass (read `references/privacy.md`). Look at every gridded frame, not just the step frames. List each candidate with its time range: email addresses, names, phone numbers, addresses, account IDs, API keys and tokens, passwords, notifications and chat pop-ups, unrelated browser tabs and bookmarks, file paths with user names, calendar entries, webcam faces. Ask the user which to hide and how (mosaic or solid). Add a mask only for what they agreed (`"confirmed": true`); list the rest as unconfirmed. Then run `--mask-preview brief.json` and show the frames; adjust boxes or times until the user is satisfied. Record `privacy_review` with the number of frames you inspected and `"user_answered": true`.
4. Write `brief.json` (`references/brief-format.md`). Show the step table (number, title, time, kind, box) and the masks to the user once.
5. Optional: `--plan brief.json` checks timings, camera moves and captions without rendering. Then `--render brief.json --stills 2,6.5,15` draws a few frames and all step cards in under a minute; look at them before the full render.
6. `--render brief.json On a recent 16-thread PC it takes about 7–14 s per second of video per canvas, depending on what else is running (an 18 s guide in two canvases: about 4–9 minutes); tell the user before starting a long one. Exit code 1 means a check failed (listed at the end and in `delivery-notes.md`): fix the brief (shorter title, a box, a time) and run again with the same task ID.
7. Open the results before delivering: play each MP4 through with sound (if you cannot listen, check that it decodes to the end and that its sound level matches the recording, and ask the user to listen), read `delivery-notes.md` and `project/checks.json`, look at the cards. `render.html` puts everything on one page.

## Output

In the output folder (default `output/` next to the brief):

```text
<guide-title>-16x9.mp4, <guide-title>-9x16.mp4   named after guide_title (any language); H.264 High, 30 fps, AAC (up to 160 kbps) from the recording's own sound
<guide-title>-16x9.srt, <guide-title>-9x16.srt   captions timed to each video
cards/step-01.png … cards/overview.png           1920×1080 step cards and a one-page overview
help.md                                          help-centre article with the cards and steps
delivery-notes.md, render.html                   choices made, checks, a review page
project/                                         steps, camera plan, masks, colours, checks (to redo or fix)
```

`stills/` (from `--stills` runs) is not part of the delivery and is left in place; leave it out when handing over the folder. `pids.txt` in `project/`, `inspect/` and `mask-preview/` lists the browser processes the run started (all closed when it ends).

Languages: captions, step texts and cards in English, Chinese, Japanese or Korean (`lang`). Talk to the user in their language; the deliverable follows `lang`.

## Styles

| Style | Look | Variants |
|---|---|---|
| `studio-spotlight` (default) | Dark canvas, warm accent, soft spotlight with a feathered dim, step rail that ticks off | A Rail Card, B Floating Chip (chosen for 3 steps or fewer), C Magnifier (chosen automatically when the recording is too small to zoom) |
| `blueprint-annotator` | Grid paper, blueprint ink, framed plate, orthogonal leaders, a procedure column with checkboxes | A Procedure Column, B Route Line |
| `marker-coach` | Warm paper, hand-drawn marker loops and arrows, sticky notes with tape and highlighter, hard cuts | A Note Column, B Full-Screen Marker |

`seed` picks the variant, palette, recap style and click marks reproducibly; change it to get a different combination. Details and timings: `references/styles.md`.

## Quality checklist (check before delivering)

- [ ] Every step's target is fully in view, and the spotlight or mark lands on it at the click (the tick lands on the result frame).
- [ ] Every mask the user confirmed is applied for its whole time range, before zoom (`checks.json` → masks all `ok`); unconfirmed candidates are listed in `delivery-notes.md`.
- [ ] Captions: at most 2 lines, no line over the limit, each cue 1–6 s, no orphan word; SRT times match the video.
- [ ] No text is cut off (`checks.json` → `fit` is empty).
- [ ] Camera: no zoom above 1.5 output px per recording px; moves at least 1.2 s apart.
- [ ] Each MP4 plays to the end with the original sound; length = recap + recording (+ agenda when on).
- [ ] Step titles, product name and version match what the user gave; nothing invented.

## Common mistakes

- Boxes read from a downscaled frame: always convert to recording pixels (the grid labels are recording pixels).
- Taking `t_click` from narration, or from the frame where the screen already changed: use the last frame before the reaction (the control is still there for the spotlight), and the reaction itself as `t_result`.
- A drag with only its drop box as `target`: add `from`, or the camera may push in on the drop area and lose the item being dragged.
- Masking only the frame where a secret first appears: check the full time range, including when it scrolls or moves (use `keyframes`).
- More than 9 steps in one video: split into parts by feature and render each part with the same task ID.
- Promising a zoom on a small recording: `inspect.json` says whether each style can zoom; Studio Spotlight switches to the magnifier by itself.

## References (read when needed)

- `references/brief-format.md`: every brief field, with a full example. Read when writing the brief.
- `references/privacy.md`: the privacy pass, what to look for, how to word the question, mask modes. Read before step 3.
- `references/fonts.md`: fonts per style and language, official download pages, what happens when one is missing. Read when `--check-env` lists a font.
- `references/styles.md`: the three styles, variants, timings and how `seed` chooses. Read when the user asks about looks or wants changes.

## Scripts

- `scripts/render.py`: the entry point. `--check-env`, `--check-env`, `--inspect`, `--mask-preview`, `--plan`, `--render` (with `--stills`, `--out`, `--workers`, `--keep-work`); `--help` lists all options.
- `scripts/callouts_plan.py`: reads and checks the brief, step timing, camera plan, captions and colour contrast.
- `scripts/callouts_draw.py`: draws each frame, the cards and the recap for the three styles.
- `scripts/callouts_tools.py`: finds FFmpeg, FFprobe, the browser and fonts; applies masks; captures pages; checks masks.
- `scripts/_skill_environment.py`: the shared offline tool check used by `--check-env`.
- `assets/styles/studio-spotlight.json`, `assets/styles/blueprint-annotator.json`, `assets/styles/marker-coach.json`: colours, type sizes, layouts and motion timings for each style.

## Boundaries

- All processing is local; it only reads the recording, brief, optional SRT and logo, and writes the output folder. The, uses only the fixed endpoint above.
- It does not record the screen, add music, generate voice, or upload anything. Masks hide pixels only; spoken words in the audio are not changed (say so if the narration mentions something private).
- It never masks or reveals anything the user has not confirmed, and never invents steps the recording does not show.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
