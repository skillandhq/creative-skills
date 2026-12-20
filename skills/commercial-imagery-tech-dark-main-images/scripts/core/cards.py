"""The five 1:1 main images on an 800 px logical canvas."""

from __future__ import annotations

import math
from typing import Any

from .blocks import (MAIN, annotated_photo, ai_chip, box, dimension_figure, e, eyebrow, headline_fit, metric_strip,
                     offer_panel, package_list, service_tiles, source_note, spec_table, text_lines, title_block)
from .guards import units
from .tokens import BASE, PHONE_W, TIER_MIN, label

P = MAIN
BACKDROP = '<div class="bgd"></div><div class="glw"></div>'
CORNERS = '<i class="ck a"></i><i class="ck b"></i><i class="ck c"></i><i class="ck d"></i>'


def _mark(data: dict[str, Any]) -> str:
    return data["brand"]["mark"] or data["brand"]["name"]


def _bar(data: dict[str, Any], index: int) -> str:
    return ('<div class="bar"><b data-t="bar-brand" data-tier="t3">%s</b><span class="ix" data-t="bar-index" '
            'data-tier="t3">%02d<i>/05</i></span></div>' % (e(_mark(data)), index))


def _foot(data: dict[str, Any], lang: str, left: str = "") -> str:
    text = left or " \u00b7 ".join(x for x in (data["product"]["model"], data["product"]["category"]) if x)
    demo = ('<span class="dm" data-t="foot-demo" data-tier="t3">%s</span>' % e(label("demo", lang))) if data["demo"] else "<span></span>"
    return '<div class="ft"><span data-t="foot-left" data-tier="t3">%s</span>%s</div>' % (e(text), demo)


def _card(cid: str, filename: str, cls: str, inner: str, extra: dict[str, Any]) -> dict[str, Any]:
    html = ('<section class="td m %s" data-card="%s" data-w="%d" data-h="%d" data-min1="%d" data-min2="%d" data-min3="%d">%s</section>'
            % (cls, cid, BASE, BASE, TIER_MIN["t1"], TIER_MIN["t2"], TIER_MIN["t3"], inner))
    return {"id": cid, "filename": filename, "width": BASE, "height": BASE, "kind": "main", "body_html": html, **extra}


def _legibility(sizes: dict[str, int]) -> dict[str, Any]:
    """Effective on-phone size of the smallest text per tier: 2-column grid thumbnail and full-width carousel."""
    grid = (PHONE_W - 24 - 8) / 2.0
    out: dict[str, Any] = {}
    for tier, size in sizes.items():
        out[tier] = {"logical_px": size, "carousel_px": round(size * PHONE_W / BASE, 1),
                     "grid_px": round(size * grid / BASE, 1)}
    return out


def hero(data: dict[str, Any], lang: str) -> dict[str, Any]:
    market = data["market"]
    if market in ("amazon", "coupang"):
        inner = '<img class="ph" data-asset-id="hero" alt="" style="left:60px;top:60px;width:680px;height:680px">'
        return _card("main-01", "main-01-hero.png", "wh", inner,
                     {"role": "hero", "text_area_ratio": 0.0, "legibility": {}, "policy": "white-background-no-text"})
    if market == "rakuten":
        inner = '<img class="ph" data-asset-id="hero" alt="" style="left:0;top:0">'
        return _card("main-01", "main-01-hero.png", "", inner,
                     {"role": "hero", "text_area_ratio": 0.0, "legibility": {}, "policy": "photo-only-no-frame"})
    name = data["product"]["name"]
    size, lines = headline_fit(name, 720, 52 if units(name) * 52 <= 720 else 44, 40)
    name_h = int(math.ceil(size * 1.16 * lines))
    y = 742 - 28                       # footer line
    parts = ['<img class="ph" data-asset-id="hero" alt="" style="left:0;top:0">',
             '<div class="scr2"></div><div class="scr"></div>', CORNERS, _bar(data, 1)]
    text_area = 0.0
    if data["badges"]:
        y -= 34
        chips = "".join('<span class="chip" data-t="badge-%d" data-tier="t3">%s</span>' % (n, e(b))
                        for n, b in enumerate(data["badges"]))
        parts.append('<div class="chips" style="top:%dpx">%s</div>' % (y, chips))
        text_area += sum(units(b) * 17 + 36 for b in data["badges"]) * 32
        y -= 16
    if data["product"]["tagline"]:
        y -= 32
        parts.append('<div class="tg" data-t="tagline" data-tier="t2" style="top:%dpx">%s</div>' % (y, e(data["product"]["tagline"])))
        text_area += units(data["product"]["tagline"]) * 24 * 32
        y -= 8
    y -= name_h
    parts.append('<h1 data-t="name" data-tier="t1" data-fit="1" style="top:%dpx;font-size:%dpx;height:%dpx">%s</h1>'
                 % (y, size, name_h, e(name)))
    text_area += min(720.0, units(name) * size) * name_h
    parts.append('<div class="rl" style="top:%dpx"></div>' % (y - 26))
    parts.append(_foot(data, lang))
    ratio = round(text_area / float(BASE * BASE), 3)
    sizes = {"t1": size}
    if data["product"]["tagline"]:
        sizes["t2"] = 24
    return _card("main-01", "main-01-hero.png", "hero", "".join(parts),
                 {"role": "hero", "text_area_ratio": ratio, "legibility": _legibility(sizes), "policy": "real-photo-first"})


def structure(data: dict[str, Any], lang: str) -> dict[str, Any]:
    slot = "top" if data["photos"]["top"]["present"] else "hero"
    headline = data["titles"]["structure"] or label("structure", lang)
    title, end = title_block("02", "structure", headline, lang, P, 72)
    figure, info = annotated_photo(data, slot, P, end + 18, 724, lang, "m2")
    inner = BACKDROP + CORNERS + _bar(data, 2) + title + figure + _foot(data, lang)
    return _card("main-02", "main-02-structure.png", "", inner,
                 {"role": "structure", "legibility": _legibility({"t1": headline_fit(headline, 720, 46, 40)[0], "t2": 24, "t3": 16}),
                  "figure": info})


def feature(data: dict[str, Any], lang: str) -> dict[str, Any]:
    f = data["feature"]
    slot = next(s for s in ("detail", "top", "hero") if data["photos"][s]["present"])
    parts = ['<div class="pf" style="left:300px;top:0;width:500px;height:800px"><img class="ph" data-asset-id="%s" alt=""></div>' % slot,
             '<div class="fd"></div><div class="fu"></div>', '<div class="bgd" style="-webkit-mask-image:linear-gradient(90deg,#000 0,transparent 60%)"></div>',
             CORNERS, _bar(data, 3)]
    parts.append('<div class="ttl" style="top:72px">%s</div>' % eyebrow("03", "feature", lang))
    fig_size = int(min(200, 430 / max(units(f["figure"]), 0.6)))
    unit = '<i data-t="figure-unit" data-tier="t2" style="font-size:%dpx">%s</i>' % (max(28, int(fig_size * 0.24)), e(f["unit"])) if f["unit"] else ""
    y = 112
    parts.append('<div class="fg" data-t="figure" data-tier="t1" style="left:36px;top:%dpx;font-size:%dpx">%s%s</div>'
                 % (y, fig_size, e(f["figure"]), unit))
    y += int(fig_size * 0.92) + 22
    size, lines = headline_fit(f["headline"], 560, 46, 40)
    h = int(math.ceil(size * 1.2 * lines))
    parts.append('<h2 data-t="headline" data-tier="t1" data-fit="1" style="left:40px;top:%dpx;width:560px;height:%dpx;font-size:%dpx">%s</h2>'
                 % (y, h, size, e(f["headline"])))
    y += h + 16
    if f["lead"]:
        lead_lines = text_lines(f["lead"], 24, 480)
        parts.append('<p class="ld" data-t="lead" data-tier="t2" data-fit="1" style="left:40px;top:%dpx;width:500px;height:%dpx;font-size:24px">%s</p>'
                     % (y, lead_lines * 36, e(f["lead"])))
        y += lead_lines * 36
    parts.append(metric_strip(f["metrics"], P, 606))
    note = source_note(data, lang)
    if note:
        parts.append('<div class="nt" data-t="source" data-tier="t3" style="left:40px;top:714px;width:720px;font-size:16px">%s</div>' % e(note))
    if data["photos"][slot]["ai"]:
        parts.append(ai_chip(800 - 40 - units(label("ai", lang)) * 16 - 18, 72, lang))
    parts.append(_foot(data, lang))
    return _card("main-03", "main-03-feature.png", "fe", "".join(parts),
                 {"role": "feature", "legibility": _legibility({"t1": size, "t2": 24, "t3": 16}), "content_end": y})


def specs(data: dict[str, Any], lang: str) -> dict[str, Any]:
    headline = data["titles"]["specs"] or label("specs", lang)
    title, end = title_block("04", "specs", headline, lang, P, 72)
    parts = [BACKDROP, CORNERS, _bar(data, 4), title]
    rows_two = len(data["specs"]) > 5 and all(units(s["v"]) <= 10.5 for s in data["specs"])
    rows = int(math.ceil(len(data["specs"]) / (2 if rows_two else 1)))
    table_h = rows * P["row"]
    figure = data["dims"]["present"] and data["photos"]["top"]["present"]
    if figure:
        table_top = 730 - table_h
        parts.append(dimension_figure(data, P, end + 22, table_top - 26, lang))
        table, _ = spec_table(data["specs"], P, table_top, 730)
    else:
        table, table_end = spec_table(data["specs"], P, end + 30, 726)
        if 726 - table_end >= 190:  # no dimension figure: close the page with a strip of the hero photo
            parts.append('<div class="pf pb" style="%s"><img class="ph" data-asset-id="hero" alt=""></div>'
                         % box(40, table_end + 34, 720, 726 - table_end - 34))
    parts += [table, _foot(data, lang)]
    return _card("main-04", "main-04-specs.png", "", "".join(parts),
                 {"role": "specs", "legibility": _legibility({"t1": headline_fit(headline, 720, 46, 40)[0], "t3": 17}),
                  "dimension_figure": bool(figure)})


def package(data: dict[str, Any], lang: str) -> dict[str, Any]:
    headline = data["titles"]["package"] or label("package", lang)
    title, end = title_block("05", "package", headline, lang, P, 72)
    parts = [BACKDROP, CORNERS, _bar(data, 5), title]
    few = len(data["package"]) <= 3
    if few:  # a short list reads better as one column of larger rows
        listing, y = package_list(data["package"], dict(P, pk=25, pk_row=62), end + 20, 1)
    else:
        listing, y = package_list(data["package"], P, end + 20, 2)
    parts.append(listing)
    panel_h = 168
    panel_top = 728 - panel_h
    tiles, tiles_end = service_tiles(data["service"], P, 0)
    tiles_h = tiles_end
    if data["offer"]:
        if data["service"]:
            gap = max(18.0, (panel_top - y - tiles_h) / 2.0)
            tiles, _ = service_tiles(data["service"], P, y + gap)
            parts.append(tiles)
        parts.append(offer_panel(data["offer"], P, panel_top, panel_h, lang))
        sizes = {"t1": int(min(88, 300 / (0.6 * len(data["offer"]["final"])))), "t3": 16}
    else:  # no price panel: the remaining height goes to one large close-up frame
        if data["service"]:
            tiles, y = service_tiles(data["service"], P, y + 28)
            parts.append(tiles)
        slot = next(s for s in ("detail", "hero") if data["photos"][s]["present"])
        frame_top = min(float(panel_top), y + 30)
        parts.append('<div class="pf pb" style="%s"><img class="ph" data-asset-id="%s" alt=""></div>'
                     % (box(40, frame_top, 720, 728 - frame_top), slot))
        if data["photos"][slot]["ai"]:
            parts.append(ai_chip(48, frame_top + 8, lang))
        sizes = {"t1": headline_fit(headline, 720, 46, 40)[0], "t3": 16}
    parts.append(_foot(data, lang))
    return _card("main-05", "main-05-package.png", "", "".join(parts),
                 {"role": "package", "legibility": _legibility(sizes), "list_end": y})


def build_main(data: dict[str, Any], lang: str) -> list[dict[str, Any]]:
    return [hero(data, lang), structure(data, lang), feature(data, lang), specs(data, lang), package(data, lang)]
