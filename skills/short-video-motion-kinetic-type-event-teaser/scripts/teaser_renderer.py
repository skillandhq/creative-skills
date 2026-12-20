"""Local thin-shell deterministic seek(t) renderer & interactive previewer for VID-164.

Strictly local execution (never runs on Skilland server):
  - Hydrates `data-asset-id` slots strictly via `sk_assets.bind_asset_slots` (HTMLParser + is_relative_to).
  - Emits zero-dependency single-file offline interactive `preview.html`:
      * Scrub timeline (0s..duration), Play/Pause, -1f/+1f, 0.5x/1x/1.5x, Beat 01..05 jumps
      * Live 3-mood switcher (Config Obsidian Volt / Keynote Ivory Ink / Festival Vermilion Cream)
      * Live 3-ratio switcher (16:9 / 9:16 / 1:1)
      * Inspect Cover Still, Event Fact Sheet (100% parity audit), Storyboard, and Lint Audit
  - Renders `cover.png` via headless Chrome/Edge.
  - Renders `event-teaser.mp4` (14–20s, 30fps H.264 BT.709 `yuv420p` `+faststart`, default silent)
    via deterministic `seek(t)` Chrome-plate + Pillow + FFmpeg compositing:
      * Precision mask-reveal upward slides + rhythmic scale-snap pops
      * Continuous kinetic marquee ribbons
      * Alternating horizontal slide-in agenda cards
      * Architectural split-line kinetic wipe transitions (<= 2.5 Hz photosensitive safe)
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import html as html_lib
import json
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

import sk_assets
import sk_browser
import sk_ffmpeg
import sk_motion

_INTERACTIVE_PREVIEW_HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>__TITLE__ — Kinetic Type Event Teaser Preview</title>
<style>
  :root { --ui-bg: #0c0f14; --ui-panel: #141922; --ui-line: #273142; --ui-fg: #f1f5f9; --ui-muted: #94a3b8; --ui-accent: #d2ff37; --ui-on-accent: #090c06; }
  * { box-sizing: border-box; }
  html, body { margin: 0; padding: 0; background: var(--ui-bg); color: var(--ui-fg); font-family: system-ui, -apple-system, "Segoe UI", sans-serif; height: 100%; overflow: hidden; }
  .app { display: grid; grid-template-rows: 54px 1fr auto; height: 100vh; }
  .topbar { display: flex; align-items: center; justify-content: space-between; padding: 0 16px; background: var(--ui-panel); border-bottom: 1px solid var(--ui-line); font-size: 13px; gap: 12px; }
  .topbar .left { display: flex; align-items: center; gap: 8px; min-width: 0; flex-wrap: wrap; }
  .topbar .title { font-weight: 800; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 240px; }
  .tabs { display: flex; gap: 5px; flex-wrap: wrap; }
  .stage-wrap { display: flex; align-items: center; justify-content: center; padding: 14px; overflow: hidden; position: relative; }
  .stage-shell { position: relative; box-shadow: 0 26px 68px rgba(0,0,0,0.68); border-radius: 6px; overflow: hidden; background: #090b10; }
  .stage { position: relative; transform-origin: top left; overflow: hidden; }
  .view-pane { position: absolute; inset: 0; display: none; overflow: hidden; }
  .view-pane.active { display: block; }
  .beat-root { position: absolute; inset: 0; display: none; overflow: hidden; }
  .beat-layer { position: absolute; inset: 0; pointer-events: none; transform-origin: center center; }
  .wipe-curtain { position: absolute; inset: 0; pointer-events: none; z-index: 60; display: none; }
  .guide-overlay { position: absolute; inset: 0; pointer-events: none; z-index: 99; display: none; }
  .guide-overlay.show { display: block; }
  .doc-pane { position: absolute; inset: 0; overflow-y: auto; padding: 28px 34px; background: #121720; color: #e2e8f0; font-size: 15px; line-height: 1.55; }
  .doc-pane pre { white-space: pre-wrap; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 14px; margin: 0; }
  .fact-table { width: 100%; border-collapse: collapse; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 13px; }
  .fact-table th, .fact-table td { border: 1px solid #2b3647; padding: 9px 11px; text-align: left; }
  .fact-table th { background: #1b2330; color: #f8fafc; position: sticky; top: 0; }
  .fact-ok { color: #34d399; font-weight: 800; }
  .controls { background: var(--ui-panel); border-top: 1px solid var(--ui-line); padding: 10px 16px 12px; display: flex; flex-direction: column; gap: 8px; }
  .row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  button, select { background: #202938; color: var(--ui-fg); border: 1px solid #334155; border-radius: 5px; padding: 6px 10px; font-size: 12px; cursor: pointer; }
  button:hover, select:hover { border-color: var(--ui-accent); }
  button.primary { background: var(--ui-accent); color: var(--ui-on-accent); border-color: var(--ui-accent); font-weight: 800; }
  button.chip.active { border-color: var(--ui-accent); color: #ffffff; background: rgba(210,255,55,0.18); }
  .scrubber { flex: 1; min-width: 180px; accent-color: var(--ui-accent); cursor: pointer; }
  .hud { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; color: var(--ui-muted); min-width: 240px; text-align: right; }
__FONT_CSS__
__USER_CSS__
</style>
</head>
<body>
<div class="app">
  <div class="topbar">
    <div class="left">
      <div class="title">__TITLE__</div>
      <div class="tabs">
        <button id="tab-motion" class="chip active">Timeline</button>
        <button id="tab-cover" class="chip">Cover</button>
        <button id="tab-facts" class="chip">Fact Audit</button>
        <button id="tab-sb" class="chip">Storyboard</button>
        <button id="tab-lint" class="chip">Lint Audit</button>
      </div>
      <select id="sel-mood" title="Stage Mood">
        <option value="config-obsidian-volt">Mood: Obsidian Volt</option>
        <option value="keynote-ivory-ink">Mood: Keynote Ivory Ink</option>
        <option value="festival-vermilion-cream">Mood: Festival Vermilion</option>
      </select>
      <select id="sel-ratio" title="Aspect Ratio">
        <option value="16:9">Ratio: 16:9 (1920x1080)</option>
        <option value="9:16">Ratio: 9:16 (1080x1920)</option>
        <option value="1:1">Ratio: 1:1 (1080x1080)</option>
      </select>
    </div>
    <div class="hud" id="meta-dim">__META_DIM__</div>
  </div>
  <div class="stage-wrap" id="stage-wrap">
    <div class="stage-shell" id="stage-shell">
      <div class="stage" id="stage">
        <div class="view-pane active" id="pane-motion"></div>
        <div class="view-pane" id="pane-cover">__COVER_HTML__</div>
        <div class="view-pane" id="pane-facts"><div class="doc-pane">__FACT_TABLE_HTML__</div></div>
        <div class="view-pane" id="pane-sb"><div class="doc-pane"><pre>__STORYBOARD_TEXT__</pre></div></div>
        <div class="view-pane" id="pane-lint"><div class="doc-pane"><pre>__LINT_TEXT__</pre></div></div>
        <div class="wipe-curtain" id="wipe-curtain"></div>
        <div class="guide-overlay" id="guide-overlay"></div>
      </div>
    </div>
  </div>
  <div class="controls">
    <div class="row">
      <button id="btn-play" class="primary">Play</button>
      <button id="btn-prev">-1f</button>
      <button id="btn-next">+1f</button>
      <select id="sel-speed">
        <option value="0.5">0.5x</option>
        <option value="1" selected>1.0x</option>
        <option value="1.5">1.5x</option>
      </select>
      <button id="btn-loop" class="chip active">Loop: ON</button>
      <span id="beat-jumps" style="display:inline-flex;gap:5px;flex-wrap:wrap;"></span>
      <button id="btn-guides" class="chip">Safe Zones: OFF</button>
      <input id="scrubber" class="scrubber" type="range" min="0" max="100" value="0" />
      <div class="hud" id="hud">0.00s / 0.00s</div>
    </div>
  </div>
</div>
<script>
(function() {
  const DATA = __DATA_JSON__;
  const stage = document.getElementById("stage");
  const shell = document.getElementById("stage-shell");
  const wrap = document.getElementById("stage-wrap");
  const paneMotion = document.getElementById("pane-motion");
  const wipeCurtain = document.getElementById("wipe-curtain");
  const guideOverlay = document.getElementById("guide-overlay");
  const scrubber = document.getElementById("scrubber");
  const hud = document.getElementById("hud");
  const metaDim = document.getElementById("meta-dim");
  const selMood = document.getElementById("sel-mood");
  const selRatio = document.getElementById("sel-ratio");
  const beatJumps = document.getElementById("beat-jumps");

  let activeRatio = DATA.activeRatio;
  let TL = DATA.timelines[activeRatio];
  let beatNodes = [];
  let currentT = 0, playing = false, speed = 1, loop = true, lastTs = null;

  selMood.value = DATA.activeMood;
  selRatio.value = activeRatio;

  function easeOutCubic(u) { const k = Math.max(0, Math.min(1, u)); return 1 - Math.pow(1 - k, 3); }
  function easeOutBack(u) {
    const k = Math.max(0, Math.min(1, u));
    const c1 = 1.45, c3 = c1 + 1;
    return 1 + c3 * Math.pow(k - 1, 3) + c1 * Math.pow(k - 1, 2);
  }

  function applyMood(mid) {
    const tok = (DATA.moodTokens || {})[mid];
    if (!tok) return;
    Object.keys(tok).forEach(k => { if (k.startsWith("--")) document.documentElement.style.setProperty(k, tok[k]); });
    wipeCurtain.style.background = tok["--kt-wipe"] || "#D2FF37";
  }

  function mountTimeline(ratioKey) {
    activeRatio = ratioKey;
    TL = DATA.timelines[ratioKey];
    paneMotion.innerHTML = "";
    beatJumps.innerHTML = "";
    guideOverlay.innerHTML = TL.safeZoneSvg || "";
    const totalFrames = Math.max(1, Math.round(TL.duration * TL.fps));
    scrubber.max = String(totalFrames - 1);
    metaDim.textContent = `${TL.width}x${TL.height} (${TL.ratio}) · ${TL.fps}fps · ${TL.duration.toFixed(2)}s · ${TL.beatHz.toFixed(2)}Hz`;

    beatNodes = TL.beats.map((b, bIdx) => {
      const root = document.createElement("div");
      root.className = "beat-root";
      const mk = (html) => { const d = document.createElement("div"); d.className = "beat-layer"; d.innerHTML = html || ""; root.appendChild(d); return d; };
      const bg = mk(b.bgHtml);
      const node = { b, root, bg, isLast: bIdx === TL.beats.length - 1 };

      if (b.type === "opener") {
        node.lines = (b.linePlates || []).map(lp => ({ el: mk(lp.html), meta: lp }));
        node.sub = { el: mk((b.subPlate || {}).html), meta: b.subPlate || {} };
        node.marqueeWrap = mk((b.marquee || {}).html);
        node.marqueeTrack = node.marqueeWrap.querySelector("[data-marquee]");
      } else if (b.type === "highlights") {
        node.head = mk(b.headHtml);
        node.stats = (b.statPlates || []).map(sp => ({ el: mk(sp.html), meta: sp }));
        node.pills = { el: mk((b.pillsPlate || {}).html), meta: b.pillsPlate || {} };
      } else if (b.type === "lineup") {
        node.head = mk(b.headHtml);
        node.cards = (b.cardPlates || []).map(cp => ({ el: mk(cp.html), meta: cp }));
      } else if (b.type === "datetime") {
        node.date = { el: mk((b.datePlate || {}).html), meta: b.datePlate || {} };
        node.tz = { el: mk((b.tzPlate || {}).html), meta: b.tzPlate || {} };
        node.venue = { el: mk((b.venuePlate || {}).html), meta: b.venuePlate || {} };
        node.marqueeWrap = mk((b.marquee || {}).html);
        node.marqueeTrack = node.marqueeWrap.querySelector("[data-marquee]");
      } else if (b.type === "cta") {
        node.title = { el: mk((b.titlePlate || {}).html), meta: b.titlePlate || {} };
        node.cta = { el: mk((b.ctaPlate || {}).html), meta: b.ctaPlate || {} };
        node.qr = { el: mk((b.qrPlate || {}).html), meta: b.qrPlate || {} };
      }
      node.cap = mk((b.caption || {}).html || "");
      paneMotion.appendChild(root);

      const jb = document.createElement("button");
      jb.className = "chip";
      jb.textContent = "Beat 0" + b.beatIndex;
      jb.onclick = () => { setView("motion"); playing = false; updatePlayBtn(); seek(b.start + Math.min(1.9, b.duration * 0.65)); };
      beatJumps.appendChild(jb);
      return node;
    });

    fitStage();
    seek(Math.min(TL.duration, currentT));
  }

  function seek(t) {
    const DUR = TL.duration, FPS = TL.fps;
    const TOTAL = Math.max(1, Math.round(DUR * FPS));
    currentT = Math.max(0, Math.min(DUR, t));
    const frame = Math.min(TOTAL - 1, Math.max(0, Math.floor(currentT * FPS + 1e-6)));
    scrubber.value = String(frame);
    let activeId = "";
    const wipeSec = TL.wipeSec || 0.28;
    let wipeActive = false;

    beatNodes.forEach((node, idx) => {
      const b = node.b;
      const active = (currentT >= b.start && currentT < b.end) || (node.isLast && currentT >= b.start);
      node.root.style.display = active ? "block" : "none";
      if (!active) return;
      activeId = b.id;
      const lt = Math.max(0, currentT - b.start);

      if (b.type === "opener") {
        node.lines.forEach(({ el, meta }) => {
          const u = lt < meta.revealSec ? 0 : (lt - meta.revealSec) / Math.max(0.05, meta.animDur);
          const ec = easeOutCubic(u);
          const sc = u <= 0 ? 0.94 : (0.94 + 0.06 * easeOutBack(u));
          el.style.opacity = Math.min(1, ec * 1.4).toFixed(4);
          el.style.transform = `translateY(${((1 - ec) * 58).toFixed(2)}px) scale(${sc.toFixed(4)})`;
          el.style.clipPath = ec >= 0.99 ? "none" : `inset(0% 0% ${((1 - ec) * 24).toFixed(2)}% 0%)`;
        });
        const su = lt < (node.sub.meta.revealSec || 0.9) ? 0 : easeOutCubic((lt - (node.sub.meta.revealSec || 0.9)) / 0.34);
        node.sub.el.style.opacity = su.toFixed(4);
        node.sub.el.style.transform = `translateX(${((1 - su) * -32).toFixed(2)}px)`;
        if (node.marqueeTrack) {
          const shift = -((lt * (b.marquee.speedPx || 115)) % 900);
          node.marqueeTrack.style.transform = `translateX(${shift.toFixed(2)}px)`;
        }
      } else if (b.type === "highlights") {
        const hu = easeOutCubic(lt / 0.32);
        node.head.style.opacity = hu.toFixed(4);
        node.head.style.transform = `translateY(${((1 - hu) * 24).toFixed(2)}px)`;
        node.stats.forEach(({ el, meta }) => {
          const u = lt < meta.revealSec ? 0 : (lt - meta.revealSec) / Math.max(0.05, meta.animDur);
          const ec = easeOutCubic(u);
          const sc = u <= 0 ? 0.85 : (0.85 + 0.15 * easeOutBack(u));
          el.style.opacity = Math.min(1, ec * 1.5).toFixed(4);
          el.style.transform = `scale(${sc.toFixed(4)}) translateY(${((1 - ec) * 22).toFixed(2)}px)`;
        });
        const pu = lt < (node.pills.meta.revealSec || 1.2) ? 0 : easeOutCubic((lt - (node.pills.meta.revealSec || 1.2)) / 0.36);
        node.pills.el.style.opacity = pu.toFixed(4);
        node.pills.el.style.transform = `translateY(${((1 - pu) * 26).toFixed(2)}px)`;
      } else if (b.type === "lineup") {
        const hu = easeOutCubic(lt / 0.30);
        node.head.style.opacity = hu.toFixed(4);
        node.head.style.transform = `translateY(${((1 - hu) * 22).toFixed(2)}px)`;
        node.cards.forEach(({ el, meta }) => {
          const u = lt < meta.revealSec ? 0 : easeOutCubic((lt - meta.revealSec) / Math.max(0.05, meta.animDur));
          const dx = (1 - u) * (meta.slideDir || -1) * (meta.slidePx || 84);
          el.style.opacity = Math.min(1, u * 1.45).toFixed(4);
          el.style.transform = `translateX(${dx.toFixed(2)}px)`;
        });
      } else if (b.type === "datetime") {
        const du = lt < 0.16 ? 0 : (lt - 0.16) / 0.38;
        const dc = easeOutCubic(du);
        const ds = du <= 0 ? 0.84 : (0.84 + 0.16 * easeOutBack(du));
        node.date.el.style.opacity = Math.min(1, dc * 1.5).toFixed(4);
        node.date.el.style.transform = `scale(${ds.toFixed(4)})`;
        const tu = lt < 0.56 ? 0 : easeOutCubic((lt - 0.56) / 0.34);
        node.tz.el.style.opacity = tu.toFixed(4);
        node.tz.el.style.transform = `translateX(${((1 - tu) * -36).toFixed(2)}px)`;
        const vu = lt < 0.92 ? 0 : easeOutCubic((lt - 0.92) / 0.38);
        node.venue.el.style.opacity = vu.toFixed(4);
        node.venue.el.style.transform = `translateY(${((1 - vu) * 32).toFixed(2)}px)`;
        if (node.marqueeTrack) {
          const shift = -900 + ((lt * (b.marquee.speedPx || 130)) % 900);
          node.marqueeTrack.style.transform = `translateX(${shift.toFixed(2)}px)`;
        }
      } else if (b.type === "cta") {
        const tu = lt < 0.16 ? 0 : easeOutCubic((lt - 0.16) / 0.36);
        node.title.el.style.opacity = tu.toFixed(4);
        node.title.el.style.transform = `translateY(${((1 - tu) * 28).toFixed(2)}px)`;
        const cu = lt < 0.52 ? 0 : (lt - 0.52) / 0.36;
        const cc = easeOutCubic(cu);
        const cs = cu <= 0 ? 0.88 : (0.88 + 0.12 * easeOutBack(cu));
        node.cta.el.style.opacity = Math.min(1, cc * 1.5).toFixed(4);
        node.cta.el.style.transform = `scale(${cs.toFixed(4)})`;
        const qu = lt < 0.78 ? 0 : easeOutCubic((lt - 0.78) / 0.34);
        node.qr.el.style.opacity = qu.toFixed(4);
        node.qr.el.style.transform = `translateX(${((1 - qu) * 44).toFixed(2)}px)`;
      }

      // Split-line kinetic wipe near beat boundary
      const rem = b.duration - lt;
      if (idx < beatNodes.length - 1 && rem < wipeSec * 0.55) {
        const wu = easeOutCubic(1 - Math.max(0, rem) / (wipeSec * 0.55));
        wipeCurtain.style.display = "block";
        wipeCurtain.style.clipPath = `inset(0% ${((1 - wu) * 100).toFixed(2)}% 0% 0%)`;
        wipeActive = true;
      } else if (idx > 0 && lt < wipeSec * 0.55) {
        const wu = easeOutCubic(lt / (wipeSec * 0.55));
        wipeCurtain.style.display = "block";
        wipeCurtain.style.clipPath = `inset(0% 0% 0% ${(wu * 100).toFixed(2)}%)`;
        wipeActive = true;
      }

      const c = b.caption || {};
      node.cap.style.display = (currentT >= (c.start || 0) && currentT <= (c.end || 0)) ? "block" : "none";
    });

    if (!wipeActive) wipeCurtain.style.display = "none";
    hud.textContent = `${currentT.toFixed(2)}s / ${DUR.toFixed(2)}s · f${frame} · ${activeId}`;
  }

  function setView(mode) {
    ["motion", "cover", "facts", "sb", "lint"].forEach(k => {
      document.getElementById("tab-" + k).classList.toggle("active", k === mode);
      document.getElementById("pane-" + k).classList.toggle("active", k === mode);
    });
    fitStage();
  }

  function fitStage() {
    const pad = 24;
    const availW = Math.max(120, wrap.clientWidth - pad);
    const availH = Math.max(120, wrap.clientHeight - pad);
    const W = TL.width, H = TL.height;
    const s = Math.min(availW / W, availH / H, 1);
    stage.style.width = W + "px";
    stage.style.height = H + "px";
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
      if (next >= TL.duration) {
        if (loop) next = next % TL.duration;
        else { next = TL.duration; playing = false; updatePlayBtn(); }
      }
      seek(next);
    } else { lastTs = null; }
    requestAnimationFrame(tick);
  }

  ["motion", "cover", "facts", "sb", "lint"].forEach(k => {
    document.getElementById("tab-" + k).onclick = () => setView(k);
  });
  selMood.onchange = (e) => applyMood(e.target.value);
  selRatio.onchange = (e) => mountTimeline(e.target.value);
  document.getElementById("btn-play").onclick = () => { playing = !playing; updatePlayBtn(); };
  document.getElementById("btn-prev").onclick = () => { playing = false; updatePlayBtn(); seek(Math.max(0, currentT - 1 / TL.fps)); };
  document.getElementById("btn-next").onclick = () => { playing = false; updatePlayBtn(); seek(Math.min(TL.duration, currentT + 1 / TL.fps)); };
  document.getElementById("sel-speed").onchange = (e) => { speed = Number(e.target.value) || 1; };
  document.getElementById("btn-loop").onclick = (e) => { loop = !loop; e.target.classList.toggle("active", loop); e.target.textContent = loop ? "Loop: ON" : "Loop: OFF"; };
  document.getElementById("btn-guides").onclick = (e) => {
    const on = guideOverlay.classList.toggle("show");
    e.target.classList.toggle("active", on);
    e.target.textContent = on ? "Safe Zones: ON" : "Safe Zones: OFF";
  };
  scrubber.oninput = (e) => { playing = false; updatePlayBtn(); seek(Number(e.target.value) / TL.fps); };
  window.addEventListener("resize", fitStage);
  window.__skSeek = seek;
  applyMood(DATA.activeMood);
  mountTimeline(activeRatio);
  seek(1.8);
  requestAnimationFrame(tick);
})();
</script>
</body>
</html>
"""


def _ease_out_cubic(u: float) -> float:
    k = max(0.0, min(1.0, float(u)))
    return 1.0 - (1.0 - k) ** 3


def _ease_out_back(u: float) -> float:
    k = max(0.0, min(1.0, float(u)))
    c1 = 1.45
    c3 = c1 + 1.0
    return 1.0 + c3 * ((k - 1.0) ** 3) + c1 * ((k - 1.0) ** 2)


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = str(hex_color or "#D2FF37").lstrip("#")
    if len(h) != 6:
        return (210, 255, 55)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _bind_timeline(timeline: dict[str, Any], asset_uris: dict[str, str]) -> dict[str, Any]:
    bound = dict(timeline)
    out_beats = []
    for beat in timeline.get("beats") or []:
        bc = dict(beat)
        for key in ("bgHtml", "headHtml"):
            if key in bc:
                bc[key] = sk_assets.bind_asset_slots(str(bc.get(key) or ""), asset_uris, strict=True)
        for list_key in ("linePlates", "statPlates", "cardPlates"):
            if list_key in bc:
                new_list = []
                for item in bc[list_key]:
                    ic = dict(item)
                    ic["html"] = sk_assets.bind_asset_slots(str(ic.get("html") or ""), asset_uris, strict=True)
                    new_list.append(ic)
                bc[list_key] = new_list
        for obj_key in ("subPlate", "pillsPlate", "datePlate", "tzPlate", "venuePlate", "titlePlate", "ctaPlate", "qrPlate", "marquee", "caption"):
            if isinstance(bc.get(obj_key), dict) and "html" in bc[obj_key]:
                oc = dict(bc[obj_key])
                oc["html"] = sk_assets.bind_asset_slots(str(oc.get("html") or ""), asset_uris, strict=True)
                bc[obj_key] = oc
        out_beats.append(bc)
    bound["beats"] = out_beats
    return bound


def _build_fact_table_html(rows: list[dict[str, Any]]) -> str:
    trs = []
    for r in rows:
        trs.append(
            "<tr>"
            f"<td>{html_lib.escape(str(r.get('field') or ''))}</td>"
            f"<td>{html_lib.escape(str(r.get('briefInput') or ''))}</td>"
            f"<td>{html_lib.escape(str(r.get('onScreen') or ''))}</td>"
            f"<td>{html_lib.escape(str(r.get('beat') or ''))}</td>"
            f"<td class=\"fact-ok\">{html_lib.escape(str(r.get('parity') or ''))}</td>"
            "</tr>"
        )
    return (
        "<h2 style=\"margin:0 0 14px 0;font-size:20px;\">Event Fact Sheet &amp; On-Screen Parity Audit</h2>"
        "<table class=\"fact-table\"><thead><tr>"
        "<th>Field</th><th>Brief Input</th><th>On-Screen Rendered</th><th>Beats</th><th>Status</th>"
        "</tr></thead><tbody>"
        + "".join(trs)
        + "</tbody></table>"
    )


def write_preview_html(
    assembled: dict[str, Any],
    out_path: Path,
    *,
    asset_uris: dict[str, str],
    font_css: str = "",
) -> Path:
    meta = assembled["meta"]
    timelines: dict[str, Any] = {}
    bound_main = _bind_timeline(assembled["timeline"], asset_uris)
    timelines[bound_main["ratio"]] = bound_main
    for r_key, alt_tl in (assembled.get("altTimelines") or {}).items():
        timelines[r_key] = _bind_timeline(alt_tl, asset_uris)

    bound_cover = sk_assets.bind_asset_slots(str(assembled["coverHtml"]), asset_uris, strict=True)
    title = f"{meta.get('eventName') or 'Kinetic Event Teaser'} ({meta.get('mood')})"
    meta_dim = (
        f"{meta['width']}x{meta['height']} ({meta['ratio']}) · "
        f"{meta['fps']}fps · {meta['durationSec']:.2f}s · {meta['beatHz']:.2f}Hz"
    )
    data_payload = {
        "activeMood": meta["mood"],
        "activeRatio": meta["ratio"],
        "moodTokens": assembled.get("moodTokens") or {},
        "timelines": timelines,
    }
    fact_html = _build_fact_table_html(assembled.get("eventFactRows") or [])
    page = (
        _INTERACTIVE_PREVIEW_HTML
        .replace("__TITLE__", html_lib.escape(title))
        .replace("__META_DIM__", html_lib.escape(meta_dim))
        .replace("__FONT_CSS__", font_css)
        .replace("__USER_CSS__", str(assembled.get("sharedCss") or ""))
        .replace("__COVER_HTML__", bound_cover)
        .replace("__FACT_TABLE_HTML__", fact_html)
        .replace("__STORYBOARD_TEXT__", html_lib.escape(str(assembled.get("storyboardMd") or "")))
        .replace("__LINT_TEXT__", html_lib.escape(str(assembled.get("lintReportMd") or "")))
        .replace("__DATA_JSON__", json.dumps(data_payload, ensure_ascii=False))
    )
    out_path.write_text(page, encoding="utf-8")
    return out_path


def _render_layer_rgba(
    browser: sk_browser.Browser,
    html_fragment: str,
    full_css: str,
    width: int,
    height: int,
    work_dir: Path,
    stem: str,
    *,
    lang: str,
    font_specs: list[str],
) -> Image.Image:
    plate_b = sk_motion._render_plate(
        browser, html_fragment, full_css, width, height, work_dir, f"{stem}-b",
        lang=lang, fonts=font_specs, bg_hex="#000000",
    ).convert("RGB")
    plate_w = sk_motion._render_plate(
        browser, html_fragment, full_css, width, height, work_dir, f"{stem}-w",
        lang=lang, fonts=font_specs, bg_hex="#FFFFFF",
    ).convert("RGB")
    return sk_motion._extract_exact_rgba(plate_b, plate_w)


def _crop_layer(rgba: Image.Image) -> tuple[Image.Image, tuple[int, int]] | None:
    bbox = rgba.getbbox()
    if not bbox:
        return None
    return rgba.crop(bbox), (bbox[0], bbox[1])


def _paste_kinetic(
    canvas: Image.Image,
    cropped: tuple[Image.Image, tuple[int, int]] | None,
    *,
    dx: int = 0,
    dy: int = 0,
    scale: float = 1.0,
    opacity: float = 1.0,
    reveal_bottom_frac: float = 1.0,
) -> None:
    """Composite a pre-rendered RGBA typography plate with mask-reveal, scale-snap, and offset."""
    if cropped is None or opacity <= 0.01 or reveal_bottom_frac <= 0.01:
        return
    img, (ox, oy) = cropped
    w, h = img.size

    if abs(scale - 1.0) > 0.004:
        nw = max(2, int(round(w * scale)))
        nh = max(2, int(round(h * scale)))
        img = img.resize((nw, nh), Image.Resampling.BILINEAR)
        ox = ox + (w - nw) // 2
        oy = oy + (h - nh) // 2
        w, h = nw, nh

    if reveal_bottom_frac < 0.995:
        vis_h = max(1, int(round(h * min(1.0, reveal_bottom_frac))))
        img = img.crop((0, 0, w, vis_h))

    if opacity < 0.995:
        r, g, b, a = img.split()
        a = a.point(lambda v: int(round(v * opacity)))
        img = Image.merge("RGBA", (r, g, b, a))

    canvas.paste(img, (ox + dx, oy + dy), img)


def _paste_marquee(
    canvas: Image.Image,
    cropped: tuple[Image.Image, tuple[int, int]] | None,
    *,
    shift_px: float,
    canvas_w: int,
) -> None:
    """Seamlessly scroll an overscanned kinetic marquee ribbon horizontally with zero wrap seams."""
    if cropped is None:
        return
    img, (_ox, oy) = cropped
    mw, mh = img.size
    if mw <= 0 or mh <= 0:
        return
    slack = mw - canvas_w
    if slack >= 40:
        # Overscanned marquee strip: shift smoothly inside [0, slack] without any mid-word wrap seam
        if shift_px <= 0:
            x0 = int(round(-shift_px)) % slack
        else:
            x0 = slack - (int(round(shift_px)) % slack)
        strip = img.crop((x0, 0, x0 + canvas_w, mh))
        canvas.paste(strip, (0, oy), strip)
        return
    off = int(round(shift_px)) % mw
    left_part = img.crop((mw - off, 0, mw, mh)) if off > 0 else None
    right_part = img.crop((0, 0, mw - off, mh))
    if left_part is not None:
        canvas.paste(left_part, (0, oy), left_part)
    canvas.paste(right_part, (off, oy), right_part)


def render_cover(
    assembled: dict[str, Any],
    out_dir: Path,
    *,
    browser: sk_browser.Browser,
    work_dir: Path,
    asset_uris: dict[str, str],
    font_plan: Any,
) -> dict[str, Any]:
    meta = assembled["meta"]
    W, H = int(meta["width"]), int(meta["height"])
    lang = str(meta.get("lang") or "en")
    bg_hex = str(assembled["mood"].get("canvasBg") or "#090B10")
    full_css = (font_plan.css() + "\n" + str(assembled.get("sharedCss") or "")).strip()
    font_specs = sk_browser.font_specs(font_plan)

    cdir = work_dir / "cover"
    cdir.mkdir(parents=True, exist_ok=True)
    bound_cover = sk_assets.bind_asset_slots(str(assembled["coverHtml"]), asset_uris, strict=True)
    cover_img = sk_motion._render_plate(
        browser, bound_cover, full_css, W, H, cdir, "cover",
        lang=lang, fonts=font_specs, bg_hex=bg_hex,
    ).convert("RGB")
    cover_img.save(out_dir / "cover.png", "PNG", optimize=True)
    return {"file": "cover.png", "width": W, "height": H}


def render_teaser_video(
    assembled: dict[str, Any],
    out_dir: Path,
    *,
    browser: sk_browser.Browser,
    ffmpeg: sk_ffmpeg.FFmpeg,
    work_dir: Path,
    asset_uris: dict[str, str],
    font_plan: Any,
    music_path: Path | None = None,
    save_keyframes: bool = False,
) -> dict[str, Any]:
    """Deterministic seek(t) 5-beat kinetic typography Chrome-plate + Pillow + FFmpeg renderer."""
    meta = assembled["meta"]
    tl = _bind_timeline(assembled["timeline"], asset_uris)
    W, H = int(tl["width"]), int(tl["height"])
    fps = int(tl["fps"])
    duration = float(tl["duration"])
    total_frames = max(1, int(round(duration * fps)))
    lang = str(meta.get("lang") or "en")
    bg_hex = str(assembled["mood"].get("canvasBg") or "#090B10")
    wipe_rgb = _hex_to_rgb(str(tl.get("wipeColor") or assembled["mood"].get("wipeColor") or "#D2FF37"))
    wipe_sec = float(tl.get("wipeSec") or 0.28)

    full_css = (font_plan.css() + "\n" + str(assembled.get("sharedCss") or "")).strip()
    font_specs = sk_browser.font_specs(font_plan)

    plates_dir = work_dir / "plates"
    plates_dir.mkdir(parents=True, exist_ok=True)

    beats = tl["beats"]
    bg_tasks: list[tuple[str, str]] = []
    rgba_tasks: list[tuple[str, str]] = []

    for b in beats:
        bid = b["id"]
        bg_tasks.append((f"{bid}:bg", b["bgHtml"]))
        if b["type"] == "opener":
            for lp in b.get("linePlates") or []:
                rgba_tasks.append((f"{bid}:line:{lp['index']}", lp["html"]))
            rgba_tasks.append((f"{bid}:sub", b["subPlate"]["html"]))
            rgba_tasks.append((f"{bid}:marquee", b["marquee"]["html"]))
        elif b["type"] == "highlights":
            rgba_tasks.append((f"{bid}:head", b["headHtml"]))
            for sp in b.get("statPlates") or []:
                rgba_tasks.append((f"{bid}:stat:{sp['index']}", sp["html"]))
            rgba_tasks.append((f"{bid}:pills", b["pillsPlate"]["html"]))
        elif b["type"] == "lineup":
            rgba_tasks.append((f"{bid}:head", b["headHtml"]))
            for cp in b.get("cardPlates") or []:
                rgba_tasks.append((f"{bid}:card:{cp['index']}", cp["html"]))
        elif b["type"] == "datetime":
            rgba_tasks.append((f"{bid}:date", b["datePlate"]["html"]))
            rgba_tasks.append((f"{bid}:tz", b["tzPlate"]["html"]))
            rgba_tasks.append((f"{bid}:venue", b["venuePlate"]["html"]))
            rgba_tasks.append((f"{bid}:marquee", b["marquee"]["html"]))
        elif b["type"] == "cta":
            rgba_tasks.append((f"{bid}:title", b["titlePlate"]["html"]))
            rgba_tasks.append((f"{bid}:cta", b["ctaPlate"]["html"]))
            rgba_tasks.append((f"{bid}:qr", b["qrPlate"]["html"]))
        cap_html = str((b.get("caption") or {}).get("html") or "")
        if cap_html.strip():
            rgba_tasks.append((f"{bid}:caption", cap_html))

    def _run_bg(item: tuple[str, str]) -> tuple[str, Image.Image]:
        key, frag = item
        stem = key.replace(":", "-")
        img = sk_motion._render_plate(
            browser, frag, full_css, W, H, plates_dir, stem, lang=lang, fonts=font_specs, bg_hex=bg_hex
        ).convert("RGB")
        return key, img

    def _run_rgba(item: tuple[str, str]) -> tuple[str, Image.Image]:
        key, frag = item
        stem = key.replace(":", "-")
        # Render marquee strips overscanned (W + 960px) so horizontal scrolling has zero mid-word seam
        target_w = (W + 960) if key.endswith(":marquee") else W
        return key, _render_layer_rgba(
            browser, frag, full_css, target_w, H, plates_dir, stem, lang=lang, font_specs=font_specs
        )

    bg_map: dict[str, Image.Image] = {}
    rgba_map: dict[str, Image.Image] = {}
    with ThreadPoolExecutor(max_workers=6) as pool:
        for key, img in pool.map(_run_bg, bg_tasks):
            bg_map[key] = img
        for key, img in pool.map(_run_rgba, rgba_tasks):
            rgba_map[key] = img

    beat_assets: list[dict[str, Any]] = []
    for b in beats:
        bid = b["id"]
        entry: dict[str, Any] = {
            "b": b,
            "bg": bg_map[f"{bid}:bg"],
            "caption": _crop_layer(rgba_map[f"{bid}:caption"]) if f"{bid}:caption" in rgba_map else None,
        }
        if b["type"] == "opener":
            entry["lines"] = [
                {"meta": lp, "crop": _crop_layer(rgba_map[f"{bid}:line:{lp['index']}"])}
                for lp in b.get("linePlates") or []
            ]
            entry["sub"] = {"meta": b["subPlate"], "crop": _crop_layer(rgba_map[f"{bid}:sub"])}
            entry["marquee"] = _crop_layer(rgba_map[f"{bid}:marquee"])
        elif b["type"] == "highlights":
            entry["head"] = _crop_layer(rgba_map[f"{bid}:head"])
            entry["stats"] = [
                {"meta": sp, "crop": _crop_layer(rgba_map[f"{bid}:stat:{sp['index']}"])}
                for sp in b.get("statPlates") or []
            ]
            entry["pills"] = {"meta": b["pillsPlate"], "crop": _crop_layer(rgba_map[f"{bid}:pills"])}
        elif b["type"] == "lineup":
            entry["head"] = _crop_layer(rgba_map[f"{bid}:head"])
            entry["cards"] = [
                {"meta": cp, "crop": _crop_layer(rgba_map[f"{bid}:card:{cp['index']}"])}
                for cp in b.get("cardPlates") or []
            ]
        elif b["type"] == "datetime":
            entry["date"] = {"meta": b["datePlate"], "crop": _crop_layer(rgba_map[f"{bid}:date"])}
            entry["tz"] = {"meta": b["tzPlate"], "crop": _crop_layer(rgba_map[f"{bid}:tz"])}
            entry["venue"] = {"meta": b["venuePlate"], "crop": _crop_layer(rgba_map[f"{bid}:venue"])}
            entry["marquee"] = _crop_layer(rgba_map[f"{bid}:marquee"])
        elif b["type"] == "cta":
            entry["title"] = {"meta": b["titlePlate"], "crop": _crop_layer(rgba_map[f"{bid}:title"])}
            entry["cta"] = {"meta": b["ctaPlate"], "crop": _crop_layer(rgba_map[f"{bid}:cta"])}
            entry["qr"] = {"meta": b["qrPlate"], "crop": _crop_layer(rgba_map[f"{bid}:qr"])}
        beat_assets.append(entry)

    def _compose_beat(ba: dict[str, Any], local_t: float, abs_t: float) -> Image.Image:
        b = ba["b"]
        frame = ba["bg"].copy()

        if b["type"] == "opener":
            for item in ba["lines"]:
                m = item["meta"]
                rs = float(m["revealSec"])
                if local_t >= rs:
                    raw_u = min(1.0, (local_t - rs) / max(0.05, float(m["animDur"])))
                    ec = _ease_out_cubic(raw_u)
                    sc = 0.94 + 0.06 * _ease_out_back(raw_u)
                    _paste_kinetic(
                        frame,
                        item["crop"],
                        dy=int(round((1.0 - ec) * 56.0)),
                        scale=sc,
                        opacity=min(1.0, ec * 1.45),
                        reveal_bottom_frac=0.55 + 0.45 * ec,
                    )
            sm = ba["sub"]["meta"]
            if local_t >= float(sm["revealSec"]):
                su = _ease_out_cubic((local_t - float(sm["revealSec"])) / max(0.05, float(sm["animDur"])))
                _paste_kinetic(frame, ba["sub"]["crop"], dx=int(round((1.0 - su) * -32.0)), opacity=su)
            mq = b.get("marquee") or {}
            speed = float(mq.get("speedPx") or 115.0)
            direction = int(mq.get("direction") or -1)
            _paste_marquee(frame, ba["marquee"], shift_px=direction * speed * local_t, canvas_w=W)

        elif b["type"] == "highlights":
            hu = _ease_out_cubic(local_t / 0.32)
            _paste_kinetic(frame, ba["head"], dy=int(round((1.0 - hu) * 24.0)), opacity=hu)
            for item in ba["stats"]:
                m = item["meta"]
                rs = float(m["revealSec"])
                if local_t >= rs:
                    raw_u = min(1.0, (local_t - rs) / max(0.05, float(m["animDur"])))
                    ec = _ease_out_cubic(raw_u)
                    sc = 0.85 + 0.15 * _ease_out_back(raw_u)
                    _paste_kinetic(
                        frame,
                        item["crop"],
                        dy=int(round((1.0 - ec) * 22.0)),
                        scale=sc,
                        opacity=min(1.0, ec * 1.5),
                    )
            pm = ba["pills"]["meta"]
            if local_t >= float(pm["revealSec"]):
                pu = _ease_out_cubic((local_t - float(pm["revealSec"])) / max(0.05, float(pm["animDur"])))
                _paste_kinetic(frame, ba["pills"]["crop"], dy=int(round((1.0 - pu) * 26.0)), opacity=pu)

        elif b["type"] == "lineup":
            hu = _ease_out_cubic(local_t / 0.30)
            _paste_kinetic(frame, ba["head"], dy=int(round((1.0 - hu) * 22.0)), opacity=hu)
            for item in ba["cards"]:
                m = item["meta"]
                rs = float(m["revealSec"])
                if local_t >= rs:
                    cu = _ease_out_cubic((local_t - rs) / max(0.05, float(m["animDur"])))
                    dx = int(round((1.0 - cu) * int(m.get("slideDir") or -1) * float(m.get("slidePx") or 84)))
                    _paste_kinetic(frame, item["crop"], dx=dx, opacity=min(1.0, cu * 1.45))

        elif b["type"] == "datetime":
            dm = ba["date"]["meta"]
            if local_t >= float(dm["revealSec"]):
                raw_u = min(1.0, (local_t - float(dm["revealSec"])) / max(0.05, float(dm["animDur"])))
                ec = _ease_out_cubic(raw_u)
                sc = 0.84 + 0.16 * _ease_out_back(raw_u)
                _paste_kinetic(frame, ba["date"]["crop"], scale=sc, opacity=min(1.0, ec * 1.5))
            tm = ba["tz"]["meta"]
            if local_t >= float(tm["revealSec"]):
                tu = _ease_out_cubic((local_t - float(tm["revealSec"])) / max(0.05, float(tm["animDur"])))
                _paste_kinetic(frame, ba["tz"]["crop"], dx=int(round((1.0 - tu) * -36.0)), opacity=tu)
            vm = ba["venue"]["meta"]
            if local_t >= float(vm["revealSec"]):
                vu = _ease_out_cubic((local_t - float(vm["revealSec"])) / max(0.05, float(vm["animDur"])))
                _paste_kinetic(frame, ba["venue"]["crop"], dy=int(round((1.0 - vu) * 32.0)), opacity=vu)
            mq = b.get("marquee") or {}
            speed = float(mq.get("speedPx") or 130.0)
            direction = int(mq.get("direction") or 1)
            _paste_marquee(frame, ba["marquee"], shift_px=direction * speed * local_t, canvas_w=W)

        elif b["type"] == "cta":
            tm = ba["title"]["meta"]
            if local_t >= float(tm["revealSec"]):
                tu = _ease_out_cubic((local_t - float(tm["revealSec"])) / max(0.05, float(tm["animDur"])))
                _paste_kinetic(frame, ba["title"]["crop"], dy=int(round((1.0 - tu) * 28.0)), opacity=tu)
            cm = ba["cta"]["meta"]
            if local_t >= float(cm["revealSec"]):
                raw_u = min(1.0, (local_t - float(cm["revealSec"])) / max(0.05, float(cm["animDur"])))
                ec = _ease_out_cubic(raw_u)
                sc = 0.88 + 0.12 * _ease_out_back(raw_u)
                _paste_kinetic(frame, ba["cta"]["crop"], scale=sc, opacity=min(1.0, ec * 1.5))
            qm = ba["qr"]["meta"]
            if local_t >= float(qm["revealSec"]):
                qu = _ease_out_cubic((local_t - float(qm["revealSec"])) / max(0.05, float(qm["animDur"])))
                _paste_kinetic(frame, ba["qr"]["crop"], dx=int(round((1.0 - qu) * 44.0)), opacity=qu)

        cap_meta = b.get("caption") or {}
        if ba["caption"] is not None and float(cap_meta.get("start", 0)) <= abs_t <= float(cap_meta.get("end", 0)):
            _paste_kinetic(frame, ba["caption"], opacity=1.0)

        return frame

    kf_dir = out_dir / "keyframes"
    if save_keyframes:
        kf_dir.mkdir(parents=True, exist_ok=True)
    kf_targets: dict[int, str] = {}
    for ba in beat_assets:
        b = ba["b"]
        f_idx = min(total_frames - 1, max(0, int(round((float(b["start"]) + float(b["duration"]) * 0.72) * fps))))
        kf_targets[f_idx] = f"{b['id']}-settled.png"

    mp4_path = out_dir / "event-teaser.mp4"
    raw_mp4 = work_dir / "event-teaser-silent.mp4" if music_path else mp4_path

    def _active_idx(t: float) -> int:
        for i, ba in enumerate(beat_assets):
            b = ba["b"]
            if (float(b["start"]) <= t < float(b["end"])) or (i == len(beat_assets) - 1 and t >= float(b["start"])):
                return i
        return len(beat_assets) - 1

    half_wipe = max(0.06, wipe_sec * 0.55)
    with ffmpeg.encoder(raw_mp4, W, H, fps, crf=19, preset="medium") as writer:
        for f_idx in range(total_frames):
            t = f_idx / float(fps)
            idx = _active_idx(t)
            ba = beat_assets[idx]
            b = ba["b"]
            local_t = max(0.0, t - float(b["start"]))
            frame = _compose_beat(ba, local_t, t)

            # Split-line architectural kinetic wipe curtain between beats
            rem = float(b["duration"]) - local_t
            if idx < len(beat_assets) - 1 and rem < half_wipe:
                wu = _ease_out_cubic(1.0 - max(0.0, rem) / half_wipe)
                bar_w = int(round(W * wu))
                if bar_w > 0:
                    draw = ImageDraw.Draw(frame)
                    draw.rectangle((0, 0, bar_w, H), fill=wipe_rgb)
            elif idx > 0 and local_t < half_wipe:
                wu = _ease_out_cubic(local_t / half_wipe)
                start_x = int(round(W * wu))
                if start_x < W:
                    draw = ImageDraw.Draw(frame)
                    draw.rectangle((start_x, 0, W, H), fill=wipe_rgb)

            if save_keyframes and f_idx in kf_targets:
                frame.save(kf_dir / kf_targets[f_idx], "PNG", optimize=True)
            writer.write(frame.tobytes())

    if music_path is not None:
        ffmpeg.add_audio(raw_mp4, music_path, mp4_path)

    return {
        "file": "event-teaser.mp4",
        "width": W,
        "height": H,
        "fps": fps,
        "durationSec": duration,
        "frames": total_frames,
        "silent": music_path is None,
        "bytes": mp4_path.stat().st_size,
    }
