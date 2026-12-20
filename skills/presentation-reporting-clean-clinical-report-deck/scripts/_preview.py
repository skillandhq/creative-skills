"""Per-slide PNG previews and a PDF of the saved PPTX, rendered by headless LibreOffice.

LibreOffice runs with its own temporary profile and converts the deck to PDF and to one SVG
document; each slide of that SVG is then captured by headless Chrome or Edge at the slide's pixel
size. Only LibreOffice and the browser are started here, and only these child processes are
waited on. No other office suite is touched.
"""

from __future__ import annotations

from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from xml.etree import ElementTree as ET


class PreviewError(RuntimeError):
    """LibreOffice or the browser could not produce the preview."""


def _run(cmd: list, timeout: int, what: str) -> None:
    try:
        done = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        raise PreviewError("%s timed out after %d s." % (what, timeout)) from None
    except OSError as exc:
        raise PreviewError("%s could not start: %s" % (what, exc)) from None
    if done.returncode != 0:
        tail = (done.stderr or done.stdout).decode("utf-8", "replace").strip()[-300:]
        raise PreviewError("%s failed (exit %d): %s" % (what, done.returncode, tail))


def _convert(soffice: str, fmt: str, source: Path, out_dir: Path, profile: Path) -> Path:
    _run([soffice, "-env:UserInstallation=" + profile.as_uri(), "--headless", "--norestore", "--nolockcheck",
          "--convert-to", fmt, "--outdir", str(out_dir), str(source)], 240, "LibreOffice (%s)" % fmt)
    result = out_dir / (source.stem + "." + fmt.split(":")[0])
    if not result.is_file() or result.stat().st_size == 0:
        raise PreviewError("LibreOffice produced no %s file." % fmt)
    return result


def _split_slides(svg_path: Path, work: Path) -> list:
    """One standalone SVG per slide from LibreOffice's presentation SVG (scripts removed)."""
    raw = svg_path.read_text(encoding="utf-8", errors="replace")
    raw = re.sub(r"<script\b[^>]*>.*?</script>", "", raw, flags=re.DOTALL | re.IGNORECASE)
    raw = re.sub(r'\son[a-z]+="[^"]*"', "", raw, flags=re.IGNORECASE)
    head = re.search(r"<svg\b[^>]*>", raw, flags=re.DOTALL)
    default_ns = ""
    if head:
        for prefix, uri in re.findall(r'\bxmlns(?::([A-Za-z0-9_-]+))?="([^"]+)"', head.group(0)):
            ET.register_namespace(prefix or "", uri)
            if not prefix:
                default_ns = uri
    root = ET.fromstring(raw)
    q = ("{%s}" % default_ns) if default_ns else ""

    def klass(node, name):
        return node.tag == q + "g" and node.attrib.get("class") == name

    slides = [n for n in root.iter() if klass(n, "Slide") and not n.attrib.get("id", "").startswith("dummy")]
    if not slides:
        raise PreviewError("LibreOffice exported no slides.")
    defs = [child for child in root if child.tag == q + "defs"]
    out = []
    for number, node in enumerate(slides, start=1):
        node.attrib["visibility"] = "visible"
        page = ET.Element(q + "svg", {
            "version": "1.1", "viewBox": root.attrib.get("viewBox", "0 0 33867 19050"),
            "preserveAspectRatio": "xMidYMid meet", "fill-rule": "evenodd",
            "stroke-width": root.attrib.get("stroke-width", "28.222"),
            "stroke-linejoin": root.attrib.get("stroke-linejoin", "round"),
        })
        for d in defs:
            page.append(d)
        page.append(node)
        target = work / ("slide-%02d.svg" % number)
        target.write_bytes(ET.tostring(page, encoding="utf-8"))
        out.append(target)
    return out


def _capture(browser: str, svg: Path, png: Path, width: int, height: int, bg: str, font_css: str, work: Path) -> None:
    page = svg.with_suffix(".html")
    page.write_text(
        "<!doctype html><html><head><meta charset=\"utf-8\"><style>%s"
        "html,body{margin:0;padding:0;width:%dpx;height:%dpx;overflow:hidden;background:#%s}"
        "svg{display:block;width:%dpx;height:%dpx}</style></head><body>%s</body></html>"
        % (font_css, width, height, bg, width, height, svg.read_text(encoding="utf-8")),
        encoding="utf-8",
    )
    profile = Path(tempfile.mkdtemp(prefix="cc-shot-", dir=str(work)))
    _run([browser, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
          "--disable-extensions", "--disable-sync", "--disable-background-networking", "--hide-scrollbars",
          "--force-device-scale-factor=1", "--window-size=%d,%d" % (width, height), "--virtual-time-budget=4000",
          "--run-all-compositor-stages-before-draw",
          "--user-data-dir=%s" % profile, "--screenshot=%s" % png, page.resolve().as_uri()], 90, "Browser capture")
    if not png.is_file() or png.stat().st_size == 0:
        raise PreviewError("The browser wrote no image for %s." % png.name)


def png_size(path: Path):
    with open(path, "rb") as handle:
        head = handle.read(24)
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def render_previews(pptx: Path, out_dir: Path, *, soffice: str, browser: str, aspect: str, bg: str = "FFFFFF",
                    font_css: str = "", font_files=(), pdf_name: str = "report-deck.pdf") -> dict:
    width, height = (1920, 1080) if aspect == "16:9" else (1440, 1080)
    work = Path(tempfile.mkdtemp(prefix="cc-preview-"))
    try:
        profile = work / "lo-profile"
        fonts = profile / "user" / "fonts"
        fonts.mkdir(parents=True)
        for src in font_files:
            src = Path(src)
            if src.is_file() and not (fonts / src.name).exists():
                shutil.copy2(src, fonts / src.name)
        conv = work / "conv"
        conv.mkdir()
        pdf = _convert(soffice, "pdf", pptx, conv, profile)
        shutil.copy2(pdf, out_dir / pdf_name)
        svg = _convert(soffice, "svg", pptx, conv, profile)
        slides_dir = out_dir / "slides"
        slides_dir.mkdir(parents=True, exist_ok=True)
        names = []
        sizes_ok = True
        for number, page in enumerate(_split_slides(svg, work), start=1):
            png = slides_dir / ("slide-%02d.png" % number)
            _capture(browser, page, png, width, height, bg, font_css, work)
            sizes_ok = sizes_ok and png_size(png) == (width, height)
            names.append("slides/" + png.name)
        return {"rendered": True, "pdf": pdf_name, "pngs": names, "pixelSize": [width, height], "sizesOk": sizes_ok}
    finally:
        shutil.rmtree(work, ignore_errors=True)
