"""Audit report for the deck: figure-by-figure KPI ledger, chart totals, guards and contrast."""

from __future__ import annotations

from .numbers import plain_str, quant

HEAD = {
    "en": {"title": "Audit report", "status": "Status", "pass": "PASS", "blocked": "BLOCKED",
           "kpi": "KPI figures (brief values and calculated values)", "charts": "Chart data",
           "guards": "Guards", "errors": "Blocking findings", "facts": "Declared facts",
           "metric": "Metric", "actual": "Actual", "target": "Target", "variance": "Variance",
           "attainment": "Attainment %", "previous": "Previous", "change": "Change", "changePct": "Change %",
           "basis": "Basis", "series": "Series", "points": "Points", "total": "Total", "chart": "Chart",
           "trace": "Narrative numbers traced to data", "contrast": "Lowest text contrast (WCAG AA needs 4.5)",
           "minfont": "Smallest font size (pt)", "dates": "Date checks", "slides": "Slides",
           "note": "Values under Actual, Target and Previous are copied from the brief. Variance, attainment and "
                   "change are calculated with exact decimal arithmetic. Review the deck before presenting."},
    "zh": {"title": "\u5ba1\u8ba1\u62a5\u544a", "status": "\u72b6\u6001", "pass": "\u901a\u8fc7", "blocked": "\u5df2\u62e6\u622a",
           "kpi": "\u6307\u6807\u6570\u5b57\uff08\u7b80\u62a5\u539f\u503c\u4e0e\u8ba1\u7b97\u503c\uff09", "charts": "\u56fe\u8868\u6570\u636e",
           "guards": "\u5b88\u536b\u68c0\u67e5", "errors": "\u62e6\u622a\u539f\u56e0", "facts": "\u5df2\u767b\u8bb0\u7684\u4e8b\u5b9e\u6570\u5b57",
           "metric": "\u6307\u6807", "actual": "\u5b9e\u9645", "target": "\u76ee\u6807", "variance": "\u5dee\u989d",
           "attainment": "\u5b8c\u6210\u7387 %", "previous": "\u4e0a\u671f", "change": "\u53d8\u5316", "changePct": "\u53d8\u5316 %",
           "basis": "\u53e3\u5f84", "series": "\u7cfb\u5217", "points": "\u6570\u636e\u70b9", "total": "\u5408\u8ba1", "chart": "\u56fe\u8868",
           "trace": "\u6587\u5b57\u4e2d\u7684\u6570\u5b57\u4e0e\u6570\u636e\u6838\u5bf9", "contrast": "\u6700\u4f4e\u6587\u5b57\u5bf9\u6bd4\u5ea6\uff08WCAG AA \u8981\u6c42 4.5\uff09",
           "minfont": "\u6700\u5c0f\u5b57\u53f7\uff08\u78c5\uff09", "dates": "\u65e5\u671f\u68c0\u67e5", "slides": "\u9875\u6570",
           "note": "\u5b9e\u9645\u3001\u76ee\u6807\u3001\u4e0a\u671f\u4e09\u5217\u539f\u6837\u53d6\u81ea\u7b80\u62a5\uff1b\u5dee\u989d\u3001\u5b8c\u6210\u7387\u548c\u53d8\u5316\u7528\u7cbe\u786e\u5341\u8fdb\u5236\u8ba1\u7b97\u3002\u6c47\u62a5\u524d\u8bf7\u901a\u8bfb\u4e00\u904d\u3002"},
    "ja": {"title": "\u76e3\u67fb\u30ec\u30dd\u30fc\u30c8", "status": "\u30b9\u30c6\u30fc\u30bf\u30b9", "pass": "\u5408\u683c", "blocked": "\u30d6\u30ed\u30c3\u30af",
           "kpi": "KPI \u306e\u6570\u5024\uff08\u30d6\u30ea\u30fc\u30d5\u306e\u5024\u3068\u8a08\u7b97\u5024\uff09", "charts": "\u30b0\u30e9\u30d5\u30c7\u30fc\u30bf",
           "guards": "\u30ac\u30fc\u30c9", "errors": "\u30d6\u30ed\u30c3\u30af\u306e\u7406\u7531", "facts": "\u767b\u9332\u6e08\u307f\u306e\u6570\u5024",
           "metric": "\u6307\u6a19", "actual": "\u5b9f\u7e3e", "target": "\u76ee\u6a19", "variance": "\u5dee\u7570",
           "attainment": "\u9054\u6210\u7387 %", "previous": "\u524d\u671f", "change": "\u5909\u5316", "changePct": "\u5909\u5316 %",
           "basis": "\u533a\u5206", "series": "\u7cfb\u5217", "points": "\u30c7\u30fc\u30bf\u70b9", "total": "\u5408\u8a08", "chart": "\u30b0\u30e9\u30d5",
           "trace": "\u672c\u6587\u4e2d\u306e\u6570\u5b57\u3068\u30c7\u30fc\u30bf\u306e\u7167\u5408", "contrast": "\u6587\u5b57\u30b3\u30f3\u30c8\u30e9\u30b9\u30c8\u306e\u6700\u5c0f\u5024\uff08WCAG AA \u306f 4.5\uff09",
           "minfont": "\u6700\u5c0f\u30d5\u30a9\u30f3\u30c8\u30b5\u30a4\u30ba\uff08pt\uff09", "dates": "\u65e5\u4ed8\u30c1\u30a7\u30c3\u30af", "slides": "\u30b9\u30e9\u30a4\u30c9\u6570",
           "note": "\u5b9f\u7e3e\u30fb\u76ee\u6a19\u30fb\u524d\u671f\u306f\u30d6\u30ea\u30fc\u30d5\u306e\u5024\u3092\u305d\u306e\u307e\u307e\u4f7f\u7528\u3057\u3001\u5dee\u7570\u30fb\u9054\u6210\u7387\u30fb\u5909\u5316\u306f\u53b3\u5bc6\u306a\u5341\u9032\u6f14\u7b97\u3067\u8a08\u7b97\u3057\u3066\u3044\u307e\u3059\u3002\u767a\u8868\u524d\u306b\u5fc5\u305a\u3054\u78ba\u8a8d\u304f\u3060\u3055\u3044\u3002"},
    "ko": {"title": "\uac10\uc0ac \ubcf4\uace0\uc11c", "status": "\uc0c1\ud0dc", "pass": "\ud1b5\uacfc", "blocked": "\ucc28\ub2e8\ub428",
           "kpi": "KPI \uc218\uce58(\ube0c\ub9ac\ud504 \uac12\uacfc \uacc4\uc0b0\uac12)", "charts": "\ucc28\ud2b8 \ub370\uc774\ud130",
           "guards": "\uac00\ub4dc \uc810\uac80", "errors": "\ucc28\ub2e8 \uc0ac\uc720", "facts": "\ub4f1\ub85d\ub41c \uc218\uce58",
           "metric": "\uc9c0\ud45c", "actual": "\uc2e4\uc801", "target": "\ubaa9\ud45c", "variance": "\ucc28\uc774",
           "attainment": "\ub2ec\uc131\ub960 %", "previous": "\uc804\uae30", "change": "\ubcc0\ud654", "changePct": "\ubcc0\ud654 %",
           "basis": "\uae30\uc900", "series": "\uacc4\uc5f4", "points": "\ub370\uc774\ud130 \uc218", "total": "\ud569\uacc4", "chart": "\ucc28\ud2b8",
           "trace": "\ubcf8\ubb38 \uc22b\uc790\uc640 \ub370\uc774\ud130 \ub300\uc870", "contrast": "\ucd5c\uc800 \ud14d\uc2a4\ud2b8 \ub300\ube44(WCAG AA \uae30\uc900 4.5)",
           "minfont": "\ucd5c\uc18c \uae00\uc790 \ud06c\uae30(pt)", "dates": "\ub0a0\uc9dc \uc810\uac80", "slides": "\uc2ac\ub77c\uc774\ub4dc \uc218",
           "note": "\uc2e4\uc801, \ubaa9\ud45c, \uc804\uae30 \uac12\uc740 \ube0c\ub9ac\ud504\uc5d0\uc11c \uadf8\ub300\ub85c \uac00\uc838\uc654\uace0 \ucc28\uc774, \ub2ec\uc131\ub960, \ubcc0\ud654\ub294 \uc815\ud655\ud55c \uc2ed\uc9c4 \uc5f0\uc0b0\uc73c\ub85c \uacc4\uc0b0\ud588\uc2b5\ub2c8\ub2e4. \ubc1c\ud45c \uc804\uc5d0 \uac80\ud1a0\ud574 \uc8fc\uc138\uc694."},
}

GUARDS = (
    "numbers-match-brief", "variance-and-attainment-calculated", "stated-figures-cross-checked",
    "narrative-numbers-traced", "forecast-and-estimate-labelled", "date-order", "series-length",
    "plain-text-only", "min-font-size", "wcag-contrast",
)


def _d(value, places=None) -> str:
    if value is None:
        return ""
    return plain_str(quant(value, places) if places is not None else value)


def kpi_ledger(kpis: list) -> list:
    out = []
    for k in kpis:
        d = k["d"]
        out.append({
            "id": k["id"], "label": k["label"], "basis": k["basis"],
            "direction": "lower_better" if k["lower"] else "higher_better",
            "actual": _d(k["actual"]), "target": _d(k["target"]), "previous": _d(k["previous"]),
            "variance": _d(d["variance"]), "attainmentPct": _d(d["attainmentPct"], 2),
            "change": _d(d["change"]), "changePct": _d(d["changePct"], 2),
            "onTarget": d["onTarget"], "shown": dict(k["s"]),
        })
    return out


def chart_ledger(charts: list) -> list:
    return [{
        "id": c["id"], "title": c["title"], "type": c["type"], "categories": len(c["categories"]),
        "series": [{"name": s["name"], "points": len(s["values"]), "total": _d(s["total"])} for s in c["series"]],
    } for c in charts]


def _cell(text) -> str:
    return str(text).replace("|", "/").replace("\n", " ")


def markdown(lang: str, audit: dict) -> str:
    h = HEAD.get(lang) or HEAD["en"]
    out = ["# " + h["title"], "", f"- {h['status']}: **{h['blocked'] if audit['blocked'] else h['pass']}**"]
    if audit.get("slideCount") is not None:
        out.append(f"- {h['slides']}: {audit['slideCount']}")
    tr = audit.get("numberTrace") or {}
    if tr:
        out.append(f"- {h['trace']}: {tr.get('narrativeNumbersChecked', 0) - tr.get('unsourced', 0)} / {tr.get('narrativeNumbersChecked', 0)}")
    if audit.get("contrast"):
        out.append(f"- {h['contrast']}: {audit['contrast']['minRatio']}")
    if audit.get("minFontPt") is not None:
        out.append(f"- {h['minfont']}: {audit['minFontPt']}")
    if audit.get("dateChecks"):
        out.append(f"- {h['dates']}: " + "; ".join(audit["dateChecks"]))
    out.append(f"- {h['guards']}: " + ", ".join(audit.get("guards") or []))
    if audit.get("errors"):
        out += ["", "## " + h["errors"], ""]
        out += [f"- `{e['code']}` `{_cell(e['field'])}`: {e['message']}" for e in audit["errors"]]
    if audit.get("kpiLedger"):
        cols = ("metric", "actual", "target", "variance", "attainment", "previous", "change", "changePct", "basis")
        out += ["", "## " + h["kpi"], "", "| " + " | ".join(h[c] for c in cols) + " |", "|" + "---|" * len(cols)]
        for r in audit["kpiLedger"]:
            row = (r["label"], r["actual"], r["target"], r["variance"], r["attainmentPct"], r["previous"], r["change"],
                   r["changePct"], r["basis"])
            out.append("| " + " | ".join(_cell(v) if v != "" else "-" for v in row) + " |")
    if audit.get("chartLedger"):
        out += ["", "## " + h["charts"], "", f"| {h['chart']} | {h['series']} | {h['points']} | {h['total']} |", "|---|---|---|---|"]
        for c in audit["chartLedger"]:
            for s in c["series"]:
                out.append(f"| {_cell(c['title'])} | {_cell(s['name'])} | {s['points']} | {s['total']} |")
    if audit.get("declaredFacts"):
        out += ["", "## " + h["facts"], ""]
        out += [f"- {f['value']} ({_cell(f['label'] or '-')}): {_cell(f['source'])}" for f in audit["declaredFacts"]]
    out += ["", h["note"], ""]
    return "\n".join(out)
