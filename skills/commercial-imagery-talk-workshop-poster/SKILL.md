---
name: commercial-imagery-talk-workshop-poster
description: "讲座与工作坊海报：给活动简报，出 A3/A4 海报 PNG+PDF、3:4 海报、讲者卡、日程卡、报名截止提醒与 9:16/1:1/16:9 图，核对星期、先后顺序与授权。Talk & workshop poster kit with date and rights checks."
license: Apache-2.0
compatibility: "Python 3.9+ with Pillow 9.1+; Google Chrome, Microsoft Edge or Chromium for local headless rendering and PDF printing; free SIL OFL fonts listed in references/fonts.md. Run on Windows 11 with Python 3.14, Pillow 13 and Chrome during development."
metadata:
  pack: commercial-imagery
  version: "0.9.0"
  author: Skilland
---

# Talk & Workshop Poster

Give one event brief (title, speakers, date, time, place, sign-up terms) and get the whole announcement kit for a talk, lecture, seminar, panel, meetup or workshop in one run:

- a print poster as PNG (2480 x 3508 px) and as a one-page vector PDF in A3 or A4,
- a 3:4 poster (1080 x 1440),
- one speaker card per speaker (1080 x 1350, up to 4),
- an agenda card (1080 x 1350),
- a registration deadline reminder (1080 x 1350),
- a 9:16 story (1080 x 1920), a 1:1 square (1080 x 1080) and a 16:9 banner (1920 x 1080),
- `audit-report.md` and `audit-report.json`.

Every piece carries an oversized date, the title sized to fit (long titles wrap in English, Chinese, Japanese and Korean), and one information band. Time, place, fee, seats and sign-up conditions are printed character for character as written in the brief; nothing is shortened or reworded.

## When to use it

- Use it for: a monthly meetup poster set, a campus lecture announcement, a workshop with limited seats and a sign-up deadline, a speaker spotlight card, a "registration closes" reminder for the same event.
- Not for: multi-day conference programmes with parallel tracks, ticket sales pages, automatic posting or messaging (this kit only makes files; you publish by hand), or portraits and logos you have no permission to use.

## Styles and brand colours

Three base styles, chosen with `--style`:

| Style | Look | Good for |
|---|---|---|
| `marquee` (default) | full-bleed colour field, concentric rings, heavy grotesk type, dark information band | community meetups, product and tech workshops |
| `lecture-hall` | warm paper, serif titles, fine amphitheatre arcs, ink band | university talks, reading groups, seminars |
| `night-signal` | near-black ground, halftone disc, bright accent band | evening events, developer and design nights |

`--brand-profile brand.json` replaces the style's main colour with yours (`{"name": "...", "primary": "#1E59CD", "secondary": "#9EE7F5"}`, see `assets/brand-profile.example.json`). Each text and background pair is then measured; a colour that falls short of WCAG 4.5:1 is tuned lighter or darker until it passes, and the report lists the original and the tuned value. `secondary` is the highlight colour in `marquee` and the dot colour in `night-signal`.

## Step 1: check local tools (offline, nothing counted)

```text
python -B scripts/render.py --check-env --style marquee --lang en
```

## Step 2: start the task

The command prints a task ID. The brief and images are not opened in this step.

## Step 3: render

```text
python -B scripts/render.py --brief brief.json --out out --style marquee --lang en
```

| Option | Meaning |
|---|---|
| `--style marquee\|lecture-hall\|night-signal` | base style |
| `--lang en\|zh\|ja\|ko` | language of labels, weekday and date wording, and line-break rules; your own text is used as written |
| `--formats all\|posters\|social` | everything, print poster + 3:4 only, or the social cards only |
| `--paper a3\|a4` | page size of the print PDF |
| `--brand-profile <json>` | brand colours with contrast tuning |
| `--logo <image>` | organiser logo; needs `organizer.logo_authorized: true` |
| `--portrait N=<image>` | portrait of speaker N (1 to 4); needs `portrait_authorized: true` and `portrait_owner` for that speaker; without it a drawn geometric placeholder is used |
| `--preflight` | run every brief check and write the audit report without rendering |
| `--dump-core-io <folder>` | write the assembly input and output JSON for inspection |

Images must sit inside the workspace (the folder you run from) or next to the brief.

## The brief

Field list and limits are in `references/brief-format.md`; a complete example is `assets/brief.example.json`. Required: `event.title`, `event.date` (ISO), `event.start_time`, `event.end_time`, `event.timezone`, `event.venue`, `organizer.name`, at least one speaker name, `registration.deadline_date`, `registration.how`, and `confirmations.details_verified: true` once the facts have been checked with the organiser. If the user gives loose notes, write the brief for them and ask only for facts that are missing: date, time zone, place, deadline, how to sign up.

## Checks that stop a run

All of these are explained in `references/guards.md`. A blocked run writes nothing.

- `DATE_WEEKDAY_MISMATCH`: a stated weekday (event or deadline) does not match the calendar date.
- `TIME_ORDER`, `AGENDA_ORDER`, `AGENDA_OUTSIDE_EVENT`, `DEADLINE_AFTER_EVENT`: times out of order.
- `MISSING_TIMEZONE`, `MISSING_FIELD`, `DETAILS_NOT_CONFIRMED`.
- `FIELD_TOO_LONG`: facts are never cut or abbreviated, so text that cannot fit is sent back for shortening.
- `DISCRIMINATORY_WORDING`: sign-up wording that excludes people by age, gender, origin, family status, disability, religion or appearance (four languages). With a lawful reason written in `registration.eligibility_basis` it becomes a warning recorded in the report.
- `PORTRAIT_UNAUTHORIZED`, `LOGO_UNAUTHORIZED`, `PARTNER_UNAUTHORIZED`: an image or partner name without a consent confirmation.
- `UNSAFE_TEXT`: an HTML-style tag, a hidden character, or one of a few word-plus-equals patterns the delivery channel refuses. Formulas and symbols such as `k=3`, `a < b` or `R&D` are accepted and printed as written.
- `JOB_TOO_LARGE`: more than 4 speakers, 8 agenda rows or 5 conditions in one run.
- After rendering, each page is measured in the browser: text outside the canvas, overlapping text, text under the 9:16 interface zones, text below the minimum size or a clipped block fails the run. The PDF is checked for exactly one page of the requested size with live text.

## Output

```text
out/
  poster-a3.png                 2480 x 3508 (poster-a4.png with --paper a4)
  poster-a3.pdf                 one page, 297 x 420 mm (210 x 297 mm with --paper a4), fonts embedded
  poster-3x4.png                1080 x 1440
  speaker-01-4x5.png ...        1080 x 1350, one per speaker
  agenda-4x5.png                1080 x 1350 (when the brief has an agenda)
  deadline-reminder-4x5.png     1080 x 1350
  story-9x16.png                1080 x 1920, text kept clear of the top and bottom interface zones
  square-1x1.png                1080 x 1080
  banner-16x9.png               1920 x 1080
  audit-report.md / .json       fact tracing, weekday and order checks, rights, wording scan, contrast, file sizes
```

`audit-report.md` is written in the `--lang` language (English, Chinese, Japanese or Korean); field paths, file names, check codes and the JSON report stay in English.

The PDF has no bleed or crop marks; ask the print shop whether they need them. Read the audit report, compare it with the organiser's source once more, then publish by hand.

## Privacy

## Files in this skill

- `scripts/render.py`: the entry point (environment check, task start, rendering, page measurements, PDF check, atomic output).
- `scripts/page_checks.py`: the in-page fit and layout measurements and the PDF structure reader.
- `scripts/core/__init__.py`, `scripts/core/assemble.py`, `scripts/core/guards.py`, `scripts/core/guards_lists.py`, `scripts/core/lexicon.py`, `scripts/core/i18n.py`, `scripts/core/typeset.py`, `scripts/core/styles.py`, `scripts/core/art.py`, `scripts/core/css.py`, `scripts/core/cards.py`, `scripts/core/cards_social.py`, `scripts/core/report.py`: the assembly step (checks, styles, layouts, report text).
- `scripts/_export_snapshots.py`: development tool that exports reference cases of the assembly step.
- `scripts/_skill_environment.py`: environment check component.
- `scripts/sk_env.py`, `scripts/sk_browser.py`, `scripts/sk_fonts.py`, `scripts/sk_assets.py`, `scripts/sk_workspace.py`: browser discovery, headless rendering, font lookup, safe image binding and atomic output.
- `references/brief-format.md`, `references/guards.md`, `references/fonts.md`.
- `assets/brief.example.json`, `assets/brand-profile.example.json`.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
