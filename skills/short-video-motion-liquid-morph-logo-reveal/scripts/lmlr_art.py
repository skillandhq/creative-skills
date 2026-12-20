"""Headless browser dual-matte RGBA renderer for SVG logos, rounded Liquid Morph lockups, and organic fluid stages."""

from __future__ import annotations

import html as html_lib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image

import lmlr_styles as styles
import sk_browser
import sk_fonts
import sk_layout


@dataclass
class Slot:
    slot_id: str
    width: int
    height: int
    body_html: str
    safe: tuple[int, int, int, int] = (0, 0, 0, 0)


def _esc(text: str) -> str:
    return html_lib.escape(text, quote=True)


def extract_rgba_dual_matte(black_im: Image.Image, white_im: Image.Image) -> Image.Image:
    """Lossless RGBA extraction from identical graphics rendered on #000000 and #FFFFFF mattes."""
    b_rgb = black_im.convert("RGB")
    w_rgb = white_im.convert("RGB")
    bw, bh = b_rgb.size
    b_bytes = b_rgb.tobytes()
    w_bytes = w_rgb.tobytes()
    out = bytearray(bw * bh * 4)
    j = 0
    for i in range(0, len(b_bytes), 3):
        br, bg, bb = b_bytes[i], b_bytes[i + 1], b_bytes[i + 2]
        wr, wg, wb = w_bytes[i], w_bytes[i + 1], w_bytes[i + 2]
        a = 255 - ((wr - br) + (wg - bg) + (wb - bb)) // 3
        if a <= 1:
            out[j] = out[j + 1] = out[j + 2] = out[j + 3] = 0
        elif a >= 254:
            out[j] = br
            out[j + 1] = bg
            out[j + 2] = bb
            out[j + 3] = 255
        else:
            out[j] = min(255, (br * 255) // a)
            out[j + 1] = min(255, (bg * 255) // a)
            out[j + 2] = min(255, (bb * 255) // a)
            out[j + 3] = a
        j += 4
    return Image.frombytes("RGBA", (bw, bh), bytes(out))


def rasterize_logo(
    logo_info: dict[str, Any],
    browser: sk_browser.Browser | None,
    work_dir: Path,
    tag: str,
) -> tuple[Image.Image, dict[str, Any]]:
    """Return a clean RGBA image of the logo plus exact source-vs-raster aspect metadata."""
    if logo_info["kind"] == "raster":
        rgba = logo_info["rgba_image"].convert("RGBA")
        w, h = rgba.size
        src_ar = logo_info["aspect_ratio"]
        ren_ar = w / h
        ar_err = abs(ren_ar - src_ar) / max(src_ar, 1e-6)
        bbox = rgba.getchannel("A").point(lambda v: 255 if v >= 16 else 0).getbbox()
        return rgba, {
            "kind": "raster",
            "source_size": [logo_info["src_w"], logo_info["src_h"]],
            "raster_size": [w, h],
            "source_aspect": round(src_ar, 6),
            "raster_aspect": round(ren_ar, 6),
            "aspect_error": round(ar_err, 6),
            "bbox": list(bbox) if bbox else None,
            "bbox_clipped": False,
        }

    if browser is None:
        raise RuntimeError("Headless Chrome or Edge is required to rasterize SVG logos.")

    norm_w = int(logo_info["norm_w"])
    norm_h = int(logo_info["norm_h"])
    pad = max(24, int(round(max(norm_w, norm_h) * 0.06)))
    cell_w = norm_w + pad * 2
    cell_h = norm_h + pad * 2

    body = (
        '<div class="logo-stage" style="width:%dpx;height:%dpx;padding:%dpx">'
        '<img src="%s" style="width:%dpx;height:%dpx;display:block;object-fit:contain" alt="">'
        "</div>" % (cell_w, cell_h, pad, logo_info["data_uri"], norm_w, norm_h)
    )
    css = (
        "*{box-sizing:border-box;margin:0;padding:0}"
        "html,body{background:var(--matte,#000000);overflow:hidden}"
        ".logo-stage{display:flex;align-items:center;justify-content:center;background:var(--matte,#000000)}"
    )

    work_dir.mkdir(parents=True, exist_ok=True)
    p_hb = work_dir / ("logo_%s_black.html" % tag)
    p_pb = work_dir / ("logo_%s_black.png" % tag)
    p_hw = work_dir / ("logo_%s_white.html" % tag)
    p_pw = work_dir / ("logo_%s_white.png" % tag)

    p_hb.write_text(
        sk_browser.page_html(body, css=css + "\n:root{--matte:#000000}", title="logo-b-" + tag),
        encoding="utf-8",
    )
    browser.screenshot(p_hb, p_pb, cell_w, cell_h)

    p_hw.write_text(
        sk_browser.page_html(body, css=css + "\n:root{--matte:#FFFFFF}", title="logo-w-" + tag),
        encoding="utf-8",
    )
    browser.screenshot(p_hw, p_pw, cell_w, cell_h)

    with Image.open(p_pb) as imb, Image.open(p_pw) as imw:
        full_rgba = extract_rgba_dual_matte(imb, imw)

    alpha = full_rgba.getchannel("A")
    bbox = alpha.point(lambda v: 255 if v >= 16 else 0).getbbox()
    clipped = False
    if bbox:
        clipped = bbox[0] <= 1 or bbox[1] <= 1 or bbox[2] >= cell_w - 1 or bbox[3] >= cell_h - 1

    vp_crop = full_rgba.crop((pad, pad, pad + norm_w, pad + norm_h))
    src_ar = logo_info["aspect_ratio"]
    ren_ar = vp_crop.size[0] / vp_crop.size[1]
    ar_err = abs(ren_ar - src_ar) / max(src_ar, 1e-6)
    return vp_crop, {
        "kind": "svg",
        "source_size": [logo_info["src_w"], logo_info["src_h"]],
        "raster_size": [vp_crop.size[0], vp_crop.size[1]],
        "source_aspect": round(src_ar, 6),
        "raster_aspect": round(ren_ar, 6),
        "aspect_error": round(ar_err, 6),
        "bbox": list(bbox) if bbox else None,
        "bbox_clipped": bool(clipped),
    }


def compute_logo_placement(
    logo_size: tuple[int, int],
    logo_kind: str,
    src_size: tuple[float, float],
    canvas_key: str,
    logo_has_name: bool,
    has_text: bool,
) -> dict[str, Any]:
    """Compute exact uniform-scaled target size and center placement inside safe bounds."""
    cfg = styles.CANVASES[canvas_key]
    cw, ch = int(cfg["width"]), int(cfg["height"])
    box_w_frac, box_h_frac = cfg["logo_box_wide"] if logo_has_name else cfg["logo_box_emblem"]
    max_w = cw * box_w_frac
    max_h = ch * box_h_frac

    lw, lh = logo_size
    scale = min(max_w / lw, max_h / lh)
    if logo_kind == "raster" and max(src_size) < 512:
        scale = min(scale, 1.35 * (max(src_size) / max(lw, lh)))

    target_w = max(32, int(round(lw * scale)))
    target_h = max(32, int(round(lh * scale)))
    src_ar = lw / lh
    ren_ar = target_w / target_h
    ar_err = abs(ren_ar - src_ar) / max(src_ar, 1e-6)
    if ar_err > 0.004 and target_h > 32:
        alt_h = max(32, int(round(target_w / src_ar)))
        if abs((target_w / alt_h) - src_ar) / src_ar < ar_err:
            target_h = alt_h
            ren_ar = target_w / target_h
            ar_err = abs(ren_ar - src_ar) / max(src_ar, 1e-6)

    clear_space = max(16, int(round(max(target_w, target_h) * 0.08)))
    cy_frac = cfg["center_y_with_text"] if has_text else cfg["center_y_logo_only"]
    center_x = cw // 2
    safe_t, safe_r, safe_b, safe_l = cfg["safe"]
    safe_cx = (safe_l + (cw - safe_r)) // 2
    if canvas_key == "9x16":
        center_x = int(round(0.65 * (cw // 2) + 0.35 * safe_cx))
    center_y = int(round(ch * cy_frac))

    x0 = center_x - target_w // 2
    y0 = center_y - target_h // 2
    inside_safe = (
        x0 >= safe_l
        and y0 >= safe_t
        and (x0 + target_w) <= (cw - safe_r)
        and (y0 + target_h) <= (ch - safe_b)
    )

    return {
        "canvas": canvas_key,
        "canvas_size": [cw, ch],
        "target_size": [target_w, target_h],
        "origin": [x0, y0],
        "center": [center_x, center_y],
        "clear_space_px": clear_space,
        "uniform_scale": round(scale, 5),
        "source_aspect": round(src_ar, 6),
        "rendered_aspect": round(ren_ar, 6),
        "aspect_error": round(ar_err, 6),
        "aspect_preserved": bool(ar_err <= 0.005),
        "inside_safe_area": bool(inside_safe),
    }


def render_liquid_stage(
    browser: sk_browser.Browser,
    palette: dict[str, Any],
    canvas_key: str,
    theme_name: str,
    seed: int,
    out_png: Path,
    work_dir: Path,
) -> Path:
    """Render an organic Liquid Morph stage backdrop with layered soft rounded color-block washes."""
    cfg = styles.CANVASES[canvas_key]
    w, h = int(cfg["width"]), int(cfg["height"])
    angle = 134 + ((seed % 9) - 4) * 5
    p_rgb = styles.hex_to_rgb(palette["accent"])
    s_rgb = styles.hex_to_rgb(palette["accent_secondary"])
    glow_a = float(palette.get("ambient_glow_alpha", 0.22))
    shift_x = ((seed * 17) % 15) - 7
    shift_y = ((seed * 23) % 13) - 6

    # Soft translucent organic CSS liquid pools anchored off-axis so center lockup stays ultra clean
    ring_col = "rgba(224,242,254,0.065)" if theme_name == "dark" else "rgba(36,84,179,0.075)"
    css = (
        "*{box-sizing:border-box;margin:0;padding:0}"
        "html,body{width:%dpx;height:%dpx;overflow:hidden;position:relative;"
        "background:linear-gradient(%ddeg,%s 0%%,%s 100%%)}"
        ".pool-a{position:absolute;left:%d%%;top:%d%%;width:62%%;height:66%%;"
        "border-radius:58%% 42%% 48%% 52%% / 46%% 54%% 46%% 54%%;"
        "background:radial-gradient(ellipse at 42%% 45%%,rgba(%d,%d,%d,%.3f) 0%%,rgba(%d,%d,%d,0) 70%%);"
        "filter:blur(54px)}"
        ".pool-b{position:absolute;right:%d%%;bottom:%d%%;width:58%%;height:62%%;"
        "border-radius:44%% 56%% 52%% 48%% / 55%% 45%% 55%% 45%%;"
        "background:radial-gradient(ellipse at 55%% 55%%,rgba(%d,%d,%d,%.3f) 0%%,rgba(%d,%d,%d,0) 70%%);"
        "filter:blur(60px)}"
        ".pool-c{position:absolute;left:50%%;top:44%%;width:48%%;height:44%%;transform:translate(-50%%,-50%%);"
        "border-radius:52%% 48%% 56%% 44%% / 48%% 52%% 44%% 56%%;"
        "background:radial-gradient(circle,rgba(%d,%d,%d,%.3f) 0%%,rgba(%d,%d,%d,0) 68%%);"
        "filter:blur(36px)}"
        ".glass-ring{position:absolute;left:50%%;top:46%%;width:%dpx;height:%dpx;transform:translate(-50%%,-50%%);"
        "border-radius:46%% 54%% 51%% 49%% / 50%% 46%% 54%% 50%%;"
        "border:1.5px solid %s}"
        % (
            w, h, angle, palette["bg_top"], palette["bg_bottom"],
            -12 + shift_x, -14 + shift_y,
            p_rgb[0], p_rgb[1], p_rgb[2], glow_a, p_rgb[0], p_rgb[1], p_rgb[2],
            -10 - shift_x, -16 - shift_y,
            s_rgb[0], s_rgb[1], s_rgb[2], glow_a * 0.92, s_rgb[0], s_rgb[1], s_rgb[2],
            p_rgb[0], p_rgb[1], p_rgb[2], glow_a * 0.55, s_rgb[0], s_rgb[1], s_rgb[2],
            int(min(w, h) * 0.84), int(min(w, h) * 0.78), ring_col,
        )
    )
    inner = '<div class="pool-a"></div><div class="pool-b"></div><div class="pool-c"></div><div class="glass-ring"></div>'
    html_text = sk_browser.page_html(inner, css=css, title="liquid-stage-%s-%s" % (canvas_key, theme_name))
    p_html = work_dir / ("stage_%s_%s.html" % (canvas_key, theme_name))
    p_html.write_text(html_text, encoding="utf-8")
    browser.screenshot(p_html, out_png, w, h)
    return out_png


def render_lockup_sprites(
    browser: sk_browser.Browser,
    font_plan: sk_fonts.FontPlan,
    style: dict[str, Any],
    palette: dict[str, Any],
    brief: dict[str, Any],
    canvas_key: str,
    theme_name: str,
    placement: dict[str, Any],
    needs_plate: bool,
    work_dir: Path,
) -> tuple[dict[str, Image.Image], dict[str, Any]]:
    """Render rounded Liquid Morph typography lockups and optional organic cushion plate via dual-matte RGBA."""
    cfg = styles.CANVASES[canvas_key]
    cw = int(cfg["width"])
    safe_t, safe_r, safe_b, safe_l = cfg["safe"]
    text_max_w = cw - safe_l - safe_r
    lang = brief["language"]
    stacks = styles.font_family_stacks(lang)
    typo = style["typography"]
    slots: list[Slot] = []

    if brief["show_brand_name"] and brief["brand_name"]:
        b_lines = 2 if canvas_key == "9x16" and len(brief["brand_name"]) > 16 else 1
        bh = int(round(cfg["brand_px"] * (2.85 if b_lines == 2 else 1.85)))
        b_html = (
            '<div class="cell-wrap">'
            '<div class="lmlr-brand sk-text sk-title" data-t="brand_name" data-fit '
            'data-min="%d" data-lines="%d" style="font-size:%dpx">%s</div></div>'
            % (cfg["brand_min_px"], b_lines, cfg["brand_px"], sk_layout.protect(brief["brand_name"]))
        )
        slots.append(Slot("brand", text_max_w, bh, b_html))

    if brief["tagline"]:
        th = int(round(cfg["tagline_px"] * 3.2))
        t_html = (
            '<div class="cell-wrap">'
            '<div class="lmlr-tag sk-text" data-t="tagline" data-fit '
            'data-min="%d" data-lines="2" style="font-size:%dpx">%s</div></div>'
            % (cfg["tagline_min_px"], cfg["tagline_px"], sk_layout.protect(brief["tagline"]))
        )
        slots.append(Slot("tagline", min(text_max_w, int(cw * 0.80)), th, t_html))

    if brief["url"]:
        uh = int(round(cfg["url_px"] * 2.8))
        u_html = (
            '<div class="cell-wrap">'
            '<div class="lmlr-url sk-text" data-t="url" data-fit '
            'data-min="15" data-lines="1" style="font-size:%dpx"><span class="lmlr-url-pill">%s</span></div></div>'
            % (cfg["url_px"], _esc(brief["url"]))
        )
        slots.append(Slot("url", min(text_max_w, int(cw * 0.72)), uh, u_html))

    if needs_plate:
        tw, th_logo = placement["target_size"]
        pad_p = max(20, int(round(min(tw, th_logo) * 0.11)))
        pw = tw + pad_p * 2
        ph = th_logo + pad_p * 2
        rad = max(26, min(58, int(round(min(pw, ph) * 0.22))))
        p_html = (
            '<div class="cell-wrap">'
            '<div class="lmlr-plate" style="width:%dpx;height:%dpx;border-radius:%dpx"></div>'
            "</div>" % (pw - 24, ph - 24, rad)
        )
        slots.append(Slot("plate", pw, ph, p_html))

    if not slots:
        return {}, {"ready": True, "issues": [], "slots": []}

    sheet_w = max(s.width for s in slots) + 16
    coords: list[tuple[Slot, int, int]] = []
    cur_y = 8
    for s in slots:
        coords.append((s, 8, cur_y))
        cur_y += s.height + 12
    sheet_h = cur_y + 8

    pill_bg = "rgba(255,255,255,0.06)" if theme_name == "dark" else "rgba(36,84,179,0.05)"
    css = (
        "%s\n%s\n"
        "*{box-sizing:border-box;margin:0;padding:0}"
        "html,body{background:var(--matte,#000000);overflow:hidden}"
        ".sheet{position:relative;background:var(--matte,#000000)}"
        ".cell{position:absolute;overflow:hidden}"
        ".cell-wrap{width:100%%;height:100%%;display:flex;align-items:center;justify-content:center;text-align:center;padding:6px 12px}"
        ".lmlr-brand{width:100%%;padding:4px 16px;font-family:%s;font-weight:%d;letter-spacing:%.3fem;text-transform:%s;color:%s;line-height:1.15}"
        ".lmlr-tag{width:100%%;padding:4px 16px;font-family:%s;font-weight:%d;color:%s;line-height:1.34}"
        ".lmlr-url{width:100%%;padding:4px 16px;font-family:%s;font-weight:%d;letter-spacing:0.06em;color:%s;line-height:1.25}"
        ".lmlr-url-pill{display:inline-block;padding:7px 22px;border-radius:999px;background:%s;border:1.5px solid %s}"
        ".lmlr-plate{background:%s;border:2px solid %s;box-shadow:0 16px 38px rgba(0,0,0,0.22)}"
        % (
            font_plan.css(),
            sk_layout.CJK_CSS,
            stacks["display"],
            int(typo["brand_weight"]),
            float(typo["brand_tracking_em"]),
            typo["brand_transform"],
            palette["ink"],
            stacks["body"],
            int(typo["tagline_weight"]),
            palette["muted"],
            stacks["mono"],
            int(typo["url_weight"]),
            palette["accent"],
            pill_bg,
            palette["rule"],
            palette["plate_bg"],
            palette["plate_border"],
        )
    )

    cells_html = "".join(
        '<div class="cell" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx">%s</div>'
        % (x, y, s.width, s.height, s.body_html)
        for s, x, y in coords
    )
    body = '<div class="sheet" data-canvas data-safe="0 0 0 0" style="width:%dpx;height:%dpx">%s</div>' % (
        sheet_w,
        sheet_h,
        cells_html,
    )
    fspecs = sk_browser.font_specs(font_plan)

    work_dir.mkdir(parents=True, exist_ok=True)
    tag = "%s_%s" % (canvas_key, theme_name)
    p_hb = work_dir / ("lockup_%s_black.html" % tag)
    p_pb = work_dir / ("lockup_%s_black.png" % tag)
    p_hw = work_dir / ("lockup_%s_white.html" % tag)
    p_pw = work_dir / ("lockup_%s_white.png" % tag)

    scripts = sk_layout.FIT_JS + "\n" + sk_layout.AUDIT_JS
    html_b = sk_browser.page_html(body, css=css + "\n:root{--matte:#000000}", lang=lang, fonts=fspecs, scripts=scripts, title="lb-" + tag)
    html_w = sk_browser.page_html(body, css=css + "\n:root{--matte:#FFFFFF}", lang=lang, fonts=fspecs, scripts=scripts, title="lw-" + tag)
    p_hb.write_text(html_b, encoding="utf-8")
    p_hw.write_text(html_w, encoding="utf-8")

    dom_report = browser.report(p_hb, sheet_w, sheet_h)
    audit_issues = sk_layout.issues(dom_report)

    browser.screenshot(p_hb, p_pb, sheet_w, sheet_h)
    browser.screenshot(p_hw, p_pw, sheet_w, sheet_h)

    sprites: dict[str, Image.Image] = {}
    with Image.open(p_pb) as imb, Image.open(p_pw) as imw:
        for s, x, y in coords:
            cb = imb.crop((x, y, x + s.width, y + s.height))
            cw_im = imw.crop((x, y, x + s.width, y + s.height))
            sprites[s.slot_id] = extract_rgba_dual_matte(cb, cw_im)

    return sprites, {
        "ready": bool(dom_report.get("ready")),
        "issues": audit_issues,
        "fit": (dom_report.get("steps") or {}).get("fit", []),
        "slots": [s.slot_id for s in slots],
    }
