---
name: social-content-corporate-navy-linkedin-carousel
description: "给行业研究数据、观察论点与出处，出商务稳重深海蓝风 LinkedIn 轮播（6–10页单尺寸PDF、PNG、16:9总览图、文案与出处核对账本），只出草稿。Turn sourced industry data into a Corporate Navy LinkedIn PDF carousel, PNGs, 16:9 overview and post copy."
license: Apache-2.0
compatibility: "Python 3.9+ with Pillow; Google Chrome or Microsoft Edge (headless layout and PDF printing); allowlisted SIL OFL fonts (see references/fonts.md). Each new render task requires a network connection to verify your licence with Skilland."
metadata:
  pack: social-content
  version: "0.9.0"
  author: Skilland
---

# Corporate Navy Industry Insight Carousel for LinkedIn

Necessary structured brief fields and presentation settings for each task are sent over encrypted HTTPS to Skilland for in-memory calculation only—they are not stored, not logged, and not used for AI training. Original logos, author photos, source spreadsheets, and final PDF/PNG deliverables remain strictly on your device.

Turns industry research data, executive observations, and registered source lists into a **Corporate Navy** LinkedIn document carousel package: a 6–10 page single-size LinkedIn PDF (`4:5` `1080×1350` default or `1:1` `1080×1080`), matching high-resolution slide PNGs, a `16:9` (`1600×900`) Executive Summary Overview image for wide feed previews, paste-ready `linkedin-post.md` copy (≤ 3,000 chars, above-the-fold hook, 3–5 hashtags, per-page alt text), and a machine-verifiable `insight-audit.json` ledger enforcing mandatory chart attribution (`Source:` + year) and exact Decimal arithmetic checks. All files are generated locally as drafts for manual LinkedIn upload.

## When to use

- Use: "turn our 2026 enterprise cloud benchmark dataset into an 8-page Corporate Navy LinkedIn PDF carousel with sourced charts and post copy", "produce a 1:1 square Oxford Gold industry insight carousel in Simplified Chinese with our institution logo", "build an executive Slate Executive LinkedIn carousel comparing YoY growth rates including negative cohorts".
- Don't use: unsourced opinion carousels without data attribution, Instagram/RedNote vertical ratios, video reels, live presentation slides, or automated LinkedIn posting, scheduling, commenting, or bulk messaging (drafts only).

## First use: check the tools

| Tool | Used for | How it is found |
|---|---|---|
| Python 3.9+ | runs brief validation, exact Decimal checks, rendering, PDF verification | interpreter invoked by the Agent |
| Pillow | builds `contact-sheet.png` and `phone-check.png`, resizes optional local logo/avatar slots | `import PIL` in that interpreter |
| Google Chrome or Microsoft Edge | lays out HTML/CSS/SVG slides, runs DOM overlap/clipping audit, and prints the uniform PDF offline | standard install paths; `--browser PATH` overrides |
| Allowlisted SIL OFL fonts | institutional serif (`Noto Serif`), corporate sans (`IBM Plex Sans`), tabular mono (`Cascadia Mono`), and CJK (`Noto Sans SC/JP/KR`) | user/system font folders, workspace `./fonts/`, `--fonts-dir` |

If no Python interpreter is available, try `py -3 --version` or `python --version` on Windows (`python3 --version` on macOS/Linux). Without Python 3.9+, inform the user that Python 3.9+ is required (`python.org/downloads`) and that nothing has been counted.

Run the offline environment check first. It does not read briefs or user files, does not contact the licence server, and does not count towards usage:

```text
python -B "<skill folder>/scripts/render.py" --check-env --lang en
```

Pass `--lang zh|ja|ko` for Chinese, Japanese, or Korean output, and add `--browser` or `--fonts-dir` when tools live in custom folders. Exit `0` means ready. Exit `2` lists every missing tool and font at once with name, purpose, and official page.

- Pillow: `python -m pip install --user Pillow` with the same interpreter.
- Browser: Microsoft Edge is preinstalled on Windows 10/11; otherwise install Chrome (`google.com/chrome`) or Edge (`microsoft.com/edge`).
- Fonts: `references/fonts.md` lists official SIL OFL download pages; unzip into `./fonts/` in the workspace if system font installation is restricted.

## Run locally

Help, static previews can be opened directly. Before reading the brief, inspecting local images, or rendering, run `--check-env` inside the user's personal writable workspace:

Set `<agent>` to `codex`, `cursor`, `claude-code`, or `unknown`. Keep the returned task ID and reuse it across `--check-brief`, theme/size switches, and revisions for the same carousel:

```text
python -B "<skill folder>/scripts/render.py" brief.json --out out --lang en
```

## Information needed

| Information | Required | When missing |
|---|---|---|
| Research metrics, observations, and units | yes | Ask for concrete figures and explicit units; never fabricate data |
| Data sources and statistical years (`sources`) | yes | Ask for source name and 4-digit year for every chart; unsourced charts are blocked |
| Author name, role, and organization | yes | Ask before finalizing cover and closing credentials |
| Delivery language (`en`, `zh`, `ja`, `ko`) | yes | Default to conversation language and confirm |
| Theme (`corporate-navy`, `slate-executive`, `oxford-gold`) & ratio (`4x5`, `1x1`) | no | Default `corporate-navy` + `4x5` (`1080×1350`) |
| Optional local `org_logo` / `author_avatar` | no | Omit if unavailable; local paths must stay inside the workspace |

## Steps

1. Run `--check-env --lang <lang>`, then `--check-env --lang <lang>`. Only after approval read user data files, notes, or local logo/avatar assets.
2. Draft `brief.json` following `references/brief-format.md` (`assets/brief.example.json` is a full 8-page reference covering `grouped_bar`, `trend_line`, `share_hbar`, and `quadrant_matrix`). Register every source with a 4-digit year and explicit unit on every chart.
3. Optionally validate sources, exact Decimal totals/deltas, and copy rules before rendering:
   `python -B "<skill folder>/scripts/render.py" brief.json --check-brief --lang <lang>`
4. Render into a new empty folder:
   `python -B "<skill folder>/scripts/render.py" brief.json --out out --lang <lang> [--size 4x5|1x1] [--theme corporate-navy|slate-executive|oxford-gold]`
5. Inspect exit code: `0` = all slides, PDF, overview, copy, and audits passed; `1` = DOM/PDF verification failed (no half-finished output written); `2` = missing tool, licence stop, missing source, or arithmetic/policy error.
6. Visually inspect `overview-16x9.png`, `contact-sheet.png`, and `phone-check.png`, then verify every item in the quality checklist below.
7. Deliver the PDF, `png/` folder, `overview-16x9.png`, `linkedin-post.md`, and `insight-audit.json`. Remind the user to upload the PDF manually on LinkedIn.

## Output

```text
out/
  <slug>_<lang>_<size>.pdf   6–10 pages, single uniform MediaBox (4:5 or 1:1), embedded fonts, selectable text
  png/slide-01.png ...       1080×1350 or 1080×1080 high-resolution PNG slides in reading order
  overview-16x9.png          1600×900 widescreen Executive Summary Overview with live mini-charts
  linkedin-post.md           paste-ready post copy (<= 3,000 chars), fold hook, 3–5 hashtags, per-page alt text
  insight-audit.json         verified source/year map, exact Decimal arithmetic ledger, PDF & DOM check facts
  contact-sheet.png          all slides arranged on one review grid
  phone-check.png            slides 1, 3, and last at 390 px mobile feed width
```

## Quality checklist

- [ ] 6–10 pages starting with Deep Corporate Navy `cover`, followed by `summary`, 2–5 sourced `chart` slides, `actions`, and `closing` with complete sources compendium.
- [ ] Every chart displays an explicit `UNIT` badge and bottom-left `Source: <name> (<year>)` attribution; zero unsourced charts.
- [ ] All `share_hbar` 100% totals and stated `delta` values pass exact Decimal verification (`insight-audit.json`).
- [ ] Output PDF has exact page count, one uniform MediaBox (`4:5` or `1:1`), embedded fonts, and selectable text.
- [ ] `overview-16x9.png`, `contact-sheet.png`, and `phone-check.png` show zero text overlap, zero clipping, and crisp hierarchy.
- [ ] `linkedin-post.md` stays within 3,000 chars with a ≤ 210-char 2-line hook, 3–5 hashtags, per-page alt text, and manual-upload reminder.

## References

- `references/style-spec.md`: Corporate Navy visual system, 3 color palettes (`corporate-navy`, `slate-executive`, `oxford-gold`), and typography rules.
- `references/brief-format.md`: Complete `brief.json` schema, 4 pure-SVG chart archetypes, source/year enforcement, and arithmetic checks.
- `references/fonts.md`: Allowlisted SIL OFL fonts and offline installation guide for `en`, `zh`, `ja`, and `ko`.

## Scripts and assets

- `scripts/render.py`: Formal CLI entry (`--check-env`, `--check-env`, `--check-brief`, rendering, DOM/PDF audit, atomic staging).
- `scripts/_core_assembly.py`: Pure-function `M4-HTML-SVG` template, chart, copy, and audit engine (zero I/O, zero scripts).
- `scripts/_export_snapshots.py`: Deterministic golden snapshot exporter (`--export-snapshots <out.json>`).
- `scripts/cn_pdf.py`: Pure-stdlib PDF MediaBox, embedded font, and selectable text verifier + metadata writer.
- `scripts/sk_env.py`, `scripts/sk_browser.py`, `scripts/sk_fonts.py`, `scripts/sk_layout.py`, `scripts/sk_numbers.py`, `scripts/sk_workspace.py`, `scripts/sk_assets.py`: Offline browser/font discovery, headless wrapper, safe `data-asset-id` slot binding, and staging utilities.
- `scripts/_skill_environment.py`: Local environment and tool availability check.
- `assets/styles/navy-themes.json`: 3 Corporate Navy color themes, `4x5` / `1x1` / `16x9` geometry, font roles, and limits.
- `assets/brief.example.json`: Runnable 8-page fictional enterprise cloud benchmark brief.

## Boundaries

- Local media safety: optional logos/avatars are bound strictly within workspace bounds (`is_relative_to`) via stdlib `HTMLParser`; original media files never leave your machine.
- Drafts only: never logs into LinkedIn, calls LinkedIn APIs, publishes, schedules, or operates automated accounts.
- Code-drawn visuals only: pure HTML/CSS/SVG charts without external chart CDNs or image-generation models.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
