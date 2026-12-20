"""Tech Dark style tokens: three moods, contrast calibration, type tiers and four-language labels."""

from __future__ import annotations

import re
from typing import Any

SUPPORTED_MOODS = ("cyan-trace", "phosphor-green", "signal-orange")
SUPPORTED_LANGS = ("zh", "en", "ja", "ko")
SUPPORTED_MARKETS = ("cn", "amazon", "rakuten", "coupang")
SUPPORTED_COMPLIANCE = ("strict", "warn")
SUPPORTED_PARTS = ("all", "main", "detail")
SUPPORTED_SIZES = (800, 1200, 1600, 2000)
SUPPORTED_DETAIL_WIDTHS = (750, 790)

BASE = 800          # logical canvas of every 1:1 main image
DETAIL_W = 750      # logical width of the detail long image
PHONE_W = 360       # phone viewport used by the thumbnail pre-check

# Minimum logical font sizes per tier on the 800 px canvas.
# t1 stays readable in a 2-column search grid, t2 in the full-width carousel, t3 after tap-to-zoom.
TIER_MIN = {"t1": 40, "t2": 24, "t3": 16}
# Same idea for the 750 px detail page, which is viewed at half size on a phone.
DETAIL_TIER_MIN = {"t1": 44, "t2": 26, "t3": 22}

MOODS: dict[str, dict[str, Any]] = {
    "cyan-trace": {
        "name": {"zh": "青线示波", "en": "Cyan Trace", "ja": "シアントレース", "ko": "시안 트레이스"},
        "bg": "#07090C", "bg2": "#0C1116", "panel": "#0F151B", "line": "#1F2A33", "line2": "#31414E",
        "ink": "#EAF2F6", "mute": "#93A4B0", "accent": "#3FE0F0", "accent_ink": "#031418",
    },
    "phosphor-green": {
        "name": {"zh": "荧光终端", "en": "Phosphor Green", "ja": "フォスファーグリーン", "ko": "포스퍼 그린"},
        "bg": "#060907", "bg2": "#0A100C", "panel": "#0D1510", "line": "#1C2B22", "line2": "#2E4636",
        "ink": "#E9F4EC", "mute": "#90A698", "accent": "#5CFF8F", "accent_ink": "#03170A",
    },
    "signal-orange": {
        "name": {"zh": "信号橙", "en": "Signal Orange", "ja": "シグナルオレンジ", "ko": "시그널 오렌지"},
        "bg": "#0A0807", "bg2": "#120E0C", "panel": "#17110E", "line": "#2D231D", "line2": "#4A382E",
        "ink": "#F5EFEA", "mute": "#AC9C90", "accent": "#FF7A3D", "accent_ink": "#1C0A02",
    },
}

HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


def _rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _hex(rgb: tuple[float, float, float]) -> str:
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(round(c)))) for c in rgb)


def luminance(hex_color: str) -> float:
    out = []
    for c in _rgb(hex_color):
        s = c / 255.0
        out.append(s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4)
    return 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]


def contrast(a: str, b: str) -> float:
    la, lb = luminance(a), luminance(b)
    hi, lo = (la, lb) if la >= lb else (lb, la)
    return (hi + 0.05) / (lo + 0.05)


def calibrate(color: str, against: str, target: float = 4.5) -> tuple[str, int]:
    """Lighten `color` towards white in 4 % steps until it reaches `target` contrast on a dark ground."""
    r, g, b = _rgb(color)
    steps = 0
    current = _hex((r, g, b))
    while contrast(current, against) < target and steps < 25:
        steps += 1
        k = steps * 0.04
        current = _hex((r + (255 - r) * k, g + (255 - g) * k, b + (255 - b) * k))
    return current, steps


def rgba(hex_color: str, alpha: float) -> str:
    r, g, b = _rgb(hex_color)
    return "rgba(%d,%d,%d,%s)" % (r, g, b, ("%.2f" % alpha).rstrip("0").rstrip("."))


def resolve_theme(mood: str, accent_override: Any) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, str]]]:
    """Return (theme, palette audit, warnings). A custom accent is calibrated to WCAG >= 4.5:1 on the ground."""
    base = dict(MOODS[mood])
    warnings: list[dict[str, str]] = []
    requested = None
    steps = 0
    if isinstance(accent_override, str) and accent_override.strip():
        candidate = accent_override.strip()
        if HEX_RE.match(candidate):
            requested = candidate.upper()
            fixed, steps = calibrate(requested, base["bg"])
            base["accent"] = fixed
            base["accent_ink"] = "#05080A" if luminance(fixed) > 0.3 else "#FFFFFF"
            if steps:
                warnings.append({
                    "code": "ACCENT_CALIBRATED", "field": "accent",
                    "message": "Accent %s was lightened to %s to reach 4.5:1 on the dark ground." % (requested, fixed),
                })
        else:
            warnings.append({"code": "ACCENT_IGNORED", "field": "accent",
                             "message": "Accent must be a #RRGGBB value; the mood accent is used instead."})
    theme = {"id": mood, **base}
    audit = {
        "mood": mood,
        "accent_requested": requested,
        "accent_used": theme["accent"],
        "accent_calibration_steps": steps,
        "contrast_accent_on_bg": round(contrast(theme["accent"], theme["bg"]), 2),
        "contrast_ink_on_bg": round(contrast(theme["ink"], theme["bg"]), 2),
        "contrast_mute_on_bg": round(contrast(theme["mute"], theme["bg"]), 2),
        "contrast_mute_on_panel": round(contrast(theme["mute"], theme["panel"]), 2),
        "wcag_target": 4.5,
    }
    return theme, audit, warnings


LABELS: dict[str, dict[str, str]] = {
    "demo": {"zh": "演示数据", "en": "DEMO DATA", "ja": "デモデータ", "ko": "데모 데이터"},
    "structure": {"zh": "结构标注", "en": "Structure", "ja": "構造ポイント", "ko": "구조 포인트"},
    "feature": {"zh": "核心卖点", "en": "Key feature", "ja": "注目ポイント", "ko": "핵심 포인트"},
    "specs": {"zh": "规格参数", "en": "Specifications", "ja": "製品仕様", "ko": "제품 사양"},
    "package": {"zh": "包装清单", "en": "In the box", "ja": "同梱品", "ko": "구성품"},
    "service": {"zh": "售后服务", "en": "Service", "ja": "サポート", "ko": "서비스"},
    "final": {"zh": "到手价", "en": "You pay", "ja": "お支払い価格", "ko": "최종 혜택가"},
    "list": {"zh": "日常价", "en": "List price", "ja": "通常価格", "ko": "정상가"},
    "coupon": {"zh": "优惠券", "en": "Coupon", "ja": "クーポン", "ko": "쿠폰"},
    "valid": {"zh": "有效期", "en": "Valid", "ja": "有効期間", "ko": "적용 기간"},
    "price": {"zh": "参考售价", "en": "Price", "ja": "販売価格", "ko": "판매가"},
    "width": {"zh": "宽", "en": "W", "ja": "幅", "ko": "가로"},
    "depth": {"zh": "深", "en": "D", "ja": "奥行", "ko": "세로"},
    "height": {"zh": "高", "en": "H", "ja": "高さ", "ko": "높이"},
    "weight": {"zh": "重量", "en": "Weight", "ja": "重量", "ko": "무게"},
    "ai": {"zh": "AI 生成示意图", "en": "AI-generated illustration", "ja": "AI生成イメージ", "ko": "AI 생성 이미지"},
    "source": {"zh": "数据来源", "en": "Source", "ja": "出典", "ko": "출처"},
    "notice": {"zh": "购买须知", "en": "Before you buy", "ja": "ご購入前に", "ko": "구매 전 확인"},
    "notice_1": {
        "zh": "页面参数来自商家提供的规格表，以随机说明书与实物为准。",
        "en": "Figures come from the seller's specification sheet; the manual and the product itself prevail.",
        "ja": "記載の数値は販売者提供の仕様書に基づきます。同梱の説明書と実物を優先します。",
        "ko": "표기 수치는 판매자가 제공한 사양서 기준이며, 동봉 설명서와 실제 제품이 우선합니다.",
    },
    "notice_2": {
        "zh": "因拍摄光线与屏幕显示差异，颜色可能与实物略有不同。",
        "en": "Colours may differ slightly from the product because of lighting and screen settings.",
        "ja": "撮影環境や画面設定により、実物と色味が多少異なる場合があります。",
        "ko": "촬영 조명과 화면 설정에 따라 실제 색상과 다소 차이가 있을 수 있습니다.",
    },
    "overview": {"zh": "产品总览", "en": "Overview", "ja": "製品概要", "ko": "제품 개요"},
    "dimensions": {"zh": "外形尺寸", "en": "Dimensions", "ja": "外形寸法", "ko": "외형 치수"},
    "sheet_title": {"zh": "手机缩略预检", "en": "Mobile thumbnail pre-check", "ja": "スマホ縮小プレビュー検査",
                    "ko": "모바일 썸네일 사전 점검"},
    "sheet_search": {"zh": "搜索结果 · 双列", "en": "Search results · 2 columns", "ja": "検索結果 · 2 列",
                     "ko": "검색 결과 · 2열"},
    "sheet_carousel": {"zh": "商品页首屏 · 轮播", "en": "Listing page · carousel", "ja": "商品ページ · カルーセル",
                       "ko": "상품 페이지 · 캐러셀"},
    "sheet_table": {"zh": "逐张可读性", "en": "Legibility per image", "ja": "画像ごとの可読性", "ko": "이미지별 가독성"},
    "sheet_grid": {"zh": "双列", "en": "Grid", "ja": "2 列", "ko": "2열"},
    "sheet_full": {"zh": "通栏", "en": "Full", "ja": "全幅", "ko": "전폭"},
    "sheet_note": {
        "zh": "缩略图按 360 px 手机视口的实际显示尺寸绘制；主标题在双列缩略图下不小于 8 px，关键卖点在通栏轮播下不小于 10.8 px，细节标注供点开放大后阅读。",
        "en": "Thumbnails are drawn at their real size on a 360 px phone viewport. Headlines stay at 8 px or more in the "
              "2-column grid, key points at 10.8 px or more in the carousel; fine annotations are for tap-to-zoom.",
        "ja": "サムネイルは 360 px のスマホ画面での実表示サイズです。見出しは 2 列表示で 8 px 以上、主要ポイントはカルーセルで 10.8 px 以上、細かな注記は拡大表示用です。",
        "ko": "썸네일은 360 px 휴대폰 화면의 실제 표시 크기입니다. 제목은 2열 목록에서 8 px 이상, 핵심 포인트는 캐러셀에서 10.8 px 이상이며 세부 주석은 확대 보기용입니다.",
    },
    "photo_only": {"zh": "仅实拍", "en": "Photo only", "ja": "写真のみ", "ko": "사진만"},
    "pass": {"zh": "通过", "en": "PASS", "ja": "合格", "ko": "통과"},
}

CARD_TAGS = {
    "structure": "STRUCTURE", "feature": "KEY FEATURE", "specs": "SPEC SHEET", "package": "IN THE BOX",
    "overview": "OVERVIEW", "notice": "NOTICE",
}

CURRENCIES = {"CNY": ("\u00a5", 2), "USD": ("$", 2), "JPY": ("\u00a5", 0), "KRW": ("\u20a9", 0), "EUR": ("\u20ac", 2)}


def label(key: str, lang: str) -> str:
    table = LABELS[key]
    return table.get(lang) or table["en"]
