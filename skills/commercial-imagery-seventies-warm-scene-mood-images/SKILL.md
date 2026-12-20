---
name: commercial-imagery-seventies-warm-scene-mood-images
description: "七十年代暖调场景氛围图：给商品实拍和文案，输出彩虹弧带、日晕、波浪条纹等 4 种场景 × 4 种比例的 PNG/JPG 图组，商品比例与颜色不改。Seventies Warm scene mood images from a real product photo."
license: Apache-2.0
compatibility: "Python 3.9+ with Pillow 9.1+; Google Chrome, Microsoft Edge or Chromium for local headless rendering; free SIL OFL fonts listed in references/fonts.md. Developed and tested on Windows 11 with Python 3.14, Pillow 13 and Chrome."
metadata:
  pack: commercial-imagery
  version: "0.9.0"
  author: Skilland
---

# Seventies Warm Scene Mood Images (七十年代暖调 · 场景氛围图)

Give one real product photo, the brand and product name, the audience, and a few short lines of copy. You get a set of Seventies Warm scene images: the product standing in front of rainbow arc bands, sun-halo rings, wave stripes or a nested arch stage, in burnt orange, brown and mustard, with rounded bold headlines.

One run makes up to 16 images: 4 scenes × 4 ratios.

| Ratio | Pixels | Typical use |
|---|---|---|
| 1:1 | 1600 × 1600 | listing gallery from slot 2, feed posts |
| 4:5 | 1600 × 2000 | portrait feed posts and ads |
| 3:4 | 1500 × 2000 | portrait detail pages, note covers |
| 16:9 | 1920 × 1080 | store banners, article headers, slides |

The scenes are drawn with vector shapes on the user's device. No image model is needed. If the user already has a backdrop picture, including one made by an image model, it can be placed in the scene window; see "AI backdrops" below.

## What stays true

- **The product photo is placed as supplied.** Same proportions, never upscaled, no filter, no recolouring. Logos on the item are never redrawn. After rendering, the script compares product pixels in every image with the supplied photo and stops if the colour drifted.
- **No people.** Scenes never contain people or faces, and briefs asking for a model are stopped.
- **No comparisons.** Before/after and versus claims are not produced.
- **No invented text.** Every word on an image comes from the brief. Placeholder text is stopped.
- **Nothing is published.** The user reviews and uploads the images personally.

## When to use

- Use for: "make retro scene images for my enamel mug in four ratios", "put this candle photo on a 70s rainbow background, no text", "same product, three warm palettes for a banner".
- Not for: changing how the product looks, generating people or lifestyle models, before/after graphics, or the plain-background first listing image that many marketplaces require.

## Step 1: check local tools (offline, not counted)

```text
python -B "<skill folder>/scripts/render.py" --check-env --lang en
```

## Step 3: render

```text
python -B "<skill folder>/scripts/render.py" --brief brief.json --out out --lang en --mood mustard-sun
```

Run it from the user's workspace. The product photo must be inside the workspace or next to the brief.

| Option | Values | Default |
|---|---|---|
| `--lang` | `en`, `zh`, `ja`, `ko` | `en` |
| `--mood` | `mustard-sun`, `tangerine-glow`, `cocoa-dusk`, `auto` (picked from the audience line), or a comma list | `mustard-sun` |
| `--scenes` | comma list of `sun-halo`, `rainbow-arc`, `wave-band`, `arch-stage` | all four |
| `--ratios` | comma list of `1x1`, `4x5`, `3x4`, `16x9` | all four |
| `--copy` | `on`, `off` (text-free scenes) | `on` |
| `--format` | `png`, `jpg`, `both` | `png` |
| `--usage` | `secondary`, `main` | `secondary` |
| `--product`, `--backdrop` | photo paths inside the workspace; override the brief | from brief |
| `--compliance-mode` | `strict` stops on absolute claims, `warn` reports them | `strict` |
| `--preflight` | run the guards and write the reports only | off |
| `--dump-core-io <dir>` | write the assembly input and output JSON for inspection | off |

A job is limited to 16 images. Three moods × four scenes × four ratios is stopped with `JOB_TOO_LARGE`; run one mood at a time.

## Brief

Fields are described in `references/brief-format.md`; a complete sample is `assets/brief.example.json`. The minimum is:

- `brand.name`, printed exactly as written
- `product.name` and `product.image` (PNG, JPG or WebP; short side 500 px or more)
- `product.matches_real_item_confirmed: true`, the user's confirmation that the photo shows the item as sold
- `copy.headline`, or `copy.lines` with one headline and tagline per scene, unless `--copy off`

A transparent cut-out PNG stands on the tabletop with a contact shadow. A photo with a background is shown as a framed print instead, and the report says so. The skill does not remove backgrounds: the cut-out edge is shown as supplied, and a framed photo is shown whole, so ask for a clean, closely cropped file (see `references/brief-format.md`, "Product photo"). Ask the user only for what is missing; do not invent product facts.

For Chinese and Japanese headlines, put a line break (`\n`) where the user wants the line to turn. Automatic breaking follows punctuation and particles but cannot know every word.

## Output

```text
<out>/
  sun-halo-1x1.png ... arch-stage-16x9.png   up to 16 scene images (or .jpg, or both)
  contact-sheet.jpg                          overview of the rendered files
  audit-report.md                            file list, product box and scale, placement, notes
  audit-report.json                          the same facts plus per-image layout and colour checks
```

With several moods the file names start with the mood name.

## Guards

Described in `references/guards.md`. In short, the run stops and writes nothing when:

- the product confirmation is missing, the photo is too small, or the brief asks to recolour, stretch or reshape the product (`PRODUCT_MATCH_UNCONFIRMED`, `PRODUCT_RESOLUTION_LOW`, `PRODUCT_ALTERATION_FORBIDDEN`)
- an AI-generated backdrop is marked for the main image slot (`AI_SCENE_MAIN_IMAGE`), or the backdrop flags are missing (`AI_FLAG_REQUIRED`, `PEOPLE_FLAG_REQUIRED`, `BACKDROP_RIGHTS_UNCONFIRMED`)
- the brief asks for people, faces or models, or the backdrop shows a person (`NO_REAL_PEOPLE`)
- the copy contains before/after or versus claims (`NO_COMPARISON`), placeholder text (`PSEUDO_TEXT`), markup or links (`UNSAFE_TEXT`), or absolute claims in strict mode (`ABSOLUTE_CLAIM`)
- a headline cannot stay legible (`COPY_TOO_LONG`) or the job is too large (`JOB_TOO_LARGE`)

After rendering, the script also checks in the browser that no text overlaps the product or leaves the canvas, that the product box keeps the photo's proportions, and that every file has the exact pixel size.

## AI backdrops

The built-in scenes are not AI-generated and carry no AI label. When the user supplies a backdrop made by an image model, the brief must say `backdrop.ai_generated: true`. The images are then for secondary slots only, and a small label ("AI-generated scene · product photo is real", localised) is printed on each one. Remind the user to also apply the platform's own AI-content tag when uploading; rules differ by platform and country and change over time. This is a production aid, not legal advice.

## Languages

`--lang` sets fonts, line-breaking rules, the AI label and the report language. Copy is printed as written in the brief; nothing is translated. Korean uses `word-break: keep-all`; Chinese and Japanese use strict line-breaking. Each language was rendered once through the formal entry during development. Wording for a market should still be reviewed by the user.

## Privacy

## Files

- `scripts/render.py`: the entry point (environment check, task start, slot binding, rendering, checks, atomic output).
- `scripts/core/__init__.py`, `scripts/core/assemble.py`, `scripts/core/tokens.py`, `scripts/core/guards.py`, `scripts/core/layout.py`, `scripts/core/scenes.py`, `scripts/core/templates.py`, `scripts/core/report.py`: the assembly core (palettes, guards, geometry, scene drawing, markup, report).
- `scripts/sv_checks.py`: browser layout audit, colour fidelity probe, JPG copies and the contact sheet.
- `scripts/_export_snapshots.py`: development tool that exports reference cases of the core.
- `scripts/_skill_environment.py`: environment check component.
- `scripts/sk_env.py`, `scripts/sk_browser.py`, `scripts/sk_fonts.py`, `scripts/sk_assets.py`, `scripts/sk_workspace.py`: browser discovery, headless rendering, font lookup, safe photo slots and atomic output folders.
- `references/brief-format.md`, `references/style-guide.md`, `references/guards.md`, `references/fonts.md`: brief fields, the written style specification, guard codes, and font downloads.
- `assets/brief.example.json`: the sample brief used for the public previews.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
