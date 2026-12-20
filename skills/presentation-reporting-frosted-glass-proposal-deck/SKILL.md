---
name: presentation-reporting-frosted-glass-proposal-deck
description: 磨砂玻璃·提案 PPT：给提案内容与报价，得到可编辑 16:9 PPTX、逐页 PNG 和核对过金额的报价表。Proposal content in, a frosted-glass deck (editable PPTX), per-slide PNG and a checked quote sheet out.
license: Apache-2.0
metadata:
  pack: presentation-reporting
  version: "0.9.0"
  author: Skilland
---

# Frosted Glass Proposal Deck

A studio, agency or freelancer gives the content of a client proposal as a short JSON brief: the problem, the approach, the scope, the milestones, the quote and the next steps. The Skill returns a 16:9 proposal deck in a frosted-glass style, a PNG of every slide, and the quote as a spreadsheet whose figures were recomputed and match the slides.

The glass is made of native shapes, not pictures: a dark gradient page, soft-edged orbs of light behind the content, and translucent rounded panes with a hairline white rim and a soft shadow. Every pane, orb, text box and the quote table can be selected and edited in a presentation editor such as PowerPoint or LibreOffice Impress.

Use it when the user asks for a client proposal, a project quote deck, a statement-of-work presentation or a bid for a client, or names this style (frosted glass, glassmorphism, liquid glass).

## What the user gives

- Who sends the proposal and who receives it, the proposal date and the date until which it is valid.
- A one-paragraph summary.
- The problem: 2-3 points, and up to 3 figures, each with its source.
- The approach: 2-4 pillars and up to 3 target outcomes.
- The scope: what is included (2-6 items), what is not included (1-5 items), and assumptions.
- 2-6 milestones with start and end dates and the deliverable of each.
- The quote: currency, 1-24 line items with quantity and unit price, an optional discount (percent or amount), an optional tax rate, the total the sender expects, an optional payment split and terms.
- 2-4 next steps with owner and due date, and a closing line.
- Three confirmations: prices and scope are confirmed by the sender; the client's logo may be used (only when a logo is given); promise wording is approved (only when the text contains any).

The full field list is in `references/brief-format.md`. A complete brief is in `assets/brief.example.json`; it is the brief behind the public samples.

If the user gives loose notes instead of JSON, write the brief for them, show it, and ask only for what changes the result: prices, quantities, dates, what is out of scope, and whether the client has agreed to the use of their logo. Never invent a price, a quantity, a date, a scope item or a source. If a price is unknown, ask for it.

## What the user gets

One run writes these files into the output folder:

| File | What it is |
|---|---|
| `proposal-deck.pptx` | Editable 16:9 deck, usually 10 slides: cover, at a glance, problem, approach, scope, milestones with a proportional timeline, investment (the quote table; continues on more slides when long), payment and terms, next steps, closing. Speaker notes on every slide. |
| `slides/slide-NN.png`, `slides-overview.png`, `proposal-deck.pdf` | A 1920 x 1080 PNG of every slide, a contact sheet and a PDF, drawn by LibreOffice. |
| `quote.xlsx` | The quote with live formulas (line amounts, subtotal, discount, tax, total, payment split) and a frozen header. |
| `quote.csv` | The same figures as plain CSV (UTF-8). |
| `speaker-notes.md` | The notes of every slide. |
| `audit-report.json`, `audit-report.md` | What was checked: the arithmetic line by line, stated against computed figures, confirmations, sources, dates, contrast, file checks. |
| `run-summary.json` | File list and counts for the Agent. |

With `--no-preview` the PDF and PNG files are skipped; LibreOffice and a browser are then not needed.

## How to run

Run from the user's workspace. Replace `<skill>` with this Skill's folder.

1. Check the tools. This is offline: it reads no brief and sends no request.

   ```
   python -B <skill>/scripts/render.py --check-env --lang en
   ```

3. Run the task with that ID.

   ```
   python -B <skill>/scripts/render.py --brief brief.json --out out/proposal
   ```

Order inside step 3: tool check, output folder check,  and only then the brief (and the logo file, if any) is opened. If the, is refused or the network is down, the run stops before reading anything and writes nothing. If the brief is stopped by a check, or a text does not fit, fix the brief and run the same command with the same; it is not counted again.

### Options

| Option | Meaning |
|---|---|
| `--brief PATH` | Proposal brief, UTF-8 JSON, at most 120 KB. |
| `--out DIR` | New or empty output folder. Results are published only when the whole run succeeds. |
| `--lang en\|zh\|ja\|ko` | Language of labels, dates, notes and messages. Default: `lang` in the brief, else `en`. |
| `--mood dusk\|aurora\|ember` | Colour mood. Default: `mood` in the brief, else `dusk`. |
| `--no-preview` | Skip LibreOffice and the browser. |
| `--soffice PATH`, `--browser PATH` | Use a specific LibreOffice or Chrome/Edge program. |
| `--fonts-dir DIR` | Extra folder with the fonts (repeatable). A `fonts/` folder in the workspace is found automatically. |
| `--dump-core-io DIR` | Also write the core input and output JSON, for support. |

Exit codes: 0 done, 1 licence or rendering problem, 2 missing tool or unusable input or output path, 3 the brief was stopped by a check (the message lists every item with its field).

## The three moods

| Mood | Look |
|---|---|
| `dusk` | Indigo to violet page, rose, sky-blue and amber orbs, warm gold figures. The default. |
| `aurora` | Deep teal to blue page, green and blue orbs, mint figures. |
| `ember` | Plum to burnt-orange page, coral and magenta orbs, soft gold figures. |

Layout and text are identical across moods; only colours change. The written style rules (glass recipe, colour roles, type sizes, spacing) are in `references/style-spec.md`.

## Checks that stop a run

The run stops with exit code 3, writes nothing, and lists every item:

- **Quote arithmetic.** Every amount is recomputed with decimal arithmetic (half-up rounding to the currency's decimal places): quantity x unit price per line, subtotal, discount, tax on the amount after discount, total. `pricing.stated.total` is required and must equal the computed total; a stated line amount, subtotal, discount or tax that differs also stops the run, and the message shows both figures. Payment percentages must add up to 100; the last instalment absorbs the rounding so the instalments add up to the total exactly.
- **Prices and scope belong to the sender.** `confirmations.pricesAndScopeConfirmed` must be `true`. The Skill never adds, removes or rewords a price or a scope item. The only figures it derives are the timeline length (from the milestone dates) and the amounts above; both are listed in the audit.
- **Client logo.** A logo is placed only when `confirmations.clientLogoAuthorized` is `true`. Without a logo, the client's name is set as text.
- **Promise wording.** Words such as "guarantee", "risk-free", 保证, 保証 or 보장 stop the run unless `confirmations.commitmentsApproved` is `true`; kept wording is listed in the audit. Reword outcomes as targets or estimates.
- **Sources and dates.** Every figure on the problem slide needs a source. Dates must be real dates in order: validity not before the proposal date, each milestone end not before its start, milestones and next steps in sequence.
- **Length and size.** Each text has a budget so that slides do not overflow; after writing, the deck is checked again (text fit, minimum 11 pt, structure). More than 24 quote rows, or a job larger than one run can carry, is refused with the code `JOB_TOO_LARGE`.

This Skill checks arithmetic and consistency. It does not judge whether a price is fair, whether a figure is true or whether terms are legally sound; say so plainly to the user.

## Languages

Labels, dates, currency formats, notes and every message exist in English, Simplified Chinese, Japanese and Korean. Proposal text is shown exactly as written in the brief; the Skill does not translate it. Twelve currencies are supported (USD, EUR, GBP, CNY, JPY, KRW, HKD, SGD, AUD, CAD, TWD, CHF); JPY and KRW have no decimals. Chinese, Japanese and Korean previews need Noto Sans SC, JP or KR installed or passed with `--fonts-dir`; see `references/fonts.md`.

## Editing the result, and how it looks elsewhere

- Panes and orbs are ordinary shapes: select one to change its transparency, colour or shadow. Titles are title placeholders, so the outline view and screen readers work. The quote is a native table.
- To change a price or the scope, edit the brief and run again with the same, so the slides, the sheet and the audit stay in step. `quote.xlsx` recalculates when you edit it, but the slides do not follow the sheet.
- The previews are drawn by LibreOffice Impress. Transparency, soft edges and shadows are standard shape properties, yet each presentation editor draws them a little differently, so the deck can look slightly different in PowerPoint or Keynote. The previews in this Skill were checked in LibreOffice only.

## Privacy

Stateless by design: the brief text, the options and (when a logo is used) only the logo's width and height are sent over HTTPS to Skilland for this one computation, processed in memory, and not stored, not logged and not used to train AI. The reply is the slide layout and the quote sheet plan. No picture, video or audio file is ever sent; the logo file and all outputs stay on this computer. Prices and client names in the brief are part of that one computation and are not kept.

必要的简报文本经 HTTPS 加密发往 Skilland，仅在内存中即时计算，不存储、不写日志、不用于 AI 训练；客户标志等本机文件始终留在本机。

## Files in this Skill

- `scripts/render.py`: the entry point described above.
- `scripts/_deck_writer.py`: writes the PPTX with `scripts/skilland_pptx` and adds the soft edge, translucent rim and soft shadow properties.
- `scripts/_quote_writer.py`: writes `quote.xlsx` and `quote.csv` and reads the workbook back to compare figures.
- `scripts/_lo_preview.py`: LibreOffice and browser previews of the slides.
- `scripts/_export_snapshots.py`, `scripts/_snapshot_briefs.py`: export reference cases of the core for maintenance.
- `scripts/core/__init__.py`, `scripts/core/assemble.py`, `scripts/core/tokens.py`, `scripts/core/layout.py`, `scripts/core/slides.py`, `scripts/core/slides_b.py`, `scripts/core/slides_c.py`, `scripts/core/pricing.py`, `scripts/core/sheet.py`, `scripts/core/guards.py`, `scripts/core/i18n.py`, `scripts/core/messages.py`, `scripts/core/report.py`: the layout core (style tokens, glass primitives, slide layouts, quote arithmetic, sheet plan, checks, four-language text, audit text).
- `scripts/_skill_environment.py`: and environment check.
- `scripts/sk_env.py`, `scripts/sk_browser.py`, `scripts/sk_fonts.py`, `scripts/sk_workspace.py`, `scripts/sk_assets.py`: tool discovery, browser runs, font lookup, safe publishing of results, workspace path check for the logo file.
- `references/brief-format.md`, `references/style-spec.md`, `references/fonts.md`: field list, style rules, fonts.
- `assets/brief.example.json`: the example brief.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
