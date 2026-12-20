---
name: social-content-chalkboard-mechanism-cards
description: "Hand-drawn Chalkboard Mechanism Explainer Cards reflowed across 16:9, 3:4, 4:5 and 1:1 PNGs with component and causal-direction SVG verification plus cited sources. 黑板粉笔风多比例原理图解卡。"
license: Apache-2.0
metadata:
  pack: social-content
  version: "0.9.0"
  author: Skilland
---

# Chalkboard Mechanism Explainer Cards

Turns a how-it-works or mechanism brief—parts list, causal and feedback edges, step explanations, and cited sources—into a matched **Chalkboard & Hand-Drawn Chalk** explainer card deck automatically reflowed across four social aspect ratios in a single licensed run:

- **Four native aspect ratios from one brief:** `16:9` (`1600×900` widescreen overview & slides), `3:4` (`1080×1440` RedNote portrait), `4:5` (`1080×1350` Instagram portrait), and `1:1` (`1080×1080` square feed).
- **Complete numbered teaching sequence per ratio:**
  1. `01-overview.png` — Cover & full chalkboard mechanism overview diagram (all numbered components `01..0N`, hand-sketched chalk icons, colored input/control/process/output strokes, causal arrows, dashed feedback loops, and bottom legend bar).
  2. `02-steps-01.png` .. `0K-steps-NN.png` — 2 to 4 step-by-step causal chain breakdown cards, each pairing inline chalk mini-diagrams (`[From] ---> [To]`), conditions, explanations, and citation badges.
  3. `0N-recap-sources.png` — Key takeaways, optional CTA banner, cited references, and verified component/direction audit stamp.
- **Machine-verifiable integrity ledger (`mechanism-audit.json`) & reference sheet (`sources.md`):**
  1. Verifies every declared component name and every causal arrow (`from -> to`, label, condition, kind) is rendered intact in every ratio's SVG without dropped or reversed edges.
  2. Blocks dangling node references (edges pointing to undeclared parts), undeclared self-loops (`from == to` without `self_loop: true`), passive-voice causal reversals contradicting quoted evidence, missing sources, and ungrounded parts when `source_text` is provided.
  3. Produces `sources.md` (bibliography, verified causal chain, suggested captions, accessible alt text, and manual-posting note) plus a local `review.html` contact sheet.

Three original WCAG AAA (`>= 7:1` contrast) chalkboard palettes are built in: `classic-slate` (deep forest-green blackboard + warm white/yellow/mint/coral chalk), `charcoal-studio` (deep charcoal blackboard + crisp white/cyan/amber chalk), and `midnight-lecture` (deep navy blackboard + milk-white/coral/mint chalk). Supports English, Simplified Chinese, Japanese, and Korean.

**How to judge the result is ready:** exit code `0` confirms all requested PNGs passed headless Chromium DOM, safe-area, overlap, clipping, CJK line-break, contrast (`>= 7:1`), and SVG part/edge direction checks. Open `review.html` and `mechanism-audit.json` alongside `sources.md` to confirm readability before posting manually.

## When to Use

- **Use when:** an engineering, scientific, product, or workflow mechanism needs a warm **hand-drawn classroom chalkboard** visual sequence across `16:9`, `3:4`, `4:5`, and `1:1` with verifiable component/arrow integrity and cited references.
- **Do not use when:** you want clean drafting blueprints (`social-content-diagram-guide-mechanism-cards`), layered cut-paper craft (`social-content-layered-paper-cut-mechanism-cards`), two-sided vocabulary flashcards (`social-content-chalkboard-glossary-flashcards`), or automatic social media posting.

## Step 1: Check Local Tools First (Offline)

Requires Python 3.9+ with Pillow, Google Chrome or Microsoft Edge, and free SIL OFL fonts listed in `references/fonts.md`. Always run the offline environment check first—it reads no brief or image, sends zero network requests, and adds zero usage:

```text
python "<skill folder>/scripts/render.py" --check-env --language en
```

Pass `--language zh` (or `en,zh`, `ja`, `ko`) for CJK cards, `--browser "<path>"` for custom Chrome/Edge paths, and `--fonts-dir "<folder>"` for fonts outside OS folders (such as local `./fonts/`). If anything is missing, list every missing item with its purpose and official download page in the user's conversation language, and end with:

If Python itself is missing, inspect browser and font availability using `references/fonts.md` and guide installation. Install missing tools only after user confirmation, reusing existing installations whenever available, then re-run `--check-env` in the same workspace until it exits `0`.

## Run locally

Help text, static previews can be opened directly. Before reading the user's brief or optional local logo, start one task inside the user's writable personal workspace:

Set `<agent>` to `codex`, `cursor`, `claude-code`, or `unknown`. Keep the printed and reuse it for every revision of the same mechanism deck (`--check-brief`, theme switches, ratio selection, text refinements):

```text
python "<skill folder>/scripts/render.py" brief.json --out chalkboard-out --language en
```

**Stateless privacy disclosure:**, s send only the licence key, Skill slug, version, random task ID, agent/OS class, and optional random install ID over HTTPS to `skilland.app`. Assembly sends only mechanism text, component/link definitions, citation labels, and theme choices over HTTPS for stateless in-memory calculation—never stored, never logged, and never used for AI training. Optional local brand logo files, source briefs, fonts, rendering, and final PNG/Markdown files remain strictly on your device.

## Required Inputs

| Input | Required | If Missing / Notes |
|---|---|---|
| `title` | Yes | Clear mechanism title explaining what the system does. |
| `parts` (3–8 items) | Yes | Each needs unique `id`, `name`, `role`, `kind` (`input`/`process`/`control`/`output`/`store`), optional `icon` and `aka`. |
| `links` (2–10 items) | Yes | Each needs `from`, `to` (must exist in `parts`), `label`, optional `condition`, `detail`, `kind` (`causal`/`feedback`), `quote`, and explicit `self_loop: true` if `from == to`. |
| `sources` (1+ items) | Yes | Each needs `id`, `title`, and `publisher` (plus optional `date`). Missing sources stop the run. |
| `source_text` | Optional | When provided, every part name (or `aka`) is verified against it and passive-voice direction reversals in `quote` are blocked. |
| `recap` (2–4 items) | Optional | Defaults to concise summaries derived from `parts` if omitted; supply 2–4 crisp takeaways for best results. |
| `theme`, `lang`, `ratios`, `logo` | Optional | Defaults: `classic-slate`, `en`, `16x9,3x4,4x5,1x1`. Optional `logo` must stay inside the user workspace. |

Never fabricate metrics, unverified claims, or undocumented sources.

## Workflow

1. Run `--check-env --language <langs>`, then `--check-env` to obtain.
2. Write UTF-8 `brief.json` in the workspace following `references/brief-format.md`.
3. Optionally run `--check-brief` to verify dangling nodes, self-loops, passive direction reversals, and contrast before rendering.
4. Run `scripts/render.py brief.json --out <empty-dir> --language <langs>` with optional `--theme` and `--ratios`.
5. Check exit code:
   - `0`: all ratio PNGs, `mechanism-audit.json`, `sources.md`, and `review.html` passed automated checks.
   - `1`: DOM layout or SVG audit failed (nothing written). Shorten flagged text and rerun with the same.
   - `2`: input, causal-integrity, font, tool, or workspace path error. Fix the reported issue and rerun.
6. Share the output folder and remind the user to inspect `review.html` and post the drafts manually.

## Deliverables

```text
chalkboard-out/
  16x9/                    1600x900 widescreen deck (01-overview.png, step cards, recap/sources)
  3x4/                     1080x1440 RedNote portrait reflow
  4x5/                     1080x1350 Instagram portrait reflow
  1x1/                     1080x1080 square reflow
  mechanism-audit.json     Component & causal-direction ledger, WCAG contrast, DOM & SVG audit
  sources.md               Cited bibliography, verified causal chain, captions & alt text
  review.html              Local visual review sheet (zero external requests)
```

## References

- `references/style-spec.md`: Chalkboard visual craft (3 WCAG AAA themes, wood frame, chalk tray, hand-drawn SVG diagram rules).
- `references/brief-format.md`: Full `brief.json` schema, validation guards (dangling nodes, self-loops, passive reversal), and icon list.
- `references/fonts.md`: SIL OFL font roles, alternates, and official download pages.

## Scripts & Assets

- `scripts/render.py`: Single official CLI entry (`--check-env`, `--check-env`, `--check-brief`, and licensed rendering).
- `scripts/_core_assembly.py`, `scripts/_export_snapshots.py`: Pure M4-HTML-SVG chalkboard assembly module and deterministic golden snapshot exporter.
- `scripts/_skill_environment.py`: Local environment and tool availability check.
- `scripts/sk_assets.py`, `scripts/sk_browser.py`, `scripts/sk_env.py`, `scripts/sk_fonts.py`, `scripts/sk_layout.py`, `scripts/sk_workspace.py`: Safe local logo slot binding, headless Chromium rendering, font/tool discovery, text fitting, and atomic staging.
- `assets/styles/chalkboard-themes.json`, `assets/brief.example.json`: Three chalkboard palettes, ratio specs, font metadata, and runnable Skilland example brief.

## Boundaries

- Never logs into social platforms, auto-posts content, or fabricates unverified statistics; all deliverables are local drafts for manual review and posting.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
