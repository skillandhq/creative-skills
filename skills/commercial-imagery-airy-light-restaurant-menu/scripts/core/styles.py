"""Curated Japanese Airy Light Minimal palettes, WCAG >= 4.5:1 guard, 4-lang UI copy & allergens (pure Python)."""

from __future__ import annotations

import re
from typing import Any

SUPPORTED_LANGS = ("en", "zh", "ja", "ko")
PALETTE_NAMES = ("washi-matcha", "shio-cerulean", "kinako-sand")
MOTIF_NAMES = ("ceramic-bowl", "matcha-whisk", "seasonal-leaf")
DEFAULT_FORMATS = ("board-16x9", "print-a4", "mobile-3x4", "stand-a5")
ALL_FORMATS = ("board-16x9", "print-a4", "mobile-3x4", "stand-a5", "print-a3")

HEX_COLOR_RE = re.compile(r"^#?([0-9A-Fa-f]{6})$")

CURRENCIES: dict[str, tuple[str, int]] = {
    "USD": ("$", 2),
    "CNY": ("¥", 2),
    "EUR": ("€", 2),
    "GBP": ("£", 2),
    "JPY": ("¥", 0),
    "KRW": ("₩", 0),
    "HKD": ("HK$", 2),
    "TWD": ("NT$", 0),
    "SGD": ("S$", 2),
}

SYMBOL_TO_CURRENCIES: dict[str, set[str]] = {
    "$": {"USD", "HKD", "TWD", "SGD"},
    "US$": {"USD"},
    "HK$": {"HKD"},
    "NT$": {"TWD"},
    "S$": {"SGD"},
    "¥": {"CNY", "JPY"},
    "￥": {"CNY", "JPY"},
    "CN¥": {"CNY"},
    "元": {"CNY"},
    "円": {"JPY"},
    "€": {"EUR"},
    "£": {"GBP"},
    "₩": {"KRW"},
    "원": {"KRW"},
}

PALETTES: dict[str, dict[str, Any]] = {
    "washi-matcha": {
        "id": "washi-matcha",
        "name": {
            "en": "Washi & Matcha",
            "zh": "和纸抹茶",
            "ja": "和紙・抹茶",
            "ko": "와시 말차",
        },
        "bg_base": "#FAF9F6",
        "bg_soft": "#F3F2EC",
        "surface": "#FDFCF9",
        "surface_alt": "#EEF2EE",
        "ink": "#242926",
        "ink_muted": "#5A615C",
        "ink_dim": "#5E6660",
        "accent": "#4E6B58",
        "accent_soft": "rgba(78, 107, 88, 0.08)",
        "accent_border": "rgba(78, 107, 88, 0.34)",
        "border": "#DCE2DC",
        "border_strong": "#B6C1B8",
        "badge_bg": "#EBF0EC",
        "badge_fg": "#344C3D",
        "crop_mark": "#242926",
        "cmyk_hint": {
            "en": "Washi White C1 M1 Y4 K0; Sumi Ink C68 M60 Y62 K72 (or K90 for clean hairline text); Matcha Accent C56 M26 Y48 K16. Uncoated paper absorbs ink slightly—request a wet press proof.",
            "zh": "和纸暖白底约 C1 M1 Y4 K0；炭墨主文建议 K90 或四色墨 C68 M60 Y62 K72；抹茶绿点缀约 C56 M26 Y48 K16。非涂布艺术纸吸墨后饱和度略降，大货前请先打样校色。",
            "ja": "和紙白地 C1 M1 Y4 K0、墨色本文 K90（または C68 M60 Y62 K72）、抹茶アクセント C56 M26 Y48 K16。非塗工紙はインキが沈みやすいため本刷り前に色校正を推奨します。",
            "ko": "와시 화이트 C1 M1 Y4 K0, 스미 잉크 K90(또는 C68 M60 Y62 K72), 말차 포인트 C56 M26 Y48 K16. 비도공지는 잉크 흡수로 채도가 낮아질 수 있어 인쇄 전 교정을 권장합니다.",
        },
        "paper_note": {
            "en": "160–240 gsm uncoated Japanese washi, Takeo Tant, or warm cotton rag stock preserves luminous paper air and whisper-thin 0.75 pt hairlines without glare.",
            "zh": "推荐使用 160–240 g 非涂布日式和纸、竹尾棉柔纸或蛋壳纹艺术纸，保留清透留白呼吸感与 0.75 pt 纤细发丝线，避免高光铜版纸反光。",
            "ja": "160〜240 gsm の非塗工和紙・竹尾タント・アラベールなどマット紙を推奨。繊細な 0.75 pt 罫線と清透な余白が映えます。",
            "ko": "160–240 gsm 비도공 와시지·코튼지·반누보 등 무광 용지를 권장합니다. 0.75 pt 헤어라인과 여백의 맑은 질감을 살릴 수 있습니다.",
        },
    },
    "shio-cerulean": {
        "id": "shio-cerulean",
        "name": {
            "en": "Shio & Cerulean",
            "zh": "海盐晴蓝",
            "ja": "海塩・晴藍",
            "ko": "시오 세룰리안",
        },
        "bg_base": "#F7F9FB",
        "bg_soft": "#EEF3F7",
        "surface": "#FBFDFF",
        "surface_alt": "#E9F0F6",
        "ink": "#1F2A37",
        "ink_muted": "#4E5E70",
        "ink_dim": "#546578",
        "accent": "#3B6B8A",
        "accent_soft": "rgba(59, 107, 138, 0.08)",
        "accent_border": "rgba(59, 107, 138, 0.34)",
        "border": "#D6E0E9",
        "border_strong": "#A9BACB",
        "badge_bg": "#E6EFF6",
        "badge_fg": "#254962",
        "crop_mark": "#1F2A37",
        "cmyk_hint": {
            "en": "Sea-Salt Mist C3 M1 Y0 K0; Indigo-Slate Ink C76 M62 Y48 K58; Porcelain Blue Accent C70 M32 Y14 K8. Avoid optical brighteners that shift cerulean cool in warm dining lighting.",
            "zh": "海盐浅雾底约 C3 M1 Y0 K0；靛青炭墨 C76 M62 Y48 K58；晴瓷蓝点缀 C70 M32 Y14 K8。餐厅暖光下冷蓝容易显灰，建议印刷前打样确认冷暖平衡。",
            "ja": "海塩ミスト C3 M1 Y0 K0、藍墨 C76 M62 Y48 K58、晴藍アクセント C70 M32 Y14 K8。暖色照明の店内では青みが沈みやすいため事前校正を推奨します。",
            "ko": "씨솔트 미스트 C3 M1 Y0 K0, 인디고 슬레이트 C76 M62 Y48 K58, 세룰리안 블루 C70 M32 Y14 K8. 매장 전구색 조명에서 색감이 달라 보일 수 있으니 시안 교정을 권장합니다.",
        },
        "paper_note": {
            "en": "180–240 gsm natural white matte art paper or smooth snow-white uncoated stock emphasizes sea-salt clarity and porcelain-blue hairline precision.",
            "zh": "推荐使用 180–240 g 自然白哑光艺术纸或细腻雪白非涂布纸，凸显海盐清透底色与晴瓷蓝纤细分割线。",
            "ja": "180〜240 gsm のナチュラルホワイト非塗工紙（ヴァンヌーボ・b7トラネクスト等）で透明感のある青と余白を引き立てます。",
            "ko": "180–240 gsm 내추럴 화이트 비도공지나 부드러운 무광 아트지로 청량한 세룰리안 블루와 여백을 강조하세요.",
        },
    },
    "kinako-sand": {
        "id": "kinako-sand",
        "name": {
            "en": "Kinako & Sand",
            "zh": "黄豆暖砂",
            "ja": "きなこ・砂色",
            "ko": "키나코 샌드",
        },
        "bg_base": "#FBF8F3",
        "bg_soft": "#F3ECE2",
        "surface": "#FEFCF8",
        "surface_alt": "#F2E9DF",
        "ink": "#2D251E",
        "ink_muted": "#615449",
        "ink_dim": "#685A4F",
        "accent": "#8A5A44",
        "accent_soft": "rgba(138, 90, 68, 0.08)",
        "accent_border": "rgba(138, 90, 68, 0.34)",
        "border": "#E3D9CD",
        "border_strong": "#C4B4A2",
        "badge_bg": "#F3E9E1",
        "badge_fg": "#69412F",
        "crop_mark": "#2D251E",
        "cmyk_hint": {
            "en": "Sunlit Linen C1 M3 Y7 K0; Roasted Umber Ink C52 M64 Y72 K68; Hinoki Terracotta C22 M54 Y64 K18. Warm neutral grays can shift magenta on digital presses—verify neutral balance on proof.",
            "zh": "暖麻纸底约 C1 M3 Y7 K0；焙茶深棕墨 C52 M64 Y72 K68；桧木陶土点缀 C22 M54 Y64 K18。暖灰与陶土色在数码快印中易偏红，印前建议核对打样。",
            "ja": "生成りリネン C1 M3 Y7 K0、焙じ茶インク C52 M64 Y72 K68、檜テラコッタ C22 M54 Y64 K18。暖色グレーは赤みに寄りやすいため印刷前校正を推奨します。",
            "ko": "선릿 리넨 C1 M3 Y7 K0, 로스티드 엄버 C52 M64 Y72 K68, 히노키 테라코타 C22 M54 Y64 K18. 따뜻한 중성 톤은 디지털 인쇄 시 붉게 틀어질 수 있어 교정 확인을 권장합니다.",
        },
        "paper_note": {
            "en": "180–250 gsm unbleached linen-textured paper, bamboo-blend stock, or warm kraft-cream uncoated paper complements roasted umber and hinoki terracotta.",
            "zh": "推荐使用 180–250 g 本色亚麻纹纸、竹浆非涂布纸或暖米色特种纸，与焙茶深棕文字及桧木陶土细线相得益彰。",
            "ja": "180〜250 gsm の生成りリネン紙・竹尾竹はだGAなど温かみのある非塗工紙が焙じ茶色と檜テラコッタに調和します。",
            "ko": "180–250 gsm 미표백 리넨지·대나무 펄프지·따뜻한 크림색 비도공지를 사용하면 구운 엄버 잉크와 조화롭습니다.",
        },
    },
}

FORMATS: dict[str, dict[str, Any]] = {
    "board-16x9": {
        "width": 1920,
        "height": 1080,
        "png": "board-16x9.png",
        "pdf": None,
        "safe": "44 56 44 56",
        "label": {
            "en": "16:9 Digital Menu Board",
            "zh": "16:9 横屏水牌总览",
            "ja": "16:9 カウンターメニューボード",
            "ko": "16:9 디지털 메뉴 보드",
        },
    },
    "print-a4": {
        "width": 1200,
        "height": 1684,
        "png": "print-a4-preview.png",
        "pdf": "print-a4.pdf",
        "trim_mm": (210, 297),
        "bleed_mm": 3,
        "safe": "56 56 56 56",
        "label": {
            "en": "A4 Print Main Menu PDF",
            "zh": "A4 打印主菜单 PDF",
            "ja": "A4 印刷用メインメニュー PDF",
            "ko": "A4 인쇄용 메인 메뉴 PDF",
        },
    },
    "mobile-3x4": {
        "width": 1200,
        "height": 1600,
        "png": "mobile-3x4.png",
        "pdf": None,
        "safe": "48 48 48 48",
        "label": {
            "en": "3:4 Mobile Ordering Card",
            "zh": "3:4 手机点单菜单卡",
            "ja": "3:4 モバイルメニューカード",
            "ko": "3:4 모바일 주문 카드",
        },
    },
    "stand-a5": {
        "width": 1100,
        "height": 1556,
        "png": "stand-a5-preview.png",
        "pdf": "stand-a5.pdf",
        "trim_mm": (148, 210),
        "bleed_mm": 3,
        "safe": "52 52 52 52",
        "label": {
            "en": "A5 Tabletop Stand PDF",
            "zh": "A5 桌面立牌菜单 PDF",
            "ja": "A5 卓上スタンドメニュー PDF",
            "ko": "A5 테이블 스탠드 메뉴 PDF",
        },
    },
    "print-a3": {
        "width": 1688,
        "height": 1200,
        "png": "print-a3-preview.png",
        "pdf": "print-a3.pdf",
        "trim_mm": (420, 297),
        "bleed_mm": 3,
        "safe": "52 52 52 52",
        "label": {
            "en": "A3 Landscape Bi-Fold Spread PDF",
            "zh": "A3 横版对折展开菜单 PDF",
            "ja": "A3 見開き二つ折りメニュー PDF",
            "ko": "A3 가로 접지 펼침 메뉴 PDF",
        },
    },
}

ALLERGENS: dict[str, dict[str, Any]] = {
    "peanuts": {
        "code": "PN", "eu": "5",
        "en": "Peanuts", "zh": "花生", "ja": "落花生", "ko": "땅콩",
        "aliases": ["peanut", "peanuts", "花生", "落花生", "ピーナッツ", "땅콩"],
    },
    "tree_nuts": {
        "code": "TN", "eu": "8",
        "en": "Tree Nuts", "zh": "坚果", "ja": "くるみ・木の実", "ko": "견과류",
        "aliases": ["nuts", "tree_nuts", "tree nuts", "nut", "walnut", "almond", "cashew", "pine_nut", "坚果", "核桃", "杏仁", "腰果", "くるみ", "アーモンド", "木の実", "견과", "견과류", "호두", "아몬드"],
    },
    "gluten": {
        "code": "GL", "eu": "1",
        "en": "Wheat / Gluten", "zh": "小麦/麸质", "ja": "小麦", "ko": "밀/글루텐",
        "aliases": ["gluten", "wheat", "麸质", "小麦", "面筋", "小麦・グルテン", "밀", "글루텐"],
    },
    "buckwheat": {
        "code": "BW", "eu": "1",
        "en": "Buckwheat", "zh": "荞麦", "ja": "そば", "ko": "메밀",
        "aliases": ["buckwheat", "soba", "荞麦", "そば", "蕎麦", "메밀"],
    },
    "shellfish": {
        "code": "SH", "eu": "2",
        "en": "Shellfish", "zh": "甲壳类", "ja": "えび・かに", "ko": "갑각류",
        "aliases": ["shellfish", "crustacean", "shrimp", "crab", "prawn", "甲壳类", "虾", "蟹", "贝类", "えび", "かに", "甲殻類", "갑각류", "새우", "게"],
    },
    "fish": {
        "code": "F", "eu": "4",
        "en": "Fish", "zh": "鱼类", "ja": "魚類", "ko": "생선",
        "aliases": ["fish", "鱼", "鱼类", "魚", "魚類", "생선", "어류"],
    },
    "dairy": {
        "code": "M", "eu": "7",
        "en": "Dairy", "zh": "乳制品", "ja": "乳成分", "ko": "우유/유제품",
        "aliases": ["dairy", "milk", "cream", "butter", "cheese", "乳制品", "奶", "牛奶", "乳", "乳成分", "牛乳", "우유", "유제품"],
    },
    "eggs": {
        "code": "E", "eu": "3",
        "en": "Eggs", "zh": "蛋类", "ja": "卵", "ko": "난류",
        "aliases": ["egg", "eggs", "蛋", "蛋类", "鸡蛋", "卵", "계란", "난류", "달걀"],
    },
    "soy": {
        "code": "SO", "eu": "6",
        "en": "Soy", "zh": "大豆", "ja": "大豆", "ko": "대두",
        "aliases": ["soy", "soya", "soybean", "tofu", "大豆", "黄豆", "豆制品", "대두", "콩"],
    },
    "sesame": {
        "code": "SE", "eu": "11",
        "en": "Sesame", "zh": "芝麻", "ja": "ごま", "ko": "참깨",
        "aliases": ["sesame", "芝麻", "ごま", "胡麻", "참깨"],
    },
    "celery": {
        "code": "CE", "eu": "9",
        "en": "Celery", "zh": "芹菜", "ja": "セロリ", "ko": "셀러리",
        "aliases": ["celery", "芹菜", "セロリ", "셀러리"],
    },
    "mustard": {
        "code": "MU", "eu": "10",
        "en": "Mustard", "zh": "芥末", "ja": "マスタード", "ko": "겨자",
        "aliases": ["mustard", "芥末", "マスタード", "からし", "겨자"],
    },
    "sulfites": {
        "code": "SU", "eu": "12",
        "en": "Sulfites", "zh": "亚硫酸盐", "ja": "亜硫酸塩", "ko": "아황산류",
        "aliases": ["sulfite", "sulfites", "sulphite", "sulphites", "亚硫酸盐", "亜硫酸塩", "아황산류"],
    },
}

SPICE_LABELS: dict[str, dict[int, str]] = {
    "en": {0: "", 1: "Mild", 2: "Medium", 3: "Spicy"},
    "zh": {0: "", 1: "微辣", 2: "中辣", 3: "辛辣"},
    "ja": {0: "", 1: "ピリ辛", 2: "中辛", 3: "辛口"},
    "ko": {0: "", 1: "순한 매운맛", 2: "중간 매운맛", 3: "매운맛"},
}

TAG_LABELS: dict[str, dict[str, str]] = {
    "signature": {"en": "House Pick", "zh": "店主荐", "ja": "おすすめ", "ko": "시그니처"},
    "seasonal": {"en": "Seasonal", "zh": "旬味", "ja": "旬の逸品", "ko": "제철"},
    "new": {"en": "New", "zh": "新味", "ja": "新作", "ko": "신메뉴"},
    "vegetarian": {"en": "Vegetarian", "zh": "蔬食", "ja": "菜食", "ko": "채식"},
    "vegan": {"en": "Plant-Based", "zh": "纯素", "ja": "プラントベース", "ko": "비건"},
}

CHAPTER_NUMERALS_CJK = ("壱", "弐", "参", "肆", "伍", "陸", "漆", "捌")

UI_COPY: dict[str, dict[str, str]] = {
    "en": {
        "default_menu_title": "Seasonal Table Menu",
        "default_season": "SEASONAL EDITION",
        "combo_heading": "Curated Tasting Set",
        "regular_prefix": "A la carte",
        "save_prefix": "Save",
        "highlights_heading": "Seasonal Highlights",
        "allergen_prefix": "Allergens: ",
        "allergen_tail": " · Please inform our team of any allergies before ordering",
        "allergen_empty": "Allergen Notice: Please inform our team of any food allergies before ordering.",
        "table_note": "Prices verified in exact currency",
    },
    "zh": {
        "default_menu_title": "时令清味菜单",
        "default_season": "旬味 · 四季餐桌",
        "combo_heading": "主厨时令套餐",
        "regular_prefix": "单点合计数",
        "save_prefix": "立省",
        "highlights_heading": "当季精选推荐",
        "allergen_prefix": "过敏原图例：",
        "allergen_tail": " · 如有忌口或过敏请点单前告知门店",
        "allergen_empty": "过敏原提示：本单未标明常见过敏原，如有食物过敏请提前告知门店。",
        "table_note": "价格均以精确数值核对",
    },
    "ja": {
        "default_menu_title": "季節のお品書き",
        "default_season": "旬味・季節の献立",
        "combo_heading": "季節のおまかせセット",
        "regular_prefix": "単品合計",
        "save_prefix": "お得",
        "highlights_heading": "本日のおすすめ",
        "allergen_prefix": "アレルゲン表記：",
        "allergen_tail": " · アレルギーをお持ちの方はご注文前にお知らせください",
        "allergen_empty": "アレルゲン案内：食物アレルギーをお持ちの方は事前にお申し付けください。",
        "table_note": "表示価格はすべて確認済みです",
    },
    "ko": {
        "default_menu_title": "계절 테이블 메뉴",
        "default_season": "제철 다이닝 에디션",
        "combo_heading": "셰프 테이스팅 세트",
        "regular_prefix": "단품 합계",
        "save_prefix": "절약",
        "highlights_heading": "오늘의 제철 추천",
        "allergen_prefix": "알레르기 안내: ",
        "allergen_tail": " · 알레르기가 있으신 분은 주문 전 말씀해 주세요",
        "allergen_empty": "알레르기 안내: 식품 알레르기가 있으신 분은 주문 전 직원에게 알려주세요.",
        "table_note": "모든 가격은 정확하게 검수되었습니다",
    },
}


def normalize_hex(raw: str) -> str | None:
    if not raw or not isinstance(raw, str):
        return None
    m = HEX_COLOR_RE.match(raw.strip())
    if not m:
        return None
    return "#" + m.group(1).upper()


def hex_to_rgb(hx: str) -> tuple[int, int, int]:
    h = hx.lstrip("#")
    if len(h) != 6:
        return (36, 41, 38)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_to_hex(r: float, g: float, b: float) -> str:
    return "#{:02X}{:02X}{:02X}".format(
        max(0, min(255, int(round(r)))),
        max(0, min(255, int(round(g)))),
        max(0, min(255, int(round(b)))),
    )


def relative_luminance(rgb: tuple[int, int, int]) -> float:
    vals = []
    for c in rgb:
        s = c / 255.0
        vals.append(s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4)
    return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]


def contrast_ratio(fg: str, bg: str) -> float:
    l1 = relative_luminance(hex_to_rgb(fg))
    l2 = relative_luminance(hex_to_rgb(bg))
    hi, lo = (l1, l2) if l1 >= l2 else (l2, l1)
    return round((hi + 0.05) / (lo + 0.05), 2)


def _darken_until_wcag(hx: str, bg: str, min_ratio: float = 4.6) -> tuple[str, bool]:
    """Ensure accent color reaches WCAG AA (>= 4.5:1) on light airy paper base."""
    if contrast_ratio(hx, bg) >= min_ratio:
        return hx, False
    r, g, b = hex_to_rgb(hx)
    for step in range(1, 40):
        factor = max(0.12, 1.0 - step * 0.025)
        cand = rgb_to_hex(r * factor, g * factor, b * factor)
        if contrast_ratio(cand, bg) >= min_ratio:
            return cand, True
    return "#2B3D32", True


def resolve_palette(palette_id: str, accent_override: str = "") -> tuple[dict[str, Any], dict[str, Any]]:
    pid = palette_id if palette_id in PALETTES else "washi-matcha"
    pal = dict(PALETTES[pid])
    accent_info: dict[str, Any] = {
        "requested": accent_override or "",
        "applied": pal["accent"],
        "auto_adjusted": False,
    }
    if accent_override:
        norm = normalize_hex(accent_override)
        if norm:
            guarded, adjusted = _darken_until_wcag(norm, pal["bg_base"], 4.6)
            r, g, b = hex_to_rgb(guarded)
            pal["accent"] = guarded
            pal["accent_soft"] = f"rgba({r}, {g}, {b}, 0.08)"
            pal["accent_border"] = f"rgba({r}, {g}, {b}, 0.34)"
            pal["badge_bg"] = f"rgba({r}, {g}, {b}, 0.10)"
            pal["badge_fg"] = guarded
            accent_info["applied"] = guarded
            accent_info["auto_adjusted"] = adjusted

    contrast_checks = {
        "ink_on_bg": contrast_ratio(pal["ink"], pal["bg_base"]),
        "ink_on_surface": contrast_ratio(pal["ink"], pal["surface"]),
        "muted_on_bg": contrast_ratio(pal["ink_muted"], pal["bg_base"]),
        "accent_on_bg": contrast_ratio(pal["accent"], pal["bg_base"]),
        "badge_fg_on_surface": contrast_ratio(pal["badge_fg"], pal["surface"]),
    }
    contrast_all_pass = (
        contrast_checks["ink_on_bg"] >= 7.0
        and contrast_checks["ink_on_surface"] >= 7.0
        and contrast_checks["muted_on_bg"] >= 4.5
        and contrast_checks["accent_on_bg"] >= 4.5
        and contrast_checks["badge_fg_on_surface"] >= 4.5
    )
    return pal, {
        "palette_id": pid,
        "accent_override": accent_info,
        "checks": contrast_checks,
        "all_pass": contrast_all_pass,
    }
