"""Local stage helpers: screenshot facts, privacy masks, region check sheet, plates, DOM audit.

Every template, style and number used here arrives from the plan that render.py passes in.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops, ImageDraw

import sk_assets
import sk_browser
from tour_camera import Overlay, Plate

MIN_WINDOW = (520, 320)
SHEET_PIXELS = 7200


class StageError(ValueError):
    """A problem with the user's material that stops the run before anything is delivered."""


def image_facts(path: Path) -> dict[str, Any]:
    try:
        with Image.open(path) as im:
            return {"present": True, "width": int(im.width), "height": int(im.height)}
    except (OSError, ValueError, Image.DecompressionBombError):
        return {"present": False}


def masked_copy(path: Path, rects: list, out: Path) -> Path:
    """Cover personal data with coarse mosaic blocks on a working copy; the original is untouched."""
    with Image.open(path) as im:
        image = im.convert("RGB")
    for x, y, w, h in rects:
        box = (int(x), int(y), min(image.width, int(x + w)), min(image.height, int(y + h)))
        if box[2] <= box[0] or box[3] <= box[1]:
            continue
        cell = max(12, min(box[2] - box[0], box[3] - box[1]) // 5)
        patch = image.crop(box)
        small = patch.resize((max(1, patch.width // cell), max(1, patch.height // cell)), Image.Resampling.BOX)
        image.paste(small.resize(patch.size, Image.Resampling.NEAREST), box)
    image.save(out, "PNG")
    return out


def preview_copy(path: Path, out: Path, width: int = 1100) -> Path:
    """A light JPEG of a screenshot for the interactive preview file."""
    with Image.open(path) as im:
        image = im.convert("RGB")
    if image.width > width:
        image = image.resize((width, max(1, round(image.height * width / image.width))), Image.Resampling.LANCZOS)
    image.save(out, "JPEG", quality=78, optimize=True)
    return out


def region_sheet(sheet: dict, files: dict, out: Path) -> None:
    """Numbered outlines over small copies of the screenshots, for the user to confirm."""
    panels = []
    for number in sorted(files):
        with Image.open(files[number]) as im:
            image = im.convert("RGB")
        factor = min(1.0, 520.0 / image.width, 2300.0 / image.height)
        small = image.resize((max(1, round(image.width * factor)), max(1, round(image.height * factor))), Image.Resampling.LANCZOS)
        draw = ImageDraw.Draw(small)
        for item in sheet["redact"]:
            if item["page"] == number:
                x, y, w, h = (v * factor for v in item["rect"])
                draw.rectangle((x, y, x + w, y + h), outline="#111318", width=2)
                draw.line((x, y, x + w, y + h), fill="#111318", width=2)
        for region in sheet["regions"]:
            if region["page"] != number:
                continue
            x, y, w, h = (v * factor for v in region["rect"])
            draw.rectangle((x, y, x + w, y + h), outline=sheet["accent"], width=4)
            draw.ellipse((x - 2, y - 2, x + 38, y + 38), fill=sheet["accent"])
            draw.text((x + 18, y + 18), str(region["index"]), fill=sheet["onAccent"], anchor="mm", font_size=24)
        panels.append(small)
    gap = 28
    board = Image.new("RGB", (sum(p.width for p in panels) + gap * (len(panels) + 1), max(p.height for p in panels) + 2 * gap),
                      "#E7E8EB")
    cursor = gap
    for panel in panels:
        board.paste(panel, (cursor, gap))
        cursor += panel.width + gap
    board.save(out, "PNG", optimize=True)


def page_doc(body: str, css: str, width: int, height: int, font_plan: Any, lang: str, background: str | None,
             scripts: str = "") -> str:
    rule = "html,body{margin:0;padding:0;width:%dpx;height:%dpx;overflow:hidden;%s}" % (
        width, height, ("background:%s!important;" % background) if background else "")
    return sk_browser.page_html(body, css=rule + "\n" + font_plan.css() + "\n" + css, lang=lang,
                                fonts=sk_browser.font_specs(font_plan), scripts=scripts)


def exact_alpha(on_black: Image.Image, on_white: Image.Image) -> Image.Image:
    """Premultiplied RGBA from the same drawing on black and on white (difference matte)."""
    red, green, blue = ImageChops.subtract(on_white, on_black).split()
    alpha = ImageChops.invert(ImageChops.lighter(ImageChops.lighter(red, green), blue))
    return Image.merge("RGBa", (*on_black.split(), alpha))


def _shoot(browser: Any, work: Path, stem: str, body: str, css: str, size: tuple, font_plan: Any, lang: str, tone: str | None,
           scale: float = 1.0) -> Image.Image:
    width, height = max(size[0], MIN_WINDOW[0]), max(size[1], MIN_WINDOW[1])
    page, shot = work / (stem + ".html"), work / (stem + ".png")
    page.write_text(page_doc(body, css, width, height, font_plan, lang, tone), encoding="utf-8")
    browser.screenshot(page, shot, width, height, scale=scale)
    with Image.open(shot) as opened:
        image = opened.convert("RGB").crop((0, 0, round(size[0] * scale), round(size[1] * scale)))
    shot.unlink(missing_ok=True)
    page.unlink(missing_ok=True)
    return image


def plane_plates(result: dict, browser: Any, font_plan: Any, work: Path, uris: dict) -> list:
    """Each plane item drawn once by the browser at its plate scale, with exact transparency."""
    jobs = []
    for item in result["plane"]["items"]:
        body = sk_assets.bind_asset_slots(item["html"], uris, strict=True)
        size = (int(round(item["w"])), int(round(item["h"])))
        for tone in ("#000000", "#ffffff"):
            jobs.append((item, body, size, tone))

    def run(job: tuple) -> Image.Image:
        item, body, size, tone = job
        return _shoot(browser, work, "plane-%s-%s" % (item["id"], tone[1:3]), body, result["css"], size, font_plan,
                      result["lang"], tone, float(item["plateScale"]))

    shots = list(browser.map(run, jobs))
    plates = []
    for index, item in enumerate(result["plane"]["items"]):
        rgba = exact_alpha(shots[2 * index], shots[2 * index + 1])
        plates.append(Plate(rgba, float(item["x"]), float(item["y"]), float(item["plateScale"]), item.get("track")))
    return plates


def screen_layers(result: dict, canvas: dict, browser: Any, font_plan: Any, work: Path) -> tuple:
    """Bench background and every unique overlay of one canvas, drawn in stacked sheets."""
    width, height = canvas["width"], canvas["height"]
    unique: dict[str, None] = {}
    for shot in canvas["shots"]:
        for layer in shot["layers"]:
            unique.setdefault(layer["html"], None)
    cells = [(markup, tone) for markup in unique for tone in ("#000000", "#ffffff")] + [(canvas["bgHtml"], result["background"])]
    per = max(2, (SHEET_PIXELS // height) // 2 * 2)
    groups = [cells[i:i + per] for i in range(0, len(cells), per)]

    def run(job: tuple) -> list:
        number, group = job
        body = "".join('<div style="position:absolute;left:0;top:%dpx;width:%dpx;height:%dpx;overflow:hidden;background:%s">%s</div>'
                       % (row * height, width, height, tone, markup) for row, (markup, tone) in enumerate(group))
        sheet = _shoot(browser, work, "sheet-%s-%02d" % (canvas["file"], number), body, result["css"],
                       (width, height * len(group)), font_plan, result["lang"], "#000")
        return [sheet.crop((0, row * height, width, (row + 1) * height)) for row in range(len(group))]

    tiles = [tile for group in browser.map(run, list(enumerate(groups))) for tile in group]
    overlays = {}
    for index, markup in enumerate(unique):
        overlays[markup] = Overlay(exact_alpha(tiles[2 * index], tiles[2 * index + 1]).convert("RGBA"))
    return tiles[-1].convert("RGBA"), overlays


AUDIT_STEP = """
window.skSteps.push(function audit() {
  const out = [];
  for (const scene of document.querySelectorAll('[data-scene]')) {
    for (const el of scene.querySelectorAll('[data-ct]')) {
      const r = el.getBoundingClientRect();
      const range = document.createRange();
      range.selectNodeContents(el);
      const ink = range.getBoundingClientRect();
      const top = scene.getBoundingClientRect().top;
      out.push({scene: scene.getAttribute('data-scene'), kind: el.getAttribute('data-ct'),
        left: r.left, right: r.right, top: r.top - top, bottom: r.bottom - top,
        inkRight: ink.right, inkBottom: ink.bottom - top,
        font: parseFloat(getComputedStyle(el).fontSize), overflowX: el.scrollWidth - el.clientWidth});
    }
  }
  return out;
});
"""


def dom_audit(result: dict, name: str, width: int, height: int, safe: dict, min_font: float, fragments: list, browser: Any,
              font_plan: Any, work: Path) -> dict:
    """Measure every text block in the real DOM with the fonts of this computer."""
    body = "".join('<div data-scene="%s" style="position:absolute;left:0;top:%dpx;width:%dpx;height:%dpx;overflow:hidden">%s</div>'
                   % (key, row * height, width, height, markup) for row, (key, markup) in enumerate(fragments))
    page = work / ("audit-%s.html" % name)
    total = max(height * len(fragments), MIN_WINDOW[1])
    page.write_text(page_doc(body, result["css"], max(width, MIN_WINDOW[0]), total, font_plan, result["lang"], None, AUDIT_STEP),
                    encoding="utf-8")
    report = browser.report(page, max(width, MIN_WINDOW[0]), total)
    page.unlink(missing_ok=True)
    items = (report.get("steps") or {}).get("audit")
    if not report.get("ready") or not isinstance(items, list):
        raise sk_browser.BrowserError("The browser could not measure the layout (%s). Pass --browser <path> to use another "
                                      "browser." % (report.get("error") or "fonts or page not ready"))
    tolerance = float(result["rules"]["textOverflowTolerancePx"])
    problems = []
    for item in items:
        label = "%s/%s" % (item["scene"], item["kind"])
        if item["kind"] == "cap":
            if (item["left"] < safe["left"] - tolerance or item["right"] > width - safe["right"] + tolerance
                    or item["bottom"] > height - safe["bottom"] + tolerance or item["top"] < height * 0.5):
                problems.append("%s leaves the caption zone" % label)
            continue
        if item["right"] - item["left"] < 1:
            problems.append("%s has no visible size" % label)
        if item["overflowX"] > tolerance or item["inkRight"] > width - safe["right"] + tolerance:
            problems.append("%s overflows its box" % label)
        if item["inkBottom"] > height - safe["bottom"] + tolerance:
            problems.append("%s runs below the safe area" % label)
        if item["kind"] in ("title", "note") and item["font"] < min_font - 0.5:
            problems.append("%s is set at %.0f px, below the %.0f px floor" % (label, item["font"], min_font))
    return {"measured": len(items), "problems": problems}


def write_json(path: Path, value: Any) -> None:
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
