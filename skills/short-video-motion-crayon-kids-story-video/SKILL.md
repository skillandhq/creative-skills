---
name: short-video-motion-crayon-kids-story-video
description: "蜡笔童趣故事短片：把故事或讯息做成 30–90 秒 16:9 和 9:16 蜡笔童趣短片，附分镜表、四语字幕、出处清单、封面与离线预览。Turn a story into a 30-90 s Crayon Kids video in 16:9 and 9:16."
license: Apache-2.0
compatibility: "Python 3.9+ with Pillow 9.1+ (FreeType); Google Chrome or Microsoft Edge (headless, offline); FFmpeg with libx264 (optional when using --plan-only or --no-video); free SIL OFL fonts for the chosen language. Verified on Windows; macOS and Linux paths included."
metadata:
  pack: short-video-motion
  version: "0.9.0"
  author: Skilland
---

# Crayon Kids Story Video

Turns a story, children's science explainer, classroom mini-lesson, or heartwarming message (3–8 scenes with fact sources) into a 30–90 second **Crayon Kids** animated story video kit in both `16:9` (1920×1080) and `9:16` (1080×1920). Every frame layers warm cold-press drawing paper, a 4-color wavy crayon top ribbon, hand-drawn wax-crayon borders with colored-pencil wash accents, chunky rounded kid-friendly typography (`Fredoka`, `Baloo 2`, `Nunito`, `Patrick Hand`, plus CJK `Noto Sans SC/JP/KR`), and 28 original friendly code-drawn crayon characters and storybook props — brought to life with storybook page-turn slides, progressive wax-crayon border reveals, spring bounce-in characters, and playful 5 fps boiling-line micro-wobble. No image generation model is required.

One run delivers `16:9` and `9:16` H.264 BT.709 MP4 videos (silent by default, ready for voiceover or commercially licensed audio), `storyboard.md` and `storyboard.csv`, timed SRT subtitles (`en`, `zh`, `ja`, `ko`), `sources.md` fact-source verification sheet, `cover-*.png` and per-scene keyframe PNGs, an offline interactive `preview.html` player, and a reusable `project/` folder supporting `--scene N` single-scene re-renders. Without FFmpeg, `--plan-only` (alias `--no-video`) outputs the complete storyboard, SRT captions, sources list, cover and keyframe PNGs, and `preview.html`.

## When to use

- Use: "Turn this 5-scene spring seed story with three botanical citations into a 42-second Crayon Kids story video in 16:9 and 9:16 with English, Chinese, Japanese, and Korean SRT subtitles", "把这期少儿科普故事做成蜡笔童趣风格的 45 秒横竖屏短片，附分镜、出处清单和四语字幕", "Edit scene 3 of my crayon storybook video and re-render only scene 3".
- Do not use: live-action talking-head edits, screen recordings, films longer than 90 seconds, unsourced factual claims, real child portraits, or copyrighted third-party characters.

## First-time tool check

```text
python "<skill folder>/scripts/render.py" --check-env --lang en
```

Add `--plan-only` (or `--no-video`) to check without requiring FFmpeg. If Python itself is missing, test `py -3 --version` (Windows), `python3 --version`, or `python --version`; report that Python 3.9+ is needed and that no task has counted yet.

When `--check-env` exits with code 2, tell the user every missing item at once by name and purpose in their conversation language, and state:

After the user agrees, install missing items in a separate step (reusing existing installations where available) or guide manual installation from `references/fonts-and-tools.md`, then re-run `--check-env` in the same workspace until it passes.

## Run locally

Use `codex`, `cursor`, or `claude-code` for `<agent>` (or `unknown` if unsure). First release is verified for Codex and Cursor on Windows; macOS combinations and native Windows Claude Code are not yet verified.

Keep the returned task ID for all renders, aspect variants, single-scene re-renders, and revisions of this same story:

```text
python "<skill folder>/scripts/render.py" --brief story.json --out story-out
```

## Information needed

| Information | Required | If missing |
|---|---|---|
| Story brief or 3–8 scene script/outline | Yes | Ask the user; never invent subject facts |
| Sources for every factual claim, statistic, year, or study | Yes for facts | Block final MP4 or run `--plan-only` draft with `TO CONFIRM` stamps |
| Language (`en`, `zh`, `ja`, `ko`) and extra subtitle languages | No | Default to brief language (`en` if omitted) |
| Palette (`drawing-pad`, `cream-sketch`, `sky-notebook`), `--accent`, `--seed` | No | Default `drawing-pad`, seed `0` |
| Audio track | No | Silent by design; user audio requires `audio.license_confirmed: true` |

## Steps

1. Run `--check-env` for the chosen `--lang` (plus `--plan-only` if FFmpeg is unavailable). Once ready, run `--check-env` and keep the task ID.
3. Optional quick draft: run with `--plan-only` using the same to inspect `storyboard.md`, `sources.md`, `cover-*.png`, and `preview.html` before encoding video.
4. Render full `16:9` and `9:16` MP4 videos with the same. Use `--scene N --reuse-from <prev-out>` (or `--allow-existing`) to edit and re-render a single scene while reusing unchanged cached clips. Use `--excerpt-seconds 18` to also export a compact `<= 20 s` preview MP4.
5. Inspect `render-report.json`, `sources.md`, cover PNGs, and full playback of both MP4s against the quality checklist below before delivering.

## Output

```text
story-out/
  story-16x9.mp4  story-9x16.mp4        H.264 BT.709 yuv420p, 30 fps, faststart, silent by default
  excerpt-16x9.mp4 excerpt-9x16.mp4     optional compact preview clip when --excerpt-seconds is used
  cover-16x9.png  cover-9x16.png        opening crayon storybook cover for each aspect ratio
  keyframes/<aspect>/scene-01.png ...   settled crayon storybook keyframe PNG per scene
  captions-16x9.srt captions-9x16.srt   timed SRT captions (plus extra -<lang>.srt when requested)
  storyboard.md   storyboard.csv        scene timing, layout, props, sources, and narration table
  sources.md                            verified source list and fact-to-scene mapping
  preview.html                          offline interactive browser player (16:9 & 9:16)
  render-report.json                    layout audit, accent share, clip metrics, reuse stats
  project/                              project.json and cached per-scene MP4s for --scene re-renders
```

## Quality checklist

- [ ] Every factual claim, date, and number maps to a registered source in `sources.md`; `needs_source` is empty; the closing `story_end` spread holds at least 4.0 seconds.
- [ ] Zero real child portraits and zero copyrighted third-party characters appear in props, custom images, or copy.
- [ ] `layout_audit.pages_with_issues` is `0` for both `16:9` and `9:16`: zero clipping, zero text overlap, zero CJK orphan lines, and all captions clear platform safe zones.
- [ ] `accent_max_share` stays within `0.24` and custom accents pass `>= 4.5:1` paper contrast calibration.
- [ ] Watch both MP4s end to end (or play `preview.html` in `--plan-only` mode) to verify page-turn slides, wax-crayon border reveals, 5 fps character micro-wobble, and readable captions.

## References

- `references/style-spec.md`: written Crayon Kids Story visual and motion specification.
- `references/style-test-brief.md`: 12-point style verification checklist.
- `references/brief-format.md`: complete JSON schema for all 6 storybook layouts and multi-language subtitles.
- `references/props.md`: catalog of 28 original code-drawn crayon characters and storybook props.
- `references/fonts-and-tools.md`: SIL OFL font download pages (`en`, `zh`, `ja`, `ko`) and FFmpeg setup.

## Scripts and Assets

- `scripts/render.py`: formal entry point (`--check-env`, `--check-env`, `--plan-only`/`--no-video`, `--scene`, `--excerpt-seconds`).
- `scripts/ck_plan.py`: brief validation, fact-source enforcement, child/IP/audio safety guards, SRT/storyboard/sources writers.
- `scripts/ck_props.py`: 28 original code-drawn crayon characters and storybook props plus crayon doodles and ribbons.
- `scripts/ck_render.py`: headless Chrome/Edge crayon storybook layout & audit, lossless RGBA compositing, 30 fps FFmpeg encoder, HTML preview builder.
- `scripts/sk_env.py`, `scripts/sk_fonts.py`, `scripts/sk_browser.py`, `scripts/sk_layout.py`, `scripts/sk_ffmpeg.py`, `scripts/sk_workspace.py`: offline environment, font, browser, layout, FFmpeg, and staging helpers.
- `scripts/_skill_environment.py`: framework tool-check and local execution components.
- `assets/styles/crayon-kids-story.json`: style tokens; `assets/crayon-art.js`: procedural wax-crayon borders and layout audit; `assets/player.html`: offline preview template; `assets/example-brief.json`: minimal runnable sample brief.

## Boundaries

- Does not generate raster images, voices, or music; does not invent facts or citations; does not upload to any platform.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
