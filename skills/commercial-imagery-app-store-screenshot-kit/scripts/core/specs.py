"""Store platform dimensions, safe zones, device geometry, and locale resolution (pure stdlib)."""

from __future__ import annotations

LANGS: tuple[str, ...] = ("en", "zh", "ja", "ko")

ALL_FORMATS: tuple[str, ...] = (
    "ios-iphone-69",
    "ios-iphone-65",
    "ios-ipad-13",
    "play-phone",
    "play-feature",
    "share-og",
)

DEFAULT_FORMATS: tuple[str, ...] = (
    "ios-iphone-69",
    "ios-ipad-13",
    "play-phone",
    "play-feature",
    "share-og",
)

SLIDE_LAYOUTS: tuple[str, ...] = ("hero", "callout", "split", "dual", "metric")

# Exact 2026/2027 store screenshot pixel specifications
FORMAT_SPECS: dict[str, dict] = {
    "ios-iphone-69": {
        "store": "apple-app-store",
        "device_kind": "iphone",
        "width": 1320,
        "height": 2868,
        "aspect": "9:19.5",
        "orientation": "portrait",
        "viewport_w": 964,
        "viewport_h": 2088,
        "safe_margin_x": 88,
        "safe_margin_y": 110,
        "text_coverage_limit": 30.0,
        "multi_slide": True,
        "folder": "ios-iphone-69",
        "label": {
            "en": 'Apple App Store · iPhone 6.9" (1320x2868)',
            "zh": 'Apple App Store · iPhone 6.9 英寸 (1320×2868)',
            "ja": 'Apple App Store · iPhone 6.9インチ (1320×2868)',
            "ko": 'Apple App Store · iPhone 6.9인치 (1320×2868)',
        },
        "platform_note": {
            "en": 'Apple App Store primary iPhone 6.9" display screenshot (portrait, 2-10 slides)',
            "zh": "Apple App Store iPhone 6.9 英寸主竖版截图（2–10 张）",
            "ja": "Apple App Store iPhone 6.9インチ標準縦長スクリーンショット（2〜10枚）",
            "ko": "Apple App Store iPhone 6.9인치 기본 세로 스크린샷(2~10장)",
        },
    },
    "ios-iphone-65": {
        "store": "apple-app-store",
        "device_kind": "iphone",
        "width": 1284,
        "height": 2778,
        "aspect": "9:19.5",
        "orientation": "portrait",
        "viewport_w": 936,
        "viewport_h": 2024,
        "safe_margin_x": 84,
        "safe_margin_y": 106,
        "text_coverage_limit": 30.0,
        "multi_slide": True,
        "folder": "ios-iphone-65",
        "label": {
            "en": 'Apple App Store · iPhone 6.5" (1284x2778)',
            "zh": 'Apple App Store · iPhone 6.5 英寸 (1284×2778)',
            "ja": 'Apple App Store · iPhone 6.5インチ (1284×2778)',
            "ko": 'Apple App Store · iPhone 6.5인치 (1284×2778)',
        },
        "platform_note": {
            "en": 'Apple App Store secondary iPhone 6.5" display screenshot (portrait)',
            "zh": "Apple App Store iPhone 6.5 英寸兼容竖版截图",
            "ja": "Apple App Store iPhone 6.5インチ互換縦長スクリーンショット",
            "ko": "Apple App Store iPhone 6.5인치 호환 세로 스크린샷",
        },
    },
    "ios-ipad-13": {
        "store": "apple-app-store",
        "device_kind": "ipad",
        "width": 2064,
        "height": 2752,
        "aspect": "3:4",
        "orientation": "portrait",
        "viewport_w": 1540,
        "viewport_h": 2052,
        "safe_margin_x": 120,
        "safe_margin_y": 120,
        "text_coverage_limit": 26.0,
        "multi_slide": True,
        "folder": "ios-ipad-13",
        "label": {
            "en": 'Apple App Store · iPad Pro 13" (2064x2752)',
            "zh": 'Apple App Store · iPad Pro 13 英寸 (2064×2752)',
            "ja": 'Apple App Store · iPad Pro 13インチ (2064×2752)',
            "ko": 'Apple App Store · iPad Pro 13인치 (2064×2752)',
        },
        "platform_note": {
            "en": 'Apple App Store iPad Pro 13" portrait dashboard screenshot (3:4)',
            "zh": "Apple App Store iPad Pro 13 英寸平板竖版截图（3:4）",
            "ja": "Apple App Store iPad Pro 13インチ縦長スクリーンショット（3:4）",
            "ko": "Apple App Store iPad Pro 13인치 태블릿 세로 스크린샷(3:4)",
        },
    },
    "play-phone": {
        "store": "google-play",
        "device_kind": "android",
        "width": 1080,
        "height": 1920,
        "aspect": "9:16",
        "orientation": "portrait",
        "viewport_w": 686,
        "viewport_h": 1356,
        "safe_margin_x": 72,
        "safe_margin_y": 82,
        "text_coverage_limit": 32.0,
        "multi_slide": True,
        "folder": "play-phone",
        "label": {
            "en": "Google Play · Phone 9:16 (1080x1920)",
            "zh": "Google Play · 手机 9:16 (1080×1920)",
            "ja": "Google Play · スマートフォン 9:16 (1080×1920)",
            "ko": "Google Play · 스마트폰 9:16 (1080×1920)",
        },
        "platform_note": {
            "en": "Google Play Store 9:16 phone portrait screenshot (2-8 slides)",
            "zh": "Google Play 商店 9:16 手机竖版截图（2–8 张）",
            "ja": "Google Play ストア 9:16 縦長スクリーンショット（2〜8枚）",
            "ko": "Google Play 스토어 9:16 스마트폰 세로 스크린샷(2~8장)",
        },
    },
    "play-feature": {
        "store": "google-play",
        "device_kind": "banner",
        "width": 1024,
        "height": 500,
        "aspect": "1024:500",
        "orientation": "landscape",
        "viewport_w": 286,
        "viewport_h": 618,
        "safe_margin_x": 64,
        "safe_margin_y": 54,
        "text_coverage_limit": 36.0,
        "multi_slide": False,
        "folder": "play-feature",
        "label": {
            "en": "Google Play · Feature Graphic (1024x500)",
            "zh": "Google Play · 置顶宣传横幅 (1024×500)",
            "ja": "Google Play · フィーチャーグラフィック (1024×500)",
            "ko": "Google Play · 그래픽 이미지 (1024×500)",
        },
        "platform_note": {
            "en": "Google Play Store mandatory Feature Graphic landscape banner (1024x500, safe-zone padded)",
            "zh": "Google Play 商店必备横版置顶宣传图（1024×500，已留安全区）",
            "ja": "Google Play ストア必須フィーチャーグラフィック（1024×500・セーフゾーン確保）",
            "ko": "Google Play 스토어 필수 그래픽 배너(1024×500, 안전 여백 준수)",
        },
    },
    "share-og": {
        "store": "launch-share",
        "device_kind": "banner",
        "width": 1200,
        "height": 630,
        "aspect": "1.91:1",
        "orientation": "landscape",
        "viewport_w": 268,
        "viewport_h": 578,
        "safe_margin_x": 76,
        "safe_margin_y": 58,
        "text_coverage_limit": 36.0,
        "multi_slide": False,
        "folder": "share-og",
        "label": {
            "en": "Launch Share / OG Banner (1200x630)",
            "zh": "发布链接分享图 OG (1200×630)",
            "ja": "ローンチ共有 OGP バナー (1200×630)",
            "ko": "출시 공유 OG 배너 (1200×630)",
        },
        "platform_note": {
            "en": "App launch Open Graph / press kit link preview card (1200x630)",
            "zh": "应用发布链接分享卡片与媒体预览横幅（1200×630）",
            "ja": "アプリ公開用 OGP リンク共有・プレス向けバナー（1200×630）",
            "ko": "앱 출시 링크 공유 및 보도용 OG 배너(1200×630)",
        },
    },
}


def clean_str(val: object, default: str = "") -> str:
    if val is None:
        return default
    return str(val).strip()


def normalize_slide_id(raw_id: object, idx: int) -> str:
    s = clean_str(raw_id)
    if not s:
        return f"{idx + 1:02d}"
    return s


def pick_localized_text(val: object, lang: str, fallback: str = "") -> str:
    """Resolve either a plain string or a {en, zh, ja, ko} dict."""
    if isinstance(val, dict):
        for key in (lang, "en", "zh", "ja", "ko"):
            v = clean_str(val.get(key))
            if v:
                return v
        return fallback
    s = clean_str(val)
    return s if s else fallback


def resolve_localized_brief(raw_brief: dict, lang: str) -> dict:
    """Merge optional `locales[lang]` block over base brief fields cleanly.

    Supports both:
    - Single-language brief with top-level `app_name`, `tagline`, `slides[]`, `tablet_slides[]`
    - Multi-language brief with `locales: {en: {...}, zh: {...}, ja: {...}, ko: {...}}`
    """
    locales = raw_brief.get("locales") if isinstance(raw_brief.get("locales"), dict) else {}
    loc = locales.get(lang) if isinstance(locales.get(lang), dict) else {}

    app_name = clean_str(loc.get("app_name")) or pick_localized_text(raw_brief.get("app_name"), lang)
    developer = clean_str(loc.get("developer")) or pick_localized_text(raw_brief.get("developer"), lang)
    category = clean_str(loc.get("category")) or pick_localized_text(raw_brief.get("category"), lang)
    tagline = clean_str(loc.get("tagline")) or pick_localized_text(raw_brief.get("tagline"), lang)
    trust_badge = clean_str(loc.get("trust_badge")) or pick_localized_text(raw_brief.get("trust_badge"), lang)
    feature_headline = (
        clean_str(loc.get("feature_headline"))
        or pick_localized_text(raw_brief.get("feature_headline"), lang)
    )
    feature_subheadline = (
        clean_str(loc.get("feature_subheadline"))
        or pick_localized_text(raw_brief.get("feature_subheadline"), lang)
    )
    share_headline = (
        clean_str(loc.get("share_headline"))
        or pick_localized_text(raw_brief.get("share_headline"), lang)
        or feature_headline
    )
    share_subheadline = (
        clean_str(loc.get("share_subheadline"))
        or pick_localized_text(raw_brief.get("share_subheadline"), lang)
        or feature_subheadline
        or tagline
    )
    availability = (
        clean_str(loc.get("availability"))
        or pick_localized_text(raw_brief.get("availability"), lang)
    )

    loc_slides_raw = loc.get("slides")
    loc_slides_map: dict[str, dict] = {}
    if isinstance(loc_slides_raw, dict):
        for k, v in loc_slides_raw.items():
            if isinstance(v, dict):
                loc_slides_map[str(k)] = v
    elif isinstance(loc_slides_raw, list):
        for i, item in enumerate(loc_slides_raw):
            if isinstance(item, dict):
                sid = normalize_slide_id(item.get("id"), i)
                loc_slides_map[sid] = item

    base_slides = raw_brief.get("slides") if isinstance(raw_brief.get("slides"), list) else []
    default_layout_seq = ("hero", "callout", "split", "dual", "metric", "callout", "split", "hero")
    resolved_slides: list[dict] = []

    for idx, raw_s in enumerate(base_slides[:8]):
        if not isinstance(raw_s, dict):
            continue
        sid = normalize_slide_id(raw_s.get("id"), idx)
        ov = loc_slides_map.get(sid) or (
            loc_slides_raw[idx]
            if isinstance(loc_slides_raw, list) and idx < len(loc_slides_raw) and isinstance(loc_slides_raw[idx], dict)
            else {}
        )
        layout = clean_str(ov.get("layout") or raw_s.get("layout")).lower()
        if layout not in SLIDE_LAYOUTS:
            layout = default_layout_seq[idx % len(default_layout_seq)]

        fit = clean_str(raw_s.get("fit") or "cover").lower()
        if fit not in ("cover", "contain"):
            fit = "cover"

        raw_callouts = ov.get("callouts") if isinstance(ov.get("callouts"), list) else raw_s.get("callouts")
        callouts: list[dict] = []
        if isinstance(raw_callouts, list):
            for c_idx, c in enumerate(raw_callouts[:3]):
                if isinstance(c, dict):
                    lbl = pick_localized_text(c.get("label"), lang)
                    sub = pick_localized_text(c.get("detail") or c.get("value"), lang)
                    side = clean_str(c.get("side") or ("left" if c_idx % 2 == 0 else "right")).lower()
                    if side not in ("left", "right"):
                        side = "left" if c_idx % 2 == 0 else "right"
                    if lbl:
                        callouts.append({"label": lbl, "detail": sub, "side": side})
                elif isinstance(c, str) and c.strip():
                    callouts.append({"label": c.strip(), "detail": "", "side": "left" if c_idx % 2 == 0 else "right"})

        raw_bullets = ov.get("bullets") if isinstance(ov.get("bullets"), list) else raw_s.get("bullets")
        bullets: list[str] = []
        if isinstance(raw_bullets, list):
            for b in raw_bullets[:3]:
                bt = pick_localized_text(b, lang)
                if bt:
                    bullets.append(bt)

        raw_metrics = ov.get("metrics") if isinstance(ov.get("metrics"), list) else raw_s.get("metrics")
        metrics: list[dict] = []
        if isinstance(raw_metrics, list):
            for m in raw_metrics[:3]:
                if isinstance(m, dict):
                    mv = pick_localized_text(m.get("value"), lang)
                    ml = pick_localized_text(m.get("label"), lang)
                    if mv or ml:
                        metrics.append({"value": mv, "label": ml})

        screen_slot = clean_str(raw_s.get("screenshot_slot") or f"screen_{sid}")
        secondary_slot = clean_str(raw_s.get("secondary_screenshot_slot") or "")

        resolved_slides.append({
            "id": sid,
            "index": idx + 1,
            "layout": layout,
            "eyebrow": clean_str(ov.get("eyebrow")) or pick_localized_text(raw_s.get("eyebrow"), lang),
            "headline": clean_str(ov.get("headline")) or pick_localized_text(raw_s.get("headline"), lang),
            "subheadline": clean_str(ov.get("subheadline")) or pick_localized_text(raw_s.get("subheadline"), lang),
            "badge": clean_str(ov.get("badge")) or pick_localized_text(raw_s.get("badge"), lang),
            "caption": clean_str(ov.get("caption")) or pick_localized_text(raw_s.get("caption"), lang),
            "callouts": callouts,
            "bullets": bullets,
            "metrics": metrics,
            "screenshot_slot": screen_slot,
            "secondary_screenshot_slot": secondary_slot,
            "fit": fit,
            "tilt": clean_str(raw_s.get("tilt") or "none").lower(),
            "device_frame": clean_str(raw_s.get("device_frame") or raw_brief.get("device_frame") or "dynamic-island").lower(),
            "show_on_tablet": bool(raw_s.get("show_on_tablet", False)),
        })

    # Optional dedicated tablet slides
    loc_tab_raw = loc.get("tablet_slides")
    loc_tab_map: dict[str, dict] = {}
    if isinstance(loc_tab_raw, dict):
        for k, v in loc_tab_raw.items():
            if isinstance(v, dict):
                loc_tab_map[str(k)] = v
    elif isinstance(loc_tab_raw, list):
        for i, item in enumerate(loc_tab_raw):
            if isinstance(item, dict):
                loc_tab_map[normalize_slide_id(item.get("id"), i)] = item

    base_tablet = raw_brief.get("tablet_slides") if isinstance(raw_brief.get("tablet_slides"), list) else []
    resolved_tablet: list[dict] = []
    for idx, raw_t in enumerate(base_tablet[:4]):
        if not isinstance(raw_t, dict):
            continue
        tid = normalize_slide_id(raw_t.get("id"), idx)
        ov = loc_tab_map.get(tid) or {}
        raw_chips = ov.get("chips") if isinstance(ov.get("chips"), list) else raw_t.get("chips")
        chips = [pick_localized_text(c, lang) for c in (raw_chips or [])[:4] if pick_localized_text(c, lang)]
        fit = clean_str(raw_t.get("fit") or "cover").lower()
        if fit not in ("cover", "contain"):
            fit = "cover"
        resolved_tablet.append({
            "id": tid,
            "index": idx + 1,
            "eyebrow": clean_str(ov.get("eyebrow")) or pick_localized_text(raw_t.get("eyebrow"), lang),
            "headline": clean_str(ov.get("headline")) or pick_localized_text(raw_t.get("headline"), lang),
            "subheadline": clean_str(ov.get("subheadline")) or pick_localized_text(raw_t.get("subheadline"), lang),
            "chips": chips,
            "screenshot_slot": clean_str(raw_t.get("screenshot_slot") or f"tablet_{tid}"),
            "fit": fit,
        })

    if not resolved_tablet and resolved_slides:
        flagged = [s for s in resolved_slides if s.get("show_on_tablet")] or resolved_slides[:2]
        for idx, s in enumerate(flagged[:2]):
            resolved_tablet.append({
                "id": f"t{idx + 1:02d}",
                "index": idx + 1,
                "eyebrow": s["eyebrow"] or category,
                "headline": s["headline"],
                "subheadline": s["subheadline"],
                "chips": [c["label"] for c in s["callouts"][:3]] or s["bullets"][:3],
                "screenshot_slot": s["screenshot_slot"],
                "fit": s["fit"],
            })

    if not feature_headline and resolved_slides:
        feature_headline = resolved_slides[0]["headline"]
    if not feature_subheadline and resolved_slides:
        feature_subheadline = tagline or resolved_slides[0]["subheadline"]
    if not share_headline:
        share_headline = feature_headline or app_name
    if not share_subheadline:
        share_subheadline = feature_subheadline or tagline

    return {
        "lang": lang,
        "app_name": app_name,
        "developer": developer,
        "category": category,
        "tagline": tagline,
        "trust_badge": trust_badge,
        "verified_rating_source": clean_str(raw_brief.get("verified_rating_source")),
        "feature_headline": feature_headline,
        "feature_subheadline": feature_subheadline,
        "share_headline": share_headline,
        "share_subheadline": share_subheadline,
        "availability": availability,
        "device_frame": clean_str(raw_brief.get("device_frame") or "dynamic-island").lower(),
        "feature_screenshot_slot": clean_str(
            raw_brief.get("feature_screenshot_slot")
            or (resolved_slides[0]["screenshot_slot"] if resolved_slides else "screen_01")
        ),
        "share_secondary_slot": clean_str(
            raw_brief.get("share_secondary_slot")
            or (resolved_slides[1]["screenshot_slot"] if len(resolved_slides) > 1 else "")
        ),
        "slides": resolved_slides,
        "tablet_slides": resolved_tablet,
    }
