"""Short fixed texts in English, Chinese, Japanese and Korean, and language helpers."""

from __future__ import annotations

TEXTS = {
    "continued": {"en": " (cont.)", "zh": "（续）", "zh-TW": "（續）", "ja": "（続き）", "ko": " (계속)"},
    "agenda": {"en": "Agenda", "zh": "目录", "zh-TW": "目錄", "ja": "アジェンダ", "ko": "목차"},
    "thanks": {"en": "Thank you", "zh": "谢谢", "zh-TW": "謝謝", "ja": "ありがとうございました", "ko": "감사합니다"},
    "questions": {"en": "Questions", "zh": "问答", "zh-TW": "問答", "ja": "質疑応答", "ko": "질의응답"},
    "recommended": {"en": "Recommended", "zh": "推荐", "zh-TW": "推薦", "ja": "おすすめ", "ko": "추천"},
    "risk": {"en": "Risk", "zh": "风险", "zh-TW": "風險", "ja": "リスク", "ko": "위험"},
    "watch": {"en": "Watch", "zh": "关注", "zh-TW": "關注", "ja": "注意", "ko": "주의"},
    "on_track": {"en": "On track", "zh": "正常", "zh-TW": "正常", "ja": "順調", "ko": "정상"},
    "total": {"en": "Total", "zh": "合计", "zh-TW": "合計", "ja": "合計", "ko": "합계"},
    "target": {"en": "Target", "zh": "目标", "zh-TW": "目標", "ja": "目標", "ko": "목표"},
    "answer": {"en": "Answer", "zh": "答案", "zh-TW": "答案", "ja": "解答", "ko": "정답"},
    "exercise": {"en": "Exercise", "zh": "练习", "zh-TW": "練習", "ja": "練習", "ko": "연습"},
    "next_steps": {"en": "Next steps", "zh": "下一步", "zh-TW": "下一步", "ja": "次のステップ", "ko": "다음 단계"},
    "milestone": {"en": "Milestone", "zh": "里程碑", "zh-TW": "里程碑", "ja": "マイルストーン", "ko": "마일스톤"},
}


def key_for(lang: str) -> str:
    lang = (lang or "en").replace("_", "-")
    if lang.lower() in ("zh-tw", "zh-hk", "zh-hant"):
        return "zh-TW"
    return lang.split("-")[0].lower()


def text(name: str, lang: str) -> str:
    table = TEXTS[name]
    key = key_for(lang)
    if key in table:
        return table[key]
    return table.get(key.split("-")[0], table["en"])


def continued(title: str, lang: str) -> str:
    suffix = text("continued", lang)
    if title.endswith(suffix.strip()):
        return title
    return title + suffix


def chapter(number, lang: str) -> str:
    """Chapter label: Chapter 01 / 第 1 章 / 第1章 / 제1장."""
    key = key_for(lang)
    n = str(number)
    if key == "en":
        return f"Chapter {n}"
    if key in ("zh", "zh-TW"):
        return f"第 {n} 章"
    if key == "ja":
        return f"第{n}章"
    if key == "ko":
        return f"제{n}장"
    return f"{n}"


def two_digit(number) -> str:
    try:
        return f"{int(number):02d}"
    except (TypeError, ValueError):
        return str(number)


def is_cjk(lang: str) -> bool:
    return key_for(lang) in ("zh", "zh-TW", "ja", "ko")


SUPPORTED = ("en-US", "zh-CN", "zh-TW", "ja-JP", "ko-KR")


def normalize(lang: str) -> str:
    """Accept en, zh, ja, ko and full tags; return the tag used in the file."""
    if not lang:
        return "en-US"
    value = lang.replace("_", "-")
    short = {"en": "en-US", "zh": "zh-CN", "ja": "ja-JP", "ko": "ko-KR", "zh-hans": "zh-CN", "zh-hant": "zh-TW"}
    if value.lower() in short:
        return short[value.lower()]
    for tag in SUPPORTED:
        if tag.lower() == value.lower():
            return tag
    raise ValueError(f"Unsupported language {lang!r}; use one of {', '.join(SUPPORTED)}")
