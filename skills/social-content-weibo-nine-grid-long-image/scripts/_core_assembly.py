"""Pure-function M4-HTML-SVG assembly core for Weibo Nine-Grid & Long Image (SOC-109).

Pure-function contract:
- Pure Python stdlib only (no file I/O, no os/pathlib, no network, no PIL, no Chrome).
- Strictly JSON dict in -> JSON dict out; deterministic across repeated calls.
- Zero <script>, zero on*= handlers, zero javascript: URIs, zero external http(s):// URLs
  (only exact SVG xmlns allowed).
- Local photos, avatars, and logos are emitted ONLY as safe `data-asset-id` placeholder
  slots (never `src=...` or `data:image/...`), bound locally by `sk_assets.py`.
"""

from __future__ import annotations

import html as html_lib
import math
import re
from typing import Any

STEP_NAME = "weibo-nine-grid-long-image"
STEP_VERSION = 1
SUPPORTED_LANGS = ("zh", "en")
THEME_NAMES = ("weibo-editorial", "tech-brief", "warm-lifestyle")
RENDER_MODES = ("both", "nine-grid", "long-image")
GRID_LAYOUTS = ("center-hero", "sequential")
DISCLOSURE_VALUES = ("none", "sponsored", "gifted", "affiliate", "commercial")

HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
ASSET_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}$")
NUMBER_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9_])\d+(?:[.,]\d+)?%?")
WHITESPACE_RE = re.compile(r"\s+")
SVG_NS = "http" + "://www.w3.org/2000/svg"

# Embedded pure theme definitions (mirrors assets/styles/weibo-themes.json for zero-I/O pure execution)
THEMES: dict[str, dict[str, Any]] = {
    "weibo-editorial": {
        "label_zh": "报刊杂志风",
        "label_en": "Weibo Editorial",
        "canvas_bg": "#F7F4ED",
        "card_bg": "#FFFFFF",
        "subtle_bg": "#EFEAE0",
        "rule": "#D8D0C3",
        "rule_strong": "#191816",
        "ink": "#181715",
        "ink_secondary": "#433E38",
        "ink_muted": "#665F56",
        "accent": "#C8332B",
        "accent_soft": "#FCECEB",
        "accent_ink": "#FFFFFF",
        "secondary": "#1D1B19",
        "secondary_soft": "#ECE7DD",
        "secondary_ink": "#181715",
        "hero_bg": "#1B1917",
        "hero_ink": "#FAF7F0",
        "hero_muted": "#D4CCC0",
        "hero_accent": "#E64A40",
        "tile_radius": 6,
        "photo_radius": 4,
        "title_font": '"zh-serif", "latin-sans", serif',
        "body_font": '"zh-sans", "latin-sans", sans-serif',
        "mono_font": '"mono", monospace',
        "pattern": "editorial-rules",
    },
    "tech-brief": {
        "label_zh": "清爽科技简报",
        "label_en": "Tech Brief",
        "canvas_bg": "#EEF2F7",
        "card_bg": "#FFFFFF",
        "subtle_bg": "#E3EAF2",
        "rule": "#CBD5E1",
        "rule_strong": "#1E3A5F",
        "ink": "#0F172A",
        "ink_secondary": "#334155",
        "ink_muted": "#526075",
        "accent": "#1B4965",
        "accent_soft": "#E5F0F8",
        "accent_ink": "#FFFFFF",
        "secondary": "#1D4ED8",
        "secondary_soft": "#E8F0FE",
        "secondary_ink": "#1E3A8A",
        "hero_bg": "#10243B",
        "hero_ink": "#F8FAFC",
        "hero_muted": "#CBD5E1",
        "hero_accent": "#38BDF8",
        "tile_radius": 10,
        "photo_radius": 8,
        "title_font": '"zh-sans", "latin-sans", sans-serif',
        "body_font": '"zh-sans", "latin-sans", sans-serif',
        "mono_font": '"mono", monospace',
        "pattern": "tech-grid",
    },
    "warm-lifestyle": {
        "label_zh": "暖调生活手账",
        "label_en": "Warm Lifestyle",
        "canvas_bg": "#F7F1E7",
        "card_bg": "#FFFDF9",
        "subtle_bg": "#EFE5D6",
        "rule": "#E1D4C2",
        "rule_strong": "#6D4C38",
        "ink": "#29211B",
        "ink_secondary": "#52453B",
        "ink_muted": "#726358",
        "accent": "#B45324",
        "accent_soft": "#FBECE3",
        "accent_ink": "#FFFFFF",
        "secondary": "#466345",
        "secondary_soft": "#E8EFE7",
        "secondary_ink": "#2F472F",
        "hero_bg": "#3A2D24",
        "hero_ink": "#FFF9F1",
        "hero_muted": "#E3D4C3",
        "hero_accent": "#E88B57",
        "tile_radius": 22,
        "photo_radius": 18,
        "title_font": '"zh-serif", "latin-sans", serif',
        "body_font": '"zh-sans", "latin-sans", sans-serif',
        "mono_font": '"mono", monospace',
        "pattern": "warm-dots",
    },
}

# Compliance rules: (category, pattern, suggestion_zh, suggestion_en)
COMPLIANCE_RULES: tuple[tuple[str, str, str, str], ...] = (
    ("ad-superlative", r"全网第一|销量第一|第一品牌|行业第一", "改为具体实测范围或客观数据，避免绝对化排名", "Replace absolute ranking with a specific tested scope or factual figure"),
    ("ad-superlative", r"全网最低|全网唯一|史无前例|独家首发", "改为具体价格记录或时间点说明", "Replace universal exclusivity with a dated factual note"),
    ("ad-superlative", r"最好|最佳|最便宜|最高级|顶级|极致|国家级|世界级", "改为「顺手」「常用」「高性价比」等具体体验描述", "Replace superlatives with concrete experience details"),
    ("ad-superlative", r"100%有效|绝对有效|永久有效|万能", "改为具体适用场景与个人实测前提", "State specific conditions and personal test context instead"),
    ("medical-claim", r"包治|根治|药到病除|无任何副作用|三天见效|永久祛斑|祖传秘方", "删除医疗功效承诺，改为普通体验或成分说明", "Remove medical efficacy claims; keep neutral factual notes"),
    ("weibo-engagement-bait", r"不转不是中国人|转发不过百|强制转发", "删除胁迫或诱导转发话术，改为自然话题互动提问", "Remove coercive repost bait; use a genuine discussion question"),
    ("weibo-illegal-lottery", r"关注转发抽奖必中|转发抽奖必中|转发送现金|关注转发立返现金|转发免单必得|关注转发抽奖", "如开展合规活动须经官方抽奖工具并写明规则；日常内容请改用正常互动提问", "Remove unverified lottery/cash-repost promises; use standard organic discussion prompts"),
    ("weibo-spam-attack", r"互粉互赞|刷量涨粉|吊打同行|秒杀全网|智商税垃圾", "删除互刷与拉踩用语，改为客观对比优缺点", "Remove spam/disparagement phrasing; compare pros and cons factually"),
)

DISCLOSURE_LABELS: dict[str, dict[str, str]] = {
    "none": {"zh": "", "en": ""},
    "sponsored": {"zh": "商业合作内容 · 按真实体验整理", "en": "Sponsored collaboration · Based on actual review"},
    "gifted": {"zh": "含品牌寄送样品 · 观点独立整理", "en": "Includes PR gifted items · Independent notes"},
    "affiliate": {"zh": "含推广返佣信息 · 请按需理性选择", "en": "Contains affiliate links · Choose as needed"},
    "commercial": {"zh": "商业推广内容 · 仅供参考", "en": "Commercial promotion · For reference only"},
}


class WeiboValidationError(ValueError):
    """Structured validation or compliance error raised before rendering."""

    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.details = details or {}


def _esc(value: Any) -> str:
    return html_lib.escape(str(value or ""), quote=True)


def _clean_text(value: Any) -> str:
    return WHITESPACE_RE.sub(" ", str(value or "")).strip()


def _hex_to_rgb(color: str) -> tuple[int, int, int]:
    return int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)


def _rel_lum(color: str) -> float:
    r, g, b = _hex_to_rgb(color)
    chans = []
    for c in (r, g, b):
        s = c / 255.0
        chans.append(s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4)
    return 0.2126 * chans[0] + 0.7152 * chans[1] + 0.0722 * chans[2]


def _contrast_ratio(fg: str, bg: str) -> float:
    l1, l2 = _rel_lum(fg), _rel_lum(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return round((hi + 0.05) / (lo + 0.05), 2)


def _tint_hex(hex_color: str, ratio: float = 0.88) -> str:
    r, g, b = _hex_to_rgb(hex_color)
    nr = round(r + (255 - r) * ratio)
    ng = round(g + (255 - g) * ratio)
    nb = round(b + (255 - b) * ratio)
    return f"#{nr:02X}{ng:02X}{nb:02X}"


def _pick_on_accent(accent: str) -> str:
    white_c = _contrast_ratio("#FFFFFF", accent)
    dark_c = _contrast_ratio("#111827", accent)
    return "#FFFFFF" if white_c >= dark_c else "#111827"


def _normalize_hashtag(raw: str) -> str:
    cleaned = _clean_text(raw).strip("#＃ ").replace("#", "").replace("＃", "")
    return cleaned


def _format_weibo_tag(tag: str) -> str:
    return f"#{tag}#"


def _format_x_tag(tag: str) -> str:
    return "#" + re.sub(r"\s+", "", tag)


def _extract_numbers(text: str) -> list[str]:
    return NUMBER_TOKEN_RE.findall(text or "")


def _scan_compliance(fields: list[tuple[str, str]], lang: str) -> list[dict[str, str]]:
    hits: list[dict[str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    for field_name, text in fields:
        if not text:
            continue
        for category, pattern, sug_zh, sug_en in COMPLIANCE_RULES:
            for match in re.finditer(pattern, text):
                term = match.group(0)
                key = (field_name, category, term)
                if key in seen:
                    continue
                seen.add(key)
                hits.append({
                    "field": field_name,
                    "category": category,
                    "term": term,
                    "suggestion": sug_zh if lang == "zh" else sug_en,
                })
    return hits


def _validate_asset_id(val: Any, label: str) -> str | None:
    if val is None or str(val).strip() == "":
        return None
    s = str(val).strip()
    if not ASSET_ID_RE.fullmatch(s):
        raise WeiboValidationError("INVALID_ASSET_ID", f"Invalid asset slot ID for {label}: {s!r}")
    return s


def _resolve_theme(theme_name: str, brand_profile: dict[str, Any] | None) -> tuple[str, dict[str, Any]]:
    chosen = theme_name
    if brand_profile and not theme_name:
        bp_theme = str(brand_profile.get("default_theme") or "").strip().lower()
        if bp_theme in THEMES:
            chosen = bp_theme
    if chosen not in THEMES:
        raise WeiboValidationError(
            "INVALID_THEME",
            f"Unsupported theme {chosen!r}. Choose one of: {', '.join(THEME_NAMES)}.",
        )
    palette = dict(THEMES[chosen])
    if brand_profile:
        accent = str(brand_profile.get("accent_color") or "").strip()
        if accent:
            if not HEX_COLOR_RE.fullmatch(accent):
                raise WeiboValidationError(
                    "INVALID_BRAND_COLOR",
                    f"Brand profile accent_color must be #RRGGBB, got {accent!r}.",
                )
            palette["accent"] = accent.upper()
            palette["accent_soft"] = _tint_hex(accent, 0.88)
            palette["accent_ink"] = _pick_on_accent(accent)
            palette["hero_accent"] = accent.upper() if _contrast_ratio(accent, palette["hero_bg"]) >= 3.0 else _tint_hex(accent, 0.35)
        secondary = str(brand_profile.get("secondary_color") or "").strip()
        if secondary:
            if not HEX_COLOR_RE.fullmatch(secondary):
                raise WeiboValidationError(
                    "INVALID_BRAND_COLOR",
                    f"Brand profile secondary_color must be #RRGGBB, got {secondary!r}.",
                )
            palette["secondary"] = secondary.upper()
            palette["secondary_soft"] = _tint_hex(secondary, 0.88)
            palette["secondary_ink"] = secondary.upper() if _contrast_ratio(secondary, palette["secondary_soft"]) >= 4.5 else palette["ink"]
    return chosen, palette


def _normalize_tiles(
    raw_tiles: Any,
    grid_layout: str,
    title: str,
    subtitle: str,
    kicker: str,
    hashtags: list[str],
    hero_asset_id: str | None,
    lang: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Validate strict 9-tile Weibo grid rules and return (grid_9_tiles, content_items)."""
    if not isinstance(raw_tiles, list) or not raw_tiles:
        raise WeiboValidationError(
            "GRID_COUNT_INVALID",
            "Weibo nine-grid requires a non-empty `tiles` list (8 items + center hero, or 9 explicit tiles).",
        )

    cleaned: list[dict[str, Any]] = []
    for idx, raw in enumerate(raw_tiles, start=1):
        if not isinstance(raw, dict):
            raise WeiboValidationError("INVALID_TILE", f"Tile #{idx} must be a JSON object.")
        t_title = _clean_text(raw.get("title"))
        t_summary = _clean_text(raw.get("summary") or raw.get("body"))
        if not t_title:
            raise WeiboValidationError("MISSING_TILE_TITLE", f"Tile #{idx} is missing required `title`.")
        if not t_summary:
            raise WeiboValidationError("MISSING_TILE_SUMMARY", f"Tile #{idx} (`{t_title}`) is missing required `summary`.")
        kind = str(raw.get("kind") or "item").strip().lower()
        if kind not in ("item", "hero", "summary"):
            kind = "item"
        cleaned.append({
            "code": _clean_text(raw.get("code")) or f"{idx:02d}",
            "kind": kind,
            "tag": _clean_text(raw.get("tag") or raw.get("category")),
            "title": t_title,
            "summary": t_summary,
            "detail": _clean_text(raw.get("detail") or raw.get("long_detail")),
            "metric": _clean_text(raw.get("metric")),
            "sub_metric": _clean_text(raw.get("sub_metric")),
            "tip": _clean_text(raw.get("tip")),
            "asset_id": _validate_asset_id(raw.get("asset_id"), f"tile {idx}"),
            "alt": _clean_text(raw.get("alt")),
        })

    if grid_layout == "center-hero":
        if len(cleaned) == 8:
            hero_tile = {
                "code": "C",
                "kind": "hero",
                "tag": kicker or ("九宫格主图" if lang == "zh" else "NINE-GRID"),
                "title": title,
                "summary": subtitle,
                "detail": "",
                "metric": f"{len(cleaned)} 个精选" if lang == "zh" else f"{len(cleaned)} PICKS",
                "sub_metric": _format_weibo_tag(hashtags[0]) if hashtags else "",
                "tip": "",
                "asset_id": hero_asset_id,
                "alt": f"{title} — {subtitle}" if subtitle else title,
            }
            # Place items 0..3 into grid slots 1..4, hero into slot 5 (index 4), items 4..7 into slots 6..9
            grid_9 = cleaned[:4] + [hero_tile] + cleaned[4:]
            content_items = cleaned
        elif len(cleaned) == 9:
            grid_9 = [dict(t) for t in cleaned]
            grid_9[4]["kind"] = "hero"
            content_items = [t for i, t in enumerate(grid_9) if i != 4]
        else:
            raise WeiboValidationError(
                "GRID_COUNT_INVALID",
                f"Center-hero nine-grid requires exactly 8 surrounding items (auto center C-slot) or 9 explicit tiles; got {len(cleaned)}.",
                {"expected": [8, 9], "actual": len(cleaned), "grid_layout": grid_layout},
            )
    else:
        if len(cleaned) != 9:
            raise WeiboValidationError(
                "GRID_COUNT_INVALID",
                f"Sequential Weibo nine-grid requires exactly 9 tiles (01–09); got {len(cleaned)}.",
                {"expected": [9], "actual": len(cleaned), "grid_layout": grid_layout},
            )
        grid_9 = [dict(t) for t in cleaned]
        content_items = [t for t in grid_9 if t["kind"] != "hero"]
        if len(content_items) < 6:
            content_items = grid_9

    # Stamp grid slot 1..9 and row/col coordinates
    for slot_idx, tile in enumerate(grid_9):
        tile["slot"] = slot_idx + 1
        tile["row"] = slot_idx // 3
        tile["col"] = slot_idx % 3
        tile["filename"] = f"nine-grid/{slot_idx + 1:02d}.png"

    return grid_9, content_items


def _svg_monogram(name: str, accent: str, accent_ink: str) -> str:
    ch = _clean_text(name)[:1].upper() or "W"
    return (
        f'<svg xmlns="{SVG_NS}" viewBox="0 0 64 64" class="wb-avatar-svg" aria-hidden="true">'
        f'<rect width="64" height="64" rx="32" fill="{accent}" />'
        f'<text x="32" y="42" text-anchor="middle" font-size="28" font-weight="700" fill="{accent_ink}">{_esc(ch)}</text>'
        "</svg>"
    )


def _svg_tile_ornament(theme_name: str, slot: int, accent: str, rule: str) -> str:
    if theme_name == "tech-brief":
        bars = []
        for idx in range(5):
            h = 18 + ((slot * 13 + idx * 17) % 34)
            x = 12 + idx * 20
            y = 58 - h
            fill = accent if idx == (slot % 5) else rule
            bars.append(f'<rect x="{x}" y="{y}" width="12" height="{h}" rx="2" fill="{fill}" />')
        return (
            f'<svg xmlns="{SVG_NS}" viewBox="0 0 120 68" class="wb-ornament" aria-hidden="true">'
            f'<line x1="8" y1="60" x2="112" y2="60" stroke="{rule}" stroke-width="2" />'
            + "".join(bars)
            + "</svg>"
        )
    if theme_name == "warm-lifestyle":
        return (
            f'<svg xmlns="{SVG_NS}" viewBox="0 0 120 68" class="wb-ornament" aria-hidden="true">'
            f'<circle cx="28" cy="34" r="18" fill="{accent}" opacity="0.16" />'
            f'<circle cx="52" cy="34" r="14" fill="none" stroke="{accent}" stroke-width="2.5" />'
            f'<path d="M74 44 C84 22, 102 22, 110 42" fill="none" stroke="{rule}" stroke-width="3" stroke-linecap="round" />'
            f'<circle cx="92" cy="24" r="4" fill="{accent}" />'
            "</svg>"
        )
    # weibo-editorial
    return (
        f'<svg xmlns="{SVG_NS}" viewBox="0 0 120 68" class="wb-ornament" aria-hidden="true">'
        f'<line x1="0" y1="18" x2="120" y2="18" stroke="{rule}" stroke-width="2" />'
        f'<line x1="0" y1="26" x2="72" y2="26" stroke="{accent}" stroke-width="4" />'
        f'<rect x="92" y="34" width="22" height="22" fill="none" stroke="{accent}" stroke-width="2.5" />'
        f'<circle cx="103" cy="45" r="4" fill="{accent}" />'
        "</svg>"
    )


def _svg_feed_icons(lang: str = "zh") -> str:
    l_rep, l_com, l_lik = ("转发", "评论", "赞") if lang == "zh" else ("Repost", "Comment", "Like")
    return (
        '<div class="feed-actions">'
        f'<span class="feed-act"><svg xmlns="{SVG_NS}" viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17 2l4 4-4 4"/><path d="M3 11V9a4 4 0 0 1 4-4h14"/><path d="M7 22l-4-4 4-4"/><path d="M21 13v2a4 4 0 0 1-4 4H3"/></svg> {l_rep}</span>'
        f'<span class="feed-act"><svg xmlns="{SVG_NS}" viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg> {l_com}</span>'
        f'<span class="feed-act"><svg xmlns="{SVG_NS}" viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3z"/><path d="M7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3"/></svg> {l_lik}</span>'
        "</div>"
    )


def _build_shared_css(theme_name: str, pal: dict[str, Any]) -> str:
    pattern_css = ""
    if pal["pattern"] == "tech-grid":
        pattern_css = (
            "background-image: linear-gradient(to right, rgba(30,58,95,0.06) 1px, transparent 1px),"
            "linear-gradient(to bottom, rgba(30,58,95,0.06) 1px, transparent 1px);"
            "background-size: 36px 36px;"
        )
    elif pal["pattern"] == "warm-dots":
        pattern_css = (
            "background-image: radial-gradient(rgba(109,76,56,0.11) 1.5px, transparent 1.5px);"
            "background-size: 26px 26px;"
        )
    else:
        pattern_css = (
            "background-image: linear-gradient(to bottom, rgba(24,23,21,0.03) 1px, transparent 1px);"
            "background-size: 100% 32px;"
        )

    tr = pal["tile_radius"]
    pr = pal["photo_radius"]
    return f"""
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:{pal['canvas_bg']};color:{pal['ink']};font-family:{pal['body_font']};-webkit-font-smoothing:antialiased}}
.sk-text{{overflow-wrap:break-word;text-wrap:pretty;line-break:strict}}
.sk-title{{text-wrap:balance;line-break:strict}}
.wb-surface{{
  position:relative;overflow:hidden;
  background-color:{pal['canvas_bg']};{pattern_css}
  color:{pal['ink']};
}}
/* --- 1:1 Nine-Grid Tile (1080x1080) --- */
.wb-tile{{
  width:1080px;height:1080px;padding:44px;display:flex;flex-direction:column;
}}
.tile-frame{{
  flex:1;display:flex;flex-direction:column;position:relative;overflow:hidden;
  background:{pal['card_bg']};border:2px solid {pal['rule']};border-radius:{tr}px;
  padding:42px 44px 38px;
}}
.tile-frame.has-photo{{padding:32px 36px 32px;}}
.tile-frame.is-hero{{
  background:{pal['hero_bg']};color:{pal['hero_ink']};border:3px solid {pal['hero_accent']};
  padding:52px 54px 48px;justify-content:space-between;
}}
.tile-top{{
  display:flex;align-items:center;justify-content:space-between;gap:16px;
  padding-bottom:18px;border-bottom:2px solid {pal['rule']};margin-bottom:20px;
}}
.tile-frame.has-photo .tile-top{{padding-bottom:14px;margin-bottom:16px;}}
.tile-frame.is-hero .tile-top{{border-bottom:2px solid rgba(255,255,255,0.22);padding-bottom:22px;margin-bottom:24px;}}
.tile-code-wrap{{display:flex;align-items:center;gap:14px;}}
.tile-code{{
  font-family:{pal['mono_font']};font-size:36px;font-weight:700;line-height:1;
  background:{pal['accent']};color:{pal['accent_ink']};
  padding:12px 20px;border-radius:{max(4, tr // 2)}px;letter-spacing:0.04em;
}}
.tile-frame.is-hero .tile-code{{background:{pal['hero_accent']};color:#FFFFFF;font-size:30px;}}
.tile-slot-mark{{
  font-family:{pal['mono_font']};font-size:24px;font-weight:700;color:{pal['ink_muted']};letter-spacing:0.08em;
}}
.tile-frame.is-hero .tile-slot-mark{{color:{pal['hero_muted']};}}
.tile-tag{{
  font-size:27px;font-weight:700;color:{pal['secondary_ink']};background:{pal['secondary_soft']};
  padding:9px 20px;border-radius:999px;max-width:520px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;
}}
.tile-frame.is-hero .tile-tag{{background:rgba(255,255,255,0.16);color:{pal['hero_ink']};}}
.tile-photo-box{{
  width:100%;height:508px;border-radius:{pr}px;overflow:hidden;background:{pal['subtle_bg']};
  border:1.5px solid {pal['rule']};margin-bottom:20px;position:relative;flex-shrink:0;
}}
.tile-photo-box img{{width:100%;height:100%;object-fit:cover;display:block;}}
.hero-photo-strip{{
  width:100%;height:310px;border-radius:{pr}px;overflow:hidden;border:2px solid rgba(255,255,255,0.24);
  margin:14px 0 18px;flex-shrink:0;
}}
.hero-photo-strip img{{width:100%;height:100%;object-fit:cover;display:block;}}
.tile-body{{flex:1;display:flex;flex-direction:column;justify-content:space-between;min-height:0;}}
.tile-main-stack{{display:flex;flex-direction:column;gap:14px;}}
.tile-frame.is-hero:not(.hero-has-photo) .tile-main-stack{{margin:auto 0;gap:22px;}}
.tile-frame.no-photo .tile-main-stack{{margin:auto 0;gap:22px;}}
.hero-accent-bar{{width:108px;height:8px;border-radius:4px;background:{pal['hero_accent']};}}
.tile-title{{
  font-family:{pal['title_font']};font-size:52px;font-weight:700;line-height:1.32;
  color:{pal['ink']};padding:2px 0;
}}
.tile-frame.has-photo .tile-title{{font-size:50px;line-height:1.3;}}
.tile-frame.no-photo .tile-title{{font-size:66px;line-height:1.3;}}
.tile-frame.is-hero .tile-title{{
  font-family:{pal['title_font']};font-size:84px;font-weight:700;line-height:1.28;
  color:{pal['hero_ink']};padding:2px 0;
}}
.tile-frame.is-hero.hero-has-photo .tile-title{{font-size:56px;line-height:1.30;}}
.tile-summary{{
  font-size:32px;line-height:1.5;color:{pal['ink_secondary']};font-weight:400;
}}
.tile-frame.has-photo .tile-summary{{font-size:29px;line-height:1.45;}}
.tile-frame.no-photo .tile-summary{{font-size:38px;line-height:1.52;}}
.tile-frame.is-hero .tile-summary{{font-size:38px;line-height:1.48;color:{pal['hero_muted']};}}
.tile-frame.is-hero.hero-has-photo .tile-summary{{font-size:29px;line-height:1.42;}}
.tile-detail-note{{
  padding:22px 26px;background:{pal['subtle_bg']};
  border-left:6px solid {pal['accent']};border-radius:{max(6, pr)}px;
  font-size:31px;line-height:1.52;color:{pal['ink_secondary']};
}}
.tile-foot{{
  display:flex;align-items:center;justify-content:space-between;gap:16px;
  padding-top:18px;margin-top:16px;border-top:2px solid {pal['rule']};
}}
.tile-frame.is-hero .tile-foot{{border-top:2px solid rgba(255,255,255,0.24);padding-top:20px;margin-top:18px;}}
.tile-metrics{{display:flex;align-items:center;gap:12px;flex-wrap:wrap;}}
.metric-pill{{
  font-family:{pal['mono_font']};font-size:28px;font-weight:700;
  background:{pal['accent_soft']};color:{pal['accent']};
  padding:9px 18px;border-radius:{max(6, tr // 2)}px;
}}
.tile-frame.is-hero .metric-pill{{background:{pal['hero_accent']};color:#FFFFFF;}}
.sub-metric-pill{{
  font-family:{pal['mono_font']};font-size:26px;font-weight:700;
  color:{pal['ink_muted']};background:{pal['subtle_bg']};
  padding:9px 18px;border-radius:{max(6, tr // 2)}px;
}}
.tile-frame.is-hero .sub-metric-pill{{background:rgba(255,255,255,0.16);color:{pal['hero_ink']};}}
.tile-brand{{font-size:24px;font-weight:700;color:{pal['ink_muted']};white-space:nowrap;}}
.tile-frame.is-hero .tile-brand{{color:{pal['hero_muted']};}}
.wb-ornament{{width:136px;height:72px;display:block;margin:4px 0 8px;}}
/* Subtle 3x3 connector corner marks */
.corner-tick{{position:absolute;width:18px;height:18px;border-color:{pal['accent']};border-style:solid;opacity:0.75;}}
.ct-tl{{top:14px;left:14px;border-width:3px 0 0 3px;}}
.ct-tr{{top:14px;right:14px;border-width:3px 3px 0 0;}}
.ct-bl{{bottom:14px;left:14px;border-width:0 0 3px 3px;}}
.ct-br{{bottom:14px;right:14px;border-width:0 3px 3px 0;}}

/* --- Weibo Mobile Feed 3x3 Preview (1080x1440) --- */
.wb-feed{{
  width:1080px;height:1440px;background:#F2F3F5;padding:34px 36px;display:flex;flex-direction:column;gap:22px;
}}
.feed-banner{{
  display:flex;align-items:center;justify-content:space-between;
  background:{pal['hero_bg']};color:{pal['hero_ink']};padding:16px 26px;border-radius:14px;
  font-size:22px;font-weight:700;
}}
.feed-banner span.mono{{font-family:{pal['mono_font']};color:{pal['hero_accent']};}}
.feed-card{{
  flex:1;background:#FFFFFF;border-radius:20px;padding:30px 32px 24px;
  border:1.5px solid #E2E6EC;display:flex;flex-direction:column;justify-content:space-between;
}}
.feed-head{{display:flex;align-items:center;gap:18px;margin-bottom:18px;}}
.wb-avatar-img,.wb-avatar-svg{{width:68px;height:68px;border-radius:50%;object-fit:cover;flex-shrink:0;border:2px solid {pal['rule']};}}
.feed-user{{font-size:28px;font-weight:700;color:#18181B;}}
.feed-meta{{font-size:20px;color:#71717A;margin-top:4px;}}
.feed-copy{{font-size:25px;line-height:1.52;color:#1F2937;margin-bottom:20px;}}
.feed-tag{{color:{pal['accent']};font-weight:700;}}
.feed-grid{{
  display:grid;grid-template-columns:repeat(3,1fr);gap:10px;width:944px;margin:0 auto;
}}
.feed-cell{{
  width:308px;height:308px;border-radius:8px;overflow:hidden;border:1px solid #E5E7EB;background:#F8FAFC;
}}
.feed-cell img{{width:100%;height:100%;object-fit:cover;display:block;}}
.feed-actions{{
  display:flex;align-items:center;justify-content:space-around;padding-top:18px;margin-top:18px;
  border-top:1.5px solid #EEF0F3;color:#52525B;font-size:23px;font-weight:700;
}}
.feed-act{{display:inline-flex;align-items:center;gap:8px;}}

/* --- Weibo Long Image (1080px wide, auto height) --- */
.wb-long{{
  width:1080px;padding:52px 54px 56px;display:flex;flex-direction:column;gap:34px;
}}
.long-hero{{
  background:{pal['hero_bg']};color:{pal['hero_ink']};border-radius:{max(10, tr)}px;
  padding:48px 50px 44px;border-top:8px solid {pal['hero_accent']};
}}
.long-brand-row{{
  display:flex;align-items:center;justify-content:space-between;gap:18px;margin-bottom:26px;
}}
.long-brand-left{{display:flex;align-items:center;gap:16px;}}
.long-avatar{{width:56px;height:56px;border-radius:50%;object-fit:cover;border:2px solid rgba(255,255,255,0.3);}}
.long-logo{{height:44px;width:auto;max-width:160px;object-fit:contain;display:block;}}
.long-account{{font-size:26px;font-weight:700;color:{pal['hero_ink']};}}
.long-handle{{font-size:21px;color:{pal['hero_muted']};}}
.long-kicker{{
  font-family:{pal['mono_font']};font-size:21px;font-weight:700;letter-spacing:0.08em;
  color:{pal['hero_accent']};background:rgba(255,255,255,0.1);padding:8px 16px;border-radius:999px;
}}
.long-title{{
  font-family:{pal['title_font']};font-size:66px;font-weight:700;line-height:1.2;
  color:{pal['hero_ink']};margin-bottom:18px;
}}
.long-subtitle{{
  font-size:32px;line-height:1.48;color:{pal['hero_muted']};margin-bottom:24px;
}}
.long-tags{{display:flex;flex-wrap:wrap;gap:12px;margin-bottom:24px;}}
.long-tag-chip{{
  font-size:24px;font-weight:700;color:#FFFFFF;background:{pal['hero_accent']};
  padding:7px 18px;border-radius:999px;
}}
.long-hero-photo{{
  width:100%;height:420px;border-radius:{max(6, pr)}px;overflow:hidden;margin-bottom:24px;
  border:2px solid rgba(255,255,255,0.2);
}}
.long-hero-photo img{{width:100%;height:100%;object-fit:cover;display:block;}}
.long-lead{{
  font-size:30px;line-height:1.65;color:{pal['hero_ink']};
  padding-top:22px;border-top:1.5px solid rgba(255,255,255,0.2);
}}
.long-takeaways{{
  background:{pal['card_bg']};border:2px solid {pal['rule']};border-left:8px solid {pal['accent']};
  border-radius:{max(8, tr)}px;padding:34px 40px;
}}
.long-sec-kicker{{
  font-family:{pal['mono_font']};font-size:23px;font-weight:700;color:{pal['accent']};
  letter-spacing:0.06em;margin-bottom:18px;
}}
.takeaway-list{{list-style:none;display:flex;flex-direction:column;gap:16px;}}
.takeaway-item{{
  display:flex;align-items:flex-start;gap:16px;font-size:29px;line-height:1.58;color:{pal['ink']};
}}
.takeaway-num{{
  font-family:{pal['mono_font']};font-size:22px;font-weight:700;color:{pal['accent_ink']};
  background:{pal['accent']};width:38px;height:38px;border-radius:50%;
  display:inline-flex;align-items:center;justify-content:center;flex-shrink:0;margin-top:4px;
}}
.long-sections{{display:flex;flex-direction:column;gap:28px;}}
.long-sec-card{{
  background:{pal['card_bg']};border:2px solid {pal['rule']};border-radius:{max(8, tr)}px;
  padding:36px 40px;display:flex;flex-direction:column;gap:22px;
}}
.long-sec-head{{
  display:flex;align-items:center;justify-content:space-between;gap:14px;
  padding-bottom:16px;border-bottom:1.5px solid {pal['rule']};
}}
.long-sec-id-group{{display:flex;align-items:center;gap:14px;}}
.long-sec-num{{
  font-family:{pal['mono_font']};font-size:28px;font-weight:700;
  background:{pal['accent']};color:{pal['accent_ink']};
  padding:8px 16px;border-radius:{max(6, tr // 2)}px;
}}
.long-sec-tag{{
  font-size:24px;font-weight:700;background:{pal['secondary_soft']};color:{pal['secondary_ink']};
  padding:7px 16px;border-radius:999px;
}}
.long-sec-metric-row{{display:flex;align-items:center;gap:10px;}}
.long-sec-body{{display:flex;gap:30px;align-items:flex-start;}}
.long-sec-body.rev{{flex-direction:row-reverse;}}
.long-sec-photo{{
  width:320px;height:320px;border-radius:{max(6, pr)}px;overflow:hidden;flex-shrink:0;
  border:1.5px solid {pal['rule']};background:{pal['subtle_bg']};
}}
.long-sec-photo img{{width:100%;height:100%;object-fit:cover;display:block;}}
.long-sec-text{{flex:1;min-width:0;display:flex;flex-direction:column;gap:14px;}}
.long-sec-title{{
  font-family:{pal['title_font']};font-size:40px;font-weight:700;line-height:1.25;color:{pal['ink']};
}}
.long-sec-summary{{font-size:30px;line-height:1.6;color:{pal['ink']};font-weight:700;}}
.long-sec-detail{{font-size:28px;line-height:1.65;color:{pal['ink_secondary']};}}
.long-sec-tip{{
  padding:14px 20px;background:{pal['subtle_bg']};border-left:4px solid {pal['accent']};
  border-radius:6px;font-size:28px;line-height:1.55;color:{pal['ink_secondary']};
}}
.long-footer{{
  background:{pal['card_bg']};border:2px solid {pal['rule_strong']};border-radius:{max(8, tr)}px;
  padding:40px 44px;display:flex;flex-direction:column;gap:22px;
}}
.long-quote{{
  font-family:{pal['title_font']};font-size:36px;font-weight:700;line-height:1.45;
  color:{pal['ink']};padding-left:22px;border-left:6px solid {pal['accent']};
}}
.long-cta{{
  font-size:30px;line-height:1.6;color:{pal['ink_secondary']};
  background:{pal['accent_soft']};padding:22px 26px;border-radius:{max(6, tr // 2)}px;
}}
.long-foot-meta{{
  display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;
  padding-top:18px;border-top:1.5px solid {pal['rule']};font-size:24px;color:{pal['ink_muted']};
}}
.long-disclosure{{
  font-size:24px;font-weight:700;color:{pal['accent']};background:{pal['accent_soft']};
  padding:8px 16px;border-radius:8px;
}}

/* --- 16:9 Dual-Format Overview (1600x900) --- */
.wb-overview{{
  width:1600px;height:900px;padding:38px 44px;display:flex;flex-direction:column;gap:22px;
}}
.ov-head{{
  display:flex;align-items:center;justify-content:space-between;gap:20px;
  padding-bottom:16px;border-bottom:2px solid {pal['rule_strong']};
}}
.ov-title{{font-family:{pal['title_font']};font-size:38px;font-weight:700;color:{pal['ink']};}}
.ov-pills{{display:flex;gap:10px;align-items:center;}}
.ov-pill{{
  font-family:{pal['mono_font']};font-size:19px;font-weight:700;
  padding:7px 14px;border-radius:999px;background:{pal['accent']};color:{pal['accent_ink']};
}}
.ov-pill.alt{{background:{pal['secondary_soft']};color:{pal['secondary_ink']};}}
.ov-main{{flex:1;display:grid;grid-template-columns:760px 1fr;gap:34px;min-height:0;}}
.ov-left{{
  background:{pal['card_bg']};border:2px solid {pal['rule']};border-radius:14px;
  padding:20px;display:flex;flex-direction:column;gap:12px;
}}
.ov-sublabel{{
  font-family:{pal['mono_font']};font-size:19px;font-weight:700;color:{pal['ink_muted']};
  display:flex;justify-content:space-between;align-items:center;
}}
.ov-grid-3x3{{
  flex:1;display:grid;grid-template-columns:repeat(3,1fr);gap:8px;width:660px;height:660px;margin:0 auto;
}}
.ov-grid-3x3 img{{width:100%;height:100%;object-fit:cover;border-radius:6px;border:1px solid {pal['rule']};display:block;}}
.ov-right{{display:flex;flex-direction:column;gap:16px;min-height:0;}}
.ov-long-box{{
  flex:1;background:{pal['card_bg']};border:2px solid {pal['rule']};border-radius:14px;
  padding:16px 18px;display:flex;flex-direction:column;gap:10px;min-height:0;overflow:hidden;
}}
.ov-long-frame{{
  flex:1;border-radius:8px;overflow:hidden;border:1.5px solid {pal['rule']};background:{pal['subtle_bg']};
}}
.ov-long-frame img{{width:100%;height:100%;object-fit:cover;object-position:top center;display:block;}}
.ov-copy-strip{{
  background:{pal['hero_bg']};color:{pal['hero_ink']};border-radius:12px;padding:18px 22px;
  display:flex;flex-direction:column;gap:8px;
}}
.ov-copy-tags{{font-size:20px;font-weight:700;color:{pal['hero_accent']};}}
.ov-copy-text{{font-size:19px;line-height:1.45;color:{pal['hero_muted']};}}
""".strip()


def _render_tile_html(
    tile: dict[str, Any],
    theme_name: str,
    pal: dict[str, Any],
    account_name: str,
    lang: str,
) -> str:
    slot = tile["slot"]
    is_hero = tile["kind"] == "hero"
    has_photo = bool(tile.get("asset_id"))
    classes = ["tile-frame"]
    if is_hero:
        classes.append("is-hero")
        if has_photo:
            classes.append("hero-has-photo")
    else:
        classes.append("has-photo" if has_photo else "no-photo")

    ticks = ""
    if is_hero:
        ticks = (
            '<span class="corner-tick ct-tl"></span><span class="corner-tick ct-tr"></span>'
            '<span class="corner-tick ct-bl"></span><span class="corner-tick ct-br"></span>'
        )
    else:
        r, c = tile["row"], tile["col"]
        if r == 0 and c == 0:
            ticks = '<span class="corner-tick ct-tl"></span>'
        elif r == 0 and c == 2:
            ticks = '<span class="corner-tick ct-tr"></span>'
        elif r == 2 and c == 0:
            ticks = '<span class="corner-tick ct-bl"></span>'
        elif r == 2 and c == 2:
            ticks = '<span class="corner-tick ct-br"></span>'

    code_label = "CENTER" if is_hero and lang == "en" else ("核心主图" if is_hero else tile["code"])
    slot_mark = f"{slot:02d} / 09"
    tag_html = f'<span class="tile-tag" data-t="tile-{slot}-tag">{_esc(tile["tag"])}</span>' if tile["tag"] else ""

    media_html = ""
    if is_hero and has_photo:
        media_html = (
            '<div class="hero-photo-strip">'
            f'<img data-asset-id="{_esc(tile["asset_id"])}" alt="{_esc(tile["alt"] or tile["title"])}" />'
            "</div>"
        )
    elif (not is_hero) and has_photo:
        media_html = (
            '<div class="tile-photo-box">'
            f'<img data-asset-id="{_esc(tile["asset_id"])}" alt="{_esc(tile["alt"] or tile["title"])}" />'
            "</div>"
        )
    elif not is_hero:
        media_html = _svg_tile_ornament(theme_name, slot, pal["accent"], pal["rule"])

    detail_html = ""
    if (not is_hero) and (not has_photo) and tile.get("detail"):
        detail_html = f'<div class="tile-detail-note sk-text" data-t="tile-{slot}-detail">{_esc(tile["detail"])}</div>'

    metrics_parts = []
    if tile.get("metric"):
        metrics_parts.append(f'<span class="metric-pill" data-t="tile-{slot}-metric">{_esc(tile["metric"])}</span>')
    if tile.get("sub_metric"):
        metrics_parts.append(f'<span class="sub-metric-pill" data-t="tile-{slot}-submetric">{_esc(tile["sub_metric"])}</span>')

    max_lines = "3" if is_hero else ("2" if has_photo else "3")
    min_title_px = "44" if is_hero else ("34" if has_photo else "44")
    hero_bar = '<div class="hero-accent-bar"></div>' if (is_hero and not has_photo) else ""

    return (
        f'<div class="{" ".join(classes)}">'
        f"{ticks}"
        '<div class="tile-top">'
        '<div class="tile-code-wrap">'
        f'<span class="tile-code" data-t="tile-{slot}-code">{_esc(code_label)}</span>'
        f'<span class="tile-slot-mark" data-t="tile-{slot}-slot">{slot_mark}</span>'
        "</div>"
        f"{tag_html}"
        "</div>"
        f"{media_html if not is_hero else ''}"
        '<div class="tile-body">'
        '<div class="tile-main-stack">'
        f"{hero_bar}"
        f'<h2 class="tile-title sk-title" data-t="tile-{slot}-title" data-fit data-min="{min_title_px}" data-lines="{max_lines}">{_esc(tile["title"])}</h2>'
        f"{media_html if is_hero else ''}"
        f'<p class="tile-summary sk-text" data-t="tile-{slot}-summary" data-fit data-min="24" data-lines="3">{_esc(tile["summary"])}</p>'
        f"{detail_html}"
        "</div>"
        '<div class="tile-foot">'
        f'<div class="tile-metrics">{"".join(metrics_parts)}</div>'
        f'<span class="tile-brand" data-t="tile-{slot}-brand">{_esc(account_name)}</span>'
        "</div>"
        "</div>"
        "</div>"
    )


def _render_feed_preview_html(
    account_name: str,
    account_handle: str,
    short_copy: str,
    hashtags: list[str],
    pal: dict[str, Any],
    avatar_asset_id: str | None,
    grid_layout: str,
    lang: str,
) -> str:
    avatar_html = (
        f'<img class="wb-avatar-img" data-asset-id="{_esc(avatar_asset_id)}" alt="{_esc(account_name)}" />'
        if avatar_asset_id
        else _svg_monogram(account_name, pal["accent"], pal["accent_ink"])
    )
    tags_html = " ".join(f'<span class="feed-tag">{_esc(_format_weibo_tag(t))}</span>' for t in hashtags[:3])
    banner_left = "微博九宫格 · 信息流 3×3 视觉预检" if lang == "zh" else "Weibo 3×3 Mobile Feed Preview"
    banner_right = (
        ("CENTER-HERO · C位主图" if lang == "zh" else "CENTER-HERO")
        if grid_layout == "center-hero"
        else ("01–09 顺序布局" if lang == "zh" else "01–09 SEQUENTIAL")
    )
    cells = "".join(
        f'<div class="feed-cell"><img data-asset-id="tile_{i:02d}" alt="Tile {i:02d}" /></div>'
        for i in range(1, 10)
    )
    return (
        f'<div class="feed-banner"><span data-t="feed-banner">{_esc(banner_left)}</span><span class="mono">{_esc(banner_right)}</span></div>'
        '<div class="feed-card">'
        "<div>"
        '<div class="feed-head">'
        f"{avatar_html}"
        f'<div><div class="feed-user" data-t="feed-user">{_esc(account_name)}</div>'
        f'<div class="feed-meta" data-t="feed-meta">{_esc(account_handle or account_name)} · {"刚刚 · 微博图文预览" if lang == "zh" else "Just now · Weibo Preview"}</div></div>'
        "</div>"
        f'<div class="feed-copy sk-text" data-t="feed-copy">{tags_html} {_esc(short_copy)}</div>'
        "</div>"
        f'<div class="feed-grid">{cells}</div>'
        f"{_svg_feed_icons(lang)}"
        "</div>"
    )


def _render_long_image_html(
    title: str,
    subtitle: str,
    kicker: str,
    lead: str,
    hashtags: list[str],
    takeaways: list[str],
    content_items: list[dict[str, Any]],
    closing_quote: str,
    closing_cta: str,
    account_name: str,
    account_handle: str,
    disclosure_text: str,
    footer_note: str,
    hero_asset_id: str | None,
    avatar_asset_id: str | None,
    logo_asset_id: str | None,
    pal: dict[str, Any],
    lang: str,
) -> str:
    avatar_html = (
        f'<img class="long-avatar" data-asset-id="{_esc(avatar_asset_id)}" alt="{_esc(account_name)}" />'
        if avatar_asset_id
        else _svg_monogram(account_name, pal["hero_accent"], "#FFFFFF")
    )
    logo_html = (
        f'<img class="long-logo" data-asset-id="{_esc(logo_asset_id)}" alt="{_esc(account_name)} logo" />'
        if logo_asset_id
        else f'<span class="long-kicker" data-t="long-kicker">{_esc(kicker or "WEIBO LONG GUIDE")}</span>'
    )
    tags_html = "".join(f'<span class="long-tag-chip">{_esc(_format_weibo_tag(t))}</span>' for t in hashtags[:4])
    hero_photo_html = (
        f'<div class="long-hero-photo"><img data-asset-id="{_esc(hero_asset_id)}" alt="{_esc(title)}" /></div>'
        if hero_asset_id
        else ""
    )

    takeaways_html = ""
    if takeaways:
        items_li = "".join(
            f'<li class="takeaway-item"><span class="takeaway-num">{idx:02d}</span>'
            f'<span class="sk-text" data-t="takeaway-{idx}">{_esc(tk)}</span></li>'
            for idx, tk in enumerate(takeaways, start=1)
        )
        takeaway_heading = "核心导语 · 30 秒速览" if lang == "zh" else "KEY TAKEAWAYS · QUICK BRIEF"
        takeaways_html = (
            '<div class="long-takeaways">'
            f'<div class="long-sec-kicker" data-t="takeaway-kicker">{_esc(takeaway_heading)}</div>'
            f'<ul class="takeaway-list">{items_li}</ul>'
            "</div>"
        )

    section_cards = []
    for idx, item in enumerate(content_items, start=1):
        metrics_html = ""
        m_parts = []
        if item.get("metric"):
            m_parts.append(f'<span class="metric-pill" data-t="sec-{idx}-metric">{_esc(item["metric"])}</span>')
        if item.get("sub_metric"):
            m_parts.append(f'<span class="sub-metric-pill" data-t="sec-{idx}-sub">{_esc(item["sub_metric"])}</span>')
        if m_parts:
            metrics_html = f'<div class="long-sec-metric-row">{"".join(m_parts)}</div>'

        photo_html = ""
        body_cls = "long-sec-body"
        if item.get("asset_id"):
            if idx % 2 == 0:
                body_cls += " rev"
            photo_html = (
                '<div class="long-sec-photo">'
                f'<img data-asset-id="{_esc(item["asset_id"])}" alt="{_esc(item["alt"] or item["title"])}" />'
                "</div>"
            )

        detail_html = f'<p class="long-sec-detail sk-text" data-t="sec-{idx}-detail">{_esc(item["detail"])}</p>' if item.get("detail") else ""
        tip_html = f'<div class="long-sec-tip sk-text" data-t="sec-{idx}-tip">{_esc(item["tip"])}</div>' if item.get("tip") else ""
        tag_chip = f'<span class="long-sec-tag" data-t="sec-{idx}-tag">{_esc(item["tag"])}</span>' if item.get("tag") else ""

        section_cards.append(
            '<article class="long-sec-card">'
            '<div class="long-sec-head">'
            '<div class="long-sec-id-group">'
            f'<span class="long-sec-num" data-t="sec-{idx}-num">{_esc(item["code"])}</span>'
            f"{tag_chip}"
            "</div>"
            f"{metrics_html}"
            "</div>"
            f'<div class="{body_cls}">'
            f"{photo_html}"
            '<div class="long-sec-text">'
            f'<h3 class="long-sec-title sk-title" data-t="sec-{idx}-title">{_esc(item["title"])}</h3>'
            f'<p class="long-sec-summary sk-text" data-t="sec-{idx}-summary">{_esc(item["summary"])}</p>'
            f"{detail_html}"
            f"{tip_html}"
            "</div>"
            "</div>"
            "</article>"
        )

    disc_html = f'<span class="long-disclosure" data-t="long-disclosure">{_esc(disclosure_text)}</span>' if disclosure_text else ""
    foot_right = footer_note or (f"{account_handle or account_name} · 欢迎收藏转发" if lang == "zh" else f"{account_handle or account_name} · Save & Share")

    return (
        '<header class="long-hero">'
        '<div class="long-brand-row">'
        '<div class="long-brand-left">'
        f"{avatar_html}"
        f'<div><div class="long-account" data-t="long-account">{_esc(account_name)}</div>'
        f'<div class="long-handle" data-t="long-handle">{_esc(account_handle or account_name)}</div></div>'
        "</div>"
        f"{logo_html}"
        "</div>"
        f'<h1 class="long-title sk-title" data-t="long-title">{_esc(title)}</h1>'
        + (f'<p class="long-subtitle sk-text" data-t="long-subtitle">{_esc(subtitle)}</p>' if subtitle else "")
        + (f'<div class="long-tags">{tags_html}</div>' if tags_html else "")
        + hero_photo_html
        + (f'<p class="long-lead sk-text" data-t="long-lead">{_esc(lead)}</p>' if lead else "")
        + "</header>"
        + takeaways_html
        + f'<div class="long-sections">{"".join(section_cards)}</div>'
        + '<footer class="long-footer">'
        + (f'<blockquote class="long-quote sk-text" data-t="long-quote">{_esc(closing_quote)}</blockquote>' if closing_quote else "")
        + (f'<div class="long-cta sk-text" data-t="long-cta">{_esc(closing_cta)}</div>' if closing_cta else "")
        + '<div class="long-foot-meta">'
        + f'<span data-t="long-foot-tags">{" ".join(_esc(_format_weibo_tag(t)) for t in hashtags[:3])}</span>'
        + f"{disc_html}"
        + f'<span data-t="long-foot-brand">{_esc(foot_right)}</span>'
        + "</div>"
        + "</footer>"
    )


def _render_overview_html(
    title: str,
    theme_name: str,
    hashtags: list[str],
    short_copy: str,
    grid_layout: str,
    lang: str,
) -> str:
    cells = "".join(f'<img data-asset-id="tile_{i:02d}" alt="Tile {i:02d}" />' for i in range(1, 10))
    tag_line = " ".join(_format_weibo_tag(t) for t in hashtags[:3])
    left_label = "微博九宫格 · 9 × 1080×1080" if lang == "zh" else "WEIBO NINE-GRID · 9 × 1080×1080"
    right_label = "微博长图 · 1080 px 宽手机长卷" if lang == "zh" else "WEIBO LONG IMAGE · 1080PX MOBILE SCROLL"
    layout_tag = "C位主图布局" if (grid_layout == "center-hero" and lang == "zh") else ("CENTER-HERO" if grid_layout == "center-hero" else "01-09 顺序")
    return (
        '<div class="ov-head">'
        f'<h1 class="ov-title sk-title" data-t="ov-title" data-fit data-min="26" data-lines="1">{_esc(title)}</h1>'
        '<div class="ov-pills">'
        f'<span class="ov-pill">{_esc(theme_name)}</span>'
        f'<span class="ov-pill alt">{_esc(layout_tag)}</span>'
        '<span class="ov-pill alt">1:1 × 9 + 1080px</span>'
        "</div>"
        "</div>"
        '<div class="ov-main">'
        '<div class="ov-left">'
        f'<div class="ov-sublabel"><span>{_esc(left_label)}</span><span>3×3 FEED</span></div>'
        f'<div class="ov-grid-3x3">{cells}</div>'
        "</div>"
        '<div class="ov-right">'
        '<div class="ov-long-box">'
        f'<div class="ov-sublabel"><span>{_esc(right_label)}</span><span>BODY ≥ 28px</span></div>'
        '<div class="ov-long-frame"><img data-asset-id="long_fold" alt="Weibo long image top preview" /></div>'
        "</div>"
        '<div class="ov-copy-strip">'
        f'<div class="ov-copy-tags" data-t="ov-tags">{_esc(tag_line)}</div>'
        f'<div class="ov-copy-text sk-text" data-t="ov-copy">{_esc(short_copy)}</div>'
        "</div>"
        "</div>"
        "</div>"
    )


def _build_weibo_post_md(
    title: str,
    subtitle: str,
    lead: str,
    hashtags: list[str],
    takeaways: list[str],
    grid_9: list[dict[str, Any]],
    content_items: list[dict[str, Any]],
    closing_quote: str,
    closing_cta: str,
    disclosure_text: str,
    mode: str,
    grid_layout: str,
    include_x_adaptation: bool,
    lang: str,
) -> tuple[str, str, int, int]:
    """Build weibo-post.md and return (markdown, short_copy_plain, short_len, expanded_len)."""
    weibo_tags = " ".join(_format_weibo_tag(t) for t in hashtags)
    disc_prefix = f"【{disclosure_text}】" if disclosure_text else ""

    # Short version targeted cleanly under Weibo's ~140-char fold
    def _smart_trim(txt: str, limit: int) -> str:
        if len(txt) <= limit:
            return txt
        cut = txt[: max(10, limit - 1)]
        if lang == "en" and " " in cut:
            cut = cut.rsplit(" ", 1)[0]
        return cut.rstrip("，。；：,.;:!?？… ") + "…"

    sep = "：" if lang == "zh" else " — "
    short_core = f"{title}{sep}{subtitle}" if subtitle else title
    short_core = _smart_trim(short_core, 78 if lang == "zh" else 88)
    if lang == "zh":
        cta_short = _smart_trim(closing_cta, 32) if closing_cta else ""
        mid = "九宫格存图+长图一次看全。" if mode == "both" else ""
        short_body = f"{disc_prefix}{short_core.rstrip('。…')}。{mid}{cta_short}"
    else:
        short_body = f"{disc_prefix}{short_core.rstrip('.…')}."
    short_full = f"{weibo_tags} {short_body}".strip()
    if len(short_full) > 138:
        trim_room = max(24, 136 - len(weibo_tags) - 2)
        short_body = _smart_trim(short_body, trim_room)
        short_full = f"{weibo_tags} {short_body}".strip()

    # Expanded version (300-500 chars)
    exp_lines = [weibo_tags]
    if disclosure_text:
        exp_lines.append(f"【披露说明】{disclosure_text}" if lang == "zh" else f"[Disclosure] {disclosure_text}")
    exp_lines.append("")
    exp_lines.append(f"{title}｜{subtitle}" if subtitle else title)
    if lead:
        exp_lines.append("")
        exp_lines.append(lead)
    exp_lines.append("")
    for item in content_items[:8]:
        m_str = f"（{item['metric']}{' · ' + item['sub_metric'] if item.get('sub_metric') else ''}）" if item.get("metric") else ""
        exp_lines.append(f"{item['code']}. {item['title']}{m_str}：{item['summary']}")
    if closing_quote:
        exp_lines.append("")
        exp_lines.append(f"「{closing_quote}」" if lang == "zh" else f'"{closing_quote}"')
    if closing_cta:
        exp_lines.append("")
        exp_lines.append(closing_cta)
    expanded_text = "\n".join(exp_lines).strip()

    md_parts = [
        f"# {'微博话题文案与配图说明' if lang == 'zh' else 'Weibo Post Copy & Asset Captions'} — {title}",
        "",
        f"> {'模式' if lang == 'zh' else 'Mode'}: `{mode}` | {'九宫格布局' if lang == 'zh' else 'Grid Layout'}: `{grid_layout}` | {'话题标签' if lang == 'zh' else 'Weibo Hashtags'}: {weibo_tags}",
        "",
        f"## 1. {'短评折叠线前速读版（≤ 140 字）' if lang == 'zh' else 'Short Above-the-Fold Draft (≤ 140 chars)'}",
        "",
        f"（{'字数统计' if lang == 'zh' else 'Length'}：{len(short_full)} {'字，确保信息流「展开全文」前直出核心钩子' if lang == 'zh' else 'chars, lands cleanly before the Weibo fold'}）",
        "",
        short_full,
        "",
        f"## 2. {'展开详版文案（适合配合九宫格或长图发布）' if lang == 'zh' else 'Expanded Post Draft (Full Context)'}",
        "",
        f"（{'字数统计' if lang == 'zh' else 'Length'}：{len(expanded_text)} {'字' if lang == 'zh' else 'chars'}）",
        "",
        expanded_text,
        "",
        f"## 3. {'九宫格逐张配图说明与替代文字（Alt Text）' if lang == 'zh' else 'Nine-Grid Per-Tile Captions & Alt Text'}",
        "",
    ]

    for tile in grid_9:
        slot = tile["slot"]
        role = "中心 C 位主图" if (tile["kind"] == "hero" and slot == 5 and lang == "zh") else (
            "Center Hero" if (tile["kind"] == "hero" and slot == 5) else f"第 {slot:02d} 格" if lang == "zh" else f"Tile {slot:02d}"
        )
        alt_val = tile.get("alt") or f"{tile['title']} — {tile['summary']}"
        metric_note = f" [{tile['metric']}]" if tile.get("metric") else ""
        md_parts.append(f"- **图 {slot:02d}（`{tile['filename']}` · {role}）**：{tile['title']}{metric_note} — {alt_val}")

    if mode in ("both", "long-image"):
        md_parts += [
            "",
            f"## 4. {'微博长图替代文字（`weibo-long-image.png`）' if lang == 'zh' else 'Weibo Long Image Alt Text (`weibo-long-image.png`)'}",
            "",
            f"{title}（{subtitle}）。包含 {len(content_items)} 个编号分节："
            + "；".join(f"{it['code']} {it['title']}" for it in content_items)
            + (f"。总结：{closing_quote}" if closing_quote else "。"),
        ]

    if include_x_adaptation:
        x_tags = " ".join(_format_x_tag(t) for t in hashtags[:2])
        picks_4 = " / ".join(f"{it['code']} {it['title']}" for it in content_items[:4])
        x_post = f"{title} — {subtitle}\n\n{picks_4}\n\n{x_tags}".strip()
        md_parts += [
            "",
            f"## 5. {'X 平台 4 图摘要适配草稿（可选跨平台同步）' if lang == 'zh' else 'Optional X (4-Image) Cross-Post Adaptation'}",
            "",
            f"- {'建议选图' if lang == 'zh' else 'Suggested 4-image picks'}: `nine-grid/05.png` (Hero) + `01.png`, `02.png`, `03.png`"
            if grid_layout == "center-hero"
            else f"- {'建议选图' if lang == 'zh' else 'Suggested 4-image picks'}: `nine-grid/01.png`, `02.png`, `03.png`, `09.png`",
            "",
            x_post,
        ]

    md_parts += [
        "",
        f"## {'发布前手动核对清单' if lang == 'zh' else 'Pre-Publish Manual Checklist'}",
        "",
        "- [ ] " + ("九宫格上传顺序已按 `01.png` → `09.png` 排好（C 位模式确认 `05.png` 居中）" if lang == "zh" else "Upload tiles in exact 01.png -> 09.png order (verify 05.png is centered)"),
        "- [ ] " + ("手机端预览 `nine-grid-feed-preview.png` 确认 3×3 小图大字清晰无裁切" if lang == "zh" else "Inspect `nine-grid-feed-preview.png` to confirm 3x3 mobile readability"),
        "- [ ] " + ("长图模式发布时勾选微博「原图」开关，保证 1080px 清晰度" if lang == "zh" else "Enable original-quality upload on Weibo for crisp 1080px long-image text"),
        "- [ ] " + ("核对全部价格、时间与数据与原始记录一致，商业合作已按实披露" if lang == "zh" else "Verify all figures match your source notes and disclosures are accurate"),
        "- [ ] " + ("人工复核文案后在微博 App 或网页端手动发布" if lang == "zh" else "Review copy manually and publish by hand in Weibo"),
    ]

    return "\n".join(md_parts) + "\n", short_body, len(short_full), len(expanded_text)


def assemble_weibo_kit(payload: dict[str, Any]) -> dict[str, Any]:
    """Pure M4-HTML-SVG assembly entry point (JSON dict in -> JSON dict out)."""
    if not isinstance(payload, dict):
        raise WeiboValidationError("INVALID_INPUT", "Input payload must be a JSON object.")

    lang = str(payload.get("lang") or "zh").strip().lower()
    if lang not in SUPPORTED_LANGS:
        raise WeiboValidationError("INVALID_LANG", f"Unsupported lang {lang!r}; use {', '.join(SUPPORTED_LANGS)}.")

    mode = str(payload.get("mode") or "both").strip().lower()
    if mode not in RENDER_MODES:
        raise WeiboValidationError("INVALID_MODE", f"Unsupported mode {mode!r}; use {', '.join(RENDER_MODES)}.")

    grid_layout = str(payload.get("grid_layout") or "center-hero").strip().lower()
    if grid_layout not in GRID_LAYOUTS:
        raise WeiboValidationError("INVALID_GRID_LAYOUT", f"Unsupported grid_layout {grid_layout!r}; use {', '.join(GRID_LAYOUTS)}.")

    brand_profile = payload.get("brand_profile")
    if brand_profile is not None and not isinstance(brand_profile, dict):
        raise WeiboValidationError("INVALID_BRAND_PROFILE", "brand_profile must be a JSON object.")

    theme_input = str(payload.get("theme") or "").strip().lower()
    if not theme_input:
        theme_input = str((brand_profile or {}).get("default_theme") or "weibo-editorial").strip().lower()
    theme_name, pal = _resolve_theme(theme_input, brand_profile)

    title = _clean_text(payload.get("title"))
    if not title:
        raise WeiboValidationError("MISSING_TITLE", "Brief requires a non-empty `title`.")
    subtitle = _clean_text(payload.get("subtitle"))
    kicker = _clean_text(payload.get("kicker"))
    lead = _clean_text(payload.get("lead"))
    closing_quote = _clean_text(payload.get("closing_quote"))
    closing_cta = _clean_text(payload.get("closing_cta"))

    account_name = _clean_text((brand_profile or {}).get("account_name") or payload.get("account_name") or ("原创图文志" if lang == "zh" else "Editorial Notes"))
    account_handle = _clean_text((brand_profile or {}).get("account_handle") or (brand_profile or {}).get("handle") or payload.get("account_handle") or f"@{account_name}")
    footer_note = _clean_text((brand_profile or {}).get("footer_note") or (brand_profile or {}).get("tagline") or payload.get("footer_note"))

    disclosure = str(payload.get("disclosure") or "none").strip().lower()
    if disclosure not in DISCLOSURE_VALUES:
        raise WeiboValidationError("INVALID_DISCLOSURE", f"Unsupported disclosure {disclosure!r}; use {', '.join(DISCLOSURE_VALUES)}.")
    disclosure_text = DISCLOSURE_LABELS[disclosure][lang]

    raw_hashtags = payload.get("hashtags") or (brand_profile or {}).get("default_hashtags") or []
    if not isinstance(raw_hashtags, list):
        raise WeiboValidationError("INVALID_HASHTAGS", "`hashtags` must be a list of topic strings.")
    hashtags = [_normalize_hashtag(h) for h in raw_hashtags if _normalize_hashtag(h)]
    if not hashtags:
        hashtags = [title[:14]]
    hashtags = list(dict.fromkeys(hashtags))[:6]

    raw_takeaways = payload.get("takeaways") or []
    if not isinstance(raw_takeaways, list):
        raise WeiboValidationError("INVALID_TAKEAWAYS", "`takeaways` must be a list of strings.")
    takeaways = [_clean_text(x) for x in raw_takeaways if _clean_text(x)][:5]

    hero_asset_id = _validate_asset_id(payload.get("hero_asset_id"), "hero_asset_id")
    avatar_asset_id = _validate_asset_id((brand_profile or {}).get("avatar_asset_id") or payload.get("avatar_asset_id"), "avatar_asset_id")
    logo_asset_id = _validate_asset_id((brand_profile or {}).get("logo_asset_id") or payload.get("logo_asset_id"), "logo_asset_id")

    grid_9, content_items = _normalize_tiles(
        payload.get("tiles") if payload.get("tiles") is not None else payload.get("items"),
        grid_layout,
        title,
        subtitle,
        kicker,
        hashtags,
        hero_asset_id,
        lang,
    )

    strict_ad_check = bool(payload.get("strict_ad_check", False))
    include_x_adaptation = bool(payload.get("include_x_adaptation", True))
    include_overview = bool(payload.get("include_overview_16x9", mode == "both"))

    # Compliance scan across all user-supplied text fields
    scan_fields: list[tuple[str, str]] = [
        ("title", title),
        ("subtitle", subtitle),
        ("lead", lead),
        ("closing_quote", closing_quote),
        ("closing_cta", closing_cta),
    ]
    for idx, tk in enumerate(takeaways, start=1):
        scan_fields.append((f"takeaways[{idx}]", tk))
    for tile in grid_9:
        slot = tile["slot"]
        scan_fields.append((f"tile[{slot:02d}].title", tile["title"]))
        scan_fields.append((f"tile[{slot:02d}].summary", tile["summary"]))
        if tile.get("detail"):
            scan_fields.append((f"tile[{slot:02d}].detail", tile["detail"]))
        if tile.get("tip"):
            scan_fields.append((f"tile[{slot:02d}].tip", tile["tip"]))

    compliance_hits = _scan_compliance(scan_fields, lang)
    if strict_ad_check and compliance_hits:
        raise WeiboValidationError(
            "AD_CHECK_BLOCKED",
            f"Strict ad/Weibo compliance check blocked {len(compliance_hits)} prohibited phrase(s).",
            {"hits": compliance_hits},
        )

    # Build post markdown & short copy
    post_md, short_copy_plain, short_len, expanded_len = _build_weibo_post_md(
        title=title,
        subtitle=subtitle,
        lead=lead,
        hashtags=hashtags,
        takeaways=takeaways,
        grid_9=grid_9,
        content_items=content_items,
        closing_quote=closing_quote,
        closing_cta=closing_cta,
        disclosure_text=disclosure_text,
        mode=mode,
        grid_layout=grid_layout,
        include_x_adaptation=include_x_adaptation,
        lang=lang,
    )

    shared_css = _build_shared_css(theme_name, pal)

    # Assemble tile cards (only when nine-grid or both)
    tile_cards: list[dict[str, Any]] = []
    feed_preview_card: dict[str, Any] | None = None
    if mode in ("both", "nine-grid"):
        for tile in grid_9:
            slot = tile["slot"]
            tile_cards.append({
                "id": f"tile-{slot:02d}",
                "kind": tile["kind"],
                "slot": slot,
                "filename": tile["filename"],
                "width": 1080,
                "height": 1080,
                "safe": [44, 44, 44, 44],
                "minpx": 18,
                "card_class": "wb-surface wb-tile",
                "inner_html": _render_tile_html(tile, theme_name, pal, account_name, lang),
            })
        feed_preview_card = {
            "id": "feed-preview",
            "kind": "feed-preview",
            "filename": "nine-grid-feed-preview.png",
            "width": 1080,
            "height": 1440,
            "safe": [32, 32, 32, 32],
            "minpx": 16,
            "card_class": "wb-feed",
            "inner_html": _render_feed_preview_html(
                account_name=account_name,
                account_handle=account_handle,
                short_copy=short_copy_plain,
                hashtags=hashtags,
                pal=pal,
                avatar_asset_id=avatar_asset_id,
                grid_layout=grid_layout,
                lang=lang,
            ),
        }

    # Assemble long image card (only when long-image or both)
    long_image_card: dict[str, Any] | None = None
    if mode in ("both", "long-image"):
        long_image_card = {
            "id": "long-image",
            "kind": "long-image",
            "filename": "weibo-long-image.png",
            "width": 1080,
            "min_height": 1600,
            "max_height": 14000,
            "safe": [44, 48, 44, 48],
            "min_body_px": 28,
            "card_class": "wb-surface wb-long",
            "inner_html": _render_long_image_html(
                title=title,
                subtitle=subtitle,
                kicker=kicker,
                lead=lead,
                hashtags=hashtags,
                takeaways=takeaways,
                content_items=content_items,
                closing_quote=closing_quote,
                closing_cta=closing_cta,
                account_name=account_name,
                account_handle=account_handle,
                disclosure_text=disclosure_text,
                footer_note=footer_note,
                hero_asset_id=hero_asset_id,
                avatar_asset_id=avatar_asset_id,
                logo_asset_id=logo_asset_id,
                pal=pal,
                lang=lang,
            ),
        }

    overview_card: dict[str, Any] | None = None
    if include_overview and mode == "both":
        overview_card = {
            "id": "overview-16x9",
            "kind": "overview",
            "filename": "overview-16x9.png",
            "width": 1600,
            "height": 900,
            "safe": [36, 36, 36, 36],
            "minpx": 16,
            "card_class": "wb-surface wb-overview",
            "inner_html": _render_overview_html(
                title=title,
                theme_name=theme_name,
                hashtags=hashtags,
                short_copy=short_copy_plain,
                grid_layout=grid_layout,
                lang=lang,
            ),
        }

    # Expected verbatim numbers & tile titles for post-render parity verification
    expected_numbers: list[str] = []
    for _, text in scan_fields:
        for num in _extract_numbers(text):
            if num not in expected_numbers:
                expected_numbers.append(num)
    for tile in grid_9:
        for mf in (tile.get("metric") or "", tile.get("sub_metric") or ""):
            for num in _extract_numbers(mf):
                if num not in expected_numbers:
                    expected_numbers.append(num)

    contrast_pairs = {
        "ink_on_card": _contrast_ratio(pal["ink"], pal["card_bg"]),
        "secondary_on_card": _contrast_ratio(pal["ink_secondary"], pal["card_bg"]),
        "accent_ink_on_accent": _contrast_ratio(pal["accent_ink"], pal["accent"]),
        "hero_ink_on_hero_bg": _contrast_ratio(pal["hero_ink"], pal["hero_bg"]),
    }

    weibo_audit = {
        "title": title,
        "lang": lang,
        "theme": theme_name,
        "mode": mode,
        "grid_layout": grid_layout,
        "account_name": account_name,
        "account_handle": account_handle,
        "brand_profile_applied": bool(brand_profile),
        "disclosure": disclosure,
        "hashtags_weibo": [_format_weibo_tag(t) for t in hashtags],
        "grid": {
            "expected_count": 9,
            "actual_count": len(grid_9),
            "center_slot_is_hero": grid_9[4]["kind"] == "hero",
            "tiles": [
                {
                    "slot": t["slot"],
                    "code": t["code"],
                    "kind": t["kind"],
                    "title": t["title"],
                    "metric": t["metric"],
                    "has_photo": bool(t.get("asset_id")),
                    "filename": t["filename"],
                }
                for t in grid_9
            ],
        },
        "long_image": {
            "enabled": long_image_card is not None,
            "width": 1080,
            "min_body_px": 28,
            "section_count": len(content_items),
        },
        "copy_metrics": {
            "short_chars": short_len,
            "short_within_fold_140": short_len <= 140,
            "expanded_chars": expanded_len,
            "double_hash_verified": all(t.startswith("#") and t.endswith("#") and len(t) > 2 for t in [_format_weibo_tag(x) for x in hashtags]),
            "x_adaptation_included": include_x_adaptation,
        },
        "numbers": {
            "expected": expected_numbers,
            "count": len(expected_numbers),
        },
        "compliance": {
            "strict_ad_check": strict_ad_check,
            "passed": len(compliance_hits) == 0,
            "hit_count": len(compliance_hits),
            "hits": compliance_hits,
        },
        "contrast": {
            "pairs": contrast_pairs,
            "min_ratio": min(contrast_pairs.values()),
        },
    }

    return {
        "step": STEP_NAME,
        "stepVersion": STEP_VERSION,
        "lang": lang,
        "theme": theme_name,
        "mode": mode,
        "grid_layout": grid_layout,
        "shared_css": shared_css,
        "tile_cards": tile_cards,
        "feed_preview_card": feed_preview_card,
        "long_image_card": long_image_card,
        "overview_card": overview_card,
        "weibo_post_md": post_md,
        "weibo_audit": weibo_audit,
    }


def build_golden_snapshots() -> dict[str, Any]:
    """Return 3 deterministic sample cases covering all styles, layouts, and languages."""
    case1_in = {
        "lang": "zh",
        "theme": "weibo-editorial",
        "mode": "both",
        "grid_layout": "center-hero",
        "title": "周末城市慢逛 · 8 家藏在老街里的独立书店与咖啡角",
        "subtitle": "避开热门商圈，沿着青砖巷走一条能待满半天的静谧路线",
        "kicker": "CITY WALK · ISSUE 09",
        "account_name": "梧桐巷慢读志",
        "account_handle": "@梧桐巷慢读志",
        "lead": "周末不想去商场排队？整理了 8 家虚构示范街区里口碑稳定的独立书店与手冲咖啡角，单杯 ¥24–¥38，均带安静座位与自然采光。",
        "hashtags": ["周末城市慢逛", "独立书店推荐", "老街咖啡角"],
        "takeaways": [
            "8 家全部位于步行 15 分钟衔接圈内，可按九宫格编号分两条半日线打卡",
            "手冲与特调均价 ¥31，其中 6 家提供免费插座与独立阅读桌",
            "周六 10:30 前到店最容易坐到临窗位，部分小店周二公休"
        ],
        "closing_quote": "一座城市最耐看的褶皱，往往藏在推门听见翻书声与磨豆声的安静街角。",
        "closing_cta": "你的私藏独立书店或老街咖啡馆是哪家？欢迎在评论区交换城市坐标。",
        "hero_asset_id": "hero_photo",
        "tiles": [
            {"code": "01", "tag": "旧厂房书屋", "title": "南墙拾页书社", "summary": "红砖挑高 5.2 米，主理人按城市史与建筑策展选书。", "detail": "二楼阁楼有 12 个临窗独处位，适合带笔记本安静写稿。", "metric": "¥28 手冲", "sub_metric": "10:00–21:00", "asset_id": "tile_photo_01"},
            {"code": "02", "tag": "天井手冲馆", "title": "青阶浅焙咖啡", "summary": "老民居天井改造，主打水洗耶加与柑橘冷萃。", "detail": "自带杯减 ¥5，院里桂花树下有 4 张折叠露营椅。", "metric": "¥32 冷萃", "sub_metric": "周二公休", "asset_id": "tile_photo_02"},
            {"code": "03", "tag": "旧书与胶片", "title": "慢门旧书铺", "summary": "收录 1980–2005 摄影画册与绝版电影特刊。", "detail": "每周末 15:00 有一场 30 分钟暗房冲扫小分享。", "metric": "¥24 美式", "sub_metric": "400+ 画册", "asset_id": "tile_photo_03"},
            {"code": "04", "tag": "临河阅读廊", "title": "河湾木窗书咖", "summary": "整面 6 米折叠木窗直面河道梧桐，午后光线极柔和。", "detail": "全排 8 个插座工位，点一壶焙茶可安心读完半本书。", "metric": "¥35 焙茶", "sub_metric": "插座齐全", "asset_id": "tile_photo_04"},
            {"code": "05", "tag": "纸品与小志", "title": "墨点独立印刷所", "summary": "专售独立 Zine、活版明信片与日系手账纸本。", "detail": "吧台角落提供 3 款单品豆试饮，买满 ¥80 送定制书签。", "metric": "¥29 拿铁", "sub_metric": "独立 Zine", "asset_id": "tile_photo_05"},
            {"code": "06", "tag": "烘焙社区店", "title": "麦香转角面包房", "summary": "每日 09:30 出炉海盐碱水结与肉桂卷，配澳白正好。", "detail": "门外 6 米长木凳常有牵狗散步的邻居，烟火气足。", "metric": "¥34 套餐", "sub_metric": "09:30 出炉", "asset_id": "tile_photo_06"},
            {"code": "07", "tag": "黑胶试听角", "title": "声纹书店咖啡", "summary": "爵士与古典黑胶 180 张可点播，隔音木格栅不吵杂。", "detail": "推荐晚间 19:00 后去，暖黄台灯配低吟黑胶很解压。", "metric": "¥38 特调", "sub_metric": "180 张黑胶", "asset_id": "tile_photo_07"},
            {"code": "08", "tag": "植物玻璃房", "title": "蕨叶温室书吧", "summary": "老院子北侧阳光玻璃房，满架自然博物与园艺图鉴。", "detail": "雨天听雨打玻璃顶最惬意，提供无咖啡因草本热饮。", "metric": "¥30 草本茶", "sub_metric": "宠物友好", "asset_id": "tile_photo_08"},
        ],
    }

    case2_in = {
        "lang": "zh",
        "theme": "tech-brief",
        "mode": "both",
        "grid_layout": "sequential",
        "title": "2026 桌面外设避坑 9 问 · 实测参数速查",
        "subtitle": "从显示器接口到降噪耳罩，按实测数据少交试错成本",
        "kicker": "HARDWARE LAB · 2026",
        "brand_profile": {
            "account_name": "桌面硬件实验室",
            "account_handle": "@桌面硬件实验室",
            "accent_color": "#1D4ED8",
            "secondary_color": "#0F766E",
            "avatar_asset_id": "brand_avatar",
            "footer_note": "自费采购实测 · 参数可复核",
        },
        "lead": "换新工位外设最容易踩参数宣传的坑。把今年实测过的 9 个高频决策点整理成顺序九宫格与 1080px 速查长图，下单前照着核对一遍。",
        "hashtags": ["桌面外设避坑", "数码实测清单", "工位效率装备"],
        "takeaways": [
            "4K 27 英寸显示器优先看 Type-C 90W 反向供电与硬件低蓝光",
            "静音机械轴体实测分贝差可达 11 dB，办公室首选 42 dB 以下方案",
            "多口氮化镓看持续满载降功率曲线，别只看峰值标称瓦数"
        ],
        "closing_quote": "好的桌面外设不靠堆参数，而是在每天 8 小时高频使用里让你几乎忘了它的存在。",
        "closing_cta": "你买过最值或最踩雷的桌面外设是什么？评论区报型号互助避坑。",
        "tiles": [
            {"code": "01", "kind": "hero", "tag": "速查封面", "title": "2026 桌面外设避坑 9 问", "summary": "9 项实测门槛参数，一次避开虚标接口、频闪与伪静音。", "metric": "9 项指标", "sub_metric": "自费实测"},
            {"code": "02", "tag": "显示器", "title": "一线连供电别低于 65W", "summary": "轻薄本外接 4K 屏建议直接选 90W Type-C，满载办公不掉电。", "detail": "同时确认自带线材支持 10Gbps 数据传输，避免扩展坞降速。", "metric": "≥ 90W", "sub_metric": "4K 60Hz"},
            {"code": "03", "tag": "屏幕挂灯", "title": "看非对称光路与显色指数", "summary": "Ra ≥ 95 且不打到屏幕反光才合格，无线旋钮调光更顺手。", "detail": "曲面屏需确认夹具曲率兼容 1000R–1800R。", "metric": "Ra ≥ 95", "sub_metric": "零反光"},
            {"code": "04", "tag": "静音键盘", "title": "办公室选 42 dB 以下线性轴", "summary": "提前触底硅胶垫静音轴比普通红轴低 9–11 dB，不打扰同事。", "detail": "确认支持 Mac/Win 实体拨片切换，省去改键烦恼。", "metric": "≤ 42 dB", "sub_metric": "三模热插拔"},
            {"code": "05", "tag": "人体工学鼠", "title": "手长 18cm 以上慎选迷你鼠", "summary": "轻量化 60g 鼠标久用更省腕，优先带 4000Hz 稳定接收器。", "detail": "滚轮编码器寿命与侧键防误触比灯效重要得多。", "metric": "60g 轻量", "sub_metric": "手长匹配"},
            {"code": "06", "tag": "氮化镓充", "title": "双口同充看不断连协议", "summary": "插拔第二台设备时不重协商断电，笔记本才不会频繁黑屏。", "detail": "100W 桌面充建议选带 1.5m 延长线的分体式，不占墙插。", "metric": "100W 稳态", "sub_metric": "插拔不断连"},
            {"code": "07", "tag": "扩展坞", "title": "读卡与 HDMI 勿共用低速通道", "summary": "视频剪辑选雷电 4 或 USB4 底座，外接 SSD 实测稳定 2800 MB/s。", "detail": "金属散热壳比塑料壳高负载温度低约 8°C。", "metric": "40 Gbps", "sub_metric": "金属散热"},
            {"code": "08", "tag": "降噪耳机", "title": "久戴先看头梁夹持力与耳罩", "summary": "超过 260g 易压头顶，透气蛋白皮耳罩连续戴 3 小时不闷耳。", "detail": "支持双设备无缝切音，开会切手机更省心。", "metric": "≤ 260g", "sub_metric": "双设备切换"},
            {"code": "09", "kind": "summary", "tag": "下单核对", "title": "3 条通用省钱原则", "summary": "先定接口规格、再看长期售后、最后比真实到手价。", "detail": "大促前先记 30 天日常价，不为凑单买闲置配件。", "metric": "3 步复核", "sub_metric": "理性升级"},
        ],
    }

    case3_in = {
        "lang": "en",
        "theme": "warm-lifestyle",
        "mode": "both",
        "grid_layout": "center-hero",
        "title": "8 Micro-Habits for Calmer Deep Work",
        "subtitle": "Small 5-minute rituals that protect focus without rigid schedules",
        "kicker": "DAILY RHYTHM · 2026",
        "account_name": "Quiet Studio Notes",
        "account_handle": "@QuietStudioNotes",
        "lead": "Deep focus rarely comes from willpower alone. These 8 low-friction rituals take under 5 minutes each and help reset attention between busy meetings.",
        "hashtags": ["DeepWorkHabits", "CalmProductivity", "DailyRhythm"],
        "takeaways": [
            "Start the first 45 minutes offline before checking any chat threads",
            "Batch routine replies into 2 fixed windows at 11:30 and 16:30",
            "Close every workday with a 3-line tomorrow note so mornings start clean"
        ],
        "closing_quote": "Protect the first quiet hour of the morning and the rest of the day follows your pace.",
        "closing_cta": "Which 5-minute ritual keeps your focus intact? Share yours in the comments.",
        "tiles": [
            {"code": "01", "tag": "Morning", "title": "45-Min Airplane Start", "summary": "Keep messages closed for the first 45 minutes and finish one core draft.", "detail": "Phone stays in another room until the first block completes.", "metric": "45 min", "sub_metric": "0 alerts"},
            {"code": "02", "tag": "Desk Cue", "title": "Single-Tab Workspace", "summary": "Open only the document and reference needed for the current task.", "detail": "Park extra tabs in a reading folder instead of leaving 30 open.", "metric": "1 tab", "sub_metric": "Low clutter"},
            {"code": "03", "tag": "Timer", "title": "Analog 25-Min Sprints", "summary": "Use a physical desk timer so you never glance at phone notifications.", "detail": "Take a 5-minute standing water break between sprints.", "metric": "25+5 min", "sub_metric": "Analog"},
            {"code": "04", "tag": "Inbox", "title": "Two Batch Windows", "summary": "Check email and chat only at 11:30 and 16:30 instead of every 6 minutes.", "detail": "Set a clear status note so teammates know when to ping urgently.", "metric": "2x / day", "sub_metric": "Batch reply"},
            {"code": "05", "tag": "Capture", "title": "Paper Parking Lot", "summary": "Jot sudden errands on one index card instead of switching apps mid-sentence.", "detail": "Review the card once at 17:00 during shutdown.", "metric": "1 card", "sub_metric": "No context switch"},
            {"code": "06", "tag": "Energy", "title": "10-Min Daylight Walk", "summary": "Step outside after lunch without podcasts to let your working memory reset.", "detail": "Afternoon drafting speed rises noticeably after natural light.", "metric": "10 min", "sub_metric": "Reset"},
            {"code": "07", "tag": "Boundary", "title": "Default 25-Min Meetings", "summary": "Trim 30-minute calls to 25 minutes to preserve a 5-minute notes buffer.", "detail": "Send a 3-bullet agenda 2 hours ahead so calls end early.", "metric": "25 min", "sub_metric": "5m buffer"},
            {"code": "08", "tag": "Shutdown", "title": "3-Line Tomorrow Card", "summary": "Write tomorrow's top 3 tasks before closing your laptop at 18:00.", "detail": "Removes morning decision fatigue and mental carry-over.", "metric": "3 lines", "sub_metric": "18:00 close"},
        ],
    }

    cases = []
    for name, inp in (
        ("zh_editorial_center_hero_both", case1_in),
        ("zh_tech_brief_sequential_brand", case2_in),
        ("en_warm_lifestyle_bilingual", case3_in),
    ):
        cases.append({
            "name": name,
            "input": inp,
            "output": assemble_weibo_kit(inp),
        })

    return {
        "mode": "M4-HTML-SVG",
        "step": STEP_NAME,
        "stepVersion": STEP_VERSION,
        "cases": cases,
    }
