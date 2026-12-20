"""Static scene markup (HTML/CSS/SVG, no scripts) and the per-frame timeline of one ratio."""

from __future__ import annotations

from html import escape

from .layout import layout_scene
from .motion import bar_track, cut_track, line_track, row_track, tile_track
from .textfit import strip_marks
from .tokens import FONT_STACKS, MOODS, RATIOS


def build_css(mood: str, lang: str) -> str:
    """Only the chosen mood and language are baked into the style sheet."""
    fonts = FONT_STACKS[lang]
    rules = []
    for k, tone in enumerate(MOODS[mood]["tones"]):
        rules.append(".t%d{--bg:%s;--fg:%s;--em:%s;--dim:%s}" % (k, tone["bg"], tone["fg"], tone["em"], tone["dim"]))
    cjk = lang != "en"
    rules += [
        ".kb,.kc{position:absolute;left:0;top:0;right:0;bottom:0}",
        ".kb{background:var(--bg);color:var(--fg);font-family:%s}" % fonts["text"],
        ".tr,.fl{position:absolute;height:6px}.tr{background:var(--dim);opacity:.45}.fl{background:var(--fg)}",
        ".mt{position:absolute;display:flex;justify-content:space-between;align-items:baseline;"
        "font-weight:600;letter-spacing:%s;text-transform:uppercase;white-space:nowrap;"
        "font-variant-numeric:tabular-nums}" % ("0.06em" if cjk else "0.12em"),
        ".mt b{font-weight:600;color:var(--em)}.mt i{font-style:normal;opacity:.72}",
        ".ln{position:absolute;overflow:visible;fill:var(--fg);font-family:%s;font-weight:900}" % fonts["display"],
        ".ln text{white-space:pre;font-kerning:normal}",
        ".ln .em{fill:var(--em);font-family:%s;%s}" % (
            fonts["em"], "font-weight:900" if cjk else "font-weight:400;font-style:italic"),
        ".ti{position:absolute;overflow:hidden;box-sizing:border-box;border:5px solid var(--fg);background:var(--fg)}",
        ".ti img{display:block;width:100%;height:100%;object-fit:cover;object-position:50% 50%}",
        ".pt{position:absolute;display:flex;align-items:flex-start;color:var(--fg);font-family:%s;"
        "font-weight:600;line-height:1.2;%s}" % (
            fonts["text"],
            "word-break:keep-all;overflow-wrap:break-word" if lang == "ko"
            else ("line-break:strict;overflow-wrap:anywhere" if cjk else "overflow-wrap:break-word")),
        ".pt i{flex:none;height:.14em;margin-top:.53em;background:var(--em)}.pt span{display:block}",
        ".ur{position:absolute;display:flex;align-items:center;color:var(--fg);font-family:%s;font-weight:700;"
        "white-space:nowrap;font-variant-numeric:tabular-nums}" % fonts["text"],
        ".ur span{display:block;border:4px solid var(--fg);border-radius:999px;padding:.34em .9em .38em;line-height:1}",
        ".nt{position:absolute;color:var(--fg);opacity:.74;font-family:%s;font-weight:600;line-height:1.35}"
        % fonts["text"],
    ]
    return "".join(rules)


def _px(value: float) -> str:
    text = "%.1f" % value
    return text[:-2] if text.endswith(".0") else text


def _line_svg(line: dict, tone: int, lang: str) -> str:
    size = line["size"]
    latin = lang == "en"
    base = size * (0.725 if latin else 0.86)
    parts = []
    for run in line["runs"]:
        text = escape(run["t"], quote=False)
        if run["em"]:
            parts.append('<tspan class="em"%s>%s</tspan>' % (
                ' font-size="%s"' % _px(size * 0.86) if latin else "", text))
        else:
            parts.append(text)
    fit = ' textLength="%s" lengthAdjust="spacingAndGlyphs"' % _px(line["w"]) if line["flush"] else ""
    return ('<svg class="ln t%d" style="left:%spx;top:%spx" width="%s" height="%s" viewBox="0 0 %s %s">'
            '<text x="0" y="%s" font-size="%s"%s>%s</text></svg>') % (
        tone, _px(line["x"]), _px(line["y"]), _px(line["w"]), _px(line["h"]), _px(line["w"]), _px(line["h"]),
        _px(base), _px(size), fit, "".join(parts))


def _bg_html(geo: dict, scene: dict, tone: int, index: int, count: int, brand: str) -> str:
    left = "<b>%02d</b> <i>/ %02d</i>" % (index + 1, count)
    if scene["kicker"]:
        left += " &#160; %s" % escape(scene["kicker"], quote=False)
    return ('<div class="kb t%d"><div class="tr" style="left:%dpx;top:%dpx;width:%dpx"></div>'
            '<div class="mt" style="left:%dpx;top:%dpx;width:%dpx;font-size:%dpx"><span>%s</span><span>%s</span></div>'
            '</div>') % (tone, geo["x0"], geo["barY"], geo["inner"], geo["x0"], geo["metaY"], geo["inner"],
                         geo["meta"], left, escape(brand, quote=False))


def build_timeline(job: dict, clocks: list, ratio: str) -> tuple:
    """Return (timeline, text manifest, layout notes, errors) for one frame ratio."""
    frame = RATIOS[ratio]
    width, height = frame["w"], frame["h"]
    lang = job["lang"]
    tones = MOODS[job["mood"]]["tones"]
    count = len(job["scenes"])
    scenes, manifest, notes, errors = [], [], [], []
    for index, (scene, clock) in enumerate(zip(job["scenes"], clocks)):
        geo, problems = layout_scene(scene, ratio, lang)
        errors += problems
        tone = index % 3
        last = index == count - 1
        layers = []
        bar = {"x": geo["x0"], "y": geo["barY"], "w": geo["inner"], "h": 6}
        layers.append({"id": "bar", "html": '<div class="fl t%d" style="left:%dpx;top:%dpx;width:%dpx"></div>' % (
            tone, bar["x"], bar["y"], bar["w"]), "keyframes": bar_track(bar, index, count, clock["length"], width)})
        if geo["tile"]:
            tile = geo["tile"]
            layers.append({
                "id": "tile",
                "html": '<div class="ti t%d" style="left:%spx;top:%spx;width:%spx;height:%spx">'
                        '<img data-asset-id="%s" alt="%s"></div>' % (
                            tone, _px(tile["x"]), _px(tile["y"]), _px(tile["w"]), _px(tile["h"]),
                            scene["image"]["slot"], escape(scene["image"]["alt"], quote=True)),
                "keyframes": tile_track(tile, clock, last, width, height)})
        for k, line in enumerate(geo["lines"]):
            layers.append({"id": "line-%d" % (k + 1), "html": _line_svg(line, tone, lang),
                           "keyframes": line_track(line, k, len(geo["lines"]), clock, index, last, width, height)})
        shown = "".join(run["t"] for line in geo["lines"] for run in line["runs"])
        manifest.append({"scene": scene["id"], "source": scene["field"] + ".headline", "text": shown})
        for k, point in enumerate(geo["points"]):
            start = clock["points"][k]
            following = clock["points"][k + 1] if k + 1 < len(clock["points"]) else None
            layers.append({
                "id": "point-%d" % (k + 1),
                "html": '<div class="pt t%d" style="left:%spx;top:%spx;width:%spx;font-size:%dpx">'
                        '<i style="width:%dpx;margin-right:%dpx"></i><span>%s</span></div>' % (
                            tone, _px(point["x"]), _px(point["y"]), _px(point["w"]), point["size"],
                            round(point["indent"] * 0.58), round(point["indent"] * 0.42),
                            escape(point["text"], quote=False)),
                "keyframes": row_track(point, start, following, clock, last, width, height)})
            manifest.append({"scene": scene["id"], "source": "%s.points[%d]" % (scene["field"], k),
                             "text": point["text"]})
        for row in geo["extra"]:
            start = clock["url"] if clock["url"] is not None else clock["head"] + 0.6
            if row["kind"] == "url":
                markup = '<div class="ur t%d" style="left:%spx;top:%spx;height:%spx;font-size:%dpx"><span>%s</span></div>' % (
                    tone, _px(row["x"]), _px(row["y"]), _px(row["h"]), row["size"], escape(row["text"], quote=False))
            else:
                start += 0.3
                markup = '<div class="nt t%d" style="left:%spx;top:%spx;width:%spx;font-size:%dpx">%s</div>' % (
                    tone, _px(row["x"]), _px(row["y"]), _px(row["w"]), row["size"], escape(row["text"], quote=False))
            layers.append({"id": row["kind"], "html": markup,
                           "keyframes": row_track(row, start, None, clock, last, width, height)})
            manifest.append({"scene": scene["id"], "source": "closing." + row["kind"], "text": row["text"]})
        if index:
            layers.append({"id": "cut", "html": '<div class="kc" style="background:%s"></div>' % tones[(index - 1) % 3]["bg"],
                           "keyframes": cut_track(index)})
        scenes.append({"id": scene["id"], "start": clock["start"], "end": clock["end"],
                       "bgHtml": _bg_html(geo, scene, tone, index, count, job["brand"]), "layers": layers})
        notes.append({"scene": scene["id"], "headlineLines": len(geo["lines"]),
                      "headlineMinPx": geo["headMin"], "pointPx": frame["point"],
                      "tile": None if not geo["tile"] else [round(geo["tile"]["w"]), round(geo["tile"]["h"])]})
    timeline = {
        "key": frame["key"], "ratio": ratio, "width": width, "height": height, "fps": job["fps"],
        "duration": clocks[-1]["end"], "background": tones[0]["bg"], "safeZone": dict(frame["safe"]),
        "minTypePx": frame["minType"], "scenes": scenes,
    }
    return timeline, manifest, notes, errors


def plain_headline(scene: dict) -> str:
    return strip_marks(scene["headline"])
