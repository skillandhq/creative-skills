"""Pure-function M4-HTML-SVG assembly core for VID-227 (Frosted Glass Launch Film).

Pure-function contract:
- Pure Python only: JSON dict in -> JSON dict out.
- 0 file I/O, 0 network, 0 PIL/Chrome/FFmpeg imports or calls.
- Emits shot/keyframe-level TimelineSpec (<= 6 keyframes per track, named glass
  easings `glass_glide`, `prism_rise`, `orb_drift`, `glass_settle`, `glass_fade`;
  NEVER per-frame tables), static Frosted Glass HTML/CSS/SVG (0 <script>, 0 on*=,
  0 external URLs, 0 pre-filled src=), local screenshots/logo strictly via
  `data-asset-id` slots, plus 4-language SRT/ASS subtitles, storyboard, and
  compliance/privacy/number-lineage audit.
"""

from __future__ import annotations

import html as html_lib
import re
from typing import Any

from core import audit as audit_core
from core import subtitles as subtitles_core

STEP_NAME = "frosted-glass-launch-film"
STEP_VERSION = 1

HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
CJK_RE = re.compile(r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]")
TAG_RE = re.compile(r"<[^>]+>")

SCENE_WEIGHTS: list[tuple[str, float]] = [
    ("hero-reveal", 5.5),
    ("problem-shift", 5.5),
    ("ui-feature-1", 7.0),
    ("ui-feature-2", 7.0),
    ("metrics-proof", 6.0),
    ("cta-outro", 5.0),
]

UI_LABELS: dict[str, dict[str, str]] = {
    "en": {
        "launch_kicker": "PRODUCT LAUNCH",
        "before_tag": "BEFORE",
        "after_tag": "NOW WITH",
        "shift_kicker": "WORKFLOW SHIFT",
        "feature_prefix": "FEATURE",
        "metrics_kicker": "VERIFIED SPECS",
        "metrics_title": "Built on Measurable Results",
        "metrics_sub": "Every figure below comes directly from the release brief.",
        "outro_kicker": "AVAILABLE NOW",
        "default_cta": "Explore the Release",
        "default_avail": "Ready across desktop and cloud workspaces",
        "verified_pill": "BRIEF-VERIFIED METRICS",
        "scene_names": {
            "hero-reveal": "Opening Reveal",
            "problem-shift": "Problem to Shift",
            "ui-feature-1": "UI Showcase 1",
            "ui-feature-2": "UI Showcase 2",
            "metrics-proof": "Verified Proof",
            "cta-outro": "Availability & CTA",
        },
    },
    "zh": {
        "launch_kicker": "新品发布",
        "before_tag": "过去流程",
        "after_tag": "全新体验",
        "shift_kicker": "效率跃迁",
        "feature_prefix": "核心功能",
        "metrics_kicker": "实测数据",
        "metrics_title": "来自真实简报的关键表现",
        "metrics_sub": "以下全部数据均与发布简报逐项核对，无虚构指标。",
        "outro_kicker": "现已发布",
        "default_cta": "立即体验新版本",
        "default_avail": "支持桌面端与云端工作区同步使用",
        "verified_pill": "数据已逐项核对",
        "scene_names": {
            "hero-reveal": "磨砂开场揭示",
            "problem-shift": "痛点与转变",
            "ui-feature-1": "界面亮点一",
            "ui-feature-2": "界面亮点二",
            "metrics-proof": "实测数据证明",
            "cta-outro": "获取方式与行动号召",
        },
    },
    "ja": {
        "launch_kicker": "プロダクト発表",
        "before_tag": "これまで",
        "after_tag": "これから",
        "shift_kicker": "ワークフロー刷新",
        "feature_prefix": "機能",
        "metrics_kicker": "検証済み数値",
        "metrics_title": "ブリーフに基づく実測データ",
        "metrics_sub": "表示されるすべての数値はリリースブリーフと照合済みです。",
        "outro_kicker": "今すぐ利用可能",
        "default_cta": "リリースを見る",
        "default_avail": "デスクトップとクラウドワークスペースに対応",
        "verified_pill": "数値照合済み",
        "scene_names": {
            "hero-reveal": "オープニング",
            "problem-shift": "課題から解決へ",
            "ui-feature-1": "UIハイライト 1",
            "ui-feature-2": "UIハイライト 2",
            "metrics-proof": "検証済み指標",
            "cta-outro": "提供開始とCTA",
        },
    },
    "ko": {
        "launch_kicker": "제품 출시",
        "before_tag": "기존 방식",
        "after_tag": "새로운 변화",
        "shift_kicker": "워크플로 전환",
        "feature_prefix": "핵심 기능",
        "metrics_kicker": "검증된 지표",
        "metrics_title": "브리프 기반 핵심 성과",
        "metrics_sub": "표시된 모든 수치는 입력 브리프와 100% 대조 검증되었습니다.",
        "outro_kicker": "지금 바로 시작",
        "default_cta": "출시 버전 살펴보기",
        "default_avail": "데스크톱과 클라우드 워크스페이스에서 바로 사용",
        "verified_pill": "수치 검증 완료",
        "scene_names": {
            "hero-reveal": "오프닝 공개",
            "problem-shift": "문제와 전환",
            "ui-feature-1": "UI 하이라이트 1",
            "ui-feature-2": "UI 하이라이트 2",
            "metrics-proof": "검증된 지표",
            "cta-outro": "출시 안내 & CTA",
        },
    },
}


def _esc(text: Any) -> str:
    return html_lib.escape(str(text or "").strip(), quote=True)


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    raw = hex_color.lstrip("#")
    return (int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16))


def _rgb_to_hex(r: int, g: int, b: int) -> str:
    return "#{:02X}{:02X}{:02X}".format(max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))


def _hex_rgba(hex_color: str, alpha: float) -> str:
    r, g, b = _hex_to_rgb(hex_color)
    return f"rgba({r},{g},{b},{alpha:.2f})"


def _rel_lum(hex_color: str) -> float:
    def ch(c: int) -> float:
        s = c / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = _hex_to_rgb(hex_color)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def _contrast_ratio(hex_a: str, hex_b: str) -> float:
    la, lb = _rel_lum(hex_a), _rel_lum(hex_b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def _calibrate_accent(accent_hex: str, card_solid: str, is_dark: bool) -> str:
    """Adjust lightness gently if needed so accent text achieves >= 4.5:1 on glass surface."""
    if _contrast_ratio(accent_hex, card_solid) >= 4.5:
        return accent_hex.upper()
    r, g, b = _hex_to_rgb(accent_hex)
    for step in range(1, 20):
        t = step / 20.0
        if is_dark:
            nr = int(round(r + (245 - r) * t))
            ng = int(round(g + (248 - g) * t))
            nb = int(round(b + (255 - b) * t))
        else:
            nr = int(round(r * (1.0 - t * 0.72)))
            ng = int(round(g * (1.0 - t * 0.72)))
            nb = int(round(b * (1.0 - t * 0.72)))
        cand = _rgb_to_hex(nr, ng, nb)
        if _contrast_ratio(cand, card_solid) >= 4.5:
            return cand
    return "#38BDF8" if is_dark else "#1D4ED8"


def _contrast_ink(bg_hex: str) -> str:
    return "#FFFFFF" if _contrast_ratio("#FFFFFF", bg_hex) >= _contrast_ratio("#0F172A", bg_hex) else "#0F172A"


def _monogram(name: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]+", " ", (name or "").strip()).strip()
    if not clean:
        return "FG"
    if CJK_RE.search(clean):
        chars = [c for c in clean if not c.isspace()]
        return "".join(chars[:2])
    parts = clean.split()
    if len(parts) >= 2:
        return (parts[0][0] + parts[1][0]).upper()
    return clean[:2].upper()


def _resolve_palette(themes_cfg: dict[str, Any], theme_id: str, accent_override: str | None) -> dict[str, str]:
    themes = themes_cfg.get("themes") or {}
    if theme_id not in themes:
        raise ValueError(f"Unknown theme `{theme_id}`. Choose from {', '.join(sorted(themes))}.")
    pal = dict(themes[theme_id])
    if accent_override:
        acc = str(accent_override).strip()
        if not HEX_RE.fullmatch(acc):
            raise ValueError(f"Invalid --accent color `{acc}`. Expected #RRGGBB.")
        is_dark = pal.get("mode") == "dark"
        cal = _calibrate_accent(acc.upper(), pal["cardSolid"], is_dark)
        pal["accent"] = cal
        pal["accentInk"] = _contrast_ink(cal)
        pal["accentSoft"] = _hex_rgba(cal, 0.18 if is_dark else 0.11)
        pal["accentBorder"] = _hex_rgba(cal, 0.44 if is_dark else 0.34)
    return pal


def _icon_svg(kind: str, color: str, size: int = 20) -> str:
    if kind == "check":
        d = "M4.5 10.5L8.2 14.2L15.5 6.5"
    elif kind == "cross":
        d = "M6 6L14 14M14 6L6 14"
    elif kind == "arrow":
        d = "M4.5 10H15.5M11 5.5L15.5 10L11 14.5"
    elif kind == "spark":
        d = "M10 2.5L11.8 8.2L17.5 10L11.8 11.8L10 17.5L8.2 11.8L2.5 10L8.2 8.2Z"
    else:
        d = "M4 10H16M10 4V16"
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 20 20" fill="none">'
        f'<path d="{d}" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    )


def _logo_block(product: str, has_logo: bool, pal: dict[str, str], size: int = 58) -> str:
    if has_logo:
        return (
            f'<div class="fg-logo-box" style="width:{size}px;height:{size}px;">'
            f'<img class="fg-logo-img" data-asset-id="brand_logo" alt="{_esc(product)} logo"/></div>'
        )
    mono = _esc(_monogram(product))
    return (
        f'<div class="fg-logo-box fg-logo-mono" style="width:{size}px;height:{size}px;'
        f'background:linear-gradient(135deg,{pal["accent"]},{pal["accentSecondary"]});color:{pal["accentInk"]};">'
        f"{mono}</div>"
    )


def _build_shared_css(p: dict[str, str]) -> str:
    return f"""
*{{box-sizing:border-box;margin:0;padding:0}}
.fg-root{{position:relative;width:100%;height:100%;font-family:"sans","Inter","Plus Jakarta Sans","Noto Sans SC","Noto Sans JP","Noto Sans KR",system-ui,sans-serif;color:{p['ink']};overflow:hidden;-webkit-font-smoothing:antialiased}}
.fg-mono{{font-family:"mono","JetBrains Mono","IBM Plex Mono","Cascadia Mono",Consolas,monospace;font-variant-numeric:tabular-nums}}
.fg-bg{{position:absolute;inset:0;background:{p['bgGradient']}}}
.fg-grid{{position:absolute;inset:0;background-image:linear-gradient(to right,{p['gridLine']} 1px,transparent 1px),linear-gradient(to bottom,{p['gridLine']} 1px,transparent 1px);background-size:64px 64px}}
.fg-orbs{{position:absolute;inset:-80px;pointer-events:none}}
.fg-orb{{position:absolute;border-radius:999px;filter:blur(72px)}}
.fg-panel{{position:relative;background:{p['glassFill']};backdrop-filter:blur(26px) saturate(165%);-webkit-backdrop-filter:blur(26px) saturate(165%);border:1px solid {p['rimBorder']};border-radius:28px;box-shadow:inset 0 1.5px 0 {p['rimTop']},inset 1px 0 0 {p['rimBorder']},0 0 0 1px {p['outerRing']},{p['shadow']};overflow:hidden}}
.fg-panel::before{{content:"";position:absolute;inset:0;background:linear-gradient(135deg,{p['rimTop']} 0%,transparent 36%);opacity:0.22;pointer-events:none}}
.fg-panel-strong{{background:{p['glassFillStrong']}}}
.fg-panel-muted{{background:{p['glassFillMuted']}}}
.fg-panel-accent{{border-color:{p['accentBorder']};box-shadow:inset 0 1.5px 0 {p['rimTop']},0 0 0 1.5px {p['accentBorder']},{p['shadow']}}}
.fg-pill{{display:inline-flex;align-items:center;gap:8px;padding:8px 18px;border-radius:999px;font-size:16px;font-weight:700;letter-spacing:0.06em;text-transform:uppercase;background:{p['accentSoft']};color:{p['accent']};border:1px solid {p['accentBorder']};box-shadow:inset 0 1px 0 {p['rimTop']}}}
.fg-pill-glass{{display:inline-flex;align-items:center;gap:8px;padding:8px 18px;border-radius:999px;font-size:16px;font-weight:600;background:{p['glassFillStrong']};color:{p['muted']};border:1px solid {p['rimBorder']};box-shadow:inset 0 1px 0 {p['rimTop']}}}
.fg-pill-danger{{background:{p['dangerSoft']};color:{p['danger']};border-color:{p['dangerSoft']}}}
.fg-pill-ok{{background:{p['successSoft']};color:{p['success']};border-color:{p['successSoft']}}}
.fg-logo-box{{border-radius:16px;display:flex;align-items:center;justify-content:center;overflow:hidden;border:1px solid {p['rimBorder']};box-shadow:inset 0 1px 0 {p['rimTop']},0 10px 24px rgba(15,23,42,0.16);flex-shrink:0}}
.fg-logo-mono{{font-size:22px;font-weight:800;letter-spacing:-0.02em}}
.fg-logo-img{{width:100%;height:100%;object-fit:contain;padding:6px;background:{p['glassFillStrong']}}}
.fg-bezel{{position:relative;border-radius:26px;padding:12px;background:{p['bezelBg']};backdrop-filter:blur(26px) saturate(165%);-webkit-backdrop-filter:blur(26px) saturate(165%);border:1px solid {p['rimBorder']};box-shadow:inset 0 1.5px 0 {p['rimTop']},0 0 0 1px {p['outerRing']},{p['shadow']};display:flex;flex-direction:column;gap:10px}}
.fg-bezel-bar{{display:flex;align-items:center;justify-content:space-between;padding:6px 14px;border-radius:14px;background:{p['bezelChrome']};border:1px solid {p['rimBorder']}}}
.fg-dots{{display:flex;gap:7px;align-items:center}}
.fg-dot{{width:10px;height:10px;border-radius:999px;background:{p['subtle']};opacity:0.45}}
.fg-dot-a{{background:{p['accent']};opacity:0.85}}
.fg-bezel-title{{font-size:13px;font-weight:600;color:{p['subtle']};letter-spacing:0.02em}}
.fg-screen-wrap{{position:relative;width:100%;aspect-ratio:16/10;border-radius:16px;overflow:hidden;border:1px solid {p['rimBorder']};background:{p['cardSolid']}}}
.fg-screen{{width:100%;height:100%;object-fit:cover;object-position:top left;display:block}}
.fg-chip{{display:flex;align-items:center;gap:12px;padding:14px 18px;border-radius:18px;background:{p['glassFillStrong']};border:1px solid {p['rimBorder']};box-shadow:inset 0 1px 0 {p['rimTop']},0 12px 30px rgba(15,23,42,0.10)}}
.fg-chip-ico{{width:34px;height:34px;border-radius:10px;display:flex;align-items:center;justify-content:center;background:{p['accentSoft']};border:1px solid {p['accentBorder']};flex-shrink:0}}
.fg-chip-txt{{font-size:19px;font-weight:600;line-height:1.32;color:{p['ink']}}}
.fg-cta-btn{{display:inline-flex;align-items:center;gap:12px;padding:18px 34px;border-radius:999px;background:linear-gradient(135deg,{p['accent']},{p['accentSecondary']});color:{p['accentInk']};font-size:24px;font-weight:700;letter-spacing:-0.01em;border:1px solid {p['rimTop']};box-shadow:inset 0 1.5px 0 rgba(255,255,255,0.45),0 18px 40px rgba(15,23,42,0.22)}}
.fg-url-pill{{display:inline-flex;align-items:center;padding:12px 24px;border-radius:999px;background:{p['glassFillStrong']};border:1px solid {p['rimBorder']};font-size:20px;font-weight:600;color:{p['muted']}}}
.fg-prog{{position:absolute;display:flex;gap:8px;align-items:center}}
.fg-seg{{height:5px;border-radius:99px;background:{p['rimBorder']};flex:1;opacity:0.55}}
.fg-seg-on{{background:{p['accent']};opacity:1}}
.fg-title-xl{{font-weight:800;letter-spacing:-0.03em;line-height:1.08;color:{p['ink']}}}
.fg-title-lg{{font-weight:800;letter-spacing:-0.025em;line-height:1.14;color:{p['ink']}}}
.fg-sub{{font-weight:500;line-height:1.45;color:{p['muted']}}}
.fg-list{{list-style:none;display:flex;flex-direction:column;gap:14px}}
.fg-li{{display:flex;align-items:flex-start;gap:12px;font-size:21px;line-height:1.38;font-weight:500;color:{p['ink']}}}
.fg-li-ico{{width:28px;height:28px;border-radius:9px;display:flex;align-items:center;justify-content:center;flex-shrink:0;margin-top:2px}}
.fg-metric-val{{font-weight:800;letter-spacing:-0.03em;line-height:1.02;color:{p['accent']}}}
.fg-metric-lbl{{font-weight:700;line-height:1.28;color:{p['ink']}}}
.fg-metric-note{{font-weight:500;line-height:1.35;color:{p['subtle']}}}
""".strip()


def _orbs_html(p: dict[str, str], variant: int) -> str:
    positions = [
        ("6%", "8%", 540, "58%", "12%", 480, "28%", "56%", 520, "70%", "64%", 360),
        ("54%", "6%", 520, "10%", "18%", 460, "62%", "58%", 500, "18%", "66%", 380),
        ("12%", "14%", 500, "66%", "8%", 540, "46%", "62%", 460, "8%", "60%", 360),
        ("60%", "12%", 520, "14%", "10%", 480, "18%", "58%", 520, "64%", "62%", 380),
        ("20%", "6%", 560, "62%", "22%", 460, "12%", "58%", 480, "68%", "54%", 400),
        ("24%", "10%", 560, "54%", "14%", 500, "34%", "54%", 520, "14%", "58%", 360),
    ]
    x1, y1, s1, x2, y2, s2, x3, y3, s3, x4, y4, s4 = positions[variant % len(positions)]
    return (
        '<div class="fg-orbs">'
        f'<div class="fg-orb" style="left:{x1};top:{y1};width:{s1}px;height:{s1}px;background:{p["orbA"]};"></div>'
        f'<div class="fg-orb" style="left:{x2};top:{y2};width:{s2}px;height:{s2}px;background:{p["orbB"]};"></div>'
        f'<div class="fg-orb" style="left:{x3};top:{y3};width:{s3}px;height:{s3}px;background:{p["orbC"]};"></div>'
        f'<div class="fg-orb" style="left:{x4};top:{y4};width:{s4}px;height:{s4}px;background:{p["orbD"]};"></div>'
        "</div>"
    )


def _progress_bar(active_idx: int, sz: dict[str, int], aspect: str) -> str:
    segs = []
    for i in range(6):
        cls = "fg-seg fg-seg-on" if i <= active_idx else "fg-seg"
        segs.append(f'<div class="{cls}"></div>')
    bottom = max(24, sz["bottom"] - 36) if aspect != "9x16" else sz["bottom"] - 22
    left = sz["left"]
    right = sz["right"]
    return f'<div class="fg-prog" style="left:{left}px;right:{right}px;bottom:{bottom}px;">{"".join(segs)}</div>'


def _orb_kfs(dur: float, dx: float = 28.0, dy: float = -18.0) -> list[dict[str, Any]]:
    return [
        {"t": 0.0, "x": -dx * 0.5, "y": dy * 0.4, "scale": 1.0, "opacity": 0.92, "easing": "orb_drift"},
        {"t": round(dur * 0.5, 3), "x": dx * 0.5, "y": -dy * 0.5, "scale": 1.04, "opacity": 1.0, "easing": "orb_drift"},
        {"t": round(dur, 3), "x": -dx * 0.25, "y": dy * 0.2, "scale": 1.01, "opacity": 0.94, "easing": "orb_drift"},
    ]


def _glide_kfs(delay: float, dur: float, *, dx: float = 0.0, dy: float = 42.0, scale: float = 0.97, easing: str = "glass_glide") -> list[dict[str, Any]]:
    t_in = round(min(dur * 0.35, delay), 3)
    t_settle = round(min(dur - 0.6, t_in + 0.72), 3)
    t_hold = round(max(t_settle + 0.2, dur - 0.48), 3)
    return [
        {"t": 0.0, "x": dx, "y": dy, "scale": scale, "opacity": 0.0, "easing": easing},
        {"t": t_in, "x": dx, "y": dy, "scale": scale, "opacity": 0.0, "easing": easing},
        {"t": t_settle, "x": 0.0, "y": 0.0, "scale": 1.0, "opacity": 1.0, "easing": easing},
        {"t": t_hold, "x": 0.0, "y": 0.0, "scale": 1.0, "opacity": 1.0, "easing": "glass_settle"},
        {"t": round(dur, 3), "x": 0.0, "y": -14.0, "scale": 0.99, "opacity": 0.0, "easing": "glass_fade"},
    ]


def _normalize_payload(payload: dict[str, Any], themes_cfg: dict[str, Any]) -> dict[str, Any]:
    product = str(payload.get("product") or "").strip()
    if not product:
        raise ValueError("`product` name is required in brief.json.")

    lang = str(payload.get("lang") or "en").strip().lower()
    if lang not in UI_LABELS:
        raise ValueError(f"Unsupported lang `{lang}`. Choose from en, zh, ja, ko.")

    theme = str(payload.get("theme") or themes_cfg.get("defaultTheme") or "arctic-glass").strip()
    palette = _resolve_palette(themes_cfg, theme, payload.get("accent"))

    fps = int(payload.get("fps") or 30)
    if fps not in (24, 30):
        raise ValueError(f"Unsupported fps `{fps}`. Choose 24 or 30.")

    preview_sec = payload.get("previewSeconds")
    if preview_sec is not None:
        try:
            total_dur = float(preview_sec)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid previewSeconds: {preview_sec}") from exc
        if not (12.0 <= total_dur <= 20.0):
            raise ValueError(f"--preview-seconds must be between 12.0s and 20.0s (got {total_dur:.2f}s).")
    else:
        raw_dur = payload.get("duration")
        total_dur = 36.0 if raw_dur in (None, "") else float(raw_dur)
        if not (30.0 <= total_dur <= 60.0):
            raise ValueError(f"Launch film duration must be between 30.0s and 60.0s (got {total_dur:.2f}s).")

    raw_aspects = payload.get("aspects") or ["16x9", "9x16", "1x1"]
    aspects_cfg = themes_cfg.get("aspects") or {}
    aspects: list[str] = []
    for a in raw_aspects:
        tok = str(a).strip().lower()
        if tok not in aspects_cfg:
            raise ValueError(f"Unsupported aspect `{tok}`. Choose from 16x9, 9x16, 1x1.")
        if tok not in aspects:
            aspects.append(tok)
    if not aspects:
        raise ValueError("At least one target aspect (`16x9`, `9x16`, `1x1`) is required.")

    screen_count = int(payload.get("screenCount") or 0)
    if screen_count < 1:
        raise ValueError("At least 1 product UI screenshot is required (`screens` in brief.json or --screen).")

    ui = UI_LABELS[lang]
    headline = str(payload.get("headline") or f"Introducing {product}").strip()
    tagline = str(payload.get("tagline") or "").strip()
    if not tagline:
        raise ValueError("`tagline` is required in brief.json.")

    version = str(payload.get("version") or "").strip()
    release_date = str(payload.get("releaseDate") or "").strip()

    problem_title = str(payload.get("problemTitle") or ui["before_tag"]).strip()
    problem_points = [str(x).strip() for x in (payload.get("problemPoints") or []) if str(x).strip()][:3]
    if not problem_points:
        raise ValueError("`problemPoints` (1-3 factual friction points) is required in brief.json.")

    shift_title = str(payload.get("shiftTitle") or f"{ui['after_tag']} {product}").strip()
    shift_points = [str(x).strip() for x in (payload.get("shiftPoints") or []) if str(x).strip()][:3]
    if not shift_points:
        raise ValueError("`shiftPoints` (1-3 factual workflow improvements) is required in brief.json.")

    raw_feats = payload.get("features") or []
    if not isinstance(raw_feats, list) or len(raw_feats) < 2:
        raise ValueError("`features` must contain at least 2 UI feature showcase items.")
    features: list[dict[str, Any]] = []
    for idx, f in enumerate(raw_feats[:2], 1):
        if not isinstance(f, dict) or not str(f.get("title") or "").strip():
            raise ValueError(f"features[{idx}] requires a non-empty `title`.")
        callouts = [str(c).strip() for c in (f.get("callouts") or []) if str(c).strip()][:3]
        if not callouts:
            callouts = [str(f.get("detail") or f.get("title")).strip()]
        features.append({
            "badge": str(f.get("badge") or f"{ui['feature_prefix']} 0{idx}").strip(),
            "title": str(f.get("title")).strip(),
            "detail": str(f.get("detail") or "").strip(),
            "callouts": callouts,
            "windowTitle": str(f.get("windowTitle") or f"{product} — {f.get('title')}").strip(),
            "screenId": "screen_01" if idx == 1 else ("screen_02" if screen_count >= 2 else "screen_01"),
            "caption": str(f.get("caption") or f"{f.get('title')}: {f.get('detail') or callouts[0]}").strip(),
        })

    raw_metrics = payload.get("metrics") or []
    if not isinstance(raw_metrics, list) or not (2 <= len(raw_metrics) <= 4):
        raise ValueError("`metrics` must contain 2 to 4 brief-supplied verified metrics (never fabricated).")
    metrics: list[dict[str, str]] = []
    for idx, m in enumerate(raw_metrics[:4], 1):
        if not isinstance(m, dict):
            raise ValueError(f"metrics[{idx}] must be an object with `value` and `label`.")
        val = str(m.get("value") if m.get("value") is not None else "").strip()
        lbl = str(m.get("label") or "").strip()
        note = str(m.get("note") or "").strip()
        if not val or not lbl:
            raise ValueError(f"metrics[{idx}] requires non-empty `value` and `label`.")
        metrics.append({"value": val, "label": lbl, "note": note})

    cta_title = str(payload.get("ctaTitle") or f"Start with {product}").strip()
    cta_label = str(payload.get("ctaLabel") or ui["default_cta"]).strip()
    availability = str(payload.get("availability") or ui["default_avail"]).strip()
    url = str(payload.get("url") or "").strip()
    if not url:
        raise ValueError("`url` is required in brief.json for the outro scene.")

    raw_caps = payload.get("sceneCaptions") or []
    default_caps = [
        f"{product}{(' ' + version) if version else ''}: {tagline}",
        f"{problem_points[0]} -> {shift_points[0]}",
        features[0]["caption"],
        features[1]["caption"],
        " · ".join(f"{m['value']} {m['label']}" for m in metrics[:3]),
        f"{cta_title} — {cta_label} ({url})",
    ]
    captions: list[str] = []
    for i in range(6):
        c = str(raw_caps[i]).strip() if i < len(raw_caps) and str(raw_caps[i]).strip() else default_caps[i]
        captions.append(c)

    return {
        "product": product,
        "version": version,
        "releaseDate": release_date,
        "headline": headline,
        "tagline": tagline,
        "problemTitle": problem_title,
        "problemPoints": problem_points,
        "shiftTitle": shift_title,
        "shiftPoints": shift_points,
        "features": features,
        "metrics": metrics,
        "metricsTitle": str(payload.get("metricsTitle") or ui["metrics_title"]).strip(),
        "metricsSub": str(payload.get("metricsSub") or ui["metrics_sub"]).strip(),
        "ctaTitle": cta_title,
        "ctaLabel": cta_label,
        "availability": availability,
        "url": url,
        "lang": lang,
        "theme": theme,
        "palette": palette,
        "fps": fps,
        "duration": round(total_dur, 3),
        "isPreviewCut": preview_sec is not None,
        "aspects": aspects,
        "hasLogo": bool(payload.get("hasLogo")),
        "screenCount": screen_count,
        "hasBgm": bool(payload.get("hasBgm")),
        "aiGeneratedScreens": bool(payload.get("aiGeneratedScreens")),
        "strictPrivacy": bool(payload.get("strictPrivacy")),
        "redactedTextCount": int(payload.get("redactedTextCount") or 0),
        "captions": captions,
    }


def _allocate_scene_windows(total_dur: float) -> list[dict[str, Any]]:
    wsum = sum(w for _, w in SCENE_WEIGHTS)
    out: list[dict[str, Any]] = []
    cur = 0.0
    for idx, (sid, weight) in enumerate(SCENE_WEIGHTS):
        if idx == len(SCENE_WEIGHTS) - 1:
            end = round(total_dur, 3)
        else:
            end = round(cur + total_dur * (weight / wsum), 3)
        out.append({"id": sid, "start": round(cur, 3), "end": end, "dur": round(end - cur, 3)})
        cur = end
    return out


def _scene_hero(norm: dict[str, Any], aspect: str, sz: dict[str, int], dur: float) -> dict[str, Any]:
    p = norm["palette"]
    ui = UI_LABELS[norm["lang"]]
    top, right, bottom, left = sz["top"], sz["right"], sz["bottom"], sz["left"]
    pills: list[str] = [f'<span class="fg-pill">{_esc(ui["launch_kicker"])}</span>']
    if norm["version"]:
        pills.append(f'<span class="fg-pill-glass fg-mono">{_esc(norm["version"])}</span>')
    if norm["releaseDate"]:
        pills.append(f'<span class="fg-pill-glass">{_esc(norm["releaseDate"])}</span>')

    logo = _logo_block(norm["product"], norm["hasLogo"], p, size=62 if aspect != "1x1" else 54)

    if aspect == "16x9":
        hero_html = (
            f'<div style="position:absolute;top:{top + 48}px;left:{left}px;width:960px;">'
            f'<div class="fg-panel fg-panel-strong" style="padding:46px 50px;display:flex;flex-direction:column;gap:24px;">'
            f'<div style="display:flex;align-items:center;gap:14px;flex-wrap:wrap;">{"".join(pills)}</div>'
            f'<div style="display:flex;align-items:center;gap:18px;">{logo}'
            f'<div class="fg-title-lg" style="font-size:32px;">{_esc(norm["product"])}</div></div>'
            f'<div class="fg-title-xl" style="font-size:70px;">{_esc(norm["headline"])}</div>'
            f'<div class="fg-sub" style="font-size:26px;">{_esc(norm["tagline"])}</div>'
            f"</div></div>"
        )
        preview_html = (
            f'<div style="position:absolute;top:{top + 110}px;right:{right}px;width:740px;">'
            f'<div class="fg-bezel">'
            f'<div class="fg-bezel-bar"><div class="fg-dots"><span class="fg-dot fg-dot-a"></span><span class="fg-dot"></span><span class="fg-dot"></span></div>'
            f'<div class="fg-bezel-title fg-mono">{_esc(norm["features"][0]["windowTitle"])}</div></div>'
            f'<div class="fg-screen-wrap"><img class="fg-screen" data-asset-id="screen_01" alt="Hero product preview"/></div>'
            f"</div></div>"
        )
    elif aspect == "9x16":
        hero_html = (
            f'<div style="position:absolute;top:{top + 26}px;left:{left}px;right:{right}px;">'
            f'<div class="fg-panel fg-panel-strong" style="padding:36px 36px;display:flex;flex-direction:column;gap:20px;">'
            f'<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">{"".join(pills)}</div>'
            f'<div style="display:flex;align-items:center;gap:14px;">{logo}'
            f'<div class="fg-title-lg" style="font-size:28px;">{_esc(norm["product"])}</div></div>'
            f'<div class="fg-title-xl" style="font-size:56px;">{_esc(norm["headline"])}</div>'
            f'<div class="fg-sub" style="font-size:23px;">{_esc(norm["tagline"])}</div>'
            f"</div></div>"
        )
        preview_html = (
            f'<div style="position:absolute;top:{top + 610}px;left:{left}px;right:{right}px;">'
            f'<div class="fg-bezel">'
            f'<div class="fg-bezel-bar"><div class="fg-dots"><span class="fg-dot fg-dot-a"></span><span class="fg-dot"></span><span class="fg-dot"></span></div>'
            f'<div class="fg-bezel-title fg-mono">{_esc(norm["product"])}</div></div>'
            f'<div class="fg-screen-wrap"><img class="fg-screen" data-asset-id="screen_01" alt="Hero product preview"/></div>'
            f"</div></div>"
        )
    else:  # 1x1
        hero_html = (
            f'<div style="position:absolute;top:{top + 8}px;left:{left}px;right:{right}px;">'
            f'<div class="fg-panel fg-panel-strong" style="padding:30px 34px;display:flex;flex-direction:column;gap:14px;">'
            f'<div style="display:flex;align-items:center;justify-content:space-between;gap:12px;">'
            f'<div style="display:flex;align-items:center;gap:12px;">{logo}<div class="fg-title-lg" style="font-size:26px;">{_esc(norm["product"])}</div></div>'
            f'<div style="display:flex;gap:8px;flex-wrap:wrap;">{"".join(pills[:2])}</div></div>'
            f'<div class="fg-title-xl" style="font-size:48px;">{_esc(norm["headline"])}</div>'
            f'<div class="fg-sub" style="font-size:21px;">{_esc(norm["tagline"])}</div>'
            f"</div></div>"
        )
        preview_html = (
            f'<div style="position:absolute;top:{top + 410}px;left:{left + 20}px;right:{right + 20}px;">'
            f'<div class="fg-bezel">'
            f'<div class="fg-bezel-bar"><div class="fg-dots"><span class="fg-dot fg-dot-a"></span><span class="fg-dot"></span><span class="fg-dot"></span></div>'
            f'<div class="fg-bezel-title fg-mono">{_esc(norm["features"][0]["windowTitle"])}</div></div>'
            f'<div class="fg-screen-wrap"><img class="fg-screen" data-asset-id="screen_01" alt="Hero product preview"/></div>'
            f"</div></div>"
        )

    bg_html = f'<div class="fg-root"><div class="fg-bg"></div><div class="fg-grid"></div>{_progress_bar(0, sz, aspect)}</div>'
    cover_html = (
        f'<div class="fg-root"><div class="fg-bg"></div><div class="fg-grid"></div>'
        f'{_orbs_html(p, 0)}{hero_html}{preview_html}{_progress_bar(0, sz, aspect)}</div>'
    )
    return {
        "bgHtml": bg_html,
        "coverHtml": cover_html,
        "layers": [
            {"id": "orbs", "html": f'<div class="fg-root">{_orbs_html(p, 0)}</div>', "keyframes": _orb_kfs(dur, 32.0, -20.0)},
            {"id": "hero-card", "html": f'<div class="fg-root">{hero_html}</div>', "keyframes": _glide_kfs(0.10, dur, dy=46.0, scale=0.97, easing="glass_glide")},
            {"id": "hero-ui", "html": f'<div class="fg-root">{preview_html}</div>', "keyframes": _glide_kfs(0.42, dur, dx=28.0 if aspect == "16x9" else 0.0, dy=40.0, scale=0.96, easing="prism_rise")},
        ],
    }


def _scene_problem_shift(norm: dict[str, Any], aspect: str, sz: dict[str, int], dur: float) -> dict[str, Any]:
    p = norm["palette"]
    ui = UI_LABELS[norm["lang"]]
    top, right, bottom, left = sz["top"], sz["right"], sz["bottom"], sz["left"]

    before_items = "".join(
        f'<li class="fg-li"><span class="fg-li-ico" style="background:{p["dangerSoft"]};">{_icon_svg("cross", p["danger"], 16)}</span><span>{_esc(pt)}</span></li>'
        for pt in norm["problemPoints"]
    )
    after_items = "".join(
        f'<li class="fg-li"><span class="fg-li-ico" style="background:{p["successSoft"]};">{_icon_svg("check", p["success"], 16)}</span><span>{_esc(pt)}</span></li>'
        for pt in norm["shiftPoints"]
    )

    header_html = (
        f'<div style="position:absolute;top:{top + 10}px;left:{left}px;right:{right}px;display:flex;align-items:center;justify-content:space-between;gap:16px;">'
        f'<div style="display:flex;flex-direction:column;gap:10px;">'
        f'<div><span class="fg-pill">{_esc(ui["shift_kicker"])}</span></div>'
        f'<div class="fg-title-lg" style="font-size:{52 if aspect == "16x9" else (44 if aspect == "9x16" else 42)}px;">'
        f'{_esc(norm["problemTitle"])} &rarr; {_esc(norm["shiftTitle"])}</div></div></div>'
    )

    if aspect == "16x9":
        card_before = (
            f'<div style="position:absolute;top:{top + 188}px;left:{left}px;width:840px;height:660px;">'
            f'<div class="fg-panel fg-panel-muted" style="height:100%;padding:42px;display:flex;flex-direction:column;gap:26px;">'
            f'<div><span class="fg-pill fg-pill-danger">{_esc(ui["before_tag"])}</span></div>'
            f'<div class="fg-title-lg" style="font-size:34px;">{_esc(norm["problemTitle"])}</div>'
            f'<ul class="fg-list">{before_items}</ul></div></div>'
        )
        card_after = (
            f'<div style="position:absolute;top:{top + 188}px;right:{right}px;width:840px;height:660px;">'
            f'<div class="fg-panel fg-panel-strong fg-panel-accent" style="height:100%;padding:42px;display:flex;flex-direction:column;gap:26px;">'
            f'<div><span class="fg-pill fg-pill-ok">{_esc(ui["after_tag"])} {_esc(norm["product"])}</span></div>'
            f'<div class="fg-title-lg" style="font-size:34px;">{_esc(norm["shiftTitle"])}</div>'
            f'<ul class="fg-list">{after_items}</ul></div></div>'
        )
    elif aspect == "9x16":
        card_before = (
            f'<div style="position:absolute;top:{top + 210}px;left:{left}px;right:{right}px;">'
            f'<div class="fg-panel fg-panel-muted" style="padding:32px;display:flex;flex-direction:column;gap:20px;">'
            f'<div><span class="fg-pill fg-pill-danger">{_esc(ui["before_tag"])}</span></div>'
            f'<div class="fg-title-lg" style="font-size:28px;">{_esc(norm["problemTitle"])}</div>'
            f'<ul class="fg-list">{before_items}</ul></div></div>'
        )
        card_after = (
            f'<div style="position:absolute;top:{top + 740}px;left:{left}px;right:{right}px;">'
            f'<div class="fg-panel fg-panel-strong fg-panel-accent" style="padding:32px;display:flex;flex-direction:column;gap:20px;">'
            f'<div><span class="fg-pill fg-pill-ok">{_esc(ui["after_tag"])} {_esc(norm["product"])}</span></div>'
            f'<div class="fg-title-lg" style="font-size:28px;">{_esc(norm["shiftTitle"])}</div>'
            f'<ul class="fg-list">{after_items}</ul></div></div>'
        )
    else:  # 1x1
        card_before = (
            f'<div style="position:absolute;top:{top + 166}px;left:{left}px;width:468px;height:730px;">'
            f'<div class="fg-panel fg-panel-muted" style="height:100%;padding:28px;display:flex;flex-direction:column;gap:18px;">'
            f'<div><span class="fg-pill fg-pill-danger">{_esc(ui["before_tag"])}</span></div>'
            f'<div class="fg-title-lg" style="font-size:26px;">{_esc(norm["problemTitle"])}</div>'
            f'<ul class="fg-list">{before_items}</ul></div></div>'
        )
        card_after = (
            f'<div style="position:absolute;top:{top + 166}px;right:{right}px;width:468px;height:730px;">'
            f'<div class="fg-panel fg-panel-strong fg-panel-accent" style="height:100%;padding:28px;display:flex;flex-direction:column;gap:18px;">'
            f'<div><span class="fg-pill fg-pill-ok">{_esc(ui["after_tag"])}</span></div>'
            f'<div class="fg-title-lg" style="font-size:26px;">{_esc(norm["shiftTitle"])}</div>'
            f'<ul class="fg-list">{after_items}</ul></div></div>'
        )

    bg_html = f'<div class="fg-root"><div class="fg-bg"></div><div class="fg-grid"></div>{_progress_bar(1, sz, aspect)}</div>'
    return {
        "bgHtml": bg_html,
        "layers": [
            {"id": "orbs", "html": f'<div class="fg-root">{_orbs_html(p, 1)}</div>', "keyframes": _orb_kfs(dur, -28.0, 20.0)},
            {"id": "header", "html": f'<div class="fg-root">{header_html}</div>', "keyframes": _glide_kfs(0.08, dur, dy=30.0, easing="glass_glide")},
            {"id": "card-before", "html": f'<div class="fg-root">{card_before}</div>', "keyframes": _glide_kfs(0.24, dur, dx=-26.0 if aspect != "9x16" else 0.0, dy=34.0, easing="glass_glide")},
            {"id": "card-after", "html": f'<div class="fg-root">{card_after}</div>', "keyframes": _glide_kfs(0.55, dur, dx=26.0 if aspect != "9x16" else 0.0, dy=40.0, scale=0.96, easing="prism_rise")},
        ],
    }


def _scene_ui_feature(norm: dict[str, Any], feat_idx: int, aspect: str, sz: dict[str, int], dur: float) -> dict[str, Any]:
    p = norm["palette"]
    feat = norm["features"][feat_idx]
    top, right, bottom, left = sz["top"], sz["right"], sz["bottom"], sz["left"]
    scene_num = 2 + feat_idx  # 2 or 3
    flip = feat_idx == 1

    chips_html = "".join(
        f'<div class="fg-chip"><div class="fg-chip-ico">{_icon_svg("spark" if not flip else "check", p["accent"], 18)}</div>'
        f'<div class="fg-chip-txt">{_esc(chip)}</div></div>'
        for chip in feat["callouts"]
    )
    bezel_inner = (
        f'<div class="fg-bezel">'
        f'<div class="fg-bezel-bar"><div class="fg-dots"><span class="fg-dot fg-dot-a"></span><span class="fg-dot"></span><span class="fg-dot"></span></div>'
        f'<div class="fg-bezel-title fg-mono">{_esc(feat["windowTitle"])}</div></div>'
        f'<div class="fg-screen-wrap"><img class="fg-screen" data-asset-id="{feat["screenId"]}" alt="{_esc(feat["title"])}"/></div>'
        f"</div>"
    )

    if aspect == "16x9":
        if not flip:
            bezel_wrap = f'<div style="position:absolute;top:{top + 86}px;left:{left}px;width:1040px;">{bezel_inner}</div>'
            copy_wrap = (
                f'<div style="position:absolute;top:{top + 60}px;right:{right}px;width:660px;display:flex;flex-direction:column;gap:20px;">'
                f'<div class="fg-panel fg-panel-strong" style="padding:34px 36px;display:flex;flex-direction:column;gap:14px;">'
                f'<div><span class="fg-pill">{_esc(feat["badge"])}</span></div>'
                f'<div class="fg-title-lg" style="font-size:44px;">{_esc(feat["title"])}</div>'
                f'<div class="fg-sub" style="font-size:21px;">{_esc(feat["detail"])}</div></div>'
                f'<div style="display:flex;flex-direction:column;gap:12px;">{chips_html}</div></div>'
            )
        else:
            copy_wrap = (
                f'<div style="position:absolute;top:{top + 60}px;left:{left}px;width:660px;display:flex;flex-direction:column;gap:20px;">'
                f'<div class="fg-panel fg-panel-strong" style="padding:34px 36px;display:flex;flex-direction:column;gap:14px;">'
                f'<div><span class="fg-pill">{_esc(feat["badge"])}</span></div>'
                f'<div class="fg-title-lg" style="font-size:44px;">{_esc(feat["title"])}</div>'
                f'<div class="fg-sub" style="font-size:21px;">{_esc(feat["detail"])}</div></div>'
                f'<div style="display:flex;flex-direction:column;gap:12px;">{chips_html}</div></div>'
            )
            bezel_wrap = f'<div style="position:absolute;top:{top + 86}px;right:{right}px;width:1040px;">{bezel_inner}</div>'
    elif aspect == "9x16":
        copy_wrap = (
            f'<div style="position:absolute;top:{top + 14}px;left:{left}px;right:{right}px;display:flex;flex-direction:column;gap:16px;">'
            f'<div class="fg-panel fg-panel-strong" style="padding:28px 32px;display:flex;flex-direction:column;gap:12px;">'
            f'<div><span class="fg-pill">{_esc(feat["badge"])}</span></div>'
            f'<div class="fg-title-lg" style="font-size:40px;">{_esc(feat["title"])}</div>'
            f'<div class="fg-sub" style="font-size:20px;">{_esc(feat["detail"])}</div></div></div>'
        )
        bezel_wrap = (
            f'<div style="position:absolute;top:{top + 365}px;left:{left}px;right:{right}px;display:flex;flex-direction:column;gap:18px;">'
            f"{bezel_inner}"
            f'<div style="display:flex;flex-direction:column;gap:12px;">{chips_html}</div></div>'
        )
    else:  # 1x1
        copy_wrap = (
            f'<div style="position:absolute;top:{top}px;left:{left}px;right:{right}px;">'
            f'<div class="fg-panel fg-panel-strong" style="padding:22px 26px;display:flex;flex-direction:column;gap:8px;">'
            f'<div style="display:flex;align-items:center;gap:12px;"><span class="fg-pill">{_esc(feat["badge"])}</span>'
            f'<div class="fg-title-lg" style="font-size:30px;">{_esc(feat["title"])}</div></div>'
            f'<div class="fg-sub" style="font-size:18px;">{_esc(feat["detail"])}</div></div></div>'
        )
        bezel_wrap = (
            f'<div style="position:absolute;top:{top + 178}px;left:{left + 28}px;right:{right + 28}px;display:flex;flex-direction:column;gap:14px;">'
            f"{bezel_inner}"
            f'<div style="display:grid;grid-template-columns:repeat({min(3, len(feat["callouts"]))},1fr);gap:10px;">{chips_html}</div></div>'
        )

    bg_html = f'<div class="fg-root"><div class="fg-bg"></div><div class="fg-grid"></div>{_progress_bar(scene_num, sz, aspect)}</div>'
    return {
        "bgHtml": bg_html,
        "layers": [
            {"id": "orbs", "html": f'<div class="fg-root">{_orbs_html(p, scene_num)}</div>', "keyframes": _orb_kfs(dur, 26.0 if not flip else -26.0, -18.0)},
            {"id": "ui-bezel", "html": f'<div class="fg-root">{bezel_wrap}</div>', "keyframes": _glide_kfs(0.12, dur, dx=-24.0 if (aspect == "16x9" and not flip) else (24.0 if aspect == "16x9" else 0.0), dy=36.0, scale=0.96, easing="glass_glide")},
            {"id": "feature-copy", "html": f'<div class="fg-root">{copy_wrap}</div>', "keyframes": _glide_kfs(0.38, dur, dx=24.0 if (aspect == "16x9" and not flip) else (-24.0 if aspect == "16x9" else 0.0), dy=34.0, scale=0.97, easing="prism_rise")},
        ],
    }


def _scene_metrics(norm: dict[str, Any], aspect: str, sz: dict[str, int], dur: float) -> dict[str, Any]:
    p = norm["palette"]
    ui = UI_LABELS[norm["lang"]]
    top, right, bottom, left = sz["top"], sz["right"], sz["bottom"], sz["left"]
    metrics = norm["metrics"]
    cols = len(metrics) if aspect == "16x9" else (1 if aspect == "9x16" else 2)

    header_html = (
        f'<div style="position:absolute;top:{top + 22}px;left:{left}px;right:{right}px;display:flex;flex-direction:column;gap:14px;">'
        f'<div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap;">'
        f'<span class="fg-pill">{_esc(ui["metrics_kicker"])}</span>'
        f'<span class="fg-pill-glass">{_esc(ui["verified_pill"])}</span></div>'
        f'<div class="fg-title-xl" style="font-size:{58 if aspect == "16x9" else (48 if aspect == "9x16" else 44)}px;">{_esc(norm["metricsTitle"])}</div>'
        f'<div class="fg-sub" style="font-size:{24 if aspect == "16x9" else 20}px;">{_esc(norm["metricsSub"])}</div></div>'
    )

    val_size = 76 if (aspect == "16x9" and len(metrics) <= 3) else (62 if aspect == "16x9" else (64 if aspect == "9x16" else 56))
    tiles = []
    for m in metrics:
        note_html = f'<div class="fg-metric-note" style="font-size:{18 if aspect != "1x1" else 16}px;">{_esc(m["note"])}</div>' if m["note"] else ""
        tiles.append(
            f'<div class="fg-panel fg-panel-strong fg-panel-accent" style="padding:{38 if aspect == "16x9" else 28}px;display:flex;flex-direction:column;justify-content:center;gap:14px;">'
            f'<div class="fg-metric-val fg-mono" style="font-size:{val_size}px;">{_esc(m["value"])}</div>'
            f'<div class="fg-metric-lbl" style="font-size:{24 if aspect == "16x9" else 21}px;">{_esc(m["label"])}</div>'
            f"{note_html}</div>"
        )

    grid_top = top + 250 if aspect == "16x9" else (top + 290 if aspect == "9x16" else top + 225)
    grid_h = "height:540px;" if aspect == "16x9" else ("height:660px;" if aspect == "1x1" else "")
    grid_html = (
        f'<div style="position:absolute;top:{grid_top}px;left:{left}px;right:{right}px;{grid_h}'
        f'display:grid;grid-template-columns:repeat({cols},1fr);gap:{24 if aspect == "16x9" else 18}px;">'
        f'{"".join(tiles)}</div>'
    )

    bg_html = f'<div class="fg-root"><div class="fg-bg"></div><div class="fg-grid"></div>{_progress_bar(4, sz, aspect)}</div>'
    return {
        "bgHtml": bg_html,
        "layers": [
            {"id": "orbs", "html": f'<div class="fg-root">{_orbs_html(p, 4)}</div>', "keyframes": _orb_kfs(dur, 30.0, 22.0)},
            {"id": "metrics-header", "html": f'<div class="fg-root">{header_html}</div>', "keyframes": _glide_kfs(0.08, dur, dy=30.0, easing="glass_glide")},
            {"id": "metrics-grid", "html": f'<div class="fg-root">{grid_html}</div>', "keyframes": _glide_kfs(0.32, dur, dy=48.0, scale=0.95, easing="prism_rise")},
        ],
    }


def _scene_cta_outro(norm: dict[str, Any], aspect: str, sz: dict[str, int], dur: float) -> dict[str, Any]:
    p = norm["palette"]
    ui = UI_LABELS[norm["lang"]]
    top, right, bottom, left = sz["top"], sz["right"], sz["bottom"], sz["left"]
    logo = _logo_block(norm["product"], norm["hasLogo"], p, size=76 if aspect != "1x1" else 66)

    card_pad = "64px 72px" if aspect == "16x9" else ("48px 40px" if aspect == "9x16" else "44px 48px")
    title_sz = 68 if aspect == "16x9" else (54 if aspect == "9x16" else 52)
    outro_card = (
        f'<div style="position:absolute;top:{top + 40}px;bottom:{bottom + 40}px;left:{left}px;right:{right}px;'
        f'display:flex;align-items:center;justify-content:center;">'
        f'<div class="fg-panel fg-panel-strong fg-panel-accent" style="width:100%;max-width:{1320 if aspect == "16x9" else 900}px;'
        f'padding:{card_pad};display:flex;flex-direction:column;align-items:center;text-align:center;gap:{24 if aspect != "1x1" else 18}px;">'
        f'<div style="display:flex;align-items:center;gap:14px;">{logo}'
        f'<span class="fg-pill">{_esc(ui["outro_kicker"])}</span>'
        + (f'<span class="fg-pill-glass fg-mono">{_esc(norm["version"])}</span>' if norm["version"] else "")
        + "</div>"
        f'<div class="fg-title-xl" style="font-size:{title_sz}px;">{_esc(norm["ctaTitle"])}</div>'
        f'<div class="fg-sub" style="font-size:{25 if aspect == "16x9" else 21}px;max-width:820px;">{_esc(norm["availability"])}</div>'
        f'<div style="display:flex;align-items:center;justify-content:center;gap:18px;flex-wrap:wrap;margin-top:8px;">'
        f'<div class="fg-cta-btn"><span>{_esc(norm["ctaLabel"])}</span>{_icon_svg("arrow", p["accentInk"], 22)}</div>'
        f'<div class="fg-url-pill fg-mono">{_esc(norm["url"])}</div>'
        f"</div></div></div>"
    )

    bg_html = f'<div class="fg-root"><div class="fg-bg"></div><div class="fg-grid"></div>{_progress_bar(5, sz, aspect)}</div>'
    return {
        "bgHtml": bg_html,
        "layers": [
            {"id": "orbs", "html": f'<div class="fg-root">{_orbs_html(p, 5)}</div>', "keyframes": _orb_kfs(dur, -26.0, -24.0)},
            {"id": "outro-card", "html": f'<div class="fg-root">{outro_card}</div>', "keyframes": _glide_kfs(0.14, dur, dy=44.0, scale=0.95, easing="prism_rise")},
        ],
    }


def _build_storyboard(norm: dict[str, Any], windows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], str]:
    ui = UI_LABELS[norm["lang"]]
    snames = ui["scene_names"]
    rows: list[dict[str, Any]] = []
    md_lines = [
        f"# {norm['product']} — Frosted Glass Launch Film Storyboard",
        "",
        f"- **Theme:** `{norm['theme']}` ({norm['palette']['name']})",
        f"- **Language:** `{norm['lang']}` | **Duration:** `{norm['duration']:.2f}s` @ `{norm['fps']} fps`",
        f"- **Target Ratios:** {', '.join(norm['aspects'])}",
        "",
        "| # | Scene | Window | Visual Beat | Subtitle / Voiceover Cue |",
        "|---|---|---|---|---|",
    ]
    beats = [
        f"Luminous frosted hero card + {norm['product']} release pill + floating UI bezel teaser",
        f"Contrast glass panels: {norm['problemTitle']} -> {norm['shiftTitle']}",
        f"Floating frosted UI bezel (`{norm['features'][0]['screenId']}`) + {len(norm['features'][0]['callouts'])} glass callout chips",
        f"Floating frosted UI bezel (`{norm['features'][1]['screenId']}`) + capability highlight cards",
        f"{len(norm['metrics'])} brief-verified translucent KPI glass tiles (0 fabricated numbers)",
        f"Frosted finale card + accent CTA pill (`{norm['ctaLabel']}`) + `{norm['url']}`",
    ]
    for idx, win in enumerate(windows):
        sid = win["id"]
        label = snames.get(sid, sid)
        cue = norm["captions"][idx]
        rows.append({
            "index": idx + 1,
            "id": sid,
            "label": label,
            "start": win["start"],
            "end": win["end"],
            "duration": win["dur"],
            "beat": beats[idx],
            "caption": cue,
        })
        md_lines.append(
            f"| {idx + 1} | `{sid}` ({label}) | {win['start']:.2f}s–{win['end']:.2f}s | {beats[idx]} | {cue} |"
        )
    return rows, "\n".join(md_lines) + "\n"


def assemble(payload: dict[str, Any], themes_cfg: dict[str, Any]) -> dict[str, Any]:
    """Pure-function entry: JSON dict in -> complete M4-HTML-SVG launch-film package out."""
    norm = _normalize_payload(payload, themes_cfg)
    windows = _allocate_scene_windows(norm["duration"])
    shared_css = _build_shared_css(norm["palette"])
    ui = UI_LABELS[norm["lang"]]
    snames = ui["scene_names"]

    aspects_out: dict[str, Any] = {}
    subtitles_out: dict[str, Any] = {}
    rendered_texts: list[str] = []

    cues = [
        {
            "start": win["start"],
            "end": win["end"],
            "tag": f"0{idx + 1}",
            "text": norm["captions"][idx],
        }
        for idx, win in enumerate(windows)
    ]

    for asp in norm["aspects"]:
        acfg = themes_cfg["aspects"][asp]
        w, h = int(acfg["width"]), int(acfg["height"])
        sz = dict(acfg["safeZone"])

        s_builders = [
            _scene_hero(norm, asp, sz, windows[0]["dur"]),
            _scene_problem_shift(norm, asp, sz, windows[1]["dur"]),
            _scene_ui_feature(norm, 0, asp, sz, windows[2]["dur"]),
            _scene_ui_feature(norm, 1, asp, sz, windows[3]["dur"]),
            _scene_metrics(norm, asp, sz, windows[4]["dur"]),
            _scene_cta_outro(norm, asp, sz, windows[5]["dur"]),
        ]
        cover_html = s_builders[0].pop("coverHtml")

        scenes_spec: list[dict[str, Any]] = []
        for idx, (win, built) in enumerate(zip(windows, s_builders)):
            sid = win["id"]
            scenes_spec.append({
                "id": sid,
                "label": snames.get(sid, sid),
                "start": win["start"],
                "end": win["end"],
                "transitionIn": {"type": "fade", "duration": 0.35, "easing": "glass_glide"},
                "transitionOut": {"type": "fade", "duration": 0.30, "easing": "glass_fade"},
                "bgHtml": built["bgHtml"],
                "layers": built["layers"],
            })
            if asp == norm["aspects"][0]:
                for lyr in built["layers"]:
                    rendered_texts.append(html_lib.unescape(TAG_RE.sub(" ", lyr["html"])))

        aspects_out[asp] = {
            "width": w,
            "height": h,
            "safeZone": sz,
            "coverHtml": cover_html,
            "timeline": {
                "width": w,
                "height": h,
                "fps": norm["fps"],
                "duration": norm["duration"],
                "background": norm["palette"]["bgBase"],
                "safeZone": sz,
                "scenes": scenes_spec,
            },
        }
        subtitles_out[asp] = {
            "srt": subtitles_core.build_srt(cues, norm["lang"], asp),
            "ass": subtitles_core.build_ass(cues, w, h, norm["palette"], norm["lang"], asp, f"{norm['product']} Launch Film"),
        }

    rendered_texts.extend(norm["captions"])
    storyboard_rows, storyboard_md = _build_storyboard(norm, windows)
    audit_report = audit_core.build_audit_report(
        payload,
        rendered_texts,
        lang=norm["lang"],
        redacted_text_count=norm["redactedTextCount"],
        strict_privacy=norm["strictPrivacy"],
        has_bgm=norm["hasBgm"],
        ai_generated_screens=norm["aiGeneratedScreens"],
    )

    return {
        "stepName": STEP_NAME,
        "stepVersion": STEP_VERSION,
        "meta": {
            "product": norm["product"],
            "version": norm["version"],
            "releaseDate": norm["releaseDate"],
            "headline": norm["headline"],
            "lang": norm["lang"],
            "theme": norm["theme"],
            "themeName": norm["palette"]["name"],
            "accent": norm["palette"]["accent"],
            "fps": norm["fps"],
            "duration": norm["duration"],
            "isPreviewCut": norm["isPreviewCut"],
            "aspects": norm["aspects"],
            "sceneCount": 6,
            "hasLogo": norm["hasLogo"],
            "screenCount": norm["screenCount"],
        },
        "sharedCss": shared_css,
        "aspects": aspects_out,
        "subtitles": subtitles_out,
        "storyboard": storyboard_rows,
        "storyboardMarkdown": storyboard_md,
        "auditReport": audit_report,
    }


def build_golden_cases(themes_cfg: dict[str, Any]) -> dict[str, Any]:
    """Deterministic representative & boundary sample cases for regression checks."""
    case_en = {
        "product": "LumenFlow",
        "version": "v3.0",
        "releaseDate": "July 2027",
        "headline": "Clarity for Every Release",
        "tagline": "One frosted workspace to plan sprints, ship docs, and verify launch metrics.",
        "problemTitle": "Scattered Launch Tools",
        "problemPoints": [
            "Specs live in five disconnected docs and chat threads",
            "Release metrics require manual spreadsheet reconciliation",
            "Stakeholders wait hours for visual status updates",
        ],
        "shiftTitle": "Unified Glass Workspace",
        "shiftPoints": [
            "Live release board synced directly with shipping milestones",
            "Verified metrics pulled from one audited source sheet",
            "Instant cross-team release briefs ready in seconds",
        ],
        "features": [
            {
                "badge": "WORKSPACE 01",
                "title": "Layered Release Canvas",
                "detail": "Inspect timelines, owners, and ship readiness in a single translucent view.",
                "windowTitle": "LumenFlow 3.0 — Release Canvas",
                "callouts": [
                    "Live milestone glass cards",
                    "Zero-clutter owner handoff pills",
                    "Keyboard-first timeline scrub",
                ],
            },
            {
                "badge": "ANALYTICS 02",
                "title": "Audited Launch Pulse",
                "detail": "Track adoption, latency, and checklist completion without manual exports.",
                "windowTitle": "LumenFlow 3.0 — Launch Pulse",
                "callouts": [
                    "Real-time readiness breakdown",
                    "Per-region deploy verification",
                    "One-click stakeholder digest",
                ],
            },
        ],
        "metrics": [
            {"value": "3.4x", "label": "Faster Release Prep", "note": "Internal beta cohort (n=42)"},
            {"value": "99.94%", "label": "Sync Reliability", "note": "30-day workspace telemetry"},
            {"value": "14 min", "label": "Avg Onboarding", "note": "From invite to first board"},
        ],
        "ctaTitle": "Ship Your Next Launch in Clarity",
        "ctaLabel": "Start Free Trial",
        "availability": "Available today on web, macOS, and Windows.",
        "url": "lumenflow.example.com",
        "lang": "en",
        "theme": "arctic-glass",
        "aspects": ["16x9", "9x16", "1x1"],
        "fps": 30,
        "duration": 36.0,
        "hasLogo": True,
        "screenCount": 2,
    }

    case_zh = {
        "product": "星澜协作台",
        "version": "v2.5",
        "releaseDate": "2027年7月",
        "headline": "让每次版本发布清晰可见",
        "tagline": "将需求排期、界面评审与实测指标装进同一块极光磨砂画布。",
        "problemTitle": "多工具割裂协作",
        "problemPoints": [
            "版本说明分散在文档、表格与群聊记录中",
            "上线前指标需要人工逐项核对，耗时易错",
        ],
        "shiftTitle": "极光磨砂一体化发布",
        "shiftPoints": [
            "时间线、负责人与里程碑在一屏实时联动",
            "所有指标与简报原表逐条对齐，零人工搬运",
        ],
        "features": [
            {
                "badge": "核心功能 01",
                "title": "分层发布画布",
                "detail": "多端界面与版本进度并排呈现，重点信息一目了然。",
                "windowTitle": "星澜协作台 — 发布画布",
                "callouts": ["半透明卡片层级清晰", "负责人状态实时同步"],
            },
            {
                "badge": "核心功能 02",
                "title": "实测指标看板",
                "detail": "自动汇总构建耗时与验收通过率，一键生成汇报摘要。",
                "windowTitle": "星澜协作台 — 指标看板",
                "callouts": ["构建耗时趋势对比", "多渠道发布清单核对"],
            },
        ],
        "metrics": [
            {"value": "62%", "label": "准备耗时下降", "note": "内测团队实测均值"},
            {"value": "18秒", "label": "摘要生成速度", "note": "单次版本发布报告"},
        ],
        "ctaTitle": "即刻升级您的发布流程",
        "ctaLabel": "预约团队试用",
        "availability": "现已支持网页端与桌面客户端。",
        "url": "xinglan.example.com",
        "lang": "zh",
        "theme": "aurora-obsidian",
        "accent": "#22D3EE",
        "aspects": ["16x9", "9x16", "1x1"],
        "fps": 30,
        "duration": 42.0,
        "hasLogo": False,
        "screenCount": 2,
        "aiGeneratedScreens": True,
    }

    case_sunset_ja = {
        "product": "PrismNote",
        "version": "v1.8",
        "headline": "思考を透き通るボードへ",
        "tagline": "仕様メモとデザイン確認を一つのすりガラス画面に統合。",
        "problemTitle": "資料の分散",
        "problemPoints": ["仕様と画面の更新が同期しない", "レビュー履歴が追いにくい"],
        "shiftTitle": "透明な一元管理",
        "shiftPoints": ["最新UIと注釈を同一ボードで共有", "確認項目をワンクリックで記録"],
        "features": [
            {
                "badge": "機能 01",
                "title": "ライブ画面ピン留め",
                "detail": "最新スクリーンショットに注釈カードを重ねて共有。",
                "callouts": ["差分ハイライト", "チーム即時コメント"],
            },
            {
                "badge": "機能 02",
                "title": "リリース準備チェック",
                "detail": "公開前の確認項目と数値を自動集計。",
                "callouts": ["未完了項目を強調", "4言語キャプション対応"],
            },
        ],
        "metrics": [
            {"value": "45%", "label": "レビュー時間短縮", "note": "社内パイロット計測"},
            {"value": "120ms", "label": "ボード描画速度", "note": "ローカル基準値"},
        ],
        "ctaTitle": "次のリリースを軽やかに",
        "ctaLabel": "無料で始める",
        "url": "prismnote.example.com",
        "lang": "ja",
        "theme": "sunset-prism",
        "aspects": ["16x9", "1x1"],
        "fps": 24,
        "duration": 30.0,
        "hasLogo": False,
        "screenCount": 1,
    }

    cases = []
    for name, inp in (
        ("arctic-glass-en-all-ratios", case_en),
        ("aurora-obsidian-zh-custom-accent", case_zh),
        ("sunset-prism-ja-single-screen", case_sunset_ja),
    ):
        cases.append({
            "name": name,
            "input": inp,
            "output": assemble(inp, themes_cfg),
        })
    return {
        "stepName": STEP_NAME,
        "stepVersion": STEP_VERSION,
        "mode": "M4-HTML-SVG",
        "cases": cases,
    }
