"""The 750 px detail long image: fixed-height modules, so slices always fall on module boundaries."""

from __future__ import annotations

import math
from typing import Any

from .blocks import (DETAIL, annotated_photo, ai_chip, box, dimension_figure, e, eyebrow, figure_mode, headline_fit,
                     metric_strip, offer_panel, package_list, roomy_labels, service_tiles, source_note, spec_table,
                     text_lines, title_block)
from .geometry import plan_slices
from .guards import units
from .tokens import DETAIL_TIER_MIN, DETAIL_W, label

P = DETAIL
RAIL = '<div class="bgd"></div><div class="rail"></div>'


def _module(n: int, role: str, height: float, inner: str, cls: str = "") -> dict[str, Any]:
    h = int(math.ceil(height))
    html = ('<section class="td d %s" data-card="detail-%02d" data-w="%d" data-h="%d" data-min1="%d" data-min2="%d" '
            'data-min3="%d" style="height:%dpx">%s</section>'
            % (cls, n, DETAIL_W, h, DETAIL_TIER_MIN["t1"], DETAIL_TIER_MIN["t2"], DETAIL_TIER_MIN["t3"], h, inner))
    return {"role": role, "height": h, "html": html}


def _cover(data: dict[str, Any], lang: str) -> tuple[float, str]:
    name = data["product"]["name"]
    size, lines = headline_fit(name, 670, 64 if units(name) * 64 <= 670 else 54, 46)
    name_h = int(math.ceil(size * 1.16 * lines))
    parts = ['<img class="ph" data-asset-id="hero" alt="" style="left:0;top:0;width:750px;height:750px">',
             '<div class="scr"></div>',
             '<div class="br" data-t="cover-brand" data-tier="t3">%s</div>' % e(data["brand"]["mark"] or data["brand"]["name"])]
    y = 690
    parts.append('<h1 data-t="cover-name" data-tier="t1" data-fit="1" style="top:%dpx;font-size:%dpx;height:%dpx">%s</h1>'
                 % (y, size, name_h, e(name)))
    y += name_h + 14
    if data["product"]["tagline"]:
        tl = text_lines(data["product"]["tagline"], 30, 670)
        parts.append('<div class="tg" data-t="cover-tagline" data-tier="t2" data-fit="1" style="top:%dpx;height:%dpx">%s</div>'
                     % (y, tl * 40, e(data["product"]["tagline"])))
        y += tl * 40 + 22
    if data["badges"]:
        chips = "".join('<span class="chip" data-t="cover-badge-%d" data-tier="t3">%s</span>' % (n, e(b))
                        for n, b in enumerate(data["badges"]))
        parts.append('<div class="chips" style="top:%dpx">%s</div>' % (y, chips))
        y += 44
    return y + 56, "".join(parts)


def _feature(data: dict[str, Any], lang: str) -> tuple[float, str]:
    f = data["feature"]
    slot = next(s for s in ("detail", "top", "hero") if data["photos"][s]["present"])
    parts = [RAIL, '<div class="ttl" style="top:64px">%s</div>' % eyebrow("01", "feature", lang)]
    fig = int(min(220, 440 / max(units(f["figure"]), 0.6)))
    unit = ('<i data-t="figure-unit" data-tier="t2" style="font-size:%dpx">%s</i>' % (max(32, int(fig * 0.24)), e(f["unit"]))) if f["unit"] else ""
    y = 116
    parts.append('<div class="fg" data-t="figure" data-tier="t1" style="left:36px;top:%dpx;font-size:%dpx">%s%s</div>'
                 % (y, fig, e(f["figure"]), unit))
    y += int(fig * 0.92) + 26
    size, lines = headline_fit(f["headline"], 670, 52, 44)
    h = int(math.ceil(size * 1.2 * lines))
    parts.append('<h2 data-t="headline" data-tier="t1" data-fit="1" style="left:40px;top:%dpx;width:670px;height:%dpx;font-size:%dpx">%s</h2>'
                 % (y, h, size, e(f["headline"])))
    y += h + 18
    if f["lead"]:
        ll = text_lines(f["lead"], 28, 670)
        parts.append('<p class="ld" data-t="lead" data-tier="t2" data-fit="1" style="left:40px;top:%dpx;width:670px;height:%dpx;font-size:28px">%s</p>'
                     % (y, ll * 42, e(f["lead"])))
        y += ll * 42
    y += 34
    parts.append('<div class="pf pb" style="%s"><img class="ph" data-asset-id="%s" alt=""></div>' % (box(40, y, 670, 400), slot))
    if data["photos"][slot]["ai"]:
        parts.append(ai_chip(52, y + 12, lang))
    y += 400
    if f["metrics"]:
        y += 36
        parts.append(metric_strip(f["metrics"], P, y))
        y += 120
    if data["sources"]:
        note = source_note(data, lang)
        nl = text_lines(note, 22, 670)
        parts.append('<div class="nl" data-t="source" data-tier="t3" data-fit="1" style="top:%dpx;height:%dpx;font-size:22px">%s</div>'
                     % (y + 4, nl * 33, e(note)))
        y += nl * 33 + 8
    return y + 60, "".join(parts)


def _structure(data: dict[str, Any], lang: str) -> tuple[float, str]:
    slot = "top" if data["photos"]["top"]["present"] else "hero"
    headline = data["titles"]["structure"] or label("structure", lang)
    title, end = title_block("02", "structure", headline, lang, P, 64)
    photo = data["photos"][slot]
    mode = figure_mode(photo, len(data["callouts"]))
    if mode == "below":
        fig_h = roomy_labels(data["callouts"], P)["lab_h"] + 44 + min(560.0, 670.0 * photo["h"] / photo["w"])
    elif mode == "rows":
        fig_h = 2 * P["lab_h"] + 80 + min(420.0, 630.0 * photo["h"] / photo["w"])
    else:
        fig_h = 600.0
    top = end + 30
    figure, _ = annotated_photo(data, slot, P, top, top + fig_h, lang, "d2")
    return top + fig_h + 64, RAIL + title + figure


def _specs(data: dict[str, Any], lang: str) -> tuple[float, str]:
    headline = data["titles"]["specs"] or label("specs", lang)
    title, end = title_block("03", "specs", headline, lang, P, 64)
    parts = [RAIL, title]
    y = end + 30
    if data["dims"]["present"] and data["photos"]["top"]["present"]:
        photo = data["photos"]["top"]
        fig_h = min(420.0, 536.0 * photo["h"] / photo["w"]) + 56
        parts.append(dimension_figure(data, P, y, y + fig_h, lang))
        y += fig_h + 34
    table, y = spec_table(data["specs"], P, y, y, force_single=True)
    parts.append(table)
    return y + 64, "".join(parts)


def _package(data: dict[str, Any], lang: str) -> tuple[float, str]:
    headline = data["titles"]["package"] or label("package", lang)
    title, end = title_block("04", "package", headline, lang, P, 64)
    parts = [RAIL, title]
    listing, y = package_list(data["package"], P, end + 24, 2 if all(units(i["name"]) <= 8.5 for i in data["package"]) else 1)
    parts.append(listing)
    if data["service"]:
        tiles, y = service_tiles(data["service"], P, y + 44)
        parts.append(tiles)
    if data["offer"]:
        y += 48
        panel_h = 296 if data["offer"]["list"] else 210
        parts.append(offer_panel(data["offer"], P, y, panel_h, lang))
        y += panel_h
    return y + 64, "".join(parts)


def _notice(data: dict[str, Any], lang: str) -> tuple[float, str]:
    lines = list(data["notes"]) or [label("notice_1", lang), label("notice_2", lang)]
    if data["offer"] and data["offer"]["basis"]:
        lines.append("%s: %s" % (label("list", lang), data["offer"]["basis"]))
    if data["demo"]:
        lines.append(label("demo", lang))
    parts = [RAIL, '<div class="ttl" style="top:56px">%s</div>' % eyebrow("05", "notice", lang)]
    y = 110
    body = []
    total = 0
    for n, text in enumerate(lines):
        count = text_lines(text, 24, 630)
        total += count * 36 + 10
        body.append('<p data-t="notice-%d" data-tier="t3">%s</p>' % (n, e(text)))
    parts.append('<div class="nl" data-fit="1" style="top:%dpx;height:%dpx;font-size:24px">%s</div>' % (y, total, "".join(body)))
    return y + total + 46, "".join(parts)


def build_detail(data: dict[str, Any], lang: str, out_width: int) -> dict[str, Any]:
    modules = []
    for n, (role, builder, cls) in enumerate((("cover", _cover, "cv"), ("feature", _feature, ""), ("structure", _structure, ""),
                                              ("specs", _specs, ""), ("package", _package, ""), ("notice", _notice, "")), 1):
        height, inner = builder(data, lang)
        modules.append(_module(n, role, height, inner, cls))
    heights = [m["height"] for m in modules]
    total = sum(heights)
    slices = plan_slices(heights, out_width, DETAIL_W)
    for s, m in zip(slices, modules):
        s["role"] = m["role"]
        s["filename"] = "detail-%02d-%s.png" % (s["index"], m["role"])
    return {
        "id": "detail-long", "filename": "detail-long.png", "kind": "detail", "width": DETAIL_W, "height": total,
        "out_width": out_width, "out_height": (total * out_width + DETAIL_W // 2) // DETAIL_W,
        "body_html": '<div class="dp">%s</div>' % "".join(m["html"] for m in modules),
        "modules": [{"role": m["role"], "height": m["height"]} for m in modules],
        "slices": slices,
    }
