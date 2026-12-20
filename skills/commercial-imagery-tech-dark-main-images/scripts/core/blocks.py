"""Shared building blocks: style sheet, annotated photo, spec table, dimension figure, lists and price panel."""

from __future__ import annotations

import math
from html import escape
from typing import Any

from .geometry import contain, dimension_lines, half, polyline, px, route_callouts
from .guards import units
from .tokens import CARD_TAGS, DETAIL_TIER_MIN, TIER_MIN, label, rgba

SVG_NS = "http" + "://www.w3.org/2000/svg"

# Size profiles. "m" = 800 px main image, "d" = 750 px detail module (viewed at half size on a phone).
MAIN = {"id": "m", "W": 800, "m": 40, "h1": 46, "h1s": 40, "eb": 17, "val": 24, "lab": 17, "lab_lh": 23,
        "lab_h": 78, "k": 17, "v": 19, "row": 44, "pk": 21, "pk_row": 50, "sv": 21, "sv_note": 16, "dim": 20,
        "note": 16, "tiers": TIER_MIN}
DETAIL = {"id": "d", "W": 750, "m": 40, "h1": 52, "h1s": 44, "eb": 22, "val": 30, "lab": 22, "lab_lh": 30,
          "lab_h": 98, "k": 24, "v": 26, "row": 68, "pk": 26, "pk_row": 66, "sv": 26, "sv_note": 22, "dim": 24,
          "note": 22, "tiers": DETAIL_TIER_MIN}


def e(text: Any) -> str:
    return escape(str(text), quote=True)


def box(x: float, y: float, w: float | None = None, h: float | None = None) -> str:
    out = "left:%spx;top:%spx" % (px(x), px(y))
    if w is not None:
        out += ";width:%spx" % px(w)
    if h is not None:
        out += ";height:%spx" % px(h)
    return out


def text_lines(text: str, size: float, width: float) -> int:
    """Estimated line count; Latin text wraps on words, so only 88 % of the measure is counted on."""
    if not text:
        return 0
    wide = sum(1 for ch in text if ord(ch) > 0x2E7F)
    fill = 1.0 if wide * 2 >= len(text) else 0.88
    return max(1, int(math.ceil(units(text) * size / (width * fill))))


def headline_fit(text: str, width: float, big: int, small: int) -> tuple[int, int]:
    """(font size, lines): the big size on one line if it fits, else the small size on one or two lines."""
    if units(text) * big <= width:
        return big, 1
    return small, text_lines(text, small, width)


def build_css(theme: dict[str, Any], lang: str, parts: dict[str, bool]) -> str:
    """Bake only the rules this run needs. No external references, no scripts."""
    t = theme
    acc, ink, mute, bg, line, line2, panel = t["accent"], t["ink"], t["mute"], t["bg"], t["line"], t["line2"], t["panel"]
    cjk_ls = "0" if lang == "en" else ".01em"
    word_break = "keep-all" if lang == "ko" else "normal"
    word_spacing = "0" if lang == "en" else "-.2em"
    css = [
        "*{box-sizing:border-box;margin:0;padding:0}",
        "html,body{background:%s}" % bg,
        "body{font-family:\"td-mono\",\"td-cjk\",monospace;color:%s;-webkit-font-smoothing:antialiased;"
        "line-break:strict;word-break:%s;overflow-wrap:break-word;font-variant-numeric:tabular-nums;"
        "font-synthesis:none;text-rendering:geometricPrecision;word-spacing:%s}" % (ink, word_break, word_spacing),
        "img{display:block}i,b,em{font-style:normal}",
        ".td{position:relative;overflow:hidden;background:%s}" % bg,
        ".td>*{position:absolute}",
        ".bgd{inset:0;background-image:radial-gradient(circle at 1px 1px,%s 1px,transparent 1.3px);"
        "background-size:32px 32px;background-position:7px 7px}" % rgba(line2, 0.5),
        ".glw{inset:0;background:radial-gradient(ellipse 70%% 55%% at 82%% 12%%,%s,transparent 70%%),"
        "radial-gradient(ellipse 60%% 50%% at 8%% 96%%,%s,transparent 70%%)}" % (rgba(acc, 0.11), rgba(acc, 0.05)),
        ".ck{width:12px;height:12px;border:0 solid %s}" % line2,
        ".ck.a{left:18px;top:18px;border-left-width:1px;border-top-width:1px}"
        ".ck.b{right:18px;top:18px;border-right-width:1px;border-top-width:1px}"
        ".ck.c{left:18px;bottom:18px;border-left-width:1px;border-bottom-width:1px}"
        ".ck.d{right:18px;bottom:18px;border-right-width:1px;border-bottom-width:1px}",
        ".bar,.ft{left:40px;right:40px;display:flex;justify-content:space-between;align-items:center;"
        "font-size:16px;line-height:20px;letter-spacing:.12em;color:%s;font-weight:500;white-space:nowrap}" % mute,
        ".bar{top:32px}.ft{bottom:30px}",
        ".bar b{color:%s;font-weight:700}.bar .ix{color:%s;font-weight:700}.bar .ix i{color:%s;font-weight:500}"
        % (ink, acc, mute),
        ".ft .dm{color:%s;border:1px solid %s;padding:1px 8px;letter-spacing:.08em}" % (mute, line2),
        ".ttl{left:40px;right:40px}",
        ".eb{display:flex;align-items:center;gap:10px;letter-spacing:.14em;font-weight:600;color:%s;white-space:nowrap}" % acc,
        ".eb s{text-decoration:none;color:%s;font-weight:500}.eb u{text-decoration:none;display:block;width:28px;"
        "height:1px;background:%s}" % (mute, acc),
        "h2{font-weight:800;line-height:1.2;letter-spacing:%s;text-wrap:balance;color:%s}" % (cjk_ls, ink),
        ".ph{object-fit:cover;width:100%;height:100%}",
        ".pf{overflow:hidden}.pb{border:1px solid %s}" % line2,
        ".ov{left:0;top:0;overflow:visible}",
        ".ov polyline,.ov line,.ov path{fill:none;stroke:%s;stroke-width:1;shape-rendering:crispEdges}" % acc,
        ".ov .dot{fill:%s;stroke:none}.ov .ring{fill:%s;stroke:%s;stroke-width:1;shape-rendering:auto}"
        ".ov .halo{fill:none;stroke:%s;stroke-width:1;shape-rendering:auto}"
        % (acc, rgba(bg, 0.55), acc, rgba(acc, 0.4)),
        ".ov .frm{stroke:%s}.ov .bk{fill:%s;stroke:none}" % (line2, bg),
        ".cl{border-left:1px solid %s;padding-left:12px;display:flex;flex-direction:column}" % acc,
        ".cl.up{justify-content:flex-start}.cl.dn{justify-content:flex-start}",
        ".cl b{font-weight:700;color:%s;white-space:nowrap}.cl span{color:%s;font-weight:500;text-wrap:balance}" % (acc, ink),
        ".cl.rt{border-left:0;border-right:1px solid %s;padding-left:0;padding-right:12px;text-align:right}" % acc,
        ".cl.hz{border-left:0;border-top:1px solid %s;padding-left:0;padding-top:8px}" % acc,
        ".ai{font-size:16px;line-height:22px;padding:1px 8px;color:%s;background:%s;border:1px solid %s;"
        "letter-spacing:.04em;white-space:nowrap}" % (ink, rgba(bg, 0.8), line2),
        ".dv{color:%s;font-weight:700;white-space:nowrap;text-align:center}" % acc,
        ".chips{display:flex;gap:10px}.chip{border:1px solid %s;color:%s;padding:3px 12px;white-space:nowrap;"
        "font-weight:500;background:%s}" % (line2, ink, rgba(bg, 0.6)),
        ".chip em{color:%s;margin-right:8px}" % mute,
        ".tb{display:grid;column-gap:20px}",
        ".tr{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid %s;gap:12px}" % line,
        ".tr span{color:%s;font-weight:500;white-space:nowrap}.tr b{color:%s;font-weight:600;text-align:right;"
        "white-space:nowrap}" % (mute, ink),
        ".tr:before{content:\"\";order:1;flex:1;height:1px;align-self:center;"
        "background-image:linear-gradient(90deg,%s 2px,transparent 2px);background-size:6px 1px}" % line2,
        ".tr span{order:0}.tr b{order:2}",
        ".pk{display:grid;column-gap:20px}",
        ".pr{display:flex;align-items:center;border-bottom:1px solid %s;gap:12px}" % line,
        ".pr i{color:%s;font-weight:600;letter-spacing:.06em}.pr span{flex:1;color:%s;font-weight:500;white-space:nowrap}"
        ".pr b{color:%s;font-weight:500}" % (acc, ink, mute),
        ".sv{display:grid;column-gap:0}",
        ".st{display:flex;gap:12px;align-items:flex-start;border-left:1px solid %s;padding:2px 10px 2px 14px}" % line2,
        ".st svg{flex:none;stroke:%s;fill:none;stroke-width:1.5}" % acc,
        ".st b{display:block;font-weight:700;color:%s;white-space:nowrap}.st span{display:block;color:%s;margin-top:2px}"
        % (ink, mute),
        ".of{border:1px solid %s;background:linear-gradient(90deg,%s,%s)}" % (rgba(acc, 0.55), rgba(acc, 0.1), rgba(acc, 0.02)),
        ".of>*{position:absolute}",
        ".of .tag{color:%s;background:%s;font-weight:700;padding:2px 10px;letter-spacing:.08em;white-space:nowrap}"
        % (t["accent_ink"], acc),
        ".of .pr1{color:%s;font-weight:800;line-height:1;white-space:nowrap;letter-spacing:-.03em}" % acc,
        ".of .pr1 i{font-weight:600;margin-right:6px;letter-spacing:0}",
        ".of .ls{color:%s;white-space:nowrap}.of .ls s{color:%s;margin-left:8px}" % (mute, ink),
        ".of .fm{color:%s;font-weight:600;white-space:nowrap}.of .vd{color:%s;white-space:nowrap}" % (ink, mute),
        ".mt{display:grid;border-top:1px solid %s}" % line2,
        ".mc{border-left:1px solid %s;padding:14px 0 0 16px;position:relative}" % line2,
        ".mc:first-child{border-left:0;padding-left:0}",
        ".mc:before{content:\"\";position:absolute;left:16px;top:-1px;width:36px;height:1px;background:%s}" % acc,
        ".mc:first-child:before{left:0}",
        ".mc b{display:block;font-weight:700;color:%s;line-height:1.1;white-space:nowrap}.mc b i{color:%s;"
        "font-weight:600;margin-left:6px}" % (ink, acc),
        ".mc span{display:block;color:%s;margin-top:6px;white-space:nowrap}" % mute,
        ".fg{font-weight:800;color:%s;line-height:.92;letter-spacing:-.05em;white-space:nowrap}" % acc,
        ".fg i{font-weight:600;color:%s;letter-spacing:0;margin-left:12px}" % ink,
        ".ld{color:%s;font-weight:400;line-height:1.5;text-wrap:pretty}" % rgba(ink, 0.82),
        ".nt{color:%s;line-height:1.35;white-space:nowrap;overflow:hidden;text-overflow:clip}" % mute,
    ]
    if parts.get("main"):
        css += [
            ".m{width:800px;height:800px}",
            ".m .eb{font-size:17px;line-height:22px}",
            ".hero .scr{left:0;right:0;bottom:0;height:330px;background:linear-gradient(180deg,transparent,%s 62%%,%s)}"
            % (rgba(bg, 0.86), bg),
            ".hero .scr2{left:0;right:0;top:0;height:150px;background:linear-gradient(0deg,transparent,%s)}" % rgba(bg, 0.8),
            ".hero h1{left:40px;right:40px;font-weight:800;line-height:1.16;letter-spacing:%s;text-wrap:balance}" % cjk_ls,
            ".hero .tg{left:40px;right:40px;font-size:24px;line-height:32px;color:%s;font-weight:500;white-space:nowrap}"
            % rgba(ink, 0.86),
            ".hero .rl{left:40px;right:40px;height:9px;border-top:1px solid %s;"
            "background-image:linear-gradient(90deg,%s 1px,transparent 1px);background-size:16px 5px;"
            "background-repeat:repeat-x}" % (acc, rgba(acc, 0.6)),
            ".hero .chips{left:40px}.hero .chip{font-size:17px;line-height:24px;border-color:%s}" % rgba(acc, 0.7),
            ".wh{background:#FFFFFF}.wh img{object-fit:contain}",
            ".fe .pf{-webkit-mask-image:linear-gradient(90deg,transparent 6%,#000 62%)}",
            ".fe .fu{left:0;right:0;top:0;height:130px;background:linear-gradient(0deg,transparent,%s)}" % rgba(bg, 0.82),
            ".fe .fd{left:0;right:0;bottom:0;height:400px;background:linear-gradient(180deg,transparent,%s 46%%)}" % bg,
        ]
    if parts.get("detail"):
        css += [
            ".dp{width:750px;background:%s}" % bg,
            ".d{width:750px;border-bottom:1px solid %s}" % line,
            ".d .eb{font-size:22px;line-height:28px}",
            ".d .rail{left:19px;top:0;bottom:0;width:1px;background:%s}" % line,
            ".d .rail:before{content:\"\";position:absolute;left:-4px;top:76px;width:9px;height:1px;background:%s}" % acc,
            ".cv .scr{left:0;right:0;top:470px;height:282px;background:linear-gradient(180deg,transparent,%s 70%%,%s)}"
            % (rgba(bg, 0.8), bg),
            ".cv h1{left:40px;right:40px;font-weight:800;line-height:1.16;letter-spacing:%s;text-wrap:balance}" % cjk_ls,
            ".cv .tg{left:40px;right:40px;font-size:30px;line-height:40px;color:%s;font-weight:500}" % rgba(ink, 0.86),
            ".cv .chips{left:40px}.cv .chip{font-size:24px;line-height:34px;padding:4px 16px;border-color:%s}"
            % rgba(acc, 0.7),
            ".cv .br{left:40px;top:40px;font-size:22px;letter-spacing:.14em;color:%s;font-weight:700}" % ink,
            ".nl{left:40px;right:40px;color:%s;line-height:1.5}" % mute,
            ".nl p{padding-left:28px;position:relative;margin-bottom:10px}"
            ".nl p:before{content:\"\";position:absolute;left:2px;top:.7em;width:12px;height:1px;background:%s}" % acc,
        ]
    return "\n".join(css)


def eyebrow(index: str, key: str, lang: str) -> str:
    if lang == "en":  # the English label already is the tag
        return ('<div class="eb" data-t="eyebrow" data-tier="t3"><span>[%s]</span><u></u><span>%s</span></div>'
                % (e(index), e(CARD_TAGS[key])))
    return ('<div class="eb" data-t="eyebrow" data-tier="t3"><span>[%s]</span><u></u><span>%s</span><s>/ %s</s></div>'
            % (e(index), e(label(key, lang)), e(CARD_TAGS[key])))


def title_block(index: str, key: str, headline: str, lang: str, p: dict[str, Any], top: float) -> tuple[str, float]:
    """Eyebrow plus headline. Returns (html, y where the block ends)."""
    width = p["W"] - 2 * p["m"]
    size, lines = headline_fit(headline, width, p["h1"], p["h1s"])
    eb_h = 22 if p["id"] == "m" else 28
    gap = 10 if p["id"] == "m" else 14
    h2_h = int(math.ceil(size * 1.2 * lines))
    html = ('<div class="ttl" style="top:%spx">%s<h2 data-t="headline" data-tier="t1" data-fit="1" '
            'style="font-size:%dpx;margin-top:%dpx;height:%dpx">%s</h2></div>'
            % (px(top), eyebrow(index, key, lang), size, gap, h2_h, e(headline)))
    return html, top + eb_h + gap + h2_h


def ai_chip(x: float, y: float, lang: str) -> str:
    return '<div class="ai" data-t="ai-label" data-tier="t3" style="%s">%s</div>' % (box(x, y), e(label("ai", lang)))


def figure_mode(photo: dict[str, Any], count: int) -> str:
    """below: up to 3 callouts under a large photo; rows: labels above and below a wide photo; columns: left and right."""
    if count <= 3 and photo["w"] >= photo["h"] * 0.9:
        return "below"
    return "rows" if photo["w"] >= photo["h"] * 1.25 else "columns"


def roomy_labels(callouts: list[dict[str, Any]], p: dict[str, Any]) -> dict[str, int]:
    """Larger callout type for the one-row layout; the value size backs off until the longest value fits its slot."""
    span = (p["W"] - 2 * p["m"]) / float(max(1, len(callouts)))
    longest = max([units(c["value"]) for c in callouts if c["value"]] or [1.0])
    top_val, lab, lab_lh = (32, 20, 27) if p["id"] == "m" else (40, 26, 35)
    val = max(p["val"], min(top_val, int((span - 30) / max(longest, 1.0))))
    return {"val": val, "lab": lab, "lab_lh": lab_lh, "lab_h": val + 8 + 2 * lab_lh + 4}


def annotated_photo(data: dict[str, Any], slot: str, p: dict[str, Any], top: float, bottom: float,
                    lang: str, uid: str) -> tuple[str, dict[str, Any]]:
    """Photo with callout labels and crossing-free 1 px leaders.

    Few callouts on a landscape or square photo: one row of larger labels below a larger photo. Otherwise labels go
    above/below wide photos and left/right of the rest.
    """
    photo = data["photos"][slot]
    callouts = data["callouts"]
    W, m = p["W"], p["m"]
    mode = figure_mode(photo, len(callouts))
    if mode == "below":
        p = dict(p, **roomy_labels(callouts, p))
    lab_h = p["lab_h"]
    wide = mode != "columns"
    parts: list[str] = []
    svg: list[str] = []
    if mode == "below":
        region = (m, top, W - 2 * m, bottom - top - lab_h - 44)
        rect = contain(region, photo["w"], photo["h"])
        routes = route_callouts(callouts, rect, lo=m, hi=W - m, near_edge=top, far_edge=bottom - lab_h,
                                horizontal=True, one_side=True)
    elif wide:
        region = (m + 20, top + lab_h + 40, W - 2 * m - 40, bottom - top - 2 * lab_h - 80)
        rect = contain(region, photo["w"], photo["h"])
        routes = route_callouts(callouts, rect, lo=m, hi=W - m, near_edge=top + lab_h, far_edge=bottom - lab_h,
                                horizontal=True)
    else:
        col = 180 if p["id"] == "m" else 170
        region = (m + col + 22, top + 6, W - 2 * m - 2 * col - 44, bottom - top - 12)
        rect = contain(region, photo["w"], photo["h"])
        routes = route_callouts(callouts, rect, lo=top + 10, hi=bottom, near_edge=m + col, far_edge=W - m - col,
                                horizontal=False)
    fx, fy, fw, fh = rect
    parts.append('<div class="pf" style="%s"><img class="ph" data-asset-id="%s" alt=""></div>' % (box(fx, fy, fw, fh), slot))
    svg.append('<rect class="frm" x="%s" y="%s" width="%s" height="%s" fill="none"/>'
               % (px(half(fx)), px(half(fy)), px(round(fw) - 1), px(round(fh) - 1)))
    for n, (c, r) in enumerate(zip(callouts, routes)):
        ax, ay = r["anchor"]
        svg.append('<polyline points="%s"/>' % polyline(r["points"]))
        svg.append('<circle class="halo" cx="%s" cy="%s" r="11"/><circle class="ring" cx="%s" cy="%s" r="5.5"/>'
                   '<circle class="dot" cx="%s" cy="%s" r="2"/>' % (px(ax), px(ay), px(ax), px(ay), px(ax), px(ay)))
        value = ('<b data-t="callout-%d-value" data-tier="t2" style="font-size:%dpx;line-height:%dpx">%s</b>'
                 % (n, p["val"], p["val"] + 8, e(c["value"]))) if c["value"] else ""
        text = ('<span data-t="callout-%d-label" data-tier="t3" style="font-size:%dpx;line-height:%dpx">%s</span>'
                % (n, p["lab"], p["lab_lh"], e(c["label"])))
        if wide:
            y = top if r["side"] == "near" else bottom - lab_h
            cls = "cl up" if r["side"] == "near" else "cl dn"
            parts.append('<div class="%s" data-fit="1" style="%s">%s%s</div>'
                         % (cls, box(r["at"] - 0.5, y, r["span"] - 14, lab_h), value, text))
        else:
            col = 180 if p["id"] == "m" else 170
            if r["side"] == "near":
                parts.append('<div class="cl hz" data-fit="1" style="%s">%s%s</div>'
                             % (box(m, r["at"] - 0.5, col, r["span"] - 12), value, text))
            else:
                parts.append('<div class="cl hz" data-fit="1" style="%s">%s%s</div>'
                             % (box(W - m - col, r["at"] - 0.5, col, r["span"] - 12), value, text))
    if photo["ai"]:
        parts.append(ai_chip(fx + 8, fy + 8, lang))
    overlay = ('<svg class="ov" xmlns="%s" width="%d" height="%d" viewBox="0 0 %d %d">%s</svg>'
               % (SVG_NS, W, int(bottom + 40), W, int(bottom + 40), "".join(svg)))
    return "".join(parts) + overlay, {"photo_rect": [fx, fy, fw, fh], "layout": mode, "leaders": len(routes)}


def spec_table(specs: list[dict[str, str]], p: dict[str, Any], top: float, bottom: float,
               force_single: bool = False) -> tuple[str, float]:
    """Datasheet rows with dotted leaders. Two columns when every value is short, one otherwise."""
    W, m = p["W"], p["m"]
    two = (not force_single) and len(specs) > 5 and all(units(s["v"]) <= 10.5 for s in specs)
    cols = 2 if two else 1
    rows = int(math.ceil(len(specs) / cols))
    row_h = p["row"] if force_single else max(p["row"], min(p["row"] + 12, int((bottom - top) / max(rows, 1))))
    cells = []
    order = specs
    if two:  # fill column by column so reading order runs down the left column first
        order = []
        for r in range(rows):
            for c in range(cols):
                idx = c * rows + r
                if idx < len(specs):
                    order.append(specs[idx])
    for n, s in enumerate(order):
        cells.append('<div class="tr" style="height:%dpx"><span data-t="spec-%d-k" data-tier="t3" style="font-size:%dpx">%s'
                     '</span><b data-t="spec-%d-v" data-tier="t3" style="font-size:%dpx">%s</b></div>'
                     % (row_h, n, p["k"], e(s["k"]), n, p["v"], e(s["v"])))
    html = ('<div class="tb" style="%s;grid-template-columns:repeat(%d,1fr)">%s</div>'
            % (box(m, top, W - 2 * m), cols, "".join(cells)))
    return html, top + rows * row_h


def dimension_figure(data: dict[str, Any], p: dict[str, Any], top: float, bottom: float, lang: str) -> str:
    """Top photo with width and depth dimension lines taken from the brief, plus height and weight chips."""
    dims = data["dims"]
    photo = data["photos"]["top"]
    W, m = p["W"], p["m"]
    fs = p["dim"]
    chip_h = int(fs * 1.4) + 8
    has_chips = bool(dims.get("height") or dims.get("weight"))
    b = dims["bounds"]
    side = units("%s %s" % (dims["depth"], dims["unit"])) * fs + 44
    height = bottom - top
    for _ in range(4):  # shrink the photo until the width line and the chips fit above `bottom`
        region = (m + side, top, W - 2 * m - 2 * side, height)
        fx, fy, fw, fh = contain(region, photo["w"], photo["h"])
        product = (fx + b[0] * fw, fy + b[1] * fh, (b[2] - b[0]) * fw, (b[3] - b[1]) * fh)
        lines = dimension_lines(product, gap=20 if p["id"] == "m" else 24)
        used = max(fy + fh, lines["width"]["y"] + fs * 0.7) + (12 + chip_h if has_chips else 0)
        if used <= bottom + 0.5:
            break
        height -= used - bottom
    wl, dl = lines["width"], lines["depth"]
    unit = dims["unit"]
    w_text = "%s %s" % (dims["width"], unit)
    d_text = "%s %s" % (dims["depth"], unit)
    w_px = units(w_text) * fs + 20
    d_px = units(d_text) * fs + 12
    svg = [
        '<line x1="%s" y1="%s" x2="%s" y2="%s"/>' % (px(wl["x1"]), px(wl["y"]), px(wl["x2"]), px(wl["y"])),
        '<line x1="%s" y1="%s" x2="%s" y2="%s"/>' % (px(wl["x1"]), px(wl["y"] - 6), px(wl["x1"]), px(wl["y"] + 6)),
        '<line x1="%s" y1="%s" x2="%s" y2="%s"/>' % (px(wl["x2"]), px(wl["y"] - 6), px(wl["x2"]), px(wl["y"] + 6)),
        '<rect class="bk" x="%s" y="%s" width="%s" height="%s"/>'
        % (px(wl["mid"] - w_px / 2), px(wl["y"] - fs * 0.7), px(w_px), px(fs * 1.4)),
        '<line x1="%s" y1="%s" x2="%s" y2="%s"/>' % (px(dl["x"]), px(dl["y1"]), px(dl["x"]), px(dl["y2"])),
        '<line x1="%s" y1="%s" x2="%s" y2="%s"/>' % (px(dl["x"] - 6), px(dl["y1"]), px(dl["x"] + 6), px(dl["y1"])),
        '<line x1="%s" y1="%s" x2="%s" y2="%s"/>' % (px(dl["x"] - 6), px(dl["y2"]), px(dl["x"] + 6), px(dl["y2"])),
    ]
    parts = [
        '<div class="pf pb" style="%s"><img class="ph" data-asset-id="top" alt=""></div>' % box(fx, fy, fw, fh),
        '<svg class="ov" xmlns="%s" width="%d" height="%d" viewBox="0 0 %d %d">%s</svg>'
        % (SVG_NS, W, int(bottom + 10), W, int(bottom + 10), "".join(svg)),
        '<div class="dv" data-t="dim-width" data-tier="t3" style="%s;font-size:%dpx;line-height:%dpx">%s</div>'
        % (box(wl["mid"] - w_px / 2, wl["y"] - fs * 0.7, w_px), fs, int(fs * 1.4), e(w_text)),
        '<div class="dv" data-t="dim-depth" data-tier="t3" style="%s;font-size:%dpx;line-height:%dpx;text-align:left">%s</div>'
        % (box(dl["x"] + 12, dl["mid"] - fs * 0.7, d_px), fs, int(fs * 1.4), e(d_text)),
    ]
    chips = []
    if dims.get("height"):
        chips.append('<span class="chip" data-t="dim-height" data-tier="t3"><em>%s</em>%s %s</span>'
                     % (e(label("height", lang)), e(dims["height"]), e(unit)))
    if dims.get("weight"):
        chips.append('<span class="chip" data-t="dim-weight" data-tier="t3"><em>%s</em>%s</span>'
                     % (e(label("weight", lang)), e(dims["weight"])))
    if chips:
        parts.append('<div class="chips" style="%s;justify-content:center;font-size:%dpx;line-height:%dpx">%s</div>'
                     % (box(fx, max(fy + fh, wl["y"] + fs * 0.7) + 12, fw), max(p["tiers"]["t3"], fs - 4), int(fs * 1.4),
                        "".join(chips)))
    if photo["ai"]:
        parts.append(ai_chip(fx + 8, fy + 8, lang))
    return "".join(parts)


def package_list(items: list[dict[str, str]], p: dict[str, Any], top: float, cols: int) -> tuple[str, float]:
    W, m = p["W"], p["m"]
    rows = int(math.ceil(len(items) / cols))
    cells = []
    for n, it in enumerate(items):
        cells.append('<div class="pr" style="height:%dpx;font-size:%dpx"><i data-t="pack-%d-index" data-tier="t3" '
                     'style="font-size:%dpx">%02d</i><span data-t="pack-%d-name" data-tier="t3">%s</span>'
                     '<b data-t="pack-%d-qty" data-tier="t3">\u00d7%s</b></div>'
                     % (p["pk_row"], p["pk"], n, max(16, p["pk"] - 4), n + 1, n, e(it["name"]), n, e(it["qty"])))
    html = ('<div class="pk" style="%s;grid-template-columns:repeat(%d,1fr)">%s</div>'
            % (box(m, top, W - 2 * m), cols, "".join(cells)))
    return html, top + rows * p["pk_row"]


ICONS = {
    "warranty": '<path d="M14 3 L24 7 V14 C24 20 19.5 24 14 26 C8.5 24 4 20 4 14 V7 Z"/><path d="M9.5 14 L13 17.5 L19 11"/>',
    "return": '<path d="M9 5 L4 10 L9 15"/><path d="M4 10 H17 C21.4 10 24 13 24 16.5 C24 20 21.4 23 17 23 H8"/>',
    "shipping": '<path d="M3 7 H17 V20 H3 Z"/><path d="M17 11 H22 L25 15 V20 H17"/><circle cx="8" cy="21.5" r="2.5"/>'
                '<circle cx="20.5" cy="21.5" r="2.5"/>',
    "support": '<path d="M5 16 V13 C5 8 9 4.5 14 4.5 C19 4.5 23 8 23 13 V16"/><path d="M3.5 15 H7 V21 H3.5 Z"/>'
               '<path d="M21 15 H24.5 V21 H21 Z"/><path d="M23 21 C23 23.5 20 24.5 16 24.5"/>',
    "check": '<path d="M4 4 H24 V24 H4 Z"/><path d="M9 14 L13 18 L20 10"/>',
}


def service_tiles(items: list[dict[str, str]], p: dict[str, Any], top: float) -> tuple[str, float]:
    W, m = p["W"], p["m"]
    if not items:
        return "", top
    size = 28 if p["id"] == "m" else 34
    cells = []
    for n, it in enumerate(items):
        note = ('<span data-t="service-%d-note" data-tier="t3" style="font-size:%dpx;line-height:%dpx">%s</span>'
                % (n, p["sv_note"], int(p["sv_note"] * 1.35), e(it["note"]))) if it["note"] else ""
        cells.append('<div class="st"><svg xmlns="%s" width="%d" height="%d" viewBox="0 0 28 28">%s</svg><div>'
                     '<b data-t="service-%d-title" data-tier="t3" style="font-size:%dpx;line-height:%dpx">%s</b>%s</div></div>'
                     % (SVG_NS, size, size, ICONS[it["kind"]], n, p["sv"], int(p["sv"] * 1.3), e(it["title"]), note))
    cols = len(items) if p["id"] == "m" else 1
    row_h = int(p["sv"] * 1.3) + (2 if p["id"] == "m" else 1) * int(p["sv_note"] * 1.35) + 10
    rows = int(math.ceil(len(items) / cols))
    html = ('<div class="sv" style="%s;grid-template-columns:repeat(%d,1fr);row-gap:%dpx;grid-auto-rows:%dpx">%s</div>'
            % (box(m, top, W - 2 * m), cols, 14, row_h, "".join(cells)))
    return html, top + rows * row_h + (rows - 1) * 14


def offer_panel(offer: dict[str, Any], p: dict[str, Any], top: float, height: float, lang: str) -> str:
    W, m = p["W"], p["m"]
    width = W - 2 * m
    main = p["id"] == "m"
    digits = len(offer["final"])
    big = int(min(88 if main else 104, (300 if main else 330) / (0.6 * digits)))
    sym = int(big * 0.5)
    small = 20 if main else 24
    tiny = 16 if main else 22
    tag = label("final" if offer["list"] else "price", lang)
    parts = [
        '<div class="tag" data-t="offer-tag" data-tier="t3" style="left:24px;top:22px;font-size:%dpx;line-height:%dpx">%s</div>'
        % (max(17, small - 2), small + 6, e(tag)),
        '<div class="pr1" data-t="offer-final" data-tier="t1" style="left:22px;%s;font-size:%dpx"><i style="font-size:%dpx">'
        '%s</i>%s</div>' % ("bottom:20px" if main else "top:76px", big, sym, e(offer["symbol"]), e(offer["final"])),
    ]
    right = 400 if main else 0
    if offer["list"]:
        if main:
            y = 26
            parts.append('<div class="ls" data-t="offer-list" data-tier="t3" style="left:%dpx;top:%dpx;font-size:%dpx;line-height:%dpx">'
                         '%s<s>%s%s</s></div>' % (right, y, small, small + 8, e(label("list", lang)), e(offer["symbol"]), e(offer["list"])))
            parts.append('<div class="fm" data-t="offer-formula" data-tier="t3" style="left:%dpx;top:%dpx;font-size:%dpx;line-height:%dpx">'
                         '%s</div>' % (right, y + 38, small, small + 8, e(offer["formula"])))
            if offer["valid"]:
                parts.append('<div class="vd" data-t="offer-valid" data-tier="t3" style="left:%dpx;top:%dpx;font-size:%dpx;'
                             'line-height:%dpx">%s %s</div>' % (right, y + 78, tiny, tiny + 6, e(label("valid", lang)), e(offer["valid"])))
        else:
            parts.append('<div class="ls" data-t="offer-list" data-tier="t3" style="right:24px;top:22px;font-size:%dpx;line-height:%dpx">'
                         '%s<s>%s%s</s></div>' % (small, small + 8, e(label("list", lang)), e(offer["symbol"]), e(offer["list"])))
            parts.append('<div class="fm" data-t="offer-formula" data-tier="t3" style="left:24px;bottom:%dpx;font-size:%dpx;'
                         'line-height:%dpx">%s</div>' % (62 if offer["valid"] else 26, small, small + 8, e(offer["formula"])))
            if offer["valid"]:
                parts.append('<div class="vd" data-t="offer-valid" data-tier="t3" style="left:24px;bottom:24px;font-size:%dpx;'
                             'line-height:%dpx">%s %s</div>' % (tiny, tiny + 6, e(label("valid", lang)), e(offer["valid"])))
    return '<div class="of" style="%s">%s</div>' % (box(m, top, width, height), "".join(parts))


def metric_strip(metrics: list[dict[str, str]], p: dict[str, Any], top: float) -> str:
    if not metrics:
        return ""
    W, m = p["W"], p["m"]
    main = p["id"] == "m"
    big, unit, lab = (40, 20, 17) if main else (46, 24, 22)
    cells = []
    for n, mt in enumerate(metrics):
        u = '<i style="font-size:%dpx">%s</i>' % (unit, e(mt["unit"])) if mt["unit"] else ""
        cells.append('<div class="mc"><b data-t="metric-%d-value" data-tier="t2" style="font-size:%dpx">%s%s</b>'
                     '<span data-t="metric-%d-label" data-tier="t3" style="font-size:%dpx;line-height:%dpx">%s</span></div>'
                     % (n, big, e(mt["value"]), u, n, lab, lab + 6, e(mt["label"])))
    return ('<div class="mt" style="%s;grid-template-columns:repeat(%d,1fr)">%s</div>'
            % (box(m, top, W - 2 * m), len(metrics), "".join(cells)))


def source_note(data: dict[str, Any], lang: str) -> str:
    if not data["sources"]:
        return ""
    return "%s: %s" % (label("source", lang), "; ".join(s["source"] for s in data["sources"]))
