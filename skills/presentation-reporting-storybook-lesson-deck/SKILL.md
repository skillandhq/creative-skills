---
name: presentation-reporting-storybook-lesson-deck
description: 把课程内容做成绘本童趣风 16:9 可编辑课件、A4 讲义 PDF、练习答案与事实清单。Turn lesson notes into an editable 16:9 Storybook PPTX, A4 handout PDF and answer key.
license: Apache-2.0
compatibility: Python 3.9+ (standard library only). A4 PDFs and PNG previews need local Google Chrome or Microsoft Edge plus Noto Sans fonts (optional Patrick Hand/Kalam/Nunito for storybook A4 headings).
metadata:
  pack: "presentation-reporting"
  version: "0.9.0"
  author: "Skilland"
---

# Storybook Lesson Deck

Use this Skill when a teacher, tutor or family educator wants a warm, eye-friendly **Storybook** teaching kit from a lesson outline, story arc, core concepts, comparison tables, journey step maps and practice exercises.

One run delivers:

- `deck.pptx`: an editable 16:9 PowerPoint deck styled on warm watercolor storybook paper (`warm-cream`, `forest-tale` or `sunny-picnic`) with a bound book-spine stitch, top bookmark ribbon, folded-corner story frames, watercolor brush underlines, leafy medallions, **Storybook Note** & **Story Scene** callout frames, 24 100% original zero-text watercolor characters and storybook props ("Woodland & Sky Friends"), editable native discovery tables, story journey step maps, mix-up vs. discovery cards, worked examples, story quizzes, home & family extension prompts, and an Answer Key section. Every text box and table stays natively editable.
- `handout.pdf` and `handout.html`: an ink-saving white-ground A4 portrait student handout featuring a book-spine banner with the lesson character medallion, Name/Class/Date lines, a 5-leaf storybook progress tracker, lesson notes, story scene & takeaway callouts, discovery tables, a **My Storybook Sketch & Reflection** corner, age-banded writing lines and a **Tip for Parents & Caregivers** box.
- `answers.pdf`, `answers.html` and `exercises-and-key.md`: the teacher's reference answer key and age-adapted guidance (A4 PDF and Markdown), verified 1-to-1 against the slides and student handout.
- `fact-check.md`: a structured scientific fact-check and curriculum source provenance checklist covering every lesson claim, story scene, mix-up/discovery pair, calculation and visual originality audit.
- `numbers.json`: an `sk_numbers` calculation ledger recording every verified arithmetic expression across worked examples and exercises.
- `check-report.md` and `result.json`: verification of child age-appropriateness, copyrighted picture-book/cartoon IP interception, unsupported-claim flags, answer completeness, 4-way question/answer agreement, rear-row projection font size (`S_min`), watercolor-paper WCAG contrast ratios, PPTX structural check (`check.md`) and textbook/image copyright audit.
- `slide-NN.png`, `preview.pdf`, `preview.html`, `handout-page1.png`, `answers-page1.png`, `back-row.png`, `deck-profile.json`.

## How this differs from related Lesson Decks

- **Lesson Deck Studio (`presentation-reporting-lesson-deck-studio`, PPT-071):** the general multi-style classroom anchor across broad age groups.
- **Chalkboard Lesson Deck (`presentation-reporting-chalkboard-lesson-deck`, PPT-076):** dark matte chalkboard surfaces with dry-brush chalk dust for dimmed classrooms.
- **Crayon Kids Lesson Deck (`presentation-reporting-crayon-kids-lesson-deck`, PPT-077):** primary wax-crayon textures on drawing-pad paper.
- **Kawaii Cute Lesson Deck (`presentation-reporting-kawaii-cute-lesson-deck`, PPT-078):** pastel macaron journal paper with scalloped bunting and washi-tape stickers.
- **Storybook Lesson Deck (`presentation-reporting-storybook-lesson-deck`, PPT-079):** warm **watercolor picture-book paper** (warm cream, forest tale, sunny picnic) with a bound book-spine stitch, folded-corner story frames, watercolor brush underlines, **Story Scene** narrative boxes, **Home & Family Extension** parent tips, 24 100% original procedural woodland & sky characters/props, and handwritten-feel A4 storybook headings.

## Supported languages

Communicate with the user in their language. Decks, A4 portrait handouts, teacher answer keys, fact-check sheets and Markdown exercise sheets are tested in English (`en`), Simplified Chinese (`zh`), Japanese (`ja`) and Korean (`ko`). Pass `--language <en|zh|ja|ko>` and write the brief in that language.

## Run locally

Run every command from the user's own workspace directory, never from inside the Skill installation folder.

1. **Check local tools offline:**
   `python <skill>/scripts/render.py --check-env --language <lang>`
   `python <skill>/scripts/render.py --check-env --language <lang>`
   This contacts Skilland once to verify the local execution and prints a Task ID. Only the licence key, Skill slug, version, Task ID, agent category and OS type are sent; all lesson materials stay on the user's computer. Stop if refused.
3. **Read user materials, write the brief, and build:**
   `python <skill>/scripts/render.py brief.json out-folder --language <lang>`

## Workflow

1. **Gather lesson materials:** Collect title, optional subtitle, subject, grade/age (defaults to elementary `g35` if omitted), duration, preferred warm watercolor palette (`warm-cream`, `forest-tale`, `sunny-picnic`), cover character (from our 12 original storybook characters), room dimensions (`screen_height_m`, `last_row_m`), curriculum sources, objectives, story opening warm-up, concepts (points, optional `takeaway` Storybook Note or `story_scene` frame, table, step map, myth/fact), activities, worked examples, practice exercises with reference answers, summary, home extension and optional `family_tip`.
2. **Write the UTF-8 JSON brief** following `references/brief-format.md` (`assets/brief.example.json` is a minimal runnable brief). Preserve the teacher's wording and answers. Mark uncertain facts with `[TBC: …]` / `【待核实：…】` / `【要確認：…】` / `[확인 필요: …]`.
3. **Run the formal build command** into a new or empty writable folder.
   - **Original storybook IP guardrail:** Requests referencing external copyrighted picture-book, cartoon or film franchises/characters stop the build (exit code `2`, nothing delivered). Replace with one of our 12 original characters (`little-fox`, `paper-plane`, `book-sprite`, `cloud-floater`, `hedge-pal`, `acorn-owl`, `snail-post`, `sprout-deer`, `lantern-firefly`, `kite-bird`, `turtle-boat`, `moon-bear`). For plain text-only literature discussion without third-party images, set `"allow_character_mentions": true`.
   - **Child safety guardrail:** For K-8 lessons, violent, frightening or adult-only terms stop the build (exit code `2`, nothing delivered). Remove unsuitable wording, or set `"allow_sensitive_terms": true` only for an approved safety-education lesson.
   - **Missing answers blocked by default:** Any non-open practice exercise missing a reference answer stops the build (exit code `2`, nothing delivered). Supply each answer, or set `"allow_tbc_answers": true` only for an unfinished draft.
   - **Arithmetic verification:** Supply `check.expr` on calculation exercises and worked examples so `sk_numbers` recomputes and logs every result in `numbers.json`; any mismatch stops the build (exit code `2`).
   - If `FitError` (exit code `1`) occurs because text cannot fit at classroom projection size (`S_min`), shorten that specific field without altering facts and re-run into a new folder with the same.
4. **Review `fact-check.md`, `check-report.md` and `check.md`:** Verify every science/curriculum fact against `sources` and report every pending confirmation to the teacher.
5. **Reuse across a semester:** Save `deck-profile.json` next to the next lesson's brief and add `"profile": "deck-profile.json"` to keep the same watercolor palette, character, room size, seed and class accent colour.

## Safety, copyright and projection rules

- **100% original procedural artwork:** All 12 storybook characters, 12 storybook props, folded-corner story frames and watercolor paper textures are generated in code with zero letters or digits. Never imitate external copyrighted picture-book or cartoon characters and never embed real children's portraits, real student names, textbook scans or publisher illustrations.
- **Image permissions:** Teacher-supplied PNG/JPEG images are embedded only when `alt`, `credit` and `license` are all provided; school logos require `"permission": true` and `alt`.
- **Facts & sources (`fact-check.md`):** Never invent facts, numbers, dates or citations. Always list curriculum sources in `sources` and verify `fact-check.md` before class.
- **Warm eye-care bright-room projection:** Soft cream/forest/picnic watercolor paper prevents glare while keeping contrast high (deep walnut/pine ink ≥ 11:1, accent labels ≥ 4.5:1), and the white-ground A4 portrait handout saves printer ink.

## Fonts and browser requirements

- Editable PPTX slides use `Noto Sans` (Latin) and `Noto Sans SC` / `Noto Sans JP` / `Noto Sans KR` (CJK) for exact layout metrics across PowerPoint, Keynote and LibreOffice.
- A4 handouts and answer keys automatically use friendly handwritten/rounded SIL OFL Latin faces (`Patrick Hand` or `Kalam` headings, `Nunito` or `Quicksand` body) when found locally or via `--fonts-dir`, falling back cleanly to `Noto Sans`.
- Fonts are **not** bundled in the Skill package; install static SIL OFL fonts from Google Fonts:
  - Noto Sans: https://fonts.google.com/noto/specimen/Noto+Sans
  - Noto Sans SC: https://fonts.google.com/noto/specimen/Noto+Sans+SC
  - Noto Sans JP: https://fonts.google.com/noto/specimen/Noto+Sans+JP
  - Noto Sans KR: https://fonts.google.com/noto/specimen/Noto+Sans+KR
  - Optional handwritten/rounded A4 Latin fonts: Patrick Hand (https://fonts.google.com/specimen/Patrick+Hand), Kalam (https://fonts.google.com/specimen/Kalam), Nunito (https://fonts.google.com/specimen/Nunito)
- Pass extra local font folders with `--fonts-dir <DIR>` (repeatable).
- A4 PDF printing and PNG previews use local Google Chrome or Microsoft Edge (found offline, or pass `--browser <PATH>`). Without a browser, pass `--no-preview` to honestly deliver editable `deck.pptx`, printable A4 `handout.html` and `answers.html`, `exercises-and-key.md`, `fact-check.md`, `numbers.json` and reports.

## Package files

- `scripts/render.py`: formal entry (`--check-env`, `--check-env`, build).
- `scripts/sk_env.py`, `scripts/sk_workspace.py`, `scripts/sk_numbers.py`: offline tool discovery, atomic staging and exact arithmetic ledger.
- `scripts/storybook_plan.py`: brief validation, projection size rule, age bands, copyrighted picture-book IP guardrail, child safety guardrail, `sk_numbers` arithmetic verification and answer/image checks.
- `scripts/storybook_art.py`: pure-stdlib procedural watercolor storybook paper, bound book-spine stitch, folded-corner story frames, watercolor underlines, leafy medallions, arrows, ticks and 24 100% original zero-text characters & props.
- `scripts/storybook_slides.py`: 16:9 Storybook slide builder (cover, goals, story opening, concepts with Storybook Note & Story Scene frames, native tables, journey maps, mix-up/discovery cards, worked examples, practice, recap, home & family extension, and answer key).
- `scripts/storybook_docs.py`: ink-saving A4 portrait storybook handout with 5-leaf tracker, sketch corner and parent tip, A4 teacher answer key, `exercises-and-key.md`, `fact-check.md`, `back-row.png` and 4-way agreement check.
- `scripts/storybook_check.py`: classroom projection, watercolor WCAG contrast, A4 PDF, IP originality and child-safety report (`check-report.md`).
- `scripts/storybook_text.py`: 4-language storybook UI labels.
- `scripts/skilland_pptx/`: bundled PPTX generator, checker and preview engine.
- `scripts/_skill_environment.py`: environment check component.
- `assets/styles/storybook-lesson.json`: 3 warm watercolor palettes and WCAG contrast table.
- `assets/brief.example.json`: minimal runnable example brief.
- `references/style-spec.md`, `references/style-test-brief.md`, `references/brief-format.md`: written style specification, test brief and JSON brief guide.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
