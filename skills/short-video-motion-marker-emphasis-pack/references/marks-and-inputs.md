# Marks, Timing Inputs, and Automatic Proposals

## Supported Timing Inputs (`--timing`)

- **SRT (`.srt`)** and **WebVTT (`.vtt`)**: standard subtitle exports from CapCut / Jianying, Premiere Pro, DaVinci Resolve, Descript, or Whisper.
- **Word-timestamp JSON (`.json`)**:
  - `{"cues": [{"start": 0.2, "end": 2.8, "text": "...", "words": [{"word": "...", "start": 0.2, "end": 0.6}]}]}`
  - or `{"words": [{"word": "...", "start": 0.2, "end": 0.6}]}`
- **Unified Brief JSON (`--brief`)**: combines `cues` (or a `timing` file path), `language`, `palette`, `seed`, `accent`, and an explicit `effects` array.

## Marking the Six Marker Effects in a Transcript (`--script`)

When you prefer plain-text marks over a JSON brief, place tags inside a workspace copy of the transcript (never overwrite the user's original):

| Effect | Mark Syntax | Example |
|---|---|---|
| `marker-sheet` (M1) | `{{sheet: Headline \| Subline}}` | `{{sheet: ONE SKILL PACK \| Ready in minutes}}` |
| `marker-circle` (M2) | `{{circle: phrase \| keyword}}` or `**phrase**` | `{{circle: Pick open skills by task \| skills}}` |
| `sticky-checklist` (M3) | `{{checklist: Title \| step 1 ; step 2 ; step 3}}` | `{{checklist: 3 Quick Steps \| Search task ; Check license ; Add to agent}}` |
| `number-callout` (M4) | `{{number: value \| unit \| label}}` | `{{number: 4 \| LANGUAGES \| EN ZH JA KO}}` |
| `paper-compare` (M5) | `{{compare: Old way \| New way \| Left tag \| Right tag}}` | `{{compare: Rewriting prompts \| Reusable checked skills}}` |
| `behind-subject` (M6) | `{{behind: BIG HEADLINE \| optional note}}` | `{{behind: SHIP FASTER}}` |

## Phrase Boundaries for Chinese & Japanese

Insert `|` between natural spoken phrases inside cues or `marker-circle` text (for example `按场景找|开源 Skill|装进你的 Agent`). The vertical bar is stripped before rendering and guides both word timing beats and balanced line wrapping.

## When No Marks Are Provided

If neither `--brief` effects nor `--script` marks are supplied:
- By default, the skill writes `proposed-marks.json` and `proposed-marks.md` into `--out` using only the user's own transcript text (never inventing words or numbers), then stops so the user can review, edit, keep, or drop marks.
- Pass `--auto-propose` to accept the deterministic proposal and render immediately.
