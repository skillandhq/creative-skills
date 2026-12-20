"""HTML/CSS layout builder for Mesh Gradient Static Ad Creative (7 sizes + 1600x1000 contact sheet)."""

from __future__ import annotations

import html
from pathlib import Path

from ad_brief import BriefData, LangCopy
import sk_browser
import sk_layout

AD_CSS = """
.ad-layer {
  position: relative;
  z-index: 6;
  width: 100%;
  height: 100%;
}

.ad-brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 8px 18px;
  border-radius: 999px;
  background: var(--mg-surface);
  border: 1px solid var(--mg-line);
  font-family: "mg-display", "mg-body", sans-serif;
  font-weight: 700;
  letter-spacing: 0.04em;
  color: var(--mg-ink);
  box-shadow: 0 8px 24px var(--mg-shadow-soft);
  white-space: nowrap;
}

.ad-brand-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--mg-accent);
  box-shadow: 0 0 10px var(--mg-accent-glow);
  flex-shrink: 0;
}

.ad-kicker {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 7px 16px;
  border-radius: 999px;
  background: var(--mg-kicker-bg);
  border: 1px solid var(--mg-kicker-border);
  font-family: "mg-mono", "mg-body", monospace;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--mg-kicker-ink);
  white-space: nowrap;
}

.ad-headline {
  font-family: "mg-display", "mg-body", sans-serif;
  font-weight: 800;
  letter-spacing: var(--mg-display-tracking, -0.025em);
  line-height: var(--mg-display-lh, 1.18);
  color: var(--mg-ink);
  overflow: hidden;
  max-width: 100%;
  padding: 2px 2px 4px 0;
}

.ad-subhead {
  font-family: "mg-body", "mg-display", sans-serif;
  font-weight: 500;
  line-height: var(--mg-body-lh, 1.44);
  color: var(--mg-muted);
  overflow: hidden;
  max-width: 100%;
  padding: 2px 2px 2px 0;
}

.ad-specs {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  align-items: center;
}

.ad-spec-chip {
  display: inline-flex;
  align-items: center;
  padding: 7px 15px;
  border-radius: 999px;
  background: var(--mg-surface);
  border: 1px solid var(--mg-line);
  font-family: "mg-mono", "mg-body", monospace;
  font-weight: 600;
  color: var(--mg-ink);
  white-space: nowrap;
}

.ad-cta {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  padding: 15px 34px;
  border-radius: 999px;
  background: var(--mg-accent);
  color: var(--mg-on-accent);
  font-family: "mg-display", "mg-body", sans-serif;
  font-weight: 800;
  line-height: 1.15;
  letter-spacing: 0.01em;
  box-shadow:
    0 14px 32px var(--mg-accent-glow),
    0 4px 12px var(--mg-shadow-deep);
  white-space: nowrap;
}

.ad-cta-arrow {
  display: inline-block;
  font-family: "mg-mono", "mg-body", monospace;
  font-weight: 700;
  opacity: 0.92;
}

.ad-price-box {
  display: inline-flex;
  align-items: baseline;
  gap: 10px;
  padding: 10px 18px;
  border-radius: 16px;
  background: var(--mg-surface);
  border: 1.5px solid var(--mg-line);
  box-shadow: 0 10px 26px var(--mg-shadow-soft);
  white-space: nowrap;
}

.ad-price-sale {
  font-family: "mg-display", "mg-body", sans-serif;
  font-weight: 800;
  color: var(--mg-ink);
  font-variant-numeric: tabular-nums;
  line-height: 1.05;
}

.ad-price-reg {
  font-family: "mg-body", sans-serif;
  font-weight: 500;
  color: var(--mg-muted);
  text-decoration: line-through;
  font-variant-numeric: tabular-nums;
}

.ad-price-tag {
  font-family: "mg-mono", "mg-body", monospace;
  font-weight: 600;
  color: var(--mg-kicker-ink);
}

.ad-domain {
  font-family: "mg-mono", "mg-body", monospace;
  font-weight: 600;
  color: var(--mg-muted);
  letter-spacing: 0.04em;
  white-space: nowrap;
}

.ad-terms {
  font-family: "mg-body", sans-serif;
  font-weight: 500;
  color: var(--mg-muted);
  white-space: nowrap;
}

.ad-keepout-box {
  position: absolute;
  pointer-events: none;
}

/* Compact display banner refinements */
.mg-compact .ad-brand {
  padding: 3px 8px;
  gap: 5px;
  box-shadow: none;
}
.mg-compact .ad-brand-dot {
  width: 6px;
  height: 6px;
}
.mg-compact .ad-cta {
  padding: 7px 14px;
  gap: 6px;
  box-shadow: 0 6px 14px var(--mg-shadow-deep);
}

/* Contact sheet (1600x1000 overview board) */
.cs-board {
  position: relative;
  width: 1600px;
  height: 1000px;
  overflow: hidden;
  background: var(--mg-bg-base);
  color: var(--mg-ink);
  padding: 36px 46px 32px 46px;
  display: flex;
  flex-direction: column;
  gap: 20px;
  isolation: isolate;
}
.cs-content {
  position: relative;
  z-index: 6;
  display: flex;
  flex-direction: column;
  gap: 20px;
  width: 100%;
  height: 100%;
}
.cs-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1.5px solid var(--mg-line);
  padding-bottom: 16px;
}
.cs-title {
  font-family: "mg-display", "mg-body", sans-serif;
  font-size: 34px;
  font-weight: 800;
  color: var(--mg-ink);
  line-height: 1.15;
}
.cs-meta {
  font-family: "mg-mono", "mg-body", monospace;
  font-size: 16px;
  font-weight: 600;
  color: var(--mg-muted);
  display: flex;
  gap: 12px;
  align-items: center;
}
.cs-grid {
  flex: 1;
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  grid-template-rows: 1.12fr 0.88fr;
  gap: 16px;
  min-height: 0;
}
.cs-tile {
  background: var(--mg-surface);
  border: 1.5px solid var(--mg-line);
  border-radius: 18px;
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  box-shadow: 0 12px 28px var(--mg-shadow-soft);
  min-height: 0;
  min-width: 0;
  overflow: hidden;
}
.cs-tile-wide {
  grid-column: span 2;
}
.cs-img-box {
  flex: 1;
  min-height: 0;
  min-width: 0;
  background: var(--mg-surface-alt);
  border-radius: 12px;
  border: 1px solid var(--mg-line);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 8px;
  overflow: hidden;
}
.cs-img-box img {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
  display: block;
  border-radius: 6px;
  box-shadow: 0 6px 18px rgba(0, 0, 0, 0.18);
}
.cs-cap {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  min-width: 0;
}
.cs-cap-name {
  font-family: "mg-display", "mg-body", sans-serif;
  font-size: 13px;
  font-weight: 700;
  color: var(--mg-ink);
  white-space: nowrap;
  flex-shrink: 0;
}
.cs-cap-stat {
  font-family: "mg-mono", "mg-body", monospace;
  font-size: 11px;
  font-weight: 600;
  color: var(--mg-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.cs-badge {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 999px;
  font-family: "mg-mono", monospace;
  font-size: 11px;
  font-weight: 700;
  background: var(--mg-kicker-bg);
  color: var(--mg-kicker-ink);
  border: 1px solid var(--mg-kicker-border);
  flex-shrink: 0;
}
"""


def _grain_svg_html(enabled: bool) -> str:
    if not enabled:
        return ""
    return (
        '<svg class="mg-grain" width="100%" height="100%" aria-hidden="true">'
        '<filter id="mgGrainFilter">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.72" numOctaves="3" stitchTiles="stitch"/>'
        '<feColorMatrix type="saturate" values="0"/>'
        "</filter>"
        '<rect width="100%" height="100%" filter="url(#mgGrainFilter)"/>'
        "</svg>"
    )


def _mesh_bg_html(grain_enabled: bool) -> str:
    return (
        '<div class="mg-mesh-bg">'
        '<div class="mg-orb mg-orb-1"></div>'
        '<div class="mg-orb mg-orb-2"></div>'
        '<div class="mg-orb mg-orb-3"></div>'
        '<div class="mg-orb mg-orb-4"></div>'
        '<div class="mg-orb mg-orb-5"></div>'
        "</div>"
        '<div class="mg-read-veil"></div>'
        '<div class="mg-grid-sheen"></div>'
        + _grain_svg_html(grain_enabled)
    )


def _palette_css_vars(brief: BriefData, lang: str, tokens: dict, w: int, h: int) -> str:
    pal = brief.palette
    lang_fonts = tokens["fonts"].get(lang) or tokens["fonts"]["en"]
    disp_lh = lang_fonts["display"].get("line_height", 1.24 if lang in ("zh", "ja", "ko") else 1.15)
    body_lh = lang_fonts["body"].get("line_height", 1.48 if lang in ("zh", "ja", "ko") else 1.42)
    disp_tr = lang_fonts["display"].get("tracking", -0.025)
    mono_tr = lang_fonts["mono"].get("tracking", 0.04)
    return (
        ":root{"
        "--mg-w:%dpx;--mg-h:%dpx;"
        "--mg-bg-base:%s;--mg-bg-audit:%s;"
        "--mg-orb-1:%s;--mg-orb-2:%s;--mg-orb-3:%s;--mg-orb-4:%s;--mg-orb-5:%s;"
        "--mg-scrim-bg:%s;"
        "--mg-ink:%s;--mg-muted:%s;--mg-accent:%s;--mg-on-accent:%s;--mg-accent-glow:%s;"
        "--mg-kicker-bg:%s;--mg-kicker-ink:%s;--mg-kicker-border:%s;"
        "--mg-surface:%s;--mg-surface-solid:%s;--mg-surface-alt:%s;--mg-line:%s;"
        "--mg-frame-bg:%s;--mg-frame-border:%s;"
        "--mg-halo-color:%s;--mg-shadow-deep:%s;--mg-shadow-soft:%s;"
        "--mg-grain-opacity:%s;"
        "--mg-display-lh:%s;--mg-body-lh:%s;--mg-display-tracking:%sem;--mg-mono-tracking:%sem;"
        "}"
        % (
            w,
            h,
            pal["bg_base"],
            pal["bg_audit"],
            pal["orb_1"],
            pal["orb_2"],
            pal["orb_3"],
            pal["orb_4"],
            pal["orb_5"],
            pal["scrim_bg"],
            pal["ink"],
            pal["muted"],
            pal["accent"],
            pal["on_accent"],
            pal["accent_glow"],
            pal["kicker_bg"],
            pal["kicker_ink"],
            pal["kicker_border"],
            pal["surface"],
            pal["surface_solid"],
            pal["surface_alt"],
            pal["line"],
            pal["frame_bg"],
            pal["frame_border"],
            pal["halo_color"],
            pal["shadow_deep"],
            pal["shadow_soft"],
            pal["grain_opacity"],
            disp_lh,
            body_lh,
            disp_tr,
            mono_tr,
        )
    )


def _product_stage_html(
    brief: BriefData,
    left: int,
    top: int,
    width: int,
    height: int,
    *,
    compact: bool = False,
) -> str:
    assert brief.asset is not None
    uri = brief.asset.render_path.resolve().as_uri()
    alt = html.escape(brief.product_name)
    if brief.asset.is_cutout:
        inner = (
            '<div class="mg-product-wrap">'
            '<div class="mg-product-halo"></div>'
            '<div class="mg-product-shadow"></div>'
            '<img class="mg-hero-img" src="%s" alt="%s">'
            "</div>" % (uri, alt)
        )
    else:
        inner = (
            '<div class="mg-product-wrap">'
            '<div class="mg-product-halo"></div>'
            '<div class="mg-glass-frame">'
            '<img src="%s" alt="%s">'
            "</div></div>" % (uri, alt)
        )
    return (
        '<div class="mg-stage" data-keepout="product" '
        'style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;">%s</div>'
        % (left, top, width, height, inner)
    )


def _price_html(lc: LangCopy, sale_px: int, reg_px: int, tag_px: int, compact: bool = False) -> str:
    if not lc.price:
        return ""
    p = lc.price
    parts = []
    if p.label and not compact:
        parts.append(
            '<span class="ad-price-tag" data-t="price-label" style="font-size:%dpx;">%s</span>'
            % (tag_px, sk_layout.protect(p.label))
        )
    parts.append(
        '<span class="ad-price-sale" data-t="price-sale" style="font-size:%dpx;">%s</span>'
        % (sale_px, sk_layout.protect(p.sale_str))
    )
    if p.regular_str and p.sale_dec < (p.regular_dec or p.sale_dec):
        parts.append(
            '<span class="ad-price-reg" data-t="price-reg" style="font-size:%dpx;">%s</span>'
            % (reg_px, sk_layout.protect(p.regular_str))
        )
    return '<div class="ad-price-box">%s</div>' % "".join(parts)


def _brand_html(brief: BriefData, font_px: int) -> str:
    return (
        '<div class="ad-brand" style="font-size:%dpx;">'
        '<span class="ad-brand-dot"></span>'
        '<span data-t="brand">%s</span></div>'
        % (font_px, html.escape(brief.brand_name))
    )


def _kicker_html(lc: LangCopy, font_px: int) -> str:
    if not lc.kicker:
        return ""
    return (
        '<div class="ad-kicker" style="font-size:%dpx;">'
        '<span data-t="kicker">%s</span></div>'
        % (font_px, html.escape(lc.kicker))
    )


def _cta_html(lc: LangCopy, font_px: int, pad: str = "", show_arrow: bool = True) -> str:
    if not lc.cta:
        return ""
    style = "font-size:%dpx;%s" % (font_px, ("padding:%s;" % pad) if pad else "")
    arrow = '<span class="ad-cta-arrow" aria-hidden="true">&#8594;</span>' if show_arrow else ""
    return (
        '<div class="ad-cta" style="%s">'
        '<span data-t="cta">%s</span>%s</div>'
        % (style, html.escape(lc.cta), arrow)
    )


def _specs_html(lc: LangCopy, font_px: int, max_items: int = 3) -> str:
    if not lc.specs:
        return ""
    chips = []
    for idx, item in enumerate(lc.specs[:max_items]):
        chips.append(
            '<span class="ad-spec-chip" style="font-size:%dpx;">'
            '<span data-t="spec-%d">%s</span></span>'
            % (font_px, idx + 1, sk_layout.protect(item))
        )
    return '<div class="ad-specs">%s</div>' % "".join(chips)


def _keepout_zones_html(size_spec: dict) -> str:
    boxes = []
    for idx, rect in enumerate(size_spec.get("no_text") or []):
        x0, y0, x1, y1 = rect
        boxes.append(
            '<div class="ad-keepout-box" data-keepout="no-text-%d" '
            'style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;"></div>'
            % (idx, x0, y0, x1 - x0, y1 - y0)
        )
    return "".join(boxes)


def build_ad_html(
    brief: BriefData,
    lc: LangCopy,
    size_spec: dict,
    tokens: dict,
    font_plan,
    mesh_css: str,
    mesh_js: str,
) -> str:
    w, h = int(size_spec["w"]), int(size_spec["h"])
    layout = size_spec["layout"]
    safe_str = " ".join(str(v) for v in size_spec["safe"])
    keep_words = [brief.brand_name, brief.product_name]

    hl_text = lc.short_headline if size_spec.get("uses_short_hl") else lc.headline
    hl_html_txt = sk_layout.protect(hl_text, keep=keep_words)
    sub_html_txt = sk_layout.protect(lc.subhead, keep=keep_words) if lc.subhead else ""

    ratio_attr = (
        "wide"
        if layout in ("wide-split", "share-split")
        else ("compact" if layout.startswith("display-") else "vertical")
    )
    compact_cls = " mg-compact" if layout.startswith("display-") else ""

    body_parts: list[str] = []
    if layout == "feed-square":
        # 1080x1080: top brand+kicker, single crisp selling-point headline, floating centered hero, bottom action bar
        top_bar = (
            '<div style="position:absolute;left:64px;right:64px;top:60px;display:flex;'
            'align-items:center;justify-content:space-between;gap:14px;">%s%s</div>'
            % (_brand_html(brief, size_spec["brand_px"]), _kicker_html(lc, size_spec["kicker_px"]))
        )
        copy_blk = (
            '<div style="position:absolute;left:64px;right:64px;top:128px;display:flex;'
            'flex-direction:column;gap:10px;">'
            '<div class="ad-headline sk-text sk-title" data-t="headline" data-role="headline" data-fit '
            'data-min="%d" data-lines="%d" style="font-size:%dpx;max-height:166px;">%s</div>'
            % (size_spec["hl_min_px"], size_spec["hl_lines"], size_spec["hl_px"], hl_html_txt)
        )
        if lc.subhead:
            copy_blk += (
                '<div class="ad-subhead sk-text" data-t="subhead" data-fit data-min="%d" '
                'data-lines="1" style="font-size:%dpx;max-height:46px;">%s</div>'
                % (size_spec["sub_min_px"], size_spec["sub_px"], sub_html_txt)
            )
        copy_blk += "</div>"
        stage = _product_stage_html(brief, 118, 344, 844, 522)
        if lc.price:
            left_foot = _price_html(lc, 34, 22, 20, compact=True)
        elif lc.landing_domain:
            left_foot = '<div class="ad-domain" data-t="domain" style="font-size:22px;">%s</div>' % html.escape(
                lc.landing_domain
            )
        else:
            left_foot = _specs_html(lc, size_spec["spec_px"], max_items=2)
        foot_bar = (
            '<div style="position:absolute;left:64px;right:64px;bottom:60px;display:flex;'
            'align-items:center;justify-content:space-between;gap:18px;z-index:8;">'
            '<div>%s</div><div>%s</div></div>'
            % (left_foot, _cta_html(lc, size_spec["cta_px"], pad="15px 34px"))
        )
        body_parts = [top_bar, copy_blk, stage, foot_bar]

    elif layout == "feed-portrait":
        # 1080x1350: spacious 4:5 vertical mesh poster
        top_bar = (
            '<div style="position:absolute;left:68px;right:68px;top:64px;display:flex;'
            'align-items:center;justify-content:space-between;gap:14px;">%s%s</div>'
            % (_brand_html(brief, size_spec["brand_px"]), _kicker_html(lc, size_spec["kicker_px"]))
        )
        copy_blk = (
            '<div style="position:absolute;left:68px;right:68px;top:138px;display:flex;'
            'flex-direction:column;gap:12px;">'
            '<div class="ad-headline sk-text sk-title" data-t="headline" data-role="headline" data-fit '
            'data-min="%d" data-lines="%d" style="font-size:%dpx;max-height:190px;">%s</div>'
            % (size_spec["hl_min_px"], size_spec["hl_lines"], size_spec["hl_px"], hl_html_txt)
        )
        if lc.subhead:
            copy_blk += (
                '<div class="ad-subhead sk-text" data-t="subhead" data-fit data-min="%d" '
                'data-lines="2" style="font-size:%dpx;max-height:92px;">%s</div>'
                % (size_spec["sub_min_px"], size_spec["sub_px"], sub_html_txt)
            )
        if lc.specs:
            copy_blk += '<div style="margin-top:4px;">%s</div>' % _specs_html(lc, size_spec["spec_px"], max_items=3)
        copy_blk += "</div>"
        stage = _product_stage_html(brief, 100, 488, 880, 620)
        left_foot = (
            _price_html(lc, 36, 23, 20)
            if lc.price
            else (
                '<div class="ad-domain" data-t="domain" style="font-size:22px;">%s</div>'
                % html.escape(lc.landing_domain)
                if lc.landing_domain
                else ""
            )
        )
        foot_bar = (
            '<div style="position:absolute;left:68px;right:68px;bottom:64px;display:flex;'
            'align-items:center;justify-content:space-between;gap:18px;z-index:8;">'
            '<div>%s</div><div>%s</div></div>'
            % (left_foot, _cta_html(lc, size_spec["cta_px"], pad="17px 38px"))
        )
        body_parts = [top_bar, copy_blk, stage, foot_bar]

    elif layout == "feed-story":
        # 1080x1920: STRICT top 269px (14%) and bottom 672px (35%) clear of text & CTA!
        # All copy + CTA inside y=276..704; floating product stage inside y=724..1224.
        top_bar = (
            '<div style="position:absolute;left:64px;right:64px;top:276px;display:flex;'
            'align-items:center;justify-content:space-between;gap:14px;">%s%s</div>'
            % (_brand_html(brief, size_spec["brand_px"]), _kicker_html(lc, size_spec["kicker_px"]))
        )
        copy_blk = (
            '<div style="position:absolute;left:64px;right:64px;top:344px;display:flex;'
            'flex-direction:column;gap:14px;">'
            '<div class="ad-headline sk-text sk-title" data-t="headline" data-role="headline" data-fit '
            'data-min="%d" data-lines="%d" style="font-size:%dpx;max-height:220px;">%s</div>'
            % (size_spec["hl_min_px"], size_spec["hl_lines"], size_spec["hl_px"], hl_html_txt)
        )
        if lc.subhead:
            copy_blk += (
                '<div class="ad-subhead sk-text" data-t="subhead" data-fit data-min="%d" '
                'data-lines="2" style="font-size:%dpx;max-height:92px;">%s</div>'
                % (size_spec["sub_min_px"], size_spec["sub_px"], sub_html_txt)
            )
        action_row = '<div style="display:flex;align-items:center;gap:16px;margin-top:4px;flex-wrap:wrap;">'
        action_row += _cta_html(lc, size_spec["cta_px"], pad="15px 36px")
        if lc.price:
            action_row += _price_html(lc, 34, 23, 21, compact=True)
        elif lc.landing_domain:
            action_row += '<div class="ad-domain" data-t="domain" style="font-size:22px;">%s</div>' % html.escape(
                lc.landing_domain
            )
        action_row += "</div>"
        copy_blk += action_row + "</div>"
        stage = _product_stage_html(brief, 84, 748, 912, 488)
        body_parts = [top_bar, copy_blk, stage]

    elif layout == "wide-split":
        # 1920x1080: golden-ratio 16:9 widescreen split (copy left 45%, floating hero right 55%)
        left_col = (
            '<div style="position:absolute;left:84px;top:76px;width:820px;bottom:76px;display:flex;'
            'flex-direction:column;justify-content:center;gap:24px;z-index:8;">'
            '<div style="display:flex;align-items:center;gap:14px;flex-wrap:wrap;">%s%s</div>'
            '<div class="ad-headline sk-text sk-title" data-t="headline" data-role="headline" data-fit '
            'data-min="%d" data-lines="%d" style="font-size:%dpx;max-height:316px;">%s</div>'
            % (
                _brand_html(brief, size_spec["brand_px"]),
                _kicker_html(lc, size_spec["kicker_px"]),
                size_spec["hl_min_px"],
                size_spec["hl_lines"],
                size_spec["hl_px"],
                hl_html_txt,
            )
        )
        if lc.subhead:
            left_col += (
                '<div class="ad-subhead sk-text" data-t="subhead" data-fit data-min="%d" '
                'data-lines="2" style="font-size:%dpx;max-height:106px;">%s</div>'
                % (size_spec["sub_min_px"], size_spec["sub_px"], sub_html_txt)
            )
        if lc.specs:
            left_col += _specs_html(lc, size_spec["spec_px"], max_items=3)
        action_row = '<div style="display:flex;align-items:center;gap:20px;flex-wrap:wrap;margin-top:6px;">'
        action_row += _cta_html(lc, size_spec["cta_px"], pad="18px 42px")
        if lc.price:
            action_row += _price_html(lc, 38, 25, 22)
        action_row += "</div>"
        left_col += action_row
        meta_bits = []
        if lc.landing_domain:
            meta_bits.append(
                '<span class="ad-domain" data-t="domain" style="font-size:23px;">%s</span>'
                % html.escape(lc.landing_domain)
            )
        if lc.price and lc.price.offer_terms:
            meta_bits.append(
                '<span class="ad-terms" data-t="terms" style="font-size:22px;">%s</span>'
                % html.escape(lc.price.offer_terms)
            )
        if meta_bits:
            left_col += '<div style="display:flex;align-items:center;gap:22px;flex-wrap:wrap;">%s</div>' % "".join(
                meta_bits
            )
        left_col += "</div>"
        stage = _product_stage_html(brief, 946, 118, 896, 844)
        body_parts = [left_col, stage]

    elif layout == "share-split":
        # 1200x630: link preview card; bottom-left 480x90 clear of text (y <= 536)
        left_col = (
            '<div style="position:absolute;left:52px;top:44px;width:548px;height:482px;display:flex;'
            'flex-direction:column;justify-content:center;gap:14px;z-index:8;">'
            '<div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap;">%s%s</div>'
            '<div class="ad-headline sk-text sk-title" data-t="headline" data-role="headline" data-fit '
            'data-min="%d" data-lines="%d" style="font-size:%dpx;max-height:196px;">%s</div>'
            % (
                _brand_html(brief, size_spec["brand_px"]),
                _kicker_html(lc, size_spec["kicker_px"]),
                size_spec["hl_min_px"],
                size_spec["hl_lines"],
                size_spec["hl_px"],
                hl_html_txt,
            )
        )
        if lc.subhead:
            left_col += (
                '<div class="ad-subhead sk-text" data-t="subhead" data-fit data-min="%d" '
                'data-lines="2" style="font-size:%dpx;max-height:66px;">%s</div>'
                % (size_spec["sub_min_px"], size_spec["sub_px"], sub_html_txt)
            )
        action_row = '<div style="display:flex;align-items:center;gap:14px;margin-top:4px;flex-wrap:wrap;">'
        action_row += _cta_html(lc, size_spec["cta_px"], pad="12px 28px")
        if lc.price:
            action_row += _price_html(lc, 26, 19, 18, compact=True)
        action_row += "</div>"
        left_col += action_row + "</div>"
        stage = _product_stage_html(brief, 622, 54, 528, 522)
        body_parts = [left_col, stage]

    elif layout == "display-mrec":
        # 300x250: compact display rectangle
        brand = (
            '<div style="position:absolute;left:12px;top:10px;max-width:130px;z-index:8;">%s</div>'
            % _brand_html(brief, size_spec["brand_px"])
        )
        stage = _product_stage_html(brief, 146, 10, 142, 114, compact=True)
        bottom = (
            '<div style="position:absolute;left:12px;right:12px;top:134px;bottom:10px;display:flex;'
            'flex-direction:column;justify-content:space-between;align-items:flex-start;z-index:8;">'
            '<div class="ad-headline sk-text sk-title" data-t="headline" data-role="headline" data-fit '
            'data-min="%d" data-lines="%d" style="font-size:%dpx;max-height:54px;">%s</div>'
            '<div>%s</div></div>'
            % (
                size_spec["hl_min_px"],
                size_spec["hl_lines"],
                size_spec["hl_px"],
                hl_html_txt,
                _cta_html(lc, size_spec["cta_px"], pad="7px 14px", show_arrow=True),
            )
        )
        body_parts = [brand, stage, bottom]

    elif layout == "display-leader":
        # 728x90: compact horizontal leaderboard
        stage = _product_stage_html(brief, 14, 8, 108, 74, compact=True)
        mid = (
            '<div style="position:absolute;left:134px;top:8px;width:416px;height:74px;display:flex;'
            'flex-direction:column;justify-content:center;align-items:flex-start;gap:4px;z-index:8;">'
            "%s"
            '<div class="ad-headline sk-text sk-title" data-t="headline" data-role="headline" data-fit '
            'data-min="%d" data-lines="1" style="font-size:%dpx;max-height:34px;width:412px;">%s</div>'
            "</div>"
            % (
                _brand_html(brief, size_spec["brand_px"]),
                size_spec["hl_min_px"],
                size_spec["hl_px"],
                hl_html_txt,
            )
        )
        right = (
            '<div style="position:absolute;right:14px;top:0;bottom:0;display:flex;align-items:center;z-index:8;">%s</div>'
            % _cta_html(lc, size_spec["cta_px"], pad="10px 20px", show_arrow=True)
        )
        body_parts = [stage, mid, right]

    else:
        raise ValueError("Unknown layout archetype: %s" % layout)

    canvas_body = (
        '<div class="mg-canvas%s" data-canvas data-ratio="%s" data-safe="%s" '
        'data-bg-hex="%s" data-min-font="%d" data-large-px="%d">'
        "%s%s"
        '<div class="ad-layer">%s</div>'
        "</div>"
        % (
            compact_cls,
            ratio_attr,
            safe_str,
            brief.palette["bg_audit"],
            int(size_spec["min_font_px"]),
            int(size_spec["large_px"]),
            _mesh_bg_html(brief.grain),
            _keepout_zones_html(size_spec),
            "".join(body_parts),
        )
    )

    css = "\n".join(
        [
            font_plan.css(),
            sk_layout.CJK_CSS,
            _palette_css_vars(brief, lc.lang, tokens, w, h),
            mesh_css,
            AD_CSS,
        ]
    )
    scripts = sk_layout.FIT_JS + "\n" + sk_layout.AUDIT_JS + "\n" + mesh_js
    sample = "AaBb09" + (hl_text[:8] if lc.lang in ("zh", "ja", "ko") else "")
    return sk_browser.page_html(
        canvas_body,
        css=css,
        lang=lc.lang,
        fonts=sk_browser.font_specs(font_plan, sample=sample),
        scripts=scripts,
        title="%s %s" % (brief.campaign_slug, size_spec["id"]),
    )


def build_contact_sheet_html(
    brief: BriefData,
    lang: str,
    records: list[dict],
    stage_dir: Path,
    tokens: dict,
    font_plan,
    mesh_css: str,
) -> str:
    order_priority = ["1920x1080", "1080x1350", "1080x1080", "1080x1920", "1200x630", "300x250", "728x90"]
    lang_recs = [r for r in records if r["language"] == lang]
    lang_recs.sort(key=lambda r: order_priority.index(r["size_id"]) if r["size_id"] in order_priority else 99)

    tiles: list[str] = []
    for idx, rec in enumerate(lang_recs):
        img_uri = (stage_dir / rec["file"]).resolve().as_uri()
        wide_cls = " cs-tile-wide" if (idx == 0 and len(lang_recs) >= 5 and len(lang_recs) <= 7) else ""
        badge = "PASS" if rec["status"] == "pass" else "FLAG"
        stat = "%.0fKB · %.1f%%" % (rec["kb"], rec["text_area_pct"])
        tiles.append(
            '<div class="cs-tile%s">'
            '<div class="cs-img-box"><img src="%s" alt="%s"></div>'
            '<div class="cs-cap">'
            '<span class="cs-cap-name">%s (%s)</span>'
            '<span class="cs-cap-stat">%s</span>'
            '<span class="cs-badge">%s</span>'
            "</div></div>"
            % (
                wide_cls,
                img_uri,
                html.escape(rec["name"]),
                html.escape(rec["size_id"]),
                html.escape(rec["ratio"]),
                html.escape(stat),
                badge,
            )
        )

    pal_label = brief.palette["label"].get("en", brief.palette_name)
    passed = sum(1 for r in lang_recs if r["status"] == "pass")
    board = (
        '<div class="cs-board" data-canvas data-ratio="wide">'
        "%s"
        '<div class="cs-content">'
        '<div class="cs-head">'
        '<div class="cs-title">%s — Mesh Gradient Static Ad Suite</div>'
        '<div class="cs-meta">'
        "<span>%s</span><span>·</span><span>LANG %s</span><span>·</span><span>%d/%d PASS</span>"
        "</div></div>"
        '<div class="cs-grid">%s</div>'
        "</div></div>"
        % (
            _mesh_bg_html(brief.grain),
            html.escape(brief.brand_name),
            html.escape(pal_label),
            html.escape(lang.upper()),
            passed,
            len(lang_recs),
            "".join(tiles),
        )
    )
    css = "\n".join(
        [
            font_plan.css(),
            sk_layout.CJK_CSS,
            _palette_css_vars(brief, lang, tokens, 1600, 1000),
            mesh_css,
            AD_CSS,
        ]
    )
    return sk_browser.page_html(
        board,
        css=css,
        lang=lang,
        fonts=sk_browser.font_specs(font_plan, sample="AaBb09"),
        scripts="",
        title="%s contact sheet (%s)" % (brief.campaign_slug, lang),
    )
