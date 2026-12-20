"""Browser pages for the show package: font faces, text fitting, and transparent sprite sheets.

Imported by render.py. Text is set by the headless browser (real shaping and line breaking); Python only
places the finished pixels. Each page is a local file loaded with the internet blocked.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

from PIL import Image, ImageChops

import kit_tools as tools

CJK = ("zh", "ja", "ko")
SHEET_W = 2048
PAGE_MAX_H = 6000


def text_lang(text: str, default: str = "en") -> str:
    if re.search(r"[\uac00-\ud7af\u1100-\u11ff\u3130-\u318f]", text):
        return "ko"
    if re.search(r"[\u3040-\u30ff\u31f0-\u31ff]", text):
        return "ja"
    if re.search(r"[\u3400-\u9fff\uf900-\ufaff]", text):
        return default if default in ("zh", "ja") else "zh"
    return "en"


def is_cjk(lang: str) -> bool:
    return lang in CJK


class FontPlan:
    """Resolve each font role of a look to files on this computer, without reading any task material."""

    def __init__(self, look: dict, index: tools.FontIndex, langs: list[str]):
        self.look = look
        self.aliases: dict[str, tools.Face] = {}
        self.stacks: dict[tuple, list[str]] = {}
        self.weights: dict[tuple, int] = {}
        self.used: dict[str, str] = {}
        self.missing: list[tuple[str, str]] = []
        self.notes: list[str] = []
        missing_names = set()
        for role, spec in look["fonts"].items():
            family, weight = spec["latin"]
            face = index.find(family, weight)
            if face is None:
                if family not in missing_names:
                    missing_names.add(family)
                    self.missing.append(("Font %s (OFL)" % family,
                                         "%s text of the %s look / 该风格的西文字体" % (role, look["name"]["en"])))
                continue
            alias = "k-%s-latin" % role
            self.aliases[alias] = face
            self.used[alias] = "%s (%s)" % (family, face.path.name)
            for lang in ["en"] + [l for l in langs if l in CJK]:
                self.stacks[(role, lang)] = [alias]
                self.weights[(role, lang)] = weight
            for lang in [l for l in langs if l in CJK]:
                chain = spec[lang]
                picked = None
                for n, (cfamily, cweight) in enumerate(chain):
                    cface = index.find(cfamily, cweight)
                    if cface is not None:
                        picked = (n, cfamily, cweight, cface)
                        break
                if picked is None:
                    last = chain[-1][0]
                    if last not in missing_names:
                        missing_names.add(last)
                        self.missing.append(("Font %s" % last, "%s text in %s / %s 文字" % (
                            {"zh": "Chinese", "ja": "Japanese", "ko": "Korean"}[lang], look["name"]["en"],
                            {"zh": "中文", "ja": "日文", "ko": "韩文"}[lang])))
                    continue
                n, cfamily, cweight, cface = picked
                calias = "k-%s-%s" % (role, lang)
                self.aliases[calias] = cface
                self.used[calias] = "%s (%s)" % (cfamily, cface.path.name)
                self.stacks[(role, lang)].append(calias)
                self.weights[(role, lang)] = cweight
                if n > 0:
                    note = "%s is not installed; %s uses the fallback %s." % (chain[0][0], lang, cfamily)
                    if note not in self.notes:
                        self.notes.append(note)

    def css(self) -> str:
        rules = []
        for alias, face in self.aliases.items():
            rules.append("@font-face{font-family:%s;src:%s;font-weight:1 1000;font-style:normal;font-display:block}"
                         % (tools.css_string(alias), face.css_src))
        return "\n".join(rules)

    def family(self, role: str, lang: str) -> str:
        stack = self.stacks.get((role, lang)) or self.stacks.get((role, "en"), [])
        return ",".join(tools.css_string(a) for a in stack)

    def weight(self, role: str, lang: str) -> int:
        return self.weights.get((role, lang), self.weights.get((role, "en"), 400))

    def uncovered(self, role: str, lang: str, text: str) -> list[str]:
        faces = [self.aliases[a] for a in self.stacks.get((role, lang), [])]
        gaps = []
        for char in text:
            if char.isspace() or char in gaps:
                continue
            if not any(face.covers(char) for face in faces):
                gaps.append(char)
        return gaps


# ---------------------------------------------------------------- text fitting

class Fit:
    """One text box: the browser chooses the largest listed size that fits the width and line limit."""

    def __init__(self, fid: str, text: str, role: str, lang: str, sizes: list, max_w: int, *, wrap: list | None = None,
                 lines: int = 1, leading: float = 1.1, tracking: float = 0.0, upper: bool = False,
                 align: str = "left", letters: bool = False, balance: bool = True):
        self.fid, self.text, self.role, self.lang = fid, text, role, lang
        self.sizes, self.max_w = list(sizes), int(max_w)
        self.wrap = list(wrap or [])
        self.lines, self.leading, self.tracking = lines, leading, tracking
        self.upper, self.align, self.letters, self.balance = upper, align, letters, balance
        self.result: dict = {}

    @property
    def size(self) -> float:
        return self.result.get("size", self.sizes[0])

    @property
    def w(self) -> float:
        return self.result.get("w", 0)

    @property
    def h(self) -> float:
        return self.result.get("h", self.size * self.leading)

    @property
    def nlines(self) -> int:
        return self.result.get("lines", 1)

    @property
    def overflow(self) -> bool:
        return bool(self.result.get("overflow"))

    def style(self, fonts: FontPlan, color: str, extra: str = "") -> str:
        lang = self.lang
        leading = self.leading if not is_cjk(lang) else max(self.leading, 1.2)
        parts = ["font-family:%s" % fonts.family(self.role, lang), "font-weight:%d" % fonts.weight(self.role, lang),
                 "font-size:%.2fpx" % self.size, "line-height:%.3f" % leading, "color:%s" % color,
                 "letter-spacing:%.3fem" % self.tracking, "text-align:%s" % self.align,
                 "width:%dpx" % self.max_w]
        parts.append("white-space:%s" % ("nowrap" if self.nlines <= 1 else "normal"))
        if self.upper:
            parts.append("text-transform:uppercase")
        parts.append(line_rules(lang))
        if self.nlines > 1 and self.balance:
            parts.append("text-wrap:balance")
        return ";".join(parts) + (";" + extra if extra else "")


def line_rules(lang: str) -> str:
    if lang == "ko":
        return "word-break:keep-all;overflow-wrap:normal"
    if lang in ("zh", "ja"):
        return "line-break:strict;word-break:normal;overflow-wrap:normal"
    return "overflow-wrap:normal;hyphens:manual"


BASE_CSS = """
html,body{margin:0;padding:0;background:transparent}
*{box-sizing:border-box;font-synthesis:none;-webkit-font-smoothing:antialiased}
.cell{position:absolute;overflow:hidden}
.abs{position:absolute}
.tx{position:absolute;font-kerning:normal;font-variant-ligatures:common-ligatures}
.cell[data-show] [data-part]{visibility:hidden}
"""

MEASURE_JS = r"""
(async function(){
  const out = document.getElementById('out');
  try {
    const fits = JSON.parse(document.getElementById('fits').textContent);
    const aliases = JSON.parse(document.getElementById('aliases').textContent);
    await Promise.all(aliases.map(a => document.fonts.load('40px "' + a[0] + '"', a[1]).catch(() => null)));
    await document.fonts.ready;
    const loaded = aliases.map(a => [a[0], document.fonts.check('40px "' + a[0] + '"', a[1])]);
    const host = document.getElementById('host');
    const res = {};
    for (const f of fits) {
      const el = document.createElement('div');
      el.className = 'tx';
      el.style.cssText = f.css;
      el.textContent = f.text;
      host.appendChild(el);
      const lineHeight = () => parseFloat(getComputedStyle(el).lineHeight);
      const textWidth = () => {
        const r = document.createRange(); r.selectNodeContents(el);
        let w = 0; for (const b of r.getClientRects()) w = Math.max(w, b.right - el.getBoundingClientRect().left);
        return w;
      };
      let pick = null;
      el.style.whiteSpace = 'nowrap';
      for (const s of f.sizes) {
        el.style.fontSize = s + 'px';
        if (textWidth() <= f.max_w + 0.5) { pick = {size: s, lines: 1}; break; }
      }
      if (!pick && f.lines > 1) {
        el.style.whiteSpace = 'normal';
        if (f.balance) el.style.textWrap = 'balance';
        for (const s of f.wrap) {
          el.style.fontSize = s + 'px';
          const n = Math.round(el.getBoundingClientRect().height / lineHeight());
          if (n <= f.lines && el.scrollWidth <= f.max_w + 0.5 && textWidth() <= f.max_w + 0.5) { pick = {size: s, lines: n}; break; }
        }
      }
      let overflow = false;
      if (!pick) {
        overflow = true;
        const s = (f.wrap.length ? f.wrap : f.sizes).slice(-1)[0];
        el.style.fontSize = s + 'px';
        el.style.whiteSpace = f.lines > 1 ? 'normal' : 'nowrap';
        pick = {size: s, lines: Math.max(1, Math.round(el.getBoundingClientRect().height / lineHeight()))};
      }
      const box = el.getBoundingClientRect();
      const item = {size: pick.size, lines: pick.lines, w: textWidth(), h: box.height, overflow: overflow,
                    lh: lineHeight()};
      if (f.letters) {
        const seg = new Intl.Segmenter(undefined, {granularity: 'grapheme'});
        const node = el.firstChild; const boxes = []; let i = 0;
        for (const g of seg.segment(f.text)) {
          const r = document.createRange(); r.setStart(node, g.index); r.setEnd(node, g.index + g.segment.length);
          const b = r.getBoundingClientRect();
          if (g.segment.trim()) boxes.push([b.left - box.left, b.top - box.top, b.width, b.height]);
          i++;
        }
        item.letters = boxes;
      }
      res[f.id] = item;
      host.removeChild(el);
    }
    out.textContent = JSON.stringify({ok: true, fits: res, loaded: loaded});
  } catch (e) {
    out.textContent = JSON.stringify({ok: false, error: String(e)});
  }
})();
"""


def measure(fits: list[Fit], fonts: FontPlan, browser: str, work: Path, profile: Path, pids: list) -> dict:
    """Ask the browser to fit every text box. Returns the per-font load results."""
    payload = []
    for fit in fits:
        payload.append({"id": fit.fid, "text": fit.text, "sizes": fit.sizes, "wrap": fit.wrap, "lines": fit.lines,
                        "max_w": fit.max_w, "letters": fit.letters, "balance": fit.balance,
                        "css": Fit.style(fit, fonts, "#000").replace("white-space:nowrap", "white-space:nowrap")})
    samples = []
    for alias in fonts.aliases:
        sample = "AaBb09" if alias.endswith("latin") else {"zh": "中文字幕", "ja": "日本語かな", "ko": "한국어"}.get(
            alias.rsplit("-", 1)[-1], "Aa")
        samples.append([alias, sample])
    page = work / "measure.html"
    page.write_text("<!doctype html><html><head><meta charset=utf-8><style>%s\n%s</style></head><body>"
                    "<div id=host style='position:absolute;left:0;top:0;width:4000px'></div>"
                    "<script type='application/json' id=fits>%s</script>"
                    "<script type='application/json' id=aliases>%s</script>"
                    "<pre id=out></pre><script>%s</script></body></html>" % (
                        fonts.css(), BASE_CSS, json_script(payload), json_script(samples), MEASURE_JS),
                    encoding="utf-8")
    dom = tools.run_browser(browser, page, (2000, 1200), profile, dump=True, budget_ms=8000, pids=pids)
    match = re.search(r'<pre id="out">(.*?)</pre>', dom, re.S)
    if not match or not match.group(1).strip():
        raise RuntimeError("The browser did not report the text measurements.")
    data = json.loads(html.unescape(match.group(1)))
    if not data.get("ok"):
        raise RuntimeError("Text measurement failed in the browser: %s" % data.get("error"))
    for fit in fits:
        fit.result = data["fits"].get(fit.fid, {})
    return dict(data.get("loaded", []))


def json_script(value) -> str:
    return json.dumps(value, ensure_ascii=False).replace("</", "<\\/")


# ---------------------------------------------------------------- sprite sheets

class Cell:
    """A rectangle of the final frame (x, y, w, h) drawn once per part on the sprite sheet."""

    def __init__(self, cid: str, x: int, y: int, w: int, h: int, inner: str, parts=("all",)):
        self.cid, self.x, self.y, self.w, self.h = cid, int(x), int(y), int(w), int(h)
        self.inner, self.parts = inner, list(parts)
        self.slots: dict[str, tuple[int, int, int]] = {}


class Sprite:
    def __init__(self, image: Image.Image, x: int, y: int):
        self.image, self.x, self.y = image, x, y

    @property
    def w(self):
        return self.image.width

    @property
    def h(self):
        return self.image.height


def capture(browser: str, html_path: Path, size: tuple[int, int], profile: Path, shot: Path, pids: list,
            attempts: int = 4) -> Image.Image:
    """Screenshot a page until two captures in a row are identical.

    On a busy computer headless Chrome can save a large page before every part of it is painted, which would
    silently shorten a sprite."""
    previous = None
    for _ in range(attempts):
        tools.run_browser(browser, html_path, size, profile, screenshot=shot, budget_ms=8000, pids=pids)
        with Image.open(shot) as opened:
            image = opened.convert("RGBA")
        if previous is not None and ImageChops.difference(image, previous).getbbox() is None:
            return image
        previous = image
    raise RuntimeError("The browser drew the same page differently %d times. Close other heavy programs and run "
                       "again." % attempts)


def render_cells(cells: list[Cell], fonts: FontPlan, browser: str, work: Path, profile: Path, pids: list,
                 extra_css: str = "") -> dict[tuple[str, str], Sprite]:
    """Lay the cells out on one or more sheets, screenshot each sheet and cut out every part."""
    pages, current, x, y, row = [], [], 0, 0, 0
    for cell in cells:
        for part in cell.parts:
            if x + cell.w > SHEET_W:
                x, y, row = 0, y + row + 8, 0
            if y + cell.h > PAGE_MAX_H and current:
                pages.append(current)
                current, x, y, row = [], 0, 0, 0
            current.append((cell, part, x, y))
            x += cell.w + 8
            row = max(row, cell.h)
    if current:
        pages.append(current)
    sprites = {}
    for n, page in enumerate(pages):
        width = max(px + c.w for c, _, px, _ in page)
        height = max(py + c.h for c, _, _, py in page)
        body = []
        for cell, part, px, py in page:
            show = "" if part == "all" else " data-show='%s'" % part
            body.append("<div class=cell%s style='left:%dpx;top:%dpx;width:%dpx;height:%dpx'>%s</div>" % (
                show, px, py, cell.w, cell.h, cell.inner))
        css = BASE_CSS + "\n" + extra_css + "\n" + "\n".join(
            ".cell[data-show='%s'] [data-part='%s']{visibility:visible}" % (p, p)
            for p in sorted({part for _, part, _, _ in page if part != "all"}))
        html_path = work / ("sheet-%02d.html" % n)
        html_path.write_text("<!doctype html><html><head><meta charset=utf-8><style>%s\n%s</style></head><body>%s"
                             "</body></html>" % (fonts.css(), css, "".join(body)), encoding="utf-8")
        shot = work / ("sheet-%02d.png" % n)
        sheet = capture(browser, html_path, (max(width, 400), max(height, 300)), profile, shot, pids)
        for cell, part, px, py in page:
            crop = sheet.crop((px, py, px + cell.w, py + cell.h))
            box = crop.getchannel("A").getbbox()
            if box is None:
                sprites[(cell.cid, part)] = Sprite(Image.new("RGBA", (1, 1)), cell.x, cell.y)
                continue
            sprites[(cell.cid, part)] = Sprite(crop.crop(box), cell.x + box[0], cell.y + box[1])
    return sprites


def esc(text: str) -> str:
    return html.escape(text, quote=True)
