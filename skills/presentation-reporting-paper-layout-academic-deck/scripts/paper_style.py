"""Paper Layout style engine for PPT-110 Paper Layout Academic Deck.

Provides three Paper Layout palette variants (journal-white, slate-academic, humanities-ivory),
all anchored on Noto Serif headings and booktabs editorial rules, seed-driven cover/palette
variations, WCAG AA >= 4.5:1 contrast & CIEDE2000 delta-E >= 18 semantic audit colour
protection, and compatibility with skilland.brand-profile/1 plus flat academic profiles.
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, replace
from pathlib import Path

from skilland_pptx import get_style
from skilland_pptx.richtext import TypeSpec
from skilland_pptx.styles import Palette, _roles, contrast_ratio

SKILL_DIR = Path(__file__).resolve().parents[1]
TOKENS_PATH = SKILL_DIR / "assets" / "styles" / "presentation-reporting-paper-layout-academic-deck.json"
PRESETS = ("journal-white", "slate-academic", "humanities-ivory")
DEFAULT_PRESET = "journal-white"
HEX_RE = re.compile(r"^#?[0-9A-Fa-f]{6}$")
SEMANTIC_KEYS = ("verified", "partial", "limitation")
ALLOWED_LATIN_FONTS = {"Noto Sans", "Noto Serif", "Liberation Sans", "Liberation Serif", "Carlito"}
CJK_LANGS = ("zh", "ja", "ko")


def load_tokens() -> dict:
    return json.loads(TOKENS_PATH.read_text(encoding="utf-8"))


def _lab(hex_rgb: str) -> tuple:
    h = hex_rgb.lstrip("#")
    rgb = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        rgb.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    r, g, b = rgb
    x = (r * 0.4124 + g * 0.3576 + b * 0.1805) / 0.95047
    y = r * 0.2126 + g * 0.7152 + b * 0.0722
    z = (r * 0.0193 + g * 0.1192 + b * 0.9505) / 1.08883

    def f(val):
        return val ** (1 / 3) if val > 0.008856 else 7.787 * val + 16 / 116

    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def delta_e2000(a: str, b: str) -> float:
    l1, a1, b1 = _lab(a)
    l2, a2, b2 = _lab(b)
    c1, c2 = math.hypot(a1, b1), math.hypot(a2, b2)
    cm = (c1 + c2) / 2
    g = 0.5 * (1 - math.sqrt(cm ** 7 / (cm ** 7 + 25 ** 7)))
    a1p, a2p = (1 + g) * a1, (1 + g) * a2
    c1p, c2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h1p = math.degrees(math.atan2(b1, a1p)) % 360
    h2p = math.degrees(math.atan2(b2, a2p)) % 360
    dlp = l2 - l1
    dcp = c2p - c1p
    if c1p * c2p == 0:
        dhp = 0.0
    elif abs(h2p - h1p) <= 180:
        dhp = h2p - h1p
    elif h2p - h1p > 180:
        dhp = h2p - h1p - 360
    else:
        dhp = h2p - h1p + 360
    d_hp = 2 * math.sqrt(c1p * c2p) * math.sin(math.radians(dhp / 2))
    lpm = (l1 + l2) / 2
    cpm = (c1p + c2p) / 2
    if c1p * c2p == 0:
        hpm = h1p + h2p
    elif abs(h1p - h2p) <= 180:
        hpm = (h1p + h2p) / 2
    elif h1p + h2p < 360:
        hpm = (h1p + h2p + 360) / 2
    else:
        hpm = (h1p + h2p - 360) / 2
    t_val = (1 - 0.17 * math.cos(math.radians(hpm - 30)) + 0.24 * math.cos(math.radians(2 * hpm))
             + 0.32 * math.cos(math.radians(3 * hpm + 6)) - 0.20 * math.cos(math.radians(4 * hpm - 63)))
    d_theta = 30 * math.exp(-(((hpm - 275) / 25) ** 2))
    rc = 2 * math.sqrt(cpm ** 7 / (cpm ** 7 + 25 ** 7))
    sl = 1 + (0.015 * (lpm - 50) ** 2) / math.sqrt(20 + (lpm - 50) ** 2)
    sc = 1 + 0.045 * cpm
    sh = 1 + 0.015 * cpm * t_val
    rt = -math.sin(math.radians(2 * d_theta)) * rc
    return math.sqrt((dlp / sl) ** 2 + (dcp / sc) ** 2 + (d_hp / sh) ** 2 + rt * (dcp / sc) * (d_hp / sh))


def _best_on_accent(hex_rgb: str) -> str:
    return "FFFFFF" if contrast_ratio("FFFFFF", hex_rgb) >= contrast_ratio("111827", hex_rgb) else "111827"


def _mix_tint(hex_rgb: str, bg_hex: str, ratio: float = 0.08) -> str:
    a = [int(hex_rgb[i:i + 2], 16) for i in (0, 2, 4)]
    b = [int(bg_hex[i:i + 2], 16) for i in (0, 2, 4)]
    mixed = [round(b[i] * (1 - ratio) + a[i] * ratio) for i in range(3)]
    return "".join(f"{v:02X}" for v in mixed)


def parse_brand_profile(raw: dict, *, base_dir: Path | None = None, lang: str = "en") -> dict:
    """Parse either a skilland.brand-profile/1 JSON or a flat university/lab profile JSON."""
    if not isinstance(raw, dict):
        raise ValueError("The brand/institution profile must be a JSON object.")

    out: dict = {"schema_version": ""}
    schema = raw.get("schema")
    if isinstance(schema, str) and schema.startswith("skilland.brand-profile/"):
        out["schema_version"] = schema
        major = schema.split("/", 1)[1].strip()
        colors = raw.get("colors") if isinstance(raw.get("colors"), dict) else {}
        accent = colors.get("accent") or raw.get("accent") or raw.get("brand_accent")
        if accent is not None:
            if not isinstance(accent, str) or not HEX_RE.match(accent):
                raise ValueError("brand profile colors.accent: use a six-digit hex colour such as #1B4965.")
            out["accent"] = accent.lstrip("#").upper()
        if major == "1":
            for ckey in ("accent_small_text", "on_accent"):
                val = colors.get(ckey)
                if isinstance(val, str) and HEX_RE.match(val):
                    out[ckey] = val.lstrip("#").upper()
            brand = raw.get("brand") if isinstance(raw.get("brand"), dict) else {}
            bname = brand.get("name")
            if isinstance(bname, dict):
                out["institution"] = str(bname.get(lang) or bname.get("en") or next(iter(bname.values()), "")).strip()
            elif isinstance(bname, str) and bname.strip():
                out["institution"] = bname.strip()
            fonts = raw.get("fonts") if isinstance(raw.get("fonts"), dict) else {}
            for src_key, dst_key in (("latin_display", "heading_font"), ("latin_text", "body_font")):
                fval = fonts.get(src_key)
                if isinstance(fval, str) and fval.strip() in ALLOWED_LATIN_FONTS:
                    out[dst_key] = fval.strip()
            sig = raw.get("signature") if isinstance(raw.get("signature"), dict) else {}
            if isinstance(sig.get("name"), str) and sig["name"].strip():
                out["author"] = sig["name"].strip()
            if isinstance(sig.get("email"), str) and sig["email"].strip():
                out["contact"] = sig["email"].strip()
            logo_rel = raw.get("logo_file") or raw.get("logo")
            if isinstance(logo_rel, str) and logo_rel.strip():
                candidate_path = (base_dir / logo_rel).resolve() if base_dir else Path(logo_rel)
                if candidate_path.is_file():
                    out["logo_path"] = str(candidate_path)
            if "logo_authorized" in raw and isinstance(raw["logo_authorized"], bool):
                out["logo_authorized"] = raw["logo_authorized"]
            academic = raw.get("academic") if isinstance(raw.get("academic"), dict) else {}
            for akey in ("institution", "department", "lab", "advisor", "degree", "venue", "citation_style", "footer", "preset", "size"):
                aval = academic.get(akey)
                if isinstance(aval, str) and aval.strip():
                    out[akey] = aval.strip()
        return out

    allowed_flat = {
        "name", "institution", "university", "department", "major", "lab", "advisor",
        "candidate", "author", "degree", "venue", "accent", "brand_accent", "footer",
        "preset", "size", "output_language", "citation_style", "contact", "logo_file",
        "logo", "logo_authorized", "about", "heading_font", "body_font",
    }
    unknown = sorted(set(raw) - allowed_flat)
    if unknown:
        raise ValueError(
            "The institution/brand profile has unknown keys: " + ", ".join(unknown)
            + ". Use skilland.brand-profile/1 or flat academic fields."
        )
    accent = raw.get("accent") or raw.get("brand_accent")
    if accent is not None:
        if not isinstance(accent, str) or not HEX_RE.match(accent):
            raise ValueError("brand accent: use a six-digit hex colour such as #1B4965.")
        out["accent"] = accent.lstrip("#").upper()
    inst = raw.get("institution") or raw.get("university") or raw.get("name")
    if inst is not None:
        if isinstance(inst, dict):
            out["institution"] = str(inst.get(lang) or inst.get("en") or "").strip()
        elif isinstance(inst, str):
            out["institution"] = inst.strip()
        else:
            raise ValueError("brand institution/name: use text.")
    for key in ("department", "major", "lab", "advisor", "candidate", "author", "degree", "venue",
                "footer", "preset", "size", "output_language", "citation_style", "contact"):
        if key in raw and raw[key] is not None:
            if not isinstance(raw[key], str):
                raise ValueError(f"brand {key}: use text.")
            dst = "author" if key == "candidate" else key
            out[dst] = raw[key].strip()
    for fkey in ("heading_font", "body_font"):
        if fkey in raw and raw[fkey] is not None:
            if not isinstance(raw[fkey], str) or raw[fkey].strip() not in ALLOWED_LATIN_FONTS:
                raise ValueError(f"brand {fkey}: must be an allowlisted PPT Latin font ({', '.join(sorted(ALLOWED_LATIN_FONTS))}).")
            out[fkey] = raw[fkey].strip()
    logo_rel = raw.get("logo_file") or raw.get("logo")
    if isinstance(logo_rel, str) and logo_rel.strip():
        candidate_path = (base_dir / logo_rel).resolve() if base_dir else Path(logo_rel)
        if candidate_path.is_file():
            out["logo_path"] = str(candidate_path)
    if "logo_authorized" in raw:
        if not isinstance(raw["logo_authorized"], bool):
            raise ValueError("brand logo_authorized: use true or false.")
        out["logo_authorized"] = raw["logo_authorized"]
    return out


@dataclass
class Look:
    preset: str
    name: str
    lang: str
    size: str
    c: dict
    fonts: dict
    type: dict
    dark: bool
    table_style: str
    cover_variant: str
    results_variant: str
    rotation: str
    seed: int
    brand_note: str = ""

    @property
    def cjk(self) -> bool:
        return self.lang in CJK_LANGS

    def spec(self, role: str, **kw) -> TypeSpec:
        t = self.type[role]
        size, minimum = float(t["size"]), float(t["min"])
        line = float(t.get("cjk_line", t["line"])) if self.cjk else float(t["line"])
        if role in ("title", "cover_title", "section_title") and self.cjk:
            scale = float(self.type.get("cjk_title_scale", 1.0))
            size = round(size * scale * 2) / 2
            minimum = round(max(minimum * scale, 18.0) * 2) / 2
        family = self.fonts["body"]
        if role in ("title", "cover_title", "section_title", "card_title"):
            family = self.fonts["heading"]
        elif role == "hero_number":
            family = self.fonts["numbers"]
        spec = TypeSpec(
            size=size, min_size=minimum, line_factor=line, color=self.c["text"],
            family=family, max_lines=t.get("max_lines"), step=0.5 if size <= 16 else 1.0,
        )
        if role in ("title", "cover_title", "section_title"):
            spec = spec.scaled(bold=True, color=self.c["title"], balance=True)
        elif role == "hero_number":
            spec = spec.scaled(bold=True, max_lines=1, line_factor=1.05, color=self.c["accent_text"])
        elif role == "card_title":
            spec = spec.scaled(bold=True, color=self.c["title"], balance=True)
        elif role == "kicker":
            spec = spec.scaled(bold=True, color=self.c["accent_text"])
        elif role in ("cover_subtitle", "caption", "footer", "running_head", "margin_note"):
            spec = spec.scaled(color=self.c["muted"])
        return spec.scaled(**kw) if kw else spec


def make_look(preset_key: str, lang: str, size: str, seed: int, brand: dict | None,
              tokens: dict | None = None, *, force_formal_degree: bool = False) -> Look:
    tokens = tokens or load_tokens()
    preset = tokens["presets"][preset_key]
    rotations = tokens["seed_plan"]["rotations"]
    rotation = rotations[(seed - 1) % len(rotations)]
    cover_variants = preset["variants"]["cover"]
    results_variants = preset["variants"]["results"]
    cover_variant = "formal-degree" if force_formal_degree else cover_variants[(seed - 1) % len(cover_variants)]
    results_variant = results_variants[(seed - 1) % len(results_variants)]

    colors = dict(preset["colors"])
    colors.update(preset["rotations"].get(rotation, {}))
    colors["accent_text"] = colors["accent"] if contrast_ratio(colors["accent"], colors["bg"]) >= 4.5 else colors["title"]
    fonts = dict(preset["fonts"])
    notes = []

    if brand:
        if brand.get("accent"):
            accent = str(brand["accent"]).lstrip("#").upper()
            close = [k for k in SEMANTIC_KEYS if delta_e2000(accent, colors[k]) < 18]
            small_candidate = str(brand.get("accent_small_text") or accent).lstrip("#").upper()
            readable = contrast_ratio(small_candidate, colors["bg"]) >= 4.5
            colors["accent"] = accent
            colors["accent_soft"] = _mix_tint(accent, colors["bg"], 0.08)
            colors["on_accent"] = str(brand.get("on_accent") or _best_on_accent(accent)).lstrip("#").upper()
            if close or not readable:
                reasons = []
                if close:
                    reasons.append("close to semantic colour " + "/".join(close))
                if not readable:
                    reasons.append("below 4.5:1 contrast on slide background")
                colors["accent_text"] = colors["title"]
                notes.append(f"brand accent #{accent} used for rules/bars only ({'; '.join(reasons)}); text keeps #{colors['title']}")
            else:
                colors["accent_text"] = small_candidate
                notes.append(f"brand accent #{accent} applied (schema: {brand.get('schema_version') or 'flat'}); semantic audit colours preserved")
        if brand.get("heading_font"):
            fonts["heading"] = brand["heading_font"]
            notes.append(f"heading font overridden to {fonts['heading']}")
        if brand.get("body_font"):
            fonts["body"] = brand["body_font"]
            notes.append(f"body font overridden to {fonts['body']}")

    return Look(
        preset=preset_key,
        name=preset["name"].get(lang, preset["name"]["en"]),
        lang=lang,
        size=size,
        c=colors,
        fonts=fonts,
        type=tokens["type"],
        dark=bool(preset["dark"]),
        table_style=preset["table_style"],
        cover_variant=cover_variant,
        results_variant=results_variant,
        rotation=rotation,
        seed=seed,
        brand_note="; ".join(notes),
    )


def deck_style(look: Look):
    c = look.c
    base = get_style("editorial")
    palette = Palette(
        background=c["bg"],
        surface=c["surface"],
        surface_alt=c["surface2"],
        text=c["text"],
        muted=c["muted"],
        line=c["line"],
        accent=c["accent"],
        accent2=c["verified"],
        accent3=c["partial"],
        accent4=c["limitation"],
        positive=c["verified"],
        negative=c["limitation"],
        warning=c["partial"],
        on_accent=c["on_accent"],
        title=c["title"],
        dark=look.dark,
    )
    heading, body = look.fonts["heading"], look.fonts["body"]
    roles = _roles(palette, heading, body, "present")
    roles["footer"] = replace(roles["footer"], color=c["muted"])
    return replace(
        base,
        key=f"ppt110-{look.preset}",
        label=look.name if look.lang == "en" else look.preset,
        palette=palette,
        heading_family=heading,
        body_family=body,
        roles=roles,
    )
