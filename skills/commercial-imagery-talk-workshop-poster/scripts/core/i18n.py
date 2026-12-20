"""Four-language labels and calendar wording for the talk and workshop poster kit."""

from __future__ import annotations

from datetime import date

LANGS = ("en", "zh", "ja", "ko")

WEEKDAYS = {
    "en": ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"),
    "zh": ("周一", "周二", "周三", "周四", "周五", "周六", "周日"),
    "ja": ("月曜日", "火曜日", "水曜日", "木曜日", "金曜日", "土曜日", "日曜日"),
    "ko": ("월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"),
}
WEEKDAY_SHORT = {
    "en": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
    "zh": ("周一", "周二", "周三", "周四", "周五", "周六", "周日"),
    "ja": ("月", "火", "水", "木", "金", "土", "日"),
    "ko": ("월", "화", "수", "목", "금", "토", "일"),
}
MONTHS_EN = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")

# Every accepted spelling of a stated weekday, mapped to Monday=0.
WEEKDAY_ALIASES = {}
for _n, _names in enumerate(zip(
    ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"),
    ("mon", "tue", "wed", "thu", "fri", "sat", "sun"),
    ("mon", "tues", "weds", "thur", "fri", "sat", "sun"),
    ("周一", "周二", "周三", "周四", "周五", "周六", "周日"),
    ("星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"),
    ("礼拜一", "礼拜二", "礼拜三", "礼拜四", "礼拜五", "礼拜六", "星期天"),
    ("月曜日", "火曜日", "水曜日", "木曜日", "金曜日", "土曜日", "日曜日"),
    ("月曜", "火曜", "水曜", "木曜", "金曜", "土曜", "日曜"),
    ("月", "火", "水", "木", "金", "土", "日"),
    ("월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"),
    ("월", "화", "수", "목", "금", "토", "일"),
)):
    for _name in _names:
        WEEKDAY_ALIASES[_name] = _n
WEEKDAY_ALIASES["thurs"] = 3
WEEKDAY_ALIASES["周天"] = 6

KINDS = {
    "workshop": {"en": "Workshop", "zh": "工作坊", "ja": "ワークショップ", "ko": "워크숍"},
    "talk": {"en": "Talk", "zh": "讲座", "ja": "トーク", "ko": "강연"},
    "lecture": {"en": "Lecture", "zh": "公开课", "ja": "講義", "ko": "강의"},
    "seminar": {"en": "Seminar", "zh": "研讨会", "ja": "セミナー", "ko": "세미나"},
    "panel": {"en": "Panel", "zh": "圆桌对谈", "ja": "パネルトーク", "ko": "패널 토크"},
    "meetup": {"en": "Meetup", "zh": "交流会", "ja": "ミートアップ", "ko": "밋업"},
}

LABELS = {
    "when": {"en": "When", "zh": "时间", "ja": "日時", "ko": "일시"},
    "where": {"en": "Where", "zh": "地点", "ja": "会場", "ko": "장소"},
    "register": {"en": "Register", "zh": "报名", "ja": "申込", "ko": "신청"},
    "register_by": {"en": "Register by", "zh": "报名截止", "ja": "申込締切", "ko": "신청 마감"},
    "closes": {"en": "Registration closes", "zh": "报名截止提醒", "ja": "申込締切のお知らせ", "ko": "신청 마감 안내"},
    "fee": {"en": "Fee", "zh": "费用", "ja": "参加費", "ko": "참가비"},
    "seats": {"en": "Seats", "zh": "名额", "ja": "定員", "ko": "정원"},
    "conditions": {"en": "Before you sign up", "zh": "报名须知", "ja": "申込条件", "ko": "신청 조건"},
    "speaker": {"en": "Speaker", "zh": "讲者", "ja": "登壇者", "ko": "연사"},
    "with": {"en": "With", "zh": "讲者", "ja": "登壇", "ko": "연사"},
    "session": {"en": "In this session", "zh": "本场内容", "ja": "このセッション", "ko": "이번 세션"},
    "agenda": {"en": "Agenda", "zh": "日程", "ja": "タイムテーブル", "ko": "일정"},
    "highlights": {"en": "You will", "zh": "你将收获", "ja": "この回で得られること", "ko": "이번 시간에는"},
    "host": {"en": "Hosted by", "zh": "主办", "ja": "主催", "ko": "주최"},
    "partners": {"en": "With support from", "zh": "支持单位", "ja": "協力", "ko": "협력"},
    "contact": {"en": "Contact", "zh": "联系", "ja": "お問い合わせ", "ko": "문의"},
    "how": {"en": "How to register", "zh": "报名方式", "ja": "申込方法", "ko": "신청 방법"},
    "language": {"en": "Language", "zh": "语言", "ja": "言語", "ko": "언어"},
}


def label(key: str, lang: str) -> str:
    table = LABELS[key]
    return table.get(lang) or table["en"]


def kind_label(kind: str, lang: str) -> str:
    table = KINDS.get(kind) or KINDS["talk"]
    return table.get(lang) or table["en"]


def weekday_index(text: str):
    """Monday=0 index for a stated weekday in any supported language, or None."""
    key = str(text or "").strip().strip("()（）.").lower()
    return WEEKDAY_ALIASES.get(key)


def date_long(day: date, lang: str) -> str:
    wd = day.weekday()
    if lang == "zh":
        return "%d年%d月%d日（%s）" % (day.year, day.month, day.day, WEEKDAYS["zh"][wd])
    if lang == "ja":
        return "%d年%d月%d日（%s）" % (day.year, day.month, day.day, WEEKDAY_SHORT["ja"][wd])
    if lang == "ko":
        return "%d년 %d월 %d일 (%s)" % (day.year, day.month, day.day, WEEKDAY_SHORT["ko"][wd])
    return "%s, %d %s %d" % (WEEKDAY_SHORT["en"][wd], day.day, MONTHS_EN[day.month - 1], day.year)


def date_parts(day: date, lang: str) -> dict:
    """Pieces for the oversized date block: day number, month label, weekday label."""
    wd = day.weekday()
    if lang == "en":
        month = MONTHS_EN[day.month - 1].upper()
        week = WEEKDAYS["en"][wd].upper()
    elif lang == "ko":
        month = "%d월" % day.month
        week = WEEKDAYS["ko"][wd]
    else:
        month = "%d月" % day.month
        week = WEEKDAYS[lang][wd]
    return {"day": "%02d" % day.day, "month": month, "weekday": week, "year": str(day.year)}
