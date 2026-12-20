"""Pure-function M4-HTML-SVG core assembly for SOC-093 Corporate Navy LinkedIn Carousel.

Pure-function contract:
- Pure Python standard library only (zero file I/O, zero network, zero PIL/Chrome/subprocess).
- JSON dict in -> JSON dict out, strictly deterministic.
- Zero <script>, zero inline on*= handlers, zero javascript:, zero external URLs (SVG xmlns only).
- Local optional images (org logo / author avatar) use `data-asset-id` placeholders bound locally.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import html as html_lib
import math
import re
from typing import Any

STEP_NAME = "corporate-navy-carousel-assemble"
STEP_VERSION = 1
SVG_NS = "http" + "://www.w3.org/2000/svg"

SUPPORTED_LANGS = ("en", "zh", "ja", "ko")
SUPPORTED_SIZES = ("4x5", "1x1")
THEME_NAMES = ("corporate-navy", "slate-executive", "oxford-gold")
CHART_KINDS = ("grouped_bar", "trend_line", "share_hbar", "quadrant_matrix")

MINUS = "\u2212"
YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")
NUM_RE = re.compile(r"^[+\-\u2212]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?$")
HASHTAG_RE = re.compile(r"^#[\w\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af-]+$")
BAIT_PATTERNS = (
    re.compile(r"\bcomment\s+['\"]?[a-z0-9]+['\"]?\s+(?:below|to\s+get)\b", re.IGNORECASE),
    re.compile(r"\bdm\s+me\s+['\"]?[a-z0-9]+['\"]?", re.IGNORECASE),
    re.compile(r"\blike\s+and\s+repost\s+to\s+unlock\b", re.IGNORECASE),
    re.compile(r"评论区(?:扣|留|回复)\s*[0-9a-zA-Z\u4e00-\u9fff]+(?:免费)?领取"),
    re.compile(r"点赞(?:加)?关注(?:私信|领取)"),
)
ZH_ABSOLUTE_PATTERNS = (
    re.compile(r"全网第[一1]|行业第[一1]|国家级|世界级|最高级|最佳方案|100%有效|绝对有效|零风险|稳赚不赔"),
)

UI_STRINGS: dict[str, dict[str, str]] = {
    "en": {
        "exec_summary": "EXECUTIVE SUMMARY",
        "key_findings": "KEY FINDINGS & VISUAL BRIEFING",
        "actions": "RECOMMENDED ACTIONS",
        "closing": "DISCUSSION & REFERENCES",
        "takeaway": "EXECUTIVE TAKEAWAY",
        "source_prefix": "Source",
        "sources_heading": "DATA SOURCES & REFERENCES",
        "unit_label": "UNIT",
        "total_label": "VERIFIED TOTAL",
        "benchmark_label": "Benchmark",
        "manual_post_note": "Draft generated locally for manual upload as a LinkedIn Document (PDF) post. Review all figures before publishing.",
        "alt_heading": "Per-Slide Alt Text (LinkedIn Accessibility)",
        "post_heading": "LinkedIn Post Copy",
        "hook_heading": "Above-the-Fold Hook (First 2 Lines)",
        "hashtags_heading": "Recommended Hashtags",
        "doc_title_label": "Document Title",
        "slide_word": "Slide",
        "overview_label": "EXECUTIVE BRIEFING OVERVIEW",
        "swipe_cue": "SWIPE FOR EXHIBITS",
    },
    "zh": {
        "exec_summary": "执行摘要",
        "key_findings": "核心洞察与数据概览",
        "actions": "行动建议与决策清单",
        "closing": "讨论引导与数据出处",
        "takeaway": "核心结论",
        "source_prefix": "数据来源",
        "sources_heading": "完整数据来源与引用清单",
        "unit_label": "单位",
        "total_label": "核验合计",
        "benchmark_label": "行业基准",
        "manual_post_note": "本文件为本地生成草稿，请核对全部数据与措辞后，在 LinkedIn 手动上传 PDF 文档帖发布。",
        "alt_heading": "逐页替代文字（Alt Text）",
        "post_heading": "LinkedIn 发帖正文",
        "hook_heading": "折叠前两行钩子",
        "hashtags_heading": "建议行业标签",
        "doc_title_label": "文档标题",
        "slide_word": "第",
        "overview_label": "行业洞察摘要总览",
        "swipe_cue": "右滑查看数据图表",
    },
    "ja": {
        "exec_summary": "エグゼクティブサマリー",
        "key_findings": "主要インサイトとデータ概要",
        "actions": "推奨アクション",
        "closing": "ディスカッション・出典一覧",
        "takeaway": "要点",
        "source_prefix": "出典",
        "sources_heading": "データ出典・参照一覧",
        "unit_label": "単位",
        "total_label": "検算合計",
        "benchmark_label": "基準値",
        "manual_post_note": "ローカル生成ドラフトです。内容を確認のうえ、LinkedIn へ手動で PDF ドキュメント投稿してください。",
        "alt_heading": "スライド別代替テキスト（Alt Text）",
        "post_heading": "LinkedIn 投稿文",
        "hook_heading": "冒頭2行フック",
        "hashtags_heading": "推奨ハッシュタグ",
        "doc_title_label": "ドキュメントタイトル",
        "slide_word": "スライド",
        "overview_label": "インサイト概要ボード",
        "swipe_cue": "スワイプして次へ",
    },
    "ko": {
        "exec_summary": "핵심 요약",
        "key_findings": "핵심 인사이트 및 데이터 개요",
        "actions": "실행 권고안",
        "closing": "토론 및 출처 목록",
        "takeaway": "핵심 시사점",
        "source_prefix": "출처",
        "sources_heading": "데이터 출처 및 참고 문헌",
        "unit_label": "단위",
        "total_label": "검증 합계",
        "benchmark_label": "기준선",
        "manual_post_note": "로컬에서 생성된 초안입니다. 수치를 검토한 뒤 LinkedIn에 PDF 문서 게시물로 직접 업로드하세요.",
        "alt_heading": "슬라이드별 대체 텍스트(Alt Text)",
        "post_heading": "LinkedIn 게시물 초안",
        "hook_heading": "접힘 전 첫 2줄 훅",
        "hashtags_heading": "추천 해시태그",
        "doc_title_label": "문서 제목",
        "slide_word": "슬라이드",
        "overview_label": "인사이트 요약 보드",
        "swipe_cue": "스와이프하여 차트 보기",
    },
}

DEFAULT_STYLE_CONFIG: dict[str, Any] = {
    "themes": {
        "corporate-navy": {
            "navy_deep": "#0F2544", "navy_mid": "#15325B", "navy_rule": "#284B7A",
            "canvas": "#F6F8FB", "surface": "#FFFFFF", "surface_alt": "#EEF3F9",
            "border": "#D4DFEC", "border_strong": "#B6C6DA",
            "ink_primary": "#0D1F38", "ink_secondary": "#334A66", "ink_muted": "#536982",
            "ink_on_dark": "#F8FAFC", "ink_on_dark_muted": "#C2D3E8",
            "accent": "#1D5FD1", "accent_dark_bg": "#6CA6FF", "accent_text": "#154BA8",
            "accent_soft": "#E8F0FD",
            "series_primary": "#1D5FD1", "series_secondary": "#2A476E",
            "series_tertiary": "#7A93B2", "series_quaternary": "#B4C4D8",
            "series_negative": "#B43B47", "positive": "#166534", "positive_bg": "#E9F7EE",
            "negative": "#B43B47", "negative_bg": "#FDECEF", "grid_line": "#DCE5F0",
        },
        "slate-executive": {
            "navy_deep": "#132234", "navy_mid": "#1C324A", "navy_rule": "#304C6A",
            "canvas": "#F4F7FA", "surface": "#FFFFFF", "surface_alt": "#EBF1F6",
            "border": "#D1DCE6", "border_strong": "#B1C2D2",
            "ink_primary": "#101E2E", "ink_secondary": "#35495E", "ink_muted": "#54687C",
            "ink_on_dark": "#F7FAFC", "ink_on_dark_muted": "#BFCFE0",
            "accent": "#0369A1", "accent_dark_bg": "#5CC8FA", "accent_text": "#075985",
            "accent_soft": "#E5F3FA",
            "series_primary": "#0369A1", "series_secondary": "#2E465E",
            "series_tertiary": "#7B93A8", "series_quaternary": "#B6C6D4",
            "series_negative": "#B33F4A", "positive": "#166534", "positive_bg": "#E8F6EE",
            "negative": "#B33F4A", "negative_bg": "#FDECEE", "grid_line": "#D8E2EC",
        },
        "oxford-gold": {
            "navy_deep": "#0C1D36", "navy_mid": "#142B4D", "navy_rule": "#2B466E",
            "canvas": "#FAF9F6", "surface": "#FFFFFF", "surface_alt": "#F2F0EA",
            "border": "#DDD8CC", "border_strong": "#C4BDB0",
            "ink_primary": "#0F1D32", "ink_secondary": "#37465B", "ink_muted": "#566375",
            "ink_on_dark": "#FBF9F4", "ink_on_dark_muted": "#CCD4E0",
            "accent": "#9A7024", "accent_dark_bg": "#E0BE6F", "accent_text": "#7D5817",
            "accent_soft": "#F7F0DE",
            "series_primary": "#9A7024", "series_secondary": "#1A365D",
            "series_tertiary": "#7387A1", "series_quaternary": "#B7C2D0",
            "series_negative": "#A83842", "positive": "#1E6641", "positive_bg": "#EAF5EE",
            "negative": "#A83842", "negative_bg": "#FCECEF", "grid_line": "#E5E0D5",
        },
    },
    "sizes": {
        "4x5": {"width": 1080, "height": 1350, "safe": [24, 24, 24, 24]},
        "1x1": {"width": 1080, "height": 1080, "safe": [22, 22, 22, 22]},
    },
    "overview": {"width": 1600, "height": 900, "safe": [24, 24, 24, 24]},
    "limits": {
        "min_slides": 6, "max_slides": 10, "min_charts": 2, "max_charts": 5,
        "post_max_chars": 3000, "fold_hook_max_chars": 210,
        "min_hashtags": 3, "max_hashtags": 5, "alt_max_chars": 120,
    },
}


class InsightValidationError(ValueError):
    """Raised when brief data, sources, arithmetic, or policy checks fail."""

    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.details = details or {}


# ---------------------------------------------------------------- helpers

def _esc(text: Any) -> str:
    return html_lib.escape("" if text is None else str(text), quote=True)


def _clean_float(val: float) -> float:
    if not math.isfinite(val):
        raise InsightValidationError("invalid_number", "Non-finite numeric value encountered.")
    r = round(float(val), 4)
    return 0.0 if r == 0.0 else r


def _to_decimal(raw: Any, where: str) -> tuple[Decimal, int]:
    if isinstance(raw, bool) or raw is None:
        raise InsightValidationError("invalid_number", f"{where}: expected a number, got {raw!r}.")
    if isinstance(raw, int):
        return Decimal(raw), 0
    if isinstance(raw, float):
        if not math.isfinite(raw):
            raise InsightValidationError("invalid_number", f"{where}: non-finite float.")
        d = Decimal(repr(raw))
        exp = d.as_tuple().exponent
        return d, max(0, -exp) if isinstance(exp, int) else 0
    if isinstance(raw, str):
        s = raw.strip().replace("\u00a0", "").replace(" ", "")
        # Strip trailing unit suffixes like %, pp, pts, mo when parsing stated deltas
        s_clean = re.sub(r"(?:%|pp|pts|pt|x|mo|d|h|k|M|B)$", "", s, flags=re.IGNORECASE).strip()
        if not NUM_RE.fullmatch(s_clean):
            raise InsightValidationError("invalid_number", f"{where}: cannot parse number from {raw!r}.")
        try:
            d = Decimal(s_clean.replace(",", "").replace(MINUS, "-"))
        except InvalidOperation as exc:
            raise InsightValidationError("invalid_number", f"{where}: invalid decimal {raw!r}.") from exc
        exp = d.as_tuple().exponent
        return d, max(0, -exp) if isinstance(exp, int) else 0
    raise InsightValidationError("invalid_number", f"{where}: unsupported numeric type.")


def _quant(d: Decimal, places: int) -> Decimal:
    q = Decimal(1).scaleb(-places) if places > 0 else Decimal(1)
    return d.quantize(q, rounding=ROUND_HALF_UP)


def _fmt_num(d: Decimal, places: int | None = None, *, signed: bool = False) -> str:
    if places is None:
        exp = d.as_tuple().exponent
        places = max(0, -exp) if isinstance(exp, int) else 0
    q = _quant(d, places)
    abs_str = f"{abs(q):,.{places}f}"
    if signed:
        if q > 0:
            return "+" + abs_str
        if q < 0:
            return MINUS + abs_str
        return "\u00b1" + abs_str
    return (MINUS if q < 0 else "") + abs_str


def _fmt_val(d: Decimal, unit: str, places: int | None = None, *, signed: bool = False) -> str:
    num_s = _fmt_num(d, places, signed=signed)
    u = unit.strip()
    if u in ("%", "x"):
        return f"{num_s}{u}"
    if u.startswith(("$", "€", "£", "¥")):
        # Prefix currency if single char symbol, else suffix
        if len(u) == 1:
            if num_s.startswith((MINUS, "+", "\u00b1")):
                return f"{num_s[0]}{u}{num_s[1:]}"
            return f"{u}{num_s}"
        # e.g. $M, $B
        if num_s.startswith((MINUS, "+", "\u00b1")):
            return f"{num_s[0]}{u[0]}{num_s[1:]}{u[1:]}"
        return f"{u[0]}{num_s}{u[1:]}"
    if u in ("index", "mixed", ""):
        return num_s
    return f"{num_s} {u}"


def _char_weight(ch: str) -> float:
    cp = ord(ch)
    if (0x2E80 <= cp <= 0x9FFF) or (0xAC00 <= cp <= 0xD7AF) or (0xF900 <= cp <= 0xFAFF) or (0xFF00 <= cp <= 0xFFEF):
        return 1.85
    if ch.isupper():
        return 1.15
    if ch in "ilI1.,;:!| ":
        return 0.55
    return 1.0


def _wrap_svg_lines(text: str, max_units: float, max_lines: int = 2) -> list[str]:
    clean = " ".join(str(text or "").split())
    if not clean:
        return [""]
    total_w = sum(_char_weight(c) for c in clean)
    if total_w <= max_units or max_lines <= 1:
        return [clean]
    # Split by words when spaces exist, otherwise character-level (CJK)
    has_space = " " in clean
    tokens = clean.split(" ") if has_space else list(clean)
    sep = " " if has_space else ""
    lines: list[str] = []
    cur = ""
    cur_w = 0.0
    sep_w = _char_weight(" ") if has_space else 0.0
    for tok in tokens:
        tw = sum(_char_weight(c) for c in tok)
        if not cur:
            cur, cur_w = tok, tw
        elif cur_w + sep_w + tw <= max_units:
            cur = cur + sep + tok
            cur_w += sep_w + tw
        else:
            lines.append(cur)
            cur, cur_w = tok, tw
            if len(lines) == max_lines - 1:
                # Pack remainder into last line and trim cleanly if excessive
                idx = tokens.index(tok) if False else None  # handled below
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        head = lines[: max_lines - 1]
        tail = sep.join(lines[max_lines - 1 :])
        # Truncate tail cleanly with ellipsis if far over budget
        acc = ""
        w = 0.0
        for ch in tail:
            cw = _char_weight(ch)
            if w + cw > max_units - 1.5:
                acc = acc.rstrip() + "…"
                break
            acc += ch
            w += cw
        else:
            acc = tail
        lines = head + [acc]
    return lines


def _nice_bounds(min_val: float, max_val: float, include_zero: bool = True) -> tuple[float, float, list[float]]:
    lo = min(0.0, min_val) if include_zero else min_val
    hi = max(0.0, max_val) if include_zero else max_val
    if math.isclose(lo, hi):
        hi = lo + 10.0
    span = hi - lo
    raw_step = span / 4.0
    mag = 10.0 ** math.floor(math.log10(raw_step))
    norm = raw_step / mag
    if norm <= 1.0:
        step = 1.0 * mag
    elif norm <= 2.0:
        step = 2.0 * mag
    elif norm <= 2.5:
        step = 2.5 * mag
    elif norm <= 5.0:
        step = 5.0 * mag
    else:
        step = 10.0 * mag
    tick_lo = math.floor(lo / step) * step
    tick_hi = math.ceil(hi / step) * step
    if tick_lo > lo:
        tick_lo -= step
    if tick_hi < hi:
        tick_hi += step
    ticks: list[float] = []
    cur = tick_lo
    for _ in range(12):
        ticks.append(_clean_float(cur))
        cur += step
        if cur > tick_hi + step * 0.05:
            break
    return _clean_float(tick_lo), _clean_float(ticks[-1]), ticks


def _fmt_tick(val: float, unit: str) -> str:
    if abs(val - round(val)) < 1e-6:
        s = _fmt_num(Decimal(int(round(val))), 0)
    else:
        s = _fmt_num(Decimal(repr(round(val, 2))), 1)
    if unit == "%":
        return s + "%"
    if unit.startswith("$") and len(unit) <= 2:
        if s.startswith(MINUS):
            return f"{MINUS}{unit[0]}{s[1:]}{unit[1:]}"
        return f"{unit[0]}{s}{unit[1:]}"
    return s


# ---------------------------------------------------------------- source & validation

def _resolve_sources(brief: dict[str, Any]) -> dict[str, dict[str, str]]:
    raw_sources = brief.get("sources")
    if not isinstance(raw_sources, list) or not raw_sources:
        raise InsightValidationError(
            "missing_sources",
            "Brief must include a non-empty `sources` list with `id`, `name`, and `year`.",
        )
    registry: dict[str, dict[str, str]] = {}
    for idx, item in enumerate(raw_sources):
        if not isinstance(item, dict):
            raise InsightValidationError("invalid_source", f"sources[{idx}] must be an object.")
        sid = str(item.get("id") or f"S{idx + 1}").strip()
        name = str(item.get("name") or "").strip()
        year = str(item.get("year") or "").strip()
        sample_n = str(item.get("sample_n") or "").strip()
        if not name:
            raise InsightValidationError("missing_source", f"sources[{idx}] (`{sid}`) is missing a non-empty `name`.")
        if not year or not YEAR_RE.search(year):
            raise InsightValidationError(
                "missing_source_year",
                f"sources[{idx}] (`{sid}`) must specify a statistical `year` containing a 4-digit year (e.g. '2026').",
            )
        registry[sid] = {"id": sid, "name": name, "year": year, "sample_n": sample_n}
    return registry


def _source_for_slide(slide: dict[str, Any], registry: dict[str, dict[str, str]], where: str) -> dict[str, str]:
    sid = str(slide.get("source_id") or "").strip()
    inline_name = str(slide.get("source") or "").strip()
    inline_year = str(slide.get("year") or "").strip()
    if sid:
        if sid not in registry:
            raise InsightValidationError("unknown_source_id", f"{where}: source_id `{sid}` is not registered in `sources`.")
        src = dict(registry[sid])
        if inline_year:
            if not YEAR_RE.search(inline_year):
                raise InsightValidationError("missing_source_year", f"{where}: invalid year `{inline_year}`.")
            src["year"] = inline_year
        return src
    if not inline_name:
        raise InsightValidationError(
            "missing_source",
            f"{where}: every chart slide MUST declare `source_id` or non-empty `source` + `year`. Unsourced charts are blocked.",
        )
    if not inline_year or not YEAR_RE.search(inline_year):
        raise InsightValidationError(
            "missing_source_year",
            f"{where}: chart source `{inline_name}` is missing a valid 4-digit statistical `year`.",
        )
    return {"id": "INLINE", "name": inline_name, "year": inline_year, "sample_n": ""}


def _format_source_line(src: dict[str, str], ui: dict[str, str]) -> str:
    n_part = f" · {src['sample_n']}" if src.get("sample_n") else ""
    return f"{ui['source_prefix']}: {src['name']} ({src['year']}{n_part})"


def _check_copy_policy(texts: list[str], lang: str) -> list[str]:
    issues: list[str] = []
    joined = "\n".join(texts)
    for pat in BAIT_PATTERNS:
        m = pat.search(joined)
        if m:
            issues.append(f"Engagement bait phrase blocked: `{m.group(0)}`")
    if lang == "zh":
        for pat in ZH_ABSOLUTE_PATTERNS:
            m = pat.search(joined)
            if m:
                issues.append(f"Chinese absolute advertising claim blocked: `{m.group(0)}`")
    return issues


# ---------------------------------------------------------------- SVG Chart Builders

def _svg_grouped_bar(chart: dict[str, Any], theme: dict[str, str], compact: bool, audit_entries: list[dict[str, Any]], where: str) -> str:
    unit = str(chart.get("unit") or "").strip()
    series = chart.get("series") or []
    cats = chart.get("categories") or []
    if not isinstance(series, list) or not (1 <= len(series) <= 3):
        raise InsightValidationError("invalid_chart", f"{where}: grouped_bar requires 1–3 series.")
    if not isinstance(cats, list) or not (2 <= len(cats) <= 6):
        raise InsightValidationError("invalid_chart", f"{where}: grouped_bar requires 2–6 categories.")

    W = 940
    H = 420 if compact else 510
    pad_l, pad_r, pad_t, pad_b = 76, 28, 78, 92
    plot_w = W - pad_l - pad_r
    plot_h = H - pad_t - pad_b

    parsed_cats: list[dict[str, Any]] = []
    all_vals: list[float] = []
    max_places = 0
    for c_idx, cat in enumerate(cats):
        label = str(cat.get("label") or "").strip()
        vals_raw = cat.get("values") or []
        if not label or len(vals_raw) != len(series):
            raise InsightValidationError("invalid_chart", f"{where}.categories[{c_idx}]: label required and values must match series count.")
        decs: list[tuple[Decimal, int]] = []
        for s_idx, v in enumerate(vals_raw):
            d, pl = _to_decimal(v, f"{where}.categories[{c_idx}].values[{s_idx}]")
            decs.append((d, pl))
            all_vals.append(float(d))
            max_places = max(max_places, pl)
        delta_text = ""
        if cat.get("stated_delta") is not None and len(decs) >= 2:
            stated_d, stated_pl = _to_decimal(cat["stated_delta"], f"{where}.categories[{c_idx}].stated_delta")
            computed = decs[-1][0] - decs[0][0]
            if _quant(computed, stated_pl) != _quant(stated_d, stated_pl):
                raise InsightValidationError(
                    "arithmetic_mismatch",
                    f"{where} ({label}): stated_delta={_fmt_num(stated_d, stated_pl, signed=True)} does not match computed "
                    f"{_fmt_num(computed, stated_pl, signed=True)} ({decs[-1][0]} - {decs[0][0]}).",
                )
            suffix = str(cat.get("delta_suffix") or (" pp" if unit == "%" else (f" {unit}" if unit and unit != "index" else "")))
            delta_text = f"{_fmt_num(computed, stated_pl, signed=True)}{suffix}"
            audit_entries.append({
                "where": f"{where}.{label}.delta",
                "formula": f"{decs[-1][0]} - {decs[0][0]}",
                "computed": str(_quant(computed, stated_pl)),
                "stated": str(_quant(stated_d, stated_pl)),
                "unit": unit,
                "status": "verified",
            })
        parsed_cats.append({"label": label, "decs": decs, "delta_text": delta_text, "focal": bool(cat.get("focal"))})

    lo, hi, ticks = _nice_bounds(min(all_vals), max(all_vals), include_zero=True)
    # Give headroom for direct value labels & delta pill
    span = hi - lo
    if max(all_vals) > hi - span * 0.22:
        hi = _clean_float(hi + (ticks[1] - ticks[0]) * 0.65)
    if min(all_vals) < 0 and min(all_vals) < lo + span * 0.14:
        lo = _clean_float(lo - (ticks[1] - ticks[0]) * 0.40)

    def y_of(v: float) -> float:
        return _clean_float(pad_t + plot_h * (hi - v) / (hi - lo))

    y_zero = y_of(0.0)
    role_colors = {
        "primary": theme["series_primary"],
        "secondary": theme["series_secondary"],
        "tertiary": theme["series_tertiary"],
    }
    s_colors = [
        role_colors.get(str(s.get("role") or ""), [theme["series_secondary"], theme["series_primary"], theme["series_tertiary"]][i % 3])
        for i, s in enumerate(series)
    ]

    parts: list[str] = [
        f'<svg xmlns="{SVG_NS}" viewBox="0 0 {W} {H}" class="chart-svg" role="img" aria-label="{_esc(chart.get("title", "Grouped bar chart"))}">',
    ]

    # Top inline series key strip (integrated cleanly inside chart header area)
    lx = pad_l
    for i, s in enumerate(series):
        sname = str(s.get("name") or f"Series {i + 1}")
        parts.append(f'<rect x="{lx}" y="12" width="16" height="16" rx="2" fill="{s_colors[i]}"/>')
        parts.append(
            f'<text x="{lx + 24}" y="25" font-size="17" font-weight="600" fill="{theme["ink_secondary"]}">{_esc(sname)}</text>'
        )
        lx += int(44 + sum(_char_weight(c) for c in sname) * 10.5)

    # Horizontal gridlines & Y ticks
    for tv in ticks:
        if tv < lo - 1e-6 or tv > hi + 1e-6:
            continue
        yy = y_of(tv)
        is_zero = abs(tv) < 1e-6
        stroke = theme["ink_secondary"] if is_zero else theme["grid_line"]
        sw = "1.8" if is_zero else "1"
        dash = "" if is_zero else ' stroke-dasharray="4 4"'
        parts.append(f'<line x1="{pad_l}" y1="{yy}" x2="{W - pad_r}" y2="{yy}" stroke="{stroke}" stroke-width="{sw}"{dash}/>')
        parts.append(
            f'<text x="{pad_l - 12}" y="{_clean_float(yy + 5)}" text-anchor="end" font-size="16" font-weight="600" '
            f'fill="{theme["ink_muted"]}" class="svg-num">{_esc(_fmt_tick(tv, unit))}</text>'
        )

    # Category groups
    n_cat = len(parsed_cats)
    n_ser = len(series)
    group_w = plot_w / n_cat
    inner_w = min(group_w * 0.68, 150.0)
    bar_gap = 8.0 if n_ser > 1 else 0.0
    bar_w = max(24.0, (inner_w - bar_gap * (n_ser - 1)) / n_ser)
    actual_group_w = bar_w * n_ser + bar_gap * (n_ser - 1)

    for c_idx, cat in enumerate(parsed_cats):
        gx_center = pad_l + group_w * (c_idx + 0.5)
        gx_start = gx_center - actual_group_w / 2.0
        topmost_y = y_zero

        if cat["focal"]:
            bg_x = _clean_float(gx_start - 12)
            bg_w = _clean_float(actual_group_w + 24)
            parts.append(
                f'<rect x="{bg_x}" y="{pad_t - 6}" width="{bg_w}" height="{plot_h + 10}" rx="4" fill="{theme["accent_soft"]}" opacity="0.55"/>'
            )

        for s_idx, (dec_v, pl) in enumerate(cat["decs"]):
            fv = float(dec_v)
            bx = _clean_float(gx_start + s_idx * (bar_w + bar_gap))
            y_val = y_of(fv)
            by = min(y_zero, y_val)
            bh = max(2.0, abs(y_val - y_zero))
            fill = theme["series_negative"] if fv < 0 else s_colors[s_idx]
            parts.append(f'<rect x="{bx}" y="{_clean_float(by)}" width="{_clean_float(bar_w)}" height="{_clean_float(bh)}" rx="3" fill="{fill}"/>')
            topmost_y = min(topmost_y, by)

            # Direct data value label
            lbl = _fmt_val(dec_v, unit, max_places if max_places <= 2 else pl)
            lbl_y = _clean_float(by - 9) if fv >= 0 else _clean_float(by + bh + 20)
            lbl_col = theme["ink_primary"] if s_idx == n_ser - 1 or fv < 0 else theme["ink_secondary"]
            parts.append(
                f'<text x="{_clean_float(bx + bar_w / 2.0)}" y="{lbl_y}" text-anchor="middle" font-size="17" font-weight="700" '
                f'fill="{lbl_col}" class="svg-num">{_esc(lbl)}</text>'
            )

        # Optional verified delta pill above group
        if cat["delta_text"]:
            is_neg = cat["delta_text"].startswith((MINUS, "-"))
            pill_bg = theme["negative_bg"] if is_neg else theme["accent_soft"]
            pill_fg = theme["negative"] if is_neg else theme["accent_text"]
            pw = max(68.0, len(cat["delta_text"]) * 9.8 + 20.0)
            px = _clean_float(gx_center - pw / 2.0)
            py = _clean_float(max(44.0, topmost_y - 58.0))
            parts.append(f'<rect x="{px}" y="{py}" width="{_clean_float(pw)}" height="24" rx="4" fill="{pill_bg}"/>')
            parts.append(
                f'<text x="{_clean_float(gx_center)}" y="{_clean_float(py + 17)}" text-anchor="middle" font-size="15" font-weight="700" '
                f'fill="{pill_fg}" class="svg-num">{_esc(cat["delta_text"])}</text>'
            )

        # Wrapped X-axis category label
        max_u = max(10.0, (group_w - 10.0) / 10.5)
        lines = _wrap_svg_lines(cat["label"], max_u, 2)
        base_ly = H - pad_b + 30
        parts.append(
            f'<text x="{_clean_float(gx_center)}" y="{base_ly}" text-anchor="middle" font-size="17" '
            f'font-weight="{"700" if cat["focal"] else "600"}" fill="{theme["ink_primary"]}">'
        )
        for li, line in enumerate(lines):
            dy = "0" if li == 0 else "22"
            parts.append(f'<tspan x="{_clean_float(gx_center)}" dy="{dy}">{_esc(line)}</tspan>')
        parts.append("</text>")

    parts.append("</svg>")
    return "".join(parts)


def _svg_trend_line(chart: dict[str, Any], theme: dict[str, str], compact: bool, audit_entries: list[dict[str, Any]], where: str) -> str:
    unit = str(chart.get("unit") or "").strip()
    periods = chart.get("periods") or []
    series = chart.get("series") or []
    if not isinstance(periods, list) or not (3 <= len(periods) <= 12):
        raise InsightValidationError("invalid_chart", f"{where}: trend_line requires 3–12 periods.")
    if not isinstance(series, list) or not (1 <= len(series) <= 3):
        raise InsightValidationError("invalid_chart", f"{where}: trend_line requires 1–3 series.")

    W = 940
    H = 420 if compact else 510
    pad_l, pad_r, pad_t, pad_b = 76, 198, 58, 74
    plot_w = W - pad_l - pad_r
    plot_h = H - pad_t - pad_b

    parsed_series: list[dict[str, Any]] = []
    all_vals: list[float] = []
    for s_idx, s in enumerate(series):
        name = str(s.get("name") or f"Series {s_idx + 1}").strip()
        vals_raw = s.get("values") or []
        if len(vals_raw) != len(periods):
            raise InsightValidationError("invalid_chart", f"{where}.series[{s_idx}] (`{name}`): values length must match periods.")
        decs: list[tuple[Decimal, int]] = []
        max_pl = 0
        for p_idx, v in enumerate(vals_raw):
            d, pl = _to_decimal(v, f"{where}.series[{s_idx}].values[{p_idx}]")
            decs.append((d, pl))
            all_vals.append(float(d))
            max_pl = max(max_pl, pl)
        delta_badge = ""
        if s.get("stated_delta") is not None:
            stated_d, stated_pl = _to_decimal(s["stated_delta"], f"{where}.series[{s_idx}].stated_delta")
            computed = decs[-1][0] - decs[0][0]
            if _quant(computed, stated_pl) != _quant(stated_d, stated_pl):
                raise InsightValidationError(
                    "arithmetic_mismatch",
                    f"{where} ({name}): stated_delta={_fmt_num(stated_d, stated_pl, signed=True)} does not match computed "
                    f"{_fmt_num(computed, stated_pl, signed=True)} ({decs[-1][0]} - {decs[0][0]}).",
                )
            suffix = str(s.get("delta_suffix") or ("%" if unit == "%" else ""))
            delta_badge = f"{_fmt_num(computed, stated_pl, signed=True)}{suffix}"
            audit_entries.append({
                "where": f"{where}.{name}.delta",
                "formula": f"{decs[-1][0]} - {decs[0][0]}",
                "computed": str(_quant(computed, stated_pl)),
                "stated": str(_quant(stated_d, stated_pl)),
                "unit": unit,
                "status": "verified",
            })
        parsed_series.append({
            "name": name,
            "role": str(s.get("role") or ("primary" if s_idx == 0 else "secondary")),
            "decs": decs,
            "places": min(max_pl, 2),
            "delta_badge": delta_badge,
        })

    include_zero = (min(all_vals) <= 0.0) or (max(all_vals) - min(all_vals) > max(abs(max(all_vals)), 1.0) * 0.55)
    lo, hi, ticks = _nice_bounds(min(all_vals), max(all_vals), include_zero=include_zero)
    step = (ticks[1] - ticks[0]) if len(ticks) > 1 else 10.0
    if max(all_vals) > hi - step * 0.25:
        hi = _clean_float(hi + step * 0.4)
    if min(all_vals) < lo + step * 0.25:
        lo = _clean_float(lo - step * 0.35)

    def x_of(idx: int) -> float:
        return _clean_float(pad_l + plot_w * idx / max(1, len(periods) - 1))

    def y_of(v: float) -> float:
        return _clean_float(pad_t + plot_h * (hi - v) / (hi - lo))

    role_colors = {
        "primary": theme["series_primary"],
        "secondary": theme["series_secondary"],
        "tertiary": theme["series_tertiary"],
    }
    grad_id = "cnArea_" + re.sub(r"[^a-zA-Z0-9]+", "_", where).strip("_")

    parts: list[str] = [
        f'<svg xmlns="{SVG_NS}" viewBox="0 0 {W} {H}" class="chart-svg" role="img" aria-label="{_esc(chart.get("title", "Trend line chart"))}">',
        "<defs>",
        f'<linearGradient id="{grad_id}" x1="0" y1="0" x2="0" y2="1">',
        f'<stop offset="0%" stop-color="{theme["series_primary"]}" stop-opacity="0.16"/>',
        f'<stop offset="100%" stop-color="{theme["series_primary"]}" stop-opacity="0.01"/>',
        "</linearGradient>",
        "</defs>",
    ]

    # Gridlines & Y ticks
    for tv in ticks:
        if tv < lo - 1e-6 or tv > hi + 1e-6:
            continue
        yy = y_of(tv)
        is_zero = abs(tv) < 1e-6
        stroke = theme["ink_secondary"] if is_zero else theme["grid_line"]
        sw = "1.8" if is_zero else "1"
        dash = "" if is_zero else ' stroke-dasharray="4 4"'
        parts.append(f'<line x1="{pad_l}" y1="{yy}" x2="{W - pad_r}" y2="{yy}" stroke="{stroke}" stroke-width="{sw}"{dash}/>')
        parts.append(
            f'<text x="{pad_l - 12}" y="{_clean_float(yy + 5)}" text-anchor="end" font-size="16" font-weight="600" '
            f'fill="{theme["ink_muted"]}" class="svg-num">{_esc(_fmt_tick(tv, unit))}</text>'
        )

    # Optional milestone vertical reference line
    milestone = chart.get("milestone")
    if isinstance(milestone, dict):
        mi = milestone.get("period_index")
        mlbl = str(milestone.get("label") or "").strip()
        if isinstance(mi, int) and 0 <= mi < len(periods) and mlbl:
            mx = x_of(mi)
            parts.append(f'<line x1="{mx}" y1="{pad_t - 10}" x2="{mx}" y2="{H - pad_b}" stroke="{theme["accent"]}" stroke-width="1.6" stroke-dasharray="5 4"/>')
            bw = max(90.0, sum(_char_weight(c) for c in mlbl) * 9.5 + 20.0)
            bx = _clean_float(min(max(pad_l, mx - bw / 2.0), W - pad_r - bw))
            parts.append(f'<rect x="{bx}" y="12" width="{_clean_float(bw)}" height="28" rx="4" fill="{theme["accent_soft"]}" stroke="{theme["accent"]}" stroke-width="1"/>')
            parts.append(f'<text x="{_clean_float(bx + bw / 2.0)}" y="31" text-anchor="middle" font-size="15" font-weight="700" fill="{theme["accent_text"]}">{_esc(mlbl)}</text>')

    # Area fill under primary series
    prim = next((s for s in parsed_series if s["role"] == "primary"), parsed_series[0])
    base_y = y_of(0.0) if lo <= 0.0 <= hi else (H - pad_b)
    area_pts = [f"{x_of(i)},{y_of(float(d))}" for i, (d, _) in enumerate(prim["decs"])]
    area_d = f"M {x_of(0)},{base_y} L " + " L ".join(area_pts) + f" L {x_of(len(periods) - 1)},{base_y} Z"
    parts.append(f'<path d="{area_d}" fill="url(#{grad_id})"/>')

    # Draw secondary series first, primary on top
    ordered_series = sorted(enumerate(parsed_series), key=lambda pair: 1 if pair[1]["role"] == "primary" else 0)
    end_labels: list[dict[str, Any]] = []

    for orig_idx, s in ordered_series:
        col = role_colors.get(s["role"], theme["series_secondary"])
        is_prim = s["role"] == "primary"
        sw = "3.6" if is_prim else "2.5"
        dash = "" if is_prim else (' stroke-dasharray="7 4"' if orig_idx == 2 else "")
        pts = [(x_of(i), y_of(float(d)), d) for i, (d, _) in enumerate(s["decs"])]
        poly = " ".join(f"{x},{y}" for x, y, _ in pts)
        parts.append(f'<polyline fill="none" stroke="{col}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round"{dash} points="{poly}"/>')

        # Choose key points for direct vertex labels (first, last, min/max or alternating when >6 periods)
        show_indices = {0, len(pts) - 1}
        if len(pts) <= 6:
            show_indices = set(range(len(pts)))
        else:
            step_lbl = 2
            for idx in range(0, len(pts), step_lbl):
                show_indices.add(idx)

        for idx, (px, py, dv) in enumerate(pts):
            r = "6" if is_prim else "4.5"
            parts.append(f'<circle cx="{px}" cy="{py}" r="{r}" fill="{col}" stroke="#FFFFFF" stroke-width="2.2"/>')
            if idx in show_indices:
                # Offset primary above and secondary below if near each other
                dy_off = -14.0 if is_prim else 22.0
                if not is_prim and py > H - pad_b - 28:
                    dy_off = -14.0
                if is_prim and py < pad_t + 20:
                    dy_off = 22.0
                # Check collision with other series at same period
                for other in parsed_series:
                    if other is s:
                        continue
                    oy = y_of(float(other["decs"][idx][0]))
                    if abs(oy - py) < 28:
                        dy_off = -16.0 if py <= oy else 24.0
                vlbl = _fmt_val(dv, unit, s["places"])
                lbl_anchor = "start" if idx == 0 else ("end" if idx == len(pts) - 1 else "middle")
                lbl_x = _clean_float(px + 2) if idx == 0 else (_clean_float(px - 6) if idx == len(pts) - 1 else px)
                parts.append(
                    f'<text x="{lbl_x}" y="{_clean_float(py + dy_off)}" text-anchor="{lbl_anchor}" font-size="15.5" font-weight="700" '
                    f'fill="{col}" class="svg-num">{_esc(vlbl)}</text>'
                )

        end_labels.append({"y": pts[-1][1], "col": col, "name": s["name"], "delta": s["delta_badge"], "primary": is_prim})

    # De-collide right-edge direct series labels
    end_labels.sort(key=lambda item: item["y"])
    min_gap = 52.0
    for i in range(1, len(end_labels)):
        if end_labels[i]["y"] - end_labels[i - 1]["y"] < min_gap:
            end_labels[i]["y"] = end_labels[i - 1]["y"] + min_gap
    rx = W - pad_r + 22
    for item in end_labels:
        ly = _clean_float(min(max(pad_t + 16.0, item["y"]), H - pad_b - 10.0))
        name_lines = _wrap_svg_lines(item["name"], 15.0, 2)
        parts.append(f'<text x="{rx}" y="{ly}" font-size="16" font-weight="700" fill="{item["col"]}">')
        for li, nl in enumerate(name_lines):
            parts.append(f'<tspan x="{rx}" dy="{"0" if li == 0 else "19"}">{_esc(nl)}</tspan>')
        if item["delta"]:
            parts.append(f'<tspan x="{rx}" dy="20" font-size="15" font-weight="700" class="svg-num">({ _esc(item["delta"]) })</tspan>')
        parts.append("</text>")

    # X-axis period labels
    for i, p_lbl in enumerate(periods):
        px = x_of(i)
        parts.append(
            f'<text x="{px}" y="{H - pad_b + 32}" text-anchor="middle" font-size="16" font-weight="600" '
            f'fill="{theme["ink_secondary"]}">{_esc(p_lbl)}</text>'
        )

    parts.append("</svg>")
    return "".join(parts)


def _svg_share_hbar(chart: dict[str, Any], theme: dict[str, str], compact: bool, audit_entries: list[dict[str, Any]], where: str, ui: dict[str, str]) -> str:
    unit = str(chart.get("unit") or "%").strip()
    mode = str(chart.get("mode") or ("share" if chart.get("sum_to_100", True) else "ranked")).strip().lower()
    sum_to_100 = bool(chart.get("sum_to_100", mode == "share"))
    items = chart.get("items") or []
    if not isinstance(items, list) or not (2 <= len(items) <= 7):
        raise InsightValidationError("invalid_chart", f"{where}: share_hbar requires 2–7 items.")

    parsed_items: list[dict[str, Any]] = []
    total_dec = Decimal(0)
    max_places = 0
    for idx, it in enumerate(items):
        lbl = str(it.get("label") or "").strip()
        if not lbl:
            raise InsightValidationError("invalid_chart", f"{where}.items[{idx}]: non-empty label required.")
        d, pl = _to_decimal(it.get("value"), f"{where}.items[{idx}].value")
        if sum_to_100 and d < 0:
            raise InsightValidationError("invalid_chart", f"{where}.items[{idx}]: 100% share items must be non-negative.")
        total_dec += d
        max_places = max(max_places, pl)
        parsed_items.append({"label": lbl, "dec": d, "places": pl, "focal": bool(it.get("focal")), "note": str(it.get("note") or "").strip()})

    if sum_to_100:
        if abs(total_dec - Decimal(100)) > Decimal("0.2"):
            raise InsightValidationError(
                "share_sum_mismatch",
                f"{where}: 100% share items sum to {_fmt_num(total_dec, max_places)}% instead of 100% "
                f"(difference {_fmt_num(total_dec - Decimal(100), max_places, signed=True)}%). Correct the item values.",
            )
        audit_entries.append({
            "where": f"{where}.share_total",
            "formula": " + ".join(str(x["dec"]) for x in parsed_items),
            "computed": str(total_dec),
            "stated": "100",
            "unit": "%",
            "status": "verified",
        })

    if chart.get("stated_total") is not None:
        stated_t, stated_pl = _to_decimal(chart["stated_total"], f"{where}.stated_total")
        if _quant(total_dec, stated_pl) != _quant(stated_t, stated_pl):
            raise InsightValidationError(
                "arithmetic_mismatch",
                f"{where}: stated_total={_fmt_num(stated_t, stated_pl)} does not match sum of items {_fmt_num(total_dec, stated_pl)}.",
            )
        audit_entries.append({
            "where": f"{where}.stated_total",
            "formula": " + ".join(str(x["dec"]) for x in parsed_items),
            "computed": str(_quant(total_dec, stated_pl)),
            "stated": str(_quant(stated_t, stated_pl)),
            "unit": unit,
            "status": "verified",
        })

    W = 940
    H = 420 if compact else 510
    palette = [theme["series_primary"], theme["series_secondary"], "#4B6B94", theme["series_tertiary"], "#9AB0C9", theme["series_quaternary"], "#CBD6E2"]

    parts: list[str] = [
        f'<svg xmlns="{SVG_NS}" viewBox="0 0 {W} {H}" class="chart-svg" role="img" aria-label="{_esc(chart.get("title", "Horizontal bar chart"))}">',
    ]

    top_y = 20
    if sum_to_100:
        # 100% stacked proportion ribbon across the top
        bar_x, bar_w, bar_h = 24, W - 48, 46
        cur_x = float(bar_x)
        denom = float(total_dec) if total_dec > 0 else 100.0
        for idx, it in enumerate(parsed_items):
            seg_w = bar_w * (float(it["dec"]) / denom)
            col = theme["series_primary"] if it["focal"] else palette[(idx + 1) % len(palette)]
            parts.append(f'<rect x="{_clean_float(cur_x)}" y="{top_y}" width="{_clean_float(max(2.0, seg_w - 2.0))}" height="{bar_h}" rx="3" fill="{col}"/>')
            if seg_w >= 62:
                txt_col = "#FFFFFF" if idx < 4 or it["focal"] else theme["ink_primary"]
                parts.append(
                    f'<text x="{_clean_float(cur_x + seg_w / 2.0)}" y="{top_y + 29}" text-anchor="middle" font-size="16" font-weight="700" '
                    f'fill="{txt_col}" class="svg-num">{_esc(_fmt_val(it["dec"], unit, min(max_places, 1)))}</text>'
                )
            cur_x += seg_w
        top_y += 74

    # Detailed aligned horizontal bars below
    label_col_w = 290
    val_col_w = 115
    track_x = label_col_w + 16
    track_w = W - track_x - val_col_w - 20
    n_items = len(parsed_items)
    avail_h = H - top_y - (46 if sum_to_100 else 28)
    row_h = min(68.0, avail_h / max(1, n_items))
    bar_h = min(30.0, row_h * 0.54)

    vals_f = [float(it["dec"]) for it in parsed_items]
    min_f = min(0.0, min(vals_f))
    max_f = max(0.0, max(vals_f))
    bench = chart.get("benchmark")
    bench_f = None
    bench_lbl = ""
    if isinstance(bench, dict) and bench.get("value") is not None:
        bd, _ = _to_decimal(bench["value"], f"{where}.benchmark.value")
        bench_f = float(bd)
        max_f = max(max_f, bench_f)
        min_f = min(min_f, bench_f)
        bench_lbl = str(bench.get("label") or f"{ui['benchmark_label']}: {_fmt_val(bd, unit, min(max_places, 1))}")
    span = max(max_f - min_f, 1.0)
    zero_x = _clean_float(track_x + track_w * (0.0 - min_f) / span)

    # Zero line when negatives exist
    if min_f < 0:
        parts.append(f'<line x1="{zero_x}" y1="{top_y - 6}" x2="{zero_x}" y2="{_clean_float(top_y + row_h * n_items)}" stroke="{theme["ink_secondary"]}" stroke-width="1.6"/>')

    # Optional benchmark dashed line
    if bench_f is not None:
        bx = _clean_float(track_x + track_w * (bench_f - min_f) / span)
        parts.append(f'<line x1="{bx}" y1="{top_y - 10}" x2="{bx}" y2="{_clean_float(top_y + row_h * n_items + 2)}" stroke="{theme["accent"]}" stroke-width="1.8" stroke-dasharray="5 4"/>')
        parts.append(f'<text x="{bx}" y="{top_y - 14}" text-anchor="middle" font-size="14.5" font-weight="700" fill="{theme["accent_text"]}">{_esc(bench_lbl)}</text>')

    for idx, it in enumerate(parsed_items):
        ry = top_y + idx * row_h
        cy = ry + row_h / 2.0
        fv = float(it["dec"])
        is_focal = it["focal"]

        if is_focal:
            parts.append(f'<rect x="14" y="{_clean_float(ry + 3)}" width="{W - 28}" height="{_clean_float(row_h - 6)}" rx="4" fill="{theme["accent_soft"]}" opacity="0.65"/>')

        # Wrapped label on left
        lbl_lines = _wrap_svg_lines(it["label"], 22.0, 2)
        ly_start = cy + (5.5 if len(lbl_lines) == 1 else -4.0)
        parts.append(
            f'<text x="24" y="{_clean_float(ly_start)}" font-size="17" font-weight="{"700" if is_focal else "600"}" '
            f'fill="{theme["ink_primary"] if is_focal else theme["ink_secondary"]}">'
        )
        for li, line in enumerate(lbl_lines):
            parts.append(f'<tspan x="24" dy="{"0" if li == 0 else "20"}">{_esc(line)}</tspan>')
        parts.append("</text>")

        # Track background
        parts.append(f'<rect x="{track_x}" y="{_clean_float(cy - bar_h / 2.0)}" width="{track_w}" height="{_clean_float(bar_h)}" rx="3" fill="{theme["surface_alt"]}"/>')

        # Value bar
        x_val = _clean_float(track_x + track_w * (fv - min_f) / span)
        bx = min(zero_x, x_val)
        bw = max(3.0, abs(x_val - zero_x))
        fill = theme["series_negative"] if fv < 0 else (theme["series_primary"] if is_focal else palette[(idx + 1) % len(palette)])
        parts.append(f'<rect x="{_clean_float(bx)}" y="{_clean_float(cy - bar_h / 2.0)}" width="{_clean_float(bw)}" height="{_clean_float(bar_h)}" rx="3" fill="{fill}"/>')

        # Right-aligned value text
        vtxt = _fmt_val(it["dec"], unit, min(max_places, 2))
        vcol = theme["series_negative"] if fv < 0 else (theme["accent_text"] if is_focal else theme["ink_primary"])
        parts.append(
            f'<text x="{W - 24}" y="{_clean_float(cy + 6)}" text-anchor="end" font-size="18" font-weight="700" '
            f'fill="{vcol}" class="svg-num">{_esc(vtxt)}</text>'
        )

    if sum_to_100:
        fy = H - 22
        parts.append(f'<line x1="24" y1="{fy - 22}" x2="{W - 24}" y2="{fy - 22}" stroke="{theme["border_strong"]}" stroke-width="1.2"/>')
        parts.append(f'<text x="24" y="{fy}" font-size="15.5" font-weight="700" fill="{theme["ink_muted"]}" letter-spacing="0.06em">{_esc(ui["total_label"])}</text>')
        parts.append(f'<text x="{W - 24}" y="{fy}" text-anchor="end" font-size="18" font-weight="700" fill="{theme["ink_primary"]}" class="svg-num">{_esc(_fmt_val(total_dec, "%", min(max_places, 1)))}</text>')

    parts.append("</svg>")
    return "".join(parts)


def _svg_quadrant(chart: dict[str, Any], theme: dict[str, str], compact: bool, where: str) -> str:
    points = chart.get("points") or []
    if not isinstance(points, list) or not (3 <= len(points) <= 10):
        raise InsightValidationError("invalid_chart", f"{where}: quadrant requires 3–10 points.")
    x_label = str(chart.get("x_label") or "Implementation Ease").strip()
    y_label = str(chart.get("y_label") or "Business Impact").strip()
    quads = chart.get("quadrants") or ["High Impact / High Effort", "Priority Scale", "Defer", "Quick Wins"]
    if len(quads) != 4:
        quads = ["Strategic Bets", "Scale Priority", "Deprioritize", "Tactical Wins"]

    W = 940
    H = 420 if compact else 500
    pad_l, pad_r, pad_t, pad_b = 74, 34, 32, 62
    pw = W - pad_l - pad_r
    ph = H - pad_t - pad_b
    mx = pad_l + pw / 2.0
    my = pad_t + ph / 2.0

    parts: list[str] = [
        f'<svg xmlns="{SVG_NS}" viewBox="0 0 {W} {H}" class="chart-svg" role="img" aria-label="{_esc(chart.get("title", "Strategic quadrant"))}">',
        # Outer frame
        f'<rect x="{pad_l}" y="{pad_t}" width="{pw}" height="{ph}" rx="4" fill="{theme["surface"]}" stroke="{theme["border_strong"]}" stroke-width="1.5"/>',
        # Priority top-right quadrant soft highlight
        f'<rect x="{_clean_float(mx)}" y="{pad_t}" width="{_clean_float(pw / 2.0)}" height="{_clean_float(ph / 2.0)}" fill="{theme["accent_soft"]}" opacity="0.65"/>',
        # Crosshairs
        f'<line x1="{_clean_float(mx)}" y1="{pad_t}" x2="{_clean_float(mx)}" y2="{pad_t + ph}" stroke="{theme["border_strong"]}" stroke-width="1.5" stroke-dasharray="6 4"/>',
        f'<line x1="{pad_l}" y1="{_clean_float(my)}" x2="{pad_l + pw}" y2="{_clean_float(my)}" stroke="{theme["border_strong"]}" stroke-width="1.5" stroke-dasharray="6 4"/>',
        # Quadrant corner labels: TL, TR, BL, BR
        f'<text x="{pad_l + 14}" y="{pad_t + 26}" font-size="14.5" font-weight="700" fill="{theme["ink_muted"]}">{_esc(quads[0])}</text>',
        f'<text x="{pad_l + pw - 14}" y="{pad_t + 26}" text-anchor="end" font-size="14.5" font-weight="700" fill="{theme["accent_text"]}">{_esc(quads[1])}</text>',
        f'<text x="{pad_l + 14}" y="{pad_t + ph - 14}" font-size="14.5" font-weight="700" fill="{theme["ink_muted"]}">{_esc(quads[2])}</text>',
        f'<text x="{pad_l + pw - 14}" y="{pad_t + ph - 14}" text-anchor="end" font-size="14.5" font-weight="700" fill="{theme["ink_secondary"]}">{_esc(quads[3])}</text>',
        # Axis labels
        f'<text x="{_clean_float(mx)}" y="{H - 16}" text-anchor="middle" font-size="16" font-weight="700" fill="{theme["ink_secondary"]}">{_esc(x_label)} \u2192</text>',
        f'<text x="24" y="{_clean_float(my)}" text-anchor="middle" font-size="16" font-weight="700" fill="{theme["ink_secondary"]}" transform="rotate(-90 24 {_clean_float(my)})">{_esc(y_label)} \u2192</text>',
    ]

    placed_pts: list[dict[str, Any]] = []
    for idx, pt in enumerate(points):
        lbl = str(pt.get("label") or "").strip()
        if not lbl:
            raise InsightValidationError("invalid_chart", f"{where}.points[{idx}]: non-empty label required.")
        xd, _ = _to_decimal(pt.get("x"), f"{where}.points[{idx}].x")
        yd, _ = _to_decimal(pt.get("y"), f"{where}.points[{idx}].y")
        xf, yf = max(6.0, min(94.0, float(xd))), max(8.0, min(90.0, float(yd)))
        cx = _clean_float(pad_l + pw * xf / 100.0)
        cy = _clean_float(pad_t + ph * (100.0 - yf) / 100.0)
        focal = bool(pt.get("focal"))
        col = theme["series_primary"] if focal else theme["series_secondary"]
        if focal:
            parts.append(f'<circle cx="{cx}" cy="{cy}" r="16" fill="{theme["accent"]}" opacity="0.18"/>')
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="{"10" if focal else "8"}" fill="{col}" stroke="#FFFFFF" stroke-width="2.5"/>')
        est_w = max(72.0, sum(_char_weight(c) for c in lbl) * 10.2)
        placed_pts.append({"lbl": lbl, "cx": cx, "cy": cy, "xf": xf, "yf": yf, "focal": focal, "w": est_w})

    # Smart collision-aware label placement for quadrant points
    label_boxes: list[tuple[float, float, float, float]] = []
    # Reserve the 4 quadrant corner header strips as soft obstacles
    label_boxes.extend([
        (pad_l, pad_t, pad_l + 210, pad_t + 36),
        (pad_l + pw - 210, pad_t, pad_l + pw, pad_t + 36),
        (pad_l, pad_t + ph - 32, pad_l + 210, pad_t + ph),
        (pad_l + pw - 210, pad_t + ph - 32, pad_l + pw, pad_t + ph),
    ])

    def _overlaps(box: tuple[float, float, float, float]) -> bool:
        x1, y1, x2, y2 = box
        if x1 < pad_l + 6 or x2 > pad_l + pw - 6 or y1 < pad_t + 30 or y2 > pad_t + ph - 26:
            return True
        for ox1, oy1, ox2, oy2 in label_boxes:
            if min(x2, ox2) - max(x1, ox1) > -4 and min(y2, oy2) - max(y1, oy1) > -4:
                return True
        for op in placed_pts:
            if (x1 - 12) <= op["cx"] <= (x2 + 12) and (y1 - 12) <= op["cy"] <= (y2 + 12):
                return True
        return False

    for p in placed_pts:
        cx, cy, w = p["cx"], p["cy"], p["w"]
        h_box = 22.0
        # Candidate placements: above-center, below-center, right, left, above-left, below-right
        candidates = [
            ("middle", cx, cy - 18.0, (cx - w / 2, cy - 35.0, cx + w / 2, cy - 13.0)),
            ("middle", cx, cy + 28.0, (cx - w / 2, cy + 11.0, cx + w / 2, cy + 33.0)),
            ("start", cx + 15.0, cy + 5.5, (cx + 15.0, cy - 11.0, cx + 15.0 + w, cy + 11.0)),
            ("end", cx - 15.0, cy + 5.5, (cx - 15.0 - w, cy - 11.0, cx - 15.0, cy + 11.0)),
            ("end", cx - 14.0, cy - 16.0, (cx - 14.0 - w, cy - 33.0, cx - 14.0, cy - 11.0)),
            ("start", cx + 14.0, cy + 26.0, (cx + 14.0, cy + 9.0, cx + 14.0 + w, cy + 31.0)),
            ("end", cx - 14.0, cy + 26.0, (cx - 14.0 - w, cy + 9.0, cx - 14.0, cy + 31.0)),
        ]
        chosen = candidates[0]
        for cand in candidates:
            if not _overlaps(cand[3]):
                chosen = cand
                break
        anchor, tx, ty, box = chosen
        label_boxes.append(box)
        parts.append(
            f'<text x="{_clean_float(tx)}" y="{_clean_float(ty)}" text-anchor="{anchor}" font-size="16" font-weight="{"700" if p["focal"] else "600"}" '
            f'fill="{theme["ink_primary"] if p["focal"] else theme["ink_secondary"]}">{_esc(p["lbl"])}</text>'
        )

    parts.append("</svg>")
    return "".join(parts)


def _html_matrix(chart: dict[str, Any], theme: dict[str, str], where: str) -> str:
    cols = chart.get("columns") or []
    rows = chart.get("rows") or []
    if not isinstance(cols, list) or not (3 <= len(cols) <= 5):
        raise InsightValidationError("invalid_chart", f"{where}: matrix requires 3–5 columns.")
    if not isinstance(rows, list) or not (3 <= len(rows) <= 6):
        raise InsightValidationError("invalid_chart", f"{where}: matrix requires 3–6 rows.")

    bar_col_idx = next((i for i, c in enumerate(cols) if isinstance(c, dict) and c.get("bar")), -1)
    bar_max = float(cols[bar_col_idx].get("max") or 100.0) if bar_col_idx >= 0 else 100.0

    th_cells: list[str] = []
    for c in cols:
        lbl = c.get("label") if isinstance(c, dict) else str(c)
        align = (c.get("align") if isinstance(c, dict) else "left") or "left"
        th_cells.append(f'<th class="mtx-th mtx-{_esc(align)}">{_esc(lbl)}</th>')

    body_rows: list[str] = []
    for r_idx, row in enumerate(rows):
        cells = row.get("cells") or []
        if len(cells) != len(cols):
            raise InsightValidationError("invalid_chart", f"{where}.rows[{r_idx}]: cell count must match columns.")
        focal = bool(row.get("focal"))
        bar_val = row.get("bar_value")
        tds: list[str] = []
        for c_idx, val in enumerate(cells):
            align = (cols[c_idx].get("align") if isinstance(cols[c_idx], dict) else ("left" if c_idx == 0 else "right")) or "left"
            extra_cls = " mtx-num" if align == "right" else ""
            if c_idx == bar_col_idx and bar_val is not None:
                bd, _ = _to_decimal(bar_val, f"{where}.rows[{r_idx}].bar_value")
                pct = max(4.0, min(100.0, float(bd) / max(bar_max, 1.0) * 100.0))
                bar_col = theme["series_primary"] if focal else theme["series_secondary"]
                cell_inner = (
                    f'<div class="mtx-bar-wrap"><span class="mtx-bar-val">{_esc(val)}</span>'
                    f'<svg xmlns="{SVG_NS}" viewBox="0 0 110 10" class="mtx-mini-svg">'
                    f'<rect x="0" y="1" width="110" height="8" rx="2" fill="{theme["surface_alt"]}"/>'
                    f'<rect x="0" y="1" width="{_clean_float(110.0 * pct / 100.0)}" height="8" rx="2" fill="{bar_col}"/>'
                    f"</svg></div>"
                )
            else:
                cell_inner = _esc(val)
            tds.append(f'<td class="mtx-td mtx-{_esc(align)}{extra_cls}">{cell_inner}</td>')
        row_cls = "mtx-row mtx-row-focal" if focal else "mtx-row"
        body_rows.append(f'<tr class="{row_cls}">{"".join(tds)}</tr>')

    return (
        '<div class="mtx-wrap"><table class="mtx-table">'
        f'<thead><tr>{"".join(th_cells)}</tr></thead>'
        f'<tbody>{"".join(body_rows)}</tbody>'
        "</table></div>"
    )


def _render_mini_chart_svg(chart: dict[str, Any], theme: dict[str, str], where: str) -> str:
    """Compact high-legibility SVG preview of a deck chart for the 16:9 Executive Overview."""
    kind = str(chart.get("kind") or "")
    unit = str(chart.get("unit") or "").strip()
    W, H = 420, 210
    if kind == "grouped_bar":
        cats = (chart.get("categories") or [])[:4]
        vals = [float(_to_decimal(v, where)[0]) for c in cats for v in (c.get("values") or [])]
        lo, hi, _ = _nice_bounds(min(vals), max(vals), include_zero=True)
        pad_l, pad_r, pad_t, pad_b = 20, 16, 26, 44
        pw, ph = W - pad_l - pad_r, H - pad_t - pad_b
        y_zero = _clean_float(pad_t + ph * hi / (hi - lo))
        parts = [
            f'<svg xmlns="{SVG_NS}" viewBox="0 0 {W} {H}" class="ov-mini-svg">',
            f'<line x1="{pad_l}" y1="{y_zero}" x2="{W - pad_r}" y2="{y_zero}" stroke="{theme["border_strong"]}" stroke-width="1.2"/>',
        ]
        gw = pw / max(1, len(cats))
        for ci, c in enumerate(cats):
            vs = [float(_to_decimal(v, where)[0]) for v in (c.get("values") or [])[:2]]
            bw = min(28.0, gw * 0.34)
            cx = pad_l + gw * (ci + 0.5)
            start_x = cx - (bw * len(vs) + 4 * (len(vs) - 1)) / 2.0
            for si, fv in enumerate(vs):
                yv = _clean_float(pad_t + ph * (hi - fv) / (hi - lo))
                by = min(y_zero, yv)
                bh = max(2.0, abs(yv - y_zero))
                col = theme["series_primary"] if si == len(vs) - 1 else theme["series_secondary"]
                if fv < 0:
                    col = theme["series_negative"]
                bx = _clean_float(start_x + si * (bw + 4))
                parts.append(f'<rect x="{bx}" y="{by}" width="{_clean_float(bw)}" height="{_clean_float(bh)}" rx="2" fill="{col}"/>')
                if si == len(vs) - 1:
                    parts.append(f'<text x="{_clean_float(bx + bw / 2)}" y="{_clean_float(by - 6)}" text-anchor="middle" font-size="13" font-weight="700" fill="{theme["ink_primary"]}" class="svg-num">{_esc(_fmt_tick(fv, unit))}</text>')
            short_lines = _wrap_svg_lines(str(c.get("label") or ""), 13.0, 2)
            parts.append(f'<text x="{_clean_float(cx)}" y="{H - 25}" text-anchor="middle" font-size="11.5" font-weight="600" fill="{theme["ink_muted"]}">')
            for li, sl in enumerate(short_lines):
                parts.append(f'<tspan x="{_clean_float(cx)}" dy="{"0" if li == 0 else "14"}">{_esc(sl)}</tspan>')
            parts.append("</text>")
        parts.append("</svg>")
        return "".join(parts)

    if kind == "trend_line":
        periods = chart.get("periods") or []
        series = (chart.get("series") or [])[:2]
        vals = [float(_to_decimal(v, where)[0]) for s in series for v in (s.get("values") or [])]
        lo, hi, _ = _nice_bounds(min(vals), max(vals), include_zero=(min(vals) <= 0))
        pad_l, pad_r, pad_t, pad_b = 26, 26, 28, 36
        pw, ph = W - pad_l - pad_r, H - pad_t - pad_b
        parts = [f'<svg xmlns="{SVG_NS}" viewBox="0 0 {W} {H}" class="ov-mini-svg">']
        for g in (0.25, 0.5, 0.75, 1.0):
            gy = _clean_float(pad_t + ph * g)
            parts.append(f'<line x1="{pad_l}" y1="{gy}" x2="{W - pad_r}" y2="{gy}" stroke="{theme["grid_line"]}" stroke-width="1"/>')
        for si, s in reversed(list(enumerate(series))):
            vs = [float(_to_decimal(v, where)[0]) for v in (s.get("values") or [])]
            is_p = s.get("role") == "primary" or si == 0
            col = theme["series_primary"] if is_p else theme["series_tertiary"]
            pts = [(_clean_float(pad_l + pw * i / max(1, len(vs) - 1)), _clean_float(pad_t + ph * (hi - fv) / (hi - lo)), fv) for i, fv in enumerate(vs)]
            poly = " ".join(f"{x},{y}" for x, y, _ in pts)
            parts.append(f'<polyline fill="none" stroke="{col}" stroke-width="{"3.2" if is_p else "2.2"}" points="{poly}"/>')
            for idx in (0, len(pts) - 1):
                px, py, fv = pts[idx]
                parts.append(f'<circle cx="{px}" cy="{py}" r="4.5" fill="{col}" stroke="#FFFFFF" stroke-width="1.8"/>')
                if is_p:
                    parts.append(f'<text x="{px}" y="{_clean_float(py - 9)}" text-anchor="{"start" if idx == 0 else "end"}" font-size="13.5" font-weight="700" fill="{col}" class="svg-num">{_esc(_fmt_tick(fv, unit))}</text>')
        if periods:
            parts.append(f'<text x="{pad_l}" y="{H - 10}" font-size="13" font-weight="600" fill="{theme["ink_muted"]}">{_esc(periods[0])}</text>')
            parts.append(f'<text x="{W - pad_r}" y="{H - 10}" text-anchor="end" font-size="13" font-weight="600" fill="{theme["ink_muted"]}">{_esc(periods[-1])}</text>')
        parts.append("</svg>")
        return "".join(parts)

    # Fallback mini horizontal bars for share_hbar / quadrant_matrix
    items = (chart.get("items") or [])[:4]
    if not items and chart.get("rows"):
        items = [{"label": r["cells"][0], "value": r.get("bar_value", 50), "focal": r.get("focal")} for r in chart["rows"][:4]]
    max_v = max([abs(float(_to_decimal(i.get("value", 0), where)[0])) for i in items] + [1.0])
    parts = [f'<svg xmlns="{SVG_NS}" viewBox="0 0 {W} {H}" class="ov-mini-svg">']
    for idx, it in enumerate(items):
        fv = float(_to_decimal(it.get("value", 0), where)[0])
        y = 20 + idx * 46
        bw = _clean_float(220.0 * abs(fv) / max_v)
        col = theme["series_primary"] if it.get("focal") else theme["series_secondary"]
        lbl = _wrap_svg_lines(str(it.get("label") or ""), 13.0, 1)[0]
        parts.append(f'<text x="10" y="{y + 18}" font-size="13.5" font-weight="600" fill="{theme["ink_secondary"]}">{_esc(lbl)}</text>')
        parts.append(f'<rect x="148" y="{y + 4}" width="210" height="18" rx="2" fill="{theme["surface_alt"]}"/>')
        parts.append(f'<rect x="148" y="{y + 4}" width="{_clean_float(min(210.0, max(6.0, bw)))}" height="18" rx="2" fill="{col}"/>')
        parts.append(f'<text x="{W - 10}" y="{y + 18}" text-anchor="end" font-size="14" font-weight="700" fill="{theme["ink_primary"]}" class="svg-num">{_esc(_fmt_tick(fv, unit))}</text>')
    parts.append("</svg>")
    return "".join(parts)


# ---------------------------------------------------------------- CSS Builder

def _build_css(theme: dict[str, str], lang: str, size: str) -> str:
    cjk_font = {"zh": '"zh-sans", ', "ja": '"ja-sans", ', "ko": '"ko-sans", '}.get(lang, "")
    serif_stack = f'"corp-serif", {cjk_font}"corp-sans", serif'
    sans_stack = f'"corp-sans", {cjk_font}sans-serif'
    mono_stack = f'"corp-mono", {cjk_font}monospace'
    w, h = (1080, 1080) if size == "1x1" else (1080, 1350)

    return f"""
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{background:{theme['canvas']};color:{theme['ink_primary']};font-family:{sans_stack};-webkit-font-smoothing:antialiased}}
.svg-num,.num{{font-variant-numeric:tabular-nums}}
.slide{{position:relative;width:{w}px;height:{h}px;overflow:hidden;display:flex;flex-direction:column;background:{theme['canvas']};color:{theme['ink_primary']};page-break-after:always;break-after:page}}
.slide:last-child{{page-break-after:auto;break-after:auto}}

/* --- Cover & Closing Full-Bleed Deep Corporate Navy --- */
.slide-dark{{background:linear-gradient(155deg,{theme['navy_deep']} 0%,{theme['navy_mid']} 100%);color:{theme['ink_on_dark']}}}
.dark-top-rule{{height:8px;width:100%;background:{theme['accent_dark_bg']};flex:0 0 auto}}
.dark-geo{{position:absolute;top:0;right:0;width:440px;height:440px;pointer-events:none;opacity:0.22}}
.cover-inner{{position:relative;z-index:2;flex:1;display:flex;flex-direction:column;padding:56px 64px 52px}}
.cover-mast{{display:flex;align-items:center;justify-content:space-between;gap:20px;padding-bottom:24px;border-bottom:1px solid {theme['navy_rule']}}}
.brand-lockup{{display:flex;align-items:center;gap:14px}}
.org-logo{{height:42px;width:auto;max-width:160px;object-fit:contain;border-radius:4px;background:#FFFFFF;padding:4px 8px}}
.mast-org{{font-family:{mono_stack};font-size:18px;font-weight:700;letter-spacing:0.1em;text-transform:uppercase;color:{theme['ink_on_dark']}}}
.mast-issue{{font-family:{mono_stack};font-size:17px;font-weight:700;letter-spacing:0.08em;color:{theme['accent_dark_bg']};border:1px solid {theme['navy_rule']};padding:6px 14px;border-radius:3px}}
.cover-body{{flex:1;display:flex;flex-direction:column;justify-content:center;gap:26px;padding:34px 0}}
.cover-eyebrow{{font-family:{mono_stack};font-size:18px;font-weight:700;letter-spacing:0.14em;text-transform:uppercase;color:{theme['accent_dark_bg']}}}
.cover-title{{font-family:{serif_stack};font-size:56px;line-height:1.18;font-weight:700;color:{theme['ink_on_dark']};letter-spacing:-0.01em}}
.cover-sub{{font-size:25px;line-height:1.5;color:{theme['ink_on_dark_muted']};max-width:880px}}
.cover-metrics{{display:grid;grid-template-columns:repeat(3,1fr);gap:20px;margin-top:12px;padding-top:28px;border-top:1px solid {theme['navy_rule']}}}
.cover-stat{{border-left:3px solid {theme['accent_dark_bg']};padding-left:18px;display:flex;flex-direction:column;gap:6px}}
.cover-stat-val{{font-size:44px;font-weight:700;line-height:1.05;color:{theme['ink_on_dark']};font-variant-numeric:tabular-nums}}
.cover-stat-lbl{{font-size:18px;font-weight:700;color:{theme['accent_dark_bg']}}}
.cover-stat-note{{font-size:16px;color:{theme['ink_on_dark_muted']}}}
.cover-footer{{display:flex;align-items:center;justify-content:space-between;gap:20px;padding-top:24px;border-top:1px solid {theme['navy_rule']}}}
.author-block{{display:flex;align-items:center;gap:16px}}
.author-avatar{{width:56px;height:56px;border-radius:50%;object-fit:cover;border:2px solid {theme['accent_dark_bg']}}}
.author-name{{font-size:22px;font-weight:700;color:{theme['ink_on_dark']}}}
.author-role{{font-size:17px;color:{theme['ink_on_dark_muted']};margin-top:2px}}
.swipe-badge{{font-family:{mono_stack};font-size:16px;font-weight:700;letter-spacing:0.1em;color:{theme['ink_on_dark']};border:1px solid {theme['accent_dark_bg']};padding:9px 16px;border-radius:3px}}

/* --- Interior Header & Footer Bands --- */
.top-band{{background:{theme['navy_deep']};color:{theme['ink_on_dark']};height:72px;padding:0 54px;display:flex;align-items:center;justify-content:space-between;border-bottom:4px solid {theme['accent']};flex:0 0 auto}}
.band-left{{display:flex;align-items:center;gap:18px}}
.band-exhibit{{font-family:{mono_stack};font-size:17px;font-weight:700;letter-spacing:0.12em;color:{theme['accent_dark_bg']};text-transform:uppercase}}
.band-sep{{color:{theme['navy_rule']};font-size:18px}}
.band-series{{font-size:17px;font-weight:600;color:{theme['ink_on_dark_muted']};letter-spacing:0.04em}}
.band-page{{font-family:{mono_stack};font-size:18px;font-weight:700;color:{theme['ink_on_dark']};letter-spacing:0.06em}}
.slide-main{{flex:1;padding:40px 54px 24px;display:flex;flex-direction:column;gap:22px;min-height:0}}
.head-row{{display:flex;align-items:flex-start;justify-content:space-between;gap:20px}}
.slide-title{{font-size:38px;line-height:1.22;font-weight:700;color:{theme['ink_primary']};letter-spacing:-0.01em}}
.slide-sub{{font-size:21px;line-height:1.4;color:{theme['ink_secondary']};margin-top:8px}}
.unit-pill{{flex:0 0 auto;font-family:{mono_stack};font-size:16px;font-weight:700;color:{theme['accent_text']};background:{theme['accent_soft']};border:1px solid {theme['border_strong']};padding:7px 14px;border-radius:3px;white-space:nowrap;margin-top:4px}}
.slide-footer{{flex:0 0 auto;margin:0 54px;padding:18px 0 26px;border-top:1px solid {theme['border_strong']};display:flex;align-items:center;justify-content:space-between;gap:16px}}
.foot-source{{font-size:18px;font-weight:600;color:{theme['ink_muted']};line-height:1.3}}
.foot-brand{{font-family:{mono_stack};font-size:16px;font-weight:700;color:{theme['ink_secondary']};white-space:nowrap}}

/* --- Summary Slide --- */
.thesis-box{{background:{theme['surface']};border:1px solid {theme['border']};border-left:5px solid {theme['navy_deep']};padding:22px 26px;border-radius:4px}}
.thesis-text{{font-size:23px;line-height:1.48;font-weight:600;color:{theme['ink_primary']}}}
.insight-stack{{display:flex;flex-direction:column;gap:20px;flex:1;justify-content:space-evenly}}
.insight-card{{background:{theme['surface']};border:1px solid {theme['border']};border-radius:4px;padding:24px 28px;display:grid;grid-template-columns:82px 1fr 160px;gap:20px;align-items:center}}
.insight-num{{font-family:{mono_stack};font-size:34px;font-weight:700;color:{theme['navy_deep']};border-right:2px solid {theme['border']};padding-right:16px}}
.insight-tag{{font-family:{mono_stack};font-size:14.5px;font-weight:700;letter-spacing:0.1em;color:{theme['accent_text']};text-transform:uppercase;margin-bottom:4px}}
.insight-head{{font-size:23px;font-weight:700;color:{theme['ink_primary']};line-height:1.28}}
.insight-detail{{font-size:19px;color:{theme['ink_secondary']};line-height:1.42;margin-top:6px}}
.insight-metric{{text-align:right;font-size:36px;font-weight:700;color:{theme['accent_text']};font-variant-numeric:tabular-nums;background:{theme['accent_soft']};padding:12px 14px;border-radius:4px}}

/* --- Chart Slide --- */
.chart-card{{background:{theme['surface']};border:1px solid {theme['border']};border-radius:4px;padding:20px 18px 14px;flex:1;display:flex;align-items:center;justify-content:center;min-height:0}}
.chart-svg{{width:100%;height:auto;max-height:100%;display:block}}
.takeaway-box{{background:{theme['surface']};border:1px solid {theme['border']};border-left:5px solid {theme['accent']};border-radius:4px;padding:18px 24px}}
.takeaway-lbl{{font-family:{mono_stack};font-size:14.5px;font-weight:700;letter-spacing:0.1em;color:{theme['accent_text']};margin-bottom:5px}}
.takeaway-txt{{font-size:20.5px;line-height:1.44;color:{theme['ink_primary']};font-weight:500}}

/* --- Benchmark Matrix Table --- */
.mtx-wrap{{width:100%;height:100%;display:flex;align-items:center}}
.mtx-table{{width:100%;border-collapse:collapse;font-size:20px}}
.mtx-th{{background:{theme['navy_deep']};color:{theme['ink_on_dark']};padding:18px 16px;font-size:17px;font-weight:700;letter-spacing:0.03em;border-bottom:3px solid {theme['accent']}}}
.mtx-td{{padding:19px 16px;border-bottom:1px solid {theme['border']};color:{theme['ink_secondary']};font-weight:600}}
.mtx-left{{text-align:left}}
.mtx-right{{text-align:right}}
.mtx-num{{font-variant-numeric:tabular-nums;font-weight:700;color:{theme['ink_primary']}}}
.mtx-row:nth-child(even){{background:{theme['canvas']}}}
.mtx-row-focal{{background:{theme['accent_soft']}!important}}
.mtx-row-focal .mtx-td:first-child{{border-left:5px solid {theme['accent']};color:{theme['navy_deep']};font-weight:700}}
.mtx-bar-wrap{{display:flex;flex-direction:column;align-items:flex-end;gap:6px}}
.mtx-bar-val{{font-weight:700;color:{theme['ink_primary']}}}
.mtx-mini-svg{{width:110px;height:10px;display:block}}

/* --- Actions Slide --- */
.action-list{{display:flex;flex-direction:column;gap:20px;flex:1;justify-content:space-evenly}}
.action-card{{background:{theme['surface']};border:1px solid {theme['border']};border-left:5px solid {theme['navy_deep']};border-radius:4px;padding:22px 26px;display:flex;flex-direction:column;gap:8px}}
.action-top{{display:flex;align-items:center;justify-content:space-between;gap:12px}}
.action-pri{{font-family:{mono_stack};font-size:15px;font-weight:700;letter-spacing:0.1em;color:{theme['accent_text']}}}
.action-owner{{font-family:{mono_stack};font-size:15px;font-weight:700;color:{theme['ink_muted']};background:{theme['surface_alt']};padding:4px 10px;border-radius:3px}}
.action-title{{font-size:23px;font-weight:700;color:{theme['ink_primary']};line-height:1.28}}
.action-detail{{font-size:19px;color:{theme['ink_secondary']};line-height:1.42}}
.action-target{{font-family:{mono_stack};font-size:16px;font-weight:700;color:{theme['positive']};margin-top:2px}}

/* --- Closing Slide --- */
.closing-inner{{position:relative;z-index:2;flex:1;display:flex;flex-direction:column;padding:52px 64px 48px;gap:28px}}
.closing-q-card{{background:rgba(255,255,255,0.06);border:1px solid {theme['navy_rule']};border-left:5px solid {theme['accent_dark_bg']};padding:30px 34px;border-radius:4px}}
.closing-q{{font-family:{serif_stack};font-size:40px;line-height:1.25;font-weight:700;color:{theme['ink_on_dark']};margin-top:10px}}
.closing-prompt{{font-size:21px;line-height:1.48;color:{theme['ink_on_dark_muted']};margin-top:16px}}
.closing-sources{{flex:1;background:rgba(8,18,34,0.34);border:1px solid {theme['navy_rule']};border-radius:4px;padding:24px 28px;display:flex;flex-direction:column;gap:12px}}
.closing-src-head{{font-family:{mono_stack};font-size:15px;font-weight:700;letter-spacing:0.12em;color:{theme['accent_dark_bg']};padding-bottom:8px;border-bottom:1px solid {theme['navy_rule']}}}
.closing-src-item{{font-size:17.5px;line-height:1.4;color:{theme['ink_on_dark_muted']}}}
.closing-src-id{{font-family:{mono_stack};font-weight:700;color:{theme['ink_on_dark']};margin-right:8px}}
.closing-note{{font-size:18px;color:{theme['ink_on_dark_muted']}}}

/* --- Compact 1:1 Overrides (1080x1080) --- */
.size-1x1 .cover-inner{{padding:40px 54px 38px}}
.size-1x1 .cover-body{{gap:18px;padding:20px 0}}
.size-1x1 .cover-title{{font-size:46px;line-height:1.18}}
.size-1x1 .cover-sub{{font-size:21px;line-height:1.42}}
.size-1x1 .cover-metrics{{padding-top:20px;gap:16px}}
.size-1x1 .cover-stat-val{{font-size:36px}}
.size-1x1 .top-band{{height:62px;padding:0 46px}}
.size-1x1 .slide-main{{padding:26px 46px 16px;gap:14px}}
.size-1x1 .slide-title{{font-size:32px;line-height:1.2}}
.size-1x1 .slide-sub{{font-size:18.5px;margin-top:4px}}
.size-1x1 .slide-footer{{margin:0 46px;padding:12px 0 18px}}
.size-1x1 .foot-source{{font-size:16.5px}}
.size-1x1 .thesis-box{{padding:16px 20px}}
.size-1x1 .thesis-text{{font-size:20px;line-height:1.4}}
.size-1x1 .insight-stack{{gap:12px}}
.size-1x1 .insight-card{{padding:16px 20px;grid-template-columns:68px 1fr 140px;gap:14px}}
.size-1x1 .insight-num{{font-size:28px}}
.size-1x1 .insight-head{{font-size:20px}}
.size-1x1 .insight-detail{{font-size:17px;margin-top:4px}}
.size-1x1 .insight-metric{{font-size:28px;padding:10px}}
.size-1x1 .chart-card{{padding:12px 14px 8px}}
.size-1x1 .takeaway-box{{padding:14px 20px}}
.size-1x1 .takeaway-txt{{font-size:18.5px;line-height:1.38}}
.size-1x1 .action-list{{gap:12px}}
.size-1x1 .action-card{{padding:15px 20px;gap:5px}}
.size-1x1 .action-title{{font-size:20px}}
.size-1x1 .action-detail{{font-size:17px}}
.size-1x1 .mtx-th{{padding:13px 12px;font-size:15.5px}}
.size-1x1 .mtx-td{{padding:13px 12px;font-size:18px}}
.size-1x1 .closing-inner{{padding:38px 54px 36px;gap:18px}}
.size-1x1 .closing-q-card{{padding:22px 26px}}
.size-1x1 .closing-q{{font-size:32px}}
.size-1x1 .closing-prompt{{font-size:18.5px;margin-top:10px}}
.size-1x1 .closing-sources{{padding:18px 22px;gap:8px}}
.size-1x1 .closing-src-item{{font-size:16px}}

/* --- 16:9 Executive Summary Overview (1600x900) --- */
.overview{{position:relative;width:1600px;height:900px;overflow:hidden;display:grid;grid-template-columns:610px 990px;background:{theme['canvas']};color:{theme['ink_primary']}}}
.ov-left{{background:linear-gradient(160deg,{theme['navy_deep']} 0%,{theme['navy_mid']} 100%);color:{theme['ink_on_dark']};padding:44px 46px 40px;display:flex;flex-direction:column;justify-content:space-between;border-right:5px solid {theme['accent']}}}
.ov-mast{{display:flex;align-items:center;justify-content:space-between;gap:12px;padding-bottom:18px;border-bottom:1px solid {theme['navy_rule']}}}
.ov-issue{{font-family:{mono_stack};font-size:13.5px;font-weight:700;letter-spacing:0.06em;color:{theme['accent_dark_bg']};white-space:nowrap}}
.ov-eyebrow{{font-family:{mono_stack};font-size:15px;font-weight:700;letter-spacing:0.12em;color:{theme['accent_dark_bg']};margin-bottom:12px}}
.ov-title{{font-family:{serif_stack};font-size:40px;line-height:1.18;font-weight:700;color:{theme['ink_on_dark']}}}
.ov-sub{{font-size:19px;line-height:1.45;color:{theme['ink_on_dark_muted']};margin-top:14px}}
.ov-kpis{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;padding:20px 0;border-top:1px solid {theme['navy_rule']};border-bottom:1px solid {theme['navy_rule']}}}
.ov-kpi-val{{font-size:32px;font-weight:700;color:{theme['ink_on_dark']};font-variant-numeric:tabular-nums}}
.ov-kpi-lbl{{font-size:14.5px;font-weight:700;color:{theme['accent_dark_bg']};margin-top:4px}}
.ov-right{{padding:38px 44px 32px;display:flex;flex-direction:column;gap:22px}}
.ov-right-head{{display:flex;align-items:center;justify-content:space-between;padding-bottom:14px;border-bottom:2px solid {theme['navy_deep']}}}
.ov-right-lbl{{font-family:{mono_stack};font-size:16px;font-weight:700;letter-spacing:0.12em;color:{theme['navy_deep']}}}
.ov-right-badge{{font-family:{mono_stack};font-size:14.5px;font-weight:700;color:{theme['accent_text']};background:{theme['accent_soft']};padding:5px 12px;border-radius:3px}}
.ov-charts{{display:grid;grid-template-columns:1fr 1fr;gap:20px;flex:1;min-height:0}}
.ov-chart-box{{background:{theme['surface']};border:1px solid {theme['border']};border-radius:4px;padding:18px 20px 14px;display:flex;flex-direction:column;gap:8px}}
.ov-chart-ex{{font-family:{mono_stack};font-size:13.5px;font-weight:700;color:{theme['accent_text']};letter-spacing:0.08em}}
.ov-chart-t{{font-size:18.5px;font-weight:700;color:{theme['ink_primary']};line-height:1.25}}
.ov-mini-svg{{width:100%;height:auto;flex:1}}
.ov-chart-src{{font-size:13.5px;color:{theme['ink_muted']};font-weight:600;border-top:1px solid {theme['border']};padding-top:8px}}
.ov-insights{{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}}
.ov-ins-card{{background:{theme['surface']};border:1px solid {theme['border']};border-top:4px solid {theme['navy_deep']};border-radius:4px;padding:16px 18px}}
.ov-ins-top{{display:flex;align-items:baseline;justify-content:space-between;margin-bottom:6px}}
.ov-ins-num{{font-family:{mono_stack};font-size:15px;font-weight:700;color:{theme['ink_muted']}}}
.ov-ins-met{{font-size:22px;font-weight:700;color:{theme['accent_text']};font-variant-numeric:tabular-nums}}
.ov-ins-head{{font-size:16.5px;font-weight:700;color:{theme['ink_primary']};line-height:1.3}}
.ov-foot{{display:flex;align-items:center;justify-content:space-between;font-size:14.5px;color:{theme['ink_muted']};font-weight:600;padding-top:10px;border-top:1px solid {theme['border_strong']}}}
"""


# ---------------------------------------------------------------- Slide Builders

def _dark_geo_svg(theme: dict[str, str]) -> str:
    c = theme["accent_dark_bg"]
    r = theme["navy_rule"]
    return (
        f'<svg xmlns="{SVG_NS}" viewBox="0 0 440 440" class="dark-geo" aria-hidden="true">'
        f'<line x1="120" y1="0" x2="120" y2="440" stroke="{r}" stroke-width="1"/>'
        f'<line x1="260" y1="0" x2="260" y2="440" stroke="{r}" stroke-width="1"/>'
        f'<line x1="380" y1="0" x2="380" y2="440" stroke="{r}" stroke-width="1"/>'
        f'<line x1="0" y1="110" x2="440" y2="110" stroke="{r}" stroke-width="1"/>'
        f'<line x1="0" y1="240" x2="440" y2="240" stroke="{r}" stroke-width="1"/>'
        f'<rect x="260" y="110" width="120" height="130" fill="{c}" opacity="0.14"/>'
        f'<circle cx="260" cy="110" r="4" fill="{c}"/>'
        f'<circle cx="380" cy="240" r="4" fill="{c}"/>'
        f"</svg>"
    )


def _interior_header(exhibit_tag: str, series_label: str, page_num: int, total_pages: int) -> str:
    return (
        '<header class="top-band">'
        f'<div class="band-left"><span class="band-exhibit" data-t="exhibit">{_esc(exhibit_tag)}</span>'
        f'<span class="band-sep">|</span><span class="band-series">{_esc(series_label)}</span></div>'
        f'<div class="band-page" data-t="page-num">{page_num:02d} / {total_pages:02d}</div>'
        "</header>"
    )


def _interior_footer(source_line: str, org_label: str) -> str:
    return (
        '<footer class="slide-footer">'
        f'<div class="foot-source" data-t="source">{_esc(source_line)}</div>'
        f'<div class="foot-brand" data-t="brand">{_esc(org_label)}</div>'
        "</footer>"
    )


def _build_linkedin_post(
    brief: dict[str, Any],
    slides_meta: list[dict[str, Any]],
    sources_list: list[dict[str, str]],
    ui: dict[str, str],
    limits: dict[str, Any],
) -> tuple[str, dict[str, Any]]:
    post = brief.get("post") or {}
    cover = brief.get("cover") or {}
    closing = brief.get("closing") or {}
    hook1 = str(post.get("hook_line_1") or cover.get("title") or "").strip()
    hook2 = str(post.get("hook_line_2") or cover.get("subtitle") or "").strip()
    bullets = [str(b).strip() for b in (post.get("body_bullets") or []) if str(b).strip()]
    if not bullets:
        for ins in (brief.get("summary", {}).get("insights") or [])[:3]:
            bullets.append(f"{ins.get('metric', '')} — {ins.get('headline', '')}".strip(" —"))
    question = str(post.get("closing_question") or closing.get("title") or "").strip()
    raw_tags = [str(t).strip() for t in (post.get("hashtags") or []) if str(t).strip()]
    hashtags = [t if t.startswith("#") else "#" + t for t in raw_tags]
    if not (limits["min_hashtags"] <= len(hashtags) <= limits["max_hashtags"]):
        raise InsightValidationError(
            "invalid_hashtags",
            f"post.hashtags must contain {limits['min_hashtags']}–{limits['max_hashtags']} hashtags; got {len(hashtags)}.",
        )
    for ht in hashtags:
        if not HASHTAG_RE.fullmatch(ht):
            raise InsightValidationError("invalid_hashtags", f"Invalid hashtag format: `{ht}`.")

    fold_hook = f"{hook1}\n{hook2}" if hook2 else hook1
    if len(fold_hook) > int(limits["fold_hook_max_chars"]):
        raise InsightValidationError(
            "hook_too_long",
            f"Above-the-fold hook is {len(fold_hook)} chars (max {limits['fold_hook_max_chars']}). Tighten hook_line_1/hook_line_2.",
        )

    post_lines = [hook1]
    if hook2:
        post_lines.append(hook2)
    post_lines.append("")
    for b in bullets:
        post_lines.append(f"- {b}")
    if question:
        post_lines += ["", question]
    post_lines += ["", " ".join(hashtags)]
    post_body = "\n".join(post_lines).strip()

    if len(post_body) > int(limits["post_max_chars"]):
        raise InsightValidationError(
            "post_too_long",
            f"LinkedIn post copy is {len(post_body)} chars (max {limits['post_max_chars']}).",
        )

    doc_title = str(post.get("document_title") or cover.get("title") or "").strip()
    if len(doc_title) > 72:
        doc_title = doc_title[:69].rstrip() + "..."

    alt_lines: list[str] = []
    for sm in slides_meta:
        alt = sm["alt"]
        alt_lines.append(f"- {ui['slide_word']} {sm['index']:02d} ({sm['kind']}): {alt}")

    src_lines = [f"- [{s['id']}] {s['name']} ({s['year']}{(' · ' + s['sample_n']) if s.get('sample_n') else ''})" for s in sources_list]

    md = "\n".join([
        f"# {ui['post_heading']}",
        "",
        f"> {ui['manual_post_note']}",
        "",
        f"**{ui['doc_title_label']}:** {doc_title}",
        "",
        f"## {ui['hook_heading']} ({len(fold_hook)} chars)",
        "",
        fold_hook,
        "",
        f"## {ui['post_heading']} ({len(post_body)} / {limits['post_max_chars']} chars)",
        "",
        post_body,
        "",
        f"## {ui['hashtags_heading']}",
        "",
        " ".join(hashtags),
        "",
        f"## {ui['alt_heading']}",
        "",
        *alt_lines,
        "",
        f"## {ui['sources_heading']}",
        "",
        *src_lines,
        "",
    ])

    metrics = {
        "document_title": doc_title,
        "fold_hook_chars": len(fold_hook),
        "post_chars": len(post_body),
        "hashtag_count": len(hashtags),
        "hashtags": hashtags,
        "alt_count": len(slides_meta),
    }
    return md, metrics


# ---------------------------------------------------------------- Main Pure Entry

def assemble_corporate_navy_carousel(
    payload: dict[str, Any],
    style_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Assemble all Corporate Navy LinkedIn Carousel HTML+SVG slides, 16:9 overview, post copy & audit."""
    if not isinstance(payload, dict):
        raise InsightValidationError("invalid_brief", "Brief payload must be a JSON object.")

    cfg = style_config if isinstance(style_config, dict) and "themes" in style_config else DEFAULT_STYLE_CONFIG
    limits = dict(DEFAULT_STYLE_CONFIG["limits"])
    limits.update(cfg.get("limits") or {})

    lang = str(payload.get("lang") or "en").strip().lower()
    if lang not in SUPPORTED_LANGS:
        raise InsightValidationError("invalid_lang", f"Unsupported lang `{lang}`; choose from {', '.join(SUPPORTED_LANGS)}.")
    ui = UI_STRINGS[lang]

    theme_name = str(payload.get("theme") or "corporate-navy").strip().lower()
    if theme_name not in cfg["themes"]:
        raise InsightValidationError("invalid_theme", f"Unsupported theme `{theme_name}`; choose from {', '.join(THEME_NAMES)}.")
    theme = cfg["themes"][theme_name]

    size = str(payload.get("size") or "4x5").strip().lower()
    if size not in SUPPORTED_SIZES:
        raise InsightValidationError("invalid_size", f"Unsupported size `{size}`; choose from {', '.join(SUPPORTED_SIZES)}.")
    size_spec = cfg["sizes"][size]
    compact = size == "1x1"

    slug = re.sub(r"[^a-z0-9-]+", "-", str(payload.get("slug") or "industry-insight-carousel").lower()).strip("-") or "industry-insight-carousel"
    series_label = str(payload.get("series_label") or "INDUSTRY INSIGHT BRIEFING").strip()
    issue = str(payload.get("issue") or "2026 EDITION").strip()
    org_name = str(payload.get("organization") or payload.get("author", {}).get("org") or "").strip()
    author = payload.get("author") or {}
    author_name = str(author.get("name") or "").strip()
    author_role = str(author.get("role") or "").strip()
    if not author_name:
        raise InsightValidationError("missing_author", "Brief must include `author.name`.")

    assets_flags = payload.get("assets") or {}
    has_org_logo = bool(assets_flags.get("has_org_logo"))
    has_author_avatar = bool(assets_flags.get("has_author_avatar"))
    asset_slots: list[str] = []
    if has_org_logo:
        asset_slots.append("org_logo")
    if has_author_avatar:
        asset_slots.append("author_avatar")

    # 1. Resolve & validate sources registry
    source_registry = _resolve_sources(payload)

    # 2. Validate slide structure & count (6–10 pages)
    cover = payload.get("cover") or {}
    summary = payload.get("summary") or {}
    charts = payload.get("charts") or []
    actions = payload.get("actions") or {}
    closing = payload.get("closing") or {}

    if not str(cover.get("title") or "").strip():
        raise InsightValidationError("missing_cover_title", "Brief must include `cover.title`.")
    if not isinstance(charts, list) or not (int(limits["min_charts"]) <= len(charts) <= int(limits["max_charts"])):
        raise InsightValidationError(
            "invalid_chart_count",
            f"Brief must include {limits['min_charts']}–{limits['max_charts']} chart slides; got {len(charts) if isinstance(charts, list) else 0}.",
        )
    total_pages = 4 + len(charts)  # cover + summary + charts + actions + closing = 4 + len(charts)
    if not (int(limits["min_slides"]) <= total_pages <= int(limits["max_slides"])):
        raise InsightValidationError(
            "invalid_slide_count",
            f"Total slide count must be {limits['min_slides']}–{limits['max_slides']}; got {total_pages}.",
        )

    summary_insights = summary.get("insights") or []
    if not isinstance(summary_insights, list) or not (2 <= len(summary_insights) <= 4):
        raise InsightValidationError("invalid_summary", "summary.insights must contain 2–4 core insight items.")

    action_items = actions.get("items") or []
    if not isinstance(action_items, list) or not (2 <= len(action_items) <= 4):
        raise InsightValidationError("invalid_actions", "actions.items must contain 2–4 actionable items.")

    # 3. Copy policy check across user text
    policy_texts = [
        str(cover.get("title") or ""), str(cover.get("subtitle") or ""),
        str(summary.get("title") or ""), str(summary.get("thesis") or ""),
        str(closing.get("title") or ""), str(closing.get("prompt") or ""),
        str((payload.get("post") or {}).get("hook_line_1") or ""),
        str((payload.get("post") or {}).get("hook_line_2") or ""),
        str((payload.get("post") or {}).get("closing_question") or ""),
    ]
    for ch in charts:
        policy_texts += [str(ch.get("title") or ""), str(ch.get("takeaway") or "")]
    policy_issues = _check_copy_policy(policy_texts, lang)
    if policy_issues:
        raise InsightValidationError("policy_violation", "; ".join(policy_issues))

    # 4. Build slides HTML
    slides_out: list[dict[str, Any]] = []
    slides_meta: list[dict[str, Any]] = []
    arithmetic_checks: list[dict[str, Any]] = []
    chart_source_checks: list[dict[str, Any]] = []
    used_sources: dict[str, dict[str, str]] = {}
    size_cls = f"size-{size}"
    safe_attr = " ".join(str(x) for x in size_spec["safe"])
    org_foot = org_name or author_name

    # --- Slide 1: Cover ---
    cover_metrics = (cover.get("metrics") or [])[:3]
    logo_html = '<img class="org-logo" data-asset-id="org_logo" alt="Organization logo"/>' if has_org_logo else ""
    avatar_html = f'<img class="author-avatar" data-asset-id="author_avatar" alt="{_esc(author_name)}"/>' if has_author_avatar else ""
    metrics_html = "".join(
        '<div class="cover-stat">'
        f'<div class="cover-stat-val" data-t="c-val-{i}">{_esc(m.get("value", ""))}</div>'
        f'<div class="cover-stat-lbl" data-t="c-lbl-{i}">{_esc(m.get("label", ""))}</div>'
        f'<div class="cover-stat-note">{_esc(m.get("note", ""))}</div>'
        "</div>"
        for i, m in enumerate(cover_metrics)
    )
    sample_tag = str(payload.get("sample_notice") or "").strip()
    eyebrow_txt = str(cover.get("eyebrow") or series_label).strip()
    if sample_tag and sample_tag.lower() not in eyebrow_txt.lower():
        eyebrow_txt = f"{eyebrow_txt} · {sample_tag}"

    cover_html = (
        f'<section class="slide slide-dark {size_cls}" data-slide="01" data-kind="cover" '
        f'data-w="{size_spec["width"]}" data-h="{size_spec["height"]}" data-safe="{safe_attr}">'
        '<div class="dark-top-rule"></div>'
        f'{_dark_geo_svg(theme)}'
        '<div class="cover-inner">'
        '<div class="cover-mast">'
        f'<div class="brand-lockup">{logo_html}<span class="mast-org" data-t="org">{_esc(org_foot)}</span></div>'
        f'<span class="mast-issue" data-t="issue">{_esc(issue)}</span>'
        "</div>"
        '<div class="cover-body">'
        f'<div class="cover-eyebrow" data-t="eyebrow">{_esc(eyebrow_txt)}</div>'
        f'<h1 class="cover-title" data-t="title">{_esc(cover.get("title"))}</h1>'
        f'<p class="cover-sub" data-t="subtitle">{_esc(cover.get("subtitle", ""))}</p>'
        f'<div class="cover-metrics">{metrics_html}</div>'
        "</div>"
        '<div class="cover-footer">'
        f'<div class="author-block">{avatar_html}<div>'
        f'<div class="author-name" data-t="author">{_esc(author_name)}</div>'
        f'<div class="author-role">{_esc(author_role)}</div>'
        "</div></div>"
        f'<div class="swipe-badge">{_esc(ui["swipe_cue"])} \u2192</div>'
        "</div></div></section>"
    )
    cover_alt = f"Cover: {str(cover.get('title') or '').strip()}"[: int(limits["alt_max_chars"])]
    slides_out.append({"index": 1, "kind": "cover", "title": str(cover.get("title")), "html": cover_html})
    slides_meta.append({"index": 1, "kind": "cover", "alt": cover_alt})

    # --- Slide 2: Executive Summary ---
    sum_src = _source_for_slide(summary, source_registry, "summary")
    used_sources[sum_src["id"]] = sum_src
    ins_cards = "".join(
        '<div class="insight-card">'
        f'<div class="insight-num" data-t="ins-n-{i}">{_esc(ins.get("num") or f"{i + 1:02d}")}</div>'
        '<div>'
        f'<div class="insight-tag">{_esc(ins.get("tag", ""))}</div>'
        f'<div class="insight-head" data-t="ins-h-{i}">{_esc(ins.get("headline", ""))}</div>'
        f'<div class="insight-detail" data-t="ins-d-{i}">{_esc(ins.get("detail", ""))}</div>'
        "</div>"
        f'<div class="insight-metric" data-t="ins-m-{i}">{_esc(ins.get("metric", ""))}</div>'
        "</div>"
        for i, ins in enumerate(summary_insights[:3])
    )
    sum_html = (
        f'<section class="slide {size_cls}" data-slide="02" data-kind="summary" '
        f'data-w="{size_spec["width"]}" data-h="{size_spec["height"]}" data-safe="{safe_attr}">'
        f'{_interior_header(str(summary.get("eyebrow") or ui["exec_summary"]), series_label, 2, total_pages)}'
        '<div class="slide-main">'
        f'<div><h2 class="slide-title" data-t="title">{_esc(summary.get("title", ui["exec_summary"]))}</h2></div>'
        f'<div class="thesis-box"><p class="thesis-text" data-t="thesis">{_esc(summary.get("thesis", ""))}</p></div>'
        f'<div class="insight-stack">{ins_cards}</div>'
        "</div>"
        f'{_interior_footer(_format_source_line(sum_src, ui), org_foot)}'
        "</section>"
    )
    sum_alt = f"Executive Summary: {str(summary.get('title') or '').strip()}"[: int(limits["alt_max_chars"])]
    slides_out.append({"index": 2, "kind": "summary", "title": str(summary.get("title", "")), "html": sum_html})
    slides_meta.append({"index": 2, "kind": "summary", "alt": sum_alt})

    # --- Slides 3..N-2: Chart Insight Slides ---
    for c_idx, ch in enumerate(charts):
        page_num = 3 + c_idx
        where = f"charts[{c_idx}]"
        kind = str(ch.get("kind") or "").strip().lower()
        if kind not in CHART_KINDS:
            raise InsightValidationError("invalid_chart_kind", f"{where}: kind `{kind}` not in {', '.join(CHART_KINDS)}.")
        unit = str(ch.get("unit") or "").strip()
        if not unit:
            raise InsightValidationError("missing_unit", f"{where}: every chart slide must declare a non-empty `unit`.")
        src = _source_for_slide(ch, source_registry, where)
        used_sources[src["id"]] = src
        src_line = _format_source_line(src, ui)
        chart_source_checks.append({
            "slide": page_num,
            "exhibit": str(ch.get("exhibit") or f"EXHIBIT {c_idx + 1:02d}"),
            "kind": kind,
            "unit": unit,
            "source_id": src["id"],
            "source_name": src["name"],
            "year": src["year"],
            "status": "verified",
        })

        if kind == "grouped_bar":
            viz_html = _svg_grouped_bar(ch, theme, compact, arithmetic_checks, where)
        elif kind == "trend_line":
            viz_html = _svg_trend_line(ch, theme, compact, arithmetic_checks, where)
        elif kind == "share_hbar":
            viz_html = _svg_share_hbar(ch, theme, compact, arithmetic_checks, where, ui)
        else:
            subtype = str(ch.get("subtype") or ("matrix" if ch.get("rows") else "quadrant")).strip().lower()
            viz_html = _html_matrix(ch, theme, where) if subtype == "matrix" else _svg_quadrant(ch, theme, compact, where)

        exhibit_tag = str(ch.get("exhibit") or f"EXHIBIT {c_idx + 1:02d}")
        unit_badge = f"{ui['unit_label']}: {unit}" if unit.lower() != "mixed" else f"{ui['unit_label']}: BENCHMARK"
        takeaway = str(ch.get("takeaway") or "").strip()
        takeaway_html = (
            '<div class="takeaway-box">'
            f'<div class="takeaway-lbl">{_esc(ui["takeaway"])}</div>'
            f'<div class="takeaway-txt" data-t="takeaway">{_esc(takeaway)}</div>'
            "</div>"
            if takeaway else ""
        )
        ch_html = (
            f'<section class="slide {size_cls}" data-slide="{page_num:02d}" data-kind="chart-{_esc(kind)}" '
            f'data-w="{size_spec["width"]}" data-h="{size_spec["height"]}" data-safe="{safe_attr}">'
            f'{_interior_header(exhibit_tag, series_label, page_num, total_pages)}'
            '<div class="slide-main">'
            '<div class="head-row"><div>'
            f'<h2 class="slide-title" data-t="title">{_esc(ch.get("title", ""))}</h2>'
            f'<p class="slide-sub" data-t="subtitle">{_esc(ch.get("subtitle", ""))}</p>'
            f'</div><div class="unit-pill" data-t="unit">{_esc(unit_badge)}</div></div>'
            f'<div class="chart-card">{viz_html}</div>'
            f'{takeaway_html}'
            "</div>"
            f'{_interior_footer(src_line, org_foot)}'
            "</section>"
        )
        ch_alt = f"{exhibit_tag} ({kind}): {str(ch.get('title') or '').strip()} ({src['name']}, {src['year']})"[: int(limits["alt_max_chars"])]
        slides_out.append({"index": page_num, "kind": f"chart-{kind}", "title": str(ch.get("title", "")), "html": ch_html})
        slides_meta.append({"index": page_num, "kind": f"chart-{kind}", "alt": ch_alt})

    # --- Slide N-1: Action Plan ---
    act_page = total_pages - 1
    act_src = _source_for_slide(actions, source_registry, "actions") if (actions.get("source_id") or actions.get("source")) else sum_src
    used_sources[act_src["id"]] = act_src
    act_cards = "".join(
        '<div class="action-card">'
        '<div class="action-top">'
        f'<span class="action-pri">{_esc(a.get("priority") or f"PRIORITY {i + 1:02d}")}</span>'
        f'<span class="action-owner">{_esc(a.get("owner", ""))}</span>'
        "</div>"
        f'<div class="action-title" data-t="act-t-{i}">{_esc(a.get("title", ""))}</div>'
        f'<div class="action-detail" data-t="act-d-{i}">{_esc(a.get("detail", ""))}</div>'
        + (f'<div class="action-target">{_esc(a.get("target"))}</div>' if a.get("target") else "")
        + "</div>"
        for i, a in enumerate(action_items[:4])
    )
    act_html = (
        f'<section class="slide {size_cls}" data-slide="{act_page:02d}" data-kind="actions" '
        f'data-w="{size_spec["width"]}" data-h="{size_spec["height"]}" data-safe="{safe_attr}">'
        f'{_interior_header(str(actions.get("eyebrow") or ui["actions"]), series_label, act_page, total_pages)}'
        '<div class="slide-main">'
        '<div>'
        f'<h2 class="slide-title" data-t="title">{_esc(actions.get("title", ui["actions"]))}</h2>'
        f'<p class="slide-sub" data-t="subtitle">{_esc(actions.get("subtitle", ""))}</p>'
        "</div>"
        f'<div class="action-list">{act_cards}</div>'
        "</div>"
        f'{_interior_footer(_format_source_line(act_src, ui), org_foot)}'
        "</section>"
    )
    act_alt = f"Actions: {str(actions.get('title') or '').strip()}"[: int(limits["alt_max_chars"])]
    slides_out.append({"index": act_page, "kind": "actions", "title": str(actions.get("title", "")), "html": act_html})
    slides_meta.append({"index": act_page, "kind": "actions", "alt": act_alt})

    # --- Slide N: Closing & Complete Sources Compendium ---
    all_sources_ordered = list(source_registry.values())
    src_items_html = "".join(
        '<div class="closing-src-item">'
        f'<span class="closing-src-id">[{_esc(s["id"])}]</span>'
        f'{_esc(s["name"])} ({_esc(s["year"])}{(" · " + _esc(s["sample_n"])) if s.get("sample_n") else ""})'
        "</div>"
        for s in all_sources_ordered
    )
    close_html = (
        f'<section class="slide slide-dark {size_cls}" data-slide="{total_pages:02d}" data-kind="closing" '
        f'data-w="{size_spec["width"]}" data-h="{size_spec["height"]}" data-safe="{safe_attr}">'
        '<div class="dark-top-rule"></div>'
        f'{_dark_geo_svg(theme)}'
        '<div class="closing-inner">'
        '<div class="cover-mast">'
        f'<div class="brand-lockup">{logo_html}<span class="mast-org">{_esc(org_foot)}</span></div>'
        f'<span class="mast-issue">{total_pages:02d} / {total_pages:02d} · {_esc(issue)}</span>'
        "</div>"
        '<div class="closing-q-card">'
        f'<div class="cover-eyebrow">{_esc(closing.get("eyebrow") or ui["closing"])}</div>'
        f'<h2 class="closing-q" data-t="title">{_esc(closing.get("title", ""))}</h2>'
        f'<p class="closing-prompt" data-t="prompt">{_esc(closing.get("prompt", ""))}</p>'
        "</div>"
        '<div class="closing-sources">'
        f'<div class="closing-src-head">{_esc(ui["sources_heading"])}</div>'
        f'{src_items_html}'
        "</div>"
        '<div class="cover-footer">'
        f'<div class="author-block">{avatar_html}<div>'
        f'<div class="author-name">{_esc(author_name)}</div>'
        f'<div class="author-role">{_esc(author_role)}{(" · " + _esc(author.get("handle"))) if author.get("handle") else ""}</div>'
        "</div></div>"
        f'<div class="closing-note">{_esc(closing.get("cta_note", ""))}</div>'
        "</div></div></section>"
    )
    close_alt = f"Closing & Sources: {str(closing.get('title') or '').strip()}"[: int(limits["alt_max_chars"])]
    slides_out.append({"index": total_pages, "kind": "closing", "title": str(closing.get("title", "")), "html": close_html})
    slides_meta.append({"index": total_pages, "kind": "closing", "alt": close_alt})

    # --- 16:9 Executive Summary Overview (1600x900) ---
    ov_spec = cfg.get("overview") or DEFAULT_STYLE_CONFIG["overview"]
    ov_safe = " ".join(str(x) for x in ov_spec["safe"])
    ov_kpis_html = "".join(
        f'<div><div class="ov-kpi-val">{_esc(m.get("value", ""))}</div><div class="ov-kpi-lbl">{_esc(m.get("label", ""))}</div></div>'
        for m in cover_metrics[:3]
    )
    ov_chart_boxes: list[str] = []
    for ci, ch in enumerate(charts[:2]):
        c_src = _source_for_slide(ch, source_registry, f"overview.charts[{ci}]")
        mini_svg = _render_mini_chart_svg(ch, theme, f"overview.charts[{ci}]")
        ov_chart_boxes.append(
            '<div class="ov-chart-box">'
            f'<div class="ov-chart-ex">{_esc(ch.get("exhibit") or f"EXHIBIT {ci + 1:02d}")}</div>'
            f'<div class="ov-chart-t" data-t="ov-ct-{ci}">{_esc(ch.get("title", ""))}</div>'
            f'{mini_svg}'
            f'<div class="ov-chart-src">{_esc(_format_source_line(c_src, ui))}</div>'
            "</div>"
        )
    ov_ins_html = "".join(
        '<div class="ov-ins-card">'
        f'<div class="ov-ins-top"><span class="ov-ins-num">{_esc(ins.get("num") or f"{i + 1:02d}")}</span>'
        f'<span class="ov-ins-met">{_esc(ins.get("metric", ""))}</span></div>'
        f'<div class="ov-ins-head" data-t="ov-ih-{i}">{_esc(ins.get("headline", ""))}</div>'
        "</div>"
        for i, ins in enumerate(summary_insights[:3])
    )
    ov_src_summary = " | ".join(f"{s['name']} ({s['year']})" for s in all_sources_ordered[:2])
    overview_html = (
        f'<section class="overview" data-slide="overview-16x9" data-kind="overview" '
        f'data-w="{ov_spec["width"]}" data-h="{ov_spec["height"]}" data-safe="{ov_safe}">'
        '<div class="ov-left">'
        f'<div class="ov-mast"><div class="brand-lockup">{logo_html}<span class="mast-org">{_esc(org_foot)}</span></div>'
        f'<span class="ov-issue">{_esc(issue)}</span></div>'
        '<div>'
        f'<div class="ov-eyebrow">{_esc(ui["overview_label"])}</div>'
        f'<h1 class="ov-title" data-t="ov-title">{_esc(cover.get("title"))}</h1>'
        f'<p class="ov-sub" data-t="ov-sub">{_esc(cover.get("subtitle", ""))}</p>'
        "</div>"
        f'<div class="ov-kpis">{ov_kpis_html}</div>'
        f'<div class="author-block">{avatar_html}<div><div class="author-name">{_esc(author_name)}</div>'
        f'<div class="author-role">{_esc(author_role)}</div></div></div>'
        "</div>"
        '<div class="ov-right">'
        f'<div class="ov-right-head"><span class="ov-right-lbl">{_esc(ui["key_findings"])}</span>'
        f'<span class="ov-right-badge">{total_pages} SLIDES · {size.replace("x", ":")} PDF</span></div>'
        f'<div class="ov-charts">{"".join(ov_chart_boxes)}</div>'
        f'<div class="ov-insights">{ov_ins_html}</div>'
        f'<div class="ov-foot"><span>{_esc(ui["source_prefix"])}: {_esc(ov_src_summary)}</span><span>{_esc(series_label)}</span></div>'
        "</div></section>"
    )

    # 5. LinkedIn post copy + audit ledger
    post_md, post_metrics = _build_linkedin_post(payload, slides_meta, all_sources_ordered, ui, limits)
    css = _build_css(theme, lang, size)

    audit = {
        "slug": slug,
        "lang": lang,
        "theme": theme_name,
        "size": size,
        "slide_count": total_pages,
        "chart_count": len(charts),
        "all_charts_sourced": all(c["status"] == "verified" for c in chart_source_checks),
        "sources_registered": len(all_sources_ordered),
        "chart_sources": chart_source_checks,
        "arithmetic_checks": arithmetic_checks,
        "post_metrics": post_metrics,
        "policy_violations": [],
        "asset_slots": asset_slots,
    }

    return {
        "meta": {
            "slug": slug,
            "lang": lang,
            "theme": theme_name,
            "size": size,
            "width": int(size_spec["width"]),
            "height": int(size_spec["height"]),
            "overview_width": int(ov_spec["width"]),
            "overview_height": int(ov_spec["height"]),
            "page_count": total_pages,
            "document_title": post_metrics["document_title"],
            "author_name": author_name,
            "asset_slots": asset_slots,
        },
        "css": css,
        "slides": slides_out,
        "overview_html": overview_html,
        "linkedin_post_md": post_md,
        "audit": audit,
    }


# ---------------------------------------------------------------- Deterministic Golden Snapshots

def _golden_case_en_4x5() -> dict[str, Any]:
    return {
        "slug": "enterprise-cloud-automation-2026",
        "lang": "en",
        "theme": "corporate-navy",
        "size": "4x5",
        "sample_notice": "Fictional Sample Benchmark",
        "series_label": "ENTERPRISE INFRASTRUCTURE BRIEFING",
        "issue": "Q2 2026 · VOL. 04",
        "organization": "Northbridge Research (Sample)",
        "author": {
            "name": "Elena Vance",
            "role": "Principal Cloud Economics Analyst",
            "org": "Northbridge Research (Sample)",
            "handle": "linkedin.com/in/elena-vance-sample",
        },
        "assets": {"has_org_logo": False, "has_author_avatar": False},
        "sources": [
            {"id": "S1", "name": "Northbridge Cloud & FinOps Survey (Fictional Sample)", "year": "2026", "sample_n": "n = 640 CIOs"},
            {"id": "S2", "name": "Northbridge Telemetry Benchmark Index (Fictional Sample)", "year": "2024-2026", "sample_n": "1.2B workloads"},
            {"id": "S3", "name": "Northbridge Infrastructure Waste Audit (Fictional Sample)", "year": "2026", "sample_n": "180 clusters"},
            {"id": "S4", "name": "Northbridge Enterprise Maturity Matrix (Fictional Sample)", "year": "2026", "sample_n": "4 tiers"},
        ],
        "cover": {
            "eyebrow": "2026 BENCHMARK BRIEFING",
            "title": "Automated FinOps Cuts Enterprise Unit Compute Cost by 27.4%",
            "subtitle": "Benchmarking 640 enterprises shows why continuous policy guardrails outperform quarterly manual cloud reviews.",
            "metrics": [
                {"label": "Unit Cost Drop", "value": "\u221227.4%", "note": "Automated cohorts"},
                {"label": "Policy Adoption", "value": "68%", "note": "+24 pp vs 2024"},
                {"label": "Median Payback", "value": "4.6 mo", "note": "Top-quartile teams"},
            ],
        },
        "summary": {
            "title": "Three structural shifts define 2026 cloud economics",
            "thesis": "Enterprises combining live telemetry with automated rightsizing capture 2.8x higher net savings than teams relying on periodic budget audits.",
            "source_id": "S1",
            "insights": [
                {"num": "01", "tag": "AUTOMATION", "metric": "+24 pp", "headline": "Continuous FinOps adoption crossed two-thirds", "detail": "Automated rightsizing rose from 44% in 2024 to 68% in 2026 across surveyed enterprises."},
                {"num": "02", "tag": "COST CURVE", "metric": "\u221227.4%", "headline": "Guardrails compound savings every quarter", "detail": "Unit compute cost index dropped from 100.0 to 72.6 after auto-policy gates launched."},
                {"num": "03", "tag": "WASTE POOL", "metric": "61%", "headline": "Idle GPUs and staging dominate recoverable spend", "detail": "Two categories account for 61% of total budget recovery without touching production SLAs."},
            ],
        },
        "charts": [
            {
                "exhibit": "EXHIBIT 01",
                "kind": "grouped_bar",
                "title": "Automated FinOps adoption surged across every enterprise tier",
                "subtitle": "Share of organizations running continuous rightsizing policies (2024 vs 2026)",
                "unit": "%",
                "source_id": "S1",
                "takeaway": "Mid-market and regulated enterprises posted +26 pp and +22 pp gains, narrowing the gap with cloud-native leaders.",
                "series": [
                    {"name": "2024 Baseline", "role": "secondary"},
                    {"name": "2026 Current", "role": "primary"},
                ],
                "categories": [
                    {"label": "Cloud-Native", "values": [54, 78], "stated_delta": "+24", "delta_suffix": " pp", "focal": True},
                    {"label": "Mid-Market B2B", "values": [38, 64], "stated_delta": "+26", "delta_suffix": " pp"},
                    {"label": "Regulated Finance", "values": [41, 63], "stated_delta": "+22", "delta_suffix": " pp"},
                    {"label": "Global Industrial", "values": [31, 51], "stated_delta": "+20", "delta_suffix": " pp"},
                ],
            },
            {
                "exhibit": "EXHIBIT 02",
                "kind": "trend_line",
                "title": "Unit compute cost fell 27.4 points after policy gates went live",
                "subtitle": "Indexed cost per 1M workflow transactions (Q1 2024 = 100)",
                "unit": "index",
                "source_id": "S2",
                "takeaway": "Manual review teams plateaued near 91.5, whereas automated cohorts compounded reductions for six straight quarters.",
                "periods": ["Q1 24", "Q2 24", "Q3 24", "Q4 24", "Q2 25", "Q4 25", "Q2 26"],
                "milestone": {"period_index": 2, "label": "Auto-Policy Gate"},
                "series": [
                    {"name": "Automated FinOps", "role": "primary", "values": [100.0, 96.4, 89.2, 83.5, 77.4, 74.1, 72.6], "stated_delta": "-27.4"},
                    {"name": "Manual Quarterly", "role": "secondary", "values": [100.0, 98.8, 97.1, 95.4, 93.2, 92.1, 91.5], "stated_delta": "-8.5"},
                ],
            },
            {
                "exhibit": "EXHIBIT 03",
                "kind": "share_hbar",
                "mode": "share",
                "sum_to_100": True,
                "stated_total": 100,
                "title": "Idle GPUs and oversized staging form 61% of recoverable spend",
                "subtitle": "Share of total verified enterprise cloud savings pool",
                "unit": "%",
                "source_id": "S3",
                "takeaway": "Scheduling idle inference nodes and parking non-prod clusters recovers 61% of waste before core refactoring.",
                "items": [
                    {"label": "Idle GPU & Inference Nodes", "value": 34.0, "focal": True},
                    {"label": "Over-Provisioned Staging", "value": 27.0},
                    {"label": "Unattached Block Storage", "value": 18.0},
                    {"label": "Cross-Region Data Egress", "value": 12.0},
                    {"label": "Legacy License Overlap", "value": 9.0},
                ],
            },
            {
                "exhibit": "EXHIBIT 04",
                "kind": "quadrant_matrix",
                "subtype": "matrix",
                "title": "Top-quartile operators win on both savings yield and payback speed",
                "subtitle": "2026 operating benchmarks across enterprise FinOps maturity tiers",
                "unit": "mixed",
                "source_id": "S4",
                "takeaway": "Cost governance accelerates delivery: top-quartile teams automate 74% of remediation and recover investment in 4.6 months.",
                "columns": [
                    {"label": "Maturity Tier", "align": "left"},
                    {"label": "Net Savings", "align": "right", "bar": True, "max": 35},
                    {"label": "Auto-Remediation", "align": "right"},
                    {"label": "Payback (mo)", "align": "right"},
                ],
                "rows": [
                    {"cells": ["Top Quartile", "27.4%", "74%", "4.6"], "bar_value": 27.4, "focal": True},
                    {"cells": ["Upper Mid", "18.6%", "49%", "7.2"], "bar_value": 18.6},
                    {"cells": ["Industry Median", "11.2%", "26%", "11.5"], "bar_value": 11.2},
                    {"cells": ["Manual Ad-Hoc", "4.8%", "9%", "18.4"], "bar_value": 4.8},
                ],
            },
        ],
        "actions": {
            "title": "Four 90-day priorities for infrastructure leaders",
            "subtitle": "Sequenced from zero-disruption tagging to policy-enforced automation",
            "source_id": "S1",
            "items": [
                {"priority": "PRIORITY 01", "owner": "FINOPS · DAY 1-30", "title": "Enforce workload cost-center tagging at CI/CD", "detail": "Block untagged staging deployments before resources spin up.", "target": "Target: >= 95% spend attribution"},
                {"priority": "PRIORITY 02", "owner": "PLATFORM · DAY 15-45", "title": "Schedule idle GPU and dev cluster hibernation", "detail": "Auto-scale inference pools and pause off-hours staging environments.", "target": "Target: 18-24% immediate recovery"},
                {"priority": "PRIORITY 03", "owner": "ENGINEERING · DAY 30-75", "title": "Attach automated rightsizing PR templates", "detail": "Route weekly telemetry thresholds directly into team sprint queues.", "target": "Target: < 5 business days remediation"},
                {"priority": "PRIORITY 04", "owner": "CIO / CFO · DAY 60-90", "title": "Review unit economics per customer transaction", "detail": "Replace gross cloud bill tracking with unit margin KPIs.", "target": "Target: < 6 month tooling payback"},
            ],
        },
        "closing": {
            "title": "Where is your team finding the fastest cloud payback in 2026?",
            "prompt": "Share whether your largest gains come from GPU scheduling, staging hibernation, or automated rightsizing.",
            "cta_note": "Save this briefing for Q3 planning.",
        },
        "post": {
            "document_title": "2026 Enterprise Cloud FinOps & Automation Benchmark",
            "hook_line_1": "Cloud cost control has shifted from quarterly spreadsheets to automated guardrails.",
            "hook_line_2": "In our 2026 benchmark dataset, automated FinOps cut unit compute cost by 27.4%.",
            "body_bullets": [
                "68% of surveyed enterprises now run continuous rightsizing (+24 pp vs 2024).",
                "Idle GPU nodes (34%) and oversized staging (27%) make up 61% of recoverable spend.",
                "Top-quartile teams reach 4.6-month payback without slowing release velocity.",
            ],
            "closing_question": "Which workload tier holds the largest recoverable spend in your stack today?",
            "hashtags": ["#EnterpriseCloud", "#FinOps", "#CloudEconomics", "#PlatformEngineering"],
        },
    }


def _golden_case_zh_1x1_logo() -> dict[str, Any]:
    return {
        "slug": "zh-supply-chain-resilience-2026",
        "lang": "zh",
        "theme": "oxford-gold",
        "size": "1x1",
        "sample_notice": "虚构示例数据集",
        "series_label": "制造业供应链年度洞察",
        "issue": "2026 Q2 · 第 07 期",
        "organization": "明远产业研究院（示例）",
        "author": {
            "name": "陈致远",
            "role": "首席供应链与智能制造研究员",
            "org": "明远产业研究院（示例）",
            "handle": "linkedin.com/in/chen-zhiyuan-sample",
        },
        "assets": {"has_org_logo": True, "has_author_avatar": True},
        "sources": [
            {"id": "S1", "name": "明远亚太制造供应链基准调研（虚构示例）", "year": "2026", "sample_n": "n = 320 家企业"},
            {"id": "S2", "name": "明远库存周转追踪样本（虚构示例）", "year": "2024-2026", "sample_n": "8 大行业"},
        ],
        "cover": {
            "eyebrow": "2026 行业洞察报告",
            "title": "区域协同与预测补货将交付周期缩短 31.5%",
            "subtitle": "基于 320 家制造企业虚构基准样本，拆解库存结构优化与多源供应韧性的关键拐点。",
            "metrics": [
                {"label": "平均交付缩短", "value": "\u221231.5%", "note": "高韧性企业组"},
                {"label": "双源覆盖率", "value": "74%", "note": "较 2024 年 +21 pp"},
                {"label": "库存现金释放", "value": "16.8%", "note": "安全库存优化"},
            ],
        },
        "summary": {
            "title": "供应链竞争正从单点低价转向可预测交付",
            "thesis": "建立滚动需求预警与二级核心件双源备份的企业，在需求波动期订单履约率高出行业中位 19 个百分点。",
            "source_id": "S1",
            "insights": [
                {"num": "01", "tag": "双源韧性", "metric": "74%", "headline": "关键零部件双源布局成为标准配置", "detail": "核心物料双源覆盖率两年提升 21 个百分点。"},
                {"num": "02", "tag": "周期压缩", "metric": "\u221231.5%", "headline": "预测补货显著压缩在途与等待耗时", "detail": "端到端交付天数由 38 天降至 26 天。"},
                {"num": "03", "tag": "优先级矩阵", "metric": "3 项", "headline": "可视化看板与自动补货位于高回报象限", "detail": "投入产出比显著高于整厂 ERP 重构。"},
            ],
        },
        "charts": [
            {
                "exhibit": "图表 01",
                "kind": "grouped_bar",
                "title": "三大制造板块双源供应覆盖率均提升逾 18 个百分点",
                "subtitle": "核心部件具备两家以上合格供应商的企业占比（2024 vs 2026）",
                "unit": "%",
                "source_id": "S1",
                "takeaway": "汽车电子与精密装备领先全行业，区域近岸协作有效缓冲单点停产风险。",
                "series": [
                    {"name": "2024 基线", "role": "secondary"},
                    {"name": "2026 现状", "role": "primary"},
                ],
                "categories": [
                    {"label": "汽车电子", "values": [56, 79], "stated_delta": "+23", "delta_suffix": " pp", "focal": True},
                    {"label": "精密装备", "values": [51, 72], "stated_delta": "+21", "delta_suffix": " pp"},
                    {"label": "医疗器械", "values": [48, 67], "stated_delta": "+19", "delta_suffix": " pp"},
                ],
            },
            {
                "exhibit": "图表 02",
                "kind": "share_hbar",
                "mode": "share",
                "sum_to_100": True,
                "stated_total": 100,
                "title": "需求波动与清关衔接占延期归因的 63%",
                "subtitle": "制造订单履约延迟原因结构占比",
                "unit": "%",
                "source_id": "S2",
                "takeaway": "优先治理需求预测偏差与口岸协同，可消除超过六成的延期波动。",
                "items": [
                    {"label": "上游需求预测偏差", "value": 36, "focal": True},
                    {"label": "跨境清关与干线衔接", "value": 27},
                    {"label": "二级物料产能瓶颈", "value": 22},
                    {"label": "质检返工与排产变更", "value": 15},
                ],
            },
            {
                "exhibit": "图表 03",
                "kind": "quadrant_matrix",
                "subtype": "quadrant",
                "title": "动态安全库存与在途预警位于最高优先象限",
                "subtitle": "供应链数字化举措的实施可行性与履约提升象限评估",
                "unit": "pts",
                "source_id": "S1",
                "x_label": "实施可行性",
                "y_label": "履约与现金改善",
                "quadrants": ["长期重投入", "优先规模落地", "暂缓项目", "快速试点"],
                "takeaway": "先落地动态安全库存和在途预警，可在 12 周内兑现现金流改善。",
                "points": [
                    {"label": "动态安全库存", "x": 82, "y": 86, "focal": True},
                    {"label": "在途异常预警", "x": 76, "y": 74, "focal": True},
                    {"label": "二级物料双源", "x": 58, "y": 78},
                    {"label": "全厂ERP替换", "x": 24, "y": 66},
                    {"label": "人工周报汇总", "x": 74, "y": 26},
                ],
            },
        ],
        "actions": {
            "title": "制造运营负责人未来 90 天行动清单",
            "subtitle": "围绕关键物料可视化与现金周转分阶段落地",
            "source_id": "S1",
            "items": [
                {"priority": "优先 01", "owner": "计划部 · 1-30天", "title": "盘点前 20% 关键瓶颈物料并建立双源清单", "detail": "对单一来源且交期大于 21 天的物料启动认证。", "target": "目标：核心件双源覆盖 >= 75%"},
                {"priority": "优先 02", "owner": "IT/供应链 · 30-60天", "title": "上线在途节点与安全库存自动预警", "detail": "将干线延误信号提前 72 小时推送至排产看板。", "target": "目标：紧急空运成本下降 25%"},
                {"priority": "优先 03", "owner": "财务/运营 · 60-90天", "title": "按产品线复盘交付周期与资金占用", "detail": "将准时履约率与周转天数纳入月度经营例会。", "target": "目标：库存现金周转提升 15%"},
            ],
        },
        "closing": {
            "title": "今年您所在的制造团队最先升级哪一环供应链能力？",
            "prompt": "欢迎在评论区分享：是关键件双源备份、预测补货算法，还是跨境交付可视化？",
            "cta_note": "建议收藏，供季度产销协同复盘参考。",
        },
        "post": {
            "document_title": "2026 制造业供应链韧性与交付基准洞察",
            "hook_line_1": "2026 年制造业供应链的胜负手，已从单点压价转向可预测交付。",
            "hook_line_2": "虚构基准样本显示，双源协同与预测补货将交付周期缩短 31.5%。",
            "body_bullets": [
                "核心零部件双源覆盖率升至 74%，较 2024 年提升 21 个百分点。",
                "需求预测偏差（36%）与清关衔接（27%）占履约延期的 63%。",
                "动态安全库存与在途预警位于高回报、高可行性优先象限。",
            ],
            "closing_question": "您目前在产销协同中遇到最难压缩的时间损耗在哪个环节？",
            "hashtags": ["#供应链管理", "#智能制造", "#行业洞察", "#运营效率"],
        },
    }


def _golden_case_edge_negatives() -> dict[str, Any]:
    return {
        "slug": "slate-edge-negative-growth-2026",
        "lang": "en",
        "theme": "slate-executive",
        "size": "4x5",
        "sample_notice": "Fictional Edge Case Dataset",
        "series_label": "CAPITAL MARKETS MONITOR",
        "issue": "H1 2026 · EDGE SPEC",
        "organization": "Meridian Advisory (Sample)",
        "author": {
            "name": "Marcus Lindholm",
            "role": "Director of Sector Analytics",
            "org": "Meridian Advisory (Sample)",
        },
        "assets": {"has_org_logo": False, "has_author_avatar": False},
        "sources": [
            {"id": "S1", "name": "Meridian Sector Margin Tracker (Fictional Sample)", "year": "2025-2026", "sample_n": "n = 145 firms"},
            {"id": "S2", "name": "Meridian Net Retention Panel (Fictional Sample)", "year": "2026", "sample_n": "quarterly"},
        ],
        "cover": {
            "eyebrow": "SECTOR CONTRACTION & REBOUND",
            "title": "Legacy Licensing Shrank \u221214.25% While Usage Tiers Expanded +12.35%",
            "subtitle": "Stress-testing negative growth deltas, multi-decimal precision, and long multi-word category labels across enterprise software cohorts.",
            "metrics": [
                {"label": "Legacy YoY", "value": "\u221214.25%", "note": "Seat contraction"},
                {"label": "Usage Tier YoY", "value": "+12.35%", "note": "Net expansion"},
                {"label": "Spread", "value": "26.60 pp", "note": "Cohort divergence"},
            ],
        },
        "summary": {
            "title": "Revenue mix bifurcated sharply across legacy and consumption models",
            "thesis": "Negative expansion in fixed-seat licenses was fully offset only by vendors maintaining sub-1.5% monthly logo churn.",
            "source_id": "S1",
            "insights": [
                {"num": "01", "tag": "CONTRACTION", "metric": "\u221214.25%", "headline": "On-premise seat renewals contracted sharply", "detail": "Long-tail seat reductions outpaced price uplifts in H1 2026."},
                {"num": "02", "tag": "PRECISION", "metric": "+12.35%", "headline": "Usage-metered workloads maintained double-digit growth", "detail": "API and workflow automation billing expanded consistently."},
                {"num": "03", "tag": "BENCHMARK", "metric": "0.00%", "headline": "Median vendor hovered near flat net growth", "detail": "Clear zero-line discipline separates compounders from laggards."},
            ],
        },
        "charts": [
            {
                "exhibit": "EXHIBIT 01",
                "kind": "grouped_bar",
                "title": "YoY net revenue growth diverged across legacy and metered cohorts",
                "subtitle": "Annual percentage change across long-named enterprise software categories",
                "unit": "%",
                "source_id": "S1",
                "takeaway": "Negative growth bars anchor cleanly below the zero baseline with verified multi-decimal period deltas.",
                "series": [
                    {"name": "2025 YoY", "role": "secondary"},
                    {"name": "2026 YoY", "role": "primary"},
                ],
                "categories": [
                    {"label": "Consumption API & Workflow Metering", "values": [8.15, 12.35], "stated_delta": "+4.20", "delta_suffix": " pp", "focal": True},
                    {"label": "Hybrid Enterprise Platform Suites", "values": [4.50, 2.75], "stated_delta": "-1.75", "delta_suffix": " pp"},
                    {"label": "Legacy On-Premise Seat Licensing", "values": [-5.50, -14.25], "stated_delta": "-8.75", "delta_suffix": " pp"},
                ],
            },
            {
                "exhibit": "EXHIBIT 02",
                "kind": "trend_line",
                "title": "Quarterly net expansion crossed below zero for seat-only cohorts",
                "subtitle": "Net sequential growth rate (%)",
                "unit": "%",
                "source_id": "S2",
                "takeaway": "Divergence widened from Q3 2025 onward as enterprises consolidated redundant licenses.",
                "periods": ["Q1 25", "Q2 25", "Q3 25", "Q4 25", "Q1 26", "Q2 26"],
                "series": [
                    {"name": "Usage-Metered Leaders", "role": "primary", "values": [6.25, 7.80, 9.10, 10.45, 11.60, 12.35], "stated_delta": "+6.10"},
                    {"name": "Seat-Only Legacy", "role": "secondary", "values": [1.20, -0.85, -3.40, -6.90, -10.80, -14.25], "stated_delta": "-15.45"},
                ],
            },
        ],
        "actions": {
            "title": "Two pricing architecture actions for SaaS finance teams",
            "subtitle": "Mitigating seat compression with measurable value metrics",
            "source_id": "S1",
            "items": [
                {"priority": "PRIORITY 01", "owner": "PRICING · Q3", "title": "Introduce hybrid base-plus-usage commit tiers", "detail": "Anchor annual minimums while capturing automation volume upside.", "target": "Target: NRR >= 108%"},
                {"priority": "PRIORITY 02", "owner": "FINANCE · Q3", "title": "Track net contraction separately from logo churn", "detail": "Separate downsell pressure from competitive displacements in board reporting.", "target": "Target: Monthly variance < 0.5%"},
            ],
        },
        "closing": {
            "title": "How is your revenue team adapting pricing as seat counts flatten?",
            "prompt": "Share whether hybrid platform fees or pure usage tiers are working best in renewal talks.",
            "cta_note": "Benchmark edge-case sample.",
        },
        "post": {
            "document_title": "H1 2026 Software Growth Divergence: Legacy vs Metered",
            "hook_line_1": "Fixed-seat licensing contracted -14.25% while usage tiers grew +12.35%.",
            "hook_line_2": "A 26.6 pp spread now separates legacy renewals from metered workflows.",
            "body_bullets": [
                "Legacy seat-only cohorts crossed below zero in Q2 2025.",
                "Hybrid base-plus-usage pricing cushions renewal compression.",
            ],
            "closing_question": "Are your customers pushing harder for usage pricing in 2026 renewals?",
            "hashtags": ["#SaaSMetrics", "#PricingStrategy", "#B2BSoftware"],
        },
    }


def build_golden_snapshots(style_config: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return deterministic golden snapshot suite (3 representative + boundary cases)."""
    cases_spec = [
        ("en-4x5-corporate-navy-8p", _golden_case_en_4x5()),
        ("zh-1x1-oxford-gold-logo", _golden_case_zh_1x1_logo()),
        ("en-4x5-slate-edge-negatives", _golden_case_edge_negatives()),
    ]
    cases = []
    for name, inp in cases_spec:
        out = assemble_corporate_navy_carousel(inp, style_config=style_config)
        cases.append({"name": name, "input": inp, "output": out})
    return {
        "mode": "M4-HTML-SVG",
        "step": STEP_NAME,
        "stepVersion": STEP_VERSION,
        "cases": cases,
    }
