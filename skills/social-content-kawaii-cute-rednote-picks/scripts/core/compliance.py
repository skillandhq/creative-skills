"""Exact Decimal pricing math, Advertising Law compliance gate, AI disclosure & 4-lang length guard (pure Python)."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import re
from typing import Any

MAX_SLIDES = 18
MIN_SLIDES = 1
MAX_REDNOTE_TITLE_UNITS = 20

# Currency symbol normalization
CURRENCY_PATTERNS: tuple[tuple[str, str], ...] = (
    ("¥", "CNY"),
    ("￥", "CNY"),
    ("RMB", "CNY"),
    ("CNY", "CNY"),
    ("$", "USD"),
    ("USD", "USD"),
    ("€", "EUR"),
    ("£", "GBP"),
    ("₩", "KRW"),
    ("KRW", "KRW"),
    ("JPY", "JPY"),
)

CURRENCY_SYMBOL: dict[str, str] = {
    "CNY": "¥",
    "JPY": "¥",
    "USD": "$",
    "EUR": "€",
    "GBP": "£",
    "KRW": "₩",
}

ZERO_DECIMAL_CURRENCIES = frozenset({"JPY", "KRW"})

# Six-category Advertising Law & platform compliance rules
AD_LAW_RULES: tuple[tuple[str, str, re.Pattern[str], str], ...] = (
    (
        "absolute_superlative",
        "绝对化用语",
        re.compile(
            r"全网第一|全网最低|全网最|世界第一|全国第一|行业第一|销量第一|排名第一|"
            r"国家级|最高级|最佳|最优|顶级|极品|极致|独一无二|史无前例|绝无仅有|"
            r"平替天花板|天花板级别|天花板|封神|吊打全网|无敌|"
            r"(?:^|[^0-9])第一(?:名|款|好|强|选择)?(?![次步天批张页弹季集])|"
            r"\b(?:#1\s+guaranteed|best\s+in\s+the\s+world|world'?s\s+best|number\s+one\s+ever|unbeatable)\b",
            re.IGNORECASE,
        ),
        "改用具体体验描述（如『我最近桌面高频在用』『百元内很省心的一款』），避免绝对化排名或最高级表述。",
    ),
    (
        "efficacy_claim",
        "未核实功效/医疗承诺",
        re.compile(
            r"100%\s*有效|百分百有效|根治|包治|药效|疗效|治疗|立竿见影|秒杀一切|"
            r"永久祛除|永不复发|三天见效|一夜回春|防癌|抗癌|"
            r"\b(?:100%\s*effective|cures?\s+|heals?\s+instantly|guaranteed\s+results?)\b",
            re.IGNORECASE,
        ),
        "改为客观主观感受或物理特性（如『柔和补湿减少干燥感』『午休遮光更舒服』），不做医疗或 100% 功效承诺。",
    ),
    (
        "price_bait",
        "诱导性价格夸大",
        re.compile(
            r"全网最低价|全网底价|亏本清仓|血亏|史低价|错过再无|明天涨价|"
            r"\b(?:lowest\s+price\s+anywhere|once\s+in\s+a\s+lifetime\s+price)\b",
            re.IGNORECASE,
        ),
        "注明个人购入时的参考价与记录日期（如『参考价 ¥69，以实际购买页为准』）。",
    ),
    (
        "engagement_bait",
        "诱导互动/违规导流",
        re.compile(
            r"不赞不是|强制点赞|必须收藏|私信领钱|刷单|互粉互赞|加微领取|"
            r"\b(?:like\s+or\s+else|follow\s+for\s+follow\s+bot)\b",
            re.IGNORECASE,
        ),
        "改为自然温和的互动提醒（如『先收藏防迷路，欢迎分享你的自用款』）。",
    ),
)

DISCLOSURE_VALUES = frozenset({"none", "gifted", "sponsored", "affiliate", "mixed"})


def cjk_title_units(text: str) -> float:
    """Measure RedNote title length (1.0 per CJK/fullwidth char, 0.5 per ASCII char)."""
    units = 0.0
    for ch in text.strip():
        code = ord(ch)
        if code <= 0x007F:
            units += 0.5
        else:
            units += 1.0
    return round(units, 1)


def parse_price(raw: Any, default_currency: str = "CNY") -> tuple[Decimal | None, str]:
    """Parse numeric or currency-prefixed price strictly with Decimal (no float drift)."""
    if isinstance(raw, bool) or raw is None:
        return None, default_currency
    if isinstance(raw, (int, float)):
        try:
            d = Decimal(str(raw))
            if not d.is_finite() or d < 0:
                return None, default_currency
            return d, default_currency
        except InvalidOperation:
            return None, default_currency

    text = str(raw).strip()
    if not text:
        return None, default_currency
    currency = default_currency
    for token, code in CURRENCY_PATTERNS:
        if token in text:
            currency = code
            text = text.replace(token, "")
            break
    cleaned = re.sub(r"[,\s元块円원]", "", text)
    if not cleaned:
        return None, currency
    try:
        d = Decimal(cleaned)
        if not d.is_finite() or d < 0:
            return None, currency
        return d, currency
    except InvalidOperation:
        return None, currency


def format_price(amount: Decimal, currency: str = "CNY") -> str:
    sym = CURRENCY_SYMBOL.get(currency, "¥")
    if currency in ZERO_DECIMAL_CURRENCIES:
        q = amount.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        return f"{sym}{int(q):,}"
    if amount == amount.to_integral_value():
        return f"{sym}{int(amount):,}"
    q = amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    s = f"{q:,.2f}".rstrip("0").rstrip(".")
    return f"{sym}{s}"


def scan_ad_law(fields: list[tuple[str, str]]) -> list[dict[str, str]]:
    """Scan all text fields for prohibited advertising-law superlatives & claims."""
    findings: list[dict[str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    for field_name, text in fields:
        if not text:
            continue
        for cat_code, cat_label, pattern, advice in AD_LAW_RULES:
            for match in pattern.finditer(text):
                term = match.group(0).strip()
                key = (field_name, cat_code, term.lower())
                if key in seen:
                    continue
                seen.add(key)
                findings.append({
                    "category": cat_code,
                    "category_label": cat_label,
                    "field": field_name,
                    "term": term,
                    "advice": advice,
                })
    return findings


def normalize_and_audit(
    payload: dict[str, Any],
) -> tuple[dict[str, Any] | None, list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    """Validate brief, compute exact Decimal pricing, run ad-law + AI + overflow guards."""
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    brief = payload.get("brief")
    if not isinstance(brief, dict):
        errors.append({"code": "INVALID_BRIEF", "field": "brief", "message": "Brief must be a JSON object."})
        return None, errors, warnings, {}

    lang = str(payload.get("lang") or brief.get("lang") or "zh").strip().lower()
    if lang not in ("zh", "en", "ja", "ko"):
        lang = "zh"

    ad_mode = str(payload.get("ad_mode") or (brief.get("options") or {}).get("ad_mode") or "strict").strip().lower()
    if ad_mode not in ("strict", "warn"):
        ad_mode = "strict"

    options = brief.get("options") if isinstance(brief.get("options"), dict) else {}
    max_slides_raw = payload.get("max_slides")
    if max_slides_raw is None:
        max_slides_raw = options.get("max_slides")
    max_slides = MAX_SLIDES
    if max_slides_raw is not None:
        try:
            max_slides = int(max_slides_raw)
        except (TypeError, ValueError):
            errors.append({
                "code": "INVALID_SLIDE_COUNT",
                "field": "max_slides",
                "message": f"max_slides must be an integer between {MIN_SLIDES} and {MAX_SLIDES}.",
            })
        else:
            if max_slides < MIN_SLIDES or max_slides > MAX_SLIDES:
                errors.append({
                    "code": "INVALID_SLIDE_COUNT",
                    "field": "max_slides",
                    "message": f"RedNote supports {MIN_SLIDES}-{MAX_SLIDES} slides; got max_slides={max_slides}.",
                })

    raw_items = brief.get("items")
    if not isinstance(raw_items, list) or not raw_items:
        errors.append({
            "code": "MISSING_ITEMS",
            "field": "brief.items",
            "message": "Provide at least 1 product item with name, price, and reason.",
        })
        return None, errors, warnings, {}

    include_summary = options.get("include_summary")
    if include_summary is None:
        include_summary = 2 <= len(raw_items) < 8
    else:
        include_summary = bool(include_summary)

    planned_slides = 1 + len(raw_items) + (1 if include_summary else 0)
    if planned_slides > MAX_SLIDES:
        errors.append({
            "code": "INVALID_SLIDE_COUNT",
            "field": "brief.items",
            "message": f"Planned carousel has {planned_slides} slides (1 cover + {len(raw_items)} picks + {1 if include_summary else 0} summary), exceeding RedNote's 18-slide limit.",
        })
    elif planned_slides > max_slides:
        errors.append({
            "code": "SLIDE_LIMIT_EXCEEDED",
            "field": "max_slides",
            "message": f"Planned carousel has {planned_slides} slides, exceeding requested --max-slides {max_slides}.",
        })

    default_currency = str(brief.get("currency") or ("USD" if lang == "en" else "JPY" if lang == "ja" else "KRW" if lang == "ko" else "CNY")).upper()
    if default_currency not in CURRENCY_SYMBOL:
        default_currency = "CNY"

    asset_flags = payload.get("assets") if isinstance(payload.get("assets"), dict) else {}
    item_photo_slots = asset_flags.get("item_photos") if isinstance(asset_flags.get("item_photos"), dict) else {}

    normalized_items: list[dict[str, Any]] = []
    prices: list[Decimal] = []
    currencies: set[str] = set()
    scan_targets: list[tuple[str, str]] = []

    for idx, raw_item in enumerate(raw_items):
        if not isinstance(raw_item, dict):
            errors.append({"code": "INVALID_ITEM", "field": f"items[{idx}]", "message": "Each item must be an object."})
            continue
        name = str(raw_item.get("name") or "").strip()
        reason = str(raw_item.get("reason") or "").strip()
        if not name:
            errors.append({"code": "MISSING_NAME", "field": f"items[{idx}].name", "message": f"Item #{idx + 1} is missing `name`."})
        if not reason:
            errors.append({"code": "MISSING_REASON", "field": f"items[{idx}].reason", "message": f"Item #{idx + 1} is missing `reason`."})

        item_curr = str(raw_item.get("currency") or default_currency).upper()
        if item_curr not in CURRENCY_SYMBOL:
            item_curr = default_currency
        price_dec, detected_curr = parse_price(raw_item.get("price"), item_curr)
        if price_dec is None:
            errors.append({
                "code": "INVALID_PRICE",
                "field": f"items[{idx}].price",
                "message": f"Item #{idx + 1} (`{name or idx + 1}`) has missing or invalid numeric price.",
            })
            price_dec = Decimal("0")
        else:
            prices.append(price_dec)
            currencies.add(detected_curr)

        rating_raw = raw_item.get("rating", 5)
        try:
            rating = max(1, min(5, int(rating_raw)))
        except (TypeError, ValueError):
            rating = 5

        suitable_for = str(raw_item.get("suitable_for") or "").strip()
        tip = str(raw_item.get("tip") or raw_item.get("caution") or "").strip()
        tag = str(raw_item.get("tag") or raw_item.get("category_tag") or "").strip()
        specs_raw = raw_item.get("specs")
        specs: list[str] = []
        if isinstance(specs_raw, list):
            specs = [str(s).strip() for s in specs_raw if str(s).strip()][:3]
        elif isinstance(specs_raw, str) and specs_raw.strip():
            specs = [s.strip() for s in specs_raw.split("·") if s.strip()][:3]

        uses_count = raw_item.get("uses_count")
        cost_per_use_str = ""
        if uses_count is not None:
            try:
                uc = int(uses_count)
                if uc > 0 and price_dec > 0:
                    cpu = (price_dec / Decimal(uc)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                    cost_per_use_str = format_price(cpu, detected_curr)
            except (TypeError, ValueError, InvalidOperation):
                pass

        slot_key = f"item_{idx}"
        has_photo = bool(item_photo_slots.get(slot_key, False))

        # Overflow guards for cards
        if len(name) > 28:
            warnings.append({
                "code": "LONG_ITEM_NAME",
                "field": f"items[{idx}].name",
                "message": f"Item #{idx + 1} name is {len(name)} chars (>28); consider shortening for crisp card headlines.",
            })
        if len(reason) > 130:
            warnings.append({
                "code": "LONG_REASON",
                "field": f"items[{idx}].reason",
                "message": f"Item #{idx + 1} reason is {len(reason)} chars (>130); card bubble works best under 110 chars.",
            })

        scan_targets.extend([
            (f"items[{idx}].name", name),
            (f"items[{idx}].reason", reason),
            (f"items[{idx}].suitable_for", suitable_for),
            (f"items[{idx}].tip", tip),
            (f"items[{idx}].tag", tag),
        ])

        normalized_items.append({
            "index": idx,
            "number": f"{idx + 1:02d}",
            "name": name,
            "price_raw": str(price_dec),
            "price_display": format_price(price_dec, detected_curr),
            "currency": detected_curr,
            "reason": reason,
            "suitable_for": suitable_for,
            "tip": tip,
            "tag": tag,
            "specs": specs,
            "rating": rating,
            "cost_per_use": cost_per_use_str,
            "asset_id": slot_key,
            "has_photo": has_photo,
        })

    # Cover & metadata fields
    cover_title = str(brief.get("cover_title") or brief.get("title") or "").strip()
    cover_subtitle = str(brief.get("cover_subtitle") or brief.get("subtitle") or "").strip()
    issue_badge = str(brief.get("issue_badge") or brief.get("kicker") or "").strip()
    mascot_bubble = str(brief.get("mascot_bubble") or "").strip()
    price_date = str(brief.get("price_date") or "").strip()
    account_name = str(brief.get("account_name") or "").strip()
    save_prompt = str(brief.get("save_prompt") or "").strip()
    custom_titles_raw = brief.get("post_titles")
    custom_titles = [str(t).strip() for t in custom_titles_raw if str(t).strip()] if isinstance(custom_titles_raw, list) else []
    custom_hashtags_raw = brief.get("hashtags")
    custom_hashtags = [str(h).strip().lstrip("#") for h in custom_hashtags_raw if str(h).strip()] if isinstance(custom_hashtags_raw, list) else []

    if not cover_title:
        if lang == "zh":
            cover_title = f"真实自用好物 Top {len(normalized_items)}"
        elif lang == "ja":
            cover_title = f"お気に入りアイテム {len(normalized_items)}選"
        elif lang == "ko":
            cover_title = f"내돈내산 데스크 꿀템 {len(normalized_items)}선"
        else:
            cover_title = f"Cozy Desk Picks Top {len(normalized_items)}"

    ai_generated = bool(
        payload.get("ai_generated_content")
        or brief.get("ai_generated_content")
        or options.get("ai_generated_content")
    )
    disclosure_type = str(brief.get("disclosure_type") or options.get("disclosure_type") or "none").strip().lower()
    if disclosure_type not in DISCLOSURE_VALUES:
        disclosure_type = "none"

    scan_targets.extend([
        ("cover_title", cover_title),
        ("cover_subtitle", cover_subtitle),
        ("mascot_bubble", mascot_bubble),
        ("save_prompt", save_prompt),
    ])
    for ti, ct in enumerate(custom_titles):
        scan_targets.append((f"post_titles[{ti}]", ct))
        units = cjk_title_units(ct)
        if units > MAX_REDNOTE_TITLE_UNITS:
            warnings.append({
                "code": "TITLE_OVER_20_CHARS",
                "field": f"post_titles[{ti}]",
                "message": f"Title `{ct}` is {units} RedNote char units (>20 limit); trim to <=20 CJK chars.",
            })

    # Advertising-law compliance scan
    ad_findings = scan_ad_law(scan_targets)
    if ad_findings:
        if ad_mode == "strict":
            for f in ad_findings:
                errors.append({
                    "code": "AD_LAW_BLOCKED",
                    "field": f["field"],
                    "message": f"[{f['category_label']}] 命中禁用词「{f['term']}」：{f['advice']}",
                })
        else:
            for f in ad_findings:
                warnings.append({
                    "code": "AD_LAW_FLAGGED",
                    "field": f["field"],
                    "message": f"[{f['category_label']}] 建议修改「{f['term']}」：{f['advice']}",
                })

    # Exact Decimal pricing summary
    primary_curr = next(iter(currencies)) if len(currencies) == 1 else default_currency
    same_currency = len(currencies) <= 1 and bool(prices)
    if same_currency:
        total_dec = sum(prices, Decimal("0"))
        avg_dec = (total_dec / Decimal(len(prices))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        min_dec = min(prices)
        max_dec = max(prices)
        under_100 = sum(1 for p in prices if p <= Decimal("100"))
        pricing_summary = {
            "currency": primary_curr,
            "same_currency": True,
            "count": len(prices),
            "total": str(total_dec),
            "total_display": format_price(total_dec, primary_curr),
            "average": str(avg_dec),
            "average_display": format_price(avg_dec, primary_curr),
            "min": str(min_dec),
            "min_display": format_price(min_dec, primary_curr),
            "max": str(max_dec),
            "max_display": format_price(max_dec, primary_curr),
            "range_display": (
                f"{format_price(min_dec, primary_curr)}–{format_price(max_dec, primary_curr)}"
                if min_dec != max_dec
                else format_price(min_dec, primary_curr)
            ),
            "under_100_count": under_100,
        }
    else:
        pricing_summary = {
            "currency": primary_curr,
            "same_currency": False,
            "count": len(prices),
            "total": None,
            "total_display": "",
            "average": None,
            "average_display": "",
            "min": None,
            "min_display": "",
            "max": None,
            "max_display": "",
            "range_display": "",
            "under_100_count": 0,
        }

    normalized = {
        "lang": lang,
        "ad_mode": ad_mode,
        "cover_title": cover_title,
        "cover_subtitle": cover_subtitle,
        "issue_badge": issue_badge,
        "mascot_bubble": mascot_bubble,
        "price_date": price_date,
        "account_name": account_name,
        "save_prompt": save_prompt,
        "custom_titles": custom_titles,
        "custom_hashtags": custom_hashtags,
        "include_summary": include_summary,
        "ai_generated_content": ai_generated,
        "disclosure_type": disclosure_type,
        "items": normalized_items,
        "pricing": pricing_summary,
        "planned_slides": planned_slides,
    }
    compliance = {
        "ad_mode": ad_mode,
        "ad_law_passed": len(ad_findings) == 0,
        "ad_law_findings": ad_findings,
        "ai_disclosure_applied": ai_generated,
        "disclosure_type": disclosure_type,
        "slide_count": planned_slides,
        "slide_limit": MAX_SLIDES,
        "manual_publish_only": True,
    }
    return normalized, errors, warnings, compliance
