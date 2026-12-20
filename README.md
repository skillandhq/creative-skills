<div align="center">

# Skilland Creative Skills

**36 production-grade, 100% open-source AI Agent Skills (`SKILL.md`) that turn Claude Code, Codex, Cursor / Grok Build, Gemini CLI, and 14+ agents into a local design, slide, and motion-graphics studio.**

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Skills: 36](https://img.shields.io/badge/Open--Source%20Skills-36-0f766e.svg)](#the-36-skills)
[![Runs 100% Locally](https://img.shields.io/badge/Runtime-100%25%20Local%20%26%20Offline-16a34a.svg)](#quick-start)
[![More Styles](https://img.shields.io/badge/700%2B%20Styles-skilland.app-111827.svg)](https://skilland.app?utm_source=github&utm_medium=readme&utm_campaign=creative_skills)

**English** · [简体中文](README.zh-CN.md)

</div>

---

## What Your Agent Can Actually Deliver

Most agent skills are just coding helpers or vague prompt wrappers. Every skill in this repo ships deterministic local rendering scripts, layout & overflow audits, and produces **real finished files** right on your machine:

- **Editable `.pptx` decks** with native OOXML charts & speaker notes — open directly in PowerPoint or Keynote
- **1080p `.mp4` launch films & motion graphics** (plus transparent alpha `.webm` / `.mov` overlays & interactive HTML timeline previews)
- **Print-ready posters, App Store screenshot kits & multi-size ad creatives** with safe-area & readability checks
- **Social carousels & knowledge cards** tailored for LinkedIn, Instagram, X, RedNote, and Weibo

<table>
  <tr>
    <td align="center" width="50%">
      <a href="skills/short-video-motion-full-page-screenshot-camera-tour/SKILL.md"><img src="previews/short-video-motion-full-page-screenshot-camera-tour.webp" alt="Full-Page Screenshot Camera Tour" width="420" /></a><br />
      <b>Full-Page Screenshot Camera Tour</b><br /><sub>16:9 & 9:16 smooth webpage scroll-tour video + preview</sub>
    </td>
    <td align="center" width="50%">
      <a href="skills/presentation-reporting-frosted-glass-proposal-deck/SKILL.md"><img src="previews/presentation-reporting-frosted-glass-proposal-deck.webp" alt="Frosted Glass Proposal Deck" width="420" /></a><br />
      <b>Frosted Glass Proposal Deck</b><br /><sub>Editable native .pptx proposal + quote sheet</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <a href="skills/commercial-imagery-tech-dark-main-images/SKILL.md"><img src="previews/commercial-imagery-tech-dark-main-images.webp" alt="Tech Dark Main Image Layout" width="420" /></a><br />
      <b>Tech Dark Main Image Layout</b><br /><sub>5 studio-lit 1:1 e-commerce product listing images</sub>
    </td>
    <td align="center" width="50%">
      <a href="skills/social-content-christmas-social-set/SKILL.md"><img src="previews/social-content-christmas-social-set.webp" alt="Christmas Social Set" width="420" /></a><br />
      <b>Christmas Social Set</b><br /><sub>Multi-platform holiday social campaign graphics</sub>
    </td>
  </tr>
</table>

---

## Why Use These Skills?

| Problem with Bare LLM Prompts | How Skilland Creative Skills Solves It |
|---|---|
| Unpredictable layout, clipped text, broken alignment | Deterministic HTML/SVG/OOXML renderers with automated DOM/layout overflow & number-parity audits |
| Static image slides you can't edit | Builds genuine `.pptx` files with real text boxes, native charts, and speaker notes |
| Cloud subscriptions & privacy worries | **100% local & offline** — zero API keys, zero account required; your screenshots and data never leave disk |
| Locked to one AI tool | Standard open [`SKILL.md`](https://agentskills.io) format — works with Claude Code, Codex, Cursor / Grok Build, Gemini CLI, OpenCode, TRAE, Antigravity, and more |

---

## Quick Start

### Option 1: Install via `npx skills` (Vercel Agent Skills CLI)

```bash
# Install a single skill (example: Frosted Glass Launch Film)
npx skills add skillandhq/creative-skills --skill short-video-motion-frosted-glass-launch-film

# Or browse and install multiple skills interactively
npx skills add skillandhq/creative-skills
```

### Option 2: Clone and copy any skill folder

```bash
git clone https://github.com/skillandhq/creative-skills.git
# Copy any skill into your agent's skills directory (e.g. ~/.claude/skills/ or ~/.agents/skills/)
cp -r creative-skills/skills/presentation-reporting-dashboard-panels-data-report-deck ~/.claude/skills/
```

### Local Prerequisites

Each skill includes a built-in `--check-env` command that checks what is installed locally (never uploads anything):
- **Python 3.9+** (`Pillow` for image inspection/compositing)
- **Google Chrome or Microsoft Edge** (headless layout & PNG/PDF capture)
- **FFmpeg** (only for video skills under `short-video-motion-*`)
- **LibreOffice** (optional, only for rendering slide preview PNGs/PDFs on `.pptx` skills — `.pptx` generation itself needs zero Office apps)
- **Free SIL OFL fonts** (each skill prints exact Google Fonts download links if any font is missing)

---

## The 36 Skills

Jump to: [Short Video & Motion (10)](#short-video--motion-graphics-10) · [Editable PPTX Decks (7)](#presentations--editable-pptx-decks-7) · [Commercial Imagery & Posters (10)](#commercial-imagery--posters-10) · [Social Media Content (9)](#social-media-carousels--visual-content-9)


### Short Video & Motion Graphics (10)

1080p MP4 launch films, screencast callouts, kinetic typography, logo reveals, and transparent WebM/MOV overlays.

| Preview | Skill & What It Delivers | Quick Install |
| :---: | :--- | :--- |
| <a href="skills/short-video-motion-crayon-kids-story-video/SKILL.md"><img src="previews/short-video-motion-crayon-kids-story-video.webp" alt="Crayon Kids Story Video" width="180" /></a> | [**Crayon Kids Story Video**](skills/short-video-motion-crayon-kids-story-video/SKILL.md)<br />Turn a story or message into a 30–90 s Crayon Kids animated short in 16:9 and 9:16, with storyboard, 4-language SRT, sources and preview. | `npx skills add skillandhq/creative-skills --skill short-video-motion-crayon-kids-story-video` |
| <a href="skills/short-video-motion-full-page-screenshot-camera-tour/SKILL.md"><img src="previews/short-video-motion-full-page-screenshot-camera-tour.webp" alt="Full-Page Screenshot Camera Tour" width="180" /></a> | [**Full-Page Screenshot Camera Tour**](skills/short-video-motion-full-page-screenshot-camera-tour/SKILL.md)<br />Turn 1-4 full-page screenshots and 3-4 marked regions into a 15-40 s camera tour in 16:9 and 9:16, with shot clips, SRT captions and 3 showcase PNGs. | `npx skills add skillandhq/creative-skills --skill short-video-motion-full-page-screenshot-camera-tour` |
| <a href="skills/short-video-motion-kinetic-type-event-teaser/SKILL.md"><img src="previews/short-video-motion-kinetic-type-event-teaser.webp" alt="Kinetic Type Event Teaser" width="180" /></a> | [**Kinetic Type Event Teaser**](skills/short-video-motion-kinetic-type-event-teaser/SKILL.md)<br />Turn an event brief into a Keynote/Config-style kinetic typography teaser in 16:9, 9:16, or 1:1 with fact-check audit and preview.html. | `npx skills add skillandhq/creative-skills --skill short-video-motion-kinetic-type-event-teaser` |
| <a href="skills/short-video-motion-liquid-morph-logo-reveal/SKILL.md"><img src="previews/short-video-motion-liquid-morph-logo-reveal.webp" alt="Liquid Morph Logo Reveal" width="180" /></a> | [**Liquid Morph Logo Reveal**](skills/short-video-motion-liquid-morph-logo-reveal/SKILL.md)<br />Turn your logo and brand color into a 3–6 s Liquid Morph logo reveal (16:9, 1:1, 9:16 dark, light, and transparent alpha) with integrity checks. | `npx skills add skillandhq/creative-skills --skill short-video-motion-liquid-morph-logo-reveal` |
| <a href="skills/short-video-motion-kinetic-type-carousel-video/SKILL.md"><img src="previews/short-video-motion-kinetic-type-carousel-video.webp" alt="Kinetic Type Carousel Video" width="180" /></a> | [**Kinetic Type Carousel Video**](skills/short-video-motion-kinetic-type-carousel-video/SKILL.md)<br />Turn carousel cards (headlines, points, images) into a big-type video in 9:16, 4:5 and 1:1, timed to your voice or a beat grid, with SRT captions. | `npx skills add skillandhq/creative-skills --skill short-video-motion-kinetic-type-carousel-video` |
| <a href="skills/short-video-motion-frosted-glass-launch-film/SKILL.md"><img src="previews/short-video-motion-frosted-glass-launch-film.webp" alt="Frosted Glass Launch Film" width="180" /></a> | [**Frosted Glass Launch Film**](skills/short-video-motion-frosted-glass-launch-film/SKILL.md)<br />Turn a product brief and 1–2 UI screenshots into a 30–60s Frosted Glass launch film across 16:9, 9:16, and 1:1 with covers, 4-lang subtitles, and project/. | `npx skills add skillandhq/creative-skills --skill short-video-motion-frosted-glass-launch-film` |
| <a href="skills/short-video-motion-kinetic-type-product-showcase/SKILL.md"><img src="previews/short-video-motion-kinetic-type-product-showcase.webp" alt="Kinetic Type Product Showcase Motion" width="180" /></a> | [**Kinetic Type Product Showcase Motion**](skills/short-video-motion-kinetic-type-product-showcase/SKILL.md)<br />Turn product photos and selling points into 15-30 s kinetic-type films in four ratios, with storyboard, captions and claim checks. | `npx skills add skillandhq/creative-skills --skill short-video-motion-kinetic-type-product-showcase` |
| <a href="skills/short-video-motion-screen-recording-callouts/SKILL.md"><img src="previews/short-video-motion-screen-recording-callouts.webp" alt="Screen Recording Zoom & Callouts" width="180" /></a> | [**Screen Recording Zoom & Callouts**](skills/short-video-motion-screen-recording-callouts/SKILL.md)<br />Turn a screen recording into a step-by-step tutorial video: zoom, spotlight, numbered callouts and captions, with private details masked first. | `npx skills add skillandhq/creative-skills --skill short-video-motion-screen-recording-callouts` |
| <a href="skills/short-video-motion-show-intro-outro-kit/SKILL.md"><img src="previews/short-video-motion-show-intro-outro-kit.webp" alt="Show Intro & Outro Kit" width="180" /></a> | [**Show Intro & Outro Kit**](skills/short-video-motion-show-intro-outro-kit/SKILL.md)<br />Give a show name and host; get a 5 s intro, outro, lower thirds and chapter cards in 16:9 and 9:16, as transparent overlays in three looks. | `npx skills add skillandhq/creative-skills --skill short-video-motion-show-intro-outro-kit` |
| <a href="skills/short-video-motion-marker-emphasis-pack/SKILL.md"><img src="previews/short-video-motion-marker-emphasis-pack.webp" alt="Marker Sketch Emphasis Motion Pack" width="180" /></a> | [**Marker Sketch Emphasis Motion Pack**](skills/short-video-motion-marker-emphasis-pack/SKILL.md)<br />Circle a keyword, count up to a number and tick off steps alongside timed captions. Get wide and vertical videos, transparent clips and ASS captions. | `npx skills add skillandhq/creative-skills --skill short-video-motion-marker-emphasis-pack` |

### Presentations & Editable PPTX Decks (7)

Native editable `.pptx` decks (with OOXML charts, layout fit checks, and speaker notes) — not flattened static slides.

| Preview | Skill & What It Delivers | Quick Install |
| :---: | :--- | :--- |
| <a href="skills/presentation-reporting-paper-layout-academic-deck/SKILL.md"><img src="previews/presentation-reporting-paper-layout-academic-deck.webp" alt="Paper Layout Academic Deck" width="180" /></a> | [**Paper Layout Academic Deck**](skills/presentation-reporting-paper-layout-academic-deck/SKILL.md)<br />Turn research material into an editable Paper Layout academic PPTX with serif headings, booktabs tables, captions, references and backup slides. | `npx skills add skillandhq/creative-skills --skill presentation-reporting-paper-layout-academic-deck` |
| <a href="skills/presentation-reporting-dashboard-panels-data-report-deck/SKILL.md"><img src="previews/presentation-reporting-dashboard-panels-data-report-deck.webp" alt="Dashboard Panels Data Report Deck" width="180" /></a> | [**Dashboard Panels Data Report Deck**](skills/presentation-reporting-dashboard-panels-data-report-deck/SKILL.md)<br />Turn business data and findings into a 10-slide editable Dashboard Panels PPTX with KPI sparklines, native charts, funnel/cohorts, and CSV/MD audit. | `npx skills add skillandhq/creative-skills --skill presentation-reporting-dashboard-panels-data-report-deck` |
| <a href="skills/presentation-reporting-warm-earth-portfolio/SKILL.md"><img src="previews/presentation-reporting-warm-earth-portfolio.webp" alt="Warm Earth Neutral Portfolio" width="180" /></a> | [**Warm Earth Neutral Portfolio**](skills/presentation-reporting-warm-earth-portfolio/SKILL.md)<br />Turn your pictures and notes into an editable Warm Earth portfolio PPTX and PDF, with rights, NDA and truthful-content checks. | `npx skills add skillandhq/creative-skills --skill presentation-reporting-warm-earth-portfolio` |
| <a href="skills/presentation-reporting-frosted-glass-proposal-deck/SKILL.md"><img src="previews/presentation-reporting-frosted-glass-proposal-deck.webp" alt="Frosted Glass Proposal Deck" width="180" /></a> | [**Frosted Glass Proposal Deck**](skills/presentation-reporting-frosted-glass-proposal-deck/SKILL.md)<br />Turn a problem, scope, milestones and quote into an editable frosted-glass proposal deck with slide PNGs and a quote sheet whose totals are checked. | `npx skills add skillandhq/creative-skills --skill presentation-reporting-frosted-glass-proposal-deck` |
| <a href="skills/presentation-reporting-swiss-grid-talk-deck/SKILL.md"><img src="previews/presentation-reporting-swiss-grid-talk-deck.webp" alt="Swiss Grid Talk Deck" width="180" /></a> | [**Swiss Grid Talk Deck**](skills/presentation-reporting-swiss-grid-talk-deck/SKILL.md)<br />Turn talk outlines into a Swiss Grid PPTX with 12-column asymmetric grids, bold sans titles, section numerals, one accent color and slide PNGs. | `npx skills add skillandhq/creative-skills --skill presentation-reporting-swiss-grid-talk-deck` |
| <a href="skills/presentation-reporting-storybook-lesson-deck/SKILL.md"><img src="previews/presentation-reporting-storybook-lesson-deck.webp" alt="Storybook Lesson Deck" width="180" /></a> | [**Storybook Lesson Deck**](skills/presentation-reporting-storybook-lesson-deck/SKILL.md)<br />Follow Little Fox from a dandelion to a riverbank. Turn a lesson outline into an editable picture-book deck, a printable student handout and an answer key. | `npx skills add skillandhq/creative-skills --skill presentation-reporting-storybook-lesson-deck` |
| <a href="skills/presentation-reporting-clean-clinical-report-deck/SKILL.md"><img src="previews/presentation-reporting-clean-clinical-report-deck.webp" alt="Clean Clinical Report Deck" width="180" /></a> | [**Clean Clinical Report Deck**](skills/presentation-reporting-clean-clinical-report-deck/SKILL.md)<br />Turn KPIs and chart data into an editable Clean Clinical report deck with native charts, slide PNGs, speaker notes and a figure audit. | `npx skills add skillandhq/creative-skills --skill presentation-reporting-clean-clinical-report-deck` |

### Commercial Imagery & Posters (10)

App Store screenshot kits, multi-size ad creatives, e-commerce main images, print posters, menus, and greeting cards.

| Preview | Skill & What It Delivers | Quick Install |
| :---: | :--- | :--- |
| <a href="skills/commercial-imagery-talk-workshop-poster/SKILL.md"><img src="previews/commercial-imagery-talk-workshop-poster.webp" alt="Talk & Workshop Poster" width="180" /></a> | [**Talk & Workshop Poster**](skills/commercial-imagery-talk-workshop-poster/SKILL.md)<br />One event brief becomes an A3 poster (PNG + PDF), speaker and agenda cards, a deadline reminder and social sizes, with date and rights checks. | `npx skills add skillandhq/creative-skills --skill commercial-imagery-talk-workshop-poster` |
| <a href="skills/commercial-imagery-editorial-magazine-event-poster/SKILL.md"><img src="previews/commercial-imagery-editorial-magazine-event-poster.webp" alt="Editorial Magazine Cultural Event Poster" width="180" /></a> | [**Editorial Magazine Cultural Event Poster**](skills/commercial-imagery-editorial-magazine-event-poster/SKILL.md)<br />Turn event facts and a photo into an editorial magazine kit: A3 poster PDF, social sizes, speaker, programme and deadline cards. | `npx skills add skillandhq/creative-skills --skill commercial-imagery-editorial-magazine-event-poster` |
| <a href="skills/commercial-imagery-tech-dark-main-images/SKILL.md"><img src="previews/commercial-imagery-tech-dark-main-images.webp" alt="Tech Dark Main Image Layout" width="180" /></a> | [**Tech Dark Main Image Layout**](skills/commercial-imagery-tech-dark-main-images/SKILL.md)<br />Turn product photos and selling points into 5 dark, monospaced 1:1 listing images, a detail page and a mobile pre-check. | `npx skills add skillandhq/creative-skills --skill commercial-imagery-tech-dark-main-images` |
| <a href="skills/commercial-imagery-app-store-screenshot-kit/SKILL.md"><img src="previews/commercial-imagery-app-store-screenshot-kit.webp" alt="App Store Screenshot Kit" width="180" /></a> | [**App Store Screenshot Kit**](skills/commercial-imagery-app-store-screenshot-kit/SKILL.md)<br />Latest-size Apple App Store & Google Play screenshot suites from your real captures, with 4-language swap and compliance audit. | `npx skills add skillandhq/creative-skills --skill commercial-imagery-app-store-screenshot-kit` |
| <a href="skills/commercial-imagery-watercolor-birthday-anniversary-card/SKILL.md"><img src="previews/commercial-imagery-watercolor-birthday-anniversary-card.webp" alt="Watercolor Wash Birthday & Anniversary Card" width="180" /></a> | [**Watercolor Wash Birthday & Anniversary Card**](skills/commercial-imagery-watercolor-birthday-anniversary-card/SKILL.md)<br />Give a name and an occasion; get a watercolor birthday or anniversary card as a print PDF with bleed and crop marks plus 1:1 and 9:16 e-cards. | `npx skills add skillandhq/creative-skills --skill commercial-imagery-watercolor-birthday-anniversary-card` |
| <a href="skills/commercial-imagery-year-in-data-poster/SKILL.md"><img src="previews/commercial-imagery-year-in-data-poster.webp" alt="Year-in-Data Poster" width="180" /></a> | [**Year-in-Data Poster**](skills/commercial-imagery-year-in-data-poster/SKILL.md)<br />Turn a year of figures into a gold-and-navy data poster: A3 PNG and PDF, 3:4, long image and 16:9, with every total and share recomputed. | `npx skills add skillandhq/creative-skills --skill commercial-imagery-year-in-data-poster` |
| <a href="skills/commercial-imagery-mesh-gradient-static-ads/SKILL.md"><img src="previews/commercial-imagery-mesh-gradient-static-ads.webp" alt="Mesh Gradient Static Ad Creative" width="180" /></a> | [**Mesh Gradient Static Ad Creative**](skills/commercial-imagery-mesh-gradient-static-ads/SKILL.md)<br />Mesh Gradient static ads in 7 sizes from your product asset and selling point, with EN/ZH/JA/KO copy, safe zones, text share and policy audit. | `npx skills add skillandhq/creative-skills --skill commercial-imagery-mesh-gradient-static-ads` |
| <a href="skills/commercial-imagery-seventies-warm-scene-mood-images/SKILL.md"><img src="previews/commercial-imagery-seventies-warm-scene-mood-images.webp" alt="Seventies Warm Scene Mood Images" width="180" /></a> | [**Seventies Warm Scene Mood Images**](skills/commercial-imagery-seventies-warm-scene-mood-images/SKILL.md)<br />Turn one real product photo into Seventies Warm scene images in four ratios, with rainbow arcs and sun halos. Shape and colour stay true. | `npx skills add skillandhq/creative-skills --skill commercial-imagery-seventies-warm-scene-mood-images` |
| <a href="skills/commercial-imagery-pop-color-sale-visual/SKILL.md"><img src="previews/commercial-imagery-pop-color-sale-visual.webp" alt="Pop Color Block Sale Key Visual" width="180" /></a> | [**Pop Color Block Sale Key Visual**](skills/commercial-imagery-pop-color-sale-visual/SKILL.md)<br />Lead with a vivid discount burst and price ticket. Get a banner, three social posters, A4/A3 PDFs and checked sale rules. | `npx skills add skillandhq/creative-skills --skill commercial-imagery-pop-color-sale-visual` |
| <a href="skills/commercial-imagery-airy-light-restaurant-menu/SKILL.md"><img src="previews/commercial-imagery-airy-light-restaurant-menu.webp" alt="Airy Light Minimal Restaurant Menu" width="180" /></a> | [**Airy Light Minimal Restaurant Menu**](skills/commercial-imagery-airy-light-restaurant-menu/SKILL.md)<br />Japanese Airy Light menus in 16:9 board, A4/A5/A3 3 mm bleed PDFs & 3:4 mobile card from one brief, with Decimal price, allergen & claim checks. | `npx skills add skillandhq/creative-skills --skill commercial-imagery-airy-light-restaurant-menu` |

### Social Media Carousels & Visual Content (9)

LinkedIn, Instagram, X, RedNote (Xiaohongshu), Weibo nine-grid, tutorial covers, and editorial feature headers.

| Preview | Skill & What It Delivers | Quick Install |
| :---: | :--- | :--- |
| <a href="skills/social-content-bento-cards-community-digest/SKILL.md"><img src="previews/social-content-bento-cards-community-digest.webp" alt="Bento Cards Community Weekly Digest" width="180" /></a> | [**Bento Cards Community Weekly Digest**](skills/social-content-bento-cards-community-digest/SKILL.md)<br />Turn weekly community highlights into an asymmetric Bento Cards long digest, 3 share cards (3:4, 1:1, LINE, Kakao), copy, and PII/source checks. | `npx skills add skillandhq/creative-skills --skill social-content-bento-cards-community-digest` |
| <a href="skills/social-content-marker-sketch-ig-carousel/SKILL.md"><img src="previews/social-content-marker-sketch-ig-carousel.webp" alt="Marker Sketch Instagram Explainer Carousel" width="180" /></a> | [**Marker Sketch Instagram Explainer Carousel**](skills/social-content-marker-sketch-ig-carousel/SKILL.md)<br />Turn one topic and 3–7 points into a Marker Sketch Instagram & Threads carousel in 3:4 and 4:5 PNGs with sticky notes, copy, and checks. | `npx skills add skillandhq/creative-skills --skill social-content-marker-sketch-ig-carousel` |
| <a href="skills/social-content-chalkboard-mechanism-cards/SKILL.md"><img src="previews/social-content-chalkboard-mechanism-cards.webp" alt="Chalkboard Mechanism Explainer Cards" width="180" /></a> | [**Chalkboard Mechanism Explainer Cards**](skills/social-content-chalkboard-mechanism-cards/SKILL.md)<br />Turn mechanism notes into hand-drawn Chalkboard Explainer Cards across 16:9, 3:4, 4:5 and 1:1 PNGs with causal-direction checks and sources. | `npx skills add skillandhq/creative-skills --skill social-content-chalkboard-mechanism-cards` |
| <a href="skills/social-content-corporate-navy-linkedin-carousel/SKILL.md"><img src="previews/social-content-corporate-navy-linkedin-carousel.webp" alt="Corporate Navy Industry Insight Carousel for LinkedIn" width="180" /></a> | [**Corporate Navy Industry Insight Carousel for LinkedIn**](skills/social-content-corporate-navy-linkedin-carousel/SKILL.md)<br />Turn sourced industry data into a 6–10 page Corporate Navy LinkedIn PDF carousel, PNGs, 16:9 overview, and post copy with source checks. You post. | `npx skills add skillandhq/creative-skills --skill social-content-corporate-navy-linkedin-carousel` |
| <a href="skills/social-content-mid-century-feature-header/SKILL.md"><img src="previews/social-content-mid-century-feature-header.webp" alt="Mid-Century Poster Feature Article Header" width="180" /></a> | [**Mid-Century Poster Feature Article Header**](skills/social-content-mid-century-feature-header/SKILL.md)<br />Turn an article headline and core point into mid-century geometric poster headers for WeChat, note and Naver Blog, plus a quote card and HTML. | `npx skills add skillandhq/creative-skills --skill social-content-mid-century-feature-header` |
| <a href="skills/social-content-christmas-social-set/SKILL.md"><img src="previews/social-content-christmas-social-set.webp" alt="Christmas Social Set" width="180" /></a> | [**Christmas Social Set**](skills/social-content-christmas-social-set/SKILL.md)<br />Give a campaign or greeting brief; get red, green and snow-white images in every platform size, captions, and date and price checks. | `npx skills add skillandhq/creative-skills --skill social-content-christmas-social-set` |
| <a href="skills/social-content-kawaii-cute-rednote-picks/SKILL.md"><img src="previews/social-content-kawaii-cute-rednote-picks.webp" alt="Kawaii Cute RedNote Product Picks" width="180" /></a> | [**Kawaii Cute RedNote Product Picks**](skills/social-content-kawaii-cute-rednote-picks/SKILL.md)<br />Turn product picks and photos into a Kawaii Cute 3:4 RedNote carousel with alternating cards, budget recap, 4-lang copy, and ad-law checks. | `npx skills add skillandhq/creative-skills --skill social-content-kawaii-cute-rednote-picks` |
| <a href="skills/social-content-bento-cards-tutorial-cover/SKILL.md"><img src="previews/social-content-bento-cards-tutorial-cover.webp" alt="Bento Cards Tutorial Video Cover" width="180" /></a> | [**Bento Cards Tutorial Video Cover**](skills/social-content-bento-cards-tutorial-cover/SKILL.md)<br />Turn a tutorial title and screenshots into 16:9, 9:16 and 3:4 Bento-grid covers with clear steps, safe zones and phone readability checks. | `npx skills add skillandhq/creative-skills --skill social-content-bento-cards-tutorial-cover` |
| <a href="skills/social-content-weibo-nine-grid-long-image/SKILL.md"><img src="previews/social-content-weibo-nine-grid-long-image.webp" alt="Weibo Nine-Grid & Long Image" width="180" /></a> | [**Weibo Nine-Grid & Long Image**](skills/social-content-weibo-nine-grid-long-image/SKILL.md)<br />Turn a topic and assets into a 9-tile 1:1 Weibo nine-grid or a 1080px HD long image, plus #topic# post copy and audit. | `npx skills add skillandhq/creative-skills --skill social-content-weibo-nine-grid-long-image` |

---

## Need More Visual Styles?

All 36 skills in this repository are permanently open-source under **Apache-2.0** — free to use for personal and commercial deliverables.

If you want more visual directions for the same everyday workflows — including **700+ curated styles** across launch films, editable PPTX themes, e-commerce kits, posters, and 4-language social graphics — explore the full library on **[skilland.app](https://skilland.app?utm_source=github&utm_medium=readme&utm_campaign=creative_skills)** (with **5 free trial runs** on featured Originals, no credit card required).

---

## Contributing & License

- Issues, bug reports, and font/platform compatibility improvements are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).
- Licensed under the [Apache License 2.0](LICENSE).
