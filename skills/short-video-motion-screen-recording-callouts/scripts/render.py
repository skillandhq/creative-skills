"""Screen Recording Zoom & Callouts: turn a screen recording into a step-by-step tutorial video.

Commands, in the order an Agent uses them:
  --check-env                       offline tool check (Python, FFmpeg, FFprobe, Chrome/Edge, fonts)
  --inspect RECORDING   size, length, scene changes and gridded frames for reading target boxes
  --mask-preview BRIEF  frames with the confirmed masks applied, for the user to approve
  --plan BRIEF          step table, camera plan and captions only (no video; needs no FFmpeg)
  --render BRIEF        MP4 for each canvas, SRT, step cards, overview, help.md, review page
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
from _skill_environment import check_environment  # noqa: E402
import callouts_draw as D  # noqa: E402
import callouts_plan as P  # noqa: E402
import callouts_tools as T  # noqa: E402

SKILL_NAME = "short-video-motion-screen-recording-callouts"
SKILL_VERSION = "0.9.1"
HERE = Path(__file__).resolve().parent
STYLES = HERE.parent / "assets" / "styles"
FPS = P.FPS
SHEET = {"16x9": (2, 2), "9x16": (2, 2)}
CARD = (1920, 1080)


# ---------------------------------------------------------------- small helpers

def say(text: str) -> None:
    enc = sys.stdout.encoding or "utf-8"
    print(text.encode(enc, errors="replace").decode(enc), flush=True)


def warn(text: str) -> None:
    enc = sys.stderr.encoding or "utf-8"
    print(text.encode(enc, errors="replace").decode(enc), file=sys.stderr, flush=True)


def load_style(preset: str) -> dict:
    return json.loads((STYLES / f"{preset}.json").read_text(encoding="utf-8"))


def slugify(text: str) -> str:
    s = re.sub(r"[\W_]+", "-", text.lower()).strip("-")
    return s[:48].strip("-") or "guide"


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=list) + "\n", encoding="utf-8")


def clean_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path, ignore_errors=True)
    path.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------- environment

def find_tools(args) -> dict:
    ffmpeg = T.find_ffmpeg(args.ffmpeg)
    return {"ffmpeg": ffmpeg, "ffprobe": T.find_ffprobe(ffmpeg, args.ffprobe), "browser": T.find_browser(args.browser)}


def environment(args, preset: str, lang: str, need: tuple[str, ...] = ("ffmpeg", "ffprobe", "browser", "fonts")):
    """Offline check of everything the next command needs. Returns (exit code, tools, font roles, fonts)."""
    tools = find_tools(args)
    style = load_style(preset)
    fonts = T.scan_fonts(T.font_dirs(args.fonts_dir)) if "fonts" in need else {}
    roles, font_missing = T.font_plan(style, lang, fonts) if "fonts" in need else ({}, [])
    extra = []
    if "ffprobe" in need and not tools["ffprobe"]:
        extra.append(("FFprobe", "reads size, frame rate, length and rotation of the recording / 读取录屏的尺寸、帧率、时长和旋转"))
    if "browser" in need and not tools["browser"]:
        extra.append(("Google Chrome or Microsoft Edge", "draws every frame, step card and caption in a headless window / "
                      "在无界面窗口里合成每一帧、步骤卡和字幕"))
    extra += font_missing
    reqs = ["ffmpeg-aac"] if "ffmpeg" in need else []
    code = check_environment(reqs, ffmpeg=tools["ffmpeg"] or "ffmpeg", extra_missing=extra)
    return code, tools, roles, fonts


def env_summary(tools: dict, roles: dict) -> str:
    lines = ["Ready / 工具齐全:"]
    for key in ("ffmpeg", "ffprobe", "browser"):
        if tools.get(key):
            lines.append(f"- {key}: {tools[key]}")
    if roles:
        lines.append("- fonts: " + ", ".join(f"{k} = {v}" for k, v in roles.items()))
    return "\n".join(lines)


def fonts_css(roles: dict, fonts: dict, preset: str) -> str:
    css = []
    names = {}
    for role, family in roles.items():
        alias = "R-" + role.replace("_", "-")
        names[role] = alias
        for item in fonts.get(family, []):
            uri = Path(item["file"]).resolve().as_uri()
            css.append(f"@font-face{{font-family:'{alias}';src:url('{uri}');font-weight:{item['weight']};font-display:block}}")
    cjk = f",'{names['cjk']}'" if "cjk" in names else ""
    hand_cjk = f",'{names['cjk_hand']}'" if "cjk_hand" in names else cjk
    display = f"'{names.get('display', names.get('text', 'R-text'))}'{cjk},sans-serif"
    text = f"'{names.get('text', names.get('display', 'R-display'))}'{cjk},sans-serif"
    mono = f"'{names.get('mono', names.get('text', 'R-text'))}'{cjk},monospace"
    hand = f"'{names.get('display', 'R-display')}'{hand_cjk},sans-serif"
    css.append(f":root{{--f-display:{display};--f-text:{text};--f-mono:{mono};--f-hand:{hand}}}")
    return "".join(css)


# ---------------------------------------------------------------- inspect / mask preview

def grid_page(img_uri: str, rec: dict, t: float, width: int, boxes=(), title: str = "") -> tuple[str, int, int]:
    """A frame scaled to `width`, with a 100 px grid in recording pixels and labelled boxes."""
    sc = width / rec["width"]
    height = int(round(rec["height"] * sc)) + 40
    lines = []
    for x in range(100, rec["width"], 100):
        major = x % 500 == 0
        lines.append(f'<line x1="{x * sc:.1f}" y1="40" x2="{x * sc:.1f}" y2="{height}" stroke="rgba(255,0,120,{0.55 if major else 0.28})" '
                     f'stroke-width="{1.4 if major else 0.8}"/>')
        if x % 200 == 0 or major:
            lines.append(f'<text x="{x * sc + 2:.1f}" y="54" font-size="12" fill="#c00060" stroke="#fff" stroke-width="3" '
                         f'paint-order="stroke">{x}</text>')
    for y in range(100, rec["height"], 100):
        major = y % 500 == 0
        yy = 40 + y * sc
        lines.append(f'<line x1="0" y1="{yy:.1f}" x2="{width}" y2="{yy:.1f}" stroke="rgba(0,140,255,{0.55 if major else 0.28})" '
                     f'stroke-width="{1.4 if major else 0.8}"/>')
        if y % 200 == 0 or major:
            lines.append(f'<text x="3" y="{yy - 3:.1f}" font-size="12" fill="#005fb0" stroke="#fff" stroke-width="3" '
                         f'paint-order="stroke">{y}</text>')
    for b in boxes:
        x, y, w, h = b["box"]
        dash = ' stroke-dasharray="10 6"' if b.get("dashed") else ""
        lines.append(f'<rect x="{x * sc:.1f}" y="{40 + y * sc:.1f}" width="{w * sc:.1f}" height="{h * sc:.1f}" fill="none" '
                     f'stroke="{b["color"]}" stroke-width="3"{dash}/>')
        lines.append(f'<text x="{x * sc + 4:.1f}" y="{40 + y * sc - 6:.1f}" font-size="15" font-weight="700" fill="{b["color"]}" '
                     f'stroke="#fff" stroke-width="4" paint-order="stroke">{D.esc(b["label"])}</text>')
    head = (f'<div style="position:absolute;left:0;top:0;width:{width}px;height:40px;background:#111;color:#fff;'
            f'font:600 18px/40px Consolas,monospace;padding-left:12px;box-sizing:border-box">t = {t:.2f} s'
            f'{(" · " + D.esc(title)) if title else ""} · {rec["width"]}×{rec["height"]} px · grid 100 px</div>')
    body = (head + f'<img src="{img_uri}" style="position:absolute;left:0;top:40px;width:{width}px">'
            f'<svg width="{width}" height="{height}" style="position:absolute;left:0;top:0">{"".join(lines)}</svg>')
    doc = (f"<!doctype html><html><head><meta charset='utf-8'><style>html,body{{margin:0;width:{width}px;height:{height}px;"
           f"overflow:hidden;background:#fff}}</style></head><body>{body}</body></html>")
    return doc, width, height


def sample_times(duration: float, every: float, extra: list[float]) -> list[float]:
    times = [round(k * every, 3) for k in range(int(duration / every) + 1) if k * every < duration - 0.05]
    times += [t for t in extra if 0 <= t < duration]
    return sorted(set(round(t, 2) for t in times))


def grab(ffmpeg: str, recording: Path, times: list[float], out_dir: Path, masks=None, rec=None, colour="#000000") -> dict:
    """One pass over the recording; returns {time: jpg path}."""
    out_dir.mkdir(parents=True, exist_ok=True)
    frames = sorted(set(int(round(t * FPS)) for t in times))
    graph, label = T.mask_graph(masks or [], rec, colour)
    expr = "+".join(f"eq(n,{n})" for n in frames)
    graph = f"{graph};[{label}]select='{expr}'[o]"
    T.run([ffmpeg, "-hide_banner", "-nostdin", "-loglevel", "error", "-y", "-i", str(recording), "-filter_complex", graph,
           "-map", "[o]", "-fps_mode", "passthrough", "-q:v", "2", "-start_number", "0", str(out_dir / "g_%04d.jpg")], 3600)
    got = sorted(out_dir.glob("g_*.jpg"))
    by_frame = dict(zip(frames, got))
    return {t: by_frame.get(int(round(t * FPS))) for t in times}


def cmd_inspect(args, tools, recording: Path) -> int:
    if not recording.is_file():
        warn(f"Recording not found / 找不到录屏: {recording}")
        return 1
    rec = T.probe(tools["ffprobe"], recording)
    out = Path(args.out).resolve() if args.out else recording.parent / (recording.stem + "-inspect")
    clean_dir(out)
    work = out / ".work"
    changes = T.scene_changes(tools["ffmpeg"], recording)
    at = [float(v) for v in (args.at or "").replace(" ", "").split(",") if v]
    times = sample_times(rec["duration"], args.every, at)
    grabbed = grab(tools["ffmpeg"], recording, times, work / "raw", rec=rec)
    width = min(1600, rec["width"])
    jobs = []
    pages = []
    for t in times:
        if not grabbed.get(t):
            continue
        doc, w, h = grid_page(grabbed[t].resolve().as_uri(), rec, t, width)
        html = work / f"grid-{t:07.2f}.html"
        html.write_text(doc, encoding="utf-8")
        png = out / f"frame-{t:07.2f}s.png"
        jobs.append((html, png))
        pages.append({"t": t, "file": png.name})
    pids: list[int] = []
    sizes = {}
    for html, png in jobs:
        sizes.setdefault((width, int(round(rec["height"] * width / rec["width"])) + 40), []).append((html, png))
    for size, group in sizes.items():
        T.screenshot_sheets(tools["browser"], group, size, work, args.workers, pids)
    windows = {}
    for preset in P.PRESETS:
        style = load_style(preset)
        for canvas in P.CANVASES:
            lay = style["layout"][canvas]
            win = lay.get("win") or lay.get("plate") or (lay.get("A") or {}).get("plate")
            if win:
                r0, s_max, can = P.zoom_limits(rec, win)
                windows[f"{preset}/{canvas}"] = {"overview_scale": round(r0, 3), "max_scale": round(s_max, 3), "can_zoom": can}
    info = {"recording": str(recording), **rec, "scene_changes": changes, "frames": pages, "frames_inspected": len(pages),
            "zoom": windows, "note": "Boxes are [x, y, w, h] in recording pixels; read them from the 100 px grid."}
    write_json(out / "inspect.json", info)
    if not args.keep_work:
        shutil.rmtree(work, ignore_errors=True)
    (out / "pids.txt").write_text("\n".join(map(str, pids)) + "\n", encoding="utf-8")
    say(f"Recording: {rec['width']}×{rec['height']}, {rec['fps']} fps, {rec['duration']:.2f} s, audio: {'yes' if rec['audio'] else 'no'}")
    say(f"Scene changes (s): {', '.join(f'{c:.2f}' for c in changes[:60]) or 'none found'}")
    say(f"{len(pages)} gridded frames in {out}")
    if not any(v["can_zoom"] for k, v in windows.items() if k.endswith("16x9")):
        say("This recording is too small to zoom into at 16:9; Studio Spotlight will use the magnifier variant.")
    return 0


def mask_rect_at(mask: dict, t: float):
    frames = mask["keyframes"]
    if len(frames) == 1 or t <= frames[0][0]:
        return frames[0][1]
    for (t0, b0), (t1, b1) in zip(frames, frames[1:]):
        if t0 <= t <= t1:
            p = (t - t0) / max(1e-6, t1 - t0)
            w, h = max(b0[2], b1[2]), max(b0[3], b1[3])
            return (P.lerp(b0[0], b1[0], p), P.lerp(b0[1], b1[1], p), w, h)
    return frames[-1][1]


def mask_active(mask: dict, t: float, duration: float) -> bool:
    end = mask["end"] if mask["end"] is not None else duration + 1
    return mask["start"] <= t <= end


def cmd_mask_preview(args, tools, brief: dict, brief_path: Path) -> int:
    rec = T.probe(tools["ffprobe"], brief["recording"])
    problems = P.check_targets(brief["steps"], brief["masks"], rec) if brief["steps"] else []
    if problems:
        raise P.BriefError(problems)
    style = load_style(brief["preset"])
    colour = style["palettes"]["main"]["mask"]
    out = Path(args.out).resolve() if args.out else brief_path.parent / "mask-preview"
    clean_dir(out)
    work = out / ".work"
    extra = []
    for m in brief["masks"]:
        end = m["end"] if m["end"] is not None else rec["duration"] - 0.1
        extra += [m["start"] + 0.05, (m["start"] + end) / 2, end - 0.05]
    times = sample_times(rec["duration"], max(args.every, 1.0), extra)
    grabbed = grab(tools["ffmpeg"], brief["recording"], times, work / "raw", brief["masks"], rec, colour)
    width = min(1600, rec["width"])
    jobs, pages = [], []
    for t in times:
        if not grabbed.get(t):
            continue
        boxes = []
        for m in brief["masks"]:
            if mask_active(m, t, rec["duration"]):
                ok = m["confirmed"]
                boxes.append({"box": mask_rect_at(m, t), "color": "#0a8f3c" if ok else "#d97706", "dashed": not ok,
                              "label": f"{m['index']}. {m['label']} ({m['mode']}{'' if ok else ', NOT confirmed — not applied'})"})
        doc, w, h = grid_page(grabbed[t].resolve().as_uri(), rec, t, width, boxes, "mask preview")
        html = work / f"mask-{t:07.2f}.html"
        html.write_text(doc, encoding="utf-8")
        png = out / f"mask-{t:07.2f}s.png"
        jobs.append((html, png))
        pages.append({"t": t, "file": png.name, "masks": [b["label"] for b in boxes]})
    pids: list[int] = []
    T.screenshot_sheets(tools["browser"], jobs, (width, int(round(rec["height"] * width / rec["width"])) + 40), work,
                        args.workers, pids)
    write_json(out / "mask-preview.json", {"frames": pages, "masks": [
        {"index": m["index"], "label": m["label"], "mode": m["mode"], "confirmed": m["confirmed"], "start": m["start"],
         "end": m["end"]} for m in brief["masks"]]})
    (out / "pids.txt").write_text("\n".join(map(str, pids)) + "\n", encoding="utf-8")
    if not args.keep_work:
        shutil.rmtree(work, ignore_errors=True)
    pending = [m for m in brief["masks"] if not m["confirmed"]]
    say(f"{len(pages)} preview frames in {out}")
    if pending:
        say("Not confirmed, so not applied / 以下候选尚未确认，不会打码: " + "; ".join(m["label"] for m in pending))
    return 0


# ---------------------------------------------------------------- planning (shared by --plan and --render)

def brand(brief: dict, brief_dir: Path) -> dict:
    prof = brief.get("brand_profile")
    if isinstance(prof, str):
        path = Path(prof) if Path(prof).is_absolute() else brief_dir / prof
        if not path.is_file():
            raise P.BriefError([f"brand_profile file not found / 找不到品牌档案: {path}"])
        prof = json.loads(path.read_text(encoding="utf-8"))
        prof["_dir"] = str(path.parent)
    if not isinstance(prof, dict):
        return {}
    out = {}
    accent = prof.get("accent")
    if isinstance(accent, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", accent):
        out["accent"] = accent.upper()
    logo = prof.get("logo")
    if isinstance(logo, str) and logo:
        base = Path(prof.get("_dir") or brief_dir)
        lp = Path(logo) if Path(logo).is_absolute() else base / logo
        if lp.suffix.lower() in (".png", ".svg", ".jpg", ".jpeg", ".webp") and lp.is_file():
            out["logo"] = lp
        else:
            raise P.BriefError([f"brand_profile.logo must be a PNG, SVG, JPEG or WebP file / 品牌 logo 文件不可用: {lp}"])
    return out


def build_context(brief: dict, rec: dict, brand_info: dict) -> dict:
    style = load_style(brief["preset"])
    steps = [dict(s) for s in brief["steps"]]
    P.step_times(steps, rec["duration"])
    srt_cues = None
    if brief["captions"]["mode"] == "srt":
        path = brief["captions"]["srt"]
        if not Path(path).is_file():
            raise P.BriefError([f"captions.srt not found / 找不到字幕文件: {path}"])
        srt_cues = P.parse_srt(Path(path).read_text(encoding="utf-8-sig"))
        if not srt_cues:
            raise P.BriefError(["captions.srt has no cues / 字幕文件里没有可用的字幕"])
    portrait = rec["height"] > rec["width"]
    choices, palettes, cues, notes = {}, {}, {}, []
    for canvas in brief["canvas"]:
        lay = style["layout"][canvas]
        win = lay.get("win")
        can_zoom = P.zoom_limits(rec, win)[2] if win else True
        choice = P.choose(brief, style, canvas, can_zoom, portrait)
        choices[canvas] = choice
        pal = dict(style["palettes"][choice["palette"]])
        if brand_info.get("accent"):
            fixed, changed = P.fit_accent(brand_info["accent"], pal[style["brand_accent_against"]], style["brand_accent_min"])
            pal["accent"] = fixed
            if changed:
                notes.append(f"{canvas}: brand accent {brand_info['accent']} was darkened/lightened to {fixed} for contrast "
                             f"{style['brand_accent_min']}:1 (hue kept)")
        palettes[canvas] = pal
        cues[canvas] = P.build_cues(brief, steps, rec["duration"], canvas, srt_cues)
    return {"style": style, "choices": choices, "palette": palettes, "rec": rec, "brief": brief, "steps": steps,
            "cues": cues, "brand_notes": notes, "logo_uri": brand_info["logo"].resolve().as_uri() if brand_info.get("logo") else None}


def contrast_report(style: dict, pal: dict) -> list[dict]:
    out = []
    for a, b, need in style["contrast_pairs"]:
        ratio = P.contrast(pal[a], pal[b])
        out.append({"pair": f"{a}/{b}", "ratio": round(ratio, 2), "min": need, "ok": ratio + 1e-6 >= need})
    return out


def scene_report(scene) -> dict:
    events = []
    for s in scene.steps:
        click = int(-(-s["t_click"] * FPS // 1))
        events.append({"step": s["index"], "click_frame": click, "mark_frame": click,
                       "result_frame": int(round(s["t_result"] * FPS)), "tick_frame": int(round(s["t_result"] * FPS)),
                       "focus": [round(s["focus_t0"], 3), round(s["focus_t1"], 3)], "group": s["group"]})
    cam = P.camera_checks(scene.plan, scene.steps, scene.rec, scene.win, scene.focus,
                          scene.L.get("captions") if scene.cues and scene.burn else None, scene.canvas)
    return {"events": events, "camera": cam,
            "moves": [{"t0": round(m["t0"], 3), "t1": round(m["t1"], 3), "kind": m["kind"],
                       "to": [round(v, 1) for v in m["to"]]} for m in scene.plan["moves"]],
            "intro": scene.intro, "outro": scene.outro, "frames": scene.total}


def help_markdown(ctx: dict, cards: dict) -> str:
    b = ctx["brief"]
    lang = b["lang"]
    s = lambda k: D.STR[k].get(lang, D.STR[k]["en"])  # noqa: E731
    lines = [f"# {b['guide_title']}", ""]
    meta = " · ".join(x for x in (b["product_name"], b["doc_version"]) if x)
    if meta:
        lines += [meta, ""]
    if cards.get("overview"):
        lines += [f"![{b['guide_title']}]({cards['overview']})", ""]
    lines += [f"## {s('how')}", ""]
    for st in ctx["steps"]:
        lines.append(f"### {st['index']}. {st['title']}")
        lines.append("")
        if cards.get(st["index"]):
            lines += [f"![{st['title']}]({cards[st['index']]})", ""]
        if st["detail"]:
            lines += [st["detail"], ""]
        if st["kind"] == "shortcut" and st["keys"]:
            lines += [" + ".join(f"`{k}`" for k in st["keys"]), ""]
        if st["tip"]:
            lines += [f"> **{s('tip')}:** {st['tip']}", ""]
    return "\n".join(lines).rstrip() + "\n"


def cmd_plan(args, brief: dict, brief_path: Path, rec: dict, brand_info: dict, out: Path, task: str) -> tuple[dict, dict]:
    ctx = build_context(brief, rec, brand_info)
    style = ctx["style"]
    scenes = {canvas: D.SCENES[brief["preset"]](ctx, canvas) for canvas in brief["canvas"]}
    project = out / "project"
    project.mkdir(parents=True, exist_ok=True)
    stem = slugify(brief["guide_title"])
    steps_out = [{k: (list(v) if isinstance(v, tuple) else v) for k, v in s.items()} for s in ctx["steps"]]
    write_json(project / "steps.json", {"steps": steps_out, "recording": rec})
    checks = {"task": task, "preset": brief["preset"], "lang": brief["lang"], "seed": brief["seed"], "canvases": {}}
    for canvas, scene in scenes.items():
        rep = scene_report(scene)
        write_json(project / f"camera-{canvas}.json", rep)
        srt = out / f"{stem}-{canvas}.srt"
        if ctx["cues"][canvas]:
            srt.write_text(P.srt_text(ctx["cues"][canvas], scene.intro), encoding="utf-8")
        checks["canvases"][canvas] = {"choice": ctx["choices"][canvas], "camera": rep["camera"],
                                      "captions": P.caption_checks(ctx["cues"][canvas], brief["lang"], canvas),
                                      "contrast": contrast_report(style, ctx["palette"][canvas]),
                                      "duration": round(scene.total / FPS, 3)}
    tokens = {"preset": brief["preset"], "palette": ctx["palette"], "choices": ctx["choices"], "brand_notes": ctx["brand_notes"]}
    write_json(project / "tokens.json", tokens)
    write_json(project / "masks.json", [{**m, "keyframes": [[t, list(bx)] for t, bx in m["keyframes"]]} for m in brief["masks"]])
    write_json(project / "checks.json", checks)
    return ctx, {"scenes": scenes, "checks": checks, "stem": stem}


# ---------------------------------------------------------------- render

def paper_png(tools, pal: dict, work: Path, seed: int, pids: list) -> Path:
    html = work / "paper.html"
    png = work / "paper.png"
    html.write_text(
        "<!doctype html><html><head><style>html,body{margin:0;width:1920px;height:1920px;overflow:hidden}</style></head><body>"
        "<svg width='1920' height='1920'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='2' "
        f"seed='{seed}'/><feColorMatrix type='saturate' values='0'/></filter><rect width='1920' height='1920' fill='{pal['cream']}'/>"
        "<rect width='1920' height='1920' filter='url(#n)' opacity='0.045'/></svg></body></html>", encoding="utf-8")
    T.screenshot_sheets(tools["browser"], [(html, png)], (1920, 1920), work, 1, pids)
    return png


FIT_SCRIPT = ("<script>function fitCheck(){var bad=[];document.querySelectorAll('.fit').forEach(function(el){"
              "if(el.scrollWidth>el.clientWidth+1||el.scrollHeight>el.clientHeight+3){var t=el.closest('.tile');"
              "bad.push((t?t.getAttribute('data-at'):'')+' '+el.getAttribute('data-id')+' ('+el.scrollWidth+'x'+el.scrollHeight"
              "+' in '+el.clientWidth+'x'+el.clientHeight+')');}});var p=document.createElement('pre');"
              "p.id='fit-result';p.textContent=JSON.stringify(bad);document.body.appendChild(p);}"
              "window.addEventListener('load',function(){document.fonts.ready.then(fitCheck);});</script>")


def fit_check(tools, scene, css: str, pieces: list[tuple[str, str]], w: int, h: int, work: Path, pids: list) -> list[str]:
    tiles = []
    for k, (label, body) in enumerate(pieces):
        tiles.append(f'<div class="tile" data-at="{D.esc(label)}" style="left:0;top:{k * (h + 20)}px;width:{w}px;height:{h}px">{body}</div>')
    doc = D.page(scene, css, "".join(tiles), w, (h + 20) * len(pieces), FIT_SCRIPT)
    html = work / f"fit-{scene.canvas}-{len(pieces)}-{w}.html"
    html.write_text(doc, encoding="utf-8")
    dom = T.dump_dom(tools["browser"], html, work / "fit-profile", pids)
    m = re.search(r'<pre id="fit-result">(.*?)</pre>', dom, re.S)
    if not m:
        return ["layout check did not finish"]
    return json.loads(m.group(1).replace("&quot;", '"').replace("&amp;", "&"))


def render_canvas(tools, scene, css: str, uri_for, work: Path, out_mp4: Path, recording: Path, rec: dict,
                  workers: int, pids: list) -> None:
    cols, rows = SHEET[scene.canvas]
    per = cols * rows
    sheets = work / f"sheets-{scene.canvas}"
    clean_dir(sheets)
    jobs = []
    total = scene.total
    for k in range(0, total, per):
        tiles = []
        for j in range(per):
            n = min(k + j, total - 1)
            x, y = (j % cols) * scene.W, (j // cols) * scene.H
            tiles.append(f'<div class="tile" style="left:{x}px;top:{y}px;width:{scene.W}px;height:{scene.H}px">'
                         f'{scene.frame(n, uri_for)}</div>')
        html = sheets / f"s_{k // per:05d}.html"
        html.write_text(D.page(scene, css, "".join(tiles), cols * scene.W, rows * scene.H), encoding="utf-8")
        jobs.append((html, sheets / f"s_{k // per:05d}.png"))
    T.screenshot_sheets(tools["browser"], jobs, (cols * scene.W, rows * scene.H), work, workers, pids, budget=6000)
    cmd = [tools["ffmpeg"], "-hide_banner", "-nostdin", "-loglevel", "error", "-y", "-framerate", f"{FPS}/{per}",
           "-i", str(sheets / "s_%05d.png")]
    graph = f"[0:v]untile={cols}x{rows},trim=end_frame={total},setpts=N/{FPS}/TB,format=yuv420p[v]"
    if rec["audio"]:
        cmd += ["-i", str(recording)]
        delay = int(round(scene.intro * 1000))
        graph += f";[1:a:0]aresample=48000,adelay=delays={delay}:all=1,apad[a]"
    cmd += ["-filter_complex", graph, "-map", "[v]"]
    if rec["audio"]:
        cmd += ["-map", "[a]", "-c:a", "aac", "-b:a", "160k"]
    cmd += ["-r", str(FPS), "-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", "-t", f"{total / FPS:.3f}", str(out_mp4)]
    T.run(cmd, 7200)


def fit_pieces(scene, uri_for) -> list[tuple[str, str]]:
    pieces = []
    for s in scene.steps:
        for t in (s["t_click"], s["t_result"] + 0.45):
            n = int(round((t + scene.intro) * FPS))
            pieces.append((f"{scene.canvas} step {s['index']} t={t:.2f}", scene.frame(min(n, scene.total - 1), uri_for)))
    if scene.intro:
        pieces.append((f"{scene.canvas} agenda", scene.frame(int(scene.intro * FPS * 0.6), uri_for)))
    if scene.outro:
        pieces.append((f"{scene.canvas} recap", scene.frame(scene.total - 8, uri_for)))
    return pieces


def review_html(ctx: dict, stem: str, videos: dict, cards: dict, checks: dict, notes_md: str) -> str:
    b = ctx["brief"]
    rows = "".join(f"<tr><td>{s['index']}</td><td>{D.esc(s['title'])}</td><td>{s['kind']}</td><td>{s['t_click']:.2f}</td>"
                   f"<td>{s['t_result']:.2f}</td><td>{list(map(round, s['target']))}</td></tr>" for s in ctx["steps"])
    masks = "".join(f"<tr><td>{m['index']}</td><td>{D.esc(m['label'])}</td><td>{m['mode']}</td><td>{m['start']}–"
                    f"{m['end'] if m['end'] is not None else 'end'}</td><td>{'applied' if m['confirmed'] else 'NOT applied (not confirmed)'}</td></tr>"
                    for m in b["masks"]) or "<tr><td colspan=5>none</td></tr>"
    vids = "".join(f"<figure><video src='{v}' controls preload='metadata' style='max-height:70vh;max-width:100%'></video>"
                   f"<figcaption>{c} · {v}</figcaption></figure>" for c, v in videos.items())
    imgs = "".join(f"<figure><img src='{p}' style='width:100%'><figcaption>{p}</figcaption></figure>"
                   for p in [cards.get("overview")] + [cards[s["index"]] for s in ctx["steps"] if cards.get(s["index"])] if p)
    return ("<!doctype html><html lang='en'><head><meta charset='utf-8'><title>Review · " + D.esc(b["guide_title"]) + "</title>"
            "<style>body{font:15px/1.5 system-ui,sans-serif;margin:32px;max-width:1280px;color:#111}"
            "table{border-collapse:collapse;margin:8px 0 24px}td,th{border:1px solid #ccc;padding:4px 10px;text-align:left}"
            ".grid{display:grid;grid-template-columns:repeat(2,1fr);gap:16px}figure{margin:0}figcaption{color:#555;font-size:13px}"
            "pre{background:#f4f4f4;padding:12px;white-space:pre-wrap}.vids{display:flex;gap:24px;align-items:flex-start;flex-wrap:wrap}</style>"
            "</head><body><h1>" + D.esc(b["guide_title"]) + "</h1><p>Preset " + b["preset"] + " · language " + b["lang"]
            + " · seed " + str(b["seed"]) + "</p><h2>Videos</h2><div class='vids'>" + vids + "</div><h2>Steps</h2><table><tr><th>#</th>"
            "<th>Title</th><th>Kind</th><th>Click (s)</th><th>Result (s)</th><th>Target</th></tr>" + rows + "</table><h2>Privacy masks</h2>"
            "<table><tr><th>#</th><th>Label</th><th>Mode</th><th>Time (s)</th><th>Status</th></tr>" + masks + "</table>"
            "<h2>Step cards</h2><div class='grid'>" + imgs + "</div><h2>Delivery notes</h2><pre>" + D.esc(notes_md) + "</pre>"
            "</body></html>")


def cmd_render(args, tools, roles, fonts, brief: dict, brief_path: Path, task: str) -> int:
    review = brief["privacy_review"]
    if not (isinstance(review.get("frames_inspected"), int) and review["frames_inspected"] > 0 and review.get("user_answered") is True):
        raise P.BriefError(["privacy_review: inspect the frames (--inspect), list what may be private, ask the user, then set "
                            "{\"frames_inspected\": N, \"user_answered\": true} / privacy_review：先抽帧检查可能的隐私信息并问过用户，"
                            "再写 frames_inspected 和 user_answered"])
    started = time.time()
    rec = T.probe(tools["ffprobe"], brief["recording"])
    problems = P.check_targets(brief["steps"], brief["masks"], rec)
    if problems:
        raise P.BriefError(problems)
    brand_info = brand(brief, brief_path.parent)
    out = Path(args.out).resolve() if args.out else brief_path.parent / "output"
    out.mkdir(parents=True, exist_ok=True)
    work = out / ".work"
    clean_dir(work)
    pids: list[int] = []
    ctx, planned = cmd_plan(args, brief, brief_path, rec, brand_info, out, task)
    style, scenes, checks, stem = ctx["style"], planned["scenes"], planned["checks"], planned["stem"]
    lang = brief["lang"]
    ctx["hand_fallback"] = lang in ("zh", "ja", "ko") and "cjk_hand" not in roles and brief["preset"] == "marker-coach"
    if brief["preset"] == "marker-coach":
        first = next(iter(ctx["palette"].values()))
        ctx["paper_uri"] = paper_png(tools, first, work, brief["seed"], pids).resolve().as_uri()
    scenes = {canvas: D.SCENES[brief["preset"]](ctx, canvas) for canvas in brief["canvas"]}
    css = fonts_css(roles, fonts, brief["preset"])
    mask_colour = next(iter(ctx["palette"].values()))["mask"]

    say("Applying masks and reading frames / 打码并抽帧…")
    frames_dir = work / "frames"
    count = T.extract_frames(tools["ffmpeg"], brief["recording"], frames_dir, brief["masks"], rec, mask_colour)
    if count == 0:
        raise RuntimeError("No frames could be read from the recording.")
    uris = [(frames_dir / f"f_{k:05d}.jpg").resolve().as_uri() for k in range(1, count + 1)]

    def uri_for(t: float) -> str:
        return uris[max(0, min(count - 1, int(round(t * FPS))))]

    mask_checks = []
    for m in brief["masks"]:
        if not m["confirmed"]:
            mask_checks.append({"mask": m["index"], "label": m["label"], "applied": False})
            continue
        end = m["end"] if m["end"] is not None else rec["duration"]
        results = []
        for t in (m["start"] + 2 / FPS, (m["start"] + end) / 2, end - 2 / FPS):
            k = max(0, min(count - 1, int(round(t * FPS))))
            tt = k / FPS
            if not mask_active(m, tt, rec["duration"]):
                continue
            rect = mask_rect_at(m, tt)
            x, y, w, h = rect
            x0, y0 = max(0, x), max(0, y)
            rect = (x0, y0, min(w, rec["width"] - x0), min(h, rec["height"] - y0))
            ok, detail = T.verify_mask(tools["ffmpeg"], frames_dir / f"f_{k + 1:05d}.jpg", rect, m["mode"], mask_colour)
            results.append({"t": round(tt, 3), "ok": ok, "detail": detail})
        mask_checks.append({"mask": m["index"], "label": m["label"], "applied": True, "mode": m["mode"],
                            "ok": all(r["ok"] for r in results) and bool(results), "samples": results})
    checks["masks"] = mask_checks

    fit_problems = []
    for canvas, scene in scenes.items():
        fit_problems += fit_check(tools, scene, css, fit_pieces(scene, uri_for), scene.W, scene.H, work, pids)
    card_scene = scenes.get("16x9") or D.SCENES[brief["preset"]](
        {**ctx, "choices": {**ctx["choices"], "16x9": P.choose(brief, style, "16x9", True, rec["height"] > rec["width"])},
         "palette": {**ctx["palette"], "16x9": next(iter(ctx["palette"].values()))},
         "cues": {**ctx["cues"], "16x9": []}}, "16x9")
    card_pieces = [(f"card {s['index']}", card_scene.step_card(i, uri_for)) for i, s in enumerate(card_scene.steps)]
    card_pieces.append(("card overview", card_scene.overview_card(uri_for)))
    fit_problems += fit_check(tools, card_scene, css, card_pieces, *CARD, work, pids)
    checks["fit"] = fit_problems

    say("Drawing step cards / 生成步骤卡…")
    cards_dir = out / "cards"
    clean_dir(cards_dir)
    jobs, cards = [], {}
    for k, (label, body) in enumerate(card_pieces):
        name = "overview.png" if label == "card overview" else f"step-{k + 1:02d}.png"
        html = work / f"card-{k:02d}.html"
        html.write_text(D.page(card_scene, css, f'<div class="tile" style="left:0;top:0;width:{CARD[0]}px;height:{CARD[1]}px">{body}</div>',
                               *CARD), encoding="utf-8")
        jobs.append((html, cards_dir / name))
        cards["overview" if label == "card overview" else k + 1] = f"cards/{name}"
    T.screenshot_sheets(tools["browser"], jobs, CARD, work, args.workers, pids, budget=6000)

    if args.stills:
        stills = out / "stills"
        clean_dir(stills)
        wanted = [float(v) for v in args.stills.replace(" ", "").split(",") if v]
        for canvas, scene in scenes.items():
            jobs = []
            for t in wanted:
                n = max(0, min(scene.total - 1, int(round(t * FPS))))
                html = work / f"still-{canvas}-{n:05d}.html"
                html.write_text(D.page(scene, css, f'<div class="tile" style="left:0;top:0;width:{scene.W}px;height:{scene.H}px">'
                                       f'{scene.frame(n, uri_for)}</div>', scene.W, scene.H), encoding="utf-8")
                jobs.append((html, stills / f"{canvas}-{t:06.2f}s.png"))
            T.screenshot_sheets(tools["browser"], jobs, (scene.W, scene.H), work, args.workers, pids, budget=6000)
        write_json(out / "project" / "checks.json", checks)
        (out / "project" / "pids.txt").write_text("\n".join(map(str, pids)) + "\n", encoding="utf-8")
        if not args.keep_work:
            shutil.rmtree(work, ignore_errors=True)
        say(f"Stills in {stills} (output times, seconds from the start of the video)")
        for p in fit_problems:
            warn("- text does not fit: " + p)
        return 1 if fit_problems else 0

    videos = {}
    for canvas, scene in scenes.items():
        say(f"Rendering {canvas} ({scene.total} frames) / 渲染 {canvas}…")
        mp4 = out / f"{stem}-{canvas}.mp4"
        render_canvas(tools, scene, css, uri_for, work, mp4, brief["recording"], rec, args.workers, pids)
        videos[canvas] = mp4.name
        if tools["ffprobe"]:
            info = T.probe(tools["ffprobe"], mp4)
            checks["canvases"][canvas]["output"] = info
    (out / "help.md").write_text(help_markdown(ctx, cards), encoding="utf-8")

    problems = []
    for canvas, c in checks["canvases"].items():
        problems += [f"{canvas} camera: {p}" for p in c["camera"]["problems"]]
        problems += [f"{canvas} captions: {p}" for p in c["captions"]]
        problems += [f"{canvas} contrast {x['pair']} {x['ratio']} < {x['min']}" for x in c["contrast"] if not x["ok"]]
    problems += [f"mask {m['mask']} ({m['label']}) failed: {m['samples']}" for m in mask_checks if m.get("applied") and not m["ok"]]
    problems += [f"text does not fit: {p}" for p in fit_problems]
    checks["problems"] = problems
    checks["seconds"] = round(time.time() - started, 1)
    write_json(out / "project" / "checks.json", checks)
    pending = [m for m in brief["masks"] if not m["confirmed"]]
    applied = sum(1 for m in brief["masks"] if m["confirmed"])
    notes = ["# Delivery notes", "", f"- Task: {task}", f"- Preset: {style['name']['en']} ({brief['preset']}), seed {brief['seed']}"]
    for canvas, c in checks["canvases"].items():
        ch = c["choice"]
        notes.append(f"- {canvas}: variant {ch['variant']} ({style['variant_names'].get(ch['variant'], '')}; {ch['variant_reason']}), "
                     f"palette {ch['palette']}, recap {ch['recap']}, click marks {ch['marks']}, agenda {'on' if ch['agenda'] else 'off'}, "
                     f"{c['duration']:.1f} s, " + ("no push-in (the magnifier enlarges each target)" if ch["variant"] == "C"
                                                   else f"max zoom {c['camera']['max_ratio']} px per recording px"))
    notes += [f"- Language: {lang}; captions: {brief['captions']['mode']}{' (burned in and SRT)' if brief['captions']['burn'] else ' (SRT only)'}",
              f"- Privacy: {review['frames_inspected']} frames inspected; {applied} mask{'' if applied == 1 else 's'} applied"]
    if pending:
        notes.append("- Candidates the user did not confirm (NOT masked): " + "; ".join(m["label"] for m in pending))
    notes += [f"- {n}" for n in ctx["brand_notes"]]
    notes.append("- Audio: the recording's own sound is kept as is (no music added). Masks hide pixels only; anything said aloud "
                 "is still in the audio." if rec["audio"] else "- Audio: the recording has no sound, so the videos are silent (no music added).")
    notes += ["", "## Checks", ""]
    notes += [f"- {p}" for p in problems] or ["- All automatic checks passed."]
    notes_md = "\n".join(notes) + "\n"
    (out / "delivery-notes.md").write_text(notes_md, encoding="utf-8")
    (out / "render.html").write_text(review_html(ctx, stem, videos, cards, checks, notes_md), encoding="utf-8")
    (out / "project" / "pids.txt").write_text("\n".join(map(str, pids)) + "\n", encoding="utf-8")
    if not args.keep_work:
        shutil.rmtree(work, ignore_errors=True)
    say(f"Done in {checks['seconds']:.0f} s / 完成：{out}")
    for canvas, name in videos.items():
        say(f"- {name}")
    say(f"- cards/ ({len(cards)} PNG), help.md, delivery-notes.md, render.html")
    if problems:
        warn("Checks found problems / 自动检查发现问题:\n" + "\n".join("- " + p for p in problems))
        return 1
    return 0


# ---------------------------------------------------------------- entry

def parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check-env", action="store_true", help="check tools offline before anything else")
    ap.add_argument("--inspect", metavar="RECORDING", help="probe a recording and write gridded frames")
    ap.add_argument("--mask-preview", metavar="BRIEF", help="frames with the confirmed masks applied")
    ap.add_argument("--plan", metavar="BRIEF", help="step table, camera plan and captions only (no video)")
    ap.add_argument("--render", metavar="BRIEF", help="render the tutorial video, captions and step cards")
    ap.add_argument("--out", help="output folder (default: next to the brief or recording)")
    ap.add_argument("--at", help="extra frame times for --inspect, e.g. 1.4,3.4")
    ap.add_argument("--every", type=float, default=1.0, help="seconds between gridded frames (default 1)")
    ap.add_argument("--preset", choices=P.PRESETS, default="studio-spotlight", help="style to check fonts for (--check-env)")
    ap.add_argument("--lang", choices=P.LANGS, default="en", help="caption language to check fonts for (--check-env)")
    ap.add_argument("--ffmpeg", help="path to ffmpeg if it is not found automatically")
    ap.add_argument("--ffprobe", help="path to ffprobe")
    ap.add_argument("--browser", help="path to Chrome or Edge")
    ap.add_argument("--fonts-dir", action="append", help="extra folder with font files (may repeat)")
    ap.add_argument("--workers", type=int, default=max(1, min(6, (os.cpu_count() or 2) - 1)), help="browser windows in parallel")
    ap.add_argument("--stills", help="with --render: only draw these output times (seconds) as PNG, e.g. 1.2,4,9.5")
    ap.add_argument("--keep-work", action="store_true", help="keep the intermediate frames and pages")
    return ap.parse_args(argv)


def read_brief(path_text: str):
    path = Path(path_text)
    if not path.is_file():
        raise P.BriefError([f"Brief not found / 找不到简报: {path}"])
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as error:
        raise P.BriefError([f"The brief is not valid JSON (line {error.lineno}) / 简报不是合法的 JSON（第 {error.lineno} 行）"]) from None
    brief = P.load_brief(data, path.resolve().parent)
    if not Path(brief["recording"]).is_file():
        raise P.BriefError([f"Recording not found / 找不到录屏: {brief['recording']}"])
    return brief, path.resolve()


def main(argv=None) -> int:
    args = parse_args(argv)
    if args.check_env:
        code, tools, roles, _ = environment(args, args.preset, args.lang)
        if code == 0:
            say(env_summary(tools, roles))
            say("Environment ready. / 环境就绪。")
        return code
    commands = [c for c in ("inspect", "mask_preview", "plan", "render") if getattr(args, c)]
    if len(commands) != 1:
        warn("Give one command: --check-env, --inspect, --mask-preview, --plan or --render (see --help).")
        return 2
    command = commands[0]
    if command == "plan":
        tools = find_tools(args)
    else:
        code, tools, _, _ = environment(args, "studio-spotlight", "en", ("ffmpeg", "ffprobe", "browser"))
        if code:
            return code
    task = "local"
    try:
        if command == "inspect":
            return cmd_inspect(args, tools, Path(args.inspect).resolve())
        brief, brief_path = read_brief(getattr(args, command))
        if command == "mask_preview":
            return cmd_mask_preview(args, tools, brief, brief_path)
        if command == "plan":
            if tools["ffprobe"]:
                rec = T.probe(tools["ffprobe"], brief["recording"])
            else:
                info = json.loads(brief_path.read_text(encoding="utf-8-sig")).get("recording_info") or {}
                if not all(k in info for k in ("width", "height", "duration")):
                    raise P.BriefError(["Without FFprobe, add recording_info {width, height, duration} to the brief / "
                                        "没有 FFprobe 时，在简报里写 recording_info 的 width、height、duration"])
                rec = {"width": int(info["width"]), "height": int(info["height"]), "duration": float(info["duration"]),
                       "fps": float(info.get("fps", 30)), "audio": bool(info.get("audio", False)), "rotation": 0}
            problems = P.check_targets(brief["steps"], brief["masks"], rec)
            if problems:
                raise P.BriefError(problems)
            out = Path(args.out).resolve() if args.out else brief_path.parent / "output"
            ctx, planned = cmd_plan(args, brief, brief_path, rec, brand(brief, brief_path.parent), out, task)
            (out / "help.md").write_text(help_markdown(ctx, {}), encoding="utf-8")
            bad = [f"{name} {kind}: {p}" for name, c in planned["checks"]["canvases"].items()
                   for kind, items in (("camera", c["camera"]["problems"]), ("captions", c["captions"])) for p in items]
            say(f"Plan written to {out / 'project'}; captions and help.md in {out}")
            for p in bad:
                warn("- " + p)
            return 1 if bad else 0
        fonts = T.scan_fonts(T.font_dirs(args.fonts_dir))
        roles, missing = T.font_plan(load_style(brief["preset"]), brief["lang"], fonts)
        if missing:
            warn("Missing fonts for this style and language / 缺少这个风格和语言要用的字体:")
            for name, purpose in missing:
                warn(f"- {name}: {purpose}")
            warn("If they are in a folder you passed to --check-env with --fonts-dir, pass the same --fonts-dir here too "
                 "(every command needs it). Otherwise install them and run again / 如果字体在检查环境时用 --fonts-dir 指定的文件夹里，这里也要传同样的 "
                 "--fonts-dir（每条命令都要传）；否则装好后重新运行。")
            return 2
        return cmd_render(args, tools, roles, fonts, brief, brief_path, task)
    except P.BriefError as error:
        warn("Please fix the brief / 请先修改简报:\n" + "\n".join("- " + p for p in error.problems))
        warn("Fix it and run again / 改好后重新运行。")
        return 1
    except (RuntimeError, ValueError, OSError) as error:
        warn(f"Stopped / 已停止: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
