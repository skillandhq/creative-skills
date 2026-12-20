"""Editorial Magazine style tokens: three moods, photo treatments, WCAG contrast (IMG-172)."""

from __future__ import annotations

SUPPORTED_LANGS = ("en", "zh", "ja", "ko")
SUPPORTED_MOODS = ("ink-paper", "midnight-press", "olive-review")
SUPPORTED_SURFACES = ("all", "posters", "social", "cards")
SUPPORTED_TREATMENTS = ("auto", "original", "mono", "duotone")
SUPPORTED_COMPLIANCE = ("strict", "warn")

MOODS = {
    "ink-paper": {
        "id": "ink-paper",
        "name": {"en": "Ink & Paper", "zh": "墨与纸", "ja": "インク＆ペーパー", "ko": "잉크 앤 페이퍼"},
        "paper": "#F2EDE3", "ink": "#17130E", "accent": "#B92D1A", "muted": "#655C51",
        "over": "#F7F2E8", "scrim": "#120C08", "inv_bg": "#17130E", "inv_fg": "#F2EDE3",
        "inv_accent": "#EE6B52", "treatment": "original", "art_bg": "#B92D1A", "art_disc": "#17130E",
    },
    "midnight-press": {
        "id": "midnight-press",
        "name": {"en": "Midnight Press", "zh": "午夜印刷", "ja": "ミッドナイト・プレス", "ko": "미드나이트 프레스"},
        "paper": "#0F1115", "ink": "#EEE7D9", "accent": "#DDA94A", "muted": "#A29D92",
        "over": "#F4EEE1", "scrim": "#07080A", "inv_bg": "#DDA94A", "inv_fg": "#14110A",
        "inv_accent": "#5A2A10", "treatment": "mono", "art_bg": "#23262E", "art_disc": "#DDA94A",
    },
    "olive-review": {
        "id": "olive-review",
        "name": {"en": "Olive Review", "zh": "橄榄评论", "ja": "オリーブ・レビュー", "ko": "올리브 리뷰"},
        "paper": "#E8E5D3", "ink": "#1F2618", "accent": "#8F4310", "muted": "#59604C",
        "over": "#F3F0DF", "scrim": "#141A0E", "inv_bg": "#2B3620", "inv_fg": "#EDEAD8",
        "inv_accent": "#E9A45C", "treatment": "duotone", "art_bg": "#2B3620", "art_disc": "#8F4310",
    },
}


def _lin(channel: int) -> float:
    c = channel / 255.0
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast(fg: str, bg: str) -> float:
    a, b = luminance(fg), luminance(bg)
    hi, lo = (a, b) if a >= b else (b, a)
    return (hi + 0.05) / (lo + 0.05)


def resolve_mood(mood: str, treatment: str, luma: int = 0) -> dict:
    theme = dict(MOODS.get(mood) or MOODS["ink-paper"])
    if treatment in ("original", "mono", "duotone"):
        theme["treatment"] = treatment
    # Dark photographs are lifted before the monochrome treatments so detail survives.
    theme["gain"] = round(max(1.0, min(2.4, 112.0 / luma)), 2) if luma > 0 else 1.0
    pairs = (
        ("ink_on_paper", theme["ink"], theme["paper"]),
        ("muted_on_paper", theme["muted"], theme["paper"]),
        ("accent_on_paper", theme["accent"], theme["paper"]),
        ("inverse_text", theme["inv_fg"], theme["inv_bg"]),
        ("inverse_accent", theme["inv_accent"], theme["inv_bg"]),
        ("over_photo_scrim", theme["over"], theme["scrim"]),
    )
    theme["contrast"] = [
        {"pair": name, "ratio": round(contrast(fg, bg), 2), "aa": contrast(fg, bg) >= 4.5}
        for name, fg, bg in pairs
    ]
    return theme


def palette_vars(theme: dict) -> str:
    keys = (("paper", "paper"), ("ink", "ink"), ("accent", "accent"), ("muted", "muted"), ("over", "over"),
            ("scrim", "scrim"), ("inv_bg", "invbg"), ("inv_fg", "invfg"), ("inv_accent", "invac"))
    return ";".join("--%s:%s" % (css, theme[key]) for key, css in keys)
