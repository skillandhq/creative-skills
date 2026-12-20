"""Static HTML and CSS: bench, framed pages, numbered notes, caption bar, pointer, showcase overlays."""

from __future__ import annotations

from html import escape
from typing import Any

from .layout import BROWSER_BAR, DOT, PHONE_BEZEL, PLATE_PAD
from .tokens import CANVASES, hex_rgb, r

SVG_NS = "http" + "://www.w3.org/2000/svg"
BREAKS = {
    "en": "overflow-wrap:break-word;",
    "zh": "line-break:strict;overflow-wrap:anywhere;",
    "ja": "line-break:strict;overflow-wrap:anywhere;",
    "ko": "word-break:keep-all;overflow-wrap:break-word;",
}


def _px(value: float) -> str:
    text = ("%.2f" % value).rstrip("0").rstrip(".")
    return ("0" if text in ("", "-0") else text) + "px"


def _rgba(colour: str, alpha: float) -> str:
    red, green, blue = hex_rgb(colour)
    return "rgba(%d,%d,%d,%s)" % (red, green, blue, ("%.2f" % alpha).rstrip("0").rstrip("."))


def build_css(tk: dict, ratios: list, lang: str) -> str:
    """One stylesheet for plane items and screen overlays of the chosen style and canvases only."""
    u = "calc(var(--u)*%spx)"
    parts = [
        ".ct,.ct *,.ct-item,.ct-item *{box-sizing:border-box;margin:0;padding:0}",
        ".ct{--u:1;position:absolute;left:0;top:0;width:100%%;height:100%%;font-family:'ct-sans','ct-cjk',sans-serif;color:%s;%s}"
        % (tk["ink"], BREAKS[lang]),
        ".ct-bench{position:absolute;left:0;top:0;width:100%%;height:100%%;"
        "background:radial-gradient(120%% 85%% at 50%% 36%%,%s 0%%,%s 52%%,%s 100%%)}" % (tk["benchHi"], tk["bench"], tk["benchLo"]),
        ".ct-item{position:absolute;left:0;top:0;font-family:'ct-sans','ct-cjk',sans-serif}",
        ".ct-pf{position:absolute;background:%s;overflow:hidden;box-shadow:0 0 0 2.5px %s,0 34px 60px -18px %s,0 8px 18px -6px %s}"
        % (tk["frame"], tk["stroke"], tk["shadow"], tk["shadow"]),
        ".ct-browser{border-radius:16px}",
        ".ct-bar{position:absolute;left:0;top:0;right:0;height:%s;background:%s;border-bottom:2px solid %s;display:flex;"
        "align-items:center;padding:0 18px;gap:9px}" % (_px(BROWSER_BAR), tk["chrome"], tk["stroke"]),
        ".ct-bar i{width:11px;height:11px;border-radius:50%%;border:2px solid %s;display:block}" % tk["stroke"],
        ".ct-url{margin-left:14px;height:26px;line-height:25px;padding:0 16px;border-radius:13px;border:1.5px solid #9A9EA8;"
        "font:500 13px/25px 'ct-mono',monospace;color:#3C4049;background:#FFFFFF;white-space:nowrap;overflow:hidden;max-width:60%}",
        ".ct-shot{position:absolute;left:0;right:0;bottom:0;overflow:hidden;background:#FFFFFF}",
        ".ct-shot img{display:block;width:100%;height:100%}",
        ".ct-phone{border-radius:58px}",
        ".ct-phone .ct-shot{left:%s;right:%s;top:%s;bottom:%s;border-radius:44px;box-shadow:0 0 0 1.5px %s}"
        % (_px(PHONE_BEZEL), _px(PHONE_BEZEL), _px(PHONE_BEZEL), _px(PHONE_BEZEL), tk["strokeSoft"]),
        ".ct-island{position:absolute;left:50%%;top:%s;width:92px;height:22px;margin-left:-46px;border-radius:11px;background:%s}"
        % (_px(PHONE_BEZEL + 10), "#15171B"),
        ".ct-ring{position:absolute;border:3.5px solid %s;border-radius:16px;box-shadow:0 0 0 7px %s}"
        % (tk["accent"], _rgba(tk["accent"], 0.16)),
        ".ct-lead{position:absolute;height:3px;background:%s}" % tk["accent"],
        ".ct-dot{position:absolute;width:%s;height:%s;border-radius:50%%;background:%s;color:%s;text-align:center;"
        "font:700 30px/%s 'ct-mono',monospace;box-shadow:0 0 0 4px %s,0 8px 16px -4px %s}"
        % (_px(DOT), _px(DOT), tk["accent"], tk["onAccent"], _px(DOT), tk["frame"] if not tk["dark"] else tk["bench"], tk["shadow"]),
        ".ct-cap{position:absolute;display:flex;align-items:center;gap:%s;padding:%s %s;background:%s;border-radius:%s;"
        "box-shadow:0 0 0 %s %s,0 %s %s %s %s}"
        % (u % 26, u % 22, u % 30, tk["card"], u % 26, u % 1.5, tk["strokeSoft"], u % 18, u % 40, u % -14, tk["shadow"]),
        ".ct-num{flex:none;width:%s;height:%s;border-radius:50%%;background:%s;color:%s;text-align:center;"
        "font:700 %s/%s 'ct-mono',monospace}" % (u % 80, u % 80, tk["accent"], tk["onAccent"], u % 38, u % 80),
        ".ct-mark{flex:none;width:%s;height:%s;border-radius:%s;border:%s solid %s;color:%s;text-align:center;"
        "font:700 %s/%s 'ct-sans','ct-cjk',sans-serif}" % (u % 80, u % 80, u % 20, u % 2.5, tk["ink"], tk["ink"], u % 38, u % 75),
        ".ct-txt{flex:1 1 auto;min-width:0}",
        ".ct-t{font-weight:700;font-size:%s;line-height:1.22;letter-spacing:-0.005em}" % (u % 38),
        ".ct-n{font-weight:500;font-size:%s;line-height:1.34;color:%s;margin-top:%s}" % (u % 29, tk["muted"], u % 4),
        ".ct-side{flex:none;display:flex;align-items:center;gap:%s;padding-left:%s}" % (u % 9, u % 10),
        ".ct-side i{display:block;width:%s;height:%s;border-radius:50%%;border:%s solid %s}" % (u % 13, u % 13, u % 2, tk["strokeSoft"]),
        ".ct-side i.on{background:%s;border-color:%s;width:%s;border-radius:%s}" % (tk["accent"], tk["accent"], u % 30, u % 7),
        ".ct-chip{flex:none;font:500 %s/1 'ct-mono','ct-cjk',monospace;color:%s;border:%s solid %s;border-radius:%s;padding:%s %s;"
        "white-space:nowrap}" % (u % 23, tk["ink"], u % 1.5, tk["strokeSoft"], u % 22, u % 12, u % 18),
        ".ct-cur{position:absolute;left:50%%;top:50%%;width:%s;height:%s;overflow:visible}" % (u % 64, u % 64),
        ".ct-rip{position:absolute;left:50%%;top:50%%;width:%s;height:%s;margin:%s 0 0 %s;border-radius:50%%;border:%s solid %s}"
        % (u % 120, u % 120, u % -60, u % -60, u % 5, tk["accent"]),
        ".ct-h{position:absolute;font-weight:700;letter-spacing:-0.02em;line-height:1.04}",
        ".ct-p{position:absolute;font-weight:500;color:%s;line-height:1.35}" % tk["muted"],
        ".ct-mono{position:absolute;font:500 22px/1.2 'ct-mono','ct-cjk',monospace;color:%s}" % tk["muted"],
        ".ct-leg{position:absolute;display:flex;gap:26px;align-items:flex-start}",
        ".ct-leg .ct-num{width:66px;height:66px;font-size:32px;line-height:66px}",
        ".ct-leg .ct-t{font-size:40px}.ct-leg .ct-n{font-size:28px;margin-top:6px}",
        ".ct-cell{position:absolute;border-radius:22px;box-shadow:0 0 0 2.5px %s}" % tk["stroke"],
        ".ct-tag{position:absolute;display:flex;align-items:center;gap:14px}",
        ".ct-tag .ct-num{width:46px;height:46px;font-size:23px;line-height:46px}.ct-tag .ct-t{font-size:26px}",
    ]
    for ratio in ratios:
        cv = CANVASES[ratio]
        sz = cv["safeZone"]
        parts.append(".%s{--u:%s}" % (cv["cls"], cv["unit"]))
        if ratio == "16:9":
            parts.append(".c169 .ct-cap{left:%dpx;bottom:%dpx;max-width:1400px;min-width:720px}" % (sz["left"], sz["bottom"]))
        else:
            parts.append(".c916 .ct-cap{left:%dpx;right:%dpx;bottom:%dpx}" % (sz["left"], sz["right"], sz["bottom"]))
    return "\n".join(parts)


def bench(cls: str) -> str:
    return '<div class="ct-bench %s"></div>' % cls


def page_markup(frame: dict, page: dict) -> str:
    """One framed screenshot; the image itself is a slot bound on the user's computer."""
    box = "left:%s;top:%s;width:%s;height:%s" % (_px(PLATE_PAD), _px(PLATE_PAD), _px(frame["fw"]), _px(frame["fh"]))
    slot = '<img data-asset-id="page-%d" alt="">' % frame["index"]
    if frame["kind"] == "phone":
        inner = '<div class="ct-shot">%s</div><div class="ct-island"></div>' % slot
        return '<div class="ct-item"><div class="ct-pf ct-phone" style="%s">%s</div></div>' % (box, inner)
    bar = '<div class="ct-bar"><i></i><i></i><i></i>%s</div>' % (
        '<span class="ct-url">%s</span>' % escape(page["url"]) if page["url"] else "")
    inner = '%s<div class="ct-shot" style="top:%s">%s</div>' % (bar, _px(BROWSER_BAR), slot)
    return '<div class="ct-item"><div class="ct-pf ct-browser" style="%s">%s</div></div>' % (box, inner)


def note_markup(region: dict) -> str:
    """Outline, leader and numbered dot of one region, in the item's own coordinates."""
    bx, by = region["box"][0], region["box"][1]
    dot_x, dot_y = region["dot"][0] - bx, region["dot"][1] - by
    ring = "left:%s;top:%s;width:%s;height:%s" % (_px(region["x"] - bx - 6), _px(region["y"] - by - 6),
                                                   _px(region["w"] + 12), _px(region["h"] + 12))
    lead_left = dot_x + DOT / 2.0
    lead = "left:%s;top:%s;width:%s" % (_px(lead_left), _px(dot_y - 1.5), _px(max(0.0, region["x"] - bx - 6 - lead_left)))
    dot = "left:%s;top:%s" % (_px(dot_x - DOT / 2.0), _px(dot_y - DOT / 2.0))
    return ('<div class="ct-item"><div class="ct-ring" style="%s"></div><div class="ct-lead" style="%s"></div>'
            '<div class="ct-dot" style="%s">%d</div></div>' % (ring, lead, dot, region["index"]))


def _pips(active: int, total: int) -> str:
    return '<div class="ct-side">%s</div>' % "".join('<i class="on"></i>' if i == active else "<i></i>" for i in range(1, total + 1))


def caption_bar(cls: str, number: int, total: int, title: str, note: str) -> str:
    return ('<div class="ct %s"><div class="ct-cap" data-ct="cap"><div class="ct-num">%d</div><div class="ct-txt">'
            '<div class="ct-t" data-ct="title">%s</div><div class="ct-n" data-ct="note">%s</div></div>%s</div></div>'
            % (cls, number, escape(title), escape(note), _pips(number, total)))


def site_bar(cls: str, name: str, line: str, chip: str) -> str:
    mark = escape(name[:1].upper())
    second = '<div class="ct-n" data-ct="note">%s</div>' % escape(line) if line else ""
    return ('<div class="ct %s"><div class="ct-cap" data-ct="cap"><div class="ct-mark">%s</div><div class="ct-txt">'
            '<div class="ct-t" data-ct="title">%s</div>%s</div><div class="ct-chip" data-ct="chip">%s</div></div></div>'
            % (cls, mark, escape(name), second, escape(chip)))


def pointer(cls: str, tk: dict) -> str:
    path = "M2 2 L2 34 L11 26 L17 40 L23 37.5 L17 24 L29 24 Z"
    return ('<div class="ct %s"><svg class="ct-cur" xmlns="%s" viewBox="0 0 46 46"><path d="%s" fill="#111318" '
            'stroke="#FFFFFF" stroke-width="2.6" stroke-linejoin="round"/></svg></div>' % (cls, SVG_NS, path))


def ripple(cls: str) -> str:
    return '<div class="ct %s"><div class="ct-rip"></div></div>' % cls


def hero_overlay(job: dict, tk: dict, chip: str) -> str:
    site = job["site"]
    line = site["tagline"] or site["closing"]
    out = ['<div class="ct">']
    if site["url"]:
        out.append('<div class="ct-mono" style="left:110px;top:286px;font-size:26px;color:%s">%s</div>' % (tk["accent"], escape(site["url"])))
    out.append('<div class="ct-h" style="left:106px;top:344px;width:720px;font-size:%dpx" data-ct="title">%s</div>'
               % (118 if len(site["name"]) <= 9 else 84, escape(site["name"])))
    if line:
        out.append('<div class="ct-p" style="left:110px;top:560px;width:640px;font-size:40px" data-ct="note">%s</div>' % escape(line))
    out.append('<div class="ct-chip" style="position:absolute;left:110px;top:760px;font-size:26px;padding:16px 24px;'
               'border-radius:26px" data-ct="chip">%s</div></div>' % escape(chip))
    return "".join(out)


def map_overlay(job: dict, left: int, width: int) -> str:
    count = len(job["regions"])
    step = min(210, 860 // count)
    top = (1080 - step * count) // 2 + 8
    out = ['<div class="ct">']
    for i, region in enumerate(job["regions"]):
        out.append('<div class="ct-leg" style="left:%dpx;top:%dpx;width:%dpx"><div class="ct-num">%d</div><div class="ct-txt">'
                   '<div class="ct-t" data-ct="title">%s</div><div class="ct-n" data-ct="note">%s</div></div></div>'
                   % (left, top + i * step, width, region["index"], escape(region["title"]), escape(region["note"])))
    out.append("</div>")
    return "".join(out)


def cells_overlay(job: dict, cells: list) -> str:
    out = ['<div class="ct">']
    for cell, region in zip(cells, job["regions"]):
        out.append('<div class="ct-cell" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx"></div>' % tuple(cell))
        out.append('<div class="ct-tag" style="left:%dpx;top:%dpx;width:%dpx"><div class="ct-num">%d</div>'
                   '<div class="ct-t" data-ct="title">%s</div></div>'
                   % (cell[0] + 4, cell[1] + cell[3] + 20, cell[2] - 8, region["index"], escape(region["title"])))
    out.append("</div>")
    return "".join(out)


def kf(t: float, **values: Any) -> dict:
    out: dict[str, Any] = {"t": r(t, 3)}
    for key, value in values.items():
        out[key] = value if isinstance(value, str) else r(value, 3)
    return out
