"""Previews drawn from the layout model: an HTML page with one SVG per slide, every text line
placed where the layout put it; Chrome or Edge in headless mode turns it into PNG files and a
PDF. Only allowed fonts are loaded (the Skill's bundled faces and installed families from the
allowlist); when one is missing, PNG and PDF are skipped and the reason is reported, so a
viewer's own fonts never end up in a delivered picture.

    info = preview.render(deck, out_dir, font_dirs=[...])
    # info["html"], info["png"] (list), info["pdf"], info["missing_fonts"], info["skipped"]
"""

from __future__ import annotations

import base64
import concurrent.futures
import html
import shutil
import tempfile
import time
from pathlib import Path

from . import richtext
from .env import _LAUNCH_FAILED, _existing_unique, _run_browser, find_browsers, local_font_dirs
from .fonts import FontLibrary, family_info
from .images import stored_crop
from .measure import is_ea_lang, uses_ea_font
from .slide import Connector, Picture, Shape, Table, picture_geometry
from .units import PX_PER_PT

FONT_FALLBACK = "skp-missing"


def _slug(family: str) -> str:
    return "skp-" + "".join(ch.lower() if ch.isalnum() else "-" for ch in family).strip("-")


def _color(hex_rgb: str | None) -> str:
    return "none" if not hex_rgb else "#" + hex_rgb.lstrip("#")


def _num(v: float) -> str:
    text = f"{v:.2f}".rstrip("0").rstrip(".")
    return text if text not in ("-0", "") else "0"


class FontPlan:
    """Which font files the preview may load, by (family, bold)."""

    def __init__(self, deck, font_dirs=(), *, fonts_dir=None) -> None:
        bundled = fonts_dir if fonts_dir is not None else getattr(deck, "fonts_dir", None)
        folders = [Path(bundled)] if bundled else []
        folders += local_font_dirs(font_dirs)
        self.library = FontLibrary(tuple(folders))
        self.faces: dict[tuple, object] = {}
        self.missing: list[str] = []
        self.synthetic_bold: list[str] = []

    def need(self, family: str, bold: bool) -> str:
        key = (family, bold)
        if key not in self.faces:
            face = self.library.find(family, bold, render=True)
            if face is None and bold:
                face = self.library.find(family, False, render=True)
                if face is not None and family not in self.synthetic_bold:
                    self.synthetic_bold.append(family)
            if face is None and family not in self.missing:
                self.missing.append(family)
            self.faces[key] = face
        return _slug(family)

    def css(self) -> str:
        rules = []
        for (family, bold), face in sorted(self.faces.items(), key=lambda kv: (kv[0][0], kv[0][1])):
            if face is None:
                continue
            weight = "100 900" if face.is_variable else ("700" if bold else "400")
            if not face.is_variable and bold and not face.is_bold:
                weight = "700"
            url = face.path.resolve().as_uri()
            fmt = "opentype" if face.path.suffix.lower() in (".otf", ".otc") else "truetype"
            rules.append(
                f"@font-face{{font-family:'{_slug(family)}';src:url('{url}') format('{fmt}');"
                f"font-weight:{weight};font-style:normal;font-display:block;}}"
            )
        return "\n".join(rules)

    def report(self) -> dict:
        return {
            "loaded": {f"{fam}{' bold' if b else ''}": (str(face.path) if face else None) for (fam, b), face in self.faces.items()},
            "missing": list(self.missing),
            "synthetic_bold": list(self.synthetic_bold),
        }


# --------------------------------------------------------------------------- geometry


def _shape_path(geom: str, x: float, y: float, w: float, h: float, adjust: dict) -> tuple[str, str]:
    """(element name, attributes) for a preset geometry."""
    if geom == "roundRect":
        adj = adjust.get("adj", 16667) / 100000
        r = min(w, h) * adj
        return "rect", f'x="{_num(x)}" y="{_num(y)}" width="{_num(w)}" height="{_num(h)}" rx="{_num(r)}" ry="{_num(r)}"'
    if geom == "ellipse":
        return "ellipse", f'cx="{_num(x + w / 2)}" cy="{_num(y + h / 2)}" rx="{_num(w / 2)}" ry="{_num(h / 2)}"'
    if geom == "diamond":
        pts = [(x + w / 2, y), (x + w, y + h / 2), (x + w / 2, y + h), (x, y + h / 2)]
    elif geom == "triangle":
        pts = [(x + w / 2, y), (x + w, y + h), (x, y + h)]
    elif geom == "homePlate":
        d = min(w, h) * adjust.get("adj", 50000) / 100000
        pts = [(x, y), (x + w - d, y), (x + w, y + h / 2), (x + w - d, y + h), (x, y + h)]
    elif geom == "chevron":
        d = min(w, h) * adjust.get("adj", 50000) / 100000
        pts = [(x, y), (x + w - d, y), (x + w, y + h / 2), (x + w - d, y + h), (x, y + h), (x + d, y + h / 2)]
    elif geom == "rightArrow":
        head = min(w, h) * adjust.get("adj2", 50000) / 100000
        shaft = h * adjust.get("adj1", 50000) / 100000
        top, bottom = y + (h - shaft) / 2, y + (h + shaft) / 2
        pts = [(x, top), (x + w - head, top), (x + w - head, y), (x + w, y + h / 2), (x + w - head, y + h), (x + w - head, bottom), (x, bottom)]
    else:
        return "rect", f'x="{_num(x)}" y="{_num(y)}" width="{_num(w)}" height="{_num(h)}"'
    return "polygon", 'points="' + " ".join(f"{_num(px)},{_num(py)}" for px, py in pts) + '"'


class _Defs:
    def __init__(self, prefix: str) -> None:
        self.items: list[str] = []
        self.prefix = prefix
        self.count = 0

    def add(self, body: str) -> str:
        self.count += 1
        ident = f"{self.prefix}-{self.count}"
        self.items.append(body.replace("@ID@", ident))
        return ident


def _fill_attr(fill, defs: _Defs, box) -> str:
    if fill is None:
        return 'fill="none"'
    if fill.gradient:
        x, y, w, h = box
        stops = "".join(
            f'<stop offset="{_num(pos)}" stop-color="{_color(c)}" stop-opacity="{_num(a)}"/>' for pos, c, a in fill.gradient
        )
        ident = defs.add(f'<linearGradient id="@ID@" gradientTransform="rotate({_num(fill.angle)} 0.5 0.5)">{stops}</linearGradient>')
        return f'fill="url(#{ident})"'
    if fill.color is None:
        return 'fill="none"'
    op = f' fill-opacity="{_num(fill.alpha)}"' if fill.alpha < 0.999 else ""
    return f'fill="{_color(fill.color)}"{op}'


DASHES = {"solid": None, "dash": (4, 3), "sysDash": (3, 1), "sysDot": (1, 1), "lgDash": (8, 3), "dashDot": (4, 3, 1, 3)}


def _stroke_attr(stroke) -> str:
    if stroke is None or stroke.color is None:
        return 'stroke="none"'
    out = f'stroke="{_color(stroke.color)}" stroke-width="{_num(stroke.width)}"'
    pattern = DASHES.get(stroke.dash)
    if pattern:
        out += ' stroke-dasharray="' + ",".join(_num(v * stroke.width) for v in pattern) + '"'
    if stroke.cap == "rnd":
        out += ' stroke-linecap="round"'
    return out


# --------------------------------------------------------------------------- text


def baseline_in_line(pitch: float, size: float) -> float:
    return richtext.first_line_baseline(pitch, size)


def _split_by_font(text: str, ea_run: bool) -> list:
    pieces: list = []
    for ch in text:
        ea = uses_ea_font(ch, ea_run)
        if pieces and pieces[-1][1] == ea:
            pieces[-1][0] += ch
        else:
            pieces.append([ch, ea])
    return pieces


def _text_svg(frame, x: float, y: float, w: float, h: float, fonts: FontPlan) -> str:
    layout = frame.layout
    if layout is None or not layout.lines:
        return ""
    ins = frame.insets
    inner_x, inner_y = x + ins.left, y + ins.top
    inner_w, inner_h = w - ins.left - ins.right, h - ins.top - ins.bottom
    offset = 0.0
    if frame.anchor == "ctr":
        offset = (inner_h - layout.height) / 2
    elif frame.anchor == "b":
        offset = inner_h - layout.height
    # Automatic numbers (arabicPeriod) count consecutive numbered paragraphs per level.
    numbers: dict[int, str] = {}
    counters: dict[int, int] = {}
    for pi, p in enumerate(frame.paragraphs):
        for level in [lv for lv in counters if lv > p.level]:
            del counters[level]
        if p.bullet == "number":
            counters[p.level] = counters.get(p.level, 0) + 1
            numbers[pi] = f"{counters[p.level]}."
        else:
            counters.pop(p.level, None)
    out = []
    for line in layout.lines:
        top = inner_y + offset + line.y
        size = line.bullet_size
        base = top + baseline_in_line(line.pitch, max([s.size for s in line.segments] or [size]))
        if line.bullet:
            fam = fonts.need(frame.spec.family, False)
            mark = numbers.get(line.para, "1.") if line.bullet == "number" else line.bullet
            out.append(
                f'<text x="{_num(inner_x + line.bullet_x)}" y="{_num(base)}" font-family="{fam}" font-size="{_num(size)}" '
                f'fill="{_color(line.bullet_color or frame.spec.color)}">{html.escape(mark)}</text>'
            )
        if line.align == "ctr":
            tx, anchor = inner_x + line.x + line.avail / 2, "middle"
        elif line.align == "r":
            tx, anchor = inner_x + line.x + line.avail, "end"
        else:
            tx, anchor = inner_x + line.x, "start"
        spans = []
        for seg in line.segments:
            if not seg.text:
                continue
            for piece, ea in _split_by_font(seg.text, is_ea_lang(seg.lang)):
                fam = fonts.need(seg.ea if ea else seg.latin, seg.bold)
                attrs = (
                    f'font-family="{fam}" font-size="{_num(seg.size)}" font-weight="{700 if seg.bold else 400}" '
                    f'fill="{_color(seg.color)}"'
                )
                if seg.italic:
                    attrs += ' font-style="italic"'
                if seg.underline:
                    attrs += ' text-decoration="underline"'
                span = f"<tspan {attrs}>{html.escape(piece)}</tspan>"
                if seg.link:
                    span = f'<a href="{html.escape(seg.link, quote=True)}">{span}</a>'
                spans.append(span)
        if spans:
            out.append(f'<text x="{_num(tx)}" y="{_num(base)}" text-anchor="{anchor}" xml:space="preserve">{"".join(spans)}</text>')
    return "".join(out)


# --------------------------------------------------------------------------- elements


def _picture_svg(el: Picture, defs: _Defs, assets: dict) -> str:
    img = el.image
    if img is None:
        return ""
    x, y, w, h, rot, mirror = picture_geometry(el)
    left, top, right, bottom = stored_crop(img, el.crop)
    fw = w / max(1e-6, 1 - left - right)
    fh = h / max(1e-6, 1 - top - bottom)
    ix, iy = x - left * fw, y - top * fh
    shape, attrs = _shape_path(el.geom, x, y, w, h, el.adjust)
    clip = defs.add(f'<clipPath id="@ID@"><{shape} {attrs}/></clipPath>')
    href = assets.get(img.sha256)
    if href is None:
        mime = "image/png" if img.kind == "png" else "image/jpeg"
        href = f"data:{mime};base64," + base64.b64encode(img.data).decode("ascii")
        assets[img.sha256] = href
    cx, cy = x + w / 2, y + h / 2
    transform = ""
    if rot or mirror:
        transform = f' transform="rotate({_num(rot)} {_num(cx)} {_num(cy)})'
        if mirror:
            transform += f" translate({_num(cx)} {_num(cy)}) scale(-1 1) translate({_num(-cx)} {_num(-cy)})"
        transform += '"'
    opacity = f' opacity="{_num(el.alpha)}"' if el.alpha < 0.999 else ""
    return (
        f'<g{transform}{opacity}><g clip-path="url(#{clip})"><image href="{href}" x="{_num(ix)}" y="{_num(iy)}" '
        f'width="{_num(fw)}" height="{_num(fh)}" preserveAspectRatio="none"/></g></g>'
    )


def _shape_svg(el: Shape, defs: _Defs, fonts: FontPlan) -> str:
    out = []
    has_paint = (el.fill and (el.fill.color or el.fill.gradient)) or (el.stroke and el.stroke.color)
    transform = ""
    if el.rotation or el.flip_h:
        cx, cy = el.x + el.w / 2, el.y + el.h / 2
        transform = f' transform="rotate({_num(el.rotation)} {_num(cx)} {_num(cy)})'
        if el.flip_h:
            transform += f" translate({_num(cx)} {_num(cy)}) scale(-1 1) translate({_num(-cx)} {_num(-cy)})"
        transform += '"'
    if has_paint:
        shape, attrs = _shape_path(el.geom, el.x, el.y, el.w, el.h, el.adjust)
        out.append(f"<{shape} {attrs} {_fill_attr(el.fill, defs, el.box)} {_stroke_attr(el.stroke)}{transform}/>")
    if el.text is not None:
        out.append(_text_svg(el.text, el.x, el.y, el.w, el.h, fonts))
    return "".join(out)


def _connector_svg(el: Connector) -> str:
    return (
        f'<line x1="{_num(el.x)}" y1="{_num(el.y)}" x2="{_num(el.x + el.w)}" y2="{_num(el.y + el.h)}" '
        f"{_stroke_attr(el.stroke)}/>"
    )


def _table_svg(el: Table, defs: _Defs, fonts: FontPlan) -> str:
    out = []
    ys = [el.y]
    for rh in el.row_heights:
        ys.append(ys[-1] + rh)
    xs = [el.x]
    for cw in el.col_widths:
        xs.append(xs[-1] + cw)
    for ri, row in enumerate(el.rows):
        for ci, cell in enumerate(row):
            x0, y0, x1, y1 = xs[ci], ys[ri], xs[ci + 1], ys[ri + 1]
            if cell.fill and cell.fill.color:
                out.append(f'<rect x="{_num(x0)}" y="{_num(y0)}" width="{_num(x1 - x0)}" height="{_num(y1 - y0)}" {_fill_attr(cell.fill, defs, (x0, y0, x1 - x0, y1 - y0))}/>')
    for ri, row in enumerate(el.rows):
        for ci, cell in enumerate(row):
            x0, y0, x1, y1 = xs[ci], ys[ri], xs[ci + 1], ys[ri + 1]
            for key, (ax, ay, bx, by) in (("t", (x0, y0, x1, y0)), ("b", (x0, y1, x1, y1)), ("l", (x0, y0, x0, y1)), ("r", (x1, y0, x1, y1))):
                stroke = cell.borders.get(key)
                if stroke is not None and stroke.color:
                    out.append(f'<line x1="{_num(ax)}" y1="{_num(ay)}" x2="{_num(bx)}" y2="{_num(by)}" {_stroke_attr(stroke)}/>')
            if cell.text is not None:
                out.append(_text_svg(cell.text, x0, y0, x1 - x0, y1 - y0, fonts))
    return "".join(out)


def slide_svg(deck, slide, number: int, fonts: FontPlan, assets: dict) -> str:
    W, H = deck.width, deck.height
    defs = _Defs(f"s{number}")
    body = []
    bg = slide.background
    if bg is None:
        body.append(f'<rect x="0" y="0" width="{_num(W)}" height="{_num(H)}" fill="{_color(deck.style.palette.background)}"/>')
    else:
        body.append(f'<rect x="0" y="0" width="{_num(W)}" height="{_num(H)}" {_fill_attr(bg, defs, (0, 0, W, H))}/>')
    for el in list(slide.elements) + deck._footer_elements(slide, number):
        if isinstance(el, Shape):
            body.append(_shape_svg(el, defs, fonts))
        elif isinstance(el, Connector):
            body.append(_connector_svg(el))
        elif isinstance(el, Picture):
            body.append(_picture_svg(el, defs, assets))
        elif isinstance(el, Table):
            body.append(_table_svg(el, defs, fonts))
    defs_xml = f"<defs>{''.join(defs.items)}</defs>" if defs.items else ""
    return (
        f'<svg viewBox="0 0 {_num(W)} {_num(H)}" '
        f'width="{_num(W * PX_PER_PT)}" height="{_num(H * PX_PER_PT)}" role="img" aria-label="slide {number}">'
        f"{defs_xml}{''.join(body)}</svg>"
    )


PAGE_CSS = """
html,body{margin:0;padding:0;background:#E5E7EB;}
body{font-family:sans-serif;}
.deck{display:flex;flex-direction:column;align-items:center;gap:28px;padding:28px 0;}
.slide{width:__W__px;height:__H__px;box-shadow:0 2px 12px rgba(0,0,0,.18);background:#fff;overflow:hidden;position:relative;}
.slide svg{display:block;}
.notes{width:__W__px;font-size:13px;color:#374151;white-space:pre-wrap;margin-top:-18px;}
.banner{max-width:__W__px;margin:16px auto 0;padding:10px 14px;background:#FEF3C7;color:#78350F;font-size:14px;border-radius:6px;}
svg text{font-kerning:none;font-variant-ligatures:none;font-feature-settings:"kern" 0,"liga" 0,"clig" 0;}
body.only{background:#fff;}
body.only .deck{padding:0;gap:0;}
body.only .slide{box-shadow:none;}
body.only .notes,body.only .banner,body.only .slide.hide{display:none;}
@page{size:__PW__pt __PH__pt;margin:0;}
@media print{html,body{background:#fff;}.deck{padding:0;gap:0;display:block;}.slide{box-shadow:none;break-after:page;page-break-after:always;}
.notes,.banner{display:none;}.slide{width:__PW__pt;height:__PH__pt;}.slide svg{width:100%;height:100%;}}
"""

ONLY_SCRIPT = (
    "(function(){var m=location.search.match(/only=(\\d+)/);if(!m)return;document.body.className='only';"
    "var n=parseInt(m[1],10);var s=document.querySelectorAll('.slide');"
    "for(var i=0;i<s.length;i++){if(i+1!==n){s[i].className+=' hide';}}})();"
)


def render_html(deck, path, *, font_dirs=(), show_notes: bool = True, title: str | None = None) -> dict:
    """Write the HTML preview. Returns {"html", "missing_fonts", "fonts"}."""
    path = Path(path)
    deck.finish_text()
    fonts = FontPlan(deck, font_dirs)
    assets: dict = {}
    sections = []
    for number, slide in enumerate(deck.slides, 1):
        svg = slide_svg(deck, slide, number, fonts, assets)
        notes = ""
        if show_notes and slide.notes:
            text = "\n".join(p.text for p in slide.notes)
            notes = f'<div class="notes">{html.escape(text)}</div>'
        sections.append(f'<div class="slide" id="slide-{number}">{svg}</div>{notes}')
    W, H = deck.width * PX_PER_PT, deck.height * PX_PER_PT
    css = (PAGE_CSS.replace("__W__", _num(W)).replace("__H__", _num(H)).replace("__PW__", _num(deck.width))
           .replace("__PH__", _num(deck.height)))
    banner = ""
    if fonts.missing:
        names = ", ".join(fonts.missing)
        links = "; ".join(f"{m}: {(family_info(m) or {}).get('download', '')}" for m in fonts.missing)
        banner = (
            f'<div class="banner">Missing fonts / 缺少字体: {html.escape(names)}. PNG and PDF previews were not made; '
            f"letters below may use other fonts. Install from / 下载地址: {html.escape(links)}</div>"
        )
    doc = (
        "<!doctype html><html lang=\"" + html.escape(deck.lang) + "\"><head><meta charset=\"utf-8\">"
        f"<title>{html.escape(title or deck.title or 'Preview')}</title><style>{fonts.css()}\n{css}</style></head>"
        f'<body>{banner}<div class="deck">{"".join(sections)}</div><script>{ONLY_SCRIPT}</script></body></html>'
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(doc, encoding="utf-8")
    return {"html": str(path), "missing_fonts": list(fonts.missing), "fonts": fonts.report()}


# --------------------------------------------------------------------------- browser


def _browser_args(browser: Path, profile: Path) -> list:
    args = [str(browser.resolve()), "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check"]
    args.append("--user-data-dir=" + str(profile))
    args += ["--hide-scrollbars", "--mute-audio", "--disable-extensions", "--disable-background-networking",
             "--disable-sync", "--allow-file-access-from-files", "--run-all-compositor-stages-before-draw"]
    return args


def _run(args: list, timeout: float, pids: list) -> int:
    status, _ = _run_browser(args, timeout, pids)
    return status


def render_images(html_path, out_dir, *, count: int, width_pt: float, height_pt: float, browser=None, png: bool = True,
                  pdf: bool = True, scale: float = 1.5, jobs: int = 2, timeout: float = 60, profile_root=None,
                  basename: str = "slide", pdf_name: str = "preview.pdf") -> dict:
    """Render previews with installed or supplied candidates, recording any unavailable outputs."""
    candidates = (_existing_unique(Path(path) for path in browser) if isinstance(browser, (tuple, list))
                  else find_browsers(browser))
    result = {"browser": str(candidates[0]) if candidates else None, "png": [], "pdf": None,
              "pids": [], "skipped": None}
    if not candidates:
        result["skipped"] = "no Chrome or Edge found / 没有找到 Chrome 或 Edge"
        return result
    html_path = Path(html_path).resolve()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    root = Path(profile_root) if profile_root else out_dir
    root.mkdir(parents=True, exist_ok=True)
    base_url = html_path.as_uri()
    width_px = int(round(width_pt * PX_PER_PT))
    height_px = int(round(height_pt * PX_PER_PT))
    profiles: list[Path] = []
    try:
        def attempt(target: Path, option: str, extra: list, url: str) -> Path | None:
            for candidate in candidates:
                for _try in range(2):
                    try:
                        profile = Path(tempfile.mkdtemp(prefix=".skp-browser-", dir=str(root)))
                        profiles.append(profile)
                        output = Path(tempfile.mkdtemp(prefix=".skp-output-", dir=str(target.parent)))
                        profiles.append(output)
                        pending = output / target.name
                        args = _browser_args(candidate, profile) + extra + [f"{option}={pending}", url]
                        status = _run(args, timeout, result["pids"])
                        if status == 0 and pending.is_file() and pending.stat().st_size:
                            pending.replace(target)
                            return candidate
                    except OSError:
                        continue
                    if status == _LAUNCH_FAILED:
                        break
            return None

        def one(n: int) -> tuple[Path, Path] | None:
            target = (out_dir / f"{basename}-{n:02d}.png").resolve()
            extra = [
                f"--window-size={width_px},{height_px}",
                f"--force-device-scale-factor={scale:g}",
                "--virtual-time-budget=6000",
            ]
            used = attempt(target, "--screenshot", extra, f"{base_url}?only={n}")
            return (target, used) if used is not None else None

        successful = None
        failures = []
        if png:
            with concurrent.futures.ThreadPoolExecutor(max_workers=min(2, max(1, jobs))) as pool:
                made = list(pool.map(one, range(1, count + 1)))
            for preview in made:
                if preview is not None:
                    target, used = preview
                    result["png"].append(str(target))
                    successful = successful or used
            if len(result["png"]) != count:
                failures.append(f"{count - len(result['png'])} slide images failed")
        if pdf:
            target = (out_dir / pdf_name).resolve()
            extra = ["--virtual-time-budget=8000", "--no-pdf-header-footer"]
            used = attempt(target, "--print-to-pdf", extra, base_url)
            if used is not None:
                result["pdf"] = str(target)
                successful = successful or used
            else:
                failures.append("PDF preview failed")
        if successful is not None:
            result["browser"] = str(successful)
        result["skipped"] = "; ".join(failures) or None
    finally:
        _remove_profiles(profiles)
    return result


def _remove_profiles(profiles: list) -> None:
    """Delete the temporary browser profiles. The browser's helper processes can hold files for a
    moment after it exits, so try again for up to five seconds instead of leaving folders behind."""
    left = list(profiles)
    for _try in range(10):
        for profile in list(left):
            shutil.rmtree(profile, ignore_errors=True)
            if not profile.exists():
                left.remove(profile)
        if not left:
            return
        time.sleep(0.5)


DOC_CSS = """
@page{size:A4;margin:18mm 16mm 18mm 16mm;}
html{background:#fff;}
body{margin:0 auto;max-width:178mm;font-family:__BODY__;font-size:11pt;line-height:1.6;color:#__TEXT__;
font-kerning:none;font-variant-ligatures:none;}
h1{font-family:__HEAD__;font-size:20pt;line-height:1.3;margin:0 0 4mm;color:#__TITLE__;}
h2{font-family:__HEAD__;font-size:14pt;line-height:1.35;margin:6mm 0 2mm;color:#__TITLE__;border-bottom:1pt solid #__ACCENT__;padding-bottom:1mm;}
h3{font-size:12pt;margin:4mm 0 1mm;}
p{margin:0 0 2.5mm;}
ul,ol{margin:0 0 3mm;padding-left:6mm;}
li{margin:0 0 1mm;}
table{border-collapse:collapse;width:100%;margin:2mm 0 4mm;font-size:10pt;}
th{background:#__ACCENT__;color:#fff;text-align:left;font-weight:700;}
th,td{border:0.5pt solid #__LINE__;padding:1.6mm 2.2mm;vertical-align:top;}
.qa{border:0.6pt solid #__LINE__;border-radius:2mm;padding:2.5mm 3.5mm;margin:0 0 3mm;break-inside:avoid;}
.qa .q{font-weight:700;margin-bottom:1.5mm;}
.qa .lines{border-bottom:0.5pt solid #__LINE__;height:7mm;}
.qa .a{color:#__MUTED__;}
.note{background:#__SURFACE__;padding:2.5mm 3.5mm;border-left:2pt solid #__ACCENT__;margin:0 0 3mm;}
.meta{color:#__MUTED__;font-size:9.5pt;margin-bottom:5mm;}
.break{break-after:page;page-break-after:always;}
@media screen{body{padding:14mm 0;}}
"""


def render_document(blocks, out_dir, *, lang: str, style, fonts_dir=None, font_dirs=(), name: str = "handout",
                    title: str = "", browser=None, pdf: bool = True, profile_root=None) -> dict:
    """An A4 document (handout, worksheet, answers) from blocks, as HTML and, with a browser, PDF.
    blocks: [{"h1"|"h2"|"h3"|"p"|"note"|"meta": text}, {"ul"|"ol": [items]},
    {"table": {"columns": [...], "rows": [[...]]}}, {"qa": {"q": text, "a": optional text, "lines": n}},
    {"break": True}]. Only allowed fonts are loaded; PDF is skipped when one is missing."""
    from .masters import cjk_font_for

    out_dir = Path(out_dir)
    plan = FontPlan(None, font_dirs, fonts_dir=fonts_dir)
    cjk = cjk_font_for(lang)
    body_fams = [plan.need(style.body_family, False)]
    head_fams = [plan.need(style.heading_family, True)]
    plan.need(style.body_family, True)
    if cjk:
        body_fams.append(plan.need(cjk, False))
        head_fams.append(plan.need(cjk, True))
    p = style.palette
    css = (DOC_CSS.replace("__BODY__", ",".join(f"'{f}'" for f in body_fams)).replace("__HEAD__", ",".join(f"'{f}'" for f in head_fams))
           .replace("__TEXT__", "1F2937").replace("__TITLE__", "111827").replace("__ACCENT__", p.accent if not p.dark else "2459D8")
           .replace("__LINE__", "C9D1DC").replace("__MUTED__", "5B6575").replace("__SURFACE__", "F3F5F9"))
    parts = []
    esc = html.escape
    for block in blocks:
        if not isinstance(block, dict) or not block:
            continue
        kind, value = next(iter(block.items()))
        if kind in ("h1", "h2", "h3", "p"):
            parts.append(f"<{kind}>{esc(str(value))}</{kind}>")
        elif kind in ("note", "meta"):
            parts.append(f'<div class="{kind}">{esc(str(value))}</div>')
        elif kind in ("ul", "ol"):
            items = "".join(f"<li>{esc(str(v))}</li>" for v in value)
            parts.append(f"<{kind}>{items}</{kind}>")
        elif kind == "table":
            head = "".join(f"<th>{esc(str(c))}</th>" for c in value.get("columns", []))
            rows = "".join("<tr>" + "".join(f"<td>{esc(str(c))}</td>" for c in r) + "</tr>" for r in value.get("rows", []))
            parts.append(f"<table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>")
        elif kind == "qa":
            q = esc(str(value.get("q", "")))
            a = value.get("a")
            lines = int(value.get("lines", 0) or 0)
            inner = f'<div class="q">{q}</div>' + '<div class="lines"></div>' * lines
            if a:
                inner += f'<div class="a">{esc(str(a))}</div>'
            parts.append(f'<div class="qa">{inner}</div>')
        elif kind == "break":
            parts.append('<div class="break"></div>')
    doc = (
        f'<!doctype html><html lang="{esc(lang)}"><head><meta charset="utf-8"><title>{esc(title or name)}</title>'
        f"<style>{plan.css()}\n{css}</style></head><body>{''.join(parts)}</body></html>"
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    html_path = out_dir / f"{name}.html"
    html_path.write_text(doc, encoding="utf-8")
    info = {"html": str(html_path), "pdf": None, "missing_fonts": list(plan.missing), "pids": [], "skipped": None}
    if plan.missing:
        info["skipped"] = "missing fonts: " + ", ".join(plan.missing)
        return info
    if pdf:
        made = render_images(html_path, out_dir, count=0, width_pt=595, height_pt=842, browser=browser, png=False, pdf=True,
                             profile_root=profile_root, pdf_name=f"{name}.pdf")
        info.update({"pdf": made["pdf"], "pids": made["pids"], "skipped": made["skipped"], "browser": made["browser"]})
    return info


def render(deck, out_dir, *, font_dirs=(), browser=None, png: bool = True, pdf: bool = True, scale: float = 1.5,
           jobs: int = 2, profile_root=None, html_name: str = "preview.html") -> dict:
    """HTML preview, then PNG and PDF when every allowed font was found and a browser exists."""
    out_dir = Path(out_dir)
    info = render_html(deck, out_dir / html_name, font_dirs=font_dirs)
    info.update({"png": [], "pdf": None, "pids": [], "browser": None, "skipped": None})
    if info["missing_fonts"]:
        info["skipped"] = "missing fonts: " + ", ".join(info["missing_fonts"])
        return info
    if not (png or pdf):
        return info
    images = render_images(out_dir / html_name, out_dir, count=len(deck.slides), width_pt=deck.width, height_pt=deck.height,
                           browser=browser, png=png, pdf=pdf, scale=scale, jobs=jobs, profile_root=profile_root)
    info.update(images)
    return info
