---
name: commercial-imagery-watercolor-birthday-anniversary-card
description: "水彩手绘生日与纪念日贺卡：给对象和场合，出 148×100 mm 含 3 mm 出血与裁切标记的打印 PDF、300 dpi PNG 和 1:1、9:16 电子卡。Watercolor birthday and anniversary card: print PDF with bleed plus e-cards."
license: Apache-2.0
compatibility: "Python 3.9+ with Pillow 9.1+; Google Chrome, Microsoft Edge or Chromium for local headless rendering; free SIL OFL fonts listed in references/fonts.md (Caveat, Kalam, and Noto Serif SC/JP/KR for Chinese, Japanese, Korean). Verified on Windows 11 with Python 3.14, Pillow 13 and Chrome."
metadata:
  pack: commercial-imagery
  version: "0.9.0"
  author: Skilland
---

# Watercolor Wash Birthday & Anniversary Card (水彩手绘·生日纪念日贺卡)

Give a name and an occasion; get one hand-painted-looking card in the Watercolor Wash house style, ready to print and ready to send as an image:

- a print PDF at the trim size plus 3 mm bleed on every side, with crop marks, a slug line, `TrimBox` and `BleedBox` (front and back pages, live text);
- 300 dpi bleed-size PNGs of the front and the back;
- a 1:1 e-card (`1080 x 1080`) and a 9:16 e-card (`1080 x 1920`, text kept clear of the top and bottom interface zones);
- `greeting-notes.md`, `audit-report.md` and `audit-report.json`.

The painting is generated, not pasted: every motif (balloons, a two-tier cake, a loose bouquet, a leaf wreath) is built from brush-shaped outlines and run through SVG filter chains that produce a wandering wet edge, a darker rim where pigment pools, uneven pigment density, fine granulation and cold-press paper tooth. Glazes are multiplied onto the paper, so overlapping colours mix the way transparent paint does. The same brief always paints the same card; `--variant` repaints the brushwork.

Three pigment moods are built in: `peony-blush` (rose, apricot, sage; default), `meadow-sun` (marigold, coral, leaf green, sky blue) and `indigo-dusk` (indigo, plum, teal, a touch of amber). Headlines use the handwriting faces Caveat and Kalam; Chinese, Japanese and Korean lines use Noto Serif SC/JP/KR with a Caveat flourish.

## When to use

- Use: "Make a watercolor card for Lina's 30th birthday from Mara and Jo, print and e-card", "结婚十周年贺卡，靛蓝色调，花环里放数字 10", "A6 postcard back, Korean, 3rd anniversary of being together".
- Do not use: sending or scheduling cards to a list of people, mail merge, or posting on someone's behalf. The skill makes one card per run and the user prints or sends it personally. Business greeting cards with a logo and a formal layout belong to other skills in this pack.

## First run: local tool check (offline, nothing counted)

```text
python -B "<skill folder>/scripts/render.py" --check-env --lang en
```

## Run locally

Every new render task is verified online with Skilland. When the service cannot be reached or declines, the run stops before any output is written.

This prints a task ID. The brief and the photo are read only after authorization succeeds:

```text
python -B "<skill folder>/scripts/render.py" --brief brief.json --out out --lang en --mood peony-blush
```

## Brief

A small JSON file; see `references/brief-format.md` and `assets/brief.example.json`.

- Required: `occasion` (`birthday` or `anniversary`) and `recipient`.
- Common: `milestone` (age or years), `event_date`, `birth_date` or `since_date` (the milestone is checked against the dates, or derived from them), `message`, `sender`, `back_message`.
- Anniversaries: `anniversary_kind` (`wedding`, `together`, `general`), `show_tradition` (adds the traditional name such as "Tin anniversary" for listed years).
- Optional photo: `photo` (a file inside the workspace) with `photo_authorized: true`; add `guardian_consent: true` when `subject_is_minor` is true.

## Options

| Option | Values | Notes |
|---|---|---|
| `--lang` | `en` (default), `zh`, `ja`, `ko` | Card language, built-in wording and report language |
| `--mood` | `peony-blush`, `meadow-sun`, `indigo-dusk` | Pigment set |
| `--motif` | `auto`, `balloons`, `cake`, `bouquet`, `wreath` | `auto`: balloons for birthdays, wreath for anniversaries |
| `--formats` | `all`, `print`, `digital` | Which deliverables to paint |
| `--print-size` | `148x100`, `a6`, `5x7` | Trim size; bleed is always 3 mm |
| `--back` | `note`, `postcard`, `none` | Back page: message or writing lines, postcard layout, or front only |
| `--tone` | `warm`, `formal` | Built-in wording register |
| `--variant` | `0` to `999` | Repaints the brushwork for the same brief |
| `--photo` | path inside the workspace | Framed inside the wreath; needs the rights confirmation |
| `--dump-core-io` | folder | Writes the assembly input and output JSON for inspection |

With a milestone, the wreath shows the number in its centre; without one it shows a painted heart. A photo always uses the wreath.

## Guards (run before anything is painted)

Messages are returned in the card language (English, Chinese, Japanese, Korean).

- `DATE_MISMATCH`, `DATE_ORDER`, `DATE_INVALID`, `MILESTONE_RANGE`: the age or year count must agree with the dates; dates must exist and be in order.
- `MILESTONE_MISMATCH`: a custom headline may not show a different number than `milestone`.
- `PHOTO_RIGHTS`, `MINOR_CONSENT`: a photo needs `photo_authorized: true`, and guardian consent for a minor.
- `MANUAL_ONLY`: recipient lists, automatic, scheduled or bulk sending are refused; the user sends the card personally.
- `UNSAFE_TEXT`, `TEXT_TOO_LONG`, `TEXT_TYPE`, `BOOLEAN_REQUIRED`, `OPTION_INVALID`, `OCCASION_REQUIRED`, `RECIPIENT_REQUIRED`: plain text only, within the length the card can hold.
- After rendering, the local shell checks the real page: text inside the canvas and the safe area (5 mm inside the trim line in print), no clipped or overlapping lines, exact pixel sizes, PDF page count and sheet size.
- Notes that do not block: `WORDING_REVIEW` (always), `SENSITIVE_WORD`, `TRADITION_REVIEW`, `MOTIF_SWITCHED`.

Built-in greeting lines are common standard expressions composed mechanically from the brief. `greeting-notes.md` lists every line on the card with its source; ask the user to read them once for their relationship and local custom before printing or sending. See `references/greeting-guide.md`.

## Output

```text
<out>/
  print/card-148x100mm-bleed3mm.pdf   front + back, 168 x 120 mm sheet, crop marks, TrimBox/BleedBox
  print/front-148x100mm-bleed.png     1819 x 1252 px (154 x 106 mm at 300 dpi)
  print/back-148x100mm-bleed.png      1819 x 1252 px
  digital/ecard-1x1.png               1080 x 1080
  digital/ecard-9x16.png              1080 x 1920
  greeting-notes.md                   wording table, print and sending notes
  audit-report.md                     painting, print geometry, checks
  audit-report.json                   structured audit, DOM fit results, PDF boxes, file sizes
```

For `--print-size a6` the names use `a6` (154 x 111 mm bleed size, 1819 x 1311 px); for `5x7` they use `5x7` (183.8 x 133 mm, 2171 x 1571 px). Print the PDF at 100% scale and trim on the crop marks. Paper and printing advice is in `references/style-guide.md`.

## Files in this skill

- `scripts/render.py`: the entry point (tool check, licence, brief and photo reading, slot binding, rendering, page audit, atomic commit).
- `scripts/core/__init__.py`, `scripts/core/assemble.py`: the pure assembly entry `assemble_watercolor_card`.
- `scripts/core/tokens.py`: pigment moods, sheet sizes, type roles, contrast maths.
- `scripts/core/paint.py`: brush geometry and the watercolour filter recipes.
- `scripts/core/motifs.py`: washes, foliage, roses, anemones, balloons, cake, wreath.
- `scripts/core/layout.py`: per-format layouts, handwriting layer, print sheet with crop marks.
- `scripts/core/greetings.py`: four-language greeting lexicon and date formats.
- `scripts/core/guards.py`: brief validation and the guard messages.
- `scripts/core/report.py`: greeting notes and audit text.
- `scripts/_export_snapshots.py`: deterministic golden cases of the pure core (`--export-snapshots <file>`).
- `scripts/_skill_environment.py`: environment check.
- `scripts/sk_env.py`, `scripts/sk_browser.py`, `scripts/sk_fonts.py`, `scripts/sk_layout.py`, `scripts/sk_assets.py`, `scripts/sk_workspace.py`: browser discovery, headless rendering, font resolution, fit and overlap audit, safe slot binding, staging.
- `assets/brief.example.json`: the brief of the public sample ("Happy 30th, Lina"; demo data).
- `references/brief-format.md`, `references/style-guide.md`, `references/greeting-guide.md`, `references/fonts.md`.

## Limits

- One card per run, two occasions (birthday, anniversary). No envelopes, no folded four-panel imposition.
- Colours are sRGB; the PDF is not converted to CMYK. Ask the print shop whether they accept RGB (most digital presses do).
- The paper texture is part of the image. On strongly textured stock, test one print first.
- Chinese and Japanese lines break between characters (no dictionary word segmentation); keep a custom headline short enough for one line.
- Very long names or messages are refused with `TEXT_TOO_LONG` instead of being shrunk below 6.5 pt.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
