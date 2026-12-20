"""Style tokens, frames and limits of the Kinetic Type Carousel Video core."""

from __future__ import annotations

SKILL = "short-video-motion-kinetic-type-carousel-video"
PLAN_ID = "VID-080"
VERSION = "0.9.0"

VALID_LANGS = ("en", "zh", "ja", "ko")
VALID_MOODS = ("press", "cobalt", "dusk")
VALID_RATIOS = ("9:16", "4:5", "1:1")
VALID_FPS = (30, 24)

MIN_CARDS = 2
MAX_CARDS = 12
MAX_POINTS = 3
MIN_BPM = 60.0
MAX_BPM = 140.0
DEFAULT_BPM = 100.0
MAX_DURATION = 90.0
MIN_CARD_SECONDS = 1.6
MIN_CUE_GAP = 0.4
RESPONSE_BUDGET = 236000

# Frame, safe zone (px kept clear of platform chrome) and type floors per ratio.
RATIOS = {
    "9:16": {"key": "9x16", "w": 1080, "h": 1920, "safe": {"top": 230, "right": 64, "bottom": 390, "left": 64},
             "point": 48, "meta": 30, "minType": 30},
    "4:5": {"key": "4x5", "w": 1080, "h": 1350, "safe": {"top": 84, "right": 64, "bottom": 100, "left": 64},
            "point": 44, "meta": 28, "minType": 28},
    "1:1": {"key": "1x1", "w": 1080, "h": 1080, "safe": {"top": 64, "right": 64, "bottom": 68, "left": 64},
            "point": 40, "meta": 26, "minType": 26},
}

# One signature style, three moods. Each mood is a cycle of three scene tones:
# bg = field colour, fg = type, em = emphasised word, dim = quiet marks, cut = colour of the wipe panel.
MOODS = {
    "press": {
        "label": {"en": "Press: warm paper, ink, vermilion", "zh": "press：暖纸、墨黑、朱红",
                  "ja": "press：温かい紙色・墨・朱", "ko": "press: 따뜻한 종이색, 먹색, 주홍"},
        "tones": [
            {"bg": "#F1ECE2", "fg": "#17171B", "em": "#D9360F", "dim": "#8C867B"},
            {"bg": "#E8421B", "fg": "#17171B", "em": "#FFF6E8", "dim": "#7A1E0A"},
            {"bg": "#17171B", "fg": "#F1ECE2", "em": "#FF6A45", "dim": "#77736C"},
        ],
    },
    "cobalt": {
        "label": {"en": "Cobalt: off-white, navy, cobalt blue", "zh": "cobalt：米白、深海军蓝、钴蓝",
                  "ja": "cobalt：オフホワイト・ネイビー・コバルト", "ko": "cobalt: 오프화이트, 네이비, 코발트"},
        "tones": [
            {"bg": "#F4F3EF", "fg": "#0E1A3D", "em": "#2347E0", "dim": "#8A90A3"},
            {"bg": "#2347E0", "fg": "#F8F7F2", "em": "#D8CCFF", "dim": "#93A6F5"},
            {"bg": "#0E1A3D", "fg": "#F4F3EF", "em": "#93A8FF", "dim": "#5D6A91"},
        ],
    },
    "dusk": {
        "label": {"en": "Dusk: plum black, shell, peach", "zh": "dusk：梅紫黑、贝壳白、蜜桃橙",
                  "ja": "dusk：プラムブラック・シェル・ピーチ", "ko": "dusk: 플럼 블랙, 셸, 피치"},
        "tones": [
            {"bg": "#1B1420", "fg": "#F3ECE4", "em": "#FF9B6A", "dim": "#75687C"},
            {"bg": "#FF9B6A", "fg": "#1B1420", "em": "#FFF7EE", "dim": "#9C4A22"},
            {"bg": "#F3ECE4", "fg": "#1B1420", "em": "#B8431A", "dim": "#958A80"},
        ],
    },
}

# Font roles. The local shell maps each key to an installed font.
FONT_STACKS = {
    "en": {"display": '"kc-display","Arial Narrow",sans-serif', "em": '"kc-serif",Georgia,serif',
           "text": '"kc-text","Helvetica Neue",Arial,sans-serif'},
    "zh": {"display": '"kc-display","kc-cjk",sans-serif', "em": '"kc-display","kc-cjk",sans-serif',
           "text": '"kc-text","kc-cjk",sans-serif'},
    "ja": {"display": '"kc-display","kc-cjk",sans-serif', "em": '"kc-display","kc-cjk",sans-serif',
           "text": '"kc-text","kc-cjk",sans-serif'},
    "ko": {"display": '"kc-display","kc-cjk",sans-serif', "em": '"kc-display","kc-cjk",sans-serif',
           "text": '"kc-text","kc-cjk",sans-serif'},
}

# Advance widths in 1/100 em for ASCII 32..126, two digits per glyph, in groups of ten glyphs.
_W_DISPLAY = ("20304263467664203737 36442334254746304645 53464644454632264444 44487653484848444348 "
              "49244752455753484847 49465048527250514237 47374445254746464646 31464623234823694646 "
              "46463544314647654846 3839213951")
_W_SERIF = ("22304758548773273939 47543134313754385150 54495445495332325454 54468666606066565365 "
            "70323964548462675667 64506062608862575434 36345454405651455546 33525428284928825552 "
            "52534341345651785652 4935273554")
_W_TEXT = ("20343268578369163232 40492640274557355553 58535349535336314949 49508265626162595661 "
           "64265862577267626059 61595864618862605540 45404651225256535654 38555426255224835456 "
           "56563849375450765249 4635193552")


def _table(packed: str) -> dict:
    digits = packed.replace(" ", "")
    return {chr(32 + i): int(digits[2 * i:2 * i + 2]) / 100.0 for i in range(len(digits) // 2)}


WIDTHS = {"display": _table(_W_DISPLAY), "serif": _table(_W_SERIF), "text": _table(_W_TEXT)}

# Interface words of the documents this core writes.
WORDS = {
    "en": {"card": "Card", "closing": "Closing", "time": "Time", "onScreen": "On screen", "motion": "Motion",
           "image": "Image", "none": "none", "storyboard": "Storyboard", "audit": "Audit report",
           "check": "Check", "result": "Result", "pass": "pass", "note": "note", "captions": "Captions",
           "sourceVoice": "your sentence timestamps", "sourceGrid": "beat grid", "silent": "silent, no music added",
           "wipe": "mask cut-in", "rise": "lines rise through masks", "punch": "scale punch on each cue",
           "tile": "image wipes in between the lines", "drift": "slow push and counter-drift until the cut"},
    "zh": {"card": "卡片", "closing": "结尾", "time": "时间", "onScreen": "画面文字", "motion": "动效",
           "image": "图片", "none": "无", "storyboard": "分镜表", "audit": "审计报告",
           "check": "检查项", "result": "结果", "pass": "通过", "note": "提示", "captions": "字幕",
           "sourceVoice": "你给的逐句时间戳", "sourceGrid": "节拍网格", "silent": "静音，未添加配乐",
           "wipe": "遮罩切入", "rise": "大字从遮罩里升起", "punch": "每句到来时缩放顿一下",
           "tile": "图片在字间擦入", "drift": "缓慢推近与反向位移，直到切镜"},
    "ja": {"card": "カード", "closing": "エンディング", "time": "時間", "onScreen": "画面の文字", "motion": "モーション",
           "image": "画像", "none": "なし", "storyboard": "絵コンテ", "audit": "監査レポート",
           "check": "チェック項目", "result": "結果", "pass": "合格", "note": "注意", "captions": "字幕",
           "sourceVoice": "指定された文ごとのタイムスタンプ", "sourceGrid": "ビートグリッド", "silent": "無音（音楽は追加しません）",
           "wipe": "マスクのカットイン", "rise": "大きな文字がマスクからせり上がる", "punch": "各フレーズでスケールが弾む",
           "tile": "画像が行の間にワイプイン", "drift": "カットまでゆっくり寄りと逆方向の移動"},
    "ko": {"card": "카드", "closing": "엔딩", "time": "시간", "onScreen": "화면 문구", "motion": "모션",
           "image": "이미지", "none": "없음", "storyboard": "스토리보드", "audit": "감사 보고서",
           "check": "점검 항목", "result": "결과", "pass": "통과", "note": "알림", "captions": "자막",
           "sourceVoice": "제공한 문장별 타임스탬프", "sourceGrid": "비트 그리드", "silent": "무음(음악을 추가하지 않음)",
           "wipe": "마스크 컷인", "rise": "큰 글자가 마스크에서 올라옴", "punch": "문장마다 스케일 펀치",
           "tile": "이미지가 줄 사이로 와이프 인", "drift": "컷까지 느린 푸시와 반대 방향 이동"},
}
