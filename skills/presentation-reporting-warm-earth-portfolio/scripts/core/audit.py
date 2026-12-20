"""Audit of one portfolio run: which guards ran, the rights ledger, and a readable report."""

from __future__ import annotations

from . import i18n

GUARDS = (
    "declarations", "work-rights", "nda-clearance", "confidential-markers", "image-source-and-credit",
    "likeness-consent", "unverifiable-claims", "award-claims-need-record", "client-names-need-permission",
    "year-order", "contact-format", "text-length", "minimum-font-size", "colour-contrast", "job-size",
)

HEAD = {
    "title": {"en": "Portfolio audit", "zh": "作品集审计报告", "ja": "ポートフォリオ監査レポート", "ko": "포트폴리오 점검 보고서"},
    "blocked": {"en": "Stopped: nothing was produced", "zh": "已拦截：未生成任何文件", "ja": "停止：ファイルは生成していません",
                "ko": "중단: 파일을 만들지 않았습니다"},
    "passed": {"en": "All guards passed", "zh": "全部守卫通过", "ja": "すべてのチェックを通過", "ko": "모든 점검 통과"},
    "rights": {"en": "Rights ledger", "zh": "作品授权台账", "ja": "権利の記録", "ko": "권리 기록"},
    "images": {"en": "Pictures", "zh": "图片", "ja": "画像", "ko": "이미지"},
    "contrast": {"en": "Colour contrast", "zh": "颜色对比度", "ja": "色のコントラスト", "ko": "색 대비"},
    "remind": {"en": "Before you share", "zh": "分享之前", "ja": "共有の前に", "ko": "공유하기 전에"},
}

REMINDERS = {
    "en": (
        "Re-read each confidentiality agreement; this report records what you declared and cannot read your contracts.",
        "Keep the written permission for every client work and every picture of a recognisable person.",
        "Check every name, date, client and award against a source you could show.",
    ),
    "zh": (
        "请再读一遍每份保密协议；本报告只记录你的声明，无法替你审阅合同。",
        "保留每件委托作品、每张可辨认人物图片的书面许可。",
        "逐条核对姓名、日期、客户与奖项，确保都能拿出依据。",
    ),
    "ja": (
        "各秘密保持契約を読み直してください。本レポートは申告内容の記録であり、契約書の確認は行いません。",
        "受託制作と人物が識別できる画像について、書面の許可を保管してください。",
        "氏名・日付・クライアント・受賞を、提示できる出典と照合してください。",
    ),
    "ko": (
        "각 비밀유지계약을 다시 읽어 주세요. 이 보고서는 신고한 내용만 기록하며 계약서를 검토하지 않습니다.",
        "의뢰 작업과 알아볼 수 있는 인물 사진의 서면 허가를 보관해 주세요.",
        "이름, 날짜, 클라이언트, 수상을 제시할 수 있는 출처와 하나씩 대조해 주세요.",
    ),
}


def rights_ledger(model: dict) -> list:
    rows = []
    for p in model["projects"]:
        rows.append({
            "work": p["n"], "title": p["title"], "status": p["rights"], "permissionNote": p["permissionNote"],
            "images": [{"slot": im["id"], "source": im["source"], "credit": im["credit"], "people": im["people"],
                        "aiGenerated": im["ai"]} for im in p["images"]],
        })
    return rows


def _h(lang: str, key: str) -> str:
    return HEAD[key].get(lang) or HEAD[key]["en"]


def markdown(lang: str, audit: dict) -> str:
    lines = ["# " + _h(lang, "title"), ""]
    if audit["blocked"]:
        lines += ["**%s**" % _h(lang, "blocked"), ""]
        lines += ["- `%s` `%s`: %s" % (e["code"], e["field"], e["message"]) for e in audit["errors"]]
        lines += ["", i18n.BLOCK_HINT[lang], ""]
        return "\n".join(lines)
    lines += ["**%s** (%d)" % (_h(lang, "passed"), len(audit["guards"])), ""]
    lines += ["- " + ", ".join(audit["guards"]), "", "## " + _h(lang, "rights"), ""]
    for row in audit["rightsLedger"]:
        note = " \u2014 " + row["permissionNote"] if row["permissionNote"] else ""
        lines.append("- %02d %s: `%s`%s" % (row["work"], row["title"], row["status"], note))
        for im in row["images"]:
            flags = [im["source"]] + ([im["credit"]] if im["credit"] else [])
            flags += ["people: consent confirmed"] if im["people"] else []
            flags += ["AI-generated, labelled"] if im["aiGenerated"] else []
            lines.append("  - %s `%s`: %s" % (_h(lang, "images"), im["slot"], "; ".join(flags)))
    lines += ["", "## " + _h(lang, "contrast"), ""]
    lines += ["- %s / %s: %.2f %s" % (c["text"], c["ground"], c["ratio"], "PASS" if c["pass"] else "LOW")
              for c in audit["contrast"]]
    lines += ["", "## " + _h(lang, "remind"), ""]
    lines += ["- " + text for text in REMINDERS[lang]]
    lines.append("")
    return "\n".join(lines)
