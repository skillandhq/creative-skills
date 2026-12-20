"""Four-language greeting lexicon: common, conventional wording for birthdays and anniversaries.

The phrases are everyday standard expressions. They are composed mechanically from the
brief, so the audit always lists them for the sender to read before printing or sending.
"""

from __future__ import annotations

ZH_DIGITS = "零一二三四五六七八九"


def zh_number(value: int) -> str:
    """1-199 in Chinese numerals, the way anniversaries and ages are written on cards."""
    if value < 10:
        return ZH_DIGITS[value]
    if value < 20:
        return "十" + (ZH_DIGITS[value % 10] if value % 10 else "")
    if value < 100:
        return ZH_DIGITS[value // 10] + "十" + (ZH_DIGITS[value % 10] if value % 10 else "")
    rest = value % 100
    head = "一百"
    if rest == 0:
        return head
    if rest < 10:
        return head + "零" + ZH_DIGITS[rest]
    if rest < 20:
        return head + "一十" + (ZH_DIGITS[rest % 10] if rest % 10 else "")
    return head + zh_number(rest)


def en_ordinal(value: int) -> str:
    if 10 <= value % 100 <= 13:
        return "%dth" % value
    return "%d%s" % (value, {1: "st", 2: "nd", 3: "rd"}.get(value % 10, "th"))


FLOURISH = {"birthday": "Happy Birthday", "anniversary": "Happy Anniversary"}

SALUTE = {
    "zh": {"warm": "亲爱的{name}", "formal": "致 {name}"},
    "ja": {"warm": "{name}へ", "formal": "{name}へ"},
    "ko": {"warm": "{name}에게", "formal": "{name}께"},
}

# (occasion, kind, has milestone) -> lang -> tone -> phrase
GREET = {
    ("birthday", "", True): {
        "en": {"warm": "Happy {ord},", "formal": "Happy {ord} Birthday,"},
        "zh": {"warm": "{zh}岁生日快乐", "formal": "{zh}岁生日快乐"},
        "ja": {"warm": "{n}歳のお誕生日おめでとう", "formal": "{n}歳のお誕生日おめでとうございます"},
        "ko": {"warm": "{n}번째 생일 축하해요", "formal": "{n}번째 생일을 축하드립니다"},
    },
    ("birthday", "", False): {
        "en": {"warm": "Happy Birthday,", "formal": "Happy Birthday,"},
        "zh": {"warm": "生日快乐", "formal": "生日快乐"},
        "ja": {"warm": "お誕生日おめでとう", "formal": "お誕生日おめでとうございます"},
        "ko": {"warm": "생일 축하해요", "formal": "생일을 축하드립니다"},
    },
    ("anniversary", "wedding", True): {
        "en": {"warm": "Happy {ord} Anniversary,", "formal": "Happy {ord} Anniversary,"},
        "zh": {"warm": "结婚{zh}周年快乐", "formal": "结婚{zh}周年快乐"},
        "ja": {"warm": "結婚{n}周年おめでとう", "formal": "ご結婚{n}周年おめでとうございます"},
        "ko": {"warm": "결혼 {n}주년 축하해요", "formal": "결혼 {n}주년을 축하드립니다"},
    },
    ("anniversary", "wedding", False): {
        "en": {"warm": "Happy Anniversary,", "formal": "Happy Anniversary,"},
        "zh": {"warm": "结婚纪念日快乐", "formal": "结婚纪念日快乐"},
        "ja": {"warm": "結婚記念日おめでとう", "formal": "結婚記念日おめでとうございます"},
        "ko": {"warm": "결혼기념일 축하해요", "formal": "결혼기념일을 축하드립니다"},
    },
    ("anniversary", "together", True): {
        "en": {"warm": "Happy {ord} Anniversary,", "formal": "Happy {ord} Anniversary,"},
        "zh": {"warm": "相恋{zh}周年快乐", "formal": "相恋{zh}周年快乐"},
        "ja": {"warm": "{n}周年記念日おめでとう", "formal": "{n}周年記念日おめでとうございます"},
        "ko": {"warm": "{n}주년 축하해요", "formal": "{n}주년을 축하드립니다"},
    },
    ("anniversary", "together", False): {
        "en": {"warm": "Happy Anniversary,", "formal": "Happy Anniversary,"},
        "zh": {"warm": "恋爱纪念日快乐", "formal": "恋爱纪念日快乐"},
        "ja": {"warm": "記念日おめでとう", "formal": "記念日おめでとうございます"},
        "ko": {"warm": "기념일 축하해요", "formal": "기념일을 축하드립니다"},
    },
    ("anniversary", "general", True): {
        "en": {"warm": "Happy {ord} Anniversary,", "formal": "Happy {ord} Anniversary,"},
        "zh": {"warm": "{zh}周年快乐", "formal": "{zh}周年快乐"},
        "ja": {"warm": "{n}周年おめでとう", "formal": "{n}周年おめでとうございます"},
        "ko": {"warm": "{n}주년 축하해요", "formal": "{n}주년을 축하드립니다"},
    },
    ("anniversary", "general", False): {
        "en": {"warm": "Happy Anniversary,", "formal": "Happy Anniversary,"},
        "zh": {"warm": "纪念日快乐", "formal": "纪念日快乐"},
        "ja": {"warm": "記念日おめでとう", "formal": "記念日おめでとうございます"},
        "ko": {"warm": "기념일 축하해요", "formal": "기념일을 축하드립니다"},
    },
}

MESSAGE = {
    "birthday": {
        "en": {"warm": "Wishing you a year full of light, laughter and everything you love.",
               "formal": "Wishing you good health and every happiness in the year ahead."},
        "zh": {"warm": "愿你新的一岁，平安喜乐，万事顺意。", "formal": "祝您身体健康，万事如意。"},
        "ja": {"warm": "笑顔あふれる素敵な一年になりますように。", "formal": "この一年のご健康とご多幸をお祈り申し上げます。"},
        "ko": {"warm": "웃음과 행복이 가득한 한 해 보내세요.", "formal": "늘 건강하시고 행복이 가득하시길 바랍니다."},
    },
    "anniversary": {
        "en": {"warm": "Here is to the years behind you and all the ones still to come.",
               "formal": "With warm congratulations and best wishes for the years ahead."},
        "zh": {"warm": "愿往后的岁岁年年，依然携手同行，温暖如初。", "formal": "祝二位携手同行，幸福美满。"},
        "ja": {"warm": "これからも、ふたりで笑顔の毎日を。", "formal": "おふたりの末永いお幸せをお祈り申し上げます。"},
        "ko": {"warm": "앞으로도 지금처럼 오래오래 행복하세요.", "formal": "두 분의 앞날에 늘 행복이 가득하시길 바랍니다."},
    },
}

SIGNOFF = {
    "en": {"warm": "With love, {sender}", "formal": "With warm wishes, {sender}"},
    "zh": {"warm": "—— {sender}", "formal": "{sender} 敬贺"},
    "ja": {"warm": "{sender}より", "formal": "{sender}より"},
    "ko": {"warm": "{sender} 드림", "formal": "{sender} 올림"},
}

YEAR_UNIT = {"en": "years", "zh": "周年", "ja": "周年", "ko": "주년"}

# Widely listed wedding-anniversary names; customs differ by region, so they are opt-in.
TRADITION = {
    1: ("Paper anniversary", "纸婚", "紙婚式", "지혼식"),
    5: ("Wood anniversary", "木婚", "木婚式", "목혼식"),
    10: ("Tin anniversary", "锡婚", "錫婚式", "석혼식"),
    15: ("Crystal anniversary", "水晶婚", "水晶婚式", "수정혼식"),
    20: ("China anniversary", "瓷婚", "磁器婚式", "도자기혼식"),
    25: ("Silver anniversary", "银婚", "銀婚式", "은혼식"),
    30: ("Pearl anniversary", "珍珠婚", "真珠婚式", "진주혼식"),
    40: ("Ruby anniversary", "红宝石婚", "ルビー婚式", "루비혼식"),
    50: ("Golden anniversary", "金婚", "金婚式", "금혼식"),
    60: ("Diamond anniversary", "钻石婚", "ダイヤモンド婚式", "다이아몬드혼식"),
}

MONTHS_EN = ("January", "February", "March", "April", "May", "June", "July", "August",
             "September", "October", "November", "December")

# Words many people avoid on a celebration card; flagged for review, never blocked.
REVIEW_WORDS = {
    "zh": ("死", "亡", "丧", "送终", "离别", "分手", "散伙"),
    "ja": ("別れ", "切れ", "離れ", "終わ", "壊れ", "冷め", "去る", "死", "苦"),
    "ko": ("이별", "헤어", "죽", "끝나", "깨지", "식다"),
    "en": ("funeral", "divorce", "death", "over the hill"),
}


def format_date(year: int, month: int, day: int, lang: str) -> str:
    if lang == "en":
        return "%d %s %d" % (day, MONTHS_EN[month - 1], year)
    if lang == "ko":
        return "%d년 %d월 %d일" % (year, month, day)
    return "%d年%d月%d日" % (year, month, day)


def compose(data: dict, lang: str) -> dict:
    """Assemble every text row of the card. `sources` records brief text versus built-in wording."""
    occasion, tone, name = data["occasion"], data["tone"], data["recipient"]
    milestone = data["milestone"]
    kind = data["kind"] if occasion == "anniversary" else ""
    sources = {}
    fill = {"name": name, "n": milestone or 0, "ord": en_ordinal(milestone or 0), "zh": zh_number(milestone or 1)}

    if data["headline"]:
        greet = data["headline"]
        sources["headline"] = "brief"
    else:
        greet = GREET[(occasion, kind, milestone is not None)][lang][tone].format(**fill)
        sources["headline"] = "built-in"

    if lang == "en":
        rows = [{"role": "greet", "text": greet}, {"role": "name", "text": name}]
        flourish = ""
    else:
        rows = [{"role": "salute", "text": SALUTE[lang][tone].format(**fill)}, {"role": "greet", "text": greet}]
        flourish = FLOURISH[occasion]
        sources["salutation"] = "built-in"

    if data["message"]:
        message = data["message"]
        sources["message"] = "brief"
    else:
        message = MESSAGE[occasion][lang][tone]
        sources["message"] = "built-in"

    signoff = ""
    if data["signoff"]:
        signoff = data["signoff"]
        sources["signoff"] = "brief"
    elif data["sender"]:
        signoff = SIGNOFF[lang][tone].format(sender=data["sender"])
        sources["signoff"] = "built-in"

    dateline = []
    if data["show_tradition"] and occasion == "anniversary" and kind == "wedding" and milestone in TRADITION:
        dateline.append(TRADITION[milestone][("en", "zh", "ja", "ko").index(lang)])
        sources["tradition"] = "built-in"
    if data["event_date"]:
        dateline.append(format_date(data["event_date"][0], data["event_date"][1], data["event_date"][2], lang))

    number = ""
    unit = ""
    if milestone is not None:
        number = str(milestone)
        unit = YEAR_UNIT[lang] if occasion == "anniversary" else ""

    return {
        "flourish": flourish,
        "rows": rows,
        "message": message,
        "signoff": signoff,
        "dateline": "  ·  ".join(dateline),
        "number": number,
        "unit": unit,
        "back_message": data["back_message"],
        "sources": sources,
    }


def review_hits(text: str, lang: str) -> list:
    low = text.lower()
    return [w for w in REVIEW_WORDS.get(lang, ()) if w in low]
