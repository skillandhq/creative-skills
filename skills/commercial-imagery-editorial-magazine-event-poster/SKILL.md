---
name: commercial-imagery-editorial-magazine-event-poster
description: "杂志编辑风文化活动海报：给活动信息，出 A3 海报 PDF/PNG、3:4、9:16、1:1、16:9、讲者卡、日程和截止提醒。Editorial magazine event poster kit: A3 PDF, social sizes, speaker, programme and deadline cards."
license: Apache-2.0
compatibility: "Python 3.9+ with Pillow 9.1+; Google Chrome, Microsoft Edge or Chromium for local headless rendering; free SIL OFL fonts listed in references/fonts.md. Verified on Windows 11 with Python 3.14, Pillow 13 and Chrome."
metadata:
  pack: commercial-imagery
  version: "0.9.0"
  author: Skilland
---

# Editorial Magazine Cultural Event Poster (杂志编辑·文化活动海报)

Give the facts of one cultural event (title, date, time, venue, registration terms, speakers, programme) and, if you have one, a licensed photograph. One run returns a matching kit in the Editorial Magazine style: a high-contrast serif headline that changes colour where it crosses the edge of the photograph, narrow text columns, a pull quote, hairline rules and generous white space.

The kit is for talks, readings, screenings, exhibitions, workshops and community evenings run by societies, schools, libraries, galleries and small organisers. The same style carries across every format, so a monthly series looks like one publication.

## What you get

```text
<out>/
  poster-a3.pdf            A3 print poster, 297 x 420 mm, vector text (also prints on A4 at 71 %)
  poster-a3.png            the same poster, 2376 x 3360 px
  poster-3x4.png           3:4 feed poster, 1080 x 1440
  story-9x16.png           9:16 story, 1080 x 1920, key text kept inside the story safe zone
  square-1x1.png           1:1 post, 1080 x 1080
  banner-16x9.png          16:9 banner or screen slide, 1920 x 1080
  speaker-card-<n>.png     one 4:5 card per speaker, 1080 x 1350, initials monogram (up to 4)
  schedule.png             4:5 programme card, 1080 x 1350 (up to 8 rows)
  deadline-reminder.png    1:1 registration deadline reminder, 1080 x 1080
  audit-report.json        facts, guard results, fit and pixel checks
  audit-report.md          the same audit as a readable page in the output language
```

Speaker cards, the programme card and the deadline reminder appear only when the brief contains speakers, a schedule and a registration deadline. `--surfaces posters|social|cards` limits a run to one group.

- **Three moods of one style:** `ink-paper` (warm paper, ink black, vermilion; photo in colour), `midnight-press` (near-black page, cream type, brass; photo in black and white) and `olive-review` (sage paper, deep olive, burnt orange; duotone photo). Details in `references/style-guide.md`.
- **With or without a photograph:** without a hero photo the same layouts use a typographic colour block with a simple drawn disc, so the kit never depends on stock imagery.
- **Four languages:** `--lang en|zh|ja|ko` sets labels, date wording, weekday names, guard messages and line-breaking (strict CJK line breaking, Korean `keep-all`). Built-in labels are common standard wording; please review them for your region before publishing. English can show 12-hour times (`event.time_format: "12h"`) and month-first dates (`event.date_style: "mdy"`).

## When to use it

- Use: "Make the poster set for our film photography evening on 18 November, with speaker cards and a registration reminder", "Japanese version of the reading-night poster in the dark mood, social sizes only", "We have no photo; make the typographic version for the library talk".
- Do not use it for: automatic posting or bulk messaging (the skill only makes files), speaker portrait cards (cards carry initials monograms), or photographs and logos you are not licensed to use.

## First use: local tool check (offline, nothing counted)

Run the read-only check first. It does not open your brief or images and sends nothing:

```text
python -B "<skill folder>/scripts/render.py" --check-env --lang en
```

## Run locally

```text
python -B "<skill folder>/scripts/render.py" --check-env
python -B "<skill folder>/scripts/render.py" --brief brief.json --out out --lang en --mood ink-paper
```

## Options

| Option | Meaning |
|---|---|
| `--lang en\|zh\|ja\|ko` | output language (default `en`) |
| `--mood ink-paper\|midnight-press\|olive-review` | mood of the style (default `ink-paper`) |
| `--surfaces all\|posters\|social\|cards` | which group to render (default `all`) |
| `--photo-treatment auto\|original\|mono\|duotone` | override the mood's photo treatment |
| `--hero <file>` / `--logo <file>` | images inside the workspace (or set `hero.path` / `organizer.logo_path` in the brief) |
| `--compliance-mode strict\|warn` | exclusionary wording stops the run (`strict`, default) or is reported (`warn`) |
| `--preflight` | run every guard and write only the audit files |
| `--dump-core-io <folder>` | write the layout engine's input and output JSON for review |

## The brief

A JSON file; see `references/brief-format.md` and `assets/brief.example.json`.

- Required: `event.title`, `event.date` (YYYY-MM-DD), `event.start_time` (HH:MM, 24-hour), `event.timezone`, `event.venue.name`, `organizer.name`, and `confirmations.facts_verified: true` once the organiser has checked the facts.
- Recommended: `event.subtitle`, `event.kicker`, `event.intro`, `event.quote`, `event.end_time`, `event.doors_time`, `event.venue.address`, `event.admission`, `registration` (`deadline_date`, `deadline_time`, `condition`, `link`), `speakers[]`, `schedule[]`, `hero` (`path`, `credit`, `rights_confirmed`, `focus_x`, `focus_y`).
- Ask the user only for missing facts that change the result (date, time, timezone, venue, registration terms). Do not invent them.

## Guards (the run stops with a clear message in the chosen language)

Explained in `references/compliance-guide.md`:

- **Facts stay word for word.** Date, time, venue, admission, registration terms and the link are printed exactly as given on every surface; the audit lists a fact ledger per file. The weekday is computed from the date and must match `event.weekday` if you supply it (`WEEKDAY_MISMATCH`).
- **Time logic.** Real calendar date, 24-hour times, end after start (or `event.ends_next_day: true`), doors not after start, timezone present, registration deadline not after the start, programme rows in order and inside the event window (`BAD_DATE`, `BAD_TIME`, `TIME_ORDER`, `DOORS_AFTER_START`, `MISSING_TIMEZONE`, `DEADLINE_AFTER_EVENT`, `SCHEDULE_ORDER`, `SCHEDULE_OUTSIDE_WINDOW`).
- **Copy cannot contradict the facts.** A time or date written inside the subtitle, intro, quote, speaker or programme text must be one of the times or dates in the brief (`COPY_TIME_CONFLICT`, `COPY_DATE_CONFLICT`).
- **Image and logo rights.** A hero photo needs `hero.rights_confirmed: true`; a logo needs `organizer.logo_rights_confirmed: true` (`HERO_RIGHTS_UNCONFIRMED`, `LOGO_RIGHTS_UNCONFIRMED`). Speaker portraits are never placed; portrait fields are ignored with a note.
- **Inclusive wording.** Exclusionary audience limits in the four languages are flagged (`DISCRIMINATORY_TERM`).
- **Manual posting only** (`MANUAL_ONLY`), organiser confirmation (`FACTS_UNVERIFIED`), layout capacity (`TEXT_TOO_LONG`, `TOO_MANY_ITEMS`).
- **After rendering, on the device:** every surface is measured in the browser for text outside the canvas, overlapping text, overflowing zones, the story safe zone, a 17 px minimum type size, loaded images, exact pixel sizes and a one-page 297 x 420 mm PDF. A failed check writes nothing.

## Steps for the agent

1. Run `--check-env` for the chosen language; help install anything missing after the user agrees.
2. Run `--check-env` in the user's workspace and keep the task ID.
3. Write `brief.json` from the user's facts. Confirm the date, time, timezone, venue and registration terms with the user before setting `confirmations.facts_verified`. Put the photograph inside the workspace and confirm the user may use it.
4. Run the formal command. If a guard stops the run, relay the message, fix the brief with the user and rerun with the same task ID.
5. Show the user the files and `audit-report.md`. The user posts and prints the files personally.

## Files in this skill

- `scripts/render.py`: formal entry (offline `--check-env`, `--check-env`, workspace path checks, image slot binding, headline fit and layout audit, PNG and PDF rendering, atomic write).
- `scripts/core/__init__.py`, `scripts/core/assemble.py`: layout engine entry, JSON in and JSON out.
- `scripts/core/styles.py`: moods, colour tokens, contrast calculation.
- `scripts/core/i18n.py`: four-language labels, date and time wording, guard messages.
- `scripts/core/guards.py`: fact, time, rights and wording guards.
- `scripts/core/typefit.py`: headline line breaking and size planning.
- `scripts/core/templates.py`: HTML, CSS and SVG for every surface.
- `scripts/core/report.py`: readable audit report.
- `scripts/_export_snapshots.py`: deterministic reference cases (`--export-snapshots <file>`).
- `scripts/_skill_environment.py`: environment check.
- `scripts/sk_env.py`, `scripts/sk_browser.py`, `scripts/sk_fonts.py`, `scripts/sk_assets.py`, `scripts/sk_workspace.py`: browser discovery, headless rendering, font lookup, safe image slot binding (`HTMLParser`, `data-asset-id`, `is_relative_to`) and staged output.
- `assets/brief.example.json`: the brief behind the public samples ("Slow Light", a fictional event with fictional speakers).
- `references/brief-format.md`, `references/style-guide.md`, `references/compliance-guide.md`, `references/fonts.md`: brief fields, the written style specification, guard details and font downloads.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
