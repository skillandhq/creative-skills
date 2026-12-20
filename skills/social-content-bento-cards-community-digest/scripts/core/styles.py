"""Pure-function theme registry, WCAG contrast guard, and channel format geometry for SOC-230.

Zero filesystem I/O, zero network, zero third-party imports.
"""

from __future__ import annotations

import re
from typing import Any

DEFAULT_THEME = "studio-porcelain"
HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")

THEMES: dict[str, dict[str, Any]] = {
    "studio-porcelain": {
        "id": "studio-porcelain",
        "mode": "light",
        "label": {
            "en": "Studio Porcelain",
            "zh": "陶瓷白便当格",
            "ja": "スタジオポーセリン",
            "ko": "스튜디오 포슬린",
        },
        "canvas": "#F3F4F6",
        "tile_bg": "#FFFFFF",
        "tile_alt": "#F8FAFC",
        "tile_border": "#E2E8F0",
        "tile_shadow": "rgba(15, 23, 42, 0.05)",
        "ink": "#0F172A",
        "ink_muted": "#475569",
        "spotlight_bg": "#0F172A",
        "spotlight_border": "#1E293B",
        "spotlight_ink": "#F8FAFC",
        "spotlight_muted": "#CBD5E1",
        "accent": "#2563EB",
        "accent_ink": "#FFFFFF",
        "accent_soft": "#EFF6FF",
        "accent_soft_ink": "#1D4ED8",
        "secondary": "#059669",
        "secondary_ink": "#047857",
        "secondary_soft": "#ECFDF5",
        "secondary_badge_bg": "#047857",
        "secondary_badge_ink": "#FFFFFF",
        "action_bg": "#EFF6FF",
        "action_border": "#BFDBFE",
        "action_ink": "#0F172A",
        "pill_bg": "#F1F5F9",
        "pill_ink": "#334155",
        "radius": 22,
        "radius_sm": 14,
        "gutter": 14,
    },
    "warm-sand": {
        "id": "warm-sand",
        "mode": "light",
        "label": {
            "en": "Warm Sand",
            "zh": "暖沙燕麦便当格",
            "ja": "ウォームサンド",
            "ko": "웜 샌드",
        },
        "canvas": "#F6F3EC",
        "tile_bg": "#FFFEFB",
        "tile_alt": "#FAF6EE",
        "tile_border": "#E5DEC9",
        "tile_shadow": "rgba(28, 25, 23, 0.05)",
        "ink": "#1C1917",
        "ink_muted": "#57534E",
        "spotlight_bg": "#1E3A2F",
        "spotlight_border": "#2D5243",
        "spotlight_ink": "#FAF8F3",
        "spotlight_muted": "#D6E2DC",
        "accent": "#C2410C",
        "accent_ink": "#FFFFFF",
        "accent_soft": "#FFF7ED",
        "accent_soft_ink": "#9A3412",
        "secondary": "#1E3A2F",
        "secondary_ink": "#1E3A2F",
        "secondary_soft": "#EDF5F1",
        "secondary_badge_bg": "#1E3A2F",
        "secondary_badge_ink": "#FAF8F3",
        "action_bg": "#FFF7ED",
        "action_border": "#FED7AA",
        "action_ink": "#1C1917",
        "pill_bg": "#F3EDE1",
        "pill_ink": "#44403C",
        "radius": 22,
        "radius_sm": 14,
        "gutter": 14,
    },
    "midnight-bento": {
        "id": "midnight-bento",
        "mode": "dark",
        "label": {
            "en": "Midnight Bento",
            "zh": "午夜曜石便当格",
            "ja": "ミッドナイトベントウ",
            "ko": "미드나잇 벤토",
        },
        "canvas": "#0B0F17",
        "tile_bg": "#141B29",
        "tile_alt": "#1A2336",
        "tile_border": "#26324A",
        "tile_shadow": "rgba(0, 0, 0, 0.35)",
        "ink": "#F1F5F9",
        "ink_muted": "#94A3B8",
        "spotlight_bg": "#1E1B4B",
        "spotlight_border": "#4338CA",
        "spotlight_ink": "#F8FAFC",
        "spotlight_muted": "#C7D2FE",
        "accent": "#4F46E5",
        "accent_ink": "#FFFFFF",
        "accent_soft": "#1E2242",
        "accent_soft_ink": "#A5B4FC",
        "secondary": "#22D3EE",
        "secondary_ink": "#22D3EE",
        "secondary_soft": "#0E2A36",
        "secondary_badge_bg": "#22D3EE",
        "secondary_badge_ink": "#083344",
        "action_bg": "#172033",
        "action_border": "#334155",
        "action_ink": "#F1F5F9",
        "pill_bg": "#1E293B",
        "pill_ink": "#CBD5E1",
        "radius": 22,
        "radius_sm": 14,
        "gutter": 14,
    },
}

CARD_FORMATS: dict[str, dict[str, Any]] = {
    "3x4": {
        "id": "3x4",
        "width": 1080,
        "height": 1440,
        "label": "3:4 Vertical Share Card (Moments / RedNote / IG)",
        "layout": "tall",
    },
    "1x1": {
        "id": "1x1",
        "width": 1080,
        "height": 1080,
        "label": "1:1 Square Share Card (WeChat / IG / Feed)",
        "layout": "square",
    },
    "line-square": {
        "id": "line-square",
        "width": 1040,
        "height": 1040,
        "label": "LINE Official Rich Message (1040x1040)",
        "layout": "square",
    },
    "kakao-wide": {
        "id": "kakao-wide",
        "width": 800,
        "height": 600,
        "label": "KakaoTalk Channel Wide Card (800x600)",
        "layout": "wide",
    },
    "kakao-hero": {
        "id": "kakao-hero",
        "width": 800,
        "height": 400,
        "label": "KakaoTalk List Hero Banner (800x400)",
        "layout": "banner",
    },
}

DEFAULT_CARD_RATIOS = ("3x4",)
CHANNEL_FORMAT_IDS = ("line-square", "kakao-wide", "kakao-hero")


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_to_hex(r: int, g: int, b: int) -> str:
    return "#%02X%02X%02X" % (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))


def _channel_lin(c: int) -> float:
    s = c / 255.0
    return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4


def relative_luminance(hex_color: str) -> float:
    r, g, b = hex_to_rgb(hex_color)
    return 0.2126 * _channel_lin(r) + 0.7152 * _channel_lin(g) + 0.0722 * _channel_lin(b)


def contrast_ratio(fg: str, bg: str) -> float:
    l1 = relative_luminance(fg)
    l2 = relative_luminance(bg)
    hi, lo = (l1, l2) if l1 >= l2 else (l2, l1)
    return (hi + 0.05) / (lo + 0.05)


def mix_hex(a: str, b: str, ratio_a: float) -> str:
    ar, ag, ab = hex_to_rgb(a)
    br, bg, bb = hex_to_rgb(b)
    inv = 1.0 - ratio_a
    return rgb_to_hex(
        int(round(ar * ratio_a + br * inv)),
        int(round(ag * ratio_a + bg * inv)),
        int(round(ab * ratio_a + bb * inv)),
    )


def pick_best_ink(bg_hex: str) -> tuple[str, float]:
    dark = "#0F172A"
    light = "#FFFFFF"
    c_dark = contrast_ratio(dark, bg_hex)
    c_light = contrast_ratio(light, bg_hex)
    return (light, c_light) if c_light >= c_dark else (dark, c_dark)


def guard_text_contrast(fg_hex: str, bg_hex: str, *, mode: str, min_ratio: float = 4.5) -> tuple[str, bool]:
    """Adjust foreground brightness toward dark or light until WCAG >= min_ratio."""
    if contrast_ratio(fg_hex, bg_hex) >= min_ratio:
        return fg_hex.upper(), False
    target = "#FFFFFF" if mode == "dark" else "#0F172A"
    cur = fg_hex.upper()
    for step in range(1, 20):
        cand = mix_hex(target, cur, step / 20.0)
        if contrast_ratio(cand, bg_hex) >= min_ratio:
            return cand, True
    return target, True


def resolve_theme_and_profile(
    *,
    theme_id: str | None = None,
    accent_override: str | None = None,
    community_profile: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Resolve Bento palette, optional community profile, and WCAG >= 4.5:1 contrast audit."""
    profile: dict[str, Any] = {}
    if isinstance(community_profile, dict):
        for k in ("community_name", "community_handle", "tagline", "footer_note", "theme", "accent", "timezone"):
            val = community_profile.get(k)
            if isinstance(val, str) and val.strip():
                profile[k] = val.strip()

    chosen_theme = (theme_id or profile.get("theme") or DEFAULT_THEME).strip().lower()
    if chosen_theme not in THEMES:
        valid = ", ".join(sorted(THEMES))
        raise ValueError(f"Unsupported theme {chosen_theme!r}. Choose one of: {valid}.")

    palette = dict(THEMES[chosen_theme])
    palette["label"] = dict(THEMES[chosen_theme]["label"])
    mode = palette["mode"]

    raw_accent = (accent_override or profile.get("accent") or "").strip()
    accent_adjusted = False
    if raw_accent:
        if not HEX_RE.fullmatch(raw_accent):
            raise ValueError(f"Invalid --accent {raw_accent!r}; expected #RRGGBB hex color.")
        custom = raw_accent.upper()
        # For solid badge bg, pick ink with >= 4.5:1 (darken/lighten badge if mid-tone fails both)
        badge_ink, badge_cr = pick_best_ink(custom)
        if badge_cr < 4.5:
            # Nudge badge color so either white or dark ink hits >= 4.5:1
            target = "#0F172A" if mode == "light" else "#E2E8F0"
            for step in range(1, 16):
                cand = mix_hex(target, custom, step / 20.0)
                ink_c, cr_c = pick_best_ink(cand)
                if cr_c >= 4.5:
                    custom = cand
                    badge_ink = ink_c
                    accent_adjusted = True
                    break
        soft_bg = mix_hex(custom, palette["tile_bg"], 0.12 if mode == "light" else 0.22)
        soft_ink, adj_soft = guard_text_contrast(custom, soft_bg, mode=mode, min_ratio=4.5)
        action_border = mix_hex(custom, palette["tile_bg"], 0.30 if mode == "light" else 0.45)
        palette["accent"] = custom
        palette["accent_ink"] = badge_ink
        palette["accent_soft"] = soft_bg
        palette["accent_soft_ink"] = soft_ink
        palette["action_bg"] = soft_bg
        palette["action_border"] = action_border
        accent_adjusted = accent_adjusted or adj_soft

    # Compute WCAG 2.1 contrast audit across every text/surface pair
    pairs = {
        "ink_on_tile": (palette["ink"], palette["tile_bg"]),
        "muted_on_tile": (palette["ink_muted"], palette["tile_bg"]),
        "spotlight_ink_on_bg": (palette["spotlight_ink"], palette["spotlight_bg"]),
        "spotlight_muted_on_bg": (palette["spotlight_muted"], palette["spotlight_bg"]),
        "accent_ink_on_accent": (palette["accent_ink"], palette["accent"]),
        "accent_soft_ink_on_soft": (palette["accent_soft_ink"], palette["accent_soft"]),
        "secondary_ink_on_soft": (palette["secondary_ink"], palette["secondary_soft"]),
        "secondary_badge_ink_on_bg": (palette["secondary_badge_ink"], palette["secondary_badge_bg"]),
        "pill_ink_on_pill": (palette["pill_ink"], palette["pill_bg"]),
    }
    ratios: dict[str, float] = {}
    failing: list[str] = []
    for name, (fg, bg) in pairs.items():
        cr = round(contrast_ratio(fg, bg), 2)
        ratios[name] = cr
        if cr < 4.5:
            failing.append(f"{name}={cr}:1")

    audit = {
        "theme": palette["id"],
        "mode": mode,
        "accent": palette["accent"],
        "accent_adjusted_for_wcag": accent_adjusted,
        "min_required": 4.5,
        "min_measured": min(ratios.values()),
        "all_pass": not failing,
        "failing": failing,
        "pairs": ratios,
    }
    if failing:
        raise ValueError("WCAG contrast guard failed (< 4.5:1): " + ", ".join(failing))

    merged_profile = {
        "theme": palette["id"],
        "accent": palette["accent"],
        "community_name": profile.get("community_name", ""),
        "community_handle": profile.get("community_handle", ""),
        "tagline": profile.get("tagline", ""),
        "footer_note": profile.get("footer_note", ""),
        "timezone": profile.get("timezone", ""),
    }
    return palette, merged_profile, audit
