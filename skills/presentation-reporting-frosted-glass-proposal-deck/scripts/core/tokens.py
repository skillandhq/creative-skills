"""Frosted Glass style tokens: three moods, glass recipe, type scale, contrast maths.

Everything a slide needs to look like frosted glass is decided here: a dark gradient page,
soft-edged light orbs behind the content, and translucent panes with a hairline white rim and
a soft drop shadow. Colours are RRGGBB strings; alpha values are 0..1.
"""

from __future__ import annotations

SLIDE_W = 960.0
SLIDE_H = 540.0
MARGIN = 48.0
FONT_LATIN = "Noto Sans"
EA_FONTS = {"en": "Noto Sans SC", "zh": "Noto Sans SC", "ja": "Noto Sans JP", "ko": "Noto Sans KR"}
LANG_TAGS = {"en": "en-US", "zh": "zh-CN", "ja": "ja-JP", "ko": "ko-KR"}
VALID_MOODS = ("dusk", "aurora", "ember")
DEFAULT_MOOD = "dusk"
MIN_PT = 11.0

# Type scale in points: (size, smallest size the writer may shrink to).
TYPE = {
    "cover": (40.0, 28.0),
    "title": (27.0, 20.0),
    "lead": (14.0, 12.0),
    "h3": (15.0, 12.0),
    "body": (12.5, 11.0),
    "small": (11.0, 11.0),
    "kicker": (11.0, 11.0),
    "stat": (30.0, 20.0),
    "total": (34.0, 22.0),
    "num": (13.0, 11.0),
}

MOODS = {
    "dusk": {
        "label": "Dusk",
        "bg": ("1A1A5E", "3B2A96", "6E3BA8"),
        "angle": 50.0,
        "orbs": ("D83A93", "2E8BE6", "E8703A", "7A5BFF"),
        "orbAlpha": 0.58,
        "ink": "FFFFFF",
        "muted": "E3E4F8",
        "accent": "FFD08F",
        "accent2": "9BE4FF",
        "glass": ("FFFFFF", 0.105),
        "glassDeep": ("161448", 0.26),
        "rim": ("FFFFFF", 0.46),
        "shadow": ("07081F", 0.34),
        "rule": "8F8CC9",
        "chip": ("FFD08F", 0.20),
        "onAccent": "1B1740",
    },
    "aurora": {
        "label": "Aurora",
        "bg": ("052A3A", "0A5560", "1F3F98"),
        "angle": 40.0,
        "orbs": ("10A87C", "2A8CE8", "7DAE2B", "6A58F0"),
        "orbAlpha": 0.52,
        "ink": "FFFFFF",
        "muted": "DFF1F1",
        "accent": "A5F8D3",
        "accent2": "FFE08A",
        "glass": ("FFFFFF", 0.10),
        "glassDeep": ("04202C", 0.28),
        "rim": ("FFFFFF", 0.44),
        "shadow": ("020E15", 0.36),
        "rule": "6FA3AE",
        "chip": ("A5F8D3", 0.18),
        "onAccent": "062A30",
    },
    "ember": {
        "label": "Ember",
        "bg": ("2E0F3A", "6E1B52", "9A3A2C"),
        "angle": 55.0,
        "orbs": ("E8552F", "D2801C", "D0338A", "7A3FC8"),
        "orbAlpha": 0.48,
        "ink": "FFFFFF",
        "muted": "F6E4E6",
        "accent": "FFD98C",
        "accent2": "FFD3DE",
        "glass": ("FFFFFF", 0.10),
        "glassDeep": ("240A28", 0.28),
        "rim": ("FFFFFF", 0.44),
        "shadow": ("12040F", 0.36),
        "rule": "B98598",
        "chip": ("FFD98C", 0.18),
        "onAccent": "3A1226",
    },
}

# Orb arrangements per slide kind: (cx, cy, diameter, colour index, alpha factor, soft edge pt).
ORBS = {
    "cover": ((110, 70, 560, 0, 1.0, 96), (850, 470, 640, 1, 1.0, 96), (600, 40, 300, 2, 0.85, 70),
              (330, 520, 340, 3, 1.0, 70)),
    "a": ((60, 500, 460, 0, 0.9, 90), (880, 60, 520, 1, 0.9, 96), (520, 300, 300, 3, 0.7, 70)),
    "b": ((900, 480, 520, 0, 0.9, 96), (90, 60, 440, 3, 1.0, 90), (470, 560, 320, 2, 0.6, 70)),
    "c": ((480, -20, 520, 1, 0.8, 96), (40, 420, 380, 2, 0.7, 80), (940, 380, 420, 3, 1.0, 90)),
    "d": ((150, 130, 480, 1, 0.9, 96), (820, 520, 500, 2, 0.75, 96), (900, 40, 300, 0, 0.8, 70)),
    "close": ((480, 270, 700, 3, 0.9, 110), (120, 80, 420, 0, 0.9, 90), (860, 470, 460, 1, 0.9, 90),
              (760, 70, 260, 2, 0.8, 64)),
}


def _lin(channel: float) -> float:
    c = channel / 255.0
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def rgb(hex_rgb: str) -> tuple:
    return tuple(int(hex_rgb[i:i + 2], 16) for i in (0, 2, 4))


def to_hex(triple) -> str:
    return "".join("%02X" % max(0, min(255, int(round(v)))) for v in triple)


def mix(under: str, over: str, alpha: float) -> str:
    """Colour seen when `over` at `alpha` lies on `under`."""
    u, o = rgb(under), rgb(over)
    return to_hex(tuple(u[i] * (1.0 - alpha) + o[i] * alpha for i in range(3)))


def nudge(hex_rgb: str, index: int) -> str:
    """The same colour moved by a few steps in green and blue; distinct for index 0..95."""
    r, g, b = rgb(hex_rgb)
    dg, db = (index // 8) % 12, index % 8
    return to_hex((r, g - dg if g >= 128 else g + dg, b - db if b >= 128 else b + db))


def luminance(hex_rgb: str) -> float:
    r, g, b = rgb(hex_rgb)
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast(fg: str, bg: str) -> float:
    a, b = luminance(fg), luminance(bg)
    hi, lo = (a, b) if a >= b else (b, a)
    return (hi + 0.05) / (lo + 0.05)


def palette(mood: str) -> dict:
    m = MOODS[mood]
    return {
        "mood": mood, "bg": list(m["bg"]), "angle": m["angle"], "orbs": list(m["orbs"]), "orbAlpha": m["orbAlpha"],
        "ink": m["ink"], "muted": m["muted"], "accent": m["accent"], "accent2": m["accent2"],
        "glass": list(m["glass"]), "glassDeep": list(m["glassDeep"]), "rim": list(m["rim"]),
        "shadow": list(m["shadow"]), "rule": m["rule"], "chip": list(m["chip"]), "onAccent": m["onAccent"],
        "dark": True,
    }


def _strongest(index: int) -> float:
    return max([orb[4] for group in ORBS.values() for orb in group if orb[3] == index] or [0.0])


def contrast_report(mood: str) -> list:
    """Worst case for each text role: the lightest page stop under the centre of the most
    luminous orb at its strongest use, then (for text on a pane) under the smoked pane tint.
    Real slides are darker than this everywhere except at one orb centre."""
    m = MOODS[mood]
    page = max(m["bg"], key=luminance)
    worst = page
    for index, colour in enumerate(m["orbs"]):
        seen = mix(page, colour, m["orbAlpha"] * _strongest(index))
        if luminance(seen) > luminance(worst):
            worst = seen
    pane = mix(worst, m["glassDeep"][0], m["glassDeep"][1])
    rows = []
    for name, fg, bg, need in (
        ("title and footer text on the page", m["ink"], worst, 4.5),
        ("text on a pane", m["ink"], pane, 4.5),
        ("secondary text on a pane", m["muted"], pane, 4.5),
        ("accent figures on a pane", m["accent"], pane, 4.5),
        ("second accent on a pane", m["accent2"], pane, 4.5),
        ("label on an accent chip", m["onAccent"], m["accent"], 4.5),
    ):
        ratio = contrast(fg, bg)
        rows.append({"pair": name, "fg": fg, "bg": bg, "ratio": round(ratio, 2), "need": need, "pass": ratio >= need})
    return rows
