"""Fact tracing (every printed fact matches the brief character for character) and the audit report."""

from __future__ import annotations

from .i18n import WEEKDAYS
from .typeset import esc

HEADINGS = {
    "title": {"en": "Poster kit audit", "zh": "海报套件核对报告", "ja": "ポスターキット確認レポート", "ko": "포스터 키트 점검 보고서"},
    "facts": {"en": "Facts printed exactly as written in the brief", "zh": "与简报逐字一致的信息", "ja": "ブリーフと一字一句同じ情報", "ko": "브리프와 글자 그대로 일치하는 정보"},
    "calendar": {"en": "Calendar and order checks", "zh": "日期、星期与先后顺序", "ja": "日付・曜日・順序の確認", "ko": "날짜·요일·순서 확인"},
    "rights": {"en": "Portrait, logo and partner rights", "zh": "肖像、标识与合作方授权", "ja": "肖像・ロゴ・協力団体の許諾", "ko": "초상·로고·협력 기관 사용 허락"},
    "wording": {"en": "Inclusive wording", "zh": "招募用语", "ja": "募集表現", "ko": "모집 문구"},
    "colour": {"en": "Colour contrast (WCAG, target 4.5:1)", "zh": "配色对比度（WCAG，目标 4.5:1）", "ja": "配色コントラスト（WCAG、目標 4.5:1）", "ko": "색 대비 (WCAG, 목표 4.5:1)"},
    "files": {"en": "Files in this run", "zh": "本次文件", "ja": "今回のファイル", "ko": "이번 파일"},
    "todo": {"en": "Before you publish", "zh": "发布前请确认", "ja": "公開前の確認", "ko": "게시 전 확인"},
}
TODO = {
    "en": ["Read every date, time, place and condition once more against the organiser's source.",
           "Keep written consent for each portrait, logo and partner name on file.",
           "Publishing and sending stay manual; this kit only makes files."],
    "zh": ["对照主办方原始信息，再读一遍日期、时间、地点和报名条件。", "每位嘉宾的肖像、每个标识和合作方名称都留存书面授权。", "发布和发送由你手动完成，本套件只生成文件。"],
    "ja": ["日付・時刻・会場・申込条件を主催者の元情報ともう一度照合してください。", "肖像・ロゴ・協力団体名の許諾は書面で保管してください。", "公開と送信は手動で行ってください。このキットはファイルを作るだけです。"],
    "ko": ["날짜, 시간, 장소, 신청 조건을 주최 측 원본과 한 번 더 대조하세요.", "초상, 로고, 협력 기관명 사용 허락은 서면으로 보관하세요.", "게시와 발송은 직접 진행하세요. 이 키트는 파일만 만듭니다."],
}


def fact_list(data: dict) -> list:
    facts = [("event.start_time", data["start"]), ("event.end_time", data["end"]),
             ("event.timezone", data["timezone"]), ("event.venue", data["venue"]),
             ("event.address", data["address"]), ("registration.deadline_time", data["dl_time"]),
             ("registration.fee", data["fee"]), ("registration.capacity", data["capacity"]),
             ("registration.how", data["how"])]
    facts += [("registration.conditions[%d]" % n, c) for n, c in enumerate(data["conditions"])]
    return [(field, value) for field, value in facts if value]


def trace_facts(data: dict, cards: list) -> tuple:
    """Each fact must appear unchanged on at least one card; returns (rows, missing fields)."""
    rows, missing = [], []
    for field, value in fact_list(data):
        needle = esc(value)
        where = [card["id"] for card in cards if needle in card["body_html"]]
        rows.append({"field": field, "value": value, "cards": where, "verbatim": bool(where)})
        if not where:
            missing.append(field)
    return rows, missing


def _h(key: str, lang: str) -> str:
    return HEADINGS[key].get(lang) or HEADINGS[key]["en"]


# Body sentences of the report. English is the fallback for any key or language not listed.
BODY = {
    "meta": {"en": "- Style: `%s` · Language: `%s` · Formats: `%s` · Paper: `%s`", "zh": "- 风格：`%s` · 语言：`%s` · 输出范围：`%s` · 纸张：`%s`",
             "ja": "- スタイル：`%s` · 言語：`%s` · 出力範囲：`%s` · 用紙：`%s`", "ko": "- 스타일: `%s` · 언어: `%s` · 출력 범위: `%s` · 용지: `%s`"},
    "table": {"en": "| Field | Value | Cards |", "zh": "| 字段 | 内容 | 所在卡片 |", "ja": "| 項目 | 内容 | 掲載カード |", "ko": "| 필드 | 내용 | 실린 카드 |"},
    "weekday": {"en": "- `%s` %s is a %s (brief: %s)", "zh": "- `%s` %s 是%s（简报写的是：%s）",
                "ja": "- `%s` %s は%s（ブリーフの記載：%s）", "ko": "- `%s` %s: %s (브리프 기재: %s)"},
    "unstated": {"en": "not stated in brief", "zh": "未写", "ja": "記載なし", "ko": "기재 없음"},
    "ok": {"en": "- %s: OK", "zh": "- %s：通过", "ja": "- %s：OK", "ko": "- %s: 통과"},
    "right": {"en": "- %s - %s: confirmed in brief%s", "zh": "- %s - %s：简报中已确认%s", "ja": "- %s - %s：ブリーフで確認済み%s", "ko": "- %s - %s: 브리프에서 확인됨%s"},
    "owner": {"en": " (rights holder: %s)", "zh": "（权利人：%s）", "ja": "（権利者：%s）", "ko": " (권리자: %s)"},
    "no_rights": {"en": "- No portrait, logo or partner name used; speaker images are drawn placeholders.",
                  "zh": "- 未使用肖像、标识或合作方名称；讲者图为程序绘制的占位头像。",
                  "ja": "- 肖像・ロゴ・協力団体名は使っていません。登壇者の画像は描画したプレースホルダーです。",
                  "ko": "- 초상, 로고, 협력 기관명을 쓰지 않았습니다. 연사 이미지는 그려 넣은 자리 표시용입니다."},
    "hit": {"en": "- `%s`: \"%s\" (%s) - kept with stated basis: %s", "zh": "- `%s`：「%s」（%s）- 因简报写明理由而保留：%s",
            "ja": "- `%s`：「%s」（%s）- 記載された理由により残しました：%s", "ko": "- `%s`: \"%s\" (%s) - 기재된 사유에 따라 유지: %s"},
    "no_hits": {"en": "- No exclusionary phrase found in the %d-pattern lexicon scan.", "zh": "- 按 %d 条规则的词库扫描，未发现排除性用语。",
                "ja": "- %d パターンの語彙スキャンで、排除的な表現は見つかりませんでした。", "ko": "- %d개 패턴의 어휘 검사에서 배제적 표현이 발견되지 않았습니다."},
    "contrast": {"en": "- %s: %s on %s, %.2f:1", "zh": "- %s：%s 对 %s，%.2f:1", "ja": "- %s：%s / 背景 %s、%.2f:1", "ko": "- %s: %s / 배경 %s, %.2f:1"},
    "tuned": {"en": "- Brand %s colour %s tuned to %s (%s).", "zh": "- 品牌%s %s 已调整为 %s（%s）。",
              "ja": "- ブランドの%s %s を %s に調整しました（%s）。", "ko": "- 브랜드 %s %s → %s (%s)."},
    "tuned_why": {"zh": "调整明度以达到目标对比度", "ja": "目標コントラストに届くよう明度を調整", "ko": "목표 대비에 맞춰 명도 조정"},
    "pdf": {"en": "- `%s` %d x %d mm, 1 page", "zh": "- `%s` %d x %d mm，1 页", "ja": "- `%s` %d x %d mm、1 ページ", "ko": "- `%s` %d x %d mm, 1쪽"},
    "warnings": {"en": "Warnings", "zh": "提醒", "ja": "注意事項", "ko": "주의 사항"},
    "warn_basis": {"zh": "`%s` 含有限制参与者的用语，因简报写明了理由而保留；请确认在发布地合法。",
                   "ja": "`%s` に参加者を限定する表現があります。ブリーフに理由が記載されているため残しました。公開先の地域で適法か確認してください。",
                   "ko": "`%s`에 참가 대상을 제한하는 표현이 있습니다. 브리프에 사유가 적혀 있어 유지했습니다. 게시 지역에서 적법한지 확인하세요."},
}
TERMS = {
    "start before end": {"zh": "开始时间早于结束时间", "ja": "開始が終了より前", "ko": "시작이 종료보다 앞섬"},
    "deadline not after start": {"zh": "报名截止不晚于活动开始", "ja": "締切が開始より後でない", "ko": "마감이 시작보다 늦지 않음"},
    "agenda rows in running order inside event hours": {"zh": "日程按时间先后排列，且在活动时段内", "ja": "タイムテーブルが時刻順でイベント時間内", "ko": "일정이 시간순이며 행사 시간 안에 있음"},
    "portrait": {"zh": "肖像", "ja": "肖像", "ko": "초상"}, "logo": {"zh": "标识", "ja": "ロゴ", "ko": "로고"},
    "partner names": {"zh": "合作方名称", "ja": "協力団体名", "ko": "협력 기관명"},
    "age": {"zh": "年龄", "ja": "年齢", "ko": "나이"}, "gender": {"zh": "性别", "ja": "性別", "ko": "성별"},
    "origin": {"zh": "国籍、民族或籍贯", "ja": "国籍・民族・出身地", "ko": "국적·민족·출신지"},
    "family": {"zh": "婚育状况", "ja": "婚姻・家族の状況", "ko": "혼인·가족 상황"},
    "disability": {"zh": "残障或健康状况", "ja": "障害・健康状態", "ko": "장애·건강 상태"},
    "religion": {"zh": "宗教或信仰", "ja": "宗教・信条", "ko": "종교·신념"}, "appearance": {"zh": "外貌", "ja": "容姿", "ko": "외모"},
    "title on background": {"zh": "标题与底色", "ja": "タイトルと背景", "ko": "제목과 배경"},
    "title on art tint": {"zh": "标题与主视觉浅色", "ja": "タイトルとアートの淡色", "ko": "제목과 아트 옅은 색"},
    "muted text": {"zh": "次要文字", "ja": "補助テキスト", "ko": "보조 텍스트"},
    "accent text": {"zh": "强调色文字", "ja": "アクセントの文字", "ko": "강조색 텍스트"},
    "band text": {"zh": "信息带文字", "ja": "情報帯の文字", "ko": "정보 띠 텍스트"},
    "band muted": {"zh": "信息带次要文字", "ja": "情報帯の補助テキスト", "ko": "정보 띠 보조 텍스트"},
    "band accent": {"zh": "信息带强调色", "ja": "情報帯のアクセント", "ko": "정보 띠 강조색"},
    "chip text": {"zh": "标签文字", "ja": "ラベルの文字", "ko": "라벨 텍스트"},
    "date numeral": {"zh": "日期数字", "ja": "日付の数字", "ko": "날짜 숫자"},
    "primary": {"zh": "主色", "ja": "メインカラー", "ko": "주색"}, "secondary": {"zh": "辅色", "ja": "サブカラー", "ko": "보조색"},
}


def _b(key: str, lang: str) -> str:
    return BODY[key].get(lang) or BODY[key]["en"]


def _t(term: str, lang: str) -> str:
    return (TERMS.get(term) or {}).get(lang) or term


def _weekday(name: str, lang: str) -> str:
    return WEEKDAYS[lang][WEEKDAYS["en"].index(name)] if lang in WEEKDAYS and name in WEEKDAYS["en"] else name


def audit_markdown(meta: dict, audit: dict, brand: dict, warnings: list, cards: list, printing, lang: str) -> str:
    out = ["# %s" % _h("title", lang), "",
           _b("meta", lang) % (meta["style"], lang, meta["formats"], meta["paper"]), ""]
    out += ["## %s" % _h("facts", lang), "", _b("table", lang), "|---|---|---|"]
    for row in audit["facts"]:
        out.append("| `%s` | %s | %s |" % (row["field"], row["value"].replace("|", "/"), ", ".join(row["cards"])))
    out += ["", "## %s" % _h("calendar", lang), ""]
    for row in audit["weekday_checks"]:
        stated = row["stated"] if row["stated"] else _b("unstated", lang)
        out.append(_b("weekday", lang) % (row["field"], row["date"], _weekday(row["computed"], lang), stated))
    for row in audit["order_checks"]:
        out.append(_b("ok", lang) % _t(row["check"], lang))
    out += ["", "## %s" % _h("rights", lang), ""]
    if audit["rights"]:
        for row in audit["rights"]:
            owner = _b("owner", lang) % row["owner"] if row.get("owner") else ""
            out.append(_b("right", lang) % (_t(row["asset"], lang), row["subject"], owner))
    else:
        out.append(_b("no_rights", lang))
    out += ["", "## %s" % _h("wording", lang), ""]
    if audit["wording_hits"]:
        for hit in audit["wording_hits"]:
            out.append(_b("hit", lang) % (hit["field"], hit["match"], _t(hit["category"], lang), audit.get("eligibility_basis") or ""))
    else:
        out.append(_b("no_hits", lang) % audit["lexicon_size"])
    out += ["", "## %s" % _h("colour", lang), ""]
    for row in audit["contrast"]:
        out.append(_b("contrast", lang) % (_t(row["pair"], lang), row["fg"], row["bg"], row["ratio"]))
    for row in brand.get("adjusted") or []:
        out.append(_b("tuned", lang) % (_t(row["role"], lang), row["from"], row["to"], BODY["tuned_why"].get(lang) or row["reason"]))
    out += ["", "## %s" % _h("files", lang), ""]
    for card in cards:
        scale = card["scale"]
        out.append("- `%s` %d x %d px" % (card["filename"], card["width"] * scale, card["height"] * scale))
    if printing:
        out.append(_b("pdf", lang) % (printing["filename"], printing["page_mm"][0], printing["page_mm"][1]))
    if warnings:
        basis = BODY["warn_basis"].get(lang)
        out += ["", "## %s" % _b("warnings", lang), ""]
        out += ["- [%s] %s" % (w["code"], basis % w["field"] if basis and w["code"] == "EXCLUSIONARY_WORDING_JUSTIFIED" else w["message"])
                for w in warnings]
    out += ["", "## %s" % _h("todo", lang), ""] + ["- " + line for line in TODO.get(lang, TODO["en"])]
    return "\n".join(out) + "\n"
