"""Caption deck (captions.md) and the human-readable audit for the Christmas Social Set."""

from __future__ import annotations

import unicodedata

from .lexicon import GREETINGS
from .tokens import FORMATS

T = {
    "en": {
        "title": "Captions for manual posting", "intro": "Copy each block into the platform yourself. Nothing here is posted or sent for you.",
        "check": "Before posting: re-read every date, time and price against your own records, and review the greeting wording for your audience.",
        "campaign": "Campaign post", "greeting": "Greeting post", "image": "Image", "caption": "Caption", "alt": "Alt text",
        "title_line": "Title", "chars": "weighted characters", "ref": "Greeting lines in four languages",
        "ref_note": "Common standard expressions. Review them against local custom before you publish.",
        "style_c": "Christmas", "style_n": "Neutral", "lang": "Language", "line": "Greeting", "wish": "Wish",
        "audit": "Audit report", "status": "Status", "options": "Options", "files": "Files", "ledger": "Dates and prices checked",
        "warnings": "Notices", "none": "None.", "contrast": "Colour contrast (WCAG)", "field": "Field", "input": "Brief",
        "shown": "Shown as", "how": "Check", "size": "Size", "minfont": "Smallest text", "rows": "Rows shown",
        "todo": "Left for you", "todo1": "Post by hand on each platform; this skill never publishes.",
        "todo2": "Confirm dates, opening times and prices once more on the day you post.",
        "todo3": "Greeting wording follows common usage; adjust it to your audience and local custom.",
        "alt_c": "{brand} holiday graphic: {headline}. {key}", "alt_g": "{brand} greeting graphic with a cut-paper snowflake: {headline}.",
        "blocked": "Blocked",
    },
    "zh": {
        "title": "手动发布文案", "intro": "请自行把每段文案复制到对应平台。本款不会替你发布或发送任何内容。",
        "check": "发布前：请对照自己的记录再核对一遍日期、时间和价格，并按你的受众复核祝福用语。",
        "campaign": "活动帖", "greeting": "祝福帖", "image": "配图", "caption": "正文", "alt": "替代文字",
        "title_line": "标题", "chars": "加权字符", "ref": "四语祝福用语对照",
        "ref_note": "以下为常用规范表达，发布前请按当地文化自行复核。",
        "style_c": "圣诞", "style_n": "中性", "lang": "语言", "line": "祝福语", "wish": "寄语",
        "audit": "审计报告", "status": "状态", "options": "选项", "files": "文件", "ledger": "已核对的日期与价格",
        "warnings": "提示", "none": "无。", "contrast": "色彩对比度（WCAG）", "field": "字段", "input": "简报",
        "shown": "显示为", "how": "核对方式", "size": "尺寸", "minfont": "最小字号", "rows": "显示行数",
        "todo": "需要你做的事", "todo1": "各平台请手动发布；本款不会自动发布。",
        "todo2": "发布当天再确认一次日期、营业时间和价格。",
        "todo3": "祝福用语为常用规范表达，请按受众和当地文化调整。",
        "alt_c": "{brand} 节日海报：{headline}。{key}", "alt_g": "{brand} 祝福图，中央为剪纸雪花：{headline}。",
        "blocked": "已拦截",
    },
    "ja": {
        "title": "手動投稿用の文面", "intro": "各ブロックをご自身で各プラットフォームに貼り付けてください。このスキルが投稿や送信を行うことはありません。",
        "check": "投稿前に、日付・時刻・価格をお手元の記録と照合し、あいさつ文が読み手に合っているかご確認ください。",
        "campaign": "キャンペーン投稿", "greeting": "あいさつ投稿", "image": "画像", "caption": "本文", "alt": "代替テキスト",
        "title_line": "タイトル", "chars": "加重文字数", "ref": "4 言語のあいさつ表現",
        "ref_note": "一般的によく使われる表現です。公開前に現地の慣習に照らしてご確認ください。",
        "style_c": "クリスマス", "style_n": "中立", "lang": "言語", "line": "あいさつ", "wish": "ひとこと",
        "audit": "監査レポート", "status": "ステータス", "options": "オプション", "files": "ファイル", "ledger": "照合した日付と価格",
        "warnings": "お知らせ", "none": "なし。", "contrast": "色のコントラスト（WCAG）", "field": "項目", "input": "ブリーフ",
        "shown": "表示", "how": "確認方法", "size": "サイズ", "minfont": "最小文字", "rows": "表示行数",
        "todo": "ご自身で行うこと", "todo1": "各プラットフォームへは手動で投稿してください。自動投稿は行いません。",
        "todo2": "投稿当日に日付・営業時間・価格をもう一度ご確認ください。",
        "todo3": "あいさつ文は一般的な表現です。読み手と現地の慣習に合わせて調整してください。",
        "alt_c": "{brand} のホリデー告知画像：{headline}。{key}", "alt_g": "{brand} のあいさつ画像。切り紙の雪の結晶：{headline}。",
        "blocked": "ブロック",
    },
    "ko": {
        "title": "수동 게시용 문구", "intro": "각 블록을 직접 해당 플랫폼에 붙여 넣어 주세요. 이 스킬은 대신 게시하거나 발송하지 않습니다.",
        "check": "게시 전: 날짜·시간·가격을 직접 기록과 다시 대조하고, 인사 문구가 독자에게 맞는지 확인해 주세요.",
        "campaign": "캠페인 게시물", "greeting": "인사 게시물", "image": "이미지", "caption": "본문", "alt": "대체 텍스트",
        "title_line": "제목", "chars": "가중 글자 수", "ref": "4개 언어 인사 표현",
        "ref_note": "널리 쓰이는 표준 표현입니다. 게시 전에 현지 문화에 맞는지 직접 확인해 주세요.",
        "style_c": "크리스마스", "style_n": "중립", "lang": "언어", "line": "인사말", "wish": "덕담",
        "audit": "감사 보고서", "status": "상태", "options": "옵션", "files": "파일", "ledger": "확인한 날짜와 가격",
        "warnings": "안내", "none": "없음.", "contrast": "색 대비(WCAG)", "field": "항목", "input": "브리프",
        "shown": "표시", "how": "확인 방법", "size": "크기", "minfont": "최소 글자", "rows": "표시 행 수",
        "todo": "직접 하실 일", "todo1": "각 플랫폼에는 직접 게시해 주세요. 자동 게시는 하지 않습니다.",
        "todo2": "게시 당일에 날짜·영업 시간·가격을 한 번 더 확인해 주세요.",
        "todo3": "인사 문구는 일반적인 표현입니다. 독자와 현지 문화에 맞게 조정해 주세요.",
        "alt_c": "{brand} 홀리데이 안내 이미지: {headline}. {key}", "alt_g": "{brand} 인사 이미지, 종이 오림 눈꽃: {headline}.",
        "blocked": "차단됨",
    },
}

LANG_NAMES = {"en": "English", "zh": "简体中文", "ja": "日本語", "ko": "한국어"}


def x_weight(text: str) -> int:
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") or ord(ch) > 0x2E7F else 1 for ch in text)


def _platform(fmt_id: str) -> str:
    return fmt_id.split("-")[0]


def _tags(tags, platform: str) -> str:
    if platform == "weibo":
        return " ".join("#%s#" % t for t in tags)
    return " ".join("#%s" % t for t in tags)


def _campaign_lines(c: dict, full: bool) -> list:
    lines = [c["headline"]]
    if c["subline"] and full:
        lines.append(c["subline"])
    lines.append("")
    if c.get("offer") and c["type"] == "offer":
        offer = c["offer"]
        lines.append(offer["big"] + ((" \u00b7 " + offer["text"]) if offer.get("text") else "")
                     + ((" \u00b7 " + c["code_label"] + " " + offer["code"]) if offer.get("code") else ""))
    if c.get("key"):
        lines.append("%s: %s" % (c["key"]["label"], c["key"]["value"]))
    for fact in c["facts"]:
        lines.append("%s: %s" % (fact["label"], fact["value"]))
    if full:
        rows = c["all_items"] + c["all_hours"]
        if rows:
            lines.append("")
        for row in rows:
            right = ((row["strike"] + " \u2192 ") if row.get("strike") else "") + row.get("right", "")
            note = (" (%s)" % row["note"]) if row.get("note") else ""
            lines.append("\u2022 %s%s%s" % (row["name"], note, (" \u2014 " + right) if right else ""))
        if c.get("tz_text"):
            lines.append(c["tz_text"])
    if c["cta"]:
        lines += ["", c["cta"]]
    if c["fine"] and full:
        lines.append(c["fine"])
    return lines


def _greeting_lines(g: dict, full: bool) -> list:
    lines = [g["headline"], "", g["message"]]
    if g.get("note"):
        lines += ["", g["note"]]
    if full:
        lines += ["", g["signoff"]]
    return lines


def _block(lines) -> str:
    return "```text\n" + "\n".join(lines).strip("\n") + "\n```\n"


def build_captions_md(data: dict, cards: list, report_warn) -> str:
    lang = data["lang"]
    t = T[lang]
    brand = data["brand"]
    out = ["# %s \u00b7 %s %s" % (brand["name"], t["title"], data["year"]), "", t["intro"], "", "> " + t["check"], ""]
    for kind in ("campaign", "greeting"):
        mine = [c for c in cards if c["kind"] == kind]
        if not mine:
            continue
        out += ["## " + t[kind], ""]
        seen = set()
        for card in mine:
            platform = _platform(card["format"])
            if platform in seen:
                continue
            seen.add(platform)
            files = ", ".join("`%s`" % c["filename"] for c in mine if _platform(c["format"]) == platform)
            label = FORMATS[card["format"]][6].rsplit(" ", 1)[0]
            out += ["### " + label, "", "%s: %s" % (t["image"], files), ""]
            short = platform in ("x", "line", "kakao")
            tags = data["hashtags"]
            if kind == "campaign":
                lines = _campaign_lines(data["campaign"], not short)
                headline = data["campaign"]["headline"]
            else:
                lines = _greeting_lines(data["greeting"], not short)
                headline = data["greeting"]["headline"]
            if platform == "x":
                lines += ["", _tags(tags[:2], platform)]
            elif platform in ("instagram", "xiaohongshu", "weibo"):
                lines += ["", _tags(tags, platform)]
            if brand.get("handle") and platform in ("instagram", "x"):
                lines.append(brand["handle"])
            if platform == "xiaohongshu":
                out += ["%s: %s" % (t["title_line"], headline), ""]
            out += [t["caption"] + ":", "", _block(lines)]
            if platform == "x":
                have = x_weight("\n".join(lines).strip())
                out += ["%d / 280 %s" % (have, t["chars"]), ""]
                if have > 280:
                    report_warn("X_CAPTION_LONG", kind + ".caption.x", have=have)
        if kind == "campaign":
            c = data["campaign"]
            key = ("%s %s." % (c["key"]["label"], c["key"]["value"])) if c.get("key") else ""
            alt = t["alt_c"].replace("{brand}", brand["name"]).replace("{headline}", c["headline"]).replace("{key}", key)
        else:
            alt = t["alt_g"].replace("{brand}", brand["name"]).replace("{headline}", data["greeting"]["headline"])
        out += ["%s: %s" % (t["alt"], alt.strip()), ""]
    out += ["## " + t["ref"], "", t["ref_note"], "", "| %s | %s | %s | %s |" % (t["lang"], t["style_c"], t["style_n"], t["wish"]), "|---|---|---|---|"]
    for code in ("en", "zh", "ja", "ko"):
        out.append("| %s | %s | %s | %s |" % (LANG_NAMES[code], GREETINGS["christmas"][code][0], GREETINGS["neutral"][code][0], GREETINGS["christmas"][code][1]))
    out.append("")
    return "\n".join(out)


def build_audit_md(data: dict, meta: dict, audit: dict, cards: list, warnings: list, contrast_rows: list) -> str:
    lang = data["lang"]
    t = T[lang]
    out = ["# %s \u00b7 %s" % (data["brand"]["name"], t["audit"]), "", "- %s: **%s**" % (t["status"], audit["status"]),
           "- %s: market `%s`, kind `%s`, mood `%s`, lang `%s`, greeting style `%s`, claims `%s`, year `%s`" % (
               t["options"], meta["market"], meta["kind"], meta["mood"], lang, meta["greeting_style"], meta["claims"], data["year"]), ""]
    out += ["## " + t["files"], "", "| %s | %s | %s | %s |" % (t["files"], t["size"], t["minfont"], t["rows"]), "|---|---|---|---|"]
    for card in cards:
        rows = "%d/%d" % (card["rows_shown"], card["rows_total"]) if card["rows_total"] else "-"
        out.append("| `%s` | %d\u00d7%d | %s px | %s |" % (card["filename"], card["width"], card["height"], card["min_font_px"], rows))
    out += ["", "## " + t["ledger"], ""]
    if audit["ledger"]:
        out += ["| %s | %s | %s | %s |" % (t["field"], t["input"], t["shown"], t["how"]), "|---|---|---|---|"]
        for row in audit["ledger"]:
            out.append("| `%s` | %s | %s | %s |" % (row["field"], row["input"], row["shown"], row["check"]))
    else:
        out.append(t["none"])
    out += ["", "## " + t["contrast"], ""]
    for row in contrast_rows:
        out.append("- %s: %s on %s = %s:1" % (row["pair"], row["fg"], row["bg"], row["ratio"]))
    out += ["", "## " + t["warnings"], ""]
    if warnings:
        out += ["- [%s] `%s`: %s" % (w["code"], w["field"], w["message"]) for w in warnings]
    else:
        out.append(t["none"])
    out += ["", "## " + t["todo"], "", "- " + t["todo1"], "- " + t["todo2"], "- " + t["todo3"], ""]
    return "\n".join(out)
