"""Three built-in Anchor styles, WCAG 2.1 contrast calibration, and 4-language UI strings (pure stdlib)."""

from __future__ import annotations

import re

THEMES: tuple[str, ...] = ("clean-editorial", "dark-glass-pro", "warm-consumer")

HEX_RE = re.compile(r"^#?[0-9a-fA-F]{6}$")

THEME_PALETTES: dict[str, dict] = {
    "clean-editorial": {
        "name": "Clean Editorial",
        "mode": "light",
        "bg": "#F6F8FC",
        "bg_end": "#E8EEF7",
        "surface": "#FFFFFF",
        "surface_alt": "#EEF3FA",
        "ink": "#0F172A",
        "muted": "#475569",
        "border": "#CBD5E1",
        "accent": "#2563EB",
        "accent_text": "#1D4ED8",
        "secondary": "#059669",
        "secondary_text": "#047857",
        "glow_a": "rgba(37, 99, 235, 0.16)",
        "glow_b": "rgba(14, 165, 233, 0.12)",
        "grid_line": "rgba(15, 23, 42, 0.045)",
        "bezel_outer": "#1E293B",
        "bezel_inner": "#0B1120",
        "bezel_rim": "#94A3B8",
        "bezel_shadow": "rgba(15, 23, 42, 0.24)",
        "chip_bg": "rgba(255, 255, 255, 0.94)",
        "chip_border": "rgba(15, 23, 42, 0.10)",
        "pill_bg": "rgba(37, 99, 235, 0.10)",
        "display_font": "disp-bold",
        "body_font": "sans",
        "mono_font": "mono",
        "headline_weight": 800,
        "headline_tracking": "-0.03em",
        "card_radius": 24,
        "decor": "editorial-grid",
    },
    "dark-glass-pro": {
        "name": "Dark Glass Pro",
        "mode": "dark",
        "bg": "#070B14",
        "bg_end": "#10192D",
        "surface": "#111A2E",
        "surface_alt": "#16233E",
        "ink": "#F8FAFC",
        "muted": "#94A3B8",
        "border": "#243352",
        "accent": "#38BDF8",
        "accent_text": "#7DD3FC",
        "secondary": "#818CF8",
        "secondary_text": "#A5B4FC",
        "glow_a": "rgba(56, 189, 248, 0.26)",
        "glow_b": "rgba(129, 140, 248, 0.22)",
        "grid_line": "rgba(148, 163, 184, 0.07)",
        "bezel_outer": "#334155",
        "bezel_inner": "#030712",
        "bezel_rim": "#64748B",
        "bezel_shadow": "rgba(2, 6, 23, 0.72)",
        "chip_bg": "rgba(17, 26, 46, 0.88)",
        "chip_border": "rgba(125, 211, 252, 0.28)",
        "pill_bg": "rgba(56, 189, 248, 0.15)",
        "display_font": "disp-bold",
        "body_font": "sans",
        "mono_font": "mono",
        "headline_weight": 800,
        "headline_tracking": "-0.025em",
        "card_radius": 26,
        "decor": "dark-glow",
    },
    "warm-consumer": {
        "name": "Warm Consumer",
        "mode": "light",
        "bg": "#FBF5EC",
        "bg_end": "#F2E5D2",
        "surface": "#FFFDF9",
        "surface_alt": "#F6EBDC",
        "ink": "#1F1812",
        "muted": "#5E4F42",
        "border": "#DFCBB3",
        "accent": "#D9532F",
        "accent_text": "#B83B1B",
        "secondary": "#2B7A58",
        "secondary_text": "#206144",
        "glow_a": "rgba(217, 83, 47, 0.15)",
        "glow_b": "rgba(234, 179, 8, 0.14)",
        "grid_line": "rgba(31, 24, 18, 0.04)",
        "bezel_outer": "#29221C",
        "bezel_inner": "#120F0C",
        "bezel_rim": "#C8B8A6",
        "bezel_shadow": "rgba(63, 43, 24, 0.22)",
        "chip_bg": "rgba(255, 253, 249, 0.95)",
        "chip_border": "rgba(184, 59, 27, 0.16)",
        "pill_bg": "rgba(217, 83, 47, 0.12)",
        "display_font": "disp-serif",
        "body_font": "sans",
        "mono_font": "mono",
        "headline_weight": 400,
        "headline_tracking": "-0.015em",
        "card_radius": 30,
        "decor": "warm-arcs",
    },
}

UI_STRINGS: dict[str, dict[str, str]] = {
    "en": {
        "default_availability": "iOS · iPadOS · Android",
        "placeholder_label": "App Screenshot Slot",
        "placeholder_hint": "Bind local PNG/JPG screenshot via brief.screenshots",
        "store_ios": "App Store",
        "store_play": "Google Play",
        "tablet_tag": "iPadOS Workspace",
        "feature_tag": "Featured on Mobile",
    },
    "zh": {
        "default_availability": "支持 iOS · iPadOS · Android",
        "placeholder_label": "应用界面截图槽位",
        "placeholder_hint": "请在 brief.screenshots 中绑定本地 PNG/JPG 实机截图",
        "store_ios": "App Store",
        "store_play": "Google Play",
        "tablet_tag": "iPad 大屏体验",
        "feature_tag": "移动端全场景体验",
    },
    "ja": {
        "default_availability": "iOS · iPadOS · Android 対応",
        "placeholder_label": "アプリ画面スロット",
        "placeholder_hint": "brief.screenshots にローカル PNG/JPG を指定してください",
        "store_ios": "App Store",
        "store_play": "Google Play",
        "tablet_tag": "iPad 大画面レイアウト",
        "feature_tag": "モバイルアプリ紹介",
    },
    "ko": {
        "default_availability": "iOS · iPadOS · Android 지원",
        "placeholder_label": "앱 스크린샷 슬롯",
        "placeholder_hint": "brief.screenshots에서 로컬 PNG/JPG 화면을 연결하세요",
        "store_ios": "App Store",
        "store_play": "Google Play",
        "tablet_tag": "iPad 대화면 레이아웃",
        "feature_tag": "모바일 앱 미리보기",
    },
}


def normalize_hex(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    s = value.strip()
    if not HEX_RE.match(s):
        return None
    if not s.startswith("#"):
        s = "#" + s
    return s.upper()


def _hex_to_rgb(hx: str) -> tuple[int, int, int]:
    s = hx.lstrip("#")
    return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)


def _rgb_to_hex(r: int, g: int, b: int) -> str:
    return "#{:02X}{:02X}{:02X}".format(
        max(0, min(255, int(round(r)))),
        max(0, min(255, int(round(g)))),
        max(0, min(255, int(round(b)))),
    )


def _rgba(hx: str, alpha: float) -> str:
    r, g, b = _hex_to_rgb(hx)
    return f"rgba({r}, {g}, {b}, {alpha:.2f})"


def relative_luminance(hx: str) -> float:
    r, g, b = _hex_to_rgb(hx)
    vals = []
    for c in (r, g, b):
        s = c / 255.0
        vals.append(s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4)
    return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]


def contrast_ratio(c1: str, c2: str) -> float:
    l1 = relative_luminance(c1)
    l2 = relative_luminance(c2)
    hi, lo = (l1, l2) if l1 >= l2 else (l2, l1)
    return round((hi + 0.05) / (lo + 0.05), 2)


def pick_on_color(bg_hex: str) -> str:
    return "#FFFFFF" if contrast_ratio("#FFFFFF", bg_hex) >= contrast_ratio("#0F172A", bg_hex) else "#0F172A"


def ensure_contrast(fg_hex: str, bg_hex: str, min_ratio: float = 4.5) -> str:
    if contrast_ratio(fg_hex, bg_hex) >= min_ratio:
        return fg_hex
    bg_is_dark = relative_luminance(bg_hex) < 0.35
    target = (255, 255, 255) if bg_is_dark else (12, 18, 30)
    r0, g0, b0 = _hex_to_rgb(fg_hex)
    for step in range(1, 25):
        t = step / 24.0
        cand = _rgb_to_hex(
            r0 + (target[0] - r0) * t,
            g0 + (target[1] - g0) * t,
            b0 + (target[2] - b0) * t,
        )
        if contrast_ratio(cand, bg_hex) >= min_ratio:
            return cand
    return "#FFFFFF" if bg_is_dark else "#0F172A"


def resolve_theme(theme_id: str, brand_profile: dict | None = None) -> tuple[dict, dict]:
    """Return resolved theme tokens and WCAG contrast audit report."""
    tid = theme_id if theme_id in THEME_PALETTES else "clean-editorial"
    tok = dict(THEME_PALETTES[tid])
    overrides_log: list[dict] = []

    if isinstance(brand_profile, dict):
        colors = brand_profile.get("colors") if isinstance(brand_profile.get("colors"), dict) else {}
        req_accent = normalize_hex(colors.get("accent") or colors.get("primary"))
        req_secondary = normalize_hex(colors.get("accent_2") or colors.get("secondary"))
        if req_accent:
            cal_text = ensure_contrast(req_accent, tok["bg"], 4.5)
            tok["accent"] = req_accent
            tok["accent_text"] = cal_text
            tok["glow_a"] = _rgba(req_accent, 0.24 if tok["mode"] == "dark" else 0.16)
            tok["pill_bg"] = _rgba(req_accent, 0.16 if tok["mode"] == "dark" else 0.11)
            if tok["mode"] == "dark":
                tok["chip_border"] = _rgba(cal_text, 0.30)
            else:
                tok["chip_border"] = _rgba(req_accent, 0.18)
            overrides_log.append({
                "token": "accent",
                "requested": req_accent,
                "calibrated_text": cal_text,
                "contrast_vs_bg": contrast_ratio(cal_text, tok["bg"]),
            })
        if req_secondary:
            cal_sec = ensure_contrast(req_secondary, tok["bg"], 4.5)
            tok["secondary"] = req_secondary
            tok["secondary_text"] = cal_sec
            tok["glow_b"] = _rgba(req_secondary, 0.20 if tok["mode"] == "dark" else 0.13)
            overrides_log.append({
                "token": "secondary",
                "requested": req_secondary,
                "calibrated_text": cal_sec,
                "contrast_vs_bg": contrast_ratio(cal_sec, tok["bg"]),
            })

    tok["on_accent"] = pick_on_color(tok["accent"])
    tok["on_secondary"] = pick_on_color(tok["secondary"])
    tok["id"] = tid

    contrast_info = {
        "theme": tid,
        "ink_vs_bg": contrast_ratio(tok["ink"], tok["bg"]),
        "muted_vs_bg": contrast_ratio(tok["muted"], tok["bg"]),
        "accent_text_vs_bg": contrast_ratio(tok["accent_text"], tok["bg"]),
        "on_accent_vs_accent": contrast_ratio(tok["on_accent"], tok["accent"]),
        "overrides": overrides_log,
    }
    return tok, contrast_info
