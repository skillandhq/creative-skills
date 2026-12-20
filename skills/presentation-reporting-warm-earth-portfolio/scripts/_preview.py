"""PDF and per-slide PNG previews of the saved PPTX, made by headless LibreOffice and a browser.

LibreOffice runs with a throwaway profile of its own: once to write the PDF, once to write the
deck as one SVG document. Each slide of that SVG is then photographed by headless Chrome or Edge
at 1920 x 1080. Only these two programs are started, and only the processes started here are
waited on.
"""

from __future__ import annotations

from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

import sk_fonts

WIDTH, HEIGHT = 1920, 1080


class PreviewError(RuntimeError):
    """LibreOffice or the browser could not produce the preview."""


def _run(cmd: list, timeout: int, what: str) -> None:
    try:
        done = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        raise PreviewError("%s did not finish within %d s." % (what, timeout)) from None
    except OSError as exc:
        raise PreviewError("%s could not be started: %s" % (what, exc)) from None
    if done.returncode != 0:
        tail = (done.stderr or done.stdout).decode("utf-8", "replace").strip()[-300:]
        raise PreviewError("%s stopped with exit code %d: %s" % (what, done.returncode, tail))


def _lend_fonts(font_files) -> list:
    """Windows, only with --register-fonts: makes font files that are not installed visible to LibreOffice.

    LibreOffice is a separate process, so a registration private to this process (FR_PRIVATE) does
    not reach it; that was tried and the PDF still used substitute fonts. The files are therefore
    registered with AddFontResourceW for the current Windows sign-in session, which every program
    of that session can see while LibreOffice runs, and are unregistered again by _return_fonts()
    as soon as LibreOffice has finished. Nothing is copied into the system and no setting is
    written. Without --register-fonts this function is never called.
    """
    if sys.platform != "win32":
        return []
    try:
        import ctypes  # noqa: PLC0415

        gdi = ctypes.windll.gdi32
    except (ImportError, AttributeError, OSError):
        return []
    installed = [str(p).lower() for p in sk_fonts.system_font_dirs()]
    lent = []
    for src in font_files:
        path = str(Path(src).resolve())
        if any(path.lower().startswith(root) for root in installed):
            continue
        if gdi.AddFontResourceW(path) > 0:
            lent.append(path)
    return lent


def _return_fonts(lent: list) -> None:
    if not lent:
        return
    import ctypes  # noqa: PLC0415

    for path in lent:
        ctypes.windll.gdi32.RemoveFontResourceW(path)


def _office(soffice: str, fmt: str, source: Path, out_dir: Path, profile: Path) -> Path:
    _run([soffice, "-env:UserInstallation=" + profile.as_uri(), "--headless", "--norestore", "--nolockcheck",
          "--convert-to", fmt, "--outdir", str(out_dir), str(source)], 300, "LibreOffice (%s)" % fmt)
    result = out_dir / (source.stem + "." + fmt.split(":")[0])
    if not result.is_file() or result.stat().st_size == 0:
        raise PreviewError("LibreOffice wrote no %s file." % fmt)
    return result


def _slide_svgs(svg_path: Path, work: Path) -> list:
    """Writes one standalone SVG per slide. Script elements and event attributes are dropped."""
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
    slides = [n for n in root.iter(q + "g")
              if n.attrib.get("class") == "Slide" and not n.attrib.get("id", "").startswith("dummy")]
    if not slides:
        raise PreviewError("LibreOffice exported no slides.")
    shared = [child for child in root if child.tag == q + "defs"]
    masters = {}
    for item in root.iter(q + "g"):
        slide_id = master_id = ""
        for key, value in item.attrib.items():
            if key.endswith("}slide") or key == "ooo:slide":
                slide_id = value
            elif key.endswith("}master") or key == "ooo:master":
                master_id = value
        if slide_id and master_id:
            masters[slide_id] = master_id
    out = []
    for number, node in enumerate(slides, start=1):
        node.attrib["visibility"] = "visible"
        page = ET.Element(q + "svg", {
            "version": "1.1", "viewBox": root.attrib.get("viewBox", "0 0 33867 19050"),
            "preserveAspectRatio": "xMidYMid meet", "fill-rule": "evenodd",
            "stroke-width": root.attrib.get("stroke-width", "28.222"),
            "stroke-linejoin": root.attrib.get("stroke-linejoin", "round"),
        })
        for item in shared:
            page.append(item)
        # Background: the slide's own one when it has one, otherwise the one of its master.
        own = [g for d in node.iter(q + "defs") if d.attrib.get("class") == "SlideBackground" for g in list(d)]
        if own:
            ground = ET.SubElement(page, q + "g")
            for g in own:
                ground.append(g)
        elif masters.get(node.attrib.get("id", "")):
            ET.SubElement(page, q + "use", {"href": "#bg-" + masters[node.attrib["id"]]})
        page.append(node)
        target = work / ("slide-%02d.svg" % number)
        target.write_bytes(ET.tostring(page, encoding="utf-8"))
        out.append(target)
    return out


def _photograph(browser: str, svg: Path, png: Path, bg: str, font_css: str, work: Path) -> None:
    page = svg.with_suffix(".html")
    page.write_text(
        "<!doctype html><html><head><meta charset=\"utf-8\"><style>%s"
        "html,body{margin:0;padding:0;width:%dpx;height:%dpx;overflow:hidden;background:#%s}"
        "svg{display:block;width:%dpx;height:%dpx}</style></head><body>%s</body></html>"
        % (font_css, WIDTH, HEIGHT, bg, WIDTH, HEIGHT, svg.read_text(encoding="utf-8")),
        encoding="utf-8",
    )
    profile = Path(tempfile.mkdtemp(prefix="we-shot-", dir=str(work)))
    _run([browser, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
          "--disable-extensions", "--disable-sync", "--disable-background-networking", "--hide-scrollbars",
          "--force-device-scale-factor=1", "--window-size=%d,%d" % (WIDTH, HEIGHT), "--virtual-time-budget=5000",
          "--run-all-compositor-stages-before-draw",
          "--user-data-dir=%s" % profile, "--screenshot=%s" % png, page.resolve().as_uri()], 120, "Browser capture")
    if not png.is_file() or png.stat().st_size == 0:
        raise PreviewError("The browser wrote no image for %s." % png.name)


def png_size(path: Path):
    with open(path, "rb") as handle:
        head = handle.read(24)
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def render_previews(pptx: Path, out_dir: Path, *, soffice: str, browser: str, bg: str = "FFFFFF",
                    font_css: str = "", font_files=(), pdf_name: str = "portfolio.pdf", work_root=None,
                    register_fonts: bool = False) -> dict:
    work = Path(tempfile.mkdtemp(prefix="we-preview-", dir=str(work_root) if work_root else None))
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
        lent = _lend_fonts(font_files) if register_fonts else []
        try:
            pdf = _office(soffice, "pdf", pptx, conv, profile)
            shutil.copy2(pdf, out_dir / pdf_name)
            svg = _office(soffice, "svg", pptx, conv, profile)
        finally:
            _return_fonts(lent)
        slides_dir = out_dir / "slides"
        slides_dir.mkdir(parents=True, exist_ok=True)
        names = []
        sizes_ok = True
        for number, page in enumerate(_slide_svgs(svg, work), start=1):
            png = slides_dir / ("slide-%02d.png" % number)
            _photograph(browser, page, png, bg, font_css, work)
            sizes_ok = sizes_ok and png_size(png) == (WIDTH, HEIGHT)
            names.append("slides/" + png.name)
        return {"rendered": True, "pdf": pdf_name, "pdfBytes": (out_dir / pdf_name).stat().st_size, "pngs": names,
                "pixelSize": [WIDTH, HEIGHT], "sizesOk": sizes_ok, "renderer": "LibreOffice headless",
                "sessionFontsRegistered": len(lent)}
    finally:
        shutil.rmtree(work, ignore_errors=True)
