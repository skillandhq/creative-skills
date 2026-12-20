"""Contact sheets, 4-up alpha edge checks, storyboard.md, EDITOR-GUIDE.md, and offline preview.html."""

from __future__ import annotations

import html as html_lib
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

import lmlr_styles as styles


def _esc(text: str) -> str:
    return html_lib.escape(str(text), quote=True)


def make_checkerboard(size: tuple[int, int], tile: int = 16, dark: bool = False) -> Image.Image:
    w, h = size
    c1, c2 = ((38, 47, 66), (56, 68, 92)) if dark else ((226, 232, 240), (196, 204, 216))
    im = Image.new("RGB", (w, h), c1)
    draw = ImageDraw.Draw(im)
    for y in range(0, h, tile):
        for x in range(0, w, tile):
            if ((x // tile) + (y // tile)) % 2 == 1:
                draw.rectangle((x, y, min(w, x + tile), min(h, y + tile)), fill=c2)
    return im


def build_four_up_alpha(overlay_rgba: Image.Image, target_w: int = 1280) -> Image.Image:
    """Composite transparent hold frame over 4 backdrops: dark, white, mid-gray, checkerboard."""
    ow, oh = overlay_rgba.size
    cell_w = target_w // 2
    cell_h = max(120, int(round(cell_w * oh / ow)))
    scaled = overlay_rgba.resize((cell_w, cell_h), Image.Resampling.LANCZOS)

    bgs = [
        Image.new("RGBA", (cell_w, cell_h), (10, 16, 34, 255)),
        Image.new("RGBA", (cell_w, cell_h), (245, 248, 253, 255)),
        Image.new("RGBA", (cell_w, cell_h), (100, 116, 139, 255)),
        make_checkerboard((cell_w, cell_h), tile=14).convert("RGBA"),
    ]
    pad = 12
    sheet = Image.new("RGB", (cell_w * 2 + pad * 3, cell_h * 2 + pad * 3), (14, 20, 36))
    coords = [
        (pad, pad),
        (pad * 2 + cell_w, pad),
        (pad, pad * 2 + cell_h),
        (pad * 2 + cell_w, pad * 2 + cell_h),
    ]
    for bg, (x, y) in zip(bgs, coords):
        comp = Image.alpha_composite(bg, scaled).convert("RGB")
        sheet.paste(comp, (x, y))
    return sheet


def build_contact_sheet(
    ratio_key: str,
    theme_frames: dict[str, dict[str, Any]],
    out_png: Path,
) -> Path:
    """Assemble a clean Liquid Morph contact sheet PNG across fusion, unveil, hold, and checkerboard alpha."""
    tiles: list[Image.Image] = []
    for theme in ("dark", "light"):
        bundle = theme_frames.get(theme)
        if not bundle:
            continue
        samples = bundle.get("samples_opaque") or []
        if len(samples) >= 4:
            # Show P1 droplet convergence (idx 0), P2 liquid morph unveil (idx 1), and P3 brand hold (idx 3)
            tiles.extend([samples[0], samples[1], samples[3]])
        elif samples:
            tiles.extend(samples[:3])
        else:
            tiles.append(bundle["hold_opaque"])
        ov = bundle.get("hold_overlay")
        if ov is not None:
            chk = make_checkerboard(ov.size, tile=24, dark=(theme == "dark")).convert("RGBA")
            tiles.append(Image.alpha_composite(chk, ov).convert("RGB"))

    if not tiles:
        return out_png

    n = len(tiles)
    cols = 4 if n >= 7 else (3 if n in (3, 5, 6) else min(2, n))
    rows = (n + cols - 1) // cols

    sample_w, sample_h = tiles[0].size
    cell_w = 420 if cols >= 4 else (520 if cols == 3 else 640)
    cell_h = max(160, int(round(cell_w * sample_h / sample_w)))
    gap = 18
    margin = 24
    sheet_w = margin * 2 + cols * cell_w + (cols - 1) * gap
    sheet_h = margin * 2 + rows * cell_h + (rows - 1) * gap

    sheet = Image.new("RGB", (sheet_w, sheet_h), (12, 18, 34))
    draw = ImageDraw.Draw(sheet)
    for idx, im in enumerate(tiles):
        r, c = divmod(idx, cols)
        x = margin + c * (cell_w + gap)
        y = margin + r * (cell_h + gap)
        resized = im.resize((cell_w, cell_h), Image.Resampling.LANCZOS)
        sheet.paste(resized, (x, y))
        draw.rectangle((x, y, x + cell_w - 1, y + cell_h - 1), outline=(56, 75, 110), width=2)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_png, "PNG", optimize=True)
    return out_png


def write_storyboard(
    out_path: Path,
    brief: dict[str, Any],
    style: dict[str, Any],
    palettes: dict[str, dict[str, Any]],
    contrast_results: dict[str, dict[str, Any]],
    placements: dict[str, dict[str, Any]],
    mode: str,
) -> Path:
    d = brief["duration_sec"]
    p1 = round(d * 0.18, 2)
    p2 = round(d * 0.48, 2)
    p3 = round(d * 0.82, 2)
    lines = [
        "# Liquid Morph Logo Reveal Storyboard — %s" % brief["brand_name"],
        "",
        "- **Style:** `%s` (%s — metaball liquid convergence, rounded organic color blocks, specular rim)"
        % (style["id"], style["label"]["en"]),
        "- **Duration:** `%.2f s` @ 30 fps (`%d` frames) | **Usage:** `%s` | **Ending:** `%s`"
        % (d, int(round(d * 30)), brief["usage"], brief["ending"]),
        "- **Canvases:** %s | **Themes:** %s | **Alpha Overlay:** %s"
        % (", ".join(brief["ratios"]), ", ".join(brief["themes"]), "yes" if brief["alpha"] else "no"),
        "- **Render Mode:** `%s` | **Audio:** Silent (0 audio tracks by default)" % mode,
        "",
        "## Four-Phase Liquid Morph Timeline",
        "",
        "| Phase | Time Window | Action |",
        "|---|---|---|",
        "| P1 · Droplet Convergence | `0.00 s – %.2f s` | 6 rounded droplets spiral inward and form viscous metaball bridges; alpha overlays open cleanly from 0%% opacity. |"
        % p1,
        "| P2 · Fusion & Mark Unveil | `%.2f s – %.2f s` | Droplets fuse into a luminous rounded cushion with specular glass rim, then morph outward to unveil the strictly uniform-scaled logo (`sx == sy`), liquid pill rule, and staggered typography. |"
        % (p1, p2),
        "| P3 · Brand Hold & Flow | `%.2f s – %.2f s` | Crisp zero-distortion brand recognition window (`%.2f s`) flanked by 3 gentle orbital micro-droplets outside the 8%% clear-space ring. |"
        % (p2, p3, round(p3 - p2, 2)),
        "| P4 · Liquid Resolve | `%.2f s – %.2f s` | Orbital droplets pull softly inward as the lockup dissolves to 0%% alpha (or holds cleanly when `--ending hold` is selected). |"
        % (p3, d),
        "",
        "## Logo Integrity & Contrast Adaptation",
        "",
        "| Canvas | Target Box (px) | Source AR | Rendered AR | AR Error | Safe Area |",
        "|---|---|---|---|---|---|",
    ]
    for rk, pl in placements.items():
        lines.append(
            "| `%s` | `%dx%d` | `%.4f` | `%.4f` | `%.4f` | %s |"
            % (
                rk,
                pl["target_size"][0],
                pl["target_size"][1],
                pl["source_aspect"],
                pl["rendered_aspect"],
                pl["aspect_error"],
                "PASS" if pl["inside_safe_area"] else "CHECK",
            )
        )
    lines += [
        "",
        "| Theme | Stage Mid BG | Liquid Primary / Secondary | Raw Logo Contrast | Action | Final Contrast |",
        "|---|---|---|---|---|---|",
    ]
    for th, cr in contrast_results.items():
        pal = palettes[th]
        lines.append(
            "| `%s` | `%s` | `%s` / `%s` | `%.2f:1` | `%s` | `%.2f:1` |"
            % (th, cr["bg"], pal["accent"], pal["accent_secondary"], cr["contrast_raw"], cr["action"], cr["contrast_final"])
        )
    if brief["tagline"]:
        lines += ["", "**Tagline:** %s" % brief["tagline"]]
    if brief["url"]:
        lines += ["**URL / Handle:** `%s`" % brief["url"]]
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_path


def write_editor_guide(out_path: Path, brief: dict[str, Any], files: list[str]) -> Path:
    lines = [
        "# Editor Overlay & Delivery Guide — Liquid Morph Logo Reveal",
        "",
        "Brand: **%s** | Style: `liquid-morph` | Duration: `%.2f s` @ 30 fps (silent)"
        % (brief["brand_name"], brief["duration_sec"]),
        "",
        "## Included Files",
        "",
    ]
    for f in sorted(files):
        lines.append("- `%s`" % f)
    lines += [
        "",
        "## How to Place the Transparent Reveal in Your Video Editor",
        "",
        "Pick the alpha file matching your underlying footage brightness:",
        "- Over **dark footage**: use `alpha-for-dark.webm` / `.mov` (bright ink & light-adapted mark).",
        "- Over **light footage**: use `alpha-for-light.webm` / `.mov` (dark ink & dark-adapted mark).",
        "",
        "### DaVinci Resolve",
        "1. Prefer `--mov` (Apple ProRes 4444 `yuva444p10le`) or `--png-seq` (RGBA PNG sequence @ 30 fps).",
        "2. Drag the clip onto **Video Track 2** above your main footage on Track 1.",
        "3. Confirm alpha transparency renders cleanly with zero dark fringes around the liquid-glass blobs.",
        "",
        "### Final Cut Pro (macOS)",
        "1. Use `--mov` (Apple ProRes 4444 with alpha).",
        "2. Drop the clip onto a connected storyline above your primary video clip.",
        "",
        "### Adobe Premiere Pro",
        "1. Import the `--mov` (ProRes 4444) file or import the first frame of `--png-seq` with **Image Sequence** checked (30 fps).",
        "2. Place on **V2** above your edit. (If WebM alpha displays a black background without a plug-in, switch to `--mov` or `--png-seq`.)",
        "",
        "### CapCut / Jianying Desktop",
        "1. Import the `--mov` (ProRes 4444) file or PNG sequence and place it on the **Overlay** track.",
        "2. If your desktop build flattens WebM alpha to black, use `--mov` or `--png-seq`.",
        "",
        "### OBS Studio & Web Players",
        "1. Default `.webm` (VP9 `yuva420p`, `alpha_mode=1`) plays natively with full alpha transparency in OBS Media/Browser sources and modern browsers.",
        "",
        "## Audio",
        "All rendered clips intentionally have **0 audio streams** so you can layer your own brand sonic sting or soundtrack cleanly in the timeline.",
    ]
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_path


def write_preview_html(
    out_path: Path,
    brief: dict[str, Any],
    style: dict[str, Any],
    palettes: dict[str, dict[str, Any]],
    contrast_results: dict[str, dict[str, Any]],
    rendered_files: dict[str, list[str]],
    mode: str,
) -> Path:
    """Write a self-contained offline preview.html for local review (works in full, --no-video, and --plan-only modes)."""
    logo_uri = (brief["logos"]["primary"] or brief["logos"]["dark"] or brief["logos"]["light"])["data_uri"]
    cards: list[str] = []
    for rk in brief["ratios"]:
        ratio_label = styles.CANVASES[rk]["ratio"]
        cs_rel = "contact-sheet-%s.png" % rk
        vid_blocks: list[str] = []
        for theme in brief["themes"]:
            mp4 = "%s/%s.mp4" % (rk, theme)
            webm = "%s/alpha-for-%s.webm" % (rk, theme)
            hold = "checks/%s-%s-hold.png" % (rk, theme)
            pal = palettes[theme]
            cr = contrast_results[theme]
            if mode == "full":
                vid_blocks.append(
                    '<div class="card">'
                    '<div class="cap">%s · %s stage (contrast %.2f:1 · %s)</div>'
                    '<video controls loop muted playsinline poster="%s" src="%s"></video>'
                    "%s"
                    "</div>"
                    % (
                        _esc(ratio_label),
                        _esc(theme),
                        cr["contrast_final"],
                        _esc(cr["action"]),
                        _esc(hold),
                        _esc(mp4),
                        (
                            '<div class="alpha-box"><div class="cap">Transparent WebM Alpha (%s)</div>'
                            '<video controls loop muted playsinline src="%s"></video></div>'
                            % (_esc(theme), _esc(webm))
                            if brief["alpha"] and webm in rendered_files.get("all", [])
                            else ""
                        ),
                    )
                )
            elif mode == "no-video":
                vid_blocks.append(
                    '<div class="card">'
                    '<div class="cap">%s · %s hold frame (no-video mode · %s)</div>'
                    '<img src="%s" alt="%s %s hold frame">'
                    "</div>"
                    % (_esc(ratio_label), _esc(theme), _esc(cr["action"]), _esc(hold), _esc(ratio_label), _esc(theme))
                )
            else:
                plate_style = (
                    "background:%s;padding:18px 26px;border-radius:24px;border:1.5px solid %s;"
                    % (pal["plate_bg"], pal["plate_border"])
                    if cr.get("needs_plate")
                    else ""
                )
                vid_blocks.append(
                    '<div class="card">'
                    '<div class="cap">%s · %s plan preview (%s · contrast %.2f:1)</div>'
                    '<div class="stage-sim" style="background:linear-gradient(135deg,%s,%s);color:%s">'
                    '<div class="sim-blob" style="background:linear-gradient(135deg,%s,%s)"></div>'
                    '<div class="sim-logo" style="%s"><img src="%s" alt="logo"></div>'
                    '<div class="sim-rule" style="background:linear-gradient(90deg,%s,%s)"></div>'
                    '<div class="sim-name">%s</div>'
                    '<div class="sim-tag" style="color:%s">%s</div>'
                    "</div></div>"
                    % (
                        _esc(ratio_label),
                        _esc(theme),
                        _esc(cr["action"]),
                        cr["contrast_final"],
                        _esc(pal["bg_top"]),
                        _esc(pal["bg_bottom"]),
                        _esc(pal["ink"]),
                        _esc(pal["accent"]),
                        _esc(pal["accent_secondary"]),
                        plate_style,
                        logo_uri,
                        _esc(pal["accent"]),
                        _esc(pal["accent_secondary"]),
                        _esc(brief["brand_name"]) if brief["show_brand_name"] else "",
                        _esc(pal["muted"]),
                        _esc(brief["tagline"]),
                    )
                )
        cs_html = (
            '<div class="sheet"><div class="cap">Contact Sheet (%s)</div><img src="%s" alt="contact sheet %s"></div>'
            % (_esc(ratio_label), _esc(cs_rel), _esc(ratio_label))
            if cs_rel in rendered_files.get("all", [])
            else ""
        )
        cards.append(
            '<section><h2>Canvas %s (%dx%d)</h2><div class="grid">%s</div>%s</section>'
            % (
                _esc(ratio_label),
                styles.CANVASES[rk]["width"],
                styles.CANVASES[rk]["height"],
                "".join(vid_blocks),
                cs_html,
            )
        )

    doc = (
        '<!doctype html><html lang="%s"><head><meta charset="utf-8">'
        "<title>Liquid Morph Logo Reveal Preview — %s</title>"
        "<style>"
        "*{box-sizing:border-box}body{margin:0;padding:28px;font-family:system-ui,-apple-system,sans-serif;background:#0a1022;color:#f1f5f9}"
        "header{margin-bottom:24px;border-bottom:1px solid #1e293b;padding-bottom:14px}"
        "h1{margin:0 0 6px;font-size:24px}h2{margin:24px 0 12px;font-size:18px;color:#cbd5e1}"
        ".meta{color:#94a3b8;font-size:14px}"
        ".grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(360px,1fr));gap:18px}"
        ".card,.sheet{background:#11192e;border:1px solid #24324f;border-radius:16px;padding:14px}"
        ".cap{font-size:13px;color:#94a3b8;margin-bottom:8px}"
        "video,img{width:100%%;height:auto;border-radius:10px;display:block;background:#020617}"
        ".alpha-box{margin-top:12px;padding:10px;border-radius:10px;"
        "background:repeating-conic-gradient(#cbd5e1 0%% 25%%,#94a3b8 0%% 50%%) 50%%/20px 20px}"
        ".alpha-box .cap{color:#0f172a;font-weight:600}"
        ".alpha-box video{background:transparent}"
        ".stage-sim{position:relative;overflow:hidden;min-height:240px;border-radius:12px;padding:28px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;text-align:center}"
        ".sim-blob{position:absolute;width:220px;height:220px;border-radius:56%% 44%% 48%% 52%% / 46%% 54%% 46%% 54%%;opacity:0.18;filter:blur(24px)}"
        ".sim-logo,.sim-rule,.sim-name,.sim-tag{position:relative;z-index:1}"
        ".sim-logo img{max-width:160px;max-height:110px;width:auto;height:auto;background:transparent}"
        ".sim-rule{width:104px;height:5px;border-radius:999px}"
        ".sim-name{font-size:24px;font-weight:700}.sim-tag{font-size:14px}"
        "</style></head><body>"
        "<header><h1>%s — Liquid Morph Logo Reveal Preview</h1>"
        '<div class="meta">Style: %s · Duration: %.2fs · Mode: %s · Silent (0 audio tracks)</div></header>'
        "%s</body></html>"
        % (
            _esc(brief["language"]),
            _esc(brief["brand_name"]),
            _esc(brief["brand_name"]),
            _esc(style["id"]),
            brief["duration_sec"],
            _esc(mode),
            "".join(cards),
        )
    )
    out_path.write_text(doc, encoding="utf-8")
    return out_path
