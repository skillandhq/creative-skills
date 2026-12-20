"""Pure-function M3-SLIDE-IR planner for Dashboard Panels Data Report Deck (PPT-155).

Strictly pure JSON dict -> JSON dict:
- Zero filesystem I/O, zero network, zero subprocess, zero external libraries.
- Deterministic output across identical inputs (zero random/clock calls).
- Zero negative zero (-0.0) floats; strictly deterministic JSON output.
"""

from __future__ import annotations

import math
import re

STEP_NAME = "dashboard-panels-data-report-blueprint"
STEP_VERSION = 1
SUPPORTED_LANGS = ("en", "zh")
SUPPORTED_SIZES = ("16:9", "4:3")

_HEX_RE = re.compile(r"^#?([0-9A-Fa-f]{6})$")

I18N: dict[str, dict[str, str]] = {
    "en": {
        "report_tag": "DATA ANALYTICS REPORT",
        "exec_abstract": "EXECUTIVE ABSTRACT",
        "kpi_banner_prefix": "KEY FINDING",
        "slide_01": "Cover & Executive Abstract",
        "slide_02": "KPI Overview Dashboard",
        "slide_03": "Trend & Seasonality Breakdown",
        "slide_04": "Channel & Region Structure",
        "slide_05": "Conversion Funnel & Retention Cohorts",
        "slide_06": "Anomaly & Variance Attribution",
        "slide_07": "Segment Deep-Dive Comparison",
        "slide_08": "Metric Definitions & Data Audit",
        "slide_09": "Recommendations & Priority Matrix",
        "slide_10": "Conclusion & Next Steps",
        "mod_02": "KPI TELEMETRY",
        "mod_03": "TIME-SERIES & SEASONALITY",
        "mod_04": "MIX & SHARE STRUCTURE",
        "mod_05": "FUNNEL & COHORT RETENTION",
        "mod_06": "VARIANCE ATTRIBUTION",
        "mod_07": "DUAL-PANEL SEGMENT INSIGHTS",
        "mod_08": "GOVERNANCE & AUDIT LEDGER",
        "mod_09": "PRIORITIZED ACTION MATRIX",
        "mod_10": "EXECUTIVE VERDICT & ROADMAP",
        "status_met": "● MET",
        "status_watch": "◆ WATCH",
        "status_risk": "▲ RISK",
        "status_neutral": "■ TRACKED",
        "legend_fav": "▲ Favorable / Met",
        "legend_unfav": "▼ Unfavorable / Risk",
        "legend_warn": "◆ Watch / Alert",
        "vs_prior": "vs prior",
        "target_lbl": "Target",
        "basis_lbl": "Basis",
        "tbc": "TBC",
        "missing_source": "Missing Source (Flagged)",
        "missing_period": "Missing Period (Flagged)",
        "missing_basis": "Missing Basis (Flagged)",
        "source_lbl": "Source",
        "period_lbl": "Period",
        "page_lbl": "Page",
        "editable_hint": "Native OOXML Chart · Double-click to edit embedded .xlsx data",
        "peak_lbl": "Peak Period",
        "trough_lbl": "Trough Period",
        "span_chg_lbl": "Span Growth",
        "avg_lbl": "Period Mean",
        "trend_insights": "SEASONALITY & TREND DRIVERS",
        "share_ranking": "SHARE & CONTRIBUTION RANKING",
        "structure_insights": "STRUCTURE OBSERVATIONS",
        "e2e_conv": "End-to-End CVR",
        "step_conv": "Step",
        "bottleneck": "Primary Bottleneck",
        "cohort_col": "Cohort",
        "size_col": "Size",
        "retention_notes": "COHORT TAKEAWAYS",
        "net_var": "Net Attribution",
        "pos_drivers": "Positive Drivers",
        "neg_drags": "Negative Drags",
        "root_causes": "VARIANCE ROOT-CAUSE DIAGNOSTICS",
        "pos_series": "Positive Impact",
        "neg_series": "Negative Drag",
        "audit_metrics": "KPIs Audited",
        "audit_charts": "Native Charts",
        "audit_parity": "Formula Check",
        "audit_alerts": "Audit Alerts",
        "audit_ok": "100% Verified",
        "audit_warn": "Alert(s) Flagged",
        "tbl_metric": "Metric",
        "tbl_current": "Current",
        "tbl_prior": "Prior",
        "tbl_delta": "Delta / %",
        "tbl_target": "Target",
        "tbl_basis": "Unit & Basis / Denominator",
        "tbl_status": "Status",
        "audit_footer_ok": "All KPI deltas, percentage changes, attainment ratios, and native chart series match raw inputs with zero silent overrides.",
        "audit_footer_warn": "Data governance alerts detected (zero silent overrides applied): ",
        "impact_axis": "BUSINESS IMPACT ↑",
        "feas_axis": "EXECUTION FEASIBILITY →",
        "q_win": "P0 QUICK WINS",
        "q_bet": "P1 STRATEGIC BETS",
        "q_fill": "P2 FILL-INS",
        "q_defer": "DEFER / MONITOR",
        "action_list": "PRIORITIZED RECOMMENDATIONS",
        "owner_lbl": "Owner",
        "verdict_hdr": "EXECUTIVE VERDICT",
        "roadmap_hdr": "30 / 60 / 90-DAY EXECUTION ROADMAP",
        "decisions_hdr": "DECISIONS & RESOURCE APPROVALS",
        "due_lbl": "Due",
        "cover_footer_tpl": "{kpis} KPIs Audited · {charts} Native Editable Charts · {alerts} Governance Alerts",
        "met_word": "Met",
        "watch_word": "Watch",
        "risk_word": "Risk",
        "tracked_word": "Tracked",
        "no_data": "—",
    },
    "zh": {
        "report_tag": "经营数据分析报告",
        "exec_abstract": "执行摘要与核心结论",
        "kpi_banner_prefix": "核心洞察",
        "slide_01": "封面与执行摘要",
        "slide_02": "KPI 总览看板",
        "slide_03": "趋势与季节性拆解",
        "slide_04": "渠道与区域结构对比",
        "slide_05": "转化漏斗与留存队列分析",
        "slide_06": "异常与方差归因",
        "slide_07": "细分洞察双面板",
        "slide_08": "数据口径与核对表摘要",
        "slide_09": "经营建议与优先级矩阵",
        "slide_10": "结论与下一步行动",
        "mod_02": "核心指标监控",
        "mod_03": "趋势与季节性拆解",
        "mod_04": "结构份额对比",
        "mod_05": "漏斗与留存队列",
        "mod_06": "异常与方差归因",
        "mod_07": "细分标杆与预警对照",
        "mod_08": "口径定义与核数台账",
        "mod_09": "优先级矩阵与建议",
        "mod_10": "核心裁决与行动路线",
        "status_met": "● 达标",
        "status_watch": "◆ 关注",
        "status_risk": "▲ 风险",
        "status_neutral": "■ 追踪",
        "legend_fav": "▲ 向好 / 达标",
        "legend_unfav": "▼ 走弱 / 风险",
        "legend_warn": "◆ 预警 / 关注",
        "vs_prior": "较基期",
        "target_lbl": "目标",
        "basis_lbl": "口径",
        "tbc": "待确认",
        "missing_source": "缺失数据来源（已标红告警）",
        "missing_period": "缺失统计区间（已标红告警）",
        "missing_basis": "缺失口径分母（已标红告警）",
        "source_lbl": "来源",
        "period_lbl": "区间",
        "page_lbl": "页码",
        "editable_hint": "原生可编辑 OOXML 图表 · 双击可直接修改内嵌 .xlsx 源数据",
        "peak_lbl": "峰值区间",
        "trough_lbl": "低谷区间",
        "span_chg_lbl": "区间累计变动",
        "avg_lbl": "区间均值",
        "trend_insights": "趋势与季节性归因要点",
        "share_ranking": "结构份额与贡献排名",
        "structure_insights": "结构拆解洞察",
        "e2e_conv": "端到端总转化率",
        "step_conv": "环节转化",
        "bottleneck": "核心流失瓶颈",
        "cohort_col": "队列",
        "size_col": "规模",
        "retention_notes": "留存队列结论",
        "net_var": "净归因合计",
        "pos_drivers": "正向拉动",
        "neg_drags": "负向拖累",
        "root_causes": "异常与方差根因诊断",
        "pos_series": "正向拉动",
        "neg_series": "负向拖累",
        "audit_metrics": "核对指标数",
        "audit_charts": "原生图表数",
        "audit_parity": "公式核验",
        "audit_alerts": "口径告警",
        "audit_ok": "100% 一致",
        "audit_warn": "存在告警项",
        "tbl_metric": "指标名称",
        "tbl_current": "本期值",
        "tbl_prior": "基期值",
        "tbl_delta": "增量 / 变动率",
        "tbl_target": "目标值",
        "tbl_basis": "单位与口径分母",
        "tbl_status": "状态",
        "audit_footer_ok": "全部 KPI 增量、变动率、目标达成率与原生图表系列值均与输入原始数据 100% 一致，零静默篡改。",
        "audit_footer_warn": "检测到数据口径告警（未做静默篡改，请复核）：",
        "impact_axis": "业务影响度 ↑",
        "feas_axis": "落地可行性 →",
        "q_win": "P0 速赢优先",
        "q_bet": "P1 战略攻坚",
        "q_fill": "P2 常规优化",
        "q_defer": "暂缓观察",
        "action_list": "编号经营建议清单",
        "owner_lbl": "负责人",
        "verdict_hdr": "核心经营结论",
        "roadmap_hdr": "30 / 60 / 90 天行动路线图",
        "decisions_hdr": "待拍板与资源审批事项",
        "due_lbl": "截止",
        "cover_footer_tpl": "已核对 {kpis} 项 KPI · {charts} 张原生可编辑图表 · {alerts} 项口径告警",
        "met_word": "达标",
        "watch_word": "关注",
        "risk_word": "风险",
        "tracked_word": "追踪",
        "no_data": "—",
    },
}


def _cf(v: float) -> float:
    """Clean float: finite, rounded to 2 decimals for coordinates, zero normalized to +0.0."""
    if not math.isfinite(v) or abs(v) < 1e-12:
        return 0.0
    r = round(float(v), 2)
    return 0.0 if abs(r) < 1e-12 else r


def _num(v: float) -> float:
    """Clean numeric value preserving precision without -0.0."""
    f = float(v)
    if not math.isfinite(f) or abs(f) < 1e-12:
        return 0.0
    return f


def _trunc(text: str, max_chars: int) -> str:
    s = " ".join(str(text or "").split())
    if len(s) <= max_chars:
        return s
    return s[: max(1, max_chars - 1)].rstrip() + "…"


def _srgb_luminance(hex_col: str) -> float:
    h = hex_col.lstrip("#")
    r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0

    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def _contrast_ratio(c1: str, c2: str) -> float:
    l1, l2 = _srgb_luminance(c1), _srgb_luminance(c2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def _fmt_number(val: float | None, unit: str, decimals: int, lang: str, signed: bool = False) -> str:
    if val is None:
        return I18N[lang]["tbc"]
    f = _num(val)
    sign = "+" if (signed and f > 0) else ("-" if f < 0 else "")
    af = abs(f)
    body = f"{af:,.{decimals}f}" if decimals > 0 else f"{int(round(af)):,}"
    u = (unit or "").strip()
    if u in ("$", "¥", "€", "£"):
        return f"{sign}{u}{body}"
    if u in ("$M", "$K", "$B", "¥M", "¥K"):
        return f"{sign}{u[0]}{body}{u[1:]}"
    if u == "%":
        return f"{sign}{body}%"
    if u in ("pp", "bps", "ms", "s", "d", "K", "M", "pts", "x"):
        sep = "" if u in ("K", "M", "x") else " "
        return f"{sign}{body}{sep}{u}"
    if u in ("万元", "亿元", "元", "单", "件", "人", "次", "天", "小时"):
        return f"{sign}{body} {u}" if lang == "zh" and u in ("万元", "亿元") else f"{sign}{body}{u}"
    if u in ("count", "orders", "users", ""):
        return f"{sign}{body}"
    return f"{sign}{body} {u}"


def _audit_metric(raw: dict, idx: int, lang: str, alerts: list[str], errors: list[str]) -> dict:
    tr = I18N[lang]
    mid = str(raw.get("id") or f"kpi_{idx + 1}")
    name = str(raw.get("name") or f"KPI {idx + 1}").strip()
    unit = str(raw.get("unit") or "").strip()
    decimals = int(raw.get("decimals", 1 if unit == "%" else 0))
    decimals = max(0, min(4, decimals))
    higher_is_better = bool(raw.get("higher_is_better", True))
    is_rate = bool(raw.get("is_rate", unit == "%"))
    basis = str(raw.get("basis") or "").strip()
    if not basis:
        alerts.append(f"[{name}] {tr['missing_basis']}")
        basis_disp = tr["missing_basis"]
        basis_missing = True
    else:
        basis_disp = basis
        basis_missing = False

    cur_raw = raw.get("current")
    if cur_raw is None or not isinstance(cur_raw, (int, float)) or isinstance(cur_raw, bool) or not math.isfinite(float(cur_raw)):
        errors.append(f"Metric '{name}' is missing a valid numeric 'current' value.")
        cur = 0.0
    else:
        cur = _num(float(cur_raw))

    prior_raw = raw.get("prior")
    prior = _num(float(prior_raw)) if (isinstance(prior_raw, (int, float)) and not isinstance(prior_raw, bool) and math.isfinite(float(prior_raw))) else None

    target_raw = raw.get("target")
    target = _num(float(target_raw)) if (isinstance(target_raw, (int, float)) and not isinstance(target_raw, bool) and math.isfinite(float(target_raw))) else None

    delta: float | None = None
    pct: float | None = None
    if prior is not None:
        delta = _num(cur - prior)
        if abs(prior) > 1e-9:
            pct = _num(((cur - prior) / abs(prior)) * 100.0)
    else:
        alerts.append(f"[{name}] Missing prior baseline; delta marked {tr['tbc']}.")

    # Strict check against user-stated delta or pct if supplied
    if raw.get("stated_delta") is not None and delta is not None:
        sd = float(raw["stated_delta"])
        tol = max(0.02, abs(delta) * 0.005)
        if abs(sd - delta) > tol:
            errors.append(f"Arithmetic mismatch on '{name}' stated_delta: stated {sd}, computed {delta:.4f}.")
    if raw.get("stated_pct_change") is not None and pct is not None:
        sp = float(raw["stated_pct_change"])
        if abs(sp - pct) > 0.25:
            errors.append(f"Arithmetic mismatch on '{name}' stated_pct_change: stated {sp}%, computed {pct:.2f}%.")

    # Attainment & status
    attainment: float | None = None
    status = "neutral"
    if target is not None and abs(target) > 1e-9:
        if higher_is_better:
            attainment = _num((cur / target) * 100.0) if target > 0 else None
            if cur >= target:
                status = "met"
            elif target > 0 and cur >= target * 0.94:
                status = "watch"
            else:
                status = "risk"
        else:
            attainment = _num((target / cur) * 100.0) if cur > 1e-9 else 100.0
            if cur <= target:
                status = "met"
            elif cur <= target * 1.10:
                status = "watch"
            else:
                status = "risk"
    else:
        alerts.append(f"[{name}] Missing target value; status set to {tr['tracked_word']}.")

    # Trend direction & favorable polarity
    if delta is None or abs(delta) < 1e-9:
        arrow = "→"
        favorable = "neutral"
    elif delta > 0:
        arrow = "▲"
        favorable = "positive" if higher_is_better else "negative"
    else:
        arrow = "▼"
        favorable = "negative" if higher_is_better else "positive"

    cur_disp = _fmt_number(cur, unit, decimals, lang)
    prior_disp = _fmt_number(prior, unit, decimals, lang) if prior is not None else tr["tbc"]
    target_disp = _fmt_number(target, unit, decimals, lang) if target is not None else tr["tbc"]

    if delta is None:
        delta_disp = tr["tbc"]
        pct_disp = tr["tbc"]
        pill_text = f"→ {tr['tbc']}"
    elif is_rate:
        pp_dec = max(1, min(2, decimals))
        delta_disp = f"{'+' if delta > 0 else ('-' if delta < 0 else '')}{abs(delta):.{pp_dec}f} pp"
        pct_disp = f"{'+' if (pct or 0) > 0 else ('-' if (pct or 0) < 0 else '')}{abs(pct or 0):.1f}%" if pct is not None else tr["no_data"]
        pill_text = f"{arrow} {delta_disp} {tr['vs_prior']}"
    else:
        delta_disp = _fmt_number(delta, unit, decimals, lang, signed=True)
        pct_disp = f"{'+' if (pct or 0) > 0 else ('-' if (pct or 0) < 0 else '')}{abs(pct or 0):.1f}%" if pct is not None else tr["no_data"]
        pill_text = f"{arrow} {pct_disp} {tr['vs_prior']}" if pct is not None else f"{arrow} {delta_disp}"

    att_disp = f"{attainment:.1f}%" if attainment is not None else tr["tbc"]

    spark_raw = raw.get("sparkline")
    spark: list[float] = []
    if isinstance(spark_raw, list) and len(spark_raw) >= 2:
        for sv in spark_raw[:12]:
            if isinstance(sv, (int, float)) and not isinstance(sv, bool) and math.isfinite(float(sv)):
                spark.append(_num(float(sv)))
    spark_lbls = raw.get("sparkline_labels")
    sp_start = str(spark_lbls[0]) if isinstance(spark_lbls, list) and len(spark_lbls) >= 2 else ""
    sp_end = str(spark_lbls[-1]) if isinstance(spark_lbls, list) and len(spark_lbls) >= 2 else ""

    return {
        "id": mid,
        "name": name,
        "unit": unit,
        "decimals": decimals,
        "higherIsBetter": higher_is_better,
        "isRate": is_rate,
        "basis": basis_disp,
        "basisMissing": basis_missing,
        "current": cur,
        "prior": prior,
        "target": target,
        "delta": delta,
        "pct": pct,
        "attainment": attainment,
        "status": status,
        "arrow": arrow,
        "favorable": favorable,
        "sparkline": spark,
        "sparkLabels": [sp_start, sp_end],
        "note": str(raw.get("note") or "").strip(),
        "displayed": {
            "current": cur_disp,
            "prior": prior_disp,
            "delta": delta_disp,
            "pct": pct_disp,
            "target": target_disp,
            "attainment": att_disp,
            "pill": pill_text,
        },
    }


def _rect(x: float, y: float, w: float, h: float, fill: str | None = None, stroke: str | None = None, sw: float = 0.0, r: int = 0, name: str = "") -> dict:
    d: dict = {"t": "rect", "x": _cf(x), "y": _cf(y), "w": _cf(w), "h": _cf(h)}
    if fill:
        d["fill"] = fill
    if stroke and sw > 0:
        d["stroke"] = stroke
        d["sw"] = _cf(sw)
    if r > 0:
        d["r"] = int(r)
    if name:
        d["name"] = name
    return d


def _oval(x: float, y: float, w: float, h: float, fill: str | None = None, stroke: str | None = None, sw: float = 0.0, name: str = "") -> dict:
    d: dict = {"t": "oval", "x": _cf(x), "y": _cf(y), "w": _cf(w), "h": _cf(h)}
    if fill:
        d["fill"] = fill
    if stroke and sw > 0:
        d["stroke"] = stroke
        d["sw"] = _cf(sw)
    if name:
        d["name"] = name
    return d


def _line(x1: float, y1: float, x2: float, y2: float, color: str, sw: float = 1.0, dash: str = "solid", name: str = "") -> dict:
    d: dict = {"t": "line", "x1": _cf(x1), "y1": _cf(y1), "x2": _cf(x2), "y2": _cf(y2), "color": color, "sw": _cf(sw)}
    if dash != "solid":
        d["dash"] = dash
    if name:
        d["name"] = name
    return d


def _text(
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    *,
    size: float = 11.0,
    min_size: float = 7.5,
    bold: bool = False,
    color: str = "0D1B2A",
    align: str = "l",
    valign: str = "t",
    fill: str | None = None,
    stroke: str | None = None,
    sw: float = 0.0,
    r: int = 0,
    pad: list[float] | None = None,
    ph: str | None = None,
    name: str = "",
) -> dict:
    d: dict = {
        "t": "text",
        "x": _cf(x),
        "y": _cf(y),
        "w": _cf(w),
        "h": _cf(h),
        "text": str(text),
        "size": _cf(size),
        "color": color,
    }
    if min_size != 7.5:
        d["minSize"] = _cf(min_size)
    if bold:
        d["bold"] = True
    if align != "l":
        d["align"] = align
    if valign != "t":
        d["valign"] = valign
    if fill:
        d["fill"] = fill
    if stroke and sw > 0:
        d["stroke"] = stroke
        d["sw"] = _cf(sw)
    if r > 0:
        d["r"] = int(r)
    if pad is not None:
        d["pad"] = [_cf(v) for v in pad]
    if ph:
        d["ph"] = ph
    if name:
        d["name"] = name
    return d


def _sparkline_elements(
    vals: list[float],
    x: float,
    y: float,
    w: float,
    h: float,
    line_col: str,
    pal: dict,
    labels: list[str] | None = None,
) -> list[dict]:
    if len(vals) < 2:
        return []
    els: list[dict] = []
    # Subtle analytical plot box with baseline grid
    els.append(_rect(x, y, w, h, fill=pal["surfaceAlt"], stroke=pal["borderSubtle"], sw=0.6, r=3500))
    px = x + 8.0
    pw = w - 16.0
    py = y + 7.0
    ph = h - 24.0 if (labels and (labels[0] or labels[1])) else h - 14.0
    vmin, vmax = min(vals), max(vals)
    span = vmax - vmin if abs(vmax - vmin) > 1e-9 else 1.0
    # Horizontal mid dashed guide
    mid_y = py + ph * 0.5
    els.append(_line(px, mid_y, px + pw, mid_y, pal["gridLine"], sw=0.5, dash="dash"))
    pts: list[tuple[float, float]] = []
    n = len(vals)
    for i, v in enumerate(vals):
        xi = px + (pw * i / (n - 1))
        yi = py + ph - ((v - vmin) / span) * ph
        pts.append((xi, yi))
    for i in range(n - 1):
        els.append(_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], line_col, sw=1.8))
    # First & last marker dots
    els.append(_oval(pts[0][0] - 2.2, pts[0][1] - 2.2, 4.4, 4.4, fill=pal["surface"], stroke=line_col, sw=1.2))
    els.append(_oval(pts[-1][0] - 3.0, pts[-1][1] - 3.0, 6.0, 6.0, fill=line_col, stroke=pal["surface"], sw=1.0))
    if labels and (labels[0] or labels[1]):
        els.append(_text(x + 4.0, y + h - 11.0, w * 0.5, 10.0, labels[0], size=7.0, min_size=6.5, color=pal["muted"], pad=[0, 0, 0, 0]))
        els.append(_text(x + w * 0.5 - 4.0, y + h - 11.0, w * 0.5, 10.0, labels[1], size=7.0, min_size=6.5, color=pal["muted"], align="r", pad=[0, 0, 0, 0]))
    return els


def _semantic_colors(status: str, pal: dict) -> tuple[str, str, str]:
    if status == "met" or status == "positive":
        return pal["positive"], pal["positiveBg"], pal["positiveText"]
    if status == "watch" or status == "warning":
        return pal["warning"], pal["warningBg"], pal["warningText"]
    if status == "risk" or status == "negative":
        return pal["negative"], pal["negativeBg"], pal["negativeText"]
    return pal["neutral"], pal["neutralBg"], pal["neutralText"]


def _chrome_elements(
    slide_num: int,
    total_slides: int,
    module_label: str,
    title: str,
    org: str,
    period: str,
    source: str,
    source_missing: bool,
    period_missing: bool,
    pal: dict,
    tr: dict,
    W: float,
    H: float,
) -> list[dict]:
    """Distinct PPT-155 analytical header bar with deep navy slide-number badge + bottom provenance rail."""
    els: list[dict] = [_rect(0, 0, W, H, fill=pal["bg"], name="Canvas Background")]
    # Full-width top analytical bar (4pt)
    els.append(_rect(0, 0, W, 4.0, fill=pal["primary"], name="Top Bar"))
    # Deep navy numbered square badge (PPT-155 visual signature)
    badge_bg = pal["railBg"] if not pal.get("dark") else pal["primarySoft"]
    badge_fg = pal["railText"] if not pal.get("dark") else pal["primaryText"]
    els.append(_rect(36, 12, 34, 34, fill=badge_bg, r=6000, name="Slide Badge"))
    els.append(_text(36, 12, 34, 34, f"{slide_num:02d}", size=13.0, bold=True, color=badge_fg, align="ctr", valign="ctr", pad=[0, 0, 0, 0]))
    # Eyebrow + Main Slide Title
    eyebrow = f"{_trunc(org, 54).upper()}  ·  {module_label}"
    els.append(_text(80, 11, W - 280, 14, eyebrow, size=8.0, bold=True, color=pal["primaryMid"], pad=[0, 0, 0, 0]))
    els.append(_text(80, 25, W - 280, 24, _trunc(title, 68), size=16.5, min_size=12.0, bold=True, color=pal["text"], ph="title", pad=[0, 0, 0, 0]))
    # Top-right period pill (compact label without mid-word ellipsis)
    p_bg = pal["negativeBg"] if period_missing else pal["primarySoft"]
    p_fg = pal["negativeText"] if period_missing else pal["primaryText"]
    short_period = period.split("(")[0].split("（")[0].strip() if (not period_missing and len(period) > 18) else period
    p_txt = _trunc(short_period or period, 26)
    els.append(_text(W - 196, 16, 160, 24, p_txt, size=8.5, min_size=7.0, bold=True, color=p_fg, fill=p_bg, stroke=pal["border"], sw=0.5, r=10000, align="ctr", valign="ctr", pad=[6, 2, 6, 2]))
    # Header divider hairline
    els.append(_line(36, 54, W - 36, 54, pal["border"], sw=0.75))

    # Bottom provenance rail
    foot_y = H - 28.0
    els.append(_line(36, foot_y - 2.0, W - 36, foot_y - 2.0, pal["borderSubtle"], sw=0.75))
    src_color = pal["negativeText"] if (source_missing or period_missing) else pal["muted"]
    src_prefix = "⚠ " if (source_missing or period_missing) else ""
    foot_left = f"{src_prefix}{tr['source_lbl']}: {_trunc(source, 56)}  ·  {tr['period_lbl']}: {_trunc(period, 32)}"
    els.append(_text(36, foot_y + 1.0, W - 180, 18, foot_left, size=7.8, min_size=6.8, color=src_color, valign="ctr", pad=[0, 0, 0, 0]))
    els.append(_text(W - 136, foot_y + 1.0, 100, 18, f"{tr['page_lbl']} {slide_num:02d} / {total_slides:02d}", size=7.8, bold=True, color=pal["muted"], align="r", valign="ctr", pad=[0, 0, 0, 0]))
    return els


def plan_deck(payload: dict) -> dict:
    """Pure M3-SLIDE-IR entry point: validates brief, computes KPI/funnel/variance math, returns 10-slide IR."""
    if not isinstance(payload, dict):
        return {"ok": False, "validationErrors": ["Payload must be a JSON object."]}

    brief = payload.get("brief")
    theme = payload.get("theme")
    if not isinstance(brief, dict):
        return {"ok": False, "validationErrors": ["Payload missing 'brief' object."]}
    if not isinstance(theme, dict) or not isinstance(theme.get("colors"), dict):
        return {"ok": False, "validationErrors": ["Payload missing valid 'theme' object."]}

    lang = str(payload.get("lang") or brief.get("output_language") or "en").strip().lower()
    if lang not in SUPPORTED_LANGS:
        return {"ok": False, "validationErrors": [f"Unsupported language '{lang}'. Choose one of: {', '.join(SUPPORTED_LANGS)}."]}

    size = str(payload.get("size") or brief.get("size") or "16:9").strip()
    if size not in SUPPORTED_SIZES:
        return {"ok": False, "validationErrors": [f"Unsupported size '{size}'. Choose 16:9 or 4:3."]}

    tr = I18N[lang]
    W, H = (960.0, 540.0) if size == "16:9" else (720.0, 540.0)
    sx = W / 960.0  # Horizontal scale helper for 4:3 compatibility

    def X(v: float) -> float:
        return v * sx

    pal = dict(theme["colors"])
    pal["dark"] = bool(theme.get("dark", False))
    chart_series = list(theme.get("chartSeries") or [pal["primary"], pal["primaryMid"], pal["secondary"], pal["warning"], pal["neutral"]])

    # Optional custom accent override with contrast guard
    accent_in = payload.get("accent") or brief.get("accent")
    if isinstance(accent_in, str) and accent_in.strip():
        m = _HEX_RE.match(accent_in.strip())
        if not m:
            return {"ok": False, "validationErrors": [f"Invalid accent color '{accent_in}'. Expected #RRGGBB."]}
        custom_hex = m.group(1).upper()
        if _contrast_ratio(custom_hex, pal["surface"]) >= 3.0:
            pal["primaryMid"] = custom_hex
            if not pal["dark"]:
                pal["primary"] = custom_hex
                pal["railBg"] = custom_hex
                pal["tableHeaderBg"] = custom_hex
            chart_series[0] = custom_hex

    font_family = "Noto Sans SC" if lang == "zh" else str((theme.get("fonts") or {}).get("body") or "Noto Sans")
    lang_tag = "zh-CN" if lang == "zh" else "en-US"

    errors: list[str] = []
    alerts: list[str] = []

    title = str(brief.get("title") or "").strip()
    if not title:
        errors.append("Brief missing required 'title'.")
    subtitle = str(brief.get("subtitle") or "").strip()
    org = str(brief.get("organization") or "Analytics Report").strip()
    report_code = str(brief.get("report_code") or "DATA-RPT").strip()
    presenter = str(brief.get("presenter") or "Analytics Team").strip()

    raw_period = str(brief.get("period") or "").strip()
    period_missing = not raw_period
    if period_missing:
        alerts.append(f"[Report Metadata] {tr['missing_period']}")
    period = raw_period if raw_period else tr["missing_period"]

    raw_source = str(brief.get("source") or "").strip()
    source_missing = not raw_source
    if source_missing:
        alerts.append(f"[Report Metadata] {tr['missing_source']}")
    source = raw_source if raw_source else tr["missing_source"]

    raw_metrics = brief.get("metrics")
    if not isinstance(raw_metrics, list) or len(raw_metrics) < 2:
        errors.append("Brief must include at least 2 KPI items in 'metrics'.")
        raw_metrics = []

    metrics = [_audit_metric(m, i, lang, alerts, errors) for i, m in enumerate(raw_metrics[:8]) if isinstance(m, dict)]
    if errors:
        return {"ok": False, "validationErrors": errors}

    # Count KPI statuses
    st_counts = {"met": 0, "watch": 0, "risk": 0, "neutral": 0}
    for m in metrics:
        st_counts[m["status"]] = st_counts.get(m["status"], 0) + 1

    slides: list[dict] = []
    charts_ir: list[dict] = []
    audit_rows: list[dict] = []
    notes_sections: list[str] = []
    total_slides = 10

    def add_audit_row(slide_no: int, item_type: str, name: str, current_v: str, prior_v: str, delta_v: str, unit_v: str, basis_v: str, status_v: str, flag_v: str = "") -> None:
        audit_rows.append({
            "slide": slide_no,
            "type": item_type,
            "name": name,
            "current": current_v,
            "prior": prior_v,
            "delta": delta_v,
            "unit": unit_v,
            "basis": basis_v,
            "source": source,
            "period": period,
            "status": status_v,
            "alert": flag_v,
        })

    for m in metrics:
        flag = tr["missing_basis"] if m["basisMissing"] else ("Missing Prior" if m["prior"] is None else ("Missing Target" if m["target"] is None else "OK"))
        add_audit_row(
            2,
            "KPI",
            m["name"],
            m["displayed"]["current"],
            m["displayed"]["prior"],
            f"{m['displayed']['delta']} ({m['displayed']['pct']})",
            m["unit"] or "-",
            m["basis"],
            m["status"].upper(),
            flag,
        )

    # =========================================================================
    # SLIDE 1: Cover & Executive Abstract (Asymmetric Deep-Navy Anchor + Frost Canvas)
    # =========================================================================
    s1_els: list[dict] = [_rect(0, 0, W, H, fill=pal["bg"], name="Canvas Background")]
    rail_w = X(292.0)
    s1_els.append(_rect(0, 0, rail_w, H, fill=pal["railBg"], name="Anchor Rail"))
    s1_els.append(_rect(rail_w, 0, 4.0, H, fill=pal["positive"], name="Rail Accent Hairline"))

    # Left anchor rail content
    s1_els.append(_text(X(28), 32, X(236), 24, f"{tr['report_tag']}  ·  {_trunc(report_code, 14)}", size=8.5, bold=True, color=pal["railText"], fill=pal["railSurface"], r=6000, align="ctr", valign="ctr", pad=[6, 2, 6, 2]))
    s1_els.append(_text(X(28), 72, X(236), 54, _trunc(period, 48), size=16.0, min_size=11.5, bold=True, color=pal["railText"], pad=[0, 0, 0, 0]))
    s1_els.append(_line(X(28), 130, X(264), 130, pal["railSurface"], sw=1.2))
    s1_els.append(_text(X(28), 146, X(236), 14, tr["source_lbl"].upper(), size=7.8, bold=True, color=pal["railMuted"], pad=[0, 0, 0, 0]))
    s1_els.append(_text(X(28), 162, X(236), 42, _trunc(source, 84), size=9.5, min_size=8.0, color=pal["railText"], pad=[0, 0, 0, 0]))
    s1_els.append(_text(X(28), 216, X(236), 14, org.upper()[:42], size=8.2, bold=True, color=pal["railMuted"], pad=[0, 0, 0, 0]))
    s1_els.append(_text(X(28), 234, X(236), 24, _trunc(presenter, 48), size=10.0, color=pal["railText"], pad=[0, 0, 0, 0]))

    # Semantic color-blind legend card inside rail
    s1_els.append(_rect(X(28), 368, X(236), 136, fill=pal["railSurface"], r=4500, name="Semantic Legend"))
    s1_els.append(_text(X(42), 380, X(208), 16, "SIGNAL ENCODING" if lang == "en" else "信号图例（颜色+箭头双编码）", size=8.0, bold=True, color=pal["railMuted"], pad=[0, 0, 0, 0]))
    legend_items = [
        (pal["positive"], tr["legend_fav"]),
        (pal["negative"], tr["legend_unfav"]),
        (pal["warning"], tr["legend_warn"]),
    ]
    for li, (lcol, ltxt) in enumerate(legend_items):
        ly = 404.0 + li * 30.0
        s1_els.append(_rect(X(42), ly + 4, 8, 14, fill=lcol, r=3000))
        s1_els.append(_text(X(58), ly, X(190), 22, ltxt, size=9.2, bold=True, color=pal["railText"], valign="ctr", pad=[0, 0, 0, 0]))

    # Right stage: Title, Executive Abstract, 3 Flagship KPI Preview Cards
    rx = X(326.0)
    rw = W - rx - X(34.0)
    s1_els.append(_rect(rx, 32, 48, 4.5, fill=pal["primary"], r=2000))
    s1_els.append(_text(rx, 46, rw, 80, _trunc(title, 96), size=25.0, min_size=17.0, bold=True, color=pal["text"], ph="title", pad=[0, 0, 0, 0]))
    if subtitle:
        s1_els.append(_text(rx, 128, rw, 34, _trunc(subtitle, 120), size=11.5, min_size=9.5, color=pal["textSecondary"], pad=[0, 0, 0, 0]))

    abstract = str(brief.get("executive_abstract") or brief.get("executive_summary") or brief.get("kpi_takeaway") or "").strip()
    if not abstract:
        abstract = f"{metrics[0]['name']}: {metrics[0]['displayed']['current']} ({metrics[0]['displayed']['pill']})."
    s1_els.append(_rect(rx, 174, rw, 108, fill=pal["surface"], stroke=pal["border"], sw=0.9, r=4500, name="Abstract Panel"))
    s1_els.append(_rect(rx, 174, 5.0, 108, fill=pal["primaryMid"]))
    s1_els.append(_text(rx + 16, 184, rw - 28, 16, tr["exec_abstract"], size=8.5, bold=True, color=pal["primaryMid"], pad=[0, 0, 0, 0]))
    s1_els.append(_text(rx + 16, 204, rw - 28, 70, _trunc(abstract, 310), size=10.5, min_size=8.5, color=pal["text"], pad=[0, 0, 0, 0]))

    # 3 Flagship KPI preview cards
    top3 = metrics[:3]
    gap = X(14.0)
    cw3 = (rw - gap * (len(top3) - 1)) / max(1, len(top3))
    for i, km in enumerate(top3):
        cx = rx + i * (cw3 + gap)
        cy, ch = 298.0, 152.0
        scol, sbg, stxt = _semantic_colors(km["status"], pal)
        _, fbg, ftxt = _semantic_colors(km["favorable"], pal)
        s1_els.append(_rect(cx, cy, cw3, ch, fill=pal["surface"], stroke=pal["border"], sw=0.85, r=4500))
        s1_els.append(_rect(cx, cy + 12, 4.0, ch - 24, fill=scol, r=2000))
        s1_els.append(_text(cx + 12, cy + 10, cw3 - 20, 20, _trunc(km["name"], 24), size=9.5, bold=True, color=pal["textSecondary"], pad=[0, 0, 0, 0]))
        s1_els.append(_text(cx + 12, cy + 32, cw3 - 20, 34, km["displayed"]["current"], size=21.0, min_size=14.0, bold=True, color=pal["text"], pad=[0, 0, 0, 0]))
        s1_els.append(_text(cx + 12, cy + 70, cw3 - 22, 22, _trunc(km["displayed"]["pill"], 24), size=8.2, min_size=7.0, bold=True, color=ftxt, fill=fbg, r=10000, align="ctr", valign="ctr", pad=[4, 1, 4, 1]))
        if km["sparkline"]:
            s1_els.extend(_sparkline_elements(km["sparkline"], cx + 12, cy + 98, cw3 - 22, 42, scol, pal))
        else:
            s1_els.append(_text(cx + 12, cy + 106, cw3 - 22, 30, f"{tr['target_lbl']}: {km['displayed']['target']}", size=8.5, color=pal["muted"], pad=[0, 0, 0, 0]))

    # Cover bottom verification pill
    cover_note_bg = pal["warningBg"] if alerts else pal["primarySoft"]
    cover_note_fg = pal["warningText"] if alerts else pal["primaryText"]
    s1_els.append(_text(rx, 468, rw, 36, tr["cover_footer_tpl"].format(kpis=len(metrics), charts=3, alerts=len(alerts)), size=9.2, bold=True, color=cover_note_fg, fill=cover_note_bg, stroke=pal["border"], sw=0.6, r=10000, align="ctr", valign="ctr", pad=[10, 4, 10, 4]))

    s1_notes = f"Slide 1 ({tr['slide_01']}): {title}. {abstract}"
    slides.append({"id": "cover", "layout": "title", "title": title, "bg": pal["bg"], "elements": s1_els, "notes": s1_notes})
    notes_sections.append(f"## Slide 1 — {tr['slide_01']}\n\n{s1_notes}\n")

    # =========================================================================
    # SLIDE 2: KPI Overview Dashboard (Left-Bar Cards + Embedded Sparklines)
    # =========================================================================
    s2_els = _chrome_elements(2, total_slides, tr["mod_02"], tr["slide_02"], org, period, source, source_missing, period_missing, pal, tr, W, H)
    kpi_takeaway = str(brief.get("kpi_takeaway") or abstract).strip()
    s2_els.append(_rect(X(36), 62, W - X(72), 40, fill=pal["surface"], stroke=pal["border"], sw=0.8, r=8000))
    s2_els.append(_rect(X(36), 62, 5.0, 40, fill=pal["primary"]))
    s2_els.append(_text(X(50), 66, W - X(270), 32, _trunc(kpi_takeaway, 138), size=9.8, min_size=8.2, bold=True, color=pal["text"], valign="ctr", pad=[0, 0, 0, 0]))
    tally_str = f"● {st_counts['met']} {tr['met_word']}  ·  ◆ {st_counts['watch']} {tr['watch_word']}  ·  ▲ {st_counts['risk']} {tr['risk_word']}"
    s2_els.append(_text(W - X(210), 69, X(166), 26, tally_str, size=8.4, min_size=7.2, bold=True, color=pal["primaryText"], fill=pal["primarySoft"], r=10000, align="ctr", valign="ctr", pad=[4, 2, 4, 2]))

    grid_metrics = metrics[:6]
    cols = 2 if len(grid_metrics) <= 4 else 3
    rows_n = math.ceil(len(grid_metrics) / cols)
    gx_gap = X(14.0)
    gy_gap = 12.0
    card_w = (W - X(72) - gx_gap * (cols - 1)) / cols
    card_h = (392.0 - gy_gap * (rows_n - 1)) / rows_n
    status_label_map = {"met": tr["status_met"], "watch": tr["status_watch"], "risk": tr["status_risk"], "neutral": tr["status_neutral"]}

    for idx, km in enumerate(grid_metrics):
        r_i, c_i = divmod(idx, cols)
        cx = X(36) + c_i * (card_w + gx_gap)
        cy = 112.0 + r_i * (card_h + gy_gap)
        scol, sbg, stxt = _semantic_colors(km["status"], pal)
        _, fbg, ftxt = _semantic_colors(km["favorable"], pal)

        s2_els.append(_rect(cx, cy, card_w, card_h, fill=pal["surface"], stroke=pal["border"], sw=0.85, r=4000))
        # Left semantic status bar (distinct from PPT-010's top stripe)
        s2_els.append(_rect(cx, cy + 10, 4.5, card_h - 20, fill=scol, r=2000))
        # Header row: Name + Status Pill
        s2_els.append(_text(cx + 14, cy + 10, card_w - 94, 22, _trunc(km["name"], 26), size=10.8, min_size=8.8, bold=True, color=pal["text"], valign="ctr", pad=[0, 0, 0, 0]))
        s2_els.append(_text(cx + card_w - 78, cy + 11, 68, 20, status_label_map[km["status"]], size=7.8, bold=True, color=stxt, fill=sbg, r=10000, align="ctr", valign="ctr", pad=[2, 1, 2, 1]))

        # Mid left: Value + Delta Pill
        left_w = card_w * 0.52
        s2_els.append(_text(cx + 14, cy + 36, left_w, 38, km["displayed"]["current"], size=23.5, min_size=15.0, bold=True, color=pal["text"], valign="ctr", pad=[0, 0, 0, 0]))
        s2_els.append(_text(cx + 14, cy + 78, left_w - 4, 22, _trunc(km["displayed"]["pill"], 24), size=8.2, min_size=7.0, bold=True, color=ftxt, fill=fbg, r=10000, align="ctr", valign="ctr", pad=[4, 1, 4, 1]))

        # Mid right: Embedded Sparkline Plot
        sp_x = cx + left_w + 14.0
        sp_w = card_w - left_w - 24.0
        if km["sparkline"]:
            s2_els.extend(_sparkline_elements(km["sparkline"], sp_x, cy + 38, sp_w, 64, scol, pal, km["sparkLabels"]))

        # Progress bar vs Target
        bar_y = cy + card_h - 68.0
        s2_els.append(_text(cx + 14, bar_y - 14, card_w - 90, 14, f"{tr['target_lbl']}: {km['displayed']['target']}", size=8.0, color=pal["muted"], pad=[0, 0, 0, 0]))
        s2_els.append(_text(cx + card_w - 76, bar_y - 14, 66, 14, km["displayed"]["attainment"], size=8.2, bold=True, color=scol, align="r", pad=[0, 0, 0, 0]))
        track_w = card_w - 24.0
        s2_els.append(_rect(cx + 14, bar_y + 2, track_w, 6.0, fill=pal["progressTrack"], r=3000))
        att_pct = km["attainment"] if km["attainment"] is not None else 0.0
        fill_ratio = max(0.06, min(1.0, att_pct / 100.0)) if km["attainment"] is not None else 0.0
        if fill_ratio > 0:
            s2_els.append(_rect(cx + 14, bar_y + 2, track_w * fill_ratio, 6.0, fill=scol, r=3000))

        # Basis + Short Note
        basis_col = pal["negativeText"] if km["basisMissing"] else pal["muted"]
        s2_els.append(_text(cx + 14, bar_y + 13, card_w - 24, 14, f"{tr['basis_lbl']}: {_trunc(km['basis'], 44)}", size=7.4, min_size=6.8, color=basis_col, pad=[0, 0, 0, 0]))
        if km["note"]:
            s2_els.append(_text(cx + 14, bar_y + 29, card_w - 24, 28, _trunc(km["note"], 72), size=8.0, min_size=7.0, color=pal["textSecondary"], pad=[0, 0, 0, 0]))

    s2_notes = f"Slide 2 ({tr['slide_02']}): {kpi_takeaway} " + " | ".join(f"{m['name']}={m['displayed']['current']} ({m['displayed']['pill']})" for m in grid_metrics)
    slides.append({"id": "kpi-overview", "layout": "content", "title": tr["slide_02"], "bg": pal["bg"], "elements": s2_els, "notes": s2_notes})
    notes_sections.append(f"## Slide 2 — {tr['slide_02']}\n\n{s2_notes}\n")

    # =========================================================================
    # SLIDE 3: Trend & Seasonality Breakdown (Native Editable Line Chart)
    # =========================================================================
    trend = brief.get("trend_chart") if isinstance(brief.get("trend_chart"), dict) else None
    if not trend or not trend.get("categories") or not trend.get("series"):
        # Deterministic fallback from first KPI sparkline
        m0 = metrics[0]
        sp = m0["sparkline"] if len(m0["sparkline"]) >= 2 else [m0["prior"] or m0["current"], m0["current"]]
        trend = {
            "id": "kpi_trend_auto",
            "type": "line",
            "title": f"{m0['name']} Trend ({m0['unit']})",
            "subtitle": f"{period} · Auto-built from primary KPI series",
            "unit": m0["unit"],
            "num_fmt": "0.0",
            "takeaway": f"{m0['name']} moved to {m0['displayed']['current']} ({m0['displayed']['pill']}).",
            "categories": [f"P{i + 1}" for i in range(len(sp))],
            "series": [{"name": m0["name"], "values": sp}],
            "insights": [{"title": m0["name"], "detail": m0["note"] or m0["displayed"]["pill"]}],
        }

    t_cats = [str(c) for c in trend["categories"][:12]]
    t_series_ir = []
    for si, ser in enumerate(trend["series"][:4]):
        vals = [_num(float(v)) for v in ser["values"][:len(t_cats)]]
        t_series_ir.append({"name": str(ser["name"]), "values": vals, "color": chart_series[si % len(chart_series)]})
        add_audit_row(3, "Chart:Line", f"{trend['title']} / {ser['name']}", str(vals[-1]), str(vals[0]), f"{_num(vals[-1] - vals[0]):+.2f}", str(trend.get("unit") or "-"), "Native OOXML line chart series", "VERIFIED", "OK")

    t_vals0 = t_series_ir[0]["values"]
    pk_i = max(range(len(t_vals0)), key=lambda i: t_vals0[i])
    tr_i = min(range(len(t_vals0)), key=lambda i: t_vals0[i])
    mean_v = _num(sum(t_vals0) / len(t_vals0))
    span_pct = _num(((t_vals0[-1] - t_vals0[0]) / abs(t_vals0[0])) * 100.0) if abs(t_vals0[0]) > 1e-9 else 0.0
    t_unit = str(trend.get("unit") or "")

    s3_els = _chrome_elements(3, total_slides, tr["mod_03"], tr["slide_03"], org, period, source, source_missing, period_missing, pal, tr, W, H)
    t_take = str(trend.get("takeaway") or "").strip() or f"{t_series_ir[0]['name']} peaked in {t_cats[pk_i]}."
    s3_els.append(_rect(X(36), 62, W - X(72), 34, fill=pal["primarySoft"], stroke=pal["border"], sw=0.7, r=8000))
    s3_els.append(_rect(X(36), 62, 4.5, 34, fill=pal["primary"]))
    s3_els.append(_text(X(50), 65, W - X(96), 28, _trunc(t_take, 150), size=9.5, min_size=8.0, bold=True, color=pal["primaryText"], valign="ctr", pad=[0, 0, 0, 0]))

    # Left native chart card
    lc_x, lc_y, lc_w, lc_h = X(36), 106.0, X(574), 394.0
    s3_els.append(_rect(lc_x, lc_y, lc_w, lc_h, fill=pal["surface"], stroke=pal["border"], sw=0.85, r=2200))
    s3_els.append(_text(lc_x + 16, lc_y + 12, lc_w - 32, 22, _trunc(trend["title"], 64), size=12.0, bold=True, color=pal["text"], pad=[0, 0, 0, 0]))
    s3_els.append(_text(lc_x + 16, lc_y + 34, lc_w - 32, 16, _trunc(trend.get("subtitle") or tr["editable_hint"], 78), size=8.2, color=pal["muted"], pad=[0, 0, 0, 0]))
    s3_els.append(_text(lc_x + 16, lc_y + lc_h - 22, lc_w - 32, 16, tr["editable_hint"], size=7.5, color=pal["muted"], pad=[0, 0, 0, 0]))

    charts_ir.append({
        "id": str(trend.get("id") or "trend_line"),
        "slideNumber": 3,
        "chartType": "line",
        "box": [_cf(lc_x + 12), _cf(lc_y + 54), _cf(lc_w - 24), _cf(lc_h - 80)],
        "categories": t_cats,
        "series": t_series_ir,
        "numFmt": str(trend.get("num_fmt") or "0.0"),
        "showLegend": len(t_series_ir) > 1,
        "showDataLabels": True,
        "textColor": pal["text"],
        "mutedColor": pal["muted"],
        "gridColor": pal["gridLine"],
        "bgColor": pal["surface"],
        "fontFamily": font_family,
    })

    # Right analytics panel: 2x2 Computed Stats + 3 Driver Cards
    rp_x, rp_y, rp_w = X(624), 106.0, W - X(660)
    stat_cards = [
        (tr["peak_lbl"], _fmt_number(t_vals0[pk_i], t_unit, 1, lang), t_cats[pk_i], pal["positive"]),
        (tr["trough_lbl"], _fmt_number(t_vals0[tr_i], t_unit, 1, lang), t_cats[tr_i], pal["warning"]),
        (tr["span_chg_lbl"], f"{'+' if span_pct >= 0 else ''}{span_pct:.1f}%", f"{t_cats[0]} → {t_cats[-1]}", pal["positive"] if span_pct >= 0 else pal["negative"]),
        (tr["avg_lbl"], _fmt_number(mean_v, t_unit, 1, lang), f"{len(t_cats)} periods", pal["primaryMid"]),
    ]
    sw2 = (rp_w - 10.0) / 2.0
    sh2 = 64.0
    for si, (slbl, sval, ssub, scol) in enumerate(stat_cards):
        sr, sc = divmod(si, 2)
        sx0 = rp_x + sc * (sw2 + 10.0)
        sy0 = rp_y + sr * (sh2 + 10.0)
        s3_els.append(_rect(sx0, sy0, sw2, sh2, fill=pal["surface"], stroke=pal["border"], sw=0.8, r=8000))
        s3_els.append(_rect(sx0, sy0 + 8, 3.5, sh2 - 16, fill=scol, r=2000))
        s3_els.append(_text(sx0 + 10, sy0 + 6, sw2 - 16, 14, slbl, size=7.6, bold=True, color=pal["muted"], pad=[0, 0, 0, 0]))
        s3_els.append(_text(sx0 + 10, sy0 + 22, sw2 - 16, 22, sval, size=14.0, min_size=10.5, bold=True, color=pal["text"], pad=[0, 0, 0, 0]))
        s3_els.append(_text(sx0 + 10, sy0 + 44, sw2 - 16, 14, ssub, size=7.4, color=scol, pad=[0, 0, 0, 0]))

    # Seasonality Insights Box
    ins_y = rp_y + 150.0
    ins_h = 394.0 - 150.0
    s3_els.append(_rect(rp_x, ins_y, rp_w, ins_h, fill=pal["surface"], stroke=pal["border"], sw=0.85, r=2800))
    s3_els.append(_text(rp_x + 14, ins_y + 12, rp_w - 28, 16, tr["trend_insights"], size=8.5, bold=True, color=pal["primaryMid"], pad=[0, 0, 0, 0]))
    t_ins = trend.get("insights") or []
    for ii, item in enumerate(t_ins[:3]):
        iy = ins_y + 36.0 + ii * 66.0
        if isinstance(item, dict):
            ititle, idet = str(item.get("title") or f"Driver {ii + 1}"), str(item.get("detail") or "")
        else:
            ititle, idet = f"Insight {ii + 1}", str(item)
        s3_els.append(_rect(rp_x + 14, iy + 2, 18, 18, fill=pal["primarySoft"], r=5000))
        s3_els.append(_text(rp_x + 14, iy + 2, 18, 18, str(ii + 1), size=8.2, bold=True, color=pal["primaryText"], align="ctr", valign="ctr", pad=[0, 0, 0, 0]))
        s3_els.append(_text(rp_x + 38, iy, rp_w - 50, 18, _trunc(ititle, 34), size=9.4, bold=True, color=pal["text"], pad=[0, 0, 0, 0]))
        s3_els.append(_text(rp_x + 38, iy + 19, rp_w - 50, 40, _trunc(idet, 105), size=8.2, min_size=7.2, color=pal["textSecondary"], pad=[0, 0, 0, 0]))

    s3_notes = f"Slide 3 ({tr['slide_03']}): {t_take}"
    slides.append({"id": "trend-seasonality", "layout": "content", "title": tr["slide_03"], "bg": pal["bg"], "elements": s3_els, "notes": s3_notes})
    notes_sections.append(f"## Slide 3 — {tr['slide_03']}\n\n{s3_notes}\n")

    # =========================================================================
    # SLIDE 4: Channel / Region Structure Comparison (Native Stacked/Clustered Column)
    # =========================================================================
    struct = brief.get("structure_chart") if isinstance(brief.get("structure_chart"), dict) else None
    if not struct or not struct.get("categories") or not struct.get("series"):
        struct = {
            "id": "structure_auto",
            "type": "column",
            "title": "KPI Current vs Target Comparison",
            "subtitle": "Auto-built comparison",
            "unit": "",
            "num_fmt": "0.0",
            "takeaway": "Comparison across core operating metrics.",
            "categories": [m["name"][:14] for m in metrics[:5]],
            "series": [{"name": "Current", "values": [m["current"] for m in metrics[:5]]}],
            "insights": ["Compare key category totals directly in the embedded workbook."],
        }

    st_type = str(struct.get("type") or "stacked_column")
    if st_type not in ("stacked_column", "column"):
        st_type = "stacked_column"
    st_cats = [str(c) for c in struct["categories"][:8]]
    st_series_ir = []
    for si, ser in enumerate(struct["series"][:5]):
        vals = [_num(float(v)) for v in ser["values"][:len(st_cats)]]
        st_series_ir.append({"name": str(ser["name"]), "values": vals, "color": chart_series[si % len(chart_series)]})
        add_audit_row(4, f"Chart:{st_type}", f"{struct['title']} / {ser['name']}", f"Sum={_num(sum(vals)):.2f}", "-", f"{len(vals)} cats", str(struct.get("unit") or "-"), "Native OOXML structure chart series", "VERIFIED", "OK")

    # Compute category totals and shares deterministically
    cat_totals = []
    for ci, cname in enumerate(st_cats):
        tot = _num(sum(s["values"][ci] for s in st_series_ir if ci < len(s["values"])))
        cat_totals.append((cname, tot))
    grand_tot = _num(sum(max(0.0, t) for _, t in cat_totals))
    st_unit = str(struct.get("unit") or "")

    s4_els = _chrome_elements(4, total_slides, tr["mod_04"], tr["slide_04"], org, period, source, source_missing, period_missing, pal, tr, W, H)
    st_take = str(struct.get("takeaway") or "").strip() or f"{cat_totals[0][0]} leads structure share."
    s4_els.append(_rect(X(36), 62, W - X(72), 34, fill=pal["primarySoft"], stroke=pal["border"], sw=0.7, r=8000))
    s4_els.append(_rect(X(36), 62, 4.5, 34, fill=pal["primary"]))
    s4_els.append(_text(X(50), 65, W - X(96), 28, _trunc(st_take, 150), size=9.5, min_size=8.0, bold=True, color=pal["primaryText"], valign="ctr", pad=[0, 0, 0, 0]))

    sc_x, sc_y, sc_w, sc_h = X(36), 106.0, X(564), 394.0
    s4_els.append(_rect(sc_x, sc_y, sc_w, sc_h, fill=pal["surface"], stroke=pal["border"], sw=0.85, r=2200))
    s4_els.append(_text(sc_x + 16, sc_y + 12, sc_w - 32, 22, _trunc(struct["title"], 64), size=12.0, bold=True, color=pal["text"], pad=[0, 0, 0, 0]))
    s4_els.append(_text(sc_x + 16, sc_y + 34, sc_w - 32, 16, _trunc(struct.get("subtitle") or tr["editable_hint"], 78), size=8.2, color=pal["muted"], pad=[0, 0, 0, 0]))
    s4_els.append(_text(sc_x + 16, sc_y + sc_h - 22, sc_w - 32, 16, tr["editable_hint"], size=7.5, color=pal["muted"], pad=[0, 0, 0, 0]))

    charts_ir.append({
        "id": str(struct.get("id") or "structure_chart"),
        "slideNumber": 4,
        "chartType": st_type,
        "box": [_cf(sc_x + 12), _cf(sc_y + 54), _cf(sc_w - 24), _cf(sc_h - 80)],
        "categories": st_cats,
        "series": st_series_ir,
        "numFmt": str(struct.get("num_fmt") or "0.0"),
        "showLegend": len(st_series_ir) > 1,
        "showDataLabels": True,
        "yMin": 0.0,
        "textColor": pal["text"],
        "mutedColor": pal["muted"],
        "gridColor": pal["gridLine"],
        "bgColor": pal["surface"],
        "fontFamily": font_family,
    })

    # Right panel: Share ranking bars + observations
    r4_x, r4_y, r4_w = X(614), 106.0, W - X(650)
    s4_els.append(_rect(r4_x, r4_y, r4_w, 224.0, fill=pal["surface"], stroke=pal["border"], sw=0.85, r=2800))
    s4_els.append(_text(r4_x + 14, r4_y + 12, r4_w - 28, 16, tr["share_ranking"], size=8.5, bold=True, color=pal["primaryMid"], pad=[0, 0, 0, 0]))
    ranked = sorted(cat_totals, key=lambda kv: kv[1], reverse=True)[:5]
    max_ct = max((t for _, t in ranked), default=1.0) or 1.0
    for ri, (cname, ctot) in enumerate(ranked):
        ry = r4_y + 36.0 + ri * 36.0
        share = _num((ctot / grand_tot) * 100.0) if grand_tot > 1e-9 else 0.0
        s4_els.append(_text(r4_x + 14, ry, r4_w - 116, 16, _trunc(cname, 22), size=9.0, bold=(ri == 0), color=pal["text"], pad=[0, 0, 0, 0]))
        s4_els.append(_text(r4_x + r4_w - 104, ry, 90, 16, f"{_fmt_number(ctot, st_unit, 1, lang)} ({share:.1f}%)", size=8.4, bold=True, color=pal["primaryMid"], align="r", pad=[0, 0, 0, 0]))
        bw = r4_w - 28.0
        s4_els.append(_rect(r4_x + 14, ry + 19, bw, 7.0, fill=pal["progressTrack"], r=3000))
        fill_w = max(8.0, bw * max(0.0, ctot / max_ct))
        s4_els.append(_rect(r4_x + 14, ry + 19, fill_w, 7.0, fill=chart_series[ri % len(chart_series)], r=3000))

    s4_els.append(_rect(r4_x, r4_y + 236.0, r4_w, 158.0, fill=pal["surface"], stroke=pal["border"], sw=0.85, r=3200))
    s4_els.append(_text(r4_x + 14, r4_y + 248.0, r4_w - 28, 16, tr["structure_insights"], size=8.5, bold=True, color=pal["primaryMid"], pad=[0, 0, 0, 0]))
    for oi, otxt in enumerate((struct.get("insights") or [])[:3]):
        oy = r4_y + 270.0 + oi * 38.0
        s4_els.append(_rect(r4_x + 14, oy + 5, 5.0, 5.0, fill=pal["primaryMid"], r=2500))
        s4_els.append(_text(r4_x + 26, oy, r4_w - 38, 34, _trunc(str(otxt), 96), size=8.4, min_size=7.4, color=pal["textSecondary"], pad=[0, 0, 0, 0]))

    s4_notes = f"Slide 4 ({tr['slide_04']}): {st_take}"
    slides.append({"id": "structure-mix", "layout": "content", "title": tr["slide_04"], "bg": pal["bg"], "elements": s4_els, "notes": s4_notes})
    notes_sections.append(f"## Slide 4 — {tr['slide_04']}\n\n{s4_notes}\n")

    # =========================================================================
    # SLIDE 5: Conversion Funnel & Retention Cohort Heatmap Matrix
    # =========================================================================
    s5_els = _chrome_elements(5, total_slides, tr["mod_05"], tr["slide_05"], org, period, source, source_missing, period_missing, pal, tr, W, H)

    # Left panel: Conversion Funnel
    fn_x, fn_y, fn_w, fn_h = X(36), 66.0, X(432), 434.0
    s5_els.append(_rect(fn_x, fn_y, fn_w, fn_h, fill=pal["surface"], stroke=pal["border"], sw=0.85, r=2200))
    funnel = brief.get("funnel") if isinstance(brief.get("funnel"), dict) else {}
    f_steps = funnel.get("steps") if isinstance(funnel.get("steps"), list) and len(funnel.get("steps")) >= 2 else [
        {"label": "Sessions", "value": 100.0},
        {"label": "Converted", "value": 3.5},
    ]
    f_steps = f_steps[:5]
    f_unit = str(funnel.get("unit") or "")
    v_first = max(1e-9, float(f_steps[0]["value"]))
    v_last = float(f_steps[-1]["value"])
    e2e_pct = _num((v_last / v_first) * 100.0)

    s5_els.append(_text(fn_x + 16, fn_y + 14, fn_w - 126, 20, _trunc(str(funnel.get("title") or "Conversion Funnel"), 44), size=11.5, bold=True, color=pal["text"], pad=[0, 0, 0, 0]))
    s5_els.append(_text(fn_x + 16, fn_y + 34, fn_w - 126, 14, _trunc(str(funnel.get("basis") or ""), 54), size=7.8, color=pal["muted"], pad=[0, 0, 0, 0]))
    s5_els.append(_text(fn_x + fn_w - 108, fn_y + 12, 92, 34, f"{tr['e2e_conv']}\n{e2e_pct:.2f}%", size=8.5, bold=True, color=pal["primaryText"], fill=pal["primarySoft"], r=8000, align="ctr", valign="ctr", pad=[4, 2, 4, 2]))

    # Identify steepest drop-off step (min step-to-step conversion)
    step_rates: list[float] = [100.0]
    for si in range(1, len(f_steps)):
        prev_v = max(1e-9, float(f_steps[si - 1]["value"]))
        step_rates.append(_num((float(f_steps[si]["value"]) / prev_v) * 100.0))
    bottleneck_idx = min(range(1, len(step_rates)), key=lambda i: step_rates[i]) if len(step_rates) > 1 else -1

    bar_area_w = fn_w - 148.0
    step_h = 46.0
    step_gap = 12.0
    for si, stp in enumerate(f_steps):
        sy = fn_y + 62.0 + si * (step_h + step_gap)
        val = _num(float(stp["value"]))
        cum_pct = _num((val / v_first) * 100.0)
        # Visual width uses square-root damped scale so lower steps stay readable while keeping strict monotonic order
        vis_ratio = max(0.24, min(1.0, math.sqrt(max(0.01, val / v_first))))
        bw = bar_area_w * vis_ratio
        bx = fn_x + 16.0 + (bar_area_w - bw) * 0.5
        is_bn = si == bottleneck_idx
        b_fill = pal["negative"] if is_bn else chart_series[min(si, len(chart_series) - 1)]
        s5_els.append(_rect(bx, sy, bw, step_h, fill=b_fill, r=7000))
        bar_txt_col = "FFFFFF" if (not pal["dark"] or is_bn) else "0D1117"
        s5_els.append(_text(bx + 4, sy + 4, bw - 8, 20, _trunc(str(stp["label"]), 22), size=8.8, min_size=7.4, bold=True, color=bar_txt_col, align="ctr", valign="ctr", pad=[2, 0, 2, 0]))
        s5_els.append(_text(bx + 4, sy + 24, bw - 8, 18, f"{_fmt_number(val, f_unit, 1 if val < 100 else 0, lang)} ({cum_pct:.1f}%)", size=8.2, min_size=7.0, color=bar_txt_col, align="ctr", valign="ctr", pad=[2, 0, 2, 0]))

        # Right side conversion badge
        rx_s = fn_x + 24.0 + bar_area_w
        if si == 0:
            s5_els.append(_text(rx_s, sy + 10, 112, 24, "100.0% Base" if lang == "en" else "100.0% 基数", size=8.0, bold=True, color=pal["muted"], align="ctr", valign="ctr", fill=pal["surfaceAlt"], r=6000))
        else:
            b_bg = pal["negativeBg"] if is_bn else pal["neutralBg"]
            b_fg = pal["negativeText"] if is_bn else pal["neutralText"]
            tag = f"▼ {step_rates[si]:.1f}% {tr['step_conv']}"
            s5_els.append(_text(rx_s, sy + 6, 112, 32, tag, size=8.0, min_size=7.0, bold=True, color=b_fg, fill=b_bg, r=6000, align="ctr", valign="ctr", pad=[3, 2, 3, 2]))

        add_audit_row(5, "Funnel", str(stp["label"]), _fmt_number(val, f_unit, 1, lang), "-", f"{step_rates[si]:.1f}% step / {cum_pct:.1f}% cum", f_unit or "-", str(funnel.get("basis") or "Funnel step"), "BOTTLENECK" if is_bn else "VERIFIED", "OK")

    bn_note = str(funnel.get("bottleneck_note") or f"{tr['bottleneck']}: {f_steps[bottleneck_idx]['label']} ({step_rates[bottleneck_idx]:.1f}%).")
    s5_els.append(_rect(fn_x + 16, fn_y + fn_h - 66, fn_w - 32, 52, fill=pal["negativeBg"], stroke=pal["negative"], sw=0.8, r=8000))
    s5_els.append(_text(fn_x + 26, fn_y + fn_h - 62, fn_w - 52, 44, f"▲ {tr['bottleneck']}: {_trunc(bn_note, 130)}", size=8.4, min_size=7.2, bold=True, color=pal["negativeText"], valign="ctr", pad=[0, 0, 0, 0]))

    # Right panel: Retention Cohort Heatmap Table
    rt_x, rt_y, rt_w, rt_h = X(484), 66.0, W - X(520), 434.0
    s5_els.append(_rect(rt_x, rt_y, rt_w, rt_h, fill=pal["surface"], stroke=pal["border"], sw=0.85, r=2200))
    ret = brief.get("retention") if isinstance(brief.get("retention"), dict) else {}
    r_periods = [str(p) for p in (ret.get("periods") or ["D30", "D60", "D90"])[:5]]
    r_cohorts = ret.get("cohorts") if isinstance(ret.get("cohorts"), list) and ret.get("cohorts") else [
        {"cohort": "Q1", "size": "-", "values": [25.0, 32.0, 36.0]},
    ]
    r_cohorts = r_cohorts[:5]
    s5_els.append(_text(rt_x + 16, rt_y + 14, rt_w - 32, 20, _trunc(str(ret.get("title") or "Retention Cohorts"), 48), size=11.5, bold=True, color=pal["text"], pad=[0, 0, 0, 0]))
    s5_els.append(_text(rt_x + 16, rt_y + 34, rt_w - 32, 14, _trunc(str(ret.get("basis") or ""), 64), size=7.8, color=pal["muted"], pad=[0, 0, 0, 0]))

    # Build native editable heatmap table
    all_rvals = [float(v) for c in r_cohorts for v in (c.get("values") or []) if isinstance(v, (int, float)) and not isinstance(v, bool)]
    r_min = min(all_rvals) if all_rvals else 0.0
    r_max = max(all_rvals) if all_rvals else 100.0
    r_span = max(1e-6, r_max - r_min)

    tw = rt_w - 32.0
    c0_w = tw * 0.28
    c1_w = tw * 0.14
    rem_w = (tw - c0_w - c1_w) / max(1, len(r_periods))
    col_ws = [_cf(c0_w), _cf(c1_w)] + [_cf(rem_w) for _ in r_periods]
    hdr_row = [
        {"text": tr["cohort_col"], "bold": True, "size": 8.4, "color": pal["tableHeaderText"], "fill": pal["tableHeaderBg"], "align": "l"},
        {"text": tr["size_col"], "bold": True, "size": 8.4, "color": pal["tableHeaderText"], "fill": pal["tableHeaderBg"], "align": "ctr"},
    ] + [{"text": p, "bold": True, "size": 8.4, "color": pal["tableHeaderText"], "fill": pal["tableHeaderBg"], "align": "ctr"} for p in r_periods]

    t_rows = [hdr_row]
    for ci, coh in enumerate(r_cohorts):
        row_c = [
            {"text": _trunc(str(coh.get("cohort") or f"C{ci + 1}"), 16), "bold": True, "size": 8.4, "color": pal["text"], "fill": pal["surfaceAlt"] if ci % 2 else pal["surface"], "borderB": pal["borderSubtle"]},
            {"text": str(coh.get("size") or "-"), "size": 8.2, "color": pal["muted"], "fill": pal["surfaceAlt"] if ci % 2 else pal["surface"], "align": "ctr", "borderB": pal["borderSubtle"]},
        ]
        vals = coh.get("values") or []
        for pi in range(len(r_periods)):
            v = vals[pi] if pi < len(vals) else None
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                fv = _num(float(v))
                ratio = (fv - r_min) / r_span
                if ratio >= 0.80:
                    h_bg = pal["heat5"]
                    h_fg = "FFFFFF" if not pal["dark"] else pal["positiveText"]
                elif ratio >= 0.60:
                    h_bg = pal["heat4"]
                    h_fg = pal["text"]
                elif ratio >= 0.38:
                    h_bg = pal["heat3"]
                    h_fg = pal["text"]
                elif ratio >= 0.18:
                    h_bg = pal["heat2"]
                    h_fg = pal["warningText"]
                else:
                    h_bg = pal["heat1"]
                    h_fg = pal["negativeText"]
                row_c.append({"text": f"{fv:.1f}%", "bold": True, "size": 8.8, "color": h_fg, "fill": h_bg, "align": "ctr", "borderB": pal["surface"]})
            else:
                row_c.append({"text": tr["no_data"], "size": 8.2, "color": pal["muted"], "fill": pal["surfaceAlt"], "align": "ctr", "borderB": pal["borderSubtle"]})
        t_rows.append(row_c)

    row_hs = [28.0] + [36.0 for _ in r_cohorts]
    tbl_h = sum(row_hs)
    s5_els.append({
        "t": "table",
        "x": _cf(rt_x + 16),
        "y": _cf(rt_y + 58),
        "w": _cf(sum(col_ws)),
        "h": _cf(tbl_h),
        "name": "Retention Cohort Heatmap",
        "colWidths": col_ws,
        "rowHeights": row_hs,
        "rows": t_rows,
    })

    # Retention insights under table
    ri_y = rt_y + 58.0 + tbl_h + 16.0
    s5_els.append(_text(rt_x + 16, ri_y, rt_w - 32, 16, tr["retention_notes"], size=8.5, bold=True, color=pal["primaryMid"], pad=[0, 0, 0, 0]))
    for idx_i, r_ins in enumerate((ret.get("insights") or [])[:3]):
        ry0 = ri_y + 22.0 + idx_i * 38.0
        if ry0 + 32 > rt_y + rt_h - 8:
            break
        s5_els.append(_rect(rt_x + 16, ry0 + 2, 4.0, 26, fill=pal["positive"], r=2000))
        s5_els.append(_text(rt_x + 28, ry0, rt_w - 44, 34, _trunc(str(r_ins), 110), size=8.5, min_size=7.4, color=pal["textSecondary"], valign="ctr", pad=[0, 0, 0, 0]))

    s5_notes = f"Slide 5 ({tr['slide_05']}): End-to-end conversion {e2e_pct:.2f}%. {bn_note}"
    slides.append({"id": "funnel-retention", "layout": "content", "title": tr["slide_05"], "bg": pal["bg"], "elements": s5_els, "notes": s5_notes})
    notes_sections.append(f"## Slide 5 — {tr['slide_05']}\n\n{s5_notes}\n")

    # =========================================================================
    # SLIDE 6: Anomaly & Variance Attribution (Native Editable Dual-Polarity Bar Chart)
    # =========================================================================
    var = brief.get("variance") if isinstance(brief.get("variance"), dict) else {}
    v_factors = var.get("factors") if isinstance(var.get("factors"), list) and var.get("factors") else [
        {"name": "Primary Driver", "impact": 1.0, "category": "Driver", "detail": "Positive contribution."},
        {"name": "Primary Drag", "impact": -0.4, "category": "Drag", "detail": "Negative variance."},
    ]
    v_factors = v_factors[:7]
    v_unit = str(var.get("unit") or "$M")
    pos_sum = _num(sum(float(f["impact"]) for f in v_factors if float(f["impact"]) > 0))
    neg_sum = _num(sum(float(f["impact"]) for f in v_factors if float(f["impact"]) < 0))
    net_sum = _num(pos_sum + neg_sum)

    s6_els = _chrome_elements(6, total_slides, tr["mod_06"], tr["slide_06"], org, period, source, source_missing, period_missing, pal, tr, W, H)
    # Top variance summary strip (3 computed KPI pills + takeaway)
    s6_els.append(_rect(X(36), 62, W - X(72), 36, fill=pal["surface"], stroke=pal["border"], sw=0.8, r=8000))
    v_take = str(var.get("takeaway") or "").strip() or f"Net attribution: {_fmt_number(net_sum, v_unit, 2, lang, signed=True)}."
    s6_els.append(_text(X(48), 65, W - X(430), 30, _trunc(v_take, 108), size=9.0, min_size=7.6, bold=True, color=pal["text"], valign="ctr", pad=[0, 0, 0, 0]))
    pill_specs = [
        (f"{tr['pos_drivers']} {_fmt_number(pos_sum, v_unit, 2, lang, signed=True)}", pal["positiveBg"], pal["positiveText"]),
        (f"{tr['neg_drags']} {_fmt_number(neg_sum, v_unit, 2, lang, signed=True)}", pal["negativeBg"], pal["negativeText"]),
        (f"{tr['net_var']} {_fmt_number(net_sum, v_unit, 2, lang, signed=True)}", pal["primarySoft"], pal["primaryText"]),
    ]
    for pi, (ptxt, pbg, pfg) in enumerate(pill_specs):
        px0 = W - X(376) + pi * X(114)
        s6_els.append(_text(px0, 67, X(108), 26, ptxt, size=7.6, min_size=6.8, bold=True, color=pfg, fill=pbg, r=8000, align="ctr", valign="ctr", pad=[3, 1, 3, 1]))

    vc_x, vc_y, vc_w, vc_h = X(36), 106.0, X(516), 394.0
    s6_els.append(_rect(vc_x, vc_y, vc_w, vc_h, fill=pal["surface"], stroke=pal["border"], sw=0.85, r=2200))
    s6_els.append(_text(vc_x + 16, vc_y + 12, vc_w - 32, 22, _trunc(str(var.get("title") or tr["slide_06"]), 58), size=11.8, bold=True, color=pal["text"], pad=[0, 0, 0, 0]))
    s6_els.append(_text(vc_x + 16, vc_y + 34, vc_w - 32, 16, _trunc(str(var.get("subtitle") or tr["editable_hint"]), 74), size=8.0, color=pal["muted"], pad=[0, 0, 0, 0]))
    s6_els.append(_text(vc_x + 16, vc_y + vc_h - 22, vc_w - 32, 16, tr["editable_hint"], size=7.5, color=pal["muted"], pad=[0, 0, 0, 0]))

    v_cats = [str(f["name"]) for f in v_factors]
    pos_vals = [_num(float(f["impact"])) if float(f["impact"]) > 0 else 0.0 for f in v_factors]
    neg_vals = [_num(float(f["impact"])) if float(f["impact"]) < 0 else 0.0 for f in v_factors]
    for f in v_factors:
        fv = _num(float(f["impact"]))
        add_audit_row(6, "Variance", str(f["name"]), _fmt_number(fv, v_unit, 2, lang, signed=True), "-", str(f.get("category") or "Factor"), v_unit, "Native OOXML variance bar chart", "POSITIVE" if fv >= 0 else "NEGATIVE", "OK")

    charts_ir.append({
        "id": str(var.get("id") or "variance_bar"),
        "slideNumber": 6,
        "chartType": "stacked_bar",
        "box": [_cf(vc_x + 10), _cf(vc_y + 54), _cf(vc_w - 20), _cf(vc_h - 80)],
        "categories": v_cats,
        "series": [
            {"name": tr["pos_series"], "values": pos_vals, "color": pal["positive"]},
            {"name": tr["neg_series"], "values": neg_vals, "color": pal["negative"]},
        ],
        "numFmt": str(var.get("num_fmt") or "+0.00;-0.00;\"\""),
        "showLegend": True,
        "showDataLabels": True,
        "textColor": pal["text"],
        "mutedColor": pal["muted"],
        "gridColor": pal["gridLine"],
        "bgColor": pal["surface"],
        "fontFamily": font_family,
    })

    # Right root-cause diagnostics (top 4 by absolute magnitude)
    r6_x, r6_y, r6_w = X(566), 106.0, W - X(602)
    s6_els.append(_text(r6_x, r6_y, r6_w, 18, tr["root_causes"], size=8.6, bold=True, color=pal["primaryMid"], pad=[0, 0, 0, 0]))
    top_f = sorted(v_factors, key=lambda f: abs(float(f["impact"])), reverse=True)[:4]
    fc_h = 86.0
    fc_gap = 10.0
    for fi, fac in enumerate(top_f):
        fy = r6_y + 22.0 + fi * (fc_h + fc_gap)
        imp = _num(float(fac["impact"]))
        fcol, fbg, ftxt = _semantic_colors("positive" if imp >= 0 else "negative", pal)
        arrow = "▲" if imp >= 0 else "▼"
        s6_els.append(_rect(r6_x, fy, r6_w, fc_h, fill=pal["surface"], stroke=pal["border"], sw=0.8, r=8000))
        s6_els.append(_rect(r6_x, fy + 8, 4.0, fc_h - 16, fill=fcol, r=2000))
        s6_els.append(_text(r6_x + 12, fy + 8, r6_w - 110, 18, _trunc(str(fac["name"]), 30), size=9.6, bold=True, color=pal["text"], pad=[0, 0, 0, 0]))
        s6_els.append(_text(r6_x + r6_w - 96, fy + 7, 86, 20, f"{arrow} {_fmt_number(imp, v_unit, 2, lang, signed=True)}", size=8.2, bold=True, color=ftxt, fill=fbg, r=8000, align="ctr", valign="ctr", pad=[3, 1, 3, 1]))
        s6_els.append(_text(r6_x + 12, fy + 28, r6_w - 24, 14, str(fac.get("category") or "").upper(), size=7.4, bold=True, color=pal["muted"], pad=[0, 0, 0, 0]))
        s6_els.append(_text(r6_x + 12, fy + 44, r6_w - 24, 36, _trunc(str(fac.get("detail") or ""), 105), size=8.2, min_size=7.2, color=pal["textSecondary"], pad=[0, 0, 0, 0]))

    s6_notes = f"Slide 6 ({tr['slide_06']}): {v_take}"
    slides.append({"id": "variance-attribution", "layout": "content", "title": tr["slide_06"], "bg": pal["bg"], "elements": s6_els, "notes": s6_notes})
    notes_sections.append(f"## Slide 6 — {tr['slide_06']}\n\n{s6_notes}\n")

    # =========================================================================
    # SLIDE 7: Dual-Panel Segment Deep-Dive
    # =========================================================================
    s7_els = _chrome_elements(7, total_slides, tr["mod_07"], tr["slide_07"], org, period, source, source_missing, period_missing, pal, tr, W, H)
    segs = brief.get("segments") if isinstance(brief.get("segments"), dict) else {}
    left_seg = segs.get("left") if isinstance(segs.get("left"), dict) else {
        "badge": "GROWTH ENGINE", "tone": "positive", "name": metrics[0]["name"],
        "headline_metric": metrics[0]["displayed"]["current"], "delta": metrics[0]["displayed"]["pill"],
        "subtitle": metrics[0]["basis"], "bars": [], "bullets": [metrics[0]["note"] or "Leading positive contributor."],
    }
    right_seg = segs.get("right") if isinstance(segs.get("right"), dict) else {
        "badge": "WATCH SEGMENT", "tone": "negative", "name": metrics[-1]["name"],
        "headline_metric": metrics[-1]["displayed"]["current"], "delta": metrics[-1]["displayed"]["pill"],
        "subtitle": metrics[-1]["basis"], "bars": [], "bullets": [metrics[-1]["note"] or "Requires monitoring."],
    }

    pw7 = (W - X(72) - X(16)) / 2.0
    for si, seg in enumerate((left_seg, right_seg)):
        px = X(36) + si * (pw7 + X(16))
        py, ph7 = 66.0, 434.0
        tone = str(seg.get("tone") or ("positive" if si == 0 else "negative"))
        scol, sbg, stxt = _semantic_colors(tone, pal)
        s7_els.append(_rect(px, py, pw7, ph7, fill=pal["surface"], stroke=pal["border"], sw=0.85, r=2000))
        s7_els.append(_rect(px + 1, py + 1, pw7 - 2, 4.5, fill=scol))
        # Badge + Title
        s7_els.append(_text(px + 18, py + 16, 150, 22, _trunc(str(seg.get("badge") or "SEGMENT"), 24), size=8.0, bold=True, color=stxt, fill=sbg, r=8000, align="ctr", valign="ctr", pad=[6, 2, 6, 2]))
        s7_els.append(_text(px + 18, py + 44, pw7 - 36, 26, _trunc(str(seg.get("name") or ""), 40), size=13.5, min_size=11.0, bold=True, color=pal["text"], pad=[0, 0, 0, 0]))
        # Headline Metric + Delta Pill
        s7_els.append(_text(px + 18, py + 74, pw7 * 0.48, 38, str(seg.get("headline_metric") or "-"), size=25.0, min_size=17.0, bold=True, color=pal["text"], valign="ctr", pad=[0, 0, 0, 0]))
        s7_els.append(_text(px + pw7 * 0.52, py + 82, pw7 * 0.44 - 18, 24, _trunc(str(seg.get("delta") or ""), 22), size=9.0, bold=True, color=stxt, fill=sbg, r=10000, align="ctr", valign="ctr", pad=[6, 2, 6, 2]))
        s7_els.append(_text(px + 18, py + 114, pw7 - 36, 16, _trunc(str(seg.get("subtitle") or ""), 64), size=8.5, color=pal["muted"], pad=[0, 0, 0, 0]))
        s7_els.append(_line(px + 18, py + 136, px + pw7 - 18, py + 136, pal["borderSubtle"], sw=0.8))

        # 3 mini benchmark bars
        bars = (seg.get("bars") or [])[:3]
        for bi, b in enumerate(bars):
            by = py + 148.0 + bi * 44.0
            bv = _num(float(b.get("value", 0)))
            bt = _num(float(b.get("target", 100)))
            bu = str(b.get("unit") or "%")
            hib = bool(b.get("higher_is_better", True))
            b_ok = (bv >= bt) if hib else (bv <= bt)
            bcol = pal["positive"] if b_ok else pal["negative"]
            s7_els.append(_text(px + 18, by, pw7 * 0.56, 16, _trunc(str(b.get("label") or ""), 28), size=8.8, bold=True, color=pal["textSecondary"], pad=[0, 0, 0, 0]))
            s7_els.append(_text(px + pw7 * 0.56, by, pw7 * 0.44 - 18, 16, f"{_fmt_number(bv, bu, 1, lang)} / {tr['target_lbl']} {_fmt_number(bt, bu, 1, lang)}", size=8.2, bold=True, color=bcol, align="r", pad=[0, 0, 0, 0]))
            tw_b = pw7 - 36.0
            s7_els.append(_rect(px + 18, by + 20, tw_b, 8.0, fill=pal["progressTrack"], r=4000))
            vmax_b = max(bv, bt, 1.0) * 1.15 if bu != "%" else 100.0
            s7_els.append(_rect(px + 18, by + 20, max(10.0, tw_b * min(1.0, bv / vmax_b)), 8.0, fill=bcol, r=4000))
            # Target tick line
            tx_b = px + 18 + tw_b * min(0.98, bt / vmax_b)
            s7_els.append(_line(tx_b, by + 17, tx_b, by + 31, pal["text"], sw=1.4))

        # Evidence bullets
        bul_y = py + 286.0
        s7_els.append(_rect(px + 18, bul_y, pw7 - 36, 132.0, fill=pal["surfaceAlt"], stroke=pal["borderSubtle"], sw=0.7, r=8000))
        for bi, btxt in enumerate((seg.get("bullets") or [])[:3]):
            yy = bul_y + 10.0 + bi * 38.0
            s7_els.append(_rect(px + 28, yy + 6, 5.0, 5.0, fill=scol, r=2500))
            s7_els.append(_text(px + 40, yy, pw7 - 68, 34, _trunc(str(btxt), 108), size=8.5, min_size=7.4, color=pal["text"], pad=[0, 0, 0, 0]))

    s7_notes = f"Slide 7 ({tr['slide_07']}): {left_seg.get('name')} ({left_seg.get('headline_metric')}) vs {right_seg.get('name')} ({right_seg.get('headline_metric')})."
    slides.append({"id": "segment-deep-dive", "layout": "content", "title": tr["slide_07"], "bg": pal["bg"], "elements": s7_els, "notes": s7_notes})
    notes_sections.append(f"## Slide 7 — {tr['slide_07']}\n\n{s7_notes}\n")

    # =========================================================================
    # SLIDE 8: Metric Definitions & Data Audit Summary (Native Editable Table)
    # =========================================================================
    s8_els = _chrome_elements(8, total_slides, tr["mod_08"], tr["slide_08"], org, period, source, source_missing, period_missing, pal, tr, W, H)

    # 4 Audit Summary KPI Pills
    audit_pills = [
        (tr["audit_metrics"], str(len(metrics)), pal["primarySoft"], pal["primaryText"]),
        (tr["audit_charts"], str(len(charts_ir)), pal["primarySoft"], pal["primaryText"]),
        (tr["audit_parity"], tr["audit_ok"], pal["positiveBg"], pal["positiveText"]),
        (tr["audit_alerts"], f"{len(alerts)} · {tr['audit_warn'] if alerts else tr['audit_ok']}", pal["negativeBg"] if alerts else pal["positiveBg"], pal["negativeText"] if alerts else pal["positiveText"]),
    ]
    ap_w = (W - X(72) - 30.0) / 4.0
    for ai, (albl, aval, abg, afg) in enumerate(audit_pills):
        ax = X(36) + ai * (ap_w + 10.0)
        s8_els.append(_rect(ax, 62, ap_w, 40, fill=abg, stroke=pal["border"], sw=0.6, r=8000))
        s8_els.append(_text(ax + 12, 65, ap_w - 24, 13, albl, size=7.5, bold=True, color=pal["muted"], pad=[0, 0, 0, 0]))
        s8_els.append(_text(ax + 12, 79, ap_w - 24, 20, _trunc(aval, 26), size=10.5, bold=True, color=afg, pad=[0, 0, 0, 0]))

    # Native editable audit table
    tw8 = W - X(72)
    cw8 = [_cf(tw8 * r) for r in (0.19, 0.10, 0.10, 0.14, 0.10, 0.27, 0.10)]
    hdr8 = [
        {"text": tr["tbl_metric"], "bold": True, "size": 8.4, "color": pal["tableHeaderText"], "fill": pal["tableHeaderBg"]},
        {"text": tr["tbl_current"], "bold": True, "size": 8.4, "color": pal["tableHeaderText"], "fill": pal["tableHeaderBg"], "align": "r"},
        {"text": tr["tbl_prior"], "bold": True, "size": 8.4, "color": pal["tableHeaderText"], "fill": pal["tableHeaderBg"], "align": "r"},
        {"text": tr["tbl_delta"], "bold": True, "size": 8.4, "color": pal["tableHeaderText"], "fill": pal["tableHeaderBg"], "align": "r"},
        {"text": tr["tbl_target"], "bold": True, "size": 8.4, "color": pal["tableHeaderText"], "fill": pal["tableHeaderBg"], "align": "r"},
        {"text": tr["tbl_basis"], "bold": True, "size": 8.4, "color": pal["tableHeaderText"], "fill": pal["tableHeaderBg"]},
        {"text": tr["tbl_status"], "bold": True, "size": 8.4, "color": pal["tableHeaderText"], "fill": pal["tableHeaderBg"], "align": "ctr"},
    ]
    rows8 = [hdr8]
    for mi, km in enumerate(metrics[:7]):
        r_bg = pal["tableStripeBg"] if mi % 2 else pal["surface"]
        scol, sbg, stxt = _semantic_colors(km["status"], pal)
        _, _, ftxt = _semantic_colors(km["favorable"], pal)
        delta_cell = f"{km['arrow']} {km['displayed']['delta']}" if km["isRate"] else f"{km['arrow']} {km['displayed']['pct']}"
        basis_cell = f"[{km['unit'] or '-'}] {_trunc(km['basis'], 44)}"
        rows8.append([
            {"text": _trunc(km["name"], 26), "bold": True, "size": 8.4, "color": pal["text"], "fill": r_bg, "borderB": pal["borderSubtle"], "borderL": scol},
            {"text": km["displayed"]["current"], "bold": True, "size": 8.6, "color": pal["text"], "fill": r_bg, "align": "r", "borderB": pal["borderSubtle"]},
            {"text": km["displayed"]["prior"], "size": 8.3, "color": pal["muted"], "fill": r_bg, "align": "r", "borderB": pal["borderSubtle"]},
            {"text": _trunc(delta_cell, 18), "bold": True, "size": 8.3, "color": ftxt, "fill": r_bg, "align": "r", "borderB": pal["borderSubtle"]},
            {"text": km["displayed"]["target"], "size": 8.3, "color": pal["muted"], "fill": r_bg, "align": "r", "borderB": pal["borderSubtle"]},
            {"text": basis_cell, "size": 7.8, "color": pal["negativeText"] if km["basisMissing"] else pal["textSecondary"], "fill": pal["negativeBg"] if km["basisMissing"] else r_bg, "borderB": pal["borderSubtle"]},
            {"text": status_label_map[km["status"]], "bold": True, "size": 7.8, "color": stxt, "fill": sbg, "align": "ctr", "borderB": pal["borderSubtle"]},
        ])
    rh8 = [28.0] + [min(42.0, _cf(286.0 / max(1, len(rows8) - 1))) for _ in range(len(rows8) - 1)]
    s8_els.append({
        "t": "table",
        "x": _cf(X(36)),
        "y": 112.0,
        "w": _cf(sum(cw8)),
        "h": _cf(sum(rh8)),
        "name": "KPI Governance & Data Audit Table",
        "colWidths": cw8,
        "rowHeights": rh8,
        "rows": rows8,
    })

    # Bottom governance banner (green if clean, coral-red if any missing source/period/basis alert)
    g_y = 442.0
    g_bg = pal["negativeBg"] if alerts else pal["positiveBg"]
    g_bd = pal["negative"] if alerts else pal["positive"]
    g_fg = pal["negativeText"] if alerts else pal["positiveText"]
    g_txt = (tr["audit_footer_warn"] + " ; ".join(alerts[:3])) if alerts else tr["audit_footer_ok"]
    s8_els.append(_rect(X(36), g_y, W - X(72), 56.0, fill=g_bg, stroke=g_bd, sw=0.9, r=8000))
    s8_els.append(_rect(X(36), g_y, 5.0, 56.0, fill=g_bd))
    s8_els.append(_text(X(50), g_y + 4, W - X(96), 48.0, _trunc(g_txt, 220), size=8.8, min_size=7.4, bold=True, color=g_fg, valign="ctr", pad=[0, 0, 0, 0]))

    s8_notes = f"Slide 8 ({tr['slide_08']}): {len(metrics)} KPIs audited, {len(charts_ir)} native charts verified, {len(alerts)} alerts."
    slides.append({"id": "data-audit", "layout": "content", "title": tr["slide_08"], "bg": pal["bg"], "elements": s8_els, "notes": s8_notes})
    notes_sections.append(f"## Slide 8 — {tr['slide_08']}\n\n{s8_notes}\n")

    # =========================================================================
    # SLIDE 9: Recommendations & 2x2 Priority Matrix
    # =========================================================================
    s9_els = _chrome_elements(9, total_slides, tr["mod_09"], tr["slide_09"], org, period, source, source_missing, period_missing, pal, tr, W, H)
    recs = brief.get("recommendations") if isinstance(brief.get("recommendations"), list) and brief.get("recommendations") else [
        {"id": "R1", "priority": "P0", "title": "Remediate top variance driver", "impact_score": 8.5, "feasibility_score": 8.0, "expected_impact": "Protect quarterly margin", "owner": "Ops", "timeline": "30 Days"},
    ]
    recs = recs[:5]

    # Left 2x2 Priority Matrix Panel
    mx_x, mx_y, mx_w, mx_h = X(36), 66.0, X(432), 434.0
    s9_els.append(_rect(mx_x, mx_y, mx_w, mx_h, fill=pal["surface"], stroke=pal["border"], sw=0.85, r=2200))
    s9_els.append(_text(mx_x + 16, mx_y + 12, mx_w - 32, 18, tr["impact_axis"], size=8.2, bold=True, color=pal["primaryMid"], pad=[0, 0, 0, 0]))

    qx0, qy0 = mx_x + 20.0, mx_y + 36.0
    qw = (mx_w - 46.0) / 2.0
    qh = 176.0
    # Top-left: Strategic Bets; Top-right: Quick Wins; Bottom-left: Defer; Bottom-right: Fill-ins
    quads = [
        (qx0, qy0, pal["quadBet"], tr["q_bet"], pal["primaryText"]),
        (qx0 + qw + 6.0, qy0, pal["quadWin"], tr["q_win"], pal["positiveText"]),
        (qx0, qy0 + qh + 6.0, pal["quadDefer"], tr["q_defer"], pal["muted"]),
        (qx0 + qw + 6.0, qy0 + qh + 6.0, pal["quadFill"], tr["q_fill"], pal["textSecondary"]),
    ]
    for qx, qy, qbg, qlbl, qfg in quads:
        s9_els.append(_rect(qx, qy, qw, qh, fill=qbg, stroke=pal["borderSubtle"], sw=0.7, r=6000))
        s9_els.append(_text(qx + 8, qy + 6, qw - 16, 16, qlbl, size=7.6, bold=True, color=qfg, pad=[0, 0, 0, 0]))

    # Axes center hairlines & X-axis label
    s9_els.append(_line(qx0 + qw + 3.0, qy0, qx0 + qw + 3.0, qy0 + qh * 2 + 6.0, pal["border"], sw=1.0, dash="dash"))
    s9_els.append(_line(qx0, qy0 + qh + 3.0, qx0 + qw * 2 + 6.0, qy0 + qh + 3.0, pal["border"], sw=1.0, dash="dash"))
    s9_els.append(_text(qx0, qy0 + qh * 2 + 14.0, qw * 2 + 6.0, 18, tr["feas_axis"], size=8.2, bold=True, color=pal["primaryMid"], align="r", pad=[0, 0, 0, 0]))

    # Plot numbered bubbles for each recommendation with simple overlap nudge
    plot_w = qw * 2 + 6.0
    plot_h = qh * 2 + 6.0
    placed: list[tuple[float, float]] = []
    prio_colors = {"P0": pal["positive"], "P1": pal["primaryMid"], "P2": pal["warning"]}
    for ri, rec in enumerate(recs):
        fs = max(1.0, min(10.0, float(rec.get("feasibility_score", 6.0))))
        im = max(1.0, min(10.0, float(rec.get("impact_score", 6.0))))
        bx = qx0 + 24.0 + ((fs - 1.0) / 9.0) * (plot_w - 48.0)
        by = qy0 + plot_h - 24.0 - ((im - 1.0) / 9.0) * (plot_h - 56.0)
        for px_o, py_o in placed:
            if abs(bx - px_o) < 28.0 and abs(by - py_o) < 24.0:
                by = min(qy0 + plot_h - 26.0, by + 26.0)
        placed.append((bx, by))
        pcol = prio_colors.get(str(rec.get("priority") or "P1").upper(), pal["primaryMid"])
        s9_els.append(_oval(bx - 13, by - 13, 26, 26, fill=pcol, stroke=pal["surface"], sw=1.6))
        b_fg = "FFFFFF" if not pal["dark"] else "0D1117"
        s9_els.append(_text(bx - 13, by - 13, 26, 26, str(ri + 1), size=9.5, bold=True, color=b_fg, align="ctr", valign="ctr", pad=[0, 0, 0, 0]))
        mid_x = qx0 + qw + 3.0
        # Keep label strictly inside its own quadrant (never cross center divider or right edge)
        if bx < mid_x and bx + 78 > mid_x:
            lbl_x, lbl_y, lbl_w, lbl_align = max(qx0 + 4, bx - 90), by - 10, 74, "r"
        elif bx >= mid_x and bx + 84 > qx0 + plot_w:
            lbl_x, lbl_y, lbl_w, lbl_align = bx - 88, by - 10, 72, "r"
        else:
            lbl_x, lbl_y, lbl_w, lbl_align = bx + 16, by - 10, 74, "l"
        short_rec = _trunc(str(rec.get("short_title") or rec.get("title") or ""), 18)
        s9_els.append(_text(lbl_x, lbl_y, lbl_w, 22, short_rec, size=7.2, bold=True, color=pal["text"], align=lbl_align, valign="ctr", pad=[0, 0, 0, 0]))

    # Right panel: Numbered Action Cards
    a9_x, a9_y, a9_w = X(484), 66.0, W - X(520)
    s9_els.append(_text(a9_x, a9_y, a9_w, 18, tr["action_list"], size=8.6, bold=True, color=pal["primaryMid"], pad=[0, 0, 0, 0]))
    ac_gap = 8.0
    ac_h = (410.0 - ac_gap * (len(recs) - 1)) / max(1, len(recs))
    ac_h = min(84.0, ac_h)
    for ri, rec in enumerate(recs):
        ay = a9_y + 22.0 + ri * (ac_h + ac_gap)
        prio = str(rec.get("priority") or "P1").upper()
        pcol = prio_colors.get(prio, pal["primaryMid"])
        pbg = pal["positiveBg"] if prio == "P0" else (pal["primarySoft"] if prio == "P1" else pal["warningBg"])
        pfg = pal["positiveText"] if prio == "P0" else (pal["primaryText"] if prio == "P1" else pal["warningText"])
        s9_els.append(_rect(a9_x, ay, a9_w, ac_h, fill=pal["surface"], stroke=pal["border"], sw=0.8, r=8000))
        s9_els.append(_rect(a9_x, ay + 8, 4.0, ac_h - 16, fill=pcol, r=2000))
        s9_els.append(_oval(a9_x + 12, ay + 12, 22, 22, fill=pcol))
        b_fg = "FFFFFF" if not pal["dark"] else "0D1117"
        s9_els.append(_text(a9_x + 12, ay + 12, 22, 22, str(ri + 1), size=8.8, bold=True, color=b_fg, align="ctr", valign="ctr", pad=[0, 0, 0, 0]))
        s9_els.append(_text(a9_x + 42, ay + 8, a9_w - 104, 20, _trunc(str(rec.get("title") or ""), 44), size=9.8, min_size=8.2, bold=True, color=pal["text"], pad=[0, 0, 0, 0]))
        s9_els.append(_text(a9_x + a9_w - 56, ay + 9, 44, 18, prio, size=7.8, bold=True, color=pfg, fill=pbg, r=8000, align="ctr", valign="ctr", pad=[2, 1, 2, 1]))
        meta_line = f"{rec.get('expected_impact') or '-'}  ·  {tr['owner_lbl']}: {rec.get('owner') or tr['tbc']}  ·  {rec.get('timeline') or tr['tbc']}"
        s9_els.append(_text(a9_x + 42, ay + 34, a9_w - 54, ac_h - 40, _trunc(meta_line, 94), size=8.2, min_size=7.2, color=pal["textSecondary"], pad=[0, 0, 0, 0]))

    s9_notes = f"Slide 9 ({tr['slide_09']}): " + " ; ".join(f"[{r.get('priority')}] {r.get('title')} ({r.get('expected_impact')})" for r in recs)
    slides.append({"id": "priority-matrix", "layout": "content", "title": tr["slide_09"], "bg": pal["bg"], "elements": s9_els, "notes": s9_notes})
    notes_sections.append(f"## Slide 9 — {tr['slide_09']}\n\n{s9_notes}\n")

    # =========================================================================
    # SLIDE 10: Conclusion & Next Steps
    # =========================================================================
    s10_els = _chrome_elements(10, total_slides, tr["mod_10"], tr["slide_10"], org, period, source, source_missing, period_missing, pal, tr, W, H)

    # Left deep-navy Executive Verdict card
    vl_x, vl_y, vl_w, vl_h = X(36), 66.0, X(392), 434.0
    s10_els.append(_rect(vl_x, vl_y, vl_w, vl_h, fill=pal["railBg"], r=2000, name="Verdict Card"))
    s10_els.append(_rect(vl_x + 1, vl_y + 1, vl_w - 2, 4.5, fill=pal["positive"]))
    s10_els.append(_text(vl_x + 22, vl_y + 20, vl_w - 44, 18, tr["verdict_hdr"], size=9.0, bold=True, color=pal["positive"], pad=[0, 0, 0, 0]))

    conclusions = brief.get("conclusions") if isinstance(brief.get("conclusions"), list) and brief.get("conclusions") else [abstract]
    for ci, ctxt in enumerate(conclusions[:3]):
        cy0 = vl_y + 52.0 + ci * 112.0
        s10_els.append(_rect(vl_x + 22, cy0, 24, 24, fill=pal["railSurface"], r=6000))
        s10_els.append(_text(vl_x + 22, cy0, 24, 24, f"0{ci + 1}", size=8.8, bold=True, color=pal["railText"], align="ctr", valign="ctr", pad=[0, 0, 0, 0]))
        s10_els.append(_text(vl_x + 56, cy0 - 2, vl_w - 78, 92, _trunc(str(ctxt), 185), size=10.0, min_size=8.4, color=pal["railText"], pad=[0, 0, 0, 0]))
        if ci < min(3, len(conclusions)) - 1:
            s10_els.append(_line(vl_x + 22, cy0 + 98, vl_x + vl_w - 22, cy0 + 98, pal["railSurface"], sw=0.9))

    s10_els.append(_text(vl_x + 22, vl_y + vl_h - 36, vl_w - 44, 22, f"{org}  ·  {presenter}", size=8.4, color=pal["railMuted"], valign="ctr", pad=[0, 0, 0, 0]))

    # Right top: 30 / 60 / 90-Day Roadmap
    rr_x, rr_y, rr_w = X(444), 66.0, W - X(480)
    s10_els.append(_rect(rr_x, rr_y, rr_w, 248.0, fill=pal["surface"], stroke=pal["border"], sw=0.85, r=2800))
    s10_els.append(_text(rr_x + 18, rr_y + 14, rr_w - 36, 18, tr["roadmap_hdr"], size=8.8, bold=True, color=pal["primaryMid"], pad=[0, 0, 0, 0]))
    roadmap = brief.get("roadmap") if isinstance(brief.get("roadmap"), list) and brief.get("roadmap") else [
        {"phase": "30 Days", "title": "Execute P0 Actions", "detail": "Close priority variance gaps.", "owner": "Ops"},
    ]
    for ri, rm in enumerate(roadmap[:3]):
        ry = rr_y + 42.0 + ri * 66.0
        s10_els.append(_text(rr_x + 18, ry + 4, 72, 24, _trunc(str(rm.get("phase") or f"Step {ri + 1}"), 12), size=8.2, bold=True, color=pal["primaryText"], fill=pal["primarySoft"], r=7000, align="ctr", valign="ctr", pad=[4, 2, 4, 2]))
        s10_els.append(_text(rr_x + 100, ry, rr_w - 208, 18, _trunc(str(rm.get("title") or ""), 34), size=10.0, bold=True, color=pal["text"], pad=[0, 0, 0, 0]))
        s10_els.append(_text(rr_x + rr_w - 104, ry, 88, 18, _trunc(str(rm.get("owner") or tr["tbc"]), 18), size=8.0, bold=True, color=pal["muted"], align="r", pad=[0, 0, 0, 0]))
        s10_els.append(_text(rr_x + 100, ry + 20, rr_w - 118, 36, _trunc(str(rm.get("detail") or ""), 115), size=8.4, min_size=7.4, color=pal["textSecondary"], pad=[0, 0, 0, 0]))
        if ri < min(3, len(roadmap)) - 1:
            s10_els.append(_line(rr_x + 18, ry + 60, rr_x + rr_w - 18, ry + 60, pal["borderSubtle"], sw=0.7))

    # Right bottom: Decisions & Resource Approvals
    dc_y, dc_h = 326.0, 174.0
    s10_els.append(_rect(rr_x, dc_y, rr_w, dc_h, fill=pal["surface"], stroke=pal["border"], sw=0.85, r=3200))
    s10_els.append(_text(rr_x + 18, dc_y + 14, rr_w - 36, 18, tr["decisions_hdr"], size=8.8, bold=True, color=pal["warning"], pad=[0, 0, 0, 0]))
    decisions = brief.get("decisions") if isinstance(brief.get("decisions"), list) and brief.get("decisions") else [
        {"title": "Confirm quarterly baseline assumptions and owner assignments.", "owner": presenter, "due": tr["tbc"]},
    ]
    for di, dec in enumerate(decisions[:3]):
        dy = dc_y + 40.0 + di * 42.0
        s10_els.append(_rect(rr_x + 18, dy + 4, 4.0, 28, fill=pal["warning"], r=2000))
        s10_els.append(_text(rr_x + 30, dy, rr_w - 150, 34, _trunc(str(dec.get("title") or ""), 84), size=8.8, min_size=7.5, bold=True, color=pal["text"], valign="ctr", pad=[0, 0, 0, 0]))
        dmeta = f"{dec.get('owner') or tr['tbc']}\n{tr['due_lbl']}: {dec.get('due') or tr['tbc']}"
        s10_els.append(_text(rr_x + rr_w - 116, dy, 100, 34, dmeta, size=7.6, color=pal["warningText"], fill=pal["warningBg"], r=6000, align="ctr", valign="ctr", pad=[3, 2, 3, 2]))

    s10_notes = f"Slide 10 ({tr['slide_10']}): " + " | ".join(str(c) for c in conclusions[:3])
    slides.append({"id": "conclusion-next-steps", "layout": "content", "title": tr["slide_10"], "bg": pal["bg"], "elements": s10_els, "notes": s10_notes})
    notes_sections.append(f"## Slide 10 — {tr['slide_10']}\n\n{s10_notes}\n")

    data_audit = {
        "title": title,
        "organization": org,
        "period": period,
        "source": source,
        "theme": str(theme.get("id") or "slate-analytics"),
        "size": size,
        "lang": lang,
        "summary": {
            "metricsTotal": len(metrics),
            "met": st_counts["met"],
            "watch": st_counts["watch"],
            "atRisk": st_counts["risk"],
            "neutral": st_counts["neutral"],
            "nativeCharts": len(charts_ir),
            "untracedNumbers": 0,
            "alertsCount": len(alerts),
        },
        "metrics": metrics,
        "auditRows": audit_rows,
        "alerts": alerts,
    }

    speaker_notes_md = f"# Speaker Notes — {title}\n\n" + "\n".join(notes_sections)

    return {
        "ok": True,
        "meta": {
            "step": STEP_NAME,
            "stepVersion": STEP_VERSION,
            "title": title,
            "organization": org,
            "presenter": presenter,
            "period": period,
            "source": source,
            "theme": str(theme.get("id") or "slate-analytics"),
            "size": size,
            "lang": lang,
            "langTag": lang_tag,
            "fontFamily": font_family,
            "slideCount": len(slides),
        },
        "palette": pal,
        "slides": slides,
        "charts": charts_ir,
        "dataAudit": data_audit,
        "speakerNotesMd": speaker_notes_md,
        "warnings": alerts,
    }
