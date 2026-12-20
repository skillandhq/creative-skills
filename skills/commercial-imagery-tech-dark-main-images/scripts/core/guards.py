"""Brief validation and hard guards: ad wording, evidence, price maths, photo and rights confirmations."""

from __future__ import annotations

import re
import unicodedata
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from .tokens import CURRENCIES, SUPPORTED_MARKETS

PHOTO_SLOTS = ("hero", "top", "detail")

# Absolute or superlative wording that listing rules and advertising law do not accept.
ABSOLUTE_TERMS: dict[str, tuple[str, ...]] = {
    "zh": (
        "最佳", "最好", "最强", "最优", "最先进", "最高级", "最低价", "最便宜", "最受欢迎", "最畅销", "最顶级", "最安全",
        "最舒适", "最耐用", "最专业", "最完美", "最流行", "最时尚", "第一品牌", "全网第一", "销量第一", "行业第一",
        "全国第一", "世界第一", "顶级", "顶尖", "极品", "极致", "终极", "至尊", "王牌", "冠军", "首选", "唯一",
        "独一无二", "绝无仅有", "史无前例", "万能", "永久", "永不", "百分之百", "国家级", "世界级", "宇宙级",
        "驰名商标", "特供", "专供", "全网最低", "史上最低", "绝对", "零风险", "无敌", "秒杀全网", "遥遥领先",
    ),
    "en": (
        "best", "no.1", "no. 1", "#1", "number one", "world's first", "cheapest", "lowest price", "unbeatable",
        "perfect", "miracle", "unrivaled", "unrivalled", "guaranteed", "100% safe", "risk-free", "best-selling",
        "top-rated",
    ),
    "ja": ("最高", "日本一", "世界一", "業界初", "最安", "絶対", "完璧", "永久", "最強", "究極", "業界no.1", "第一位"),
    "ko": ("최고", "최상", "최초", "최저가", "1위", "유일", "완벽", "절대", "최강", "100% 안전"),
}
LATIN_TERM = re.compile(r"^[a-z0-9 .'#%-]+$")

# Comparative or efficacy wording that is acceptable only with a named source.
EVIDENCE_PATTERNS: tuple[tuple[str, str], ...] = (
    ("comparison", r"(?:提升|提高|降低|减少|缩短|延长|节省|高出|快了?)\s*\d+(?:\.\d+)?\s*(?:%|％|倍)"),
    ("comparison", r"比[^，。,.;；]{1,14}(?:更|快|强|高|低|轻|薄|安静)"),
    ("comparison", r"领先|碾压|吊打|同级(?:别)?(?:更|罕见)|行业平均"),
    ("efficacy", r"抗菌|杀菌|除菌|抑菌|防蓝光|缓解疲劳|预防|治疗|治愈"),
    ("comparison", r"\b\d+(?:\.\d+)?\s*(?:%|x|×)\s*(?:faster|more|better|longer|lighter|quieter|less)\b"),
    ("comparison", r"\b(?:faster|better|stronger|quieter|lighter|longer)\s+than\b|\boutperforms?\b|\bvs\.?\s+competitors?\b"),
    ("efficacy", r"\bantibacterial\b|\bantimicrobial\b|\bkills?\s+\d+|\bblue[- ]light\s+(?:filter|blocking)\b|\brelieves?\b"),
    ("comparison", r"従来比|他社比|当社比|\d+(?:\.\d+)?\s*(?:%|％|倍)\s*(?:向上|削減|アップ|短縮)"),
    ("efficacy", r"抗菌|除菌|殺菌"),
    ("comparison", r"대비|\d+(?:\.\d+)?\s*(?:%|배)\s*(?:향상|절감|개선|단축)"),
    ("efficacy", r"항균|살균|제균"),
)

AUTOMATION_RE = re.compile(
    r"自动(?:上架|发布|上传|铺货)|批量(?:上架|发布|铺货)|一键(?:上架|铺货)|auto[- ]?(?:publish|upload|list)|"
    r"bulk[- ]?(?:publish|upload|list)|自動(?:出品|投稿)|一括出品|자동\s*(?:등록|게시)|대량\s*등록",
    re.IGNORECASE,
)
UNSAFE_RE = re.compile(
    r"<\s*/?\s*[a-z!]|javascript\s*:|\bon[a-z]+\s*=|data\s*:\s*(?:image|video|audio)/|\burl\s*\(|@import\b|"
    r"\b(?:src|href|srcset|action|formaction|poster|ping|xmlns)\s*=|image-set\s*\(|[\u200b-\u200f\u2028-\u202e\u2060\ufeff]",
    re.IGNORECASE,
)
KNOWN_MARKS = (
    "Cherry", "Gateron", "Kailh", "Apple", "iPhone", "iPad", "Mac", "macOS", "Windows", "Android", "Bluetooth",
    "USB-C", "Type-C", "Qi", "Dolby", "HDMI", "Wi-Fi", "Intel", "AMD", "NVIDIA", "Sony", "Samsung", "Xiaomi", "Huawei",
)
NUMBER_UNIT_RE = re.compile(r"\d[\d,]*(?:\.\d+)?\s*(?:[A-Za-z%\u00b0\u03a9\u00b5]{1,5}|[\u4e00-\u9fff]{1,2})?")
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def units(text: str) -> float:
    """Width in em of `text` set in the mono + CJK stack: wide glyphs 1.0, everything else 0.6."""
    total = 0.0
    for ch in text:
        if unicodedata.combining(ch):
            continue
        total += 1.0 if unicodedata.east_asian_width(ch) in ("W", "F") else 0.6
    return round(total, 2)


class Checker:
    def __init__(self, lang: str, compliance_mode: str):
        self.lang = lang
        self.strict = compliance_mode != "warn"
        self.errors: list[dict[str, str]] = []
        self.warnings: list[dict[str, str]] = []
        self.guards: list[dict[str, str]] = []

    def err(self, code: str, field: str, message: str) -> None:
        self.errors.append({"code": code, "field": field, "message": message})

    def warn(self, code: str, field: str, message: str) -> None:
        self.warnings.append({"code": code, "field": field, "message": message})

    def guard(self, gid: str, status: str, detail: str) -> None:
        self.guards.append({"id": gid, "status": status, "detail": detail})

    def text(self, raw: Any, field: str, limit: float, *, required: bool = False, default: str = "") -> str:
        if raw is None or raw == "":
            if required:
                self.err("MISSING_FIELD", field, "This field is required.")
            return default
        if isinstance(raw, bool) or not isinstance(raw, (str, int, float)):
            self.err("INVALID_TYPE", field, "Use a short text value.")
            return default
        value = " ".join(unicodedata.normalize("NFC", str(raw)).split())
        if not value:
            if required:
                self.err("MISSING_FIELD", field, "This field is required.")
            return default
        width = units(value)
        if width > limit:
            self.err("TEXT_TOO_LONG", field,
                     "Shorten to %s width units (CJK character = 1, Latin letter or digit = 0.6); now %s." % (limit, width))
        return value


def walk(node: Any, root: str = ""):
    if isinstance(node, dict):
        for key, value in node.items():
            yield from walk(value, "%s.%s" % (root, key) if root else str(key))
    elif isinstance(node, list):
        for n, value in enumerate(node):
            yield from walk(value, "%s[%d]" % (root, n))
    else:
        yield root, node


def _decimal(raw: Any, field: str, chk: Checker) -> Decimal | None:
    if isinstance(raw, bool) or raw is None:
        chk.err("PRICE_INVALID", field, "Give the amount as a number or numeric string.")
        return None
    text = str(raw).strip().replace(",", "")
    try:
        value = Decimal(text)
    except (InvalidOperation, ValueError):
        chk.err("PRICE_INVALID", field, "Give the amount as a number or numeric string.")
        return None
    if not value.is_finite() or value < 0 or value > Decimal("99999999"):
        chk.err("PRICE_INVALID", field, "The amount must be between 0 and 99,999,999.")
        return None
    return value


def money(value: Decimal, currency: str) -> str:
    places = CURRENCIES[currency][1]
    quant = value.quantize(Decimal(1).scaleb(-places)) if places else value.quantize(Decimal(1))
    if places and quant == quant.to_integral_value():
        quant = quant.quantize(Decimal(1))
    whole, _, frac = format(quant, "f").partition(".")
    grouped = "{:,}".format(int(whole))
    return grouped + ("." + frac if frac else "")


def _scan_wording(strings: list[tuple[str, str]], evidence: list[dict[str, str]], chk: Checker) -> list[dict[str, str]]:
    """Check every brief string for absolute terms and for comparative or efficacy claims without a source."""
    hits = 0
    used_sources: list[dict[str, str]] = []
    for path, raw in strings:
        if path.startswith(("evidence", "offer.list_price_basis", "rights", "third_party_marks")):
            continue
        text = unicodedata.normalize("NFKC", raw)
        low = text.lower()
        has_kana = re.search(r"[\u3040-\u30ff]", text) is not None
        for lang, terms in ABSOLUTE_TERMS.items():
            if lang == "ja" and not (chk.lang == "ja" or has_kana):
                continue
            for term in terms:
                found = False
                if LATIN_TERM.match(term):
                    found = re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", low) is not None
                elif term in ("\u6700\u9ad8", "\ucd5c\uace0"):
                    # "maximum 1000 Hz" style limits are facts, not superlatives
                    found = re.search(re.escape(term) + r"(?!\s*\d)", low) is not None
                else:
                    found = term in low
                if found:
                    hits += 1
                    message = "Absolute wording \u201c%s\u201d is not allowed in listing images; state a measurable fact instead." % term
                    if chk.strict:
                        chk.err("AD_LAW_ABSOLUTE_TERM", path, message)
                    else:
                        chk.warn("AD_LAW_ABSOLUTE_TERM", path, message)
        for kind, pattern in EVIDENCE_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if not match:
                continue
            backing = next((e for e in evidence if e["claim"] and e["claim"] in text), None)
            if backing:
                if backing not in used_sources:
                    used_sources.append(backing)
                continue
            hits += 1
            message = ("%s wording \u201c%s\u201d needs a named source: add an evidence item whose claim quotes this text "
                       "and whose source names the test report or record." % (kind.capitalize(), match.group(0)))
            if chk.strict:
                chk.err("CLAIM_NEEDS_EVIDENCE", path, message)
            else:
                chk.warn("CLAIM_NEEDS_EVIDENCE", path, message)
            break
    chk.guard("ad-wording", "PASS" if not hits else ("BLOCKED" if chk.strict else "WARN"),
              "%d string(s) scanned in zh/en/ja/ko lexicons; %d finding(s); %d sourced claim(s)."
              % (len(strings), hits, len(used_sources)))
    return used_sources


def _offer(raw: Any, chk: Checker) -> dict[str, Any] | None:
    if raw is None:
        chk.guard("price-maths", "SKIPPED", "No offer in the brief; no price is printed.")
        return None
    if not isinstance(raw, dict):
        chk.err("INVALID_TYPE", "offer", "Offer must be an object.")
        return None
    currency = str(raw.get("currency") or "").strip().upper()
    if currency not in CURRENCIES:
        chk.err("CURRENCY_UNSUPPORTED", "offer.currency", "Use one of %s." % ", ".join(sorted(CURRENCIES)))
        return None
    final = _decimal(raw.get("final_price"), "offer.final_price", chk)
    has_list = raw.get("list_price") not in (None, "")
    list_price = _decimal(raw.get("list_price"), "offer.list_price", chk) if has_list else None
    coupon = _decimal(raw.get("coupon"), "offer.coupon", chk) if raw.get("coupon") not in (None, "") else None
    extra_raw = raw.get("discounts") if isinstance(raw.get("discounts"), list) else []
    extras: list[tuple[str, Decimal]] = []
    for n, item in enumerate(extra_raw[:3]):
        if not isinstance(item, dict):
            chk.err("INVALID_TYPE", "offer.discounts[%d]" % n, "Each discount needs a label and an amount.")
            continue
        amount = _decimal(item.get("amount"), "offer.discounts[%d].amount" % n, chk)
        name = chk.text(item.get("label"), "offer.discounts[%d].label" % n, 8, required=True)
        if amount is not None:
            extras.append((name, amount))
    if final is None or (has_list and list_price is None):
        return None
    symbol = CURRENCIES[currency][0]
    formula = ""
    if list_price is not None:
        basis = chk.text(raw.get("list_price_basis"), "offer.list_price_basis", 60)
        if len(basis) < 6:
            chk.err("STRIKE_PRICE_BASIS", "offer.list_price_basis",
                    "A struck-through price needs its basis: where and when this price was actually charged.")
        deductions = (coupon or Decimal(0)) + sum((a for _, a in extras), Decimal(0))
        expected = list_price - deductions
        if final >= list_price:
            chk.err("PRICE_ORDER", "offer.final_price", "The final price must be lower than the list price it replaces.")
        if expected != final:
            chk.err("PRICE_MATH_MISMATCH", "offer.final_price",
                    "List %s minus deductions %s is %s, but the brief states %s."
                    % (money(list_price, currency), money(deductions, currency), money(expected, currency),
                       money(final, currency)))
        parts = [symbol + money(list_price, currency)]
        if coupon:
            parts.append(symbol + money(coupon, currency))
        parts += [symbol + money(a, currency) for _, a in extras]
        formula = " \u2212 ".join(parts) + " = " + symbol + money(final, currency)
    elif coupon or extras:
        chk.err("PRICE_MATH_MISMATCH", "offer.list_price", "Coupons and discounts need the list price they are deducted from.")
    valid_from = str(raw.get("valid_from") or "").strip()
    valid_to = str(raw.get("valid_to") or "").strip()
    valid = ""
    if valid_from or valid_to:
        try:
            if not (ISO_DATE.match(valid_from) and ISO_DATE.match(valid_to)):
                raise ValueError("format")
            start, end = date.fromisoformat(valid_from), date.fromisoformat(valid_to)
            if end < start:
                chk.err("OFFER_DATE_ORDER", "offer.valid_to", "The offer ends before it starts.")
            valid = "%s \u2013 %s" % (valid_from.replace("-", "."), valid_to.replace("-", "."))
        except ValueError:
            chk.err("OFFER_DATE_INVALID", "offer.valid_from", "Give both dates as real calendar dates in YYYY-MM-DD.")
    elif list_price is not None and (coupon or extras):
        chk.err("OFFER_DATE_INVALID", "offer.valid_from", "A coupon price needs its validity window (valid_from and valid_to).")
    chk.guard("price-maths", "PASS" if not any(e["field"].startswith("offer") for e in chk.errors) else "BLOCKED",
              formula or (symbol + money(final, currency) + " (single price, no strike-through)"))
    return {
        "currency": currency, "symbol": symbol,
        "final": money(final, currency),
        "list": money(list_price, currency) if list_price is not None else "",
        "coupon": money(coupon, currency) if coupon else "",
        "extras": [{"label": n, "amount": money(a, currency)} for n, a in extras],
        "formula": formula, "valid": valid,
        "basis": str(raw.get("list_price_basis") or "").strip() if list_price is not None else "",
    }


def _photos(payload_assets: Any, brief: dict[str, Any], market: str, chk: Checker) -> dict[str, dict[str, Any]]:
    slots_in = payload_assets.get("slots") if isinstance(payload_assets, dict) and isinstance(payload_assets.get("slots"), dict) else {}
    declared = brief.get("photos") if isinstance(brief.get("photos"), dict) else {}
    out: dict[str, dict[str, Any]] = {}
    for slot in PHOTO_SLOTS:
        info = slots_in.get(slot) if isinstance(slots_in.get(slot), dict) else {}
        meta = declared.get(slot) if isinstance(declared.get(slot), dict) else {}
        present = info.get("present") is True
        w = info.get("width") if type(info.get("width")) is int else 0
        h = info.get("height") if type(info.get("height")) is int else 0
        if present and not (16 <= w <= 20000 and 16 <= h <= 20000):
            chk.err("PHOTO_SIZE_UNKNOWN", "photos.%s" % slot, "The photo could not be measured; use a PNG, JPEG or WebP file.")
            present = False
        for flag in ("real_photo", "matches_listing", "ai_generated", "white_background"):
            if flag in meta and type(meta[flag]) is not bool:
                chk.err("BOOLEAN_REQUIRED", "photos.%s.%s" % (slot, flag), "Use an explicit true or false value.")
        out[slot] = {"present": present, "w": w, "h": h, "ai": meta.get("ai_generated") is True,
                     "real": meta.get("real_photo") is True, "matches": meta.get("matches_listing") is True,
                     "white": meta.get("white_background") is True}
    hero = out["hero"]
    if not hero["present"]:
        chk.err("HERO_PHOTO_REQUIRED", "photos.hero", "Image 1 is built on your own product photo; add photos.hero.file.")
    else:
        if hero["ai"]:
            chk.err("HERO_AI_IMAGE", "photos.hero.ai_generated",
                    "Image 1 must show the real product; an AI-generated picture cannot be used as the hero photo.")
        if not hero["real"] or not hero["matches"]:
            chk.err("HERO_REAL_PHOTO_UNCONFIRMED", "photos.hero",
                    "Confirm photos.hero.real_photo = true and matches_listing = true: the picture is a real shot of the item sold.")
        if min(hero["w"], hero["h"]) < 800:
            chk.err("HERO_PHOTO_TOO_SMALL", "photos.hero", "The hero photo needs at least 800 px on its shorter side; it is %d x %d."
                    % (hero["w"], hero["h"]))
        if market in ("amazon", "coupang") and not hero["white"]:
            chk.err("WHITE_BACKGROUND_REQUIRED", "photos.hero.white_background",
                    "This marketplace expects a pure white hero image; supply a white-background cut-out and set white_background = true.")
    for slot in ("top", "detail"):
        item = out[slot]
        if item["present"] and not item["ai"] and not item["matches"]:
            chk.err("PHOTO_MATCH_UNCONFIRMED", "photos.%s.matches_listing" % slot,
                    "Confirm that this picture shows the item sold, or mark it ai_generated = true to label it as an illustration.")
        if item["present"] and item["ai"]:
            chk.warn("AI_IMAGE_LABELLED", "photos.%s" % slot, "This picture is labelled as AI-generated on every image that uses it.")
    rights = brief.get("rights") if isinstance(brief.get("rights"), dict) else {}
    for flag in ("photos_cleared", "trademarks_cleared"):
        if rights.get(flag) is not True:
            chk.err("RIGHTS_UNCONFIRMED", "rights.%s" % flag,
                    "Set rights.%s = true once you hold the rights to every photo, logo and mark shown." % flag)
    chk.guard("photo-and-rights", "PASS" if not any(e["field"].startswith(("photos", "rights")) for e in chk.errors) else "BLOCKED",
              "Hero is a confirmed real photo of the item; rights to photos and marks are confirmed by the seller.")
    return out


def validate(payload: dict[str, Any], lang: str, market: str, compliance_mode: str) -> dict[str, Any]:
    chk = Checker(lang, compliance_mode)
    brief = payload.get("brief") if isinstance(payload.get("brief"), dict) else {}
    if market not in SUPPORTED_MARKETS:
        market = "cn"

    strings = [(p, v) for p, v in walk(brief) if isinstance(v, str) and v.strip()]
    for path, value in strings:
        if UNSAFE_RE.search(value):
            chk.err("UNSAFE_TEXT", path, "Remove markup, links, script-like text or invisible characters from this field.")
        if AUTOMATION_RE.search(value):
            chk.err("MANUAL_UPLOAD_ONLY", path, "This Skill prepares files only; uploading to a store stays a manual step.")
    if brief.get("auto_publish") or payload.get("auto_publish"):
        chk.err("MANUAL_UPLOAD_ONLY", "auto_publish", "This Skill prepares files only; uploading to a store stays a manual step.")

    for flag in ("demo_data",):
        if flag in brief and type(brief[flag]) is not bool:
            chk.err("BOOLEAN_REQUIRED", flag, "Use an explicit true or false value.")

    brand_in = brief.get("brand") if isinstance(brief.get("brand"), dict) else {}
    product_in = brief.get("product") if isinstance(brief.get("product"), dict) else {}
    brand = {
        "name": chk.text(brand_in.get("name"), "brand.name", 14, required=True),
        "mark": chk.text(brand_in.get("mark"), "brand.mark", 9.6) or "",
    }
    product = {
        "name": chk.text(product_in.get("name"), "product.name", 24, required=True),
        "model": chk.text(product_in.get("model"), "product.model", 14),
        "category": chk.text(product_in.get("category"), "product.category", 18),
        "tagline": chk.text(product_in.get("tagline"), "product.tagline", 30),
    }
    badges_in = product_in.get("badges") if isinstance(product_in.get("badges"), list) else []
    if len(badges_in) > 3:
        chk.err("TOO_MANY_ITEMS", "product.badges", "Use at most 3 short badges on the hero image.")
    badges = [chk.text(b, "product.badges[%d]" % n, 7, required=True) for n, b in enumerate(badges_in[:3])]

    # evidence list
    evidence: list[dict[str, str]] = []
    for n, item in enumerate(brief.get("evidence") if isinstance(brief.get("evidence"), list) else []):
        if not isinstance(item, dict):
            chk.err("INVALID_TYPE", "evidence[%d]" % n, "Each evidence item needs a claim and a source.")
            continue
        claim = chk.text(item.get("claim"), "evidence[%d].claim" % n, 60, required=True)
        source = chk.text(item.get("source"), "evidence[%d].source" % n, 46, required=True)
        if claim and len(source) < 6:
            chk.err("EVIDENCE_SOURCE_VAGUE", "evidence[%d].source" % n, "Name the report, test record or document and its date.")
        evidence.append({"claim": claim, "source": source})
    used_sources = _scan_wording(strings, evidence, chk)

    photos = _photos(payload.get("assets"), brief, market, chk)

    # callouts
    callouts: list[dict[str, Any]] = []
    callouts_in = brief.get("callouts") if isinstance(brief.get("callouts"), list) else []
    if not 2 <= len(callouts_in) <= 6:
        chk.err("CALLOUT_COUNT", "callouts", "Give 2 to 6 callouts for the annotated image; now %d." % len(callouts_in))
    for n, item in enumerate(callouts_in[:6]):
        if not isinstance(item, dict):
            chk.err("INVALID_TYPE", "callouts[%d]" % n, "Each callout needs label, value and anchor.")
            continue
        anchor = item.get("anchor")
        ok = (isinstance(anchor, list) and len(anchor) == 2
              and all(type(a) in (int, float) and 0 <= a <= 1 for a in anchor))
        if not ok:
            chk.err("ANCHOR_INVALID", "callouts[%d].anchor" % n,
                    "Anchor is [x, y] between 0 and 1, measured on the annotated photo from its top-left corner.")
            anchor = [0.5, 0.5]
        callouts.append({
            "label": chk.text(item.get("label"), "callouts[%d].label" % n, 16, required=True),
            "value": chk.text(item.get("value"), "callouts[%d].value" % n, 9),
            "ax": float(anchor[0]), "ay": float(anchor[1]),
        })

    feature_in = brief.get("feature") if isinstance(brief.get("feature"), dict) else {}
    if not feature_in:
        chk.err("MISSING_FIELD", "feature", "Describe the one key feature for image 3.")
    metrics: list[dict[str, str]] = []
    metrics_in = feature_in.get("metrics") if isinstance(feature_in.get("metrics"), list) else []
    if len(metrics_in) > 3:
        chk.err("TOO_MANY_ITEMS", "feature.metrics", "Use at most 3 supporting metrics.")
    for n, item in enumerate(metrics_in[:3]):
        if not isinstance(item, dict):
            chk.err("INVALID_TYPE", "feature.metrics[%d]" % n, "Each metric needs value, unit and label.")
            continue
        metrics.append({
            "value": chk.text(item.get("value"), "feature.metrics[%d].value" % n, 3.6, required=True),
            "unit": chk.text(item.get("unit"), "feature.metrics[%d].unit" % n, 3),
            "label": chk.text(item.get("label"), "feature.metrics[%d].label" % n, 11, required=True),
        })
    feature = {
        "figure": chk.text(feature_in.get("figure"), "feature.figure", 3.6, required=bool(feature_in)),
        "unit": chk.text(feature_in.get("unit"), "feature.unit", 4),
        "headline": chk.text(feature_in.get("headline"), "feature.headline", 26, required=bool(feature_in)),
        "lead": chk.text(feature_in.get("lead"), "feature.lead", 48),
        "metrics": metrics,
    }

    specs: list[dict[str, str]] = []
    specs_in = brief.get("specs") if isinstance(brief.get("specs"), list) else []
    if not 3 <= len(specs_in) <= 10:
        chk.err("SPEC_COUNT", "specs", "Give 3 to 10 specification rows; now %d." % len(specs_in))
    for n, item in enumerate(specs_in[:10]):
        if not isinstance(item, dict):
            chk.err("INVALID_TYPE", "specs[%d]" % n, "Each row needs k (name) and v (value).")
            continue
        specs.append({"k": chk.text(item.get("k"), "specs[%d].k" % n, 8, required=True),
                      "v": chk.text(item.get("v"), "specs[%d].v" % n, 28, required=True)})
    wide_values = [s for s in specs if units(s["v"]) > 10.5]
    if wide_values and len(specs) > 6:
        chk.err("SPEC_VALUE_TOO_LONG", "specs",
                "With more than 6 rows every value must fit 10.5 width units; shorten \u201c%s\u201d or use 6 rows or fewer."
                % wide_values[0]["v"])

    dims_in = brief.get("dimensions") if isinstance(brief.get("dimensions"), dict) else {}
    dims: dict[str, Any] = {"present": bool(dims_in)}
    if dims_in:
        for key in ("width", "depth", "height"):
            raw = dims_in.get(key)
            value = chk.text(raw, "dimensions.%s" % key, 4.2, required=key != "height")
            if value and not re.fullmatch(r"\d{1,5}(?:\.\d{1,2})?", value):
                chk.err("DIMENSION_INVALID", "dimensions.%s" % key, "Give a plain number such as 355 or 35.5.")
            dims[key] = value
        dims["unit"] = chk.text(dims_in.get("unit"), "dimensions.unit", 2.4, default="mm") or "mm"
        dims["weight"] = chk.text(dims_in.get("weight"), "dimensions.weight", 6)
        bounds = dims_in.get("bounds", [0.05, 0.1, 0.95, 0.9])
        ok = (isinstance(bounds, list) and len(bounds) == 4 and all(type(b) in (int, float) and 0 <= b <= 1 for b in bounds)
              and bounds[2] - bounds[0] >= 0.2 and bounds[3] - bounds[1] >= 0.2)
        if not ok:
            chk.err("BOUNDS_INVALID", "dimensions.bounds",
                    "Bounds are [left, top, right, bottom] of the product inside the top photo, each between 0 and 1.")
            bounds = [0.05, 0.1, 0.95, 0.9]
        dims["bounds"] = [float(b) for b in bounds]

    package: list[dict[str, str]] = []
    package_in = brief.get("package") if isinstance(brief.get("package"), list) else []
    if not 2 <= len(package_in) <= 8:
        chk.err("PACKAGE_COUNT", "package", "List 2 to 8 items in the box; now %d." % len(package_in))
    for n, item in enumerate(package_in[:8]):
        if isinstance(item, str):
            item = {"name": item}
        if not isinstance(item, dict):
            chk.err("INVALID_TYPE", "package[%d]" % n, "Each item needs a name and may have a qty.")
            continue
        package.append({"name": chk.text(item.get("name"), "package[%d].name" % n, 12, required=True),
                        "qty": chk.text(item.get("qty"), "package[%d].qty" % n, 2.4, default="1") or "1"})

    service: list[dict[str, str]] = []
    service_in = brief.get("service") if isinstance(brief.get("service"), list) else []
    if len(service_in) > 3:
        chk.err("TOO_MANY_ITEMS", "service", "Use at most 3 service promises.")
    for n, item in enumerate(service_in[:3]):
        if not isinstance(item, dict):
            chk.err("INVALID_TYPE", "service[%d]" % n, "Each promise needs a title and may have a note.")
            continue
        kind = str(item.get("kind") or "check").strip().lower()
        service.append({"title": chk.text(item.get("title"), "service[%d].title" % n, 9, required=True),
                        "note": chk.text(item.get("note"), "service[%d].note" % n, 14),
                        "kind": kind if kind in ("warranty", "return", "shipping", "support", "check") else "check"})

    titles_in = brief.get("titles") if isinstance(brief.get("titles"), dict) else {}
    titles = {key: chk.text(titles_in.get(key), "titles.%s" % key, 26) for key in ("structure", "specs", "package")}

    offer = _offer(brief.get("offer"), chk)

    # numbers shown on the images that the spec table does not back
    spec_text = " ".join(s["k"] + " " + s["v"] for s in specs)
    spec_text += " " + " ".join(str(dims.get(k) or "") for k in ("width", "depth", "height", "weight"))
    spec_numbers = set(re.findall(r"\d+(?:\.\d+)?", spec_text.replace(",", "")))
    shown: list[tuple[str, str]] = [("feature.figure", feature["figure"])]
    shown += [("feature.metrics[%d].value" % n, m["value"]) for n, m in enumerate(metrics)]
    shown += [("callouts[%d].value" % n, c["value"]) for n, c in enumerate(callouts)]
    trace: list[dict[str, Any]] = []
    for path, text in shown:
        for token in re.findall(r"\d+(?:\.\d+)?", text.replace(",", "")):
            backed = token in spec_numbers
            trace.append({"field": path, "number": token, "in_spec_table": backed})
            if not backed:
                chk.warn("NUMBER_NOT_IN_SPECS", path,
                         "The number %s is printed on an image but is not in the specification table; check it against your records."
                         % token)
    chk.guard("numbers-verbatim", "PASS" if all(t["in_spec_table"] for t in trace) else "WARN",
              "%d printed number(s); %d backed by the specification table. All text is printed exactly as given."
              % (len(trace), sum(1 for t in trace if t["in_spec_table"])))

    marks_in = brief.get("third_party_marks") if isinstance(brief.get("third_party_marks"), list) else []
    declared_marks = [str(m).strip().lower() for m in marks_in if isinstance(m, str)]
    joined = " ".join(v for p, v in strings if not p.startswith("third_party_marks"))
    for mark in KNOWN_MARKS:
        if re.search(r"(?<![A-Za-z0-9])" + re.escape(mark) + r"(?![A-Za-z0-9])", joined) and mark.lower() not in declared_marks:
            chk.warn("THIRD_PARTY_MARK", "third_party_marks",
                     "\u201c%s\u201d may be someone else's mark; list it in third_party_marks and use it only to describe compatibility."
                     % mark)

    notes_in = brief.get("notes") if isinstance(brief.get("notes"), list) else []
    notes = [chk.text(n, "notes[%d]" % i, 46, required=True) for i, n in enumerate(notes_in[:3])]

    data = {
        "demo": brief.get("demo_data") is True,
        "brand": brand, "product": product, "badges": badges, "callouts": callouts, "feature": feature,
        "specs": specs, "dims": dims, "package": package, "service": service, "titles": titles, "offer": offer,
        "photos": photos, "sources": used_sources, "notes": notes, "market": market,
    }
    return {
        "ok": not chk.errors, "errors": chk.errors, "warnings": chk.warnings, "data": data,
        "audit": {"guards": chk.guards, "number_trace": trace, "compliance_mode": "strict" if chk.strict else "warn",
                  "strings_scanned": len(strings)},
    }
