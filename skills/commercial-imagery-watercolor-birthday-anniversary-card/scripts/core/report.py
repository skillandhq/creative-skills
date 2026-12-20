"""Human-readable companions: the greeting notes and the audit summary, in the card's language."""

from __future__ import annotations

LABELS = {
    "en": {
        "notes_title": "Greeting notes", "audit_title": "Card audit",
        "used": "Wording on this card", "field": "Row", "text": "Text", "source": "Source",
        "built-in": "built-in common expression", "brief": "your brief",
        "review": "Before you print or send",
        "review_items": (
            "Read every line once for the relationship and local custom; built-in lines are common standard expressions and were composed mechanically.",
            "Check the spelling of the name, the number and the date against what you intended.",
            "Print the PDF at 100% scale (no fit-to-page). Trim on the crop marks; art runs 3 mm past the trim line.",
            "Uncoated or lightly textured stock of 250-350 gsm suits the watercolour look.",
            "Send or post the card yourself. This skill never sends anything.",
        ),
        "files": "Files", "checks": "Checks", "warnings": "Notes for you", "none": "none",
        "print": "Print sheet", "trim": "Trim size", "bleed": "Bleed", "safe": "Safe margin for text",
        "art": "Painting", "mood": "Mood", "motif": "Motif", "seed": "Brush seed", "contrast": "Ink contrast on paper",
    },
    "zh": {
        "notes_title": "祝福语说明", "audit_title": "贺卡核对报告",
        "used": "本卡使用的文字", "field": "位置", "text": "文字", "source": "来源",
        "built-in": "内置常用规范表达", "brief": "来自你的简报",
        "review": "打印或发送前",
        "review_items": (
            "请按你们的关系和当地习惯把每一行读一遍；内置祝福语是常用规范表达，由程序按简报拼合。",
            "核对称呼、数字和日期是否与你的本意一致。",
            "PDF 请按 100% 实际尺寸打印（不要“适合页面”），沿裁切标记裁切；画面比成品线多出 3 mm 出血。",
            "建议用 250–350 克的非涂布纸或带细纹的美术纸，更贴合水彩质感。",
            "贺卡由你自己寄送或发送，本款不会代发任何内容。",
        ),
        "files": "交付文件", "checks": "核对项", "warnings": "提醒", "none": "无",
        "print": "打印页", "trim": "成品尺寸", "bleed": "出血", "safe": "文字安全边距",
        "art": "画面", "mood": "配色情绪", "motif": "母题", "seed": "笔触种子", "contrast": "墨色与纸面对比度",
    },
    "ja": {
        "notes_title": "メッセージについて", "audit_title": "カード確認レポート",
        "used": "このカードの文面", "field": "位置", "text": "文面", "source": "出典",
        "built-in": "内蔵の一般的な定型表現", "brief": "ご入力の内容",
        "review": "印刷・送信の前に",
        "review_items": (
            "間柄や地域の習慣に合うか、各行を一度お読みください。内蔵の文面は一般的な定型表現を機械的に組み合わせたものです。",
            "お名前・数字・日付が意図どおりかご確認ください。",
            "PDF は 100%（実寸）で印刷し、トンボに沿って断裁してください。絵柄は仕上がり線の外側 3 mm まであります。",
            "250〜350 g/m2 の非塗工紙や細目の画用紙が水彩の風合いに合います。",
            "カードはご自身でお送りください。このスキルが送信することはありません。",
        ),
        "files": "納品ファイル", "checks": "確認項目", "warnings": "お知らせ", "none": "なし",
        "print": "印刷用シート", "trim": "仕上がりサイズ", "bleed": "塗り足し", "safe": "文字の安全マージン",
        "art": "絵柄", "mood": "ムード", "motif": "モチーフ", "seed": "筆致シード", "contrast": "インクと紙のコントラスト",
    },
    "ko": {
        "notes_title": "인사말 안내", "audit_title": "카드 점검 보고서",
        "used": "이 카드에 쓰인 문구", "field": "위치", "text": "문구", "source": "출처",
        "built-in": "내장된 일반 표준 표현", "brief": "입력하신 내용",
        "review": "인쇄하거나 보내기 전에",
        "review_items": (
            "관계와 지역 관습에 맞는지 각 줄을 한 번 읽어 주세요. 내장 문구는 흔히 쓰는 표준 표현을 기계적으로 조합한 것입니다.",
            "이름, 숫자, 날짜가 의도와 같은지 확인해 주세요.",
            "PDF는 100% 실제 크기로 인쇄하고 재단선에 맞춰 자르세요. 그림은 재단선 밖 3 mm까지 이어집니다.",
            "250~350 g의 비코팅지나 결이 고운 미술지가 수채화 느낌에 잘 어울립니다.",
            "카드는 직접 보내 주세요. 이 스킬은 아무것도 발송하지 않습니다.",
        ),
        "files": "납품 파일", "checks": "점검 항목", "warnings": "알림", "none": "없음",
        "print": "인쇄 시트", "trim": "재단 크기", "bleed": "도련", "safe": "글자 안전 여백",
        "art": "그림", "mood": "무드", "motif": "모티프", "seed": "붓 시드", "contrast": "잉크와 종이의 대비",
    },
}

ROW_NAMES = {
    "en": {"flourish": "Flourish", "salute": "Salutation", "greet": "Headline", "name": "Name",
           "message": "Message", "signoff": "Sign-off", "dateline": "Date line", "number": "Number in wreath",
           "back_message": "Back message"},
    "zh": {"flourish": "英文花体", "salute": "称呼", "greet": "标题", "name": "名字",
           "message": "正文", "signoff": "落款", "dateline": "日期行", "number": "花环内数字",
           "back_message": "背面留言"},
    "ja": {"flourish": "欧文スクリプト", "salute": "宛名", "greet": "見出し", "name": "名前",
           "message": "本文", "signoff": "差出人", "dateline": "日付行", "number": "リース内の数字",
           "back_message": "裏面メッセージ"},
    "ko": {"flourish": "영문 스크립트", "salute": "받는 이", "greet": "제목", "name": "이름",
           "message": "본문", "signoff": "보내는 이", "dateline": "날짜 줄", "number": "리스 안 숫자",
           "back_message": "뒷면 메시지"},
}


def _cell(text: str) -> str:
    return text.replace("|", "/").replace("\n", " ")


def wording_rows(copy: dict) -> list:
    src = copy["sources"]
    rows = []
    if copy["flourish"]:
        rows.append(("flourish", copy["flourish"], "built-in"))
    for item in copy["rows"]:
        if item["role"] == "name":
            rows.append(("name", item["text"], "brief"))
        elif item["role"] == "salute":
            rows.append(("salute", item["text"], src.get("salutation", "built-in")))
        else:
            rows.append(("greet", item["text"], src.get("headline", "built-in")))
    rows.append(("message", copy["message"], src.get("message", "built-in")))
    if copy["signoff"]:
        rows.append(("signoff", copy["signoff"], src.get("signoff", "built-in")))
    if copy["dateline"]:
        rows.append(("dateline", copy["dateline"], "built-in" if "tradition" in src else "brief"))
    if copy["back_message"]:
        rows.append(("back_message", copy["back_message"], "brief"))
    return [{"row": r, "text": t, "source": s} for r, t, s in rows]


def notes_md(copy: dict, lang: str, warnings: list) -> str:
    lab = LABELS[lang]
    names = ROW_NAMES[lang]
    out = ["# %s" % lab["notes_title"], "", "## %s" % lab["used"], "",
           "| %s | %s | %s |" % (lab["field"], lab["text"], lab["source"]), "|---|---|---|"]
    for row in wording_rows(copy):
        out.append("| %s | %s | %s |" % (names[row["row"]], _cell(row["text"]), lab[row["source"]]))
    out += ["", "## %s" % lab["review"], ""]
    out += ["- %s" % item for item in lab["review_items"]]
    out += ["", "## %s" % lab["warnings"], ""]
    out += ["- %s" % w["message"] for w in warnings] or ["- %s" % lab["none"]]
    return "\n".join(out) + "\n"


def audit_md(meta: dict, audit: dict, warnings: list, files: list, lang: str) -> str:
    lab = LABELS[lang]
    out = ["# %s" % lab["audit_title"], "",
           "## %s" % lab["art"], "",
           "- %s: %s (`%s`)" % (lab["mood"], meta["mood_name"], meta["mood"]),
           "- %s: `%s`" % (lab["motif"], meta["motif"]),
           "- %s: `%s`" % (lab["seed"], meta["seed"]),
           "- %s: %s" % (lab["contrast"], ", ".join("%s %s:1" % (k, v) for k, v in audit["contrast"].items())), ""]
    if audit.get("print"):
        pr = audit["print"]
        out += ["## %s" % lab["print"], "",
                "- %s: %s" % (lab["trim"], pr["label"]),
                "- %s: %s mm" % (lab["bleed"], pr["bleed_mm"]),
                "- %s: %s mm" % (lab["safe"], pr["safe_mm"]),
                "- PNG: %d x %d px @ %d dpi" % (pr["pixels"][0], pr["pixels"][1], pr["dpi"]),
                "- PDF: %s x %s mm" % (pr["sheet_mm"][0], pr["sheet_mm"][1]), ""]
    out += ["## %s" % lab["checks"], "", "| ID | Status | Detail |", "|---|---|---|"]
    for item in audit["checks"]:
        out.append("| %s | %s | %s |" % (item["id"], item["status"], _cell(item["detail"])))
    out += ["", "## %s" % lab["files"], ""]
    out += ["- `%s`" % name for name in files]
    out += ["", "## %s" % lab["warnings"], ""]
    out += ["- %s" % w["message"] for w in warnings] or ["- %s" % lab["none"]]
    return "\n".join(out) + "\n"
