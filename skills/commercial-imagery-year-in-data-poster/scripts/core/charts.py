"""Static SVG chart builders: zero-based monthly columns, share ring and milestone ruler.

All geometry is plain arithmetic on the checked figures. Bars always start at 0 and scale linearly;
ring segments use a normalised path length so no trigonometry is involved.
"""

from __future__ import annotations

from html import escape

from .tokens import MONTHS, MONTHS_SHORT


def num(value: float) -> str:
    """Fixed two-decimal text with trailing zeros removed (stable across platforms)."""
    text = "%.2f" % value
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def columns_svg(monthly: dict, lang: str, w: float, h: float, compact: bool = False) -> str:
    texts = monthly["texts"]
    ticks = monthly["ticks"]
    axis_max = float(monthly["axis_max"])
    tick_fs = 12.0
    gutter = 0.6 * tick_fs * max(len(t["text"]) for t in ticks) + 14
    plot_w = w - gutter
    slot = plot_w / 12.0
    bar_w = slot * 0.6
    longest = max(len(t) for t in texts)
    value_fs = min(13.5, (slot - 3) / (0.6 * longest))
    vertical = value_fs < 9.0
    if vertical:
        value_fs = 11.0
        top = 0.6 * value_fs * longest + 14
    else:
        top = value_fs + 14
    bottom = 28.0
    y0, y1 = top, h - bottom
    plot_h = y1 - y0
    out = ['<svg class="cols" viewBox="0 0 %s %s" width="100%%" height="100%%" role="img" aria-label="%s">' % (
        num(w), num(h), escape(monthly["label"], quote=True))]
    for tick in ticks:
        y = y1 - plot_h * float(tick["value"]) / axis_max
        zero = float(tick["value"]) == 0
        out.append('<line class="%s" x1="%s" y1="%s" x2="%s" y2="%s"/>' % (
            "ax" if zero else "gr", num(gutter), num(y), num(w), num(y)))
        out.append('<text class="tk" x="%s" y="%s" font-size="%s" text-anchor="end">%s</text>' % (
            num(gutter - 8), num(y + 4), num(tick_fs), escape(tick["text"])))
    avg_y = y1 - plot_h * float(monthly["average"]) / axis_max
    out.append('<line class="avg" x1="%s" y1="%s" x2="%s" y2="%s"/>' % (num(gutter), num(avg_y), num(w), num(avg_y)))
    for i, value in enumerate(monthly["values"]):
        peak = i == monthly["peak"]
        bar_h = plot_h * float(value) / axis_max
        x = gutter + slot * i + (slot - bar_w) / 2
        cx = gutter + slot * (i + 0.5)
        if bar_h > 0:
            out.append('<rect class="%s" x="%s" y="%s" width="%s" height="%s"/>' % (
                "bp" if peak else "b", num(x), num(y1 - bar_h), num(bar_w), num(bar_h)))
        cls = "vp" if peak else "v"
        if vertical:
            out.append('<text class="%s" font-size="%s" transform="translate(%s %s) rotate(-90)">%s</text>' % (
                cls, num(value_fs), num(cx + value_fs * 0.35), num(y1 - bar_h - 6), escape(texts[i])))
        else:
            out.append('<text class="%s" x="%s" y="%s" font-size="%s" text-anchor="middle">%s</text>' % (
                cls, num(cx), num(y1 - bar_h - 7), num(value_fs), escape(texts[i])))
        out.append('<text class="%s" x="%s" y="%s" font-size="13" text-anchor="middle">%s</text>' % (
            "mop" if peak else "mo", num(cx), num(y1 + 19), escape(MONTHS[lang][i])))
    out.append("</svg>")
    return "".join(out)


def ring_svg(items: list, colours: list, title: str) -> str:
    """Donut on a 200-unit box. Segment length = fraction x 1000 on a normalised path."""
    gap = 5.0 if len(items) > 1 else 0.0
    out = ['<svg class="ring" viewBox="0 0 200 200" width="100%%" height="100%%" role="img" aria-label="%s">' % escape(title, quote=True)]
    out.append('<circle class="rt" cx="100" cy="100" r="76" fill="none" stroke-width="34"/>')
    offset = 0.0
    for i, item in enumerate(items):
        length = float(item["fraction"]) * 1000.0
        dash = max(length - gap, 0.6)
        out.append(
            '<circle cx="100" cy="100" r="76" fill="none" stroke="%s" stroke-width="34" pathLength="1000" '
            'stroke-dasharray="%s 1000" stroke-dashoffset="%s" transform="rotate(-90 100 100)"/>' % (
                colours[i % len(colours)], num(dash), num(-(offset + gap / 2))))
        offset += length
    out.append("</svg>")
    return "".join(out)


def ruler_svg(milestones: list, lang: str, w: float, h: float, anchors: list) -> str:
    """Twelve-month ruler with a dot at each milestone date and a straight leader to its text column."""
    line_y = 22.0
    out = ['<svg class="ruler" viewBox="0 0 %s %s" width="100%%" height="100%%" aria-hidden="true">' % (num(w), num(h))]
    out.append('<line class="rl" x1="0" y1="%s" x2="%s" y2="%s"/>' % (num(line_y), num(w), num(line_y)))
    for i in range(13):
        x = min(max(w * i / 12.0, 0.75), w - 0.75)
        out.append('<line class="rl" x1="%s" y1="%s" x2="%s" y2="%s"/>' % (num(x), num(line_y - 7), num(x), num(line_y)))
    for i in range(12):
        out.append('<text class="rm" x="%s" y="%s" font-size="11" text-anchor="middle">%s</text>' % (
            num(w * (i + 0.5) / 12.0), num(line_y - 10), escape(MONTHS_SHORT[lang][i])))
    for item, anchor in zip(milestones, anchors):
        x = w * item["position"]
        out.append('<line class="rc" x1="%s" y1="%s" x2="%s" y2="%s"/>' % (num(x), num(line_y), num(anchor), num(h)))
    for item in milestones:
        out.append('<circle class="rd" cx="%s" cy="%s" r="5.5"/>' % (num(w * item["position"]), num(line_y)))
    out.append("</svg>")
    return "".join(out)
