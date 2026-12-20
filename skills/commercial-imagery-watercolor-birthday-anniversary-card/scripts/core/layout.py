"""Sheet layouts: where the painting sits, where the handwriting goes, and the print sheet with crop marks."""

from __future__ import annotations

import html
import math

from . import motifs
from . import paint as P
from .tokens import FONT_STACKS, MARK_MARGIN_MM, MIN_PRINT_PT, UNITS_PER_MM, mix

MM_PX = 96.0 / 25.4
UNIT_PX = MM_PX / UNITS_PER_MM


def _e(text: str) -> str:
    return html.escape(text, quote=True)


def _seed_number(seed_text: str) -> int:
    return P.Rng(seed_text).whole(1, 800)


# ------------------------------------------------------------------ geometry per surface

def print_plan(geo: dict) -> dict:
    w, h, bleed, safe = geo["width"], geo["height"], geo["bleed"], geo["safe"]
    trim_w, trim_h = w - 2 * bleed, h - 2 * bleed
    k = trim_h / 1000.0
    return {
        "id": "print-front", "width": w, "height": h, "k": k,
        "safe": (safe, safe, safe, safe),
        "art": (bleed + 16 * k, bleed + 46 * k, trim_w * 0.5, trim_h - 92 * k),
        "text": (bleed + trim_w * 0.54, safe + 20 * k, trim_w * 0.46 - (safe - bleed) - 30 * k, h - 2 * safe - 40 * k),
        "accents": ((w - bleed + 6, bleed - 6, 2.42, 240 * k),),
        "sizes": {"flourish": 44, "salute": 40, "greet_en": 92, "name": 124, "greet_cjk": 62, "message": 30,
                  "signoff": 44, "signoff_cjk": 30, "dateline": 24, "number": 150, "unit": 34},
        "min": int(math.ceil(MIN_PRINT_PT / 72.0 * 25.4 * UNITS_PER_MM)),
        "message_lines": 4,
        "scale": k,
    }


def square_plan() -> dict:
    return {
        "id": "ecard-1x1", "width": 1080, "height": 1080, "k": 1.0,
        "safe": (56, 56, 56, 56),
        "art": (170, 30, 740, 520),
        "text": (96, 556, 888, 466),
        "accents": (),
        "sizes": {"flourish": 42, "salute": 38, "greet_en": 84, "name": 108, "greet_cjk": 62, "message": 29,
                  "signoff": 40, "signoff_cjk": 28, "dateline": 22, "number": 132, "unit": 30},
        "min": 20, "message_lines": 3, "scale": 1.0,
    }


def story_plan() -> dict:
    return {
        "id": "ecard-9x16", "width": 1080, "height": 1920, "k": 1.0,
        "safe": (250, 70, 290, 70),
        "art": (110, 250, 860, 740),
        "text": (110, 1004, 860, 616),
        "accents": ((1086, 96, 2.5, 330), (-6, 1830, -0.72, 330)),
        "sizes": {"flourish": 52, "salute": 46, "greet_en": 104, "name": 138, "greet_cjk": 76, "message": 36,
                  "signoff": 50, "signoff_cjk": 34, "dateline": 26, "number": 170, "unit": 38},
        "min": 24, "message_lines": 5, "scale": 1.0,
    }


# ------------------------------------------------------------------ painting

def art_svg(plan: dict, pal: dict, motif: str, seed_text: str, photo: bool, heart: bool) -> tuple:
    scene = motifs.paint_scene(seed_text + "|" + plan["id"], pal, motif, plan["art"], plan["accents"],
                               photo=photo, heart=heart)
    seed = _seed_number(seed_text)
    w, h = plan["width"], plan["height"]
    svg = (
        '<svg class="art" xmlns="%s" viewBox="0 0 %d %d" preserveAspectRatio="none" aria-hidden="true">'
        "<defs>%s%s%s%s</defs>"
        '<rect width="%d" height="%d" fill="%s"/>%s'
        '<rect class="tooth" width="%d" height="%d" filter="url(#tooth)"/></svg>'
    ) % (P.SVG_NS, w, h, P.filter_defs(seed), P.mask_filter(seed), P.paper_defs(seed), scene["defs"],
         w, h, pal["paper"], scene["layers"], w, h)
    return svg, scene["info"]


def back_art_svg(geo: dict, pal: dict, seed_text: str) -> str:
    w, h, bleed = geo["width"], geo["height"], geo["bleed"]
    k = (h - 2 * bleed) / 1000.0
    cv = motifs.Canvas(seed_text + "|back", pal)
    motifs.wash(cv, bleed + 170 * k, h - bleed - 130 * k, 300 * k, 210 * k, pal["wash"], 0.5)
    motifs.corner(cv, bleed - 6, h - bleed + 6, -0.8, 330 * k)
    motifs.splatter(cv, bleed + 240 * k, h - bleed - 190 * k, 260 * k, 170 * k, (pal["bloom"][1], pal["heart"]), 8)
    seed = _seed_number(seed_text)
    return (
        '<svg class="art" xmlns="%s" viewBox="0 0 %d %d" preserveAspectRatio="none" aria-hidden="true">'
        "<defs>%s%s%s</defs>"
        '<rect width="%d" height="%d" fill="%s"/>%s'
        '<rect class="tooth" width="%d" height="%d" filter="url(#tooth)"/></svg>'
    ) % (P.SVG_NS, w, h, P.filter_defs(seed, ("m", "s", "x", "l")), P.paper_defs(seed), "".join(cv.defs),
         w, h, pal["paper"], "".join(cv.layers), w, h)


# ------------------------------------------------------------------ handwriting layer

def _divider(pal: dict, size: float) -> str:
    """Three ink dabs between headline and message (plain vector, stays crisp in print)."""
    w, h = size * 2.4, size * 0.34
    c = pal["accent"]
    return ('<svg class="dv" xmlns="%s" viewBox="0 0 120 17" width="%d" height="%d" aria-hidden="true">'
            '<path d="M8 9q20 -6 38 -1q-18 4 -38 1z" fill="%s" opacity=".55"/>'
            '<circle cx="60" cy="8.5" r="3.4" fill="%s" opacity=".8"/>'
            '<path d="M112 9q-20 -6 -38 -1q18 4 38 1z" fill="%s" opacity=".55"/></svg>') % (
        P.SVG_NS, round(w), round(h), c, c, c)


def text_layer(plan: dict, copy: dict, pal: dict, lang: str, info: dict, motif: str) -> str:
    s = plan["sizes"]
    k = plan["scale"]
    x, y, w, h = plan["text"]
    low = plan["min"]
    cjk = lang != "en"
    # The block carries the base size (1em = 100 design units); rows are sized in em so the local
    # fit step can first shrink the whole block to its box, then fit each row, never below the floor.
    out = ['<div class="tx" data-fit data-min="%d" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;font-size:%dpx">' % (
        round(62 * k), round(x), round(y), round(w), round(h), round(100 * k))]

    def row(cls, tid, text, size, lines=1, floor=None):
        floor = floor or max(low, int(size * k * 0.5))
        group = ' data-group="head"' if tid in ("greet", "name", "salute", "flourish") else ""
        out.append('<div class="r %s sk-text" data-t="%s"%s data-fit data-lines="%d" data-min="%d" '
                   'style="font-size:max(%sem,%dpx)">%s</div>' % (
                       cls, tid, group, lines, floor, _m(size / 100.0), max(low, floor), _e(text)))

    if copy["flourish"]:
        row("fl", "flourish", copy["flourish"], s["flourish"])
    for item in copy["rows"]:
        if item["role"] == "name":
            row("nm", "name", item["text"], s["name"], 1, max(low, int(s["name"] * k * 0.34)))
        elif item["role"] == "salute":
            row("sa", "salute", item["text"], s["salute"])
        else:
            size = s["greet_cjk"] if cjk else s["greet_en"]
            row("gr sk-title", "greet", item["text"], size, 1 if not cjk else 2)
    out.append(_divider(pal, 48 * k))
    row("ms", "message", copy["message"], s["message"], plan["message_lines"], low)
    if copy["signoff"]:
        row("so", "signoff", copy["signoff"], s["signoff_cjk"] if cjk else s["signoff"], 1, low)
    if copy["dateline"]:
        row("dl", "dateline", copy["dateline"], s["dateline"], 1, low)
    out.append("</div>")

    if motif == "wreath" and copy["number"] and not info.get("photo"):
        fx, fy = info["focus"]
        box = info["inner"] * 2
        unit = ('<div class="un">%s</div>' % _e(copy["unit"])) if copy["unit"] else ""
        out.append('<div class="nb" data-t="number" data-group="art" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;'
                   'font-size:%dpx"><div class="nn">%s</div>%s</div>' % (
                       round(fx - box / 2), round(fy - box / 2), round(box), round(box),
                       round(info["inner"] * (0.95 if len(copy["number"]) < 3 else 0.72)), _e(copy["number"]),
                       unit))
    return "".join(out)


def back_layer(geo: dict, copy: dict, pal: dict, lang: str, style: str) -> str:
    w, h, safe = geo["width"], geo["height"], geo["safe"]
    k = (h - 2 * geo["bleed"]) / 1000.0
    low = int(math.ceil(MIN_PRINT_PT / 72.0 * 25.4 * UNITS_PER_MM))
    out = []
    left, top = safe + 40 * k, safe + 40 * k
    inner_w = w - 2 * safe - 80 * k
    note_w = inner_w if style == "note" else inner_w * 0.5 - 40 * k
    note_h = h - 2 * safe - 80 * k - 190 * k
    if copy["back_message"]:
        out.append('<div class="bn" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx">'
                   '<div class="bm sk-text" data-t="back-message" data-fit data-lines="%d" data-min="%d" '
                   'style="font-size:%dpx">%s</div>' % (
                       round(left), round(top), round(note_w), round(note_h),
                       8 if style == "note" else 12, low, round(34 * k), _e(copy["back_message"])))
        if copy["signoff"]:
            out.append('<div class="bs sk-text" data-t="back-signoff" data-fit data-lines="1" data-min="%d" '
                       'style="font-size:%dpx">%s</div>' % (
                           low, round((30 if lang != "en" else 44) * k), _e(copy["signoff"])))
        out.append("</div>")
    else:
        count = 6
        gap = note_h / (count + 0.4)
        for i in range(count):
            out.append('<div class="ln" style="left:%dpx;top:%dpx;width:%dpx"></div>' % (
                round(left), round(top + gap * (i + 1)), round(note_w)))
    if style == "postcard":
        mid = left + inner_w * 0.5
        out.append('<div class="vd" style="left:%dpx;top:%dpx;height:%dpx"></div>' % (
            round(mid), round(top), round(h - 2 * safe - 80 * k)))
        sw, sh = 200 * k, 240 * k
        out.append('<div class="st" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx"></div>' % (
            round(left + inner_w - sw), round(top), round(sw), round(sh)))
        for i in range(4):
            out.append('<div class="ln" style="left:%dpx;top:%dpx;width:%dpx"></div>' % (
                round(mid + 50 * k), round(top + sh + 130 * k + i * 96 * k), round(inner_w * 0.5 - 50 * k)))
    flourish = copy["flourish"] or ""
    if flourish:
        out.append('<div class="bf sk-text" data-t="back-flourish" style="right:%dpx;bottom:%dpx;font-size:%dpx">%s</div>' % (
            round(safe + 40 * k), round(safe + 30 * k), round(40 * k), _e(flourish)))
    return "".join(out)


def card_html(plan: dict, art: str, layer: str, lang: str) -> str:
    t, r, b, l = plan["safe"]
    return ('<div class="card" lang="%s" data-card="%s" data-canvas data-safe="%d %d %d %d" '
            'style="width:%dpx;height:%dpx">%s%s</div>') % (
        lang, plan["id"], t, r, b, l, plan["width"], plan["height"], art, layer)


def common_css(pal: dict, lang: str) -> str:
    f = FONT_STACKS[lang]
    cjk = lang != "en"
    soft = mix(pal["ink_soft"], pal["paper"], 0.45)
    rules = [
        "html,body{margin:0;padding:0;background:%s}" % pal["paper"],
        ".card{position:relative;overflow:hidden;background:%s;color:%s}" % (pal["paper"], pal["ink"]),
        ".art{position:absolute;left:0;top:0;width:100%;height:100%;display:block}",
        ".wc,.tooth{mix-blend-mode:multiply}.tooth{opacity:.25}",
        ".noart .art,.textonly .art{visibility:hidden}.artonly .tx,.artonly .nb,.artonly .bk{visibility:hidden}",
        ".tx{position:absolute;display:flex;flex-direction:column;justify-content:safe center;align-items:center;text-align:center}",
        ".r{width:100%;margin:0;flex:none;overflow-x:clip}",
        ".fl{font-family:%s;font-weight:500;color:%s;line-height:1.3;white-space:nowrap;margin-bottom:.2em}" % (f["script"], pal["accent"]),
        ".sa{font-family:%s;font-weight:500;line-height:1.5;white-space:nowrap;color:%s;letter-spacing:.06em;margin-bottom:.1em}" % (f["main"], pal["ink_soft"]),
        ".dv{display:block;margin:.1em auto .11em;flex:none}",
        ".so{font-family:%s;color:%s;white-space:nowrap;margin-top:.4em;line-height:%s}" % (f["hand"] if cjk else f["script"], pal["accent"], "1.6" if cjk else "1.3"),
        ".dl{font-family:%s;color:%s;white-space:nowrap;margin-top:.6em;letter-spacing:.08em;line-height:1.65;font-variant-numeric:tabular-nums}" % (f["hand"], pal["ink_soft"]),
        ".nb{position:absolute;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center}",
        ".nn{font-family:%s;font-weight:700;line-height:1.3;margin:-.18em 0 -.2em;color:%s}" % (f["script"], pal["accent"]),
        ".un{font-family:%s;font-size:.24em;line-height:1.65;color:%s;letter-spacing:.12em}" % (f["hand"], pal["ink_soft"]),
        ".bk{position:absolute;left:0;top:0;width:100%;height:100%}",
        ".bf{position:absolute}.bn{position:absolute;display:flex;flex-direction:column}",
        ".bm{font-family:%s;line-height:%s;text-align:left;color:%s}" % (f["hand"], "1.8" if cjk else "1.6", pal["ink"]),
        ".bs{font-family:%s;color:%s;white-space:nowrap;text-align:right;line-height:1.65;margin-top:.5em}" % (f["hand"] if cjk else f["script"], pal["accent"]),
        ".bf{font-family:%s;color:%s;opacity:.75;white-space:nowrap;line-height:1.3}" % (f["script"], pal["accent"]),
        ".ln{position:absolute;height:0;border-bottom:1.6px solid %s}" % soft,
        ".vd{position:absolute;width:0;border-left:1.6px solid %s}" % soft,
        ".st{position:absolute;border:1.8px dashed %s;border-radius:6px;box-sizing:border-box}" % soft,
    ]
    if cjk:
        weight = {"zh": 600, "ja": 700, "ko": 700}[lang]
        rules += [
            ".gr{font-family:%s;font-weight:%d;line-height:1.5;letter-spacing:.04em;color:%s}" % (f["main"], weight, pal["ink"]),
            ".ms{font-family:%s;font-weight:400;line-height:1.8;color:%s;text-wrap:balance}" % (f["hand"], pal["ink"]),
        ]
    else:
        rules += [
            ".gr{font-family:%s;font-weight:700;line-height:1.3;white-space:nowrap;color:%s}" % (f["script"], pal["ink"]),
            ".nm{font-family:%s;font-weight:700;line-height:1.3;white-space:nowrap;color:%s;margin-top:-.3em}" % (f["script"], pal["accent"]),
            ".ms{font-family:%s;font-weight:300;line-height:1.62;color:%s;text-wrap:balance}" % (f["hand"], pal["ink"]),
        ]
    return "\n".join(rules)


# ------------------------------------------------------------------ print sheet with crop marks

def sheet_html(geo: dict, pages, lang: str, slug: str) -> tuple:
    """Imposition for the PDF: bleed-size art image, live text, crop marks and a slug line."""
    trim_w, trim_h = geo["trim_mm"]
    bleed = geo["bleed_mm"]
    margin = MARK_MARGIN_MM
    sheet_w, sheet_h = geo["sheet_mm"]
    u = UNITS_PER_MM
    marks = []
    x0, y0 = margin * u, margin * u
    x1, y1 = (margin + trim_w) * u, (margin + trim_h) * u
    gap, length = (bleed + 0.5) * u, 5 * u
    for x in (x0, x1):
        marks.append("M%s %sV%s" % (_n(x), _n(y0 - gap - length), _n(y0 - gap)))
        marks.append("M%s %sV%s" % (_n(x), _n(y1 + gap), _n(y1 + gap + length)))
    for y in (y0, y1):
        marks.append("M%s %sH%s" % (_n(x0 - gap - length), _n(y), _n(x0 - gap)))
        marks.append("M%s %sH%s" % (_n(x1 + gap), _n(y), _n(x1 + gap + length)))
    mark_svg = ('<svg class="mk" xmlns="%s" viewBox="0 0 %s %s" aria-hidden="true">'
                '<path d="%s" fill="none" stroke="#000" stroke-width="2.5"/></svg>') % (
        P.SVG_NS, _n(sheet_w * u), _n(sheet_h * u), "".join(marks))
    off = margin - bleed
    out = []
    for page in pages:
        out.append(
            '<section class="sheet">'
            '<div class="bb" style="left:%smm;top:%smm;width:%smm;height:%smm">'
            '<img class="pim" data-asset-id="%s" alt="">'
            '<div class="zm" lang="%s" style="width:%dpx;height:%dpx">%s</div></div>%s'
            '<div class="sg">%s</div></section>' % (
                _m(off), _m(off), _m(trim_w + 2 * bleed), _m(trim_h + 2 * bleed), page["asset"], lang,
                geo["width"], geo["height"], page["layer"], mark_svg, _e(slug + "  |  " + page["label"])))
    css = "\n".join([
        "@page{size:%smm %smm;margin:0}" % (_m(sheet_w), _m(sheet_h)),
        "html,body{background:#fff}",
        ".sheet{position:relative;width:%smm;height:%smm;overflow:hidden;background:#fff;break-after:page;page-break-after:always;break-inside:avoid}" % (_m(sheet_w), _m(sheet_h)),
        ".sheet:last-child{break-after:auto;page-break-after:auto}",
        ".bb{position:absolute;overflow:hidden}",
        ".pim{position:absolute;left:0;top:0;width:100%;height:100%;display:block}",
        ".zm{position:absolute;left:0;top:0;zoom:%.6f}" % UNIT_PX,
        ".mk{position:absolute;left:0;top:0;width:100%;height:100%}",
        ".sg{position:absolute;left:%smm;bottom:1.6mm;font:5.5pt/1 %s;color:#555;letter-spacing:.04em;white-space:nowrap}" % (
            _m(margin + 8), FONT_STACKS["en"]["hand"]),
    ])
    return "".join(out), css


def _n(value: float) -> str:
    text = ("%.1f" % value).rstrip("0").rstrip(".")
    return text


def _m(value: float) -> str:
    return ("%.2f" % value).rstrip("0").rstrip(".")
