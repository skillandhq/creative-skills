"""Slide previews of the saved PPTX.

Headless LibreOffice (with a throw-away profile of its own) converts the deck to PDF and to one
presentation SVG. The SVG is split into one page per slide and the browser turns each page into
a 1920 x 1080 PNG, with the fonts of this run loaded by name. LibreOffice already flattens soft
edges and shadows into the SVG, so the PNG shows the glass as LibreOffice Impress draws it.
No other office suite is started or stopped.
"""

from __future__ import annotations

from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from xml.etree import ElementTree as ET

import sk_browser

NS_SVG = "http" + "://www.w3.org/2000/svg"
NS_XLINK = "http" + "://www.w3.org/1999/xlink"
PX_W, PX_H = 1920, 1080


class PreviewError(RuntimeError):
    """LibreOffice or the browser could not produce the previews."""


def _soffice(program: str, target_format: str, deck: Path, folder: Path, profile: Path, limit: int) -> Path:
    args = [str(program), "-env:UserInstallation=" + profile.resolve().as_uri(), "--headless", "--norestore",
            "--nolockcheck", "--convert-to", target_format, "--outdir", str(folder), str(deck)]
    try:
        run = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             timeout=limit, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise PreviewError("LibreOffice could not convert the deck to %s (%s). Pass --soffice <path>, or use "
                           "--no-preview to skip previews." % (target_format, type(exc).__name__)) from None
    result = folder / (deck.stem + "." + target_format)
    if run.returncode != 0 or not result.is_file() or result.stat().st_size == 0:
        detail = (run.stderr or run.stdout).decode("utf-8", "replace").strip()[-200:]
        raise PreviewError("LibreOffice wrote no %s (exit %d). %s" % (result.name, run.returncode, detail))
    return result


def _is(node, class_name: str) -> bool:
    return node.tag.endswith("}g") and node.attrib.get("class") == class_name


def _split(svg_path: Path) -> list:
    """One standalone SVG text per slide, scripts and event attributes removed."""
    source = svg_path.read_text(encoding="utf-8", errors="replace")
    source = re.sub(r"<script\b.*?</script>", "", source, flags=re.S | re.I)
    source = re.sub(r'\son[a-z]+="[^"]*"', "", source, flags=re.I)
    ET.register_namespace("", NS_SVG)
    ET.register_namespace("xlink", NS_XLINK)
    root = ET.fromstring(source)
    holder = next((g for g in root.iter() if _is(g, "SlideGroup")), root)
    slides = [g for g in holder.iter() if _is(g, "Slide") and any(_is(c, "Page") for c in g.iter())]
    if not slides:
        slides = [g for g in holder.iter() if _is(g, "Slide")]
    if not slides:
        raise PreviewError("LibreOffice wrote an SVG without slides.")
    defs = [child for child in root if child.tag.endswith("}defs")]
    # LibreOffice pools equal bitmaps (two identical orbs or shadows) and may then point to a
    # bitmap it did not write. The core keeps every orb and shadow distinct so this does not
    # happen; any pointer that still has no target is counted and reported in the audit.
    known = {node.attrib["id"] for node in root.iter() if "id" in node.attrib}
    href = "{%s}href" % NS_XLINK
    pages = []
    missing = 0
    for slide in slides:
        for node in slide.iter():
            target = (node.attrib.get(href) or node.attrib.get("href") or "")
            if node.tag.endswith("}use") and target.startswith("#") and target[1:] not in known:
                missing += 1
        slide.attrib.pop("visibility", None)
        page = ET.Element("{%s}svg" % NS_SVG, {
            "version": "1.1", "viewBox": root.attrib.get("viewBox", "0 0 33867 19050"),
            "preserveAspectRatio": "xMidYMid meet", "fill-rule": "evenodd",
            "stroke-width": root.attrib.get("stroke-width", "28.222"),
            "stroke-linejoin": root.attrib.get("stroke-linejoin", "round")})
        for item in defs:
            page.append(item)
        page.append(slide)
        pages.append(ET.tostring(page, encoding="unicode"))
    return pages, missing


def render_previews(deck: Path, out_dir: Path, soffice: str, browser: sk_browser.Browser, page_colour: str,
                    font_css: str = "", limit: int = 240) -> dict:
    """Writes <deck>.pdf and slides/slide-NN.png next to the deck. Returns their names."""
    work = Path(tempfile.mkdtemp(prefix="sk-glass-lo-"))
    try:
        profile = work / "lo-profile"
        pdf = _soffice(soffice, "pdf", deck, work, profile, limit)
        shutil.copy2(pdf, out_dir / (deck.stem + ".pdf"))
        svg = _soffice(soffice, "svg", deck, work, profile, limit)
        target_dir = out_dir / "slides"
        target_dir.mkdir(parents=True, exist_ok=True)
        css = ("html,body{margin:0;padding:0;width:%dpx;height:%dpx;overflow:hidden;background:#%s}"
               "svg{display:block;width:%dpx;height:%dpx}%s" % (PX_W, PX_H, page_colour, PX_W, PX_H, font_css))
        jobs, names = [], []
        pages, missing = _split(svg)
        for number, page in enumerate(pages, start=1):
            html = work / ("page-%02d.html" % number)
            html.write_text(sk_browser.page_html(page, css=css, title="slide %d" % number), encoding="utf-8")
            png = target_dir / ("slide-%02d.png" % number)
            jobs.append((html, png))
            names.append("slides/" + png.name)
        browser.map(lambda job: browser.screenshot(job[0], job[1], PX_W, PX_H), jobs)
        return {"pdf": deck.stem + ".pdf", "pngs": names, "size": [PX_W, PX_H], "renderer": "LibreOffice Impress",
                "effectsMissingInPreview": missing}
    finally:
        shutil.rmtree(work, ignore_errors=True)
