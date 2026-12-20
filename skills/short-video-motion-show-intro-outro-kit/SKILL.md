---
name: short-video-motion-show-intro-outro-kit
description: "给节目做整季沿用的片头、片尾、人物条和章节卡，透明叠加。Show package from a show name and host: 5 s intro, outro, lower thirds and chapter cards as MP4, transparent WebM and PNG sequences."
license: Apache-2.0
compatibility: "Python 3.9+ with Pillow. FFmpeg with libx264, libvpx-vp9 and png (prores_ks for --mov). Chrome or Edge (headless, networking off). Free fonts listed in references/fonts.md. Tested on Windows."
metadata:
  pack: short-video-motion
  version: "0.9.0"
  author: Skilland
---

# Show Intro & Outro Kit

Turns a show name and host (plus guests, chapters and an optional brand colour) into a matching package for
a podcast, video series or channel: a 5 s intro, an outro, a lower third per person, chapter cards and an
optional corner bug, in 16:9 and 9:16, in one of three locked looks. Overlays come as transparent WebM and
PNG sequences that sit on the user's own footage; full-frame parts also come as MP4. Every element is
checked frame by frame (safe area, contrast on bright and dark footage, alpha edges) before it is handed
over, and the look is saved so every episode of the season matches.

## When to use

- Use: "Make an intro and outro for my podcast 'Second Draft', host Mara Quill", "I need lower thirds for my
  two guests and chapter cards for this episode", "Same package as last episode, new guest and chapters",
  "Name bars in Chinese and English for my channel", "Transparent overlays I can drop into Premiere or
  DaVinci Resolve".
- Not for: editing or cutting the episode, captions for the whole talk (use a caption skill), logo design,
  music or sound effects (the kit is silent), 3D or particle-heavy openers, copying the packaging of an
  existing TV show or channel.

## Check the tools first

Needs Python 3.9+ with Pillow, FFmpeg with the libx264, libvpx-vp9 and png encoders (plus prores_ks only
for `--mov`), Google Chrome or Microsoft Edge (used headless with networking turned off to set the type),
and the fonts of the chosen look and languages (`references/fonts.md`). FFmpeg is found on PATH and in
common install folders (for example `C:\ffmpeg\bin`, `D:\Programs\ffmpeg-*\bin`, WinGet, Scoop,
Chocolatey, Homebrew); pass `--ffmpeg PATH` for another location and `--browser PATH` for another browser.
Fonts are found in the system and user font folders, a `fonts/` folder in the workspace, or `--fonts-dir`.

If `python` is not found, try `py -3 --version` (Windows) or `python3 --version` (macOS, Linux), and use the
command that reports 3.9 or newer. If none of them works, Python itself is missing: check the other items
without it (`ffmpeg -version` or the folders above, Chrome or Edge in its usual install folder, the fonts in
`references/fonts.md` in the system font folders), list everything that is missing in one message as below,
and offer to install Python 3.9+ first (Windows `winget install --id Python.Python.3.13 -e` or the
installer from python.org; macOS `brew install python`; Linux the distribution's `python3` package).

service and does not count as a task. Pass the look and every language that will appear in the names and
titles, so the right fonts are checked:

```text
python "<skill folder>/scripts/render.py" --check-env --preset broadcast-desk --langs en,zh
```

When something is missing, tell the user every missing item and what it is for in one message, in the
After the user agrees, install the missing items as a separate step, reusing existing installs where
possible:

- FFmpeg: Windows `winget install --id Gyan.FFmpeg -e`, or download an "essentials" or "full" build from the
  official FFmpeg download page and unzip it; macOS `brew install ffmpeg`; Linux the distribution's `ffmpeg`
  package.
- Pillow: `python -m pip install --user pillow`.
- Browser: Google Chrome or Microsoft Edge from the vendor's site (Edge is already on Windows 10 and 11).
- Fonts: download each family from the official page in `references/fonts.md` and install it, or copy the
  files into `fonts/` in the workspace (no administrator rights needed).

The check also confirms that the output folder (`--out`, or the current folder) can be written to; if not,
suggest a folder in the user's own workspace. Keep the original request, workspace and tool paths, run
`--check-env` again, and continue when it passes.
Without FFmpeg or a browser the skill can still write the timing sheet, text table, cue file and an HTML
preview: add `--storyboard-only`. The bundled scripts use the network only for the, .

## Run locally

Help, the introduction and the static previews can be opened directly. Before reading the user's show
details, brand file or footage, run this from the buyer's own workspace (keep the current directory in the
workspace; the script path points to the installed skill):

If the current folder cannot be written to, it stops before the, and nothing is counted.

First release is verified on Windows with Codex and Cursor; macOS and native Windows Claude Code are not yet
verified. Use the agent category you are, or `unknown`.

Keep the task ID it prints. Use it for this episode's run, both aspect ratios, partial re-renders with
`--only` and fixes to the same show details:

```text
python "<skill folder>/scripts/render.py" --show show.json --preset broadcast-desk --langs en
```

server's deduplication period.

The first run needs the network; the Agent may ask you to allow it once. The licence component sends only
the licence number, skill identifier, version, a random task ID, the agent and system category, and a random
footage, file names, paths, prompts, outputs, the computer name and their hashes stay on this computer.

hours after the last online approval for standard membership, up to 30 days for single purchases, grants or
lifetime membership. For a first use, or once that period is over, connect and retry. On an explicit refusal
the task stops at once. After expiry renew and retry; for rate limits or the daily cap retry at the time
given. If you think a licence was disabled by mistake, use the report form on the Skilland website ("Other
issue") to request a review; if a new number is issued, reinstall from your own account.

`.gitignore` containing only `*`. Do not add that folder to version control, ZIP files, outputs, reports or
shared material. A copy of the skill folder in a new workspace without a record needs the network the first
time.

## What you need from the user

Write the details into `show.json` in the workspace (format and a full example: `references/show-format.md`).

| Item | Required | When it is missing |
|---|---|---|
| Show name | Yes | Ask. Never invent one |
| Host name (and optional title, e.g. "Host and editor") | Yes | Ask. Never invent names or titles |
| Episode number and title | No | Intro shows only the show and host |
| Guests (name, title) | No | One lower third per person given |
| Chapters (titles) | No | No chapter cards |
| Next episode, handle, outro line | No | Outro uses "Thanks for watching" in the show's language (marked as a default) |
| Look | No | `broadcast-desk`; offer the other two (`references/styles.md`) |
| Brand: accent colour, account handle, saved brand file | No | The look's own colours. A brand colour is adjusted until text on it stays at 7:1 |
| A still from the user's footage | No | Lo-fi Studio picks its card brightness from it; all looks add check frames on it |
| Languages | No | Detected from the text; pass every language present with `--langs` |

When key items are missing, list them together in one message with the default you would use, and ask the
user to supply or confirm. Use exactly the names, titles and spellings the user gives.

## Steps

1. Check the tools, then start the licensed task (above). Read the show details only after approval.
2. Write `show.json` in the workspace from what the user gave (copy, never edit the user's own files). For
   a returning show, start from the `show.json` the last run wrote: it keeps the look, variation and card,
   so the new episode matches.
3. Run the formal command with the task ID. Options: `--preset`, `--aspects 16x9,9x16` (default both),
   `--accent #RRGGBB`, `--seed N` (another variation of the same look), `--footage still.jpg`,
   `--card dark|light|dark-keyline` (Lo-fi Studio), `--bug` / `--no-bug`, `--png lower-thirds|all|none`,
   `--mov` (ProRes 4444 copies), `--out FOLDER`. A full run of both aspects takes about 3–6 minutes.
4. If the run stops, explain the reason in plain words and what the user can change (each stop message says
   it): text too long for the plate, a character no installed font draws, a missing field. Fix and re-run
   with the same task ID.
5. Look at `checks/<aspect>/*-four-up.png` (each element over black, grey, white and a checkerboard) and the
   keyframes; open `preview.html` to play the clips over black, grey, white or a checkerboard. With
   `--footage`, also watch `<aspect>/review-reel.mp4` and look at `checks/<aspect>/*-on-footage.jpg`. Check
   them against the quality list below.
6. To change one element (a typo in a guest title, a new chapter name), edit `show.json` and re-run with
   `--only lower-third-02` (names are in `kit-report.json`); the other files stay byte-identical.
7. Deliver the folder and say which file is for what (`TEMPLATE.md` lists them with in and out points).
   Tell the user which editors read which transparent format (`EDITORS.md`).

## Output

In `show-kit-output/<show>/` (or `--out`):

```text
16x9/ and 9x16/
  intro.mp4 / intro.webm            5 s, full frame on the look's background, plus a transparent copy
  outro.mp4 / outro.webm            5 s (or 10 / 20 s with options.outro_seconds)
  lower-third-01.webm + -png/       one per person, transparent, 6 s by default (4.2–11.2 s)
  chapter-01.mp4                    3 s full-frame chapter card
  chapter-01-corner.webm            3 s transparent corner version of the same chapter
  bug.webm                          10 s transparent corner bug (Broadcast Desk default, --bug elsewhere)
  background.png                    the look's background still
  review-reel.mp4                   with --footage: intro, first lower third and chapter corner over the
                                    still, then the outro, as one clip to watch before editing
keyframes/<aspect>/*.png            the hold frame of each element
checks/<aspect>/*-four-up.png       each element over black, grey, white and a checkerboard
show.json                           the show details plus the season look, to reuse next episode
storyboard.md                       element timings, what moves when, durations
text-table.csv                      every on-screen text with element, language and font
text-cues.srt                       the same texts as timed cues, for placing in an editor
TEMPLATE.md                         files, in / out points, how to reuse the package
FONTS.md, EDITORS.md                fonts used and where to get them; which editors read which alpha format
preview.html                        plays every clip over black, grey, white or a checkerboard
kit-report.json                     look, palette, fonts, contrast, every check per element
```

Video is 30 fps, silent. WebM is VP9 with alpha (yuva420p); PNG sequences are RGBA, numbered from 0001.
`--storyboard-only` writes show.json, storyboard.md, text-table.csv, text-cues.srt, TEMPLATE.md and a
static preview.html, and no video.

Output language: talk to the user in their language. On-screen text is exactly what the user gave, in
English, Chinese, Japanese or Korean (mixed per person is fine); default lines follow the show's language.
File and option names stay in English.

## Quality checks (before delivery)

- [ ] The run printed "0 with failed checks"; `kit-report.json` shows `"pass": true` for every element.
- [ ] Names, titles, show name and episode facts are exactly what the user gave; default lines are marked in
      `TEMPLATE.md` and were mentioned to the user.
- [ ] In every four-up the plate edges and text are readable on black, white and checker; no text sits
      directly on footage.
- [ ] Lower thirds stay inside the lower zone and the safe area; the intro's show name holds still at
      least 1.6 s.
- [ ] First and last frames are fully transparent; durations match `storyboard.md` within one frame.
- [ ] Both aspects were rendered when the user publishes both; 9:16 parts avoid the platform's bottom bar.
- [ ] The saved `show.json` was handed over with the package for the next episode.

## Common mistakes

- Typing names from memory: copy them from the user's message; ask when unsure of spelling or romanization.
- Changing the look between episodes: reuse the saved `show.json`; use `--seed` only when the user wants a
  new variation.
- Telling the user every editor reads transparent WebM: most desktop editors do not (see `EDITORS.md`);
  give the PNG sequence or `--mov` instead.
- Shrinking text to squeeze a long title in: the kit stops instead; shorten the title or use a second line.
- Rendering both aspects to fix one guest's title: use `--only`.

## References (read when needed)

- `references/show-format.md`: `show.json` fields, limits and a full example.
- `references/styles.md`: the three looks, when to pick each, variations, brand colours.
- `references/layout-rules.md`: safe areas, lower zone, plate and contrast rules, timing rules.
- `references/editor-alpha-support.md`: which editors read WebM alpha, PNG sequences and ProRes 4444.
- `references/fonts.md`: font families per look and language, official download pages, fallbacks.

## Scripts and assets

- `scripts/render.py`: the formal entry. `--check-env`, `--check-env`, and the full run with.
- `scripts/kit_plan.py`: reads and checks `show.json`, default lines, season look.
- `scripts/kit_styles.py`: look tokens, palettes, contrast fixes for brand colours.
- `scripts/kit_page.py`: lays out text in the browser (measurement, line breaks, sprite sheets).
- `scripts/kit_looks.py`, `scripts/look_broadcast.py`, `scripts/look_marquee.py`, `scripts/look_lofi.py`:
  the elements and motion of each look.
- `scripts/kit_motion.py`: easing and frame compositing of the browser-drawn plates.
- `scripts/kit_encode.py`: FFmpeg encoding (MP4, WebM with alpha, PNG, MOV) and probing.
- `scripts/kit_checks.py`: safe area, contrast, alpha edge and motion checks; four-up sheets.
- `scripts/kit_docs.py`: storyboard, text table, cue file, TEMPLATE.md and preview.html.
- `scripts/kit_tools.py`: finds FFmpeg, the browser and fonts.
- `scripts/_skill_environment.py`: shared environment check used by `--check-env`.
- `assets/styles/broadcast-desk.json`, `assets/styles/marquee-night.json`,
  `assets/styles/lo-fi-studio.json`: the locked numbers of each look.
- `assets/example-show.json`: the example from `references/show-format.md`, a starting point for a new
  show (copy it into the workspace before editing).

## Boundaries

- All processing is local and touches only `show.json`, the optional brand file and footage still, and the
  output folder of this task. The, uses the fixed endpoint above. The browser runs headless
  with networking off and loads only local pages.
- The kit does not edit the episode, add music, design or place logos (the show name is set in type; a logo
  can be added in the editor). It makes packaging for the user's own show, not copies of other shows'
  packaging.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
