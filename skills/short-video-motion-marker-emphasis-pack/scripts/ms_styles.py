"""Marker Sketch style specification loader, light-paper WCAG accent calibration, font needs, and profile I/O."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import sk_fonts

SKILL_ROOT = Path(__file__).resolve().parent.parent
STYLE_FILE = SKILL_ROOT / "assets" / "styles" / "marker-emphasis.json"
FONTS_FILE = SKILL_ROOT / "assets" / "fonts.json"

HEX_RE = re.compile(r"^#?[0-9A-Fa-f]{6}$")


def load_style_spec() -> dict[str, Any]:
    return json.loads(STYLE_FILE.read_text(encoding="utf-8"))


def load_fonts_spec() -> dict[str, Any]:
    return json.loads(FONTS_FILE.read_text(encoding="utf-8"))


def normalize_hex(value: str) -> str:
    cleaned = value.strip()
    if not HEX_RE.match(cleaned):
        raise ValueError("Invalid hex colour '%s'. Use #RRGGBB format." % value)
    if not cleaned.startswith("#"):
        cleaned = "#" + cleaned
    return cleaned.upper()


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    h = normalize_hex(value)[1:]
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_to_hex(rgb: tuple[float, float, float]) -> str:
    r, g, b = (max(0, min(255, int(round(c)))) for c in rgb)
    return "#%02X%02X%02X" % (r, g, b)


def relative_luminance(rgb: tuple[int, int, int]) -> float:
    def channel(c: int) -> float:
        s = c / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = rgb
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast_ratio(hex_a: str, hex_b: str) -> float:
    la = relative_luminance(hex_to_rgb(hex_a))
    lb = relative_luminance(hex_to_rgb(hex_b))
    hi, lo = (la, lb) if la >= lb else (lb, la)
    return (hi + 0.05) / (lo + 0.05)


def mix_hex(hex_a: str, hex_b: str, weight_b: float) -> str:
    ra, ga, ba = hex_to_rgb(hex_a)
    rb, gb, bb = hex_to_rgb(hex_b)
    w = max(0.0, min(1.0, weight_b))
    return rgb_to_hex((
        ra + (rb - ra) * w,
        ga + (gb - ga) * w,
        ba + (bb - ba) * w,
    ))


def best_ink_for_fill(fill_hex: str, dark_ink: str = "#1C1E21", light_ink: str = "#FAF6EE") -> tuple[str, float]:
    c_dark = contrast_ratio(fill_hex, dark_ink)
    c_light = contrast_ratio(fill_hex, light_ink)
    if c_dark >= c_light:
        return dark_ink, c_dark
    return light_ink, c_light


def calibrate_accent_on_paper(
    accent_hex: str, paper_hex: str, min_contrast: float = 4.5
) -> tuple[str, str, str, float, list[str]]:
    """Ensure custom accent ink reaches >= min_contrast against warm light paper; also build a bright highlighter tint."""
    notes: list[str] = []
    original = normalize_hex(accent_hex)
    current = original
    ratio = contrast_ratio(current, paper_hex)
    if ratio < min_contrast:
        r, g, b = hex_to_rgb(current)
        for step in range(1, 33):
            factor = 1.0 - (step / 34.0)
            cand = rgb_to_hex((r * factor, g * factor, b * factor))
            c = contrast_ratio(cand, paper_hex)
            if c >= min_contrast:
                current = cand
                ratio = c
                notes.append(
                    "Calibrated custom accent %s -> %s for %.2f:1 contrast against warm paper %s."
                    % (original, current, ratio, paper_hex)
                )
                break
    ink, _ = best_ink_for_fill(current)
    # Build a vibrant light highlighter swipe derived from the user's colour that keeps charcoal ink >= 8:1
    marker_tint = mix_hex(original, "#FFFFFF", 0.42)
    if contrast_ratio(marker_tint, "#1C1E21") < 8.0:
        marker_tint = mix_hex(original, "#FFFFFF", 0.62)
    return current, ink, marker_tint, round(ratio, 2), notes


def resolve_theme(
    spec: dict[str, Any],
    palette_name: str | None = None,
    seed: int = 1,
    accent: str | None = None,
) -> dict[str, Any]:
    seeds = spec.get("seeds", [])
    seed_idx = (max(1, int(seed)) - 1) % max(1, len(seeds))
    seed_cfg = dict(seeds[seed_idx]) if seeds else {
        "id": 1, "palette": "mint-paper", "tilt_deg": -1.8, "tape_style": "corner", "doodle": "lightbulb"
    }
    chosen_palette = palette_name or seed_cfg.get("palette", "mint-paper")
    palettes = spec["palettes"]
    if chosen_palette not in palettes:
        raise ValueError("Unknown palette '%s'. Choose one of: %s." % (chosen_palette, ", ".join(palettes.keys())))
    colors = dict(palettes[chosen_palette])
    notes: list[str] = []
    accent_contrast = round(contrast_ratio(colors["accent"], colors["paper"]), 2)
    if accent:
        cal_hex, cal_ink, marker_tint, accent_contrast, cal_notes = calibrate_accent_on_paper(
            accent, colors["paper"], float(spec.get("accent_min_contrast", 4.5))
        )
        colors["accent"] = cal_hex
        colors["accent_ink"] = cal_ink
        colors["marker"] = marker_tint
        colors["marker_soft"] = mix_hex(marker_tint, colors["paper"], 0.35)
        notes.extend(cal_notes)
    return {
        "palette_id": chosen_palette,
        "palette_name": colors.get("name", chosen_palette),
        "seed": seed_cfg.get("id", seed),
        "tilt_deg": float(seed_cfg.get("tilt_deg", -1.8)),
        "tape_style": seed_cfg.get("tape_style", "corner"),
        "doodle": seed_cfg.get("doodle", "lightbulb"),
        "colors": colors,
        "accent_contrast": accent_contrast,
        "notes": notes,
    }


def build_font_needs(lang: str) -> list[sk_fonts.FontNeed]:
    spec = load_fonts_spec()
    needs: list[sk_fonts.FontNeed] = []
    for item in spec["latin"]:
        needs.append(
            sk_fonts.FontNeed(
                key=item["key"],
                family=item["family"],
                weights=tuple(item["weights"]),
                purpose=item["purpose"],
                download=item["download"],
                file_hints=tuple(item.get("file_hints", ())),
            )
        )
    if lang in spec.get("cjk", {}):
        cjk = spec["cjk"][lang]
        alts = tuple(a["family"] for a in cjk.get("alternates", []))
        needs.append(
            sk_fonts.FontNeed(
                key=cjk["key"],
                family=cjk["family"],
                weights=tuple(cjk["weights"]),
                purpose=cjk["purpose"],
                download=cjk["download"],
                alternates=alts,
                file_hints=tuple(cjk.get("file_hints", ())),
            )
        )
    return needs


def font_family_stacks(lang: str) -> dict[str, str]:
    """CSS font stacks referencing only registered private families from sk_fonts (no system fallbacks)."""
    if lang in ("zh", "ja", "ko"):
        return {
            "display": "'display', 'cjk'",
            "hand": "'hand', 'cjk'",
            "body": "'body', 'cjk'",
            "caption": "'cjk', 'body'",
        }
    return {
        "display": "'display', 'hand', 'body'",
        "hand": "'hand', 'body'",
        "body": "'body'",
        "caption": "'body'",
    }


def load_profile(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    if not p.is_file():
        raise ValueError("Profile file not found: %s" % p)
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Profile must be a JSON object.")
    return data


def save_profile(path: str | Path, settings: dict[str, Any]) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": "skilland.marker-emphasis-profile/1",
        "palette": settings.get("palette", "mint-paper"),
        "seed": settings.get("seed", 1),
        "accent": settings.get("accent"),
        "language": settings.get("language", "en"),
        "canvas": settings.get("canvas", "both"),
        "clip_format": settings.get("clip_format", "mov"),
        "burn_captions": settings.get("burn_captions", True),
    }
    p.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return p
