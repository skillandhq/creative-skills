"""Style tokens, canvas presets and four-language labels for the Year-in-Data Poster (IMG-270)."""

from __future__ import annotations

SUPPORTED_LANGS = ("en", "zh", "ja", "ko")
SUPPORTED_MOODS = ("midnight-gold", "gilt-paper", "royal-ink")
SUPPORTED_FORMATS = ("all", "a3", "3x4", "long", "wide")
FORMAT_ORDER = ("a3", "3x4", "long", "wide")

# Canvas presets. `units` is the design width in layout units; `css_w` the browser window width.
# The long image has a content-driven height, so its `css_h` is filled in by the layout planner.
CANVASES = {
    "a3": {"units": 1200, "css_w": 1754, "css_h": 2480, "scale": 2, "filename": "poster-a3.png",
           "pixels": [3508, 4960], "use": "A3 portrait print, 300 dpi"},
    "3x4": {"units": 900, "css_w": 1080, "css_h": 1440, "scale": 2, "filename": "poster-3x4.png",
            "pixels": [2160, 2880], "use": "3:4 feed poster"},
    "long": {"units": 900, "css_w": 1080, "css_h": 0, "scale": 2, "filename": "long-image.png",
             "pixels": [2160, 0], "use": "long scrolling image"},
    "wide": {"units": 1600, "css_w": 1920, "css_h": 1080, "scale": 2, "filename": "wide-16x9.png",
             "pixels": [3840, 2160], "use": "16:9 slide or screen"},
}
A3_MM = (297, 420)

MOODS = {
    "midnight-gold": {
        "id": "midnight-gold",
        "name": {"en": "Midnight Gold", "zh": "午夜鎏金", "ja": "ミッドナイトゴールド", "ko": "미드나이트 골드"},
        "bg": "#0A1A36", "panel": "#102549", "ink": "#F5EFDD", "mute": "#A3B4D1",
        "gold": "#E2B54B", "bright": "#F8DC8A", "line": "#2A4170", "rule": "#8E7431",
        "bar": "#C79A30", "band_bg": "#E2B54B", "band_ink": "#0A1A36", "band_mute": "#4A3D14",
        "ghost": "#E2B54B", "ring": ["#F2C95C", "#B98B26", "#8DA9DC", "#4F6FAE", "#F5EFDD", "#2F4C82"],
    },
    "gilt-paper": {
        "id": "gilt-paper",
        "name": {"en": "Gilt Paper", "zh": "金箔纸本", "ja": "ギルトペーパー", "ko": "길트 페이퍼"},
        "bg": "#F6F0E0", "panel": "#ECE3CB", "ink": "#0E2048", "mute": "#4E5B77",
        "gold": "#8F6710", "bright": "#B4861A", "line": "#CFC3A2", "rule": "#B4861A",
        "bar": "#C9A44A", "band_bg": "#0E2048", "band_ink": "#F6F0E0", "band_mute": "#B9C3DA",
        "ghost": "#B4861A", "ring": ["#0E2048", "#B4861A", "#49669F", "#DDBE6A", "#8795B3", "#2D4980"],
    },
    "royal-ink": {
        "id": "royal-ink",
        "name": {"en": "Royal Ink", "zh": "宝蓝墨金", "ja": "ロイヤルインク", "ko": "로열 잉크"},
        "bg": "#17248C", "panel": "#1F31A8", "ink": "#FFFFFF", "mute": "#C2CBF5",
        "gold": "#FFC940", "bright": "#FFE49A", "line": "#3C50C4", "rule": "#C99A22",
        "bar": "#E8B22E", "band_bg": "#FFC940", "band_ink": "#111B66", "band_mute": "#5A4508",
        "ghost": "#FFC940", "ring": ["#FFC940", "#FFFFFF", "#8B9FF5", "#F29A3A", "#4B62D6", "#CBD4FF"],
    },
}

# CSS family keys are declared by the local shell with @font-face; the core only names them.
FONT_DISPLAY = '"yd-disp","yd-cjk",sans-serif'
FONT_TEXT = '"yd-text","yd-cjk",sans-serif'
FONT_MONO = '"yd-mono","yd-cjk",monospace'

# Advance widths (em) used for conservative fitting of the giant figures.
ADVANCE = {"digit": 0.50, "sep": 0.23, "sign": 0.46, "pct": 0.62, "other": 0.56, "wide": 1.0}

MONTHS = {
    "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    "zh": ["1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月", "10月", "11月", "12月"],
    "ja": ["1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月", "10月", "11月", "12月"],
    "ko": ["1월", "2월", "3월", "4월", "5월", "6월", "7월", "8월", "9월", "10월", "11월", "12월"],
}
MONTHS_SHORT = {
    "en": ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"],
    "zh": ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12"],
    "ja": ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12"],
    "ko": ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12"],
}

LABELS = {
    "kicker": {"en": "Annual data review", "zh": "年度数据海报", "ja": "年間データポスター", "ko": "연간 데이터 포스터"},
    "title": {"en": "The year in data", "zh": "年度数据回顾", "ja": "データで振り返る一年", "ko": "데이터로 보는 한 해"},
    "vs": {"en": "vs {year}", "zh": "对比 {year} 年", "ja": "{year}年比", "ko": "{year}년 대비"},
    "prior_was": {"en": "{year}: {value}", "zh": "{year} 年：{value}", "ja": "{year}年：{value}", "ko": "{year}년: {value}"},
    "month_by_month": {"en": "Month by month", "zh": "逐月数据", "ja": "月別の推移", "ko": "월별 추이"},
    "peak": {"en": "Peak", "zh": "峰值月", "ja": "最多月", "ko": "최고 월"},
    "average": {"en": "Monthly average", "zh": "月均", "ja": "月平均", "ko": "월평균"},
    "axis_zero": {"en": "Axis starts at 0", "zh": "坐标轴从 0 起", "ja": "軸は 0 から", "ko": "축은 0에서 시작"},
    "bars_zero": {"en": "Bars start at 0", "zh": "条形从 0 起", "ja": "棒は 0 から", "ko": "막대는 0에서 시작"},
    "in_numbers": {"en": "The year in numbers", "zh": "年度关键数字", "ja": "数字で見る一年", "ko": "숫자로 보는 한 해"},
    "total": {"en": "Total", "zh": "合计", "ja": "合計", "ko": "합계"},
    "share": {"en": "Share of total", "zh": "占比", "ja": "構成比", "ko": "비중"},
    "share_of_year": {"en": "share of year", "zh": "占全年", "ja": "年間比", "ko": "연간 비중"},
    "milestones": {"en": "Milestones", "zh": "年度里程碑", "ja": "マイルストーン", "ko": "마일스톤"},
    "source": {"en": "Source", "zh": "数据来源", "ja": "出典", "ko": "출처"},
    "basis": {"en": "Basis", "zh": "统计口径", "ja": "集計基準", "ko": "집계 기준"},
    "period": {"en": "Period", "zh": "统计区间", "ja": "対象期間", "ko": "대상 기간"},
    "as_of": {"en": "Data as of", "zh": "数据截至", "ja": "データ基準日", "ko": "데이터 기준일"},
    "demo": {"en": "Demo data", "zh": "演示数据", "ja": "デモデータ", "ko": "데모 데이터"},
    "checked": {
        "en": "Totals, shares and year-on-year change recomputed from the figures supplied.",
        "zh": "合计、占比与同比均按所给数据重新计算核对。",
        "ja": "合計・構成比・前年比は提供データから再計算しています。",
        "ko": "합계·비중·전년 대비는 제공된 수치로 다시 계산했습니다.",
    },
    "rounding": {
        "en": "Shares rounded to 0.1%; rounded shares add up to {sum}%.",
        "zh": "占比四舍五入到 0.1%；取整后合计 {sum}%。",
        "ja": "構成比は 0.1% 単位に四捨五入（合計 {sum}%）。",
        "ko": "비중은 0.1% 단위로 반올림했습니다(합계 {sum}%).",
    },
    "closing": {
        "en": "Thank you for a year together. See you in {next}.",
        "zh": "感谢这一年的同行，{next} 年见。",
        "ja": "一年間ありがとうございました。{next}年もよろしくお願いします。",
        "ko": "한 해 동안 함께해 주셔서 감사합니다. {next}년에 만나요.",
    },
    "new": {"en": "new this year", "zh": "今年新增", "ja": "今年新規", "ko": "올해 신규"},
}


def label(key: str, lang: str, **kw) -> str:
    text = LABELS[key].get(lang) or LABELS[key]["en"]
    for name, value in kw.items():
        text = text.replace("{" + name + "}", str(value))
    return text


def format_day(month: int, day: int, lang: str) -> str:
    if lang == "en":
        return "%d %s" % (day, MONTHS["en"][month - 1])
    if lang == "ko":
        return "%d월 %d일" % (month, day)
    return "%d月%d日" % (month, day)


def format_date(year: int, month: int, day: int, lang: str) -> str:
    if lang == "en":
        return "%d %s %d" % (day, MONTHS["en"][month - 1], year)
    if lang == "ko":
        return "%d년 %d월 %d일" % (year, month, day)
    return "%d年%d月%d日" % (year, month, day)


def _channel(value: int) -> float:
    c = value / 255.0
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def contrast(hex_a: str, hex_b: str) -> float:
    """WCAG 2.x contrast ratio between two #RRGGBB colours, rounded to 2 decimals."""
    lum = []
    for hx in (hex_a, hex_b):
        r, g, b = (int(hx[i:i + 2], 16) for i in (1, 3, 5))
        lum.append(0.2126 * _channel(r) + 0.7152 * _channel(g) + 0.0722 * _channel(b))
    hi, lo = max(lum), min(lum)
    return round((hi + 0.05) / (lo + 0.05), 2)
