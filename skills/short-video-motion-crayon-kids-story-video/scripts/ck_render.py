"""Crayon Kids Story Video renderer: headless Chrome/Edge + wax-crayon SVG + 30 fps MP4.

Pipeline:
1. Render settled Crayon Kids storybook spreads in headless Chrome/Edge with sk_layout.FIT_JS
   plus assets/crayon-art.js (multi-pass wax-crayon borders, colored-pencil washes, wavy crayon
   underlines, and multi-canvas layout/keepout/CJK-orphan audit).
2. In full MP4 mode, render unframed base layers, full crayon-framed layers, shared lossless
   32-bit RGBA crayon character/prop sprites, and warm storybook caption overlays via dual-backdrop
   (white + black) extraction. Composite 30 fps scenes with storybook page-turn slides, progressive
   crayon border reveals, spring bounce-in props, and playful 5 fps boiling-line micro-wobble,
   piped directly into sk_ffmpeg.Encoder (H.264 BT.709 yuv420p, +faststart, silent by default).
3. Cache per-scene MP4 clips under project/scenes/<aspect>/ keyed by scene fingerprint so
   --scene N re-renders only the targeted scene while reusing unchanged scene clips.
4. Build offline interactive preview.html using assets/player.html and rendered keyframes.
"""

from __future__ import annotations

import base64
import html
import io
import json
import math
import random
import shutil
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter

import ck_props
import sk_browser
import sk_ffmpeg
import sk_layout

_UNPREMUL: list[bytes] = []


def _ensure_unpremul() -> list[bytes]:
    if not _UNPREMUL:
        _UNPREMUL.append(bytes(256))
        for a in range(1, 256):
            _UNPREMUL.append(bytes(min(255, (k * 255 + a // 2) // a) for k in range(256)))
    return _UNPREMUL


def extract_rgba_from_pair(white_img: Image.Image, black_img: Image.Image) -> Image.Image:
    """Lossless 32-bit straight RGBA extraction from white-bg and black-bg renders."""
    w_rgb = white_img.convert("RGB")
    k_rgb = black_img.convert("RGB")
    diff = ImageChops.subtract(w_rgb, k_rgb)
    dr, dg, db = diff.split()
    kr, kg, kb = k_rgb.split()

    dr_b, dg_b, db_b = dr.tobytes(), dg.tobytes(), db.tobytes()
    kr_b, kg_b, kb_b = kr.tobytes(), kg.tobytes(), kb.tobytes()
    lut = _ensure_unpremul()

    n = len(dr_b)
    out = bytearray(n * 4)
    for i in range(n):
        inv_a = (dr_b[i] + dg_b[i] + db_b[i] + 1) // 3
        a = 255 - inv_a
        if a <= 1:
            continue
        row = lut[a]
        o = i * 4
        out[o] = row[kr_b[i]]
        out[o + 1] = row[kg_b[i]]
        out[o + 2] = row[kb_b[i]]
        out[o + 3] = a
    return Image.frombytes("RGBA", w_rgb.size, bytes(out))


def _hex_rgb(h: str) -> tuple[int, int, int]:
    v = h.lstrip("#")
    return int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16)


def measure_accent_share(image_path: Path, accent_hex: str) -> float:
    """Fraction of frame pixels close to the accent color (sampled at 320px width)."""
    im = Image.open(image_path).convert("RGB")
    w = 320
    h = max(1, round(im.height * w / im.width))
    small = im.resize((w, h), Image.Resampling.BILINEAR)
    raw = small.tobytes()
    ar, ag, ab = _hex_rgb(accent_hex)
    hits = 0
    total = w * h
    for i in range(0, len(raw), 3):
        if abs(raw[i] - ar) + abs(raw[i + 1] - ag) + abs(raw[i + 2] - ab) < 105:
            hits += 1
    return round(hits / max(1, total), 4)


def _ease_out_cubic(p: float) -> float:
    p = max(0.0, min(1.0, p))
    return 1.0 - (1.0 - p) ** 3


def _ease_out_back(p: float, overshoot: float = 1.45) -> float:
    p = max(0.0, min(1.0, p))
    c3 = overshoot + 1.0
    return 1.0 + c3 * ((p - 1.0) ** 3) + overshoot * ((p - 1.0) ** 2)


def _accent_heading(heading: str, accent_word: str) -> str:
    """Highlight one keyword in bright crayon accent without altering exact wording."""
    esc_h = html.escape(heading)
    if not accent_word:
        return esc_h
    esc_w = html.escape(accent_word)
    idx = esc_h.lower().find(esc_w.lower())
    if idx < 0:
        return esc_h
    matched = esc_h[idx : idx + len(esc_w)]
    return f'{esc_h[:idx]}<span class="ck-accent-word">{matched}</span>{esc_h[idx + len(esc_w):]}'


def _image_data_uri(path_str: str) -> str:
    p = Path(path_str)
    mime = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".svg": "image/svg+xml",
    }.get(p.suffix.lower(), "image/png")
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _png_b64(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _build_paper_defs(pal: dict, palette_name: str) -> str:
    """Build deterministic cold-press drawing-paper tooth, warm mottle, and wax-crayon SVG filter."""
    rng = random.Random(25901)
    # 1. Cold-press drawing paper tooth tile (128x128 RGBA)
    fw = 128
    fine_bytes = bytearray(fw * fw * 4)
    for i in range(fw * fw):
        v = rng.random()
        o = i * 4
        if v > 0.74:
            fine_bytes[o], fine_bytes[o + 1], fine_bytes[o + 2], fine_bytes[o + 3] = 95, 82, 62, int((v - 0.74) * 52)
        elif v < 0.16:
            fine_bytes[o], fine_bytes[o + 1], fine_bytes[o + 2], fine_bytes[o + 3] = 255, 255, 255, int((0.16 - v) * 85)
    tooth_uri = _png_b64(Image.frombytes("RGBA", (fw, fw), bytes(fine_bytes)))

    # 2. Gentle warm sketchbook mottle (256x256 RGBA)
    mr, mg, mb = _hex_rgb(pal["mottle"])
    mw = 64
    mbuf = bytearray(mw * mw * 4)
    for i in range(mw * mw):
        o = i * 4
        mbuf[o], mbuf[o + 1], mbuf[o + 2], mbuf[o + 3] = mr, mg, mb, rng.randint(4, 34)
    mottle_im = Image.frombytes("RGBA", (mw, mw), bytes(mbuf)).resize((256, 256), Image.Resampling.BICUBIC)
    mottle_im = mottle_im.filter(ImageFilter.GaussianBlur(radius=7))
    mottle_uri = _png_b64(mottle_im)

    grid_pat = ""
    if palette_name == "sky-notebook":
        grid_pat = (
            f'<pattern id="ck-pat-grid" width="38" height="38" patternUnits="userSpaceOnUse">'
            f'<circle cx="19" cy="19" r="1.6" fill="{pal["rule"]}" opacity="0.55"/></pattern>'
        )

    return f"""
    <svg width="0" height="0" style="position:absolute;pointer-events:none" aria-hidden="true">
      <defs>
        <pattern id="ck-pat-tooth" width="{fw}" height="{fw}" patternUnits="userSpaceOnUse">
          <image href="{tooth_uri}" width="{fw}" height="{fw}"/>
        </pattern>
        <pattern id="ck-pat-mottle" width="256" height="256" patternUnits="userSpaceOnUse">
          <image href="{mottle_uri}" width="256" height="256"/>
        </pattern>
        {grid_pat}
        <filter id="ck-wax-rough" x="-5%" y="-5%" width="110%" height="110%">
          <feTurbulence type="fractalNoise" baseFrequency="0.065" numOctaves="2" seed="7" result="noise"/>
          <feDisplacementMap in="SourceGraphic" in2="noise" scale="2.8" xChannelSelector="R" yChannelSelector="G"/>
        </filter>
      </defs>
    </svg>
    """


def _prop_slots(layout: str, aspect: str, count: int) -> list[tuple[int, int, int, float]]:
    """Deterministic (cx, cy, size, tilt_deg) slots inside each layout's dedicated visual zone."""
    if aspect == "16x9":
        table = {
            "story_cover": [(1470, 425, 280, -4.0), (1650, 612, 186, 6.0), (1305, 616, 170, -5.0)],
            "picture_page": [(430, 448, 285, -3.5), (648, 608, 186, 6.5), (275, 608, 168, -6.0)],
            "wonder_fact": [(1510, 455, 290, 4.5), (1685, 685, 192, -6.5), (1335, 690, 168, 5.0)],
            "two_sides": [(770, 742, 152, -5.0), (1685, 742, 152, 5.0)],
            "three_steps": [(480, 725, 146, -4.5), (1565, 725, 146, 5.0), (1025, 725, 146, 3.0)],
            "story_end": [(1595, 410, 250, -4.5), (1670, 670, 192, 5.5)],
        }
    else:
        table = {
            "story_cover": [(500, 1000, 230, -4.0), (690, 1098, 170, 6.5), (305, 1102, 156, -5.5)],
            "picture_page": [(495, 530, 232, -3.5), (690, 642, 168, 6.5), (300, 646, 154, -5.5)],
            "wonder_fact": [(355, 1110, 225, -4.5), (685, 1115, 184, 5.5)],
            "two_sides": [(780, 770, 130, -4.5), (780, 1250, 130, 4.5)],
            "three_steps": [(295, 1375, 122, -4.5), (740, 1375, 122, 5.0), (518, 1375, 122, 2.5)],
            "story_end": [(765, 465, 185, 5.5), (265, 470, 165, -4.5)],
        }
    slots = table.get(layout) or table["picture_page"]
    return slots[: max(1, min(count, len(slots)))]


def _base_css(plan: dict, tokens: dict, aspect: str, font_css: str) -> str:
    pal = plan["palette"]
    sp = tokens["aspects"][aspect]
    w, h = sp["width"], sp["height"]
    safe_t, safe_r, safe_b, safe_l = sp["safe"]
    is_port = aspect == "9x16"

    return (
        font_css
        + "\n"
        + sk_layout.CJK_CSS
        + f"""
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:{w}px;height:{h}px;overflow:hidden;background:{pal['paper']};color:{pal['ink']};
  font-family:"body","cjk-body",sans-serif;font-synthesis:none;-webkit-font-smoothing:antialiased;
  text-rendering:geometricPrecision}}
.ck-canvas{{position:relative;width:{w}px;height:{h}px;overflow:hidden;background:{pal['paper']};color:{pal['ink']};
  --ck-paper:{pal['paper']};--ck-card:{pal['card']};--ck-cream:{pal['cream']};--ck-ink:{pal['ink']};
  --ck-muted:{pal['muted']};--ck-accent:{pal['accent']};--ck-accent-fill:{pal['accent_fill']};
  --ck-on-accent:{pal['on_accent']};--ck-red:{pal['crayon_red_fill']};--ck-red-ink:{pal['crayon_red']};
  --ck-yellow:{pal['crayon_yellow']};--ck-yellow-ink:{pal['crayon_yellow_ink']};
  --ck-blue:{pal['crayon_blue_fill']};--ck-blue-ink:{pal['crayon_blue']};
  --ck-green:{pal['crayon_green_fill']};--ck-green-ink:{pal['crayon_green']};
  --ck-orange:{pal['crayon_orange_fill']};--ck-orange-ink:{pal['crayon_orange']};
  --ck-tint_red:{pal['tint_red']};--ck-tint_yellow:{pal['tint_yellow']};
  --ck-tint_blue:{pal['tint_blue']};--ck-tint_green:{pal['tint_green']};
  --ck-rule:{pal['rule']}}}
.ck-paper-tex{{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:0}}
.ck-ribbon{{position:absolute;top:14px;left:0;z-index:1;pointer-events:none}}
.ck-crayons-corner{{position:absolute;right:18px;bottom:14px;z-index:1;pointer-events:none;opacity:0.92}}
.ck-safe{{position:absolute;top:{safe_t}px;right:{safe_r}px;bottom:{safe_b}px;left:{safe_l}px;z-index:2;
  display:flex;flex-direction:column;gap:{'20px' if not is_port else '18px'}}}
.ck-topbar{{display:flex;align-items:center;justify-content:space-between;gap:16px;min-height:50px}}
.ck-card{{position:relative;flex:0 0 auto;transform:rotate(var(--rot,0deg))}}
.ck-card > svg.ck-card-svg{{position:absolute;left:-16px;top:-16px;width:calc(100% + 32px);height:calc(100% + 32px);
  overflow:visible;z-index:0;filter:drop-shadow(0 6px 10px rgba(34,42,58,0.10))}}
.ck-card > .ck-in{{position:relative;z-index:1}}
.ck-wavy-rule{{width:100%;height:16px;margin:8px 0 10px}}
.ck-anim.hidden{{opacity:0}}
.ck-display{{font-family:"display","cjk-display",sans-serif;font-weight:700;line-height:1.28;letter-spacing:-0.01em;padding:3px 4px;overflow:hidden}}
:lang(zh) .ck-display, :lang(ja) .ck-display, :lang(ko) .ck-display{{font-weight:700;line-height:1.30;letter-spacing:0}}
.ck-figure{{font-family:"figure","cjk-display",sans-serif;font-weight:800;line-height:1.06;letter-spacing:0}}
.ck-body{{font-family:"body","cjk-body",sans-serif;font-weight:400;line-height:1.48;padding:2px 2px;overflow:hidden}}
:lang(zh) .ck-body, :lang(ja) .ck-body, :lang(ko) .ck-body{{line-height:1.54}}
.ck-label{{font-family:"body","cjk-body",sans-serif;font-weight:700;letter-spacing:0.05em;text-transform:uppercase;line-height:1.2}}
:lang(zh) .ck-label, :lang(ja) .ck-label, :lang(ko) .ck-label{{letter-spacing:0.03em}}
.ck-hand{{font-family:"hand","cjk-body",cursive;font-weight:400;line-height:1.18}}
.ck-accent-word{{color:{pal['accent']}}}
.ck-pill-series{{display:inline-flex;align-items:center;gap:10px;padding:8px 20px;border-radius:999px;
  background:{pal['crayon_blue_fill']};color:#FFFFFF;border:3px solid {pal['ink']};
  box-shadow:0 3px 0 rgba(34,42,58,0.18)}}
.ck-pill-page{{display:inline-flex;align-items:center;padding:8px 18px;border-radius:999px;
  background:{pal['crayon_yellow']};color:{pal['ink']};border:3px solid {pal['ink']};
  box-shadow:0 3px 0 rgba(34,42,58,0.18)}}
.ck-src-tag{{display:inline-flex;align-items:center;padding:4px 12px;border-radius:12px;
  border:2.5px solid {pal['crayon_blue']};background:{pal['tint_blue']};
  font-family:"body","cjk-body",sans-serif;font-size:19px;font-weight:700;color:{pal['crayon_blue']}}}
.ck-stamp{{position:absolute;top:16px;right:18px;z-index:20;padding:6px 14px;border-radius:12px;
  border:3.5px dashed {pal['accent']};color:{pal['accent']};background:rgba(255,253,247,0.95);
  font-family:"body","cjk-body",sans-serif;font-size:19px;font-weight:700;letter-spacing:0.06em;transform:rotate(-5deg)}}
.ck-note-row{{display:inline-flex;align-items:center;gap:10px;color:{pal['crayon_red']};
  font-size:{'33px' if not is_port else '29px'}}}
.ck-pic-stage{{position:relative;width:100%;height:100%;border-radius:18px;background:{pal['card']};
  border:2.5px dashed {pal['rule']};overflow:hidden;display:flex;align-items:center;justify-content:center}}
.ck-pic-stage img{{width:100%;height:100%;object-fit:cover}}
.ck-prop-layer{{position:absolute;inset:0;pointer-events:none;z-index:16}}
.ck-prop-item{{position:absolute;transform-origin:center center}}
.ck-chip-row{{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-top:14px}}
.ck-chip{{padding:6px 15px;border-radius:999px;border:2.5px solid {pal['ink']};font-size:21px;font-weight:700}}
"""
    )


def _scene_body_html(
    plan: dict,
    scene: dict,
    tokens: dict,
    aspect: str,
    *,
    show_overlays: bool = True,
    embed_props: bool = True,
    audit_flag: bool = False,
) -> str:
    pal = plan["palette"]
    sp = tokens["aspects"][aspect]
    safe_str = " ".join(str(x) for x in sp["safe"])
    is_port = aspect == "9x16"
    rng = random.Random(plan["seed"] * 137 + scene["index"] * 53)
    tilt = round(rng.uniform(-1.1, 1.1), 2)
    base_seed = abs(plan["seed"] * 1013 + scene["index"] * 79) + 17

    anim_cls = "ck-anim" if show_overlays else "ck-anim hidden"
    frame_flag = "1" if show_overlays else "0"
    heading_html = _accent_heading(scene["heading"], scene["accent_word"])
    total_scenes = len(plan["scenes"])
    page_badge = f"{scene['index']:02d} / {total_scenes:02d}"
    needs_stamp = '<div class="ck-stamp">TO CONFIRM</div>' if scene.get("needs_source") else ""
    src_chips = " ".join(f'<span class="ck-src-tag">[{html.escape(sid)}]</span>' for sid in scene["source_ids"])
    note_txt = html.escape(scene["margin_note"]) if scene["margin_note"] else ""
    note_block = (
        f'<div class="ck-note-row ck-hand {anim_cls}" data-t="margin-note">'
        f'{ck_props.crayon_star_svg(pal["crayon_yellow"], 28)}<span>{note_txt}</span></div>'
        if note_txt
        else ""
    )

    layout = scene["layout"]
    stage_html = ""

    if layout == "story_cover":
        sub_txt = html.escape(scene["subtitle"] or scene["body"] or plan["series"])
        h_sz = "64px" if not is_port else "50px"
        stage_html = f"""
        <div style="flex:1;display:flex;flex-direction:{'row' if not is_port else 'column'};align-items:center;
          justify-content:{'space-between' if not is_port else 'center'};gap:{'38px' if not is_port else '32px'}">
          <div class="ck-card" data-crayon="blue" data-fill="card" data-wash="1" data-show-frame="{frame_flag}"
            data-seed="{base_seed + 1}" style="--rot:{tilt * 0.45:.2f}deg;width:{'58%' if not is_port else '100%'}">
            <div class="ck-in" style="padding:{'38px 42px 36px' if not is_port else '30px 26px 28px'}">
              {needs_stamp}
              <div class="ck-label" data-t="dateline" style="font-size:{'20px' if not is_port else '18px'};color:{pal['crayon_blue']};margin-bottom:8px">
                {html.escape(plan['dateline'])} &middot; {html.escape(scene['kicker'])}
              </div>
              <h1 class="ck-display sk-text sk-title" data-t="heading" data-fit data-min="{'38' if not is_port else '32'}" data-lines="3"
                style="font-size:{h_sz};max-height:{'275px' if not is_port else '225px'}">{heading_html}</h1>
              <div class="ck-wavy-rule {anim_cls}" data-crayon="red" data-seed="{base_seed + 101}"></div>
              <p class="ck-body sk-text" data-t="subtitle" data-fit data-min="23" data-lines="3"
                style="margin-top:10px;font-size:{'30px' if not is_port else '26px'};color:{pal['muted']};max-height:142px">{sub_txt}</p>
              <div style="margin-top:20px;display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap">
                {note_block}
                <div style="display:flex;gap:8px">{src_chips}</div>
              </div>
            </div>
          </div>
          <div class="ck-card" data-crayon="red" data-fill="tint_yellow" data-show-frame="{frame_flag}"
            data-seed="{base_seed + 2}" style="--rot:{-tilt * 0.65 + 1.2:.2f}deg;width:{'38%' if not is_port else '86%'};height:{'500px' if not is_port else '430px'}">
            <div class="ck-in" style="height:100%;padding:22px 22px 58px 22px">
              <div class="ck-pic-stage">
                {f'<img src="{_image_data_uri(scene["image"])}" alt="">' if scene.get("image") else ''}
              </div>
              <div class="ck-label" data-t="plate-cap" style="position:absolute;left:22px;right:22px;bottom:16px;text-align:center;font-size:19px;color:{pal['crayon_red']}">
                {html.escape(plan['series'])}
              </div>
            </div>
          </div>
        </div>
        """

    elif layout == "picture_page":
        body_txt = html.escape(scene["body"] or scene["narration"])
        h_sz = "50px" if not is_port else "42px"
        b_sz = "30px" if not is_port else "26px"
        stage_html = f"""
        <div style="flex:1;display:flex;flex-direction:{'row' if not is_port else 'column'};align-items:center;
          justify-content:center;gap:{'38px' if not is_port else '30px'}">
          <div class="ck-card" data-crayon="green" data-fill="tint_blue" data-show-frame="{frame_flag}"
            data-seed="{base_seed + 3}" style="--rot:{tilt * 0.55 - 1.1:.2f}deg;width:{'43%' if not is_port else '86%'};height:{'515px' if not is_port else '420px'}">
            <div class="ck-in" style="height:100%;padding:22px 22px 56px 22px">
              <div class="ck-pic-stage">
                {f'<img src="{_image_data_uri(scene["image"])}" alt="">' if scene.get("image") else ''}
              </div>
              <div class="ck-label" data-t="plate-cap" style="position:absolute;left:22px;right:22px;bottom:15px;text-align:center;font-size:19px;color:{pal['crayon_green']}">
                {html.escape(scene['subtitle'] or scene['kicker'])}
              </div>
            </div>
          </div>
          <div class="ck-card" data-crayon="orange" data-fill="card" data-wash="1" data-show-frame="{frame_flag}"
            data-seed="{base_seed + 4}" style="--rot:{-tilt * 0.35:.2f}deg;flex:{'1' if not is_port else '0 1 auto'};width:{'53%' if not is_port else '100%'}">
            <div class="ck-in" style="padding:{'36px 38px 32px' if not is_port else '28px 24px 26px'}">
              {needs_stamp}
              <div class="ck-label" data-t="kicker" style="font-size:18px;color:{pal['crayon_orange']};margin-bottom:6px">
                {html.escape(scene['kicker'])}
              </div>
              <h2 class="ck-display sk-text sk-title" data-t="heading" data-fit data-min="30" data-lines="2"
                style="font-size:{h_sz};max-height:152px">{heading_html}</h2>
              <div class="ck-wavy-rule {anim_cls}" data-crayon="yellow" data-seed="{base_seed + 102}"></div>
              <p class="ck-body sk-text" data-t="body" data-fit data-min="22" data-lines="5"
                style="margin-top:8px;font-size:{b_sz};max-height:{'255px' if not is_port else '235px'}">{body_txt}</p>
              <div style="margin-top:18px;display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap">
                <div style="display:flex;align-items:center;gap:10px">
                  <span class="{anim_cls}">{ck_props.crayon_arrow_svg(pal['crayon_blue'])}</span>
                  {note_block}
                </div>
                <div style="display:flex;gap:8px">{src_chips}</div>
              </div>
            </div>
          </div>
        </div>
        """

    elif layout == "wonder_fact":
        stat_val = html.escape(scene["stat_value"] or "WONDER")
        stat_unit = html.escape(scene["stat_unit"] or "")
        stat_lbl = html.escape(scene["stat_label"] or scene["subtitle"] or "")
        body_txt = html.escape(scene["body"] or scene["narration"])
        h_sz = "50px" if not is_port else "42px"
        chips_html = ""
        if scene.get("chips"):
            c_items = []
            chip_styles = (
                (pal["crayon_red_fill"], "#FFFFFF"),
                (pal["crayon_blue_fill"], "#FFFFFF"),
                (pal["crayon_green_fill"], "#FFFFFF"),
            )
            for ci, ch in enumerate(scene["chips"][:3]):
                bg, fg = chip_styles[ci % 3]
                c_items.append(
                    f'<span class="ck-chip ck-label" data-t="chip-{ci+1}" '
                    f'style="background:{bg};color:{fg};transform:rotate({(-1.8,1.5,-1.2)[ci]}deg)">{html.escape(ch)}</span>'
                )
            chips_html = f'<div class="ck-chip-row">{"".join(c_items)}</div>'

        unit_span = (
            f'<span class="ck-body" style="font-size:28px;font-weight:700;margin-left:8px;color:{pal["ink"]}">{stat_unit}</span>'
            if stat_unit
            else ""
        )
        stage_html = f"""
        <div style="flex:1;display:flex;flex-direction:{'row' if not is_port else 'column'};align-items:center;
          justify-content:center;gap:{'36px' if not is_port else '24px'}">
          <div class="ck-card" data-crayon="blue" data-fill="card" data-wash="1" data-show-frame="{frame_flag}"
            data-seed="{base_seed + 5}" style="--rot:{tilt * 0.4:.2f}deg;width:{'62%' if not is_port else '100%'}">
            <div class="ck-in" style="padding:{'36px 40px 32px' if not is_port else '28px 24px 26px'}">
              {needs_stamp}
              <div class="ck-label" data-t="kicker" style="font-size:18px;color:{pal['crayon_blue']};margin-bottom:6px">
                {html.escape(scene['kicker'])}
              </div>
              <h2 class="ck-display sk-text sk-title" data-t="heading" data-fit data-min="28" data-lines="2"
                style="font-size:{h_sz};max-height:146px">{heading_html}</h2>
              <div style="margin-top:16px;display:flex;align-items:center;gap:22px;flex-wrap:wrap">
                <div style="position:relative;display:inline-flex;align-items:baseline;justify-content:center;
                  padding:24px 52px;min-width:255px;border-radius:22px;background:{pal['tint_yellow']}">
                  <span class="{anim_cls}" style="position:absolute;inset:2px 6px;pointer-events:none">
                    {ck_props.crayon_loop_svg(pal['accent'], 300, 128)}
                  </span>
                  <span class="ck-figure" data-t="stat-val" style="font-size:{'74px' if not is_port else '62px'};
                    color:{pal['accent']};position:relative;z-index:2">{stat_val}</span>
                  {unit_span}
                </div>
                <p class="ck-body sk-text" data-t="stat-label" data-fit data-min="22" data-lines="2"
                  style="flex:1;min-width:210px;font-size:{'28px' if not is_port else '25px'};font-weight:700;max-height:100px">{stat_lbl}</p>
              </div>
              {chips_html}
              <p class="ck-body sk-text" data-t="body" data-fit data-min="21" data-lines="4"
                style="margin-top:14px;font-size:{'28px' if not is_port else '24px'};max-height:196px">{body_txt}</p>
              <div style="margin-top:16px;display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap">
                {note_block}
                <div style="display:flex;gap:8px">{src_chips}</div>
              </div>
            </div>
          </div>
          <div style="flex:1;min-height:{'320px' if not is_port else '250px'}"></div>
        </div>
        """

    elif layout == "two_sides":
        l_title = html.escape(scene["left_title"] or "Before")
        r_title = html.escape(scene["right_title"] or "After")
        l_pts = scene["left_points"] or [scene["body"] or "First side"]
        r_pts = scene["right_points"] or [scene["takeaway"] or scene["narration"]]
        win_l = scene["winner_side"] == "left"
        mid_badge = html.escape(scene.get("mid_badge") or "VS")
        h_sz = "48px" if not is_port else "40px"

        def _pts_html(items: list, bullet_col: str) -> str:
            return "".join(
                f'<li style="margin-top:12px;list-style:none;display:flex;gap:10px;align-items:flex-start">'
                f'<span style="color:{bullet_col};font-weight:800">&bull;</span>'
                f'<span>{html.escape(str(x))}</span></li>'
                for x in items[:3]
            )

        stage_html = f"""
        <div style="display:flex;flex-direction:column;justify-content:center;gap:20px;flex:1">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:16px">
            <div class="ck-card" data-crayon="blue" data-fill="card" data-show-frame="{frame_flag}"
              data-seed="{base_seed + 6}" style="--rot:-0.5deg;max-width:82%">
              <div class="ck-in" style="padding:14px 28px">
                <h2 class="ck-display sk-text sk-title" data-t="heading" data-fit data-min="28" data-lines="2"
                  style="font-size:{h_sz};max-height:126px">{heading_html}</h2>
              </div>
            </div>
            <div style="display:flex;gap:8px">{src_chips}</div>
          </div>
          <div style="display:flex;flex-direction:{'row' if not is_port else 'column'};gap:{'26px' if not is_port else '20px'};align-items:stretch">
            <div class="ck-card" data-crayon="{'green' if win_l else 'blue'}" data-fill="{'tint_yellow' if win_l else 'tint_blue'}"
              data-show-frame="{frame_flag}" data-seed="{base_seed + 7}"
              style="--rot:-0.8deg;flex:1;min-height:{'470px' if not is_port else '345px'}">
              <div class="ck-in" style="padding:{'30px 32px 110px' if not is_port else '24px 24px 24px'}">
                {needs_stamp if win_l else ''}
                <h3 class="ck-display sk-text" data-t="left-title" data-fit data-min="24" data-lines="2"
                  style="font-size:{'35px' if not is_port else '30px'};color:{pal['crayon_green'] if win_l else pal['crayon_blue']};max-height:96px">{l_title}</h3>
                <ul class="ck-body sk-text" data-t="left-body" style="margin-top:10px;font-size:{'26px' if not is_port else '24px'}">
                  {_pts_html(l_pts, pal['crayon_green'] if win_l else pal['crayon_blue'])}
                </ul>
                {f'<div style="margin-top:14px">{note_block}</div>' if win_l else ''}
              </div>
            </div>
            <div style="display:flex;align-items:center;justify-content:center;flex:0 0 auto">
              <div class="ck-figure" style="width:78px;height:78px;border-radius:999px;background:{pal['crayon_yellow']};
                color:{pal['ink']};border:4px solid {pal['ink']};display:flex;align-items:center;justify-content:center;
                font-size:26px;transform:rotate(-5deg);box-shadow:0 4px 0 rgba(34,42,58,0.20)">{mid_badge}</div>
            </div>
            <div class="ck-card" data-crayon="{'blue' if win_l else 'green'}" data-fill="{'tint_blue' if win_l else 'tint_green'}"
              data-show-frame="{frame_flag}" data-seed="{base_seed + 8}"
              style="--rot:0.8deg;flex:1;min-height:{'470px' if not is_port else '345px'}">
              <div class="ck-in" style="padding:{'30px 32px 110px' if not is_port else '24px 24px 24px'}">
                {needs_stamp if not win_l else ''}
                <h3 class="ck-display sk-text" data-t="right-title" data-fit data-min="24" data-lines="2"
                  style="font-size:{'35px' if not is_port else '30px'};color:{pal['crayon_blue'] if win_l else pal['crayon_green']};max-height:96px">{r_title}</h3>
                <ul class="ck-body sk-text" data-t="right-body" style="margin-top:10px;font-size:{'26px' if not is_port else '24px'}">
                  {_pts_html(r_pts, pal['crayon_blue'] if win_l else pal['crayon_green'])}
                </ul>
                {f'<div style="margin-top:14px">{note_block}</div>' if not win_l else ''}
              </div>
            </div>
          </div>
        </div>
        """

    elif layout == "three_steps":
        steps = scene["steps"] or [scene["body"] or scene["narration"]]
        h_sz = "48px" if not is_port else "40px"
        crayons = ("red", "blue", "green")
        fills = ("tint_red", "tint_blue", "tint_green")
        badge_bgs = (pal["crayon_red_fill"], pal["crayon_blue_fill"], pal["crayon_green_fill"])
        cards_html = []
        for si, st in enumerate(steps[:3], 1):
            st_title = st.get("title", f"Step {si}") if isinstance(st, dict) else f"Step {si}"
            st_text = st.get("text", "") if isinstance(st, dict) else str(st)
            st_tilt = (-0.9, 0.7, -0.8)[si - 1]
            cards_html.append(
                f'<div class="ck-card" data-crayon="{crayons[si - 1]}" data-fill="{fills[si - 1]}" '
                f'data-show-frame="{frame_flag}" data-seed="{base_seed + 10 + si}" '
                f'style="--rot:{st_tilt}deg;flex:1;min-height:{"440px" if not is_port else "220px"}">'
                f'<div class="ck-in" style="padding:{"28px 26px 96px" if not is_port else "22px 22px"};display:flex;flex-direction:column;gap:12px">'
                f'<div style="display:flex;align-items:center;gap:12px">'
                f'<span class="ck-figure" style="width:52px;height:52px;border-radius:999px;background:{badge_bgs[si - 1]};'
                f'color:#FFFFFF;border:3px solid {pal["ink"]};display:inline-flex;align-items:center;justify-content:center;'
                f'font-size:26px;flex:0 0 auto">0{si}</span>'
                f'<h3 class="ck-display sk-text" data-t="step-t-{si}" data-fit data-min="22" data-lines="2" '
                f'style="flex:1;font-size:{"30px" if not is_port else "26px"};max-height:92px">{html.escape(str(st_title))}</h3></div>'
                f'<p class="ck-body sk-text" data-t="step-b-{si}" data-fit data-min="20" data-lines="4" '
                f'style="font-size:{"25px" if not is_port else "23px"};max-height:175px">{html.escape(str(st_text))}</p>'
                f'</div></div>'
            )
        stage_html = f"""
        <div style="display:flex;flex-direction:column;justify-content:center;gap:20px;flex:1">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:16px">
            <div class="ck-card" data-crayon="orange" data-fill="card" data-show-frame="{frame_flag}"
              data-seed="{base_seed + 9}" style="--rot:-0.4deg;max-width:72%">
              <div class="ck-in" style="padding:14px 28px">
                <h2 class="ck-display sk-text sk-title" data-t="heading" data-fit data-min="28" data-lines="2"
                  style="font-size:{h_sz};max-height:126px">{heading_html}</h2>
              </div>
            </div>
            <div style="display:flex;align-items:center;gap:12px">{note_block}{src_chips}</div>
          </div>
          {needs_stamp}
          <div style="display:flex;flex-direction:{'row' if not is_port else 'column'};gap:{'24px' if not is_port else '20px'};align-items:stretch">
            {''.join(cards_html)}
          </div>
        </div>
        """

    else:  # story_end
        takeaway = html.escape(scene["takeaway"] or scene["narration"])
        h_sz = "48px" if not is_port else "42px"
        src_rows = []
        for s in plan["sources"][:4]:
            ay = " ".join(p for p in (s["author"], f"({s['year']})" if s["year"] else "") if p)
            line = f"{s['title']} — {ay} · {s['reference']}" if ay else f"{s['title']} · {s['reference']}"
            src_rows.append(
                f'<li style="list-style:none;display:flex;gap:12px;align-items:flex-start;margin-top:10px">'
                f'<span class="ck-src-tag" style="flex:0 0 auto;font-size:18px">[{html.escape(s["id"])}]</span>'
                f'<span style="font-size:{"23px" if not is_port else "21px"};line-height:1.38">{html.escape(line)}</span></li>'
            )
        if not src_rows:
            src_rows.append(
                f'<li style="list-style:none;font-size:23px;color:{pal["muted"]}">Original storybook tale — no external statistics cited.</li>'
            )
        stage_html = f"""
        <div style="flex:1;display:flex;flex-direction:column;gap:22px;justify-content:center">
          <div class="ck-card" data-crayon="green" data-fill="tint_yellow" data-wash="1" data-show-frame="{frame_flag}"
            data-seed="{base_seed + 15}" style="--rot:-0.6deg;width:{'74%' if not is_port else '100%'}">
            <div class="ck-in" style="padding:{'28px 36px' if not is_port else '24px 24px'}">
              <h2 class="ck-display sk-text sk-title" data-t="heading" data-fit data-min="28" data-lines="2"
                style="font-size:{h_sz};max-height:126px">{heading_html}</h2>
              <div class="ck-wavy-rule {anim_cls}" data-crayon="green" data-seed="{base_seed + 105}"></div>
              <p class="ck-body sk-text" data-t="takeaway" data-fit data-min="22" data-lines="2"
                style="margin-top:8px;font-size:{'29px' if not is_port else '25px'};font-weight:700;color:{pal['crayon_green']};max-height:104px">{takeaway}</p>
            </div>
          </div>
          <div class="ck-card" data-crayon="blue" data-fill="card" data-show-frame="{frame_flag}"
            data-seed="{base_seed + 16}" style="--rot:0.5deg;width:{'74%' if not is_port else '100%'}">
            <div class="ck-in" style="padding:{'24px 32px 26px' if not is_port else '20px 22px'}">
              <div class="ck-label" style="font-size:19px;color:{pal['crayon_blue']}">
                STORY SOURCES &amp; LEARNING REFERENCES
              </div>
              <ul class="ck-body sk-text" data-t="sources-list" style="margin-top:6px">
                {''.join(src_rows)}
              </ul>
              <div style="margin-top:12px">{note_block}</div>
            </div>
          </div>
        </div>
        """

    props_html = ""
    if embed_props and not scene.get("image"):
        slots = _prop_slots(layout, aspect, len(scene["props"]))
        items = []
        for pname, (cx, cy, size, deg) in zip(scene["props"], slots):
            svg = ck_props.prop_svg(pname, pal)
            left, top = cx - size // 2, cy - size // 2
            items.append(
                f'<div class="ck-prop-item" style="left:{left}px;top:{top}px;width:{size}px;height:{size}px;'
                f'transform:rotate({deg}deg);filter:drop-shadow(0 6px 8px rgba(34,42,58,0.16))">{svg}</div>'
            )
        props_html = f'<div class="ck-prop-layer">{"".join(items)}</div>'

    grid_rect = (
        f'<rect width="{sp["width"]}" height="{sp["height"]}" fill="url(#ck-pat-grid)"/>'
        if plan["palette_name"] == "sky-notebook"
        else ""
    )

    return f"""
    <div class="ck-canvas" data-canvas data-scene="{scene['index']}" data-audit="{'1' if audit_flag else '0'}" data-safe="{safe_str}">
      <svg class="ck-paper-tex" viewBox="0 0 {sp['width']} {sp['height']}" preserveAspectRatio="none" aria-hidden="true">
        <rect width="{sp['width']}" height="{sp['height']}" fill="{pal['paper']}"/>
        <rect width="{sp['width']}" height="{sp['height']}" fill="url(#ck-pat-mottle)"/>
        <rect width="{sp['width']}" height="{sp['height']}" fill="url(#ck-pat-tooth)" opacity="0.65"/>
        {grid_rect}
      </svg>
      {ck_props.rainbow_ribbon_svg(pal, sp['width'])}
      <div class="ck-crayons-corner">{ck_props.corner_crayons_svg(pal)}</div>
      <div class="ck-safe">
        <div class="ck-topbar">
          <div class="ck-pill-series ck-label" data-t="series" style="font-size:{'20px' if not is_port else '18px'}">
            {html.escape(plan['series'])}
          </div>
          <div class="ck-pill-page ck-figure" data-t="page-num" style="font-size:{'22px' if not is_port else '20px'}">
            {page_badge}
          </div>
        </div>
        {stage_html}
      </div>
      {props_html}
    </div>
    """


def _render_props_sheet(
    browser: sk_browser.Browser,
    work_dir: Path,
    plan: dict,
    prop_names: list[str],
    tile: int = 300,
) -> dict[str, Image.Image]:
    """Render all unique crayon sticker props once on white + black sheets -> lossless RGBA."""
    unique = sorted(set(prop_names))
    if not unique:
        return {}
    cols = min(6, len(unique))
    rows = math.ceil(len(unique) / cols)
    w, h = cols * tile, rows * tile
    pal = plan["palette"]
    cells = []
    for idx, pname in enumerate(unique):
        r, c = divmod(idx, cols)
        svg = ck_props.prop_svg(pname, pal)
        cells.append(
            f'<div style="position:absolute;left:{c*tile+20}px;top:{r*tile+20}px;'
            f'width:{tile-40}px;height:{tile-40}px;filter:drop-shadow(0 6px 8px rgba(34,42,58,0.16))">{svg}</div>'
        )
    inner = "".join(cells)
    images = {}
    for bg_name, bg_hex in (("white", "#FFFFFF"), ("black", "#000000")):
        css = f"*{{box-sizing:border-box;margin:0;padding:0}}html,body{{width:{w}px;height:{h}px;background:{bg_hex};overflow:hidden}}"
        page = work_dir / f"props-{bg_name}.html"
        page.write_text(sk_browser.page_html(inner, css=css, lang="en"), encoding="utf-8")
        out_png = work_dir / f"props-{bg_name}.png"
        browser.screenshot(page, out_png, w, h)
        images[bg_name] = Image.open(out_png)
    sheet_rgba = extract_rgba_from_pair(images["white"], images["black"])
    result: dict[str, Image.Image] = {}
    for idx, pname in enumerate(unique):
        r, c = divmod(idx, cols)
        result[pname] = sheet_rgba.crop((c * tile, r * tile, (c + 1) * tile, (r + 1) * tile))
    return result


def _render_captions_sheet(
    browser: sk_browser.Browser,
    work_dir: Path,
    plan: dict,
    cues: list[dict],
    aspect: str,
    font_plan,
    font_specs: list,
) -> dict[int, Image.Image]:
    """Render warm cream storybook caption pills on white + black sheets -> lossless RGBA."""
    if not cues:
        return {}
    is_port = aspect == "9x16"
    pill_w = 1480 if not is_port else 920
    row_h = 136 if not is_port else 156
    font_px = 34 if not is_port else 31
    total_h = row_h * len(cues)
    pal = plan["palette"]

    rows_html = []
    for i, cue in enumerate(cues):
        txt = html.escape(cue["text"]).replace("\n", "<br>")
        rows_html.append(
            f'<div style="position:absolute;left:0;top:{i*row_h}px;width:{pill_w}px;height:{row_h}px;'
            f'display:flex;align-items:center;justify-content:center">'
            f'<div class="sk-text" style="display:inline-block;max-width:{pill_w-40}px;padding:12px 28px;'
            f'border-radius:20px;background:rgba(255,253,247,0.96);color:{pal["ink"]};'
            f'border:3.5px solid {pal["ink"]};border-left:10px solid {pal["accent_fill"]};'
            f'font-family:\'body\',\'cjk-body\',sans-serif;font-weight:700;font-size:{font_px}px;'
            f'line-height:1.34;text-align:center;box-shadow:0 5px 14px rgba(34,42,58,0.22)">{txt}</div></div>'
        )
    inner = "".join(rows_html)
    images = {}
    for bg_name, bg_hex in (("white", "#FFFFFF"), ("black", "#000000")):
        css = (
            font_plan.css()
            + "\n"
            + sk_layout.CJK_CSS
            + f"*{{box-sizing:border-box;margin:0;padding:0}}html,body{{width:{pill_w}px;height:{total_h}px;"
            f"background:{bg_hex};overflow:hidden}}"
        )
        page = work_dir / f"caps-{aspect}-{bg_name}.html"
        page.write_text(
            sk_browser.page_html(inner, css=css, lang=plan["lang"], fonts=font_specs), encoding="utf-8"
        )
        out_png = work_dir / f"caps-{aspect}-{bg_name}.png"
        browser.screenshot(page, out_png, pill_w, total_h)
        images[bg_name] = Image.open(out_png)
    sheet_rgba = extract_rgba_from_pair(images["white"], images["black"])
    return {cue["index"]: sheet_rgba.crop((0, i * row_h, pill_w, (i + 1) * row_h)) for i, cue in enumerate(cues)}


def _paste_prop(
    canvas: Image.Image,
    prop_rgba: Image.Image,
    cx: int,
    cy: int,
    target_size: int,
    scale: float,
    deg: float,
    alpha_mul: float,
) -> None:
    if scale <= 0.04 or alpha_mul <= 0.02:
        return
    px_size = max(8, int(round(target_size * scale)))
    im = prop_rgba.resize((px_size, px_size), Image.Resampling.BILINEAR)
    if abs(deg) > 0.15:
        im = im.rotate(-deg, resample=Image.Resampling.BICUBIC, expand=True)
    if alpha_mul < 0.99:
        r, g, b, a = im.split()
        a = a.point(lambda v: int(v * alpha_mul))
        im = Image.merge("RGBA", (r, g, b, a))
    x = int(round(cx - im.width / 2))
    y = int(round(cy - im.height / 2))
    canvas.paste(im, (x, y), im)


def _encode_scene_mp4(
    ff: sk_ffmpeg.FFmpeg,
    out_mp4: Path,
    base_img: Image.Image,
    full_img: Image.Image,
    prev_full: Image.Image | None,
    scene: dict,
    cues: list[dict],
    prop_sprites: dict[str, Image.Image],
    cap_sprites: dict[int, Image.Image],
    tokens: dict,
    aspect: str,
) -> None:
    """Composite 30 fps Crayon Kids motion: page-turn slide, wax-crayon draw reveal, 5 fps boiling wobble."""
    sp = tokens["aspects"][aspect]
    w, h = sp["width"], sp["height"]
    fps = int(tokens["limits"]["fps"])
    motion = tokens["motion"]
    dur = scene["duration"]
    n_frames = max(1, int(round(dur * fps)))

    base_rgb = base_img.convert("RGB")
    full_rgb = full_img.convert("RGB")
    prev_rgb = prev_full.convert("RGB") if prev_full is not None else None
    slots = [] if scene.get("image") else _prop_slots(scene["layout"], aspect, len(scene["props"]))
    scene_cues = [c for c in cues if c["scene_index"] == scene["index"]]

    cap_y = h - sp["caption_bottom"] - (136 if aspect == "16x9" else 156)
    turn_s = motion["page_turn_s"]
    draw_start = turn_s * 0.72
    draw_dur = motion["crayon_draw_s"]
    prop_base_start = turn_s + 0.14
    prop_stagger = 0.22
    prop_dur = motion["prop_bounce_s"]
    boil_fps = max(4, int(motion["boil_fps"]))

    with ff.encoder(out_mp4, w, h, fps, crf=20, preset="fast") as enc:
        for fi in range(n_frames):
            lt = fi / fps
            gt = scene["start"] + lt

            # 1. Clean paper base -> progressive left-to-right wax-crayon border & doodle reveal
            if lt < draw_start:
                spread = base_rgb.copy()
            elif lt < draw_start + draw_dur:
                dp = _ease_out_cubic((lt - draw_start) / draw_dur)
                cut_x = max(1, min(w, int(round(w * dp))))
                spread = base_rgb.copy()
                spread.paste(full_rgb.crop((0, 0, cut_x, h)), (0, 0))
            else:
                spread = full_rgb.copy()

            # 2. Gentle storybook page-turn slide from right on scene entry
            if prev_rgb is not None and lt < turn_s:
                tp = _ease_out_cubic(lt / turn_s)
                frame = prev_rgb.copy()
                x_off = int(round((1.0 - tp) * w))
                if x_off < w:
                    frame.paste(spread, (x_off, 0))
            else:
                frame = spread

            # 3. Playful crayon character/prop bounce-in + 5 fps hand-drawn boiling-line micro-wobble
            b_step = int(lt * boil_fps)
            for pi, (pname, (cx, cy, size, deg)) in enumerate(zip(scene["props"], slots)):
                sprite = prop_sprites.get(pname)
                if sprite is None:
                    continue
                t0 = prop_base_start + pi * prop_stagger
                if lt < t0:
                    continue
                if lt < t0 + prop_dur:
                    pp = (lt - t0) / prop_dur
                    sc = 0.24 + 0.76 * _ease_out_back(pp, 1.45)
                    rot = deg + (1.0 - _ease_out_cubic(pp)) * (-12.0 if pi % 2 == 0 else 12.0)
                    alp = min(1.0, pp / 0.28)
                    dx, dy = 0, 0
                else:
                    sc = 1.0
                    h1 = math.sin((b_step + 1) * 2.09 + pi * 2.9 + scene["index"])
                    h2 = math.cos((b_step + 1) * 1.67 - pi * 2.3 + scene["index"])
                    dx = int(round(1.8 * h1))
                    dy = int(round(2.4 * h2))
                    rot = deg + 1.2 * h1
                    alp = 1.0
                _paste_prop(frame, sprite, cx + dx, cy + dy, size, sc, rot, alp)

            # 4. Timed warm-cream storybook caption pill overlay
            for cue in scene_cues:
                if cue["start"] <= gt <= cue["end"]:
                    cap_im = cap_sprites.get(cue["index"])
                    if cap_im is not None:
                        fade_in = min(1.0, (gt - cue["start"]) / motion["caption_fade_s"])
                        fade_out = min(1.0, (cue["end"] - gt) / motion["caption_fade_s"])
                        alp = max(0.0, min(fade_in, fade_out))
                        cx_left = (w - cap_im.width) // 2
                        if alp < 0.99:
                            r, g, b, a = cap_im.split()
                            a = a.point(lambda v: int(v * alp))
                            cap_use = Image.merge("RGBA", (r, g, b, a))
                        else:
                            cap_use = cap_im
                        frame.paste(cap_use, (cx_left, cap_y), cap_use)
                    break

            enc.write(frame.tobytes())


def write_preview_html(
    skill_root: Path,
    out_dir: Path,
    plan: dict,
    tokens: dict,
    aspects: list[str],
    captions_by_aspect: dict[str, dict[str, list[dict]]],
) -> Path:
    """Write offline interactive preview.html using relative paths to rendered keyframes."""
    tpl = (skill_root / "assets" / "player.html").read_text(encoding="utf-8")
    data: dict = {
        "title": plan["title"],
        "series": plan["series"],
        "palette": plan["palette_name"],
        "lang": plan["lang"],
        "total": plan["total_duration"],
        "scenes": [
            {"index": sc["index"], "id": sc["id"], "heading": sc["heading"], "start": sc["start"], "end": sc["end"]}
            for sc in plan["scenes"]
        ],
        "aspects": {},
    }
    for asp in aspects:
        sp = tokens["aspects"][asp]
        frames = [f"keyframes/{asp}/scene-{sc['index']:02d}.png" for sc in plan["scenes"]]
        caps = captions_by_aspect.get(asp, {}).get(plan["lang"], [])
        data["aspects"][asp] = {"w": sp["width"], "h": sp["height"], "frames": frames, "captions": caps}

    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    out_html = (
        tpl.replace("__CK_LANG__", html.escape(plan["lang"]))
        .replace("__CK_TITLE__", html.escape(plan["title"]))
        .replace("__CK_DATA__", payload)
    )
    target = out_dir / "preview.html"
    target.write_text(out_html, encoding="utf-8")
    return target


def _render_scene_strip(
    browser: sk_browser.Browser,
    skill_root: Path,
    work_dir: Path,
    plan: dict,
    scenes: list[dict],
    tokens: dict,
    aspect: str,
    css: str,
    font_specs: list,
    tag: str,
    *,
    show_overlays: bool,
    embed_props: bool,
    run_audit: bool = False,
) -> tuple[dict[int, Image.Image], dict[int, dict]]:
    """Render scenes in vertical strips to minimize headless browser launches."""
    sp = tokens["aspects"][aspect]
    w, h = sp["width"], sp["height"]
    crayon_js = (skill_root / "assets" / "crayon-art.js").read_text(encoding="utf-8")
    defs_svg = _build_paper_defs(plan["palette"], plan["palette_name"])
    out_imgs: dict[int, Image.Image] = {}
    out_audits: dict[int, dict] = {}
    chunk_size = 8 if aspect == "16x9" else 6

    for ci in range(0, len(scenes), chunk_size):
        chunk = scenes[ci : ci + chunk_size]
        strip_h = h * len(chunk)
        bodies = [defs_svg] + [
            _scene_body_html(
                plan, sc, tokens, aspect, show_overlays=show_overlays, embed_props=embed_props, audit_flag=run_audit
            )
            for sc in chunk
        ]
        strip_css = css + f"\nhtml,body{{width:{w}px;height:{strip_h}px;overflow:hidden}}"
        scripts = sk_layout.FIT_JS + sk_layout.HELPERS_JS + crayon_js
        page = work_dir / f"{aspect}-{tag}-chunk{ci}.html"
        page.write_text(
            sk_browser.page_html(
                "".join(bodies), css=strip_css, lang=plan["lang"], fonts=font_specs, scripts=scripts
            ),
            encoding="utf-8",
        )
        png_path = work_dir / f"{aspect}-{tag}-chunk{ci}.png"
        browser.screenshot(page, png_path, w, strip_h)
        strip_im = Image.open(png_path).convert("RGB")
        for offset, sc in enumerate(chunk):
            out_imgs[sc["index"]] = strip_im.crop((0, offset * h, w, (offset + 1) * h))

        if run_audit:
            rep = browser.report(page, w, strip_h)
            ready = bool(rep.get("ready"))
            steps = rep.get("steps") or {}
            fit_bad = [
                f"Text {f.get('id')} does not fit even at {f.get('to')}px; shorten it."
                for f in (steps.get("fit") or [])
                if not f.get("fits")
            ]
            per = steps.get("multiAudit") or []
            per_map = {str(p.get("scene")): p.get("issues", []) for p in per}
            for sc in chunk:
                sc_issues = []
                if not ready:
                    sc_issues.append("Page was not ready: fonts did not load")
                for item in per_map.get(str(sc["index"]), []):
                    other = f" and {item['other']}" if item.get("other") else ""
                    sc_issues.append(f"{item.get('kind')}: {item.get('id')}{other}")
                out_audits[sc["index"]] = {
                    "aspect": aspect,
                    "scene": sc["index"],
                    "id": sc["id"],
                    "ready": ready,
                    "issues": sc_issues + (fit_bad if len(chunk) == 1 else []),
                }
            if fit_bad and len(chunk) > 1:
                out_audits[chunk[0]["index"]]["issues"].extend(fit_bad)
    return out_imgs, out_audits


def render_story(
    *,
    skill_root: Path,
    plan: dict,
    tokens: dict,
    out_dir: Path,
    aspects: list[str],
    captions_by_aspect: dict[str, dict[str, list[dict]]],
    browser_path: str,
    ffmpeg_path: str | None,
    font_plan,
    plan_only: bool = False,
    scene_only: int | None = None,
    cache_source_dir: Path | None = None,
    excerpt_start: float | None = None,
    excerpt_seconds: float | None = None,
) -> dict:
    """Execute complete Crayon Kids rendering, audit, caching, MP4 encoding, and HTML preview."""
    work_dir = out_dir / ".render-work"
    work_dir.mkdir(parents=True, exist_ok=True)
    browser = sk_browser.Browser(browser_path, work_dir=str(work_dir), timeout=90.0, parallel=1)
    ff = sk_ffmpeg.FFmpeg(ffmpeg_path) if (ffmpeg_path and not plan_only) else None

    sample_text = "Aa 123 蜡笔童趣 絵本物語 크레용동화"
    font_specs = sk_browser.font_specs(font_plan, sample_text)

    audit_results: list[dict] = []
    accent_shares: dict[str, float] = {}
    reused_scenes: dict[str, list[int]] = {a: [] for a in aspects}
    rendered_scenes: dict[str, list[int]] = {a: [] for a in aspects}
    mp4_info: dict[str, dict] = {}
    excerpt_info: dict[str, dict] = {}

    all_props = [p for sc in plan["scenes"] for p in sc["props"] if not sc.get("image")]
    prop_sprites = _render_props_sheet(browser, work_dir, plan, all_props) if ff else {}

    try:
        for asp in aspects:
            kf_dir = out_dir / "keyframes" / asp
            kf_dir.mkdir(parents=True, exist_ok=True)
            scene_cache_dir = out_dir / "project" / "scenes" / asp
            scene_cache_dir.mkdir(parents=True, exist_ok=True)
            css = _base_css(plan, tokens, asp, font_plan.css())

            prior_fps: dict[int, str] = {}
            prior_scene_dir: Path | None = None
            if cache_source_dir and (cache_source_dir / "project" / "project.json").is_file():
                try:
                    prev_proj = json.loads((cache_source_dir / "project" / "project.json").read_text(encoding="utf-8"))
                    for psc in prev_proj.get("scenes") or []:
                        prior_fps[int(psc["index"])] = str(psc.get("fingerprint") or "")
                    cand_dir = cache_source_dir / "project" / "scenes" / asp
                    if cand_dir.is_dir():
                        prior_scene_dir = cand_dir
                except (OSError, ValueError, KeyError):
                    prior_fps = {}

            cap_cues = captions_by_aspect[asp][plan["lang"]]
            cap_sprites = (
                _render_captions_sheet(browser, work_dir, plan, cap_cues, asp, font_plan, font_specs) if ff else {}
            )

            kf_imgs, kf_audits = _render_scene_strip(
                browser, skill_root, work_dir, plan, plan["scenes"], tokens, asp, css, font_specs,
                "kf", show_overlays=True, embed_props=True, run_audit=True,
            )

            max_share = 0.0
            for sc in plan["scenes"]:
                idx = sc["index"]
                kf_png = kf_dir / f"scene-{idx:02d}.png"
                kf_imgs[idx].save(kf_png, "PNG")
                audit_results.append(kf_audits[idx])
                share = measure_accent_share(kf_png, plan["palette"]["accent"])
                max_share = max(max_share, share)
                if idx == 1:
                    shutil.copy2(kf_png, out_dir / f"cover-{asp}.png")

            part_mp4s: list[Path] = []
            if ff:
                to_encode: list[dict] = []
                reused_set: set[int] = set()
                for sc in plan["scenes"]:
                    idx = sc["index"]
                    can_reuse = (
                        prior_scene_dir is not None
                        and (prior_scene_dir / f"scene-{idx:02d}.mp4").is_file()
                        and prior_fps.get(idx) == sc["fingerprint"]
                        and (scene_only is None or idx != scene_only)
                    )
                    if can_reuse:
                        reused_set.add(idx)
                    else:
                        to_encode.append(sc)

                base_imgs: dict[int, Image.Image] = {}
                full_imgs: dict[int, Image.Image] = {}
                if to_encode:
                    base_imgs, _ = _render_scene_strip(
                        browser, skill_root, work_dir, plan, to_encode, tokens, asp, css, font_specs,
                        "base", show_overlays=False, embed_props=False, run_audit=False,
                    )
                    full_imgs, _ = _render_scene_strip(
                        browser, skill_root, work_dir, plan, to_encode, tokens, asp, css, font_specs,
                        "full", show_overlays=True, embed_props=False, run_audit=False,
                    )

                for sc in plan["scenes"]:
                    idx = sc["index"]
                    part_mp4 = scene_cache_dir / f"scene-{idx:02d}.mp4"
                    if idx in reused_set:
                        assert prior_scene_dir is not None
                        shutil.copy2(prior_scene_dir / f"scene-{idx:02d}.mp4", part_mp4)
                        reused_scenes[asp].append(idx)
                    else:
                        prev_full = (
                            full_imgs.get(idx - 1)
                            if (idx - 1) in full_imgs
                            else (kf_imgs.get(idx - 1) if idx > 1 else None)
                        )
                        _encode_scene_mp4(
                            ff, part_mp4, base_imgs[idx], full_imgs[idx], prev_full,
                            sc, cap_cues, prop_sprites, cap_sprites, tokens, asp,
                        )
                        rendered_scenes[asp].append(idx)
                    part_mp4s.append(part_mp4)

            accent_shares[asp] = max_share

            if ff and part_mp4s:
                raw_story = out_dir / f"story-{asp}.mp4"
                ff.concat(part_mp4s, raw_story)
                if plan["audio"]:
                    muxed = work_dir / f"story-{asp}-audio.mp4"
                    ff.add_audio(raw_story, plan["audio"], muxed)
                    shutil.move(str(muxed), str(raw_story))
                info = ff.probe(raw_story)
                info["bytes"] = raw_story.stat().st_size
                mp4_info[asp] = info

                if excerpt_seconds and excerpt_seconds > 0:
                    ex_out = out_dir / f"excerpt-{asp}.mp4"
                    ex_start = max(0.0, float(excerpt_start or 0.0))
                    ex_dur = min(20.0, float(excerpt_seconds))
                    trimmed = work_dir / f"trim-{asp}.mp4"
                    ff.run(
                        [
                            "-ss", f"{ex_start:.3f}",
                            "-i", str(raw_story),
                            "-t", f"{ex_dur:.3f}",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "22",
                            "-pix_fmt", "yuv420p",
                            "-colorspace", "bt709", "-color_primaries", "bt709",
                            "-color_trc", "bt709", "-color_range", "tv",
                            "-movflags", "+faststart",
                            str(trimmed),
                        ],
                        job="excerpt",
                    )
                    ex_meta = ff.preview(trimmed, ex_out, max_seconds=ex_dur, max_bytes=4 * 1024 * 1024)
                    ex_probe = ff.probe(ex_out)
                    ex_meta["width"] = ex_probe["width"]
                    ex_meta["height"] = ex_probe["height"]
                    ex_meta["has_audio"] = ex_probe["has_audio"]
                    excerpt_info[asp] = ex_meta

        preview_path = write_preview_html(skill_root, out_dir, plan, tokens, aspects, captions_by_aspect)
        all_issues = [item for item in audit_results if item["issues"]]
        report = {
            "title": plan["title"],
            "series": plan["series"],
            "dateline": plan["dateline"],
            "lang": plan["lang"],
            "palette": plan["palette_name"],
            "seed": plan["seed"],
            "plan_only": plan_only,
            "aspects": aspects,
            "total_duration": plan["total_duration"],
            "scene_count": len(plan["scenes"]),
            "accent_calibration": plan["accent_report"],
            "accent_max_share": accent_shares,
            "accent_limit": tokens["limits"]["max_accent_share"],
            "verified_facts_count": len(plan["verified_facts"]),
            "needs_source": plan["needs_source"],
            "warnings": plan["warnings"],
            "reused_scenes": reused_scenes,
            "rendered_scenes": rendered_scenes,
            "layout_audit": {
                "checked_pages": len(audit_results),
                "pages_with_issues": len(all_issues),
                "details": audit_results,
            },
            "mp4": mp4_info,
            "excerpts": excerpt_info,
            "preview_html": preview_path.name,
            "font_notes": font_plan.notes,
            "browser_runs": len(browser.log),
            "ffmpeg_runs": len(ff.log) if ff else 0,
        }
        (out_dir / "render-report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return report
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)
