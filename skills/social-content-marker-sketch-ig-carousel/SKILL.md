---
name: social-content-marker-sketch-ig-carousel
description: "把知识点和 3–7 个要点做成马克笔手绘风 Instagram 知识轮播：3:4 与 4:5 PNG、便签标注、原创手绘小人和配文。Turn a topic and 3–7 points into a Marker Sketch Instagram carousel in 3:4 & 4:5 with sticky notes and copy."
license: Apache-2.0
compatibility: "Python 3.9+ with Pillow; Google Chrome, Microsoft Edge or Chromium 117+ (offline headless screenshots); free SIL OFL fonts (see references/fonts.md). The local execution check needs Python 3.9+ and network access on first use."
metadata:
  pack: social-content
  version: "0.9.0"
  author: Skilland
---

# Marker Sketch Instagram Explainer Carousel

Turns one concept and **3–7 key points** into a **Marker Sketch** Instagram and Threads explainer carousel: native `3:4` (`1080×1440`, Instagram vertical maximum) and `4:5` (`1080×1350`, Instagram feed and Threads) PNG slide sets (5–9 slides by default, or 2–20 slides with `--allow-extended`), a profile-grid & mobile-thumbnail safety sheet (`grid-preview.png`), a full-set `contact-sheet.png`, companion copy (`caption-and-alt.md` with Instagram caption, 3–5 hashtags, Threads draft, per-slide alt text, and Meta AI disclosure reminders), and a font / font-size / mobile readability report (`check-report.md`). Every slide pairs warm dot-grid sketchbook paper, thick hand-drawn marker strokes, slanted highlighter swipes, circled callouts, taped pastel sticky notes, and original procedural vector stick-figure characters and doodle icons across four built-in palettes. Drafts only: the user reviews and posts manually.

## When to use

- Use: "turn this concept and 5 takeaways into a Marker Sketch Instagram carousel", "make a warm sketchbook explainer carousel with sticky notes, highlighter swipes, and hand-drawn stick figures in 3:4 and 4:5", "create a 6-point Marker Sketch carousel in Chinese, Japanese, or Korean with mobile readability checks", "render our weekly explainer series in one reusable marker-sketch visual system".
- Don't use: Reels or animated video, photorealistic product photography ads, multi-style variety carousels, LinkedIn PDF-only reports, or automated posting, scheduling, bulk account tools, engagement bots, or mass DMs.

## First use: check the tools

Required local tools (zero bundled font binaries, zero image generation models):

| Tool | Minimum | Used for | How it is found |
|---|---|---|---|
| Python | 3.9 | runs the scripts | the interpreter the Agent runs |
| Pillow | 9.1 with FreeType & PNG | slices slide PNGs and builds `grid-preview.png` and `contact-sheet.png` | `import PIL` in that interpreter |
| Chrome, Edge, or Chromium | 117+ | offline headless rendering and DOM/readability audit | standard install paths; `--browser PATH` overrides |
| Free SIL OFL fonts | see `references/fonts.md` | Caveat Brush, Patrick Hand, Nunito + Noto Sans SC/JP/KR for CJK | `--fonts-dir`, user and system font folders |
| Writable output folder | — | stores the finished carousel | `--out <folder>` (must be new or empty) |

If no Python interpreter is available at all, check common commands first (`py -3 --version`, `python --version`, or `python3 --version` on macOS/Linux). If absent, tell the user Python 3.9+ is needed (`python.org/downloads`), list the remaining tools checked via terminal (Chrome/Edge and OFL fonts in `references/fonts.md`), and note that this has not counted as a task.

Run the read-only offline environment check before opening the user's brief or starting a task (pass `--lang` matching the planned delivery language):

```text
python "<skill folder>/scripts/render.py" --check-env --lang en
```

Pass `--fonts-dir "<folder>"` or `--browser "<path>"` when tools live outside standard folders. Exit code `0` prints `Ready: ...`. Exit code `2` lists every missing item at once (`name — purpose`) with official download pages, without opening user files or contacting the licence server.

## Run locally

Verified at launch: Codex and Cursor on Windows; macOS combinations and native Windows Claude Code are still being verified. Use `codex`, `cursor`, `claude-code`, or `unknown` for `<agent>`.

Keep the printed task ID and reuse it across `--plan-only`, `--draft`, palette switches, ratio reruns, and edits for the same brief:

```text
python "<skill folder>/scripts/render.py" brief.json --out carousel-out --lang en
```

## Workflow

1. Clarify only missing essentials that change the deliverable: core topic, 3–7 key points (or 0–18 points with `--allow-extended`), delivery language (`en`, `zh`, `ja`, or `ko`), account `@handle`, and preferred palette (`mint-paper`, `sunny-notepad`, `kraft-studio`, or `chalk-marker`). Apply clear defaults for reversible preferences (`mint-paper`, both `3x4,4x5`, and `en` unless specified).
2. Map each point to the best-fitting marker-sketch layout (`sticky-callout` for a core takeaway + circled keyword + sticky note, `compare-notes` for skip-vs-do contrasts, `sketch-steps` for a 2–3 step mini sequence, or `annotated-card` for labeled breakdowns). Pick a matching stick-figure pose and doodle icon from `references/brief-format.md`.
3. Write `brief.json` following `references/brief-format.md` and `assets/brief.example.json`: wrap emphasized words in `*stars*` for slanted highlighter swipes, cite explicit `sources` or `allowed_numbers` for any quantified statistic, draft a hook-first Instagram caption (`<= 125` chars on line 1), 3–5 hashtags, a Threads draft (`<= 500` chars), and one descriptive alt-text entry per slide.
4. Optional quick check: run `--plan-only` to validate the brief and generate `page-plan.md`, `caption-and-alt.md`, and `check-report.md`, or `--draft` to render Slide 1 + `grid-preview.png` fast using the same.
5. Run the full render into a new empty folder:
   `python "<skill folder>/scripts/render.py" brief.json --out carousel-out --lang <lang> --palette <palette> --ratios 3x4,4x5`.
   If validation, WCAG contrast, keepout, overlap, or mobile font-size checks fail (exit code `1`), zero partial files are written; adjust the brief and rerun with the same.
6. Inspect `grid-preview.png`, `contact-sheet.png`, `3x4/01.png`, the densest point slide, the closing summary slide, `caption-and-alt.md`, and `check-report.md` against the checklist below.
7. Deliver the output folder with a concise summary of slide count, ratios, palette contrast, mobile font floors, any font fallbacks, and manual posting reminders. For `ja` and `ko`, remind the user to have a native speaker review copy before posting.

## Output

```text
carousel-out/
  3x4/01.png ... NN.png     1080x1440 Instagram tall portrait & profile-grid slides
  4x5/01.png ... NN.png     1080x1350 Instagram feed & Threads slides (same content reflowed)
  grid-preview.png          Native 3:4 cover, 4:5 crop guides & simulated 3-col mobile profile grid
  contact-sheet.png         All rendered slides in the primary ratio on one review sheet
  caption-and-alt.md        Instagram caption, 3-5 hashtags, Threads draft, per-slide alt text, Meta AI notes
  page-plan.md              Slide-by-slide outline of layouts, stick figures, and doodle icons
  check-report.md           WCAG contrast, OFL font audit, mobile font-size floors & 3:4 crop report
  run.json                  Machine-readable metadata for every rendered slide
```

## Quality checklist

- [ ] Both `3x4/` (`1080×1440`) and `4x5/` (`1080×1350`) carry the exact same slide count and copy, reflowed natively without stretching or letterboxing.
- [ ] Every point slide delivers one clear takeaway with thick marker frames, highlighter swipes, sticky notes or structured doodles, and original procedural stick-figure artwork.
- [ ] Selected palette (`mint-paper`, `sunny-notepad`, `kraft-studio`, `chalk-marker`, or custom `--accent`) passes WCAG AA contrast across ink, muted text, accent, badges, sticky notes, and highlights (`check-report.md`).
- [ ] `grid-preview.png` and `check-report.md` confirm Slide 1 fits inside Instagram's 3:4 profile crop safe band (`x in [54, 1026]` on `4:5`), top-right `160×100` and bottom-left `120×120` keepout zones stay clear, and all text meets mobile readability floors (headline `>= 50 px`, body `>= 30 px`, sticky `>= 28 px`, labels `>= 24 px`).
- [ ] Closing slide summarizes all points in order and ends with one calm, concrete action with zero engagement bait.
- [ ] `caption-and-alt.md` includes a hook-first Instagram caption, 3–5 hashtags, Threads post (`<= 500` chars), per-slide alt text, and Meta AI disclosure / manual posting reminders.

## References & Assets

- `references/style-spec.md`: written Marker Sketch visual system (4 palettes, stroke geometry, stick-figure poses, sticky notes, and cross-format reuse notes).
- `references/brief-format.md`: complete JSON schema, 4 point layouts, 8 stick-figure poses, 24 doodle icons, 4-language copy budgets, and validation rules.
- `references/platform-notes.md`: Instagram 3:4 & 4:5 specs, profile-grid crop geometry, Threads 2–20 slide / 500-char limits, and Meta AI disclosure & manual posting rules.
- `references/fonts.md`: allowed SIL OFL fonts, fallback rules, and official Google Fonts download pages.
- `references/style-test-brief.md`: verification checklist for testing new topics, palettes, and languages.
- `assets/styles/marker-sketch.json`, `assets/marker-sketch.css`, `assets/wordlists.json`, `assets/brief.example.json`.

## Scripts

- `scripts/render.py`: formal CLI entry (`--check-env`, `--check-env`, `--draft`, `--plan-only`). Exit codes: `0` ok, `1` brief or visual QA error, `2` missing tools/fonts or CLI error.
- `scripts/ms_brief.py`: brief schema, 4-language budgets, WCAG contrast, figure provenance, and compliance validator.
- `scripts/ms_doodles.py`: seeded SVG hand-drawn frames, marker circles, highlighter underlines, curved arrows, 8 original stick-figure poses, and 24 doodle icons.
- `scripts/ms_html.py`: native 3:4 and 4:5 HTML/CSS/SVG batch builder with CJK line breaking, auto-fit, and DOM/font-size/keepout auditor.
- `scripts/ms_render.py`: headless batch renderer, PNG slicer, `grid-preview.png` & `contact-sheet.png` compositors, and report writers.
- `scripts/sk_env.py`, `scripts/sk_fonts.py`, `scripts/sk_browser.py`, `scripts/sk_layout.py`, `scripts/sk_workspace.py`, `_skill_environment.py`, local runtime.

## Boundaries

- Local offline rendering only (aside from the fixed local execution endpoint in local runtime); headless browser blocks all network requests.
- Drafts only: never signs in, posts, schedules, automates engagement, manages bulk accounts, or sends mass DMs.
- Never fabricates statistics, counts, quotes, or handles; every quantified statistic requires an explicit source.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
