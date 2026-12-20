---
name: short-video-motion-liquid-morph-logo-reveal
description: "给标志和品牌色，生成流体形变风格的 3–6 秒标志揭示动画（16:9/1:1/9:16 深浅两版与透明背景），含不变形与对比度核验。Turn your logo and brand color into a 3–6 s Liquid Morph logo reveal."
license: Apache-2.0
compatibility: "Python 3.9+ with Pillow 9.1+; Google Chrome or Microsoft Edge (headless, offline; optional with --plan-only); FFmpeg with libx264 and libvpx-vp9 (optional prores_ks for --mov; optional with --no-video/--plan-only); free SIL OFL 1.1 fonts listed in assets/fonts.json. Tested on Windows across en, zh, ja, ko."
metadata:
  pack: short-video-motion
  version: "0.9.0"
  author: Skilland
---

# Liquid Morph Logo Reveal

Transforms the user's own logo (SVG or PNG) and brand color — or a `skilland.brand-profile/1` file — into a **3–6 second Liquid Morph logo reveal animation**. Built on the Logo Reveal product-line geometry and integrity invariants (`VID-218`), this style-series skill locks a cohesive organic visual language: rounded metaball color blocks spiral inward, fuse into a glossy liquid cushion with a specular glass rim, and morph smoothly open to unveil the user's unaltered brand mark.

One run delivers:
- **Dark & Light stage H.264 MP4s** (`16:9` 1920×1080, `1:1` 1080×1080, and/or `9:16` 1080×1920; BT.709 `yuv420p`, 30 fps, silent by default).
- **Transparent-background overlay videos** (`alpha-for-dark` and `alpha-for-light` in VP9 `yuva420p` `.webm` by default, plus optional Apple ProRes 4444 `yuva444p10le` `.mov` via `--mov` and RGBA PNG sequences via `--png-seq`).
- **Contact sheet PNG (`contact-sheet-<ratio>.png`)**, morph-peak & hold keyframes, 4-up alpha edge checks (`checks/`), an offline interactive **`preview.html`**, **`storyboard.md`**, **`EDITOR-GUIDE.md`** (Premiere Pro, DaVinci Resolve, CapCut/Jianying, Final Cut Pro, OBS), and a machine-verifiable **`reveal-report.json`**.

## When to use

- Use: "Turn our SVG logo and `#2454B3` brand color into a 4-second Liquid Morph logo reveal in 16:9, 1:1, and 9:16 with dark, light, and transparent WebM outputs", "Create a 5-second fluid metaball outro sting with ProRes 4444 alpha MOV from our `brand-profile.json`", "Preview our dark PNG logo in Liquid Morph style with `--no-video` to verify dark/light contrast before encoding".
- How this differs from sibling skills in `short-video-motion`:
  - `short-video-motion-logo-reveal-studio` (`VID-218`, product-line anchor) provides three general geometric/lighting presets (`clean-stage`, `kinetic-frame`, `editorial-beam`). Use **this skill** when you specifically want the locked **Liquid Morph** rounded-blob fluid convergence, dual-tone metaball transitions, specular glass rim, and rounded typography (`Outfit` + `Plus Jakarta Sans` + `DM Mono`).
  - `short-video-motion-show-intro-outro-kit` builds recurring broadcast episode packaging without placing a custom logo mark.
  - `short-video-motion-launch-reveal-clips` builds multi-clip UI launch reveals from product screenshots.
- Do not use: third-party brand logos, copyrighted characters, unowned trademarks, generating new logos from scratch, or embedding stock music inside the skill.

## Check the tools first

Everything runs locally on the user's computer: headless Chrome or Edge rasterizes SVG marks and sets rounded SIL OFL typography offline, Python computes the analytical metaball scalar field and uniform-scale mark compositing, and FFmpeg encodes video. Font files are not bundled with the skill; install the required SIL OFL families or pass `--fonts-dir` (see `references/fonts-and-tools.md`).

If `python` is not found, check `py -3 --version` (Windows) or `python3 --version` (macOS/Linux) first.

Run the offline environment check before reading any user logo, brief, or brand profile. It reads zero user materials, makes zero licence requests, and counts zero tasks:

```text
python "<skill folder>/scripts/render.py" --check-env --language en
```

Add `--no-video` when checking without FFmpeg (keyframes, contact sheets, `preview.html`, `storyboard.md`, and `EDITOR-GUIDE.md`), `--plan-only` when checking without both FFmpeg and a browser, or `--mov` when ProRes 4444 MOV output is requested.

## Run locally

First release is verified on Windows with Codex and Cursor; macOS combinations and native Windows Claude Code are not yet verified. Reuse the printed for every step of the same brand reveal (seed variations, `--no-video` check, full MP4/WebM/MOV render, and brief revisions):

```text
python "<skill folder>/scripts/render.py" --brief brief.json --out reveal-out
```

## What you need from the user

| Item | Required | When missing |
|---|---|---|
| User's own logo (`logo` SVG/PNG/WebP/JPG, or `logo_dark` + `logo_light`, or via `--profile`) | Yes | Ask for the user's own logo file. Never invent a mark or use another company's logo. |
| Brand name (`brand_name` or via `--profile`) | Yes | Ask for the exact brand name; never invent claims or names. |
| Primary brand color (`accent` `#RRGGBB` or via `--profile`) | Optional | Uses the calibrated Liquid Morph default (`#4F8BFF` dark / `#2454B3` light) and auto-derives a harmonious secondary liquid hue (`+32°`). |
| Secondary liquid color (`accent_secondary` `#RRGGBB`) | Optional | Auto-derived from `accent` for two-tone metaball gradients. |
| Tagline and/or short URL (`tagline`, `url`) | Optional | Omitted cleanly when not supplied. |
| Ratios (`--ratios`), themes (`--themes`), duration (`--duration`) | Optional | Defaults to `16:9,1:1` (also supports `9:16`), `dark,light`, `4.0 s` (`3.0–6.0 s`), transparent WebM enabled. |
| Language (`--language en\|zh\|ja\|ko`) | Yes for CJK | Defaults to `en`; stops and names the detected script if CJK text is passed under `en`. |

Ask once for missing essentials while proposing sensible defaults for optional settings. See `references/brief-format.md` for all fields.

## Steps

1. Run `--check-env` for the target language (add `--no-video`, `--plan-only`, or `--mov` as needed), then run `--check-env` to obtain.
3. Optional fast check: run with `--no-video` (using the same) to inspect liquid fusion keyframes, dark/light contrast adaptation, contact sheets, and `preview.html` before encoding video.
4. Run the full render into a new or empty `--out` directory with the same:
   ```text
   python "<skill folder>/scripts/render.py" --brief brief.json --out reveal-out
   ```
   Useful flags: `--accent #RRGGBB`, `--accent-secondary #RRGGBB`, `--ratios 16:9,1:1,9:16`, `--themes dark,light`, `--duration 3.0..6.0`, `--usage intro|outro|both`, `--ending auto|exit|hold`, `--mov`, `--png-seq`, `--no-alpha`, `--logo-adapt auto|plate|monochrome|none`, `--profile FILE`, `--seed N`.
5. Inspect `reveal-report.json`, `contact-sheet-*.png`, `checks/*-morph.png`, `checks/*-alpha-4up.png`, and play the rendered MP4/WebM/MOV files before handing over.
6. Deliver the outputs together with `EDITOR-GUIDE.md` so the user knows which transparent codec (`--mov` ProRes 4444, `--png-seq`, or `.webm`) fits their video editor.

## Output

Written into the new/empty `--out` folder:

```text
16x9/  1x1/  9x16/            dark.mp4, light.mp4 (H.264 BT.709, 30 fps, silent)
                              alpha-for-dark.webm, alpha-for-light.webm (VP9 yuva420p alpha)
                              alpha-for-dark.mov, alpha-for-light.mov (optional --mov ProRes 4444)
                              alpha-for-*-png/ (optional --png-seq RGBA PNG sequence)
contact-sheet-<ratio>.png     visual progression sheet (metaball fusion, unveil, hold, alpha checkerboard)
checks/<ratio>-<theme>-morph.png      full-resolution liquid metaball fusion peak frame
checks/<ratio>-<theme>-hold.png       full-resolution brand hold frame on dark/light stage
checks/<ratio>-<theme>-alpha.png      full-resolution transparent RGBA hold frame
checks/<ratio>-<theme>-alpha-4up.png  transparent hold frame composited over dark, white, mid-gray, checkerboard
preview.html                  offline interactive preview of every ratio, theme, and alpha overlay
storyboard.md                 4-phase Liquid Morph timeline, logo integrity table, and contrast adaptation log
EDITOR-GUIDE.md               step-by-step overlay instructions for Premiere Pro, DaVinci Resolve, CapCut, Final Cut Pro, OBS
reveal-report.json            machine-readable audit (aspect ratio, zero clipping, WCAG contrast, layout, codecs)
```

Communication language: reply in the user's conversation language. Deliverable on-screen text supports `en`, `zh`, `ja`, and `ko` (all verified end-to-end with SIL OFL fonts).

## Quality checklist (check every item before delivery)

- [ ] `reveal-report.json` shows `all_checks_passed: true`, `logo_integrity.aspect_preserved: true` (error <= 0.5%), and `logo_integrity.zero_clipping: true`.
- [ ] Organic liquid morphing stays strictly on the surrounding metaballs and transition cushion; the unveiled brand mark is 100% undistorted and razor-sharp during hold (`0.48–0.82`).
- [ ] Both `dark` and `light` themes pass WCAG contrast (`contrast_audit.pass: true`), and any monochrome recolor or rounded contrast backing cushion looks clean in `contact-sheet-*.png`.
- [ ] `layout_audit.pass: true` confirms zero text clipping, zero overlaps, and safe-zone compliance (including the `9:16` right-hand interaction rail).
- [ ] `motion_audit.pass: true` confirms exact duration (`3.0–6.0 s`), zero audio streams, active metaball entrance motion, and verified WebM/MOV alpha channels (`first_alpha_max == 0`, decoded alpha matches hold frame).
- [ ] Every clip uses only the user's own logo and exact wording, with no invented claims or third-party marks.

## References (read when needed)

- `references/style-spec.md`: written Liquid Morph visual & motion specification (dual-tone metaball palette, specular rim math, 4-phase choreography, safe-zone grid, and reference test brief).
- `references/brief-format.md`: complete JSON schema, defaults, limits, and `skilland.brand-profile/1` precedence.
- `references/editor-guide.md`: NLE alpha codec compatibility (Premiere Pro, DaVinci Resolve, CapCut/Jianying, Final Cut Pro, OBS) and overlay steps.
- `references/fonts-and-tools.md`: SIL OFL 1.1 rounded font families, official download pages, and local tool setup.

## Scripts and assets

- `scripts/render.py`: formal entry (`--check-env`, `--check-env`, `--no-video`, `--plan-only`, full render).
- `scripts/lmlr_brief.py`: brief & `skilland.brand-profile/1` loader, SVG security sanitizer, and raster logo validator.
- `scripts/lmlr_styles.py`: locked `liquid-morph` token loader, automatic dual-tone hue companion derivation, WCAG 2.1 calibrator, and logo contrast analyzer.
- `scripts/lmlr_art.py`: headless Chrome/Edge dual-matte lossless RGBA renderer for SVG logos, rounded typography lockups, and organic liquid stages.
- `scripts/lmlr_motion.py`: 30 fps analytical metaball scalar-field Liquid Morph motion engine, uniform-scale mark compositor, alpha edge-bleed, and single-pass FFmpeg encoder + verifier.
- `scripts/lmlr_docs.py`: contact sheet PNGs, 4-up alpha edge checks, `preview.html`, `storyboard.md`, and `EDITOR-GUIDE.md`.
- `scripts/sk_env.py`, `sk_fonts.py`, `sk_browser.py`, `sk_layout.py`, `sk_ffmpeg.py`, `sk_workspace.py`: shared local tool, font, browser, layout, FFmpeg, and workspace helpers.
- `scripts/_skill_environment.py`: shared offline environment check and local execution verification components.
- `assets/styles/liquid-morph.json`: locked Liquid Morph style tokens.
- `assets/fonts.json`: SIL OFL 1.1 font catalog and official download pages.
- `assets/brief.example.json` & `assets/sample-mark.svg`: minimal bundled example for quick `--plan-only` smoke checks.

## Boundaries

- Processes only the user's own logo, brand profile, and brief locally; zero external APIs or image/video generation models (only the fixed, endpoint above).
- Headless Chromium runs offline with a private profile and `--blink-settings=preferredColorScheme=1` so SVG dark-mode CSS never alters brand colors unexpectedly.
- Silent by default (`0` audio tracks); never inserts stock music, stock footage, or third-party trademarks.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
