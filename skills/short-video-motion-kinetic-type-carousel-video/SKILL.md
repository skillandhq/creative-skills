---
name: short-video-motion-kinetic-type-carousel-video
description: "动态大字图文视频：给图文轮播的标题、要点和图片，出 9:16、4:5、1:1 三画幅大字视频、SRT 字幕和分镜表。Kinetic type carousel video: carousel cards to big-type MP4 in 9:16, 4:5, 1:1 with SRT."
license: Apache-2.0
compatibility: "Python 3.9+ with Pillow 9.1+, headless Chrome or Edge, and FFmpeg with libx264. Fonts (SIL OFL): Barlow Condensed, Barlow, DM Serif Display; Noto Sans SC/JP/KR for Chinese, Japanese or Korean, installed or passed with --fonts-dir. Each render task needs internet for the, and one core step. Without a browser or FFmpeg, --preview-only still delivers storyboard, captions, audit and the interactive preview."
metadata:
  pack: short-video-motion
  version: "0.9.0"
  author: Skilland
---

# Kinetic Type Carousel Video（动态大字·图文视频）

Give the cards of a carousel post: a headline, up to three points and an image per card. Get a video where the headline fills the frame as a stack of heavy lines, the image wipes in between the lines, and every point lands with a scale punch on its cue. The type keeps moving until the cut: a slow push, counter-drift between lines and a punch on each beat. One run renders 9:16 (1080x1920), 4:5 (1080x1350) and 1:1 (1080x1080), each laid out for its own frame, plus SRT captions. Silent by default; no music is added.

给一组图文轮播卡片（每张一个标题、最多三条要点、一张图片），得到动态大字视频：标题变成满屏粗体大字栈，图片从字行之间擦入，每条要点踩着节点缩放顿入；大字在切镜前一直在动（缓慢推近、行间反向位移、每拍顿一下）。一次出 9:16、4:5、1:1 三种画幅（各自单独排版）和 SRT 字幕。默认静音，不配乐。

> **Stateless privacy disclosure / 无状态隐私披露:** the text of your brief (headlines, points, captions, timestamps, options, and only the width and height of each image) is sent over HTTPS to Skilland for one core step. It is processed in memory, not stored, not logged and not used for AI training. Images, voice-over audio, fonts and every rendered file stay on your machine. 简报里的文字（标题、要点、字幕、时间戳、选项，以及每张图片的宽高）经 HTTPS 加密发往 Skilland 完成一次核心计算，仅在内存即时处理，不存储、不写日志、不用于 AI 训练；图片、配音、字体和全部成片始终留在本机。

## How the type follows the voice

- **With sentence timestamps** (`voice` on every card): the headline hits at the first sentence of its card, each point at the following sentence, and the cut to the next card lands just before its first sentence. The SRT carries your sentences and times unchanged. Add the recording itself with `--voiceover <file>` to get a video with that audio track.
- **Without timestamps**: a beat grid (`bpm`, default 100) places the hits; each card lasts a whole number of beats and every cut is on a frame boundary. The SRT is built from the headlines and points.

One signature style, three moods (`--mood`): `press` (default; warm paper, ink, vermilion), `cobalt` (off-white, navy, cobalt blue), `dusk` (plum black, shell, peach). Scenes rotate through three field colours of the mood, joined by a mask cut-in. Details: `references/style-spec.md`.

## Run order (always these three steps)

Each render task checks your local execution online at <https://skilland.app> and requests one core step. If the network is unreachable or the check is refused, the run stops and leaves no partial output.

1. Check the local tools. Offline, reads no brief or media, not counted:

   ```text
   python -B scripts/render.py --check-env [--lang en|zh|ja|ko] [--fonts-dir <dir>] [--browser <path>] [--ffmpeg <path>]
   ```

2. Start one task and note the task ID it prints:

   ```text
   python -B scripts/render.py --brief brief.json --out out-video [--fonts-dir <dir>]
   ```

Options: `--lang en|zh|ja|ko`, `--mood press|cobalt|dusk`, `--ratios 9:16,4:5,1:1` (default all), `--bpm 60-140`, `--fps 30|24`, `--voiceover <audio file>`, `--crf 14-28`, `--preview-only`, `--from-project <folder>`, `--dump-core-io <dir>`.

- `--preview-only` writes storyboard, captions, audit and `preview-timeline-<ratio>.html` without rendering video; it needs no browser or FFmpeg. Review there first, then run the full export with the same task ID.
- `--from-project <out-video/project> --out <new folder> --crf <n>` renders the delivered project again (another bitrate, one ratio, or with a voice-over) from the saved timeline and images, with no new core step.
- Rendering is frame by frame on this machine and is slow: in our test runs each ratio needed roughly 10 to 25 seconds of rendering per second of video on a quiet machine, and up to about 50 when it was busy with other work. A 20 s video in all three ratios can take 20 minutes or more. Tell the user before starting, and use `--ratios` to export one frame first.

## Brief

A JSON file inside the workspace; field reference in `references/brief-format.md`, a complete example in `assets/brief.example.json` (the Skilland sample; it expects four images named `card-01-cover.png` to `card-04-add.png` beside the brief, so replace them with your own).

- 2 to 12 cards, each with `headline` (required), optional `kicker`, up to 3 `points` and an optional `image`. An optional `closing` adds an end card with a headline, a web address shown as plain text and a short note.
- Mark the emphasised words with `*asterisks*` and a preferred line break with `|`.
- Ask only for what changes the result: the card texts, the images, the mood, and whether there is a voice-over with timestamps. Text is shown as written; Latin display lines are set in capitals.
- When images are used, `rights.images_cleared` and `rights.people_in_images` must be answered by the user. Do not answer them on the user's behalf.

## Deliverables

In `--out` (new or empty folder, published only when everything passed):

- `carousel-video-9x16.mp4`, `carousel-video-4x5.mp4`, `carousel-video-1x1.mp4`: H.264, yuv420p, faststart, no audio track unless you pass `--voiceover`.
- `captions.srt`: captions in the video language.
- `storyboard.md`: card, time, on-screen text, image and motion per scene.
- `preview-timeline-<ratio>.html`: single-file interactive timeline (scrub, speed, frame step, scene jump, safe-zone overlay); works offline and makes no requests.
- `frames/<ratio>/scene-*.png`: one still per scene, usable as a cover.
- `audit-report.json` and `audit-report.md`: rights answers, clock source, motion rate, on-screen text against the brief, contrast, keyframe budget, the browser layout audit and the probe of each rendered file.
- `project/`: `project.json`, `timeline-<ratio>.json`, the images as used and the brief, ready for `--from-project`.

## Guards (the run stops with a named code and writes nothing)

- `IMAGE_RIGHTS_UNCONFIRMED`: images need `rights.images_cleared: true`.
- `PORTRAIT_CONSENT_REQUIRED`: when `rights.people_in_images` is true, `rights.people_consent` must be true.
- `MUSIC_NOT_INCLUDED`: the skill adds no music; a `music` field stops the run. `VOICEOVER_NEEDS_TIMESTAMPS`: a voice-over file needs `voice` timestamps.
- `VOICE_PARTIAL`, `VOICE_ORDER`, `CUE_TOO_DENSE`: timestamps must cover every card, ascend without overlap, and hits must be at least 0.4 s apart so the motion never flickers (at most 3 scale hits in any second, no full-frame flashes).
- `CARD_TOO_SHORT`, `DURATION_TOO_LONG` (90 s), `TEMPO_OUT_OF_RANGE`, `CARD_COUNT`, `POINT_COUNT`, `TEXT_TOO_LONG`, `TEXT_DOES_NOT_FIT` (type would fall below the floor of a frame), `IMAGE_TOO_SMALL`, `UNSAFE_TEXT`, `INVALID_OPTION`, `MISSING_FIELD`, `JOB_TOO_LARGE`.
- Reminders that do not stop the run: `AI_LABEL_REMINDER` (label AI-generated imagery as the platform requires), `READING_SPEED`, `PUBLISH_BY_HAND`.
- Before rendering, a browser audit measures the real text boxes against each frame's safe zone and minimum type size, checks overlap and image loading, and confirms every brief line is on screen. A failure stops the run.

The video is for you to review and post by hand. Full rules: `references/compliance.md`.

## Languages

`--lang` or `lang` in the brief: `en` (default), `zh`, `ja`, `ko`. Line breaking follows each language (word boundaries for English and Korean, character and punctuation rules for Chinese and Japanese, no break before closing punctuation). Guard messages and the storyboard are written in the video language; the check lines of the audit report are in English. Fonts: `references/fonts.md`.

## Known limits

- In the `dusk` mood the emphasis colour on the peach field has low contrast (about 2:1). It is used only for very large display words; points and small text always use the type colour. The audit report lists the measured contrast of every scene tone. Choose `press` or `cobalt` when the emphasised words must meet a text contrast standard.
- Rendering time: see the note under the options above.
- The check lines of the audit report are in English.

## Files in this skill

- `SKILL.md`, `introduce.md`
- `scripts/render.py`: the formal entry (check, start, deliver, preview-only, from-project).
- `scripts/stage_audit.py`: local file checks, image intake and the browser layout audit.
- `scripts/_export_snapshots.py`: exports deterministic golden cases of the core step.
- Core step (text in, timeline out): `scripts/core/__init__.py`, `scripts/core/assemble.py`, `scripts/core/guards.py`, `scripts/core/messages.py`, `scripts/core/timing.py`, `scripts/core/textfit.py`, `scripts/core/layout.py`, `scripts/core/motion.py`, `scripts/core/scenes.py`, `scripts/core/docs.py`, `scripts/core/tokens.py`.
- Licence and environment: `scripts/_skill_environment.py`.
- Local helpers: `scripts/sk_assets.py`, `scripts/sk_browser.py`, `scripts/sk_env.py`, `scripts/sk_ffmpeg.py`, `scripts/sk_fonts.py`, `scripts/sk_motion.py`, `scripts/sk_workspace.py`.
- References: `references/brief-format.md`, `references/style-spec.md`, `references/compliance.md`, `references/fonts.md`.
- Assets: `assets/brief.example.json`.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
