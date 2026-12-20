"""Four-language labels, date and money formats for the Frosted Glass Proposal Deck."""

from __future__ import annotations

import datetime as _dt
from decimal import Decimal

VALID_LANGS = ("en", "zh", "ja", "ko")
_IX = {"en": 0, "zh": 1, "ja": 2, "ko": 3}
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")

# code: (symbol, decimal places)
CURRENCIES = {
    "USD": ("$", 2), "EUR": ("€", 2), "GBP": ("£", 2), "CNY": ("¥", 2), "JPY": ("¥", 0), "KRW": ("₩", 0),
    "HKD": ("HK$", 2), "SGD": ("S$", 2), "AUD": ("A$", 2), "CAD": ("C$", 2), "TWD": ("NT$", 2), "CHF": ("CHF ", 2),
}

LABELS = {
    "proposal_for": ("Proposal for %s", "致 %s 的提案", "%s 様へのご提案", "%s 제안서"),
    "prepared_for": ("Prepared for", "提案对象", "ご提案先", "제안 대상"),
    "prepared_by": ("Prepared by", "提案方", "ご提案元", "제안사"),
    "valid_until": ("Valid until", "有效期至", "有効期限", "유효 기한"),
    "date": ("Date", "日期", "日付", "날짜"),
    "reference": ("Ref.", "编号", "案件番号", "문서 번호"),
    "k_summary": ("At a glance", "提案概览", "ご提案の概要", "한눈에 보기"),
    "k_problem": ("The problem", "现状与问题", "現状の課題", "현재의 문제"),
    "k_solution": ("Our approach", "解决方案", "ご提案内容", "해결 방안"),
    "k_scope": ("Scope", "工作范围", "作業範囲", "작업 범위"),
    "k_milestones": ("Milestones", "里程碑", "マイルストーン", "마일스톤"),
    "k_investment": ("Investment", "报价", "お見積り", "견적"),
    "k_payment": ("Payment and terms", "付款与条款", "お支払いと条件", "결제 및 조건"),
    "k_next": ("Next steps", "下一步", "次のステップ", "다음 단계"),
    "k_closing": ("Thank you", "谢谢", "ありがとうございました", "감사합니다"),
    "total_investment": ("Total investment", "项目总价", "お見積り総額", "총 견적 금액"),
    "timeline": ("Timeline", "项目周期", "期間", "기간"),
    "kickoff": ("Kick-off", "启动日", "開始日", "착수일"),
    "final_delivery": ("Final delivery", "最终交付", "最終納品", "최종 납품"),
    "weeks": ("%s weeks", "%s 周", "%s 週間", "%s주"),
    "week_one": ("1 week", "1 周", "1 週間", "1주"),
    "days": ("%s days", "%s 天", "%s 日間", "%s일"),
    "in_scope": ("Included", "包含", "含まれるもの", "포함"),
    "out_scope": ("Not included", "不包含", "含まれないもの", "미포함"),
    "assumptions": ("Assumptions", "前提条件", "前提条件", "전제 조건"),
    "th_no": ("#", "#", "No.", "No."),
    "th_item": ("Item", "项目", "項目", "항목"),
    "th_qty": ("Qty", "数量", "数量", "수량"),
    "th_unit": ("Unit", "单位", "単位", "단위"),
    "th_price": ("Unit price", "单价", "単価", "단가"),
    "th_amount": ("Amount", "金额", "金額", "금액"),
    "subtotal": ("Subtotal", "小计", "小計", "소계"),
    "discount": ("Discount", "折扣", "お値引き", "할인"),
    "tax": ("Tax", "税费", "消費税等", "세금"),
    "total": ("Total", "合计", "合計", "합계"),
    "after_discount": ("After discount", "折后金额", "値引き後", "할인 후 금액"),
    "prices_note": ("Prices as stated by %s. Valid until %s.", "价格由 %s 提供，有效期至 %s。",
                    "価格は %s の提示によるものです。有効期限：%s。", "가격은 %s 가 제시한 금액입니다. 유효 기한: %s."),
    "tax_excluded": ("Tax is not included in this quote.", "本报价不含税。", "本見積りに税は含まれていません。",
                     "본 견적에는 세금이 포함되어 있지 않습니다."),
    "payment_schedule": ("Payment schedule", "付款安排", "お支払いスケジュール", "결제 일정"),
    "terms": ("Terms", "条款", "条件", "조건"),
    "owner": ("Owner", "负责人", "担当", "담당"),
    "due": ("Due", "截止", "期限", "기한"),
    "contact": ("Contact", "联系方式", "お問い合わせ", "연락처"),
    "continued": ("%s (continued, %d of %d)", "%s（续，第 %d / %d 页）", "%s（続き %d / %d）", "%s (계속, %d / %d)"),
    "source": ("Source: %s", "来源：%s", "出典：%s", "출처: %s"),
    "items_count": ("%d line items", "共 %d 项", "全 %d 項目", "총 %d개 항목"),
    "sheet_quote": ("Quote", "报价表", "見積書", "견적서"),
    "quote_title": ("Quote %s", "报价单 %s", "お見積書 %s", "견적서 %s"),
    "step": ("Step %d", "第 %d 步", "ステップ %d", "%d단계"),
    "phase": ("Phase %d", "阶段 %d", "フェーズ %d", "%d단계"),
    "deliverable": ("Deliverable", "交付物", "成果物", "산출물"),
}

NOTES = {
    "cover": ("Open with who the proposal is for and how long it stays valid. Do not read the title aloud twice.",
              "开场说明提案对象与有效期，标题不必重复念。", "提案先と有効期限を伝えてから始めます。タイトルの読み上げは一度で十分です。",
              "누구를 위한 제안인지와 유효 기한을 먼저 말합니다. 제목은 한 번만 읽습니다."),
    "summary": ("Give the three figures first: total, duration, start. Every figure here is computed from the quote and "
                "the milestone dates in the brief.", "先讲三个数字：总价、周期、启动日。这些数字都由简报里的报价与里程碑日期算出。",
                "最初に総額・期間・開始日の三つを伝えます。数値はすべてブリーフの見積りと日程から算出しています。",
                "총액, 기간, 착수일 세 가지를 먼저 말합니다. 수치는 모두 브리프의 견적과 일정에서 계산한 것입니다."),
    "problem": ("State the problem in the client's own words. Name the source of each figure when you point at it.",
                "用客户自己的话讲问题；指到每个数字时说明来源。", "お客様の言葉で課題を述べます。数値を示すときは出典を添えます。",
                "고객의 표현으로 문제를 말합니다. 수치를 가리킬 때는 출처를 함께 말합니다."),
    "solution": ("One sentence per pillar. Link each pillar back to one problem from the previous slide.",
                 "每个支柱一句话，并对应上一页的一个问题。", "柱ごとに一文で。前のスライドの課題と一つずつ結び付けます。",
                 "축마다 한 문장으로 설명하고 앞 장의 문제와 하나씩 연결합니다."),
    "scope": ("Read the not-included list aloud. It prevents most later disputes.", "把「不包含」逐条念出来，可以避免多数后续争议。",
              "「含まれないもの」は読み上げます。後の行き違いを防げます。", "'미포함' 항목은 소리 내어 읽습니다. 이후의 분쟁을 줄여 줍니다."),
    "milestones": ("Dates come from the brief; durations are counted from them. Say what the client receives at each point.",
                   "日期来自简报，周期由日期算出。说明每个节点客户会拿到什么。", "日付はブリーフのもので、期間はそこから数えています。各時点で何を納めるかを伝えます。",
                   "날짜는 브리프의 값이며 기간은 그 날짜로 계산했습니다. 각 시점에 무엇을 전달하는지 말합니다."),
    "investment": ("Every amount was recomputed with decimal arithmetic and matches the quote sheet. Change prices in the "
                   "brief, not on the slide.", "所有金额已用十进制精确核算，并与报价表一致。改价请改简报，不要只改幻灯片。",
                   "金額はすべて十進演算で再計算し、見積書と一致しています。価格はスライドではなくブリーフで変更します。",
                   "모든 금액은 십진 연산으로 다시 계산했고 견적서와 일치합니다. 가격은 슬라이드가 아니라 브리프에서 바꿉니다."),
    "payment": ("The instalments add up to the total exactly. Confirm the terms with the client before signing.",
                "各期付款之和与合计完全一致。签约前与客户确认条款。", "分割額の合計は総額と一致します。契約前に条件をお客様と確認します。",
                "분할 금액의 합은 총액과 정확히 일치합니다. 계약 전에 조건을 고객과 확인합니다."),
    "next": ("End with the first step and its date. Ask who owns it on the client side.", "以第一步和它的日期收尾，并确认客户方负责人。",
             "最初のステップと期日で締めます。お客様側の担当者を確認します。", "첫 단계와 날짜로 마무리하고 고객 측 담당자를 확인합니다."),
    "closing": ("Leave this slide up during questions.", "问答环节停留在这一页。", "質疑の間はこのスライドを表示します。",
                "질의응답 동안 이 슬라이드를 띄워 둡니다."),
}


def lab(key: str, lang: str) -> str:
    return LABELS[key][_IX[lang]]


def note(kind: str, lang: str) -> str:
    return NOTES[kind][_IX[lang]]


def parse_date(raw):
    """ISO YYYY-MM-DD -> date, or None."""
    if not isinstance(raw, str) or len(raw.strip()) != 10:
        return None
    try:
        return _dt.date.fromisoformat(raw.strip())
    except ValueError:
        return None


def fmt_date(d, lang: str, short: bool = False) -> str:
    if lang == "en":
        return "%d %s" % (d.day, _MONTHS[d.month - 1]) if short else "%d %s %d" % (d.day, _MONTHS[d.month - 1], d.year)
    if lang == "ko":
        return "%d월 %d일" % (d.month, d.day) if short else "%d년 %d월 %d일" % (d.year, d.month, d.day)
    return "%d月%d日" % (d.month, d.day) if short else "%d年%d月%d日" % (d.year, d.month, d.day)


def month_label(d, lang: str) -> str:
    if lang == "en":
        return _MONTHS[d.month - 1]
    return ("%d월" if lang == "ko" else "%d月") % d.month


def group(value: Decimal, places: int) -> str:
    q = value.quantize(Decimal(1).scaleb(-places)) if places else value.quantize(Decimal(1))
    text = "{:,}".format(q)
    return text


def money(value: Decimal, currency: str) -> str:
    symbol, places = CURRENCIES[currency]
    sign = "-" if value < 0 else ""
    return "%s%s%s" % (sign, symbol, group(abs(value), places))


def plain_number(value: Decimal) -> str:
    """A quantity as the user would write it: no exponent, no trailing zeros."""
    text = format(value.normalize(), "f")
    return text


def duration(days: int, lang: str) -> str:
    if days < 14:
        return lab("days", lang) % days
    weeks = (days + 3) // 7
    return lab("week_one", lang) if weeks == 1 else lab("weeks", lang) % weeks
