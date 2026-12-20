"""Pure-function Bento Cards HTML & CSS template builder for SOC-230.

Generates:
- digest-long (1080px wide, adaptive height measured from DOM)
- 3 standalone share cards per requested format (3x4, 1x1, line-square, kakao-wide, kakao-hero)
- digest-overview-16x9 (1600x900 widescreen pinned announcement & host review sheet)

Pure-function safety:
- Zero I/O, zero network, zero <script>, zero inline event attributes, zero external URLs.
- Local logo, QR, and overview previews use `data-asset-id` placeholders bound locally via sk_assets.py.
"""

from __future__ import annotations

import html
from typing import Any

from .bento_svg import svg_bento_mark, svg_dot_matrix, svg_icon, svg_qr_placeholder, svg_quote_glyph
from .styles import CARD_FORMATS

UI_LABELS: dict[str, dict[str, str]] = {
    "en": {
        "edition": "COMMUNITY DIGEST",
        "metrics": "WEEKLY SIGNALS",
        "highlights": "TOP DISCUSSIONS",
        "quote": "QUOTE OF THE WEEK",
        "resources": "CURATED RESOURCES",
        "upcoming": "NEXT WEEK SCHEDULE",
        "action": "NEXT-WEEK ACTION",
        "source": "Source",
        "host": "Host",
        "shared_by": "Shared by",
        "manual_note": "Manual-publish digest · Verified sources only",
        "card1_tag": "CARD 01 · HIGHLIGHTS & QUOTE",
        "card2_tag": "CARD 02 · SIGNALS & RESOURCES",
        "card3_tag": "CARD 03 · NEXT WEEK & ACTION",
        "overview_title": "WEEKLY DIGEST ISSUE OVERVIEW",
        "overview_long": "LONG DIGEST (1080×AUTO)",
        "overview_c1": "CARD 01 · QUOTE",
        "overview_c2": "CARD 02 · RESOURCES",
        "overview_c3": "CARD 03 · SCHEDULE",
        "qr_hint": "Scan or open pinned group link",
        "items_unit": "ITEMS",
        "sessions_unit": "SESSIONS",
    },
    "zh": {
        "edition": "社群周报 · 便当格版",
        "metrics": "本周核对指标",
        "highlights": "本周精选讨论",
        "quote": "本周成员金句",
        "resources": "社群精选资源",
        "upcoming": "下周活动日程",
        "action": "下周行动指引",
        "source": "出处",
        "host": "主理",
        "shared_by": "分享",
        "manual_note": "手动审阅发送 · 数据均标明出处",
        "card1_tag": "分享卡 01 · 金句与讨论精选",
        "card2_tag": "分享卡 02 · 指标与精选资源",
        "card3_tag": "分享卡 03 · 下周活动与行动",
        "overview_title": "社群周报整期总览",
        "overview_long": "周报长图（1080×自适应）",
        "overview_c1": "分享卡 01 · 金句亮点",
        "overview_c2": "分享卡 02 · 资源指标",
        "overview_c3": "分享卡 03 · 下周预告",
        "qr_hint": "扫码或查看群置顶入口",
        "items_unit": "项",
        "sessions_unit": "场活动",
    },
    "ja": {
        "edition": "コミュニティ週報",
        "metrics": "今週の指標",
        "highlights": "注目トピック",
        "quote": "今週のピックアップ発言",
        "resources": "厳選リソース",
        "upcoming": "来週のイベント予定",
        "action": "来週のアクション",
        "source": "出典",
        "host": "進行",
        "shared_by": "共有",
        "manual_note": "手動投稿用ドラフト · 出典明記",
        "card1_tag": "CARD 01 · 名言とトピック",
        "card2_tag": "CARD 02 · 指標とリソース",
        "card3_tag": "CARD 03 · 来週の予定",
        "overview_title": "コミュニティ週報 全体プレビュー",
        "overview_long": "ロング週報（1080×自動）",
        "overview_c1": "CARD 01 · 名言",
        "overview_c2": "CARD 02 · リソース",
        "overview_c3": "CARD 03 · 予定",
        "qr_hint": "固定リンクまたはQRから参加",
        "items_unit": "件",
        "sessions_unit": "件",
    },
    "ko": {
        "edition": "커뮤니티 주간 리포트",
        "metrics": "주간 검증 지표",
        "highlights": "핵심 토론 하이라이트",
        "quote": "이주의 한마디",
        "resources": "큐레이션 리소스",
        "upcoming": "다음 주 일정",
        "action": "다음 주 액션",
        "source": "출처",
        "host": "진행",
        "shared_by": "공유",
        "manual_note": "수동 게시 전용 · 출처 검증 완료",
        "card1_tag": "CARD 01 · 한마디 & 하이라이트",
        "card2_tag": "CARD 02 · 지표 & 리소스",
        "card3_tag": "CARD 03 · 다음 주 일정",
        "overview_title": "주간 다이제스트 전체 미리보기",
        "overview_long": "롱 다이제스트 (1080×자동)",
        "overview_c1": "CARD 01 · 한마디",
        "overview_c2": "CARD 02 · 리소스",
        "overview_c3": "CARD 03 · 일정",
        "qr_hint": "공지 링크 또는 QR로 참여",
        "items_unit": "건",
        "sessions_unit": "건",
    },
}


def _e(value: Any) -> str:
    return html.escape(str(value or ""), quote=True)


def _cjk_font_stack(lang: str) -> tuple[str, str]:
    if lang == "zh":
        return '"display", "cjk_zh", sans-serif', '"mono", "display", "cjk_zh", monospace'
    if lang == "ja":
        return '"display", "cjk_ja", sans-serif', '"mono", "display", "cjk_ja", monospace'
    if lang == "ko":
        return '"display", "cjk_ko", sans-serif', '"mono", "display", "cjk_ko", monospace'
    return '"display", sans-serif', '"mono", "display", monospace'


def build_shared_css(palette: dict[str, Any], lang: str) -> str:
    """Build compact shared CSS for long digest, all 5 card ratios, and 16:9 overview."""
    sans_stack, mono_stack = _cjk_font_stack(lang)
    lang_rules = ""
    if lang == "ko":
        lang_rules = "body,h1,h2,h3,p,span,div{word-break:keep-all;overflow-wrap:break-word;}"
    elif lang == "ja":
        lang_rules = "body,h1,h2,h3,p,span,div{line-break:strict;overflow-wrap:anywhere;}"

    r = palette["radius"]
    rs = palette["radius_sm"]
    g = palette["gutter"]
    return (
        f":root{{"
        f"--canvas:{palette['canvas']};"
        f"--tile:{palette['tile_bg']};"
        f"--tile-alt:{palette['tile_alt']};"
        f"--border:{palette['tile_border']};"
        f"--shadow:{palette['tile_shadow']};"
        f"--ink:{palette['ink']};"
        f"--muted:{palette['ink_muted']};"
        f"--spot-bg:{palette['spotlight_bg']};"
        f"--spot-bd:{palette['spotlight_border']};"
        f"--spot-ink:{palette['spotlight_ink']};"
        f"--spot-muted:{palette['spotlight_muted']};"
        f"--acc:{palette['accent']};"
        f"--acc-ink:{palette['accent_ink']};"
        f"--acc-soft:{palette['accent_soft']};"
        f"--acc-soft-ink:{palette['accent_soft_ink']};"
        f"--sec:{palette['secondary']};"
        f"--sec-ink:{palette['secondary_ink']};"
        f"--sec-soft:{palette['secondary_soft']};"
        f"--sec-bg:{palette['secondary_badge_bg']};"
        f"--sec-badge-ink:{palette['secondary_badge_ink']};"
        f"--act-bg:{palette['action_bg']};"
        f"--act-bd:{palette['action_border']};"
        f"--act-ink:{palette['action_ink']};"
        f"--pill-bg:{palette['pill_bg']};"
        f"--pill-ink:{palette['pill_ink']};"
        f"--r:{r}px;--rs:{rs}px;--g:{g}px;"
        f"--sans:{sans_stack};--mono:{mono_stack};"
        f"}}"
        "*{box-sizing:border-box;margin:0;padding:0;}"
        "html,body{background:var(--canvas);color:var(--ink);font-family:var(--sans);-webkit-font-smoothing:antialiased;}"
        f"{lang_rules}"
        ".b-mono{font-family:var(--mono);font-variant-numeric:tabular-nums;}"
        ".span-2{grid-column:span 2;}"
        ".b-tile{background:var(--tile);border:1px solid var(--border);border-radius:var(--r);box-shadow:0 3px 12px var(--shadow);position:relative;overflow:hidden;}"
        ".b-tile-spot{background:var(--spot-bg);border:1px solid var(--spot-bd);color:var(--spot-ink);}"
        ".b-tile-act{background:var(--act-bg);border:1px solid var(--act-bd);color:var(--act-ink);}"
        ".b-tile-sec{background:var(--sec-soft);border:1px solid var(--border);}"
        ".b-pill{display:inline-flex;align-items:center;gap:6px;padding:5px 12px;border-radius:999px;font-size:12px;font-weight:700;letter-spacing:0.04em;background:var(--pill-bg);color:var(--pill-ink);line-height:1.2;}"
        ".b-pill-acc{background:var(--acc);color:var(--acc-ink);}"
        ".b-pill-soft{background:var(--acc-soft);color:var(--acc-soft-ink);}"
        ".b-pill-sec{background:var(--sec-bg);color:var(--sec-badge-ink);}"
        ".b-pill-spot{background:rgba(255,255,255,0.12);color:var(--spot-ink);border:1px solid rgba(255,255,255,0.16);}"
        ".b-sec-bar{display:flex;align-items:center;justify-content:space-between;margin:6px 2px 0 2px;}"
        ".b-sec-title{display:inline-flex;align-items:center;gap:8px;font-size:13px;font-weight:700;letter-spacing:0.06em;color:var(--muted);text-transform:uppercase;}"
        ".b-logo{width:38px;height:38px;border-radius:11px;object-fit:contain;background:var(--tile-alt);border:1px solid var(--border);padding:3px;flex-shrink:0;}"
        ".b-logo-sm{width:28px;height:28px;border-radius:8px;object-fit:contain;background:var(--tile-alt);border:1px solid var(--border);padding:2px;flex-shrink:0;}"
        ".b-brand{display:flex;align-items:center;gap:12px;}"
        ".b-comm-name{font-size:16px;font-weight:800;letter-spacing:-0.01em;color:var(--ink);}"
        ".b-comm-handle{font-size:12px;font-weight:600;color:var(--muted);}"
        ".b-dot-tr{position:absolute;top:16px;right:16px;pointer-events:none;}"
        ".b-dot-br{position:absolute;bottom:14px;right:14px;pointer-events:none;}"
        # Long digest layout (1080px wide, adaptive height)
        ".digest-long{width:1080px;padding:30px;display:flex;flex-direction:column;gap:var(--g);background:var(--canvas);}"
        ".row-hero{display:grid;grid-template-columns:1.82fr 1fr;gap:var(--g);}"
        ".hero-main{padding:26px 28px;display:flex;flex-direction:column;justify-content:space-between;gap:16px;}"
        ".hero-top{display:flex;align-items:center;justify-content:space-between;gap:12px;}"
        ".hero-h1{font-size:37px;font-weight:800;line-height:1.16;letter-spacing:-0.025em;color:var(--ink);text-wrap:balance;}"
        ".hero-sub{font-size:16px;line-height:1.5;color:var(--muted);}"
        ".hero-id{padding:24px;display:flex;flex-direction:column;justify-content:space-between;gap:14px;}"
        ".issue-no{font-size:44px;font-weight:800;line-height:1.0;letter-spacing:-0.03em;color:var(--spot-ink);}"
        ".issue-week{font-size:13px;font-weight:700;letter-spacing:0.08em;color:var(--spot-muted);text-transform:uppercase;}"
        ".issue-meta{display:flex;flex-direction:column;gap:6px;padding-top:12px;border-top:1px solid rgba(255,255,255,0.14);}"
        ".issue-date{font-size:14px;font-weight:700;color:var(--spot-ink);}"
        ".issue-tz{font-size:12px;color:var(--spot-muted);}"
        ".row-kpi{display:grid;gap:var(--g);}"
        ".kpi-3{grid-template-columns:repeat(3,1fr);}"
        ".kpi-2{grid-template-columns:repeat(2,1fr);}"
        ".kpi-1{grid-template-columns:1fr;}"
        ".kpi-tile{padding:20px 22px;display:flex;flex-direction:column;gap:8px;}"
        ".kpi-head{display:flex;align-items:center;justify-content:space-between;gap:8px;}"
        ".kpi-val{font-size:38px;font-weight:800;line-height:1.05;letter-spacing:-0.025em;color:var(--ink);}"
        ".kpi-tile.is-sec .kpi-val{color:var(--sec-ink);}"
        ".kpi-lbl{font-size:14px;font-weight:700;color:var(--ink);}"
        ".kpi-src{font-size:11.5px;color:var(--muted);padding-top:6px;border-top:1px dashed var(--border);margin-top:auto;}"
        ".row-mid{display:grid;grid-template-columns:1.38fr 1fr;gap:var(--g);align-items:stretch;}"
        ".hl-stack{display:flex;flex-direction:column;gap:12px;}"
        ".hl-tile{padding:18px 20px;display:flex;flex-direction:column;gap:8px;}"
        ".hl-top{display:flex;align-items:center;justify-content:space-between;gap:8px;}"
        ".hl-idx{font-size:12px;font-weight:700;color:var(--acc-soft-ink);}"
        ".hl-title{font-size:18px;font-weight:800;line-height:1.28;color:var(--ink);text-wrap:balance;}"
        ".hl-sum{font-size:14px;line-height:1.48;color:var(--muted);}"
        ".hl-author{font-size:12px;font-weight:700;color:var(--ink);opacity:0.86;}"
        ".quote-tile{padding:26px 24px;display:flex;flex-direction:column;justify-content:space-between;gap:18px;}"
        ".quote-body{font-size:23px;font-weight:700;line-height:1.38;letter-spacing:-0.01em;color:var(--spot-ink);text-wrap:balance;}"
        ".quote-rule{width:44px;height:4px;border-radius:99px;background:var(--acc);}"
        ".quote-foot{display:flex;flex-direction:column;gap:4px;}"
        ".quote-author{font-size:15px;font-weight:800;color:var(--spot-ink);}"
        ".quote-ctx{font-size:12.5px;color:var(--spot-muted);}"
        ".row-res{display:grid;grid-template-columns:repeat(2,1fr);gap:var(--g);}"
        ".res-tile{padding:18px 20px;display:flex;flex-direction:column;gap:8px;}"
        ".res-top{display:flex;align-items:center;justify-content:space-between;gap:8px;}"
        ".res-title{font-size:16.5px;font-weight:800;line-height:1.3;color:var(--ink);}"
        ".res-note{font-size:13.5px;line-height:1.45;color:var(--muted);}"
        ".res-by{font-size:12px;font-weight:600;color:var(--muted);margin-top:auto;}"
        ".row-bottom{display:grid;grid-template-columns:1.42fr 1fr;gap:var(--g);align-items:stretch;}"
        ".ev-tile{padding:20px 22px;display:flex;flex-direction:column;gap:12px;}"
        ".ev-list{display:flex;flex-direction:column;gap:10px;}"
        ".ev-row{background:var(--tile-alt);border:1px solid var(--border);border-radius:var(--rs);padding:12px 14px;display:grid;grid-template-columns:126px 1fr;gap:12px;align-items:center;}"
        ".ev-when{display:flex;flex-direction:column;gap:3px;}"
        ".ev-date{font-size:13px;font-weight:800;color:var(--acc-soft-ink);}"
        ".ev-time{font-size:12px;font-weight:700;color:var(--muted);}"
        ".ev-info{display:flex;flex-direction:column;gap:3px;min-width:0;}"
        ".ev-title{font-size:15.5px;font-weight:800;line-height:1.25;color:var(--ink);}"
        ".ev-meta{font-size:12.5px;color:var(--muted);line-height:1.35;}"
        ".act-tile{padding:22px;display:flex;flex-direction:column;justify-content:space-between;gap:14px;}"
        ".act-title{font-size:20px;font-weight:800;line-height:1.25;color:var(--act-ink);text-wrap:balance;}"
        ".act-detail{font-size:14px;line-height:1.48;color:var(--muted);}"
        ".act-qr-row{display:flex;align-items:center;gap:14px;background:var(--tile);border:1px solid var(--border);border-radius:var(--rs);padding:12px;}"
        ".b-qr-img{width:84px;height:84px;border-radius:10px;object-fit:contain;background:#FFFFFF;padding:4px;flex-shrink:0;}"
        ".act-qr-text{display:flex;flex-direction:column;gap:4px;min-width:0;}"
        ".act-qr-cta{font-size:13px;font-weight:800;color:var(--ink);}"
        ".act-qr-hint{font-size:12px;color:var(--muted);line-height:1.35;}"
        ".digest-foot{padding:14px 20px;display:flex;align-items:center;justify-content:space-between;gap:12px;font-size:12px;color:var(--muted);}"
        # Standalone Share Cards (adaptive across tall, square, wide, banner)
        ".share-card{display:flex;flex-direction:column;background:var(--canvas);overflow:hidden;position:relative;}"
        ".share-card.is-tall{width:1080px;height:1440px;padding:30px;gap:14px;}"
        ".share-card.is-square{width:1080px;height:1080px;padding:28px;gap:13px;}"
        ".share-card.is-line{width:1040px;height:1040px;padding:26px;gap:12px;}"
        ".share-card.is-wide{width:800px;height:600px;padding:18px;gap:10px;}"
        ".share-card.is-banner{width:800px;height:400px;padding:14px;gap:10px;}"
        ".sc-head{padding:14px 18px;display:flex;align-items:center;justify-content:space-between;gap:10px;flex-shrink:0;}"
        ".sc-body{flex:1;min-height:0;display:flex;flex-direction:column;gap:14px;}"
        ".sc-foot{padding:12px 18px;display:flex;align-items:center;justify-content:space-between;gap:10px;font-size:12.5px;color:var(--muted);flex-shrink:0;}"
        ".sc-banner-spot{padding:26px 30px;display:flex;align-items:center;justify-content:space-between;gap:20px;}"
        ".sc-banner-h{font-size:30px;font-weight:800;line-height:1.2;letter-spacing:-0.02em;color:var(--spot-ink);text-wrap:balance;}"
        ".sc-banner-sub{font-size:15px;line-height:1.45;color:var(--spot-muted);margin-top:8px;}"
        ".sc-banner-stat{text-align:right;flex-shrink:0;padding-left:20px;border-left:1px solid rgba(255,255,255,0.16);}"
        ".sc-banner-big{font-size:48px;font-weight:800;line-height:1.0;color:var(--spot-ink);}"
        ".sc-quote-hero{padding:32px 34px;display:flex;flex-direction:column;justify-content:center;gap:16px;}"
        ".sc-quote-txt{font-size:33px;font-weight:800;line-height:1.34;letter-spacing:-0.015em;color:var(--spot-ink);text-wrap:balance;}"
        ".sc-grid-2{display:grid;grid-template-columns:repeat(2,1fr);gap:14px;flex:1;min-height:0;}"
        ".sc-grid-asym{display:grid;grid-template-columns:1.15fr 1fr;gap:10px;flex:1;min-height:0;}"
        ".sc-mini-tile{padding:22px 24px;display:flex;flex-direction:column;gap:10px;min-height:0;justify-content:space-between;}"
        ".sc-mini-title{font-size:21px;font-weight:800;line-height:1.28;color:var(--ink);text-wrap:balance;}"
        ".sc-mini-sum{font-size:15.5px;line-height:1.48;color:var(--muted);}"
        # Tall 3:4 generous scale
        ".is-tall .sc-quote-hero{flex:0.95;padding:36px 36px;}"
        ".is-tall .kpi-tile{padding:24px 26px;gap:10px;}"
        ".is-tall .kpi-val{font-size:46px;}"
        ".is-tall .kpi-lbl{font-size:16px;}"
        ".is-tall .kpi-src{font-size:12.5px;}"
        ".is-tall .res-tile{padding:22px 24px;gap:10px;}"
        ".is-tall .res-title{font-size:20px;}"
        ".is-tall .res-note{font-size:15px;line-height:1.5;}"
        ".is-tall .res-by{font-size:13px;}"
        ".is-tall .ev-tile{padding:24px 26px;gap:16px;}"
        ".is-tall .ev-list{gap:14px;}"
        ".is-tall .ev-row{padding:20px 22px;grid-template-columns:150px 1fr;gap:16px;}"
        ".is-tall .ev-date{font-size:16px;}"
        ".is-tall .ev-time{font-size:14px;}"
        ".is-tall .ev-title{font-size:20px;}"
        ".is-tall .ev-meta{font-size:14.5px;}"
        ".is-tall .act-title{font-size:24px;}"
        ".is-tall .act-detail{font-size:16px;}"
        # Square (1080x1080 & LINE 1040x1040) balanced scale
        ".is-square .sc-quote-hero,.is-line .sc-quote-hero{flex:1.05;padding:28px 30px;gap:14px;}"
        ".is-square .sc-quote-txt,.is-line .sc-quote-txt{font-size:28px;line-height:1.34;}"
        ".is-square .sc-mini-tile,.is-line .sc-mini-tile{padding:20px 22px;gap:8px;}"
        ".is-square .sc-mini-title,.is-line .sc-mini-title{font-size:19px;}"
        ".is-square .sc-mini-sum,.is-line .sc-mini-sum{font-size:14.5px;line-height:1.45;}"
        ".is-square .kpi-tile,.is-line .kpi-tile{padding:20px 22px;gap:8px;}"
        ".is-square .kpi-val,.is-line .kpi-val{font-size:40px;}"
        ".is-square .kpi-lbl,.is-line .kpi-lbl{font-size:15px;}"
        ".is-square .res-tile,.is-line .res-tile{padding:18px 20px;gap:8px;}"
        ".is-square .res-title,.is-line .res-title{font-size:18px;}"
        ".is-square .res-note,.is-line .res-note{font-size:14px;}"
        ".is-square .ev-row,.is-line .ev-row{padding:16px 18px;}"
        ".is-square .ev-title,.is-line .ev-title{font-size:18px;}"
        ".is-square .ev-meta,.is-line .ev-meta{font-size:13.5px;}"
        # Wide (800x600 Kakao Wide) balanced scale
        ".is-wide .b-tile{border-radius:16px;}"
        ".is-wide .sc-head{padding:10px 14px;}"
        ".is-wide .sc-foot{padding:8px 14px;font-size:11px;}"
        ".is-wide .sc-body{gap:10px;}"
        ".is-wide .sc-grid-2{gap:10px;}"
        ".is-wide .b-comm-name{font-size:13.5px;}"
        ".is-wide .b-pill{padding:4px 9px;font-size:10.5px;}"
        ".is-wide .sc-quote-hero{flex:1.05;padding:18px 20px;gap:10px;}"
        ".is-wide .sc-quote-txt{font-size:21px;line-height:1.32;}"
        ".is-wide .sc-mini-tile{padding:14px 16px;gap:6px;}"
        ".is-wide .sc-mini-title{font-size:15.5px;line-height:1.26;}"
        ".is-wide .sc-mini-sum{font-size:12.5px;line-height:1.38;}"
        ".is-wide .kpi-tile{padding:15px 17px;gap:6px;}"
        ".is-wide .kpi-val{font-size:32px;}"
        ".is-wide .kpi-lbl{font-size:13px;}"
        ".is-wide .kpi-src{font-size:10.5px;padding-top:5px;}"
        ".is-wide .res-tile{padding:14px 16px;gap:6px;}"
        ".is-wide .res-title{font-size:15px;}"
        ".is-wide .res-note{font-size:12.5px;line-height:1.38;}"
        ".is-wide .res-by{font-size:11px;}"
        ".is-wide .ev-tile{padding:14px 16px;gap:10px;}"
        ".is-wide .ev-row{padding:11px 13px;grid-template-columns:108px 1fr;gap:10px;}"
        ".is-wide .ev-date{font-size:12.5px;}"
        ".is-wide .ev-time{font-size:11px;}"
        ".is-wide .ev-title{font-size:14.5px;}"
        ".is-wide .ev-meta{font-size:11.5px;}"
        ".is-wide .act-title{font-size:16.5px;}"
        ".is-wide .act-detail{font-size:12px;line-height:1.36;}"
        # Banner (800x400 Kakao List Hero) crisp horizontal 2-tile bento
        ".is-banner .b-tile{border-radius:15px;}"
        ".is-banner .sc-head{padding:8px 13px;}"
        ".is-banner .sc-foot{display:none;}"
        ".is-banner .sc-body{gap:9px;}"
        ".is-banner .b-comm-name{font-size:12.5px;}"
        ".is-banner .b-pill{padding:3px 8px;font-size:10px;}"
        ".is-banner .sc-quote-hero{padding:16px 18px;gap:9px;}"
        ".is-banner .sc-quote-txt{font-size:17px;line-height:1.3;}"
        ".is-banner .quote-author{font-size:12.5px;}"
        ".is-banner .quote-ctx{font-size:10.5px;}"
        ".is-banner .sc-mini-tile{padding:11px 13px;gap:4px;}"
        ".is-banner .sc-mini-title{font-size:13.5px;line-height:1.24;}"
        ".is-banner .sc-mini-sum{font-size:11px;line-height:1.32;}"
        ".is-banner .kpi-tile{padding:14px 16px;gap:6px;}"
        ".is-banner .kpi-val{font-size:34px;}"
        ".is-banner .kpi-lbl{font-size:12.5px;}"
        ".is-banner .kpi-src{font-size:10px;padding-top:5px;}"
        ".is-banner .res-tile{padding:11px 13px;gap:4px;}"
        ".is-banner .res-title{font-size:13px;}"
        ".is-banner .res-note{font-size:11px;line-height:1.3;}"
        ".is-banner .ev-tile{padding:14px 15px;gap:10px;justify-content:flex-start;}"
        ".is-banner .ev-list{gap:9px;}"
        ".is-banner .ev-row{padding:10px 12px;grid-template-columns:96px 1fr;gap:8px;}"
        ".is-banner .ev-date{font-size:11.5px;}"
        ".is-banner .ev-time{font-size:10.5px;}"
        ".is-banner .ev-title{font-size:13px;}"
        ".is-banner .ev-meta{font-size:10.5px;}"
        ".is-banner .act-tile{padding:16px 18px;justify-content:center;gap:10px;}"
        ".is-banner .act-title{font-size:17px;}"
        ".is-banner .act-detail{font-size:12px;line-height:1.38;}"
        # 16:9 Widescreen Issue Overview (1600x900)
        ".overview-16x9{width:1600px;height:900px;padding:24px 26px;display:flex;flex-direction:column;gap:14px;background:var(--canvas);overflow:hidden;}"
        ".ov-head{padding:14px 20px;display:flex;align-items:center;justify-content:space-between;gap:16px;}"
        ".ov-title{font-size:20px;font-weight:800;color:var(--ink);letter-spacing:-0.015em;}"
        ".ov-pills{display:flex;align-items:center;gap:8px;}"
        ".ov-grid{flex:1;min-height:0;display:grid;grid-template-columns:360px 1fr;gap:14px;}"
        ".ov-pane{padding:14px;display:flex;flex-direction:column;gap:10px;min-height:0;}"
        ".ov-pane-lbl{font-size:11.5px;font-weight:700;letter-spacing:0.06em;color:var(--muted);text-transform:uppercase;display:flex;justify-content:space-between;}"
        ".ov-long-wrap{flex:1;min-height:0;display:flex;align-items:center;justify-content:center;background:var(--tile-alt);border-radius:14px;border:1px solid var(--border);padding:8px;overflow:hidden;}"
        ".ov-long-wrap img{max-width:100%;max-height:100%;object-fit:contain;border-radius:10px;box-shadow:0 4px 14px var(--shadow);}"
        ".ov-cards-grid{flex:1;min-height:0;display:grid;grid-template-columns:repeat(3,1fr);gap:12px;}"
        ".ov-card-slot{background:var(--tile-alt);border:1px solid var(--border);border-radius:14px;padding:10px;display:flex;flex-direction:column;gap:8px;min-height:0;}"
        ".ov-card-img{flex:1;min-height:0;display:flex;align-items:center;justify-content:center;overflow:hidden;}"
        ".ov-card-img img{max-width:100%;max-height:100%;object-fit:contain;border-radius:10px;box-shadow:0 4px 12px var(--shadow);}"
    )


def _brand_block(normalized: dict[str, Any], palette: dict[str, Any], small: bool = False) -> str:
    comm = normalized["community"]
    if normalized["has_logo"]:
        cls = "b-logo-sm" if small else "b-logo"
        mark = f'<img class="{cls}" data-asset-id="logo" alt="{_e(comm["name"])}" />'
    else:
        mark = svg_bento_mark(palette["ink"], palette["accent"], size=24 if small else 30)
    handle_html = f'<div class="b-comm-handle b-mono">{_e(comm["handle"])}</div>' if comm["handle"] else ""
    return (
        '<div class="b-brand">'
        f"{mark}"
        '<div>'
        f'<div class="b-comm-name" data-t="comm-name">{_e(comm["name"])}</div>'
        f"{handle_html}"
        "</div></div>"
    )


def build_long_digest(normalized: dict[str, Any], palette: dict[str, Any]) -> dict[str, str]:
    """Build the 1080px-wide adaptive-height Bento Cards community weekly digest."""
    lang = normalized["lang"]
    lbl = UI_LABELS[lang]
    comm = normalized["community"]
    issue = normalized["issue"]
    quote = normalized["quote"]
    action = normalized["next_action"]

    # Row 1: Hero Asymmetric Bento Split
    hero_html = (
        '<section class="row-hero">'
        '<div class="b-tile hero-main">'
        '<div class="hero-top">'
        f'{_brand_block(normalized, palette, small=False)}'
        f'<span class="b-pill b-pill-soft b-mono">{_e(lbl["edition"])}</span>'
        "</div>"
        f'<h1 class="hero-h1" data-t="hero-h1">{_e(normalized["headline"])}</h1>'
        f'<p class="hero-sub" data-t="hero-sub">{_e(normalized["subtitle"])}</p>'
        "</div>"
        '<div class="b-tile b-tile-spot hero-id">'
        f'<div class="b-dot-tr">{svg_dot_matrix(palette["spotlight_ink"], 5, 3)}</div>'
        '<div>'
        f'<div class="issue-week b-mono">{_e(issue["week"])}</div>'
        f'<div class="issue-no b-mono" data-t="issue-no">{_e(issue["number"])}</div>'
        "</div>"
        '<div class="issue-meta">'
        f'<div class="issue-date b-mono">{_e(issue["date_range"])}</div>'
        f'<div class="issue-tz b-mono">{_e(issue["timezone"])}</div>'
        "</div>"
        "</div>"
        "</section>"
    )

    # Row 2: Optional Sourced Weekly KPI Bento Row (0-3 items)
    kpi_html = ""
    metrics = normalized["metrics"]
    if metrics:
        cols_cls = f"kpi-{len(metrics)}"
        cards = []
        for idx, m in enumerate(metrics):
            is_sec = idx == 1
            tile_cls = "b-tile kpi-tile is-sec b-tile-sec" if is_sec else "b-tile kpi-tile"
            icon_col = palette["secondary_ink"] if is_sec else palette["accent_soft_ink"]
            delta_pill = (
                f'<span class="b-pill {"b-pill-sec" if is_sec else "b-pill-soft"} b-mono">{_e(m["delta"])}</span>'
                if m["delta"]
                else f'<span class="b-pill b-mono">0{idx + 1}</span>'
            )
            cards.append(
                f'<div class="{tile_cls}">'
                '<div class="kpi-head">'
                f'{svg_icon("chart" if idx == 0 else ("spark" if idx == 1 else "shield"), icon_col, 18)}'
                f"{delta_pill}"
                "</div>"
                f'<div class="kpi-val b-mono" data-t="kpi-val-{idx}">{_e(m["value"])}</div>'
                f'<div class="kpi-lbl" data-t="kpi-lbl-{idx}">{_e(m["label"])}</div>'
                f'<div class="kpi-src">{_e(lbl["source"])}: {_e(m["source"])}</div>'
                "</div>"
            )
        kpi_html = (
            '<div class="b-sec-bar">'
            f'<div class="b-sec-title b-mono">{svg_icon("chart", palette["accent_soft_ink"], 15)}<span>01 · {_e(lbl["metrics"])}</span></div>'
            f'<span class="b-pill b-mono">{len(metrics)} {_e(lbl["items_unit"])}</span>'
            "</div>"
            f'<section class="row-kpi {cols_cls}">{"".join(cards)}</section>'
        )

    # Row 3: Top Discussions + Spotlight Member Quote Asymmetric Bento Block
    hl_cards = []
    for h in normalized["highlights"]:
        hl_cards.append(
            '<article class="b-tile hl-tile">'
            '<div class="hl-top">'
            f'<span class="b-pill b-pill-soft b-mono">{_e(h["channel"])}</span>'
            f'<span class="hl-idx b-mono">#{_e(h["index"])}</span>'
            "</div>"
            f'<h3 class="hl-title" data-t="hl-t-{h["index"]}">{_e(h["title"])}</h3>'
            f'<p class="hl-sum" data-t="hl-s-{h["index"]}">{_e(h["summary"])}</p>'
            f'<div class="hl-author b-mono">{_e(h["author"])}</div>'
            "</article>"
        )
    q_ctx = f'<div class="quote-ctx">{_e(quote["context"])}</div>' if quote["context"] else ""
    mid_num = "02" if metrics else "01"
    mid_html = (
        '<div class="b-sec-bar">'
        f'<div class="b-sec-title b-mono">{svg_icon("chat", palette["accent_soft_ink"], 15)}<span>{mid_num} · {_e(lbl["highlights"])} &amp; {_e(lbl["quote"])}</span></div>'
        f'<span class="b-pill b-mono">{len(normalized["highlights"])} {_e(lbl["items_unit"])}</span>'
        "</div>"
        '<section class="row-mid">'
        f'<div class="hl-stack">{"".join(hl_cards)}</div>'
        '<aside class="b-tile b-tile-spot quote-tile">'
        f'<div class="b-dot-br">{svg_dot_matrix(palette["spotlight_ink"], 5, 4)}</div>'
        '<div>'
        f'<span class="b-pill b-pill-spot b-mono">{_e(lbl["quote"])}</span>'
        "</div>"
        f'<div>{svg_quote_glyph(palette["secondary"] if palette["mode"] == "dark" else palette["accent"], 34)}</div>'
        f'<blockquote class="quote-body" data-t="quote-body">“{_e(quote["text"])}”</blockquote>'
        '<div class="quote-rule"></div>'
        '<div class="quote-foot">'
        f'<div class="quote-author" data-t="quote-author">— {_e(quote["author"])}</div>'
        f"{q_ctx}"
        "</div>"
        "</aside>"
        "</section>"
    )

    # Row 4: Curated Resources Bento Grid (odd last item spans 2 cols cleanly)
    res_num = "03" if metrics else "02"
    res_list = normalized["resources"]
    res_cards = []
    for idx, r in enumerate(res_list):
        span_cls = " span-2" if (len(res_list) % 2 == 1 and idx == len(res_list) - 1) else ""
        res_cards.append(
            f'<article class="b-tile res-tile{span_cls}">'
            '<div class="res-top">'
            f'<span class="b-pill b-pill-soft b-mono">{_e(r["kind"])}</span>'
            f'<span class="b-mono hl-idx">R{idx + 1:02d}</span>'
            "</div>"
            f'<h3 class="res-title" data-t="res-t-{idx}">{_e(r["title"])}</h3>'
            f'<p class="res-note" data-t="res-n-{idx}">{_e(r["note"])}</p>'
            f'<div class="res-by b-mono">{_e(lbl["shared_by"])}: {_e(r["shared_by"])}</div>'
            "</article>"
        )
    res_html = (
        '<div class="b-sec-bar">'
        f'<div class="b-sec-title b-mono">{svg_icon("bookmark", palette["accent_soft_ink"], 15)}<span>{res_num} · {_e(lbl["resources"])}</span></div>'
        f'<span class="b-pill b-mono">{len(res_list)} {_e(lbl["items_unit"])}</span>'
        "</div>"
        f'<section class="row-res">{"".join(res_cards)}</section>'
    )

    # Row 5: Next Week Schedule + Action & QR Bento Footer
    ev_num = "04" if metrics else "03"
    ev_rows = []
    for idx, ev in enumerate(normalized["upcoming_events"]):
        detail_part = f" · {ev['detail']}" if ev["detail"] else ""
        ev_rows.append(
            '<div class="ev-row">'
            '<div class="ev-when">'
            f'<div class="ev-date b-mono">{_e(ev["date"])}</div>'
            f'<div class="ev-time b-mono">{_e(ev["time"])}</div>'
            "</div>"
            '<div class="ev-info">'
            f'<div class="ev-title" data-t="ev-t-{idx}">{_e(ev["title"])}</div>'
            f'<div class="ev-meta">{_e(lbl["host"])}: {_e(ev["host"])}{_e(detail_part)}</div>'
            "</div>"
            "</div>"
        )
    if normalized["has_qr"]:
        qr_visual = '<img class="b-qr-img" data-asset-id="qr" alt="Community QR" />'
    else:
        qr_visual = svg_qr_placeholder(palette["accent_soft_ink"], palette["tile_alt"])
    cta_label = action["cta_label"] or lbl["action"]

    bottom_html = (
        '<div class="b-sec-bar">'
        f'<div class="b-sec-title b-mono">{svg_icon("calendar", palette["accent_soft_ink"], 15)}<span>{ev_num} · {_e(lbl["upcoming"])} &amp; {_e(lbl["action"])}</span></div>'
        f'<span class="b-pill b-mono">{_e(issue["timezone"])}</span>'
        "</div>"
        '<section class="row-bottom">'
        '<div class="b-tile ev-tile">'
        f'<div class="ev-list">{"".join(ev_rows)}</div>'
        "</div>"
        '<div class="b-tile b-tile-act act-tile">'
        '<div>'
        f'<span class="b-pill b-pill-acc b-mono">{_e(lbl["action"])}</span>'
        "</div>"
        f'<h3 class="act-title" data-t="act-title">{_e(action["title"])}</h3>'
        f'<p class="act-detail" data-t="act-detail">{_e(action["detail"])}</p>'
        '<div class="act-qr-row">'
        f"{qr_visual}"
        '<div class="act-qr-text">'
        f'<div class="act-qr-cta">{_e(cta_label)}</div>'
        f'<div class="act-qr-hint">{_e(lbl["qr_hint"])}</div>'
        "</div>"
        "</div>"
        "</div>"
        "</section>"
    )

    footer_note = comm["footer_note"] or lbl["manual_note"]
    foot_html = (
        '<footer class="b-tile digest-foot">'
        f'<span class="b-mono">{_e(comm["name"])} · {_e(issue["week"])} / {_e(issue["number"])}</span>'
        f'<span>{_e(footer_note)}</span>'
        "</footer>"
    )

    body = f'<main class="digest-long" data-canvas="1080xauto">{hero_html}{kpi_html}{mid_html}{res_html}{bottom_html}{foot_html}</main>'
    return {"title": f"{comm['name']} · {issue['week']} {issue['number']} Digest", "body": body}


def _format_class(fmt_id: str) -> str:
    return {
        "3x4": "is-tall",
        "1x1": "is-square",
        "line-square": "is-line",
        "kakao-wide": "is-wide",
        "kakao-hero": "is-banner",
    }[fmt_id]


def _card_chrome(
    normalized: dict[str, Any],
    palette: dict[str, Any],
    fmt_id: str,
    tag_text: str,
    inner_html: str,
) -> str:
    spec = CARD_FORMATS[fmt_id]
    cls = _format_class(fmt_id)
    comm = normalized["community"]
    issue = normalized["issue"]
    lbl = UI_LABELS[normalized["lang"]]
    footer_note = comm["footer_note"] or lbl["manual_note"]
    small_brand = fmt_id in ("kakao-wide", "kakao-hero")

    return (
        f'<main class="share-card {cls}" data-canvas="{spec["width"]}x{spec["height"]}">'
        '<header class="b-tile sc-head">'
        f'{_brand_block(normalized, palette, small=small_brand)}'
        '<div style="display:flex;align-items:center;gap:8px;">'
        f'<span class="b-pill b-pill-soft b-mono">{_e(issue["week"])} · {_e(issue["number"])}</span>'
        f'<span class="b-pill b-pill-acc b-mono">{_e(tag_text)}</span>'
        "</div>"
        "</header>"
        f'<div class="sc-body">{inner_html}</div>'
        '<footer class="b-tile sc-foot">'
        f'<span class="b-mono">{_e(issue["date_range"])} · {_e(issue["timezone"])}</span>'
        f'<span>{_e(footer_note)}</span>'
        "</footer>"
        "</main>"
    )


def _card_01_highlight(normalized: dict[str, Any], palette: dict[str, Any], fmt_id: str) -> dict[str, str]:
    lbl = UI_LABELS[normalized["lang"]]
    quote = normalized["quote"]
    q_ctx = f'<div class="quote-ctx">{_e(quote["context"])}</div>' if quote["context"] else ""
    dot_size = (4, 3) if fmt_id in ("kakao-wide", "kakao-hero") else (5, 3)
    glyph_sz = 24 if fmt_id == "kakao-hero" else (28 if fmt_id == "kakao-wide" else 36)
    quote_block = (
        '<section class="b-tile b-tile-spot sc-quote-hero">'
        f'<div class="b-dot-tr">{svg_dot_matrix(palette["spotlight_ink"], *dot_size)}</div>'
        f'<div style="display:flex;align-items:center;gap:10px;">{svg_quote_glyph(palette["secondary"] if palette["mode"] == "dark" else palette["accent"], glyph_sz)}<span class="b-pill b-pill-spot b-mono">{_e(lbl["quote"])}</span></div>'
        f'<blockquote class="sc-quote-txt" data-t="sc1-q">“{_e(quote["text"])}”</blockquote>'
        '<div class="quote-rule"></div>'
        '<div class="quote-foot">'
        f'<div class="quote-author">— {_e(quote["author"])}</div>'
        f"{q_ctx}"
        "</div>"
        "</section>"
    )

    if fmt_id == "kakao-hero":
        # 800x400 horizontal 2-column Bento split: Quote left + top 2 highlights with concise summary right
        hl_items = normalized["highlights"][:2]
        tiles = "".join(
            '<article class="b-tile sc-mini-tile" style="flex:1;">'
            f'<div class="hl-top"><span class="b-pill b-pill-soft b-mono">{_e(h["channel"])}</span><span class="hl-idx b-mono">{_e(h["author"])}</span></div>'
            f'<h3 class="sc-mini-title" data-t="sc1-h-{h["index"]}">{_e(h["title"])}</h3>'
            f'<p class="sc-mini-sum">{_e(h["summary"])}</p>'
            "</article>"
            for h in hl_items
        )
        inner = f'<div class="sc-grid-asym">{quote_block}<div style="display:flex;flex-direction:column;gap:9px;min-height:0;">{tiles}</div></div>'
    elif fmt_id == "kakao-wide":
        hl_items = normalized["highlights"][:2]
        tiles = "".join(
            '<article class="b-tile sc-mini-tile">'
            '<div>'
            f'<div class="hl-top" style="margin-bottom:8px;"><span class="b-pill b-pill-soft b-mono">{_e(h["channel"])}</span><span class="hl-idx b-mono">#{_e(h["index"])}</span></div>'
            f'<h3 class="sc-mini-title" data-t="sc1-h-{h["index"]}">{_e(h["title"])}</h3>'
            f'<p class="sc-mini-sum" style="margin-top:6px;">{_e(h["summary"])}</p>'
            '</div>'
            f'<div class="hl-author b-mono">{_e(h["author"])}</div>'
            "</article>"
            for h in hl_items
        )
        inner = f'{quote_block}<div class="sc-grid-2">{tiles}</div>'
    else:
        # 3x4 shows up to 4 highlights; 1x1 / line-square shows up to 3 (3rd spans 2 cols cleanly)
        max_hl = 4 if fmt_id == "3x4" else 3
        hl_items = normalized["highlights"][:max_hl]
        cards = []
        for idx, h in enumerate(hl_items):
            span = " span-2" if (len(hl_items) == 3 and idx == 2) else ""
            cards.append(
                f'<article class="b-tile sc-mini-tile{span}">'
                '<div>'
                f'<div class="hl-top" style="margin-bottom:10px;"><span class="b-pill b-pill-soft b-mono">{_e(h["channel"])}</span><span class="hl-idx b-mono">#{_e(h["index"])}</span></div>'
                f'<h3 class="sc-mini-title" data-t="sc1-h-{h["index"]}">{_e(h["title"])}</h3>'
                f'<p class="sc-mini-sum" style="margin-top:8px;">{_e(h["summary"])}</p>'
                '</div>'
                f'<div class="hl-author b-mono">{_e(h["author"])}</div>'
                "</article>"
            )
        inner = f'{quote_block}<div class="sc-grid-2">{"".join(cards)}</div>'

    return {
        "title": f"{normalized['community']['name']} · Card 01 ({fmt_id})",
        "body": _card_chrome(normalized, palette, fmt_id, lbl["card1_tag"], inner),
    }


def _card_02_resources(normalized: dict[str, Any], palette: dict[str, Any], fmt_id: str) -> dict[str, str]:
    lbl = UI_LABELS[normalized["lang"]]
    metrics = normalized["metrics"]
    resources = normalized["resources"]

    def _kpi_block(items: list[dict[str, str]]) -> str:
        if not items:
            return ""
        cols = f"kpi-{len(items)}"
        out = []
        for idx, m in enumerate(items):
            is_sec = idx == 1
            cls = "b-tile kpi-tile is-sec b-tile-sec" if is_sec else "b-tile kpi-tile"
            delta_el = (
                f'<span class="b-pill {"b-pill-sec" if is_sec else "b-pill-soft"} b-mono">{_e(m["delta"])}</span>'
                if m["delta"]
                else ""
            )
            out.append(
                f'<div class="{cls}">'
                f'<div class="kpi-head"><span class="kpi-lbl">{_e(m["label"])}</span>{delta_el}</div>'
                f'<div class="kpi-val b-mono" data-t="sc2-m-{idx}">{_e(m["value"])}</div>'
                f'<div class="kpi-src">{_e(lbl["source"])}: {_e(m["source"])}</div>'
                "</div>"
            )
        return f'<section class="row-kpi {cols}">{"".join(out)}</section>'

    if fmt_id == "kakao-hero":
        res_show = resources[:2]
        res_stack = "".join(
            '<article class="b-tile res-tile" style="flex:1;">'
            f'<div class="res-top"><span class="b-pill b-pill-soft b-mono">{_e(r["kind"])}</span><span class="b-mono hl-idx">{_e(r["shared_by"])}</span></div>'
            f'<h3 class="res-title" data-t="sc2-r-{i}">{_e(r["title"])}</h3>'
            f'<p class="res-note">{_e(r["note"])}</p>'
            "</article>"
            for i, r in enumerate(res_show)
        )
        if metrics:
            m0 = metrics[0]
            left = (
                '<div class="b-tile b-tile-spot kpi-tile" style="justify-content:space-between;">'
                f'<div class="b-dot-tr">{svg_dot_matrix(palette["spotlight_ink"], 4, 3)}</div>'
                f'<span class="b-pill b-pill-spot b-mono" style="align-self:flex-start;">{_e(lbl["metrics"])}</span>'
                f'<div class="kpi-val b-mono" style="color:var(--spot-ink);font-size:40px;">{_e(m0["value"])}</div>'
                f'<div class="kpi-lbl" style="color:var(--spot-ink);">{_e(m0["label"])}</div>'
                f'<div class="kpi-src" style="color:var(--spot-muted);border-color:rgba(255,255,255,0.18);">{_e(lbl["source"])}: {_e(m0["source"])}</div>'
                "</div>"
            )
            inner = f'<div class="sc-grid-asym">{left}<div style="display:flex;flex-direction:column;gap:9px;min-height:0;">{res_stack}</div></div>'
        else:
            inner = f'<div class="sc-grid-2">{res_stack}</div>'
    elif fmt_id == "kakao-wide":
        kpi_part = _kpi_block(metrics[:2])
        res_show = resources[:3] if not metrics else resources[:2]
        res_cards = []
        for i, r in enumerate(res_show):
            span = " span-2" if (len(res_show) == 3 and i == 2) else ""
            res_cards.append(
                f'<article class="b-tile res-tile{span}">'
                f'<div class="res-top"><span class="b-pill b-pill-soft b-mono">{_e(r["kind"])}</span><span class="b-mono hl-idx">R{i + 1:02d}</span></div>'
                f'<h3 class="res-title" data-t="sc2-r-{i}">{_e(r["title"])}</h3>'
                f'<p class="res-note">{_e(r["note"])}</p>'
                f'<div class="res-by b-mono">{_e(lbl["shared_by"])}: {_e(r["shared_by"])}</div>'
                "</article>"
            )
        inner = f'{kpi_part}<div class="sc-grid-2">{"".join(res_cards)}</div>'
    else:
        banner_html = ""
        if fmt_id == "3x4":
            banner_html = (
                '<section class="b-tile b-tile-spot sc-banner-spot">'
                f'<div class="b-dot-tr">{svg_dot_matrix(palette["spotlight_ink"], 5, 3)}</div>'
                '<div style="min-width:0;">'
                f'<span class="b-pill b-pill-spot b-mono" style="margin-bottom:12px;">{_e(lbl["metrics"])} &amp; {_e(lbl["resources"])}</span>'
                f'<h2 class="sc-banner-h" data-t="sc2-h">{_e(normalized["headline"])}</h2>'
                f'<p class="sc-banner-sub">{_e(normalized["subtitle"])}</p>'
                "</div>"
                '<div class="sc-banner-stat">'
                f'<div class="sc-banner-big b-mono">{len(resources):02d}</div>'
                f'<div class="b-mono" style="font-size:12px;color:var(--spot-muted);margin-top:4px;">{_e(lbl["items_unit"])}</div>'
                "</div>"
                "</section>"
            )
        kpi_part = _kpi_block(metrics[:3])
        max_res = 4 if fmt_id == "3x4" else 3
        res_show = resources[:max_res]
        res_cards = []
        for i, r in enumerate(res_show):
            span = " span-2" if (len(res_show) % 2 == 1 and i == len(res_show) - 1) else ""
            res_cards.append(
                f'<article class="b-tile res-tile{span}">'
                f'<div class="res-top"><span class="b-pill b-pill-soft b-mono">{_e(r["kind"])}</span><span class="b-mono hl-idx">R{i + 1:02d}</span></div>'
                f'<h3 class="res-title" data-t="sc2-r-{i}">{_e(r["title"])}</h3>'
                f'<p class="res-note">{_e(r["note"])}</p>'
                f'<div class="res-by b-mono">{_e(lbl["shared_by"])}: {_e(r["shared_by"])}</div>'
                "</article>"
            )
        inner = f'{banner_html}{kpi_part}<div class="sc-grid-2">{"".join(res_cards)}</div>'

    return {
        "title": f"{normalized['community']['name']} · Card 02 ({fmt_id})",
        "body": _card_chrome(normalized, palette, fmt_id, lbl["card2_tag"], inner),
    }


def _card_03_upcoming(normalized: dict[str, Any], palette: dict[str, Any], fmt_id: str) -> dict[str, str]:
    lbl = UI_LABELS[normalized["lang"]]
    issue = normalized["issue"]
    events = normalized["upcoming_events"]
    action = normalized["next_action"]
    cta_label = action["cta_label"] or lbl["action"]

    max_ev = 2 if fmt_id in ("kakao-wide", "kakao-hero") else (4 if fmt_id == "3x4" else 3)
    ev_rows = "".join(
        '<div class="ev-row">'
        '<div class="ev-when">'
        f'<div class="ev-date b-mono">{_e(ev["date"])}</div>'
        f'<div class="ev-time b-mono">{_e(ev["time"])}</div>'
        "</div>"
        '<div class="ev-info">'
        f'<div class="ev-title" data-t="sc3-ev-{i}">{_e(ev["title"])}</div>'
        f'<div class="ev-meta">{_e(lbl["host"])}: {_e(ev["host"])}' + (f' · {_e(ev["detail"])}' if ev["detail"] and fmt_id != "kakao-hero" else "") + "</div>"
        "</div>"
        "</div>"
        for i, ev in enumerate(events[:max_ev])
    )
    ev_card = (
        '<section class="b-tile ev-tile" style="flex:1;">'
        f'<div class="b-sec-bar" style="margin:0;"><div class="b-sec-title b-mono">{svg_icon("calendar", palette["accent_soft_ink"], 15)}<span>{_e(lbl["upcoming"])}</span></div><span class="b-pill b-mono">{_e(issue["timezone"])}</span></div>'
        f'<div class="ev-list" style="flex:1;justify-content:center;">{ev_rows}</div>'
        "</section>"
    )

    if fmt_id == "kakao-hero":
        act_card = (
            '<section class="b-tile b-tile-act act-tile">'
            f'<div><span class="b-pill b-pill-acc b-mono">{_e(lbl["action"])}</span></div>'
            f'<h3 class="act-title" data-t="sc3-act">{_e(action["title"])}</h3>'
            f'<p class="act-detail">{_e(action["detail"])}</p>'
            f'<div class="b-mono" style="font-size:11px;font-weight:700;color:var(--acc-soft-ink);padding-top:4px;">{_e(cta_label)}</div>'
            "</section>"
        )
        inner = f'<div class="sc-grid-asym">{ev_card}{act_card}</div>'
    elif fmt_id == "kakao-wide":
        act_card = (
            '<section class="b-tile b-tile-act" style="padding:16px 18px;display:flex;align-items:center;justify-content:space-between;gap:14px;">'
            '<div style="display:flex;flex-direction:column;gap:5px;">'
            f'<span class="b-pill b-pill-acc b-mono" style="align-self:flex-start;">{_e(lbl["action"])}</span>'
            f'<h3 class="act-title" data-t="sc3-act">{_e(action["title"])}</h3>'
            f'<p class="act-detail">{_e(action["detail"])}</p>'
            "</div>"
            f'<span class="b-pill b-pill-soft b-mono" style="flex-shrink:0;">{_e(cta_label)}</span>'
            "</section>"
        )
        inner = f"{ev_card}{act_card}"
    else:
        banner_html = ""
        if fmt_id == "3x4":
            banner_html = (
                '<section class="b-tile b-tile-spot sc-banner-spot">'
                f'<div class="b-dot-tr">{svg_dot_matrix(palette["spotlight_ink"], 5, 3)}</div>'
                '<div style="min-width:0;">'
                f'<span class="b-pill b-pill-spot b-mono" style="margin-bottom:12px;">{_e(issue["week"])} · {_e(issue["timezone"])}</span>'
                f'<h2 class="sc-banner-h" data-t="sc3-h">{_e(lbl["upcoming"])}</h2>'
                f'<p class="sc-banner-sub">{_e(normalized["headline"])}</p>'
                "</div>"
                '<div class="sc-banner-stat">'
                f'<div class="sc-banner-big b-mono">{len(events):02d}</div>'
                f'<div class="b-mono" style="font-size:12px;color:var(--spot-muted);margin-top:4px;">{_e(lbl["sessions_unit"])}</div>'
                "</div>"
                "</section>"
            )
        qr_visual = (
            '<img class="b-qr-img" data-asset-id="qr" alt="Community QR" />'
            if normalized["has_qr"]
            else svg_qr_placeholder(palette["accent_soft_ink"], palette["tile_alt"])
        )
        act_card = (
            '<section class="b-tile b-tile-act" style="padding:24px 26px;display:grid;grid-template-columns:1fr auto;gap:20px;align-items:center;">'
            '<div style="display:flex;flex-direction:column;gap:10px;">'
            f'<span class="b-pill b-pill-acc b-mono" style="align-self:flex-start;">{_e(lbl["action"])}</span>'
            f'<h3 class="act-title" data-t="sc3-act">{_e(action["title"])}</h3>'
            f'<p class="act-detail">{_e(action["detail"])}</p>'
            "</div>"
            '<div style="display:flex;flex-direction:column;align-items:center;gap:6px;">'
            f"{qr_visual}"
            f'<span class="b-mono" style="font-size:11px;font-weight:700;color:var(--muted);">{_e(cta_label)}</span>'
            "</div>"
            "</section>"
        )
        inner = f"{banner_html}{ev_card}{act_card}"

    return {
        "title": f"{normalized['community']['name']} · Card 03 ({fmt_id})",
        "body": _card_chrome(normalized, palette, fmt_id, lbl["card3_tag"], inner),
    }


def build_overview_16x9(
    normalized: dict[str, Any],
    palette: dict[str, Any],
    primary_ratio: str,
    contrast: dict[str, Any],
) -> dict[str, str]:
    """Build 1600x900 widescreen issue overview sheet binding local rendered PNG previews."""
    lbl = UI_LABELS[normalized["lang"]]
    comm = normalized["community"]
    issue = normalized["issue"]
    spec = CARD_FORMATS[primary_ratio]
    theme_lbl = palette["label"].get(normalized["lang"], palette["label"]["en"])

    body = (
        '<main class="overview-16x9" data-canvas="1600x900">'
        '<header class="b-tile ov-head">'
        '<div style="display:flex;align-items:center;gap:14px;">'
        f'{_brand_block(normalized, palette, small=True)}'
        f'<div class="ov-title">{_e(lbl["overview_title"])} · {_e(normalized["headline"])}</div>'
        "</div>"
        '<div class="ov-pills">'
        f'<span class="b-pill b-pill-soft b-mono">{_e(issue["week"])} / {_e(issue["number"])}</span>'
        f'<span class="b-pill b-mono">{_e(theme_lbl)}</span>'
        f'<span class="b-pill b-pill-sec b-mono">WCAG {contrast["min_measured"]:.1f}:1 PASS</span>'
        "</div>"
        "</header>"
        '<div class="ov-grid">'
        '<section class="b-tile ov-pane">'
        f'<div class="ov-pane-lbl b-mono"><span>{_e(lbl["overview_long"])}</span><span>PNG</span></div>'
        '<div class="ov-long-wrap"><img data-asset-id="overview-long" alt="Long digest preview" /></div>'
        "</section>"
        '<section class="b-tile ov-pane">'
        f'<div class="ov-pane-lbl b-mono"><span>3 STANDALONE SHARE CARDS ({_e(primary_ratio.upper())})</span><span>{spec["width"]}×{spec["height"]}</span></div>'
        '<div class="ov-cards-grid">'
        '<div class="ov-card-slot">'
        f'<div class="ov-pane-lbl b-mono"><span>{_e(lbl["overview_c1"])}</span></div>'
        '<div class="ov-card-img"><img data-asset-id="overview-card-01" alt="Share card 01" /></div>'
        "</div>"
        '<div class="ov-card-slot">'
        f'<div class="ov-pane-lbl b-mono"><span>{_e(lbl["overview_c2"])}</span></div>'
        '<div class="ov-card-img"><img data-asset-id="overview-card-02" alt="Share card 02" /></div>'
        "</div>"
        '<div class="ov-card-slot">'
        f'<div class="ov-pane-lbl b-mono"><span>{_e(lbl["overview_c3"])}</span></div>'
        '<div class="ov-card-img"><img data-asset-id="overview-card-03" alt="Share card 03" /></div>'
        "</div>"
        "</div>"
        "</section>"
        "</div>"
        "</main>"
    )
    return {"title": f"{comm['name']} · {issue['week']} Overview", "body": body}


def build_digest_kit(
    normalized: dict[str, Any],
    palette: dict[str, Any],
    contrast: dict[str, Any],
) -> dict[str, Any]:
    """Assemble shared CSS, long digest page, all requested share card sets, and optional 16:9 overview."""
    css = build_shared_css(palette, normalized["lang"])
    long_page = build_long_digest(normalized, palette)

    card_groups: list[dict[str, Any]] = []
    if not normalized["only_long"]:
        for fmt_id in normalized["card_formats"]:
            spec = CARD_FORMATS[fmt_id]
            card_groups.append({
                "format": fmt_id,
                "width": spec["width"],
                "height": spec["height"],
                "label": spec["label"],
                "pages": [
                    _card_01_highlight(normalized, palette, fmt_id),
                    _card_02_resources(normalized, palette, fmt_id),
                    _card_03_upcoming(normalized, palette, fmt_id),
                ],
            })

    kit: dict[str, Any] = {
        "css": css,
        "rules": {
            "minHeight": 1100,
            "maxHeight": 4200,
        },
        "long": long_page,
        "cards": card_groups,
    }
    if not normalized["only_long"] and not normalized["skip_overview"] and card_groups:
        kit["overview"] = build_overview_16x9(
            normalized,
            palette,
            card_groups[0]["format"],
            contrast,
        )
    return kit
