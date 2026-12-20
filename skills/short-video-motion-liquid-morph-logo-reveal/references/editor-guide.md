# Video Editor Overlay & Alpha Compatibility Guide

Every run of Liquid Morph Logo Reveal generates a tailored `EDITOR-GUIDE.md` inside the output directory. This reference summarizes codec selection across major editors.

## Choosing the Right Alpha Overlay Variant

- **`alpha-for-dark.*`** — Bright typography and dark-stage-adapted mark; drop directly over dark video footage, B-roll, or deep UI backgrounds.
- **`alpha-for-light.*`** — Dark ink typography and light-stage-adapted mark; drop over bright daylight footage, white product backdrops, or light presentation slides.

All transparent overlays apply 4-pixel RGB edge-bleed before encoding so 4:2:0 subsampling never introduces dark fringes around soft liquid-glass gradients or anti-aliased logo edges.

## NLE Codec Matrix

| Video Editor | Recommended Flag / Format | Track Placement |
|---|---|---|
| **DaVinci Resolve** | `--mov` (Apple ProRes 4444 `yuva444p10le`) or `--png-seq` | Place on **V2** above main clip on V1; alpha is read natively. |
| **Final Cut Pro** | `--mov` (Apple ProRes 4444) | Drop onto connected storyline above primary clip. |
| **Adobe Premiere Pro** | `--mov` (ProRes 4444) or `--png-seq` (import with *Image Sequence* @ 30 fps) | Place on **V2**. Avoid un-pluginned VP9 WebM if Premiere flattens alpha to black. |
| **CapCut / Jianying Desktop** | `--mov` (ProRes 4444) or `--png-seq` | Add to **Overlay** track above main clip. |
| **OBS Studio / Web / Electron** | Default `.webm` (VP9 `yuva420p`, `alpha_mode=1`) | Load as Media Source or HTML `<video>` with native transparency. |

## Audio Policy

All rendered files intentionally contain **0 audio streams** (`audio_streams == 0`) so you can pair the reveal with your own brand sonic logo or background music in your timeline without fighting baked-in audio.
