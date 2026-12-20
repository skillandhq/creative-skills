"""Page layouts for the Year-in-Data Poster: A3 portrait, 3:4, long image and 16:9.

Layouts are written in design units and converted to CSS pixels per canvas, so one set of module
renderers serves every format. Only the selected mood and formats are baked into the output.
"""

from __future__ import annotations

from html import escape
import re

from .charts import columns_svg, num, ring_svg, ruler_svg
from .figures import with_unit
from .guards import visual_len
from .tokens import ADVANCE, A3_MM, CANVASES, FONT_DISPLAY, FONT_MONO, FONT_TEXT, MONTHS, label

_UNIT = re.compile(r"(-?\d+(?:\.\d+)?)u\b")

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:BG}
body{font-family:TEXT;color:INK;-webkit-font-smoothing:antialiased;text-rendering:geometricPrecision;
font-variant-numeric:tabular-nums;font-kerning:normal;line-break:strict;word-break:WORDBREAK;overflow-wrap:break-word}
.yd{position:relative;overflow:hidden;background:BG;color:INK}
.yd:before{content:"";position:absolute;left:0;top:0;bottom:0;width:14u;opacity:.55;
background:repeating-linear-gradient(to bottom,LINE 0,LINE 1u,transparent 1u,transparent 16u)}
.yd:after{content:"";position:absolute;left:0;top:0;bottom:0;width:26u;opacity:.55;
background:repeating-linear-gradient(to bottom,LINE 0,LINE 1.5u,transparent 1.5u,transparent 80u)}
.m{position:absolute}
.rule{position:absolute;height:2u;background:RULE}
.hair{position:absolute;height:1u;background:LINE}
.top{display:flex;justify-content:space-between;align-items:center;gap:24u}
.brand{display:flex;align-items:center;gap:12u;font-family:MONO;font-size:13u;font-weight:600;letter-spacing:TRACK;
text-transform:uppercase;white-space:nowrap}
.brand i{width:14u;height:14u;background:GOLD;display:block;flex:none}
.brand img{height:30u;width:auto;max-width:120u;display:block;flex:none;object-fit:contain}
.kick{font-family:MONO;font-size:13u;letter-spacing:TRACK;text-transform:uppercase;color:MUTE;white-space:nowrap}
.kick b{color:GOLD;font-weight:600}
.mt{font-family:MONO;font-size:13u;font-weight:600;letter-spacing:TRACK;text-transform:uppercase;color:GOLD;
display:flex;align-items:baseline;gap:10u;white-space:nowrap}
.mt em{font-style:normal;color:MUTE;font-weight:400}
.mt span{color:INK;font-weight:400}
.mast{display:flex;align-items:center;gap:40u}
.ghost{font-family:DISP;font-weight:900;color:transparent;-webkit-text-stroke:2.2u GHOST;line-height:.82;flex:none;
letter-spacing:.01em;white-space:nowrap}
.mtx{flex:1;min-width:0;display:flex;flex-direction:column;gap:10u}
.mast .mtx{max-height:100%;overflow:hidden}
.org{font-family:DISP;font-weight:800;text-transform:uppercase;line-height:1;letter-spacing:.012em;text-wrap:balance}
.ttl{font-family:DISP;font-weight:700;text-transform:uppercase;line-height:1.05;color:GOLD;letter-spacing:.03em}
.sub{font-size:17u;line-height:1.5;color:MUTE;margin-top:6u;text-wrap:pretty}
.hero{display:flex;align-items:stretch;justify-content:space-between;gap:36u}
.hl{flex:1;min-width:0;display:flex;flex-direction:column;justify-content:center;gap:4u}
.big{font-family:DISP;font-weight:900;line-height:.86;white-space:nowrap;letter-spacing:.005em;color:INK}
.big .un{font-weight:700;font-size:.3em;color:GOLD;margin-left:.12em;letter-spacing:.04em;text-transform:uppercase}
.big .pre{color:GOLD}
.chg{flex:none;background:BANDBG;color:BANDINK;display:flex;flex-direction:column;justify-content:center;
padding:0 26u;gap:2u;align-self:center}
.cp{font-family:DISP;font-weight:900;line-height:.9;white-space:nowrap}
.cv{font-family:MONO;font-size:13u;font-weight:600;letter-spacing:TRACK;text-transform:uppercase;white-space:nowrap;margin-top:8u}
.cw{font-size:14u;color:BANDMUTE;font-weight:600;white-space:nowrap}
.mon{display:flex;flex-direction:column}
.lg{display:flex;flex-wrap:wrap;gap:4u 22u;font-size:13.5u;color:MUTE;margin-top:8u;align-items:center}
.lgi{display:flex;align-items:center;gap:8u;white-space:nowrap}
.lgi b{color:INK;font-weight:600}
.lgi i{display:block;flex:none}
.lgi .sw{width:11u;height:11u;background:BRIGHT}
.lgi .ds{width:22u;height:0;border-top:1.5u dashed INK}
.lgi .zr{width:11u;height:11u;border-left:2u solid INK;border-bottom:2u solid INK}
.ch{flex:1;min-height:0;margin-top:8u}
svg{display:block;overflow:visible}
.cols .gr{stroke:LINE;stroke-width:1;stroke-dasharray:2 5}
.cols .ax{stroke:INK;stroke-width:1.5}
.cols .avg{stroke:INK;stroke-width:1.2;stroke-dasharray:7 5;opacity:.85}
.cols .b{fill:BAR}
.cols .bp{fill:BRIGHT}
.cols .tk{fill:MUTE;font-family:MONO}
.cols .v{fill:MUTE;font-family:MONO;paint-order:stroke;stroke:BG;stroke-width:5;stroke-linejoin:round}
.cols .vp{fill:INK;font-family:MONO;font-weight:700;paint-order:stroke;stroke:BG;stroke-width:5;stroke-linejoin:round}
.cols .mo{fill:MUTE;font-family:TEXT}
.cols .mop{fill:INK;font-family:TEXT;font-weight:700}
.stats{display:grid;gap:0}
.st{padding:0 22u;border-left:1u solid LINE;display:flex;flex-direction:column;justify-content:center;gap:5u;min-width:0}
.st:first-child{border-left:0;padding-left:0}
.sv{font-family:DISP;font-weight:800;line-height:.9;white-space:nowrap;color:INK}
.sv .un{font-size:.34em;font-weight:700;color:GOLD;margin-left:.14em;letter-spacing:.04em;text-transform:uppercase}
.sv .pre{color:GOLD}
.sl{font-size:14.5u;font-weight:600;line-height:1.25;color:INK}
.sc{font-family:MONO;font-size:12.5u;color:GOLD;font-weight:600;white-space:nowrap}
.sc span{color:MUTE;font-weight:400}
.sn{font-size:12.5u;color:MUTE;line-height:1.3}
.rgm,.rkm{display:flex;flex-direction:column}
.rb{flex:1;min-height:0;display:flex;align-items:center;gap:26u;margin-top:12u}
.rw{position:relative;flex:none}
.rw .rt{stroke:PANEL}
.rcn{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2u}
.rcn b{font-family:DISP;font-weight:800;line-height:.9}
.rcn span{font-family:MONO;font-size:11u;letter-spacing:TRACK;text-transform:uppercase;color:MUTE}
.lgd{flex:1;min-width:0;display:flex;flex-direction:column}
.lr{display:flex;align-items:center;gap:10u;padding:6.5u 0;border-bottom:1u solid LINE;font-size:14.5u}
.lr:last-child{border-bottom:0}
.lr i{width:11u;height:11u;display:block;flex:none}
.lr .ll{flex:1;min-width:0;white-space:nowrap;overflow:hidden}
.lr .lv{font-family:MONO;font-size:13u;color:MUTE;white-space:nowrap}
.lr .lp{font-family:MONO;font-size:13.5u;font-weight:700;color:INK;width:54u;text-align:right;white-space:nowrap;flex:none}
.rnote{font-size:11.5u;color:MUTE;margin-top:6u;line-height:1.3}
.rows{flex:1;min-height:0;display:flex;flex-direction:column;justify-content:space-between;margin-top:12u}
.rr{display:flex;align-items:center;gap:14u}
.rn{font-family:DISP;font-weight:800;font-size:30u;line-height:1;color:GOLD;width:34u;flex:none}
.rx{flex:1;min-width:0}
.rl2{display:flex;align-items:baseline;gap:10u;font-size:14.5u}
.rlab{font-weight:600;white-space:nowrap}
.rsub{flex:1;min-width:0;color:MUTE;font-size:12.5u;white-space:nowrap;overflow:hidden}
.rval{font-family:MONO;font-size:13.5u;font-weight:700;white-space:nowrap}
.rtrack{height:7u;margin-top:5u;background:PANEL;position:relative}
.rbar{position:absolute;left:0;top:0;bottom:0;background:BAR}
.rr:first-child .rbar{background:BRIGHT}
.band{background:BANDBG;color:BANDINK}
.bi{position:absolute;top:0;bottom:0;display:flex;flex-direction:column}
.band .mt{color:BANDINK}
.band .mt em,.band .mt span{color:BANDMUTE}
.ruler .rl{stroke:BANDINK;stroke-width:1.5}
.ruler .rc{stroke:BANDINK;stroke-width:1;opacity:.55}
.ruler .rd{fill:BANDINK;stroke:BANDBG;stroke-width:2}
.ruler .rm{fill:BANDMUTE;font-family:MONO}
.bc{display:grid;flex:1;min-height:0}
.bcol{min-width:0;padding-right:8u;padding-top:6u}
.bcol b{font-family:DISP;font-weight:800;font-size:25u;line-height:1;display:block;text-transform:uppercase;letter-spacing:.02em;white-space:nowrap}
.bcol p{font-size:13.5u;line-height:1.34;font-weight:600;margin-top:5u;text-wrap:balance}
.foot{display:flex;justify-content:space-between;gap:36u;align-items:flex-end}
.src{flex:1;min-width:0;font-size:12.5u;line-height:1.45;color:MUTE}
.src b{font-family:MONO;font-size:11u;letter-spacing:TRACK;text-transform:uppercase;color:GOLD;font-weight:600;margin-right:8u}
.src span{color:INK}
.fr{flex:none;display:flex;flex-direction:column;align-items:flex-end;gap:7u;text-align:right}
.cl{font-family:DISP;font-weight:700;font-size:CLOSEu;line-height:1.1;letter-spacing:.02em;text-transform:uppercase;color:INK;text-wrap:balance}
.tags{display:flex;gap:8u;align-items:center}
.tag{font-family:MONO;font-size:11u;letter-spacing:TRACK;text-transform:uppercase;border:1u solid GOLD;color:GOLD;
padding:4u 9u;white-space:nowrap;font-weight:600}
.tag.zero{border-color:LINE;color:MUTE}
.chk{font-size:11.5u;color:MUTE;line-height:1.35}
.mtab{display:grid;grid-template-columns:repeat(4,1fr);border-top:1u solid LINE;border-left:1u solid LINE}
.mc{border-right:1u solid LINE;border-bottom:1u solid LINE;padding:10u 14u;display:flex;flex-direction:column;gap:2u}
.mc span{font-family:MONO;font-size:12u;letter-spacing:TRACK;text-transform:uppercase;color:MUTE}
.mc b{font-family:DISP;font-weight:800;font-size:30u;line-height:1}
.mc em{font-style:normal;font-family:MONO;font-size:11.5u;color:MUTE}
.mc.pk{background:PANEL}
.mc.pk b,.mc.pk span{color:BRIGHT}
.msl{display:flex;flex-direction:column}
.msr{display:flex;gap:22u;align-items:center;border-bottom:1u solid LINE;flex:1}
.msr:last-child{border-bottom:0}
.msr b{font-family:DISP;font-weight:800;font-size:34u;line-height:1;color:GOLD;width:150u;flex:none;text-transform:uppercase;white-space:nowrap}
.msr p{font-size:17u;line-height:1.4;font-weight:600;flex:1;min-width:0}
.endb{background:BANDBG;color:BANDINK;display:flex;flex-direction:column;justify-content:center;gap:10u}
.endb .cl{color:BANDINK;font-size:38u;line-height:1.08}
.endb .mt{color:BANDINK}
.chgw{background:BANDBG;color:BANDINK;display:flex;align-items:center;gap:22u;padding:0 26u}
.chgw .cp{font-size:62u}
.f-wide .chgw .cp{font-size:50u}
.chgw .cv{margin-top:0}
.wl{display:flex;flex-direction:column;height:100%;overflow:hidden}
.wl .mtx{flex:none}
.f-3x4 .sub,.f-wide .sub{font-size:15u;line-height:1.45}
.f-3x4 .lr,.f-wide .lr{padding:5u 0;font-size:14u}
.f-3x4 .sl,.f-wide .sl{font-size:13.5u}
.f-long .lr{padding:9u 0;font-size:16u}
.f-long .sl{font-size:17u}
.f-long .sc,.f-long .sn{font-size:14u}
.f-long .rl2{font-size:16.5u}
.f-long .rtrack{height:9u}
"""

PRINT_CSS = (
    "@page{size:%dmm %dmm;margin:0}"
    "html,body{width:%dmm;height:%dmm;overflow:hidden}"
    ".yd{transform:scale(%s);transform-origin:0 0}"
)


def scale_css(css: str, k: float) -> str:
    return _UNIT.sub(lambda m: num(float(m.group(1)) * k) + "px", css)


def build_css(theme: dict, lang: str, k: float) -> str:
    css = CSS.strip().replace("\n", "")
    table = (
        ("WORDBREAK", {"ko": "keep-all", "ja": "auto-phrase"}.get(lang, "normal")),
        ("TRACK", ".14em" if lang == "en" else ".06em"),
        ("CLOSE", "21" if lang == "en" else "17"),
        ("BANDMUTE", theme["band_mute"]), ("BANDINK", theme["band_ink"]), ("BANDBG", theme["band_bg"]),
        ("BRIGHT", theme["bright"]), ("GHOST", theme["ghost"]), ("PANEL", theme["panel"]),
        ("GOLD", theme["gold"]), ("MUTE", theme["mute"]), ("LINE", theme["line"]), ("RULE", theme["rule"]),
        ("TEXT", FONT_TEXT), ("MONO", FONT_MONO), ("DISP", FONT_DISPLAY),
        ("BAR", theme["bar"]), ("INK", theme["ink"]), ("BG", theme["bg"]),
    )
    for key, value in table:
        css = css.replace(key, value)
    return scale_css(css, k)


class Page:
    """One canvas being composed. Coordinates are design units; `k` converts them to CSS pixels."""

    def __init__(self, fmt: str, theme: dict, lang: str, data: dict, logo: bool):
        canvas = CANVASES[fmt]
        self.fmt = fmt
        self.theme = theme
        self.lang = lang
        self.d = data
        self.logo = logo
        self.w = float(canvas["units"])
        self.k = canvas["css_w"] / self.w
        self.parts: list[str] = []
        self.index = 0

    def px(self, value: float) -> str:
        return num(value * self.k) + "px"

    def add(self, cls: str, x: float, y: float, w: float, h: float, inner: str = "") -> None:
        self.parts.append('<div class="m %s" style="left:%s;top:%s;width:%s;height:%s">%s</div>' % (
            cls, self.px(x), self.px(y), self.px(w), self.px(h), inner))

    def line(self, cls: str, x: float, y: float, w: float) -> None:
        self.parts.append('<div class="%s" style="left:%s;top:%s;width:%s"></div>' % (cls, self.px(x), self.px(y), self.px(w)))

    def title(self, text: str, extra: str = "") -> str:
        self.index += 1
        tail = '<span data-t="mt%d-x">%s</span>' % (self.index, escape(extra)) if extra else ""
        return '<div class="mt"><em>%02d</em><b data-t="mt%d">%s</b>%s</div>' % (self.index, self.index, escape(text), tail)


def _figure_em(text: str) -> float:
    total = 0.0
    for ch in text:
        if ch.isdigit():
            total += ADVANCE["digit"]
        elif ch in ",. ":
            total += ADVANCE["sep"]
        elif ch in "+-\u2212":
            total += ADVANCE["sign"]
        elif ch == "%":
            total += ADVANCE["pct"]
        else:
            total += ADVANCE["wide"] if visual_len(ch) == 2 else ADVANCE["other"]
    return total


def _fit(text: str, unit: str, prefix: str, width: float, cap: float, unit_ratio: float) -> float:
    em = _figure_em(prefix + text)
    if unit:
        em += unit_ratio * (_figure_em(unit) + 0.2)
    return min(cap, width / max(em, 0.5))


def _name_em(text: str) -> float:
    return sum(1.02 if visual_len(ch) == 2 else 0.42 for ch in text) or 1.0


def _name_size(text: str, width: float, cap: float, lines: int = 2) -> float:
    """Display size for a name: one line when it stays readable, otherwise two balanced lines."""
    em = _name_em(text)
    single = width * 0.96 / em
    if single >= cap * 0.5 or lines == 1:
        return max(cap * 0.3, min(cap, single))
    return max(cap * 0.4, min(cap, width * 2 * 0.8 / em))


def _figure_html(text: str, unit: str, prefix: str) -> str:
    out = ""
    if prefix:
        out += '<span class="pre">%s</span>' % escape(prefix)
    out += escape(text)
    if unit:
        out += '<span class="un">%s</span>' % escape(unit)
    return out


# ------------------------------------------------------------------------------ modules

def m_top(p: Page, x: float, y: float, w: float) -> None:
    d = p.d
    mark = '<img data-asset-id="logo" alt="">' if p.logo else "<i></i>"
    left = '<div class="brand">%s<span data-t="brand">%s</span></div>' % (mark, escape(d["org"]["tagline"] or d["org"]["name"]))
    right = '<div class="kick" data-t="kick">%s <b>/</b> %s</div>' % (escape(label("kicker", p.lang)), escape(d["period_text"]))
    if p.w < 1000 and visual_len(d["org"]["tagline"] or d["org"]["name"]) + visual_len(d["period_text"]) > 62:
        right = '<div class="kick" data-t="kick">%s</div>' % escape(d["period_text"])
    p.add("top", x, y, w, 34, left + right)


def m_mast(p: Page, x: float, y: float, w: float, h: float, ghost: float, name_cap: float, stacked: bool = False) -> None:
    d = p.d
    ghost_w = ghost * 0.47 * 4 + 6
    text_w = w if stacked else w - ghost_w - 40
    name_fs = _name_size(d["org"]["name"], text_w, name_cap)
    title_fs = max(20.0, min(name_fs * 0.56, _name_size(d["title"], text_w, name_cap * 0.56, 1)))
    if not stacked:
        sub_fs = 17.0 if p.w >= 1000 else 15.0
        sub_h = 16 + ((visual_len(d["subtitle"]) * sub_fs * 0.52) // text_w + 1) * sub_fs * 1.5 if d["subtitle"] else 0.0
        for _ in range(8):
            lines = 1 if _name_em(d["org"]["name"]) * name_fs <= text_w * 0.98 else 2
            if lines * name_fs + 10 + title_fs * 1.05 + sub_h <= h * 0.92:
                break
            name_fs *= 0.92
            title_fs = max(20.0, title_fs * 0.95)
    text = '<div class="org" data-t="org" style="font-size:%s">%s</div>' % (p.px(name_fs), escape(d["org"]["name"]))
    text += '<div class="ttl" data-t="title" style="font-size:%s">%s</div>' % (p.px(title_fs), escape(d["title"]))
    if d["subtitle"]:
        text += '<p class="sub" data-t="subtitle">%s</p>' % escape(d["subtitle"])
    ghost_html = '<div class="ghost" data-t="year" style="font-size:%s">%d</div>' % (p.px(ghost), d["year"])
    if stacked:
        inner = '<div class="wl" data-fit="1" style="gap:%s">%s<div class="mtx">%s</div></div>' % (p.px(18), ghost_html, text)
        p.add("", x, y, w, h, inner)
    else:
        p.add("mast", x, y, w, h, ghost_html + '<div class="mtx" data-fit="1">%s</div>' % text)


def _change_block(p: Page, change: dict, unit: str, prefix: str, size: float, pad_h: float) -> str:
    d = p.d
    prior = label("prior_was", p.lang, year=d["prior_year"], value=with_unit(change["prior"], prefix, unit))
    return ('<div class="chg" style="height:%s"><div class="cp" data-t="chg" style="font-size:%s">%s</div>'
            '<div class="cv">%s</div><div class="cw" data-t="chg-prior">%s</div></div>') % (
        p.px(pad_h), p.px(size), escape(change["text"]), escape(label("vs", p.lang, year=d["prior_year"])), escape(prior))


def m_hero(p: Page, x: float, y: float, w: float, h: float, cap: float, block: bool = True) -> None:
    mo = p.d["monthly"]
    change = mo["change"] if block else None
    block_w = 0.0
    block_html = ""
    if change:
        cp_size = min(76.0, h * 0.36)
        block_w = max(_figure_em(change["text"]) * cp_size, 200.0) + 52
        block_html = _change_block(p, change, mo["unit"], mo["prefix"], cp_size, min(h - 24, cp_size + 92))
    avail = w - (block_w + 36 if change else 0)
    size = _fit(mo["total_text"], mo["unit"], mo["prefix"], avail, cap, 0.3)
    left = '<div class="hl">%s<div class="big" data-t="hero" data-fit="w" style="font-size:%s">%s</div></div>' % (
        p.title(mo["label"]), p.px(size), _figure_html(mo["total_text"], mo["unit"], mo["prefix"]))
    p.add("hero", x, y, w, h, left + block_html)


def m_change_wide(p: Page, x: float, y: float, w: float, h: float) -> None:
    mo = p.d["monthly"]
    change = mo["change"]
    if not change:
        return
    prior = label("prior_was", p.lang, year=p.d["prior_year"], value=with_unit(change["prior"], mo["prefix"], mo["unit"]))
    inner = ('<div class="cp" data-t="chg">%s</div><div><div class="cv">%s</div><div class="cw" data-t="chg-prior">%s</div></div>') % (
        escape(change["text"]), escape(label("vs", p.lang, year=p.d["prior_year"])), escape(prior))
    p.add("chgw", x, y, w, h, inner)


def m_monthly(p: Page, x: float, y: float, w: float, h: float) -> None:
    mo = p.d["monthly"]
    peak = "%s %s" % (MONTHS[p.lang][mo["peak"]], with_unit(mo["texts"][mo["peak"]], mo["prefix"], mo["unit"]))
    legend = ('<div class="lg"><span class="lgi" data-t="lg-peak"><i class="sw"></i>%s <b>%s</b></span>'
              '<span class="lgi" data-t="lg-avg"><i class="ds"></i>%s <b>%s</b></span>'
              '<span class="lgi" data-t="lg-zero"><i class="zr"></i>%s</span></div>') % (
        escape(label("peak", p.lang)), escape(peak), escape(label("average", p.lang)),
        escape(with_unit(mo["average_text"], mo["prefix"], mo["unit"])), escape(label("axis_zero", p.lang)))
    chart_h = h - 62
    inner = p.title(label("month_by_month", p.lang), mo["label"]) + legend
    inner += '<div class="ch">%s</div>' % columns_svg(mo, p.lang, w, chart_h)
    p.add("mon", x, y, w, h, inner)


def m_stats(p: Page, x: float, y: float, w: float, h: float, cols: int, cap: float) -> None:
    stats = p.d["stats"]
    cols = min(cols, len(stats))
    rows = (len(stats) + cols - 1) // cols
    cell_w = w / cols - 44
    cells = []
    size = min(_fit(s["text"], s["unit"], s["prefix"], cell_w, cap, 0.34) for s in stats)
    compact = p.fmt in ("3x4", "wide")
    for i, s in enumerate(stats):
        cell = '<div class="sv" data-t="stat%d" data-fit="w" style="font-size:%s">%s</div>' % (
            i, p.px(size), _figure_html(s["text"], s["unit"], s["prefix"]))
        cell += '<div class="sl" data-t="stat%d-l">%s</div>' % (i, escape(s["label"]))
        if s["change"]:
            cell += '<div class="sc" data-t="stat%d-c">%s <span>%s</span></div>' % (
                i, escape(s["change"]["text"]), escape(label("vs", p.lang, year=p.d["prior_year"])))
        if s["note"] and not (compact and s["change"]):
            cell += '<div class="sn" data-t="stat%d-n">%s</div>' % (i, escape(s["note"]))
        style = ""
        if rows > 1:
            style = ' style="%s%s"' % (
                "border-left:0;padding-left:0;" if i % cols == 0 else "",
                "border-top:1px solid %s;" % p.theme["line"] if i >= cols else "")
        cells.append('<div class="st" data-fit="1"%s>%s</div>' % (style, cell))
    p.parts.append(
        '<div class="m stats" style="left:%s;top:%s;width:%s;height:%s;grid-template-columns:repeat(%d,1fr);grid-template-rows:repeat(%d,1fr)">%s</div>' % (
            p.px(x), p.px(y), p.px(w), p.px(h), cols, rows, "".join(cells)))


def m_ring(p: Page, x: float, y: float, w: float, h: float, ring: float, show_values: bool = True) -> None:
    bd = p.d["breakdown"]
    colours = p.theme["ring"]
    rows = []
    for i, item in enumerate(bd["items"]):
        value = '<span class="lv">%s</span>' % escape(item["text"]) if show_values else ""
        rows.append('<div class="lr" data-t="bd%d"><i style="background:%s"></i><span class="ll" data-fit="w">%s</span>%s<b class="lp">%s</b></div>' % (
            i, colours[i % len(colours)], escape(item["label"]), value, escape(item["pct"])))
    centre_fs = min(ring * 0.2, ring * 0.52 / max(_figure_em(bd["total_text"]), 0.5))
    centre = '<div class="rcn"><b data-t="bd-total" style="font-size:%s">%s</b><span>%s</span></div>' % (
        p.px(centre_fs), escape(bd["total_text"]), escape(bd["unit"] or label("total", p.lang)))
    body = '<div class="rb"><div class="rw" style="width:%s;height:%s">%s%s</div><div class="lgd">%s</div></div>' % (
        p.px(ring), p.px(ring), ring_svg(bd["items"], colours, bd["title"]), centre, "".join(rows))
    note = '<div class="rnote" data-t="bd-note">%s</div>' % escape(bd["note"]) if bd["note"] else ""
    p.add("rgm", x, y, w, h, p.title(bd["title"], label("share", p.lang)) + body + note)


def m_rank(p: Page, x: float, y: float, w: float, h: float) -> None:
    rk = p.d["ranking"]
    rows = []
    for i, item in enumerate(rk["items"]):
        width = num(float(item["fraction"]) * 100)
        sub = '<span class="rsub">%s</span>' % escape(item["note"]) if item["note"] else '<span class="rsub"></span>'
        rows.append(
            '<div class="rr"><span class="rn">%02d</span><div class="rx"><div class="rl2" data-t="rk%d"><span class="rlab">%s</span>%s'
            '<span class="rval">%s</span></div><div class="rtrack"><div class="rbar" style="width:%s%%"></div></div></div></div>' % (
                item["rank"], i, escape(item["label"]), sub, escape(with_unit(item["text"], "", rk["unit"])), width))
    p.add("rkm", x, y, w, h, p.title(rk["title"], label("bars_zero", p.lang)) + '<div class="rows">%s</div>' % "".join(rows))


def m_band(p: Page, y: float, h: float, margin: float) -> None:
    ms = p.d["milestones"]
    w = p.w - margin * 2
    n = len(ms)
    gap = 18.0
    col_w = (w - gap * (n - 1)) / n
    anchors = [i * (col_w + gap) + 1 for i in range(n)]
    ruler_h = 42.0
    cols = "".join('<div class="bcol"><b data-t="ms%d-d">%s</b><p data-t="ms%d">%s</p></div>' % (
        i, escape(m["date_text"]), i, escape(m["text"])) for i, m in enumerate(ms))
    inner = ('<div class="bi" data-fit="1" style="left:%s;width:%s;padding:%s 0 %s">%s'
             '<div style="height:%s;margin-top:%s;flex:none">%s</div>'
             '<div class="bc" style="grid-template-columns:repeat(%d,1fr);column-gap:%s">%s</div></div>') % (
        p.px(margin), p.px(w), p.px(14), p.px(10), p.title(label("milestones", p.lang), str(p.d["year"])),
        p.px(ruler_h), p.px(4), ruler_svg(ms, p.lang, w, ruler_h, anchors), n, p.px(gap), cols)
    p.add("band", 0, y, p.w, h, inner)


def _source_html(p: Page) -> str:
    d = p.d
    out = '<p data-t="src"><b>%s</b><span>%s</span></p>' % (escape(label("source", p.lang)), escape(d["source"]))
    out += '<p data-t="basis"><b>%s</b><span>%s</span></p>' % (escape(label("basis", p.lang)), escape(d["basis"]))
    out += '<p data-t="asof"><b>%s</b><span>%s</span> &#160; <b>%s</b><span>%s</span></p>' % (
        escape(label("period", p.lang)), escape(d["period_text"]), escape(label("as_of", p.lang)), escape(d["as_of_text"]))
    return out


def _tags_html(p: Page) -> str:
    tags = ""
    if p.d["demo"]:
        tags += '<span class="tag" data-t="demo">%s</span>' % escape(label("demo", p.lang))
    tags += '<span class="tag zero" data-t="zero">%s</span>' % escape(label("axis_zero", p.lang))
    return '<div class="tags">%s</div>' % tags


def m_foot(p: Page, x: float, y: float, w: float, h: float, closing: bool = True) -> None:
    right = '<div class="fr" style="max-width:%s">' % p.px(w * 0.36)
    if closing:
        right += '<div class="cl" data-t="closing">%s</div>' % escape(p.d["closing"])
    right += _tags_html(p) + "</div>"
    left = '<div class="src" data-fit="1">%s<p class="chk" data-t="chk">%s</p></div>' % (_source_html(p), escape(label("checked", p.lang)))
    p.add("foot", x, y, w, h, left + right)


def m_month_table(p: Page, x: float, y: float, w: float, h: float) -> None:
    mo = p.d["monthly"]
    cells = []
    for i in range(12):
        cells.append('<div class="mc%s"><span>%s</span><b data-t="mc%d">%s</b><em>%s %s</em></div>' % (
            " pk" if i == mo["peak"] else "", escape(MONTHS[p.lang][i]), i, escape(mo["texts"][i]),
            escape(mo["shares"][i]), escape(label("share_of_year", p.lang))))
    p.add("mtab", x, y, w, h, "".join(cells))


def m_ms_list(p: Page, x: float, y: float, w: float, h: float) -> None:
    rows = "".join('<div class="msr"><b data-t="ms%d-d">%s</b><p data-t="ms%d">%s</p></div>' % (
        i, escape(m["date_text"]), i, escape(m["text"])) for i, m in enumerate(p.d["milestones"]))
    p.add("msl", x, y, w, h, p.title(label("milestones", p.lang), str(p.d["year"])) + '<div class="msl" style="flex:1;margin-top:%s">%s</div>' % (p.px(8), rows))


# ------------------------------------------------------------------------------ pages

def _portrait(p: Page, height: float, band: bool) -> None:
    big = p.w >= 1000
    m = 64.0 if big else 48.0
    w = p.w - 2 * m
    if big:
        y = {"top": 40, "r1": 92, "mast": 92, "mast_h": 244, "r2": 336, "hero": 336, "hero_h": 228, "h1": 570,
             "mon": 588, "mon_h": 358, "h2": 960, "st": 960, "st_h": 144, "h3": 1104, "two": 1124, "two_h": 236,
             "band": 1386, "band_h": 178, "foot": 1578, "foot_h": height - 1568 - 22}
        ghost, name_cap, hero_cap, stat_cap, ring = 230.0, 84.0, 208.0, 70.0, 188.0
    else:
        y = {"top": 28, "r1": 70, "mast": 70, "mast_h": 186, "r2": 256, "hero": 256, "hero_h": 160, "h1": 420,
             "mon": 434, "mon_h": 280, "h2": 724, "st": 724, "st_h": 116, "h3": 840, "two": 854, "two_h": 190,
             "band": 0, "band_h": 0, "foot": 1070, "foot_h": height - 1070 - 16}
        ghost, name_cap, hero_cap, stat_cap, ring = 164.0, 56.0, 146.0, 50.0, 142.0
    m_top(p, m, y["top"], w)
    p.line("rule", m, y["r1"], w)
    m_mast(p, m, y["mast"], w, y["mast_h"], ghost, name_cap)
    p.line("rule", m, y["r2"], w)
    m_hero(p, m, y["hero"], w, y["hero_h"], hero_cap)
    p.line("hair", m, y["h1"], w)
    m_monthly(p, m, y["mon"], w, y["mon_h"])
    p.line("hair", m, y["h2"], w)
    m_stats(p, m, y["st"], w, y["st_h"], 4, stat_cap)
    p.line("hair", m, y["h3"], w)
    gap = 44.0 if big else 30.0
    left_w = (w - gap) * 0.5
    m_ring(p, m, y["two"], left_w, y["two_h"], ring, show_values=big)
    m_rank(p, m + left_w + gap, y["two"], w - left_w - gap, y["two_h"])
    if band:
        m_band(p, y["band"], y["band_h"], m)
    else:
        p.line("hair", m, y["foot"] - 12, w)
    m_foot(p, m, y["foot"], w, y["foot_h"])


def _wide(p: Page, height: float) -> None:
    m = 48.0
    left_w = 440.0
    rx = m + left_w + 48
    rw = p.w - rx - m
    d = p.d
    m_top(p, m, 24, p.w - 2 * m)
    p.line("rule", m, 64, p.w - 2 * m)
    m_mast(p, m, 84, left_w, 290, 112.0, 50.0, stacked=True)
    p.line("hair", m, 380, left_w)
    m_hero(p, m, 388, left_w, 122, 112.0, block=False)
    m_change_wide(p, m, 518, left_w, 66)
    src = '<div class="src" data-fit="1" style="height:100%%">%s</div>' % _source_html(p)
    p.add("", m, 596, left_w, 100, src)
    m_monthly(p, rx, 78, rw, 292)
    p.line("hair", rx, 380, rw)
    m_stats(p, rx, 384, rw, 100, 4, 50.0)
    p.line("hair", rx, 488, rw)
    gap = 36.0
    half = (rw - gap) * 0.5
    m_ring(p, rx, 500, half, 196, 142.0, show_values=True)
    m_rank(p, rx + half + gap, 500, rw - half - gap, 196)
    m_band(p, 708, 160, m)
    tail = '<div class="chk" data-t="chk" style="flex:1">%s</div>%s' % (escape(label("checked", p.lang)), _tags_html(p))
    p.add("top", m, 870, p.w - 2 * m, height - 870 - 4, tail)
    del d


def _long(p: Page) -> float:
    m = 48.0
    w = p.w - 2 * m
    d = p.d
    y = 30.0
    m_top(p, m, y, w)
    p.line("rule", m, 74, w)
    y = 96.0
    name_fs = _name_size(d["org"]["name"], w, 76.0)
    name_lines = 1 if _name_em(d["org"]["name"]) * name_fs <= w * 0.98 else 2
    sub_lines = (visual_len(d["subtitle"]) + 85) // 86 if d["subtitle"] else 0
    mast_h = 205 + 18 + name_fs * name_lines + 10 + 46 + (22 + 26 * sub_lines if sub_lines else 0) + 14
    m_mast(p, m, y, w, mast_h, 250.0, 76.0, stacked=True)
    y += mast_h + 12
    p.line("rule", m, y, w)
    m_hero(p, m, y + 8, w, 196, 190.0, block=False)
    y += 212
    if d["monthly"]["change"]:
        m_change_wide(p, m, y, w, 88)
        y += 112
    else:
        y += 8
    m_monthly(p, m, y, w, 400)
    y += 424
    m_month_table(p, m, y, w, 270)
    y += 302
    p.line("hair", m, y - 16, w)
    rows = (len(d["stats"]) + 1) // 2
    m_stats(p, m, y, w, 150 * rows, 2, 84.0)
    y += 150 * rows + 24
    p.line("hair", m, y - 12, w)
    ring_h = max(300.0, 60 + 44 * len(d["breakdown"]["items"]) + (30 if d["breakdown"]["note"] else 0))
    m_ring(p, m, y + 8, w, ring_h, 250.0)
    y += ring_h + 40
    p.line("hair", m, y - 16, w)
    rank_h = 44 + 62 * len(d["ranking"]["items"])
    m_rank(p, m, y, w, rank_h)
    y += rank_h + 40
    p.line("hair", m, y - 16, w)
    ms_h = 36 + 104 * len(d["milestones"])
    m_ms_list(p, m, y, w, ms_h)
    y += ms_h + 28
    end = '<div style="padding:0 %s">%s<div class="cl" data-t="closing" style="margin-top:%s">%s</div></div>' % (
        p.px(m), '<div class="mt"><b>%s</b></div>' % escape("%s / %d" % (d["org"]["name"], d["year"])), p.px(12), escape(d["closing"]))
    p.add("endb", 0, y, p.w, 170, end)
    y += 170 + 26
    m_foot(p, m, y, w, 124, closing=False)
    y += 124 + 26
    return y


def render_page(fmt: str, theme: dict, lang: str, data: dict, logo: bool) -> dict:
    canvas = CANVASES[fmt]
    p = Page(fmt, theme, lang, data, logo)
    if fmt == "long":
        height_u = _long(p)
        css_h = int(round(height_u * p.k))
    else:
        css_h = canvas["css_h"]
        height_u = css_h / p.k
        if fmt == "wide":
            _wide(p, height_u)
        else:
            _portrait(p, height_u, band=(fmt == "a3"))
    css_w = canvas["css_w"]
    body = '<div class="yd f-%s" data-card="%s" data-w="%d" data-h="%d" style="width:%dpx;height:%dpx">%s</div>' % (
        fmt, fmt, css_w, css_h, css_w, css_h, "".join(p.parts))
    page = {
        "id": fmt, "filename": canvas["filename"], "width": css_w, "height": css_h, "scale": canvas["scale"],
        "pixels": [css_w * canvas["scale"], css_h * canvas["scale"]], "use": canvas["use"],
        "css": build_css(theme, lang, p.k), "body_html": body,
        "modules": p.index,
    }
    if fmt == "a3":
        mm_px = A3_MM[0] * 96.0 / 25.4
        page["pdf"] = {
            "filename": "poster-a3.pdf", "page_mm": [A3_MM[0], A3_MM[1]],
            "print_css": PRINT_CSS % (A3_MM[0], A3_MM[1], A3_MM[0], A3_MM[1], "%.5f" % (mm_px / css_w)),
        }
    return page
