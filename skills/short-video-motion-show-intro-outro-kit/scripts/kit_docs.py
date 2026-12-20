"""Written deliverables of the show package: season show.json, timing sheet, text table, cue file,
TEMPLATE.md and the HTML preview; also the opaque background still and the Lo-fi card choice.

Imported by render.py. Only writes into the output folder.
"""
from __future__ import annotations

import csv
import io
import json
import re
import shutil
from pathlib import Path

import kit_checks as checks
import kit_looks as looks
import kit_page as page
import kit_tools as tools

SKILL_DIR = Path(__file__).resolve().parent.parent


def pick_card(tokens: dict, footage) -> tuple[str, str]:
    """Lo-fi Studio: average L* of the footage where the lower third sits picks the card version once."""
    rule = tokens["card_choice"]
    x, y, w, h = tokens["layout"]["16x9"]["lt"]
    fw, fh = footage.size
    box = (int(x / 1920 * fw), int(y / 1080 * fh), int((x + w) / 1920 * fw), int((y + h) / 1080 * fh))
    value = checks.mean_lightness(footage, box)
    if value >= rule["dark_at_or_above"]:
        card = "dark"
    elif value <= rule["light_at_or_below"]:
        card = "light"
    else:
        card = "dark-keyline"
    return card, "footage L* %.0f under the lower third" % value


def estimate(look):
    """Rough text sizes for the storyboard-only preview (no browser to measure with)."""
    for fit in look.f.values():
        wide = 1.0 if page.is_cjk(fit.lang) else 0.56
        if fit.upper:
            wide *= 1.12
        chosen = None
        for size in fit.sizes:
            if len(fit.text) * size * wide <= fit.max_w:
                chosen = {"size": size, "lines": 1, "w": len(fit.text) * size * wide}
                break
        if chosen is None:
            size = (fit.wrap or fit.sizes)[-1]
            lines = min(fit.lines, max(1, int(len(fit.text) * size * wide // fit.max_w) + 1))
            chosen = {"size": size, "lines": lines, "w": min(fit.max_w, len(fit.text) * size * wide)}
        leading = max(fit.leading, 1.2) if page.is_cjk(fit.lang) else fit.leading
        chosen["h"] = chosen["size"] * leading * chosen["lines"]
        chosen["estimated"] = True
        fit.result = chosen


def render_background(look, fonts, browser, work: Path, target: Path, pids):
    html_path = work / ("background-%s.html" % look.aspect)
    html_path.write_text("<!doctype html><html><head><meta charset=utf-8><style>%s\n%s</style></head><body>%s"
                         "</body></html>" % (fonts.css(), page.BASE_CSS, look.background()), encoding="utf-8")
    shot = work / ("background-%s.png" % look.aspect)
    image = page.capture(browser, html_path, (look.W, look.H), work / ("profile-b-" + look.aspect), shot, pids)
    image.convert("RGB").save(target)


def season_json(raw, look_choice) -> str:
    out = {k: v for k, v in raw.items() if k != "look"}
    out["look"] = {"preset": look_choice["preset"], "seed": look_choice["seed"], "palette": look_choice["palette"],
                   "rhythm": look_choice["rhythm"]}
    if look_choice.get("card"):
        out["look"]["card"] = look_choice["card"]
    return json.dumps(out, indent=2, ensure_ascii=False) + "\n"


def stamp(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)


def reel_order(elements):
    order = {"intro": 0, "lower-third": 1, "chapter": 2, "outro": 3}
    return sorted([e for e in elements if e.kind in order], key=lambda e: (order[e.kind], e.eid))


def write_package_docs(out: Path, show, raw, text, look_choice, pal, tokens, built, report, fonts,
                       storyboard_only=False) -> list[str]:
    written = []
    first = next(iter(built.values()))
    elements = {aspect: look.elements() for aspect, look in built.items()}
    (out / "show.json").write_text(season_json(raw, look_choice), encoding="utf-8")
    written.append("show.json")

    # timing sheet
    lines = ["# Storyboard — %s" % text["show"], "",
             "Look: %s · palette %s · seed %d%s · 30 fps · no audio track" % (
                 tokens["name"]["en"], look_choice["palette"], look_choice["seed"],
                 " · card %s" % look_choice["card"] if look_choice.get("card") else ""), ""]
    for e in elements[first.aspect]:
        lines.append("## %s — %s (%.2f s, %d frames)" % (e.eid, e.label, e.seconds, e.frames))
        lines.append("")
        lines.append("| From | To | What happens |")
        lines.append("|---|---|---|")
        for a, b, what in e.story:
            lines.append("| %.2f s | %.2f s | %s |" % (a, b, what))
        if e.lines:
            lines.append("")
            lines.append("On screen: " + " · ".join(e.lines))
        lines.append("")
    (out / "storyboard.md").write_text("\n".join(lines), encoding="utf-8")
    written.append("storyboard.md")

    # text table
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["aspect", "box", "text", "language", "font", "size_px", "lines", "default_line"])
    defaults = set(text["defaults"])
    for aspect, look in built.items():
        for fid, fit in look.f.items():
            default = (fid == "subtitle" and "subtitle" in defaults) or (
                fid == "outro_label" and "outro label" in defaults) or (
                fid == "outro_main" and "outro line" in defaults) or (
                fid.startswith("tag") and any(p["label_default"] and p["label"] == fit.text for p in text["people"]))
            stack = fonts.stacks.get((fit.role, fit.lang)) or fonts.stacks.get((fit.role, "en"), [])
            font = fonts.used.get(stack[-1], "") if stack else ""
            writer.writerow([aspect, fid, fit.text, fit.lang, font, round(fit.size, 1), fit.nlines,
                             "yes" if default else ""])
    (out / "text-table.csv").write_text("\ufeff" + buf.getvalue(), encoding="utf-8")
    written.append("text-table.csv")

    # cue file in review-reel order
    cues, clock, n = [], 0.0, 1
    for e in reel_order(elements[first.aspect]):
        hold = [s for s in e.story if "Hold" in s[2] or "hold" in s[2]]
        a, b = (hold[0][0], hold[0][1]) if hold else (0.0, e.seconds)
        cues.append("%d\n%s --> %s\n[%s] %s\n" % (n, stamp(clock + a), stamp(clock + b), e.eid, " · ".join(e.lines)))
        clock += e.seconds
        n += 1
    (out / "text-cues.srt").write_text("\n".join(cues), encoding="utf-8")
    written.append("text-cues.srt")

    template = template_md(show, text, look_choice, tokens, built, elements, report, storyboard_only)
    (out / "TEMPLATE.md").write_text(template, encoding="utf-8")
    written.append("TEMPLATE.md")
    for name, target in (("fonts.md", "FONTS.md"), ("editor-alpha-support.md", "EDITORS.md")):
        source = SKILL_DIR / "references" / name
        if source.is_file():
            shutil.copyfile(source, out / target)
            written.append(target)
    (out / "preview.html").write_text(preview_html(text, built, elements, fonts, storyboard_only), encoding="utf-8")
    written.append("preview.html")
    return written


def template_md(show, text, look_choice, tokens, built, elements, report, storyboard_only) -> str:
    first = next(iter(built.values()))
    rows = []
    for e in elements[first.aspect]:
        formats = []
        if e.opaque:
            formats.append("MP4")
        if e.overlay:
            formats.append("WebM (alpha)")
            if e.png_default:
                formats.append("PNG sequence")
        hold = next(((a, b) for a, b, w in e.story if "Hold" in w or "Still" in w), (0, e.seconds))
        rows.append("| `%s` | %s | %.2f s | in 0.00–%.2f · hold %.2f–%.2f · out %.2f–%.2f | %s |" % (
            e.eid, e.label.replace("|", "/"), e.seconds, hold[0], hold[0], hold[1], hold[1], e.seconds,
            ", ".join(formats)))
    defaults = text["defaults"]
    parts = [
        "# TEMPLATE — %s" % text["show"], "",
        "Look **%s**, palette **%s**, seed **%d**%s. The look is saved in `show.json` next to this file: use that "
        "file for every episode of the season so the package stays the same." % (
            tokens["name"]["en"], look_choice["palette"], look_choice["seed"],
            ", card **%s**" % look_choice["card"] if look_choice.get("card") else ""), "",
        "## Files", "",
        "Each aspect ratio has its own folder (`16x9/`, `9x16/`); nothing is scaled from one to the other.", "",
        "| Element | What | Length | In / hold / out | Formats |", "|---|---|---|---|---|"] + rows + [
        "",
        "- MP4: H.264 High, yuv420p, CRF 18, 30 fps, no audio — the element over the look's own background.",
        "- WebM: VP9 with alpha (yuva420p), 30 fps, no audio — put it on a track above your footage.",
        "- PNG sequence: RGBA, numbered from 0001, 30 fps — for editors that do not read WebM transparency.",
        "- `--mov` adds ProRes 4444 MOV files with alpha.",
        "- `keyframes/` holds one transparent PNG per element; `checks/` holds the four-background sheets and "
        "measurements.",
        "- `review-reel.mp4` (only when a footage still was given): the intro, the first lower third and chapter "
        "corner over that still, then the outro, to watch the package in order before editing.", "",
        "## Lines written for you", "",
        ("These lines were not in show.json and use the default wording: %s. Put your own wording in show.json "
         "(`subtitle`, `outro_line`, `next_episode`, a guest's `label`) and render again." % ", ".join(defaults))
        if defaults else "Every line came from show.json.", "",
        "## Change a name, add a guest, add a chapter", "",
        "1. Edit `show.json` (keep the `look` block).",
        "2. Re-render only what changed, e.g. the second person's lower third:", "",
        "```", "python scripts/render.py --show show.json --only lower-third-02", "```", "",
        "   Only that element's files (both aspect ratios) are written; every other file stays byte-identical.",
        "   Element names: " + ", ".join("`%s`" % e.eid for e in elements[first.aspect]) + ".",
        "3. A new chapter is the next number (`chapter-04`, `chapter-04-corner`); a new guest is the next "
        "`lower-third-NN`.", "",
        "## Safe areas", "",
        "- 16:9 (1920×1080): margins 96 / 54 px; keep y 900–1010 for your captions; nothing in the 160×90 corners "
        "except the bug. Lower thirds sit in x 96–856, y 744–900; a two-line name grows up to y 700.",
        "- 9:16 (1080×1920): text within y 220–1440 and x 72–912; clear of the right-side buttons (x ≥ 940, "
        "y 700–1500); lower thirds sit in y 980–1150; a two-line name grows up to y 940.", "",
        "## Into your editor", "",
        "Place the WebM (or PNG sequence, or MOV) on a video track above your footage. Which editors read which "
        "transparent format, with the official pages checked, is in `EDITORS.md`.", "",
        "## Fonts and brand colour", "",
        "Fonts are not included. The ones used are listed in `text-table.csv`; official download pages are in "
        "`FONTS.md`. To change the brand colour, set `brand.accent` (#RRGGBB) in show.json; colours that carry "
        "text are darkened or lightened until the text keeps 7:1.", ""]
    if storyboard_only:
        parts += ["## This is a storyboard-only run", "",
                  "No video was rendered (no FFmpeg or browser). `preview.html` is an approximate layout with "
                  "estimated text sizes; the full run measures every line.", ""]
    return "\n".join(parts)


PREVIEW_CSS = """
body{margin:0;background:#1d1f24;color:#e9e9ee;font:15px/1.45 system-ui,sans-serif}
header{padding:16px 22px;border-bottom:1px solid #333}
h1{font-size:20px;margin:0 0 6px}
.bar{display:flex;gap:8px;flex-wrap:wrap;margin-top:8px}
.bar button{background:#2c2f36;color:#eee;border:1px solid #444;border-radius:6px;padding:5px 10px;cursor:pointer}
.bar button.on{background:#e9e9ee;color:#111}
main{padding:18px 22px;display:grid;gap:22px}
section h2{font-size:16px;margin:0 0 8px}
.grid{display:flex;flex-wrap:wrap;gap:16px}
figure{margin:0}
figcaption{font-size:13px;color:#aab;margin-top:4px}
.stage{position:relative;overflow:hidden;background:#000}
.stage video,.stage img{position:absolute;left:0;top:0;width:100%;height:100%}
.bg-black .stage{background:#000}.bg-grey .stage{background:#808080}.bg-white .stage{background:#fff}
.bg-checker .stage{background:repeating-conic-gradient(#000 0 25%,#fff 0 50%) 0 0/var(--c) var(--c)}
.mock{position:absolute;left:0;top:0;transform-origin:0 0}
"""

PREVIEW_JS = """
document.querySelectorAll('[data-bg]').forEach(b => b.addEventListener('click', () => {
  document.body.className = 'bg-' + b.dataset.bg;
  document.querySelectorAll('[data-bg]').forEach(x => x.classList.toggle('on', x === b));
}));
"""


def preview_html(text, built, elements, fonts, storyboard_only) -> str:
    body = ["<header><h1>%s</h1><div>%s</div><div class=bar>" % (
        page.esc(text["show"]), "Approximate layout (estimated text sizes, no video)" if storyboard_only else
        "Overlays play over the background you pick; MP4 versions carry their own background.")]
    for key, label in (("black", "Black"), ("grey", "Grey"), ("white", "White"), ("checker", "Checkerboard")):
        body.append("<button data-bg=%s%s>%s</button>" % (key, " class=on" if key == "grey" else "", label))
    body.append("</div></header><main>")
    for aspect, look in built.items():
        width = 640 if aspect == "16x9" else 300
        scale = width / look.W
        height = int(look.H * scale)
        body.append("<section><h2>%s</h2><div class=grid>" % aspect.replace("x", ":"))
        cells = {c.cid: c for c in look.cells}
        for e in elements[aspect]:
            style = "width:%dpx;height:%dpx;--c:%.1fpx" % (width, height, 64 * scale)
            body.append("<figure><div class=stage style='%s'>" % style)
            if storyboard_only:
                inner = []
                for cid in e.cids:
                    c = cells.get(cid)
                    if c is not None:
                        inner.append("<div class=cell style='left:%dpx;top:%dpx;width:%dpx;height:%dpx'>%s</div>" % (
                            c.x, c.y, c.w, c.h, c.inner))
                body.append("<div class=mock style='width:%dpx;height:%dpx;transform:scale(%.5f)'>%s</div>" % (
                    look.W, look.H, scale, "".join(inner)))
            else:
                if e.overlay:
                    body.append("<video src='%s/%s.webm' autoplay muted loop playsinline></video>" % (aspect, e.eid))
                else:
                    body.append("<video src='%s/%s.mp4' autoplay muted loop playsinline></video>" % (aspect, e.eid))
            body.append("</div><figcaption>%s — %s (%.1f s)</figcaption></figure>" % (
                e.eid, page.esc(e.label), e.seconds))
        body.append("</div></section>")
    body.append("</main>")
    css = (fonts.css() + page.BASE_CSS if storyboard_only else "") + PREVIEW_CSS
    return ("<!doctype html><html lang=en><head><meta charset=utf-8><title>%s — preview</title><style>%s</style>"
            "</head><body class=bg-grey>%s<script>%s</script></body></html>" % (
                page.esc(text["show"]), css, "".join(body), PREVIEW_JS))


def clean(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "-", name)
