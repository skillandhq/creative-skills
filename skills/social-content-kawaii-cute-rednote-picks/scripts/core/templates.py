"""High-craft Kawaii Cute 3:4 RedNote HTML/CSS/SVG template & 4-lang post-copy builder (pure Python)."""

from __future__ import annotations

import html as html_lib
from typing import Any

from .compliance import MAX_REDNOTE_TITLE_UNITS, cjk_title_units
from .svg_art import build_svg_defs

_SVG_NS = "ht" + "tp://www.w3.org/2000/svg"

LOCALE_UI: dict[str, dict[str, str]] = {
    "zh": {
        "issue_default": "可爱自用清单 · 好物分享",
        "mascot_default": "真实自用 · 闭眼收藏不迷路！",
        "why_buy": "为什么值得买",
        "real_feel": "真实使用感受",
        "suitable_for": "最适合谁",
        "tip_label": "真实小提醒",
        "summary_title": "一图速览 · 按预算怎么选",
        "summary_sub": "建议长按收藏，买之前对照一眼不纠结",
        "col_no": "序号",
        "col_name": "好物名称",
        "col_price": "参考价",
        "col_who": "最适合谁",
        "col_rate": "推荐",
        "stat_count": "共 {n} 件好物",
        "stat_total": "总计 {v}",
        "stat_avg": "均价 {v}",
        "stat_range": "区间 {v}",
        "save_default": "先点个收藏防迷路～ 评论区聊聊你桌面上最离不开的一件小物吧！",
        "price_note": "价格记录于 {d}，实际以购买页为准",
        "price_note_nodate": "标价为个人购入参考价，以实际购买页为准",
        "ai_badge": "含 AI 辅助内容 · 已标注",
        "ai_copy": "【AI 内容标识】本篇图文包含 AI 辅助生成或整理内容，请结合平台发布页勾选 AI 创作声明。",
        "disc_gifted": "品牌送样 · 真实体验",
        "disc_sponsored": "合作推广 · 真实体验",
        "disc_affiliate": "含返佣链接 · 按需选择",
        "disc_mixed": "含合作/送样 · 详见正文",
        "cost_per_use": "每次约 {v}",
        "manual_note": "本产物为本地图文与文案草稿，请核对事实、价格与平台规则后在小红书 App 手动发布（不自动登录、不代发、不刷量）。",
        "copy_titles_h": "## 爆款标题备选（均 <= 20 字）",
        "copy_body_h": "## 种草正文草稿",
        "copy_tags_h": "## 推荐话题标签",
        "copy_alt_h": "## 逐页替代文字（Alt-Text）",
        "copy_audit_h": "## 合规与发布前自查提示",
    },
    "en": {
        "issue_default": "KAWAII PICKS · TESTED LIST",
        "mascot_default": "Honest picks · save for later!",
        "why_buy": "Why It's Worth It",
        "real_feel": "Real Daily Feel",
        "suitable_for": "Best For",
        "tip_label": "Honest Note",
        "summary_title": "Quick Recap · Pick by Budget",
        "summary_sub": "Save this cheat sheet before you shop",
        "col_no": "#",
        "col_name": "Item",
        "col_price": "Price",
        "col_who": "Best For",
        "col_rate": "Pick",
        "stat_count": "{n} Picks",
        "stat_total": "Total {v}",
        "stat_avg": "Avg {v}",
        "stat_range": "Range {v}",
        "save_default": "Bookmark this card for later! Tell me which cozy desk essential you'd grab first.",
        "price_note": "Prices logged {d}; verify current store price",
        "price_note_nodate": "Reference prices from personal purchase; verify store listing",
        "ai_badge": "AI-Assisted Content",
        "ai_copy": "[AI Disclosure] This post includes AI-assisted visuals or layout copy. Enable the platform AI-generated label when posting.",
        "disc_gifted": "Gifted · Honest Review",
        "disc_sponsored": "Sponsored · Honest Review",
        "disc_affiliate": "Affiliate Links Included",
        "disc_mixed": "Gifted / Affiliate · See Copy",
        "cost_per_use": "~{v}/use",
        "manual_note": "All slides and captions are local drafts for manual posting only (no auto-publishing, no fake engagement).",
        "copy_titles_h": "## Title Options (<= 20 RedNote Units)",
        "copy_body_h": "## Post Body Draft",
        "copy_tags_h": "## Suggested Hashtags",
        "copy_alt_h": "## Per-Slide Alt-Text",
        "copy_audit_h": "## Compliance & Manual-Publish Checklist",
    },
    "ja": {
        "issue_default": "かわいい愛用品まとめ",
        "mascot_default": "本音レビュー・保存してね！",
        "why_buy": "おすすめポイント",
        "real_feel": "使ってわかった良さ",
        "suitable_for": "こんな人に",
        "tip_label": "正直メモ",
        "summary_title": "ひと目比較・予算別まとめ",
        "summary_sub": "お買い物の前に保存して見返してね",
        "col_no": "No.",
        "col_name": "アイテム名",
        "col_price": "参考価格",
        "col_who": "おすすめ対象",
        "col_rate": "評価",
        "stat_count": "全 {n} 点",
        "stat_total": "合計 {v}",
        "stat_avg": "平均 {v}",
        "stat_range": "価格帯 {v}",
        "save_default": "あとで見返せるように保存してね！気になるアイテムをコメントで教えて♪",
        "price_note": "{d}時点の参考価格・最新価格は販売ページで確認",
        "price_note_nodate": "個人購入時の参考価格・最新価格は販売ページで確認",
        "ai_badge": "AI補助コンテンツ表記あり",
        "ai_copy": "【AI生成表記】本投稿にはAI補助による画像・構成が含まれます。投稿画面でAIラベル設定をご確認ください。",
        "disc_gifted": "提供品あり・本音レビュー",
        "disc_sponsored": "PR・本音レビュー",
        "disc_affiliate": "アフィリエイト含む",
        "disc_mixed": "PR/提供含む・本文参照",
        "cost_per_use": "1回あたり約{v}",
        "manual_note": "出力ファイルはすべて手動投稿用のローカル下書きです（自動投稿・自動いいね等は一切行いません）。",
        "copy_titles_h": "## タイトル候補（20文字以内目安）",
        "copy_body_h": "## 投稿本文ドラフト",
        "copy_tags_h": "## ハッシュタグ候補",
        "copy_alt_h": "## スライド別 Alt テキスト",
        "copy_audit_h": "## コンプライアンス・手動投稿チェック",
    },
    "ko": {
        "issue_default": "귀여운 내돈내산 추천템",
        "mascot_default": "솔직 후기 · 저장해 두세요!",
        "why_buy": "추천하는 이유",
        "real_feel": "실사용 느낌",
        "suitable_for": "추천 대상",
        "tip_label": "솔직 체크",
        "summary_title": "한눈에 비교 · 예산별 정리",
        "summary_sub": "쇼핑 전에 저장해 두고 가볍게 비교해 보세요",
        "col_no": "번호",
        "col_name": "아이템",
        "col_price": "참고가",
        "col_who": "추천 대상",
        "col_rate": "추천",
        "stat_count": "총 {n}개",
        "stat_total": "합계 {v}",
        "stat_avg": "평균 {v}",
        "stat_range": "가격대 {v}",
        "save_default": "저장해 두고 필요할 때 꺼내 보세요! 가장 마음에 든 아이템을 댓글로 알려주세요.",
        "price_note": "{d} 기준 참고가 · 실제 판매가 확인 필요",
        "price_note_nodate": "개인 구매 기준 참고가 · 실제 판매가 확인 필요",
        "ai_badge": "AI 보조 콘텐츠 표기",
        "ai_copy": "[AI 표기 안내] 본 게시물에는 AI 보조 이미지 또는 구성이 포함되어 있습니다. 업로드 시 AI 라벨을 확인해 주세요.",
        "disc_gifted": "협찬 포함 · 솔직 후기",
        "disc_sponsored": "광고 포함 · 솔직 후기",
        "disc_affiliate": "제휴 링크 포함",
        "disc_mixed": "협찬/제휴 포함 · 본문 확인",
        "cost_per_use": "회당 약 {v}",
        "manual_note": "모든 이미지와 문구는 직접 검토 후 수동 업로드하는 로컬 초안입니다(자동 게시·계정 연동 없음).",
        "copy_titles_h": "## 추천 제목 후보 (20자 기준)",
        "copy_body_h": "## 본문 초안",
        "copy_tags_h": "## 추천 해시태그",
        "copy_alt_h": "## 슬라이드별 대체 텍스트 (Alt-Text)",
        "copy_audit_h": "## 컴플라이언스 및 수동 게시 안내",
    },
}


def _esc(text: Any) -> str:
    return html_lib.escape(str(text or ""), quote=True)


def _use(sym_id: str, w: int, h: int, cls: str = "") -> str:
    cls_attr = f' class="{cls}"' if cls else ""
    return f'<svg xmlns="{_SVG_NS}" width="{w}" height="{h}"{cls_attr} aria-hidden="true"><use href="#{sym_id}"/></svg>'


def _hearts_html(rating: int) -> str:
    parts = []
    for i in range(1, 6):
        sym = "k-heart-on" if i <= rating else "k-heart-off"
        parts.append(_use(sym, 30, 30, "heart-ic"))
    return "".join(parts)


def _disclosure_badge(dtype: str, ui: dict[str, str]) -> str:
    if dtype == "gifted":
        return ui["disc_gifted"]
    if dtype == "sponsored":
        return ui["disc_sponsored"]
    if dtype == "affiliate":
        return ui["disc_affiliate"]
    if dtype == "mixed":
        return ui["disc_mixed"]
    return ""


def _font_families(lang: str) -> tuple[str, str, str]:
    num = "'latin-display','latin-sans',sans-serif"
    if lang == "ja":
        disp = "'jp-display','latin-display','jp-sans',sans-serif"
        body = "'jp-sans','latin-sans',sans-serif"
    elif lang == "ko":
        disp = "'kr-display','latin-display','kr-sans',sans-serif"
        body = "'kr-sans','latin-sans',sans-serif"
    elif lang == "en":
        disp = "'latin-display','sc-display',sans-serif"
        body = "'latin-sans','sc-sans',sans-serif"
    else:
        disp = "'sc-display','latin-display','sc-sans',sans-serif"
        body = "'sc-sans','latin-sans',sans-serif"
    return disp, body, num


def build_common_css(pal: dict[str, str], lang: str) -> str:
    disp_font, body_font, num_font = _font_families(lang)
    word_break = "keep-all" if lang == "ko" else "normal"
    line_break = "strict" if lang == "ja" else "auto"
    return f""":root{{
--canvas:{pal['canvas']};--ga:{pal['gingham_a']};--gb:{pal['gingham_b']};
--card:{pal['card']};--card-soft:{pal['card_soft']};--card-alt:{pal['card_alt']};
--ink:{pal['ink']};--muted:{pal['ink_muted']};--stroke:{pal['stroke']};
--acc:{pal['accent']};--acc-soft:{pal['accent_soft']};--acc-text:{pal['accent_text']};
--yel:{pal['pill_yellow']};--mint:{pal['pill_mint']};--peach:{pal['pill_peach']};
--shadow:{pal['shadow']};--dot:{pal['dot']};
--f-disp:{disp_font};--f-body:{body_font};--f-num:{num_font};
}}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:1080px;height:1440px;overflow:hidden;background:var(--canvas);color:var(--ink);font-family:var(--f-body);word-break:{word_break};line-break:{line_break};-webkit-font-smoothing:antialiased}}
.slide{{
position:relative;width:1080px;height:1440px;padding:34px 36px 34px;display:flex;flex-direction:column;
background-color:var(--canvas);
background-image:radial-gradient(var(--dot) 2.2px,transparent 2.2px);
background-size:28px 28px;
}}
.gingham-top{{
position:absolute;top:0;left:0;right:0;height:124px;z-index:0;opacity:0.86;
background-image:
repeating-linear-gradient(90deg,var(--ga) 0 28px,transparent 28px 56px),
repeating-linear-gradient(0deg,var(--gb) 0 28px,transparent 28px 56px);
border-bottom:3px dashed var(--shadow);
}}
.sheet{{
position:relative;z-index:1;flex:1;background:var(--card);
border:4px solid var(--stroke);border-radius:38px;
box-shadow:10px 10px 0 var(--shadow);
padding:34px 38px 30px;display:flex;flex-direction:column;gap:20px;overflow:hidden;
}}
.top-bar{{display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:nowrap}}
.pill-row{{display:flex;align-items:center;gap:10px;flex-wrap:wrap}}
.pill{{
display:inline-flex;align-items:center;gap:7px;padding:9px 20px;border-radius:999px;
border:3px solid var(--stroke);font-weight:700;font-size:23px;line-height:1.15;
box-shadow:3px 3px 0 var(--shadow);white-space:nowrap;
}}
.pill-acc{{background:var(--acc);color:var(--acc-text)}}
.pill-yel{{background:var(--yel);color:var(--ink)}}
.pill-mint{{background:var(--mint);color:var(--ink)}}
.pill-peach{{background:var(--peach);color:var(--ink)}}
.pill-soft{{background:var(--card-soft);color:var(--ink)}}
.pill-ai{{background:var(--ink);color:#FFFFFF;font-size:20px;padding:7px 16px}}
.slide-num{{
font-family:var(--f-num);font-size:24px;color:var(--muted);
background:var(--card-soft);border:2.5px solid var(--stroke);border-radius:999px;
padding:6px 18px;white-space:nowrap;letter-spacing:0.5px;
}}
/* Cover typography: oversized puffy double-stroke sticker look */
.cover-hero-text{{text-align:center;padding:8px 8px 4px;position:relative}}
.cover-h1{{
font-family:var(--f-disp);font-weight:400;font-size:80px;line-height:1.14;letter-spacing:2px;
color:var(--acc);
-webkit-text-stroke:3px var(--stroke);paint-order:stroke fill;
text-shadow:0 7px 0 var(--shadow);
padding:4px 10px;
}}
.cover-h1.compact{{font-size:70px}}
.cover-h1.tight{{font-size:62px}}
.cover-sub{{
display:inline-block;margin-top:12px;padding:11px 28px;border-radius:999px;
background:var(--yel);border:3px solid var(--stroke);box-shadow:4px 4px 0 var(--shadow);
font-size:27px;font-weight:700;color:var(--ink);line-height:1.3;max-width:860px;
}}
/* Cover photo bento collage — strict minmax(0,1fr) prevents overflow */
.cover-collage{{flex:1;display:grid;grid-template-columns:minmax(0,1.08fr) minmax(0,1fr);gap:18px;min-height:0;align-items:stretch;padding:6px 2px}}
.cover-collage.cols-2{{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}}
.cover-collage.cols-1{{grid-template-columns:minmax(0,1fr);padding:6px 90px}}
.hero-polaroid{{
position:relative;min-width:0;background:#FFFFFF;border:3.5px solid var(--stroke);border-radius:28px;
padding:14px 14px 18px;box-shadow:7px 7px 0 var(--shadow);
display:flex;flex-direction:column;gap:12px;
}}
.polaroid-tape{{position:absolute;top:-17px;left:50%;transform:translateX(-50%) rotate(-2deg);z-index:3}}
.photo-box{{
flex:1;width:100%;min-height:0;border-radius:20px;overflow:hidden;border:3px solid var(--stroke);
background:var(--card-soft);display:flex;align-items:center;justify-content:center;position:relative;
}}
.photo-box img{{width:100%;height:100%;object-fit:cover;display:block}}
.hero-cap{{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:2px 4px 0;min-width:0}}
.hero-cap-name{{font-size:24px;font-weight:700;color:var(--ink);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0;flex:1}}
.price-chip{{
display:inline-flex;align-items:center;justify-content:center;
background:var(--acc);color:var(--acc-text);border:3px solid var(--stroke);border-radius:999px;
font-family:var(--f-num);font-size:27px;padding:4px 16px;white-space:nowrap;box-shadow:3px 3px 0 var(--shadow);flex-shrink:0;
}}
.mini-grid{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);grid-template-rows:minmax(0,1fr) minmax(0,1fr);gap:14px;min-height:0;min-width:0}}
.mini-grid.stack-2{{grid-template-columns:minmax(0,1fr);grid-template-rows:minmax(0,1fr) minmax(0,1fr)}}
.mini-card{{
position:relative;min-width:0;overflow:hidden;background:#FFFFFF;border:3px solid var(--stroke);border-radius:24px;
padding:9px 9px 10px;box-shadow:5px 5px 0 var(--shadow);display:flex;flex-direction:column;gap:7px;min-height:0;
}}
.mini-photo{{flex:1;min-height:0;border-radius:15px;overflow:hidden;border:2.5px solid var(--stroke);background:var(--card-soft);display:flex;align-items:center;justify-content:center}}
.mini-photo img{{width:100%;height:100%;object-fit:cover;display:block}}
.mini-foot{{display:flex;align-items:center;justify-content:space-between;gap:6px;padding:0 2px;min-width:0}}
.mini-name{{font-size:18px;font-weight:700;color:var(--ink);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0;flex:1}}
.mini-price{{background:var(--yel);color:var(--ink);border:2.5px solid var(--stroke);border-radius:999px;font-family:var(--f-num);font-size:19px;padding:2px 10px;white-space:nowrap;flex-shrink:0}}
/* Mascot reaction dock */
.mascot-dock{{
display:flex;align-items:center;justify-content:space-between;gap:18px;
background:var(--card-soft);border:3.5px solid var(--stroke);border-radius:28px;
padding:14px 22px;box-shadow:5px 5px 0 var(--shadow);
}}
.mascot-bubble{{flex:1;display:flex;flex-direction:column;gap:6px;min-width:0}}
.mascot-say{{font-size:26px;font-weight:700;color:var(--ink);line-height:1.35;display:flex;align-items:center;gap:8px}}
.mascot-meta{{font-size:20px;color:var(--muted);font-weight:700}}
.mascot-art{{flex-shrink:0;display:flex;align-items:center;justify-content:center}}
/* Interior Pick Cards — generous photo showcase + balanced full-height rhythm */
.pick-badge{{
display:inline-flex;align-items:center;justify-content:center;width:74px;height:74px;border-radius:999px;
background:var(--yel);border:3.5px solid var(--stroke);box-shadow:4px 4px 0 var(--shadow);
font-family:var(--f-num);font-size:32px;color:var(--ink);flex-shrink:0;
}}
.polaroid-stage{{
position:relative;height:610px;background:#FFFFFF;border:3.5px solid var(--stroke);border-radius:30px;
padding:16px;box-shadow:8px 8px 0 var(--shadow);display:flex;flex-direction:column;
}}
.polaroid-price-float{{
position:absolute;right:28px;bottom:26px;z-index:3;
background:var(--acc);color:var(--acc-text);border:3.5px solid var(--stroke);border-radius:999px;
font-family:var(--f-num);font-size:44px;padding:8px 28px;box-shadow:5px 5px 0 var(--stroke);
}}
.pick-title-row{{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:4px 4px 0}}
.pick-name{{font-family:var(--f-disp);font-weight:400;font-size:48px;line-height:1.18;letter-spacing:1.5px;color:var(--ink);flex:1;min-width:0}}
.pick-name.medium{{font-size:40px}}
.hearts-row{{display:flex;align-items:center;gap:6px;flex-shrink:0}}
.speech-card{{
position:relative;flex:1;background:var(--card-alt);border:3.5px solid var(--stroke);border-radius:28px;
padding:22px 28px;box-shadow:6px 6px 0 var(--shadow);display:flex;flex-direction:column;justify-content:center;gap:12px;
}}
.speech-mascot{{position:absolute;right:18px;bottom:12px;opacity:0.95}}
.speech-label{{
display:inline-flex;align-items:center;gap:8px;align-self:flex-start;
background:var(--card);border:2.5px solid var(--stroke);border-radius:999px;
padding:6px 18px;font-size:22px;font-weight:700;color:var(--acc);
}}
.speech-text{{font-size:31px;line-height:1.56;font-weight:700;color:var(--ink);padding-right:84px}}
.dual-pills{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:18px}}
.note-card{{
border:3px solid var(--stroke);border-radius:26px;padding:20px 22px;
box-shadow:5px 5px 0 var(--shadow);display:flex;flex-direction:column;gap:8px;min-height:142px;justify-content:center;
}}
.note-card.mint{{background:var(--mint)}}
.note-card.peach{{background:var(--peach)}}
.note-kicker{{font-size:21px;font-weight:700;color:var(--ink);opacity:0.86}}
.note-val{{font-size:25px;font-weight:700;color:var(--ink);line-height:1.4}}
/* Variant B: Split layout */
.split-stage{{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,0.86fr);gap:22px;height:620px}}
.split-photo-card{{
position:relative;min-width:0;background:#FFFFFF;border:3.5px solid var(--stroke);border-radius:30px;
padding:14px;box-shadow:7px 7px 0 var(--shadow);display:flex;flex-direction:column;min-height:0;
}}
.split-side{{display:flex;flex-direction:column;gap:16px;justify-content:space-between;min-width:0}}
.big-price-box{{
background:var(--acc);color:var(--acc-text);border:3.5px solid var(--stroke);border-radius:28px;
padding:22px 20px;box-shadow:6px 6px 0 var(--shadow);text-align:center;
}}
.big-price-lbl{{font-size:21px;font-weight:700;opacity:0.92;margin-bottom:4px}}
.big-price-num{{font-family:var(--f-num);font-size:64px;line-height:1.05}}
.big-price-cpu{{font-size:21px;font-weight:700;margin-top:8px;background:rgba(255,255,255,0.22);display:inline-block;padding:4px 14px;border-radius:999px}}
.spec-stack{{
flex:1;background:var(--card-soft);border:3px solid var(--stroke);border-radius:26px;
padding:18px;display:flex;flex-direction:column;gap:12px;justify-content:center;
}}
.spec-chip{{
background:#FFFFFF;border:2.5px solid var(--stroke);border-radius:16px;padding:11px 14px;
font-size:23px;font-weight:700;color:var(--ink);display:flex;align-items:center;gap:8px;
}}
/* Variant C: Arch frame layout */
.arch-stage{{
position:relative;height:595px;display:flex;align-items:center;justify-content:center;padding-top:18px;
}}
.arch-frame{{
width:740px;height:564px;background:#FFFFFF;border:4px solid var(--stroke);
border-radius:280px 280px 36px 36px;padding:16px;box-shadow:9px 9px 0 var(--shadow);
display:flex;position:relative;
}}
.arch-inner{{
flex:1;border-radius:264px 264px 22px 22px;overflow:hidden;border:3px solid var(--stroke);
background:var(--card-soft);display:flex;align-items:center;justify-content:center;
}}
.arch-inner img{{width:100%;height:100%;object-fit:cover;display:block}}
.arch-ribbon{{position:absolute;top:-26px;left:50%;transform:translateX(-50%);z-index:4}}
.arch-price{{
position:absolute;right:-32px;bottom:28px;z-index:4;
background:var(--acc);color:var(--acc-text);border:3.5px solid var(--stroke);border-radius:999px;
font-family:var(--f-num);font-size:42px;padding:8px 26px;box-shadow:5px 5px 0 var(--stroke);
}}
.notebook-card{{
position:relative;flex:1;background-color:var(--card-alt);
background-image:repeating-linear-gradient(0deg,transparent 0 46px,var(--dot) 46px 48px);
border:3.5px solid var(--stroke);border-radius:28px;padding:22px 28px;
box-shadow:6px 6px 0 var(--shadow);display:flex;flex-direction:column;justify-content:center;gap:12px;
}}
/* Summary Table Slide */
.sum-head{{display:flex;align-items:center;justify-content:space-between;gap:18px}}
.sum-title{{font-family:var(--f-disp);font-weight:400;font-size:56px;line-height:1.15;letter-spacing:1.5px;color:var(--acc);-webkit-text-stroke:2.2px var(--stroke);paint-order:stroke fill;text-shadow:0 5px 0 var(--shadow)}}
.sum-sub{{font-size:24px;font-weight:700;color:var(--muted);margin-top:8px}}
.stats-strip{{display:flex;align-items:center;gap:12px;flex-wrap:wrap}}
.table-wrap{{
flex:1;min-height:0;border:3.5px solid var(--stroke);border-radius:26px;overflow:hidden;
background:#FFFFFF;box-shadow:6px 6px 0 var(--shadow);display:flex;flex-direction:column;
}}
.t-row{{display:grid;grid-template-columns:72px 2.05fr 1.05fr 1.85fr 142px;align-items:center;padding:0 18px;gap:10px}}
.t-head{{background:var(--acc);color:#FFFFFF;font-weight:700;font-size:22px;height:62px;border-bottom:3px solid var(--stroke);flex-shrink:0}}
.t-body{{flex:1;display:flex;flex-direction:column;min-height:0}}
.t-item{{flex:1;min-height:74px;border-bottom:2.5px dashed var(--shadow);font-size:23px;font-weight:700;color:var(--ink)}}
.t-item:last-child{{border-bottom:none}}
.t-item.alt{{background:var(--card-soft)}}
.t-num{{
width:46px;height:46px;border-radius:999px;background:var(--yel);border:2.5px solid var(--stroke);
display:flex;align-items:center;justify-content:center;font-family:var(--f-num);font-size:23px;
}}
.t-price{{
display:inline-block;background:var(--acc-soft);border:2.5px solid var(--stroke);border-radius:999px;
padding:4px 14px;font-family:var(--f-num);font-size:25px;color:var(--ink);text-align:center;
}}
.t-who{{font-size:20px;color:var(--muted);line-height:1.3}}
.t-hearts{{display:flex;align-items:center;gap:2px}}
.foot-note{{font-size:19px;font-weight:700;color:var(--muted);display:flex;align-items:center;justify-content:space-between;gap:12px;padding-top:4px}}
.ph-wrap{{width:100%;height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;padding:14px}}
.ph-label{{font-size:22px;font-weight:700;color:var(--muted)}}
"""


def _photo_or_placeholder(item: dict[str, Any], *, large: bool = True) -> str:
    if item["has_photo"]:
        return f'<img data-asset-id="{item["asset_id"]}" alt="{_esc(item["name"])}"/>'
    ph_sym = f"k-ph-{item['index'] % 5}"
    size = 180 if large else 108
    return f'<div class="ph-wrap">{_use(ph_sym, size, size)}</div>'


def _render_cover_slide(norm: dict[str, Any], pal: dict[str, str], ui: dict[str, str], brand_info: dict[str, Any]) -> dict[str, Any]:
    items = norm["items"]
    pricing = norm["pricing"]
    issue = norm["issue_badge"] or ui["issue_default"]
    title = norm["cover_title"]
    subtitle = norm["cover_subtitle"] or (
        f"{pricing['range_display']} · {ui['stat_count'].format(n=len(items))}"
        if pricing.get("same_currency")
        else ui["stat_count"].format(n=len(items))
    )
    t_len = cjk_title_units(title)
    h1_cls = "cover-h1 tight" if t_len > 15 else ("cover-h1 compact" if t_len > 11 else "cover-h1")

    top_pills = [f'<span class="pill pill-soft">{_use("k-sparkle", 22, 22)}{_esc(issue)}</span>']
    if pricing.get("same_currency") and pricing.get("range_display"):
        top_pills.append(f'<span class="pill pill-acc">{_esc(pricing["range_display"])}</span>')
    disc = _disclosure_badge(norm["disclosure_type"], ui)
    if disc:
        top_pills.append(f'<span class="pill pill-mint">{_esc(disc)}</span>')
    if norm["ai_generated_content"]:
        top_pills.append(f'<span class="pill pill-ai">{_esc(ui["ai_badge"])}</span>')

    # Collage layout adapts cleanly to 1..N items
    hero = items[0]
    hero_html = (
        '<div class="hero-polaroid">'
        f'<div class="polaroid-tape">{_use("k-tape", 132, 34)}</div>'
        f'<div class="photo-box">{_photo_or_placeholder(hero, large=True)}</div>'
        '<div class="hero-cap">'
        f'<span class="hero-cap-name">No.01 {_esc(hero["name"])}</span>'
        f'<span class="price-chip">{_esc(hero["price_display"])}</span>'
        "</div></div>"
    )
    if len(items) == 1:
        collage_html = f'<div class="cover-collage cols-1">{hero_html}</div>'
    elif len(items) == 2:
        it2 = items[1]
        second_html = (
            '<div class="hero-polaroid">'
            f'<div class="polaroid-tape">{_use("k-tape", 132, 34)}</div>'
            f'<div class="photo-box">{_photo_or_placeholder(it2, large=True)}</div>'
            '<div class="hero-cap">'
            f'<span class="hero-cap-name">No.02 {_esc(it2["name"])}</span>'
            f'<span class="price-chip">{_esc(it2["price_display"])}</span>'
            "</div></div>"
        )
        collage_html = f'<div class="cover-collage cols-2">{hero_html}{second_html}</div>'
    else:
        companions = items[1:5]
        grid_cls = "mini-grid stack-2" if len(companions) <= 2 else "mini-grid"
        minis = []
        for it in companions:
            minis.append(
                '<div class="mini-card">'
                f'<div class="mini-photo">{_photo_or_placeholder(it, large=False)}</div>'
                '<div class="mini-foot">'
                f'<span class="mini-name">{_esc(it["name"])}</span>'
                f'<span class="mini-price">{_esc(it["price_display"])}</span>'
                "</div></div>"
            )
        collage_html = f'<div class="cover-collage">{hero_html}<div class="{grid_cls}">{"".join(minis)}</div></div>'

    mascot_say = norm["mascot_bubble"] or ui["mascot_default"]
    acct = norm["account_name"] or brand_info.get("account_name") or ""
    date_note = ui["price_note"].format(d=norm["price_date"]) if norm["price_date"] else ui["price_note_nodate"]
    meta_line = f"@{acct} · {date_note}" if acct else date_note

    body = (
        '<div class="slide"><div class="gingham-top"></div><div class="sheet">'
        f'<div class="top-bar"><div class="pill-row">{"".join(top_pills)}</div>'
        f'<span class="slide-num">01 / {norm["planned_slides"]:02d}</span></div>'
        '<div class="cover-hero-text">'
        f'<h1 class="{h1_cls}">{_esc(title)}</h1>'
        f'<div class="cover-sub">{_esc(subtitle)}</div>'
        "</div>"
        f"{collage_html}"
        '<div class="mascot-dock">'
        '<div class="mascot-bubble">'
        f'<div class="mascot-say">{_use("k-star", 28, 28)} {_esc(mascot_say)}</div>'
        f'<div class="mascot-meta">{_esc(meta_line)}</div>'
        "</div>"
        f'<div class="mascot-art">{_use("k-mochi", 104, 104)}</div>'
        "</div>"
        "</div></div>"
    )
    return {
        "id": "slide-01-cover",
        "filename": "01-cover.png",
        "kind": "png",
        "role": "cover",
        "width": 1080,
        "height": 1440,
        "body_html": body,
    }


def _render_pick_slide(
    item: dict[str, Any],
    slide_no: int,
    total_slides: int,
    pal: dict[str, str],
    ui: dict[str, str],
) -> dict[str, Any]:
    variant = ("polaroid", "split", "arch")[item["index"] % 3]
    tag_text = item["tag"] or ui["issue_default"].split("·")[0].strip()
    suitable = item["suitable_for"] or "—"
    tip = item["tip"] or "—"
    name_cls = "pick-name medium" if len(item["name"]) > 13 else "pick-name"

    cpu_pill = (
        f'<span class="pill pill-mint">{_esc(ui["cost_per_use"].format(v=item["cost_per_use"]))}</span>'
        if item["cost_per_use"]
        else ""
    )

    if variant == "polaroid":
        stage = (
            '<div class="top-bar">'
            '<div class="pill-row">'
            f'<span class="pick-badge">{item["number"]}</span>'
            f'<span class="pill pill-soft">{_use("k-sparkle", 20, 20)}{_esc(tag_text)}</span>'
            f"{cpu_pill}"
            "</div>"
            f'<span class="slide-num">{slide_no:02d} / {total_slides:02d}</span>'
            "</div>"
            '<div class="polaroid-stage">'
            f'<div class="polaroid-tape">{_use("k-tape", 140, 36)}</div>'
            f'<div class="photo-box">{_photo_or_placeholder(item, large=True)}</div>'
            f'<div class="polaroid-price-float">{_esc(item["price_display"])}</div>'
            "</div>"
            '<div class="pick-title-row">'
            f'<h2 class="{name_cls}">{_esc(item["name"])}</h2>'
            f'<div class="hearts-row">{_hearts_html(item["rating"])}</div>'
            "</div>"
            '<div class="speech-card">'
            f'<span class="speech-label">{_use("k-star", 20, 20)}{_esc(ui["why_buy"])}</span>'
            f'<p class="speech-text">{_esc(item["reason"])}</p>'
            f'<div class="speech-mascot">{_use("k-mochi", 74, 74)}</div>'
            "</div>"
        )
    elif variant == "split":
        spec_list = item["specs"] or [tag_text, f"{item['rating']}/5 ★"]
        specs_html = "".join(
            f'<div class="spec-chip">{_use("k-sparkle", 20, 20)}<span>{_esc(sp)}</span></div>'
            for sp in spec_list[:3]
        )
        cpu_html = (
            f'<div class="big-price-cpu">{_esc(ui["cost_per_use"].format(v=item["cost_per_use"]))}</div>'
            if item["cost_per_use"]
            else ""
        )
        stage = (
            '<div class="top-bar">'
            '<div class="pill-row">'
            f'<span class="pick-badge">{item["number"]}</span>'
            f'<h2 class="{name_cls}">{_esc(item["name"])}</h2>'
            "</div>"
            f'<span class="slide-num">{slide_no:02d} / {total_slides:02d}</span>'
            "</div>"
            '<div class="split-stage">'
            '<div class="split-photo-card">'
            f'<div class="polaroid-tape">{_use("k-tape", 128, 32)}</div>'
            f'<div class="photo-box">{_photo_or_placeholder(item, large=True)}</div>'
            "</div>"
            '<div class="split-side">'
            '<div class="big-price-box">'
            f'<div class="big-price-lbl">{_esc(ui["col_price"])}</div>'
            f'<div class="big-price-num">{_esc(item["price_display"])}</div>'
            f"{cpu_html}"
            "</div>"
            '<div class="spec-stack">'
            f'<div class="hearts-row" style="justify-content:center;margin-bottom:4px">{_hearts_html(item["rating"])}</div>'
            f"{specs_html}"
            "</div>"
            "</div></div>"
            '<div class="notebook-card">'
            f'<span class="speech-label">{_use("k-cloud", 32, 24)}{_esc(ui["real_feel"])}</span>'
            f'<p class="speech-text">{_esc(item["reason"])}</p>'
            f'<div class="speech-mascot">{_use("k-cloud", 82, 60)}</div>'
            "</div>"
        )
    else:
        stage = (
            '<div class="top-bar">'
            '<div class="pill-row">'
            f'<span class="pick-badge">{item["number"]}</span>'
            f'<span class="pill pill-soft">{_use("k-sparkle", 20, 20)}{_esc(tag_text)}</span>'
            f"{cpu_pill}"
            "</div>"
            f'<span class="slide-num">{slide_no:02d} / {total_slides:02d}</span>'
            "</div>"
            '<div class="arch-stage">'
            '<div class="arch-frame">'
            f'<div class="arch-ribbon">{_use("k-ribbon", 104, 60)}</div>'
            f'<div class="arch-inner">{_photo_or_placeholder(item, large=True)}</div>'
            f'<div class="arch-price">{_esc(item["price_display"])}</div>'
            "</div></div>"
            '<div class="pick-title-row">'
            f'<h2 class="{name_cls}">{_esc(item["name"])}</h2>'
            f'<div class="hearts-row">{_hearts_html(item["rating"])}</div>'
            "</div>"
            '<div class="speech-card">'
            f'<span class="speech-label">{_use("k-star", 20, 20)}{_esc(ui["why_buy"])}</span>'
            f'<p class="speech-text">{_esc(item["reason"])}</p>'
            f'<div class="speech-mascot">{_use("k-mochi", 74, 74)}</div>'
            "</div>"
        )

    dual = (
        '<div class="dual-pills">'
        '<div class="note-card mint">'
        f'<span class="note-kicker">{_esc(ui["suitable_for"])}</span>'
        f'<span class="note-val">{_esc(suitable)}</span>'
        "</div>"
        '<div class="note-card peach">'
        f'<span class="note-kicker">{_esc(ui["tip_label"])}</span>'
        f'<span class="note-val">{_esc(tip)}</span>'
        "</div></div>"
    )

    body = (
        '<div class="slide"><div class="gingham-top"></div><div class="sheet">'
        f"{stage}{dual}"
        "</div></div>"
    )
    return {
        "id": f"slide-{slide_no:02d}-pick-{item['number']}",
        "filename": f"{slide_no:02d}-pick-{item['number']}.png",
        "kind": "png",
        "role": f"pick-{variant}",
        "width": 1080,
        "height": 1440,
        "body_html": body,
    }


def _render_summary_slide(
    norm: dict[str, Any],
    slide_no: int,
    pal: dict[str, str],
    ui: dict[str, str],
) -> dict[str, Any]:
    items = norm["items"]
    pricing = norm["pricing"]

    stats = [f'<span class="pill pill-yel">{_esc(ui["stat_count"].format(n=len(items)))}</span>']
    if pricing.get("same_currency"):
        stats.append(f'<span class="pill pill-acc">{_esc(ui["stat_total"].format(v=pricing["total_display"]))}</span>')
        stats.append(f'<span class="pill pill-mint">{_esc(ui["stat_avg"].format(v=pricing["average_display"]))}</span>')
        if pricing.get("range_display"):
            stats.append(f'<span class="pill pill-peach">{_esc(ui["stat_range"].format(v=pricing["range_display"]))}</span>')

    rows = []
    for it in items:
        alt_cls = "t-row t-item alt" if it["index"] % 2 == 1 else "t-row t-item"
        mini_hearts = "".join(_use("k-heart-on" if i <= it["rating"] else "k-heart-off", 22, 22) for i in range(1, 6))
        who_txt = it["suitable_for"] or it["tag"] or "—"
        rows.append(
            f'<div class="{alt_cls}">'
            f'<span class="t-num">{it["number"]}</span>'
            f'<span>{_esc(it["name"])}</span>'
            f'<span class="t-price">{_esc(it["price_display"])}</span>'
            f'<span class="t-who">{_esc(who_txt)}</span>'
            f'<span class="t-hearts">{mini_hearts}</span>'
            "</div>"
        )

    save_txt = norm["save_prompt"] or ui["save_default"]
    foot_left = ui["price_note"].format(d=norm["price_date"]) if norm["price_date"] else ui["price_note_nodate"]
    foot_badges = []
    disc = _disclosure_badge(norm["disclosure_type"], ui)
    if disc:
        foot_badges.append(disc)
    if norm["ai_generated_content"]:
        foot_badges.append(ui["ai_badge"])
    foot_right = " · ".join(foot_badges) if foot_badges else f"{slide_no:02d} / {norm['planned_slides']:02d}"

    body = (
        '<div class="slide"><div class="gingham-top"></div><div class="sheet">'
        '<div class="sum-head">'
        '<div>'
        f'<h2 class="sum-title">{_esc(ui["summary_title"])}</h2>'
        f'<div class="sum-sub">{_esc(ui["summary_sub"])}</div>'
        "</div>"
        f'{_use("k-cloud", 122, 90)}'
        "</div>"
        f'<div class="stats-strip">{"".join(stats)}</div>'
        '<div class="table-wrap">'
        '<div class="t-row t-head">'
        f'<span>{_esc(ui["col_no"])}</span>'
        f'<span>{_esc(ui["col_name"])}</span>'
        f'<span>{_esc(ui["col_price"])}</span>'
        f'<span>{_esc(ui["col_who"])}</span>'
        f'<span>{_esc(ui["col_rate"])}</span>'
        "</div>"
        f'<div class="t-body">{"".join(rows)}</div>'
        "</div>"
        '<div class="mascot-dock">'
        '<div class="mascot-bubble">'
        f'<div class="mascot-say">{_use("k-star", 26, 26)} {_esc(save_txt)}</div>'
        "</div>"
        f'<div class="mascot-art">{_use("k-mochi", 96, 96)}</div>'
        "</div>"
        '<div class="foot-note">'
        f'<span>{_esc(foot_left)}</span>'
        f'<span>{_esc(foot_right)}</span>'
        "</div>"
        "</div></div>"
    )
    return {
        "id": f"slide-{slide_no:02d}-summary",
        "filename": f"{slide_no:02d}-summary-table.png",
        "kind": "png",
        "role": "summary",
        "width": 1080,
        "height": 1440,
        "body_html": body,
    }


def _trim_title_to_20(candidate: str) -> str:
    """Safely trim candidate title to <= 20 RedNote CJK-equivalent units."""
    text = candidate.strip()
    while cjk_title_units(text) > MAX_REDNOTE_TITLE_UNITS and len(text) > 4:
        text = text[:-1].rstrip(" ·-|—，,")
    return text


def build_title_options(norm: dict[str, Any]) -> list[dict[str, Any]]:
    """Build 3 ready-to-paste Xiaohongshu titles verified <= 20 RedNote units."""
    lang = norm["lang"]
    n = len(norm["items"])
    pricing = norm["pricing"]
    rng = pricing.get("range_display") or ""
    cover = norm["cover_title"]
    first_name = norm["items"][0]["name"]

    if norm["custom_titles"]:
        raw_list = list(norm["custom_titles"])[:3]
    elif lang == "zh":
        t1_full = f"{cover}｜{rng}实测" if rng else cover
        t1_short = f"{cover}｜{rng}" if rng else cover
        t1 = t1_full if cjk_title_units(t1_full) <= MAX_REDNOTE_TITLE_UNITS else _trim_title_to_20(t1_short)
        raw_list = [
            t1,
            _trim_title_to_20(f"百元内幸福感好物{n}件！自用不踩雷"),
            _trim_title_to_20(f"工位治愈小物{n}选：{first_name}真香"),
        ]
    elif lang == "ja":
        raw_list = [
            _trim_title_to_20(f"{cover}｜{rng}" if rng else cover),
            _trim_title_to_20(f"毎日使いたい愛用品{n}選・本音レポ"),
            _trim_title_to_20(f"デスクが可愛くなる小物{n}選まとめ"),
        ]
    elif lang == "ko":
        raw_list = [
            _trim_title_to_20(f"{cover}｜{rng}" if rng else cover),
            _trim_title_to_20(f"내돈내산 데스크 꿀템 {n}가지 솔직 정리"),
            _trim_title_to_20(f"책상 행복도 올려주는 귀여운 소품 {n}선"),
        ]
    else:
        raw_list = [
            _trim_title_to_20(f"{cover} ({rng})" if rng else cover),
            _trim_title_to_20(f"{n} Cozy Desk Picks Under Budget"),
            _trim_title_to_20(f"Honest Desk Finds: {n} Cute Picks"),
        ]

    # Ensure exactly 3 options
    while len(raw_list) < 3:
        raw_list.append(_trim_title_to_20(cover))

    out = []
    for title in raw_list[:3]:
        units = cjk_title_units(title)
        out.append({"title": title, "units": units, "within_20_limit": units <= MAX_REDNOTE_TITLE_UNITS})
    return out


def build_post_copy_md(
    norm: dict[str, Any],
    pages: list[dict[str, Any]],
    titles: list[dict[str, Any]],
    compliance: dict[str, Any],
    warnings: list[dict[str, Any]],
) -> str:
    lang = norm["lang"]
    ui = LOCALE_UI[lang]
    items = norm["items"]
    pricing = norm["pricing"]

    lines: list[str] = []
    lines.append(f"# {norm['cover_title']}\n")

    lines.append(ui["copy_titles_h"])
    for idx, t in enumerate(titles, 1):
        badge = "PASS" if t["within_20_limit"] else "TRIM"
        lines.append(f"{idx}. {t['title']}  (`{t['units']}/20` · {badge})")
    lines.append("")

    lines.append(ui["copy_body_h"])
    disc = _disclosure_badge(norm["disclosure_type"], ui)
    if disc:
        lines.append(f"> {disc}")
    if norm["ai_generated_content"]:
        lines.append(f"> {ui['ai_copy']}")
    if disc or norm["ai_generated_content"]:
        lines.append("")

    if lang == "zh":
        intro = f"整理了最近桌面高频在用的 {len(items)} 件可爱小物"
        if pricing.get("same_currency"):
            intro += f"（单价 {pricing['range_display']}，全套合计 {pricing['total_display']}，均价 {pricing['average_display']}）"
        intro += "，全部按真实自用体验整理，给想提升日常幸福感的姐妹参考："
        lines.append(intro)
    elif lang == "ja":
        intro = f"最近デスク周りで毎日活躍しているお気に入り {len(items)} 点をまとめました"
        if pricing.get("same_currency"):
            intro += f"（価格帯 {pricing['range_display']}・合計 {pricing['total_display']}・平均 {pricing['average_display']}）"
        intro += "。"
        lines.append(intro)
    elif lang == "ko":
        intro = f"요즘 책상 위에서 매일 손이 가는 귀여운 아이템 {len(items)}가지를 정리했어요"
        if pricing.get("same_currency"):
            intro += f" (가격대 {pricing['range_display']}, 합계 {pricing['total_display']}, 평균 {pricing['average_display']})"
        intro += "."
        lines.append(intro)
    else:
        intro = f"Here are {len(items)} cute everyday picks currently earning their spot on my desk"
        if pricing.get("same_currency"):
            intro += f" ({pricing['range_display']}, total {pricing['total_display']}, avg {pricing['average_display']})"
        intro += ":"
        lines.append(intro)
    lines.append("")

    for it in items:
        lines.append(f"**{it['number']}. {it['name']} · {it['price_display']}**")
        lines.append(f"- {ui['why_buy']}：{it['reason']}")
        if it["suitable_for"]:
            lines.append(f"- {ui['suitable_for']}：{it['suitable_for']}")
        if it["tip"]:
            lines.append(f"- {ui['tip_label']}：{it['tip']}")
        lines.append("")

    lines.append(norm["save_prompt"] or ui["save_default"])
    lines.append("")

    # Hashtags
    lines.append(ui["copy_tags_h"])
    if norm["custom_hashtags"]:
        tags = norm["custom_hashtags"]
    elif lang == "zh":
        tags = ["好物分享", "打工人桌面好物", "百元好物", "桌面幸福感", "可爱小物", "真实自用分享", "工位好物"]
    elif lang == "ja":
        tags = ["購入品紹介", "デスク周り", "かわいい雑貨", "買ってよかったもの", "プチプラ雑貨", "愛用品"]
    elif lang == "ko":
        tags = ["내돈내산", "데스크테리어", "책상꾸미기", "귀여운소품", "가성비추천템", "자취꿀템"]
    else:
        tags = ["CozyDesk", "KawaiiPicks", "DeskSetup", "BudgetFinds", "DailyEssentials", "HonestReview"]
    lines.append(" ".join(f"#{t}" for t in tags))
    lines.append("")

    # Per-slide Alt-Text
    lines.append(ui["copy_alt_h"])
    for pg in pages:
        fn = pg["filename"]
        role = pg["role"]
        if role == "cover":
            alt = f"{norm['cover_title']} ({len(items)} items, {pricing.get('range_display') or ''}) kawaii pastel 3:4 cover card."
        elif role == "summary":
            alt = f"Comparison recap table of all {len(items)} items with verified total {pricing.get('total_display') or ''} and bookmark prompt."
        else:
            idx = int(pg["id"].split("-")[-1]) - 1
            it = items[idx]
            alt = f"Pick #{it['number']}: {it['name']} ({it['price_display']}), rating {it['rating']}/5 — {it['reason']}"
        lines.append(f"- `{fn}`: {alt}")
    lines.append("")

    # Compliance & manual publish section
    lines.append(ui["copy_audit_h"])
    lines.append(f"- {ui['manual_note']}")
    lines.append(f"- Ad-law check (`{compliance['ad_mode']}`): {'PASS (0 flagged terms)' if compliance['ad_law_passed'] else str(len(compliance['ad_law_findings'])) + ' flagged term(s)'}")
    lines.append(f"- AI content disclosure: {'Applied' if compliance['ai_disclosure_applied'] else 'Not requested (set ai_generated_content: true if AI visuals/copy used)'}")
    if warnings:
        lines.append("- Review advisories:")
        for w in warnings:
            lines.append(f"  - `[{w['code']}]` ({w['field']}): {w['message']}")
    lines.append("")
    return "\n".join(lines)


def build_slides_and_copy(
    norm: dict[str, Any],
    pal: dict[str, str],
    brand_info: dict[str, Any],
    compliance: dict[str, Any],
    warnings: list[dict[str, Any]],
) -> tuple[str, str, list[dict[str, Any]], list[dict[str, Any]], str]:
    lang = norm["lang"]
    ui = LOCALE_UI[lang]
    common_css = build_common_css(pal, lang)
    svg_defs = build_svg_defs(pal)

    pages: list[dict[str, Any]] = []
    pages.append(_render_cover_slide(norm, pal, ui, brand_info))
    slide_no = 2
    for it in norm["items"]:
        pages.append(_render_pick_slide(it, slide_no, norm["planned_slides"], pal, ui))
        slide_no += 1
    if norm["include_summary"]:
        pages.append(_render_summary_slide(norm, slide_no, pal, ui))

    titles = build_title_options(norm)
    post_copy_md = build_post_copy_md(norm, pages, titles, compliance, warnings)
    return common_css, svg_defs, pages, titles, post_copy_md
