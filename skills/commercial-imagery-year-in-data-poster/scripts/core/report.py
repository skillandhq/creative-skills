"""Data-check table (Markdown + CSV) and the human-readable audit report."""

from __future__ import annotations

T = {
    "check_title": {"en": "Data check", "zh": "数据核对表", "ja": "データ照合表", "ko": "데이터 대조표"},
    "audit_title": {"en": "Audit report", "zh": "审计报告", "ja": "監査レポート", "ko": "감사 보고서"},
    "intro": {
        "en": "Every figure printed on the poster, where it comes from and how it was checked. Source figures are copied digit for digit; computed figures are recalculated with exact decimal arithmetic.",
        "zh": "海报上印出的每个数字、它的来源与核对方式。原始数字逐位照抄；计算数字用精确十进制重新计算。",
        "ja": "ポスターに印字した各数値と、その出所・照合方法の一覧です。元データは一桁ずつそのまま写し、計算値は正確な十進演算で再計算しています。",
        "ko": "포스터에 인쇄된 모든 수치와 출처, 검증 방법입니다. 원본 수치는 자릿수 그대로 옮기고, 계산 수치는 정확한 십진 연산으로 다시 계산했습니다.",
    },
    "cols": {
        "en": ["#", "Module", "Item", "Printed", "Kind", "Basis", "Status"],
        "zh": ["#", "模块", "项目", "印出的值", "类型", "依据", "状态"],
        "ja": ["#", "モジュール", "項目", "印字値", "種別", "根拠", "状態"],
        "ko": ["#", "모듈", "항목", "인쇄값", "유형", "근거", "상태"],
    },
    "source": {"en": "Source", "zh": "数据来源", "ja": "出典", "ko": "출처"},
    "basis": {"en": "Basis", "zh": "统计口径", "ja": "集計基準", "ko": "집계 기준"},
    "period": {"en": "Period", "zh": "统计区间", "ja": "対象期間", "ko": "대상 기간"},
    "as_of": {"en": "Data as of", "zh": "数据截至", "ja": "データ基準日", "ko": "데이터 기준일"},
    "axes": {"en": "Axes", "zh": "坐标轴", "ja": "軸", "ko": "축"},
    "warnings": {"en": "Warnings to review", "zh": "需要人工复核的提示", "ja": "確認が必要な注意", "ko": "검토할 경고"},
    "none": {"en": "None.", "zh": "无。", "ja": "なし。", "ko": "없음."},
    "files": {"en": "Pages", "zh": "页面", "ja": "ページ", "ko": "페이지"},
    "status": {"en": "Status", "zh": "状态", "ja": "状態", "ko": "상태"},
    "review": {
        "en": "Before publishing: check the year, period and any seasonal wording against this year's calendar, and have the fixed labels in your language read by someone who knows the local convention.",
        "zh": "发布前：请按当年日历核对年份、统计区间与节点用语；内置标签为常用规范表达，请按当地习惯自行复核。",
        "ja": "公開前に：年・対象期間・季節の表現を当年のカレンダーで確認し、定型ラベルは現地の慣習に詳しい方が確認してください。",
        "ko": "게시 전: 연도, 대상 기간, 시즌 문구를 올해 달력과 대조하고, 고정 라벨은 현지 관례를 아는 분이 확인해 주세요.",
    },
    "demo": {"en": "The brief marks this as demo data; the poster prints a demo-data label.",
             "zh": "简报标明为演示数据，海报印有「演示数据」标签。",
             "ja": "ブリーフでデモデータと指定されており、ポスターにデモデータ表示があります。",
             "ko": "브리프에 데모 데이터로 표시되어 포스터에 데모 데이터 라벨이 인쇄됩니다."},
}


def _t(key: str, lang: str):
    return T[key].get(lang) or T[key]["en"]


def _cell(text) -> str:
    return str(text).replace("|", "/").replace("\n", " ")


def _csv_cell(text) -> str:
    value = str(text)
    if value[:1] in "=+-@\t":
        value = "'" + value
    if any(ch in value for ch in ',"\n'):
        value = '"' + value.replace('"', '""') + '"'
    return value


def build_check_csv(rows: list) -> str:
    lines = ["n,module,item,printed,kind,basis,status"]
    for r in rows:
        lines.append(",".join(_csv_cell(r[k]) for k in ("n", "module", "item", "printed", "kind", "basis", "status")))
    return "\n".join(lines) + "\n"


def build_check_md(data: dict, rows: list, lang: str) -> str:
    cols = _t("cols", lang)
    out = ["# %s: %s %d" % (_t("check_title", lang), data["org"]["name"], data["year"]), "", _t("intro", lang), "",
           "- **%s:** %s" % (_t("source", lang), data["source"]),
           "- **%s:** %s" % (_t("basis", lang), data["basis"]),
           "- **%s:** %s" % (_t("period", lang), data["period_text"]),
           "- **%s:** %s" % (_t("as_of", lang), data["as_of_text"]), "",
           "| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for r in rows:
        out.append("| %s |" % " | ".join(_cell(r[k]) for k in ("n", "module", "item", "printed", "kind", "basis", "status")))
    return "\n".join(out) + "\n"


def build_audit_md(data: dict, audit: dict, warnings: list, pages: list, meta: dict, lang: str) -> str:
    out = ["# %s: %s %d" % (_t("audit_title", lang), data["org"]["name"], data["year"]), "",
           "- **%s:** %s" % (_t("status", lang), audit["status"]),
           "- **%s:** %s" % (_t("source", lang), data["source"]),
           "- **%s:** %s" % (_t("basis", lang), data["basis"]),
           "- **%s:** %s (%s to %s)" % (_t("period", lang), data["period_text"], audit["period"]["start"], audit["period"]["end"]),
           "- **%s:** %s" % (_t("as_of", lang), audit["as_of"]),
           "- Mood: %s / Language: %s" % (meta["mood"], lang),
           "- Rows checked: %d (manual check needed: %d)" % (audit["rows_checked"], audit["rows_needing_manual_check"]),
           "- Rounding: %s" % audit["rounding"], "",
           "## %s" % _t("axes", lang), ""]
    for key in ("monthly", "ranking", "ring"):
        out.append("- %s: %s" % (key, audit["axes"][key]))
    out += ["", "## %s" % _t("files", lang), ""]
    for page in pages:
        out.append("- `%s` %dx%d px (%s)" % (page["filename"], page["pixels"][0], page["pixels"][1], page["use"]))
        if page.get("pdf"):
            out.append("- `%s` %dx%d mm, one page, vector" % (page["pdf"]["filename"], page["pdf"]["page_mm"][0], page["pdf"]["page_mm"][1]))
    out += ["", "## %s" % _t("warnings", lang), ""]
    if warnings:
        for w in warnings:
            out.append("- [%s] %s" % (w["code"], w["message"]))
    else:
        out.append(_t("none", lang))
    out += ["", _t("review", lang)]
    if data["demo"]:
        out += ["", _t("demo", lang)]
    return "\n".join(out) + "\n"
