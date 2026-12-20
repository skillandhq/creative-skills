"""Exact Decimal price validation, set-menu math audit, allergen disclosure & print-guide builder (pure Python)."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import re
from typing import Any

from .compliance import AMBIGUOUS_PRICE_PATTERNS, scan_health_claims
from .styles import (
    ALLERGENS,
    CURRENCIES,
    SPICE_LABELS,
    SUPPORTED_LANGS,
    SYMBOL_TO_CURRENCIES,
    TAG_LABELS,
    UI_COPY,
    normalize_hex,
    resolve_palette,
)

NUMERIC_RE = re.compile(r"^[+-]?\d+(?:\.\d+)?$")


def _quant(val: Decimal, places: int) -> Decimal:
    q = Decimal(1).scaleb(-places) if places > 0 else Decimal(1)
    return val.quantize(q, rounding=ROUND_HALF_UP)


def format_money(val: Decimal, currency: str) -> str:
    sym, places = CURRENCIES.get(currency, ("$", 2))
    q = _quant(val, places)
    if places == 0:
        return f"{sym}{int(q):,}"
    if q == q.to_integral_value():
        return f"{sym}{int(q):,}"
    return f"{sym}{q:,.2f}"


def _parse_price(raw: Any, field: str, currency: str, errors: list[dict[str, Any]]) -> Decimal | None:
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        errors.append({
            "code": "MISSING_PRICE",
            "field": field,
            "matched": "",
            "reason_en": f"Missing price for `{field}`.",
            "reason_zh": f"`{field}` 缺少价格。",
            "rewrite_en": "Provide a confirmed non-negative numeric price.",
            "rewrite_zh": "请填写经核实的非负数字价格。",
        })
        return None
    if isinstance(raw, bool):
        errors.append({
            "code": "INVALID_PRICE",
            "field": field,
            "matched": str(raw),
            "reason_en": f"`{field}` price cannot be a boolean.",
            "reason_zh": f"`{field}` 价格不能是布尔值。",
            "rewrite_en": "Use a numeric value such as 18 or \"18.50\".",
            "rewrite_zh": "请填写数字，例如 68 或 \"68.00\"。",
        })
        return None

    text = str(raw).strip()
    for pat in AMBIGUOUS_PRICE_PATTERNS:
        m = pat.search(text)
        if m:
            errors.append({
                "code": "AMBIGUOUS_PRICE",
                "field": field,
                "matched": m.group(0).strip(),
                "reason_en": f"Ambiguous price phrase `{m.group(0).strip()}` is not allowed on menus.",
                "reason_zh": f"菜单不允许出现模糊标价「{m.group(0).strip()}」。",
                "rewrite_en": "Replace with a confirmed numeric price before rendering.",
                "rewrite_zh": "请核实并替换为明确数字标价后再生成菜单。",
            })
            return None

    cleaned = text.replace(",", "").replace("，", "")
    for sym in sorted(SYMBOL_TO_CURRENCIES.keys(), key=len, reverse=True):
        if cleaned.startswith(sym) or cleaned.endswith(sym):
            allowed = SYMBOL_TO_CURRENCIES[sym]
            if currency not in allowed:
                errors.append({
                    "code": "CURRENCY_CONFLICT",
                    "field": field,
                    "matched": text,
                    "reason_en": f"Price `{text}` uses symbol `{sym}` which conflicts with currency `{currency}`.",
                    "reason_zh": f"价格「{text}」的货币符号 `{sym}` 与菜单声明币种 `{currency}` 冲突。",
                    "rewrite_en": f"Provide the price in `{currency}` or update `currency` to match.",
                    "rewrite_zh": f"请统一为 `{currency}` 标价，或修改简报中的 `currency` 字段。",
                })
                return None
            if cleaned.startswith(sym):
                cleaned = cleaned[len(sym):].strip()
            if cleaned.endswith(sym):
                cleaned = cleaned[:-len(sym)].strip()
            break

    if not NUMERIC_RE.fullmatch(cleaned):
        errors.append({
            "code": "INVALID_PRICE",
            "field": field,
            "matched": text,
            "reason_en": f"`{field}` price `{text}` is not a valid number.",
            "reason_zh": f"`{field}` 价格「{text}」不是合法数字。",
            "rewrite_en": "Use a plain non-negative number like 16 or 16.50.",
            "rewrite_zh": "请填写非负纯数字，例如 58 或 58.00。",
        })
        return None

    try:
        val = Decimal(cleaned)
    except InvalidOperation:
        errors.append({
            "code": "INVALID_PRICE",
            "field": field,
            "matched": text,
            "reason_en": f"`{field}` price `{text}` cannot be parsed as Decimal.",
            "reason_zh": f"`{field}` 价格「{text}」无法解析为精确十进制数值。",
            "rewrite_en": "Use a finite non-negative decimal number.",
            "rewrite_zh": "请填写有限非负十进制数字。",
        })
        return None

    if not val.is_finite() or val < 0:
        errors.append({
            "code": "NEGATIVE_PRICE",
            "field": field,
            "matched": text,
            "reason_en": f"`{field}` price `{text}` cannot be negative.",
            "reason_zh": f"`{field}` 价格「{text}」不能为负数。",
            "rewrite_en": "Use a non-negative price (>= 0).",
            "rewrite_zh": "请填写大于等于 0 的价格。",
        })
        return None
    return val


def _build_allergen_lookup() -> dict[str, str]:
    lookup: dict[str, str] = {}
    for key, info in ALLERGENS.items():
        lookup[key.lower()] = key
        for field in ("code", "en", "zh", "ja", "ko"):
            val = str(info.get(field, "")).strip().lower()
            if val:
                lookup[val] = key
        for alias in info.get("aliases", []):
            lookup[str(alias).strip().lower()] = key
    return lookup


def _format_allergen_badge(keys: list[str], market: str, lang: str) -> str:
    if not keys:
        return ""
    mkt = market.upper()
    if mkt in ("EU", "UK"):
        nums = [str(ALLERGENS[k]["eu"]) for k in keys if k in ALLERGENS]
        prefix = "含:" if lang in ("zh", "ja") else "EU "
        return prefix + "·".join(nums)
    if lang == "zh" or mkt == "CN":
        return "含" + "·".join(ALLERGENS[k]["zh"] for k in keys if k in ALLERGENS)
    if lang == "ja" or mkt == "JP":
        return "・".join(ALLERGENS[k]["ja"] for k in keys if k in ALLERGENS)
    if lang == "ko" or mkt == "KR":
        return "·".join(ALLERGENS[k]["ko"] for k in keys if k in ALLERGENS)
    return " · ".join(ALLERGENS[k]["code"] for k in keys if k in ALLERGENS)


def _allergen_legend_text(used_keys: list[str], market: str, lang: str) -> str:
    ui = UI_COPY[lang]
    if not used_keys:
        return ui["allergen_empty"]
    mkt = market.upper()
    parts = []
    for k in used_keys:
        info = ALLERGENS.get(k)
        if not info:
            continue
        if mkt in ("EU", "UK"):
            parts.append(f"{info['eu']} {info[lang]}")
        elif lang in ("zh", "ja", "ko"):
            parts.append(f"{info[lang]}({info['code']})")
        else:
            parts.append(f"{info['code']} {info['en']}")
    return ui["allergen_prefix"] + " / ".join(parts) + ui["allergen_tail"]


def _pick_localized(obj: dict[str, Any], base: str, lang: str) -> tuple[str, str]:
    """Return (primary, secondary) pair from localized keys (e.g. name, name_zh, name_ja, name_ko)."""
    v_base = str(obj.get(base) or "").strip()
    v_lang = str(obj.get(f"{base}_{lang}") or "").strip() if lang != "en" else ""
    v_en = str(obj.get(f"{base}_en") or "").strip() or v_base
    v_alt_explicit = str(obj.get(f"{base}_alt") or obj.get(f"{base}_sub") or "").strip()

    if lang == "en":
        primary = v_en or v_base or str(obj.get(f"{base}_ja") or obj.get(f"{base}_zh") or obj.get(f"{base}_ko") or "").strip()
        secondary = v_alt_explicit or str(obj.get(f"{base}_ja") or obj.get(f"{base}_zh") or obj.get(f"{base}_ko") or "").strip()
        if secondary == primary:
            secondary = ""
        return primary, secondary

    primary = v_lang or v_base or v_en
    secondary = v_alt_explicit or (v_en if v_en and v_en != primary else "")
    if not secondary and v_base and v_base != primary:
        secondary = v_base
    return primary, secondary


def normalize_and_validate(payload: dict[str, Any]) -> tuple[dict[str, Any] | None, dict[str, Any], dict[str, Any]]:
    brief = payload.get("brief") if isinstance(payload.get("brief"), dict) else {}
    raw_lang = str(payload.get("lang", "en")).strip().lower()
    lang = raw_lang if raw_lang in SUPPORTED_LANGS else "en"
    palette_id = str(payload.get("palette", "washi-matcha")).strip()
    accent_override = str(payload.get("accent_override") or payload.get("accent") or "").strip()
    bleed = bool(payload.get("bleed", True))
    strict_allergens = bool(payload.get("strict_allergens", False)) or bool(brief.get("require_allergens", False))

    blocking: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    if accent_override and not normalize_hex(accent_override):
        blocking.append({
            "code": "INVALID_ACCENT_HEX",
            "field": "accent",
            "matched": accent_override,
            "reason_en": f"Invalid --accent color `{accent_override}`. Expected #RRGGBB.",
            "reason_zh": f"无效的 --accent 颜色「{accent_override}」，请使用 #RRGGBB 十六进制格式。",
            "rewrite_en": "Pass a 6-digit hex color like #4E6B58 or omit --accent.",
            "rewrite_zh": "请填写 6 位十六进制色值（如 #4E6B58）或留空使用默认主题色。",
        })

    pal, palette_audit = resolve_palette(palette_id, accent_override if normalize_hex(accent_override) else "")

    default_market = {"en": "US", "zh": "CN", "ja": "JP", "ko": "KR"}[lang]
    market = str(brief.get("market") or default_market).strip().upper()
    default_cur = {"CN": "CNY", "JP": "JPY", "KR": "KRW", "EU": "EUR", "UK": "GBP"}.get(market, "USD")
    currency = str(brief.get("currency") or default_cur).strip().upper()
    if currency not in CURRENCIES:
        blocking.append({
            "code": "UNSUPPORTED_CURRENCY",
            "field": "currency",
            "matched": currency,
            "reason_en": f"Unsupported currency `{currency}`. Supported: {', '.join(sorted(CURRENCIES))}.",
            "reason_zh": f"不支持的币种 `{currency}`。支持：{', '.join(sorted(CURRENCIES))}。",
            "rewrite_en": "Set currency to USD, CNY, JPY, KRW, EUR, GBP, HKD, TWD, or SGD.",
            "rewrite_zh": "请填写 USD、CNY、JPY、KRW、EUR、GBP、HKD、TWD 或 SGD。",
        })

    rest_primary, rest_alt = _pick_localized(brief, "restaurant_name", lang)
    if not rest_primary:
        blocking.append({
            "code": "MISSING_RESTAURANT_NAME",
            "field": "restaurant_name",
            "matched": "",
            "reason_en": "Missing required `restaurant_name`.",
            "reason_zh": "缺少必填餐厅名称 `restaurant_name`。",
            "rewrite_en": "Provide the restaurant name in your menu brief.",
            "rewrite_zh": "请在菜单简报中填写餐厅名称 `restaurant_name`。",
        })

    title_primary, title_alt = _pick_localized(brief, "menu_title", lang)
    if not title_primary:
        title_primary = UI_COPY[lang]["default_menu_title"]

    subtitle = str(brief.get("subtitle") or "").strip()
    season_tag = str(brief.get("season_tag") or UI_COPY[lang]["default_season"]).strip()
    vertical_accent = str(
        brief.get("vertical_tag")
        or brief.get("season_tag")
        or (rest_primary if lang in ("zh", "ja") else UI_COPY[lang]["default_season"])
    ).strip()
    service_note = str(brief.get("service_note") or "").strip()
    address = str(brief.get("address") or "").strip()
    hours = str(brief.get("hours") or "").strip()
    sample_note = str(brief.get("sample_note") or "").strip()

    text_scan_fields: list[tuple[str, str]] = [
        ("restaurant_name", rest_primary),
        ("restaurant_name_alt", rest_alt),
        ("menu_title", title_primary),
        ("menu_title_alt", title_alt),
        ("subtitle", subtitle),
        ("season_tag", season_tag),
        ("vertical_tag", vertical_accent),
        ("service_note", service_note),
        ("address", address),
    ]

    raw_cats = brief.get("categories")
    if not isinstance(raw_cats, list) or not raw_cats:
        blocking.append({
            "code": "MISSING_CATEGORIES",
            "field": "categories",
            "matched": "",
            "reason_en": "Menu brief must include at least one category in `categories`.",
            "reason_zh": "菜单简报至少需要包含一个菜品分类 `categories`。",
            "rewrite_en": "Add `categories` with dish items (name and price).",
            "rewrite_zh": "请在 `categories` 中添加至少一个分类及菜品（含菜名与价格）。",
        })
        raw_cats = []

    allergen_lookup = _build_allergen_lookup()
    categories: list[dict[str, Any]] = []
    item_price_by_name: dict[str, Decimal] = {}
    expected_prices: dict[str, str] = {}
    numbers_ledger: list[dict[str, Any]] = []
    used_allergens: list[str] = []
    missing_allergen_items: list[str] = []
    total_dishes = 0

    for ci, rc in enumerate(raw_cats):
        if not isinstance(rc, dict):
            continue
        cname, calt = _pick_localized(rc, "name", lang)
        if not cname:
            cname = f"Section {ci + 1}" if lang == "en" else f"第 {ci + 1} 栏"
        text_scan_fields.append((f"categories[{ci}].name", cname))
        if calt:
            text_scan_fields.append((f"categories[{ci}].name_alt", calt))

        raw_items = rc.get("items") if isinstance(rc.get("items"), list) else []
        norm_items: list[dict[str, Any]] = []
        for ii, ri in enumerate(raw_items):
            if not isinstance(ri, dict):
                continue
            iname, ialt = _pick_localized(ri, "name", lang)
            if not iname:
                blocking.append({
                    "code": "MISSING_DISH_NAME",
                    "field": f"categories[{ci}].items[{ii}].name",
                    "matched": "",
                    "reason_en": f"Dish at categories[{ci}].items[{ii}] has no name.",
                    "reason_zh": f"categories[{ci}].items[{ii}] 缺少菜名。",
                    "rewrite_en": "Provide `name` for every dish.",
                    "rewrite_zh": "请为每道菜填写 `name`。",
                })
                continue

            note = str(ri.get("note") or "").strip()
            portion = str(ri.get("portion") or "").strip()
            text_scan_fields.append((f"categories[{ci}].items[{ii}].name", iname))
            if ialt:
                text_scan_fields.append((f"categories[{ci}].items[{ii}].name_alt", ialt))
            text_scan_fields.append((f"categories[{ci}].items[{ii}].note", note))
            text_scan_fields.append((f"categories[{ci}].items[{ii}].portion", portion))

            sizes_raw = ri.get("sizes") if isinstance(ri.get("sizes"), list) and ri.get("sizes") else None
            price_key = f"item-{ci}-{ii}"
            if sizes_raw:
                size_displays = []
                first_dec: Decimal | None = None
                for si, sitem in enumerate(sizes_raw):
                    if not isinstance(sitem, dict):
                        continue
                    slabel = str(sitem.get("label") or "").strip()
                    sdec = _parse_price(
                        sitem.get("price"),
                        f"categories[{ci}].items[{ii}].sizes[{si}].price",
                        currency,
                        blocking,
                    )
                    if sdec is not None:
                        if first_dec is None:
                            first_dec = sdec
                        sfmt = format_money(sdec, currency)
                        size_displays.append(f"{slabel} {sfmt}".strip())
                        numbers_ledger.append({
                            "id": f"{price_key}-s{si}",
                            "label": f"{iname} ({slabel})",
                            "value": str(sdec),
                            "display": sfmt,
                            "formula": "direct_input",
                        })
                price_display = " / ".join(size_displays)
                price_dec = first_dec
            else:
                price_dec = _parse_price(
                    ri.get("price"),
                    f"categories[{ci}].items[{ii}].price",
                    currency,
                    blocking,
                )
                price_display = format_money(price_dec, currency) if price_dec is not None else ""
                if price_dec is not None:
                    numbers_ledger.append({
                        "id": price_key,
                        "label": iname,
                        "value": str(price_dec),
                        "display": price_display,
                        "formula": "direct_input",
                    })

            if price_display:
                expected_prices[price_key] = price_display
            if price_dec is not None:
                for cand in (
                    iname,
                    ialt,
                    str(ri.get("name") or "").strip(),
                    str(ri.get("name_zh") or "").strip(),
                    str(ri.get("name_ja") or "").strip(),
                    str(ri.get("name_ko") or "").strip(),
                ):
                    if cand:
                        item_price_by_name[cand.lower()] = price_dec

            try:
                spice = max(0, min(3, int(ri.get("spice", 0) or 0)))
            except (TypeError, ValueError):
                spice = 0

            raw_tags = ri.get("tags") if isinstance(ri.get("tags"), list) else []
            tags = [str(t).strip().lower() for t in raw_tags if str(t).strip().lower() in TAG_LABELS]

            has_allergen_field = "allergens" in ri and isinstance(ri.get("allergens"), list)
            norm_allergens: list[str] = []
            if not has_allergen_field:
                missing_allergen_items.append(iname)
                if strict_allergens:
                    blocking.append({
                        "code": "MISSING_ALLERGENS",
                        "field": f"categories[{ci}].items[{ii}].allergens",
                        "matched": iname,
                        "reason_en": f"Dish `{iname}` omits confirmed `allergens` array while strict/require_allergens is enabled.",
                        "reason_zh": f"启用过敏原强检（require_allergens / --strict-allergens）时，菜品「{iname}」缺少已核实的 `allergens` 数组（无过敏原请显式写 []）。",
                        "rewrite_en": "Add `\"allergens\": []` or list confirmed allergen keys.",
                        "rewrite_zh": "请显式补充 `\"allergens\": []` 或列出已核实过敏原。",
                    })
                else:
                    warnings.append({
                        "code": "UNDECLARED_ALLERGENS",
                        "field": f"categories[{ci}].items[{ii}].allergens",
                        "matched": iname,
                        "reason_en": f"Dish `{iname}` omitted `allergens`; left blank (never guessed).",
                        "reason_zh": f"菜品「{iname}」未声明过敏原，已留空不猜测，请门店印前复核。",
                        "rewrite_en": "Confirm allergens explicitly (`[]` if allergen-free).",
                        "rewrite_zh": "建议印前明确填写 `allergens`（无常见过敏原写 `[]`）。",
                    })
            else:
                for al in ri.get("allergens", []):
                    key = allergen_lookup.get(str(al).strip().lower())
                    if key:
                        if key not in norm_allergens:
                            norm_allergens.append(key)
                        if key not in used_allergens:
                            used_allergens.append(key)
                    else:
                        warnings.append({
                            "code": "UNKNOWN_ALLERGEN",
                            "field": f"categories[{ci}].items[{ii}].allergens",
                            "matched": str(al),
                            "reason_en": f"Unrecognized allergen `{al}` on `{iname}`.",
                            "reason_zh": f"菜品「{iname}」包含未识别过敏原「{al}」。",
                            "rewrite_en": "Use standard keys: peanuts, tree_nuts, gluten, buckwheat, shellfish, fish, dairy, eggs, soy, sesame, celery, mustard, sulfites.",
                            "rewrite_zh": "请使用标准过敏原名称（花生、坚果、小麦/麸质、荞麦、甲壳类、鱼类、乳制品、蛋类、大豆、芝麻等）。",
                        })

            norm_items.append({
                "key": price_key,
                "name": iname,
                "name_alt": ialt,
                "price": str(price_dec) if price_dec is not None else "",
                "price_display": price_display,
                "portion": portion,
                "spice": spice,
                "spice_label": SPICE_LABELS[lang][spice],
                "allergens": norm_allergens,
                "allergen_badge": _format_allergen_badge(norm_allergens, market, lang),
                "tags": tags,
                "tag_labels": [TAG_LABELS[t][lang] for t in tags],
                "note": note,
            })
            total_dishes += 1

        if norm_items:
            categories.append({
                "id": str(rc.get("id") or f"cat-{ci}"),
                "name": cname,
                "name_alt": calt,
                "items": norm_items,
            })

    if total_dishes == 0 and not any(b["code"] == "MISSING_CATEGORIES" for b in blocking):
        blocking.append({
            "code": "EMPTY_MENU",
            "field": "categories",
            "matched": "",
            "reason_en": "Menu has zero valid dishes.",
            "reason_zh": "菜单中没有有效菜品。",
            "rewrite_en": "Include at least one dish with name and price.",
            "rewrite_zh": "请至少提供一道含菜名和价格的菜品。",
        })

    # Set-menu / combo verification
    combos: list[dict[str, Any]] = []
    raw_combos = brief.get("combos") if isinstance(brief.get("combos"), list) else []
    for ki, rk in enumerate(raw_combos):
        if not isinstance(rk, dict):
            continue
        kname, kalt = _pick_localized(rk, "name", lang)
        knote = str(rk.get("note") or "").strip()
        text_scan_fields.append((f"combos[{ki}].name", kname))
        if kalt:
            text_scan_fields.append((f"combos[{ki}].name_alt", kalt))
        text_scan_fields.append((f"combos[{ki}].note", knote))

        c_price = _parse_price(rk.get("price"), f"combos[{ki}].price", currency, blocking)
        reg_raw = rk.get("regular_total")
        reg_dec = (
            _parse_price(reg_raw, f"combos[{ki}].regular_total", currency, blocking)
            if reg_raw not in (None, "")
            else None
        )

        includes = [str(x).strip() for x in (rk.get("includes") or []) if str(x).strip()]
        matched_sum = Decimal("0")
        all_matched = bool(includes)
        for inc in includes:
            p = item_price_by_name.get(inc.lower())
            if p is None:
                all_matched = False
            else:
                matched_sum += p

        if all_matched and reg_dec is not None and matched_sum != reg_dec:
            blocking.append({
                "code": "COMBO_TOTAL_MISMATCH",
                "field": f"combos[{ki}].regular_total",
                "matched": f"stated={reg_dec}, sum={matched_sum}",
                "reason_en": f"Set menu `{kname}` regular_total ({reg_dec}) does not equal sum of included dishes ({matched_sum}).",
                "reason_zh": f"套餐「{kname}」声明原价总计（{reg_dec}）与所含单品价格之和（{matched_sum}）不一致。",
                "rewrite_en": f"Update `regular_total` to `{matched_sum}` or verify included dish prices.",
                "rewrite_zh": f"请将 `regular_total` 修正为 `{matched_sum}`，或核对套餐所含单品。",
            })
        elif all_matched and reg_dec is None:
            reg_dec = matched_sum

        saving_dec = None
        if c_price is not None and reg_dec is not None:
            if c_price > reg_dec:
                blocking.append({
                    "code": "COMBO_NEGATIVE_SAVING",
                    "field": f"combos[{ki}].price",
                    "matched": f"price={c_price} > regular={reg_dec}",
                    "reason_en": f"Set menu `{kname}` price ({c_price}) exceeds regular total ({reg_dec}).",
                    "reason_zh": f"套餐「{kname}」现价（{c_price}）高于单点原价之和（{reg_dec}）。",
                    "rewrite_en": "Lower the set-menu price or correct `regular_total`.",
                    "rewrite_zh": "请核对套餐定价，确保不高于原价总计。",
                })
            else:
                saving_dec = reg_dec - c_price

        ckey = f"combo-{ki}"
        c_disp = format_money(c_price, currency) if c_price is not None else ""
        r_disp = format_money(reg_dec, currency) if reg_dec is not None else ""
        s_disp = format_money(saving_dec, currency) if saving_dec is not None and saving_dec > 0 else ""
        if c_disp:
            expected_prices[ckey] = c_disp
            numbers_ledger.append({
                "id": ckey,
                "label": kname,
                "value": str(c_price),
                "display": c_disp,
                "formula": "direct_input",
            })
        if r_disp and reg_dec is not None:
            numbers_ledger.append({
                "id": f"{ckey}-reg",
                "label": f"{kname} regular total",
                "value": str(reg_dec),
                "display": r_disp,
                "formula": "sum(includes)" if all_matched else "direct_input",
            })
        if s_disp and saving_dec is not None:
            numbers_ledger.append({
                "id": f"{ckey}-save",
                "label": f"{kname} saving",
                "value": str(saving_dec),
                "display": s_disp,
                "formula": f"{reg_dec} - {c_price}",
            })
        combos.append({
            "key": ckey,
            "name": kname,
            "name_alt": kalt,
            "includes": includes,
            "price": str(c_price) if c_price is not None else "",
            "price_display": c_disp,
            "regular_display": r_disp,
            "saving_display": s_disp,
            "note": knote,
        })

    # 4-language health/medicinal claim check
    blocking.extend(scan_health_claims(text_scan_fields))

    audit: dict[str, Any] = {
        "passed": len(blocking) == 0,
        "blocking_count": len(blocking),
        "warning_count": len(warnings),
        "blocking_issues": blocking,
        "warnings": warnings,
        "lang": lang,
        "market": market,
        "currency": currency,
        "dish_count": total_dishes,
        "combo_count": len(combos),
        "allergens_used": used_allergens,
        "missing_allergen_items": missing_allergen_items,
        "strict_allergens": strict_allergens,
        "bleed": bleed,
        "palette": palette_audit["palette_id"],
        "accent_override": palette_audit["accent_override"],
        "contrast": palette_audit["checks"],
        "contrast_all_pass": palette_audit["all_pass"],
        "cmyk_print_note": pal["cmyk_hint"][lang],
        "paper_stock_note": pal["paper_note"][lang],
    }

    if blocking:
        return None, audit, pal

    menu = {
        "lang": lang,
        "restaurant_name": rest_primary,
        "restaurant_name_alt": rest_alt,
        "menu_title": title_primary,
        "menu_title_alt": title_alt,
        "subtitle": subtitle,
        "season_tag": season_tag,
        "vertical_accent": vertical_accent,
        "market": market,
        "currency": currency,
        "service_note": service_note,
        "address": address,
        "hours": hours,
        "sample_note": sample_note,
        "categories": categories,
        "combos": combos,
        "used_allergens": used_allergens,
        "allergen_legend": _allergen_legend_text(used_allergens, market, lang),
        "expected_prices": expected_prices,
        "numbers_ledger": numbers_ledger,
    }
    return menu, audit, pal


def build_print_guide_md(menu: dict[str, Any], audit: dict[str, Any], pal: dict[str, Any], formats: list[str]) -> str:
    lang = menu["lang"]
    pal_name = pal["name"][lang]
    bleed_str = (
        "3 mm bleed + four-corner trim marks"
        if audit["bleed"]
        else "Net trim size (--no-bleed, no crop marks)"
    )
    if lang == "zh":
        bleed_str = "含 3 mm 出血与四角裁切线" if audit["bleed"] else "净尺寸无出血（--no-bleed）"
    elif lang == "ja":
        bleed_str = "塗り足し 3 mm・四隅トンボ付き" if audit["bleed"] else "仕上がり実寸（--no-bleed）"
    elif lang == "ko":
        bleed_str = "재단 여분 3 mm · 사방 재단선 포함" if audit["bleed"] else "정사이즈 무재단선 (--no-bleed)"

    lines: list[str] = [
        f"# {menu['restaurant_name']} — {menu['menu_title']} · Print & Verification Guide",
        "",
        f"- **Style / Palette:** Japanese Airy Light Minimal (`{pal['id']}` · {pal_name})",
        f"- **Language / Market / Currency:** `{lang}` / `{menu['market']}` / `{menu['currency']}`",
        f"- **Print Bleed Mode:** {bleed_str}",
        f"- **Formats Rendered:** `{', '.join(formats) if formats else 'plan-only'}`",
        f"- **Verification Status:** `passed={audit['passed']}` · `blocking={audit['blocking_count']}` · `warnings={audit['warning_count']}` · `WCAG all_pass={audit['contrast_all_pass']}`",
    ]
    acc = audit.get("accent_override") or {}
    if acc.get("requested"):
        lines.append(
            f"- **Custom Accent Guard:** requested `{acc['requested']}` -> applied `{acc['applied']}` "
            f"(auto-adjusted: `{acc['auto_adjusted']}`, contrast `{audit['contrast']['accent_on_bg']}:1`)"
        )

    lines.extend([
        "",
        "## 1. Verified Dish & Allergen Ledger (Decimal Checked)",
        "",
        "| Section | Dish | Price | Portion | Allergens | Tags |",
        "|---|---|---:|---|---|---|",
    ])
    for cat in menu["categories"]:
        for item in cat["items"]:
            al = item["allergen_badge"] or ("—" if item["allergens"] == [] else "(undeclared)")
            tgs = ", ".join(item["tag_labels"]) or "—"
            dname = item["name"] + (f" / {item['name_alt']}" if item["name_alt"] else "")
            lines.append(
                f"| {cat['name']} | {dname} | `{item['price_display']}` | {item['portion'] or '—'} | {al} | {tgs} |"
            )

    if menu["combos"]:
        lines.extend([
            "",
            "## 2. Verified Set Menus (Exact Sum & Savings)",
            "",
            "| Set Menu | Price | Regular Total | Saving | Includes |",
            "|---|---:|---:|---:|---|",
        ])
        for c in menu["combos"]:
            lines.append(
                f"| {c['name']} | `{c['price_display']}` | `{c['regular_display'] or '—'}` | "
                f"`{c['saving_display'] or '—'}` | {', '.join(c['includes']) or '—'} |"
            )

    lines.extend([
        "",
        "## 3. Allergen Legend & Food-Claim Self-Check",
        "",
        f"- {menu['allergen_legend']}",
        "- **Food Health-Claim Screening:** 0 prohibited medical, cure, organ-detox, or physiological efficacy claims detected (self-check aid, not formal legal advice).",
        "",
        "## 4. RGB → CMYK Print Color-Shift Notice & Paper Stock",
        "",
        f"- **RGB vs. CMYK Notice:** Digital proofs and screen previews are rendered in sRGB. Subtle Japanese pastel grounds and muted accents lose slight chroma when converted to CMYK on uncoated stock—always request a physical press proof before bulk printing.",
        f"- **CMYK Reference:** {audit['cmyk_print_note']}",
        f"- **Recommended Paper Stock:** {audit['paper_stock_note']}",
        f"- **Print Specs:** A4 `210 × 297 mm` (`216 × 303 mm` w/ 3 mm bleed), A5 tabletop stand `148 × 210 mm` (`154 × 216 mm` w/ 3 mm bleed), A3 landscape bi-fold `420 × 297 mm` (`426 × 303 mm` w/ 3 mm bleed & center fold ticks). Keep all text >= 8 mm inside trim.",
    ])

    if audit["warnings"]:
        lines.extend(["", "## 5. Pre-Print Warnings to Review", ""])
        for w in audit["warnings"]:
            msg = w["reason_zh"] if lang == "zh" else w["reason_en"]
            lines.append(f"- `{w['code']}` ({w['field']}): {msg}")

    return "\n".join(lines) + "\n"
