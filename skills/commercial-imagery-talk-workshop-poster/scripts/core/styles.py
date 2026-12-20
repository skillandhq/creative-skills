"""Three base styles and brand-colour calibration (WCAG contrast >= 4.5:1 for every text pair)."""

from __future__ import annotations

import colorsys
import re

SUPPORTED_STYLES = ("marquee", "lecture-hall", "night-signal")
SUPPORTED_FORMATS = ("all", "posters", "social")
SUPPORTED_PAPER = ("a3", "a4")
MIN_CONTRAST = 4.5
HEX_RE = re.compile(r"#?([0-9a-fA-F]{6})")

STYLE_NAMES = {
    "marquee": {"en": "Marquee", "zh": "满版色场", "ja": "マーキー", "ko": "마키"},
    "lecture-hall": {"en": "Lecture Hall", "zh": "讲堂纸本", "ja": "レクチャーホール", "ko": "렉처 홀"},
    "night-signal": {"en": "Night Signal", "zh": "夜间信号", "ja": "ナイトシグナル", "ko": "나이트 시그널"},
}

# primary = the colour a brand profile replaces; second = highlight colour.
BASE = {
    "marquee": {"primary": "#1E59CD", "second": "#FFD44D", "ink": "#12182B", "paper": "#FFFFFF"},
    "lecture-hall": {"primary": "#9A2E1E", "second": "#1D1B18", "ink": "#1D1B18", "paper": "#F4EFE4"},
    "night-signal": {"primary": "#B9F04B", "second": "#7C8CFF", "ink": "#0E1118", "paper": "#EEF1F6"},
}

TYPE = {
    "marquee": {"tw": "800", "tls": "-0.035em", "tlh": "0.98", "cjk_tw": "900", "num_w": "800"},
    "lecture-hall": {"tw": "600", "tls": "-0.02em", "tlh": "1.04", "cjk_tw": "600", "num_w": "500"},
    "night-signal": {"tw": "800", "tls": "-0.025em", "tlh": "1.0", "cjk_tw": "900", "num_w": "800"},
}


def parse_hex(value):
    match = HEX_RE.fullmatch(str(value or "").strip())
    return "#" + match.group(1).upper() if match else None


def _rgb(color: str):
    return tuple(int(color[i:i + 2], 16) / 255.0 for i in (1, 3, 5))


def _hex(rgb) -> str:
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(round(c * 255)))) for c in rgb)


def luminance(color: str) -> float:
    def channel(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(c) for c in _rgb(color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def mix(a: str, b: str, share: float) -> str:
    """`share` of colour b blended into colour a."""
    ra, rb = _rgb(a), _rgb(b)
    return _hex(tuple(x + (y - x) * share for x, y in zip(ra, rb)))


def tune(color: str, against: str, target: float = MIN_CONTRAST) -> str:
    """Move lightness away from `against` in small steps until the pair reaches `target`."""
    if contrast(color, against) >= target:
        return color
    h, l, s = colorsys.rgb_to_hls(*_rgb(color))
    darker = contrast("#000000", against) >= contrast("#FFFFFF", against)
    for _ in range(100):
        l = max(0.0, l - 0.01) if darker else min(1.0, l + 0.01)
        candidate = _hex(colorsys.hls_to_rgb(h, l, s))
        if contrast(candidate, against) >= target:
            return candidate
    return "#000000" if darker else "#FFFFFF"


def best_on(background: str, dark: str, light: str) -> str:
    return light if contrast(light, background) >= contrast(dark, background) else dark


def resolve_style(style: str, brand_profile):
    """Return (theme, brand_info, errors). Only the requested style is built."""
    base = dict(BASE[style])
    errors = []
    info = {"applied": False, "name": "", "requested": {}, "used": {}, "adjusted": []}
    if isinstance(brand_profile, dict):
        info["name"] = str(brand_profile.get("name") or "")[:60]
        for key, target in (("primary", "primary"), ("secondary", "second")):
            raw = brand_profile.get(key)
            if raw in (None, ""):
                continue
            parsed = parse_hex(raw)
            if not parsed:
                errors.append({"code": "BRAND_COLOR_INVALID", "field": "brand_profile." + key,
                               "message": "Use a six-digit hex colour such as #1E59CD."})
                continue
            info["requested"][key] = parsed
            base[target] = parsed
            info["applied"] = True

    ink, paper = base["ink"], base["paper"]
    if style == "marquee":
        bg = base["primary"]
        fg = best_on(bg, ink, paper)
        target = MIN_CONTRAST
        while contrast(fg, mix(bg, fg, 0.08)) < MIN_CONTRAST and target < 12:
            target += 0.25
            bg = tune(bg, fg, target)
        soft = mix(bg, fg, 0.08)
        acc = tune(base["second"], soft)
        band = mix(mix(bg, ink, 0.82), "#000000", 0.0)
        on_band = paper
        band_acc = tune(base["second"], band)
        mut = tune(mix(fg, bg, 0.2), soft)
        band_mut = tune(mix(on_band, band, 0.3), band)
        art = (soft, mix(bg, ink, 0.16), acc, mix(bg, fg, 0.06))
        num = fg
        used_primary = bg
    elif style == "lecture-hall":
        bg, fg = paper, ink
        soft = mix(bg, fg, 0.07)
        acc = tune(base["primary"], soft)
        band = fg
        on_band = bg
        band_acc = tune(mix(base["primary"], bg, 0.45), band)
        mut = tune(mix(fg, bg, 0.34), soft)
        band_mut = tune(mix(on_band, band, 0.3), band)
        art = (mix(bg, fg, 0.22), mix(bg, fg, 0.1), acc, soft)
        num = acc
        used_primary = acc
    else:
        bg, fg = ink, paper
        soft = mix(bg, fg, 0.09)
        acc = tune(base["primary"], soft)
        band = acc
        on_band = best_on(band, ink, "#FFFFFF")
        if contrast(on_band, band) < MIN_CONTRAST:
            band = tune(band, on_band)
        band_acc = on_band
        mut = tune(mix(fg, bg, 0.3), soft)
        band_mut = tune(mix(on_band, band, 0.22), band)
        art = (mix(bg, fg, 0.2), tune(base["second"], bg, 3.0), acc, soft)
        num = acc
        used_primary = acc

    palette = {
        "bg": bg, "fg": fg, "mut": mut, "acc": acc, "soft": soft, "num": num,
        "band": band, "on_band": on_band, "band_mut": band_mut, "band_acc": band_acc,
        "line": mix(bg, fg, 0.22), "band_line": mix(band, on_band, 0.24),
        "art1": art[0], "art2": art[1], "art3": art[2], "art4": art[3],
        "chip": fg, "on_chip": bg,
        "av_plate": band if style == "marquee" else mix(bg, fg, 0.14),
        "av_body": paper if style == "marquee" else fg,
        "av_head": acc, "av_extra": mix(bg, fg, 0.3) if style != "marquee" else mix(band, bg, 0.55),
    }
    pairs = [
        ("title on background", fg, bg), ("title on art tint", fg, soft), ("muted text", mut, soft),
        ("accent text", acc, soft), ("band text", on_band, band), ("band muted", band_mut, band),
        ("band accent", band_acc, band), ("chip text", palette["on_chip"], palette["chip"]),
        ("date numeral", num, soft),
    ]
    checks = [{"pair": name, "fg": a, "bg": b, "ratio": round(contrast(a, b), 2),
               "pass": contrast(a, b) >= MIN_CONTRAST} for name, a, b in pairs]
    if info["applied"]:
        info["used"] = {"primary": used_primary, "secondary": acc if style == "marquee" else base["second"]}
        for key, value in info["requested"].items():
            now = info["used"].get(key)
            if now and now != value:
                info["adjusted"].append({"role": key, "from": value, "to": now,
                                         "reason": "lightness tuned to reach %.1f:1" % MIN_CONTRAST})
    theme = {"id": style, "name": STYLE_NAMES[style], "palette": palette, "type": TYPE[style],
             "contrast": checks}
    return theme, info, errors
