"""Canvas geometry and static HTML/CSS/SVG templates for the Christmas Social Set.

Campaign canvases are laid out as a wrapped parcel: the headline sits on the paper, the key date
is printed on the horizontal ribbon, and the facts live on a pinked label card. Greeting canvases
centre one large cut-paper snowflake on a paper disc. Each family (portrait, square, wide, banner)
has its own geometry; sizes are in design pixels and scaled once per target canvas.
"""

from __future__ import annotations

import html
import unicodedata

from . import art
from .tokens import FONT_STACKS, FORMATS, MIN_EFFECTIVE_FONT_PX

SVG_NS = "http" + "://www.w3.org/2000/svg"


def esc(text: str) -> str:
    return html.escape(text or "", quote=True)


def _char_em(ch: str, narrow: float = 1.0) -> float:
    if unicodedata.east_asian_width(ch) in ("W", "F"):
        return 1.0
    if ch == " ":
        return 0.28 * narrow
    if ch.isupper():
        return 0.77 * narrow
    if ch.isdigit():
        return 0.67 * narrow
    if ch.isalpha():
        return 0.65 * narrow
    return 0.38 * narrow


def text_em(text: str, narrow: float = 1.0) -> float:
    return sum(_char_em(ch, narrow) for ch in text)


def est_lines(text: str, size: float, width: float, narrow: float = 1.0) -> int:
    """Greedy line estimate: Latin words stay whole, CJK may break between characters."""
    limit = width / size
    lines, run = 1, 0.0
    for word in text.split(" "):
        need = text_em(word, narrow)
        hangul = any("\uac00" <= ch <= "\ud7a3" for ch in word)
        if not hangul and any(unicodedata.east_asian_width(ch) in ("W", "F") for ch in word):
            for ch in word:
                step = _char_em(ch, narrow)
                if run + step > limit:
                    lines, run = lines + 1, 0.0
                run += step
            run += 0.27
            continue
        gap = 0.27 * narrow if run else 0.0
        if run + gap + need > limit and run:
            lines, run = lines + 1, need
        else:
            run += gap + need
    return lines


def fit_size(text: str, width: float, sizes, max_lines: int) -> int:
    for size in sizes:
        if est_lines(text, size, width) <= max_lines:
            return size
    return sizes[-1]


def fit_block(text: str, width: float, sizes, max_lines: int, budget: float, line_height: float) -> int:
    """Largest size whose estimated block fits both the line limit and the height budget."""
    for size in sizes:
        lines = est_lines(text, size, width)
        if lines <= max_lines and lines * size * line_height <= budget:
            return size
    return sizes[-1]


def body_lines(text: str, size: float, width: float) -> int:
    """Line estimate for the narrower body face."""
    return est_lines(text, size, width * 0.97, 0.8)


def build_common_css(lang: str, families, kinds) -> str:
    stack = FONT_STACKS.get(lang, FONT_STACKS["en"])
    cjk = lang in ("zh", "ja", "ko")
    word_break = "keep-all" if lang == "ko" else "normal"
    head_lh = "1.14" if cjk else "0.98"
    head_ls = "0" if cjk else "-0.012em"
    caps = "none" if cjk else "uppercase"
    caps_ls = "0.08em" if cjk else "0.13em"
    rules = [
        "*{box-sizing:border-box;margin:0;padding:0}",
        "html,body{margin:0;background:#FFFFFF}",
        "body{font-family:%s;font-weight:500;line-break:strict;word-break:%s;overflow-wrap:break-word;"
        "font-variant-numeric:tabular-nums;-webkit-font-smoothing:antialiased}" % (stack["body"], word_break),
        ".card{position:relative;overflow:hidden}",
        ".stage{position:absolute;left:0;top:0;transform-origin:0 0}",
        ".art{position:absolute;left:0;top:0;display:block}",
        ".z{position:absolute;display:flex;flex-direction:column}",
        ".d{font-family:%s;font-weight:900;line-height:%s;letter-spacing:%s;text-wrap:balance}" % (stack["disp"], head_lh, head_ls),
        ".caps{text-transform:%s;letter-spacing:%s;font-weight:700}" % (caps, caps_ls),
        ".brandrow{display:flex;align-items:center;gap:18px}",
        ".brandrow .bn{font-family:%s;font-weight:900;letter-spacing:%s;text-transform:%s;line-height:1.1}" % (
            stack["disp"], "0.04em" if cjk else "0.08em", caps),
        ".logo{display:block;object-fit:contain;border-radius:12px}",
    ]
    if "campaign" in kinds:
        rules += [
            ".tag{align-self:flex-start;display:flex;align-items:center;white-space:nowrap;"
            "clip-path:polygon(0.62em 0,100% 0,100% 100%,0.62em 100%,0 50%);padding:0.42em 0.9em 0.42em 1.5em;position:relative}",
            ".tag::before{content:\"\";position:absolute;left:0.72em;top:50%;width:0.42em;height:0.42em;margin-top:-0.21em;border-radius:50%;background:var(--ground)}",
            ".sub{font-weight:500;line-height:1.36;text-wrap:balance}",
            ".bandz{flex-direction:row;align-items:center;white-space:nowrap}",
            ".bandz .kl{opacity:0.86}",
            ".bandz .kv{font-family:%s;font-weight:900;line-height:1;letter-spacing:%s}" % (stack["disp"], head_ls),
            ".panel{justify-content:flex-start}",
            ".pt{display:flex;align-items:center;gap:0.9em}",
            ".pt::after{content:\"\";flex:1;height:2px;background:var(--rule)}",
            ".rows{display:flex;flex-direction:column;flex:0 0 auto}",
            ".rows.fill{flex:1 0 auto}",
            ".row{display:flex;align-items:center;justify-content:space-between;gap:24px;border-bottom:2px dashed var(--rule);flex:1 0 auto}",
            ".row:last-child{border-bottom:0}",
            ".rl{min-width:0;flex:1}",
            ".rn{font-weight:700;line-height:1.2}",
            ".ro{line-height:1.3;color:var(--muted);margin-top:4px}",
            ".rr{display:flex;align-items:baseline;gap:12px;white-space:nowrap;flex:none}",
            ".rs{color:var(--muted);text-decoration:line-through;text-decoration-thickness:2px}",
            ".rp{font-family:%s;font-weight:900;color:var(--accent);line-height:1;letter-spacing:-0.01em}" % stack["disp"],
            ".rp.closed{font-family:%s;font-weight:700;letter-spacing:0;border:2px solid var(--accent);border-radius:999px;padding:0.24em 0.7em}" % stack["body"],
            ".offer{display:flex;align-items:center;gap:28px}",
            ".offer .os{display:flex;flex-direction:column;align-items:flex-start;gap:10px;min-width:0}",
            ".offer .ob{font-family:%s;font-weight:900;color:var(--accent);line-height:1.08;white-space:nowrap;letter-spacing:%s}" % (stack["disp"], head_ls),
            ".offer .oc{border:2px dashed var(--accent);border-radius:10px;padding:0.3em 0.7em;font-weight:700;white-space:nowrap}",
            ".offer .ot{color:var(--muted);line-height:1.3}",
            ".foot{margin-top:auto;display:flex;flex-direction:column}",
            ".facts{display:flex;flex-wrap:wrap;column-gap:40px;row-gap:8px}",
            ".fact{display:flex;align-items:baseline;gap:12px;white-space:nowrap}",
            ".fact .fl{color:var(--muted)}",
            ".fact .fv{font-weight:700;line-height:1.15}",
            ".cta{font-weight:700;color:var(--accent);line-height:1.25;text-wrap:balance}",
            ".fine{color:var(--muted);line-height:1.32}",
            ".gcta{font-weight:700;line-height:1.25;text-wrap:balance}",
        ]
    if "greeting" in kinds:
        rules += [
            ".gz{align-items:center;text-align:center}",
            ".gz.left{align-items:flex-start;text-align:left}",
            ".gm{line-height:1.42;font-weight:500;text-wrap:pretty}",
            ".gs{font-weight:700}",
            ".note{font-weight:700;line-height:1.25;border-radius:999px;padding:0.5em 1.2em;text-wrap:balance}",
            ".strip{flex-direction:column;justify-content:center}",
            ".strip .sh{line-height:1.2}",
        ]
    return "".join(rules)


def _open_card(card_id: str, kind: str, fmt: tuple, mood_id: str, style_vars: str) -> str:
    _, width, height, family, dw, dh, _ = fmt
    scale = width / float(dw)
    return ('<div class="card k-%s f-%s m-%s" data-card="%s" data-w="%d" data-h="%d" style="width:%dpx;height:%dpx;%s">'
            '<div class="stage" style="width:%dpx;height:%dpx;transform:scale(%s)">'
            % (kind, family, mood_id, card_id, width, height, width, height, style_vars, dw, dh, ("%.5f" % scale).rstrip("0").rstrip(".")))


def _svg(dw: int, dh: int, defs: str, body: str) -> str:
    return ('<svg class="art" xmlns="%s" width="%d" height="%d" viewBox="0 0 %d %d" aria-hidden="true"><defs>%s</defs>%s</svg>'
            % (SVG_NS, dw, dh, dw, dh, defs, body))


def _zone(name: str, x: float, y: float, w: float, h: float, cls: str, inner: str, style: str = "") -> str:
    return ('<div class="z %s" data-zone="%s" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;%s">%s</div>'
            % (cls, name, round(x), round(y), round(w), round(h), style, inner))


def _t(tid: str, cls: str, text: str, style: str = "", tag: str = "div") -> str:
    return '<%s class="%s" data-t="%s" style="%s">%s</%s>' % (tag, cls, tid, style, esc(text), tag)


def _head(tid: str, text: str, style: str) -> str:
    """Headline markup; hyphenated words stay on one line so the estimate matches the browser."""
    words = []
    for word in text.split(" "):
        words.append('<span style="white-space:nowrap">%s</span>' % esc(word) if "-" in word else esc(word))
    return '<div class="d" data-t="%s" style="%s">%s</div>' % (tid, style, " ".join(words))


def _brand_row(brand: dict, has_logo: bool, size: int, color: str, logo_scale: float = 1.9) -> str:
    logo = ""
    if has_logo:
        logo = '<img class="logo" data-asset-id="logo" alt="" style="height:%dpx;max-width:%dpx">' % (round(size * logo_scale), round(size * 5))
    return '<div class="brandrow">%s%s</div>' % (logo, _t("brand", "bn", brand["name"], "font-size:%dpx;color:%s" % (size, color)))


CAMPAIGN_GEOMETRY = {
    # margin, ribbon x from right edge, ribbon width, band top, band height, rows shown (items, hours)
    "portrait": {"m": 64, "rx": 230, "rw": 100, "bh": 118, "rows": (4, 5), "min": 22},
    "square": {"m": 60, "rx": 214, "rw": 92, "bh": 100, "rows": (4, 5), "min": 24},
    "wide": {"m": 72, "rw": 96, "bh": 112, "rows": (4, 5), "min": 22},
    "banner": {"m": 72, "rw": 112, "bh": 150, "rows": (0, 0), "min": 36},
}


def _rows_html(rows, sizes: dict) -> str:
    out = []
    for index, row in enumerate(rows):
        right = ""
        if row.get("strike"):
            right += _t("row%d-was" % index, "rs", row["strike"], "font-size:%dpx" % sizes["strike"], "span")
        if row.get("right"):
            cls = "rp closed" if row.get("closed") else "rp"
            size = sizes["closed"] if row.get("closed") else sizes["price"]
            right += _t("row%d-right" % index, cls, row["right"], "font-size:%dpx" % size, "span")
        note = _t("row%d-note" % index, "ro", row["note"], "font-size:%dpx" % sizes["note"]) if row.get("note") else ""
        out.append('<div class="row" style="padding:%dpx 0"><div class="rl">%s%s</div><div class="rr">%s</div></div>' % (
            sizes["pad"], _t("row%d-name" % index, "rn", row["name"], "font-size:%dpx%s" % (sizes["name"], ";white-space:nowrap" if row.get("kind") == "hours" else "")), note, right))
    return '<div class="rows%s">%s</div>' % (" fill" if len(rows) >= 3 else "", "".join(out))


def _panel_inner(c: dict, rows, pal: dict, geo: dict, inner_w: float, inner_h: float, brand: dict, compact: bool) -> str:
    small = geo["min"]
    parts = []
    used = 0.0
    if c["type"] == "offer" and c.get("offer"):
        offer = c["offer"]
        big = fit_size(offer["big"], inner_w * 0.52, (small * 3 + 8, small * 3 - 4, small * 2 + 14, small * 2 + 4), 1)
        side = ""
        if offer.get("code"):
            side += _t("offer-code", "oc", c["code_label"] + " " + offer["code"], "font-size:%dpx" % (small + 2))
        if offer.get("text"):
            side += _t("offer-text", "ot", offer["text"], "font-size:%dpx" % small)
        bits = _t("offer-big", "ob", offer["big"], "font-size:%dpx" % big)
        if side:
            bits += '<div class="os">%s</div>' % side
        parts.append('<div class="offer" style="margin-bottom:18px">%s</div>' % bits)
        side_h = ((small + 2) * 1.9 if offer.get("code") else 0) + (small * 1.3 * body_lines(offer["text"], small, inner_w * 0.44) + 10 if offer.get("text") else 0)
        used += max(big * 1.22, side_h) + 18
    if rows:
        parts.append(_t("list-title", "pt caps", c["list_title"], "font-size:%dpx;color:var(--accent);margin-bottom:6px" % small))
        used += small * 1.5 + 6
    foot = []
    foot_h = 0.0
    if c["facts"]:
        facts = "".join('<div class="fact">%s%s</div>' % (
            _t("fact%d-label" % i, "fl caps", f["label"], "font-size:%dpx" % max(small - 2, 20 if small < 24 else small)),
            _t("fact%d-value" % i, "fv", f["value"], "font-size:%dpx" % (small + 4))) for i, f in enumerate(c["facts"]))
        foot.append('<div class="facts" style="margin-bottom:14px">%s</div>' % facts)
        fact_w = sum(text_em(f["label"]) * small * 0.95 + text_em(f["value"]) * (small + 4) * 0.95 + 12 + 40 for f in c["facts"])
        foot_h += ((small + 4) * 1.3 + 8) * (1 if fact_w <= inner_w + 40 else (2 if fact_w <= inner_w * 2 else 3)) + 14
    if c["cta"]:
        foot.append(_t("cta", "cta", c["cta"] + " \u2192", "font-size:%dpx" % (small + 6)))
        foot_h += (small + 6) * 1.25 * body_lines(c["cta"] + " ->", (small + 6) * 1.04, inner_w)
    tail = " \u00b7 ".join(x for x in (c.get("tz_text"), c["fine"], brand.get("handle")) if x)
    short_tail = c.get("tz_text") or ""
    tail_h = (small * 1.32 * body_lines(tail, small, inner_w) + 10) if tail else 0.0
    short_h = (small * 1.32 * body_lines(short_tail, small, inner_w) + 10) if short_tail else 0.0
    keep_fine = True
    if rows:
        chosen = None
        rows = list(rows)
        attempts = [(count, fine, notes) for count in range(len(rows), 0, -1) for fine in (True, False) for notes in (True, False)]
        for count, want_fine, keep_notes in attempts:
            subset = rows[:count]
            if not keep_notes and not any(r.get("note") for r in subset):
                continue
            if not want_fine and tail == short_tail:
                continue
            avail = inner_h - used - foot_h - (tail_h if want_fine else short_h) - 20
            for name_up, note_up, price_up, pad in ((12, 2, 22, 18), (10, 0, 20, 14), (8, 0, 18, 11), (6, 0, 16, 8), (6, 0, 14, 6), (4, 0, 12, 5)):
                total = 0.0
                for row in subset:
                    right_w = text_em(row.get("right", "")) * (small + price_up) * 1.02 + (text_em(row.get("strike", "")) * small + 12 if row.get("strike") else 0)
                    text_w = max(120.0, inner_w - right_w - 24)
                    height = body_lines(row["name"], (small + name_up) * 1.12, text_w) * (small + name_up) * 1.2 + 2 * pad + 2
                    if keep_notes and row.get("note"):
                        height += body_lines(row["note"], small + note_up, text_w) * (small + note_up) * 1.3 + 4
                    total += height
                if total <= avail:
                    chosen = (keep_notes, name_up, note_up, price_up, pad + min(12, int((avail - total) / (2 * count))), count, want_fine)
                    break
            if chosen:
                break
        if not chosen:
            chosen = (False, 6, 0, 14, 6, 1, False)
        keep_notes, name_up, note_up, price_up, pad, count, keep_fine = chosen
        rows = rows[:count]
        if not keep_notes:
            rows = [dict(r, note="") for r in rows]
        sizes = {"name": small + name_up, "note": small + note_up, "price": small + price_up, "pad": pad}
        sizes["strike"] = max(small, sizes["price"] - 14)
        sizes["closed"] = max(small, sizes["name"] - 6)
        parts.append(_rows_html(rows, sizes))
    shown_tail = tail if keep_fine else short_tail
    if shown_tail:
        foot.append(_t("fine", "fine", shown_tail, "font-size:%dpx;margin-top:10px" % small))
    if foot:
        parts.append('<div class="foot" style="padding-top:14px">%s</div>' % "".join(foot))
    return "".join(parts), len(rows)


def _vars(pal: dict) -> str:
    return "--ground:%s;--rule:%s;--muted:%s;--accent:%s" % (pal["ground"], pal["panel_rule"], pal["panel_muted"], pal["panel_accent"])


def render_campaign(data: dict, fmt_id: str, mood: dict, has_logo: bool) -> dict:
    fmt = FORMATS[fmt_id]
    slug, width, height, family, dw, dh, platform = fmt
    pal = mood["campaign"]
    geo = CAMPAIGN_GEOMETRY[family]
    c = dict(data["campaign"])
    c["code_label"] = data["labels"]["code"]
    brand = data["brand"]
    lang = data["lang"]
    cjk = lang in ("zh", "ja", "ko")
    m, rw, bh = geo["m"], geo["rw"], geo["bh"]
    card_id = "campaign-" + fmt_id
    defs = art.wrap_pattern("cs-wrap", pal["tone"], 240.0 if family != "banner" else 300.0)
    svg = ['<rect width="%d" height="%d" fill="%s"/><rect width="%d" height="%d" fill="url(#cs-wrap)"/>' % (dw, dh, pal["ground"], dw, dh)]
    zones = []
    is_hours = c["type"] == "hours"
    limit = geo["rows"][1 if is_hours else 0]
    rows = list(c["rows"][:limit])

    key = c.get("key") or {"label": "", "value": ""}
    light = pal.get("ribbon_light") or pal["ribbon"]

    if family in ("portrait", "square"):
        rx = dw - geo["rx"]
        by = {1440: 600, 1350: 556}.get(dh, 402)
        text_w = rx - 56 - m
        panel_y = by + bh + (44 if family == "portrait" else 38)
        panel_h = dh - panel_y - (50 if family == "portrait" else 46)
        svg.append(art.band(rx, 0, rw, dh, pal["ribbon"], pal["shadow"], True))
        svg.append(art.band(0, by, dw, bh, pal["ribbon"], pal["shadow"]))
        flake_size = 264 if family == "portrait" else 220
        svg.append(art.flake("cs-fa", rx + rw / 2.0, (176 if family == "portrait" else 150), flake_size, pal["flake"], 0.0, pal["shadow"], 9))
        if family == "portrait":
            svg.append(art.flake("cs-fb", dw - 62, 388, 96, pal["flake"], 12.0, pal["shadow"], 5))
            svg.append(art.flake("cs-fc", dw - 70, by - 92, 70, pal["flake2"], 0.0))
        else:
            svg.append(art.flake("cs-fc", dw - 58, 322, 72, pal["flake2"], 0.0))
        svg.append(art.pinked_card(m, panel_y, dw - 2 * m, panel_h, pal["panel"], pal["shadow"], 24.0))
        bow_s = bh * 0.82
        svg.append(art.bow(rx + rw / 2.0, by + bh / 2.0, bow_s, light, pal["ribbon_deep"], pal["shadow"], 9))
        head_sizes = (112, 100, 90, 80, 72, 64) if family == "portrait" else (88, 78, 70, 62, 56)
        head_lines = 3
        if cjk:
            head_sizes = tuple(int(s * 0.9) for s in head_sizes)
        sub_size = 34 if family == "portrait" else 28
        top = 56 if family == "portrait" else 50
        hero_h = by - top - (40 if family == "portrait" else 30)
        fixed = (30 * 1.9 if has_logo else 40) + 20 + 24 * 1.9 + 22
        head_lh = 1.16 if cjk else 0.98
        sub_h = (body_lines(c["subline"], sub_size, text_w) * sub_size * 1.36 + 18) if c["subline"] else 0.0
        head = fit_block(c["headline"], text_w, head_sizes, head_lines, hero_h - fixed - sub_h, head_lh)
        show_sub = bool(c["subline"])
        if show_sub and (head < head_sizes[3] or est_lines(c["headline"], head, text_w) * head * head_lh > hero_h - fixed - sub_h):
            show_sub = False
            head = fit_block(c["headline"], text_w, head_sizes, head_lines, hero_h - fixed, head_lh)
        hero = _brand_row(brand, has_logo, 30 if family == "portrait" else 28, pal["brand"])
        hero += '<div style="margin-top:auto;display:flex;flex-direction:column">'
        hero += _t("eyebrow", "tag caps", c["eyebrow"], "font-size:%dpx;background:%s;color:%s;margin-bottom:%dpx" % (
            24 if family == "portrait" else 24, pal["tag"], pal["tag_text"], 22 if family == "portrait" else 16))
        hero += _head("headline", c["headline"], "font-size:%dpx;color:%s" % (head, pal["head"]))
        if show_sub:
            hero += _t("subline", "sub", c["subline"], "font-size:%dpx;color:%s;margin-top:%dpx" % (sub_size, pal["sub"], 18 if family == "portrait" else 12))
        hero += "</div>"
        zones.append(_zone("hero", m, top, text_w, hero_h, "", hero))
        band_w = rx + rw / 2.0 - bow_s * 1.42 - 28 - m
        kv = fit_size(key["value"], band_w - text_em(key["label"]) * 26 * (1.0 if cjk else 0.72) - 26, (60, 54, 48, 42, 36), 1)
        band_inner = _t("key-label", "kl caps", key["label"], "font-size:26px;margin-right:22px") + _t("key-value", "kv", key["value"], "font-size:%dpx" % kv)
        zones.append(_zone("band", m, by, band_w, bh, "bandz", band_inner, "color:%s" % pal["ribbon_text"]))
        pad = 42 if family == "portrait" else 36
        inner_w, inner_h = dw - 2 * m - 2 * pad, panel_h - pad - pad - 8
        inner, shown = _panel_inner(c, rows, pal, geo, inner_w, inner_h, brand, False)
        rows = rows[:shown]
        zones.append(_zone("panel", m + pad, panel_y + pad - 6, inner_w, inner_h, "panel", inner, "color:%s" % pal["panel_text"]))
    elif family == "wide":
        rx = 800
        by = 596
        text_w = rx - 56 - m
        panel_x = rx + rw + 48
        panel_w = dw - m - panel_x
        panel_y, panel_h = 64, dh - 64 - 62
        svg.append(art.band(rx, 0, rw, dh, pal["ribbon"], pal["shadow"], True))
        svg.append(art.band(0, by, dw, bh, pal["ribbon"], pal["shadow"]))
        svg.append(art.flake("cs-fa", rx + rw / 2.0, 168, 236, pal["flake"], 0.0, pal["shadow"], 9))
        svg.append(art.flake("cs-fc", rx + rw / 2.0, 384, 78, pal["flake2"], 0.0))
        svg.append(art.pinked_card(panel_x, panel_y, panel_w, panel_h, pal["panel"], pal["shadow"], 24.0))
        bow_s = bh * 0.8
        svg.append(art.bow(rx + rw / 2.0, by + bh / 2.0, bow_s, light, pal["ribbon_deep"], pal["shadow"], 9))
        head_sizes = (104, 94, 84, 76, 68, 60)
        if cjk:
            head_sizes = tuple(int(s * 0.9) for s in head_sizes)
        hero_h = by - 64 - 36
        fixed = (28 * 1.9 if has_logo else 38) + 20 + 22 * 1.9 + 18
        head_lh = 1.16 if cjk else 0.98
        sub_h = (body_lines(c["subline"], 30, text_w) * 30 * 1.36 + 14) if c["subline"] else 0.0
        head = fit_block(c["headline"], text_w, head_sizes, 3, hero_h - fixed - sub_h, head_lh)
        show_sub = bool(c["subline"])
        if show_sub and est_lines(c["headline"], head, text_w) * head * head_lh > hero_h - fixed - sub_h:
            show_sub = False
            head = fit_block(c["headline"], text_w, head_sizes, 3, hero_h - fixed, head_lh)
        hero = _brand_row(brand, has_logo, 28, pal["brand"])
        hero += '<div style="margin-top:auto;display:flex;flex-direction:column">'
        hero += _t("eyebrow", "tag caps", c["eyebrow"], "font-size:22px;background:%s;color:%s;margin-bottom:18px" % (pal["tag"], pal["tag_text"]))
        hero += _head("headline", c["headline"], "font-size:%dpx;color:%s" % (head, pal["head"]))
        if show_sub:
            hero += _t("subline", "sub", c["subline"], "font-size:30px;color:%s;margin-top:14px" % pal["sub"])
        hero += "</div>"
        zones.append(_zone("hero", m, 64, text_w, hero_h, "", hero))
        band_w = rx + rw / 2.0 - bow_s * 1.42 - 28 - m
        kv = fit_size(key["value"], band_w - text_em(key["label"]) * 24 * (1.0 if cjk else 0.72) - 26, (58, 52, 46, 40, 34), 1)
        band_inner = _t("key-label", "kl caps", key["label"], "font-size:24px;margin-right:22px") + _t("key-value", "kv", key["value"], "font-size:%dpx" % kv)
        zones.append(_zone("band", m, by, band_w, bh, "bandz", band_inner, "color:%s" % pal["ribbon_text"]))
        under = ""
        c_panel = dict(c)
        if c["cta"]:
            under += _t("cta", "gcta", c["cta"] + " \u2192", "font-size:30px;color:%s" % pal["head"])
            c_panel["cta"] = ""
        if brand.get("handle"):
            under += _t("handle", "sub", brand["handle"], "font-size:24px;color:%s;margin-top:8px" % pal["sub"])
            brand = dict(brand, handle="")
        if under:
            zones.append(_zone("under", m, by + bh + 30, text_w, dh - by - bh - 30 - 40, "", under, "justify-content:center"))
        pad = 40
        inner_w, inner_h = panel_w - 2 * pad, panel_h - pad - pad - 14
        inner, shown = _panel_inner(c_panel, rows, pal, geo, inner_w, inner_h, brand, False)
        rows = rows[:shown]
        zones.append(_zone("panel", panel_x + pad, panel_y + pad - 6, inner_w, inner_h, "panel", inner, "color:%s" % pal["panel_text"]))
    else:
        rx = 1196
        by = 492
        text_w = rx - 64 - m
        svg.append(art.band(rx, 0, rw, dh, pal["ribbon"], pal["shadow"], True))
        svg.append(art.band(0, by, dw, bh, pal["ribbon"], pal["shadow"]))
        svg.append(art.flake("cs-fa", rx + rw / 2.0, 214, 330, pal["flake"], 0.0, pal["shadow"], 11))
        svg.append(art.flake("cs-fb", dw - 96, 400, 120, pal["flake2"], 10.0))
        svg.append(art.flake("cs-fc", dw - 110, 724, 104, pal["flake"], 0.0, pal["shadow"], 6))
        bow_s = bh * 0.78
        svg.append(art.bow(rx + rw / 2.0, by + bh / 2.0, bow_s, light, pal["ribbon_deep"], pal["shadow"], 11))
        head_sizes = (132, 118, 104, 92, 82, 74)
        if cjk:
            head_sizes = tuple(int(s * 0.9) for s in head_sizes)
        hero_h = by - 52 - 34
        head = fit_block(c["headline"], text_w, head_sizes, 2, hero_h - (38 * 1.9 if has_logo else 50) - 16 - 36 * 1.9 - 20, 1.16 if cjk else 1.0)
        hero = _brand_row(brand, has_logo, 38, pal["brand"])
        hero += '<div style="margin-top:auto;display:flex;flex-direction:column">'
        hero += _t("eyebrow", "tag caps", c["eyebrow"], "font-size:36px;background:%s;color:%s;margin-bottom:20px" % (pal["tag"], pal["tag_text"]))
        hero += _head("headline", c["headline"], "font-size:%dpx;color:%s" % (head, pal["head"]))
        hero += "</div>"
        zones.append(_zone("hero", m, 52, text_w, hero_h, "", hero))
        band_w = rx + rw / 2.0 - bow_s * 1.42 - 30 - m
        kv = fit_size(key["value"], band_w - text_em(key["label"]) * 40 * (1.0 if cjk else 0.72) - 34, (88, 78, 68, 60, 52), 1)
        band_inner = _t("key-label", "kl caps", key["label"], "font-size:40px;margin-right:30px") + _t("key-value", "kv", key["value"], "font-size:%dpx" % kv)
        zones.append(_zone("band", m, by, band_w, bh, "bandz", band_inner, "color:%s" % pal["ribbon_text"]))
        under = ""
        if c["type"] == "offer" and c.get("offer"):
            line = c["offer"]["big"] + ((" \u00b7 " + c["code_label"] + " " + c["offer"]["code"]) if c["offer"].get("code") else "")
        elif c["facts"]:
            line = c["facts"][0]["label"] + " " + c["facts"][0]["value"]
        else:
            line = c["cta"]
        if line:
            under = _t("under", "gcta", line, "font-size:%dpx;color:%s" % (fit_size(line, text_w, (48, 42, 38, 36), 1), pal["head"]))
            zones.append(_zone("under", m, by + bh + 12, text_w, dh - by - bh - 12 - 24, "", under, "justify-content:center"))

    body = _open_card(card_id, "campaign", fmt, mood["id"], _vars(pal)) + _svg(dw, dh, defs, "".join(svg)) + "".join(zones) + "</div></div>"
    scale = width / float(dw)
    return {
        "id": card_id, "kind": "campaign", "format": fmt_id, "platform": platform,
        "filename": "campaign-%s.png" % slug, "width": width, "height": height,
        "min_font_px": round(geo["min"] * scale, 1), "min_font_ok": geo["min"] * scale >= MIN_EFFECTIVE_FONT_PX,
        "rows_shown": len(rows), "rows_total": len(c["rows"]), "trimmed": bool(limit) and len(rows) < len(c["rows"]),
        "body_html": body,
    }


GREETING_GEOMETRY = {
    "portrait": {"m": 72, "min": 24},
    "square": {"m": 64, "min": 24},
    "wide": {"m": 80, "min": 24},
    "banner": {"m": 72, "min": 36},
}


def _parcels(x_right: float, base_y: float, unit: float, pal: dict):
    defs = (art.box_pattern("cs-b1", "dot", pal["box_ribbon_a"]) + art.box_pattern("cs-b2", "stripe", pal["box_ribbon_b"])
            + art.box_pattern("cs-b3", "flake", pal["box_ribbon_c"]))
    w1, h1 = unit * 1.0, unit * 1.12
    w2, h2 = unit * 1.36, unit * 0.86
    w3, h3 = unit * 0.84, unit * 0.98
    x3 = x_right - w3
    x2 = x3 - 26 - w2
    x1 = x2 - 30 - w1
    deep_a = pal["box_ribbon_a"]
    body = art.parcel(x1, base_y - h1, w1, h1, pal["box_a"], pal["box_ribbon_a"], deep_a, "cs-b1", pal["shadow"])
    body += art.parcel(x2, base_y - h2, w2, h2, pal["box_b"], pal["box_ribbon_b"], pal["box_ribbon_b"], "cs-b2", pal["shadow"])
    body += art.parcel(x3, base_y - h3, w3, h3, pal["box_c"], pal["box_ribbon_c"], pal["box_ribbon_c"], "cs-b3", pal["shadow"])
    return defs, body, x1


def render_greeting(data: dict, fmt_id: str, mood: dict, has_logo: bool) -> dict:
    fmt = FORMATS[fmt_id]
    slug, width, height, family, dw, dh, platform = fmt
    pal = mood["greeting"]
    geo = GREETING_GEOMETRY[family]
    g = data["greeting"]
    brand = data["brand"]
    lang = data["lang"]
    cjk = lang in ("zh", "ja", "ko")
    m = geo["m"]
    card_id = "greeting-" + fmt_id
    defs = art.wrap_pattern("cs-wrap", pal["tone"], 240.0 if family != "banner" else 300.0)
    svg = ['<rect width="%d" height="%d" fill="%s"/><rect width="%d" height="%d" fill="url(#cs-wrap)"/>' % (dw, dh, pal["ground"], dw, dh)]
    zones = []
    small = geo["min"]
    strip_h = {"portrait": 168, "square": 140, "wide": 136, "banner": 168}[family]
    strip_y = dh - strip_h

    if family in ("portrait", "square"):
        if family == "portrait":
            cy, radius = (384, 262) if dh >= 1440 else (356, 244)
            text_top = cy + radius * max(1.0, 1.26 * pal["flake_scale"]) + 48
        else:
            cy, radius = 262, 176
            text_top = cy + radius * max(1.0, 1.26 * pal["flake_scale"]) + 34
        cx = dw / 2.0
        text_x, text_w = m, dw - 2 * m
        align = ""
    else:
        radius = 286 if family == "wide" else 226
        cx = m + radius + (30 if family == "wide" else 26)
        cy = strip_y / 2.0 + 4
        text_x = cx + radius * (1.3 if pal["flake_scale"] >= 1 else 1.08) + 40
        text_w = dw - m - text_x
        text_top = 70 if family == "wide" else 56
        align = " left"

    svg.append('<circle cx="%s" cy="%s" r="%s" fill="%s" opacity="0.3"/>' % (art.num(cx), art.num(cy + 12), art.num(radius), pal["shadow"]))
    svg.append('<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (art.num(cx), art.num(cy), art.num(radius), pal["disc"]))
    flake_d = radius * 2 * 1.26 * pal["flake_scale"]
    svg.append(art.flake("cs-fa", cx, cy, flake_d, pal["flake"], 0.0, pal["shadow"], 12))
    spots = (
        ("cs-fb", cx - radius * 1.34, cy - radius * 0.78, radius * 0.34, pal["small"], 14.0),
        ("cs-fc", cx + radius * 1.36, cy - radius * 0.7, radius * 0.27, pal["small2"], 0.0),
        ("cs-fc", cx - radius * 1.42, cy + radius * 0.62, radius * 0.22, pal["small2"], 20.0),
        ("cs-fb", cx + radius * 1.4, cy + radius * 0.7, radius * 0.3, pal["small"], -8.0),
    )
    for sym, fx, fy, fd, col, turn in (spots if family in ("portrait", "square") else spots[:1] + spots[2:3]):
        if fx - fd / 2 > -fd * 0.3 and fx + fd / 2 < dw + fd * 0.3:
            svg.append(art.flake(sym, fx, fy, fd, col, turn))

    svg.append('<rect x="0" y="%d" width="%d" height="%d" fill="%s"/>' % (strip_y, dw, strip_h, pal["strip"]))
    unit = strip_h * 0.74
    base_y = strip_y + strip_h * 0.44
    rise = unit * 1.12 + unit * 0.24 - strip_h * 0.44
    pdefs, pbody, parcels_x = _parcels(dw - m, base_y, unit, pal)
    defs += pdefs
    svg.append(pbody)

    head_sizes = {"portrait": (128, 112, 98, 86, 76), "square": (100, 88, 78, 68, 60),
                  "wide": (124, 110, 96, 84, 74), "banner": (136, 120, 106, 94, 84)}[family]
    if cjk:
        head_sizes = tuple(int(s * 0.88) for s in head_sizes)
    msg_size = {"portrait": 34, "square": 28, "wide": 32, "banner": 42}[family]
    msg_w = min(text_w, 820.0)
    centered = family in ("portrait", "square")
    text_h = strip_y - text_top - rise - 26
    head_lh = 1.18 if cjk else 1.02
    msg_h = msg_size * 1.42 * body_lines(g["message"], msg_size, msg_w) + 22
    sign_h = small * 1.3 + 20
    note_h = (small + 2) * (1.0 + 1.25 * body_lines(g["note"], (small + 2) * 1.1, msg_w - 70)) + 26
    plans = ((True, True, True), (True, True, False), (True, False, False), (False, False, False))
    head, show_msg, show_sign, show_note = head_sizes[-1], False, False, False
    for want_msg, want_sign, want_note in plans:
        want_sign = want_sign and bool(g["signoff"]) and family != "banner"
        want_note = want_note and bool(g["note"]) and family != "banner"
        extra = (msg_h if want_msg else 0) + (sign_h if want_sign else 0) + (note_h if want_note else 0)
        floor = head_sizes[3] if want_msg else head_sizes[-1]
        size = fit_block(g["headline"], text_w, head_sizes, 2, text_h - extra, head_lh)
        if size >= floor and est_lines(g["headline"], size, text_w) * size * head_lh <= text_h - extra:
            head, show_msg, show_sign, show_note = size, want_msg, want_sign, want_note
            break
    inner = _head("headline", g["headline"], "font-size:%dpx;color:%s" % (head, pal["head"]))
    if show_msg:
        inner += _t("message", "gm", g["message"], "font-size:%dpx;color:%s;margin-top:%dpx;max-width:%dpx" % (msg_size, pal["sub"], 22, msg_w))
    if show_sign:
        inner += _t("signoff", "gs caps", g["signoff"], "font-size:%dpx;color:%s;margin-top:20px" % (small, pal["head"]))
    if show_note:
        inner += _t("note", "note", g["note"], "font-size:%dpx;background:%s;color:%s;margin-top:26px" % (small + 2, pal["note"], pal["note_text"]))
    justify = "justify-content:center" if family in ("wide", "banner") else "justify-content:flex-start"
    zones.append(_zone("text", text_x, text_top, text_w, text_h, "gz" + align, inner, justify))

    strip_w = parcels_x - 40 - m
    name_size = fit_size(brand["name"], (strip_w - (104 if has_logo else 0)) / 1.16, ((44, 38, 34, 30, 26) if family != "banner" else (56, 48, 42, 38)), 1)
    strip = _brand_row(brand, has_logo, name_size, pal["strip_text"], 1.4)
    second = " \u00b7 ".join(x for x in (brand.get("handle"), brand.get("tagline")) if x)
    if second and body_lines(second, small * 1.08, strip_w) == 1:
        strip += _t("strip-line", "sh", second, "font-size:%dpx;color:%s;margin-top:8px" % (small, pal["strip_muted"]))
    elif brand.get("handle"):
        strip += _t("strip-line", "sh", brand["handle"], "font-size:%dpx;color:%s;margin-top:8px" % (small, pal["strip_muted"]))
    zones.append(_zone("strip", m, strip_y, strip_w, strip_h, "strip", strip))

    body = _open_card(card_id, "greeting", fmt, mood["id"], "--ground:%s" % pal["ground"]) + _svg(dw, dh, defs, "".join(svg)) + "".join(zones) + "</div></div>"
    scale = width / float(dw)
    return {
        "id": card_id, "kind": "greeting", "format": fmt_id, "platform": platform,
        "filename": "greeting-%s.png" % slug, "width": width, "height": height,
        "min_font_px": round(small * scale, 1), "min_font_ok": small * scale >= MIN_EFFECTIVE_FONT_PX,
        "rows_shown": 0, "rows_total": 0, "trimmed": False,
        "shows": {"message": show_msg, "signoff": show_sign, "note": show_note},
        "body_html": body,
    }
