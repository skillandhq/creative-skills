"""Kinetic Type style tokens: moods, canvases, safe zones, type metrics, labels (pure data)."""

from __future__ import annotations

from typing import Any

SKILL = "short-video-motion-kinetic-type-product-showcase"
PLAN_ID = "VID-049"
VERSION = "0.9.0"
MODE = "M4-HTML-SVG"

LANGS = ("en", "zh", "ja", "ko")
FPS_CHOICES = (30, 24)
MIN_DURATION = 15.0
MAX_DURATION = 30.0
MIN_BPM = 88.0
MAX_BPM = 152.0
DEFAULT_BPM = 120.0
MIN_SCENE_SEC = 1.5
MAX_FLASHES_PER_SEC = 3
MIN_LABEL_PX = 28
MIN_DISPLAY_CAP_PX = 54
MAX_POINTS = 4

# Canvas sizes and platform-UI safe margins (px). Text never leaves the safe box; photos may bleed.
RATIOS: dict[str, dict[str, Any]] = {
    "9:16": {"w": 1080, "h": 1920, "shape": "tall", "file": "9x16",
             "safe": {"top": 190, "right": 64, "bottom": 310, "left": 64}},
    "3:4": {"w": 1080, "h": 1440, "shape": "tall", "file": "3x4",
            "safe": {"top": 84, "right": 64, "bottom": 110, "left": 64}},
    "1:1": {"w": 1080, "h": 1080, "shape": "square", "file": "1x1",
            "safe": {"top": 64, "right": 64, "bottom": 64, "left": 64}},
    "16:9": {"w": 1920, "h": 1080, "shape": "wide", "file": "16x9",
             "safe": {"top": 64, "right": 96, "bottom": 72, "left": 96}},
}
DEFAULT_RATIOS = ("9:16", "1:1", "16:9")

# One signature style, three moods. `accent` carries the colour blocks, `ink`/`paper` the contrast pair.
MOODS: dict[str, dict[str, str]] = {
    "volt": {"name": "Volt", "ink": "#0B0B0C", "paper": "#F5F5EF", "accent": "#D7FF1F"},
    "blaze": {"name": "Blaze", "ink": "#140C0A", "paper": "#FFF4EA", "accent": "#FF4B1F"},
    "cobalt": {"name": "Cobalt", "ink": "#090C1E", "paper": "#F1F3FF", "accent": "#2B4BFF"},
}
DEFAULT_MOOD = "volt"

# Scene pattern in beats: compact keeps a 3-point film near 19 s at 120 bpm.
PATTERNS: dict[str, dict[str, int]] = {
    "compact": {"hook": 5, "name": 5, "point": 6, "price": 6, "end": 5},
    "extended": {"hook": 6, "name": 6, "point": 8, "price": 8, "end": 6},
}

# Advance widths in em for the display face (Anton) and the label face (Barlow Condensed SemiBold).
DISPLAY_ADV: dict[str, float] = {
    " ": 0.234, "!": 0.229, '"': 0.429, "#": 0.546, "$": 0.462, "%": 1.057, "&": 0.52, "'": 0.214,
    "(": 0.291, ")": 0.291, "*": 0.452, "+": 0.355, ",": 0.236, "-": 0.311, ".": 0.229, "/": 0.405,
    "0": 0.494, "1": 0.331, "2": 0.494, "3": 0.494, "4": 0.494, "5": 0.494, "6": 0.494, "7": 0.494,
    "8": 0.494, "9": 0.494, ":": 0.242, ";": 0.245, "<": 0.321, "=": 0.311, ">": 0.321, "?": 0.492,
    "@": 0.864, "A": 0.485, "B": 0.479, "C": 0.474, "D": 0.493, "E": 0.412, "F": 0.399, "G": 0.485,
    "H": 0.499, "I": 0.227, "J": 0.466, "K": 0.472, "L": 0.397, "M": 0.746, "N": 0.498, "O": 0.486,
    "P": 0.472, "Q": 0.494, "R": 0.477, "S": 0.461, "T": 0.396, "U": 0.474, "V": 0.469, "W": 0.712,
    "X": 0.484, "Y": 0.446, "Z": 0.41, "[": 0.318, "\\": 0.405, "]": 0.318, "^": 0.474, "_": 0.365,
    "`": 0.317, "a": 0.483, "b": 0.501, "c": 0.491, "d": 0.498, "e": 0.488, "f": 0.28, "g": 0.504,
    "h": 0.505, "i": 0.243, "j": 0.263, "k": 0.491, "l": 0.248, "m": 0.758, "n": 0.499, "o": 0.497,
    "p": 0.501, "q": 0.498, "r": 0.347, "s": 0.475, "t": 0.305, "u": 0.499, "v": 0.461, "w": 0.696,
    "x": 0.459, "y": 0.461, "z": 0.386, "{": 0.34, "|": 0.216, "}": 0.34, "~": 0.493,
    "\u20ac": 0.525, "\u00a3": 0.474, "\u00a5": 0.463, "\u20a9": 0.6, "\u00b0": 0.389, "\u00d7": 0.347,
    "\u00b7": 0.234, "\u2013": 0.311, "\u2014": 0.563, "\u2019": 0.232, "\u201c": 0.464,
    "\u201d": 0.463, "\u2026": 0.708, "\u00b1": 0.358, "\u2212": 0.355,
}
LABEL_ADV: dict[str, float] = {
    " ": 0.2, "!": 0.269, '"': 0.306, "#": 0.606, "$": 0.434, "%": 0.772, "&": 0.581, "'": 0.152,
    "(": 0.279, ")": 0.279, "*": 0.361, "+": 0.439, ",": 0.199, "-": 0.325, ".": 0.211, "/": 0.386,
    "0": 0.45, "1": 0.274, "2": 0.425, "3": 0.426, "4": 0.459, "5": 0.428, "6": 0.429, "7": 0.392,
    "8": 0.434, "9": 0.423, ":": 0.252, ";": 0.218, "<": 0.439, "=": 0.439, ">": 0.439, "?": 0.413,
    "@": 0.759, "A": 0.456, "B": 0.462, "C": 0.457, "D": 0.472, "E": 0.435, "F": 0.415, "G": 0.462,
    "H": 0.477, "I": 0.224, "J": 0.443, "K": 0.477, "L": 0.415, "M": 0.538, "N": 0.507, "O": 0.467,
    "P": 0.457, "Q": 0.455, "R": 0.461, "S": 0.434, "T": 0.452, "U": 0.478, "V": 0.471, "W": 0.665,
    "X": 0.46, "Y": 0.456, "Z": 0.406, "[": 0.33, "\\": 0.386, "]": 0.33, "^": 0.413, "_": 0.405,
    "`": 0.206, "a": 0.434, "b": 0.437, "c": 0.422, "d": 0.437, "e": 0.426, "f": 0.291, "g": 0.431,
    "h": 0.439, "i": 0.215, "j": 0.211, "k": 0.433, "l": 0.199, "m": 0.665, "n": 0.439, "o": 0.432,
    "p": 0.441, "q": 0.441, "r": 0.313, "s": 0.398, "t": 0.282, "u": 0.438, "v": 0.415, "w": 0.592,
    "x": 0.417, "y": 0.403, "z": 0.368, "{": 0.319, "|": 0.171, "}": 0.319, "~": 0.48,
    "\u20ac": 0.495, "\u00a3": 0.512, "\u00a5": 0.528, "\u20a9": 0.381, "\u00b0": 0.359, "\u00d7": 0.389,
    "\u00b7": 0.215, "\u2013": 0.377, "\u2014": 0.593, "\u2019": 0.165, "\u201c": 0.316,
    "\u201d": 0.316, "\u2026": 0.679, "\u00b1": 0.439, "\u2212": 0.439,
}
# Reference strings the local shell measures with the installed faces (number only, no font data).
FIT_PROBE = "HAMBURGEFONTSIV 0123456789"
WIDE_ADV = 1.0
HANGUL_ADV = 0.92
FALLBACK_ADV = 0.6

# Vertical box of the visible glyph body inside a line-height:1 line (fractions of font size).
LATIN_BOX = {"top": 0.0635, "height": 0.86, "baseline": 0.9235}
CJK_BOX = {"top": 0.065, "height": 0.955, "baseline": 0.9235}
LABEL_CAP = 0.7

CURRENCY_SYMBOL = {"USD": "$", "CNY": "\u00a5", "JPY": "\u00a5", "KRW": "\u20a9", "EUR": "\u20ac", "GBP": "\u00a3"}

LABELS: dict[str, dict[str, str]] = {
    "price": {"en": "PRICE", "zh": "\u552e\u4ef7", "ja": "\u4fa1\u683c", "ko": "\uac00\uaca9"},
    "was": {"en": "WAS", "zh": "\u539f\u4ef7", "ja": "\u901a\u5e38\u4fa1\u683c", "ko": "\uc815\uac00"},
    "save": {"en": "SAVE {amt}", "zh": "\u7acb\u7701 {amt}", "ja": "{amt} OFF", "ko": "{amt} \ud560\uc778"},
    "cta": {"en": "SHOP NOW", "zh": "\u7acb\u5373\u9009\u8d2d", "ja": "\u4eca\u3059\u3050\u30c1\u30a7\u30c3\u30af",
            "ko": "\uc9c0\uae08 \uad6c\ub9e4"},
    "render": {"en": "RENDERED IMAGE", "zh": "\u6548\u679c\u56fe", "ja": "\u30a4\u30e1\u30fc\u30b8\u753b\u50cf",
               "ko": "\uc5f0\ucd9c \uc774\ubbf8\uc9c0"},
}

SCENE_NAMES: dict[str, dict[str, str]] = {
    "hook": {"en": "Hook", "zh": "\u5f00\u573a\u94a9\u5b50", "ja": "\u30d5\u30c3\u30af", "ko": "\ud6c5"},
    "name": {"en": "Product reveal", "zh": "\u5546\u54c1\u4eae\u76f8", "ja": "\u5546\u54c1\u30ea\u30d3\u30fc\u30eb",
             "ko": "\uc81c\ud488 \uacf5\uac1c"},
    "point": {"en": "Selling point", "zh": "\u5356\u70b9", "ja": "\u30bb\u30fc\u30eb\u30b9\u30dd\u30a4\u30f3\u30c8",
              "ko": "\uc140\ub9c1 \ud3ec\uc778\ud2b8"},
    "price": {"en": "Price", "zh": "\u4ef7\u683c", "ja": "\u4fa1\u683c", "ko": "\uac00\uaca9"},
    "end": {"en": "End card", "zh": "\u7ed3\u5c3e\u5361", "ja": "\u30a8\u30f3\u30c9\u30ab\u30fc\u30c9",
            "ko": "\uc5d4\ub4dc \uce74\ub4dc"},
}

MOTION_NOTES: dict[str, dict[str, str]] = {
    "hook": {
        "en": "Words slam in on the beat (scale 3 to 1, mask rise); colour wipe closes the shot.",
        "zh": "\u5927\u5b57\u9010\u62cd\u7838\u5165\uff08\u7f29\u653e 3 \u5230 1\u3001\u906e\u7f69\u4e0a\u5347\uff09\uff0c\u8272\u5757\u64e6\u9664\u6536\u5c3e\u3002",
        "ja": "\u30d3\u30fc\u30c8\u3054\u3068\u306b\u6587\u5b57\u304c\u53e9\u304d\u8fbc\u307e\u308c\uff08\u62e1\u5927 3 \u304b\u3089 1\u3001\u30de\u30b9\u30af\u4e0a\u6607\uff09\u3001\u8272\u9762\u30ef\u30a4\u30d7\u3067\u7de0\u3081\u308b\u3002",
        "ko": "\ube44\ud2b8\ub9c8\ub2e4 \uae00\uc790\uac00 \ub0b4\ub9ac\uaf42\ud788\uace0(\ud655\ub300 3\uc5d0\uc11c 1, \ub9c8\uc2a4\ud06c \uc0c1\uc2b9) \uc0c9\uba74 \uc640\uc774\ud504\ub85c \ub9c8\ubb34\ub9ac.",
    },
    "name": {
        "en": "Photo shows through knocked-out letters, the colour block splits open, name plate slides in.",
        "zh": "\u7167\u7247\u4ece\u9542\u7a7a\u5927\u5b57\u4e2d\u900f\u51fa\uff0c\u8272\u5757\u4e0a\u4e0b\u88c2\u5f00\uff0c\u54c1\u540d\u724c\u6ed1\u5165\u3002",
        "ja": "\u629c\u304d\u6587\u5b57\u304b\u3089\u5199\u771f\u304c\u306e\u305e\u304d\u3001\u8272\u9762\u304c\u4e0a\u4e0b\u306b\u5272\u308c\u3001\u5546\u54c1\u540d\u30d7\u30ec\u30fc\u30c8\u304c\u6ed1\u308a\u8fbc\u3080\u3002",
        "ko": "\ub6ab\ub9b0 \uae00\uc790 \uc0ac\uc774\ub85c \uc0ac\uc9c4\uc774 \ube44\uce58\uace0, \uc0c9\uba74\uc774 \uc704\uc544\ub798\ub85c \uac08\ub77c\uc9c0\uba70 \uc81c\ud488\uba85 \ud50c\ub808\uc774\ud2b8\uac00 \ub4e4\uc5b4\uc628\ub2e4.",
    },
    "point-wall": {
        "en": "Stat slams in, headline rises line by line, photo band wipes open between the type.",
        "zh": "\u6570\u5b57\u7838\u5165\uff0c\u6807\u9898\u9010\u884c\u5347\u8d77\uff0c\u7167\u7247\u6761\u5728\u5b57\u95f4\u64e6\u5f00\u3002",
        "ja": "\u6570\u5b57\u304c\u53e9\u304d\u8fbc\u307e\u308c\u3001\u898b\u51fa\u3057\u304c\u884c\u3054\u3068\u306b\u4e0a\u6607\u3001\u5199\u771f\u5e2f\u304c\u6587\u5b57\u306e\u9593\u3067\u958b\u304f\u3002",
        "ko": "\uc22b\uc790\uac00 \ub0b4\ub9ac\uaf42\ud788\uace0 \uc81c\ubaa9\uc774 \ud55c \uc904\uc529 \uc62c\ub77c\uc624\uba70 \uc0ac\uc9c4 \ub760\uac00 \uae00\uc790 \uc0ac\uc774\uc5d0\uc11c \uc5f4\ub9b0\ub2e4.",
    },
    "point-plates": {
        "en": "Full-bleed photo pushes in; headline plates fly in from both sides; stat badge springs up.",
        "zh": "\u6ee1\u5c4f\u7167\u7247\u7f13\u63a8\uff0c\u6807\u9898\u5b57\u724c\u5de6\u53f3\u98de\u5165\uff0c\u6570\u5b57\u5fbd\u7ae0\u5f39\u51fa\u3002",
        "ja": "\u5168\u9762\u5199\u771f\u304c\u3086\u3063\u304f\u308a\u5bc4\u308a\u3001\u898b\u51fa\u3057\u30d7\u30ec\u30fc\u30c8\u304c\u5de6\u53f3\u304b\u3089\u98db\u3073\u8fbc\u307f\u3001\u6570\u5b57\u30d0\u30c3\u30b8\u304c\u5f3e\u3080\u3002",
        "ko": "\uc804\uba74 \uc0ac\uc9c4\uc774 \ucc9c\ucc9c\ud788 \ub2e4\uac00\uc624\uace0 \uc81c\ubaa9 \ud50c\ub808\uc774\ud2b8\uac00 \uc591\ucabd\uc5d0\uc11c \ub0a0\uc544\ub4e4\uba70 \uc22b\uc790 \ubc30\uc9c0\uac00 \ud280\uc5b4\uc624\ub978\ub2e4.",
    },
    "point-split": {
        "en": "Split screen: photo wipes in on one half, giant type slams on the colour half.",
        "zh": "\u5206\u5c4f\uff1a\u7167\u7247\u5728\u4e00\u4fa7\u64e6\u5165\uff0c\u5927\u5b57\u5728\u8272\u5757\u4e00\u4fa7\u7838\u5165\u3002",
        "ja": "\u5206\u5272\u753b\u9762\uff1a\u7247\u5074\u306b\u5199\u771f\u304c\u30ef\u30a4\u30d7\u30a4\u30f3\u3001\u8272\u9762\u5074\u306b\u5927\u304d\u306a\u6587\u5b57\u304c\u53e9\u304d\u8fbc\u307e\u308c\u308b\u3002",
        "ko": "\ubd84\ud560 \ud654\uba74: \ud55c\ucabd\uc5d0 \uc0ac\uc9c4\uc774 \uc640\uc774\ud504\ub418\uace0 \uc0c9\uba74 \ucabd\uc5d0 \ud070 \uae00\uc790\uac00 \ub0b4\ub9ac\uaf42\ud78c\ub2e4.",
    },
    "price": {
        "en": "Price slams in at full width, product sticker springs, strike line draws, saving plate lands.",
        "zh": "\u4ef7\u683c\u6ee1\u5bbd\u7838\u5165\uff0c\u5546\u54c1\u5706\u8d34\u5f39\u51fa\uff0c\u5212\u7ebf\u753b\u51fa\uff0c\u7acb\u7701\u724c\u843d\u4e0b\u3002",
        "ja": "\u4fa1\u683c\u304c\u5e45\u3044\u3063\u3071\u3044\u306b\u53e9\u304d\u8fbc\u307e\u308c\u3001\u5546\u54c1\u30b9\u30c6\u30c3\u30ab\u30fc\u304c\u5f3e\u307f\u3001\u53d6\u6d88\u7dda\u304c\u5f15\u304b\u308c\u3001\u5272\u5f15\u30d7\u30ec\u30fc\u30c8\u304c\u7740\u5730\u3002",
        "ko": "\uac00\uaca9\uc774 \uc804\uccb4 \ud3ed\uc73c\ub85c \ub0b4\ub9ac\uaf42\ud788\uace0 \uc81c\ud488 \uc2a4\ud2f0\ucee4\uac00 \ud280\uc5b4\uc624\ub974\uba70 \ucde8\uc18c\uc120\uc774 \uadf8\uc5b4\uc9c0\uace0 \ud560\uc778 \ud50c\ub808\uc774\ud2b8\uac00 \ub0b4\ub824\uc549\ub294\ub2e4.",
    },
    "end": {
        "en": "Brand rises from a mask, call-to-action plate springs in, card holds still for the last beats.",
        "zh": "\u54c1\u724c\u540d\u4ece\u906e\u7f69\u5347\u8d77\uff0c\u884c\u52a8\u6309\u94ae\u5f39\u5165\uff0c\u7ed3\u5c3e\u5361\u9759\u6b62\u505c\u7559\u3002",
        "ja": "\u30d6\u30e9\u30f3\u30c9\u540d\u304c\u30de\u30b9\u30af\u304b\u3089\u4e0a\u6607\u3001CTA \u30d7\u30ec\u30fc\u30c8\u304c\u5f3e\u307f\u3001\u6700\u5f8c\u306f\u9759\u6b62\u3067\u898b\u305b\u308b\u3002",
        "ko": "\ube0c\ub79c\ub4dc\uba85\uc774 \ub9c8\uc2a4\ud06c\uc5d0\uc11c \uc62c\ub77c\uc624\uace0 CTA \ud50c\ub808\uc774\ud2b8\uac00 \ud280\uc5b4\uc624\ub974\uba70 \ub9c8\uc9c0\ub9c9\uc740 \uc815\uc9c0 \ud654\uba74.",
    },
}

DOC_STRINGS: dict[str, dict[str, str]] = {
    "storyboard": {"en": "Storyboard", "zh": "\u5206\u955c\u8868", "ja": "\u7d75\u30b3\u30f3\u30c6", "ko": "\uc2a4\ud1a0\ub9ac\ubcf4\ub4dc"},
    "audit": {"en": "Audit report", "zh": "\u5ba1\u8ba1\u62a5\u544a", "ja": "\u76e3\u67fb\u30ec\u30dd\u30fc\u30c8", "ko": "\uac10\uc0ac \ubcf4\uace0\uc11c"},
    "col_no": {"en": "No.", "zh": "\u955c\u53f7", "ja": "\u756a\u53f7", "ko": "\ubc88\ud638"},
    "col_time": {"en": "Time (s)", "zh": "\u65f6\u95f4\uff08\u79d2\uff09", "ja": "\u6642\u9593\uff08\u79d2\uff09", "ko": "\uc2dc\uac04(\ucd08)"},
    "col_dur": {"en": "Length (s)", "zh": "\u65f6\u957f\uff08\u79d2\uff09", "ja": "\u5c3a\uff08\u79d2\uff09", "ko": "\uae38\uc774(\ucd08)"},
    "col_beats": {"en": "Beats", "zh": "\u62cd\u6570", "ja": "\u62cd\u6570", "ko": "\ubc15\uc790"},
    "col_scene": {"en": "Shot", "zh": "\u955c\u5934", "ja": "\u30b7\u30e7\u30c3\u30c8", "ko": "\uc0f7"},
    "col_text": {"en": "On-screen text", "zh": "\u753b\u9762\u6587\u5b57", "ja": "\u753b\u9762\u30c6\u30ad\u30b9\u30c8", "ko": "\ud654\uba74 \ubb38\uad6c"},
    "col_photo": {"en": "Photo slot", "zh": "\u7167\u7247\u69fd\u4f4d", "ja": "\u5199\u771f\u30b9\u30ed\u30c3\u30c8", "ko": "\uc0ac\uc9c4 \uc2ac\ub86f"},
    "col_motion": {"en": "Motion", "zh": "\u52a8\u6548", "ja": "\u30e2\u30fc\u30b7\u30e7\u30f3", "ko": "\ubaa8\uc158"},
    "col_voice": {"en": "Voice-over or caption", "zh": "\u53e3\u64ad\u6216\u5b57\u5e55", "ja": "\u30ca\u30ec\u30fc\u30b7\u30e7\u30f3\u30fb\u5b57\u5e55", "ko": "\ub0b4\ub808\uc774\uc158\u00b7\uc790\ub9c9"},
    "col_hits": {"en": "Word hits (s)", "zh": "\u5b57\u8bcd\u5361\u70b9\uff08\u79d2\uff09", "ja": "\u6587\u5b57\u30d2\u30c3\u30c8\uff08\u79d2\uff09", "ko": "\ub2e8\uc5b4 \ud788\ud2b8(\ucd08)"},
    "summary": {"en": "Summary", "zh": "\u6982\u89c8", "ja": "\u6982\u8981", "ko": "\uac1c\uc694"},
    "guards": {"en": "Guards", "zh": "\u5b88\u536b\u68c0\u67e5", "ja": "\u30ac\u30fc\u30c9", "ko": "\uac00\ub4dc \uc810\uac80"},
    "claims": {"en": "Claims and their basis", "zh": "\u5356\u70b9\u6570\u636e\u4e0e\u4f9d\u636e", "ja": "\u8a34\u6c42\u3068\u6839\u62e0", "ko": "\uc8fc\uc7a5\uacfc \uadfc\uac70"},
    "pricing": {"en": "Price check", "zh": "\u4ef7\u683c\u6838\u5bf9", "ja": "\u4fa1\u683c\u30c1\u30a7\u30c3\u30af", "ko": "\uac00\uaca9 \uc810\uac80"},
    "canvases": {"en": "Canvases", "zh": "\u753b\u5e45", "ja": "\u30ad\u30e3\u30f3\u30d0\u30b9", "ko": "\uce94\ubc84\uc2a4"},
    "notes": {"en": "Notes before you post", "zh": "\u53d1\u5e03\u524d\u8bf7\u6ce8\u610f", "ja": "\u6295\u7a3f\u524d\u306e\u78ba\u8a8d", "ko": "\uac8c\uc2dc \uc804 \ud655\uc778"},
    "note_real": {
        "en": "Photos are placed as supplied: cropped and scaled only, never recoloured or redrawn.",
        "zh": "\u7167\u7247\u6309\u539f\u6837\u4f7f\u7528\uff1a\u53ea\u88c1\u5207\u548c\u7f29\u653e\uff0c\u4e0d\u6539\u8272\u3001\u4e0d\u91cd\u7ed8\u3002",
        "ja": "\u5199\u771f\u306f\u652f\u7d66\u3055\u308c\u305f\u307e\u307e\u4f7f\u7528\uff1a\u30c8\u30ea\u30df\u30f3\u30b0\u3068\u62e1\u5927\u7e2e\u5c0f\u306e\u307f\u3067\u3001\u8272\u5909\u66f4\u3084\u63cf\u304d\u76f4\u3057\u306f\u3057\u307e\u305b\u3093\u3002",
        "ko": "\uc0ac\uc9c4\uc740 \uc81c\uacf5\ub41c \uadf8\ub300\ub85c \uc0ac\uc6a9: \uc790\ub974\uae30\uc640 \ud06c\uae30 \uc870\uc815\ub9cc \ud558\uba70 \uc0c9\uc744 \ubc14\uafb8\uac70\ub098 \ub2e4\uc2dc \uadf8\ub9ac\uc9c0 \uc54a\uc2b5\ub2c8\ub2e4.",
    },
    "note_audio_silent": {
        "en": "The film is silent by default. Add only your own or properly licensed audio.",
        "zh": "\u6210\u7247\u9ed8\u8ba4\u9759\u97f3\u3002\u53ea\u6dfb\u52a0\u4f60\u81ea\u5df1\u7684\u6216\u5df2\u83b7\u5546\u7528\u6388\u6743\u7684\u97f3\u9891\u3002",
        "ja": "\u6620\u50cf\u306f\u65e2\u5b9a\u3067\u7121\u97f3\u3067\u3059\u3002\u81ea\u4f5c\u307e\u305f\u306f\u5546\u7528\u30e9\u30a4\u30bb\u30f3\u30b9\u6e08\u307f\u306e\u97f3\u6e90\u306e\u307f\u8ffd\u52a0\u3057\u3066\u304f\u3060\u3055\u3044\u3002",
        "ko": "\uc601\uc0c1\uc740 \uae30\ubcf8 \ubb34\uc74c\uc785\ub2c8\ub2e4. \uc9c1\uc811 \ub9cc\ub4e0 \uc74c\uc6d0\uc774\ub098 \uc0c1\uc5c5\uc6a9 \ub77c\uc774\uc120\uc2a4\uac00 \uc788\ub294 \uc74c\uc6d0\ub9cc \ucd94\uac00\ud558\uc138\uc694.",
    },
    "note_audio_user": {
        "en": "Audio track supplied by you; you confirmed the commercial licence.",
        "zh": "\u97f3\u8f68\u7531\u4f60\u63d0\u4f9b\uff0c\u4f60\u5df2\u786e\u8ba4\u5546\u7528\u6388\u6743\u3002",
        "ja": "\u97f3\u58f0\u30c8\u30e9\u30c3\u30af\u306f\u3042\u306a\u305f\u304c\u7528\u610f\u3057\u3001\u5546\u7528\u30e9\u30a4\u30bb\u30f3\u30b9\u3092\u78ba\u8a8d\u6e08\u307f\u3067\u3059\u3002",
        "ko": "\uc624\ub514\uc624 \ud2b8\ub799\uc740 \uc0ac\uc6a9\uc790\uac00 \uc81c\uacf5\ud588\uc73c\uba70 \uc0c1\uc5c5\uc6a9 \ub77c\uc774\uc120\uc2a4\ub97c \ud655\uc778\ud588\uc2b5\ub2c8\ub2e4.",
    },
    "note_platform": {
        "en": "Marketplace video rules change; check the platform's current spec before upload. You publish by hand.",
        "zh": "\u7535\u5546\u4e3b\u56fe\u89c6\u9891\u89c4\u8303\u4ee5\u5e73\u53f0\u6700\u65b0\u8bf4\u660e\u4e3a\u51c6\uff0c\u4e0a\u4f20\u524d\u8bf7\u6838\u5bf9\u3002\u7531\u4f60\u624b\u52a8\u53d1\u5e03\u3002",
        "ja": "EC \u30e2\u30fc\u30eb\u306e\u52d5\u753b\u898f\u5b9a\u306f\u5909\u308f\u308a\u307e\u3059\u3002\u30a2\u30c3\u30d7\u30ed\u30fc\u30c9\u524d\u306b\u6700\u65b0\u4ed5\u69d8\u3092\u78ba\u8a8d\u3057\u3066\u304f\u3060\u3055\u3044\u3002\u6295\u7a3f\u306f\u624b\u52d5\u3067\u3059\u3002",
        "ko": "\ub9c8\ucf13\ud50c\ub808\uc774\uc2a4 \uc601\uc0c1 \uaddc\uc815\uc740 \ubc14\ub01d\ub2c8\ub2e4. \uc5c5\ub85c\ub4dc \uc804 \ucd5c\uc2e0 \uc0ac\uc591\uc744 \ud655\uc778\ud558\uc138\uc694. \uac8c\uc2dc\ub294 \uc9c1\uc811 \ud569\ub2c8\ub2e4.",
    },
}


def label(key: str, lang: str) -> str:
    table = LABELS.get(key) or DOC_STRINGS.get(key) or {}
    return table.get(lang) or table.get("en") or key
