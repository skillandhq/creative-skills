"""Brief & skilland.brand-profile/1 loader, SVG security sanitizer, and logo integrity validator."""

from __future__ import annotations

import base64
import io
import json
import re
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

import lmlr_styles as styles

RASTER_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
LOGO_SUFFIXES = RASTER_SUFFIXES | {".svg"}
VALID_RATIOS = {"16x9", "1x1", "9x16"}
VALID_THEMES = ("dark", "light")
VALID_USAGES = ("intro", "outro", "both")
VALID_ENDINGS = ("auto", "exit", "hold")
VALID_ADAPT = ("auto", "plate", "monochrome", "none")

CJK_ZH_RE = re.compile(r"[\u4e00-\u9fff]")
CJK_JA_RE = re.compile(r"[\u3040-\u30ff]")
CJK_KO_RE = re.compile(r"[\uac00-\ud7af]")
ANY_CJK_RE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af\uf900-\ufaff]")

LIMITS = {
    "brand_name": (42, 20),
    "tagline": (72, 32),
    "url": (48, 36),
}

KNOWN_FIELDS = {
    "brand_name",
    "tagline",
    "url",
    "logo",
    "logo_dark",
    "logo_light",
    "accent",
    "accent_secondary",
    "brand_profile",
    "style",
    "usage",
    "ending",
    "duration_sec",
    "ratios",
    "themes",
    "alpha",
    "alpha_format",
    "logo_adapt",
    "logo_has_name",
    "show_brand_name",
    "language",
    "seed",
}


class BriefError(ValueError):
    def __init__(self, problems: list[str] | str):
        self.problems = list(problems) if isinstance(problems, list) else [str(problems)]
        super().__init__("\n".join(self.problems))


def detect_script_hint(text: str) -> str | None:
    if CJK_KO_RE.search(text):
        return "ko"
    if CJK_JA_RE.search(text):
        return "ja"
    if CJK_ZH_RE.search(text):
        return "zh"
    return None


def _norm_ratio(value: str) -> str | None:
    cleaned = str(value).strip().lower().replace(":", "x")
    return cleaned if cleaned in VALID_RATIOS else None


def parse_ratios_list(raw: Any) -> list[str]:
    if raw is None:
        return ["16x9", "1x1"]
    if isinstance(raw, str):
        items = [x.strip() for x in raw.split(",") if x.strip()]
    elif isinstance(raw, list):
        items = [str(x).strip() for x in raw if str(x).strip()]
    else:
        raise BriefError('"ratios" must be a list or comma-separated string of 16:9, 1:1, 9:16.')
    out: list[str] = []
    bad: list[str] = []
    for item in items:
        norm = _norm_ratio(item)
        if norm is None:
            bad.append(item)
        elif norm not in out:
            out.append(norm)
    if bad or not out:
        raise BriefError("Unsupported ratio(s): %s. Supported: 16:9, 1:1, 9:16." % (", ".join(bad) or "none"))
    return out


def parse_themes_list(raw: Any) -> list[str]:
    if raw is None:
        return ["dark", "light"]
    if isinstance(raw, str):
        items = [x.strip().lower() for x in raw.split(",") if x.strip()]
    elif isinstance(raw, list):
        items = [str(x).strip().lower() for x in raw if str(x).strip()]
    else:
        raise BriefError('"themes" must be a list or comma-separated string of dark, light.')
    out: list[str] = []
    bad: list[str] = []
    for item in items:
        if item not in VALID_THEMES:
            bad.append(item)
        elif item not in out:
            out.append(item)
    if bad or not out:
        raise BriefError("Unsupported theme(s): %s. Choose dark, light, or both." % (", ".join(bad) or "none"))
    return out


def read_brand_profile(path: Path, lang: str) -> tuple[dict[str, Any], list[str]]:
    """Read skilland.brand-profile/1 (or flat fallback) without modifying any files."""
    notes: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise BriefError("Could not read brand profile %s (%s)." % (path.name, exc))
    if not isinstance(data, dict):
        raise BriefError("Brand profile must be a JSON object.")

    schema = str(data.get("schema") or "")
    out: dict[str, Any] = {"schema": schema or "flat"}
    if schema and not schema.startswith("skilland.brand-profile/"):
        notes.append("Unrecognized brand profile schema '%s'; reading accent and fonts only." % schema)

    colors = data.get("colors") if isinstance(data.get("colors"), dict) else {}
    for cand in (colors.get("accent"), data.get("accent"), data.get("brand_accent")):
        if styles.is_hex(cand):
            out["accent"] = str(cand).strip().upper()
            break
    for cand2 in (colors.get("secondary"), colors.get("accent_secondary"), data.get("accent_secondary")):
        if styles.is_hex(cand2):
            out["accent_secondary"] = str(cand2).strip().upper()
            break

    if not schema or schema == "skilland.brand-profile/1":
        brand = data.get("brand") if isinstance(data.get("brand"), dict) else {}
        name_obj = brand.get("name") or data.get("brand_name") or data.get("name")
        if isinstance(name_obj, dict):
            picked = name_obj.get(lang) or name_obj.get("en") or next(
                (v for v in name_obj.values() if isinstance(v, str) and v.strip()), ""
            )
            if isinstance(picked, str) and picked.strip():
                out["brand_name"] = picked.strip()
        elif isinstance(name_obj, str) and name_obj.strip():
            out["brand_name"] = name_obj.strip()

        tag_obj = brand.get("tagline")
        if isinstance(tag_obj, dict):
            picked = tag_obj.get(lang) or tag_obj.get("en") or ""
            if isinstance(picked, str) and picked.strip():
                out["tagline"] = picked.strip()
        elif isinstance(tag_obj, str) and tag_obj.strip():
            out["tagline"] = tag_obj.strip()

        sig = data.get("signature") if isinstance(data.get("signature"), dict) else {}
        if isinstance(sig.get("url"), str) and sig["url"].strip():
            out["url"] = sig["url"].strip()

        base = path.resolve().parent
        wordmark_files = (
            (data.get("wordmark") or {}).get("files")
            if isinstance(data.get("wordmark"), dict)
            else {}
        ) or {}
        for rel in (
            data.get("logo_file"),
            data.get("logo"),
            wordmark_files.get("svg"),
            wordmark_files.get("png_1024"),
            wordmark_files.get("png_2048"),
        ):
            if isinstance(rel, str) and rel.strip():
                cand_path = (base / rel).resolve()
                if cand_path.is_file():
                    out["logo"] = str(cand_path)
                    break
        if isinstance(wordmark_files.get("svg_reversed"), str):
            rev_path = (base / wordmark_files["svg_reversed"]).resolve()
            if rev_path.is_file():
                out["logo_dark"] = str(rev_path)

    return out, notes


def inspect_svg(path: Path, where: str) -> dict[str, Any]:
    """Sanitize SVG (no script/events/foreignObject/external refs) and extract exact aspect ratio."""
    try:
        raw_bytes = path.read_bytes()
    except OSError as exc:
        raise BriefError("%s could not be read (%s)." % (where, exc))
    text = raw_bytes.decode("utf-8", "replace")
    lowered = text.lower()
    if "<script" in lowered or re.search(r"\son[a-z]+\s*=", lowered) or "<foreignobject" in lowered:
        raise BriefError("%s contains scripts, event handlers, or foreignObject; export a clean plain SVG or PNG." % where)
    for ref in re.findall(r"(?:href|src)\s*=\s*[\"']([^\"']*)", text, flags=re.I):
        if not ref.startswith(("#", "data:image/")):
            raise BriefError("%s references an external resource (%s); embed assets or export a PNG." % (where, ref[:48]))
    if re.search(r"url\(\s*[\"']?(?!#)", lowered) or "@import" in lowered:
        raise BriefError("%s loads external stylesheets or URLs; export a self-contained SVG or PNG." % where)

    root = re.search(r"<svg\b[^>]*>", text, flags=re.I | re.S)
    if not root:
        raise BriefError("%s is not a valid SVG file (missing <svg> root element)." % where)
    tag = root.group(0)

    def attr(name: str) -> str | None:
        m = re.search(r"\s%s\s*=\s*[\"']([^\"']+)" % name, tag, flags=re.I)
        return m.group(1).strip() if m else None

    vb = attr("viewBox")
    width = height = None
    if vb:
        parts = [float(p) for p in re.split(r"[\s,]+", vb) if p]
        if len(parts) == 4 and parts[2] > 0 and parts[3] > 0:
            width, height = parts[2], parts[3]
    if width is None or height is None:
        try:
            w_raw = re.sub(r"(?:px|pt|mm|cm|in)$", "", attr("width") or "", flags=re.I)
            h_raw = re.sub(r"(?:px|pt|mm|cm|in)$", "", attr("height") or "", flags=re.I)
            width = float(w_raw)
            height = float(h_raw)
        except ValueError:
            raise BriefError("%s needs a valid viewBox or numeric width and height attributes." % where)
    if width <= 0 or height <= 0:
        raise BriefError("%s has non-positive dimensions (%sx%s)." % (where, width, height))

    aspect = width / height
    scale = 1024.0 / max(width, height)
    norm_w = max(1, int(round(width * scale)))
    norm_h = max(1, int(round(height * scale)))

    new_tag = re.sub(r"\s(?:width|height|preserveAspectRatio)\s*=\s*[\"'][^\"']*[\"']", "", tag, flags=re.I)
    if not vb:
        suffix = " />" if tag.endswith("/>") else ">"
        new_tag = new_tag[:-1].rstrip("/") + ' viewBox="0 0 %g %g"%s' % (width, height, suffix)
    new_tag = new_tag.replace(
        "<svg",
        '<svg width="%d" height="%d" preserveAspectRatio="xMidYMid meet"' % (norm_w, norm_h),
        1,
    )
    sanitized = text.replace(tag, new_tag, 1).encode("utf-8")
    data_uri = "data:image/svg+xml;base64," + base64.b64encode(sanitized).decode("ascii")
    return {
        "kind": "svg",
        "path": str(path),
        "file_name": path.name,
        "src_w": round(width, 3),
        "src_h": round(height, 3),
        "norm_w": norm_w,
        "norm_h": norm_h,
        "aspect_ratio": round(aspect, 6),
        "has_alpha": True,
        "data_uri": data_uri,
        "low_res_note": None,
    }


def inspect_raster(path: Path, where: str) -> dict[str, Any]:
    """Validate raster logo (PNG/WebP/JPG), normalize EXIF, keep full alpha, preserve exact aspect ratio."""
    try:
        im = Image.open(path)
        im.load()
    except (OSError, ValueError) as exc:
        raise BriefError("%s could not be opened as an image (%s)." % (where, exc))
    im = ImageOps.exif_transpose(im)
    has_alpha = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
    rgba = im.convert("RGBA")
    src_w, src_h = rgba.size
    if src_w < 16 or src_h < 16:
        raise BriefError("%s is too small (%dx%d px); supply at least 64 px or an SVG." % (where, src_w, src_h))
    aspect = src_w / src_h

    low_res_note = None
    if max(src_w, src_h) < 512:
        low_res_note = (
            "%s is %dx%d px; rendering caps upscale at 1.35x to avoid blur. Use an SVG or >=1024 px PNG for sharpest results."
            % (where, src_w, src_h)
        )

    out_im = rgba
    if max(src_w, src_h) > 2048:
        sc = 2048.0 / max(src_w, src_h)
        out_im = rgba.resize((max(1, round(src_w * sc)), max(1, round(src_h * sc))), Image.Resampling.LANCZOS)

    buf = io.BytesIO()
    out_im.save(buf, "PNG", optimize=False)
    data_uri = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
    return {
        "kind": "raster",
        "path": str(path),
        "file_name": path.name,
        "src_w": src_w,
        "src_h": src_h,
        "norm_w": out_im.size[0],
        "norm_h": out_im.size[1],
        "aspect_ratio": round(aspect, 6),
        "has_alpha": bool(has_alpha),
        "data_uri": data_uri,
        "low_res_note": low_res_note,
        "rgba_image": out_im,
    }


def inspect_logo_file(path: Path, where: str) -> dict[str, Any]:
    if not path.is_file():
        raise BriefError("%s was not found: %s" % (where, path))
    suf = path.suffix.lower()
    if suf == ".svg":
        return inspect_svg(path, where)
    if suf in RASTER_SUFFIXES:
        return inspect_raster(path, where)
    raise BriefError("%s must be SVG, PNG, WebP, or JPEG (got %s)." % (where, suf or "no extension"))


def _validate_text(value: Any, key: str, lang: str, required: bool = False) -> str:
    if value is None or str(value).strip() == "":
        if required:
            raise BriefError('Missing required "%s": supply the brand name as it should appear on screen.' % key)
        return ""
    if not isinstance(value, str):
        raise BriefError('"%s" must be a text string.' % key)
    cleaned = " ".join(value.split())
    if lang == "en" and ANY_CJK_RE.search(cleaned):
        hint = detect_script_hint(cleaned) or "zh"
        raise BriefError(
            '"%s" contains %s characters while language is "en". Pass --language %s (or set "language": "%s") so the matching CJK fonts are verified.'
            % (key, hint.upper(), hint, hint)
        )
    latin_max, cjk_max = LIMITS[key]
    limit = cjk_max if ANY_CJK_RE.search(cleaned) else latin_max
    if len(cleaned) > limit:
        raise BriefError('"%s" is %d characters (limit %d for a 3-6 s logo reveal). Shorten it and rerun.' % (key, len(cleaned), limit))
    return cleaned


def load_brief(
    brief_path: Path | None,
    overrides: dict[str, Any],
) -> dict[str, Any]:
    """Load and validate brief + brand_profile + CLI overrides. Lists every problem at once."""
    raw: dict[str, Any] = {}
    base_dir = Path.cwd()
    if brief_path is not None:
        try:
            raw = json.loads(brief_path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as exc:
            raise BriefError("Could not read brief JSON %s (%s)." % (brief_path, exc))
        if not isinstance(raw, dict):
            raise BriefError("Brief file must contain a JSON object.")
        base_dir = brief_path.resolve().parent

    problems: list[str] = []
    notes: list[str] = []

    unknown = sorted(k for k in raw if k not in KNOWN_FIELDS)
    if unknown:
        notes.append("Ignored unrecognized brief fields: %s." % ", ".join(unknown))

    lang = overrides.get("language") or raw.get("language") or "en"
    if lang not in styles.LANGS:
        problems.append('"language" must be one of: en, zh, ja, ko (got %r).' % lang)
        lang = "en"

    profile_data: dict[str, Any] = {}
    profile_ref = overrides.get("profile") or raw.get("brand_profile")
    profile_path_str = None
    if profile_ref:
        p = Path(str(profile_ref))
        if not p.is_absolute():
            p = (base_dir / p).resolve()
        if not p.is_file():
            problems.append("Brand profile not found: %s" % profile_ref)
        else:
            try:
                profile_data, p_notes = read_brand_profile(p, lang)
                notes.extend(p_notes)
                profile_path_str = str(p)
            except BriefError as exc:
                problems.extend(exc.problems)

    def pick(key: str, default: Any = None) -> Any:
        if overrides.get(key) is not None:
            return overrides[key]
        if key in raw and raw[key] is not None:
            return raw[key]
        if key in profile_data and profile_data[key] is not None:
            return profile_data[key]
        return default

    def attempt(fn, fallback=None):
        try:
            return fn()
        except BriefError as exc:
            problems.extend(exc.problems)
            return fallback

    brand_name = attempt(lambda: _validate_text(pick("brand_name"), "brand_name", lang, required=True), "")
    tagline = attempt(lambda: _validate_text(pick("tagline", ""), "tagline", lang, required=False), "")
    url = attempt(lambda: _validate_text(pick("url", ""), "url", lang, required=False), "")

    style_raw = pick("style", styles.DEFAULT_STYLE)
    style_id = str(style_raw).strip().lower()
    if style_id != styles.STYLE_ID:
        problems.append(
            '"style" is locked to "%s" in Liquid Morph Logo Reveal (got %r). For multi-style reveals use Logo Reveal Studio.'
            % (styles.STYLE_ID, style_raw)
        )
        style_id = styles.STYLE_ID

    usage = str(pick("usage", "intro")).strip().lower()
    if usage not in VALID_USAGES:
        problems.append('"usage" must be intro, outro, or both (got %r).' % usage)
        usage = "intro"

    ending = str(pick("ending", "auto")).strip().lower()
    if ending not in VALID_ENDINGS:
        problems.append('"ending" must be auto, exit, or hold (got %r).' % ending)
        ending = "auto"

    dur_raw = pick("duration_sec", 4.0)
    try:
        duration_sec = float(dur_raw)
        if not (3.0 <= duration_sec <= 6.0):
            problems.append('"duration_sec" must be between 3.0 and 6.0 seconds (got %s).' % dur_raw)
            duration_sec = max(3.0, min(6.0, duration_sec))
    except (TypeError, ValueError):
        problems.append('"duration_sec" must be a number between 3.0 and 6.0 (got %r).' % dur_raw)
        duration_sec = 4.0

    ratios = attempt(lambda: parse_ratios_list(pick("ratios", None)), ["16x9", "1x1"])
    themes = attempt(lambda: parse_themes_list(pick("themes", None)), ["dark", "light"])

    alpha = bool(pick("alpha", True))
    if overrides.get("no_alpha"):
        alpha = False

    alpha_format = str(pick("alpha_format", "webm")).strip().lower()
    if alpha_format not in ("webm", "mov", "both"):
        problems.append('"alpha_format" must be webm, mov, or both (got %r).' % alpha_format)
        alpha_format = "webm"
    if overrides.get("mov") and alpha_format == "webm":
        alpha_format = "both"

    accent = pick("accent", None)
    if accent is not None:
        if not styles.is_hex(accent):
            problems.append('"accent" must be a hex color like #2454B3 (got %r).' % accent)
            accent = None
        else:
            accent = str(accent).strip().upper()

    accent_secondary = pick("accent_secondary", None)
    if accent_secondary is not None:
        if not styles.is_hex(accent_secondary):
            problems.append('"accent_secondary" must be a hex color like #6D4FD8 (got %r).' % accent_secondary)
            accent_secondary = None
        else:
            accent_secondary = str(accent_secondary).strip().upper()

    logo_adapt = str(pick("logo_adapt", "auto")).strip().lower()
    if logo_adapt not in VALID_ADAPT:
        problems.append('"logo_adapt" must be auto, plate, monochrome, or none (got %r).' % logo_adapt)
        logo_adapt = "auto"

    seed_raw = pick("seed", 0)
    if isinstance(seed_raw, bool) or not isinstance(seed_raw, int) or not (0 <= seed_raw <= 9999):
        problems.append('"seed" must be an integer from 0 to 9999.')
        seed = 0
    else:
        seed = seed_raw

    def resolve_asset_path(val: Any) -> Path | None:
        if not val:
            return None
        p = Path(str(val))
        if p.is_absolute():
            return p
        return (base_dir / p).resolve()

    logo_primary_ref = overrides.get("logo") or raw.get("logo") or profile_data.get("logo")
    logo_dark_ref = overrides.get("logo_dark") or raw.get("logo_dark") or profile_data.get("logo_dark")
    logo_light_ref = overrides.get("logo_light") or raw.get("logo_light")

    logos: dict[str, dict[str, Any] | None] = {"primary": None, "dark": None, "light": None}
    if logo_primary_ref:
        p = resolve_asset_path(logo_primary_ref)
        logos["primary"] = attempt(lambda: inspect_logo_file(p, "logo"))
    if logo_dark_ref:
        p = resolve_asset_path(logo_dark_ref)
        logos["dark"] = attempt(lambda: inspect_logo_file(p, "logo_dark"))
    if logo_light_ref:
        p = resolve_asset_path(logo_light_ref)
        logos["light"] = attempt(lambda: inspect_logo_file(p, "logo_light"))

    if not logos["primary"] and not logo_primary_ref:
        missing_theme_logos = [
            t for t in themes if not logos[t] and not (logo_dark_ref if t == "dark" else logo_light_ref)
        ]
        if missing_theme_logos:
            problems.append(
                'Missing required logo file ("logo" SVG or PNG, or dedicated logo_dark / logo_light). Supply the user\'s own logo file; no placeholder logo is invented.'
            )

    for key in ("primary", "dark", "light"):
        info = logos[key]
        if info and info.get("low_res_note"):
            notes.append(info["low_res_note"])

    primary_ref = logos["primary"] or logos["dark"] or logos["light"]
    logo_has_name_raw = pick("logo_has_name", "auto")
    if logo_has_name_raw not in ("auto", True, False):
        problems.append('"logo_has_name" must be "auto", true, or false.')
        logo_has_name_raw = "auto"
    if logo_has_name_raw == "auto":
        logo_has_name = bool(primary_ref and primary_ref["aspect_ratio"] >= 2.15)
    else:
        logo_has_name = bool(logo_has_name_raw)

    show_name_raw = pick("show_brand_name", "auto")
    if show_name_raw not in ("auto", True, False):
        problems.append('"show_brand_name" must be "auto", true, or false.')
        show_name_raw = "auto"
    show_brand_name = (not logo_has_name) if show_name_raw == "auto" else bool(show_name_raw)

    if problems:
        raise BriefError(problems)

    return {
        "brand_name": brand_name,
        "tagline": tagline,
        "url": url,
        "style": style_id,
        "usage": usage,
        "ending": ending,
        "duration_sec": round(duration_sec, 2),
        "ratios": ratios,
        "themes": themes,
        "alpha": alpha,
        "alpha_format": alpha_format,
        "accent": accent,
        "accent_secondary": accent_secondary,
        "logo_adapt": logo_adapt,
        "logo_has_name": logo_has_name,
        "show_brand_name": show_brand_name,
        "language": lang,
        "seed": seed,
        "brand_profile": profile_path_str,
        "logos": logos,
        "notes": notes,
    }
