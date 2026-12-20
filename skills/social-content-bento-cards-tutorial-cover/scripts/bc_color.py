"""Colour utilities for Bento Cards Tutorial Video Cover: hex parsing, WCAG contrast and palette guards."""
from __future__ import annotations


def rgb(value: str) -> tuple[int, int, int]:
    cleaned = value.lstrip("#")
    return int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16)


def hexed(color) -> str:
    return "#%02X%02X%02X" % tuple(max(0, min(255, round(c))) for c in color[:3])


def rgba(hex_color: str, alpha: float) -> str:
    r, g, b = rgb(hex_color)
    return "rgba(%d, %d, %d, %.3f)" % (r, g, b, max(0.0, min(1.0, alpha)))


def _channel(c: float) -> float:
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def luminance(color) -> float:
    r, g, b = rgb(color) if isinstance(color, str) else color[:3]
    return 0.2126 * _channel(r) + 0.7152 * _channel(g) + 0.0722 * _channel(b)


def contrast(a, b) -> float:
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def mix(a: str, b: str, amount: float) -> str:
    ca, cb = rgb(a), rgb(b)
    return hexed([ca[i] + (cb[i] - ca[i]) * amount for i in range(3)])


def readable_on(background: str, choices=("#FFFFFF", "#0B1220")) -> str:
    return max(choices, key=lambda c: contrast(c, background))


def darken_or_lighten(color: str, against: str, minimum: float) -> str:
    """Shift color toward dark or light ink until WCAG contrast against background reaches minimum."""
    if contrast(color, against) >= minimum:
        return color
    target = "#0B1220" if luminance(against) > 0.4 else "#FFFFFF"
    for step in range(1, 21):
        cand = mix(color, target, step / 20.0)
        if contrast(cand, against) >= minimum:
            return cand
    return target


def resolve_theme(style_spec: dict, theme_id: str, brand_colors: dict) -> tuple[dict, list[str]]:
    """Merge optional brand accent colours into a Bento Cards theme while preserving WCAG contrast."""
    theme = dict(style_spec["themes"][theme_id])
    notes: list[str] = []
    mode = theme.get("mode", "light")
    card_bg = theme["card"]

    if "accent" in brand_colors:
        raw = brand_colors["accent"]
        safe = darken_or_lighten(raw, card_bg, 4.5)
        if safe != raw:
            notes.append(
                "Brand accent %s had %.1f:1 contrast on bento card; adjusted to %s (%.1f:1)."
                % (raw, contrast(raw, card_bg), safe, contrast(safe, card_bg))
            )
        theme["accent"] = safe
        theme["accent_ink"] = readable_on(safe, ("#FFFFFF", "#071525"))
        if mode == "light":
            theme["accent_soft"] = mix(safe, "#FFFFFF", 0.84)
            theme["accent_soft_ink"] = darken_or_lighten(safe, theme["accent_soft"], 4.8)
            theme["stage_dot"] = rgba(safe, 0.08)
            theme["shadow_accent"] = "0 14px 32px %s" % rgba(safe, 0.24)
        else:
            theme["accent_soft"] = mix(safe, "#0B0F17", 0.78)
            theme["accent_soft_ink"] = darken_or_lighten(safe, theme["accent_soft"], 5.2)
            theme["stage_dot"] = rgba(safe, 0.12)
            theme["shadow_accent"] = "0 14px 34px %s" % rgba(safe, 0.22)

    if "accent_2" in brand_colors:
        raw2 = brand_colors["accent_2"]
        theme["accent_2"] = darken_or_lighten(raw2, card_bg, 4.0)

    if "ink" in brand_colors:
        raw_ink = brand_colors["ink"]
        if contrast(raw_ink, card_bg) >= 7.0:
            theme["ink"] = raw_ink
        else:
            notes.append(
                "Brand ink %s reached only %.1f:1 on bento card; keeping theme ink %s."
                % (raw_ink, contrast(raw_ink, card_bg), theme["ink"])
            )

    return theme, notes
