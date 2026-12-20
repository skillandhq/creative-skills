---
name: social-content-bento-cards-community-digest
description: "便当格卡片社群周报长图：一次出 1080px 长图、3 张 3:4/1:1/LINE/Kakao 分享卡与 16:9 总览，附文案、溯源与隐私核对。Bento Cards community digest long PNG, 3 multi-ratio share cards, copy & PII checks."
license: Apache-2.0
compatibility: "Python 3.9+ with Pillow; Google Chrome, Microsoft Edge, or Chromium 117+ (offline headless rendering); free SIL OFL fonts (see references/fonts.md). Windows, macOS, and Linux. local execution verification and stateless layout assembly require HTTPS."
metadata:
  pack: social-content
  version: "0.9.0"
  author: Skilland
---

# Bento Cards Community Weekly Digest

Turns one week of community highlights, verified metrics, curated resources, and upcoming sessions into a modular **Asymmetric Bento Cards (便当格卡片)** weekly digest kit from a single `brief.json` — built 100% in pure HTML, CSS, and inline vector SVG (zero image generation models):

1. **Community Weekly Digest Long Image (`digest-long.png`, `1080 px` wide, adaptive height measured from rendered DOM):** Organized into crisp `22 px` rounded Bento tiles with `14 px` gutters and `1 px` borders — asymmetric Hero + dark Issue Identity tile, sourced Weekly KPI Stat row (0 untraced numbers via `sk_numbers.py`), Top Discussions paired beside a dark/accent Spotlight Member Quote tile, flush 2-column Curated Resources grid, and Next Week Schedule + Action/QR footer tile.
2. **3 Standalone Share Cards** in `3:4` (`1080×1440`) and/or `1:1` (`1080×1080`), plus optional private-domain `--channel-sizes` for **LINE Rich Message (`1040×1040`)**, **KakaoTalk Channel Wide (`800×600`)**, and **KakaoTalk List Hero (`800×400`)**:
   - `card-01-highlight-*.png`: Quote of the Week & Top Discussion Highlights
   - `card-02-resources-*.png`: Sourced Weekly Metrics & Curated Resources
   - `card-03-upcoming-*.png`: Next Week Events & Action Callout
3. **Widescreen Issue Overview (`digest-overview-16x9.png`, `1600×900`):** Pinned announcement and host review sheet combining `digest-long.png` with the 3 primary share cards and WCAG pass badges.
4. **Companion Copy, Compliance Audit & Reusable Profile (`digest-copy.md`, `digest-check.md`, `community-profile.json`, `run.json`):** Ready-to-paste manual announcement text across WeChat, Slack, Discord, LINE, and KakaoTalk, `sk_numbers.py` 100% source-traced number audit, PII/privacy & attribution checks, and recurring theme/community settings.

Includes 3 curated WCAG `>= 4.5:1` palettes (`studio-porcelain`, `warm-sand`, `midnight-bento`), optional `--accent #RRGGBB` and `--community-profile` overrides, and 4-language typography (`zh`, `en`, `ja`, `ko` with Korean `word-break: keep-all`). All outputs are local drafts for manual host publishing only.

## When to use

- Use: "Turn this week's community notes into a Bento Cards weekly digest long image and 3 share cards", "Generate Week 15 digest in `warm-sand` with Chinese copy plus LINE 1040×1040 and Kakao 800×600 cards", "Build a dark `midnight-bento` community recap with `--strict-privacy` and our local community logo".
- Not for: automated group blasting, bulk-adding members, mass-DM scripts, scraping private chats, Swiss Grid 0px-corner layouts (`social-content-swiss-grid-community-digest`), or video recaps.

## Check tools on first use

Run the offline environment check before reading any user brief or images. It reads zero user files, makes zero network requests, and does not count usage:

```text
python "<skill folder>/scripts/render.py" --check-env --lang en
```

Pass `--lang zh`, `ja`, or `ko` matching the delivery language, `--browser "<path>"` for custom Chrome/Edge locations, and `--fonts-dir "<folder>"` for OFL fonts stored outside OS directories.

| Tool | Minimum | Used for | How it is found |
|---|---|---|---|
| Python | 3.9 | brief validation, pure Bento assembly, `sk_numbers.py` tracing | the interpreter running the command |
| Pillow | 9.1 | encodes local `--logo` / `--qr` assets safely and verifies PNG dimensions | `import PIL` in that interpreter |
| Chrome, Edge, or Chromium | 117+ | offline headless rendering, DOM height measurement, and CJK layout audit | standard install paths and `PATH`; `--browser` overrides |
| Free SIL OFL fonts | see `references/fonts.md` | Manrope / JetBrains Mono + Noto Sans SC / JP / KR (`zh`, `en`, `ja`, `ko`) | `--fonts-dir`, workspace `./fonts`, then OS font folders |
| Writable output folder | — | stores the finished digest kit | `--out <folder>` (must be new or empty) |

## Run locally

Verified first at launch: Codex and Cursor on Windows; macOS combinations and native Windows Claude Code are still being verified.

Reuse the printed across `--check-only` validation, palette/accent tweaks, `--card-ratio` or `--channel-sizes` additions, and reruns for the same weekly issue:

```text
python "<skill folder>/scripts/render.py" brief.json --out week-14-out --lang en --card-ratio 3x4
```

## Information needed

| Input | Required | Default / If missing |
|---|---|---|
| Community name (`community.name`), issue `week`, `number`, `date_range`, `timezone` | yes | Ask once (or load via `--community-profile`); never invent dates or issue numbers. |
| Headline, subtitle, and 2–5 highlights (`channel`, `title`, `summary`, masked `author`) | yes | Ask once; never fabricate member discussions. |
| Quote of the week (`text`, masked `author`, optional `context`) | yes | Confirm authorized or anonymized nickname; `attribution_clearance: "denied"` hard-blocks (exit `2`). |
| Curated resources (2–5 items) & upcoming events (1–4 items with `date`, `time`, `title`, `host`) | yes | Ask once; never invent event schedules. |
| Next-week action (`title`, `detail`, optional `--qr` / `qr_image`) | yes | Defaults QR slot to a crisp inline SVG placeholder frame. |
| Weekly KPI metrics (0–3 items, each with explicit `source`) | no | Omit cleanly if absent; any metric without `source` hard-blocks (exit `2`). |
| Theme (`--theme`), custom `--accent`, `--logo`, `--card-ratio`, `--channel-sizes`, `--strict-privacy` | no | Defaults: `studio-porcelain`, `3x4`, auto-detected language (`en`/`zh`/`ja`/`ko`), privacy flagging on. |

## Steps

1. Run `--check-env --lang <lang>` (with `--fonts-dir` or `--browser` if needed). Resolve any missing tools or fonts before continuing.
3. Organize the user's weekly community notes into `brief.json` following `references/brief-format.md` and `assets/brief.example.json`. Confirm all member attributions use approved nicknames and every KPI metric has an explicit `source`.
4. Optionally run `--check-only` (add `--strict-privacy` to hard-block unredacted phone/email PII) to verify schema, WCAG contrast, attribution clearance, and `sk_numbers.py` traceability before rendering.
5. Run `scripts/render.py <brief.json> --out <new-or-empty-dir>` with desired `--theme`, `--accent`, `--logo`, `--qr`, `--card-ratio`, and `--channel-sizes`. Local `--logo` and `--qr` files are validated with `is_relative_to` and bound safely via `data-asset-id` + `HTMLParser`.
6. If any guardrail fails (exit `2`) or DOM layout QA fails (exit `1`), zero partial files are written. Fix the brief and rerun with the same.
7. Inspect `digest-overview-16x9.png`, `digest-long.png`, the 3 standalone share cards, `digest-copy.md`, and `digest-check.md`.
8. Deliver the output folder as local drafts for manual host publishing. For `ja` and `ko`, remind the host to have a native speaker review tone before posting.

## Output

```text
week-14-out/
  digest-long.png                  1080×auto px Bento Cards community weekly digest long image
  card-01-highlight-3x4.png        1080×1440 (plus -1x1 / -line-square / -kakao-wide / -kakao-hero if requested)
  card-02-resources-3x4.png        Sourced weekly KPI tiles & curated resources card
  card-03-upcoming-3x4.png         Next week schedule & action callout card
  digest-overview-16x9.png         1600×900 widescreen issue overview contact sheet
  digest-copy.md                   Manual group announcement, 3 share card captions, alt text & checklist
  digest-check.md                  sk_numbers.py 100% source trace, PII/privacy, WCAG contrast & layout QA report
  community-profile.json           Reusable theme/accent/handle/timezone profile for next week's issue
  run.json                         Machine-readable asset, compliance, and provenance metadata
```

## Quality checks

- Asymmetric Bento tiles preserve crisp `22 px` rounded corners, `14 px` gutters, `1 px` borders, and distinct spotlight contrast across `studio-porcelain`, `warm-sand`, and `midnight-bento` (WCAG `>= 4.5:1`).
- Every KPI number traces 100% to user-supplied brief data via `sk_numbers.py` (0 untraced numbers); every metric prints its explicit `source`.
- Missing required fields, unsourced metrics, `attribution_clearance: "denied"`, `--strict-privacy` unredacted phone/email PII, out-of-workspace `--logo`/`--qr` paths (`is_relative_to`), and non-empty `--out` folders hard-block with exit `2` and zero partial outputs.
- Headless DOM audit (`sk_layout.py`) passes with 0 overflow, overlap, or CJK orphan defects across `zh`, `en`, `ja`, and `ko` (`word-break: keep-all`).

## References

- `references/brief-format.md`: complete JSON schema, hard-block guardrails, privacy/PII scanning, and metric provenance rules.
- `references/style-spec.md`: Asymmetric Bento Cards visual system, 3 curated WCAG-guarded palettes, and `--accent` rules.
- `references/platform-notes.md`: dimensions and layout behavior for `digest-long`, `3:4`, `1:1`, LINE `1040×1040`, Kakao `800×600` & `800×400`, and 4-language notes.
- `references/fonts.md`: required SIL OFL font families, alternates, official Google Fonts pages, and zero-admin `./fonts` setup.

## Assets

- `assets/styles/bento-digest-themes.json`: three curated Bento palettes (`studio-porcelain`, `warm-sand`, `midnight-bento`) and 5 channel canvas geometries.
- `assets/brief.example.json`: runnable English community weekly digest example brief.
- `assets/community-profile.example.json`: reusable community profile template for recurring weekly issues.

## Scripts

- `scripts/render.py`: formal CLI entry (`--check-env`, `--check-env`, `--check-only`, full render with `--out`, `--theme`, `--accent`, `--community-profile`, `--logo`, `--qr`, `--card-ratio`, `--channel-sizes`, `--strict-privacy`, `--week`, `--issue-no`, `--date-range`, `--only-long`, `--skip-overview`), `sk_numbers.py` tracing, DOM height measurement, and report writer.
- `scripts/_export_snapshots.py`: deterministic golden snapshot exporter for pure-function contract verification.
- `scripts/core/__init__.py`, `scripts/core/assemble.py`, `scripts/core/styles.py`, `scripts/core/bento_svg.py`, `scripts/core/templates.py`, `scripts/core/validator.py`, `scripts/core/compliance.py`: zero-I/O pure-function M4-HTML-SVG assembly core (palettes, WCAG guard, inline Bento SVGs, adaptive long digest + 5-format share cards + 16:9 overview templates, privacy/attribution validator, and compliance/copy generator).
- `scripts/sk_assets.py`, `scripts/sk_browser.py`, `scripts/sk_env.py`, `scripts/sk_fonts.py`, `scripts/sk_layout.py`, `scripts/sk_numbers.py`, `scripts/sk_workspace.py`: shared local helpers for `HTMLParser` `data-asset-id` slot binding with `is_relative_to` workspace checks, offline headless rendering, font discovery, CJK layout audit, exact number provenance tracing, and atomic staging.
- `scripts/_skill_environment.py`: shared offline tool-check formatter invoked by `--check-env`.

## Boundaries

- Rendering runs offline locally inside a network-blocked throwaway browser profile; the only network traffic is local execution verification and stateless in-memory layout assembly with `skilland.app`.
- Manual-publish drafts only: never logs into messaging platforms, sends automated group blasts, bulk-adds members, scrapes private chats, or invents statistics/schedules.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
