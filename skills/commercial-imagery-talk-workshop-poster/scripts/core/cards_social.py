"""Social and follow-up cards: speaker, agenda, deadline reminder, 9:16 story, 1:1 square, 16:9 banner."""

from __future__ import annotations

from . import i18n
from .cards import (band, column, conditions_block, date_block, open_card, speaker_face, title, top_bar)
from .typeset import esc


def _card(card_id: str, kind: str, filename: str, width: int, height: int, body: str) -> dict:
    return {"id": card_id, "kind": kind, "filename": filename, "width": width, "height": height,
            "scale": 1, "body_html": body}


def _event_strip(data: dict, view: dict, lang: str) -> str:
    """Compact band: what, when and where, then how to sign up."""
    when = "%s · %s" % (view["date_long"], view["time_line"])
    return ('<div class="band"><div class="cols" style="--n:2">%s%s</div></div>' % (
        column(view["kind"], view["title_plain"], when, data["venue"], key="event"),
        column(i18n.label("register_by", lang), view["deadline"], view["deadline_clock"], data["how"], key="reg")))


def render_speaker(index: int, data: dict, view: dict, theme: dict, lang: str) -> dict:
    speaker = data["speakers"][index]
    card_id = "speaker-%02d" % (index + 1)
    role = " · ".join(x for x in (speaker["role"], speaker["org"]) if x)
    label = "%s %02d" % (i18n.label("speaker", lang), index + 1)
    text = '<div><div class="kick" data-t="kick">%s</div>' % esc(label)
    text += title(speaker["name"], lang, 54.0, 2, 9.0, 4.6, tag="h2")
    if role:
        text += '<div class="rol" data-t="role">%s</div>' % esc(role)
    text += "</div>"
    mid = '<div class="sph">%s%s</div>' % (speaker_face(speaker, index, theme["palette"], "avl"), text)
    if speaker["bio"]:
        mid += '<p class="bio" data-t="bio">%s</p>' % esc(speaker["bio"])
    if speaker["topic"]:
        mid += ('<div class="ses"><span class="slab" data-t="slab">%s</span><p class="stx" data-t="topic">%s</p></div>'
                % (esc(i18n.label("session", lang)), esc(speaker["topic"])))
    body = (open_card(card_id, "speaker", 1080, 1350, theme, lang) + '<div class="pad">' + top_bar(data, view)
            + '<div class="mid">' + mid + "</div></div>" + _event_strip(data, view, lang) + "</div>")
    return _card(card_id, "speaker", card_id + "-4x5.png", 1080, 1350, body)


def render_agenda(data: dict, view: dict, theme: dict, lang: str) -> dict:
    rows = []
    for n, row in enumerate(data["agenda"]):
        clock = row["start"] + ("–" + row["end"] if row["end"] else "")
        who = '<div class="ags" data-t="ag-who-%d">%s</div>' % (n, esc(row["speaker"])) if row["speaker"] else ""
        rows.append('<li><span class="agt" data-t="ag-time-%d">%s</span><div><div class="agn" data-t="ag-title-%d">%s</div>%s</div></li>'
                    % (n, esc(clock), n, esc(row["title"]), who))
    kick = "%s · %s" % (i18n.label("agenda", lang), view["date_long"])
    body = (open_card("agenda", "agenda", 1080, 1350, theme, lang) + '<div class="pad">' + top_bar(data, view)
            + '<div class="mid"><div class="kick" data-t="kick">%s</div>' % esc(kick)
            + title(data["title"], lang, 94.0, 2, 7.4, 4.0, tag="h2")
            + '<ul class="ag">%s</ul></div></div>' % "".join(rows)
            + _event_strip(data, view, lang) + "</div>")
    return _card("agenda", "agenda", "agenda-4x5.png", 1080, 1350, body)


def render_deadline(data: dict, view: dict, theme: dict, lang: str) -> dict:
    clock = '<div class="dl2" data-t="dl-clock">%s</div>' % esc(view["deadline_clock"]) if view["deadline_clock"] else ""
    facts = []
    if data["fee"]:
        facts.append('<span data-t="fee"><b>%s</b>%s</span>' % (esc(i18n.label("fee", lang)), esc(data["fee"])))
    if data["capacity"]:
        facts.append('<span data-t="seats"><b>%s</b>%s</span>' % (esc(i18n.label("seats", lang)), esc(data["capacity"])))
    cta = '<span class="cta" data-t="cta">%s</span>' % esc(data["cta"]) if data["cta"] else ""
    strip = ('<div class="band"><div class="brow"><div><div class="lab" data-t="lab-how">%s</div>'
             '<div class="v1" data-t="how">%s</div><div class="v3" data-t="ev-when">%s · %s · %s</div></div>%s</div></div>'
             % (esc(i18n.label("how", lang)), esc(data["how"]), esc(view["date_long"]), esc(view["time_line"]),
                esc(data["venue"]), cta))
    body = (open_card("deadline", "deadline", 1080, 1350, theme, lang) + '<div class="pad">' + top_bar(data, view)
            + '<div class="mid"><div class="kick" data-t="kick">%s</div>' % esc(i18n.label("closes", lang))
            + '<div style="margin-top:calc(var(--u)*3.4)">' + date_block(view["dl_parts"], lang) + "</div>" + clock
            + title(data["title"], lang, 94.0, 2, 6.2, 3.8, tag="h2")
            + conditions_block(data, lang)
            + ('<div class="fx">%s</div>' % "".join(facts) if facts else "")
            + "</div></div>" + strip + "</div>")
    return _card("deadline", "deadline", "deadline-reminder-4x5.png", 1080, 1350, body)


def _rows(data: dict, view: dict, lang: str) -> str:
    money = " · ".join(x for x in (data["fee"], data["capacity"]) if x)
    rows = [
        (i18n.label("when", lang), view["date_long"], view["time_line"], "", "when"),
        (i18n.label("where", lang), data["venue"], "", data["address"], "where"),
        (i18n.label("register_by", lang), view["deadline"], view["deadline_clock"], money, "reg"),
    ]
    out = []
    for label, first, second, third, key in rows:
        cell = '<div class="v1" data-t="v1-%s">%s</div>' % (key, esc(first))
        if second:
            cell += '<div class="v2" data-t="v2-%s">%s</div>' % (key, esc(second))
        if third:
            cell += '<div class="v3" data-t="v3-%s">%s</div>' % (key, esc(third))
        out.append('<li><span class="lab" data-t="lab-%s">%s</span><div>%s</div></li>' % (key, esc(label), cell))
    return '<ul class="ir">%s</ul>' % "".join(out)


def _with_line(data: dict, lang: str) -> str:
    names = ", ".join(s["name"] for s in data["speakers"])
    return '<p class="wth" data-t="with"><b>%s</b>%s</p>' % (esc(i18n.label("with", lang)), esc(names))


def render_story(data: dict, view: dict, theme: dict, lang: str) -> dict:
    cta = '<span class="cta" data-t="cta">%s</span>' % esc(data["cta"]) if data["cta"] else ""
    sub = '<p class="sub" data-t="subtitle">%s</p>' % esc(data["subtitle"]) if data["subtitle"] else ""
    body = (open_card("story-9x16", "story", 1080, 1920, theme, lang, ' data-st="230" data-sb="290"')
            + '<div class="pad">' + top_bar(data, view)
            + '<div class="hero">' + date_block(view["parts"], lang) + "</div>"
            + '<div class="kick" data-t="kick">%s</div>' % esc(view["kick"])
            + title(data["title"], lang, 94.0, 5, 10.6, 5.4) + sub
            + _with_line(data, lang) + _rows(data, view, lang)
            + '<div class="cw">%s<span class="v2" data-t="how">%s</span></div>' % (cta, esc(data["how"]))
            + '<div class="sfz"></div></div></div>')
    return _card("story-9x16", "story", "story-9x16.png", 1080, 1920, body)


def render_square(data: dict, view: dict, theme: dict, lang: str) -> dict:
    body = (open_card("square-1x1", "square", 1080, 1080, theme, lang) + '<div class="pad">' + top_bar(data, view)
            + '<div class="hero">' + date_block(view["parts"], lang) + "</div>"
            + '<div class="kick" data-t="kick">%s</div>' % esc(view["kick"])
            + title(data["title"], lang, 94.0, 3, 8.2, 4.6)
            + "</div>" + band(data, view, lang, conditions=False, foot=False)
            + "</div>")
    return _card("square-1x1", "square", "square-1x1.png", 1080, 1080, body)


def render_banner(data: dict, view: dict, theme: dict, lang: str) -> dict:
    sub = '<p class="sub" data-t="subtitle">%s</p>' % esc(data["subtitle"]) if data["subtitle"] else ""
    body = (open_card("banner-16x9", "banner", 1920, 1080, theme, lang) + '<div class="pad"><div class="lft">'
            + top_bar(data, view) + '<div class="bm"><div class="kick" data-t="kick">%s</div>' % esc(view["kick"])
            + title(data["title"], lang, 104.0, 3, 10.4, 5.4) + sub + _with_line(data, lang) + "</div></div>"
            + '<div class="rgt">' + date_block(view["parts"], lang) + "</div></div>"
            + band(data, view, lang, conditions=False, how_column=True, foot=False)
            + "</div>")
    return _card("banner-16x9", "banner", "banner-16x9.png", 1920, 1080, body)
