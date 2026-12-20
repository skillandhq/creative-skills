"""Kawaii Cute palette moods and WCAG >= 4.5:1 brand-profile calibration (pure Python)."""

from __future__ import annotations

import re
from typing import Any

SUPPORTED_MOODS: tuple[str, ...] = ("strawberry-cream", "matcha-pudding", "sky-soda")
SUPPORTED_LANGS: tuple[str, ...] = ("zh", "en", "ja", "ko")
SUPPORTED_AD_MODES: tuple[str, ...] = ("strict", "warn")

HEX_RE = re.compile(r"^#?([0-9a-fA-F]{6})$")

MOOD_PALETTES: dict[str, dict[str, str]] = {
    "strawberry-cream": {
        "id": "strawberry-cream",
        "label_zh": "草莓奶霜",
        "label_en": "Strawberry Cream",
        "label_ja": "いちごミルク",
        "label_ko": "스트로베리 크림",
        "canvas": "#FFF7EF",
        "gingham_a": "#FFE6EB",
        "gingham_b": "#FFF2F4",
        "card": "#FFFFFF",
        "card_soft": "#FFF0F3",
        "card_alt": "#FFF9E8",
        "ink": "#3A2622",
        "ink_muted": "#6D4C45",
        "stroke": "#3A2622",
        "accent": "#C93D60",
        "accent_soft": "#FFD8E2",
        "accent_text": "#FFFFFF",
        "pill_yellow": "#FFE082",
        "pill_mint": "#CBEFDC",
        "pill_peach": "#FFD9C4",
        "shadow": "#EDBEC9",
        "dot": "#F5C6D2",
        "tape_a": "#FFCAD7",
        "tape_b": "#FFE7A8",
        "heart_on": "#E14E70",
        "heart_off": "#F2D5DC",
        "mascot_body": "#FFFBF5",
        "mascot_cheek": "#FF9EB5",
        "mascot_sprout": "#6FB97A",
        "cloud_body": "#FFFFFF",
    },
    "matcha-pudding": {
        "id": "matcha-pudding",
        "label_zh": "抹茶布丁",
        "label_en": "Matcha Pudding",
        "label_ja": "抹茶プリン",
        "label_ko": "말차 푸딩",
        "canvas": "#F6FBF0",
        "gingham_a": "#DDF0D5",
        "gingham_b": "#EEF7E8",
        "card": "#FFFFFF",
        "card_soft": "#EDF7E7",
        "card_alt": "#FFF9E2",
        "ink": "#293524",
        "ink_muted": "#4F6049",
        "stroke": "#293524",
        "accent": "#347244",
        "accent_soft": "#D4EED8",
        "accent_text": "#FFFFFF",
        "pill_yellow": "#FFE38A",
        "pill_mint": "#D6F2DC",
        "pill_peach": "#FFE0CC",
        "shadow": "#BEDBB3",
        "dot": "#C6E2BC",
        "tape_a": "#C7E8C2",
        "tape_b": "#FFE89E",
        "heart_on": "#418652",
        "heart_off": "#D8E8D3",
        "mascot_body": "#FFFDF5",
        "mascot_cheek": "#FFA69E",
        "mascot_sprout": "#4D9A5E",
        "cloud_body": "#FFFFFF",
    },
    "sky-soda": {
        "id": "sky-soda",
        "label_zh": "苏打晴空",
        "label_en": "Sky Soda",
        "label_ja": "ソーダスカイ",
        "label_ko": "소다 스카이",
        "canvas": "#F3F8FF",
        "gingham_a": "#D8EBFF",
        "gingham_b": "#EBF4FF",
        "card": "#FFFFFF",
        "card_soft": "#EBF4FF",
        "card_alt": "#FFF8E4",
        "ink": "#223047",
        "ink_muted": "#485C7A",
        "stroke": "#223047",
        "accent": "#2B6AB5",
        "accent_soft": "#D3E7FF",
        "accent_text": "#FFFFFF",
        "pill_yellow": "#FFE78C",
        "pill_mint": "#CBEFD9",
        "pill_peach": "#FFDCEB",
        "shadow": "#B9D5F4",
        "dot": "#BDD9F7",
        "tape_a": "#C2DFFF",
        "tape_b": "#FFE89E",
        "heart_on": "#3578C6",
        "heart_off": "#D3E3F5",
        "mascot_body": "#FFFDF8",
        "mascot_cheek": "#FFA2BF",
        "mascot_sprout": "#68B984",
        "cloud_body": "#FFFFFF",
    },
}


def normalize_hex(raw: Any) -> str | None:
    if not isinstance(raw, str):
        return None
    m = HEX_RE.match(raw.strip())
    if not m:
        return None
    return "#" + m.group(1).upper()


def _hex_to_rgb(hx: str) -> tuple[int, int, int]:
    v = hx.lstrip("#")
    return int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16)


def _rgb_to_hex(r: int, g: int, b: int) -> str:
    return "#{:02X}{:02X}{:02X}".format(
        max(0, min(255, int(round(r)))),
        max(0, min(255, int(round(g)))),
        max(0, min(255, int(round(b)))),
    )


def _channel_lin(c: int) -> float:
    s = c / 255.0
    return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4


def relative_luminance(hx: str) -> float:
    r, g, b = _hex_to_rgb(hx)
    return 0.2126 * _channel_lin(r) + 0.7152 * _channel_lin(g) + 0.0722 * _channel_lin(b)


def contrast_ratio(c1: str, c2: str) -> float:
    l1 = relative_luminance(c1)
    l2 = relative_luminance(c2)
    hi, lo = (l1, l2) if l1 >= l2 else (l2, l1)
    return (hi + 0.05) / (lo + 0.05)


def _blend(c1: str, c2: str, t: float) -> str:
    r1, g1, b1 = _hex_to_rgb(c1)
    r2, g2, b2 = _hex_to_rgb(c2)
    return _rgb_to_hex(
        r1 + (r2 - r1) * t,
        g1 + (g2 - g1) * t,
        b1 + (b2 - b1) * t,
    )


def calibrate_contrast(
    fg: str,
    bg: str,
    min_ratio: float = 4.5,
    *,
    prefer_darken: bool = True,
) -> tuple[str, float, float, bool]:
    """Ensure `fg` achieves >= `min_ratio` contrast against `bg` by stepping toward dark/light anchor."""
    before = contrast_ratio(fg, bg)
    if before >= min_ratio:
        return fg, round(before, 2), round(before, 2), False
    target = "#1E1210" if prefer_darken else "#FFFFFF"
    best = fg
    for step in range(1, 41):
        cand = _blend(fg, target, step / 40.0)
        ratio = contrast_ratio(cand, bg)
        best = cand
        if ratio >= min_ratio:
            return cand, round(before, 2), round(ratio, 2), True
    return best, round(before, 2), round(contrast_ratio(best, bg), 2), True


def resolve_palette(
    mood: str,
    brand_profile: dict[str, Any] | None,
) -> tuple[dict[str, str], dict[str, Any], list[dict[str, Any]]]:
    """Resolve kawaii palette + optional WCAG-calibrated brand overrides."""
    base_mood = mood if mood in MOOD_PALETTES else "strawberry-cream"
    pal = dict(MOOD_PALETTES[base_mood])
    calibrations: list[dict[str, Any]] = []
    bp = brand_profile if isinstance(brand_profile, dict) else {}

    colors = bp.get("colors") if isinstance(bp.get("colors"), dict) else {}
    raw_canvas = normalize_hex(colors.get("canvas") or bp.get("canvas"))
    raw_ink = normalize_hex(colors.get("ink") or bp.get("ink"))
    raw_accent = normalize_hex(colors.get("accent") or bp.get("accent"))
    raw_secondary = normalize_hex(colors.get("secondary") or bp.get("secondary"))

    if raw_canvas:
        # Keep canvas bright pastel so dark cocoa ink stays crisp.
        if relative_luminance(raw_canvas) < 0.72:
            fixed_canvas = _blend(raw_canvas, "#FFF9F2", 0.72)
            calibrations.append({
                "field": "brand_profile.canvas",
                "original": raw_canvas,
                "calibrated": fixed_canvas,
                "reason": "Softened dark canvas override to pastel buttercream tint for kawaii legibility.",
            })
            pal["canvas"] = fixed_canvas
        else:
            pal["canvas"] = raw_canvas

    if raw_ink:
        fixed_ink, before, after, changed = calibrate_contrast(raw_ink, pal["canvas"], 7.0, prefer_darken=True)
        pal["ink"] = fixed_ink
        pal["stroke"] = fixed_ink
        if changed:
            calibrations.append({
                "field": "brand_profile.ink",
                "original": raw_ink,
                "calibrated": fixed_ink,
                "before_ratio": before,
                "after_ratio": after,
                "reason": "Darkened custom ink to exceed WCAG AAA 7.0:1 against pastel canvas.",
            })

    if raw_accent:
        fixed_acc, before, after, changed = calibrate_contrast(raw_accent, "#FFFFFF", 4.5, prefer_darken=True)
        pal["accent"] = fixed_acc
        pal["heart_on"] = fixed_acc
        pal["accent_soft"] = _blend(fixed_acc, "#FFFFFF", 0.80)
        pal["shadow"] = _blend(fixed_acc, "#FFFFFF", 0.72)
        if changed:
            calibrations.append({
                "field": "brand_profile.accent",
                "original": raw_accent,
                "calibrated": fixed_acc,
                "before_ratio": before,
                "after_ratio": after,
                "reason": "Deepened custom accent so white pill text achieves WCAG >= 4.5:1.",
            })

    if raw_secondary:
        # Secondary is used for pill chips with dark ink text -> verify ink vs secondary >= 4.5:1.
        sec_ratio = contrast_ratio(pal["ink"], raw_secondary)
        if sec_ratio < 4.5:
            fixed_sec = _blend(raw_secondary, "#FFFDF5", 0.65)
            after_r = round(contrast_ratio(pal["ink"], fixed_sec), 2)
            calibrations.append({
                "field": "brand_profile.secondary",
                "original": raw_secondary,
                "calibrated": fixed_sec,
                "before_ratio": round(sec_ratio, 2),
                "after_ratio": after_r,
                "reason": "Lightened custom secondary pill tint so cocoa ink achieves WCAG >= 4.5:1.",
            })
            pal["pill_yellow"] = fixed_sec
        else:
            pal["pill_yellow"] = raw_secondary

    # Final audit ratios
    ratios = {
        "ink_on_canvas": round(contrast_ratio(pal["ink"], pal["canvas"]), 2),
        "ink_on_card": round(contrast_ratio(pal["ink"], pal["card"]), 2),
        "muted_on_card": round(contrast_ratio(pal["ink_muted"], pal["card"]), 2),
        "white_on_accent": round(contrast_ratio("#FFFFFF", pal["accent"]), 2),
        "ink_on_pill_yellow": round(contrast_ratio(pal["ink"], pal["pill_yellow"]), 2),
        "ink_on_pill_mint": round(contrast_ratio(pal["ink"], pal["pill_mint"]), 2),
    }
    brand_info = {
        "mood": base_mood,
        "account_name": str(bp.get("account_name") or "").strip(),
        "tagline": str(bp.get("tagline") or "").strip(),
        "wcag_ratios": ratios,
        "wcag_pass": all(v >= 4.5 for v in ratios.values()),
    }
    return pal, brand_info, calibrations
