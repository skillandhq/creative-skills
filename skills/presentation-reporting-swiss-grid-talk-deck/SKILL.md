---
name: presentation-reporting-swiss-grid-talk-deck
description: "把演讲内容做成瑞士网格风演讲 PPT（16:9/4:3与舞台安全区），含不对称网格、超大无衬线粗体标题、编号细线与单强调色。Build a Swiss Grid talk PPTX with asymmetric 12-column grids, bold sans titles, section numerals and PNGs."
license: Apache-2.0
compatibility: Python 3.9+ (standard library only). Per-slide PNG and PDF previews use Google Chrome or Microsoft Edge and SIL OFL Noto Sans fonts (plus Noto Sans SC, JP or KR for CJK); pass --no-preview for fast offline PPTX, speaker notes and HTML output.
metadata:
  pack: presentation-reporting
  version: "0.9.0"
  author: Skilland
---

# Swiss Grid Talk Deck

Turn a keynote outline, conference talk script or product launch brief into a crisp, high-impact **Swiss Grid** (International Typographic Style) slide deck built for auditorium legibility. Every slide locks to a mathematical 12-column asymmetric grid with oversized bold sans-serif headlines, prominent section numerals (`01 / 02 / 03`), hairline grid dividers and strictly one high-saturation accent color.

All text boxes, numerals, hairline rules, comparison frames, timelines, architecture blocks and closing QR frames stay 100% natively editable in `.pptx` (`16:9`, `4:3`, or both at once, plus optional stage safe-zone protection for live subtitles or `21:9` / `32:9` ultra-wide LED screens), delivered alongside per-slide PNGs, a PDF preview, `preview.html`, `speaker-notes.md` and an automated layout audit (`check.md`).

Use this Skill when the user asks for a Swiss Grid, International Typographic Style or clean modernist keynote, conference talk or launch deck—for example "turn my talk outline into a Swiss Grid PPT", "asymmetric grid launch slides with bold sans titles and one red accent", "瑞士网格演讲 PPT", "不对称网格发布会演示稿", "スイスグリッド風の登壇資料", or "스위스 그리드 발표 PPT". Do not use it for financial KPI workbooks needing native PowerPoint charts or multi-color illustrative themes.

## Languages

- Communicate with the user in the language they use.
- Slide language: English (`en`), Simplified Chinese (`zh`), Japanese (`ja`) or Korean (`ko`) via `output_language` in the brief or `--language`. Keep the user's claims, speaker names, dates and numbers verbatim; never invent facts or translate unless asked.
- Fixed grid labels (`AGENDA`, `SECTION 01 / 04`, `CORE THESIS`, `SPEAKER PROFILE`, `COMPARISON`, `TIMELINE`, `ARCHITECTURE`, `KEY MILESTONES`, `CALL TO ACTION`, `QR CODE`) and default speaker-note prompts localize automatically.

## First-Time Offline Tool Check

Before reading user briefs or contacting the,  verify local tools offline (zero file reads, zero network calls, zero usage counted):

1. **Locate Python 3.9+:** On Windows run `py -3 --version`, then `python --version` (avoid the Windows Store `python3` stub). On macOS and Linux run `python3 --version`. Use the verified interpreter for every command below.
2. **Run the offline check** with the target slide language:
   ```text
   <python> "<skill_dir>/scripts/render.py" --check-env --language <en|zh|ja|ko>
   ```
   - Exit `0`: Python, browser and required Noto Sans fonts are ready.
   - Pass `--fonts-dir "<folder>"` if static Noto Sans fonts are stored in a custom directory.
   - Pass `--no-preview` when the user only needs the editable `.pptx`, `speaker-notes.md`, `check.md` and `preview.html` without Chrome/Edge PNG or PDF previews.

## What the User Gives

| Input | Required | Handling when missing |
|---|---|---|
| `talk_title`, `speaker_name`, `chapters` (2–8) | Yes | List every missing required field in one message with practical defaults, or rerun with `--draft` to mark them `[TBC]` on the slides and in `delivery-notes.md`. Never fabricate names, dates or metrics. |
| `chapters[].slides[]` (`thesis`, `speaker`, `quote`, `compare`, `timeline`, `architecture`, `metrics`) | Recommended | Chapters with zero content slides still yield a complete Swiss Grid opener, agenda, numbered dividers and closing CTA. |
| `subtitle`, `kicker`, `event_name`, `date_venue`, `closing`, `transitions` | Optional | Clean defaults applied; `transitions` defaults to `false`, `closing` defaults to `true` (with editable QR placeholder frame when no QR image is given). |
| `palette`, `variant`, `seed`, `size`, `stage_safe`, `brand`, `--profile` | Optional | Defaults: `signal-red`, `variant A`, `16:9`, `stage_safe: none`. **Single-accent rule:** multi-accent brand fields are rejected; custom `brand.accent` must reach ≥ 3.0:1 contrast on canvas. |
| `portrait` or speaker/guest photos | Optional | **Consent required:** set `"portrait_permission": true` (or `"image_permission": true` on `speaker` / person slides) only after confirming written consent from the person depicted. Otherwise omit the photo to render a clean Swiss geometric monogram placeholder. Never invent or fetch real-person photos. |

Read `references/brief-format.md` for all JSON fields, `references/style-spec.md` for the written Swiss Grid specification, `references/style-test-brief.md` for QA verification, `references/brief.json` for a complete 10-slide keynote example, and `assets/brief.example.json` for a minimal runnable example.

## Swiss Grid Palettes & Stage Safe Zones

- **`signal-red` *(default)*:** Swiss Paper `#F7F6F2`, Pure Ink `#111111`, Hairline `#C9C6BE`, Single Accent Signal Red `#E11D48` (small-label `#BE123C`).
- **`cobalt-dark`:** Stage Black `#111318`, Crisp White `#F5F6F8`, Hairline `#313846`, Single Accent International Cobalt `#2563EB` (small-label `#60A5FA`).
- **`warm-orange`:** Swiss Warm Grey `#EFECE6`, Deep Ink `#141413`, Hairline `#C5C0B6`, Single Accent Burnt Orange `#EA580C` (small-label `#B83B08`).

Layout variants (`--variant A|B|C` or `--seed N`) control cover and section divider geometry: `A` (4+8 asymmetric poster grid), `B` (full-width headline band + 5+7 lower grid), `C` (high-saturation single-accent signal rail).

Stage safe zones (`--stage-safe`): `none` (standard margins), `subtitles` (bottom lower-third clearance for live captions), `ultrawide-21x9` (centered 21:9 LED safe band), `ultrawide-32x9` (centered 32:9 LED safe band with side clearance).

## Workflow Steps

1. Run `--check-env` (offline) and `--check-env` (once per talk).
2. Read the user's talk material and author a UTF-8 JSON brief in the workspace following `references/brief-format.md`. Keep headlines punchy for back-row legibility and preserve all facts verbatim.
3. Build into a **new or empty** output folder:
   ```text
   <python> "<skill_dir>/scripts/render.py" brief.json out/swiss-talk --language <en|zh|ja|ko>
   ```
   Optional flags: `--palette signal-red|cobalt-dark|warm-orange`, `--variant A|B|C`, `--seed N`, `--size 16:9|4:3|both`, `--stage-safe none|subtitles|ultrawide-21x9|ultrawide-32x9`, `--profile deck-profile.json`, `--draft`, `--fonts-dir DIR`, `--browser PATH`, `--no-preview`.
4. **If text exceeds its grid cell** (exit code `1`, `Text does not fit`), read the exact field reported on stderr. Tighten the headline or move detail into `notes`, then rerun into a new folder using the same.
5. **Verify before handing over:**
   - Confirm `check.md` reports `PASS` (0 errors, 0 text overlaps, 0 font errors).
   - Inspect `slide-01.png` (cover), a section divider, a thesis/compare/architecture slide and the closing QR frame to confirm back-row legibility and grid alignment.
   - Read `delivery-notes.md` and relay any stage-distance legibility notices, auto-fits, `[TBC]` placeholders, skipped previews, and the speaker portrait rights reminder.
6. Deliver `deck.pptx`, `slide-NN.png`, `preview.pdf`, `preview.html`, `speaker-notes.md`, `check.md`, `delivery-notes.md` and `deck-profile.json` (pass via `--profile` for subsequent talks in the same conference series).

## Outputs

```text
out/swiss-talk/
  deck.pptx             Editable PPTX (16:9 or 4:3; with --size both, written under 16x9/ and 4x3/)
  slide-01.png ...      Per-slide PNG exports (1920x1080 or 1440x1080)
  preview.pdf           Full-deck PDF preview
  preview.html          Browser-viewable HTML/SVG preview
  speaker-notes.md      Slide-by-slide speaker script matching PPTX notes
  check.md, check.json  Automated structure, font, overlap and contrast audit
  layout.json           Measured box coordinates, font sizes and fill ratios
  style-run.json        Palette, single accent, variant, safe zone and stage warnings
  deck-profile.json     Reusable series profile for follow-up talks
  delivery-notes.md     Auto-fits, stage legibility notices, [TBC] list and portrait rights reminder
```

## Fonts

Business scripts run offline and do not bundle font binaries (CJK fonts are large and installed separately). Official SIL OFL 1.1 download pages (install static TTF files from `static/` for reliable bold weights across PowerPoint, WPS and LibreOffice):

- `Noto Sans`: https://fonts.google.com/noto/specimen/Noto+Sans
- `Noto Sans SC`: https://fonts.google.com/noto/specimen/Noto+Sans+SC
- `Noto Sans JP`: https://fonts.google.com/noto/specimen/Noto+Sans+JP
- `Noto Sans KR`: https://fonts.google.com/noto/specimen/Noto+Sans+KR

When a target font is not installed on the presenter's machine, presentation apps fall back to a system sans-serif face; layout measurement already uses conservative widths so text stays inside its grid box.

## Quality Checklist

- [ ] `check.md` reports 0 errors and 0 overlap or contrast warnings.
- [ ] Exactly one high-saturation accent color is used across the entire deck.
- [ ] Oversized bold sans titles, section numerals (`01 / 02 / 03`) and hairline grid rules align cleanly on `16:9`, `4:3` and active `--stage-safe` bands.
- [ ] Four-language long headlines wrap cleanly with zero split words or CJK orphans.
- [ ] Every slide has speaker notes matching `speaker-notes.md`, and all shapes/text remain natively editable in PowerPoint, WPS Presentation and LibreOffice Impress.
- [ ] Any speaker or guest portrait has confirmed consent (`portrait_permission: true` / `image_permission: true`), otherwise clean geometric monogram placeholders are used.

## Files in This Skill

- `scripts/render.py`: formal entry (`--check-env`, `--check-env`, deck generation).
- `scripts/sg_style.py`, `scripts/sg_layouts.py`: Swiss Grid design tokens, strict single-accent validation, stage safe-zone geometry and 12-column slide builders.
- `scripts/sk_workspace.py`: atomic output staging and writability check.
- `scripts/skilland_pptx/`: standard-library PPTX generator, layout checker and headless browser preview engine.
- `scripts/_skill_environment.py`: local execution check and offline tool check.
- `assets/styles/presentation-reporting-swiss-grid-talk-deck.json`, `assets/brief.example.json`: style tokens and minimal runnable example brief.
- `references/style-spec.md`, `references/style-test-brief.md`, `references/brief-format.md`, `references/brief.json`: written specification, QA checklist, brief schema and complete keynote example.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
