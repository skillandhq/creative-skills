# Styles

Three looks. Each has two or three layouts (`variant`) and three colour sets (`palette`). With `variant` and `palette` on `auto`, `seed` picks them together with the recap style and the click mark, so different seeds give visibly different videos of the same recording; the choices are written to `project/tokens.json` and `delivery-notes.md`.

## Studio Spotlight (`studio-spotlight`)

Product-launch feel: the recording sits on a near-black canvas, the camera pushes in smoothly to each control, the rest dims, and an orange ring lands on the click.

- Best for: SaaS onboarding, release notes, marketing walkthroughs, social clips.
- Layouts: `A` Rail Card — step rail and a card with the current step; `B` Floating Chip — a small step chip next to the target, with a 2 s step list first; `C` Magnifier — used automatically when pushing in would gain less than 15 % (about 1366×768 or smaller, for example 1280×800): the frame stays whole and a round lens enlarges the target.
- Palettes: `main` orange `#FF6A3D`, `r1` teal `#2EC4B6`, `r2` amber `#FFB020`, all on `#0B0D12`.
- Fonts: Inter.

## Blueprint Annotator (`blueprint-annotator`)

Technical-manual feel: pale blue drawing paper, thin grid, a numbered procedure column, leader lines with crosshairs pointing at each control, and a drawing title block (product, version, sheet).

- Best for: internal SOPs, admin and IT procedures, documentation videos, anything people follow step by step.
- Layouts: `A` Procedure Column — numbered list beside the recording, each step ticked when done; `B` Route Line — numbered stations on a line above the recording fill in as each step is done, and a tag on the recording names the current step. With three steps or fewer, `B` is chosen automatically.
- Palettes: `main` blue `#1D4ED8`, `r1` teal `#0E7490`, `r2` rust `#C2410C` on warm paper.
- Fonts: IBM Plex Sans and IBM Plex Mono.

## Marker Coach (`marker-coach`)

Classroom feel: the recording is taped onto cream paper, a hand-drawn marker loops or underlines the target, the key words are highlighted, and sticky notes explain each step. The camera cuts rather than glides.

- Best for: teaching, tutorials for beginners, school and community groups, friendly how-tos.
- Layouts: `A` Note Column — a sticky note per step beside the recording; `B` Full-Screen Marker — the recording fills the frame and one tilted note for the current step sits on top, with a small progress row.- Palettes: `main` red `#F94144`, `r1` blue `#2A6FDB`, `r2` orange `#C96A00` with mint highlighter.
- Fonts: Kalam (handwriting) and Lexend.

## Common to all three

- Masks are applied before any zoom; captions sit in a safe area clear of the steps.
- Recap at the end: ticks, thumbnails or a timeline (picked by `seed`), 2.5 s.
- No music. The recording's own audio is kept, and is silent during the step list and recap.
- Your brand accent (`brand_profile`) replaces the accent colour; the logo goes in the header.
- Both 16:9 (1920×1080) and 9:16 (1080×1920); cards are 1920×1080 PNG for help pages and slides.
- `variant` changes the 16:9 layout. In 9:16 each style has one layout (recording on top, the step below, captions at the bottom); Studio Spotlight's magnifier is the exception.
