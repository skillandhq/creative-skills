"""Style tokens for the Seventies Warm scene mood images: palettes, canvases, type roles, labels."""

from __future__ import annotations

SUPPORTED_LANGS = ("en", "zh", "ja", "ko")
SUPPORTED_MOODS = ("mustard-sun", "tangerine-glow", "cocoa-dusk")
SUPPORTED_SCENES = ("sun-halo", "rainbow-arc", "wave-band", "arch-stage")
SUPPORTED_RATIOS = ("1x1", "4x5", "3x4", "16x9")
SUPPORTED_COPY = ("on", "off")
SUPPORTED_USAGE = ("secondary", "main")
SUPPORTED_COMPLIANCE = ("strict", "warn")
MAX_IMAGES_PER_JOB = 16
RESPONSE_BUDGET_BYTES = 236000

CANVAS = {
    "1x1": (1600, 1600),
    "4x5": (1600, 2000),
    "3x4": (1500, 2000),
    "16x9": (1920, 1080),
}

# field = wall colour, floor = tabletop, bands = stripe run from outside to inside,
# sun = innermost disc or window, ink = small text, head = headline, trim = thin tabletop lines.
MOODS = {
    "mustard-sun": {
        "name": {"en": "Mustard Sun", "zh": "芥末日光", "ja": "マスタード・サン", "ko": "머스터드 선"},
        "field": "#E8AE35", "floor": "#C4791C", "floor_edge": "#F6E7C8",
        "bands": ["#56260F", "#A93A17", "#DD6A22", "#F3C55B", "#F6E7C8"],
        "sun": "#F8ECCF", "ink": "#3F1C0A", "head": "#4A2110", "pill_bg": "#4A2110", "pill_ink": "#F8ECCF",
        "shadow": "58,24,6", "grain": "0.20 0.09 0.03",
    },
    "tangerine-glow": {
        "name": {"en": "Tangerine Glow", "zh": "橘色暖晖", "ja": "タンジェリン・グロウ", "ko": "탠저린 글로우"},
        "field": "#DC6426", "floor": "#A83C14", "floor_edge": "#F3C55B",
        "bands": ["#4E210D", "#8E2F12", "#F0B43A", "#F6E7C8", "#F3C55B"],
        "sun": "#F8E6BF", "ink": "#2B0F04", "head": "#FFF1D6", "pill_bg": "#FFF1D6", "pill_ink": "#5A220C",
        "shadow": "48,16,4", "grain": "0.18 0.06 0.02",
    },
    "cocoa-dusk": {
        "name": {"en": "Cocoa Dusk", "zh": "可可暮色", "ja": "ココア・ダスク", "ko": "코코아 더스크"},
        "field": "#43220F", "floor": "#2B140A", "floor_edge": "#DD6A22",
        "bands": ["#A93A17", "#DD6A22", "#EDB03A", "#F6E7C8", "#C4791C"],
        "sun": "#F3C55B", "ink": "#F6E7C8", "head": "#F8D987", "pill_bg": "#EDB03A", "pill_ink": "#3A1A0A",
        "shadow": "12,4,0", "grain": "0.95 0.75 0.5",
    },
}

SCENE_NAMES = {
    "sun-halo": {"en": "Sun Halo", "zh": "日晕同心圆", "ja": "サンハロー", "ko": "선 헤일로"},
    "rainbow-arc": {"en": "Rainbow Arc", "zh": "彩虹弧带", "ja": "レインボーアーチ", "ko": "레인보우 아치"},
    "wave-band": {"en": "Wave Band", "zh": "波浪条纹", "ja": "ウェーブバンド", "ko": "웨이브 밴드"},
    "arch-stage": {"en": "Arch Stage", "zh": "拱门展台", "ja": "アーチステージ", "ko": "아치 스테이지"},
}

# Suggested placement per ratio, used in the audit report only.
RATIO_USE = {
    "1x1": {"en": "listing gallery, slots 2 and later; feed posts", "zh": "商品副图第 2 张起、信息流方图",
            "ja": "商品サブ画像 (2 枚目以降)、フィード投稿", "ko": "상품 추가 이미지 (2번째부터), 피드 게시물"},
    "4x5": {"en": "portrait feed posts and ads", "zh": "竖版信息流与广告位",
            "ja": "縦型フィード投稿と広告", "ko": "세로형 피드 게시물과 광고"},
    "3x4": {"en": "portrait listing detail and notes covers", "zh": "竖版详情首屏与笔记封面",
            "ja": "縦型の商品詳細とノート表紙", "ko": "세로형 상세 페이지와 노트 커버"},
    "16x9": {"en": "store banners, article headers, slides", "zh": "店铺横幅、文章头图与幻灯片",
             "ja": "ストアバナー、記事ヘッダー、スライド", "ko": "스토어 배너, 글 머리 이미지, 슬라이드"},
}

AI_LABEL = {
    "en": "AI-generated scene \u00b7 product photo is real",
    "zh": "场景由 AI 生成 \u00b7 商品为实拍",
    "ja": "背景は AI 生成 \u00b7 商品は実写",
    "ko": "배경은 AI 생성 \u00b7 제품은 실사",
}

# Mood chosen from the audience line when the mood option is "auto".
AUDIENCE_MOOD_HINTS = (
    ("cocoa-dusk", ("evening", "night", "cozy", "cosy", "winter", "gift", "夜", "晚", "冬", "礼", "围炉", "温暖",
                    "夜", "冬", "ギフト", "贈", "밤", "저녁", "겨울", "선물")),
    ("mustard-sun", ("camp", "outdoor", "van", "hike", "picnic", "morning", "sun", "露营", "户外", "野餐", "早晨", "清晨",
                     "キャンプ", "アウトドア", "朝", "ピクニック", "캠핑", "아웃도어", "아침", "피크닉")),
    ("tangerine-glow", ("student", "young", "party", "retro", "vintage", "music", "学生", "年轻", "复古", "派对", "音乐",
                        "学生", "レトロ", "若", "音楽", "학생", "레트로", "젊", "음악")),
)

FONT_STACKS = {
    "en": {"display": "'sv-disp','sv-body',sans-serif", "body": "'sv-body',sans-serif"},
    "zh": {"display": "'sv-disp','sv-cjkd','sv-cjk',sans-serif", "body": "'sv-body','sv-cjk',sans-serif"},
    "ja": {"display": "'sv-disp','sv-cjkd','sv-cjk',sans-serif", "body": "'sv-body','sv-cjk',sans-serif"},
    "ko": {"display": "'sv-disp','sv-cjkd','sv-cjk',sans-serif", "body": "'sv-body','sv-cjk',sans-serif"},
}


def _channel(value: int) -> float:
    c = value / 255.0
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hex_colour: str) -> float:
    h = hex_colour.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return 0.2126 * _channel(r) + 0.7152 * _channel(g) + 0.0722 * _channel(b)


def contrast(a: str, b: str) -> float:
    la, lb = luminance(a), luminance(b)
    hi, lo = (la, lb) if la >= lb else (lb, la)
    return round((hi + 0.05) / (lo + 0.05), 2)
