"""Brief parsing, rights validation, mesh palette & WCAG accent guardrails, compliance scan and number checks."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

from PIL import Image

import sk_numbers

SUPPORTED_LANGS = ("en", "zh", "ja", "ko")
PALETTE_NAMES = ("aurora-violet", "sunset-coral", "mint-cobalt")
HEX_RE = re.compile(r"^#?([0-9A-Fa-f]{6})$")


class BriefError(Exception):
    """Actionable problem in the campaign brief or input files."""


@dataclass
class ComplianceHit:
    category: str
    lang: str
    field_name: str
    severity: str
    matched: str
    reason: str
    status: str  # "blocked" | "confirmed" | "check"
    source: str = ""


@dataclass
class PriceInfo:
    currency: str
    regular_dec: Decimal | None
    sale_dec: Decimal
    regular_str: str
    sale_str: str
    savings_str: str
    discount_pct_str: str
    label: str
    offer_terms: str


@dataclass
class LangCopy:
    lang: str
    kicker: str
    headline: str
    short_headline: str
    short_headline_drafted: bool
    subhead: str
    cta: str
    specs: list[str]
    price: PriceInfo | None
    landing_domain: str
    confirmed_claims: list[dict]


@dataclass
class ProductAsset:
    source_path: Path
    render_path: Path
    kind: str  # "svg" | "cutout-png" | "photo"
    width: int
    height: int
    is_cutout: bool
    note: str = ""


@dataclass
class BriefData:
    brief_path: Path
    raw: dict
    campaign_slug: str
    brand_name: str
    product_name: str
    palette_name: str
    palette: dict
    accent_note: str
    grain: bool
    rights: dict
    rights_issues: list[str]
    asset: ProductAsset | None
    copies: dict[str, LangCopy]
    compliance_hits: list[ComplianceHit] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    ledger: sk_numbers.Ledger = field(default_factory=sk_numbers.Ledger)
    source_numbers: set[str] = field(default_factory=set)


def _slugify(text: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return clean[:48] or "mesh-ad"


def _hex_to_rgb(value: str) -> tuple[int, int, int] | None:
    m = HEX_RE.match((value or "").strip())
    if not m:
        return None
    h = m.group(1)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _rel_lum(rgb: tuple[int, int, int]) -> float:
    parts = []
    for ch in rgb:
        s = ch / 255.0
        parts.append(s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4)
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.7220 * parts[2]


def contrast_ratio(hex_a: str, hex_b: str) -> float:
    a, b = _hex_to_rgb(hex_a), _hex_to_rgb(hex_b)
    if not a or not b:
        return 1.0
    la, lb = _rel_lum(a), _rel_lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def load_style_tokens(skill_dir: Path) -> dict:
    path = skill_dir / "assets" / "styles" / "mesh-gradient.json"
    return json.loads(path.read_text(encoding="utf-8"))


def load_sizes_config(skill_dir: Path) -> dict:
    path = skill_dir / "assets" / "sizes.json"
    return json.loads(path.read_text(encoding="utf-8"))


def resolve_sizes(sizes_arg: str, config: dict) -> list[dict]:
    by_id = {item["id"]: item for item in config["sizes"]}
    groups = config.get("groups") or {}
    tokens = [t.strip() for t in (sizes_arg or "all").split(",") if t.strip()]
    chosen_ids: list[str] = []
    unknown: list[str] = []
    for tok in tokens:
        if tok in groups:
            for sid in groups[tok]:
                if sid not in chosen_ids:
                    chosen_ids.append(sid)
        elif tok in by_id:
            if tok not in chosen_ids:
                chosen_ids.append(tok)
        else:
            unknown.append(tok)
    if unknown:
        valid = ", ".join(list(groups.keys()) + list(by_id.keys()))
        raise BriefError("Unknown size(s): %s. Valid groups or sizes: %s." % (", ".join(unknown), valid))
    if not chosen_ids:
        raise BriefError("No sizes selected.")
    return [by_id[sid] for sid in chosen_ids]


def parse_langs(langs_arg: str) -> list[str]:
    langs = [item.strip().lower() for item in (langs_arg or "en").split(",") if item.strip()]
    if not langs:
        raise BriefError("Specify at least one language with --langs (en, zh, ja, ko).")
    bad = [lang for lang in langs if lang not in SUPPORTED_LANGS]
    if bad:
        raise BriefError(
            "Unsupported language(s): %s. Supported in this version: %s."
            % (", ".join(bad), ", ".join(SUPPORTED_LANGS))
        )
    return list(dict.fromkeys(langs))


def _load_compliance_rules(skill_dir: Path) -> list[tuple[str, str, str, re.Pattern, str]]:
    path = skill_dir / "assets" / "compliance" / "terms.txt"
    rules = []
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) < 5:
            continue
        cat, lang, sev, pat, reason = parts[:5]
        rules.append((cat, lang, sev, re.compile(pat, re.IGNORECASE), reason))
    return rules


def _draft_short_headline(headline: str, lang: str, limit: int) -> str:
    text = re.sub(r"\s+", " ", headline.strip())
    if len(text) <= limit:
        return text
    if lang in ("zh", "ja"):
        for sep in ("，", "、", "。", "：", "；", " ", "・"):
            if sep in text:
                head = text.split(sep)[0].strip()
                if 4 <= len(head) <= limit:
                    return head
        return text[:limit].rstrip("，。、：；・ ")
    words = text.split(" ")
    out = []
    for w in words:
        cand = " ".join(out + [w])
        if len(cand) <= limit:
            out.append(w)
        else:
            break
    if out:
        return " ".join(out).rstrip(",.;:!?-")
    return text[:limit].rstrip()


def _resolve_palette(tokens: dict, palette_name: str, brand_accent: str | None) -> tuple[dict, str]:
    palettes = tokens["palettes"]
    if palette_name not in palettes:
        raise BriefError("Unknown palette %r. Choose from: %s." % (palette_name, ", ".join(PALETTE_NAMES)))
    pal = dict(palettes[palette_name])
    note = "Using default %s mesh palette CTA accent (%s on %s)." % (palette_name, pal["on_accent"], pal["accent"])
    if brand_accent:
        rgb = _hex_to_rgb(brand_accent)
        if not rgb:
            note = "Ignored invalid brand_accent %r; kept %s palette default %s." % (
                brand_accent,
                palette_name,
                pal["accent"],
            )
            return pal, note
        hex_code = "#%02X%02X%02X" % rgb
        cr_bg = contrast_ratio(hex_code, pal["bg_audit"])
        cr_white = contrast_ratio("#FFFFFF", hex_code)
        cr_dark = contrast_ratio("#0F172A", hex_code)
        on_hex, on_cr = ("#FFFFFF", cr_white) if cr_white >= cr_dark else ("#0F172A", cr_dark)
        if cr_bg >= 3.2 and on_cr >= 4.5:
            r, g, b = rgb
            pal["accent"] = hex_code
            pal["on_accent"] = on_hex
            pal["accent_glow"] = "rgba(%d, %d, %d, 0.42)" % (r, g, b)
            pal["orb_1"] = "rgba(%d, %d, %d, 0.72)" % (r, g, b)
            pal["halo_color"] = "rgba(%d, %d, %d, 0.36)" % (r, g, b)
            note = (
                "Applied brand_accent %s to CTA pill and primary aura orb "
                "(contrast %.2f:1 on canvas; %s label contrast %.2f:1)."
                % (hex_code, cr_bg, on_hex, on_cr)
            )
        else:
            note = (
                "Kept %s default CTA accent %s because brand_accent %s failed WCAG guardrail "
                "(%.2f:1 on canvas, need >=3.2:1; best label %.2f:1, need >=4.5:1)."
                % (palette_name, pal["accent"], hex_code, cr_bg, on_cr)
            )
    return pal, note


def _prepare_product_image(raw_path: str, brief_dir: Path, work_dir: Path | None) -> ProductAsset:
    if not raw_path or not str(raw_path).strip():
        raise BriefError("Missing required field 'product_image' in brief.")
    p = Path(str(raw_path).strip())
    if not p.is_absolute():
        p = (brief_dir / p).resolve()
    if not p.is_file():
        raise BriefError("Product image file not found: %s." % p)

    suffix = p.suffix.lower()
    if suffix == ".svg":
        text = p.read_text(encoding="utf-8", errors="replace")
        w, h = 800, 600
        vb = re.search(r'viewBox\s*=\s*["\']\s*[\d.\-]+\s+[\d.\-]+\s+([\d.]+)\s+([\d.]+)\s*["\']', text)
        if vb:
            w, h = max(1, int(round(float(vb.group(1))))), max(1, int(round(float(vb.group(2)))))
        return ProductAsset(
            source_path=p,
            render_path=p,
            kind="svg",
            width=w,
            height=h,
            is_cutout=True,
            note="Vector SVG asset rendered directly with floating aura halo and soft drop shadow.",
        )

    if suffix not in (".png", ".jpg", ".jpeg", ".webp"):
        raise BriefError("Unsupported product_image format %r. Use PNG, SVG, JPG, or WebP." % suffix)

    with Image.open(p) as img:
        orig_w, orig_h = img.size
        has_alpha = img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info)
        if has_alpha:
            rgba = img.convert("RGBA")
            alpha = rgba.getchannel("A")
            min_a, _ = alpha.getextrema()
            if min_a < 245:
                bbox = alpha.point(lambda a: 255 if a > 12 else 0).getbbox()
                if bbox:
                    pad = 4
                    left = max(0, bbox[0] - pad)
                    top = max(0, bbox[1] - pad)
                    right = min(orig_w, bbox[2] + pad)
                    bottom = min(orig_h, bbox[3] + pad)
                    trimmed = rgba.crop((left, top, right, bottom))
                else:
                    trimmed = rgba
                tw, th = trimmed.size
                out_path = p
                if work_dir is not None:
                    work_dir.mkdir(parents=True, exist_ok=True)
                    out_path = work_dir / "product-trimmed.png"
                    trimmed.save(out_path, format="PNG")
                return ProductAsset(
                    source_path=p,
                    render_path=out_path,
                    kind="cutout-png",
                    width=tw,
                    height=th,
                    is_cutout=True,
                    note="Transparent PNG cutout trimmed to 4 px margin (%dx%d -> %dx%d)."
                    % (orig_w, orig_h, tw, th),
                )
        return ProductAsset(
            source_path=p,
            render_path=p,
            kind="photo",
            width=orig_w,
            height=orig_h,
            is_cutout=False,
            note="Opaque product photo/screenshot (%dx%d); presented inside a floating frosted glass frame."
            % (orig_w, orig_h),
        )


def _parse_price(raw_price: dict | None, lang: str, ledger: sk_numbers.Ledger, warnings: list[str]) -> PriceInfo | None:
    if not raw_price:
        return None
    if not isinstance(raw_price, dict):
        raise BriefError("copy.%s.price must be an object." % lang)
    default_ccy = {"en": "USD", "zh": "CNY", "ja": "JPY", "ko": "KRW"}.get(lang, "USD")
    currency = str(raw_price.get("currency") or default_ccy).strip().upper()
    if raw_price.get("sale") is None:
        raise BriefError("copy.%s.price requires 'sale' (current offer price)." % lang)
    try:
        sale_dec = sk_numbers.parse_amount(raw_price.get("sale"), "copy.%s.price.sale" % lang, currency=currency)
        regular_dec = None
        if raw_price.get("regular") is not None:
            regular_dec = sk_numbers.parse_amount(
                raw_price.get("regular"), "copy.%s.price.regular" % lang, currency=currency
            )
    except sk_numbers.NumberError as err:
        raise BriefError(str(err)) from err

    places = sk_numbers.money_places(currency)
    sale_str = sk_numbers.money(sale_dec, currency)
    ledger.add(sale_str, sale_dec, "brief copy.%s.price.sale" % lang, "%s sale price" % lang)

    regular_str = ""
    savings_str = ""
    discount_pct_str = ""
    if regular_dec is not None:
        if sale_dec > regular_dec:
            raise BriefError(
                "copy.%s.price: sale price (%s) is higher than regular price (%s)."
                % (lang, sale_str, sk_numbers.money(regular_dec, currency))
            )
        regular_str = sk_numbers.money(regular_dec, currency)
        ledger.add(regular_str, regular_dec, "brief copy.%s.price.regular" % lang, "%s regular price" % lang)
        savings = regular_dec - sale_dec
        if savings > 0:
            savings_str = sk_numbers.money(savings, currency)
            ledger.add(
                savings_str,
                savings,
                "regular (%s) - sale (%s)" % (regular_dec, sale_dec),
                "%s savings" % lang,
            )
            if raw_price.get("stated_savings") is not None:
                try:
                    stated_sav = sk_numbers.parse_amount(
                        raw_price["stated_savings"], "copy.%s.price.stated_savings" % lang, currency=currency
                    )
                    ledger.check("copy.%s.price.stated_savings" % lang, savings, stated_sav, places)
                except sk_numbers.NumberError as err:
                    raise BriefError(str(err)) from err
            ratio_val = sk_numbers.ratio(savings, regular_dec)
            if ratio_val is not None:
                pct_val = ratio_val * Decimal(100)
                discount_pct_str = sk_numbers.percent(ratio_val, 0)
                ledger.add(
                    discount_pct_str,
                    pct_val,
                    "(regular - sale) / regular * 100",
                    "%s discount percent" % lang,
                )
                if raw_price.get("stated_discount_pct") is not None:
                    try:
                        stated_pct = sk_numbers.parse_amount(
                            raw_price["stated_discount_pct"], "copy.%s.price.stated_discount_pct" % lang
                        )
                        ledger.check("copy.%s.price.stated_discount_pct" % lang, pct_val, stated_pct, 0, "%")
                    except sk_numbers.NumberError as err:
                        raise BriefError(str(err)) from err

    label = str(raw_price.get("label") or "").strip()
    terms = str(raw_price.get("offer_terms") or "").strip()
    if regular_dec is not None and sale_dec < regular_dec and not terms:
        warnings.append(
            "copy.%s.price: discounted offer has no 'offer_terms' (state validity dates and timezone)." % lang
        )

    return PriceInfo(
        currency=currency,
        regular_dec=regular_dec,
        sale_dec=sale_dec,
        regular_str=regular_str,
        sale_str=sale_str,
        savings_str=savings_str,
        discount_pct_str=discount_pct_str,
        label=label,
        offer_terms=terms,
    )


def _match_confirmed(matched: str, confirmed: list[dict]) -> str | None:
    low = matched.strip().lower()
    for item in confirmed:
        if not isinstance(item, dict):
            continue
        term = str(item.get("term") or "").strip().lower()
        source = str(item.get("source") or "").strip()
        if term and source and (term == low or term in low or low in term):
            return source
    return None


def _scan_compliance(
    copies: dict[str, LangCopy],
    rules: list[tuple[str, str, str, re.Pattern, str]],
) -> list[ComplianceHit]:
    hits: list[ComplianceHit] = []
    for lang, lc in copies.items():
        fields = [
            ("kicker", lc.kicker),
            ("headline", lc.headline),
            ("short_headline", lc.short_headline),
            ("subhead", lc.subhead),
            ("cta", lc.cta),
        ]
        for idx, spec in enumerate(lc.specs):
            fields.append(("specs[%d]" % idx, spec))
        if lc.price:
            fields.append(("price.label", lc.price.label))
            fields.append(("price.offer_terms", lc.price.offer_terms))
        for fname, text in fields:
            if not text:
                continue
            for cat, rlang, sev, pattern, reason in rules:
                if rlang != lang:
                    continue
                for m in pattern.finditer(text):
                    matched = m.group(0).strip()
                    if sev == "block":
                        src = _match_confirmed(matched, lc.confirmed_claims)
                        if src:
                            hits.append(
                                ComplianceHit(cat, lang, fname, sev, matched, reason, "confirmed", src)
                            )
                        else:
                            hits.append(
                                ComplianceHit(cat, lang, fname, sev, matched, reason, "blocked", "")
                            )
                    else:
                        hits.append(
                            ComplianceHit(cat, lang, fname, sev, matched, reason, "check", "")
                        )
    unique: list[ComplianceHit] = []
    seen = set()
    for h in hits:
        key = (h.lang, h.field_name, h.matched.lower(), h.status, h.category)
        if key not in seen:
            seen.add(key)
            unique.append(h)
    return unique


def load_brief(
    brief_path: Path,
    skill_dir: Path,
    langs: list[str],
    sizes: list[dict],
    *,
    palette_override: str | None = None,
    no_grain: bool = False,
    work_dir: Path | None = None,
) -> BriefData:
    if not brief_path.is_file():
        raise BriefError("Brief file not found: %s." % brief_path)
    try:
        raw = json.loads(brief_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as err:
        raise BriefError(
            "Invalid JSON in %s (line %d, column %d): %s." % (brief_path.name, err.lineno, err.colno, err.msg)
        ) from err
    if not isinstance(raw, dict):
        raise BriefError("Brief root must be a JSON object.")

    errors: list[str] = []
    warnings: list[str] = []

    brand_name = str(raw.get("brand_name") or "").strip()
    product_name = str(raw.get("product_name") or "").strip()
    if not brand_name:
        errors.append("Missing required field 'brand_name'.")
    if not product_name:
        errors.append("Missing required field 'product_name'.")

    campaign_slug = _slugify(str(raw.get("campaign_slug") or product_name or brand_name or "mesh-ad"))

    rights = raw.get("rights") if isinstance(raw.get("rights"), dict) else {}
    rights_issues: list[str] = []
    img_rights = str(rights.get("product_image") or "").strip().lower()
    if img_rights not in ("owned", "licensed"):
        msg = "Confirm 'rights.product_image' as 'owned' or 'licensed' before generating ads."
        rights_issues.append(msg)
        errors.append(msg)
    has_portrait = bool(rights.get("has_portrait"))
    portrait_rel = str(rights.get("portrait_release") or "").strip().lower()
    if has_portrait and portrait_rel != "confirmed":
        msg = (
            "Portrait detected ('rights.has_portrait': true) without confirmed model release "
            "('rights.portrait_release': 'confirmed')."
        )
        rights_issues.append(msg)
        errors.append(msg)

    tokens = load_style_tokens(skill_dir)
    palette_name = (palette_override or str(raw.get("palette") or "aurora-violet")).strip().lower()
    palette, accent_note = _resolve_palette(tokens, palette_name, raw.get("brand_accent"))

    asset: ProductAsset | None = None
    try:
        asset = _prepare_product_image(raw.get("product_image"), brief_path.parent, work_dir)
    except BriefError as err:
        errors.append(str(err))

    grain = bool(raw.get("grain", True)) and not no_grain

    sizes_cfg = load_sizes_config(skill_dir)
    short_limits = sizes_cfg.get("short_limits") or {"en": 28, "zh": 12, "ja": 14, "ko": 14}
    cta_limits = sizes_cfg.get("cta_limits") or {"en": 4, "zh": 6, "ja": 8, "ko": 8}
    needs_short = any(s.get("uses_short_hl") for s in sizes)

    raw_copy_map = raw.get("copy")
    if not isinstance(raw_copy_map, dict):
        errors.append("Missing required object 'copy' with language entries (%s)." % ", ".join(langs))
        raw_copy_map = {}

    ledger = sk_numbers.Ledger()
    copies: dict[str, LangCopy] = {}
    for lang in langs:
        cdict = raw_copy_map.get(lang)
        if not isinstance(cdict, dict):
            errors.append("Missing 'copy.%s' section for requested language '%s'." % (lang, lang))
            continue
        headline = str(cdict.get("headline") or "").strip()
        if not headline:
            errors.append("Missing required selling-point headline in 'copy.%s.headline'." % lang)
        raw_short = str(cdict.get("short_headline") or "").strip()
        short_drafted = False
        if raw_short:
            short_hl = raw_short
        elif headline:
            short_hl = _draft_short_headline(headline, lang, int(short_limits.get(lang, 24)))
            short_drafted = needs_short and (short_hl != headline)
            if short_drafted:
                warnings.append(
                    "copy.%s.short_headline was omitted; auto-drafted %r for compact banners (confirm before upload)."
                    % (lang, short_hl)
                )
        else:
            short_hl = ""

        subhead = str(cdict.get("subhead") or "").strip()
        cta = str(cdict.get("cta") or "").strip()
        if cta:
            if lang == "en" and len(cta.split()) > int(cta_limits.get("en", 4)):
                warnings.append("copy.en.cta (%r) is longer than 4 words; shorten for small banners." % cta)
            elif lang in ("zh", "ja", "ko") and len(cta) > int(cta_limits.get(lang, 8)):
                warnings.append(
                    "copy.%s.cta (%r) is longer than %d characters; shorten for small banners."
                    % (lang, cta, int(cta_limits.get(lang, 8)))
                )
        kicker = str(cdict.get("kicker") or "").strip()
        raw_specs = cdict.get("specs") or []
        if not isinstance(raw_specs, list):
            errors.append("copy.%s.specs must be a list of short strings." % lang)
            specs = []
        else:
            specs = [str(s).strip() for s in raw_specs if str(s).strip()][:3]
            if len(raw_specs) > 3:
                warnings.append(
                    "copy.%s.specs has %d items; kept the first 3 for visual clarity." % (lang, len(raw_specs))
                )

        price_info = None
        if cdict.get("price"):
            try:
                price_info = _parse_price(cdict.get("price"), lang, ledger, warnings)
            except BriefError as err:
                errors.append(str(err))

        landing_domain = str(cdict.get("landing_domain") or "").strip()
        confirmed_claims = cdict.get("confirmed_claims") or []
        if not isinstance(confirmed_claims, list):
            confirmed_claims = []

        copies[lang] = LangCopy(
            lang=lang,
            kicker=kicker,
            headline=headline,
            short_headline=short_hl,
            short_headline_drafted=short_drafted,
            subhead=subhead,
            cta=cta,
            specs=specs,
            price=price_info,
            landing_domain=landing_domain,
            confirmed_claims=confirmed_claims,
        )

    rules = _load_compliance_rules(skill_dir)
    compliance_hits = _scan_compliance(copies, rules)
    for hit in compliance_hits:
        if hit.status == "blocked":
            errors.append(
                "Blocked ad wording in copy.%s.%s (%r — %s). Rewrite or add to confirmed_claims with a source."
                % (hit.lang, hit.field_name, hit.matched, hit.reason)
            )

    source_numbers = sk_numbers.values_from(raw)
    return BriefData(
        brief_path=brief_path,
        raw=raw,
        campaign_slug=campaign_slug,
        brand_name=brand_name,
        product_name=product_name,
        palette_name=palette_name,
        palette=palette,
        accent_note=accent_note,
        grain=grain,
        rights=rights,
        rights_issues=rights_issues,
        asset=asset,
        copies=copies,
        compliance_hits=compliance_hits,
        warnings=warnings,
        errors=errors,
        ledger=ledger,
        source_numbers=source_numbers,
    )
