"""Headless LibreOffice PPTX -> PDF + per-slide PNG + thumbnail sheet renderer (PPT-155).

Strict rules:
- NEVER touches WPS processes (wps/et/wpp/wpscloudsvr).
- Uses LibreOffice headless (`soffice --headless`) with a dedicated temporary
  `-env:UserInstallation=file:///...` directory cleaned up after every run.
- Converts PPTX -> preview.pdf AND PPTX -> SVG via LibreOffice (rendering native OOXML charts),
  splits each slide group cleanly (stripping LibreOffice's presentation script),
  rasterizes each slide at 1920x1080 (16:9) or 1440x1080 (4:3) via headless Chrome/Edge,
  and emits a zero-script static thumbnail inspection sheet (`preview-sheet.html`).
"""

from __future__ import annotations

import html as _html
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from xml.etree import ElementTree as ET

import sk_env


def _run_soffice(soffice: str, fmt: str, source: Path, out_dir: Path, profile_dir: Path, timeout: int = 180) -> None:
    cmd = [
        soffice,
        f"-env:UserInstallation=file:///{profile_dir.as_posix()}",
        "--headless",
        "--norestore",
        "--convert-to",
        fmt,
        "--outdir",
        str(out_dir),
        str(source),
    ]
    res = subprocess.run(
        cmd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
        check=False,
    )
    if res.returncode != 0:
        err = (res.stderr or res.stdout).decode("utf-8", "replace").strip()
        raise RuntimeError(f"LibreOffice convert-to {fmt} failed (exit {res.returncode}): {err[:300]}")


def _register_source_namespaces(svg_text: str) -> str:
    default_ns = ""
    head_match = re.search(r"<svg\b[^>]*>", svg_text, flags=re.DOTALL)
    if head_match:
        head = head_match.group(0)
        for prefix, uri in re.findall(r'\bxmlns(?::([A-Za-z0-9_-]+))?="([^"]+)"', head):
            if not prefix:
                default_ns = uri
                ET.register_namespace("", uri)
            else:
                ET.register_namespace(prefix, uri)
    return default_ns


def _extract_slide_svgs(combined_svg: Path, work_dir: Path) -> list[Path]:
    raw = combined_svg.read_text(encoding="utf-8", errors="replace")
    cleaned = re.sub(r"<script\b[^>]*>.*?</script>", "", raw, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(r'\s+onload="[^"]*"', "", cleaned, flags=re.IGNORECASE)

    default_ns = _register_source_namespaces(cleaned)
    root = ET.fromstring(cleaned)
    view_box = root.attrib.get("viewBox", "0 0 33867 19050")
    defs_els = [child for child in root if child.tag.endswith("defs")]

    slide_group = next(
        (el for el in root.iter() if el.tag.endswith("g") and el.attrib.get("class") == "SlideGroup"),
        None,
    )
    search_root = slide_group if slide_group is not None else root
    slide_nodes = [
        el for el in search_root.iter()
        if el.tag.endswith("g") and el.attrib.get("class") == "Slide" and any(c.attrib.get("class") == "Page" for c in el.iter())
    ]
    if not slide_nodes:
        slide_nodes = [el for el in search_root.iter() if el.tag.endswith("g") and el.attrib.get("class") == "Slide"]
    if not slide_nodes:
        raise RuntimeError("LibreOffice SVG export contained zero slide groups.")

    master_nodes = [el for el in root.iter() if el.tag.endswith("g") and el.attrib.get("class") == "Master_Slide"]
    master_map = {m.attrib.get("id", ""): m for m in master_nodes}

    svg_tag = f"{{{default_ns}}}svg" if default_ns else "svg"
    out_paths: list[Path] = []
    for idx, snode in enumerate(slide_nodes, start=1):
        snode.attrib["visibility"] = "visible"
        page = ET.Element(
            svg_tag,
            {
                "version": "1.1",
                "viewBox": view_box,
                "preserveAspectRatio": "xMidYMid meet",
                "fill-rule": "evenodd",
                "stroke-width": root.attrib.get("stroke-width", "28.222"),
                "stroke-linejoin": root.attrib.get("stroke-linejoin", "round"),
            },
        )
        for d in defs_els:
            page.append(d)
        mref = None
        for k, v in snode.attrib.items():
            if k.endswith("master-page"):
                mref = v
                break
        if mref and mref in master_map:
            page.append(master_map[mref])
        page.append(snode)
        svg_path = work_dir / f"slide-{idx:02d}.svg"
        svg_path.write_bytes(ET.tostring(page, encoding="utf-8", xml_declaration=True))
        out_paths.append(svg_path)
    return out_paths


def _screenshot_svg(browser: str, svg_path: Path, png_path: Path, width: int, height: int, timeout: int = 45) -> None:
    html_path = svg_path.with_suffix(".html")
    svg_text = svg_path.read_text(encoding="utf-8")
    html_doc = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<style>html,body{{margin:0;padding:0;width:{width}px;height:{height}px;overflow:hidden;background:#ffffff;}}"
        f"svg{{display:block;width:{width}px;height:{height}px;}}</style>"
        f"</head><body>{svg_text}</body></html>"
    )
    html_path.write_text(html_doc, encoding="utf-8")
    profile = Path(tempfile.mkdtemp(prefix="sk-lo-shot-"))
    try:
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-extensions",
            "--disable-sync",
            "--disable-background-networking",
            "--hide-scrollbars",
            "--force-device-scale-factor=1",
            f"--window-size={width},{height}",
            f"--user-data-dir={profile}",
            f"--screenshot={png_path}",
            html_path.resolve().as_uri(),
        ]
        res = subprocess.run(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
            check=False,
        )
        if res.returncode != 0 or not png_path.is_file() or png_path.stat().st_size == 0:
            err = (res.stderr or res.stdout).decode("utf-8", "replace").strip()
            raise RuntimeError(f"Browser PNG capture failed for {svg_path.name}: {err[:240]}")
    finally:
        shutil.rmtree(profile, ignore_errors=True)


def _write_thumbnail_sheet(out_dir: Path, title: str, png_names: list[str]) -> str:
    cards = "\n".join(
        f'<figure><img src="{_html.escape(name)}" alt="Slide {i}"><figcaption>Slide {i:02d} — {_html.escape(name)}</figcaption></figure>'
        for i, name in enumerate(png_names, start=1)
    )
    doc = (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        f"<title>{_html.escape(title)} — Preview Sheet</title>"
        "<style>"
        "body{font-family:system-ui,-apple-system,sans-serif;background:#f3f6fa;color:#0d1b2a;margin:24px;}"
        "h1{font-size:20px;margin:0 0 16px;} .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(420px,1fr));gap:16px;}"
        "figure{margin:0;background:#fff;border:1px solid #d5dfe9;border-radius:8px;overflow:hidden;}"
        "img{display:block;width:100%;height:auto;border-bottom:1px solid #e6ecf3;}"
        "figcaption{padding:8px 12px;font-size:13px;color:#334e68;font-weight:600;}"
        "</style></head><body>"
        f"<h1>{_html.escape(title)} — Slide Thumbnail Inspection ({len(png_names)} slides)</h1>"
        f"<div class='grid'>{cards}</div></body></html>"
    )
    sheet_path = out_dir / "preview-sheet.html"
    sheet_path.write_text(doc, encoding="utf-8")
    return sheet_path.name


def render_previews_via_libreoffice(
    pptx_path: Path,
    out_dir: Path,
    *,
    title: str = "Data Report Deck",
    size: str = "16:9",
    soffice: str | None = None,
    browser: str | None = None,
) -> dict:
    """Render preview.pdf, per-slide PNGs, and preview-sheet.html via LibreOffice headless."""
    soffice_bin = soffice or sk_env.find_soffice()
    if not soffice_bin:
        return {
            "rendered": False,
            "reason": "LibreOffice not found; delivered editable PPTX, speaker notes, and data audit only.",
            "pdf": None,
            "pngs": [],
            "sheet": None,
        }

    width, height = (1920, 1080) if size == "16:9" else (1440, 1080)
    lo_profile = Path(tempfile.mkdtemp(prefix="lo-ppt155-"))
    tmp_work = Path(tempfile.mkdtemp(prefix="lo-ppt155-work-"))
    try:
        _run_soffice(soffice_bin, "pdf", pptx_path, tmp_work, lo_profile)
        tmp_pdf = tmp_work / (pptx_path.stem + ".pdf")
        final_pdf = out_dir / "preview.pdf"
        if tmp_pdf.is_file():
            shutil.copy2(tmp_pdf, final_pdf)
        else:
            final_pdf = None

        _run_soffice(soffice_bin, "svg", pptx_path, tmp_work, lo_profile)
        tmp_svg = tmp_work / (pptx_path.stem + ".svg")
        png_names: list[str] = []
        sheet_name = None
        if tmp_svg.is_file():
            chosen_browser = browser
            if not chosen_browser:
                chosen_browser, _, _ = sk_env.find_working_browser(None)
            if chosen_browser:
                slide_svgs = _extract_slide_svgs(tmp_svg, tmp_work)
                for idx, s_svg in enumerate(slide_svgs, start=1):
                    png_path = out_dir / f"slide-{idx:02d}.png"
                    _screenshot_svg(chosen_browser, s_svg, png_path, width, height)
                    png_names.append(png_path.name)
                sheet_name = _write_thumbnail_sheet(out_dir, title, png_names)
            else:
                return {
                    "rendered": False,
                    "reason": "LibreOffice PDF created, but Chrome/Edge unavailable to rasterize per-slide PNGs.",
                    "pdf": final_pdf.name if final_pdf else None,
                    "pngs": [],
                    "sheet": None,
                }
        return {
            "rendered": True,
            "engine": "libreoffice-headless",
            "pdf": final_pdf.name if final_pdf else None,
            "pngs": png_names,
            "sheet": sheet_name,
            "resolution": f"{width}x{height}",
        }
    finally:
        shutil.rmtree(lo_profile, ignore_errors=True)
        shutil.rmtree(tmp_work, ignore_errors=True)
