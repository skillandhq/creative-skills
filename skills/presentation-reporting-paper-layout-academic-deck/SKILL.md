---
name: presentation-reporting-paper-layout-academic-deck
description: "Turns research materials into an editable Paper Layout academic PPTX with serif headings, booktabs tables, numbered captions, references and backup slides. 给研究材料，生成论文版式学术汇报 PPT。"
license: Apache-2.0
compatibility: Python 3.9+ (standard library only). PNG and PDF previews need Google Chrome or Microsoft Edge and the SIL OFL Noto fonts listed below; pass --no-preview for offline PPTX, notes and audit only.
metadata:
  pack: presentation-reporting
  version: "0.9.0"
  author: Skilland
---

# Paper Layout Academic Deck

Turn a researcher's paper summary, research questions, methodology, quantitative metrics, tables, figures, findings, limitations, references and anticipated Q&A into a **Paper Layout** academic presentation package: an editable `.pptx` (main paper slides plus an independent Supplementary & Backup Slides section and embedded speaker notes), per-slide PNG previews and `preview.pdf`, a slide-by-slide speaker script (`speaker-notes.md`), an exact calculation ledger (`numbers.json`), and an academic evidence, numbering and citation audit (`check-report.md` and `evidence-audit.json`).

Built on the **Academic & Defense** product-line anchor (`PPT-106`) with its own written **Paper Layout** specification (`references/style-spec.md`), this Skill applies journal/monograph typography across every slide: `Noto Serif` titles and subheadings, editorial running headers and double/hairline rules, two-column academic grids with structured Margin Notes and Reading Notes rails, LaTeX `booktabs`-style three-line tables (numbered captions above, footnotes below), numbered figure captions (`Fig. 1` / `图 1` below), Chinese academic/degree cover support, `GB/T 7714-2015` and `APA 7th` bibliographies, and three Paper Layout palette variants (`journal-white`, `slate-academic`, `humanities-ivory`).

## When to use

- **Use:** Weekly lab/group seminars, semester research progress talks, conference paper presentations, journal club reports, or Chinese/international degree research briefings where classic paper typography, booktabs tables, strict figure/table numbering, and bibliographic rigor are required.
- **Do not use:** Academic posters (`A0`/`A1` custom canvas sizes are not supported in version 1—only `16:9` and `4:3` slide decks), ghostwriting paper text, inventing experimental numbers or citations, or generating native PowerPoint chart objects (version 1 draws comparison bar charts with editable vector shapes while keeping text and tables natively editable).

## Check local tools before first use

This Skill needs:

| Tool | Purpose | If missing |
|---|---|---|
| Python 3.9+ | Runs the standard-library PPTX generator and audit scripts | Cannot build; must install first |
| Google Chrome or Microsoft Edge | Renders per-slide PNGs and `preview.pdf` | Still delivers `.pptx`, speaker notes, `numbers.json`, audit reports and `preview.html`; pass `--no-preview` to skip browser rendering |
| Noto Serif & Noto Sans (all presets) | Matches Paper Layout serif headings and clean sans body/tables | Check lists missing fonts with official Google Fonts download pages |
| Noto Sans SC / JP / KR (Chinese / Japanese / Korean) | CJK typography (never bundled due to file size) | Same as above; install static fonts from Google Fonts or pass `--fonts-dir` |

CJK fonts are never bundled. The generator checks installed fonts first and accepts `--fonts-dir <dir>` (repeatable). Official SIL OFL download pages (install static files inside `static/` for reliable PowerPoint and WPS weights): [Noto Serif](https://fonts.google.com/noto/specimen/Noto+Serif), [Noto Sans](https://fonts.google.com/noto/specimen/Noto+Sans), [Noto Sans SC](https://fonts.google.com/noto/specimen/Noto+Sans+SC), [Noto Sans JP](https://fonts.google.com/noto/specimen/Noto+Sans+JP), [Noto Sans KR](https://fonts.google.com/noto/specimen/Noto+Sans+KR).

Locate Python first: on Windows try `py -3 --version` then `python --version` (avoid `python3`, which can point to the Microsoft Store stub); on macOS/Linux try `python3 --version`. Refer to the working command as `<python>` below. If Python 3.9+ is missing, ask the user to install it and continue in the same conversation once installed.

```text
<python> "<installed-skill-dir>/scripts/render.py" --check-env --language en --preset journal-white
```

## Verify the licence once tools are ready

The sibling `introduce.md` summarizes inputs, deliverables and example prompts; the bundled licence matches the website terms.

Help (`--help`), static previews can be opened directly. Before reading the user's brief, opening figure images or building, run `--check-env` from the buyer's writable personal workspace (working directory = workspace, script path = installed Skill):

Initial launch supports Codex and Cursor on Windows; macOS combinations and native Windows Claude Code are pending verification. Set `<agent-category>` to `codex`, `cursor` or `claude-code` (`unknown` if unrecognized).

Keep the returned Task ID and reuse it across revisions, palette swaps (`journal-white`, `slate-academic`, `humanities-ivory`), `16:9`/`4:3` rebuilds and citation-format changes for the same research talk:

```text
<python> "<installed-skill-dir>/scripts/render.py" brief.json paper-out --language en --preset journal-white
```

## Required inputs and academic integrity rules

| Input | Required | If missing or invalid |
|---|---|---|
| Paper / report title | Yes | Ask first; cannot build without a title |
| Author, affiliation, venue/degree, date, abstract, keywords | Recommended (advisor & department recommended for Chinese degree cover) | Missing core metadata renders as `[TBC: …]` / `【待确认：…】` and lists in `check-report.md`; never invented |
| Introduction context and research questions (`RQ1`…) | Yes | Ask first; script stops with exit code `2` |
| Methodology pillars (`1..3`), optional `margin_note` & `setup_rows` | Yes | Ask first; script stops with exit code `2` |
| Quantitative results (`metrics`, `tables`, `figures`) | Recommended | Copy user numbers verbatim; stated deltas/totals are verified via `sk_numbers` and hard-blocked on mismatch |
| Findings / conclusions (`conclusions` or `findings`) with `evidence_refs` | Yes | **Hard-blocked (exit code `2`)** if any finding lacks an explicit `Fig. N`, `Table N`, `[N]` or paper section anchor, or points to an undeclared item |
| Limitations & future work | Recommended | Rendered as `[TBC]` and flagged in `check-report.md`; never fabricated |
| References (`references`) | Recommended (required if in-text `[N]` citations appear) | Missing authors/year/title/venue or dangling `[N]` citations are **hard-blocked (exit code `2`)** |
| Backup slides (`backup_slides`: `qa`, `table`, `figure`, `bullets`) | Recommended | Builds main deck and notes missing backup slides in `check-report.md` |
| Language, palette variant, aspect ratio, citation style, lab profile | No | Defaults to `en`, `journal-white`, `16:9`, `apa` (`gbt7714` when `zh`), no brand override |

**Strict no-ghostwriting & no-fabrication policy:** Organize only research material supplied by the user. Never write synthetic paper claims, invent metrics, p-values, sample sizes, citations, or limitations. Copy every user number verbatim into the JSON brief without rounding. Placeholder tokens (`TBD`, `TODO`, `fake ref`, `p < xxx`, `假数据`, `待补文献`) in any narrative, caption, table, finding, or reference are blocked with exit code `2`. Institution logos are embedded only when `logo_authorized` is explicitly `true`.

See `references/style-spec.md` for the written Paper Layout visual specification, `references/brief-format.md` for the complete JSON schema and error codes, and `references/brief.json` for a complete fictional English example.

## Workflow

1. Run `--check-env` first; install missing tools only after user approval, or use `--no-preview` if the user wants PPTX, speaker notes and audit reports only.
2. Run `--check-env` before reading the user's paper files or figure images.
3. Structure the user's research material (title, abstract, keywords, motivation, RQs, methodology, margin notes, quantitative results, booktabs tables, figures, grounded findings, limitations, references and backup Q&A) into a UTF-8 JSON brief. Keep all source numbers verbatim and leave unknown optional metadata blank so it surfaces as TBC.
4. Run `scripts/render.py <brief.json> <new-empty-out-dir>` with optional flags: `--language en|zh|ja|ko`, `--preset journal-white|slate-academic|humanities-ivory`, `--size 16:9|4:3`, `--citation-style apa|gbt7714`, `--seed 1..9999`, `--brand profile.json`, `--fonts-dir DIR`, `--no-preview`.
5. Inspect `check-report.md` and `evidence-audit.json`. On exit code `2` (missing evidence link, dangling figure/table/citation, numbering gap, placeholder content, or arithmetic mismatch), report the exact error to the user and fix the brief with the same. On exit code `1` (`Text does not fit`), tighten the flagged text without altering facts and rerun into a new output folder with the same.
6. Visually inspect at least the cover slide, a booktabs table slide, a numbered figure slide, the Findings-to-Evidence matrix, and the References slide before delivering, and report every TBC item clearly to the user.

## Outputs

```text
paper-out/
  deck.pptx             Editable PPTX: Paper Layout main slides + Supplementary/Backup divider & [B1..Bn] slides + embedded notes
  slide-01.png …        Per-slide previews (1920x1080 for 16:9; 1440x1080 for 4:3)
  preview.pdf           Full slide deck PDF
  preview.html          Browser-viewable SVG preview
  speaker-notes.md      Slide-by-slide speaker script with speaking-time estimate (matches PPTX notes)
  numbers.json          Exact Decimal inputs, computed deltas/ratios, verified statements and ledger formulas
  evidence-audit.json   Machine-readable finding-to-evidence map, figure/table numbering registry and citation audit
  check-report.md       Human-readable verification report (traceability, numbering, citations, timing, TBCs, PPTX check)
  check-report.json     Machine-readable combined check report
  style-run.json        Palette variant, cover/results variants, brand notes, colours, fonts and PPTX SHA-256
  layout.json           Per-textbox layout measurements and fullest boxes
```

## Quality checklist (verify before delivery)

- [ ] `check-report.md` shows **PASS**: 100% of findings mapped to verified paper evidence, 0 untraced numbers, 0 numbering gaps/duplicates, 0 dangling `[N]` citations, 0 PPTX structural/overflow errors.
- [ ] Every content slide displays the Paper Layout running header, `Noto Serif` heading, editorial rules, and bottom folio.
- [ ] Tables show numbered captions above the top `booktabs` rule (`Table 1.` / `表 1`) and footnotes below the bottom rule; figures show numbered captions below the frame (`Fig. 1.` / `图 1`).
- [ ] References follow `GB/T 7714-2015` or `APA 7th` with complete author, year, title and venue fields.
- [ ] Chinese academic/degree cover shows all supplied metadata fields when enabled; unauthorized logos are omitted.
- [ ] Backup slides are cleanly separated after the Closing slide with `[B1]`..`[Bn]` jump codes.
- [ ] Previews have crisp serif/sans contrast with zero overlap or clipping; text and tables stay directly editable in PowerPoint, WPS and LibreOffice Impress.

## Common mistakes

- Leaving a finding without `evidence_refs` or referencing `Table 3` when only two tables exist: blocked with exit code `2` (`missing_evidence` / `dangling_evidence_ref`).
- Skipping figure/table numbers (e.g. `Fig. 1` then `Fig. 3`): blocked with exit code `2` (`numbering_gap`). Omit `number` for automatic sequential numbering.
- Supplying a pre-rounded delta or column total that disagrees with exact `Decimal` arithmetic: blocked with exit code `2` (`number_mismatch`) showing both values and the exact difference.
- Citing `[5]` in the abstract, body, table cell, caption, or margin note without defining reference `5`: blocked with exit code `2` (`dangling_citation`).
- Passing a conflicting `--language` against `output_language` in the brief, or writing to a non-empty output folder: stops with exit code `2`; align and retry with the same.

## References (read as needed)

- `references/style-spec.md`: Written Paper Layout style specification (`skilland.paper-layout-style/1`) documenting typography, rules, two-column/margin grids, booktabs tables, captions, palettes, and cross-format reuse rules.
- `references/brief-format.md`: Complete JSON schema for research briefs and institution/lab profiles, plus validation error codes.
- `references/brief.json`: Complete fictional English academic paper example brief.

## Scripts and assets

- `scripts/render.py`: formal entry (`--check-env`, `--check-env`); run `--help` for all options.
- `scripts/paper_model.py`: brief parser, `sk_numbers` exact verifier, numbering & citation checker, evidence traceability & anti-fabrication guard.
- `scripts/paper_layouts.py`: Paper Layout slide builder (journal masthead / abstract split / Chinese degree covers, contents, two-column intro with margin notes, methodology with margin rail, editorial metrics, booktabs three-line tables, numbered figures with reading notes, findings matrix, discussion, references, closing, supplementary backups).
- `scripts/paper_style.py`, `scripts/paper_text.py`, `scripts/paper_check.py`: 3 Paper Layout palettes + `skilland.brand-profile/1` reader, 4-language UI copy, audit report generator.
- `scripts/sk_numbers.py`, `scripts/sk_workspace.py`: shared exact-number and safe-staging modules.
- `scripts/skilland_pptx/`: reproducible standard-library PPTX writer, structural checker and browser preview renderer.
- `assets/styles/presentation-reporting-paper-layout-academic-deck.json`: design tokens for the three Paper Layout palette variants.
- `assets/brief.example.json`: compact example brief for quick smoke checks.
- `scripts/_skill_environment.py`: audited local execution runtime and offline environment checker.

## Boundaries

- All research material processing runs locally and touches only the specified brief, image assets, optional brand profile and output folder. Network access is limited strictly to the fixed Skilland licence endpoint above.
- Never ghostwrites paper content or fabricates metrics, p-values, citations or limitations; only structures and verifies user-supplied research material.
- Version 1 supports `16:9` and `4:3` slide decks only (no `A0`/`A1` posters) and draws bar comparisons as editable vector shapes rather than native PowerPoint chart objects.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
