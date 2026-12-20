"""Guard catalogue for the Year-in-Data Poster: codes, four-language explanations, text safety."""

from __future__ import annotations

import json
import re
import unicodedata

REQUEST_LIMIT_BYTES = 131072
RESPONSE_LIMIT_BYTES = 258048

MESSAGES = {
    "REQUEST_TYPE": {
        "en": "The request must be a JSON object with a `brief` object.",
        "zh": "请求必须是 JSON 对象，并包含 `brief` 对象。",
        "ja": "リクエストは `brief` オブジェクトを含む JSON オブジェクトにしてください。",
        "ko": "요청은 `brief` 객체를 포함한 JSON 객체여야 합니다.",
    },
    "REQUEST_LIMIT": {
        "en": "The brief is larger than 128 KiB. Shorten the text fields.",
        "zh": "简报超过 128 KiB，请精简文字字段。",
        "ja": "ブリーフが 128 KiB を超えています。テキストを短くしてください。",
        "ko": "브리프가 128 KiB를 초과했습니다. 텍스트를 줄여 주세요.",
    },
    "OPTION_UNSUPPORTED": {
        "en": "`{field}` must be one of: {allowed}.",
        "zh": "`{field}` 只能是：{allowed}。",
        "ja": "`{field}` は次のいずれかにしてください：{allowed}。",
        "ko": "`{field}` 값은 다음 중 하나여야 합니다: {allowed}.",
    },
    "FIELD_REQUIRED": {
        "en": "`{field}` is required. Add it to the brief.",
        "zh": "缺少必填字段 `{field}`，请在简报中补充。",
        "ja": "必須項目 `{field}` がありません。ブリーフに追加してください。",
        "ko": "필수 항목 `{field}`가 없습니다. 브리프에 추가해 주세요.",
    },
    "COUNT_RANGE": {
        "en": "`{field}` needs {low} to {high} entries (got {got}).",
        "zh": "`{field}` 需要 {low}–{high} 项（当前 {got} 项）。",
        "ja": "`{field}` は {low}〜{high} 件にしてください（現在 {got} 件）。",
        "ko": "`{field}` 항목은 {low}~{high}개여야 합니다(현재 {got}개).",
    },
    "TEXT_TOO_LONG": {
        "en": "`{field}` is too long for the poster ({got} of {limit} width units; a CJK character counts 2). Shorten it.",
        "zh": "`{field}` 过长，海报放不下（{got}/{limit} 个宽度单位，中日韩字符计 2）。请缩短。",
        "ja": "`{field}` が長すぎてポスターに収まりません（{got}/{limit} 幅単位、全角は 2）。短くしてください。",
        "ko": "`{field}` 내용이 길어 포스터에 들어가지 않습니다({got}/{limit} 폭 단위, 한글·한자는 2). 줄여 주세요.",
    },
    "UNSAFE_TEXT": {
        "en": "`{field}` contains markup or a link-like pattern. Use plain text only.",
        "zh": "`{field}` 含有标记或类似链接/脚本的写法，请只用纯文本。",
        "ja": "`{field}` にマークアップやリンク風の記述があります。プレーンテキストのみ使用してください。",
        "ko": "`{field}`에 마크업 또는 링크 형태의 표현이 있습니다. 일반 텍스트만 사용해 주세요.",
    },
    "NUMBER_FORMAT": {
        "en": "`{field}` must be a plain number (digits, optional thousands commas, up to 2 decimals).",
        "zh": "`{field}` 必须是数字（可带千分位逗号，最多 2 位小数）。",
        "ja": "`{field}` は数値にしてください（桁区切りカンマ可、小数は 2 桁まで）。",
        "ko": "`{field}`는 숫자여야 합니다(천 단위 쉼표 가능, 소수 2자리까지).",
    },
    "NUMBER_NEGATIVE": {
        "en": "`{field}` is negative. Bars and rings on this poster start at 0 and cannot show negative values.",
        "zh": "`{field}` 为负数。本海报的柱形与环形从 0 起画，无法呈现负值。",
        "ja": "`{field}` が負の値です。このポスターの棒と輪は 0 から描くため、負の値は表示できません。",
        "ko": "`{field}`가 음수입니다. 이 포스터의 막대와 링은 0에서 시작하므로 음수를 표시할 수 없습니다.",
    },
    "MONTH_COUNT": {
        "en": "`monthly.values` needs exactly 12 numbers, January to December (got {got}).",
        "zh": "`monthly.values` 需要 1–12 月共 12 个数字（当前 {got} 个）。",
        "ja": "`monthly.values` は 1〜12 月の 12 個の数値が必要です（現在 {got} 個）。",
        "ko": "`monthly.values`에는 1~12월 숫자 12개가 필요합니다(현재 {got}개).",
    },
    "SERIES_EMPTY": {
        "en": "`{field}` adds up to 0, so there is nothing to chart.",
        "zh": "`{field}` 合计为 0，没有可画的数据。",
        "ja": "`{field}` の合計が 0 のため、グラフにできません。",
        "ko": "`{field}` 합계가 0이라 차트로 그릴 수 없습니다.",
    },
    "TOTAL_MISMATCH": {
        "en": "`{field}` says {stated}, but the figures add up to {computed}. Fix the source table or the stated total.",
        "zh": "`{field}` 写的是 {stated}，但各项相加为 {computed}。请核对原表或更正合计。",
        "ja": "`{field}` は {stated} ですが、各値の合計は {computed} です。元データまたは合計を修正してください。",
        "ko": "`{field}`는 {stated}인데 항목 합계는 {computed}입니다. 원본 표 또는 합계를 수정해 주세요.",
    },
    "CHANGE_MISMATCH": {
        "en": "`{field}` says {stated}%, but ({current} - {prior}) / {prior} gives {computed}%.",
        "zh": "`{field}` 写的是 {stated}%，但按 ({current} - {prior}) / {prior} 复算为 {computed}%。",
        "ja": "`{field}` は {stated}% ですが、({current} - {prior}) / {prior} の再計算では {computed}% です。",
        "ko": "`{field}`는 {stated}%인데 ({current} - {prior}) / {prior}로 다시 계산하면 {computed}%입니다.",
    },
    "PRIOR_INVALID": {
        "en": "`{field}` must be greater than 0 to compute a year-on-year change.",
        "zh": "`{field}` 必须大于 0 才能计算同比。",
        "ja": "前年比を計算するには `{field}` が 0 より大きい必要があります。",
        "ko": "전년 대비를 계산하려면 `{field}`가 0보다 커야 합니다.",
    },
    "SHARE_MISMATCH": {
        "en": "`{field}` says {stated}%, but {value} / {total} gives {computed}%.",
        "zh": "`{field}` 写的是 {stated}%，但按 {value} / {total} 复算为 {computed}%。",
        "ja": "`{field}` は {stated}% ですが、{value} / {total} の再計算では {computed}% です。",
        "ko": "`{field}`는 {stated}%인데 {value} / {total}로 다시 계산하면 {computed}%입니다.",
    },
    "AXIS_NOT_ZERO": {
        "en": "`{field}` asks for an axis that does not start at 0. Truncated axes exaggerate differences; remove it.",
        "zh": "`{field}` 要求坐标轴不从 0 开始。截断坐标会夸大差异，请删除该设置。",
        "ja": "`{field}` は 0 から始まらない軸を指定しています。軸の切り詰めは差を誇張するため、削除してください。",
        "ko": "`{field}`가 0에서 시작하지 않는 축을 요청합니다. 축을 자르면 차이가 과장되므로 삭제해 주세요.",
    },
    "SOURCE_REQUIRED": {
        "en": "`{field}` is required: state where the figures come from and how they were counted.",
        "zh": "必须填写 `{field}`：写明数据来源与统计口径。",
        "ja": "`{field}` は必須です。データの出典と集計方法を記載してください。",
        "ko": "`{field}`는 필수입니다. 수치의 출처와 집계 기준을 적어 주세요.",
    },
    "DATE_FORMAT": {
        "en": "`{field}` must be a real calendar date written as YYYY-MM-DD.",
        "zh": "`{field}` 必须是真实存在的日期，格式 YYYY-MM-DD。",
        "ja": "`{field}` は実在する日付を YYYY-MM-DD 形式で指定してください。",
        "ko": "`{field}`는 실제 날짜를 YYYY-MM-DD 형식으로 적어 주세요.",
    },
    "YEAR_RANGE": {
        "en": "`year` must be a four-digit year between 1990 and 2100.",
        "zh": "`year` 必须是 1990–2100 之间的四位年份。",
        "ja": "`year` は 1990〜2100 の 4 桁の年にしてください。",
        "ko": "`year`는 1990~2100 사이의 네 자리 연도여야 합니다.",
    },
    "PERIOD_ORDER": {
        "en": "`period.start` must be on or before `period.end`.",
        "zh": "`period.start` 不能晚于 `period.end`。",
        "ja": "`period.start` は `period.end` 以前にしてください。",
        "ko": "`period.start`는 `period.end`보다 늦을 수 없습니다.",
    },
    "PERIOD_OUTSIDE_YEAR": {
        "en": "`period` must fall inside {year}. Check the dates against the year on the poster.",
        "zh": "`period` 必须落在 {year} 年内，请对照海报年份核对日期。",
        "ja": "`period` は {year} 年内に収めてください。ポスターの年と日付を確認してください。",
        "ko": "`period`는 {year}년 안에 있어야 합니다. 포스터 연도와 날짜를 확인해 주세요.",
    },
    "AS_OF_BEFORE_PERIOD_END": {
        "en": "`as_of` ({as_of}) is earlier than `period.end` ({end}); the period was not finished when the data was taken.",
        "zh": "`as_of`（{as_of}）早于 `period.end`（{end}）：取数时统计区间尚未结束。",
        "ja": "`as_of`（{as_of}）が `period.end`（{end}）より前です。集計時点で対象期間が終わっていません。",
        "ko": "`as_of`({as_of})가 `period.end`({end})보다 빠릅니다. 집계 시점에 대상 기간이 끝나지 않았습니다.",
    },
    "MILESTONE_OUTSIDE_PERIOD": {
        "en": "`{field}` ({date}) is outside the period {start} to {end}.",
        "zh": "`{field}`（{date}）不在统计区间 {start} 至 {end} 内。",
        "ja": "`{field}`（{date}）が対象期間 {start}〜{end} の外です。",
        "ko": "`{field}`({date})가 대상 기간 {start}~{end} 밖에 있습니다.",
    },
    "LAYOUT_LIMIT": {
        "en": "The assembled poster set is too large. Request fewer formats at once.",
        "zh": "组装结果过大，请减少一次生成的画幅。",
        "ja": "生成結果が大きすぎます。一度に作る判型を減らしてください。",
        "ko": "조립 결과가 너무 큽니다. 한 번에 만드는 판형을 줄여 주세요.",
    },
    "INCONSISTENT_FIELDS": {
        "en": "The brief has fields of the wrong type. Check it against the brief format.",
        "zh": "简报中有字段类型不对，请对照简报格式检查。",
        "ja": "ブリーフに型の誤った項目があります。ブリーフ形式を確認してください。",
        "ko": "브리프에 형식이 잘못된 항목이 있습니다. 브리프 형식을 확인해 주세요.",
    },
}

WARNINGS = {
    "RANKING_REORDERED": {
        "en": "Ranking entries were not in descending order; they were sorted by value.",
        "zh": "排行项未按降序给出，已按数值重新排序。",
        "ja": "ランキングが降順ではなかったため、値の大きい順に並べ替えました。",
        "ko": "순위 항목이 내림차순이 아니어서 값 기준으로 정렬했습니다.",
    },
    "RANKING_TIE": {
        "en": "Ranking has tied values; tied entries share a rank and keep the order given.",
        "zh": "排行中有并列数值：并列项同名次，保留给定顺序。",
        "ja": "ランキングに同値があります。同値は同順位とし、入力順を保ちます。",
        "ko": "순위에 동점이 있습니다. 동점 항목은 같은 순위로, 입력 순서를 유지합니다.",
    },
    "MILESTONES_REORDERED": {
        "en": "Milestones were not in date order; they were sorted by date.",
        "zh": "里程碑未按日期顺序给出，已按日期排序。",
        "ja": "マイルストーンが日付順ではなかったため、日付順に並べ替えました。",
        "ko": "마일스톤이 날짜순이 아니어서 날짜순으로 정렬했습니다.",
    },
    "SHARE_ROUNDING": {
        "en": "Rounded shares add up to {sum}%, not 100.0%. The poster prints a rounding note; figures are not adjusted.",
        "zh": "取整后的占比合计为 {sum}%（非 100.0%）。海报会印出取整说明，不调整数字。",
        "ja": "四捨五入後の構成比の合計は {sum}% です（100.0% ではありません）。注記を印字し、数値は調整しません。",
        "ko": "반올림한 비중의 합계가 {sum}%입니다(100.0% 아님). 포스터에 반올림 주석을 넣고 수치는 조정하지 않습니다.",
    },
    "PARTIAL_PERIOD": {
        "en": "The period does not cover the whole calendar year; the poster prints the exact period.",
        "zh": "统计区间未覆盖整个自然年；海报会印出准确区间。",
        "ja": "対象期間が暦年全体ではありません。ポスターに正確な期間を印字します。",
        "ko": "대상 기간이 한 해 전체가 아닙니다. 포스터에 정확한 기간을 표기합니다.",
    },
    "FREE_TEXT_NUMBERS": {
        "en": "{count} number(s) in free text do not match any checked figure ({fields}). Check them by hand.",
        "zh": "自由文本中有 {count} 个数字未对应任何已核对数据（{fields}），请人工核对。",
        "ja": "自由記述中の数値 {count} 件は検算済みの数値と一致しません（{fields}）。手作業で確認してください。",
        "ko": "자유 텍스트의 숫자 {count}개가 검증된 수치와 일치하지 않습니다({fields}). 직접 확인해 주세요.",
    },
    "CLAIM_REVIEW": {
        "en": "`{field}` uses a superlative or ranking claim. Keep it only if you can show the basis.",
        "zh": "`{field}` 含有绝对化或排名式表述，能出示依据才保留。",
        "ja": "`{field}` に最上級・順位の表現があります。根拠を示せる場合のみ残してください。",
        "ko": "`{field}`에 최상급 또는 순위 표현이 있습니다. 근거를 제시할 수 있을 때만 유지해 주세요.",
    },
    "NO_PRIOR_YEAR": {
        "en": "No prior-year total was given, so the poster shows no year-on-year change for the headline figure.",
        "zh": "未提供上年合计，海报不显示主数字的同比。",
        "ja": "前年の合計がないため、主要数値の前年比は表示しません。",
        "ko": "전년 합계가 없어 대표 수치의 전년 대비를 표시하지 않습니다.",
    },
    "DATES_REVIEW": {
        "en": "Check the year, period and seasonal wording against this year's calendar before publishing.",
        "zh": "发布前请按当年日历核对年份、统计区间与节点用语。",
        "ja": "公開前に、年・対象期間・季節の表現を当年のカレンダーで確認してください。",
        "ko": "게시 전에 연도, 대상 기간, 시즌 문구를 올해 달력과 대조해 확인해 주세요.",
    },
}

_ACTIVE = re.compile(
    r"<\s*[/!?]?\s*[A-Za-z]|javascript\s*:|\bon[a-z]+\s*=|\b(?:srcset|action|formaction|poster|http-equiv|xml:base|ping|src|href|xmlns)\s*="
    r"|@import\b|image-set\s*\(|\burl\s*\(|data\s*:\s*(?:image|video|audio)/|\\[0-9a-fA-F]|&#?[A-Za-z0-9]{2,8};",
    re.IGNORECASE,
)
_CLAIMS = re.compile(
    r"\b(?:no\.?\s?1|number one|best|biggest|largest|fastest|world[- ]class|unbeatable|leading)\b"
    r"|第一|最大|最强|最佳|领先|顶级|No\.1|日本一|世界一|業界一|最高|最大級|최고|최대|1위|업계 1",
    re.IGNORECASE,
)
_ZERO_WIDTH = re.compile("[\u200b\u200c\u200d\u2060\ufeff\u00ad]")


def message(code: str, lang: str, **kw) -> str:
    table = MESSAGES.get(code) or WARNINGS.get(code) or {}
    text = table.get(lang) or table.get("en") or code
    for name, value in kw.items():
        text = text.replace("{" + name + "}", str(value))
    return text


def error(code: str, field: str, lang: str, **kw) -> dict:
    kw.setdefault("field", field)
    return {"code": code, "field": field, "message": message(code, lang, **kw), "severity": "error"}


def warning(code: str, field: str, lang: str, **kw) -> dict:
    kw.setdefault("field", field)
    return {"code": code, "field": field, "message": message(code, lang, **kw), "severity": "warning"}


def encoded_size(data) -> int:
    return len(json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8"))


def clean_text(value) -> str:
    """Trim, NFC-normalise and collapse whitespace; drop zero-width characters."""
    if value is None:
        return ""
    text = unicodedata.normalize("NFC", str(value))
    text = _ZERO_WIDTH.sub("", text)
    return re.sub(r"\s+", " ", text).strip()


def visual_len(text: str) -> int:
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in text)


def is_unsafe(text: str) -> bool:
    return bool(_ACTIVE.search(unicodedata.normalize("NFKC", text)))


def has_claim(text: str) -> bool:
    return bool(_CLAIMS.search(unicodedata.normalize("NFKC", text)))


def walk_strings(node, root=""):
    if isinstance(node, dict):
        for key, value in node.items():
            yield from walk_strings(value, (root + "." + str(key)) if root else str(key))
    elif isinstance(node, list):
        for n, value in enumerate(node):
            yield from walk_strings(value, "%s[%d]" % (root, n))
    elif isinstance(node, str):
        yield root, node
