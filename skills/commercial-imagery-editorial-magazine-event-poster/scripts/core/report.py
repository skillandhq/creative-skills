"""Human-readable audit report in four languages (IMG-172)."""

from __future__ import annotations

TEXT = {
    "title": {"en": "Event kit audit", "zh": "活动物料审计报告", "ja": "イベントキット監査レポート", "ko": "행사 키트 점검 보고서"},
    "facts": {"en": "Facts printed on the kit", "zh": "物料上印出的事实", "ja": "各素材に記載した事実", "ko": "제작물에 인쇄된 사실"},
    "surfaces": {"en": "Surfaces", "zh": "成品清单", "ja": "制作物一覧", "ko": "제작물 목록"},
    "ledger": {"en": "Fact ledger (each fact appears word for word)", "zh": "事实台账（逐字一致核对）",
               "ja": "事実台帳（一字一句の一致を確認）", "ko": "사실 대조표(글자 그대로 일치 확인)"},
    "checks": {"en": "Guards", "zh": "守卫检查", "ja": "ガード項目", "ko": "가드 점검"},
    "warnings": {"en": "Notes", "zh": "提示", "ja": "注意事項", "ko": "참고 사항"},
    "none": {"en": "None.", "zh": "无。", "ja": "なし。", "ko": "없음."},
    "before": {"en": "Before you publish", "zh": "发布前请确认", "ja": "公開前の確認", "ko": "게시 전 확인"},
    "field": {"en": "Fact", "zh": "事实", "ja": "項目", "ko": "항목"},
    "value": {"en": "Printed as", "zh": "印出内容", "ja": "表記", "ko": "표기"},
    "file": {"en": "File", "zh": "文件", "ja": "ファイル", "ko": "파일"},
    "size": {"en": "Pixels", "zh": "像素", "ja": "ピクセル", "ko": "픽셀"},
    "present": {"en": "Facts found", "zh": "事实命中", "ja": "一致した事実", "ko": "일치한 사실"},
}
REMINDERS = {
    "en": ("Check the date, time, venue and registration terms against the organiser's final confirmation.",
           "Use only photographs and logos you are licensed to use; speaker cards carry initials, not portraits.",
           "Post and print the files yourself. This skill never publishes or messages anyone."),
    "zh": ("请对照主办方最终确认，再核对一次日期、时间、地点和报名条件。",
           "只使用已获授权的照片和标识；讲者卡只放姓名首字母徽记，不放肖像。",
           "请自行发布和印刷，本款不会代为发布或群发消息。"),
    "ja": ("日時・会場・申込条件を主催者の最終確認と照合してください。",
           "使用許諾を得た写真とロゴのみを使ってください。登壇者カードは肖像ではなくイニシャルを掲載します。",
           "投稿と印刷はご自身で行ってください。このスキルが自動で公開や送信を行うことはありません。"),
    "ko": ("날짜, 시간, 장소, 신청 조건을 주최 측 최종 확인과 대조해 주세요.",
           "사용 허락을 받은 사진과 로고만 사용해 주세요. 연사 카드는 인물 사진이 아닌 이니셜을 넣습니다.",
           "게시와 인쇄는 직접 진행해 주세요. 이 스킬은 자동으로 게시하거나 메시지를 보내지 않습니다."),
}
FACT_NAMES = {
    "title": {"en": "Title", "zh": "标题", "ja": "タイトル", "ko": "제목"},
    "date_long": {"en": "Date", "zh": "日期", "ja": "開催日", "ko": "날짜"},
    "weekday": {"en": "Weekday (computed)", "zh": "星期（推算）", "ja": "曜日（算出）", "ko": "요일(계산)"},
    "time_text": {"en": "Time", "zh": "时间", "ja": "時間", "ko": "시간"},
    "doors_text": {"en": "Doors", "zh": "入场", "ja": "開場", "ko": "입장"},
    "venue_name": {"en": "Venue", "zh": "地点", "ja": "会場", "ko": "장소"},
    "address": {"en": "Address", "zh": "地址", "ja": "住所", "ko": "주소"},
    "admission": {"en": "Admission", "zh": "费用", "ja": "料金", "ko": "참가비"},
    "deadline": {"en": "Registration deadline", "zh": "报名截止", "ja": "申込締切", "ko": "신청 마감"},
    "condition": {"en": "Registration terms", "zh": "报名条件", "ja": "申込条件", "ko": "신청 조건"},
    "link": {"en": "Link (plain text)", "zh": "链接（纯文本）", "ja": "リンク（テキスト）", "ko": "링크(텍스트)"},
}


def _cell(text) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def build_audit_md(data: dict, audit: dict, warnings: list, cards: list, ledger: list, meta: dict, lang: str) -> str:
    t = {key: value.get(lang) or value["en"] for key, value in TEXT.items()}
    reg = data["registration"]
    deadline = ""
    if reg:
        deadline = ("%s %s" % (reg["date_long"], reg["time_text"])).strip() + " \u2014 " + reg["gap_text"]
    rows = [("title", data["title"]), ("date_long", data["date_long"]), ("weekday", data["weekday"]),
            ("time_text", data["time_text"]), ("doors_text", data["doors_text"]), ("venue_name", data["venue_name"]),
            ("address", data["address"]), ("admission", data["admission"]), ("deadline", deadline),
            ("condition", data["condition"]), ("link", data["link"])]
    out = ["# %s \u2014 %s" % (t["title"], data["title"]), "",
           "- mood: `%s` \u00b7 lang: `%s` \u00b7 photo: `%s` \u00b7 status: **%s**"
           % (meta["mood"], lang, meta["photo_treatment"] if data["has_hero"] else "none", audit["status"]), "",
           "## %s" % t["facts"], "", "| %s | %s |" % (t["field"], t["value"]), "|---|---|"]
    for key, value in rows:
        if value:
            out.append("| %s | %s |" % (FACT_NAMES[key].get(lang) or FACT_NAMES[key]["en"], _cell(value)))
    out += ["", "## %s" % t["surfaces"], "", "| %s | %s | %s |" % (t["file"], t["size"], t["present"]), "|---|---|---|"]
    for card in cards:
        hits = [x for x in ledger if x["surface"] == card["id"]]
        found = sum(1 for x in hits if x["present"])
        px = "%d\u00d7%d" % (card["width"] * card["scale"], card["height"] * card["scale"])
        out.append("| `%s` | %s | %d/%d |" % (card["filename"], px, found, len(hits)))
        if card.get("pdf"):
            out.append("| `%s` | %d\u00d7%d mm | %d/%d |" % (card["pdf"]["filename"], card["pdf"]["page_mm"][0],
                                                          card["pdf"]["page_mm"][1], found, len(hits)))
    out += ["", "## %s" % t["checks"], ""]
    for key in sorted(audit["checks"]):
        out.append("- `%s`: %s" % (key, audit["checks"][key]))
    for item in meta["contrast"]:
        out.append("- `contrast.%s`: %s:1 (%s)" % (item["pair"], item["ratio"], "AA" if item["aa"] else "large text only"))
    out += ["", "## %s" % t["warnings"], ""]
    if warnings:
        out += ["- `%s` (%s): %s" % (w["code"], w["field"], w["message"]) for w in warnings]
    else:
        out.append(t["none"])
    out += ["", "## %s" % t["before"], ""]
    out += ["- " + line for line in (REMINDERS.get(lang) or REMINDERS["en"])]
    return "\n".join(out) + "\n"
