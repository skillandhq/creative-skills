"""Pure-function kinetic stage moods & WCAG >= 4.5:1 brand calibration for VID-164.

Three curated high-craft stage moods inspired by Figma Config, Apple Keynote,
and contemporary exhibition typography:
  - config-obsidian-volt     (暗夜电光大字 · Default)
  - keynote-ivory-ink        (极简白底黑字)
  - festival-vermilion-cream (展演朱红米白)

Zero I/O, zero network, pure stdlib only.
"""

from __future__ import annotations

import re
from typing import Any

VALID_MOODS = (
    "config-obsidian-volt",
    "keynote-ivory-ink",
    "festival-vermilion-cream",
)
HEX_RE = re.compile(r"^#?([0-9A-Fa-f]{6})$")

MOODS: dict[str, dict[str, Any]] = {
    "config-obsidian-volt": {
        "id": "config-obsidian-volt",
        "name": {
            "zh": "暗夜电光大字",
            "en": "Config Obsidian Volt",
            "ja": "オブシディアン・ボルト",
            "ko": "옵시디언 볼트",
        },
        "isDark": True,
        "canvasBg": "#090B10",
        "canvasBg2": "#111622",
        "panelBg": "#131926",
        "panelBgAlt": "#192132",
        "panelBorder": "#293449",
        "gridLine": "rgba(148, 163, 184, 0.14)",
        "ink": "#F8FAFC",
        "inkSecondary": "#CBD5E1",
        "inkMuted": "#94A3B8",
        "accent": "#D2FF37",
        "accent2": "#38BDF8",
        "accentTextOnFill": "#090C06",
        "accentSoft": "rgba(210, 255, 55, 0.14)",
        "accentBorder": "rgba(210, 255, 55, 0.48)",
        "marqueeBg": "#D2FF37",
        "marqueeInk": "#090C06",
        "pillBg": "#182133",
        "pillInk": "#F1F5F9",
        "pillBorder": "#32415C",
        "wipeColor": "#D2FF37",
        "wipeInk": "#090C06",
        "scrim": "rgba(9, 11, 16, 0.72)",
        "badgeOkBg": "#123026",
        "badgeOkInk": "#6EE7B7",
        "captionBg": "rgba(9, 11, 16, 0.90)",
        "captionInk": "#F8FAFC",
    },
    "keynote-ivory-ink": {
        "id": "keynote-ivory-ink",
        "name": {
            "zh": "极简白底黑字",
            "en": "Keynote Ivory Ink",
            "ja": "キーノート・アイボリー墨",
            "ko": "키노트 아이보리 잉크",
        },
        "isDark": False,
        "canvasBg": "#F6F5F0",
        "canvasBg2": "#ECEAE2",
        "panelBg": "#FFFFFF",
        "panelBgAlt": "#F0EEE6",
        "panelBorder": "#D4D0C4",
        "gridLine": "rgba(15, 17, 21, 0.085)",
        "ink": "#0E1015",
        "inkSecondary": "#2C323E",
        "inkMuted": "#525B6B",
        "accent": "#1D4ED8",
        "accent2": "#0F766E",
        "accentTextOnFill": "#FFFFFF",
        "accentSoft": "rgba(29, 78, 216, 0.10)",
        "accentBorder": "rgba(29, 78, 216, 0.34)",
        "marqueeBg": "#0E1015",
        "marqueeInk": "#F6F5F0",
        "pillBg": "#ECEAE2",
        "pillInk": "#0E1015",
        "pillBorder": "#C9C4B6",
        "wipeColor": "#0E1015",
        "wipeInk": "#F6F5F0",
        "scrim": "rgba(246, 245, 240, 0.80)",
        "badgeOkBg": "#DCFCE7",
        "badgeOkInk": "#14532D",
        "captionBg": "rgba(14, 16, 21, 0.92)",
        "captionInk": "#F8FAFC",
    },
    "festival-vermilion-cream": {
        "id": "festival-vermilion-cream",
        "name": {
            "zh": "展演朱红米白",
            "en": "Festival Vermilion Cream",
            "ja": "展覧会バーミリオン生成り",
            "ko": "페스티벌 버밀리온 크림",
        },
        "isDark": False,
        "canvasBg": "#FBF3E6",
        "canvasBg2": "#F3E6D2",
        "panelBg": "#FFFBF4",
        "panelBgAlt": "#F4E8D6",
        "panelBorder": "#DFCBB0",
        "gridLine": "rgba(28, 20, 17, 0.085)",
        "ink": "#1C1411",
        "inkSecondary": "#46352C",
        "inkMuted": "#6B5549",
        "accent": "#C9331A",
        "accent2": "#9A5B13",
        "accentTextOnFill": "#FFFBF4",
        "accentSoft": "rgba(201, 51, 26, 0.11)",
        "accentBorder": "rgba(201, 51, 26, 0.36)",
        "marqueeBg": "#C9331A",
        "marqueeInk": "#FFFBF4",
        "pillBg": "#F4E8D6",
        "pillInk": "#1C1411",
        "pillBorder": "#D6BFA0",
        "wipeColor": "#C9331A",
        "wipeInk": "#FFFBF4",
        "scrim": "rgba(251, 243, 230, 0.80)",
        "badgeOkBg": "#E1EFE5",
        "badgeOkInk": "#14532D",
        "captionBg": "rgba(28, 20, 17, 0.92)",
        "captionInk": "#FFFBF4",
    },
}


def normalize_hex(value: str | None) -> str | None:
    if not value or not isinstance(value, str):
        return None
    m = HEX_RE.fullmatch(value.strip())
    if not m:
        return None
    return "#" + m.group(1).upper()


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    r, g, b = (max(0, min(255, int(round(c)))) for c in rgb)
    return f"#{r:02X}{g:02X}{b:02X}"


def _srgb_channel(c: int) -> float:
    x = c / 255.0
    return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4


def relative_luminance(hex_color: str) -> float:
    r, g, b = hex_to_rgb(hex_color)
    return 0.2126 * _srgb_channel(r) + 0.7152 * _srgb_channel(g) + 0.0722 * _srgb_channel(b)


def contrast_ratio(hex_a: str, hex_b: str) -> float:
    la = relative_luminance(hex_a)
    lb = relative_luminance(hex_b)
    hi, lo = (la, lb) if la >= lb else (lb, la)
    return (hi + 0.05) / (lo + 0.05)


def _mix_hex(hex_a: str, hex_b: str, ratio_b: float) -> str:
    ra, ga, ba = hex_to_rgb(hex_a)
    rb, gb, bb = hex_to_rgb(hex_b)
    t = max(0.0, min(1.0, float(ratio_b)))
    return rgb_to_hex((
        ra + (rb - ra) * t,
        ga + (gb - ga) * t,
        ba + (bb - ba) * t,
    ))


def calibrate_accent_wcag(
    accent_hex: str,
    bg_hex: str,
    *,
    is_dark: bool,
    min_ratio: float = 4.5,
) -> tuple[str, float, bool]:
    """Ensure accent achieves >= min_ratio contrast on bg_hex (and >= 4.5 on its own fill text)."""
    cur_ratio = contrast_ratio(accent_hex, bg_hex)
    if cur_ratio >= min_ratio:
        return accent_hex, round(cur_ratio, 2), False

    target = "#FFFFFF" if is_dark else "#0A0C10"
    best_hex = accent_hex
    best_ratio = cur_ratio
    for step in range(1, 25):
        cand = _mix_hex(accent_hex, target, step / 24.0)
        cr = contrast_ratio(cand, bg_hex)
        if cr > best_ratio:
            best_hex, best_ratio = cand, cr
        if cr >= min_ratio:
            return cand, round(cr, 2), True
    return best_hex, round(best_ratio, 2), True


def pick_text_on_fill(fill_hex: str) -> str:
    cr_dark = contrast_ratio("#090C08", fill_hex)
    cr_light = contrast_ratio("#FFFFFF", fill_hex)
    return "#090C08" if cr_dark >= cr_light else "#FFFFFF"


def resolve_mood(
    mood_id: str,
    *,
    brand_profile: dict[str, Any] | None = None,
    accent_override: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Resolve active kinetic stage mood with optional brand-profile WCAG >= 4.5:1 calibration."""
    mid = mood_id if mood_id in MOODS else "config-obsidian-volt"
    mood = dict(MOODS[mid])

    raw_accent = normalize_hex(accent_override)
    brand_name = ""
    if isinstance(brand_profile, dict):
        brand_name = str(brand_profile.get("brand_name") or brand_profile.get("name") or "").strip()
        if not raw_accent:
            for key in ("accent", "primary", "primary_color", "accent_color", "brand_color"):
                cand = normalize_hex(brand_profile.get(key))
                if cand:
                    raw_accent = cand
                    break
        if not raw_accent and isinstance(brand_profile.get("colors"), dict):
            colors = brand_profile["colors"]
            for key in ("accent", "primary", "brand"):
                cand = normalize_hex(colors.get(key))
                if cand:
                    raw_accent = cand
                    break

    adjusted = False
    requested_accent = raw_accent or mood["accent"]
    calibrated_accent, cr_canvas, was_adj = calibrate_accent_wcag(
        requested_accent,
        mood["canvasBg"],
        is_dark=bool(mood["isDark"]),
        min_ratio=4.5,
    )
    adjusted = was_adj
    if raw_accent:
        r, g, b = hex_to_rgb(calibrated_accent)
        on_fill = pick_text_on_fill(calibrated_accent)
        mood["accent"] = calibrated_accent
        mood["accentTextOnFill"] = on_fill
        mood["accentSoft"] = f"rgba({r}, {g}, {b}, {0.16 if mood['isDark'] else 0.11})"
        mood["accentBorder"] = f"rgba({r}, {g}, {b}, {0.48 if mood['isDark'] else 0.36})"
        mood["marqueeBg"] = calibrated_accent if mood["isDark"] else mood["ink"]
        mood["marqueeInk"] = on_fill if mood["isDark"] else mood["canvasBg"]
        mood["wipeColor"] = calibrated_accent
        mood["wipeInk"] = on_fill

    cr_panel = round(contrast_ratio(mood["accent"], mood["panelBg"]), 2)
    cr_ink = round(contrast_ratio(mood["ink"], mood["canvasBg"]), 2)
    cr_on_fill = round(contrast_ratio(mood["accentTextOnFill"], mood["accent"]), 2)

    audit = {
        "moodId": mid,
        "brandName": brand_name,
        "requestedAccent": requested_accent,
        "finalAccent": mood["accent"],
        "wcagCalibrated": adjusted,
        "accentContrastOnCanvas": round(contrast_ratio(mood["accent"], mood["canvasBg"]), 2),
        "accentContrastOnPanel": cr_panel,
        "accentOnFillContrast": cr_on_fill,
        "inkContrastOnCanvas": cr_ink,
        "wcagPass": contrast_ratio(mood["accent"], mood["canvasBg"]) >= 4.5 and cr_ink >= 7.0 and cr_on_fill >= 4.5,
    }
    return mood, audit


def mood_to_css_vars(mood: dict[str, Any]) -> dict[str, str]:
    return {
        "--kt-bg": mood["canvasBg"],
        "--kt-bg2": mood["canvasBg2"],
        "--kt-panel": mood["panelBg"],
        "--kt-panel-alt": mood["panelBgAlt"],
        "--kt-panel-border": mood["panelBorder"],
        "--kt-grid": mood["gridLine"],
        "--kt-ink": mood["ink"],
        "--kt-ink2": mood["inkSecondary"],
        "--kt-muted": mood["inkMuted"],
        "--kt-accent": mood["accent"],
        "--kt-accent2": mood["accent2"],
        "--kt-on-accent": mood["accentTextOnFill"],
        "--kt-accent-soft": mood["accentSoft"],
        "--kt-accent-border": mood["accentBorder"],
        "--kt-marquee-bg": mood["marqueeBg"],
        "--kt-marquee-ink": mood["marqueeInk"],
        "--kt-pill-bg": mood["pillBg"],
        "--kt-pill-ink": mood["pillInk"],
        "--kt-pill-border": mood["pillBorder"],
        "--kt-wipe": mood["wipeColor"],
        "--kt-wipe-ink": mood["wipeInk"],
        "--kt-scrim": mood["scrim"],
        "--kt-ok-bg": mood["badgeOkBg"],
        "--kt-ok-ink": mood["badgeOkInk"],
        "--kt-cap-bg": mood["captionBg"],
        "--kt-cap-ink": mood["captionInk"],
    }


def all_mood_tokens(active_mood: dict[str, Any]) -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    for mid, base in MOODS.items():
        if mid == active_mood["id"]:
            out[mid] = mood_to_css_vars(active_mood)
        else:
            out[mid] = mood_to_css_vars(base)
    return out
