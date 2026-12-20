"""Editorial Magazine layouts: static HTML + CSS + SVG for every surface of the kit (IMG-172).

Signature device: the headline is set twice in exactly the same place, once in ink on the
paper and once in a light tone clipped inside the photograph, so the letters change colour
where they cross the picture edge. Local images only ever appear as data-asset-id slots.
"""

from __future__ import annotations

from html import escape

from . import i18n
from .typefit import bucket, has_cjk, plan_title, text_em, title_lines

GEO = {
    "poster-a3": {
        "w": 1188, "h": 1680, "m": 80, "u": 1.1, "scale": 2, "photo": (566, 0, 622, 1046),
        "mast": (80, 72, 430), "intro": (80, 214, 430, 262), "title_y0": 500, "title_y1": 1022,
        "title_right": 56, "title_max": 330, "title_min": 110, "sub": (80, 1072, 1028, 560),
        "facts_set": ("date", "time", "venue", "admission"), "facts_cols": 4,
        "lower": True,
    },
    "poster-3x4": {
        "w": 1080, "h": 1440, "m": 72, "u": 1.0, "scale": 1, "photo": (524, 0, 556, 1000),
        "mast": (72, 64, 392), "intro": (72, 196, 392, 236), "title_y0": 452, "title_y1": 978,
        "title_right": 52, "title_max": 310, "title_min": 100, "sub": (72, 1036, 936, 366),
        "facts_set": ("date", "time", "venue", "admission"), "facts_cols": 4,
        "lower": None,
    },
    "story-9x16": {
        "w": 1080, "h": 1920, "m": 72, "u": 1.08, "scale": 1, "photo": (476, 0, 604, 1064),
        "mast": (72, 262, 360), "intro": None, "title_y0": 484, "title_y1": 1040, "credit_top": 262,
        "title_right": 52, "title_max": 330, "title_min": 100, "sub": (72, 1096, 936, 480),
        "facts_set": ("date", "time", "venue", "admission"), "facts_cols": 2,
        "lower": None, "safe": (250, 1580), "end_bar": 1668,
    },
    "square-1x1": {
        "w": 1080, "h": 1080, "m": 64, "u": 0.96, "scale": 1, "photo": (584, 0, 496, 1080),
        "mast": (64, 56, 470), "intro": None, "title_y0": 222, "title_y1": 646,
        "title_right": 48, "title_max": 250, "title_min": 84, "sub": (64, 678, 484, 366),
        "facts_set": ("when", "where"), "facts_cols": 2,
        "lower": None,
    },
    "banner-16x9": {
        "w": 1920, "h": 1080, "m": 88, "u": 1.2, "scale": 1, "photo": (1016, 0, 904, 1080),
        "mast": (88, 72, 620), "intro": None, "title_y0": 176, "title_y1": 640, "no_kicker": True,
        "title_right": 72, "title_max": 300, "title_min": 100, "sub": (88, 692, 880, 348),
        "facts_set": ("date", "time", "venue"), "facts_cols": 3,
        "lower": None, "facts_k": 0.9,
    },
}
POSTER_FILES = {
    "poster-a3": "poster-a3.png", "poster-3x4": "poster-3x4.png", "story-9x16": "story-9x16.png",
    "square-1x1": "square-1x1.png", "banner-16x9": "banner-16x9.png",
}


def _rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    return "rgba(%d,%d,%d,%s)" % (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), ("%.2f" % alpha).rstrip("0"))


def _fonts(lang: str) -> dict:
    if lang == "en":
        return {
            "disp": '"em-disp","em-cjk-serif",serif', "dispi": '"em-dispi","em-disp",serif',
            "text": '"em-text","em-cjk-serif",serif', "sans": '"em-sans","em-cjk-sans",sans-serif',
            "num": '"em-disp",serif', "dw": "400", "istyle": "italic", "track": ".16em", "cjk": False,
        }
    return {
        "disp": '"em-cjk-serif","em-disp",serif', "dispi": '"em-cjk-serif","em-disp",serif',
        "text": '"em-cjk-serif","em-text",serif', "sans": '"em-cjk-sans","em-sans",sans-serif',
        "num": '"em-disp","em-cjk-serif",serif', "dw": "900", "istyle": "normal", "track": ".1em", "cjk": True,
    }


def build_css(theme: dict, lang: str, kinds: set) -> str:
    f = _fonts(lang)
    scrim = theme["scrim"]
    treat = theme["treatment"]
    wb = "keep-all" if lang == "ko" else "normal"
    rules = [
        "*{box-sizing:border-box;margin:0;padding:0}",
        "html,body{background:#fff}",
        "body{-webkit-font-smoothing:antialiased;text-rendering:geometricPrecision;line-break:strict;"
        "word-break:%s;overflow-wrap:break-word}" % wb,
        ".em-card{position:relative;overflow:hidden;background:var(--paper);color:var(--ink);"
        "font-family:%s;font-weight:400;font-kerning:normal;font-variant-numeric:lining-nums;--u:1;--k:1}" % f["text"],
        ".em-card b{font-weight:600}",
        ".em-abs{position:absolute}",
        ".em-lab{display:block;font-family:%s;font-weight:600;font-size:calc(var(--u)*%spx);letter-spacing:%s;"
        "text-transform:uppercase;line-height:1.3}" % (f["sans"], "21" if f["cjk"] else "19", f["track"]),
        ".em-mu{color:var(--muted)}.em-ac{color:var(--accent)}",
        ".em-bar{display:block;height:calc(var(--u)*8px);background:var(--ink);margin-bottom:calc(var(--u)*16px)}",
        ".em-mast .em-row{display:flex;align-items:center;gap:calc(var(--u)*14px)}",
        ".em-logo{height:calc(var(--u)*44px);width:auto;max-width:calc(var(--u)*120px);object-fit:contain;display:block}",
        ".em-ed{display:block;margin-top:calc(var(--u)*8px);font-family:%s;font-style:%s;"
        "font-size:calc(var(--u)*24px);line-height:1.2;color:var(--accent)}" % (f["dispi"], f["istyle"]),
        ".em-ed i{font-style:normal;font-family:%s;font-weight:500;font-size:.72em;letter-spacing:.08em;"
        "color:var(--muted);margin-left:.6em;font-variant-numeric:tabular-nums}" % f["sans"],
        ".em-kick{margin-top:calc(var(--u)*14px);color:var(--muted);font-weight:500;letter-spacing:.1em}",
    ]
    if "poster" in kinds:
        rules += [
            ".em-intro{overflow:hidden}",
            ".em-intro p{font-size:calc(var(--u)*var(--k)*24px);line-height:1.42;margin-top:calc(var(--u)*12px);"
            "text-wrap:pretty}",
            ".em-title{display:flex;flex-direction:column;justify-content:flex-end;font-family:%s;font-weight:%s;"
            "font-size:var(--ts);line-height:var(--tl);letter-spacing:-.012em;color:var(--ink);white-space:nowrap}"
            % (f["disp"], f["dw"]),
            ".em-l{display:block}.em-l-last{padding-left:var(--ti)}",
            ".em-title em{font-family:%s;font-style:%s;font-weight:%s;color:var(--accent)}"
            % (f["dispi"], f["istyle"], f["dw"]),
            ".em-title-b,.em-title-b em{color:var(--over)}",
            ".em-photo{overflow:hidden;background:var(--scrim);isolation:isolate}",
            ".em-ph{position:absolute;top:0;left:0;right:0;bottom:0}",
            ".em-ph img{position:absolute;top:0;left:0;width:100%;height:100%;object-fit:cover;display:block}",
            ".em-scrim{position:absolute;top:0;left:0;right:0;bottom:0;background:linear-gradient(90deg,%s 0%%,%s 46%%,%s 100%%)}"
            % (_rgba(scrim, 0.62), _rgba(scrim, 0.3), _rgba(scrim, 0.1)),
            ".em-credit{position:absolute;right:calc(var(--u)*18px);font-family:%s;"
            "font-weight:500;font-size:max(17px,calc(var(--u)*17px));letter-spacing:.06em;color:var(--over);opacity:.9}" % f["sans"],
            ".em-stack{display:flex;flex-direction:column;justify-content:space-between;overflow:hidden;"
            "row-gap:calc(var(--u)*var(--k)*18px)}",
            ".em-sub{font-family:%s;font-style:%s;font-size:calc(var(--u)*var(--k)*var(--sk,1)*40px);line-height:1.18;"
            "text-wrap:balance}" % (f["dispi"], f["istyle"]),
            ".em-facts{display:grid;column-gap:calc(var(--u)*26px);row-gap:calc(var(--u)*22px)}",
            ".em-f{border-top:2px solid var(--ink);padding-top:calc(var(--u)*12px);min-width:0}",
            ".em-f .em-lab{color:var(--accent)}",
            ".em-fv{display:block;margin-top:calc(var(--u)*8px);font-family:%s;font-weight:600;"
            "font-size:calc(var(--u)*var(--k)*27px);line-height:1.2;font-variant-numeric:lining-nums tabular-nums;"
            "text-wrap:balance}" % f["text"],
            ".em-fs{display:block;margin-top:calc(var(--u)*6px);font-size:calc(var(--u)*var(--k)*20px);line-height:1.3;"
            "color:var(--muted)}",
            ".em-foot{display:flex;align-items:baseline;flex-wrap:wrap;column-gap:calc(var(--u)*16px);"
            "row-gap:calc(var(--u)*4px);border-top:2px solid var(--ink);padding-top:calc(var(--u)*12px);"
            "font-family:%s;font-size:calc(var(--u)*var(--k)*20px);line-height:1.3}" % f["sans"],
            ".em-foot .em-lab{display:inline;font-size:calc(var(--u)*var(--k)*18px);color:var(--accent)}",
            ".em-foot b{font-weight:600;font-variant-numeric:tabular-nums}",
            ".em-link{font-weight:600;border-bottom:2px solid var(--accent);padding-bottom:1px}",
            ".em-lower{display:grid;grid-template-columns:46fr 54fr;column-gap:calc(var(--u)*40px)}",
            ".em-q{border-top:2px solid var(--ink);padding-top:calc(var(--u)*12px)}",
            ".em-q p{font-family:%s;font-style:%s;font-size:calc(var(--u)*var(--k)*27px);line-height:1.26;"
            "margin-top:calc(var(--u)*8px);text-wrap:pretty}" % (f["dispi"], f["istyle"]),
            ".em-q .em-by{margin-top:calc(var(--u)*10px);color:var(--muted);font-weight:500;letter-spacing:.08em}",
            ".em-line{border-top:2px solid var(--ink);padding-top:calc(var(--u)*12px)}",
            ".em-line ul{list-style:none;display:grid;grid-template-columns:1fr 1fr;column-gap:calc(var(--u)*24px);"
            "row-gap:calc(var(--u)*12px);margin-top:calc(var(--u)*10px)}",
            ".em-line li b{display:block;font-size:calc(var(--u)*var(--k)*23px);line-height:1.2}",
            ".em-line li span{display:block;font-size:calc(var(--u)*var(--k)*17px);line-height:1.3;color:var(--muted);"
            "margin-top:2px}",
            ".em-art{background:var(--artbg)}.em-art svg{position:absolute;top:0;left:0;display:block}",
        ]
        gain = theme.get("gain", 1.0)
        if treat == "mono":
            rules.append(".em-ph img{filter:grayscale(1) brightness(%s) contrast(1.12)}" % gain)
        elif treat == "duotone":
            rules += [
                ".em-ph{background:var(--over);isolation:isolate}",
                ".em-ph img{filter:grayscale(1) brightness(%s) contrast(1.14);mix-blend-mode:multiply}" % gain,
                ".em-ph::after{content:\"\";position:absolute;top:0;left:0;right:0;bottom:0;background:var(--scrim);"
                "mix-blend-mode:lighten}",
            ]
        else:
            rules.append(".em-ph img{filter:contrast(1.04) saturate(.96)}")
    if "speaker" in kinds:
        rules += [
            ".em-mono{right:-28px;top:44px;font-family:%s;font-style:%s;font-weight:%s;line-height:.82;"
            "letter-spacing:-.05em;color:var(--accent);white-space:nowrap}" % (f["dispi"], f["istyle"], f["dw"]),
            ".em-ring{border:2px solid var(--ink);border-radius:50%}",
            ".em-spbody{display:flex;flex-direction:column;justify-content:flex-end;overflow:hidden;padding-bottom:12px}",
            ".em-name{font-family:%s;font-weight:%s;line-height:1;letter-spacing:-.01em;text-wrap:balance}"
            % (f["disp"], f["dw"]),
            ".em-role{margin-top:20px;color:var(--accent);font-size:21px}",
            ".em-cols{display:grid;grid-template-columns:46fr 54fr;column-gap:44px;margin-top:34px;"
            "border-top:2px solid var(--ink);padding-top:18px}",
            ".em-topic{font-family:%s;font-style:%s;font-size:calc(var(--k)*42px);line-height:1.14;margin-top:10px;"
            "text-wrap:balance}" % (f["dispi"], f["istyle"]),
            ".em-bio{font-size:calc(var(--k)*24px);line-height:1.44;text-wrap:pretty}",
        ]
    if "schedule" in kinds:
        rules += [
            ".em-big{font-family:%s;font-weight:%s;line-height:%s;letter-spacing:-.015em;white-space:nowrap}"
            % (f["disp"], f["dw"], "1.22" if f["cjk"] else ".95"),
            ".em-evt{font-family:%s;font-style:%s;font-size:34px;line-height:1.2;margin-top:14px}"
            % (f["dispi"], f["istyle"]),
            ".em-evt i{font-style:normal;font-family:%s;font-weight:500;font-size:21px;letter-spacing:.08em;"
            "color:var(--muted);margin-left:14px}" % f["sans"],
            ".em-rows{overflow:hidden}",
            ".em-rw{display:grid;grid-template-columns:168px 1fr;column-gap:20px;border-top:2px solid var(--ink);"
            "padding:calc(var(--k)*var(--rp)) 0}",
            ".em-rw:last-child{border-bottom:2px solid var(--ink)}",
            ".em-tm{font-family:%s;font-size:calc(var(--k)*var(--rt)*1.24);line-height:1;color:var(--accent);"
            "font-variant-numeric:lining-nums tabular-nums;padding-top:2px}" % f["num"],
            ".em-rw b{display:block;font-size:calc(var(--k)*var(--rt));line-height:1.18}",
            ".em-rw p{font-size:calc(var(--k)*var(--rd));line-height:1.34;color:var(--muted);margin-top:5px}",
            ".em-rw p i{font-style:normal;font-family:%s;font-weight:600;font-size:.84em;letter-spacing:.08em;"
            "color:var(--ink);margin-right:10px}" % f["sans"],
        ]
    if "speaker" in kinds or "schedule" in kinds:
        rules += [
            ".em-strip{display:grid;grid-template-columns:repeat(3,1fr);column-gap:26px}",
            ".em-strip .em-f{border-top:2px solid var(--ink);padding-top:12px;min-width:0}",
            ".em-strip .em-lab{color:var(--accent);font-size:18px}",
            ".em-strip .em-fv{display:block;margin-top:7px;font-weight:600;font-size:calc(var(--k)*24px);line-height:1.22;"
            "font-variant-numeric:lining-nums tabular-nums}",
            ".em-strip .em-fs{display:block;margin-top:5px;font-size:calc(var(--k)*19px);line-height:1.3;color:var(--muted)}",
        ]
    if "deadline" in kinds:
        rules += [
            ".em-dl{background:var(--invbg);color:var(--invfg)}",
            ".em-dl .em-bar{background:var(--invfg)}",
            ".em-dl .em-mu{color:var(--invfg);opacity:.78}",
            ".em-day{font-family:%s;font-size:540px;line-height:.8;letter-spacing:-.03em;"
            "font-variant-numeric:lining-nums;white-space:nowrap}" % f["num"],
            ".em-mon{font-family:%s;font-style:%s;font-weight:%s;line-height:1;color:var(--invac);white-space:nowrap}"
            % (f["dispi"], f["istyle"], f["dw"]),
            ".em-side .em-lab{font-size:24px;line-height:1.4}",
            ".em-side .em-clock{display:block;font-family:%s;font-size:104px;line-height:1;margin-top:18px;letter-spacing:-.01em;"
            "font-variant-numeric:lining-nums tabular-nums;white-space:nowrap}" % f["num"],
            ".em-side .em-tz{display:block;margin-top:8px}",
            ".em-cond{border-top:2px solid var(--invfg);padding-top:22px;overflow:hidden}",
            ".em-cond p{font-size:calc(var(--k)*31px);line-height:1.3;text-wrap:balance}",
            ".em-cond .em-link{display:inline-block;margin-top:20px;font-family:%s;font-weight:600;"
            "font-size:calc(var(--k)*28px);border-bottom:3px solid var(--invac);padding-bottom:3px}" % f["sans"],
            ".em-dlfoot{display:flex;justify-content:space-between;align-items:baseline;column-gap:24px;"
            "border-top:2px solid var(--invfg);padding-top:14px}",
            ".em-dlfoot em{font-family:%s;font-style:%s;font-size:30px;line-height:1.1;white-space:nowrap}"
            % (f["dispi"], f["istyle"]),
            ".em-dlfoot .em-lab{font-size:18px;text-align:right}",
        ]
    return "\n".join(rules)


# ---------------------------------------------------------------- shared pieces

def _style(**props) -> str:
    return ";".join("%s:%s" % (k.replace("_", "-"), v) for k, v in props.items())


def _box(x, y, w=None, h=None) -> str:
    parts = ["left:%dpx" % x, "top:%dpx" % y]
    if w is not None:
        parts.append("width:%dpx" % w)
    if h is not None:
        parts.append("height:%dpx" % h)
    return ";".join(parts)


def _lab(data: dict, lang: str, key: str) -> str:
    return escape(i18n.label(key, lang, data["labels"]))


def _mast(data: dict, lang: str, box: tuple, extra: str = "", top_label: str = "") -> str:
    x, y, w = box
    logo = '<img class="em-logo" data-asset-id="logo" alt="">' if data["has_logo"] else ""
    edition = ""
    if data["edition"] or data["date_mast"]:
        edition = '<span class="em-ed" data-t="edition">%s<i>%s</i></span>' % (
            escape(data["edition"]), escape(data["date_mast"]))
    head = top_label or escape(data["organizer"])
    return ('<div class="em-abs em-mast" style="%s"><span class="em-bar"></span><div class="em-row">%s'
            '<span class="em-lab" data-t="masthead">%s</span></div>%s%s</div>'
            % (_box(x, y, w), logo, head, edition, extra))


def _title_markup(lines: list, emphasis: str) -> str:
    out = []
    marked = False
    for n, line in enumerate(lines):
        cls = "em-l em-l-last" if (n == len(lines) - 1 and len(lines) > 1) else "em-l"
        if emphasis and not marked and emphasis in line:
            head, tail = line.split(emphasis, 1)
            body = "%s<em>%s</em>%s" % (escape(head), escape(emphasis), escape(tail))
            marked = True
        elif not emphasis and len(lines) > 1 and n == len(lines) - 1:
            body = "<em>%s</em>" % escape(line)
        else:
            body = escape(line)
        out.append('<span class="%s">%s</span>' % (cls, body))
    return "".join(out)


def _fact_cells(data: dict, lang: str, wanted: tuple) -> list:
    cells = []
    doors = ""
    if data["doors_text"]:
        doors = "%s %s" % (i18n.label("doors", lang, data["labels"]), data["doors_text"])
    for key in wanted:
        if key == "date":
            cells.append(("date", data["date_long"], data["weekday"]))
        elif key == "time":
            sub = " \u00b7 ".join(x for x in (data["timezone"], doors) if x)
            cells.append(("time", data["time_range"], sub))
        elif key == "venue":
            cells.append(("venue", data["venue_name"], data["address"]))
        elif key == "admission":
            if data["admission"]:
                cells.append(("admission", data["admission"], data["condition"]))
            elif data["condition"]:
                cells.append(("registration", data["condition"], ""))
        elif key == "when":
            cells.append(("when", data["date_long"], "%s \u00b7 %s" % (data["weekday"], data["time_text"])))
        elif key == "where":
            cells.append(("where", data["venue_name"], data["address"]))
    return cells


def _facts_html(cells: list, data: dict, lang: str, cls: str = "em-f") -> str:
    out = []
    for key, value, sub in cells:
        small = '<span class="em-fs" data-t="fact-%s-sub">%s</span>' % (key, escape(sub)) if sub else ""
        out.append('<div class="%s"><span class="em-lab">%s</span><span class="em-fv" data-t="fact-%s">%s</span>%s</div>'
                   % (cls, _lab(data, lang, key), key, escape(value), small))
    return "".join(out)


def _register_line(data: dict, lang: str) -> str:
    reg = data["registration"]
    parts = []
    if reg:
        when = reg["date_long"] + ((", " if lang == "en" else " ") + reg["time_text"] if reg["time_text"] else "")
        parts.append('<span class="em-lab">%s</span><b data-t="register-by">%s</b>' % (_lab(data, lang, "register_by"), escape(when)))
    else:
        parts.append('<span class="em-lab">%s</span><b data-t="host">%s</b>' % (_lab(data, lang, "host"), escape(data["organizer"])))
    if data["link"]:
        parts.append('<span class="em-link" data-t="link">%s</span>' % escape(data["link"]))
    return "".join(parts)


def _art_svg(theme: dict, w: int, h: int) -> str:
    r = int(w * 0.3)
    cx, cy = int(w * 0.6), int(h * 0.22)
    lines = "".join(
        '<line x1="0" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-opacity=".28" stroke-width="2"/>'
        % (int(h * t), w, int(h * t), theme["over"]) for t in (0.9, 0.925, 0.95))
    return ('<svg width="%d" height="%d" viewBox="0 0 %d %d" aria-hidden="true">'
            '<circle cx="%d" cy="%d" r="%d" fill="%s"/>'
            '<circle cx="%d" cy="%d" r="%d" fill="none" stroke="%s" stroke-width="2"/>%s</svg>'
            % (w, h, w, h, cx, cy, r, theme["art_disc"], cx - int(r * 0.42), cy + int(r * 0.3), r,
               theme["over"], lines))


def _card(cid: str, kind: str, filename: str, geo_w: int, geo_h: int, scale: int, body: str, facts: list,
          uses: list, pdf=None) -> dict:
    card = {"id": cid, "kind": kind, "filename": filename, "width": geo_w, "height": geo_h, "scale": scale,
            "facts": facts, "uses": uses, "body_html": body}
    if pdf:
        card["pdf"] = pdf
    return card


def _open(cid: str, w: int, h: int, palette: str, extra_cls: str = "", extra_style: str = "", attrs: str = "") -> str:
    style = "width:%dpx;height:%dpx;%s" % (w, h, palette)
    if extra_style:
        style += ";" + extra_style
    return '<section class="em-card %s" data-card="%s" data-w="%d" data-h="%d"%s style="%s">' % (
        extra_cls, cid, w, h, attrs, style)


# ---------------------------------------------------------------- poster family

def render_poster(cid: str, data: dict, theme: dict, lang: str, palette: str) -> dict:
    geo = GEO[cid]
    w, h, m, u = geo["w"], geo["h"], geo["m"], geo["u"]
    px, py, pw, ph = geo["photo"]
    cjk = lang != "en" or has_cjk(data["title"])
    lines = title_lines(data["title"], data["title_lines"])
    plan = plan_title(lines, {"w": w, "m": m, "title_y0": geo["title_y0"], "title_y1": geo["title_y1"],
                              "title_right": geo["title_right"], "title_max": geo["title_max"],
                              "title_min": geo["title_min"], "photo_x": px}, cjk)
    zone_h = geo["title_y1"] - geo["title_y0"]
    title_html = _title_markup(lines, data["emphasis"])
    card_vars = "--u:%s;--ts:%dpx;--ti:%dpx;--tl:%s;--artbg:%s" % (u, plan["size"], plan["indent"], plan["leading"], theme["art_bg"])
    attrs = ' data-title-right="%d" data-title-min="%d" data-photo-x="%d"' % (w - geo["title_right"], geo["title_min"], px)
    if geo.get("safe"):
        attrs += ' data-safe-top="%d" data-safe-bottom="%d"' % geo["safe"]
    parts = [_open(cid, w, h, palette, "em-poster", card_vars, attrs)]
    uses = []

    kicker = ""
    if data["kicker"] and not geo["intro"] and not geo.get("no_kicker"):
        kicker = '<span class="em-lab em-kick" data-t="kicker">%s</span>' % escape(data["kicker"])
    parts.append(_mast(data, lang, geo["mast"], kicker))
    if data["has_logo"]:
        uses.append("logo")

    if geo["intro"] and (data["intro"] or data["kicker"]):
        ix, iy, iw, ih = geo["intro"]
        k = bucket(data["intro"], ((150, 1.08), (210, 1.0), (260, 0.92), (999, 0.86)))
        inner = ""
        if data["kicker"]:
            inner += '<span class="em-lab em-ac" data-t="kicker">%s</span>' % escape(data["kicker"])
        if data["intro"]:
            inner += '<p data-t="intro">%s</p>' % escape(data["intro"])
        parts.append('<div class="em-abs em-intro" data-zone="intro" data-shrink="1" style="%s;--k:%s">%s</div>'
                     % (_box(ix, iy, iw, ih), k, inner))

    parts.append('<h1 class="em-abs em-title" data-t="title" data-fit="title" style="%s">%s</h1>'
                 % (_box(m, geo["title_y0"], w - m, zone_h), title_html))

    copy_b = ('<div class="em-abs em-title em-title-b" aria-hidden="true" style="%s">%s</div>'
              % (_box(m - px, geo["title_y0"] - py, w - m, zone_h), title_html))
    if data["has_hero"]:
        uses.append("hero")
        credit = ""
        if data["credit"]:
            credit = '<span class="em-credit" data-t="credit" style="top:%dpx">%s</span>' % (
                geo.get("credit_top", int(16 * u)), escape(data["credit"]))
        parts.append('<div class="em-abs em-photo" style="%s"><div class="em-ph"><img data-asset-id="hero" alt="" '
                     'style="object-position:%d%% %d%%"></div><i class="em-scrim"></i>%s%s</div>'
                     % (_box(px, py, pw, ph), data["focus_x"], data["focus_y"], copy_b, credit))
    else:
        parts.append('<div class="em-abs em-photo em-art" style="%s">%s%s</div>'
                     % (_box(px, py, pw, ph), _art_svg(theme, pw, ph), copy_b))

    sx, sy, sw, sh = geo["sub"]
    stack = []
    if data["subtitle"]:
        sk = bucket(data["subtitle"], ((40, 1.0), (64, 0.9), (84, 0.8), (999, 0.72)))
        stack.append('<p class="em-sub" data-t="subtitle" style="--sk:%s">%s</p>' % (sk, escape(data["subtitle"])))
    cells = _fact_cells(data, lang, geo["facts_set"])
    cols = min(geo["facts_cols"], len(cells)) or 1
    k = geo.get("facts_k", 1.0)
    if cols >= 4:
        k = min(k, bucket(max((c[1] for c in cells), key=len), ((22, 1.0), (34, 0.92), (999, 0.86))))
    stack.append('<div class="em-facts" style="grid-template-columns:repeat(%d,1fr)">%s</div>'
                 % (cols, _facts_html(cells, data, lang)))
    if geo["lower"]:
        quote = ""
        if data["quote_text"]:
            by = '<span class="em-lab em-by" data-t="quote-by">%s</span>' % escape(data["quote_by"]) if data["quote_by"] else ""
            quote = ('<div class="em-q"><p data-t="quote">\u201c%s\u201d</p>%s</div>' % (escape(data["quote_text"]), by))
        lineup = ""
        if data["speakers"]:
            items = "".join('<li><b data-t="lineup-%d">%s</b><span>%s</span></li>' % (n, escape(s["name"]), escape(s["role"]))
                            for n, s in enumerate(data["speakers"]))
            lineup = '<div class="em-line"><span class="em-lab em-ac">%s</span><ul>%s</ul></div>' % (_lab(data, lang, "with"), items)
        if quote or lineup:
            grid = "" if (quote and lineup) else ' style="grid-template-columns:1fr"'
            stack.append('<div class="em-lower"%s>%s%s</div>' % (grid, quote, lineup))
    stack.append('<div class="em-foot">%s</div>' % _register_line(data, lang))
    parts.append('<div class="em-abs em-stack" data-zone="stack" data-shrink="1" style="%s;--k:%s">%s</div>'
                 % (_box(sx, sy, sw, sh), k, "".join(stack)))
    tx = sx
    if geo.get("end_bar"):
        parts.append('<span class="em-abs em-bar" style="%s"></span>' % _box(tx, geo["end_bar"], geo["mast"][2], int(8 * u)))
    parts.append("</section>")

    facts = ["title", "date_long", "time_range", "venue_name"]
    if "admission" in geo["facts_set"] and data["admission"]:
        facts.append("admission")
    if data["registration"]:
        facts.append("deadline_date")
    pdf = None
    if cid == "poster-a3":
        pdf = {"filename": "poster-a3.pdf", "page_mm": [297, 420]}
    return _card(cid, "poster", POSTER_FILES[cid], w, h, geo["scale"], "".join(parts), facts, uses, pdf)


# ---------------------------------------------------------------- speaker card

def _strip(data: dict, lang: str, cells: list, box: str) -> str:
    return '<div class="em-abs em-strip" data-zone="strip" style="%s">%s</div>' % (box, _facts_html(cells, data, lang))


def render_speaker(index: int, total: int, speaker: dict, data: dict, theme: dict, lang: str, palette: str) -> dict:
    w, h, m = 1080, 1350, 72
    cid = "speaker-card-%d" % (index + 1)
    initials = speaker["initials"]
    wide = has_cjk(initials)
    mono_size = 470 if wide else min(600, int(640 / max(1.0, text_em(initials))))
    name_size = int(118 * bucket(speaker["name"], ((12, 1.0), (16, 0.9), (22, 0.76), (999, 0.62))))
    if wide or has_cjk(speaker["name"]):
        name_size = int(name_size * 0.84)
    top = '%s <span class="em-mu">%s</span>' % (_lab(data, lang, "speaker"), i18n.counter(index + 1, total))
    parts = [_open(cid, w, h, palette, "em-sp")]
    parts.append('<div class="em-abs em-ring" style="left:520px;top:150px;width:400px;height:400px"></div>')
    parts.append('<div class="em-abs em-mono" aria-hidden="true" style="font-size:%dpx">%s</div>' % (mono_size, escape(initials)))
    event_line = '<span class="em-ed" data-t="event">%s<i>%s</i></span>' % (escape(data["title"]), escape(data["date_mast"]))
    parts.append('<div class="em-abs em-mast" style="%s"><span class="em-bar"></span><span class="em-lab" data-t="masthead">%s</span>%s</div>'
                 % (_box(m, 64, 400), top, event_line))
    body = ['<div class="em-name" data-t="name" style="font-size:%dpx">%s</div>' % (name_size, escape(speaker["name"]))]
    if speaker["role"]:
        body.append('<span class="em-lab em-role" data-t="role">%s</span>' % escape(speaker["role"]))
    if speaker["topic"] or speaker["bio"]:
        left = ""
        if speaker["topic"]:
            left = '<div><span class="em-lab em-mu">%s</span><p class="em-topic" data-t="topic">%s</p></div>' % (
                _lab(data, lang, "talk"), escape(speaker["topic"]))
        right = '<p class="em-bio" data-t="bio">%s</p>' % escape(speaker["bio"]) if speaker["bio"] else ""
        grid = "" if (left and right) else ' style="grid-template-columns:1fr"'
        body.append('<div class="em-cols"%s>%s%s</div>' % (grid, left, right))
    k = bucket(speaker["bio"] + speaker["topic"], ((200, 1.0), (280, 0.92), (999, 0.84)))
    parts.append('<div class="em-abs em-spbody" data-zone="speaker" data-shrink="1" style="%s;--k:%s">%s</div>'
                 % (_box(m, 600, w - 2 * m, 536), k, "".join(body)))
    cells = _fact_cells(data, lang, ("date", "time", "venue"))
    parts.append(_strip(data, lang, cells, _box(m, 1174, w - 2 * m)))
    parts.append("</section>")
    return _card(cid, "speaker", "%s.png" % cid, w, h, 1, "".join(parts),
                 ["title", "date_long", "time_range", "venue_name"], [])


# ---------------------------------------------------------------- programme card

def render_schedule(data: dict, theme: dict, lang: str, palette: str) -> dict:
    w, h, m = 1080, 1350, 72
    rows = data["schedule"]
    count = len(rows)
    if count <= 4:
        rt, rd, rp = 38, 24, 24
    elif count <= 6:
        rt, rd, rp = 33, 22, 17
    else:
        rt, rd, rp = 29, 20, 11
    word = i18n.label("programme", lang, data["labels"])
    big = int(150 * bucket(word, ((9, 1.0), (12, 0.84), (999, 0.66))))
    if lang != "en":
        big = int(big * 0.88)
    parts = [_open(cid="schedule", w=w, h=h, palette=palette, extra_cls="em-sc")]
    parts.append(_mast(data, lang, (m, 64, 936)))
    parts.append('<div class="em-abs" style="%s"><div class="em-big" data-t="heading" style="font-size:%dpx">%s</div>'
                 '<div class="em-evt" data-t="event"><span>%s</span><i>%s \u00b7 %s</i></div></div>'
                 % (_box(m, 196, 936), big, escape(word), escape(data["title"]), escape(data["date_short"]), escape(data["time_text"])))
    items = []
    for n, row in enumerate(rows):
        detail = ""
        who = "<i>%s</i>" % escape(row["speaker"]) if row["speaker"] else ""
        if row["detail"] or who:
            detail = '<p data-t="row-%d-detail">%s%s</p>' % (n, who, escape(row["detail"]))
        items.append('<div class="em-rw"><span class="em-tm" data-t="row-%d-time">%s</span><div><b data-t="row-%d">%s</b>%s</div></div>'
                     % (n, escape(row["time_text"]), n, escape(row["title"]), detail))
    parts.append('<div class="em-abs em-rows" data-zone="programme" data-shrink="1" style="%s;--rt:%dpx;--rd:%dpx;--rp:%dpx">%s</div>'
                 % (_box(m, 452, 936, 690), rt, rd, rp, "".join(items)))
    cells = _fact_cells(data, lang, ("date", "venue", "admission"))
    parts.append(_strip(data, lang, cells, _box(m, 1174, 936)))
    parts.append("</section>")
    facts = ["title", "date_long", "venue_name", "schedule_times"]
    return _card("schedule", "schedule", "schedule.png", w, h, 1, "".join(parts), facts, ["logo"] if data["has_logo"] else [])


# ---------------------------------------------------------------- deadline reminder

def render_deadline(data: dict, theme: dict, lang: str, palette: str) -> dict:
    w, h, m = 1080, 1080, 72
    reg = data["registration"]
    wide_day = len(reg["day_num"]) > 1
    mon_size = int(150 * bucket(reg["month"], ((5, 1.0), (7, 0.9), (9, 0.76), (999, 0.7))))
    if lang != "en":
        mon_size = 124
    parts = [_open("deadline-reminder", w, h, palette, "em-dl")]
    top = '%s' % _lab(data, lang, "closes")
    parts.append('<div class="em-abs em-mast" style="%s"><span class="em-bar"></span><span class="em-lab" data-t="masthead">%s</span>'
                 '<span class="em-lab em-mu" data-t="gap" style="margin-top:8px;letter-spacing:.08em;font-weight:500">%s</span></div>'
                 % (_box(m, 64, 936), top, escape(reg["gap_text"])))
    parts.append('<div class="em-abs em-day" data-t="day" style="left:%dpx;top:190px">%s</div>' % (m - 16, escape(reg["day_num"])))
    side_x = 716 if wide_day else 440
    clock_text = reg["clock"]
    tz_text = data["timezone"] if clock_text else ""
    side = '<span class="em-lab" data-t="weekday">%s</span>' % escape(reg["weekday"])
    if clock_text:
        side += '<span class="em-clock" data-t="deadline-time">%s</span><span class="em-lab em-tz em-mu" data-t="tz">%s</span>' % (
            escape(clock_text), escape(tz_text))
    parts.append('<div class="em-abs em-side" style="%s">%s</div>' % (_box(side_x, 236, w - m - side_x), side))
    parts.append('<div class="em-abs em-mon" data-t="month" style="left:%dpx;top:%dpx;font-size:%dpx">%s</div>'
                 % (m, 612, mon_size, escape(reg["month"])))
    cond = ""
    if data["condition"]:
        cond += '<p data-t="condition">%s</p>' % escape(data["condition"])
    if data["link"]:
        cond += '<span class="em-link" data-t="link">%s</span>' % escape(data["link"])
    if cond:
        parts.append('<div class="em-abs em-cond" data-zone="condition" data-shrink="1" style="%s">%s</div>'
                     % (_box(m, 796, 936, 164), cond))
    parts.append('<div class="em-abs em-dlfoot" style="%s"><em data-t="event">%s</em><span class="em-lab em-mu" data-t="event-date">%s \u00b7 %s</span></div>'
                 % (_box(m, 980, 936), escape(data["title"]), escape(data["date_short"]), escape(data["start_text"])))
    parts.append("</section>")
    facts = ["title", "deadline_day", "condition", "link"]
    return _card("deadline-reminder", "deadline", "deadline-reminder.png", w, h, 1, "".join(parts), facts, [])
