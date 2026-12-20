"""Local thin-shell deterministic Frosted Glass compositor & interactive preview builder (VID-227).

Mirrors exact glass easing math (`glass_glide`, `prism_rise`, `orb_drift`,
`glass_settle`, `glass_fade`) between Stage 2 zero-dependency interactive
`preview.html` (with 16:9 / 9:16 / 1:1 ratio switcher) and Stage 3 deterministic
`t = frame / fps` tight-bbox RGBA compositing -> BT.709 H.264 MP4 via sk_ffmpeg.
"""

from __future__ import annotations

import html as html_lib
import json
import math
from pathlib import Path
from typing import Any

from PIL import Image

import sk_assets
import sk_browser
import sk_ffmpeg
import sk_motion


# ---------------------------------------------------------------------------
# Deterministic Frosted Glass Easing Math (mirrors preview.html exactly)
# ---------------------------------------------------------------------------

def ease_glass(name: str, u: float) -> float:
    u = max(0.0, min(1.0, float(u)))
    if name == "glass_glide":
        # Smooth Apple-style quintic ease-out
        return 1.0 - (1.0 - u) ** 5
    if name == "prism_rise":
        # Crisp exponential settle with subtle buoyant lift
        return 1.0 if u >= 1.0 else 1.0 - (2.0 ** (-9.0 * u)) * (1.0 - 0.04 * math.sin(u * math.pi))
    if name == "orb_drift":
        # Smooth sinusoidal breathing curve
        return 0.5 - 0.5 * math.cos(math.pi * u)
    if name == "glass_settle":
        return 1.0 - (1.0 - u) ** 3
    if name == "glass_fade":
        return u * u * (3.0 - 2.0 * u)
    return sk_motion.ease(name, u)


def _merge_kf(base: dict[str, Any], kf: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for k in ("x", "y", "scale", "rotate", "opacity"):
        if k in kf and kf[k] is not None:
            out[k] = float(kf[k])
    return out


def eval_track_glass(keyframes: list[dict[str, Any]], local_t: float) -> dict[str, Any]:
    base = {"x": 0.0, "y": 0.0, "scale": 1.0, "rotate": 0.0, "opacity": 1.0}
    if not keyframes:
        return base
    ordered = sorted(keyframes, key=lambda k: float(k.get("t", 0.0)))
    if local_t <= float(ordered[0].get("t", 0.0)):
        return _merge_kf(base, ordered[0])
    if local_t >= float(ordered[-1].get("t", 0.0)):
        return _merge_kf(base, ordered[-1])

    prev_kf = ordered[0]
    next_kf = ordered[-1]
    for i in range(len(ordered) - 1):
        t0 = float(ordered[i].get("t", 0.0))
        t1 = float(ordered[i + 1].get("t", 0.0))
        if t0 <= local_t <= t1:
            prev_kf = ordered[i]
            next_kf = ordered[i + 1]
            break

    t0 = float(prev_kf.get("t", 0.0))
    t1 = float(next_kf.get("t", 0.0))
    span = max(1e-6, t1 - t0)
    u = (local_t - t0) / span
    ename = str(next_kf.get("easing") or prev_kf.get("easing") or "glass_glide")
    p = ease_glass(ename, u)
    a = _merge_kf(base, prev_kf)
    b = _merge_kf(base, next_kf)
    out = dict(base)
    for k in ("x", "y", "scale", "rotate"):
        out[k] = a[k] + (b[k] - a[k]) * p
    op_p = min(1.0, max(0.0, u * 1.8)) if b["opacity"] > a["opacity"] else max(0.0, min(1.0, p))
    out["opacity"] = max(0.0, min(1.0, a["opacity"] + (b["opacity"] - a["opacity"]) * op_p))
    return out


def eval_transition_glass(scene: dict[str, Any], local_t: float, scene_dur: float) -> float:
    opacity = 1.0
    tin = scene.get("transitionIn") or {}
    tout = scene.get("transitionOut") or {}
    in_dur = float(tin.get("duration") or 0.0)
    if in_dur > 0 and local_t < in_dur:
        opacity *= ease_glass(str(tin.get("easing") or "glass_glide"), local_t / in_dur)
    out_dur = float(tout.get("duration") or 0.0)
    rem = scene_dur - local_t
    if out_dur > 0 and rem < out_dur:
        opacity *= max(0.0, 1.0 - ease_glass(str(tout.get("easing") or "glass_fade"), 1.0 - max(0.0, rem) / out_dur))
    return max(0.0, min(1.0, opacity))


# ---------------------------------------------------------------------------
# Fast Tight-BBox RGBA Compositing Helpers
# ---------------------------------------------------------------------------

def _tight_crop(rgba: Image.Image) -> tuple[Image.Image, tuple[int, int, int, int]]:
    bbox = rgba.getbbox()
    if not bbox:
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0)), (0, 0, 1, 1)
    return rgba.crop(bbox), bbox


def _composite_cropped_layer(
    canvas: Image.Image,
    cropped: Image.Image,
    bbox: tuple[int, int, int, int],
    state: dict[str, Any],
    width: int,
    height: int,
) -> None:
    opacity = float(state.get("opacity", 1.0))
    if opacity <= 0.004:
        return
    scale = float(state.get("scale", 1.0))
    dx = float(state.get("x", 0.0))
    dy = float(state.get("y", 0.0))
    x0, y0, x1, y1 = bbox
    bw, bh = x1 - x0, y1 - y0
    if bw <= 0 or bh <= 0:
        return

    patch = cropped
    if abs(scale - 1.0) > 1e-3:
        nw = max(1, int(round(bw * scale)))
        nh = max(1, int(round(bh * scale)))
        patch = patch.resize((nw, nh), Image.Resampling.BILINEAR)
        cx = (x0 + x1) * 0.5
        cy = (y0 + y1) * 0.5
        # Scale around canvas center to match CSS transform-origin: 50% 50%
        scx = width * 0.5 + (cx - width * 0.5) * scale + dx
        scy = height * 0.5 + (cy - height * 0.5) * scale + dy
        px = int(round(scx - nw * 0.5))
        py = int(round(scy - nh * 0.5))
    else:
        px = int(round(x0 + dx))
        py = int(round(y0 + dy))

    if opacity < 0.996:
        r, g, b_ch, a_ch = patch.split()
        lut = [int(round(v * opacity)) for v in range(256)]
        a_ch = a_ch.point(lut)
        patch = Image.merge("RGBA", (r, g, b_ch, a_ch))

    # Clamp intersection against canvas bounds for safe Pillow alpha_composite
    pw, ph = patch.size
    sx0 = max(0, -px)
    sy0 = max(0, -py)
    dx0 = max(0, px)
    dy0 = max(0, py)
    cw = min(pw - sx0, width - dx0)
    ch = min(ph - sy0, height - dy0)
    if cw <= 0 or ch <= 0:
        return
    if sx0 == 0 and sy0 == 0 and cw == pw and ch == ph:
        canvas.alpha_composite(patch, dest=(dx0, dy0))
    else:
        sub = patch.crop((sx0, sy0, sx0 + cw, sy0 + ch))
        canvas.alpha_composite(sub, dest=(dx0, dy0))


def _render_plate(
    browser: sk_browser.Browser,
    html_body: str,
    full_css: str,
    width: int,
    height: int,
    work_dir: Path,
    stem: str,
    *,
    lang: str,
    font_specs: list[dict[str, Any]],
    bg_hex: str,
) -> Image.Image:
    bg_rule = f"html,body{{background:{bg_hex}!important;margin:0;padding:0;width:{width}px;height:{height}px;overflow:hidden;}}"
    page = sk_browser.page_html(
        f'<div style="position:relative;width:{width}px;height:{height}px;overflow:hidden;">{html_body}</div>',
        css=bg_rule + "\n" + full_css,
        lang=lang,
        fonts=font_specs,
    )
    html_p = work_dir / f"{stem}.html"
    png_p = work_dir / f"{stem}.png"
    html_p.write_text(page, encoding="utf-8")
    browser.screenshot(html_p, png_p, width, height)
    with Image.open(png_p) as im:
        im.load()
        return im.convert("RGBA")


def _render_cover_png(
    browser: sk_browser.Browser,
    cover_html: str,
    full_css: str,
    width: int,
    height: int,
    out_png: Path,
    work_dir: Path,
    stem: str,
    *,
    lang: str,
    font_specs: list[dict[str, Any]],
    bg_hex: str,
    asset_uris: dict[str, str],
) -> Path:
    bound_html = sk_assets.bind_asset_slots(cover_html, asset_uris, strict=True)
    bg_rule = f"html,body{{background:{bg_hex}!important;margin:0;padding:0;width:{width}px;height:{height}px;overflow:hidden;}}"
    page = sk_browser.page_html(
        f'<div style="position:relative;width:{width}px;height:{height}px;overflow:hidden;">{bound_html}</div>',
        css=bg_rule + "\n" + full_css,
        lang=lang,
        fonts=font_specs,
    )
    html_p = work_dir / f"{stem}.html"
    html_p.write_text(page, encoding="utf-8")
    out_png.parent.mkdir(parents=True, exist_ok=True)
    browser.screenshot(html_p, out_png, width, height)
    return out_png


def _mix_bgm(
    ffmpeg: sk_ffmpeg.FFmpeg,
    silent_mp4: Path,
    bgm_path: Path,
    out_mp4: Path,
    duration: float,
) -> Path:
    fade_start = max(0.0, duration - 1.5)
    args = [
        "-loglevel",
        "error",
        "-i",
        str(silent_mp4),
        "-stream_loop",
        "-1",
        "-i",
        str(bgm_path),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-af",
        f"volume=0.35,afade=t=in:st=0:d=0.6,afade=t=out:st={fade_start:.2f}:d=1.5",
        "-t",
        f"{duration:.3f}",
        "-shortest",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    ffmpeg.run(args, job="mux-bgm")
    return out_mp4


def export_launch_films(
    assembled: dict[str, Any],
    *,
    stage_dir: Path,
    keyframes_root: Path,
    work_dir: Path,
    browser: sk_browser.Browser,
    ffmpeg: sk_ffmpeg.FFmpeg | None,
    bgm_path: Path | None,
    asset_uris: dict[str, str],
    font_plan: Any,
    render_videos: bool,
    crf: int = 20,
) -> dict[str, Any]:
    """Render Cover PNGs (always) and H.264 BT.709 MP4s across all requested ratios (when render_videos=True)."""
    meta = assembled["meta"]
    lang = meta["lang"]
    shared_css = str(assembled.get("sharedCss") or "")
    font_css = font_plan.css() if font_plan is not None and hasattr(font_plan, "css") else ""
    font_specs = sk_browser.font_specs(font_plan) if font_plan is not None else []
    full_css = (font_css + "\n" + shared_css).strip()

    covers_out: dict[str, str] = {}
    videos_out: dict[str, dict[str, Any]] = {}
    keyframes_out: dict[str, list[str]] = {}

    for asp, aobj in assembled["aspects"].items():
        w, h = int(aobj["width"]), int(aobj["height"])
        tl = aobj["timeline"]
        bg_hex = str(tl.get("background") or "#DCEBFF")
        asp_work = work_dir / asp
        asp_work.mkdir(parents=True, exist_ok=True)

        # Always render crisp single-pass Cover PNG with live CSS backdrop-filter
        cover_png = stage_dir / f"cover-{asp}.png"
        _render_cover_png(
            browser,
            str(aobj["coverHtml"]),
            full_css,
            w,
            h,
            cover_png,
            asp_work,
            f"cover-{asp}",
            lang=lang,
            font_specs=font_specs,
            bg_hex=bg_hex,
            asset_uris=asset_uris,
        )
        covers_out[asp] = cover_png.name

        if not render_videos or ffmpeg is None:
            continue

        bound = sk_motion._bind_spec_assets(tl, asset_uris)
        fps = float(bound["fps"])
        duration = float(bound["duration"])
        total_frames = max(1, int(round(duration * fps)))

        # Step A: Render each scene's static mesh bg + tight-cropped RGBA layers once via headless Chrome
        prepared_scenes: list[dict[str, Any]] = []
        for s_idx, scene in enumerate(bound["scenes"]):
            sid = str(scene["id"])
            bg_img = _render_plate(
                browser,
                str(scene.get("bgHtml") or ""),
                full_css,
                w,
                h,
                asp_work,
                f"{s_idx:02d}-{sid}-bg",
                lang=lang,
                font_specs=font_specs,
                bg_hex=bg_hex,
            )

            layer_items: list[dict[str, Any]] = []
            for l_idx, layer in enumerate(scene.get("layers") or []):
                lid = str(layer["id"])
                l_html = str(layer.get("html") or "")
                on_b = _render_plate(
                    browser, l_html, full_css, w, h, asp_work,
                    f"{s_idx:02d}-{sid}-{l_idx:02d}-{lid}-b",
                    lang=lang, font_specs=font_specs, bg_hex="#000000",
                )
                on_w = _render_plate(
                    browser, l_html, full_css, w, h, asp_work,
                    f"{s_idx:02d}-{sid}-{l_idx:02d}-{lid}-w",
                    lang=lang, font_specs=font_specs, bg_hex="#ffffff",
                )
                rgba = sk_motion._extract_exact_rgba(on_b, on_w)
                cropped, bbox = _tight_crop(rgba)
                layer_items.append({
                    "id": lid,
                    "isOrb": lid == "orbs",
                    "cropped": cropped,
                    "bbox": bbox,
                    "keyframes": layer.get("keyframes") or [],
                })

            # Pre-bake settled composite of all non-orb glass layers for fast hold-window compositing
            settled_canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            for li in layer_items:
                if not li["isOrb"]:
                    settled_canvas.alpha_composite(li["cropped"], dest=(li["bbox"][0], li["bbox"][1]))
            settled_fg, settled_bbox = _tight_crop(settled_canvas)

            prepared_scenes.append({
                "id": sid,
                "start": float(scene["start"]),
                "end": float(scene["end"]),
                "scene": scene,
                "bg": bg_img,
                "layers": layer_items,
                "settledFg": settled_fg,
                "settledBbox": settled_bbox,
            })

        kf_dir = keyframes_root / asp
        kf_dir.mkdir(parents=True, exist_ok=True)
        capture_frames: dict[int, str] = {}
        for idx, ps in enumerate(prepared_scenes):
            mid_t = ps["start"] + (ps["end"] - ps["start"]) * 0.56
            mid_f = min(total_frames - 1, max(0, int(round(mid_t * fps))))
            capture_frames[mid_f] = f"scene-{idx + 1:02d}-{ps['id']}.png"

        raw_mp4 = asp_work / f"launch-{asp}-silent.mp4"
        final_mp4 = stage_dir / f"launch-{asp}.mp4"
        base_fill = Image.new("RGBA", (w, h), _parse_hex_rgba(bg_hex))
        saved_kfs: list[str] = []

        # Step B: Deterministic frame loop t = frame / fps -> raw RGB24 -> FFmpeg H.264 BT.709 MP4
        with ffmpeg.encoder(raw_mp4 if bgm_path else final_mp4, w, h, fps, crf=crf, preset="fast") as enc:
            for f_idx in range(total_frames):
                t = f_idx / fps
                active_ps = prepared_scenes[-1]
                for idx, ps in enumerate(prepared_scenes):
                    is_last = idx == len(prepared_scenes) - 1
                    if ps["start"] <= t < ps["end"] or (is_last and ps["start"] <= t <= ps["end"]):
                        active_ps = ps
                        break

                lt = max(0.0, t - active_ps["start"])
                sdur = max(1e-6, active_ps["end"] - active_ps["start"])
                scene_comp = active_ps["bg"].copy()

                # Evaluate layer states; use fast settled composite whenever all foreground cards are stationary
                fg_states = []
                all_settled = True
                for lp in active_ps["layers"]:
                    st = eval_track_glass(lp["keyframes"], lt)
                    if lp["isOrb"]:
                        # Translate blurred orb softly without expensive per-frame 1080p rescaling
                        orb_st = dict(st, scale=1.0, opacity=1.0)
                        _composite_cropped_layer(scene_comp, lp["cropped"], lp["bbox"], orb_st, w, h)
                    else:
                        fg_states.append((lp, st))
                        if (
                            abs(st["x"]) > 0.2 or abs(st["y"]) > 0.2
                            or abs(st["scale"] - 1.0) > 1e-3 or st["opacity"] < 0.996
                        ):
                            all_settled = False

                if all_settled and fg_states:
                    sx0, sy0, _, _ = active_ps["settledBbox"]
                    scene_comp.alpha_composite(active_ps["settledFg"], dest=(sx0, sy0))
                else:
                    for lp, st in fg_states:
                        _composite_cropped_layer(scene_comp, lp["cropped"], lp["bbox"], st, w, h)

                tr_op = eval_transition_glass(active_ps["scene"], lt, sdur)
                if tr_op < 0.996:
                    frame_img = Image.blend(base_fill, scene_comp, tr_op)
                else:
                    frame_img = scene_comp

                rgb = frame_img.convert("RGB")
                if f_idx in capture_frames:
                    dest_kf = kf_dir / capture_frames[f_idx]
                    rgb.save(dest_kf, "PNG")
                    saved_kfs.append(f"project/keyframes/{asp}/{dest_kf.name}")
                enc.write(rgb.tobytes())

        if bgm_path is not None:
            _mix_bgm(ffmpeg, raw_mp4, bgm_path, final_mp4, duration)

        info = ffmpeg.probe(final_mp4)
        videos_out[asp] = {
            "mp4": final_mp4.name,
            "width": int(info.get("width") or w),
            "height": int(info.get("height") or h),
            "fps": float(info.get("fps") or fps),
            "duration": float(info.get("duration") or duration),
            "hasAudio": bool(info.get("has_audio")),
            "bytes": final_mp4.stat().st_size,
        }
        keyframes_out[asp] = saved_kfs

    return {
        "covers": covers_out,
        "videos": videos_out,
        "keyframes": keyframes_out,
    }


def _parse_hex_rgba(hex_str: str) -> tuple[int, int, int, int]:
    raw = str(hex_str or "#DCEBFF").lstrip("#")
    if len(raw) != 6:
        return (220, 235, 255, 255)
    return (int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16), 255)


# ---------------------------------------------------------------------------
# Stage 2: Zero-Dependency Multi-Aspect Interactive Preview HTML
# ---------------------------------------------------------------------------

_MULTI_PREVIEW_HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>__TITLE__ — Frosted Glass Launch Film Preview</title>
<style>
  :root { --bg: #0c101b; --panel: #141928; --line: #27314a; --fg: #f1f5f9; --muted: #94a3b8; --accent: #38bdf8; }
  * { box-sizing: border-box; }
  html, body { margin: 0; padding: 0; background: var(--bg); color: var(--fg); font-family: system-ui, -apple-system, "Segoe UI", sans-serif; height: 100%; overflow: hidden; }
  .app { display: grid; grid-template-rows: 52px 1fr auto; height: 100vh; }
  .topbar { display: flex; align-items: center; justify-content: space-between; padding: 0 18px; background: var(--panel); border-bottom: 1px solid var(--line); font-size: 13px; gap: 12px; }
  .topbar .left { display: flex; align-items: center; gap: 12px; }
  .topbar .title { font-weight: 700; letter-spacing: 0.01em; }
  .ratio-group { display: flex; gap: 6px; }
  .topbar .meta { color: var(--muted); font-variant-numeric: tabular-nums; display: flex; gap: 14px; align-items: center; }
  .stage-wrap { display: flex; align-items: center; justify-content: center; padding: 18px; overflow: hidden; position: relative; }
  .stage-shell { position: relative; box-shadow: 0 28px 72px rgba(0,0,0,0.62); border-radius: 10px; overflow: hidden; background: #000; }
  .stage { position: relative; transform-origin: top left; overflow: hidden; }
  .scene-root { position: absolute; inset: 0; display: none; overflow: hidden; }
  .scene-root.active { display: block; }
  .scene-bg, .scene-layer { position: absolute; inset: 0; will-change: transform, opacity; }
  .safe-overlay { position: absolute; inset: 0; pointer-events: none; display: none; z-index: 999; }
  .safe-overlay.show { display: block; }
  .safe-box { position: absolute; border: 2px dashed rgba(56,189,248,0.88); box-shadow: 0 0 0 9999px rgba(15,23,42,0.28); }
  .controls { background: var(--panel); border-top: 1px solid var(--line); padding: 12px 18px 14px; display: flex; flex-direction: column; gap: 10px; }
  .row { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
  button, select { background: #1e2538; color: var(--fg); border: 1px solid #33405e; border-radius: 7px; padding: 6px 12px; font-size: 12px; cursor: pointer; }
  button:hover, select:hover { border-color: var(--accent); }
  button.primary { background: var(--accent); color: #051320; border-color: var(--accent); font-weight: 700; }
  button.chip { padding: 5px 10px; font-size: 11px; }
  button.chip.active { border-color: var(--accent); color: var(--accent); background: rgba(56,189,248,0.12); }
  .scrubber { flex: 1; min-width: 200px; accent-color: var(--accent); cursor: pointer; }
  .hud { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; color: var(--muted); min-width: 205px; text-align: right; }
  .scenes-bar { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; }
  .scenes-label { font-size: 11px; color: var(--muted); margin-right: 4px; }
__FONT_CSS__
__USER_CSS__
</style>
</head>
<body>
<div class="app">
  <div class="topbar">
    <div class="left">
      <div class="title">__TITLE__</div>
      <div class="ratio-group" id="ratio-group"></div>
    </div>
    <div class="meta">
      <span id="meta-dim"></span>
      <span>Offline Local Preview (0 server calls)</span>
    </div>
  </div>
  <div class="stage-wrap" id="stage-wrap">
    <div class="stage-shell" id="stage-shell">
      <div class="stage" id="stage">
        <div class="safe-overlay" id="safe-overlay"><div class="safe-box" id="safe-box"></div></div>
      </div>
    </div>
  </div>
  <div class="controls">
    <div class="row">
      <button id="btn-play" class="primary">Play</button>
      <button id="btn-prev" title="Previous frame (Left Arrow)">-1f</button>
      <button id="btn-next" title="Next frame (Right Arrow)">+1f</button>
      <select id="sel-speed" title="Playback speed">
        <option value="0.5">0.5x</option>
        <option value="1" selected>1.0x</option>
        <option value="1.5">1.5x</option>
        <option value="2">2.0x</option>
      </select>
      <button id="btn-loop" class="chip active">Loop: ON</button>
      <button id="btn-safe" class="chip">Safe Zone</button>
      <input id="scrubber" class="scrubber" type="range" min="0" max="1000" step="1" value="0" />
      <div class="hud" id="hud">0.00s / 0.00s · f0</div>
    </div>
    <div class="scenes-bar" id="scenes-bar"><span class="scenes-label">Scenes:</span></div>
  </div>
</div>
<script>
(function() {
  const ASPECTS = __ASPECTS_JSON__;
  const KEYS = Object.keys(ASPECTS);
  let activeKey = KEYS[0];
  let SPEC = ASPECTS[activeKey];
  let currentT = 0, playing = false, speed = 1, loop = true, lastTs = null;
  let sceneNodes = [], sceneChips = [];

  const stage = document.getElementById("stage");
  const shell = document.getElementById("stage-shell");
  const wrap = document.getElementById("stage-wrap");
  const safeOverlay = document.getElementById("safe-overlay");
  const safeBox = document.getElementById("safe-box");
  const scrubber = document.getElementById("scrubber");
  const hud = document.getElementById("hud");
  const scenesBar = document.getElementById("scenes-bar");
  const ratioGroup = document.getElementById("ratio-group");

  function easeGlass(name, u) {
    u = Math.max(0, Math.min(1, u));
    if (name === "glass_glide") return 1 - Math.pow(1 - u, 5);
    if (name === "prism_rise") return u >= 1 ? 1 : 1 - Math.pow(2, -9 * u) * (1 - 0.04 * Math.sin(u * Math.PI));
    if (name === "orb_drift") return 0.5 - 0.5 * Math.cos(Math.PI * u);
    if (name === "glass_settle") return 1 - Math.pow(1 - u, 3);
    if (name === "glass_fade") return u * u * (3 - 2 * u);
    return 1 - Math.pow(1 - u, 3);
  }

  function mergeKf(kf) {
    return {
      x: kf.x != null ? Number(kf.x) : 0,
      y: kf.y != null ? Number(kf.y) : 0,
      scale: kf.scale != null ? Number(kf.scale) : 1,
      rotate: kf.rotate != null ? Number(kf.rotate) : 0,
      opacity: kf.opacity != null ? Number(kf.opacity) : 1
    };
  }

  function evalTrack(kfs, lt) {
    if (!kfs || !kfs.length) return mergeKf({});
    const ord = kfs.slice().sort((a, b) => (a.t || 0) - (b.t || 0));
    if (lt <= (ord[0].t || 0)) return mergeKf(ord[0]);
    if (lt >= (ord[ord.length - 1].t || 0)) return mergeKf(ord[ord.length - 1]);
    let prev = ord[0], next = ord[ord.length - 1];
    for (let i = 0; i < ord.length - 1; i++) {
      if (lt >= (ord[i].t || 0) && lt <= (ord[i + 1].t || 0)) { prev = ord[i]; next = ord[i + 1]; break; }
    }
    const span = Math.max(1e-6, (next.t || 0) - (prev.t || 0));
    const u = (lt - (prev.t || 0)) / span;
    const p = easeGlass(next.easing || prev.easing || "glass_glide", u);
    const a = mergeKf(prev), b = mergeKf(next);
    const opP = b.opacity > a.opacity ? Math.min(1, Math.max(0, u * 1.8)) : Math.max(0, Math.min(1, p));
    return {
      x: a.x + (b.x - a.x) * p,
      y: a.y + (b.y - a.y) * p,
      scale: a.scale + (b.scale - a.scale) * p,
      rotate: a.rotate + (b.rotate - a.rotate) * p,
      opacity: Math.max(0, Math.min(1, a.opacity + (b.opacity - a.opacity) * opP))
    };
  }

  function evalTrans(scene, lt, dur) {
    let op = 1;
    const tin = scene.transitionIn || {}, tout = scene.transitionOut || {};
    const inDur = Number(tin.duration || 0);
    if (inDur > 0 && lt < inDur) op *= easeGlass(tin.easing || "glass_glide", lt / inDur);
    const outDur = Number(tout.duration || 0), rem = dur - lt;
    if (outDur > 0 && rem < outDur) op *= Math.max(0, 1 - easeGlass(tout.easing || "glass_fade", 1 - Math.max(0, rem) / outDur));
    return Math.max(0, Math.min(1, op));
  }

  function fitStage() {
    const pad = 28;
    const availW = Math.max(120, wrap.clientWidth - pad);
    const availH = Math.max(120, wrap.clientHeight - pad);
    const s = Math.min(availW / SPEC.width, availH / SPEC.height, 1);
    stage.style.transform = `scale(${s})`;
    shell.style.width = Math.round(SPEC.width * s) + "px";
    shell.style.height = Math.round(SPEC.height * s) + "px";
  }

  function mountAspect(key) {
    activeKey = key;
    SPEC = ASPECTS[key];
    Array.from(ratioGroup.children).forEach(btn => btn.classList.toggle("active", btn.dataset.aspect === key));
    Array.from(stage.querySelectorAll(".scene-root")).forEach(n => n.remove());
    scenesBar.innerHTML = '<span class="scenes-label">Scenes:</span>';
    sceneNodes = [];
    sceneChips = [];

    const totalFrames = Math.max(1, Math.round(SPEC.duration * SPEC.fps));
    scrubber.max = String(totalFrames - 1);
    document.getElementById("meta-dim").textContent = `${SPEC.width}×${SPEC.height} · ${SPEC.fps} fps · ${SPEC.duration.toFixed(2)}s (${totalFrames}f)`;
    stage.style.width = SPEC.width + "px";
    stage.style.height = SPEC.height + "px";
    stage.style.background = SPEC.background || "#DCEBFF";

    const sz = SPEC.safeZone || {top:0,right:0,bottom:0,left:0};
    safeBox.style.top = (sz.top || 0) + "px";
    safeBox.style.right = (sz.right || 0) + "px";
    safeBox.style.bottom = (sz.bottom || 0) + "px";
    safeBox.style.left = (sz.left || 0) + "px";

    (SPEC.scenes || []).forEach((scene, idx) => {
      const root = document.createElement("div");
      root.className = "scene-root";
      const bg = document.createElement("div");
      bg.className = "scene-bg";
      bg.innerHTML = scene.bgHtml || "";
      root.appendChild(bg);
      const layerNodes = (scene.layers || []).map(layer => {
        const el = document.createElement("div");
        el.className = "scene-layer";
        el.innerHTML = layer.html || "";
        root.appendChild(el);
        return { el, layer };
      });
      stage.insertBefore(root, safeOverlay);
      sceneNodes.push({ root, scene, layerNodes });

      const chip = document.createElement("button");
      chip.className = "chip";
      chip.textContent = `${idx + 1}. ${scene.label || scene.id}`;
      chip.onclick = () => { playing = false; updatePlayBtn(); seek(scene.start + 0.05); };
      scenesBar.appendChild(chip);
      sceneChips.push(chip);
    });
    fitStage();
    seek(Math.min(currentT, SPEC.duration));
  }

  function seek(t) {
    currentT = Math.max(0, Math.min(SPEC.duration, t));
    const totalFrames = Math.max(1, Math.round(SPEC.duration * SPEC.fps));
    const frame = Math.min(totalFrames - 1, Math.max(0, Math.floor(currentT * SPEC.fps + 1e-6)));
    scrubber.value = String(frame);
    hud.textContent = `${currentT.toFixed(2)}s / ${SPEC.duration.toFixed(2)}s · f${frame}/${totalFrames - 1}`;

    sceneNodes.forEach(({ root, scene, layerNodes }, idx) => {
      const active = currentT >= scene.start && (currentT < scene.end || (idx === sceneNodes.length - 1 && currentT <= scene.end));
      root.classList.toggle("active", active);
      sceneChips[idx].classList.toggle("active", active);
      if (!active) return;
      const lt = Math.max(0, currentT - scene.start);
      const sdur = Math.max(1e-6, scene.end - scene.start);
      root.style.opacity = evalTrans(scene, lt, sdur).toFixed(4);
      layerNodes.forEach(({ el, layer }) => {
        const st = evalTrack(layer.keyframes, lt);
        el.style.opacity = st.opacity.toFixed(4);
        el.style.transform = `translate(${st.x.toFixed(2)}px, ${st.y.toFixed(2)}px) scale(${st.scale.toFixed(4)})`;
      });
    });
  }

  function updatePlayBtn() { document.getElementById("btn-play").textContent = playing ? "Pause" : "Play"; }
  function tick(ts) {
    if (playing) {
      if (lastTs == null) lastTs = ts;
      const dt = ((ts - lastTs) / 1000) * speed;
      lastTs = ts;
      let next = currentT + dt;
      if (next >= SPEC.duration) {
        if (loop) next = next % SPEC.duration;
        else { next = SPEC.duration; playing = false; updatePlayBtn(); }
      }
      seek(next);
    } else lastTs = null;
    requestAnimationFrame(tick);
  }

  KEYS.forEach(k => {
    const b = document.createElement("button");
    b.className = "chip";
    b.dataset.aspect = k;
    b.textContent = k.replace("x", ":");
    b.onclick = () => mountAspect(k);
    ratioGroup.appendChild(b);
  });

  document.getElementById("btn-play").onclick = () => { playing = !playing; updatePlayBtn(); };
  document.getElementById("btn-prev").onclick = () => { playing = false; updatePlayBtn(); seek(currentT - 1 / SPEC.fps); };
  document.getElementById("btn-next").onclick = () => { playing = false; updatePlayBtn(); seek(currentT + 1 / SPEC.fps); };
  document.getElementById("sel-speed").onchange = e => { speed = Number(e.target.value) || 1; };
  document.getElementById("btn-loop").onclick = e => { loop = !loop; e.target.classList.toggle("active", loop); e.target.textContent = loop ? "Loop: ON" : "Loop: OFF"; };
  document.getElementById("btn-safe").onclick = e => { const on = safeOverlay.classList.toggle("show"); e.target.classList.toggle("active", on); };
  scrubber.oninput = e => { playing = false; updatePlayBtn(); seek(Number(e.target.value) / SPEC.fps); };
  window.addEventListener("keydown", e => {
    if (e.code === "Space") { e.preventDefault(); playing = !playing; updatePlayBtn(); }
    else if (e.code === "ArrowLeft") { e.preventDefault(); playing = false; updatePlayBtn(); seek(currentT - 1 / SPEC.fps); }
    else if (e.code === "ArrowRight") { e.preventDefault(); playing = false; updatePlayBtn(); seek(currentT + 1 / SPEC.fps); }
  });
  window.addEventListener("resize", fitStage);
  window.__skSeek = seek;
  mountAspect(KEYS[0]);
  requestAnimationFrame(tick);
})();
</script>
</body>
</html>
"""


def write_interactive_preview_html(
    assembled: dict[str, Any],
    out_path: Path,
    *,
    asset_uris: dict[str, str],
    font_plan: Any = None,
) -> Path:
    """Write a zero-dependency multi-aspect interactive timeline preview HTML."""
    bound_aspects: dict[str, Any] = {}
    for asp, aobj in assembled["aspects"].items():
        bound_aspects[asp] = sk_motion._bind_spec_assets(aobj["timeline"], asset_uris)
    aspects_json = json.dumps(bound_aspects, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    font_css = font_plan.css() if font_plan is not None and hasattr(font_plan, "css") else ""
    title = f"{assembled['meta']['product']} — {assembled['meta']['themeName']}"
    doc = (
        _MULTI_PREVIEW_HTML
        .replace("__TITLE__", html_lib.escape(title))
        .replace("__FONT_CSS__", font_css)
        .replace("__USER_CSS__", str(assembled.get("sharedCss") or ""))
        .replace("__ASPECTS_JSON__", aspects_json)
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(doc, encoding="utf-8", newline="\n")
    return out_path
