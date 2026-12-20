"""Design tokens for the Christmas Social Set (SOC-297): moods, canvases, market bundles, limits.

Art direction: "Wrapped". Every campaign image is treated as a wrapped parcel seen from above:
a flat paper ground with a tone-on-tone repeat, two wide ribbons that cross under a folded bow,
and a snow-white label card that carries the facts. Greeting images swap the parcel for one
large folded-and-cut paper snowflake on a paper disc. Flat colour, hard offset shadows, no
gradients, no outlines.
"""

from __future__ import annotations

SUPPORTED_LANGS = ("en", "zh", "ja", "ko")
SUPPORTED_MOODS = ("holly-red", "pine-green", "snow-paper")
SUPPORTED_KINDS = ("both", "campaign", "greeting")
SUPPORTED_MARKETS = ("global", "cn", "jp", "kr", "all")
SUPPORTED_GREETING_STYLES = ("christmas", "neutral")
SUPPORTED_CLAIMS = ("strict", "warn")
CAMPAIGN_TYPES = ("preorder", "hours", "offer")

SNOW = "#FAF5EA"
SNOW_SHADE = "#EDE4D0"
RED = "#C5222B"
RED_DEEP = "#A0161F"
GREEN = "#0E5A40"
GREEN_DEEP = "#08402D"
INK = "#1C1B18"
KRAFT = "#D9B98A"

# Each mood assigns the same three papers (red, green, snow) to different jobs.
MOODS = {
    "holly-red": {
        "id": "holly-red",
        "name": {"en": "Holly Red", "zh": "冬青红", "ja": "ホーリーレッド", "ko": "홀리 레드"},
        "campaign": {
            "ground": RED, "tone": RED_DEEP, "head": SNOW, "sub": "#FBE6DF",
            "ribbon": GREEN, "ribbon_light": "#17755A", "ribbon_deep": GREEN_DEEP, "ribbon_text": SNOW,
            "panel": SNOW, "panel_text": INK, "panel_muted": "#5F5A50", "panel_accent": RED_DEEP,
            "panel_rule": "#D8CDB6", "tag": SNOW, "tag_text": RED_DEEP, "flake": SNOW, "flake2": "#F3B9B0",
            "shadow": "#5E0A10", "brand": SNOW,
        },
        "greeting": {
            "ground": GREEN, "tone": GREEN_DEEP, "disc": RED, "flake": SNOW, "flake_scale": 1.0,
            "head": SNOW, "sub": "#DCEBDD", "strip": SNOW, "strip_text": GREEN_DEEP, "strip_muted": "#4F5B52",
            "small": "#F0C9A8", "small2": SNOW, "shadow": "#042519", "note": RED, "note_text": SNOW,
            "box_a": RED, "box_b": SNOW, "box_c": KRAFT, "box_ribbon_a": SNOW, "box_ribbon_b": RED, "box_ribbon_c": GREEN_DEEP,
        },
    },
    "pine-green": {
        "id": "pine-green",
        "name": {"en": "Pine Green", "zh": "松针绿", "ja": "パイングリーン", "ko": "파인 그린"},
        "campaign": {
            "ground": GREEN, "tone": GREEN_DEEP, "head": SNOW, "sub": "#DCEBDD",
            "ribbon": RED, "ribbon_light": "#DB3A41", "ribbon_deep": RED_DEEP, "ribbon_text": SNOW,
            "panel": SNOW, "panel_text": INK, "panel_muted": "#5F5A50", "panel_accent": GREEN,
            "panel_rule": "#D8CDB6", "tag": SNOW, "tag_text": GREEN_DEEP, "flake": SNOW, "flake2": "#9CC7AE",
            "shadow": "#042519", "brand": SNOW,
        },
        "greeting": {
            "ground": RED, "tone": RED_DEEP, "disc": GREEN, "flake": SNOW, "flake_scale": 1.0,
            "head": SNOW, "sub": "#FBE6DF", "strip": SNOW, "strip_text": RED_DEEP, "strip_muted": "#5F5A50",
            "small": "#F3B9B0", "small2": SNOW, "shadow": "#5E0A10", "note": GREEN, "note_text": SNOW,
            "box_a": GREEN, "box_b": SNOW, "box_c": KRAFT, "box_ribbon_a": SNOW, "box_ribbon_b": GREEN, "box_ribbon_c": RED_DEEP,
        },
    },
    "snow-paper": {
        "id": "snow-paper",
        "name": {"en": "Snow Paper", "zh": "雪白纸", "ja": "スノーペーパー", "ko": "스노 페이퍼"},
        "campaign": {
            "ground": SNOW, "tone": SNOW_SHADE, "head": GREEN_DEEP, "sub": "#4F5B52",
            "ribbon": RED, "ribbon_light": "#DB3A41", "ribbon_deep": RED_DEEP, "ribbon_text": SNOW,
            "panel": GREEN, "panel_text": SNOW, "panel_muted": "#CFE0D2", "panel_accent": "#FFD9B8",
            "panel_rule": "#3B7C63", "tag": GREEN, "tag_text": SNOW, "flake": GREEN, "flake2": RED,
            "shadow": "#B9AC90", "brand": GREEN_DEEP,
        },
        "greeting": {
            "ground": SNOW, "tone": SNOW_SHADE, "disc": RED, "flake": SNOW, "flake_scale": 0.8,
            "head": GREEN_DEEP, "sub": "#4F5B52", "strip": GREEN, "strip_text": SNOW, "strip_muted": "#CFE0D2",
            "small": GREEN, "small2": RED, "shadow": "#B9AC90", "note": RED, "note_text": SNOW,
            "box_a": RED, "box_b": SNOW_SHADE, "box_c": KRAFT, "box_ribbon_a": SNOW, "box_ribbon_b": GREEN, "box_ribbon_c": GREEN_DEEP,
        },
    },
}

# id -> (file slug, width, height, family, design width, design height, platform label)
FORMATS = {
    "xiaohongshu-3x4": ("xiaohongshu-3x4-1080x1440", 1080, 1440, "portrait", 1080, 1440, "Xiaohongshu 3:4"),
    "instagram-4x5": ("instagram-4x5-1080x1350", 1080, 1350, "portrait", 1080, 1350, "Instagram 4:5"),
    "instagram-1x1": ("instagram-1x1-1080x1080", 1080, 1080, "square", 1080, 1080, "Instagram 1:1"),
    "weibo-1x1": ("weibo-1x1-1080x1080", 1080, 1080, "square", 1080, 1080, "Weibo 1:1"),
    "x-16x9": ("x-16x9-1600x900", 1600, 900, "wide", 1600, 900, "X 16:9"),
    "weibo-16x9": ("weibo-16x9-1600x900", 1600, 900, "wide", 1600, 900, "Weibo 16:9"),
    "line-1040": ("line-1040x1040", 1040, 1040, "square", 1080, 1080, "LINE 1040"),
    "kakao-800": ("kakao-800x800", 800, 800, "square", 1080, 1080, "KakaoTalk 800"),
    "kakao-800x400": ("kakao-800x400", 800, 400, "banner", 1600, 800, "KakaoTalk 800x400"),
}

MARKETS = {
    "global": ("instagram-4x5", "instagram-1x1", "x-16x9"),
    "cn": ("xiaohongshu-3x4", "weibo-1x1", "weibo-16x9"),
    "jp": ("line-1040", "instagram-4x5", "x-16x9"),
    "kr": ("kakao-800", "kakao-800x400", "instagram-4x5"),
    "all": ("xiaohongshu-3x4", "instagram-4x5", "instagram-1x1", "x-16x9",
            "line-1040", "kakao-800", "kakao-800x400"),
}

# Weighted length limits (CJK and full-width characters count 2).
LIMITS = {
    "brand.name": 40, "brand.tagline": 60, "brand.handle": 32,
    "campaign.headline": 56, "campaign.subline": 120, "campaign.list_title": 36,
    "campaign.cta": 76, "campaign.fine_print": 150, "campaign.timezone": 16,
    "item.name": 44, "item.note": 64, "offer.label": 40, "offer.code": 16, "hours.label": 28,
    "greeting.headline": 40, "greeting.message": 200, "greeting.signoff": 64, "greeting.note": 84,
    "hashtag": 40,
}
MAX_ITEMS = 4
MAX_HOURS = 5
MAX_HASHTAGS = 8
MIN_EFFECTIVE_FONT_PX = 17.0

CURRENCIES = {
    "USD": ("$", 2), "EUR": ("\u20ac", 2), "GBP": ("\u00a3", 2), "CAD": ("CA$", 2), "AUD": ("A$", 2),
    "SGD": ("S$", 2), "HKD": ("HK$", 2), "CNY": ("\u00a5", 2), "TWD": ("NT$", 0),
    "JPY": ("\u00a5", 0), "KRW": ("\u20a9", 0),
}

FONT_STACKS = {
    "en": {"disp": '"cs-disp","cs-body",sans-serif', "body": '"cs-body",sans-serif'},
    "zh": {"disp": '"cs-disp","cs-cjk",sans-serif', "body": '"cs-body","cs-cjk",sans-serif'},
    "ja": {"disp": '"cs-disp","cs-cjk",sans-serif', "body": '"cs-body","cs-cjk",sans-serif'},
    "ko": {"disp": '"cs-disp","cs-cjk",sans-serif', "body": '"cs-body","cs-cjk",sans-serif'},
}


def _lin(channel: int) -> float:
    c = channel / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast(a: str, b: str) -> float:
    la, lb = luminance(a), luminance(b)
    hi, lo = (la, lb) if la >= lb else (lb, la)
    return round((hi + 0.05) / (lo + 0.05), 2)
