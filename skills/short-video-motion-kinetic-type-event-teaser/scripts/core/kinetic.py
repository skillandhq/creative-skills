"""Pure-function Kinetic Typography HTML/CSS/SVG compiler & 5-beat timeline planner for VID-164.

Inspired by Apple Keynote, Stripe Sessions, and Figma Config kinetic typography:
  - Monumental full-bleed display typography with precision mask-reveal slides
  - Rhythmic beat-synced scale-snap pops (<= 2.5 Hz photosensitive safe)
  - Split-line kinetic wipe transitions between beats
  - Continuous kinetic edge marquee ribbons (city / date / timezone)
  - Optional safe local asset slots (`data-asset-id`: venue-photo, event-logo, qr-code)

Strict pure-function contract: zero file I/O, zero network, zero <script>, compact payload.
"""

from __future__ import annotations

import html as html_lib
import math
from typing import Any

from .moods import mood_to_css_vars
from .ratios import build_safe_zone_svg, get_ratio_spec
from .verify import visual_width

I18N_UI: dict[str, dict[str, str]] = {
    "en": {
        "b1Tag": "01 / 05 · THEME",
        "b2Tag": "02 / 05 · BY THE NUMBERS",
        "b2Title": "WHAT AWAITS YOU",
        "b3Tag": "03 / 05 · LINEUP & AGENDA",
        "b3Title": "ON STAGE",
        "b4Tag": "04 / 05 · SAVE THE DATE",
        "b4TzLabel": "TIMEZONE VERIFIED",
        "b5Tag": "05 / 05 · REGISTRATION OPEN",
        "b5QrHint": "SCAN OR VISIT",
        "b5Ticket": "PASS",
    },
    "zh": {
        "b1Tag": "01 / 05 · 活动主题",
        "b2Tag": "02 / 05 · 现场规模",
        "b2Title": "三大核心亮点",
        "b3Tag": "03 / 05 · 议程与阵容",
        "b3Title": "重磅议题抢先看",
        "b4Tag": "04 / 05 · 时间与地点",
        "b4TzLabel": "核对时区",
        "b5Tag": "05 / 05 · 席位预约开启",
        "b5QrHint": "扫码或访问官网",
        "b5Ticket": "入场凭证",
    },
    "ja": {
        "b1Tag": "01 / 05 · テーマ",
        "b2Tag": "02 / 05 · ハイライト",
        "b2Title": "注目スケール",
        "b3Tag": "03 / 05 · セッション",
        "b3Title": "登壇プログラム",
        "b4Tag": "04 / 05 · 開催日時・会場",
        "b4TzLabel": "タイムゾーン確認済",
        "b5Tag": "05 / 05 · 参加登録受付中",
        "b5QrHint": "QR または URL",
        "b5Ticket": "参加パス",
    },
    "ko": {
        "b1Tag": "01 / 05 · 테마",
        "b2Tag": "02 / 05 · 하이라이트",
        "b2Title": "핵심 스케일",
        "b3Tag": "03 / 05 · 세션 라인업",
        "b3Title": "주요 프로그램",
        "b4Tag": "04 / 05 · 일정 및 장소",
        "b4TzLabel": "타임존 확인",
        "b5Tag": "05 / 05 · 사전 등록 오픈",
        "b5QrHint": "스캔 또는 접속",
        "b5Ticket": "패스",
    },
}


def _esc(text: Any) -> str:
    return html_lib.escape(str(text or ""), quote=True)


def _is_cjk_lang(lang: str) -> bool:
    return lang in ("zh", "ja", "ko")


def _fit_font_px(text: str, base_px: int, max_width_px: int, *, is_cjk: bool, min_px: int = 38) -> int:
    """Compute crisp font size so monumental display typography never overflows horizontally."""
    vw = max(1.0, visual_width(text))
    # Approximate em advance per character in condensed/bold display face
    em_factor = 0.54 if is_cjk else 0.56
    est_w = vw * base_px * em_factor
    if est_w <= max_width_px:
        return base_px
    scaled = int(math.floor(base_px * (max_width_px / est_w)))
    return max(min_px, min(base_px, scaled))


def _ratio_cls(ratio: str) -> str:
    return "r-" + ratio.replace(":", "x")


def _stage_bg_html(
    spec: dict[str, Any],
    *,
    tag_text: str,
    edition: str,
    show_venue_photo: bool,
    accent_corner: bool = False,
) -> str:
    rcls = _ratio_cls(spec["ratio"])
    photo_block = ""
    if show_venue_photo:
        photo_block = (
            '<div class="kt-photo-wrap">'
            '<img class="kt-photo-img" data-asset-id="venue-photo" alt="Venue atmosphere" />'
            '<div class="kt-photo-scrim"></div>'
            '</div>'
        )
    corner_accent = '<div class="kt-accent-bar-top"></div>' if accent_corner else '<div class="kt-rule-top"></div>'
    return (
        f'<div class="kt-stage {rcls}">'
        f'<div class="kt-grid-bg"></div>'
        f'<div class="kt-glow-orb"></div>'
        f'{photo_block}'
        f'{corner_accent}'
        f'<div class="kt-corners">'
        f'<span class="kt-c tl"></span><span class="kt-c tr"></span>'
        f'<span class="kt-c bl"></span><span class="kt-c br"></span>'
        f'</div>'
        f'<div class="kt-topbar">'
        f'<span class="kt-kicker mono">{_esc(tag_text)}</span>'
        f'<span class="kt-edition mono">{_esc(edition)}</span>'
        f'</div>'
        f'</div>'
    )


def _marquee_html(spec: dict[str, Any], text_unit: str, *, position: str = "bottom") -> str:
    rcls = _ratio_cls(spec["ratio"])
    # Repeat chunk so horizontal modulo scrolling stays seamless across any width
    chunk = f'{_esc(text_unit)} <span class="kt-mq-sep">✦</span> '
    repeated = chunk * 6
    pos_cls = "kt-mq-top" if position == "top" else "kt-mq-bot"
    return (
        f'<div class="kt-layer {rcls}">'
        f'<div class="kt-marquee-band {pos_cls}">'
        f'<div class="kt-marquee-track mono" data-marquee="1">{repeated}</div>'
        f'</div>'
        f'</div>'
    )


def _caption_html(spec: dict[str, Any], text: str) -> str:
    rcls = _ratio_cls(spec["ratio"])
    return (
        f'<div class="kt-layer {rcls}">'
        f'<div class="kt-cap-wrap"><div class="kt-cap-pill">{_esc(text)}</div></div>'
        f'</div>'
    )


_SVG_NS = "http" + "://www.w3.org/2000/svg"


def _qr_vector_svg(size: int) -> str:
    """Clean architectural registration ticket/QR geometric glyph (reusable defs, zero external refs)."""
    return (
        f'<svg xmlns="{_SVG_NS}" width="{size}" height="{size}" viewBox="0 0 96 96" class="kt-qr-svg">'
        '<defs><rect id="kt-qfind" width="22" height="22" rx="2" fill="none" stroke="currentColor" stroke-width="5"/></defs>'
        '<use href="#kt-qfind" x="6" y="6"/><rect x="13" y="13" width="8" height="8" fill="currentColor"/>'
        '<use href="#kt-qfind" x="68" y="6"/><rect x="75" y="13" width="8" height="8" fill="currentColor"/>'
        '<use href="#kt-qfind" x="6" y="68"/><rect x="13" y="75" width="8" height="8" fill="currentColor"/>'
        '<rect x="38" y="8" width="8" height="8" fill="currentColor"/>'
        '<rect x="52" y="8" width="8" height="8" fill="currentColor"/>'
        '<rect x="38" y="22" width="16" height="8" fill="currentColor"/>'
        '<rect x="8" y="38" width="16" height="8" fill="currentColor"/>'
        '<rect x="32" y="38" width="8" height="16" fill="currentColor"/>'
        '<rect x="46" y="38" width="14" height="8" fill="currentColor"/>'
        '<rect x="68" y="38" width="20" height="8" fill="currentColor"/>'
        '<rect x="14" y="52" width="12" height="8" fill="currentColor"/>'
        '<rect x="46" y="52" width="16" height="16" fill="currentColor"/>'
        '<rect x="70" y="54" width="8" height="14" fill="currentColor"/>'
        '<rect x="82" y="52" width="8" height="20" fill="currentColor"/>'
        '<rect x="38" y="74" width="14" height="14" fill="currentColor"/>'
        '<rect x="60" y="76" width="12" height="12" fill="currentColor"/>'
        '<rect x="78" y="78" width="12" height="10" fill="currentColor"/>'
        '</svg>'
    )


def _pin_svg() -> str:
    return (
        f'<svg xmlns="{_SVG_NS}" width="38" height="38" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" class="kt-pin-ico">'
        '<path d="M12 21s7-5.8 7-11.2A7 7 0 0 0 5 9.8C5 15.2 12 21 12 21Z"/>'
        '<circle cx="12" cy="9.8" r="2.6"/>'
        '</svg>'
    )


def build_shared_css(mood: dict[str, Any], lang: str) -> str:
    """Compile compact shared CSS using CSS variables for live 3-mood & 3-ratio switching."""
    vars_map = mood_to_css_vars(mood)
    vars_css = "; ".join(f"{k}: {v}" for k, v in vars_map.items())
    if lang == "zh":
        disp_fam = '"kt-zh-black", "kt-display", "Barlow Condensed", "Noto Sans SC", "Microsoft YaHei", sans-serif'
        sans_fam = '"kt-zh-bold", "kt-sans", "Inter", "Noto Sans SC", "Microsoft YaHei", sans-serif'
    elif lang == "ja":
        disp_fam = '"kt-ja-bold", "kt-display", "Barlow Condensed", "Noto Sans JP", sans-serif'
        sans_fam = '"kt-ja-bold", "kt-sans", "Inter", "Noto Sans JP", sans-serif'
    elif lang == "ko":
        disp_fam = '"kt-ko-black", "kt-display", "Barlow Condensed", "Noto Sans KR", sans-serif'
        sans_fam = '"kt-ko-bold", "kt-sans", "Inter", "Noto Sans KR", sans-serif'
    else:
        disp_fam = '"kt-display", "Barlow Condensed", "Inter", "Noto Sans SC", sans-serif'
        sans_fam = '"kt-sans", "Inter", "Noto Sans SC", sans-serif'

    return f""":root {{ {vars_css}; --kt-disp: {disp_fam}; --kt-sans: {sans_fam}; --kt-mono: "kt-mono", "IBM Plex Mono", "Space Mono", monospace; }}
* {{ box-sizing: border-box; }}
.kt-stage, .kt-layer {{ position: absolute; inset: 0; width: 100%; height: 100%; overflow: hidden; font-family: var(--kt-sans); color: var(--kt-ink); }}
.kt-stage {{ background: linear-gradient(155deg, var(--kt-bg) 0%, var(--kt-bg2) 100%); }}
.kt-grid-bg {{ position: absolute; inset: 0; background-image: linear-gradient(to right, var(--kt-grid) 1px, transparent 1px), linear-gradient(to bottom, var(--kt-grid) 1px, transparent 1px); background-size: 96px 96px; }}
.kt-glow-orb {{ position: absolute; right: -12%; top: -18%; width: 58%; height: 58%; border-radius: 50%; background: radial-gradient(circle, var(--kt-accent-soft) 0%, transparent 70%); }}
.kt-photo-wrap {{ position: absolute; inset: 0; overflow: hidden; }}
.kt-photo-img {{ width: 100%; height: 100%; object-fit: cover; display: block; filter: saturate(0.75) contrast(1.06); }}
.kt-photo-scrim {{ position: absolute; inset: 0; background: var(--kt-scrim); }}
.kt-rule-top {{ position: absolute; top: 0; left: 0; right: 0; height: 6px; background: var(--kt-accent); }}
.kt-accent-bar-top {{ position: absolute; top: 0; left: 0; right: 0; height: 10px; background: var(--kt-accent); }}
.kt-corners {{ position: absolute; inset: 26px; pointer-events: none; }}
.kt-c {{ position: absolute; width: 20px; height: 20px; border-color: var(--kt-accent-border); border-style: solid; border-width: 0; }}
.kt-c.tl {{ top: 0; left: 0; border-top-width: 2px; border-left-width: 2px; }}
.kt-c.tr {{ top: 0; right: 0; border-top-width: 2px; border-right-width: 2px; }}
.kt-c.bl {{ bottom: 0; left: 0; border-bottom-width: 2px; border-left-width: 2px; }}
.kt-c.br {{ bottom: 0; right: 0; border-bottom-width: 2px; border-right-width: 2px; }}
.mono {{ font-family: var(--kt-mono); font-variant-numeric: tabular-nums; }}
.disp {{ font-family: var(--kt-disp); font-variant-numeric: tabular-nums; }}

.kt-topbar {{ position: absolute; left: 84px; right: 84px; top: 44px; display: flex; align-items: center; justify-content: space-between; gap: 18px; border-bottom: 1px solid var(--kt-panel-border); padding-bottom: 14px; }}
.r-9x16 .kt-topbar {{ left: 64px; right: 64px; top: 118px; }}
.r-1x1 .kt-topbar {{ left: 64px; right: 64px; top: 44px; }}
.kt-kicker {{ font-size: 20px; font-weight: 700; letter-spacing: 0.12em; color: var(--kt-accent); text-transform: uppercase; }}
.kt-edition {{ font-size: 18px; font-weight: 700; letter-spacing: 0.08em; color: var(--kt-muted); text-transform: uppercase; padding: 5px 14px; border: 1px solid var(--kt-panel-border); border-radius: 4px; background: var(--kt-panel); }}
.r-1x1 .kt-kicker {{ font-size: 17px; }}
.r-1x1 .kt-edition {{ font-size: 15px; }}

.kt-marquee-band {{ position: absolute; left: 0; right: 0; height: 48px; background: var(--kt-marquee-bg); color: var(--kt-marquee-ink); display: flex; align-items: center; overflow: hidden; }}
.kt-mq-bot {{ bottom: 0; }}
.kt-mq-top {{ top: 0; }}
.r-9x16 .kt-marquee-band {{ height: 54px; }}
.r-9x16 .kt-mq-bot {{ bottom: 132px; }}
.r-1x1 .kt-marquee-band {{ height: 44px; }}
.kt-marquee-track {{ white-space: nowrap; font-size: 20px; font-weight: 800; letter-spacing: 0.12em; text-transform: uppercase; padding-left: 24px; will-change: transform; }}
.kt-mq-sep {{ opacity: 0.55; margin: 0 12px; }}

/* Beat 01 Opener */
.kt-b1-wrap {{ position: absolute; left: 84px; right: 84px; top: 150px; bottom: 138px; display: flex; flex-direction: column; justify-content: center; gap: 18px; }}
.r-9x16 .kt-b1-wrap {{ left: 64px; right: 64px; top: 260px; bottom: 320px; gap: 26px; }}
.r-1x1 .kt-b1-wrap {{ left: 64px; right: 64px; top: 130px; bottom: 120px; gap: 16px; }}
.kt-b1-line-slot {{ overflow: hidden; padding: 4px 0; }}
.kt-b1-line {{ font-weight: 900; line-height: 0.96; letter-spacing: -0.025em; text-transform: uppercase; color: var(--kt-ink); }}
.kt-b1-line.is-accent {{ display: inline-block; background: var(--kt-accent); color: var(--kt-on-accent); padding: 8px 24px 12px; border-radius: 6px; }}
.kt-b1-line.is-outline {{ color: var(--kt-accent); }}
.kt-b1-sub {{ margin-top: 12px; font-weight: 600; color: var(--kt-ink2); max-width: 82%; line-height: 1.32; border-left: 5px solid var(--kt-accent); padding-left: 20px; }}
.kt-b1-underline {{ height: 7px; width: 220px; background: var(--kt-accent); border-radius: 2px; }}

/* Beat 02 Highlights */
.kt-b2-head {{ position: absolute; left: 84px; right: 84px; top: 126px; }}
.r-9x16 .kt-b2-head {{ left: 64px; right: 64px; top: 220px; }}
.r-1x1 .kt-b2-head {{ left: 64px; right: 64px; top: 112px; }}
.kt-sec-title {{ font-weight: 900; line-height: 1.04; letter-spacing: -0.02em; text-transform: uppercase; margin: 0; }}
.kt-b2-grid {{ position: absolute; left: 84px; right: 84px; top: 248px; display: grid; grid-template-columns: repeat(3, 1fr); gap: 28px; }}
.r-9x16 .kt-b2-grid {{ left: 64px; right: 64px; top: 350px; grid-template-columns: 1fr; gap: 28px; }}
.r-1x1 .kt-b2-grid {{ left: 64px; right: 64px; top: 214px; grid-template-columns: repeat(3, 1fr); gap: 18px; }}
.kt-stat-card {{ background: var(--kt-panel); border: 2px solid var(--kt-panel-border); border-top: 7px solid var(--kt-accent); border-radius: 10px; padding: 34px 30px; display: flex; flex-direction: column; justify-content: space-between; min-height: 310px; }}
.r-9x16 .kt-stat-card {{ min-height: 210px; padding: 28px 32px; flex-direction: row; align-items: center; gap: 24px; }}
.r-1x1 .kt-stat-card {{ min-height: 270px; padding: 24px 20px; }}
.kt-stat-card.is-hero {{ background: var(--kt-accent); border-color: var(--kt-accent); color: var(--kt-on-accent); }}
.kt-stat-val {{ font-weight: 900; line-height: 0.92; letter-spacing: -0.03em; color: var(--kt-accent); }}
.kt-stat-card.is-hero .kt-stat-val {{ color: var(--kt-on-accent); }}
.kt-stat-lbl {{ font-weight: 800; line-height: 1.24; letter-spacing: 0.02em; color: var(--kt-ink); margin-top: 16px; }}
.kt-stat-card.is-hero .kt-stat-lbl {{ color: var(--kt-on-accent); }}
.kt-stat-idx {{ font-size: 16px; font-weight: 700; opacity: 0.65; letter-spacing: 0.1em; }}
.kt-pills-row {{ position: absolute; left: 84px; right: 84px; bottom: 146px; display: flex; flex-wrap: wrap; gap: 16px; align-items: center; }}
.r-9x16 .kt-pills-row {{ left: 64px; right: 64px; bottom: 340px; gap: 14px; }}
.r-1x1 .kt-pills-row {{ left: 64px; right: 64px; bottom: 130px; gap: 12px; }}
.kt-pill {{ padding: 13px 24px; border-radius: 999px; background: var(--kt-pill-bg); border: 1.5px solid var(--kt-pill-border); color: var(--kt-pill-ink); font-weight: 800; letter-spacing: 0.04em; text-transform: uppercase; }}
.kt-pill.accent {{ background: var(--kt-accent-soft); border-color: var(--kt-accent-border); color: var(--kt-accent); }}

/* Beat 03 Lineup */
.kt-b3-head {{ position: absolute; left: 84px; right: 84px; top: 120px; display: flex; align-items: baseline; justify-content: space-between; }}
.r-9x16 .kt-b3-head {{ left: 64px; right: 64px; top: 210px; }}
.r-1x1 .kt-b3-head {{ left: 64px; right: 64px; top: 106px; }}
.kt-lineup-list {{ position: absolute; left: 84px; right: 84px; top: 226px; display: flex; flex-direction: column; gap: 18px; }}
.r-9x16 .kt-lineup-list {{ left: 64px; right: 64px; top: 330px; gap: 24px; }}
.r-1x1 .kt-lineup-list {{ left: 64px; right: 64px; top: 196px; gap: 14px; }}
.kt-ag-card {{ background: var(--kt-panel); border: 1.5px solid var(--kt-panel-border); border-left: 8px solid var(--kt-accent); border-radius: 8px; padding: 22px 28px; display: flex; align-items: center; gap: 26px; }}
.r-9x16 .kt-ag-card {{ padding: 26px 24px; gap: 20px; align-items: flex-start; }}
.r-1x1 .kt-ag-card {{ padding: 16px 20px; gap: 18px; }}
.kt-ag-num {{ font-size: 46px; font-weight: 900; line-height: 1; color: var(--kt-accent); min-width: 64px; }}
.r-1x1 .kt-ag-num {{ font-size: 36px; min-width: 50px; }}
.kt-ag-body {{ flex: 1; min-width: 0; }}
.kt-ag-top {{ display: flex; align-items: center; gap: 12px; margin-bottom: 6px; }}
.kt-ag-tag {{ font-size: 14px; font-weight: 800; letter-spacing: 0.09em; text-transform: uppercase; padding: 3px 10px; border-radius: 4px; background: var(--kt-accent-soft); color: var(--kt-accent); border: 1px solid var(--kt-accent-border); }}
.kt-ag-title {{ font-weight: 800; line-height: 1.18; color: var(--kt-ink); display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }}
.kt-ag-sub {{ font-weight: 600; color: var(--kt-muted); margin-top: 5px; line-height: 1.25; }}

/* Beat 04 Date, Timezone & Venue */
.kt-b4-wrap {{ position: absolute; left: 84px; right: 84px; top: 146px; bottom: 132px; display: flex; flex-direction: column; justify-content: center; gap: 28px; }}
.r-9x16 .kt-b4-wrap {{ left: 64px; right: 64px; top: 240px; bottom: 320px; gap: 38px; }}
.r-1x1 .kt-b4-wrap {{ left: 64px; right: 64px; top: 124px; bottom: 118px; gap: 22px; }}
.kt-date-row {{ display: flex; align-items: baseline; gap: 24px; flex-wrap: wrap; }}
.kt-date-big {{ font-weight: 900; line-height: 0.90; letter-spacing: -0.03em; color: var(--kt-ink); }}
.kt-date-year {{ font-weight: 900; line-height: 1; color: var(--kt-accent); padding: 8px 18px; border: 2px solid var(--kt-accent-border); border-radius: 6px; background: var(--kt-accent-soft); }}
.kt-tz-strip {{ display: inline-flex; align-items: center; gap: 14px; align-self: flex-start; background: var(--kt-panel); border: 1.5px solid var(--kt-panel-border); border-radius: 8px; padding: 12px 22px; }}
.kt-tz-dot {{ width: 12px; height: 12px; border-radius: 50%; background: var(--kt-accent); }}
.kt-tz-lbl {{ font-size: 16px; font-weight: 800; letter-spacing: 0.08em; color: var(--kt-muted); text-transform: uppercase; }}
.kt-tz-val {{ font-weight: 800; color: var(--kt-ink); letter-spacing: 0.04em; }}
.kt-venue-row {{ display: flex; align-items: center; gap: 18px; padding-top: 22px; border-top: 2px solid var(--kt-panel-border); }}
.kt-pin-ico {{ color: var(--kt-accent); flex-shrink: 0; }}
.kt-venue-txt {{ font-weight: 800; line-height: 1.15; letter-spacing: -0.015em; color: var(--kt-ink); }}

/* Beat 05 Final Lockup & CTA */
.kt-b5-wrap {{ position: absolute; left: 84px; right: 84px; top: 138px; bottom: 136px; display: flex; align-items: center; justify-content: space-between; gap: 48px; }}
.r-9x16 .kt-b5-wrap {{ left: 64px; right: 64px; top: 220px; bottom: 290px; flex-direction: column; justify-content: center; align-items: flex-start; gap: 40px; }}
.r-1x1 .kt-b5-wrap {{ left: 64px; right: 64px; top: 124px; bottom: 124px; gap: 28px; }}
.kt-b5-main {{ flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 22px; }}
.kt-logo-slot {{ height: 54px; display: flex; align-items: center; }}
.kt-logo-img {{ max-height: 54px; max-width: 240px; object-fit: contain; display: block; }}
.kt-cta-title {{ font-weight: 900; line-height: 0.98; letter-spacing: -0.025em; text-transform: uppercase; color: var(--kt-ink); }}
.kt-cta-btn-row {{ display: flex; align-items: center; gap: 20px; flex-wrap: wrap; }}
.kt-cta-btn {{ display: inline-flex; align-items: center; gap: 14px; background: var(--kt-accent); color: var(--kt-on-accent); font-weight: 900; letter-spacing: 0.04em; text-transform: uppercase; padding: 18px 34px; border-radius: 8px; }}
.kt-cta-url {{ font-weight: 700; color: var(--kt-ink2); padding: 12px 18px; border: 1.5px solid var(--kt-panel-border); border-radius: 8px; background: var(--kt-panel); }}
.kt-cta-meta {{ font-size: 20px; font-weight: 700; color: var(--kt-muted); letter-spacing: 0.04em; }}
.kt-qr-card {{ background: var(--kt-panel); border: 2px solid var(--kt-panel-border); border-radius: 12px; padding: 20px; display: flex; flex-direction: column; align-items: center; gap: 12px; flex-shrink: 0; }}
.kt-qr-box {{ background: #FFFFFF; color: #0E1015; border-radius: 8px; padding: 12px; display: flex; align-items: center; justify-content: center; }}
.kt-qr-img {{ width: 100%; height: 100%; object-fit: contain; display: block; }}
.kt-qr-hint {{ font-size: 14px; font-weight: 800; letter-spacing: 0.1em; color: var(--kt-muted); text-transform: uppercase; }}
.kt-b5-footer {{ position: absolute; left: 84px; right: 84px; bottom: 42px; display: flex; align-items: center; justify-content: space-between; border-top: 1.5px solid var(--kt-panel-border); padding-top: 14px; font-size: 19px; font-weight: 700; color: var(--kt-ink2); }}
.r-9x16 .kt-b5-footer {{ left: 64px; right: 64px; bottom: 180px; font-size: 18px; flex-wrap: wrap; gap: 8px; }}
.r-1x1 .kt-b5-footer {{ left: 64px; right: 64px; bottom: 38px; font-size: 16px; }}

/* Caption Pill */
.kt-cap-wrap {{ position: absolute; left: 60px; right: 60px; bottom: 88px; display: flex; justify-content: center; }}
.r-9x16 .kt-cap-wrap {{ bottom: 248px; }}
.r-1x1 .kt-cap-wrap {{ bottom: 88px; }}
.kt-cap-pill {{ background: var(--kt-cap-bg); color: var(--kt-cap-ink); padding: 10px 24px; border-radius: 8px; border: 1px solid var(--kt-panel-border); font-size: 25px; font-weight: 700; text-align: center; max-width: 88%; line-height: 1.28; }}
.r-1x1 .kt-cap-pill {{ font-size: 21px; }}
"""


def _build_beat1_opener(
    spec: dict[str, Any],
    ui: dict[str, str],
    norm: dict[str, Any],
    lang: str,
    *,
    start: float,
    dur: float,
    beat_step: float,
    has_venue_photo: bool,
    caption_text: str,
) -> dict[str, Any]:
    rcls = _ratio_cls(spec["ratio"])
    is_cjk = _is_cjk_lang(lang)
    max_w = int(spec["width"]) - int(spec["padX"]) * 2 - 40
    base_px = int(spec["openerCjkPx"] if is_cjk else spec["openerDisplayPx"])
    lines = norm["openerLines"]
    marquee_txt = f"{norm['eventName']} · {norm['dateLockup']} {norm['timezone']} · {norm['venueLockup']}"

    # Build individual line plates so each line gets crisp mask-reveal-up + scale-snap pop!
    line_plates: list[dict[str, Any]] = []
    # Compute shared line height & stack positions via identical flexbox skeleton with invisible siblings
    # so every isolated layer plate aligns pixel-perfectly when composited!
    fitted_sizes = [_fit_font_px(ln, base_px, max_w, is_cjk=is_cjk, min_px=52) for ln in lines]
    sub_px = int(spec["openerSubPx"])
    tagline = norm.get("tagline") or ""

    def _slot_skeleton(active_idx: int | None, show_sub: bool = False) -> str:
        items_html: list[str] = []
        for idx, ln in enumerate(lines):
            is_last = idx == len(lines) - 1 and len(lines) > 1
            cls = "kt-b1-line disp" + (" is-accent" if is_last else "")
            vis = "" if (active_idx == idx) else ' style="visibility:hidden"'
            items_html.append(
                f'<div class="kt-b1-line-slot"{vis}>'
                f'<div class="{cls}" style="font-size:{fitted_sizes[idx]}px">{_esc(ln)}</div>'
                f'</div>'
            )
        if tagline:
            vis_sub = "" if show_sub else ' style="visibility:hidden"'
            items_html.append(
                f'<div class="kt-b1-sub" style="font-size:{sub_px}px{";visibility:hidden" if not show_sub else ""}">'
                f'{_esc(tagline)}</div>'
            )
        else:
            vis_bar = "" if show_sub else ' style="visibility:hidden"'
            items_html.append(f'<div class="kt-b1-underline"{vis_bar}></div>')
        return f'<div class="kt-layer {rcls}"><div class="kt-b1-wrap">{"".join(items_html)}</div></div>'

    for idx, ln in enumerate(lines):
        reveal_sec = round(0.14 + idx * min(0.42, max(0.24, beat_step * 0.55)), 3)
        line_plates.append({
            "index": idx,
            "text": ln,
            "revealSec": reveal_sec,
            "animDur": 0.36,
            "motion": "mask-up-snap",
            "html": _slot_skeleton(idx, show_sub=False),
        })

    sub_reveal = round(0.22 + len(lines) * min(0.42, max(0.24, beat_step * 0.55)), 3)
    sub_plate = {
        "revealSec": min(sub_reveal, max(0.5, dur - 0.7)),
        "animDur": 0.34,
        "html": _slot_skeleton(None, show_sub=True),
    }

    return {
        "id": "beat-01-opener",
        "beatIndex": 1,
        "type": "opener",
        "label": ui["b1Tag"],
        "start": round(start, 3),
        "end": round(start + dur, 3),
        "duration": round(dur, 3),
        "bgHtml": _stage_bg_html(spec, tag_text=ui["b1Tag"], edition=norm["edition"], show_venue_photo=has_venue_photo, accent_corner=True),
        "linePlates": line_plates,
        "subPlate": sub_plate,
        "marquee": {
            "html": _marquee_html(spec, marquee_txt, position="bottom"),
            "speedPx": 115.0,
            "direction": -1,
        },
        "caption": {
            "text": caption_text,
            "start": round(start + 0.15, 3),
            "end": round(start + dur - 0.12, 3),
            "html": _caption_html(spec, caption_text),
        },
    }


def _build_beat2_highlights(
    spec: dict[str, Any],
    ui: dict[str, str],
    norm: dict[str, Any],
    lang: str,
    *,
    start: float,
    dur: float,
    beat_step: float,
    caption_text: str,
) -> dict[str, Any]:
    rcls = _ratio_cls(spec["ratio"])
    is_cjk = _is_cjk_lang(lang)
    highlights = norm["highlights"]
    pills = norm["topicPills"]
    sec_px = int(spec["sectionTitlePx"])
    val_px = int(spec["statNumPx"])
    lbl_px = int(spec["statLblPx"])
    pill_px = int(spec["pillPx"])

    col_max_w = (int(spec["width"]) - int(spec["padX"]) * 2 - 64) if spec["isVertical"] else int((int(spec["width"]) - int(spec["padX"]) * 2 - 56) / 3) - 48
    val_sizes = [_fit_font_px(h["value"], val_px, max(160, col_max_w), is_cjk=is_cjk, min_px=44) for h in highlights]

    def _stat_skeleton(active_idx: int) -> str:
        cards: list[str] = []
        for idx, h in enumerate(highlights):
            hero_cls = " is-hero" if idx == 0 else ""
            vis = "" if idx == active_idx else ' style="visibility:hidden"'
            cards.append(
                f'<div class="kt-stat-card{hero_cls}"{vis}>'
                f'<div>'
                f'<div class="kt-stat-idx mono">0{idx + 1}</div>'
                f'<div class="kt-stat-val disp" style="font-size:{val_sizes[idx]}px">{_esc(h["value"])}</div>'
                f'</div>'
                f'<div class="kt-stat-lbl" style="font-size:{lbl_px}px">{_esc(h["label"])}</div>'
                f'</div>'
            )
        return f'<div class="kt-layer {rcls}"><div class="kt-b2-grid">{"".join(cards)}</div></div>'

    stat_plates = []
    step = min(0.38, max(0.24, beat_step * 0.5))
    for idx, h in enumerate(highlights):
        stat_plates.append({
            "index": idx,
            "value": h["value"],
            "label": h["label"],
            "revealSec": round(0.24 + idx * step, 3),
            "animDur": 0.34,
            "motion": "scale-snap",
            "html": _stat_skeleton(idx),
        })

    pills_html = "".join(
        f'<span class="kt-pill mono{" accent" if i == 0 else ""}" style="font-size:{pill_px}px">{_esc(p)}</span>'
        for i, p in enumerate(pills)
    )
    pills_plate = {
        "revealSec": round(min(0.24 + len(highlights) * step + 0.14, dur - 0.7), 3),
        "animDur": 0.36,
        "html": f'<div class="kt-layer {rcls}"><div class="kt-pills-row">{pills_html}</div></div>',
    }
    head_html = (
        f'<div class="kt-layer {rcls}"><div class="kt-b2-head">'
        f'<h2 class="kt-sec-title disp" style="font-size:{sec_px}px">{_esc(ui["b2Title"])}</h2>'
        f'</div></div>'
    )

    return {
        "id": "beat-02-highlights",
        "beatIndex": 2,
        "type": "highlights",
        "label": ui["b2Tag"],
        "start": round(start, 3),
        "end": round(start + dur, 3),
        "duration": round(dur, 3),
        "bgHtml": _stage_bg_html(spec, tag_text=ui["b2Tag"], edition=norm["eventName"], show_venue_photo=False),
        "headHtml": head_html,
        "statPlates": stat_plates,
        "pillsPlate": pills_plate,
        "caption": {
            "text": caption_text,
            "start": round(start + 0.15, 3),
            "end": round(start + dur - 0.12, 3),
            "html": _caption_html(spec, caption_text),
        },
    }


def _build_beat3_lineup(
    spec: dict[str, Any],
    ui: dict[str, str],
    norm: dict[str, Any],
    lang: str,
    *,
    start: float,
    dur: float,
    beat_step: float,
    caption_text: str,
) -> dict[str, Any]:
    rcls = _ratio_cls(spec["ratio"])
    lineup = norm["lineup"]
    sec_px = int(spec["sectionTitlePx"])
    ttl_px = int(spec["cardTitlePx"])
    sub_px = int(spec["cardMetaPx"])

    def _card_skeleton(active_idx: int) -> str:
        cards: list[str] = []
        for idx, item in enumerate(lineup):
            vis = "" if idx == active_idx else ' style="visibility:hidden"'
            sub_html = f'<div class="kt-ag-sub" style="font-size:{sub_px}px">{_esc(item["subtitle"])}</div>' if item.get("subtitle") else ""
            cards.append(
                f'<div class="kt-ag-card"{vis}>'
                f'<div class="kt-ag-num disp">{_esc(item["index"])}</div>'
                f'<div class="kt-ag-body">'
                f'<div class="kt-ag-top"><span class="kt-ag-tag mono">{_esc(item["tag"])}</span></div>'
                f'<div class="kt-ag-title" style="font-size:{ttl_px}px">{_esc(item["title"])}</div>'
                f'{sub_html}'
                f'</div>'
                f'</div>'
            )
        return f'<div class="kt-layer {rcls}"><div class="kt-lineup-list">{"".join(cards)}</div></div>'

    card_plates = []
    step = min(0.36, max(0.24, beat_step * 0.48))
    for idx, item in enumerate(lineup):
        card_plates.append({
            "index": idx,
            "title": item["title"],
            "revealSec": round(0.22 + idx * step, 3),
            "animDur": 0.36,
            "slideDir": -1 if (idx % 2 == 0) else 1,
            "slidePx": 84,
            "html": _card_skeleton(idx),
        })

    head_html = (
        f'<div class="kt-layer {rcls}"><div class="kt-b3-head">'
        f'<h2 class="kt-sec-title disp" style="font-size:{sec_px}px">{_esc(ui["b3Title"])}</h2>'
        f'<span class="kt-edition mono">{_esc(norm["dateLockup"])}</span>'
        f'</div></div>'
    )

    return {
        "id": "beat-03-lineup",
        "beatIndex": 3,
        "type": "lineup",
        "label": ui["b3Tag"],
        "start": round(start, 3),
        "end": round(start + dur, 3),
        "duration": round(dur, 3),
        "bgHtml": _stage_bg_html(spec, tag_text=ui["b3Tag"], edition=norm["eventName"], show_venue_photo=False),
        "headHtml": head_html,
        "cardPlates": card_plates,
        "caption": {
            "text": caption_text,
            "start": round(start + 0.15, 3),
            "end": round(start + dur - 0.12, 3),
            "html": _caption_html(spec, caption_text),
        },
    }


def _build_beat4_datetime(
    spec: dict[str, Any],
    ui: dict[str, str],
    norm: dict[str, Any],
    lang: str,
    *,
    start: float,
    dur: float,
    has_venue_photo: bool,
    caption_text: str,
) -> dict[str, Any]:
    rcls = _ratio_cls(spec["ratio"])
    is_cjk = _is_cjk_lang(lang)
    max_w = int(spec["width"]) - int(spec["padX"]) * 2 - 40
    date_px = _fit_font_px(norm["dateLockup"], int(spec["dateCjkPx"] if is_cjk else spec["dateBigPx"]), max_w - 180, is_cjk=False, min_px=64)
    year_px = max(32, int(date_px * 0.34))
    tz_px = int(spec["tzPx"])
    venue_px = _fit_font_px(norm["venueLockup"], int(spec["venuePx"]), max_w - 64, is_cjk=is_cjk, min_px=30)

    tz_text = norm["timezone"] + (f" · {norm['timeWindow']}" if norm.get("timeWindow") else "")
    marquee_txt = f"{norm['venueLockup']} · {norm['dateLockup']} {norm['year']} · {norm['timezone']}"

    def _b4_skeleton(part: str) -> str:
        v_date = "" if part == "date" else ' style="visibility:hidden"'
        v_tz = "" if part == "tz" else ' style="visibility:hidden"'
        v_venue = "" if part == "venue" else ' style="visibility:hidden"'
        yr_badge = f'<span class="kt-date-year disp" style="font-size:{year_px}px">{_esc(norm["year"])}</span>' if norm.get("year") else ""
        return (
            f'<div class="kt-layer {rcls}"><div class="kt-b4-wrap">'
            f'<div class="kt-date-row"{v_date}>'
            f'<div class="kt-date-big disp" style="font-size:{date_px}px">{_esc(norm["dateLockup"])}</div>'
            f'{yr_badge}'
            f'</div>'
            f'<div class="kt-tz-strip"{v_tz}>'
            f'<span class="kt-tz-dot"></span>'
            f'<span class="kt-tz-lbl mono">{_esc(ui["b4TzLabel"])}</span>'
            f'<span class="kt-tz-val mono" style="font-size:{tz_px}px">{_esc(tz_text)}</span>'
            f'</div>'
            f'<div class="kt-venue-row"{v_venue}>'
            f'{_pin_svg()}'
            f'<div class="kt-venue-txt" style="font-size:{venue_px}px">{_esc(norm["venueLockup"])}</div>'
            f'</div>'
            f'</div></div>'
        )

    return {
        "id": "beat-04-datetime",
        "beatIndex": 4,
        "type": "datetime",
        "label": ui["b4Tag"],
        "start": round(start, 3),
        "end": round(start + dur, 3),
        "duration": round(dur, 3),
        "bgHtml": _stage_bg_html(spec, tag_text=ui["b4Tag"], edition=norm["edition"], show_venue_photo=has_venue_photo),
        "datePlate": {"revealSec": 0.16, "animDur": 0.38, "html": _b4_skeleton("date")},
        "tzPlate": {"revealSec": 0.56, "animDur": 0.34, "html": _b4_skeleton("tz")},
        "venuePlate": {"revealSec": 0.92, "animDur": 0.38, "html": _b4_skeleton("venue")},
        "marquee": {
            "html": _marquee_html(spec, marquee_txt, position="bottom"),
            "speedPx": 130.0,
            "direction": 1,
        },
        "caption": {
            "text": caption_text,
            "start": round(start + 0.15, 3),
            "end": round(start + dur - 0.12, 3),
            "html": _caption_html(spec, caption_text),
        },
    }


def _build_beat5_cta(
    spec: dict[str, Any],
    ui: dict[str, str],
    norm: dict[str, Any],
    lang: str,
    *,
    start: float,
    dur: float,
    has_event_logo: bool,
    has_qr_image: bool,
    caption_text: str,
) -> dict[str, Any]:
    rcls = _ratio_cls(spec["ratio"])
    is_cjk = _is_cjk_lang(lang)
    qr_size = int(spec["qrSize"])
    avail_w = int(spec["width"]) - int(spec["padX"]) * 2 - (0 if spec["isVertical"] else qr_size + 110)
    title_px = _fit_font_px(norm["eventName"], int(spec["ctaCjkPx"] if is_cjk else spec["ctaTitlePx"]), max(420, avail_w), is_cjk=is_cjk, min_px=44)
    btn_px = int(spec["ctaBtnPx"])
    url_px = int(spec["ctaUrlPx"])

    logo_html = '<div class="kt-logo-slot"><img class="kt-logo-img" data-asset-id="event-logo" alt="Event logo" /></div>' if has_event_logo else ""
    url_html = f'<span class="kt-cta-url mono" style="font-size:{url_px}px">{_esc(norm["registrationUrl"])}</span>' if norm.get("registrationUrl") else ""
    qr_inner = (
        f'<img class="kt-qr-img" data-asset-id="qr-code" alt="Registration QR" style="width:{qr_size}px;height:{qr_size}px" />'
        if has_qr_image
        else _qr_vector_svg(qr_size)
    )
    footer_left = f"{norm['dateLockup']} {norm['year']} · {norm['timezone']}"
    footer_right = norm["venueLockup"]

    def _b5_skeleton(part: str) -> str:
        v_main = "" if part == "main" else ' style="visibility:hidden"'
        v_cta = "" if part == "cta" else ' style="visibility:hidden"'
        v_qr = ' style="display:none"' if not has_qr_image else "" if part == "qr" else ' style="visibility:hidden"'
        return (
            f'<div class="kt-layer {rcls}">'
            f'<div class="kt-b5-wrap">'
            f'<div class="kt-b5-main">'
            f'<div{v_main}>{logo_html}<div class="kt-cta-title disp" style="font-size:{title_px}px">{_esc(norm["eventName"])}</div></div>'
            f'<div class="kt-cta-btn-row"{v_cta}>'
            f'<span class="kt-cta-btn" style="font-size:{btn_px}px">{_esc(norm["ctaLabel"])} →</span>'
            f'{url_html}'
            f'</div>'
            f'<div class="kt-cta-meta mono"{v_cta}>{_esc(norm["organizer"] or norm["edition"])}</div>'
            f'</div>'
            f'<div class="kt-qr-card"{v_qr}>'
            f'<div class="kt-qr-box" style="width:{qr_size + 24}px;height:{qr_size + 24}px">{qr_inner}</div>'
            f'<div class="kt-qr-hint mono">{_esc(ui["b5QrHint"])}</div>'
            f'</div>'
            f'</div>'
            f'<div class="kt-b5-footer mono"{v_main}><span>{_esc(footer_left)}</span><span>{_esc(footer_right)}</span></div>'
            f'</div>'
        )

    return {
        "id": "beat-05-cta",
        "beatIndex": 5,
        "type": "cta",
        "label": ui["b5Tag"],
        "start": round(start, 3),
        "end": round(start + dur, 3),
        "duration": round(dur, 3),
        "bgHtml": _stage_bg_html(spec, tag_text=ui["b5Tag"], edition=norm["edition"], show_venue_photo=False, accent_corner=True),
        "titlePlate": {"revealSec": 0.16, "animDur": 0.36, "html": _b5_skeleton("main")},
        "ctaPlate": {"revealSec": 0.52, "animDur": 0.36, "html": _b5_skeleton("cta")},
        "qrPlate": {"revealSec": 0.78, "animDur": 0.34, "html": _b5_skeleton("qr")},
        "caption": {
            "text": caption_text,
            "start": round(start + 0.15, 3),
            "end": round(start + dur - 0.12, 3),
            "html": _caption_html(spec, caption_text),
        },
    }


def build_ratio_timeline(
    ratio: str,
    mood: dict[str, Any],
    lang: str,
    verified: dict[str, Any],
    *,
    fps: int,
    beat_durations: list[float],
    beat_captions: list[str],
    has_venue_photo: bool,
    has_event_logo: bool,
    has_qr_image: bool,
) -> dict[str, Any]:
    """Build keyframe-level 5-beat kinetic typography timeline for one target ratio."""
    spec = get_ratio_spec(ratio)
    ui = I18N_UI.get(lang, I18N_UI["en"])
    norm = verified["normalized"]
    beat_hz = float(norm["effectiveBeatHz"])
    beat_step = 1.0 / max(0.5, beat_hz)

    d1, d2, d3, d4, d5 = beat_durations
    t0 = 0.0
    t1 = d1
    t2 = t1 + d2
    t3 = t2 + d3
    t4 = t3 + d4
    total_dur = round(sum(beat_durations), 2)

    beats = [
        _build_beat1_opener(
            spec, ui, norm, lang, start=t0, dur=d1, beat_step=beat_step,
            has_venue_photo=has_venue_photo, caption_text=beat_captions[0],
        ),
        _build_beat2_highlights(
            spec, ui, norm, lang, start=t1, dur=d2, beat_step=beat_step,
            caption_text=beat_captions[1],
        ),
        _build_beat3_lineup(
            spec, ui, norm, lang, start=t2, dur=d3, beat_step=beat_step,
            caption_text=beat_captions[2],
        ),
        _build_beat4_datetime(
            spec, ui, norm, lang, start=t3, dur=d4,
            has_venue_photo=has_venue_photo, caption_text=beat_captions[3],
        ),
        _build_beat5_cta(
            spec, ui, norm, lang, start=t4, dur=d5,
            has_event_logo=has_event_logo, has_qr_image=has_qr_image,
            caption_text=beat_captions[4],
        ),
    ]

    return {
        "ratio": ratio,
        "width": int(spec["width"]),
        "height": int(spec["height"]),
        "fps": fps,
        "duration": total_dur,
        "beatHz": beat_hz,
        "wipeSec": 0.28,
        "wipeColor": mood["wipeColor"],
        "safeZoneSvg": build_safe_zone_svg(spec),
        "beats": beats,
    }


def build_cover_html(
    ratio: str,
    lang: str,
    verified: dict[str, Any],
    *,
    has_venue_photo: bool,
    has_event_logo: bool,
) -> str:
    """Build crisp hero poster still (`cover.png`) combining monumental opener, date/timezone, and venue."""
    spec = get_ratio_spec(ratio)
    rcls = _ratio_cls(ratio)
    is_cjk = _is_cjk_lang(lang)
    norm = verified["normalized"]
    max_w = int(spec["width"]) - int(spec["padX"]) * 2 - 40
    base_px = int(spec["openerCjkPx"] if is_cjk else spec["openerDisplayPx"])
    lines = norm["openerLines"]
    fitted = [_fit_font_px(ln, base_px, max_w, is_cjk=is_cjk, min_px=52) for ln in lines]

    lines_html = []
    for idx, ln in enumerate(lines):
        cls = "kt-b1-line disp" + (" is-accent" if (idx == len(lines) - 1 and len(lines) > 1) else "")
        lines_html.append(f'<div class="kt-b1-line-slot"><div class="{cls}" style="font-size:{fitted[idx]}px">{_esc(ln)}</div></div>')

    logo_html = '<div class="kt-logo-slot"><img class="kt-logo-img" data-asset-id="event-logo" alt="Event logo" /></div>' if has_event_logo else ""
    marquee_txt = f"{norm['eventName']} · {norm['dateLockup']} {norm['year']} {norm['timezone']} · {norm['venueLockup']}"
    pills_html = "".join(
        f'<span class="kt-pill mono{" accent" if i == 0 else ""}" style="font-size:{max(18, int(spec["pillPx"]) - 2)}px">{_esc(p)}</span>'
        for i, p in enumerate(norm["topicPills"][:3])
    )
    bg = _stage_bg_html(
        spec,
        tag_text=f"{norm['dateLockup']} {norm['year']} · {norm['timezone']}",
        edition=norm["venueLockup"],
        show_venue_photo=has_venue_photo,
        accent_corner=True,
    )
    return (
        f'{bg}'
        f'<div class="kt-layer {rcls}">'
        f'<div class="kt-b1-wrap">'
        f'{logo_html}'
        f'{"".join(lines_html)}'
        f'<div style="display:flex;flex-wrap:wrap;gap:14px;margin-top:16px">{pills_html}</div>'
        f'</div>'
        f'</div>'
        f'{_marquee_html(spec, marquee_txt, position="bottom")}'
    )
