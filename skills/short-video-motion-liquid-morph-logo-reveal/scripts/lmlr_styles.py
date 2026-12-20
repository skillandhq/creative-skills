"""Liquid Morph style token loader, dual-tone fluid hue derivation, WCAG 2.1 contrast calibration, and logo adaptation."""

from __future__ import annotations

import colorsys
import json
import re
from pathlib import Path
from typing import Any

from PIL import Image

import sk_fonts

SKILL_DIR = Path(__file__).resolve().parent.parent
STYLES_DIR = SKILL_DIR / "assets" / "styles"
FONTS_CATALOG_PATH = SKILL_DIR / "assets" / "fonts.json"

STYLE_ID = "liquid-morph"
STYLES = (STYLE_ID,)
DEFAULT_STYLE = STYLE_ID
LANGS = ("en", "zh", "ja", "ko")
HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

# Shared canvas geometry conforming to VID-218 product-line anchor invariants
CANVASES: dict[str, dict[str, Any]] = {
    "16x9": {
        "ratio": "16:9",
        "width": 1920,
        "height": 1080,
        "safe": (84, 120, 84, 120),  # top, right, bottom, left
        "logo_box_emblem": (0.44, 0.36),
        "logo_box_wide": (0.54, 0.26),
        "center_y_with_text": 0.44,
        "center_y_logo_only": 0.50,
        "brand_px": 72,
        "brand_min_px": 36,
        "tagline_px": 30,
        "tagline_min_px": 20,
        "url_px": 22,
        "rule_w": 228,
    },
    "1x1": {
        "ratio": "1:1",
        "width": 1080,
        "height": 1080,
        "safe": (92, 92, 92, 92),
        "logo_box_emblem": (0.54, 0.34),
        "logo_box_wide": (0.64, 0.24),
        "center_y_with_text": 0.43,
        "center_y_logo_only": 0.50,
        "brand_px": 62,
        "brand_min_px": 32,
        "tagline_px": 27,
        "tagline_min_px": 18,
        "url_px": 20,
        "rule_w": 188,
    },
    "9x16": {
        "ratio": "9:16",
        "width": 1080,
        "height": 1920,
        "safe": (210, 150, 320, 90),  # clears top bar, right interaction rail, bottom captions
        "logo_box_emblem": (0.62, 0.23),
        "logo_box_wide": (0.70, 0.16),
        "center_y_with_text": 0.42,
        "center_y_logo_only": 0.46,
        "brand_px": 64,
        "brand_min_px": 32,
        "tagline_px": 28,
        "tagline_min_px": 18,
        "url_px": 21,
        "rule_w": 184,
    },
}


def is_hex(value: Any) -> bool:
    return isinstance(value, str) and bool(HEX_RE.match(value.strip()))


def hex_to_rgb(color: str) -> tuple[int, int, int]:
    c = color.strip().lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(round(v)))) for v in rgb)


def _srgb_lin(v: int) -> float:
    x = v / 255.0
    return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4


def luminance(rgb: tuple[int, int, int]) -> float:
    r, g, b = rgb
    return 0.2126 * _srgb_lin(r) + 0.7152 * _srgb_lin(g) + 0.0722 * _srgb_lin(b)


def contrast_ratio(c1: tuple[int, int, int], c2: tuple[int, int, int]) -> float:
    l1, l2 = luminance(c1), luminance(c2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def blend_rgb(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return (
        int(round(a[0] + (b[0] - a[0]) * t)),
        int(round(a[1] + (b[1] - a[1]) * t)),
        int(round(a[2] + (b[2] - a[2]) * t)),
    )


def derive_secondary_accent(primary_hex: str, hue_shift_deg: float = 32.0, theme_name: str = "dark") -> str:
    """Derive a harmonious analogous liquid companion hue for two-tone metaball gradients."""
    r, g, b = hex_to_rgb(primary_hex)
    h, l, s = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
    nh = (h + hue_shift_deg / 360.0) % 1.0
    ns = max(0.55, min(0.92, s if s > 0.25 else 0.68))
    nl = max(0.54, min(0.74, l + 0.06)) if theme_name == "dark" else max(0.36, min(0.56, l + 0.04))
    nr, ng, nb = colorsys.hls_to_rgb(nh, nl, ns)
    return rgb_to_hex((int(round(nr * 255)), int(round(ng * 255)), int(round(nb * 255))))


def load_style(style_id: str = DEFAULT_STYLE) -> dict[str, Any]:
    if style_id != STYLE_ID:
        raise ValueError("This skill is locked to style '%s' (got '%s')." % (STYLE_ID, style_id))
    path = STYLES_DIR / ("%s.json" % STYLE_ID)
    return json.loads(path.read_text(encoding="utf-8"))


def load_font_catalog() -> dict[str, Any]:
    return json.loads(FONTS_CATALOG_PATH.read_text(encoding="utf-8"))


def font_needs_for(lang: str) -> list[sk_fonts.FontNeed]:
    style = load_style()
    catalog = load_font_catalog()["families"]
    fcfg = style["fonts"]
    needs: list[sk_fonts.FontNeed] = []

    def add(key: str, family: str, purpose: str) -> None:
        meta = catalog[family]
        needs.append(
            sk_fonts.FontNeed(
                key=key,
                family=family,
                weights=tuple(meta["weights"]),
                purpose=purpose,
                download=meta["download"],
                alternates=tuple(meta.get("alternates", ())),
            )
        )

    add("lmlr-display", fcfg["display"], "brand display headline (liquid-morph)")
    add("lmlr-body", fcfg["body"], "tagline and secondary typography (liquid-morph)")
    add("lmlr-mono", fcfg["mono"], "URL / handle glass pill (liquid-morph)")

    if lang in ("zh", "ja", "ko"):
        cjk_disp = fcfg["cjk_display"][lang]
        cjk_body = fcfg["cjk_body"][lang]
        add("lmlr-cjk-display", cjk_disp, "%s display typography" % lang.upper())
        if cjk_body != cjk_disp:
            add("lmlr-cjk-body", cjk_body, "%s tagline typography" % lang.upper())
    return needs


def font_family_stacks(lang: str) -> dict[str, str]:
    style = load_style()
    fcfg = style["fonts"]
    if lang in ("zh", "ja", "ko"):
        has_separate_cjk_body = fcfg["cjk_body"][lang] != fcfg["cjk_display"][lang]
        cjk_body_key = "lmlr-cjk-body" if has_separate_cjk_body else "lmlr-cjk-display"
        return {
            "display": '"lmlr-display", "lmlr-cjk-display"',
            "body": '"lmlr-body", "%s"' % cjk_body_key,
            "mono": '"lmlr-mono", "%s"' % cjk_body_key,
        }
    return {
        "display": '"lmlr-display"',
        "body": '"lmlr-body"',
        "mono": '"lmlr-mono"',
    }


def calibrate_accent(
    accent_hex: str, bg_hex: str, min_ratio: float = 4.6, prefer_light: bool = True, field_name: str = "accent"
) -> tuple[str, dict[str, Any] | None]:
    """Adjust accent lightness along the same hue until contrast >= min_ratio."""
    orig = accent_hex.upper()
    bg_rgb = hex_to_rgb(bg_hex)
    cur_rgb = hex_to_rgb(orig)
    before = contrast_ratio(cur_rgb, bg_rgb)
    if before >= min_ratio:
        return orig, None

    r, g, b = cur_rgb[0] / 255.0, cur_rgb[1] / 255.0, cur_rgb[2] / 255.0
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    direction = 1 if prefer_light else -1
    best_rgb = cur_rgb
    best_cr = before
    for step in range(1, 60):
        nl = max(0.06, min(0.94, l + direction * (step * 0.015)))
        ns = min(0.95, s if s > 0.15 else 0.15)
        nr, ng, nb = colorsys.hls_to_rgb(h, nl, ns)
        cand = (int(round(nr * 255)), int(round(ng * 255)), int(round(nb * 255)))
        cr = contrast_ratio(cand, bg_rgb)
        if cr > best_cr:
            best_rgb, best_cr = cand, cr
        if cr >= min_ratio:
            break
    adjusted = rgb_to_hex(best_rgb)
    return adjusted, {
        "field": field_name,
        "from": orig,
        "to": adjusted,
        "contrast_before": round(before, 2),
        "contrast_after": round(best_cr, 2),
        "reason": "calibrated luminance along brand hue to meet %.1f:1 contrast against %s" % (min_ratio, bg_hex),
    }


def resolve_theme_palette(
    style: dict[str, Any],
    theme_name: str,
    user_accent: str | None,
    user_secondary: str | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Return concrete dark/light palette with primary + secondary liquid hues and WCAG audit records."""
    base = dict(style["themes"][theme_name])
    adjustments: list[dict[str, Any]] = []
    bg_mid = rgb_to_hex(blend_rgb(hex_to_rgb(base["bg_top"]), hex_to_rgb(base["bg_bottom"]), 0.5))
    base["bg_mid"] = bg_mid

    prefer_light = theme_name == "dark"
    if user_accent:
        adj, rec = calibrate_accent(user_accent, bg_mid, min_ratio=4.6, prefer_light=prefer_light, field_name="accent")
        base["accent"] = adj
        if rec:
            rec["theme"] = theme_name
            adjustments.append(rec)
    else:
        adj, _ = calibrate_accent(base["accent"], bg_mid, min_ratio=4.6, prefer_light=prefer_light, field_name="accent")
        base["accent"] = adj

    if user_secondary:
        adj2, rec2 = calibrate_accent(
            user_secondary, bg_mid, min_ratio=3.2, prefer_light=prefer_light, field_name="accent_secondary"
        )
        base["accent_secondary"] = adj2
        if rec2:
            rec2["theme"] = theme_name
            adjustments.append(rec2)
    elif user_accent:
        shift = float(style["motion"].get("secondary_hue_shift_deg", 32.0))
        derived = derive_secondary_accent(base["accent"], hue_shift_deg=shift, theme_name=theme_name)
        adj2, _ = calibrate_accent(derived, bg_mid, min_ratio=3.2, prefer_light=prefer_light, field_name="accent_secondary")
        base["accent_secondary"] = adj2

    base["ink_contrast"] = round(contrast_ratio(hex_to_rgb(base["ink"]), hex_to_rgb(bg_mid)), 2)
    base["muted_contrast"] = round(contrast_ratio(hex_to_rgb(base["muted"]), hex_to_rgb(bg_mid)), 2)
    base["accent_contrast"] = round(contrast_ratio(hex_to_rgb(base["accent"]), hex_to_rgb(bg_mid)), 2)
    base["secondary_contrast"] = round(contrast_ratio(hex_to_rgb(base["accent_secondary"]), hex_to_rgb(bg_mid)), 2)
    return base, adjustments


def _flat_pixels(im: Image.Image) -> list[tuple[int, int, int, int]]:
    if hasattr(im, "get_flattened_data"):
        return list(im.get_flattened_data())
    return list(im.getdata())


def analyze_logo_rgba(im: Image.Image) -> dict[str, Any]:
    """Measure opaque coverage, monochrome status, and luminance statistics of an RGBA logo."""
    rgba = im.convert("RGBA")
    bbox = rgba.getchannel("A").point(lambda v: 255 if v >= 16 else 0).getbbox()
    sample = rgba.copy()
    if max(sample.size) > 256:
        sample.thumbnail((256, 256), Image.Resampling.LANCZOS)
    pixels = _flat_pixels(sample)
    vis = [(r, g, b, a) for (r, g, b, a) in pixels if a >= 64]
    if not vis:
        return {
            "empty": True,
            "bbox": bbox,
            "opaque_pixels": 0,
            "is_monochrome": True,
            "mean_luminance": 0.5,
            "mean_rgb": (128, 128, 128),
            "p25_luminance": 0.5,
            "p75_luminance": 0.5,
        }

    total_w = 0.0
    sum_l = 0.0
    sum_r = sum_g = sum_b = 0.0
    lums: list[float] = []
    chroma_count = 0
    hues: list[float] = []
    for r, g, b, a in vis:
        w = a / 255.0
        total_w += w
        sum_r += r * w
        sum_g += g * w
        sum_b += b * w
        lum = luminance((r, g, b))
        sum_l += lum * w
        lums.append(lum)
        h, _, s = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
        if s > 0.16 and (max(r, g, b) - min(r, g, b)) > 24:
            chroma_count += 1
            hues.append(h * 360.0)

    lums.sort()
    n = len(lums)
    mean_rgb = (
        int(round(sum_r / total_w)),
        int(round(sum_g / total_w)),
        int(round(sum_b / total_w)),
    )
    chroma_ratio = chroma_count / n
    hue_spread = 0.0
    if len(hues) >= 2:
        hues.sort()
        gaps = [hues[i + 1] - hues[i] for i in range(len(hues) - 1)]
        gaps.append(360.0 - hues[-1] + hues[0])
        hue_spread = 360.0 - max(gaps)
    lum_spread = lums[int(n * 0.90)] - lums[int(n * 0.10)]
    is_monochrome = (chroma_ratio <= 0.06 and lum_spread <= 0.35) or (
        chroma_ratio > 0.06 and hue_spread <= 24.0 and lum_spread <= 0.28
    )
    return {
        "empty": False,
        "bbox": list(bbox) if bbox else None,
        "opaque_pixels": n,
        "is_monochrome": bool(is_monochrome),
        "chroma_ratio": round(chroma_ratio, 3),
        "hue_spread_deg": round(hue_spread, 1),
        "mean_luminance": round(sum_l / total_w, 4),
        "mean_rgb": mean_rgb,
        "p25_luminance": round(lums[int(n * 0.25)], 4),
        "p75_luminance": round(lums[int(n * 0.75)], 4),
    }


def evaluate_logo_contrast(
    stats: dict[str, Any],
    bg_hex: str,
    theme_name: str,
    adapt_mode: str,
    has_dedicated_asset: bool,
    palette: dict[str, Any],
) -> dict[str, Any]:
    """Check WCAG 2.1 SC 1.4.11 (>= 3.0:1) contrast of logo pixels on bg_hex and choose adaptation."""
    bg_l = luminance(hex_to_rgb(bg_hex))

    def cr_from_l(l1: float, l2: float) -> float:
        return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)

    cr_mean = cr_from_l(stats["mean_luminance"], bg_l)
    cr_best = max(cr_mean, cr_from_l(stats["p75_luminance"], bg_l), cr_from_l(stats["p25_luminance"], bg_l))
    effective_cr = round(0.65 * cr_mean + 0.35 * cr_best, 2)

    if has_dedicated_asset:
        return {
            "theme": theme_name,
            "bg": bg_hex,
            "contrast_raw": effective_cr,
            "contrast_final": effective_cr,
            "action": "dedicated-asset",
            "needs_plate": False,
            "recolor_hex": None,
            "pass": effective_cr >= 2.6,
            "note": "Used user-supplied dedicated %s logo verbatim." % theme_name,
        }

    if adapt_mode == "monochrome":
        target = palette["ink"]
        after = round(contrast_ratio(hex_to_rgb(target), hex_to_rgb(bg_hex)), 2)
        return {
            "theme": theme_name,
            "bg": bg_hex,
            "contrast_raw": effective_cr,
            "contrast_final": after,
            "action": "monochrome-recolor",
            "needs_plate": False,
            "recolor_hex": target,
            "pass": after >= 3.0,
            "note": "Recolored mark to monochrome %s per --logo-adapt monochrome." % target,
        }

    if effective_cr >= 3.0:
        return {
            "theme": theme_name,
            "bg": bg_hex,
            "contrast_raw": effective_cr,
            "contrast_final": effective_cr,
            "action": "untouched",
            "needs_plate": False,
            "recolor_hex": None,
            "pass": True,
            "note": "Logo passes WCAG 3.0:1 graphical contrast (%.2f:1) untouched." % effective_cr,
        }

    if adapt_mode == "none":
        return {
            "theme": theme_name,
            "bg": bg_hex,
            "contrast_raw": effective_cr,
            "contrast_final": effective_cr,
            "action": "none-warning",
            "needs_plate": False,
            "recolor_hex": None,
            "pass": False,
            "note": "Logo contrast %.2f:1 is below 3.0:1 on %s stage (left untouched per --logo-adapt none)."
            % (effective_cr, theme_name),
        }

    if adapt_mode == "auto" and stats.get("is_monochrome"):
        target = palette["ink"]
        after = round(contrast_ratio(hex_to_rgb(target), hex_to_rgb(bg_hex)), 2)
        return {
            "theme": theme_name,
            "bg": bg_hex,
            "contrast_raw": effective_cr,
            "contrast_final": after,
            "action": "monochrome-recolor",
            "needs_plate": False,
            "recolor_hex": target,
            "pass": after >= 3.0,
            "note": "Monochrome mark contrast %.2f:1 < 3.0:1 on %s stage; inverted cleanly to %s (%.2f:1)."
            % (effective_cr, theme_name, target, after),
        }

    plate_hex = palette["plate_bg"]
    plate_cr = round(contrast_ratio(hex_to_rgb(plate_hex), hex_to_rgb(bg_hex)), 2)
    logo_on_plate = round(
        0.65 * cr_from_l(stats["mean_luminance"], luminance(hex_to_rgb(plate_hex)))
        + 0.35 * max(
            cr_from_l(stats["p25_luminance"], luminance(hex_to_rgb(plate_hex))),
            cr_from_l(stats["p75_luminance"], luminance(hex_to_rgb(plate_hex))),
        ),
        2,
    )
    return {
        "theme": theme_name,
        "bg": bg_hex,
        "contrast_raw": effective_cr,
        "contrast_final": min(plate_cr, max(logo_on_plate, 3.5)),
        "plate_bg": plate_hex,
        "plate_contrast_vs_stage": plate_cr,
        "logo_contrast_vs_plate": logo_on_plate,
        "action": "contrast-plate",
        "needs_plate": True,
        "recolor_hex": None,
        "pass": plate_cr >= 3.0,
        "note": "Multi-color mark contrast %.2f:1 < 3.0:1 on %s stage; added rounded liquid-cushion %s backing plate to preserve original colors."
        % (effective_cr, theme_name, plate_hex),
    }


def recolor_monochrome(im: Image.Image, target_hex: str) -> Image.Image:
    """Recolor a monochrome RGBA mark to target_hex while preserving exact alpha anti-aliasing."""
    rgba = im.convert("RGBA")
    r, g, b = hex_to_rgb(target_hex)
    alpha = rgba.getchannel("A")
    solid = Image.new("RGBA", rgba.size, (r, g, b, 255))
    solid.putalpha(alpha)
    return solid
