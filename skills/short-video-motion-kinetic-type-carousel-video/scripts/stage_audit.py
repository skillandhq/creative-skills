"""Local helpers of the Kinetic Type Carousel Video shell: file checks, image intake and the browser audit.

Nothing here holds a template, style or word list. The markup and the timeline arrive from the core
step and are passed in by `render.py`.
"""

from __future__ import annotations

from html.parser import HTMLParser
import json
from pathlib import Path
from typing import Any

import sk_assets
import sk_browser

IMAGE_EXTS = frozenset({".png", ".jpg", ".jpeg", ".webp"})
AUDIO_EXTS = frozenset({".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg"})

# Browser-side audit of every scene at rest: real boxes against the safe zone, type floor, overlap, images.
AUDIT_JS = """
window.skSteps.push(async function audit() {
  const out = {scenes: {}, problems: [], minFont: 9999, images: 0};
  document.querySelectorAll('.sc').forEach((sc) => {
    const box = sc.getBoundingClientRect();
    const safe = JSON.parse(sc.dataset.safe);
    const floor = Number(sc.dataset.min);
    out.scenes[sc.dataset.id] = sc.textContent.replace(/\\s+/g, '').toLowerCase();
    const blocks = [];
    sc.querySelectorAll('.ln text,.ti,.pt span,.ur span,.nt,.mt').forEach((el) => {
      const r = el.getBoundingClientRect();
      if (!r.width || !r.height) return;
      const l = r.left - box.left, t = r.top - box.top, rt = l + r.width, b = t + r.height;
      const label = (el.textContent || el.className || 'image').trim().slice(0, 40);
      const isLine = el.tagName.toLowerCase() === 'text';
      const slack = isLine ? r.height * 0.3 : 3;
      const side = isLine ? r.height * 0.14 : 3;
      if (l < safe.left - side || rt > box.width - safe.right + side || t < safe.top - slack || b > box.height - safe.bottom + slack) {
        out.problems.push({scene: sc.dataset.id, kind: 'outside-safe-zone', text: label});
      }
      if (!el.classList.contains('ti')) {
        const size = parseFloat(getComputedStyle(el).fontSize);
        out.minFont = Math.min(out.minFont, size);
        if (size < floor) out.problems.push({scene: sc.dataset.id, kind: 'type-too-small', text: label});
      }
      if (!el.classList.contains('mt')) {
        const trim = isLine ? r.height * 0.24 : 0;
        blocks.push({l: l, t: t + trim, r: rt, b: b - trim, label: label});
      }
    });
    for (let i = 0; i < blocks.length; i++) for (let j = i + 1; j < blocks.length; j++) {
      const a = blocks[i], c = blocks[j];
      if (Math.min(a.r, c.r) - Math.max(a.l, c.l) > 4 && Math.min(a.b, c.b) - Math.max(a.t, c.t) > 4) {
        out.problems.push({scene: sc.dataset.id, kind: 'overlap', text: a.label + ' / ' + c.label});
      }
    }
    sc.querySelectorAll('img').forEach((img) => {
      if (img.naturalWidth > 0) out.images += 1;
      else out.problems.push({scene: sc.dataset.id, kind: 'image-not-loaded', text: img.alt || 'image'});
    });
  });
  return out;
});
"""


class UserError(Exception):
    """A problem the user can fix (exit 2, nothing published)."""


class _SlotAudit(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.slots: set = set()

    def handle_starttag(self, tag: str, attrs: list) -> None:
        for name, value in attrs:
            if name.lower() in ("data-asset-id", "data-asset-bg") and value:
                self.slots.add(value.strip())

    def handle_startendtag(self, tag: str, attrs: list) -> None:
        self.handle_starttag(tag, attrs)


def timeline_slots(timeline: dict) -> list:
    """Every asset slot the timeline asks for, read with a real HTML parser."""
    parser = _SlotAudit()
    for scene in timeline.get("scenes") or []:
        parser.feed(str(scene.get("bgHtml") or ""))
        for layer in scene.get("layers") or []:
            parser.feed(str(layer.get("html") or ""))
    parser.close()
    return sorted(parser.slots)


def inside(raw: str, roots: list, base: Path, exts: frozenset) -> Path:
    """Resolve a user path and insist that it is a file of an allowed type inside the workspace."""
    path = Path(raw)
    path = path.resolve() if path.is_absolute() else (base / path).resolve()
    if not any(path.is_relative_to(root.resolve()) for root in roots):
        raise UserError("Path is outside the workspace: %s" % Path(raw).name)
    if not path.is_file():
        raise UserError("File not found in the workspace: %s" % Path(raw).name)
    if path.suffix.lower() not in exts:
        raise UserError("Unsupported file type for %s (allowed: %s)" % (path.name, ", ".join(sorted(exts))))
    return path


def load_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except ValueError as error:
        raise UserError("Invalid JSON in %s: %s" % (path.name, error)) from None
    if not isinstance(data, dict):
        raise UserError("%s must contain a JSON object." % path.name)
    return data


def intake_image(source: Path, dest: Path) -> tuple:
    """Copy one card image into the work folder (upright, at most 1800 px). Returns (width, height)."""
    from PIL import Image, ImageOps  # noqa: PLC0415

    with Image.open(source) as opened:
        img = ImageOps.exif_transpose(opened).convert("RGB")
    size = img.size
    if max(img.size) > 1800:
        img.thumbnail((1800, 1800), Image.Resampling.LANCZOS)
    dest.parent.mkdir(parents=True, exist_ok=True)
    img.save(dest, "PNG")
    return size


def audit_page(timeline: dict, css: str, uris: dict, plan: Any, lang: str) -> str:
    """All scenes at rest, stacked, for one browser pass of geometry and text checks."""
    width, height = int(timeline["width"]), int(timeline["height"])
    blocks = []
    for scene in timeline["scenes"]:
        inner = sk_assets.bind_asset_slots(str(scene["bgHtml"]), uris)
        for layer in scene["layers"]:
            if layer["id"] not in ("cut", "bar"):
                inner += '<div class="al">%s</div>' % sk_assets.bind_asset_slots(str(layer["html"]), uris)
        blocks.append("<div class=\"sc\" data-id=\"%s\" data-min=\"%d\" data-safe='%s'>%s</div>" % (
            scene["id"], int(timeline.get("minTypePx") or 24), json.dumps(timeline["safeZone"]), inner))
    page_css = (plan.css() + "html,body{margin:0}.sc{position:relative;width:%dpx;height:%dpx;overflow:hidden}"
                ".al{position:absolute;left:0;top:0;right:0;bottom:0}" % (width, height) + css)
    return sk_browser.page_html("".join(blocks), css=page_css, lang=lang, fonts=sk_browser.font_specs(plan),
                                scripts=AUDIT_JS)


def squash(text: str) -> str:
    return "".join(str(text).split()).lower()


def run_audit(browser: Any, timeline: dict, css: str, uris: dict, plan: Any, lang: str, manifest: list,
              work: Path) -> dict:
    """Run the browser audit for one ratio and raise UserError with named problems when it fails."""
    key = timeline["key"]
    page = work / ("audit-%s.html" % key)
    page.write_text(audit_page(timeline, css, uris, plan, lang), encoding="utf-8")
    report = browser.report(page, int(timeline["width"]), 900)
    audit = (report.get("steps") or {}).get("audit")
    if not report.get("ready") or not isinstance(audit, dict):
        raise sk_browser.BrowserError("The browser could not finish the layout audit for %s (fonts not ready)." % key)
    missing = [m for m in manifest if squash(m["text"]) not in audit["scenes"].get(m["scene"], "")]
    if audit["problems"] or missing:
        lines = ["Layout audit failed for %s; nothing was published:" % timeline["ratio"]]
        lines += ["  - %s in scene %s: %s" % (p["kind"], p["scene"], p["text"]) for p in audit["problems"][:8]]
        lines += ["  - text from %s is not on screen in scene %s" % (m["source"], m["scene"]) for m in missing[:8]]
        lines.append("Shorten the named text or add a `|` break hint, then rerun.")
        raise UserError("\n".join(lines))
    return {"problems": 0, "minFontPx": audit["minFont"], "textsVerified": len(manifest), "imagesLoaded": audit["images"]}


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path: Path, value: Any) -> None:
    write_text(path, json.dumps(value, indent=2, ensure_ascii=False) + "\n")
