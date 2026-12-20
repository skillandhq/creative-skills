---
name: presentation-reporting-warm-earth-portfolio
description: "给作品图和说明，得暖调大地色风格的可编辑作品集 PPT 与同稿 PDF，并核对作品授权与保密。Warm Earth portfolio: editable 16:9 PPTX plus PDF from your works and notes, with a rights check."
license: Apache-2.0
compatibility: Python 3.9+ with Pillow (reads the size of your pictures and prepares them for the slides). The PDF and slide PNG previews need LibreOffice and Google Chrome or Microsoft Edge, plus the Noto Serif and Noto Sans fonts (and Noto Serif and Noto Sans SC, JP or KR for Chinese, Japanese or Korean). With --no-preview you still get the editable PPTX, notes and audit, without the PDF. Each task needs an internet connection for the, .
metadata:
  pack: presentation-reporting
  version: "0.9.0"
  author: Skilland
---

# Warm Earth Neutral Portfolio (暖调大地色 · 作品集)

Turn one JSON brief and a folder of pictures into a portfolio deck in the Warm Earth style: beige paper with a fine grain, terracotta accents, olive or charcoal as a quiet second colour, serif headings, one large picture per work and a calm caption column.

It suits ceramicists, product and furniture makers, interior and spatial designers, illustrators, photographers and anyone whose work is best shown large with few words.

Languages: English (`en`), Simplified Chinese (`zh`), Japanese (`ja`), Korean (`ko`). Slide size: 16:9. Moods: `terracotta` (beige paper, clay red), `olive-grove` (oat paper, olive green), `kiln-charcoal` (warm charcoal paper, pale clay).

## Scope

This Skill makes the portfolio deck (PPTX) and the same deck as a PDF. It does not make a resume or a LinkedIn banner; for those use a resume Skill.

## What you get

```text
out/
  portfolio.pptx          Editable deck: native text boxes, shapes and your pictures
  portfolio.pdf           The same deck as PDF, rendered from the PPTX by LibreOffice
  slides/slide-01.png ... One PNG per slide (1920 x 1080)
  speaker-notes.md        Talking points, one section per slide (also stored in the PPTX)
  audit-report.json       Rights ledger, guard results, contrast figures and file hash
  audit-report.md         The same audit for people to read
  structure-check.md      PPTX structure and layout check from the bundled writer
  run-summary.json        File list for this run
```

Slides, in order and only when the brief has content for them: cover, about, list of works (from 3 works), one plate per work, a details page for works with 2 or 3 pictures, process, record (exhibitions, recognition, clients), contact. A brief holds 1 to 8 works with up to 3 pictures each.

Plates change with the picture: a full-height picture on the left, a picture on a clay-coloured slab on the right, or, for pictures at least 1.5 times as wide as high, a wide picture above three caption columns. A work without a picture gets a typographic plate.

With `--no-preview` the PDF and PNG files are left out.

## Rights, confidentiality and truthful content

The run stops, and nothing is written, when the brief does not put these on record:

- `declarations.content_is_accurate` and `declarations.rights_confirmed` must both be `true`.
- Every work needs `rights.status`: `own_work`, `client_work` (with a `permission_note` saying who agreed and when) or `under_nda` (only with `nda_cleared: true` and a `permission_note`; otherwise `NDA_NOT_CLEARED`).
- Text that carries a confidentiality marker such as "confidential", "internal only", 机密, 社外秘 or 대외비 is refused (`CONFIDENTIAL_MARKER`).
- Every picture needs `alt` and a `source` (`own`, `client_supplied`, `licensed`); the last two need a `credit`. A picture with `people: true` needs `likeness_consent: true`; the portrait needs `consent: true`.
- Pictures marked `ai_generated: true` are labelled on the slide.
- Award wording such as "award-winning" needs an entry in `record.recognition` with year and issuer (`UNSUPPORTED_AWARD_CLAIM`). Claims nobody can check, such as "world's best" or 业界第一, are refused (`ABSOLUTE_CLAIM`).
- A client is named in `record.clients` only with `named_with_permission: true`.
- Years must be real, in order, and not after `portfolio.year`.

The Skill records what you declare; it cannot read your contracts. Read your agreements again before you share the file. More in `references/rights-checklist.md`.

## How to run

All commands run from the folder that holds your brief and pictures.

1. Check the local tools. This reads no material and sends no request:

   ```text
   python -B scripts/render.py --check-env --lang en
   ```

2. Start a task. This verifies the licence online and prints a task id:

3. Produce the portfolio with that task id:

   ```text
   python -B scripts/render.py --brief brief.json --out out
   ```

   Rerunning with the same task id after a correction is not counted again.

Options: `--mood terracotta|olive-grove|kiln-charcoal`, `--lang en|zh|ja|ko`, `--paper grain|plain`, `--no-preview`, `--fonts-dir DIR` (extra font folder; `./fonts` is found automatically), `--register-fonts` (Windows only, off by default; see below), `--soffice PATH`, `--browser PATH`, `--dump-core-io DIR` (writes the layout step input and output for inspection). Command-line options win over the same fields in the brief.

`--register-fonts` matters only on Windows and only when the fonts are in `./fonts` or `--fonts-dir` but not installed. LibreOffice writes the PDF with installed fonts, so without this option the PDF shows a substitute for such a family (the PPTX and the slide PNG files are not affected). With the option, those font files are registered for the current Windows sign-in session while LibreOffice writes the PDF and are unregistered as soon as it has finished; for those seconds other programs of the same session can see them. Nothing is copied into the system and no setting is written. Use it only when the user agrees; otherwise suggest installing the fonts. Details are in `references/fonts.md`.

## The brief

A UTF-8 JSON file; picture paths are relative to the brief. The full field list is in `references/brief-format.md`, and `assets/brief.example.json` is a complete example (the fictional ceramicist and spatial designer Tamsin Reyes, six works, ten pictures; the pictures themselves are not included).

When the user gives loose material instead of JSON, write the brief for them. Ask only for what changes the result: which works, which pictures belong to which work, the rights status of each work, and the two declarations. Never invent clients, awards, dates or permissions; leave a field out when the user has not given it.

## Editing the result

Every text is a native text box and every picture a native picture: change wording, swap or re-crop a picture, or move a block in PowerPoint or LibreOffice Impress. Headings use Noto Serif, captions Noto Sans. The paper grain is a small tile image set as the background of the slide master; choose `--paper plain` for a flat colour. The style is described in `references/style-spec.md`, fonts in `references/fonts.md`.

Previews in this Skill are rendered with LibreOffice. Other presentation programs may wrap a line slightly differently; check the deck once in the program you present with.

## What is sent and what stays local

To lay out the deck, the text of the brief (names, titles, descriptions, rights fields) and the width and height of each picture are sent over HTTPS to Skilland. They are processed in memory only: not stored, not logged and not used for AI training. Picture files never leave your computer; they are placed into the deck locally.

## Files in this Skill

- `scripts/render.py`: the entry point described above.
- `scripts/_materials.py`: reads the brief, checks that pictures are inside the workspace, measures and prepares them.
- `scripts/_pptx_writer.py`: writes the PPTX from the layout; adds the paper grain, serif East Asian faces and label spacing.
- `scripts/_paper.py`: draws the paper grain tile.
- `scripts/_preview.py`: PDF and slide PNGs through LibreOffice and the browser.
- `scripts/_export_snapshots.py`, `scripts/_snapshot_cases.py`: development helper that exports reference cases of the layout step.
- `scripts/core/__init__.py`, `scripts/core/tokens.py`, `scripts/core/i18n.py`, `scripts/core/messages.py`, `scripts/core/guards.py`, `scripts/core/layout.py`, `scripts/core/plates.py`, `scripts/core/slides.py`, `scripts/core/audit.py`: the layout step (style, guards, page geometry, wording, audit).
- `scripts/_skill_environment.py`: and environment report.
- `scripts/sk_assets.py`, `scripts/sk_env.py`, `scripts/sk_fonts.py`, `scripts/sk_workspace.py`: workspace path checks, tool discovery, font discovery, safe output folders.
- `scripts/skilland_pptx`: the bundled PPTX writer and checker.
- `references/brief-format.md`, `references/style-spec.md`, `references/fonts.md`, `references/rights-checklist.md`.
- `assets/brief.example.json`.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
