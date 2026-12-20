"""Hard guards and brief normalisation. Nothing is painted until every check here passes."""

from __future__ import annotations

from datetime import date
import re
import unicodedata

from . import greetings
from .tokens import ANNIVERSARY_KINDS, OCCASIONS, SUPPORTED_TONES

MESSAGES = {
    "OCCASION_REQUIRED": {
        "en": "Set occasion to \"birthday\" or \"anniversary\".",
        "zh": "请把 occasion 写成 \"birthday\"（生日）或 \"anniversary\"（纪念日）。",
        "ja": "occasion は \"birthday\" か \"anniversary\" を指定してください。",
        "ko": "occasion 값을 \"birthday\" 또는 \"anniversary\"로 지정해 주세요.",
    },
    "RECIPIENT_REQUIRED": {
        "en": "Add the recipient's name (recipient).",
        "zh": "请填写收卡人的称呼（recipient）。",
        "ja": "贈る相手の名前（recipient）を入力してください。",
        "ko": "받는 분의 이름(recipient)을 입력해 주세요.",
    },
    "TEXT_TOO_LONG": {
        "en": "This text is too long for the card: {have} width units, limit {limit}. Shorten it (a CJK character counts as 2).",
        "zh": "这段文字超出卡面容量：现为 {have} 个宽度单位，上限 {limit}（汉字每个按 2 计）。请缩短后重试。",
        "ja": "この文はカードに収まりません（現在 {have}、上限 {limit}。全角は 2 と数えます）。短くしてください。",
        "ko": "문구가 카드에 들어가지 않습니다(현재 {have}, 한도 {limit}. 한글은 2로 계산). 줄여 주세요.",
    },
    "UNSAFE_TEXT": {
        "en": "Use plain text only: remove angle brackets, markup, links to scripts or embedded media.",
        "zh": "只接受纯文字：请去掉尖括号、标记代码、脚本链接或内嵌媒体。",
        "ja": "プレーンテキストのみ使用できます。山括弧やマークアップ、スクリプトへのリンクを削除してください。",
        "ko": "일반 텍스트만 사용할 수 있습니다. 꺾쇠괄호, 마크업, 스크립트 링크를 지워 주세요.",
    },
    "TEXT_TYPE": {
        "en": "This field must be text.",
        "zh": "该字段必须是文字。",
        "ja": "この項目は文字列で入力してください。",
        "ko": "이 항목은 텍스트여야 합니다.",
    },
    "MILESTONE_RANGE": {
        "en": "milestone must be a whole number from 1 to {limit} (age or years).",
        "zh": "milestone（岁数或周年数）必须是 1 到 {limit} 的整数。",
        "ja": "milestone（年齢または周年）は 1〜{limit} の整数で指定してください。",
        "ko": "milestone(나이 또는 주년)은 1~{limit} 사이의 정수여야 합니다.",
    },
    "MILESTONE_MISMATCH": {
        "en": "The headline shows {have}, but milestone is {want}. Make them agree.",
        "zh": "自定义标题里的数字是 {have}，而 milestone 是 {want}。请改成一致。",
        "ja": "見出しの数字は {have} ですが、milestone は {want} です。一致させてください。",
        "ko": "제목의 숫자는 {have}인데 milestone은 {want}입니다. 일치시켜 주세요.",
    },
    "DATE_INVALID": {
        "en": "Use a real calendar date in YYYY-MM-DD form.",
        "zh": "日期请写成真实存在的 YYYY-MM-DD。",
        "ja": "実在する日付を YYYY-MM-DD 形式で入力してください。",
        "ko": "실제 날짜를 YYYY-MM-DD 형식으로 입력해 주세요.",
    },
    "DATE_ORDER": {
        "en": "event_date must fall after the starting date.",
        "zh": "event_date（当天日期）必须晚于起始日期。",
        "ja": "event_date は開始日より後の日付にしてください。",
        "ko": "event_date는 시작 날짜보다 뒤여야 합니다.",
    },
    "DATE_MISMATCH": {
        "en": "The dates give {have}, but milestone says {want}. Correct the dates or the milestone.",
        "zh": "按日期推算是 {have}，但 milestone 写的是 {want}。请核对日期或 milestone。",
        "ja": "日付から計算すると {have} ですが、milestone は {want} です。日付か milestone を確認してください。",
        "ko": "날짜로 계산하면 {have}인데 milestone은 {want}입니다. 날짜나 milestone을 확인해 주세요.",
    },
    "BOOLEAN_REQUIRED": {
        "en": "Use an explicit true or false here.",
        "zh": "这里请写明确的 true 或 false。",
        "ja": "ここは true か false を明示してください。",
        "ko": "여기에는 true 또는 false를 명확히 적어 주세요.",
    },
    "PHOTO_RIGHTS": {
        "en": "A photo of a person needs photo_authorized: true, confirming you hold the right to use it.",
        "zh": "使用人物照片前，请确认已获得肖像使用许可，并写上 photo_authorized: true。",
        "ja": "人物写真を使うには、使用許諾を確認のうえ photo_authorized: true を指定してください。",
        "ko": "인물 사진을 쓰려면 사용 허락을 확인하고 photo_authorized: true를 지정해 주세요.",
    },
    "MINOR_CONSENT": {
        "en": "A photo of a minor also needs guardian_consent: true.",
        "zh": "照片中有未成年人时，还需监护人同意，并写上 guardian_consent: true。",
        "ja": "未成年者の写真には保護者の同意が必要です。guardian_consent: true を指定してください。",
        "ko": "미성년자 사진에는 보호자 동의가 필요합니다. guardian_consent: true를 지정해 주세요.",
    },
    "MANUAL_ONLY": {
        "en": "This skill makes one card for you to print or send yourself. Remove automatic or bulk sending.",
        "zh": "本款只为你做一张贺卡，由你自己打印或发送。请去掉自动发送、群发相关的内容。",
        "ja": "このスキルはカードを 1 枚作り、ご自身で印刷・送信していただくものです。自動送信や一斉送信の指定を外してください。",
        "ko": "이 스킬은 카드 한 장을 만들고, 인쇄와 전송은 직접 하셔야 합니다. 자동 발송이나 대량 발송 지정을 지워 주세요.",
    },
    "OPTION_INVALID": {
        "en": "Unsupported value. Allowed: {limit}.",
        "zh": "不支持的取值。可选：{limit}。",
        "ja": "対応していない値です。指定できる値: {limit}。",
        "ko": "지원하지 않는 값입니다. 가능한 값: {limit}.",
    },
}

WARNINGS = {
    "WORDING_REVIEW": {
        "en": "Greeting lines are common standard expressions. Read them once for your relationship and local custom before you print or send.",
        "zh": "卡上的祝福语是常用规范表达。打印或发送前，请按你们的关系和当地习惯自行复核一遍。",
        "ja": "お祝いの文面は一般的な定型表現です。印刷・送信の前に、間柄や地域の習慣に合うかご自身でご確認ください。",
        "ko": "축하 문구는 흔히 쓰는 표준 표현입니다. 인쇄하거나 보내기 전에 관계와 지역 관습에 맞는지 직접 확인해 주세요.",
    },
    "SENSITIVE_WORD": {
        "en": "Your text contains wording some people avoid on celebration cards ({have}). Please review.",
        "zh": "你的文字里有部分人在贺卡上会避讳的字词（{have}），请自行斟酌。",
        "ja": "お祝いの場で避けられることのある言葉が含まれています（{have}）。ご確認ください。",
        "ko": "축하 카드에서 피하기도 하는 표현이 들어 있습니다({have}). 확인해 주세요.",
    },
    "MOTIF_SWITCHED": {
        "en": "A photo is framed by the wreath motif, so the motif was switched to wreath.",
        "zh": "照片由花环母题环绕呈现，本次母题已改为 wreath。",
        "ja": "写真はリースの中に配置するため、モチーフを wreath に切り替えました。",
        "ko": "사진은 리스 안에 배치되므로 모티프를 wreath로 바꿨습니다.",
    },
    "TRADITION_REVIEW": {
        "en": "The traditional anniversary name follows a widely used list; customs differ by region.",
        "zh": "婚龄别称取自常见说法，各地习惯不同，请自行确认。",
        "ja": "結婚記念日の名称は一般的な一覧によります。地域により異なる場合があります。",
        "ko": "결혼기념일 명칭은 널리 쓰이는 목록을 따랐습니다. 지역마다 다를 수 있습니다.",
    },
}

LIMITS = {"recipient": 28, "headline": 44, "message": 150, "sender": 36, "signoff": 48, "back_message": 420}
TEXT_FIELDS = ("recipient", "headline", "message", "sender", "signoff", "back_message")
BOOL_FIELDS = ("photo_authorized", "guardian_consent", "subject_is_minor", "auto_send", "show_tradition")
UNSAFE = re.compile(r"[<>\x00-\x08\x0b\x0c\x0e-\x1f\\]|javascript\s*:|data\s*:|\bon[a-z]+\s*=|url\s*\(|@import|\b(?:src|href|srcset|action|poster|ping)\s*=|image-set", re.I)
BULK = re.compile(
    r"(?:auto(?:matic(?:ally)?)?|bulk|mass|batch)[ -]?(?:send|mail|e-?mail|post|dm|messag)|mail\s*merge|"
    r"群发|批量(?:发送|寄送|投递)|自动(?:发送|寄送|群发|投递)|一斉(?:送信|配信)|自動(?:送信|配信)|대량\s*발송|자동\s*(?:발송|전송)|일괄\s*발송",
    re.I)
BULK_KEYS = ("recipients", "mailing_list", "send_to", "contacts", "schedule_send", "auto_post")


def width_units(text: str) -> int:
    total = 0
    for ch in text:
        total += 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
    return total


def _msg(table: dict, code: str, lang: str, **fill) -> str:
    return table[code].get(lang, table[code]["en"]).format(**fill)


def _error(code: str, field: str, lang: str, **fill) -> dict:
    return {"code": code, "field": field, "message": _msg(MESSAGES, code, lang, **fill)}


def _parse_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value.strip()):
        return None
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        return None


def _years_between(start: date, end: date) -> int:
    years = end.year - start.year
    if (end.month, end.day) < (start.month, start.day):
        years -= 1
    return years


def validate(brief: dict, lang: str, options: dict) -> dict:
    """Return {ok, errors, warnings, data, checks}. `data` is the cleaned brief the painter uses."""
    errors, warnings, checks = [], [], []
    data = {}

    for key in BULK_KEYS:
        if key in brief:
            errors.append(_error("MANUAL_ONLY", key, lang))
    for key in BOOL_FIELDS:
        if key in brief and type(brief[key]) is not bool:
            errors.append(_error("BOOLEAN_REQUIRED", key, lang))
    if brief.get("auto_send") is True:
        errors.append(_error("MANUAL_ONLY", "auto_send", lang))

    for key in TEXT_FIELDS:
        raw = brief.get(key)
        if raw is None:
            data[key] = ""
            continue
        if not isinstance(raw, str):
            errors.append(_error("TEXT_TYPE", key, lang))
            data[key] = ""
            continue
        text = " ".join(unicodedata.normalize("NFC", raw).split())
        if UNSAFE.search(text) or UNSAFE.search(unicodedata.normalize("NFKC", text)):
            errors.append(_error("UNSAFE_TEXT", key, lang))
            text = ""
        elif BULK.search(text):
            errors.append(_error("MANUAL_ONLY", key, lang))
        have = width_units(text)
        if have > LIMITS[key]:
            errors.append(_error("TEXT_TOO_LONG", key, lang, have=have, limit=LIMITS[key]))
        data[key] = text
    for key in ("note", "delivery", "instructions"):
        if isinstance(brief.get(key), str) and BULK.search(brief[key]):
            errors.append(_error("MANUAL_ONLY", key, lang))

    occasion = str(brief.get("occasion") or "").strip().lower()
    if occasion not in OCCASIONS:
        errors.append(_error("OCCASION_REQUIRED", "occasion", lang))
        occasion = "birthday"
    data["occasion"] = occasion
    if not data["recipient"] and not any(e["field"] == "recipient" for e in errors):
        errors.append(_error("RECIPIENT_REQUIRED", "recipient", lang))

    kind = str(brief.get("anniversary_kind") or "wedding").strip().lower()
    if kind not in ANNIVERSARY_KINDS:
        errors.append(_error("OPTION_INVALID", "anniversary_kind", lang, limit=", ".join(ANNIVERSARY_KINDS)))
        kind = "wedding"
    data["kind"] = kind
    tone = str(options.get("tone") or brief.get("tone") or "warm").strip().lower()
    if tone not in SUPPORTED_TONES:
        errors.append(_error("OPTION_INVALID", "tone", lang, limit=", ".join(SUPPORTED_TONES)))
        tone = "warm"
    data["tone"] = tone
    data["show_tradition"] = brief.get("show_tradition") is True

    limit = 130 if occasion == "birthday" else 90
    raw = brief.get("milestone")
    milestone = None
    if raw is not None and raw != "":
        if type(raw) is int and 1 <= raw <= limit:
            milestone = raw
        elif isinstance(raw, str) and re.fullmatch(r"[1-9]\d{0,2}", raw.strip()) and int(raw) <= limit:
            milestone = int(raw)
        else:
            errors.append(_error("MILESTONE_RANGE", "milestone", lang, limit=limit))
    data["milestone"] = milestone

    start_key = "birth_date" if occasion == "birthday" else "since_date"
    parsed = {}
    for key in ("event_date", start_key):
        if brief.get(key) in (None, ""):
            continue
        value = _parse_date(brief.get(key))
        if value is None:
            errors.append(_error("DATE_INVALID", key, lang))
        else:
            parsed[key] = value
    event = parsed.get("event_date")
    start = parsed.get(start_key)
    data["event_date"] = [event.year, event.month, event.day] if event else None
    if event and start:
        if event <= start:
            errors.append(_error("DATE_ORDER", "event_date", lang))
        else:
            years = _years_between(start, event)
            leap_shift = (start.month, start.day) == (2, 29) and (event.month, event.day) == (2, 28)
            accepted = {years, years + 1} if leap_shift else {years}
            if milestone is None:
                if years >= 1:
                    milestone = years
                    data["milestone"] = years
                checks.append({"id": "date-milestone", "status": "derived", "detail": "milestone %d from dates" % years})
            elif milestone not in accepted:
                errors.append(_error("DATE_MISMATCH", "milestone", lang, have=years, want=milestone))
            else:
                checks.append({"id": "date-milestone", "status": "pass", "detail": "dates give %d" % milestone})

    if data["headline"] and milestone is not None:
        found = re.findall(r"\d+", unicodedata.normalize("NFKC", data["headline"]))
        wrong = [n for n in found if int(n) != milestone]
        if wrong:
            errors.append(_error("MILESTONE_MISMATCH", "headline", lang, have=wrong[0], want=milestone))
        else:
            checks.append({"id": "headline-number", "status": "pass", "detail": "headline digits agree with milestone"})

    has_photo = bool(options.get("has_photo"))
    data["has_photo"] = has_photo
    if has_photo:
        if brief.get("photo_authorized") is not True:
            errors.append(_error("PHOTO_RIGHTS", "photo_authorized", lang))
        elif brief.get("subject_is_minor") is True and brief.get("guardian_consent") is not True:
            errors.append(_error("MINOR_CONSENT", "guardian_consent", lang))
        else:
            checks.append({"id": "photo-rights", "status": "pass", "detail": "photo_authorized confirmed in brief"})
    else:
        checks.append({"id": "photo-rights", "status": "not-applicable", "detail": "no photo slot"})

    warnings.append({"code": "WORDING_REVIEW", "field": "greeting", "message": _msg(WARNINGS, "WORDING_REVIEW", lang)})
    for key in ("headline", "message", "signoff", "back_message"):
        hits = greetings.review_hits(data.get(key) or "", lang)
        if hits:
            warnings.append({"code": "SENSITIVE_WORD", "field": key,
                             "message": _msg(WARNINGS, "SENSITIVE_WORD", lang, have=" / ".join(hits))})
    if data["show_tradition"]:
        warnings.append({"code": "TRADITION_REVIEW", "field": "show_tradition",
                         "message": _msg(WARNINGS, "TRADITION_REVIEW", lang)})

    checks.append({"id": "manual-send", "status": "fail" if any(e["code"] == "MANUAL_ONLY" for e in errors) else "pass",
                   "detail": "one card, printed or sent by the user"})
    checks.append({"id": "plain-text", "status": "fail" if any(e["code"] == "UNSAFE_TEXT" for e in errors) else "pass",
                   "detail": "brief text is plain text within length limits"})
    return {"ok": not errors, "errors": errors, "warnings": warnings, "data": data, "checks": checks}


def warning(code: str, field: str, lang: str) -> dict:
    return {"code": code, "field": field, "message": _msg(WARNINGS, code, lang)}


def option_error(field: str, lang: str, allowed) -> dict:
    return _error("OPTION_INVALID", field, lang, limit=", ".join(allowed))
