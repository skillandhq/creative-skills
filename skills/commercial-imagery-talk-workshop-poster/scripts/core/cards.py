"""Shared card parts and the two print posters (A-series and 3:4)."""

from __future__ import annotations

from . import i18n
from .art import art_use, avatar
from .css import unit
from .typeset import esc, fit_size, plain_title, title_markup

ART_BOX = {
    # style -> card kind -> (left, top, size) in card units
    "marquee": {"poster": (14, -26, 124), "speaker": (44, -28, 110), "agenda": (51, -28, 100),
                "deadline": (30, -30, 120), "story": (10, -8, 130), "square": (50, -26, 100), "banner": (96, -50, 150)},
    "lecture-hall": {"poster": (8, 0, 100), "speaker": (28, 0, 80), "agenda": (38, 0, 70),
                     "deadline": (18, 0, 90), "story": (8, 14, 100), "square": (38, 0, 70), "banner": (92, 0, 100)},
}


def _disc(cx: float, cy: float, radius: float) -> tuple:
    """Box for the night-signal halftone disc (symbol centre 700,320; radius 300 of 1000)."""
    size = radius / 0.3
    return (round(cx - 0.7 * size, 1), round(cy - 0.32 * size, 1), round(size, 1))


ART_BOX["night-signal"] = {
    "poster": _disc(88, 25, 22), "speaker": _disc(98, 8, 20), "agenda": _disc(102, 4, 18),
    "deadline": _disc(86, 34, 21), "story": _disc(84, 47, 22), "square": _disc(90, 27, 18),
    "banner": _disc(160, 30, 25),
}


def view_model(data: dict, lang: str) -> dict:
    """Display strings derived once; facts from the brief are passed through unchanged."""
    day, dl_day = data["day"], data["dl_day"]
    time_line = "%s–%s" % (data["start"], data["end"])
    if data["timezone"]:
        time_line += " " + data["timezone"]
    deadline = i18n.date_long(dl_day, lang)
    deadline_clock = ""
    if data["dl_time"]:
        deadline_clock = data["dl_time"] + ((" " + data["timezone"]) if data["timezone"] else "")
    kick = [i18n.kind_label(data["kind"], lang)]
    kick += [x for x in (data["format"], data["language"]) if x]
    return {
        "date_long": i18n.date_long(day, lang), "parts": i18n.date_parts(day, lang),
        "dl_parts": i18n.date_parts(dl_day, lang), "time_line": time_line, "deadline": deadline,
        "deadline_clock": deadline_clock, "kick": " · ".join(kick),
        "kind": i18n.kind_label(data["kind"], lang), "title_plain": plain_title(data["title"]),
    }


def open_card(card_id: str, kind: str, width: int, height: int, theme: dict, lang: str, extra: str = "") -> str:
    left, top, size = ART_BOX[theme["id"]][kind]
    return ('<div class="card k-%s st-%s" data-card="%s" data-w="%d" data-h="%d"%s '
            'style="width:%dpx;height:%dpx;--u:%spx"><div class="artw">%s</div>'
            % (kind, theme["id"], card_id, width, height, extra, width, height,
               ("%.4f" % (width / (192.0 if kind == "banner" else 108.0))).rstrip("0").rstrip("."),
               art_use(left, top, size)))


def top_bar(data: dict, view: dict) -> str:
    logo = '<img class="logo" data-asset-id="logo" alt="">' if data["logo"] else ""
    name = data["series"] or data["org_name"]
    edition = '<span class="ed" data-t="edition">%s</span>' % esc(data["edition"]) if data["edition"] else ""
    return ('<div class="top"><div class="org">%s<span class="orgn" data-t="org">%s</span>%s</div>'
            '<span class="tag" data-t="tag">%s</span></div>' % (logo, esc(name), edition, esc(view["kind"])))


def date_block(parts: dict, lang: str) -> str:
    return ('<div class="dt"><span class="dd" data-t="day" data-deco="1">%s</span><span class="dm">'
            '<b data-t="month">%s</b><i data-t="weekday">%s</i><i data-t="year">%s</i></span></div>'
            % (esc(parts["day"]), esc(parts["month"]), esc(parts["weekday"]), esc(parts["year"])))


def title(text: str, lang: str, box: float, lines: int, largest: float, smallest: float, tag: str = "h1") -> str:
    size = fit_size(plain_title(text), box, lines, largest, smallest)
    return ('<%s class="ttl" data-t="title" data-fit="1" data-lines="%d" data-min="%s" style="font-size:%s">%s</%s>'
            % (tag, lines, smallest, unit(size), title_markup(text, lang, keep_em=box / size * 0.8), tag))


def speaker_face(speaker: dict, index: int, palette: dict, css_class: str) -> str:
    if speaker["portrait"]:
        return '<img class="%s ph" data-asset-id="portrait-%d" alt="">' % (css_class, index + 1)
    return avatar(speaker["name"], palette, css_class)


def speakers_row(data: dict, theme: dict) -> str:
    cells = []
    for n, speaker in enumerate(data["speakers"]):
        role = " · ".join(x for x in (speaker["role"], speaker["org"]) if x)
        role_html = '<div class="spr" data-t="sp-role-%d">%s</div>' % (n, esc(role)) if role else ""
        cells.append('<div class="sp">%s<div><div class="spn" data-t="sp-name-%d">%s</div>%s</div></div>'
                     % (speaker_face(speaker, n, theme["palette"], "av"), n, esc(speaker["name"]), role_html))
    grid = " g2" if len(cells) > 2 else ""
    return '<div class="spk%s">%s</div>' % (grid, "".join(cells))


def column(label: str, first: str, second: str = "", third: str = "", key: str = "") -> str:
    out = '<div class="col"><div class="lab" data-t="lab-%s">%s</div><div class="v1" data-t="v1-%s">%s</div>' % (key, esc(label), key, esc(first))
    if second:
        out += '<div class="v2" data-t="v2-%s">%s</div>' % (key, esc(second))
    if third:
        out += '<div class="v3" data-t="v3-%s">%s</div>' % (key, esc(third))
    return out + "</div>"


def info_columns(data: dict, view: dict, lang: str, with_how: bool = True) -> list:
    money = " · ".join(x for x in (data["fee"], data["capacity"]) if x)
    register_second = view["deadline_clock"]
    cols = [
        column(i18n.label("when", lang), view["date_long"], view["time_line"], key="when"),
        column(i18n.label("where", lang), data["venue"], "", data["address"], key="where"),
        column(i18n.label("register_by", lang), view["deadline"], register_second,
               " · ".join(x for x in (money, data["how"] if with_how else "") if x), key="reg"),
    ]
    return cols


def conditions_block(data: dict, lang: str) -> str:
    if not data["conditions"]:
        return ""
    items = "".join('<li data-t="cond-%d">%s</li>' % (n, esc(c)) for n, c in enumerate(data["conditions"]))
    one = " one" if len(data["conditions"]) < 2 or max(len(c) for c in data["conditions"]) > 52 else ""
    return ('<div class="cond"><div class="lab" data-t="lab-cond">%s</div><ul class="cl%s">%s</ul></div>'
            % (esc(i18n.label("conditions", lang)), one, items))


def footer(data: dict, lang: str) -> str:
    left = "%s %s" % (i18n.label("host", lang), data["org_name"])
    if data["partners"]:
        left += " · %s %s" % (i18n.label("partners", lang), ", ".join(data["partners"]))
    if data["org_contact"]:
        left += " · " + data["org_contact"]
    right = '<span data-t="demo">%s</span>' % esc(data["demo_note"]) if data["demo_note"] else ""
    return '<div class="foot"><span data-t="host">%s</span>%s</div>' % (esc(left), right)


def band(data: dict, view: dict, lang: str, conditions: bool = True, how_column: bool = False, foot: bool = True) -> str:
    cols = info_columns(data, view, lang, with_how=not how_column)
    if how_column:
        cols.append(column(i18n.label("how", lang), data["how"], "", "", key="how"))
    return ('<div class="band"><div class="cols" style="--n:%d">%s</div>%s%s</div>'
            % (len(cols), "".join(cols), conditions_block(data, lang) if conditions else "", footer(data, lang) if foot else ""))


def render_poster(card_id: str, filename: str, width: int, height: int, scale: int,
                  data: dict, view: dict, theme: dict, lang: str) -> dict:
    tall = height / float(width) > 1.38
    sub = '<p class="sub" data-t="subtitle">%s</p>' % esc(data["subtitle"]) if data["subtitle"] else ""
    body = (
        open_card(card_id, "poster", width, height, theme, lang)
        + '<div class="pad">' + top_bar(data, view)
        + '<div class="hero">' + date_block(view["parts"], lang) + "</div>"
        + '<div class="kick" data-t="kick">%s</div>' % esc(view["kick"])
        + title(data["title"], lang, 94.0, 4, 11.6 if tall else 10.6, 5.6)
        + sub + speakers_row(data, theme) + "</div>"
        + band(data, view, lang) + "</div>"
    )
    return {"id": card_id, "kind": "poster", "filename": filename, "width": width, "height": height,
            "scale": scale, "body_html": body}
