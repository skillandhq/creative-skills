"""Four-language labels, date and time wording, guard messages (IMG-172). Pure data and functions."""

from __future__ import annotations

from datetime import date

LABELS = {
    "date": {"en": "Date", "zh": "日期", "ja": "開催日", "ko": "날짜"},
    "time": {"en": "Time", "zh": "时间", "ja": "時間", "ko": "시간"},
    "doors": {"en": "Doors", "zh": "入场", "ja": "開場", "ko": "입장"},
    "venue": {"en": "Venue", "zh": "地点", "ja": "会場", "ko": "장소"},
    "admission": {"en": "Admission", "zh": "费用", "ja": "料金", "ko": "참가비"},
    "register_by": {"en": "Register by", "zh": "报名截止", "ja": "申込締切", "ko": "신청 마감"},
    "registration": {"en": "Registration", "zh": "报名", "ja": "お申し込み", "ko": "신청"},
    "closes": {"en": "Registration closes", "zh": "报名截止", "ja": "申込締切", "ko": "신청 마감"},
    "programme": {"en": "Programme", "zh": "活动日程", "ja": "プログラム", "ko": "프로그램"},
    "speaker": {"en": "Speaker", "zh": "讲者", "ja": "登壇者", "ko": "연사"},
    "talk": {"en": "Talk", "zh": "分享主题", "ja": "トーク", "ko": "강연"},
    "with": {"en": "With", "zh": "嘉宾", "ja": "出演", "ko": "함께하는 분들"},
    "event": {"en": "The event", "zh": "活动", "ja": "イベント", "ko": "행사"},
    "host": {"en": "Hosted by", "zh": "主办", "ja": "主催", "ko": "주최"},
    "where": {"en": "Where", "zh": "地点", "ja": "会場", "ko": "장소"},
    "when": {"en": "When", "zh": "时间", "ja": "日時", "ko": "일시"},
}

WEEKDAYS = {
    "en": ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"),
    "zh": ("星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"),
    "ja": ("月曜日", "火曜日", "水曜日", "木曜日", "金曜日", "土曜日", "日曜日"),
    "ko": ("월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"),
}
WEEKDAYS_SHORT = {
    "en": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
    "zh": ("周一", "周二", "周三", "周四", "周五", "周六", "周日"),
    "ja": ("月", "火", "水", "木", "金", "土", "日"),
    "ko": ("월", "화", "수", "목", "금", "토", "일"),
}
MONTHS_EN = ("January", "February", "March", "April", "May", "June", "July", "August", "September",
             "October", "November", "December")
WEEKDAY_ALIASES = {}
for _lang in WEEKDAYS:
    for _n, _name in enumerate(WEEKDAYS[_lang]):
        WEEKDAY_ALIASES[_name.lower()] = _n
    for _n, _name in enumerate(WEEKDAYS_SHORT[_lang]):
        WEEKDAY_ALIASES[_name.lower()] = _n


def label(key: str, lang: str, overrides: dict) -> str:
    custom = overrides.get(key) if isinstance(overrides, dict) else None
    if isinstance(custom, str) and custom.strip():
        return custom.strip()[:28]
    return LABELS[key].get(lang) or LABELS[key]["en"]


def date_long(day: date, lang: str, style: str = "dmy") -> str:
    if lang == "en":
        month = MONTHS_EN[day.month - 1]
        return "%s %d, %d" % (month, day.day, day.year) if style == "mdy" else "%d %s %d" % (day.day, month, day.year)
    if lang == "ko":
        return "%d년 %d월 %d일" % (day.year, day.month, day.day)
    return "%d年%d月%d日" % (day.year, day.month, day.day)


def date_short(day: date, lang: str, style: str = "dmy") -> str:
    wd = WEEKDAYS_SHORT[lang][day.weekday()]
    if lang == "en":
        month = MONTHS_EN[day.month - 1][:3]
        return "%s, %s %d" % (wd, month, day.day) if style == "mdy" else "%s %d %s" % (wd, day.day, month)
    if lang == "ko":
        return "%d월 %d일 (%s)" % (day.month, day.day, wd)
    return "%d月%d日（%s）" % (day.month, day.day, wd)


def date_mast(day: date, lang: str, style: str = "dmy") -> str:
    if lang == "en":
        month = MONTHS_EN[day.month - 1][:3]
        return "%s %d, %d" % (month, day.day, day.year) if style == "mdy" else "%d %s %d" % (day.day, month, day.year)
    return "%d.%02d.%02d" % (day.year, day.month, day.day)


def month_name(day: date, lang: str) -> str:
    if lang == "en":
        return MONTHS_EN[day.month - 1]
    return "%d%s" % (day.month, "월" if lang == "ko" else "月")


def weekday_name(day: date, lang: str) -> str:
    return WEEKDAYS[lang][day.weekday()]


def clock(hhmm: str, lang: str, time_format: str) -> str:
    """24-hour text stays verbatim; English may ask for a 12-hour rendering."""
    if lang != "en" or time_format != "12h":
        return hhmm
    hour, minute = int(hhmm[:2]), hhmm[3:5]
    suffix = "am" if hour < 12 else "pm"
    hour12 = hour % 12 or 12
    return ("%d %s" % (hour12, suffix)) if minute == "00" else ("%d:%s %s" % (hour12, minute, suffix))


def time_range(start: str, end: str, lang: str, time_format: str) -> str:
    if not end:
        return clock(start, lang, time_format)
    if lang == "en" and time_format == "12h":
        a, b = clock(start, lang, time_format), clock(end, lang, time_format)
        if a[-2:] == b[-2:]:
            a = a[:-3]
        return "%s\u2013%s" % (a, b)
    return "%s\u2013%s" % (start, end)


def days_before(gap: int, lang: str) -> str:
    if gap <= 0:
        return {"en": "Closes on the day of the event", "zh": "活动当天截止", "ja": "開催当日に締切",
                "ko": "행사 당일 마감"}[lang]
    if gap == 1:
        return {"en": "Closes the day before the event", "zh": "活动前 1 天截止", "ja": "開催前日に締切",
                "ko": "행사 하루 전 마감"}[lang]
    return {"en": "Closes %d days before the event", "zh": "活动前 %d 天截止", "ja": "開催 %d 日前に締切",
            "ko": "행사 %d일 전 마감"}[lang] % gap


def counter(index: int, total: int) -> str:
    return "%02d / %02d" % (index, total)


MESSAGES = {
    "INVALID_PAYLOAD": {
        "en": "The input must be a JSON object with a brief.",
        "zh": "输入必须是包含 brief 的 JSON 对象。",
        "ja": "入力は brief を含む JSON オブジェクトにしてください。",
        "ko": "입력은 brief를 포함한 JSON 객체여야 합니다."},
    "MISSING_FIELD": {
        "en": "Required field `{field}` is missing. Add it to the brief.",
        "zh": "缺少必填字段 `{field}`，请在简报中补充。",
        "ja": "必須項目 `{field}` がありません。ブリーフに追加してください。",
        "ko": "필수 항목 `{field}`이(가) 없습니다. 브리프에 추가해 주세요."},
    "FACTS_UNVERIFIED": {
        "en": "Set confirmations.facts_verified to true after the organiser has checked the date, time, venue and registration terms.",
        "zh": "请主办方核对日期、时间、地点和报名条件后，把 confirmations.facts_verified 设为 true。",
        "ja": "主催者が日時・会場・申込条件を確認したうえで confirmations.facts_verified を true にしてください。",
        "ko": "주최자가 날짜, 시간, 장소, 신청 조건을 확인한 뒤 confirmations.facts_verified를 true로 설정해 주세요."},
    "BOOLEAN_REQUIRED": {
        "en": "`{field}` must be a JSON true or false value.",
        "zh": "`{field}` 必须是 JSON 布尔值 true 或 false。",
        "ja": "`{field}` は JSON の true または false で指定してください。",
        "ko": "`{field}`은(는) JSON true 또는 false 값이어야 합니다."},
    "BAD_DATE": {
        "en": "`{field}` must be a real calendar date written as YYYY-MM-DD (got \"{value}\").",
        "zh": "`{field}` 必须是真实存在的日期，格式 YYYY-MM-DD（当前为「{value}」）。",
        "ja": "`{field}` は実在する日付を YYYY-MM-DD 形式で指定してください（現在「{value}」）。",
        "ko": "`{field}`은(는) 실제 날짜를 YYYY-MM-DD 형식으로 적어야 합니다(현재 \"{value}\")."},
    "BAD_TIME": {
        "en": "`{field}` must be a 24-hour time written as HH:MM (got \"{value}\").",
        "zh": "`{field}` 必须是 24 小时制时间，格式 HH:MM（当前为「{value}」）。",
        "ja": "`{field}` は 24 時間表記の HH:MM で指定してください（現在「{value}」）。",
        "ko": "`{field}`은(는) 24시간제 HH:MM 형식이어야 합니다(현재 \"{value}\")."},
    "TIME_ORDER": {
        "en": "The end time {end} is not after the start time {start}. Fix the times, or set event.ends_next_day to true for an event that runs past midnight.",
        "zh": "结束时间 {end} 不晚于开始时间 {start}。请改正；跨零点的活动请把 event.ends_next_day 设为 true。",
        "ja": "終了時刻 {end} が開始時刻 {start} より後になっていません。修正するか、日付をまたぐ場合は event.ends_next_day を true にしてください。",
        "ko": "종료 시간 {end}이(가) 시작 시간 {start}보다 늦지 않습니다. 수정하거나, 자정을 넘기는 행사는 event.ends_next_day를 true로 설정해 주세요."},
    "DOORS_AFTER_START": {
        "en": "Doors time {doors} is later than the start time {start}.",
        "zh": "入场时间 {doors} 晚于开始时间 {start}。",
        "ja": "開場時刻 {doors} が開始時刻 {start} より後です。",
        "ko": "입장 시간 {doors}이(가) 시작 시간 {start}보다 늦습니다."},
    "MISSING_TIMEZONE": {
        "en": "Add event.timezone (for example CET, UTC+8 or JST) so every surface states the same local time.",
        "zh": "请填写 event.timezone（如 UTC+8、JST、CET），让每张物料标注同一个当地时间。",
        "ja": "event.timezone（例: JST、UTC+9、CET）を追加してください。全素材に同じ現地時間を表記します。",
        "ko": "event.timezone(예: KST, UTC+9, CET)을 추가해 주세요. 모든 제작물에 같은 현지 시간을 표기합니다."},
    "WEEKDAY_MISMATCH": {
        "en": "The brief says {given}, but {date} is a {actual}. Correct the date or the weekday.",
        "zh": "简报写的是{given}，但 {date} 实际是{actual}。请更正日期或星期。",
        "ja": "ブリーフでは{given}ですが、{date} は{actual}です。日付か曜日を修正してください。",
        "ko": "브리프에는 {given}로 되어 있지만 {date}은(는) {actual}입니다. 날짜나 요일을 수정해 주세요."},
    "DEADLINE_AFTER_EVENT": {
        "en": "The registration deadline {deadline} falls after the event starts ({start}).",
        "zh": "报名截止时间 {deadline} 晚于活动开始时间（{start}）。",
        "ja": "申込締切 {deadline} がイベント開始（{start}）より後になっています。",
        "ko": "신청 마감 {deadline}이(가) 행사 시작({start}) 이후입니다."},
    "SCHEDULE_ORDER": {
        "en": "Programme item {index} ({time}) is earlier than the item before it. List the programme in time order.",
        "zh": "日程第 {index} 项（{time}）早于上一项，请按时间先后排列。",
        "ja": "プログラム {index} 件目（{time}）が前の項目より早い時刻です。時刻順に並べてください。",
        "ko": "프로그램 {index}번째 항목({time})이 앞 항목보다 이릅니다. 시간순으로 정리해 주세요."},
    "SCHEDULE_OUTSIDE_WINDOW": {
        "en": "Programme item {index} ({time}) is outside the event window {window}.",
        "zh": "日程第 {index} 项（{time}）不在活动时间范围 {window} 内。",
        "ja": "プログラム {index} 件目（{time}）がイベントの時間帯 {window} の外です。",
        "ko": "프로그램 {index}번째 항목({time})이 행사 시간대 {window}를 벗어납니다."},
    "COPY_TIME_CONFLICT": {
        "en": "`{field}` mentions the time {value}, which is not one of the times in the brief ({known}). Remove it or correct the facts.",
        "zh": "`{field}` 里出现的时间 {value} 与简报中的时间（{known}）不一致，请删除或更正。",
        "ja": "`{field}` に記載の時刻 {value} がブリーフの時刻（{known}）と一致しません。削除するか修正してください。",
        "ko": "`{field}`에 적힌 시간 {value}이(가) 브리프의 시간({known})과 다릅니다. 삭제하거나 수정해 주세요."},
    "COPY_DATE_CONFLICT": {
        "en": "`{field}` mentions the date {value}, which matches neither the event date nor the registration deadline ({known}).",
        "zh": "`{field}` 里出现的日期 {value} 既不是活动日期也不是报名截止日期（{known}）。",
        "ja": "`{field}` に記載の日付 {value} が開催日とも申込締切日とも一致しません（{known}）。",
        "ko": "`{field}`에 적힌 날짜 {value}이(가) 행사일과도 신청 마감일과도 다릅니다({known})."},
    "HERO_RIGHTS_UNCONFIRMED": {
        "en": "A hero photo is attached, but hero.rights_confirmed is not true. Confirm that you hold the licence (and consent of any person shown) or run without the photo.",
        "zh": "已附主视觉照片，但 hero.rights_confirmed 不是 true。请确认已获得图片授权（含画面中人物的同意），或去掉照片再运行。",
        "ja": "メイン写真が指定されていますが hero.rights_confirmed が true ではありません。使用許諾（写っている人物の同意を含む）を確認するか、写真なしで実行してください。",
        "ko": "메인 사진이 첨부되었지만 hero.rights_confirmed가 true가 아닙니다. 사용 권리(사진 속 인물의 동의 포함)를 확인하거나 사진 없이 실행해 주세요."},
    "LOGO_RIGHTS_UNCONFIRMED": {
        "en": "A logo is attached, but organizer.logo_rights_confirmed is not true. Confirm you may use this mark or remove it.",
        "zh": "已附标识图，但 organizer.logo_rights_confirmed 不是 true。请确认有权使用该标识，或去掉它。",
        "ja": "ロゴが指定されていますが organizer.logo_rights_confirmed が true ではありません。使用権を確認するか、ロゴを外してください。",
        "ko": "로고가 첨부되었지만 organizer.logo_rights_confirmed가 true가 아닙니다. 사용 권한을 확인하거나 로고를 빼 주세요."},
    "DISCRIMINATORY_TERM": {
        "en": "`{field}` contains exclusionary wording (\"{value}\"). Describe the audience by interest or skill instead; if a restriction is lawful and necessary, state the reason and rerun with --compliance-mode warn.",
        "zh": "`{field}` 含有可能构成歧视的限定用语（「{value}」）。请改用兴趣或能力描述受众；确有合法且必要的限制时，写明原因后用 --compliance-mode warn 重跑。",
        "ja": "`{field}` に差別的と受け取られうる限定表現（「{value}」）があります。関心やスキルで対象を説明してください。法的に必要な制限の場合は理由を明記し、--compliance-mode warn で再実行してください。",
        "ko": "`{field}`에 차별로 받아들여질 수 있는 제한 표현(\"{value}\")이 있습니다. 관심사나 역량으로 대상을 설명해 주세요. 법적으로 필요한 제한이라면 이유를 밝히고 --compliance-mode warn으로 다시 실행해 주세요."},
    "TEXT_TOO_LONG": {
        "en": "`{field}` is too long for the layout ({size} of {limit} units). Shorten it.",
        "zh": "`{field}` 超出版面容量（{size}/{limit} 单位），请缩短。",
        "ja": "`{field}` がレイアウトの上限を超えています（{size}/{limit}）。短くしてください。",
        "ko": "`{field}`이(가) 레이아웃 한도를 넘습니다({size}/{limit}). 줄여 주세요."},
    "TOO_MANY_ITEMS": {
        "en": "`{field}` has {size} items; the kit fits at most {limit}.",
        "zh": "`{field}` 有 {size} 项，本套物料最多容纳 {limit} 项。",
        "ja": "`{field}` が {size} 件あります。このキットは最大 {limit} 件です。",
        "ko": "`{field}`이(가) {size}개입니다. 이 키트는 최대 {limit}개까지 담습니다."},
    "MANUAL_ONLY": {
        "en": "This skill only makes files for you to post yourself. Remove the automatic publishing instruction.",
        "zh": "本款只生成供你自行发布的文件，请去掉自动发布的要求。",
        "ja": "このスキルはご自身で投稿するためのファイルのみを作成します。自動投稿の指定を外してください。",
        "ko": "이 스킬은 직접 게시할 파일만 만듭니다. 자동 게시 지시를 빼 주세요."},
    "REQUEST_LIMIT": {
        "en": "The brief is larger than 128 KiB. Shorten it.",
        "zh": "简报超过 128 KiB，请缩短。",
        "ja": "ブリーフが 128 KiB を超えています。短くしてください。",
        "ko": "브리프가 128 KiB를 넘습니다. 줄여 주세요."},
    "INCONSISTENT_FIELDS": {
        "en": "Check the brief fields and their types against references/brief-format.md.",
        "zh": "请对照 references/brief-format.md 检查简报字段和类型。",
        "ja": "references/brief-format.md と照らしてブリーフの項目と型を確認してください。",
        "ko": "references/brief-format.md를 참고해 브리프 항목과 형식을 확인해 주세요."},
    "HERO_LOW_RES_FOR_PRINT": {
        "en": "The hero photo is {w}x{h} px; A3 print looks best from 2400 px on the long side.",
        "zh": "主视觉照片为 {w}×{h} 像素；A3 印刷建议长边不低于 2400 像素。",
        "ja": "メイン写真は {w}×{h} px です。A3 印刷には長辺 2400 px 以上を推奨します。",
        "ko": "메인 사진은 {w}×{h}px입니다. A3 인쇄에는 긴 변 2400px 이상을 권장합니다."},
    "NO_HERO_TYPOGRAPHIC": {
        "en": "No hero photo was given, so the kit uses the typographic colour-block version.",
        "zh": "未提供主视觉照片，本次使用纯排版色块版本。",
        "ja": "メイン写真がないため、タイポグラフィと色面のバージョンで作成します。",
        "ko": "메인 사진이 없어 타이포그래피 색면 버전으로 제작합니다."},
    "SPEAKER_PORTRAIT_IGNORED": {
        "en": "`{field}` was ignored: speaker cards use initials monograms, never portraits.",
        "zh": "已忽略 `{field}`：讲者卡只使用姓名首字母徽记，不放肖像。",
        "ja": "`{field}` は無視しました。登壇者カードはイニシャルのモノグラムのみを使い、肖像は載せません。",
        "ko": "`{field}`은(는) 무시했습니다. 연사 카드는 이니셜 모노그램만 쓰고 인물 사진은 넣지 않습니다."},
    "NO_REGISTRATION": {
        "en": "No registration deadline was given, so the deadline reminder card was skipped.",
        "zh": "未提供报名截止时间，已跳过截止提醒卡。",
        "ja": "申込締切がないため、締切リマインダーカードは作成していません。",
        "ko": "신청 마감이 없어 마감 리마인더 카드는 만들지 않았습니다."},
    "LINK_SCHEME_STRIPPED": {
        "en": "The link is printed as plain text without its scheme: {value}.",
        "zh": "链接以不带协议头的纯文本印出：{value}。",
        "ja": "リンクはスキームなしのテキストとして表記します: {value}。",
        "ko": "링크는 스킴 없이 일반 텍스트로 표기합니다: {value}."},
}


def message(code: str, lang: str, **values) -> str:
    table = MESSAGES.get(code) or MESSAGES["INCONSISTENT_FIELDS"]
    text = table.get(lang) or table["en"]
    for key, value in values.items():
        text = text.replace("{" + key + "}", str(value))
    return text
