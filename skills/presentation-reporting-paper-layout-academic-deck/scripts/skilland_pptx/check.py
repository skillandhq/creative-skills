"""Check a PPTX file: the package structure, the required parts and ids, and what a reader will
see (titles, notes, alternative text, languages, allowed fonts, minimum sizes, text that may not
fit, shapes off the slide, overlapping text and contrast). Standard library only. The fit
estimate measures the text in the file again with the rules of richtext.TextFrame.lay_out.

    python -m skilland_pptx.check deck.pptx --fonts-dir fonts --json report.json --markdown report.md

Exit codes: 0 no errors, 1 errors found, 2 the file cannot be read or is not a PPTX.
"""

from __future__ import annotations

import argparse
import colorsys
import hashlib
import json
import math
import posixpath
import re
import sys
import zipfile
import zlib
from pathlib import Path
from xml.etree import ElementTree as ET

from .deck import bundled_faces
from .fonts import allowed_families
from .measure import Glyph, WidthModel, add_autospace, is_ea_lang, wrap
from .opc import file_content_digest
from .richtext import HEIGHT_FILL, WIDTH_SAFETY
from .styles import contrast_ratio
from .xmlw import CT, NS, REL, qname

LEVELS = ("error", "warning", "info")
LEVEL_NAMES = {"zh": {"error": "错误", "warning": "警告", "info": "提示"},
               "en": {"error": "Error", "warning": "Warning", "info": "Note"}}
ROLE_NAMES = {"zh": {"title": "标题", "body": "正文", "small": "小字"},
              "en": {"title": "title", "body": "body", "small": "small"}}

EMU_PER_PT = 12700.0
DEFAULT_INSETS = (91440, 45720, 91440, 45720)  # left, top, right, bottom in EMU (bodyPr and tcPr defaults)
OVERFLOW_TOLERANCE = 0.5  # points beyond the inner box before text counts as spilling out
OFF_SLIDE_TOLERANCE = 1.0
OVERLAP_SHARE = 0.04
WIDTH_EPSILON = 0.001  # points; the file stores whole EMU, so widths come back a hair different
DEFAULT_SIZE = 18.0
SLIDE_ID_RANGE = (256, 2147483647)
MASTER_ID_RANGE = (2147483648, 4294967295)
SLIDE_SIZE_RANGE = (914400, 51206400)
MAX_XML_BYTES = 64 * 1024 * 1024

PRESENTATION_TYPES = (
    CT["presentation"],
    "application/vnd.openxmlformats-officedocument.presentationml.slideshow.main+xml",
    "application/vnd.openxmlformats-officedocument.presentationml.template.main+xml",
)
HANDOUT_TYPE = "application/vnd.openxmlformats-officedocument.presentationml.handoutMaster+xml"
EXPECTED_TYPES = {
    REL["officeDocument"]: PRESENTATION_TYPES,
    REL["slide"]: (CT["slide"],),
    REL["slideLayout"]: (CT["slideLayout"],),
    REL["slideMaster"]: (CT["slideMaster"],),
    REL["notesSlide"]: (CT["notesSlide"],),
    REL["notesMaster"]: (CT["notesMaster"],),
    REL["theme"]: (CT["theme"],),
    REL["coreProperties"]: (CT["coreProperties"],),
    REL["extendedProperties"]: (CT["extendedProperties"],),
}
REL_KIND = {value: key for key, value in REL.items()}
XML_TYPES = ("application/xml", "text/xml")


def _a(local: str) -> str:
    return qname("a", local)


def _p(local: str) -> str:
    return qname("p", local)


R_PREFIX = "{" + NS["r"] + "}"
R_ID = R_PREFIX + "id"
CT_TYPES, CT_DEFAULT, CT_OVERRIDE = qname("ct", "Types"), qname("ct", "Default"), qname("ct", "Override")
PR_RELS, PR_REL = qname("pr", "Relationships"), qname("pr", "Relationship")

A_P, A_R, A_FLD, A_BR, A_T = _a("p"), _a("r"), _a("fld"), _a("br"), _a("t")
A_PPR, A_RPR, A_END, A_DEFRPR = _a("pPr"), _a("rPr"), _a("endParaRPr"), _a("defRPr")
A_BODYPR, A_LSTSTYLE = _a("bodyPr"), _a("lstStyle")
A_LNSPC, A_SPCBEF, A_SPCAFT, A_SPCPTS, A_SPCPCT = _a("lnSpc"), _a("spcBef"), _a("spcAft"), _a("spcPts"), _a("spcPct")
A_NORMAUTOFIT, A_SPAUTOFIT, A_NOAUTOFIT = _a("normAutofit"), _a("spAutoFit"), _a("noAutofit")
A_XFRM, A_OFF, A_EXT, A_CHOFF, A_CHEXT = _a("xfrm"), _a("off"), _a("ext"), _a("chOff"), _a("chExt")
A_SOLID, A_NOFILL, A_GRAD, A_GS = _a("solidFill"), _a("noFill"), _a("gradFill"), _a("gs")
A_BLIPFILL, A_PATT, A_GRPFILL = _a("blipFill"), _a("pattFill"), _a("grpFill")
A_LATIN, A_EA, A_CS, A_SYM, A_BUFONT, A_FONT = _a("latin"), _a("ea"), _a("cs"), _a("sym"), _a("buFont"), _a("font")
A_HLINKCLICK, A_HLINKHOVER = _a("hlinkClick"), _a("hlinkHover")
A_GRAPHIC, A_GRAPHICDATA, A_TBL = _a("graphic"), _a("graphicData"), _a("tbl")
A_TBLGRID, A_GRIDCOL, A_TR, A_TC, A_TXBODY, A_TCPR = _a("tblGrid"), _a("gridCol"), _a("tr"), _a("tc"), _a("txBody"), _a("tcPr")
A_THEME_ELEMENTS, A_CLRSCHEME, A_FONTSCHEME = _a("themeElements"), _a("clrScheme"), _a("fontScheme")
A_MAJOR, A_MINOR, A_FILLREF, A_FONTREF = _a("majorFont"), _a("minorFont"), _a("fillRef"), _a("fontRef")

P_SP, P_PIC, P_CXN, P_GRP, P_GF = _p("sp"), _p("pic"), _p("cxnSp"), _p("grpSp"), _p("graphicFrame")
P_TXBODY, P_SPPR, P_GRPSPPR, P_XFRM, P_STYLE = _p("txBody"), _p("spPr"), _p("grpSpPr"), _p("xfrm"), _p("style")
P_CNVPR, P_CNVSPPR, P_NVPR, P_PH, P_NVSPPR, P_NVPICPR = _p("cNvPr"), _p("cNvSpPr"), _p("nvPr"), _p("ph"), _p("nvSpPr"), _p("nvPicPr")
NV_TAGS = frozenset(_p(n) for n in ("nvSpPr", "nvPicPr", "nvGraphicFramePr", "nvCxnSpPr", "nvGrpSpPr"))
SHAPE_TAGS = frozenset((P_SP, P_PIC, P_CXN, P_GF))
SHAPE_ROOTS = frozenset(_p(n) for n in ("sld", "sldLayout", "sldMaster", "notes", "notesMaster", "handoutMaster"))
FONT_TAGS = frozenset((A_LATIN, A_EA, A_CS, A_SYM, A_BUFONT))
TITLE_TYPES = ("title", "ctrTitle")
BODY_TYPES = ("body", "obj", "subTitle", "tbl", "chart", "dgm", "media", "clipArt", "pic")
SMALL_TYPES = ("dt", "ftr", "sldNum", "hdr")
TRUE = ("1", "true", "on")

_HEX = re.compile(r"^[0-9A-F]{6}$")
_DECL = re.compile(rb"^(?:\xef\xbb\xbf)?<\?xml[^>]*?encoding\s*=\s*[\"']utf-8[\"']", re.IGNORECASE)
_RELS_NAME = re.compile(r"^(?:(.*)/)?_rels/([^/]*)\.rels$", re.IGNORECASE)
_PCT = re.compile(rb"%([0-9A-Fa-f]{2})")
DEFAULT_CLRMAP = {"bg1": "lt1", "tx1": "dk1", "bg2": "lt2", "tx2": "dk2"}
PRESET_COLORS = {"black": "000000", "white": "FFFFFF", "red": "FF0000", "green": "008000", "blue": "0000FF",
                 "yellow": "FFFF00", "gray": "808080", "grey": "808080", "darkGray": "A9A9A9", "lightGray": "D3D3D3"}

# Shape names written by components.py and deck.py. Names the table does not know count as body text.
_SMALL_NAMES = re.compile(
    r"^(?:Kicker|Caption|Footer|Slide Number|Meta|Contact|Attribution|Section Number|Quote Mark"
    r"|(?:Legend|Time|Period|Status|Bar Label|Progress Label|Percent|Task|Agenda Number) \d+"
    r"|Bar Value \d+(?:\.\d+)?|Card \d+ Tag)$"
)
_BODY_NAMES = re.compile(
    r"^(?:Subtitle|Body|Callout|Picture Heading|Quote|Card \d+ (?:Title|Body|Footer)"
    r"|(?:Label|Value|Delta|Agenda Item|Event|Detail) \d+)$"
)


def shape_role(name: str, placeholder: str | None = None) -> str:
    """Role of a text shape for minimum sizes: "title", "body" or "small" (names from components.py)."""
    name = (name or "").strip()
    if name == "Title":
        return "title"
    if _SMALL_NAMES.match(name):
        return "small"
    if _BODY_NAMES.match(name):
        return "body"
    if placeholder in TITLE_TYPES:
        return "title"
    if placeholder in SMALL_TYPES:
        return "small"
    return "body"


class CheckError(Exception):
    """The file cannot be read or is not a PPTX package (exit code 2)."""

    def __init__(self, message: str, message_zh: str) -> None:
        super().__init__(message)
        self.message = message
        self.message_zh = message_zh


class Report:
    """What the check found. items: dicts with level (error, warning, info), code, slide (number or
    None), shape (name or None), part, message (English) and message_zh (Chinese)."""

    def __init__(self, path) -> None:
        self.path = str(path)
        self.items: list = []
        self.stats: dict = {}
        self.boxes: list = []  # every measured text box: slide, shape, fill (share of the inner height)...

    def add(self, level: str, code: str, message: str, message_zh: str, *, slide=None, shape=None, part=None) -> dict:
        if level not in LEVELS:
            raise ValueError(f"unknown level {level!r}")
        item = {"level": level, "code": code, "slide": slide, "shape": shape, "part": part,
                "message": message, "message_zh": message_zh}
        self.items.append(item)
        return item

    def count(self, level: str) -> int:
        return sum(1 for item in self.items if item["level"] == level)

    @property
    def errors(self) -> int:
        return self.count("error")

    @property
    def warnings(self) -> int:
        return self.count("warning")

    @property
    def infos(self) -> int:
        return self.count("info")

    @property
    def passed(self) -> bool:
        return self.errors == 0

    @property
    def exit_code(self) -> int:
        return 0 if self.passed else 1

    def codes(self, level: str | None = None) -> set:
        return {item["code"] for item in self.items if level is None or item["level"] == level}

    def find(self, code: str) -> list:
        return [item for item in self.items if item["code"] == code]

    def summary_en(self) -> str:
        counts = ((self.errors, "error"), (self.warnings, "warning"), (self.infos, "note"))
        return ", ".join(f"{n} {word}{'' if n == 1 else 's'}" for n, word in counts)

    def to_dict(self) -> dict:
        return {
            "file": self.path,
            "passed": self.passed,
            "exit_code": self.exit_code,
            "summary": {level: self.count(level) for level in LEVELS},
            "items": [dict(item) for item in self.items],
            "stats": self.stats,
            "boxes": [dict(box) for box in self.boxes],
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)

    def to_markdown(self, lang: str = "zh") -> str:
        zh = lang != "en"
        labels = LEVEL_NAMES["zh" if zh else "en"]
        s = self.stats
        name = Path(self.path).name
        boxes = s.get("text_boxes", 0)
        fullest_share = f"{s.get('max_fill', 0.0) * 100:.1f}%"
        if zh:
            verdict = "通过" if self.passed else "不通过"
            lines = [f"# PPTX 检查报告：{name}", "",
                     f"- 结论：**{verdict}**。错误 {self.errors} 个，警告 {self.warnings} 个，提示 {self.infos} 个。",
                     f"- {s.get('slides', 0)} 页，{s.get('parts', 0)} 个部件；量了 {boxes} 个文字框，最满的占内框高度 {fullest_share}。"]
            if s.get("sha256"):
                lines.append(f"- 文件 {s.get('bytes', 0):,} 字节；SHA-256 `{s['sha256']}`；内容摘要 `{s.get('content_sha256') or '-'}`。")
            if s.get("fonts"):
                lines.append(f"- 文件里写到的字体：{'、'.join(s['fonts'])}。")
        else:
            verdict = "PASS" if self.passed else "FAIL"
            lines = [f"# PPTX check: {name}", "",
                     f"- Result: **{verdict}**. {self.summary_en()}.",
                     f"- {s.get('slides', 0)} slides, {s.get('parts', 0)} parts; {boxes} text boxes measured, "
                     f"the fullest uses {fullest_share} of its inner height."]
            if s.get("sha256"):
                lines.append(f"- {s.get('bytes', 0):,} bytes; SHA-256 `{s['sha256']}`; content digest `{s.get('content_sha256') or '-'}`.")
            if s.get("fonts"):
                lines.append(f"- Fonts named in the file: {', '.join(s['fonts'])}.")
        order = {level: i for i, level in enumerate(LEVELS)}
        groups: dict = {}
        for index, item in enumerate(self.items):
            groups.setdefault(item["slide"], []).append((order[item["level"]], index, item))
        if not self.items:
            lines += ["", "没有发现问题。" if zh else "No problems found."]
        for slide in sorted(groups, key=lambda k: (k is not None, k or 0)):
            if slide is None:
                heading = "## 全篇" if zh else "## Whole file"
            else:
                heading = f"## 第 {slide} 页" if zh else f"## Slide {slide}"
            lines += ["", heading, ""]
            for _rank, _index, item in sorted(groups[slide], key=lambda t: (t[0], t[1])):
                where = ""
                if item["shape"]:
                    where = f"「{item['shape']}」" if zh else f" \u201c{item['shape']}\u201d"
                text = item["message_zh"] if zh else item["message"]
                lines.append(f"- **{labels[item['level']]}** `{item['code']}`{where}{'：' if zh else ': '}{text}")
        fullest = s.get("fullest") or []
        if fullest:
            lines += ["", "## 最满的文字框" if zh else "## Fullest text boxes", ""]
            lines.append("| 页 | 形状 | 占内框高度 | 字号（磅） |" if zh else "| Slide | Shape | Share of inner height | Size (pt) |")
            lines.append("|---|---|---|---|")
            for box in fullest:
                shape = str(box.get("shape") or "").replace("|", "/")
                size = _num(box["size"]) if box.get("size") else "-"
                lines.append(f"| {box.get('slide')} | {shape} | {box.get('fill', 0) * 100:.1f}% | {size} |")
        return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- small helpers


def _num(value: float) -> str:
    return f"{round(float(value), 1):g}"


def _int(value, default=None):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _local(tag) -> str:
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def _unquote(text: str) -> str:
    """Decode %XX escapes (UTF-8) in a part name or relationship target."""
    if "%" not in text:
        return text
    raw = _PCT.sub(lambda m: bytes([int(m.group(1), 16)]), text.encode("utf-8"))
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return text


def _bad_name(name: str):
    """(English, Chinese) reason a zip entry name is not a valid part name, or None."""
    if name.startswith("/"):
        return "starts with a slash", "以斜杠开头"
    if "\\" in name:
        return "contains a backslash", "含有反斜杠"
    if any(ord(ch) < 32 for ch in name):
        return "contains control characters", "含有控制字符"
    for segment in name.split("/"):
        if segment == "":
            return "has an empty segment", "有空的路径段"
        if segment in (".", ".."):
            return "has a . or .. segment", "有 . 或 .. 路径段"
        if segment.endswith("."):
            return "has a segment ending with a dot", "有以点结尾的路径段"
    return None


def _rels_source(name: str):
    """The part a relationships part belongs to ("" for the package), or None for other parts."""
    match = _RELS_NAME.match(name)
    if not match:
        return None
    folder, base = match.group(1), match.group(2)
    if base == "":
        return folder + "/" if folder else ""
    return (folder + "/" if folder else "") + base


def _resolve(source: str, target: str):
    target = target.split("#", 1)[0]
    if not target:
        return None
    if target.startswith("/"):
        path = target.lstrip("/")
    else:
        base = posixpath.dirname(source)
        path = posixpath.join(base, target) if base else target
    path = posixpath.normpath(path)
    if path in (".", "..") or path.startswith("../"):
        return None
    return _unquote(path)


def _ph_of(el):
    """(type, idx) of a placeholder shape, or None."""
    for child in el:
        if child.tag in NV_TAGS:
            nvpr = child.find(P_NVPR)
            ph = nvpr.find(P_PH) if nvpr is not None else None
            if ph is None:
                return None
            return ph.get("type") or "obj", ph.get("idx") or "0"
    return None


def _name_of(el) -> str:
    for child in el:
        if child.tag in NV_TAGS:
            c = child.find(P_CNVPR)
            return (c.get("name") or "") if c is not None else ""
    return ""


def _body_text(body) -> str:
    return "\n".join("".join(t.text or "" for t in p.iter(A_T)) for p in body.findall(A_P))


def _xfrm_box(xfrm):
    """(x, y, cx, cy, rotation in degrees) of an xfrm element, in EMU, or None."""
    if xfrm is None:
        return None
    off, ext = xfrm.find(A_OFF), xfrm.find(A_EXT)
    if off is None or ext is None:
        return None
    return (_int(off.get("x"), 0) or 0, _int(off.get("y"), 0) or 0, _int(ext.get("cx"), 0) or 0,
            _int(ext.get("cy"), 0) or 0, (_int(xfrm.get("rot"), 0) or 0) / 60000.0)


def _bbox(x: float, y: float, w: float, h: float, rot: float) -> tuple:
    if not rot % 360:
        return (x, y, w, h)
    rad = math.radians(rot)
    c, s = abs(math.cos(rad)), abs(math.sin(rad))
    bw, bh = w * c + h * s, w * s + h * c
    return (x + w / 2 - bw / 2, y + h / 2 - bh / 2, bw, bh)


def _blend(top: str, bottom: str, alpha: float) -> str:
    out = []
    for i in (0, 2, 4):
        t, b = int(top[i:i + 2], 16), int(bottom[i:i + 2], 16)
        out.append(int(round(alpha * t + (1 - alpha) * b)))
    return "%02X%02X%02X" % tuple(out)


def _modified(base: str, el) -> tuple:
    """Apply the DrawingML colour modifiers alpha, lumMod, lumOff, tint and shade to RRGGBB."""
    r, g, b = (int(base[i:i + 2], 16) / 255 for i in (0, 2, 4))
    alpha = 1.0
    for mod in el:
        name = _local(mod.tag)
        val = (_int(mod.get("val"), 0) or 0) / 100000
        if name == "alpha":
            alpha = max(0.0, min(1.0, val))
        elif name in ("lumMod", "lumOff"):
            hue, light, sat = colorsys.rgb_to_hls(r, g, b)
            light = light * val if name == "lumMod" else light + val
            r, g, b = colorsys.hls_to_rgb(hue, max(0.0, min(1.0, light)), sat)
        elif name == "tint":
            r, g, b = (1 - (1 - c) * val for c in (r, g, b))
        elif name == "shade":
            r, g, b = (c * val for c in (r, g, b))
    return "".join("%02X" % int(round(max(0.0, min(1.0, c)) * 255)) for c in (r, g, b)), alpha


def _compose(layers: list):
    """Colours behind text from fill layers listed top first; None when a picture or pattern shows through."""
    pending = []
    for layer in layers:
        if layer is None:
            continue
        kind, colors = layer
        if kind == "none":
            continue
        if kind != "solid" or not colors:
            return None
        if all(alpha >= 0.999 for _c, alpha in colors):
            out = []
            for base, _alpha in colors:
                color = base
                for top, alpha in reversed(pending):
                    color = _blend(top, color, alpha)
                out.append(color)
            return out
        pending.append(min(colors, key=lambda c: c[1]))
    return None


def _pct(value) -> float:
    """A DrawingML percentage (100000 = 100 %, or "100%") as a fraction."""
    if value is None:
        return 0.0
    text = str(value).strip()
    if text.endswith("%"):
        try:
            return float(text[:-1]) / 100
        except ValueError:
            return 0.0
    return (_int(text, 0) or 0) / 100000


class _Rel:
    __slots__ = ("rid", "type", "target", "external", "resolved")

    def __init__(self, rid: str, rtype: str, target: str, external: bool, resolved) -> None:
        self.rid = rid
        self.type = rtype
        self.target = target
        self.external = external
        self.resolved = resolved


class _Chain:
    """Where paragraph, run and body properties come from, most specific first: the shape's list
    style, the layout and master placeholders, the master text styles, the presentation default."""

    def __init__(self, lists: list, bodies: list) -> None:
        self.lists = [x for x in lists if x is not None]
        self.bodies = [x for x in bodies if x is not None]
        self._levels: dict = {}

    def levels(self, level: int) -> list:
        found = self._levels.get(level)
        if found is None:
            tag = _a(f"lvl{min(max(level, 0), 8) + 1}pPr")
            found = [x for x in (lst.find(tag) for lst in self.lists) if x is not None]
            self._levels[level] = found
        return found

    def para_attr(self, level: int, name: str):
        for lvl in self.levels(level):
            value = lvl.get(name)
            if value is not None:
                return value
        return None

    def para_child(self, level: int, tag: str):
        for lvl in self.levels(level):
            child = lvl.find(tag)
            if child is not None:
                return child
        return None

    def run_attr(self, level: int, name: str):
        for lvl in self.levels(level):
            d = lvl.find(A_DEFRPR)
            if d is not None and d.get(name) is not None:
                return d.get(name)
        return None

    def run_child(self, level: int, tag: str):
        for lvl in self.levels(level):
            d = lvl.find(A_DEFRPR)
            child = d.find(tag) if d is not None else None
            if child is not None:
                return child
        return None

    def body_attr(self, name: str):
        for body in self.bodies:
            value = body.get(name)
            if value is not None:
                return value
        return None

    def autofit(self):
        for body in self.bodies:
            for child in body:
                if child.tag in (A_NORMAUTOFIT, A_SPAUTOFIT, A_NOAUTOFIT):
                    return child
        return None


def _rattr(rpr, chain: _Chain, level: int, name: str):
    if rpr is not None:
        value = rpr.get(name)
        if value is not None:
            return value
    return chain.run_attr(level, name)


def _rchild(rpr, chain: _Chain, level: int, tag: str):
    if rpr is not None:
        child = rpr.find(tag)
        if child is not None:
            return child
    return chain.run_child(level, tag)


def _pchild(ppr, chain: _Chain, level: int, tag: str):
    if ppr is not None:
        child = ppr.find(tag)
        if child is not None:
            return child
    return chain.para_child(level, tag)


def _pnum(ppr, chain: _Chain, level: int, name: str) -> float:
    value = ppr.get(name) if ppr is not None else None
    if value is None:
        value = chain.para_attr(level, name)
    return (_int(value, 0) or 0) / EMU_PER_PT


def _spacing(el, psize: float, reduction: float = 0.0):
    """Points of an lnSpc, spcBef or spcAft element; percentages count 1.2 x the size per 100 %."""
    if el is None:
        return None
    pts, pct = el.find(A_SPCPTS), el.find(A_SPCPCT)
    if pts is not None:
        return (_int(pts.get("val"), 0) or 0) / 100
    if pct is not None:
        return 1.2 * psize * max(0.0, _pct(pct.get("val")) - reduction)
    return None


class _Para:
    __slots__ = ("glyphs", "pitch", "before", "after", "marl", "indent")

    def __init__(self, glyphs: list, pitch: float, before: float, after: float, marl: float, indent: float) -> None:
        self.glyphs = glyphs
        self.pitch = pitch
        self.before = before
        self.after = after
        self.marl = marl
        self.indent = indent


class _Run:
    __slots__ = ("text", "size", "bold", "lang", "colors", "link")

    def __init__(self, text: str, size: float, bold: bool, lang, colors: list, link: bool) -> None:
        self.text = text
        self.size = size
        self.bold = bold
        self.lang = lang
        self.colors = colors
        self.link = link


class _Shape:
    __slots__ = ("el", "tag", "name", "box", "bbox", "ph", "body", "text", "group_fill")

    def __init__(self, el, box, group_fill) -> None:
        self.el = el
        self.tag = el.tag
        self.name = _name_of(el)
        self.box = box[:4] if box is not None else None
        self.bbox = _bbox(*box) if box is not None else None
        self.ph = _ph_of(el)
        self.body = el.find(P_TXBODY) if el.tag == P_SP else None
        self.text = _body_text(self.body) if self.body is not None else ""
        self.group_fill = group_fill


class _Ctx:
    """One slide with its layout, master, theme colours and fonts, and colour map."""

    __slots__ = ("number", "part", "tree", "layout_part", "layout", "master_part", "master", "colors", "major",
                 "minor", "clrmap", "backgrounds")


_PHANTOM = "\u00a0"


def _block_height(paras: list, width: float, factor: float, wrap_text: bool, first_space: bool) -> tuple:
    """Height of the text block, whether a word was broken, and the widest line as a share of its
    width, wrapping each paragraph at factor x (width - marL) like TextFrame.lay_out."""
    y = 0.0
    broke = False
    widest = 0.0
    last = len(paras) - 1
    for i, p in enumerate(paras):
        if i > 0 or first_space:
            y += p.before
        avail = max(1.0, width - p.marl)
        glyphs = p.glyphs
        if p.indent > 0:
            glyphs = [Glyph(_PHANTOM, p.indent, -1)] + glyphs
        spans = wrap(glyphs, avail * factor + WIDTH_EPSILON if wrap_text else 1e12)
        y += len(spans) * p.pitch
        for span in spans:
            broke = broke or span.broke_word
            widest = max(widest, span.width / avail)
        if i < last:
            y += p.after
    return y, broke, widest


# --------------------------------------------------------------------------- the checker


class _Checker:
    def __init__(self, path: Path, report: Report, *, fonts_dir, min_size: float, min_sizes, allowed_fonts,
                 require_notes: bool) -> None:
        self.path = path
        self.report = report
        self.min_size = float(min_size)
        self.min_sizes = {str(k): float(v) for k, v in (min_sizes or {}).items() if v is not None}
        self.require_notes = bool(require_notes)
        faces = bundled_faces(fonts_dir) if fonts_dir else {}
        self.model = WidthModel(faces)
        names = set(allowed_families()) | set(faces) | {str(f) for f in (allowed_fonts or ())}
        self.allowed = {n.strip().lower() for n in names}
        self.infos: dict = {}  # part name -> ZipInfo, in file order
        self.lower: dict = {}  # lower-case (and %XX-decoded) name -> part name
        self.ct_name = None
        self.ct_ok = False
        self.defaults: dict = {}
        self.overrides: dict = {}
        self.xml: dict = {}
        self.trees: dict = {}
        self.rels: dict = {}
        self.pres_name = None
        self.slide_numbers: dict = {}
        self.slide_w, self.slide_h = 960.0, 540.0
        self.default_style = None
        self.fonts_used: dict = {}
        self.contrast_unchecked = 0
        self._no_decl: list = []
        self._themes: dict = {}
        self._phs: dict = {}

    def _add(self, level: str, code: str, en: str, zh: str, slide=None, shape=None, part=None) -> None:
        if slide is None and part is not None:
            slide = self.slide_numbers.get(part)
        self.report.add(level, code, en, zh, slide=slide, shape=shape, part=part)

    def run(self) -> None:
        self._load()
        self._content_types()
        self._parse()
        self._relationships()
        self._known_types()
        self._unreferenced()
        pres = self._presentation()
        self._references()
        if pres is not None:
            self._slides(pres)
            self._embedded(pres)
        self._fonts()
        self._stats()

    # ------------------------------------------------------------------ zip

    def _load(self) -> None:
        path = self.path
        try:
            with open(path, "rb") as fh:
                head = fh.read(8)
        except OSError as exc:
            raise CheckError(f"cannot read the file: {exc}", f"读不了这个文件：{exc}") from None
        if head.startswith(b"\xd0\xcf\x11\xe0"):
            raise CheckError("this is an old .ppt file or a password-protected file; save it as an unprotected .pptx first",
                             "这是旧版 .ppt 文件或加了密码的文件：先在 PowerPoint 或 WPS 里另存为不加密的 .pptx 再检查")
        if not head.startswith(b"PK"):
            raise CheckError("not a PPTX file (a PPTX file is a zip package)", "这不是 .pptx 文件（.pptx 是 zip 压缩包）")
        try:
            zf = zipfile.ZipFile(path)
        except (zipfile.BadZipFile, zipfile.LargeZipFile, OSError, ValueError, EOFError) as exc:
            raise CheckError(f"the zip package is damaged: {exc}", f"压缩包损坏，读不出文件列表：{exc}") from None
        with zf:
            self._entries(zf.infolist())
            if not any(n.lower().startswith("ppt/") for n in self.infos):
                raise CheckError("not a PPTX file: the package has no ppt/ folder (a Word, Excel or other zip file?)",
                                 "这不是 .pptx 文件：压缩包里没有 ppt/ 文件夹（可能是 Word、Excel 文件或别的压缩包）")
            self.ct_name = self.lower.get("[content_types].xml")
            if self.ct_name:
                raw = self._read(zf, self.infos[self.ct_name], keep=True)
                if raw is not None:
                    self._parse_content_types(raw)
            for name, info in self.infos.items():
                if name == self.ct_name:
                    continue
                ctype = self._ctype(name) or ""
                keep = name.lower().endswith((".xml", ".rels")) or ctype.endswith("+xml") or ctype in XML_TYPES
                raw = self._read(zf, info, keep)
                if raw is not None and keep:
                    self.xml[name] = raw

    def _entries(self, infos: list) -> None:
        folders = []
        duplicates = set()
        for info in infos:
            name = info.filename
            if name.endswith("/") and info.file_size == 0:
                folders.append(name)
                continue
            reason = _bad_name(name)
            if reason:
                self._add("error", "zip_bad_name", f"zip entry {name!r} {reason[0]}; part names may not",
                          f"压缩包里的「{name}」{reason[1]}，不是合法的部件名", part=name)
            low = name.lower()
            if name in self.infos or low in self.lower:
                if low not in duplicates:
                    duplicates.add(low)
                    self._add("error", "zip_duplicate_name", f"zip entry {name!r} appears more than once (names are compared without case)",
                              f"压缩包里「{name}」出现了不止一次（不区分大小写）", part=name)
                continue
            self.infos[name] = info
            self.lower[low] = name
            self.lower.setdefault(_unquote(name).lower(), name)
        if folders:
            shown = ", ".join(folders[:5])
            self._add("warning", "zip_folder_entry", f"{len(folders)} folder entries in the zip ({shown}); packages hold only parts",
                      f"压缩包里有 {len(folders)} 个文件夹条目（{shown}），演示文稿包里只应有部件")

    def _read(self, zf, info, keep: bool):
        name = info.filename
        if info.flag_bits & 0x1:
            self._add("error", "zip_unreadable", f"{name}: the entry is encrypted", f"{name}：这一项加了密码，读不了", part=name)
            return None
        if keep and info.file_size > MAX_XML_BYTES:
            self._add("error", "zip_unreadable", f"{name}: {info.file_size} bytes of XML, too large to check",
                      f"{name}：XML 有 {info.file_size} 字节，太大，没有检查", part=name)
            return None
        try:
            if keep:
                return zf.read(info)
            with zf.open(info) as fh:
                while fh.read(1 << 20):
                    pass
            return b""
        except zipfile.BadZipFile as exc:
            if "crc" in str(exc).lower():
                self._add("error", "zip_crc", f"{name}: the CRC check failed; the entry is damaged",
                          f"{name}：CRC 校验不对，这一项已损坏", part=name)
            else:
                self._add("error", "zip_unreadable", f"{name}: cannot be read ({exc})", f"{name}：读不了（{exc}）", part=name)
        except (zlib.error, NotImplementedError, RuntimeError, EOFError, OSError, ValueError) as exc:
            self._add("error", "zip_unreadable", f"{name}: cannot be read ({exc})", f"{name}：读不了（{exc}）", part=name)
        return None

    def _part(self, name):
        """The part with this name (compared without case, %XX decoded), or None."""
        if not name:
            return None
        return self.lower.get(name.lower()) or self.lower.get(_unquote(name).lower())

    # ------------------------------------------------------------------ content types

    def _parse_content_types(self, raw: bytes) -> None:
        name = self.ct_name
        tree = self._parse_xml(name, raw, "ct_invalid")
        if tree is None:
            return
        if tree.tag != CT_TYPES:
            self._add("error", "ct_invalid", f"{name}: the root element is not Types", f"{name}：根元素不是 Types", part=name)
            return
        self.ct_ok = True
        for el in tree:
            if el.tag == CT_DEFAULT:
                ext, ctype = el.get("Extension"), el.get("ContentType")
                if not ext or not ctype:
                    self._add("error", "ct_invalid", f"{name}: a Default entry lacks Extension or ContentType",
                              f"{name}：有 Default 条目缺 Extension 或 ContentType", part=name)
                elif ext.lower() in self.defaults:
                    self._add("error", "ct_invalid", f"{name}: two Default entries for .{ext}",
                              f"{name}：扩展名 .{ext} 有两条 Default", part=name)
                else:
                    self.defaults[ext.lower()] = ctype
            elif el.tag == CT_OVERRIDE:
                part_name, ctype = el.get("PartName"), el.get("ContentType")
                if not part_name or not ctype or not part_name.startswith("/"):
                    self._add("error", "ct_invalid", f"{name}: an Override entry needs PartName (starting with /) and ContentType",
                              f"{name}：有 Override 条目缺 PartName（要以 / 开头）或 ContentType", part=name)
                    continue
                key = _unquote(part_name[1:]).lower()
                if key in self.overrides:
                    self._add("error", "ct_invalid", f"{name}: two Override entries for {part_name}",
                              f"{name}：{part_name} 有两条 Override", part=name)
                else:
                    self.overrides[key] = (part_name, ctype)
            else:
                self._add("error", "ct_invalid", f"{name}: unexpected element {_local(el.tag)}",
                          f"{name}：有不认识的元素 {_local(el.tag)}", part=name)

    def _ctype(self, name: str):
        hit = self.overrides.get(name.lower()) or self.overrides.get(_unquote(name).lower())
        if hit:
            return hit[1]
        base = name.rsplit("/", 1)[-1]
        return self.defaults.get(base.rsplit(".", 1)[-1].lower()) if "." in base else None

    def _content_types(self) -> None:
        if self.ct_name is None:
            self._add("error", "ct_missing", "the package has no [Content_Types].xml", "压缩包里没有 [Content_Types].xml")
            return
        if not self.ct_ok:
            return
        for key, (part_name, _ctype) in self.overrides.items():
            if key not in self.lower:
                self._add("error", "ct_override_missing",
                          f"[Content_Types].xml has an Override for {part_name}, which is not in the package",
                          f"[Content_Types].xml 给 {part_name} 写了 Override，但包里没有这个部件", part=part_name.lstrip("/"))
        for name in self.infos:
            if name != self.ct_name and self._ctype(name) is None:
                self._add("error", "ct_no_type", f"{name} has no content type (no Override and no Default for its extension)",
                          f"{name} 没有内容类型（既没有 Override，也没有对应扩展名的 Default）", part=name)

    # ------------------------------------------------------------------ XML

    def _parse_xml(self, name: str, raw: bytes, code: str = "xml_invalid"):
        if b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
            self._add("error", "xml_dtd", f"{name}: contains a DTD or entity declaration, which packages may not use",
                      f"{name}：含有 DTD 或实体声明，演示文稿包里不允许", part=name)
            return None
        if not _DECL.match(raw):
            self._no_decl.append(name)
        try:
            return ET.fromstring(raw)
        except ET.ParseError as exc:
            self._add("error", code, f"{name}: the XML is not well formed ({exc})", f"{name}：XML 格式不对（{exc}）", part=name)
        except (ValueError, LookupError) as exc:
            self._add("error", code, f"{name}: the XML cannot be read ({exc})", f"{name}：读不了这个 XML（{exc}）", part=name)
        return None

    def _parse(self) -> None:
        for name, raw in self.xml.items():
            tree = self._parse_xml(name, raw)
            if tree is not None:
                self.trees[name] = tree
        names = self._no_decl
        if names:
            shown = ", ".join(names[:5]) + (" ..." if len(names) > 5 else "")
            self._add("warning", "xml_no_decl", f"{len(names)} XML parts have no UTF-8 XML declaration: {shown}",
                      f"{len(names)} 个 XML 部件没有 UTF-8 的 XML 声明：{shown}")

    # ------------------------------------------------------------------ relationships

    def _relationships(self) -> None:
        for name in self.infos:
            source = _rels_source(name)
            tree = self.trees.get(name) if source is not None else None
            if tree is None:
                continue
            if source != "" and self._part(source) is None:
                self._add("error", "rels_orphan", f"{name}: relationships for {source}, which is not in the package",
                          f"{name}：给不存在的部件 {source} 写了关系", part=name)
            if tree.tag != PR_RELS:
                self._add("error", "rel_invalid", f"{name}: the root element is not Relationships",
                          f"{name}：根元素不是 Relationships", part=name)
                continue
            src = self._part(source) or source
            where = src or name
            table: dict = {}
            for el in tree:
                rid, rtype, target, mode = el.get("Id"), el.get("Type"), el.get("Target"), el.get("TargetMode")
                if el.tag != PR_REL or not rid or not rtype or target is None or mode not in (None, "Internal", "External"):
                    self._add("error", "rel_invalid", f"{name}: a relationship lacks Id, Type or Target, or has an unknown TargetMode",
                              f"{name}：有关系缺 Id、Type 或 Target，或者 TargetMode 不对", part=where)
                    continue
                if rid in table:
                    self._add("error", "rel_duplicate_id", f"{name}: relationship id {rid} is used twice",
                              f"{name}：关系 Id {rid} 重复", part=where)
                    continue
                external = mode == "External"
                resolved = None
                if external:
                    if rtype != REL["hyperlink"]:
                        kind = REL_KIND.get(rtype, rtype.rsplit("/", 1)[-1])
                        self._add("error", "rel_external_type",
                                  f"{name}: {rid} ({kind}) is marked External; only hyperlinks may point outside the package",
                                  f"{name}：{rid}（{kind}）标成了 External，只有超链接可以指向包外", part=where)
                else:
                    resolved = self._part(_resolve(source, target))
                    if resolved is None:
                        self._add("error", "rel_target_missing", f"{name}: {rid} points to {target}, which is not in the package",
                                  f"{name}：{rid} 指向 {target}，包里没有这个部件", part=where)
                table[rid] = _Rel(rid, rtype, target, external, resolved)
            self.rels[src] = table
        root = self.rels.get("")
        if root is None:
            self._add("error", "pkg_office_document", "the package has no relationships part (_rels/.rels)",
                      "压缩包里没有包关系文件 _rels/.rels")
            return
        office = [r for r in root.values() if r.type == REL["officeDocument"]]
        strict = [r for r in root.values() if "purl.oclc.org/ooxml" in r.type]
        if strict and not office:
            self._add("error", "pkg_strict", "this is a Strict Open XML file; save it as an ordinary PowerPoint presentation",
                      "这是 Strict Open XML 格式，另存为普通的 PowerPoint 演示文稿再检查")
        elif len(office) != 1:
            self._add("error", "pkg_office_document", f"the package needs exactly one officeDocument relationship, it has {len(office)}",
                      f"包关系里要有且只有一个 officeDocument 关系，现在有 {len(office)} 个")
        else:
            self.pres_name = office[0].resolved

    def _targets(self, source, kind: str) -> list:
        if not source:
            return []
        rtype = REL[kind]
        return [r.resolved for r in self.rels.get(source, {}).values() if r.type == rtype and not r.external and r.resolved]

    def _known_types(self) -> None:
        if not self.ct_ok:
            return
        done = set()
        for table in self.rels.values():
            for rel in table.values():
                expected = EXPECTED_TYPES.get(rel.type)
                if not expected or rel.resolved is None or rel.resolved in done:
                    continue
                done.add(rel.resolved)
                actual = self._ctype(rel.resolved)
                if actual is not None and actual not in expected:
                    kind = REL_KIND.get(rel.type, "")
                    self._add("error", "ct_wrong", f"{rel.resolved}: content type {actual}; a {kind} part needs {expected[0]}",
                              f"{rel.resolved}：内容类型是 {actual}，{kind} 部件应当是 {expected[0]}", part=rel.resolved)

    def _unreferenced(self) -> None:
        reached = {r.resolved for table in self.rels.values() for r in table.values() if r.resolved}
        lonely = [n for n in self.infos if n != self.ct_name and _rels_source(n) is None and n not in reached]
        if lonely:
            shown = ", ".join(lonely[:8]) + (" ..." if len(lonely) > 8 else "")
            self._add("info", "part_unreferenced", f"{len(lonely)} parts are not the target of any relationship: {shown}",
                      f"{len(lonely)} 个部件没有任何关系指向它：{shown}")

    # ------------------------------------------------------------------ presentation and the part chain

    def _presentation(self):
        name = self.pres_name
        tree = self.trees.get(name) if name else None
        if tree is None:
            return None
        if tree.tag != _p("presentation"):
            self._add("error", "pres_invalid", f"{name}: the root element is not p:presentation",
                      f"{name}：根元素不是 p:presentation", part=name)
            return None
        rels = self.rels.get(name, {})
        big_ids = []
        masters = []
        lst = tree.find(_p("sldMasterIdLst"))
        for el in (lst.findall(_p("sldMasterId")) if lst is not None else ()):
            big_ids.append((_int(el.get("id")), el.get("id"), "sldMasterId", name))
            rel = rels.get(el.get(R_ID))
            if rel is None or rel.type != REL["slideMaster"]:
                self._add("error", "master_id_rel", f"sldMasterId {el.get('id')}: {el.get(R_ID)} is not a slide master relationship",
                          f"sldMasterId {el.get('id')}：{el.get(R_ID)} 不是母版关系", part=name)
            elif rel.resolved:
                masters.append(rel.resolved)
        if not masters:
            self._add("error", "chain_no_master", "the presentation lists no slide master", "演示文稿没有列出任何母版", part=name)
        listed_layouts: dict = {}
        for master in masters:
            mtree = self.trees.get(master)
            if mtree is None:
                continue
            if not self._targets(master, "theme"):
                self._add("error", "chain_master_theme", f"{master}: the slide master has no theme", f"{master}：母版没有主题", part=master)
            if mtree.find(_p("clrMap")) is None:
                self._add("error", "chain_master_clrmap", f"{master}: the slide master has no clrMap", f"{master}：母版没有 clrMap",
                          part=master)
            mrels = self.rels.get(master, {})
            llst = mtree.find(_p("sldLayoutIdLst"))
            for el in (llst.findall(_p("sldLayoutId")) if llst is not None else ()):
                big_ids.append((_int(el.get("id")), el.get("id"), "sldLayoutId", master))
                rel = mrels.get(el.get(R_ID))
                if rel is None or rel.type != REL["slideLayout"]:
                    self._add("error", "master_id_rel", f"{master}: sldLayoutId {el.get('id')} uses {el.get(R_ID)}, not a layout relationship",
                              f"{master}：sldLayoutId {el.get('id')} 用的 {el.get(R_ID)} 不是版式关系", part=master)
                elif rel.resolved:
                    listed_layouts.setdefault(rel.resolved, master)
        seen = set()
        for value, raw, kind, where in big_ids:
            if value is None or not MASTER_ID_RANGE[0] <= value <= MASTER_ID_RANGE[1]:
                self._add("error", "master_id_range", f"{where}: {kind} {raw} is outside 2147483648..4294967295",
                          f"{where}：{kind} {raw} 不在 2147483648 到 4294967295 之间", part=where)
            elif value in seen:
                self._add("error", "master_id_duplicate", f"{where}: {kind} {value} is already used by another master or layout",
                          f"{where}：{kind} {value} 和别的母版或版式重复", part=where)
            else:
                seen.add(value)
        for layout, master in listed_layouts.items():
            owners = self._targets(layout, "slideMaster")
            if len(owners) != 1:
                self._add("error", "chain_layout_master", f"{layout}: needs exactly one slide master relationship, has {len(owners)}",
                          f"{layout}：版式要有且只有一个母版关系，现在有 {len(owners)} 个", part=layout)
            elif owners[0] != master:
                self._add("error", "chain_layout_master", f"{layout}: points to {owners[0]}, but {master} lists it",
                          f"{layout}：指向 {owners[0]}，但列出它的是 {master}", part=layout)
        slides = []
        ids = set()
        sld_lst = tree.find(_p("sldIdLst"))
        for el in (sld_lst.findall(_p("sldId")) if sld_lst is not None else ()):
            sid = _int(el.get("id"))
            if sid is None or not SLIDE_ID_RANGE[0] <= sid <= SLIDE_ID_RANGE[1]:
                self._add("error", "sld_id_range", f"sldId {el.get('id')} is outside 256..2147483647",
                          f"sldId {el.get('id')} 不在 256 到 2147483647 之间", part=name)
            elif sid in ids:
                self._add("error", "sld_id_duplicate", f"sldId {sid} is used twice", f"sldId {sid} 重复", part=name)
            else:
                ids.add(sid)
            rel = rels.get(el.get(R_ID))
            if rel is None or rel.type != REL["slide"]:
                self._add("error", "sld_id_rel", f"sldId {el.get('id')}: {el.get(R_ID)} is not a slide relationship",
                          f"sldId {el.get('id')}：{el.get(R_ID)} 不是幻灯片关系", part=name)
            elif rel.resolved and rel.resolved not in slides:
                slides.append(rel.resolved)
        self.slide_numbers = {s: i for i, s in enumerate(slides, 1)}
        for rel in rels.values():
            if rel.type == REL["slide"] and rel.resolved and rel.resolved not in self.slide_numbers:
                self._add("warning", "slide_unlisted", f"{rel.resolved} has a relationship but no sldId, so it never shows",
                          f"{rel.resolved} 有关系但没有 sldId，放映时不会出现", part=rel.resolved)
        if not slides:
            self._add("error", "no_slides", "the presentation has no slides", "演示文稿里一页幻灯片都没有", part=name)
        size = tree.find(_p("sldSz"))
        if size is None:
            self._add("error", "sld_size_missing", "the presentation has no slide size (sldSz)", "演示文稿没有写页面大小（sldSz）", part=name)
        else:
            cx, cy = _int(size.get("cx")), _int(size.get("cy"))
            low, high = SLIDE_SIZE_RANGE
            if cx is None or cy is None or not (low <= cx <= high and low <= cy <= high):
                self._add("error", "sld_size_range", f"slide size {size.get('cx')} x {size.get('cy')} EMU is outside {low}..{high}",
                          f"页面大小 {size.get('cx')} × {size.get('cy')} EMU 不在 {low} 到 {high} 之间", part=name)
            else:
                self.slide_w, self.slide_h = cx / EMU_PER_PT, cy / EMU_PER_PT
        if tree.find(_p("notesSz")) is None:
            self._add("error", "notes_size_missing", "the presentation has no notes page size (notesSz)",
                      "演示文稿没有写备注页大小（notesSz）", part=name)
        if not self._targets(name, "theme"):
            self._add("error", "chain_pres_theme", "the presentation has no theme relationship", "演示文稿没有主题关系", part=name)
        notes_masters = []
        nlst = tree.find(_p("notesMasterIdLst"))
        listed_notes = nlst.findall(_p("notesMasterId")) if nlst is not None else []
        for el in listed_notes:
            rel = rels.get(el.get(R_ID))
            if rel is None or rel.type != REL["notesMaster"]:
                self._add("error", "chain_pres_notes_master", f"notesMasterId uses {el.get(R_ID)}, which is not a notes master relationship",
                          f"notesMasterId 用的 {el.get(R_ID)} 不是备注母版关系", part=name)
            elif rel.resolved:
                notes_masters.append(rel.resolved)
        notes_parts = []
        for number, slide in enumerate(slides, 1):
            layouts = self._targets(slide, "slideLayout")
            if len(layouts) != 1:
                self._add("error", "chain_slide_layout",
                          f"slide {number} ({slide}) needs exactly one slide layout relationship, has {len(layouts)}",
                          f"第 {number} 页（{slide}）要有且只有一个版式关系，现在有 {len(layouts)} 个", slide=number, part=slide)
            elif masters and layouts[0] not in listed_layouts:
                self._add("warning", "chain_layout_unlisted", f"slide {number} uses {layouts[0]}, which no slide master lists",
                          f"第 {number} 页用的版式 {layouts[0]} 没有被任何母版列出", slide=number, part=slide)
            notes = self._targets(slide, "notesSlide")
            if len(notes) > 1:
                self._add("error", "chain_notes_slide", f"slide {number} has {len(notes)} notes slides; at most one is allowed",
                          f"第 {number} 页有 {len(notes)} 个备注页，最多一个", slide=number, part=slide)
            for note in notes:
                notes_parts.append(note)
                owners = self._targets(note, "notesMaster")
                if len(owners) != 1:
                    self._add("error", "chain_notes_master", f"{note}: needs exactly one notes master relationship, has {len(owners)}",
                              f"{note}：备注页要有且只有一个备注母版关系，现在有 {len(owners)} 个", slide=number, part=note)
                else:
                    notes_masters.append(owners[0])
                if self._targets(note, "slide") != [slide]:
                    self._add("error", "chain_notes_slide", f"{note}: must point back to its slide {slide}",
                              f"{note}：备注页要指回它的幻灯片 {slide}", slide=number, part=note)
        if not listed_notes:
            if notes_parts:
                self._add("error", "chain_pres_notes_master",
                          "there are notes slides but the presentation lists no notes master (notesMasterIdLst)",
                          "有备注页，但演示文稿没有列出备注母版（notesMasterIdLst）", part=name)
            else:
                self._add("warning", "chain_pres_notes_master", "the presentation lists no notes master (notesMasterIdLst)",
                          "演示文稿没有列出备注母版（notesMasterIdLst）", part=name)
        for master in sorted(set(notes_masters)):
            if self.trees.get(master) is not None and not self._targets(master, "theme"):
                self._add("error", "chain_notes_master_theme", f"{master}: the notes master has no theme",
                          f"{master}：备注母版没有主题", part=master)
        self.default_style = tree.find(_p("defaultTextStyle"))
        return {"name": name, "tree": tree, "slides": slides}

    # ------------------------------------------------------------------ ids and references in every part

    def _references(self) -> None:
        for name, tree in self.trees.items():
            if _rels_source(name) is not None:
                continue
            declared = self.rels.get(name, {})
            undeclared: dict = {}
            wrong_links = set()
            for el in tree.iter():
                for key, value in el.attrib.items():
                    if key.startswith(R_PREFIX) and value and value not in declared:
                        undeclared.setdefault(value, f"{_local(el.tag)}/@r:{key[len(R_PREFIX):]}")
                if el.tag == A_HLINKCLICK or el.tag == A_HLINKHOVER:
                    rel = declared.get(el.get(R_ID) or "")
                    if rel is not None and rel.type != REL["hyperlink"]:
                        jump = (el.get("action") or "").startswith("ppaction:") and rel.type == REL["slide"]
                        if not jump:
                            wrong_links.add(rel.rid)
            for value, where in sorted(undeclared.items()):
                self._add("error", "rid_undeclared", f"{name}: {where} uses {value}, which its relationships do not declare",
                          f"{name}：{where} 用了 {value}，但关系文件里没有声明", part=name)
            for rid in sorted(wrong_links):
                kind = REL_KIND.get(declared[rid].type, declared[rid].type.rsplit("/", 1)[-1])
                self._add("error", "hlink_not_hyperlink", f"{name}: a hyperlink uses {rid}, which is a {kind} relationship",
                          f"{name}：超链接用的 {rid} 是 {kind} 关系，不是超链接关系", part=name)
            if tree.tag not in SHAPE_ROOTS:
                continue
            counts: dict = {}
            bad = []
            for c in tree.iter(P_CNVPR):
                sid = _int(c.get("id"))
                if sid is None or sid < 0:
                    bad.append(c.get("id"))
                else:
                    counts[sid] = counts.get(sid, 0) + 1
            if bad:
                self._add("error", "shape_id_invalid", f"{name}: shape ids {bad[:5]} are not whole numbers",
                          f"{name}：形状 id {bad[:5]} 不是非负整数", part=name)
            dup = sorted(k for k, v in counts.items() if v > 1)
            if dup:
                self._add("error", "shape_id_duplicate", f"{name}: shape ids {dup[:10]} are used more than once",
                          f"{name}：形状 id {dup[:10]} 重复", part=name)

    # ------------------------------------------------------------------ slides

    def _slides(self, pres: dict) -> None:
        for number, part in enumerate(pres["slides"], 1):
            tree = self.trees.get(part)
            if tree is None:
                continue
            if tree.tag != _p("sld"):
                self._add("error", "slide_invalid", f"{part}: the root element is not p:sld", f"{part}：根元素不是 p:sld",
                          slide=number, part=part)
                continue
            try:
                self._slide(number, part, tree)
            except Exception as exc:  # noqa: BLE001 - one odd slide must not stop the whole report
                self._add("warning", "check_failed", f"the content checks stopped early ({type(exc).__name__}: {exc})",
                          f"内容检查没有做完（{type(exc).__name__}：{exc}）", slide=number, part=part)

    def _context(self, number: int, part: str, tree) -> _Ctx:
        ctx = _Ctx()
        ctx.number, ctx.part, ctx.tree = number, part, tree
        layouts = self._targets(part, "slideLayout")
        ctx.layout_part = layouts[0] if layouts else None
        ctx.layout = self.trees.get(ctx.layout_part) if ctx.layout_part else None
        masters = self._targets(ctx.layout_part, "slideMaster")
        ctx.master_part = masters[0] if masters else None
        ctx.master = self.trees.get(ctx.master_part) if ctx.master_part else None
        themes = self._targets(ctx.master_part, "theme")
        ctx.colors, ctx.major, ctx.minor = self._theme(themes[0] if themes else None)
        clrmap = dict(DEFAULT_CLRMAP)
        if ctx.master is not None:
            cm = ctx.master.find(_p("clrMap"))
            if cm is not None:
                clrmap = dict(cm.attrib)
        for t in (ctx.layout, tree):
            ovr = t.find(_p("clrMapOvr")) if t is not None else None
            mapping = ovr.find(_a("overrideClrMapping")) if ovr is not None else None
            if mapping is not None:
                clrmap = dict(mapping.attrib)
        ctx.clrmap = clrmap
        bg1 = self._scheme("bg1", ctx) or "FFFFFF"
        ctx.backgrounds = [self._background_fill(t, ctx) for t in (tree, ctx.layout, ctx.master)] + [("solid", [(bg1, 1.0)])]
        return ctx

    def _theme(self, part) -> tuple:
        if part in self._themes:
            return self._themes[part]
        colors: dict = {}
        major = minor = ""
        tree = self.trees.get(part) if part else None
        if tree is not None:
            scheme = tree.find(f"{A_THEME_ELEMENTS}/{A_CLRSCHEME}")
            for el in (scheme if scheme is not None else ()):
                for c in el:
                    tag = _local(c.tag)
                    value = ((c.get("val") if tag == "srgbClr" else c.get("lastClr") if tag == "sysClr" else "") or "").upper()
                    if _HEX.match(value):
                        colors[_local(el.tag)] = value
                    break
            fonts = tree.find(f"{A_THEME_ELEMENTS}/{A_FONTSCHEME}")
            if fonts is not None:
                mj, mn = fonts.find(f"{A_MAJOR}/{A_LATIN}"), fonts.find(f"{A_MINOR}/{A_LATIN}")
                major = (mj.get("typeface") or "") if mj is not None else ""
                minor = (mn.get("typeface") or "") if mn is not None else ""
        self._themes[part] = (colors, major, minor)
        return self._themes[part]

    def _scheme(self, value, ctx: _Ctx):
        if not value:
            return None
        if value in DEFAULT_CLRMAP:
            value = ctx.clrmap.get(value, DEFAULT_CLRMAP[value])
        return ctx.colors.get(value)

    def _color(self, holder, ctx: _Ctx):
        """(RRGGBB, alpha) of the first colour element inside holder, or None."""
        if holder is None:
            return None
        for child in holder:
            tag = _local(child.tag)
            if tag == "srgbClr":
                base = (child.get("val") or "").upper()
            elif tag == "schemeClr":
                base = self._scheme(child.get("val"), ctx) or ""
            elif tag == "sysClr":
                base = (child.get("lastClr") or {"windowText": "000000", "window": "FFFFFF"}.get(child.get("val") or "", "")).upper()
            elif tag == "prstClr":
                base = PRESET_COLORS.get(child.get("val") or "", "")
            elif tag == "scrgbClr":
                linear = [max(0.0, min(1.0, (_int(child.get(k), 0) or 0) / 100000)) for k in ("r", "g", "b")]
                srgb = [12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055 for c in linear]
                base = "".join("%02X" % int(round(c * 255)) for c in srgb)
            elif tag == "hslClr":
                hue = (_int(child.get("hue"), 0) or 0) / 21600000
                sat = (_int(child.get("sat"), 0) or 0) / 100000
                light = (_int(child.get("lum"), 0) or 0) / 100000
                base = "".join("%02X" % int(round(c * 255)) for c in colorsys.hls_to_rgb(hue, light, sat))
            else:
                continue
            return _modified(base, child) if _HEX.match(base) else None
        return None

    def _fill_of(self, holder, ctx: _Ctx):
        """("none" | "solid" | "unknown" | "group", [(RRGGBB, alpha), ...]) from the fill element in holder, or None."""
        if holder is None:
            return None
        for child in holder:
            tag = child.tag
            if tag == A_NOFILL:
                return ("none", None)
            if tag == A_SOLID:
                color = self._color(child, ctx)
                return ("solid", [color]) if color else ("unknown", None)
            if tag == A_GRAD:
                colors = [c for c in (self._color(gs, ctx) for gs in child.iter(A_GS)) if c]
                return ("solid", colors) if colors else ("unknown", None)
            if tag in (A_BLIPFILL, A_PATT):
                return ("unknown", None)
            if tag == A_GRPFILL:
                return ("group", None)
        return None

    def _shape_fill(self, el, ctx: _Ctx, group_fill=None):
        if el.tag == P_PIC:
            return ("unknown", None)
        if el.tag in (P_GF, P_CXN):
            return ("none", None)
        found = self._fill_of(el.find(P_SPPR), ctx)
        if found is not None:
            return (group_fill or ("none", None)) if found[0] == "group" else found
        style = el.find(P_STYLE)
        ref = style.find(A_FILLREF) if style is not None else None
        if ref is not None and (_int(ref.get("idx"), 0) or 0) > 0:
            color = self._color(ref, ctx)
            return ("solid", [color]) if color else ("unknown", None)
        return ("none", None)

    def _background_fill(self, tree, ctx: _Ctx):
        bg = tree.find(f"{_p('cSld')}/{_p('bg')}") if tree is not None else None
        if bg is None:
            return None
        pr = bg.find(_p("bgPr"))
        if pr is not None:
            return self._fill_of(pr, ctx) or ("none", None)
        ref = bg.find(_p("bgRef"))
        if ref is not None:
            color = self._color(ref, ctx)
            return ("solid", [color]) if color else ("unknown", None)
        return None

    # ------------------------------------------------------------------ shapes on a slide

    def _placeholders(self, part) -> list:
        if part not in self._phs:
            found = []
            tree = self.trees.get(part)
            if tree is not None:
                for el in tree.iter():
                    if el.tag in SHAPE_TAGS:
                        ph = _ph_of(el)
                        if ph:
                            found.append((ph[0], ph[1], el))
            self._phs[part] = found
        return self._phs[part]

    def _find_ph(self, part, ph, master: bool):
        if not part or ph is None:
            return None
        items = self._placeholders(part)
        ptype, idx = ph
        if idx not in ("0", ""):
            for _t, i, el in items:
                if i == idx:
                    return el
        if ptype in TITLE_TYPES:
            wanted = TITLE_TYPES
        elif ptype in BODY_TYPES:
            wanted = ("body", "obj", "subTitle") if master else (ptype,)
        else:
            wanted = (ptype,)
        for t, _i, el in items:
            if t in wanted:
                return el
        return None

    def _inherited_xfrm(self, el, ctx: _Ctx):
        ph = _ph_of(el)
        for part, master in ((ctx.layout_part, False), (ctx.master_part, True)):
            found = self._find_ph(part, ph, master)
            if found is not None:
                sppr = found.find(P_SPPR)
                box = _xfrm_box(sppr.find(A_XFRM) if sppr is not None else None)
                if box is not None:
                    return box
        return None

    def _flatten(self, ctx: _Ctx) -> list:
        out: list = []
        tree = ctx.tree.find(f"{_p('cSld')}/{_p('spTree')}")
        if tree is not None:
            self._walk(tree, (0.0, 0.0, 1.0, 1.0), out, ctx, None)
        return out

    def _walk(self, parent, tf: tuple, out: list, ctx: _Ctx, group_fill) -> None:
        ox, oy, sx, sy = tf
        for el in parent:
            tag = el.tag
            if tag == P_GRP:
                gpr = el.find(P_GRPSPPR)
                xfrm = gpr.find(A_XFRM) if gpr is not None else None
                child_tf = tf
                if xfrm is not None:
                    off, ext, choff, chext = (xfrm.find(t) for t in (A_OFF, A_EXT, A_CHOFF, A_CHEXT))
                    if off is not None and ext is not None and choff is not None and chext is not None:
                        chw, chh = _int(chext.get("cx"), 0) or 0, _int(chext.get("cy"), 0) or 0
                        kx = (_int(ext.get("cx"), 0) or 0) / chw if chw else 1.0
                        ky = (_int(ext.get("cy"), 0) or 0) / chh if chh else 1.0
                        gx = (_int(off.get("x"), 0) or 0) - (_int(choff.get("x"), 0) or 0) * kx
                        gy = (_int(off.get("y"), 0) or 0) - (_int(choff.get("y"), 0) or 0) * ky
                        child_tf = (ox + gx * sx, oy + gy * sy, sx * kx, sy * ky)
                fill = self._fill_of(gpr, ctx)
                self._walk(el, child_tf, out, ctx, group_fill if fill is None or fill[0] == "group" else fill)
            elif tag in SHAPE_TAGS:
                if tag == P_GF:
                    box = _xfrm_box(el.find(P_XFRM))
                else:
                    sppr = el.find(P_SPPR)
                    box = _xfrm_box(sppr.find(A_XFRM) if sppr is not None else None)
                if box is None and _ph_of(el) is not None:
                    box = self._inherited_xfrm(el, ctx)
                if box is not None:
                    x, y, cx, cy, rot = box
                    box = ((ox + x * sx) / EMU_PER_PT, (oy + y * sy) / EMU_PER_PT, cx * sx / EMU_PER_PT, cy * sy / EMU_PER_PT, rot)
                out.append(_Shape(el, box, group_fill))
            elif _local(tag) == "AlternateContent":
                fallback = next((c for c in el if _local(c.tag) == "Fallback"), None)
                if fallback is not None:
                    self._walk(fallback, tf, out, ctx, group_fill)

    def _chain(self, shape: _Shape, ctx: _Ctx) -> _Chain:
        body = shape.body
        lists = [body.find(A_LSTSTYLE)]
        bodies = [body.find(A_BODYPR)]
        styles = ctx.master.find(_p("txStyles")) if ctx.master is not None else None
        if shape.ph is not None:
            for part, master in ((ctx.layout_part, False), (ctx.master_part, True)):
                found = self._find_ph(part, shape.ph, master)
                inner = found.find(P_TXBODY) if found is not None else None
                if inner is not None:
                    lists.append(inner.find(A_LSTSTYLE))
                    bodies.append(inner.find(A_BODYPR))
            ptype = shape.ph[0]
            style = "titleStyle" if ptype in TITLE_TYPES else "otherStyle" if ptype in SMALL_TYPES else "bodyStyle"
            lists.append(styles.find(_p(style)) if styles is not None else None)
        else:
            lists.append(styles.find(_p("otherStyle")) if styles is not None else None)
        lists.append(self.default_style)
        return _Chain(lists, bodies)

    def _cell_chain(self, body, ctx: _Ctx) -> _Chain:
        styles = ctx.master.find(_p("txStyles")) if ctx.master is not None else None
        other = styles.find(_p("otherStyle")) if styles is not None else None
        return _Chain([body.find(A_LSTSTYLE), other, self.default_style], [body.find(A_BODYPR)])

    def _slide(self, number: int, part: str, tree) -> None:
        ctx = self._context(number, part, tree)
        if tree.get("show") in ("0", "false"):
            self._add("info", "slide_hidden", "the slide is hidden and is skipped in the slide show", "这一页是隐藏的，放映时会跳过",
                      slide=number, part=part)
        shapes = self._flatten(ctx)
        has_title = False
        texts = []
        for k, shape in enumerate(shapes):
            if shape.ph is not None and shape.ph[0] in TITLE_TYPES and shape.text.strip():
                has_title = True
            if shape.tag == P_PIC:
                self._alt_text(ctx, shape)
            elif shape.tag == P_SP and shape.body is not None:
                if self._text_shape(ctx, shapes, k):
                    texts.append(shape)
            elif shape.tag == P_GF and self._table(ctx, shapes, k):
                texts.append(shape)
            self._placement(ctx, shape)
        self._overlaps(ctx, texts)
        if not has_title:
            self._add("info", "no_title", "no text in a title placeholder; outlines and screen readers show no title for the slide",
                      "标题占位符里没有文字，大纲视图和读屏软件看不到这一页的标题", slide=number, part=part)
        self._notes(ctx)

    def _alt_text(self, ctx: _Ctx, shape: _Shape) -> None:
        nv = shape.el.find(P_NVPICPR)
        c = nv.find(P_CNVPR) if nv is not None else None
        if c is None:
            return
        decorative = any(_local(x.tag) == "decorative" and (x.get("val") or "1") in TRUE for x in c.iter())
        if not decorative and not (c.get("descr") or "").strip() and not (c.get("title") or "").strip():
            self._add("warning", "picture_no_alt", "the picture has no alternative text (descr)", "图片没有替代文字（descr）",
                      slide=ctx.number, shape=shape.name or "picture", part=ctx.part)

    def _notes(self, ctx: _Ctx) -> None:
        text = ""
        for note in self._targets(ctx.part, "notesSlide"):
            tree = self.trees.get(note)
            if tree is None:
                continue
            runs = missing = 0
            for sp in tree.iter(P_SP):
                ph = _ph_of(sp)
                body = sp.find(P_TXBODY)
                if ph is None or ph[0] != "body" or body is None:
                    continue
                text += _body_text(body)
                for r in body.iter():
                    t = r.find(A_T) if r.tag in (A_R, A_FLD) else None
                    if t is not None and (t.text or "").strip():
                        runs += 1
                        rpr = r.find(A_RPR)
                        missing += 1 if rpr is None or not rpr.get("lang") else 0
            if missing:
                self._add("warning", "run_no_lang", f"speaker notes: {missing} of {runs} text runs have no language (lang)",
                          f"讲者备注：{runs} 段文字里有 {missing} 段没有写语言（lang）", slide=ctx.number, shape="Notes", part=note)
        if not text.strip():
            self._add("warning" if self.require_notes else "info", "no_notes", "no speaker notes", "没有讲者备注",
                      slide=ctx.number, part=ctx.part)

    # ------------------------------------------------------------------ text

    def _read_text(self, body, chain: _Chain, ctx: _Ctx, *, title_font: bool, shape_el) -> tuple:
        """(paragraphs for the fit estimate, runs) of a txBody, with every property resolved."""
        fit = chain.autofit()
        scale, reduction = 1.0, 0.0
        if fit is not None and fit.tag == A_NORMAUTOFIT:
            if fit.get("fontScale") is not None:
                scale = _pct(fit.get("fontScale")) or 1.0
            reduction = _pct(fit.get("lnSpcReduction"))
        paras = []
        runs = []
        model = self.model
        for p in body.findall(A_P):
            ppr = p.find(A_PPR)
            level = (_int(ppr.get("lvl"), 0) or 0) if ppr is not None else 0
            glyphs = []
            sizes = []
            psize = 0.0
            for index, child in enumerate(p):
                tag = child.tag
                if tag == A_R or tag == A_FLD:
                    t = child.find(A_T)
                    text = t.text if t is not None and t.text else ""
                elif tag == A_BR:
                    text = "\n"
                else:
                    continue
                if not text:
                    continue
                rpr = child.find(A_RPR)
                size = (_int(_rattr(rpr, chain, level, "sz"), 0) or DEFAULT_SIZE * 100) / 100 * scale
                bold = (_rattr(rpr, chain, level, "b") or "0") in TRUE
                lang = _rattr(rpr, chain, level, "lang")
                family = self._latin(rpr, chain, level, ctx, title_font)
                spc = (_int(_rattr(rpr, chain, level, "spc"), 0) or 0) / 100
                shown = text.upper() if _rattr(rpr, chain, level, "cap") == "all" else text
                ea = is_ea_lang(lang)
                for ch in shown:
                    width = model.em(ch, family, bold, ea) * size
                    glyphs.append(Glyph(ch, width + spc if ch != "\n" else width, index))
                    sizes.append(size)
                psize = max(psize, size)
                if tag != A_BR:
                    link = rpr is not None and rpr.find(A_HLINKCLICK) is not None
                    runs.append(_Run(text, size, bold, lang, self._run_colors(rpr, chain, level, ctx, shape_el), link))
            # The gap viewers add between East Asian and Latin text, as in TextFrame.lay_out.
            add_autospace(glyphs, sizes)
            if psize <= 0:
                end = p.find(A_END)
                psize = (_int(_rattr(end, chain, level, "sz"), 0) or DEFAULT_SIZE * 100) / 100 * scale
            pitch = _spacing(_pchild(ppr, chain, level, A_LNSPC), psize, reduction)
            if pitch is None:
                pitch = 1.2 * psize * max(0.0, 1.0 - reduction)
            before = _spacing(_pchild(ppr, chain, level, A_SPCBEF), psize) or 0.0
            after = _spacing(_pchild(ppr, chain, level, A_SPCAFT), psize) or 0.0
            paras.append(_Para(glyphs, pitch, before, after, _pnum(ppr, chain, level, "marL"), _pnum(ppr, chain, level, "indent")))
        return paras, runs

    def _latin(self, rpr, chain: _Chain, level: int, ctx: _Ctx, title_font: bool) -> str:
        el = _rchild(rpr, chain, level, A_LATIN)
        face = (el.get("typeface") or "") if el is not None else ""
        if face.startswith("+mj"):
            return ctx.major
        if face.startswith("+mn"):
            return ctx.minor
        if not face:
            return ctx.major if title_font else ctx.minor
        return face

    def _run_colors(self, rpr, chain: _Chain, level: int, ctx: _Ctx, shape_el) -> list:
        fill = next((c for c in rpr if c.tag in (A_SOLID, A_NOFILL, A_GRAD)), None) if rpr is not None else None
        if fill is None:
            fill = chain.run_child(level, A_SOLID)
        if fill is not None:
            if fill.tag == A_NOFILL:
                return []
            if fill.tag == A_GRAD:
                return [c for c in (self._color(gs, ctx) for gs in fill.iter(A_GS)) if c]
            color = self._color(fill, ctx)
            return [color] if color else []
        style = shape_el.find(P_STYLE) if shape_el is not None else None
        ref = style.find(A_FONTREF) if style is not None else None
        color = self._color(ref, ctx) if ref is not None else None
        if color:
            return [color]
        tx1 = self._scheme("tx1", ctx)
        return [(tx1, 1.0)] if tx1 else []

    def _text_shape(self, ctx: _Ctx, shapes: list, k: int) -> bool:
        shape = shapes[k]
        if not shape.text.strip():
            nv = shape.el.find(P_NVSPPR)
            c = nv.find(P_CNVSPPR) if nv is not None else None
            is_box = c is not None and (c.get("txBox") or "") in TRUE
            if is_box or (shape.ph is not None and shape.ph[0] not in TITLE_TYPES):
                self._add("info", "empty_text", "an empty text box or placeholder", "空的文本框或占位符",
                          slide=ctx.number, shape=shape.name, part=ctx.part)
            return False
        chain = self._chain(shape, ctx)
        ptype = shape.ph[0] if shape.ph else None
        paras, runs = self._read_text(shape.body, chain, ctx, title_font=ptype in TITLE_TYPES, shape_el=shape.el)
        self._sizes(ctx, shape.name, shape_role(shape.name, ptype), runs)
        self._langs(ctx, shape.name, runs)
        if shape.box is None:
            self._add("info", "fit_skipped", "the shape has no position or size, so the fit was not estimated",
                      "形状没有位置和大小，没有估算文字是否放得下", slide=ctx.number, shape=shape.name, part=ctx.part)
        else:
            insets = tuple((_int(chain.body_attr(n), d) or 0) / EMU_PER_PT
                           for n, d in zip(("lIns", "tIns", "rIns", "bIns"), DEFAULT_INSETS))
            self._fit(ctx, shape.name, paras, runs, chain, shape.box, insets)
        own = self._shape_fill(shape.el, ctx, shape.group_fill)
        self._contrast(ctx, shape.name, runs, self._behind(ctx, shapes, k, own, shape.bbox))
        return True

    def _table(self, ctx: _Ctx, shapes: list, k: int) -> bool:
        shape = shapes[k]
        tbl = shape.el.find(f"{A_GRAPHIC}/{A_GRAPHICDATA}/{A_TBL}")
        if tbl is None:
            return False
        grid_el = tbl.find(A_TBLGRID)
        grid = [(_int(g.get("w"), 0) or 0) / EMU_PER_PT for g in grid_el.findall(A_GRIDCOL)] if grid_el is not None else []
        rows = tbl.findall(A_TR)
        heights = [(_int(tr.get("h"), 0) or 0) / EMU_PER_PT for tr in rows]
        any_text = False
        total = missing = 0
        for r, tr in enumerate(rows):
            for c, tc in enumerate(tr.findall(A_TC)):
                if (tc.get("hMerge") or "") in TRUE or (tc.get("vMerge") or "") in TRUE:
                    continue
                body = tc.find(A_TXBODY)
                if body is None or not _body_text(body).strip():
                    continue
                any_text = True
                name = f"{shape.name} r{r + 1}c{c + 1}"
                chain = self._cell_chain(body, ctx)
                paras, runs = self._read_text(body, chain, ctx, title_font=False, shape_el=None)
                self._sizes(ctx, name, "body", runs)
                total += sum(1 for x in runs if x.text.strip())
                missing += sum(1 for x in runs if x.text.strip() and not x.lang)
                if shape.box is None:
                    continue
                span, rspan = max(1, _int(tc.get("gridSpan"), 1) or 1), max(1, _int(tc.get("rowSpan"), 1) or 1)
                cell = (shape.box[0] + sum(grid[:c]), shape.box[1] + sum(heights[:r]), sum(grid[c:c + span]), sum(heights[r:r + rspan]))
                tcpr = tc.find(A_TCPR)
                margins = tuple(((_int(tcpr.get(n), d) if tcpr is not None else d) or 0) / EMU_PER_PT
                                for n, d in zip(("marL", "marT", "marR", "marB"), DEFAULT_INSETS))
                self._fit(ctx, name, paras, runs, chain, cell, margins, vert=(tcpr.get("vert") if tcpr is not None else None) or "horz")
                own = self._fill_of(tcpr, ctx) or ("none", None)
                self._contrast(ctx, name, runs, self._behind(ctx, shapes, k, own, cell))
        if missing:
            self._add("warning", "run_no_lang", f"{missing} of {total} text runs in the table have no language (lang)",
                      f"表格里 {total} 段文字有 {missing} 段没有写语言（lang）", slide=ctx.number, shape=shape.name, part=ctx.part)
        return any_text

    def _sizes(self, ctx: _Ctx, name: str, role: str, runs: list) -> None:
        sizes = [r.size for r in runs if r.text.strip()]
        if not sizes:
            return
        smallest = min(sizes)
        if smallest < self.min_size - 1e-6:
            self._add("error", "font_too_small", f"text at {_num(smallest)} pt, below the minimum of {_num(self.min_size)} pt",
                      f"有 {_num(smallest)} 磅的文字，小于最小字号 {_num(self.min_size)} 磅", slide=ctx.number, shape=name, part=ctx.part)
            return
        limit = self.min_sizes.get(role)
        if limit and smallest < limit - 1e-6:
            en, zh = ROLE_NAMES["en"][role], ROLE_NAMES["zh"][role]
            self._add("error", "font_below_role_min", f"{en} text at {_num(smallest)} pt, below the {_num(limit)} pt minimum for {en} text",
                      f"{zh}有 {_num(smallest)} 磅的文字，低于{zh}的最小字号 {_num(limit)} 磅", slide=ctx.number, shape=name, part=ctx.part)

    def _langs(self, ctx: _Ctx, name: str, runs: list) -> None:
        total = [r for r in runs if r.text.strip()]
        missing = sum(1 for r in total if not r.lang)
        if missing:
            self._add("warning", "run_no_lang", f"{missing} of {len(total)} text runs have no language (lang)",
                      f"{len(total)} 段文字里有 {missing} 段没有写语言（lang）", slide=ctx.number, shape=name, part=ctx.part)

    def _fit(self, ctx: _Ctx, name: str, paras: list, runs: list, chain: _Chain, box: tuple, insets: tuple, vert=None) -> None:
        x, y, w, h = box[:4]
        left, top, right, bottom = insets
        vert = vert if vert is not None else chain.body_attr("vert")
        if vert not in (None, "horz"):
            self._add("info", "fit_skipped", "vertical text; the fit was not estimated", "竖排文字，没有估算是否放得下",
                      slide=ctx.number, shape=name, part=ctx.part)
            return
        wrap_text = chain.body_attr("wrap") != "none"
        cols = max(1, _int(chain.body_attr("numCol"), 1) or 1)
        gap = (_int(chain.body_attr("spcCol"), 0) or 0) / EMU_PER_PT
        first = (chain.body_attr("spcFirstLastPara") or "0") in TRUE
        autofit = chain.autofit()
        inner_w, inner_h = w - left - right, h - top - bottom
        col_w = (inner_w - gap * (cols - 1)) / cols
        need, broke, wide = _block_height(paras, col_w, 1.0, wrap_text, first)
        need_safe, broke_safe, _wide = _block_height(paras, col_w, WIDTH_SAFETY, wrap_text, first)
        need, need_safe = need / cols, need_safe / cols
        sizes = [r.size for r in runs if r.text.strip()]
        fill = need_safe / inner_h if inner_h > 0 else 9.99
        self.report.boxes.append({
            "slide": ctx.number, "shape": name, "fill": round(fill, 4),
            "fill_full_width": round(need / inner_h, 4) if inner_h > 0 else 9.99,
            "text_height": round(need_safe, 2), "inner_height": round(inner_h, 2),
            "size": max(sizes) if sizes else None,
        })
        if autofit is not None and autofit.tag == A_SPAUTOFIT:
            past = y + max(h, need + top + bottom) - self.slide_h
            if past > OFF_SLIDE_TOLERANCE:
                self._add("error", "text_overflow", f"the box grows with its text and would run {_num(past)} pt past the bottom of the slide",
                          f"文本框随文字变高，会超出页面底部 {_num(past)} 磅", slide=ctx.number, shape=name, part=ctx.part)
            return
        if inner_w <= 0 or inner_h <= 0:
            self._add("error", "text_overflow", f"the box ({_num(w)} x {_num(h)} pt) is smaller than its insets",
                      f"文本框（{_num(w)} × {_num(h)} 磅）比内边距还小", slide=ctx.number, shape=name, part=ctx.part)
            return
        where = {"b": ("above the box", "向上超出框"), "ctr": ("above and below the box", "向上下两边超出框")}.get(
            chain.body_attr("anchor") or "t", ("below the box", "向下超出框"))
        flagged = False
        if need > inner_h + OVERFLOW_TOLERANCE:
            self._add("error", "text_overflow",
                      f"the text needs {_num(need)} pt of height but the box has {_num(inner_h)} pt inside; it may spill {where[0]}",
                      f"文字需要 {_num(need)} 磅高，框内只有 {_num(inner_h)} 磅，可能{where[1]}", slide=ctx.number, shape=name, part=ctx.part)
            flagged = True
        if broke:
            self._add("error", "word_split", "a word is longer than the line and would be broken in the middle",
                      "有单词比一行还长，会被从中间断开", slide=ctx.number, shape=name, part=ctx.part)
            flagged = True
        if not wrap_text and (wide - 1.0) * col_w > OVERFLOW_TOLERANCE:
            self._add("error", "text_overflow", f"a line is about {_num(wide * col_w)} pt wide in a {_num(col_w)} pt box that does not wrap",
                      f"有一行约 {_num(wide * col_w)} 磅宽，框只有 {_num(col_w)} 磅，而且不自动换行", slide=ctx.number, shape=name, part=ctx.part)
            flagged = True
        if flagged:
            return
        if need_safe > inner_h * HEIGHT_FILL + 0.01:
            self._add("warning", "text_tight",
                      f"little room left: wrapped at {WIDTH_SAFETY:.0%} of the width the text fills {fill:.0%} of the box height "
                      f"(keep it under {HEIGHT_FILL:.0%}); a wider substitute font may push it out",
                      f"余量不足：按 {WIDTH_SAFETY:.0%} 宽度换行时文字占框高的 {fill:.0%}（应在 {HEIGHT_FILL:.0%} 以内），"
                      "换了字体的电脑上可能出框", slide=ctx.number, shape=name, part=ctx.part)
        elif broke_safe or (not wrap_text and wide > WIDTH_SAFETY):
            self._add("warning", "text_tight", "little room left: a word or line nearly fills the box width; a wider substitute font may break it",
                      "余量不足：有单词或一行几乎占满框宽，换了字体的电脑上可能断开或出框", slide=ctx.number, shape=name, part=ctx.part)

    # ------------------------------------------------------------------ placement, overlap, contrast

    def _placement(self, ctx: _Ctx, shape: _Shape) -> None:
        if shape.bbox is None:
            return
        x, y, w, h = shape.bbox
        sw, sh = self.slide_w, self.slide_h
        out_x = (x >= sw or x + w <= 0) if w > 0 else (x > sw or x < 0)
        out_y = (y >= sh or y + h <= 0) if h > 0 else (y > sh or y < 0)
        label = shape.name or _local(shape.tag)
        if out_x or out_y:
            self._add("error", "shape_outside", "the shape lies entirely outside the slide and never shows", "形状完全在页面外，放映时看不到",
                      slide=ctx.number, shape=label, part=ctx.part)
            return
        over = max(-x, -y, x + w - sw, y + h - sh)
        if over > OFF_SLIDE_TOLERANCE:
            self._add("warning", "shape_off_slide", f"the shape extends {_num(over)} pt beyond the edge of the slide",
                      f"形状超出页面边缘 {_num(over)} 磅", slide=ctx.number, shape=label, part=ctx.part)

    def _overlaps(self, ctx: _Ctx, texts: list) -> None:
        boxes = [(s.name or _local(s.tag), s.bbox) for s in texts if s.bbox is not None]
        for i in range(len(boxes)):
            first, (ax, ay, aw, ah) = boxes[i]
            for j in range(i + 1, len(boxes)):
                second, (bx, by, bw, bh) = boxes[j]
                ix = min(ax + aw, bx + bw) - max(ax, bx)
                iy = min(ay + ah, by + bh) - max(ay, by)
                if ix <= 0 or iy <= 0:
                    continue
                smaller = min(aw * ah, bw * bh)
                share = ix * iy / smaller if smaller > 0 else 0.0
                if share > OVERLAP_SHARE:
                    self._add("warning", "text_overlap", f"overlaps the text box {first!r} by {share:.0%} of the smaller box; the text may print over it",
                              f"和文字框「{first}」重叠，占较小者的 {share:.0%}，文字可能叠在一起", slide=ctx.number, shape=second, part=ctx.part)

    def _behind(self, ctx: _Ctx, shapes: list, k: int, own, box):
        layers = [own]
        if box is not None:
            cx, cy = box[0] + box[2] / 2, box[1] + box[3] / 2
            for j in range(k - 1, -1, -1):
                other = shapes[j]
                if other.bbox is None:
                    continue
                x, y, w, h = other.bbox
                if x <= cx <= x + w and y <= cy <= y + h:
                    layers.append(self._shape_fill(other.el, ctx, other.group_fill))
        return _compose(layers + ctx.backgrounds)

    def _contrast(self, ctx: _Ctx, name: str, runs: list, backgrounds) -> None:
        if not runs:
            return
        if not backgrounds:
            self.contrast_unchecked += 1
            return
        hlink = self._scheme("hlink", ctx)
        worst = None
        for run in runs:
            if not run.text.strip():
                continue
            colors = list(run.colors) + ([(hlink, 1.0)] if run.link and hlink else [])
            need = 3.0 if run.size >= 18 or (run.bold and run.size >= 14) else 4.5
            for fg, alpha in colors:
                for bg in backgrounds:
                    shown = _blend(fg, bg, alpha) if alpha < 0.999 else fg
                    ratio = contrast_ratio(shown, bg)
                    if worst is None or ratio / need < worst[0] / worst[1]:
                        worst = (ratio, need, shown, bg)
        if worst and worst[0] < worst[1] - 1e-9:
            ratio, need, fg, bg = worst
            self._add("warning", "low_contrast", f"text contrast {ratio:.2f}:1 (#{fg} on #{bg}) is below {need:g}:1",
                      f"文字和背景的对比度 {ratio:.2f}:1（#{fg} 在 #{bg} 上），低于 {need:g}:1", slide=ctx.number, shape=name, part=ctx.part)

    # ------------------------------------------------------------------ fonts and the rest

    def _fonts(self) -> None:
        shape_types = {CT["slide"], CT["slideLayout"], CT["slideMaster"], CT["notesSlide"], CT["notesMaster"], HANDOUT_TYPE}
        for name, tree in self.trees.items():
            is_theme = tree.tag == _a("theme")
            if not (self._ctype(name) in shape_types or tree.tag in SHAPE_ROOTS or is_theme or name == self.pres_name):
                continue
            bad: dict = {}
            if is_theme:
                scheme = tree.find(f"{A_THEME_ELEMENTS}/{A_FONTSCHEME}")
                for el in (scheme.iter() if scheme is not None else ()):
                    if el.tag in FONT_TAGS or el.tag == A_FONT:
                        self._font_use(el, None, bad)
            else:
                inside = set()
                for shape in tree.iter():
                    if shape.tag not in SHAPE_TAGS:
                        continue
                    shape_name = _name_of(shape)
                    for el in shape.iter():
                        if el.tag in FONT_TAGS:
                            inside.add(id(el))
                            self._font_use(el, shape_name, bad)
                for el in tree.iter():
                    if el.tag in FONT_TAGS and id(el) not in inside:
                        self._font_use(el, None, bad)
            for face, shape_name in bad.items():
                self._add("error", "font_not_allowed", f"{name}: the font {face!r} is not on the allowed list (allowlist.json, bundled OFL fonts)",
                          f"{name}：字体「{face}」不在允许的清单里（allowlist.json 和随包的 OFL 字体）", shape=shape_name, part=name)

    def _font_use(self, el, shape_name, bad: dict) -> None:
        face = (el.get("typeface") or "").strip()
        if not face or face.startswith("+"):
            return
        self.fonts_used[face] = self.fonts_used.get(face, 0) + 1
        if face.lower() not in self.allowed and face not in bad:
            bad[face] = shape_name

    def _embedded(self, pres: dict) -> None:
        lst = pres["tree"].find(_p("embeddedFontLst"))
        names = [f.get("typeface") for f in (lst.iter(_p("font")) if lst is not None else ()) if f.get("typeface")]
        files = [n for n in self.infos if n.lower().startswith("ppt/fonts/")]
        if names or files:
            shown = ", ".join(names or files[:6])
            self._add("info", "embedded_fonts", f"fonts are embedded in the file: {shown}", f"文件里嵌入了字体：{shown}", part=pres["name"])

    def _stats(self) -> None:
        digest = hashlib.sha256()
        with open(self.path, "rb") as fh:
            for block in iter(lambda: fh.read(1 << 20), b""):
                digest.update(block)
        try:
            content = file_content_digest(self.path)
        except (zipfile.BadZipFile, zlib.error, OSError, ValueError, RuntimeError, NotImplementedError, EOFError):
            content = None
        boxes = self.report.boxes
        fullest = sorted(boxes, key=lambda b: -b["fill"])[:5]
        self.report.stats.update({
            "file": self.path.name,
            "bytes": self.path.stat().st_size,
            "sha256": digest.hexdigest(),
            "content_sha256": content,
            "parts": len(self.infos),
            "xml_parts": len(self.trees),
            "slides": len(self.slide_numbers),
            "slide_size_pt": [round(self.slide_w, 2), round(self.slide_h, 2)],
            "text_boxes": len(boxes),
            "max_fill": max((b["fill"] for b in boxes), default=0.0),
            "fullest": [{"slide": b["slide"], "shape": b["shape"], "fill": b["fill"], "size": b["size"]} for b in fullest],
            "fonts": sorted(self.fonts_used),
            "contrast_unchecked": self.contrast_unchecked,
        })


def check_file(path, *, fonts_dir=None, min_size: float = 10.0, min_sizes=None, allowed_fonts=(),
               require_notes: bool = False) -> Report:
    """Check a .pptx file and return a Report. Raises CheckError when the file cannot be read or is
    not a PPTX package. min_sizes raises the minimum for a role, e.g. {"body": 24} for classrooms."""
    path = Path(path)
    if not path.is_file():
        raise CheckError(f"file not found: {path}", f"找不到文件：{path}")
    report = Report(path)
    _Checker(path, report, fonts_dir=fonts_dir, min_size=min_size, min_sizes=min_sizes, allowed_fonts=allowed_fonts,
             require_notes=require_notes).run()
    return report


def _say(text: str, stream=None) -> None:
    stream = stream or sys.stdout
    try:
        stream.write(text + "\n")
    except UnicodeEncodeError:
        encoding = getattr(stream, "encoding", None) or "ascii"
        stream.write((text + "\n").encode(encoding, "replace").decode(encoding, "replace"))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m skilland_pptx.check",
        description="检查 .pptx 文件的结构和版面：文字是否放得下、字号、字体、标题、备注、替代文字和对比度。",
    )
    parser.add_argument("deck", help="要检查的 .pptx 文件")
    parser.add_argument("--fonts-dir", help="Skill 随包的字体文件夹 fonts/，用来量字宽并放行随包的 OFL 字体")
    parser.add_argument("--min-size", type=float, default=10.0, help="任何文字的最小字号（磅），默认 10")
    parser.add_argument("--min-body", type=float, help="正文的最小字号（磅），例如教室投影用 24")
    parser.add_argument("--allow-font", action="append", default=[], metavar="NAME", help="额外允许的字体名，可以写多次")
    parser.add_argument("--json", dest="json_out", metavar="OUT", help="把 JSON 报告写进这个文件")
    parser.add_argument("--markdown", dest="markdown_out", metavar="OUT", help="把 Markdown 报告写进这个文件")
    parser.add_argument("--lang", choices=("zh", "en"), default="zh", help="报告语言：zh 中文（默认）或 en 英文")
    parser.add_argument("--require-notes", action="store_true", help="缺讲者备注时报警告（默认只是提示）")
    args = parser.parse_args(argv)
    zh = args.lang == "zh"
    try:
        report = check_file(args.deck, fonts_dir=args.fonts_dir, min_size=args.min_size,
                            min_sizes={"body": args.min_body} if args.min_body else None,
                            allowed_fonts=args.allow_font, require_notes=args.require_notes)
    except CheckError as exc:
        _say(("错误：" + exc.message_zh) if zh else ("Error: " + exc.message), sys.stderr)
        return 2
    markdown = report.to_markdown(args.lang)
    written = []
    try:
        for target, text in ((args.json_out, report.to_json()), (args.markdown_out, markdown)):
            if target:
                out = Path(target)
                out.parent.mkdir(parents=True, exist_ok=True)
                with open(out, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(text)
                written.append(str(out))
    except OSError as exc:
        _say(f"错误：报告写不进去：{exc}" if zh else f"Error: cannot write the report: {exc}", sys.stderr)
        return 2
    if not written:
        _say(markdown.rstrip("\n"))
    elif zh:
        _say(f"{'通过' if report.passed else '不通过'}：错误 {report.errors} 个，警告 {report.warnings} 个，"
             f"提示 {report.infos} 个。报告：{'、'.join(written)}")
    else:
        _say(f"{'PASS' if report.passed else 'FAIL'}: {report.summary_en()}. Report: {', '.join(written)}")
    return report.exit_code


__all__ = ["CheckError", "Report", "check_file", "main", "shape_role"]


if __name__ == "__main__":
    raise SystemExit(main())
