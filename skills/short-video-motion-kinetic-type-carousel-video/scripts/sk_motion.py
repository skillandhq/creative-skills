"""Skilland scaffold: deterministic local seek(t) motion shell & interactive HTML timeline preview.

Copy into <skill>/scripts/ alongside sk_browser.py, sk_ffmpeg.py, and sk_assets.py for 2027-06+
HTML/SVG motion short-video Skills (launch films, kinetic typography, data motion, UI demos,
promo/loop packs).

Architecture (2026-12-08 four practices):
1. Pure core outputs ONLY shot-level / keyframe-level pure JSON timeline
   + static HTML/CSS/SVG (0 <script>, 0 external URLs, NO per-frame interpolation tables).
2. Stage 1 — `lint_timeline()`: offline precheck for local assets (is_relative_to boundary),
   text reading speed vs scene duration, safe-zone margins, keyframe budget, and markup safety.
3. Stage 2 — `write_preview_html()`: generates a zero-dependency single-file interactive HTML
   timeline preview (`preview-timeline.html`) in the user's output folder so the buyer/Agent can
   scrub, change speed, step frames, jump scenes, and toggle safe-zone guides locally (0 server calls).
4. Stage 3 — `render_timeline()`: deterministic local `t = frame / fps` rendering! Renders crisp
   HTML/CSS/SVG scene backgrounds + exact-alpha RGBA overlay layers once via headless Chrome/Edge
   (after fonts settle), composites every frame at exact `t = frame / fps` via Pillow (same easing
   and transform math as the interactive preview), and pipes raw RGB24 into sk_ffmpeg.FFmpeg -> MP4.

Zero network imports, zero Node/npx/Playwright, zero extra .js files in the buyer skill directory.
"""

from __future__ import annotations

import html as html_lib
import json
import math
import re
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops, ImageMath

import sk_assets
import sk_browser
import sk_ffmpeg

MAX_KEYFRAMES_PER_TRACK = 16
TAG_RE = re.compile(r"<[^>]+>")
CJK_RE = re.compile(r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]")
WORD_RE = re.compile(r"[A-Za-z0-9]+")
SCRIPT_OR_EXT_RE = re.compile(
    r"<\s*script\b|\bon[a-z]+\s*=|javascript\s*:|@import\b",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Shared deterministic easing & keyframe interpolation math (mirrors preview HTML)
# ---------------------------------------------------------------------------

def ease(name: str, u: float) -> float:
    u = max(0.0, min(1.0, float(u)))
    if name == "linear":
        return u
    if name == "easeOutCubic":
        return 1.0 - (1.0 - u) ** 3
    if name == "easeInCubic":
        return u ** 3
    if name == "easeInOutCubic":
        return 4.0 * u * u * u if u < 0.5 else 1.0 - ((-2.0 * u + 2.0) ** 3) / 2.0
    if name == "easeOutQuart":
        return 1.0 - (1.0 - u) ** 4
    if name == "easeOutExpo":
        return 1.0 if u >= 1.0 else 1.0 - (2.0 ** (-10.0 * u))
    if name == "easeOutBack":
        c1 = 1.70158
        c3 = c1 + 1.0
        return 1.0 + c3 * ((u - 1.0) ** 3) + c1 * ((u - 1.0) ** 2)
    if name == "spring":
        if u <= 0.0:
            return 0.0
        if u >= 1.0:
            return 1.0
        return 1.0 - math.exp(-7.0 * u) * math.cos(10.5 * u)
    return 1.0 - (1.0 - u) ** 3


def eval_track(keyframes: list[dict[str, Any]], local_t: float) -> dict[str, Any]:
    """Evaluate a sorted keyframe list at scene-local time `local_t` (seconds)."""
    base: dict[str, Any] = {
        "x": 0.0,
        "y": 0.0,
        "scale": 1.0,
        "rotate": 0.0,
        "opacity": 1.0,
        "clipInset": [0.0, 0.0, 0.0, 0.0],
    }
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
    p = ease(str(next_kf.get("easing") or prev_kf.get("easing") or "easeOutCubic"), (local_t - t0) / span)
    a = _merge_kf(base, prev_kf)
    b = _merge_kf(base, next_kf)
    out = dict(base)
    for key in ("x", "y", "scale", "rotate", "opacity"):
        out[key] = a[key] + (b[key] - a[key]) * p
    out["opacity"] = max(0.0, min(1.0, out["opacity"]))
    out["clipInset"] = [a["clipInset"][i] + (b["clipInset"][i] - a["clipInset"][i]) * p for i in range(4)]
    return out


def _merge_kf(base: dict[str, Any], kf: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for key in ("x", "y", "scale", "rotate", "opacity"):
        if key in kf and kf[key] is not None:
            out[key] = float(kf[key])
    if "clipInset" in kf and isinstance(kf["clipInset"], (list, tuple)) and len(kf["clipInset"]) == 4:
        out["clipInset"] = [float(v) for v in kf["clipInset"]]
    return out


def eval_transition(scene: dict[str, Any], local_t: float, scene_dur: float, width: int, height: int) -> dict[str, float]:
    """Compute scene-level transition opacity and offset (px) at `local_t`."""
    opacity = 1.0
    dx = 0.0
    dy = 0.0
    scale = 1.0
    tin = scene.get("transitionIn") or {}
    tout = scene.get("transitionOut") or {}

    in_dur = float(tin.get("duration") or 0.0)
    if in_dur > 0 and local_t < in_dur:
        p = ease(str(tin.get("easing") or "easeOutCubic"), local_t / in_dur)
        ttype = str(tin.get("type") or "fade")
        if ttype == "fade":
            opacity *= p
        elif ttype == "slide-up":
            opacity *= min(1.0, p * 1.4)
            dy += (1.0 - p) * height * 0.08
        elif ttype == "slide-left":
            opacity *= min(1.0, p * 1.4)
            dx += (1.0 - p) * width * 0.08
        elif ttype == "zoom":
            opacity *= min(1.0, p * 1.4)
            scale *= 0.94 + 0.06 * p

    out_dur = float(tout.get("duration") or 0.0)
    rem = scene_dur - local_t
    if out_dur > 0 and rem < out_dur:
        p = ease(str(tout.get("easing") or "easeInCubic"), 1.0 - max(0.0, rem) / out_dur)
        ttype = str(tout.get("type") or "fade")
        if ttype == "fade":
            opacity *= max(0.0, 1.0 - p)
        elif ttype == "slide-up":
            opacity *= max(0.0, 1.0 - p)
            dy -= p * height * 0.06
        elif ttype == "zoom":
            opacity *= max(0.0, 1.0 - p)
            scale *= 1.0 + 0.04 * p

    return {"opacity": max(0.0, min(1.0, opacity)), "dx": dx, "dy": dy, "scale": scale}


# ---------------------------------------------------------------------------
# Stage 1: Offline Lint Precheck
# ---------------------------------------------------------------------------

def _plain_text(fragment: str) -> str:
    return html_lib.unescape(TAG_RE.sub(" ", fragment or "")).strip()


def lint_timeline(
    spec: dict[str, Any],
    asset_files: dict[str, str | Path] | None = None,
    workspace_roots: list[Path] | tuple[Path, ...] | Path | None = None,
) -> dict[str, Any]:
    """Run local preflight lint on a timeline spec before rendering or previewing."""
    errors: list[str] = []
    warnings: list[str] = []
    asset_files = asset_files or {}

    width = int(spec.get("width") or 0)
    height = int(spec.get("height") or 0)
    fps = float(spec.get("fps") or 0)
    duration = float(spec.get("duration") or 0)
    if width < 320 or height < 320 or width % 2 != 0 or height % 2 != 0:
        errors.append(f"Invalid even dimensions: {width}x{height}")
    if not (12 <= fps <= 60):
        errors.append(f"Unsupported fps: {fps}")
    if duration <= 0 or duration > 180:
        errors.append(f"Unsupported duration: {duration}s")

    css = str(spec.get("css") or "")
    if SCRIPT_OR_EXT_RE.search(css):
        errors.append("Forbidden script/event/import pattern in timeline CSS.")

    safe_zone = spec.get("safeZone") or {}
    for edge in ("top", "right", "bottom", "left"):
        val = safe_zone.get(edge, 0)
        if not isinstance(val, (int, float)) or val < 0:
            errors.append(f"Invalid safeZone.{edge}: {val}")

    scenes = spec.get("scenes") or []
    if not isinstance(scenes, list) or not scenes:
        errors.append("Timeline has no scenes.")

    referenced_assets: set[str] = set()
    scene_stats: list[dict[str, Any]] = []
    max_end = 0.0

    for idx, scene in enumerate(scenes):
        sid = str(scene.get("id") or f"scene-{idx + 1}")
        start = float(scene.get("start") or 0.0)
        end = float(scene.get("end") or 0.0)
        dur = end - start
        if dur <= 0.1:
            errors.append(f"Scene `{sid}` has non-positive or too-short duration ({dur:.2f}s).")
        max_end = max(max_end, end)

        fragments = [str(scene.get("bgHtml") or "")]
        layers = scene.get("layers") or []
        if not isinstance(layers, list):
            errors.append(f"Scene `{sid}` layers must be a list.")
            layers = []
        for layer in layers:
            lid = str(layer.get("id") or "")
            lhtml = str(layer.get("html") or "")
            fragments.append(lhtml)
            kfs = layer.get("keyframes") or []
            if len(kfs) > MAX_KEYFRAMES_PER_TRACK:
                errors.append(
                    f"Scene `{sid}` layer `{lid}` has {len(kfs)} keyframes (> {MAX_KEYFRAMES_PER_TRACK}; "
                    "server/core must never emit per-frame interpolation tables)."
                )

        combined_html = "\n".join(fragments)
        if SCRIPT_OR_EXT_RE.search(combined_html):
            errors.append(f"Scene `{sid}` contains forbidden script/event markup.")
        referenced_assets |= sk_assets.extract_asset_slots(combined_html)

        plain = _plain_text(combined_html)
        cjk_count = len(CJK_RE.findall(plain))
        en_words = len(WORD_RE.findall(plain))
        # Rough readable rate: ~7 CJK chars/s or ~3.8 EN words/s + 0.6s visual settle
        est_read = max(0.0, cjk_count / 7.0 + en_words / 3.8)
        if dur > 0 and est_read > dur * 1.45 and (cjk_count >= 12 or en_words >= 8):
            warnings.append(
                f"Scene `{sid}` text may read fast ({cjk_count} CJK / {en_words} EN words in {dur:.2f}s)."
            )
        scene_stats.append({
            "id": sid,
            "start": round(start, 3),
            "end": round(end, 3),
            "duration": round(dur, 3),
            "layers": len(layers),
            "cjkChars": cjk_count,
            "enWords": en_words,
        })

    if scenes and abs(max_end - duration) > 0.25:
        warnings.append(f"Last scene ends at {max_end:.2f}s while timeline duration is {duration:.2f}s.")

    # Verify referenced assets exist and respect workspace boundary
    for aid in sorted(referenced_assets):
        if aid not in asset_files:
            errors.append(f"Referenced data-asset-id `{aid}` has no local file mapped.")
        elif workspace_roots is not None:
            try:
                sk_assets.validate_workspace_path(asset_files[aid], workspace_roots)
            except sk_assets.AssetBindingError as exc:
                errors.append(f"Asset `{aid}` failed boundary check: {exc}")

    return {
        "ok": len(errors) == 0,
        "width": width,
        "height": height,
        "fps": fps,
        "duration": duration,
        "totalFrames": max(1, int(round(duration * fps))) if duration > 0 and fps > 0 else 0,
        "referencedAssets": sorted(referenced_assets),
        "scenes": scene_stats,
        "errors": errors,
        "warnings": warnings,
    }


# ---------------------------------------------------------------------------
# Stage 2: Zero-Dependency Single-File Interactive HTML Timeline Preview
# ---------------------------------------------------------------------------

def _bind_spec_assets(spec: dict[str, Any], asset_uris: dict[str, str]) -> dict[str, Any]:
    """Return a copy of `spec` with all HTML/SVG fragments safely bound via sk_assets."""
    bound_scenes = []
    for scene in spec.get("scenes") or []:
        s_copy = dict(scene)
        s_copy["bgHtml"] = sk_assets.bind_asset_slots(str(scene.get("bgHtml") or ""), asset_uris, strict=True)
        bound_layers = []
        for layer in scene.get("layers") or []:
            l_copy = dict(layer)
            l_copy["html"] = sk_assets.bind_asset_slots(str(layer.get("html") or ""), asset_uris, strict=True)
            bound_layers.append(l_copy)
        s_copy["layers"] = bound_layers
        bound_scenes.append(s_copy)
    out = dict(spec)
    out["scenes"] = bound_scenes
    return out


_PREVIEW_TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>__TITLE__ — Interactive Timeline Preview</title>
<style>
  :root { --bg: #0f1115; --panel: #171a21; --line: #2a303c; --fg: #eef2f7; --muted: #94a3b8; --accent: #38bdf8; }
  * { box-sizing: border-box; }
  html, body { margin: 0; padding: 0; background: var(--bg); color: var(--fg); font-family: system-ui, -apple-system, "Segoe UI", sans-serif; height: 100%; overflow: hidden; }
  .app { display: grid; grid-template-rows: 48px 1fr auto; height: 100vh; }
  .topbar { display: flex; align-items: center; justify-content: space-between; padding: 0 16px; background: var(--panel); border-bottom: 1px solid var(--line); font-size: 13px; }
  .topbar .title { font-weight: 600; letter-spacing: 0.01em; }
  .topbar .meta { color: var(--muted); font-variant-numeric: tabular-nums; display: flex; gap: 14px; align-items: center; }
  .stage-wrap { display: flex; align-items: center; justify-content: center; padding: 16px; overflow: hidden; position: relative; }
  .stage-shell { position: relative; box-shadow: 0 24px 64px rgba(0,0,0,0.55); border-radius: 6px; overflow: hidden; background: #000; }
  .stage { position: relative; transform-origin: top left; overflow: hidden; }
  .scene-root { position: absolute; inset: 0; display: none; overflow: hidden; }
  .scene-root.active { display: block; }
  .scene-bg, .scene-layer { position: absolute; inset: 0; will-change: transform, opacity, clip-path; }
  .safe-overlay { position: absolute; inset: 0; pointer-events: none; display: none; z-index: 999; }
  .safe-overlay.show { display: block; }
  .safe-box { position: absolute; border: 2px dashed rgba(56,189,248,0.85); box-shadow: 0 0 0 9999px rgba(15,23,42,0.28); }
  .controls { background: var(--panel); border-top: 1px solid var(--line); padding: 12px 16px 14px; display: flex; flex-direction: column; gap: 10px; }
  .row { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
  button, select { background: #232834; color: var(--fg); border: 1px solid #353d4e; border-radius: 6px; padding: 6px 11px; font-size: 12px; cursor: pointer; }
  button:hover, select:hover { border-color: var(--accent); }
  button.primary { background: var(--accent); color: #06131f; border-color: var(--accent); font-weight: 600; }
  button.chip { padding: 4px 9px; font-size: 11px; }
  button.chip.active { border-color: var(--accent); color: var(--accent); }
  .scrubber { flex: 1; min-width: 200px; accent-color: var(--accent); cursor: pointer; }
  .hud { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; color: var(--muted); min-width: 195px; text-align: right; }
  .scenes-bar { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; }
  .scenes-label { font-size: 11px; color: var(--muted); margin-right: 4px; }
__FONT_CSS__
__USER_CSS__
</style>
</head>
<body>
<div class="app">
  <div class="topbar">
    <div class="title">__TITLE__</div>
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
        <option value="0.25">0.25x</option>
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
  const SPEC = __SPEC_JSON__;
  const W = SPEC.width, H = SPEC.height, FPS = SPEC.fps, DUR = SPEC.duration;
  const TOTAL_FRAMES = Math.max(1, Math.round(DUR * FPS));
  document.getElementById("meta-dim").textContent = `${W}×${H} · ${FPS} fps · ${DUR.toFixed(2)}s (${TOTAL_FRAMES}f)`;

  const stage = document.getElementById("stage");
  const shell = document.getElementById("stage-shell");
  const wrap = document.getElementById("stage-wrap");
  stage.style.width = W + "px";
  stage.style.height = H + "px";
  stage.style.background = SPEC.background || "#000";

  const sz = SPEC.safeZone || {top:0,right:0,bottom:0,left:0};
  const safeBox = document.getElementById("safe-box");
  safeBox.style.top = (sz.top || 0) + "px";
  safeBox.style.right = (sz.right || 0) + "px";
  safeBox.style.bottom = (sz.bottom || 0) + "px";
  safeBox.style.left = (sz.left || 0) + "px";

  const sceneNodes = [];
  const scenesBar = document.getElementById("scenes-bar");
  const sceneChips = [];

  (SPEC.scenes || []).forEach((scene, idx) => {
    const root = document.createElement("div");
    root.className = "scene-root";
    const bg = document.createElement("div");
    bg.className = "scene-bg";
    bg.innerHTML = scene.bgHtml || "";
    root.appendChild(bg);

    const layerNodes = (scene.layers || []).map((layer) => {
      const el = document.createElement("div");
      el.className = "scene-layer";
      el.innerHTML = layer.html || "";
      root.appendChild(el);
      return { el, layer };
    });
    stage.insertBefore(root, document.getElementById("safe-overlay"));
    sceneNodes.push({ root, scene, layerNodes });

    const chip = document.createElement("button");
    chip.className = "chip";
    chip.textContent = `${idx + 1}. ${scene.label || scene.id}`;
    chip.onclick = () => { playing = false; updatePlayBtn(); seek(scene.start + 0.001); };
    scenesBar.appendChild(chip);
    sceneChips.push(chip);
  });

  function ease(name, u) {
    u = Math.max(0, Math.min(1, u));
    if (name === "linear") return u;
    if (name === "easeOutCubic") return 1 - Math.pow(1 - u, 3);
    if (name === "easeInCubic") return Math.pow(u, 3);
    if (name === "easeInOutCubic") return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
    if (name === "easeOutQuart") return 1 - Math.pow(1 - u, 4);
    if (name === "easeOutExpo") return u >= 1 ? 1 : 1 - Math.pow(2, -10 * u);
    if (name === "easeOutBack") { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(u - 1, 3) + c1 * Math.pow(u - 1, 2); }
    if (name === "spring") { if (u <= 0) return 0; if (u >= 1) return 1; return 1 - Math.exp(-7 * u) * Math.cos(10.5 * u); }
    return 1 - Math.pow(1 - u, 3);
  }

  function mergeKf(kf) {
    return {
      x: kf.x != null ? Number(kf.x) : 0,
      y: kf.y != null ? Number(kf.y) : 0,
      scale: kf.scale != null ? Number(kf.scale) : 1,
      rotate: kf.rotate != null ? Number(kf.rotate) : 0,
      opacity: kf.opacity != null ? Number(kf.opacity) : 1,
      clipInset: Array.isArray(kf.clipInset) && kf.clipInset.length === 4 ? kf.clipInset.map(Number) : [0, 0, 0, 0]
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
    const p = ease(next.easing || prev.easing || "easeOutCubic", (lt - (prev.t || 0)) / span);
    const a = mergeKf(prev), b = mergeKf(next);
    return {
      x: a.x + (b.x - a.x) * p,
      y: a.y + (b.y - a.y) * p,
      scale: a.scale + (b.scale - a.scale) * p,
      rotate: a.rotate + (b.rotate - a.rotate) * p,
      opacity: Math.max(0, Math.min(1, a.opacity + (b.opacity - a.opacity) * p)),
      clipInset: [0,1,2,3].map(i => a.clipInset[i] + (b.clipInset[i] - a.clipInset[i]) * p)
    };
  }

  function evalTransition(scene, lt, dur) {
    let opacity = 1, dx = 0, dy = 0, scale = 1;
    const tin = scene.transitionIn || {}, tout = scene.transitionOut || {};
    const inDur = Number(tin.duration || 0);
    if (inDur > 0 && lt < inDur) {
      const p = ease(tin.easing || "easeOutCubic", lt / inDur);
      const t = tin.type || "fade";
      if (t === "fade") opacity *= p;
      else if (t === "slide-up") { opacity *= Math.min(1, p * 1.4); dy += (1 - p) * H * 0.08; }
      else if (t === "slide-left") { opacity *= Math.min(1, p * 1.4); dx += (1 - p) * W * 0.08; }
      else if (t === "zoom") { opacity *= Math.min(1, p * 1.4); scale *= 0.94 + 0.06 * p; }
    }
    const outDur = Number(tout.duration || 0), rem = dur - lt;
    if (outDur > 0 && rem < outDur) {
      const p = ease(tout.easing || "easeInCubic", 1 - Math.max(0, rem) / outDur);
      const t = tout.type || "fade";
      if (t === "fade") opacity *= Math.max(0, 1 - p);
      else if (t === "slide-up") { opacity *= Math.max(0, 1 - p); dy -= p * H * 0.06; }
      else if (t === "zoom") { opacity *= Math.max(0, 1 - p); scale *= 1 + 0.04 * p; }
    }
    return { opacity: Math.max(0, Math.min(1, opacity)), dx, dy, scale };
  }

  let currentT = 0, playing = false, speed = 1, loop = true, lastTs = null;
  const scrubber = document.getElementById("scrubber");
  const hud = document.getElementById("hud");
  scrubber.max = String(TOTAL_FRAMES - 1);

  function seek(t) {
    currentT = Math.max(0, Math.min(DUR, t));
    const frame = Math.min(TOTAL_FRAMES - 1, Math.max(0, Math.floor(currentT * FPS + 1e-6)));
    scrubber.value = String(frame);
    hud.textContent = `${currentT.toFixed(2)}s / ${DUR.toFixed(2)}s · f${frame}/${TOTAL_FRAMES - 1}`;

    sceneNodes.forEach(({ root, scene, layerNodes }, idx) => {
      const active = currentT >= scene.start && (currentT < scene.end || (idx === sceneNodes.length - 1 && currentT <= scene.end));
      root.classList.toggle("active", active);
      sceneChips[idx].classList.toggle("active", active);
      if (!active) return;
      const lt = Math.max(0, currentT - scene.start);
      const sdur = Math.max(1e-6, scene.end - scene.start);
      const tr = evalTransition(scene, lt, sdur);
      root.style.opacity = tr.opacity.toFixed(4);
      root.style.transform = `translate(${tr.dx.toFixed(2)}px, ${tr.dy.toFixed(2)}px) scale(${tr.scale.toFixed(4)})`;
      layerNodes.forEach(({ el, layer }) => {
        const st = evalTrack(layer.keyframes, lt);
        el.style.opacity = st.opacity.toFixed(4);
        el.style.transform = `translate(${st.x.toFixed(2)}px, ${st.y.toFixed(2)}px) rotate(${st.rotate.toFixed(2)}deg) scale(${st.scale.toFixed(4)})`;
        const [ct, cr, cb, cl] = st.clipInset;
        el.style.clipPath = (ct || cr || cb || cl) ? `inset(${ct}% ${cr}% ${cb}% ${cl}%)` : "none";
      });
    });
  }

  function fitStage() {
    const pad = 28;
    const availW = Math.max(120, wrap.clientWidth - pad);
    const availH = Math.max(120, wrap.clientHeight - pad);
    const s = Math.min(availW / W, availH / H, 1);
    stage.style.transform = `scale(${s})`;
    shell.style.width = Math.round(W * s) + "px";
    shell.style.height = Math.round(H * s) + "px";
  }

  function updatePlayBtn() { document.getElementById("btn-play").textContent = playing ? "Pause" : "Play"; }
  function tick(ts) {
    if (playing) {
      if (lastTs == null) lastTs = ts;
      const dt = ((ts - lastTs) / 1000) * speed;
      lastTs = ts;
      let next = currentT + dt;
      if (next >= DUR) {
        if (loop) next = next % DUR;
        else { next = DUR; playing = false; updatePlayBtn(); }
      }
      seek(next);
    } else {
      lastTs = null;
    }
    requestAnimationFrame(tick);
  }

  document.getElementById("btn-play").onclick = () => { playing = !playing; updatePlayBtn(); };
  document.getElementById("btn-prev").onclick = () => { playing = false; updatePlayBtn(); seek(Math.max(0, currentT - 1 / FPS)); };
  document.getElementById("btn-next").onclick = () => { playing = false; updatePlayBtn(); seek(Math.min(DUR, currentT + 1 / FPS)); };
  document.getElementById("sel-speed").onchange = (e) => { speed = Number(e.target.value) || 1; };
  document.getElementById("btn-loop").onclick = (e) => { loop = !loop; e.target.classList.toggle("active", loop); e.target.textContent = loop ? "Loop: ON" : "Loop: OFF"; };
  document.getElementById("btn-safe").onclick = (e) => { const on = document.getElementById("safe-overlay").classList.toggle("show"); e.target.classList.toggle("active", on); };
  scrubber.oninput = (e) => { playing = false; updatePlayBtn(); seek(Number(e.target.value) / FPS); };
  window.addEventListener("keydown", (e) => {
    if (e.code === "Space") { e.preventDefault(); playing = !playing; updatePlayBtn(); }
    else if (e.code === "ArrowLeft") { e.preventDefault(); playing = false; updatePlayBtn(); seek(Math.max(0, currentT - 1 / FPS)); }
    else if (e.code === "ArrowRight") { e.preventDefault(); playing = false; updatePlayBtn(); seek(Math.min(DUR, currentT + 1 / FPS)); }
  });
  window.addEventListener("resize", fitStage);
  window.__skSeek = seek;
  fitStage();
  seek(0);
  requestAnimationFrame(tick);
})();
</script>
</body>
</html>
"""


def write_preview_html(
    spec: dict[str, Any],
    out_path: str | Path,
    *,
    asset_uris: dict[str, str] | None = None,
    font_css: str = "",
    title: str = "Skilland Motion Preview",
) -> Path:
    """Write a zero-dependency single-file interactive timeline preview HTML to `out_path`."""
    bound = _bind_spec_assets(spec, asset_uris or {})
    # Escape closing script tags inside embedded JSON defensively.
    spec_json = json.dumps(bound, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    doc = (
        _PREVIEW_TEMPLATE
        .replace("__TITLE__", html_lib.escape(title))
        .replace("__FONT_CSS__", font_css or "")
        .replace("__USER_CSS__", str(spec.get("css") or ""))
        .replace("__SPEC_JSON__", spec_json)
    )
    dest = Path(out_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(doc, encoding="utf-8", newline="\n")
    return dest


# ---------------------------------------------------------------------------
# Stage 3: Deterministic Local seek(t) Frame Compositor -> FFmpeg MP4
# ---------------------------------------------------------------------------

def _extract_exact_rgba(on_black: Image.Image, on_white: Image.Image) -> Image.Image:
    """Exact difference matting from identical layer rendered over #000000 and #FFFFFF.

    Uses Pillow C-level channel operations (ImageChops + ImageMath) for fast 1080p/4K extraction.
    For foreground F and alpha a in [0, 1]:
        C_black = a * F, C_white = a * F + (1 - a) * 255
        => a = 255 - mean(C_white - C_black), F = clamp(255 * C_black / max(1, a))
    """
    b_rgb = on_black.convert("RGB")
    w_rgb = on_white.convert("RGB")
    br, bg, bb = b_rgb.split()
    wr, wg, wb = w_rgb.split()
    dr = ImageChops.subtract(wr, br)
    dg = ImageChops.subtract(wg, bg)
    db = ImageChops.subtract(wb, bb)
    a_ch = ImageMath.lambda_eval(
        lambda d: d["convert"](d["max"](d["min"](255 - (d["dr"] + d["dg"] + d["db"]) / 3, 255), 0), "L"),
        dr=dr, dg=dg, db=db,
    )
    r_ch = ImageMath.lambda_eval(
        lambda d: d["convert"](d["min"](d["b"] * 255 / d["max"](d["a"], 1), 255), "L"),
        b=br, a=a_ch,
    )
    g_ch = ImageMath.lambda_eval(
        lambda d: d["convert"](d["min"](d["b"] * 255 / d["max"](d["a"], 1), 255), "L"),
        b=bg, a=a_ch,
    )
    b_ch = ImageMath.lambda_eval(
        lambda d: d["convert"](d["min"](d["b"] * 255 / d["max"](d["a"], 1), 255), "L"),
        b=bb, a=a_ch,
    )
    return Image.merge("RGBA", (r_ch, g_ch, b_ch, a_ch))


def _apply_layer_transform(
    layer_img: Image.Image,
    state: dict[str, Any],
    width: int,
    height: int,
) -> Image.Image | None:
    """Apply clipInset, scale, rotate, translate (x, y), and opacity to a WxH RGBA layer."""
    opacity = float(state.get("opacity", 1.0))
    if opacity <= 0.002:
        return None
    img = layer_img

    ct, cr, cb, cl = state.get("clipInset") or [0.0, 0.0, 0.0, 0.0]
    if ct > 0.01 or cr > 0.01 or cb > 0.01 or cl > 0.01:
        x0 = max(0, min(width, int(round(width * cl / 100.0))))
        y0 = max(0, min(height, int(round(height * ct / 100.0))))
        x1 = max(x0, min(width, int(round(width * (100.0 - cr) / 100.0))))
        y1 = max(y0, min(height, int(round(height * (100.0 - cb) / 100.0))))
        if x1 <= x0 or y1 <= y0:
            return None
        clipped = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        clipped.paste(img.crop((x0, y0, x1, y1)), (x0, y0))
        img = clipped

    scale = float(state.get("scale", 1.0))
    rotate = float(state.get("rotate", 0.0))
    dx = float(state.get("x", 0.0))
    dy = float(state.get("y", 0.0))

    if abs(scale - 1.0) > 1e-4 or abs(rotate) > 1e-3 or abs(dx) > 0.1 or abs(dy) > 0.1:
        # Affine inverse transform around canvas center (width/2, height/2)
        cx, cy = width / 2.0, height / 2.0
        rad = math.radians(-rotate)
        inv_s = 1.0 / max(1e-4, scale)
        cos_a = math.cos(rad) * inv_s
        sin_a = math.sin(rad) * inv_s
        a = cos_a
        b = -sin_a
        d = sin_a
        e = cos_a
        c = cx - a * (cx + dx) - b * (cy + dy)
        f = cy - d * (cx + dx) - e * (cy + dy)
        img = img.transform(
            (width, height),
            Image.Transform.AFFINE,
            (a, b, c, d, e, f),
            resample=Image.Resampling.BICUBIC,
            fillcolor=(0, 0, 0, 0),
        )

    if opacity < 0.998:
        r, g, b_ch, a_ch = img.split()
        a_ch = a_ch.point(lambda v: int(round(v * opacity)))
        img = Image.merge("RGBA", (r, g, b_ch, a_ch))
    return img


def _render_plate(
    browser: sk_browser.Browser,
    html_body: str,
    css: str,
    width: int,
    height: int,
    work_dir: Path,
    stem: str,
    *,
    lang: str = "en",
    fonts: list[dict[str, Any]] | None = None,
    bg_hex: str | None = None,
) -> Image.Image:
    bg_rule = f"html,body{{background:{bg_hex}!important;margin:0;padding:0;width:{width}px;height:{height}px;overflow:hidden;}}" if bg_hex else f"html,body{{margin:0;padding:0;width:{width}px;height:{height}px;overflow:hidden;}}"
    page = sk_browser.page_html(
        f'<div style="position:relative;width:{width}px;height:{height}px;overflow:hidden;">{html_body}</div>',
        css=bg_rule + "\n" + css,
        lang=lang,
        fonts=fonts or [],
    )
    html_path = work_dir / f"{stem}.html"
    png_path = work_dir / f"{stem}.png"
    html_path.write_text(page, encoding="utf-8")
    browser.screenshot(html_path, png_path, width, height)
    with Image.open(png_path) as im:
        im.load()
        return im.convert("RGBA")


def render_timeline(
    spec: dict[str, Any],
    out_mp4: str | Path,
    *,
    browser: sk_browser.Browser,
    ffmpeg: sk_ffmpeg.FFmpeg,
    work_dir: str | Path,
    asset_uris: dict[str, str] | None = None,
    font_plan: Any = None,
    lang: str = "en",
    crf: int = 18,
    preset: str = "medium",
    keyframe_pngs_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Deterministically render `spec` at `t = frame / fps` into H.264 MP4."""
    bound = _bind_spec_assets(spec, asset_uris or {})
    width = int(bound["width"])
    height = int(bound["height"])
    fps = float(bound["fps"])
    duration = float(bound["duration"])
    total_frames = max(1, int(round(duration * fps)))
    user_css = str(bound.get("css") or "")
    font_css = font_plan.css() if font_plan is not None and hasattr(font_plan, "css") else ""
    font_specs = sk_browser.font_specs(font_plan) if font_plan is not None else []
    full_css = (font_css + "\n" + user_css).strip()

    plates_dir = Path(work_dir) / "motion-plates"
    plates_dir.mkdir(parents=True, exist_ok=True)
    bg_default = str(bound.get("background") or "#000000")

    # Step A: Render each scene's static background + exact-alpha overlay layers ONCE via headless Chrome.
    prepared_scenes: list[dict[str, Any]] = []
    for s_idx, scene in enumerate(bound.get("scenes") or []):
        sid = str(scene.get("id") or f"s{s_idx:02d}")
        bg_img = _render_plate(
            browser,
            str(scene.get("bgHtml") or ""),
            full_css,
            width,
            height,
            plates_dir,
            f"{s_idx:02d}-{sid}-bg",
            lang=lang,
            fonts=font_specs,
            bg_hex=bg_default,
        ).convert("RGBA")

        layer_plates = []
        for l_idx, layer in enumerate(scene.get("layers") or []):
            lid = str(layer.get("id") or f"l{l_idx:02d}")
            l_html = str(layer.get("html") or "")
            if layer.get("opaque"):
                rgba = _render_plate(
                    browser, l_html, full_css, width, height, plates_dir,
                    f"{s_idx:02d}-{sid}-{l_idx:02d}-{lid}", lang=lang, fonts=font_specs, bg_hex=bg_default,
                )
            else:
                on_b = _render_plate(
                    browser, l_html, full_css, width, height, plates_dir,
                    f"{s_idx:02d}-{sid}-{l_idx:02d}-{lid}-b", lang=lang, fonts=font_specs, bg_hex="#000000",
                )
                on_w = _render_plate(
                    browser, l_html, full_css, width, height, plates_dir,
                    f"{s_idx:02d}-{sid}-{l_idx:02d}-{lid}-w", lang=lang, fonts=font_specs, bg_hex="#ffffff",
                )
                rgba = _extract_exact_rgba(on_b, on_w)
            layer_plates.append({
                "id": lid,
                "image": rgba,
                "keyframes": layer.get("keyframes") or [],
            })

        prepared_scenes.append({
            "id": sid,
            "start": float(scene.get("start") or 0.0),
            "end": float(scene.get("end") or 0.0),
            "scene": scene,
            "bg": bg_img,
            "layers": layer_plates,
        })

    # Optional: capture representative mid-scene PNGs for visual QA / 16:10 cover assembly
    kf_dir = Path(keyframe_pngs_dir) if keyframe_pngs_dir else None
    if kf_dir:
        kf_dir.mkdir(parents=True, exist_ok=True)
    capture_frames: dict[int, str] = {}
    if kf_dir:
        for idx, ps in enumerate(prepared_scenes):
            mid_t = ps["start"] + (ps["end"] - ps["start"]) * 0.65
            mid_f = min(total_frames - 1, max(0, int(round(mid_t * fps))))
            capture_frames[mid_f] = f"scene-{idx + 1:02d}-{ps['id']}.png"

    # Step B: Deterministic frame loop t = frame / fps -> raw RGB24 -> FFmpeg H.264 MP4
    canvas_bg = Image.new("RGBA", (width, height), (0, 0, 0, 255))
    saved_keyframes: list[str] = []
    with ffmpeg.encoder(out_mp4, width, height, fps, crf=crf, preset=preset) as enc:
        for frame_idx in range(total_frames):
            t = frame_idx / fps
            frame_img = canvas_bg.copy()
            for idx, ps in enumerate(prepared_scenes):
                is_last = idx == len(prepared_scenes) - 1
                if not (ps["start"] <= t < ps["end"] or (is_last and ps["start"] <= t <= ps["end"])):
                    continue
                lt = max(0.0, t - ps["start"])
                sdur = max(1e-6, ps["end"] - ps["start"])
                scene_comp = ps["bg"].copy()
                for lp in ps["layers"]:
                    st = eval_track(lp["keyframes"], lt)
                    transformed = _apply_layer_transform(lp["image"], st, width, height)
                    if transformed is not None:
                        scene_comp.alpha_composite(transformed)
                tr = eval_transition(ps["scene"], lt, sdur, width, height)
                if tr["opacity"] < 0.998 or abs(tr["dx"]) > 0.1 or abs(tr["dy"]) > 0.1 or abs(tr["scale"] - 1.0) > 1e-4:
                    scene_comp = _apply_layer_transform(
                        scene_comp,
                        {"x": tr["dx"], "y": tr["dy"], "scale": tr["scale"], "rotate": 0.0, "opacity": tr["opacity"]},
                        width,
                        height,
                    )
                if scene_comp is not None:
                    frame_img.alpha_composite(scene_comp)
                break
            rgb = frame_img.convert("RGB")
            if kf_dir and frame_idx in capture_frames:
                dest = kf_dir / capture_frames[frame_idx]
                rgb.save(dest, "PNG")
                saved_keyframes.append(str(dest))
            enc.write(rgb.tobytes())

    info = ffmpeg.probe(out_mp4)
    return {
        "mp4": str(Path(out_mp4)),
        "width": width,
        "height": height,
        "fps": fps,
        "frames": total_frames,
        "duration": info.get("duration"),
        "keyframes": saved_keyframes,
    }
