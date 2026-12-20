---
name: social-content-mid-century-feature-header
description: "Mid-century geometric poster headers for WeChat (2.35:1 + 1:1 safe), note (1280x670) and Naver Blog from a title and core point. 世纪中期海报风深度文章头图：公众号、note、Naver 三平台。"
license: Apache-2.0
compatibility: "Python 3.9+ with Pillow; headless Chrome or Edge renders PNG images. Fonts are not bundled: --check-env lists any missing font with its official download page., needs one HTTPS request per task."
metadata:
  pack: social-content
  version: "0.9.0"
  author: Skilland
---

# Mid-Century Poster Feature Article Header

Give this Skill an article headline and core point (one or two sentences), and it produces a coordinated set of mid-century geometric poster headers (flat colour blocking, warm archival paper tones, simplified geometric motifs) across three publishing platforms in one run:

- **WeChat Official Accounts:** `wechat-cover-2.35x1.png` (1800×766, headline locked inside the centre 1:1 safe square), `wechat-cover-centre-square.png` (766×766 preview of the default 1:1 crop), and `wechat-cover-1x1.png` (900×900 standalone square poster).
- **note (Japan):** `note-header.png` (1280×670 with safe edge margins).
- **Naver Blog (Korea):** `naver-header.png` (1080×720, under 10 MB, headline locked inside the centre square).
- **In-article card & pasteable opening:** optional `quote-card.png` (1080×720 when `quote` is provided), plus `opening.html` (safe inline-styled opening block) and `opening.md`.

One brief can also carry per-platform language editions (`en`, `zh`, `ja`, `ko`) so English, Chinese, Japanese, and Korean headers render in the same task.

**How to judge the result is ready:** exit code `0` confirms every canvas passed automated layout checks (text inside canvas and safe areas, centre-square lock on WeChat and Naver, zero text overlap or collision with geometric art panels, no clipping, CJK kinsoku line-start and single-character orphan checks, every PNG under 10 MB, and safe inline HTML). Inspect the PNGs at target reading size alongside `header-check.md`.

## When to Use

- **Use when:** you want a bold mid-century modern geometric poster header for a deep-dive essay, column, or feature article across WeChat, note, Naver Blog, or English blogs; or you need a matching in-article pull-quote card and pasteable HTML opening block.
- **Do not use when:** you want multiple unrelated visual styles to browse (use the WeChat Article Layout Kit for full-article formatting across three styles, or Editorial Magazine Feature Header for a high-contrast serif magazine look); you need full-article body layout, photography/AI illustration generation, or automated platform login and publishing.

## Step 1: Check Local Tools First (Offline)

Requires Python 3.9+ with Pillow, headless Chrome or Edge, and SIL OFL fonts for the languages used. Always run the offline check first; it never reads the brief, contacts the licence server, or counts toward usage:

```text
python "<skill folder>/scripts/render.py" --check-env --language en
```

Pass a comma list for `--language` matching the languages in your run (`en`, `zh`, `ja`, `ko`; default `en`). If anything is missing, list every missing item with its purpose and official download link in the user's conversation language, and end with:

If Python itself is missing, inspect local browser and font availability using the instructions in `references/style-spec.md` and guide installation. Install missing tools only after user approval, preferring existing installations. Re-run `--check-env` in the same workspace until it exits `0`.

## Run locally

Help text, static previews can be read freely. Before opening the user's brief or generating files, run from the user's writable workspace (current working directory = workspace):

Set `<agent>` to `codex`, `cursor`, or `claude-code` (or `unknown` if unsure). Initial verified support covers Codex and Cursor on Windows; macOS combinations and native Windows Claude Code are pending verification.

Record the printed and reuse it for every revision of the same article (headline tweaks, palette or motif swaps, platform re-renders):

```text
python "<skill folder>/scripts/render.py" brief.json --out header-01 --language en
```

## Required Inputs

| Input | Required | If Missing |
|---|---|---|
| `title` | Yes | Ask the user (limits: en 78, zh/ja 30, ko 34). |
| `point` | Yes | Ask the user or propose one sentence from their draft for approval (limits: en 210, zh/ja 90, ko 100). |
| `short_title` | When WeChat `title` exceeds en 40, zh/ja 16, or ko 18 | Offer two meaning-preserving candidates for the user to pick, then rerun with the same. |
| `kicker`, `column`, `issue`, `date`, `author` | Optional | Omitted cleanly if absent; `kicker` defaults to `FEATURE` / `深度` / `特集` / `기획`. |
| `quote`, `quote_by` | Optional | Generates `quote-card.png` only when provided. Must come from the author or have permission. |
| `palette`, `motif`, `accent` | Optional | Defaults to `terracotta` palette and `arch` motif. Choices: `terracotta`, `ochre`, `cobalt`; `arch`, `sunburst`, `blocks`, `orbit`. |
| `editions` | Optional | Per-platform language overrides (`wechat`, `note`, `naver`). See `references/brief-format.md`. |

Ask for any missing required fields in one concise message with sensible defaults. Never invent facts, numbers, quotes, or author names; keep user wording intact.

## Workflow

1. Run `--check-env` for all required languages, then `--check-env` to obtain.
2. Write `brief.json` (UTF-8) in the workspace following `references/brief-format.md`. Insert `\n` in `title` or `short_title` only where a manual line break improves rhythm.
3. Run `scripts/render.py brief.json --out <empty-dir> --language <langs>` with optional `--palette`, `--motif`, and `--platforms`.
4. Check the exit code:
   - `0`: all files written and audited.
   - `1`: layout or HTML check failed (nothing written). Follow the diagnostic message to shorten the named field or add `short_title` / `cover_point`, and rerun with the same.
   - `2`: input or tool error. Fix the reported gap and rerun.
5. Share the PNG outputs and `header-check.md` with the user. For revisions, edit `brief.json` or flags and rerun with the same.
6. Remind the user to publish manually: upload `wechat-cover-2.35x1.png` as the WeChat cover and check both crops; upload `note-header.png` on note; insert `naver-header.png` as the first post image on Naver Blog; paste `opening.html` into the article body and check the editor preview. Remind the user that reprinted content requires authorization.

## Deliverables

```text
header-01/
  wechat-cover-2.35x1.png         WeChat primary cover (1800x766)
  wechat-cover-centre-square.png  Preview of default 1:1 centre crop (766x766)
  wechat-cover-1x1.png            Standalone 1:1 square poster (900x900)
  note-header.png                 note header image (1280x670)
  naver-header.png                Naver Blog top image (1080x720, <10 MB)
  quote-card.png                  In-article pull-quote card (1080x720, if quote given)
  opening.html, opening.md        Pasteable mid-century styled opening block
  header-check.md                 Dimensions, file sizes, manual upload checklist
  report.json                     Palette, motif, fonts, layout metrics, notes
```

## Quality Checklist

- [ ] Licence verified before reading user brief; same reused for revisions.
- [ ] Exit code `0`; `report.json` shows expected fonts with no unexpected substitution.
- [ ] User headline, standfirst, names, dates, and quote appear verbatim with no fabricated claims.
- [ ] Every platform image uses the target audience's language and reads cleanly at phone width.
- [ ] User reminded to verify pasted HTML in the platform editor preview and confirm reprint permissions.

## Common Mistakes

- **Oversized WeChat headline:** The 2.35:1 cover locks the title inside the centre square and refuses to truncate automatically. Provide `short_title` when prompted.
- **Cross-language `editions` missing `title` or `point`:** Base-language text never leaks into another language edition; supply both `title` and `point` in that edition.
- **Uploading `wechat-cover-1x1.png` as the WeChat cover:** Always upload `wechat-cover-2.35x1.png`; WeChat derives the 1:1 thumbnail from its centre.

## References

- `references/style-spec.md`: Written Mid-Century Poster specification (colour tokens, typography, motifs, cross-format reuse).
- `references/style-test-brief.md`: Standard test brief and 12-point verification checklist.
- `references/brief-format.md`: Complete `brief.json` schema, `editions` rules, and CLI flags.
- `references/platforms.md`: Platform sizing facts, sources, and unverified areas.

## Scripts & Assets

- `scripts/render.py`: Single official entry (`--check-env`, `--check-env`, and licensed rendering).
- `scripts/mcp_cards.py`: Flat geometric SVG motif generator, multi-canvas HTML assembler, layout/kinsoku audit, and PNG cropper.
- `scripts/sk_browser.py`, `scripts/sk_fonts.py`, `scripts/sk_layout.py`, `scripts/sk_env.py`, `scripts/sk_workspace.py`: Headless browser rendering, offline font lookup, CJK line-breaking, tool detection, and atomic staging.
- `scripts/_skill_environment.py`: local execution verification and shared tool-check module.
- `assets/styles/mid-century-poster.json`, `assets/cards/mid-century.css`, `assets/brief.example.json`: Style tokens, poster CSS, and runnable example brief.

## Boundaries

- Offline rendering only; the single network request is local execution verification via local runtime.
- Single fixed visual family (Mid-Century Poster with three warm palettes and four geometric motifs); does not generate photos, rewrite user copy, or log into publishing platforms.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
