"""Card markup and the shared stylesheet. Product and backdrop photos are asset slots only."""

from __future__ import annotations

from html import escape

from .layout import fit_headline, geometry
from .scenes import SVG_NS, build_scene
from .tokens import AI_LABEL, FONT_STACKS, MOODS, contrast


def floor_ink(pal: dict) -> str:
    return max(("#FFF1D6", pal["ink"], "#2B0F04"), key=lambda c: contrast(c, pal["floor"]))


def build_common_css(moods: list[str], lang: str) -> str:
    stack = FONT_STACKS[lang]
    word_break = "keep-all" if lang == "ko" else "normal"
    css = [
        "*{box-sizing:border-box;margin:0;padding:0}",
        "html,body{background:#2B140A}",
        "body{overflow:hidden;line-break:strict;word-break:%s;overflow-wrap:normal;font-family:%s;"
        "font-kerning:normal;-webkit-font-smoothing:antialiased}" % (word_break, stack["body"]),
        ".card{position:relative;overflow:hidden}",
        ".scene{position:absolute;left:0;top:0;display:block}",
        ".win{position:absolute;overflow:hidden}.win i{display:block;overflow:hidden}",
        ".win img{display:block;width:100%;height:100%;object-fit:cover}",
        ".shadow{position:absolute;border-radius:50%}",
        ".print{position:absolute;background:#FBF3DF;box-shadow:0 .6em 1.6em rgba(30,10,0,.32),0 0 0 1px rgba(60,24,8,.18)}",
        ".prod{position:absolute;display:block;object-fit:contain}",
        ".brand{position:absolute;display:flex;align-items:center;white-space:nowrap;font-weight:700;"
        "letter-spacing:.26em;color:var(--ink)}",
        ".brand svg{display:block;margin-right:.7em;flex:none}",
        ".zone{position:absolute;display:flex;flex-direction:column;justify-content:center}",
        ".zone.c{align-items:center;text-align:center}.zone.l{align-items:flex-start;text-align:left}",
        ".hl{font-family:%s;font-weight:400;line-height:1.05;color:var(--head);letter-spacing:.005em}" % stack["display"],
        ".hl span{display:block;white-space:nowrap}",
        ".tag{font-weight:600;line-height:1.36;text-wrap:balance%s}" % (";word-break:auto-phrase" if lang in ("ja", "zh") else ""),
        ".zone .tag{color:var(--ink)}.tag.f{position:absolute;text-align:center;color:var(--fink)}",
        ".pill{display:inline-block;white-space:nowrap;font-weight:700;letter-spacing:.06em;border-radius:99em;"
        "background:var(--pb);color:var(--pi);line-height:1}",
        ".pill.a{position:absolute}",
        ".ai{position:absolute;white-space:nowrap;font-weight:600;line-height:1;border-radius:99em;"
        "background:rgba(28,10,2,.78);color:#FFF1D6}",
        ".fn{position:absolute;white-space:nowrap;font-weight:500;line-height:1;color:var(--fink)}",
    ]
    for mood in moods:
        pal = MOODS[mood]
        css.append(".m-%s{background:%s;--ink:%s;--head:%s;--fink:%s;--pb:%s;--pi:%s}" % (
            mood, pal["field"], pal["ink"], pal["head"], floor_ink(pal), pal["pill_bg"], pal["pill_ink"]))
    return "\n".join(css)


def _px(value: float) -> str:
    return "%dpx" % int(round(value))


def _brand_mark(pal: dict, size: float) -> str:
    h = int(round(size * 1.15))
    w = int(round(h * 1.5))
    bar = h / 3.0
    rows = "".join(
        '<rect x="0" y="%.1f" width="%d" height="%.1f" rx="%.1f" fill="%s"/>' % (i * bar, w, bar + 0.4, 0, c)
        for i, c in enumerate((pal["bands"][1], pal["bands"][2], pal["bands"][3])))
    return ('<svg xmlns="%s" width="%d" height="%d" viewBox="0 0 %d %d" aria-hidden="true">'
            '<clipPath id="bm"><rect width="%d" height="%d" rx="%.1f"/></clipPath><g clip-path="url(#bm)">%s</g></svg>'
            % (SVG_NS, w, h, w, h, w, h, h / 2.0, rows))


def render_card(card_id: str, filename: str, mood: str, scene: str, ratio: str, lang: str,
                data: dict, line: dict, copy_on: bool) -> dict | None:
    pal = MOODS[mood]
    g = geometry(ratio, data["product"], copy_on)
    u, w, h, m = g["u"], g["w"], g["h"], g["margin"]
    svg, win = build_scene(scene, g, pal, card_id, data["has_backdrop"])
    parts = [svg]
    slots = ["product"]
    if data["has_backdrop"]:
        radius = "50%" if win["shape"] == "circle" else "%dpx %dpx 0 0" % (win["w"] // 2, win["w"] // 2)
        parts.append(
            '<div class="win" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx"><i style="height:%dpx;border-radius:%s">'
            '<img data-asset-id="backdrop" alt=""></i></div>'
            % (win["x"], win["y"], win["w"], win["h"], win["full_h"], radius))
        slots.append("backdrop")
    if g["cutout"]:
        sw, sh = g["pw"] * 1.08, max(5 * u, g["pw"] * 0.09)
        rgb = pal["shadow"]
        parts.append(
            '<div class="shadow" style="left:%s;top:%s;width:%s;height:%s;background:radial-gradient(closest-side,'
            'rgba(%s,.5),rgba(%s,.22) 55%%,rgba(%s,0))"></div>'
            % (_px(g["px"] + g["pw"] / 2.0 - sw / 2.0), _px(g["base"] - 0.5 * u - sh / 2.0), _px(sw), _px(sh), rgb, rgb, rgb))
    else:
        b = g["border"]
        parts.append('<div class="print" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;font-size:%s"></div>'
                     % (g["px"] - b, g["py"] - b, g["pw"] + 2 * b, g["ph"] + 2 * b, _px(2 * u)))
    parts.append(
        '<img class="prod" data-prod="1" data-nw="%d" data-nh="%d" data-asset-id="product" alt="%s" '
        'style="left:%dpx;top:%dpx;width:%dpx;height:%dpx">'
        % (g["nat_w"], g["nat_h"], escape(data["product_name"], quote=True), g["px"], g["py"], g["pw"], g["ph"]))

    text_meta = {}
    tu = u * 1.24 if g["wide"] else u
    small = max(1.7 * tu, 24)
    if copy_on:
        brand_size = 2.5 * tu
        parts.append('<div class="brand" data-t="brand" style="left:%dpx;top:%dpx;font-size:%s">%s<span>%s</span></div>'
                     % (m, m, _px(brand_size), _brand_mark(pal, brand_size), escape(data["brand"])))
        headline, tagline = line.get("headline") or "", (line.get("tagline") or "").replace("\n", " ")
        tag_size = 3.0 * tu
        pill_html = ""
        if data["badge"]:
            pill_size = 2.0 * tu
            pill_html = ('<span class="pill%s" data-t="badge" style="font-size:%s;padding:%s %s;%s">%s</span>'
                         % ("" if g["wide"] else " a", _px(pill_size), _px(pill_size * 0.62), _px(pill_size * 1.1),
                            ("margin-top:%s" % _px(2.8 * u)) if g["wide"] else ("right:%dpx;top:%s" % (m, _px(m - 0.9 * u))),
                            escape(data["badge"])))
        if g["wide"]:
            zone_w = g["text_x1"] - m
            zone_top = m + 6 * u
            zone_bottom = g["floor"] - (27 * u if scene == "wave-band" else 5 * u)
            fit = fit_headline(headline, lang, zone_w, 10.4 * u, 4.2 * u, 3) if headline else ([], 0)
            if fit is None:
                return None
            lines, size = fit
            budget = zone_bottom - zone_top - (tag_size * 1.36 * 2 + 2.2 * u if tagline else 0) - (8.6 * u if pill_html else 0)
            if lines:
                size = int(min(size, budget / (len(lines) * 1.05)))
                if size < 4.2 * u:
                    return None
            inner = ""
            if lines:
                inner += '<div class="hl" data-t="headline" style="font-size:%dpx">%s</div>' % (
                    size, "".join("<span>%s</span>" % escape(x) for x in lines))
            if tagline:
                inner += '<div class="tag" data-t="tagline" style="font-size:%s;margin-top:%s;max-width:%s">%s</div>' % (
                    _px(tag_size), _px(2.2 * u), _px(zone_w * 0.92), escape(tagline))
            inner += pill_html
            parts.append('<div class="zone l" style="left:%dpx;top:%s;width:%dpx;height:%s">%s</div>'
                         % (m, _px(zone_top), zone_w, _px(zone_bottom - zone_top), inner))
        else:
            zone_w = w - 2 * m
            zone_top = m + 5.2 * u
            zone_bottom = g["top"] - 1.2 * u
            fit = fit_headline(headline, lang, zone_w, 9.6 * u, 4.6 * u, 2) if headline else ([], 0)
            if fit is None:
                return None
            lines, size = fit
            if lines:
                size = int(min(size, (zone_bottom - zone_top) / (len(lines) * 1.05)))
                if size < 4.6 * u:
                    return None
                parts.append(
                    '<div class="zone c" style="left:%dpx;top:%s;width:%dpx;height:%s"><div class="hl" data-t="headline" '
                    'style="font-size:%dpx">%s</div></div>'
                    % (m, _px(zone_top), zone_w, _px(zone_bottom - zone_top), size,
                       "".join("<span>%s</span>" % escape(x) for x in lines)))
            if tagline:
                parts.append('<div class="tag f" data-t="tagline" style="left:%dpx;width:%dpx;bottom:%s;font-size:%s">%s</div>'
                             % (int(m + 4 * u), int(zone_w - 8 * u), _px(m + 0.6 * u), _px(tag_size), escape(tagline)))
            parts.append(pill_html)
        text_meta = {"headline_px": size if lines else 0, "headline_lines": len(lines), "tagline_px": int(round(tag_size))}
    row_y = h - (2.2 * u if not g["wide"] else 3.4 * u) - small
    if data["ai_scene"]:
        parts.append('<div class="ai" data-t="ai-label" style="left:%dpx;top:%s;font-size:%s;padding:%s %s">%s</div>'
                     % (m, _px(row_y - small * 0.45), _px(small), _px(small * 0.45), _px(small * 0.9), escape(AI_LABEL[lang])))
    if data["footnote"] and copy_on:
        parts.append('<div class="fn" data-t="footnote" style="right:%dpx;top:%s;font-size:%s">%s</div>'
                     % (m, _px(row_y), _px(small), escape(data["footnote"])))
    body = ('<div class="card m-%s" data-card="%s" data-w="%d" data-h="%d" style="width:%dpx;height:%dpx">%s</div>'
            % (mood, card_id, w, h, w, h, "".join(parts)))
    return {
        "id": card_id, "filename": filename, "mood": mood, "scene": scene, "ratio": ratio,
        "width": w, "height": h, "slots": slots, "body_html": body,
        "product_box": {"x": g["px"], "y": g["py"], "w": g["pw"], "h": g["ph"],
                        "scale_pct": round(g["scale"] * 100, 2), "cutout": g["cutout"]},
        "text": text_meta,
    }
