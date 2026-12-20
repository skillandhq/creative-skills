"""Pop Color Block (撞色快闪) promotional key-visual HTML/SVG builder and renderer.

Reuses Pop Color Block style tokens (assets/styles/pop-color-block.json),
assets/pop-color-block.css and assets/pop-color-block.js locally (no cross-Skill
references) and renders 16:9, 3:4, 9:16, 1:1 PNGs plus print-ready A4 (216x303 mm)
and A3 (303x426 mm) PDFs with 3 mm bleed and trim marks via headless Chrome/Edge.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

import sk_browser
import sk_fonts
import sk_layout
from texts import Copy

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
TOKENS = json.loads((ASSETS / "styles/pop-color-block.json").read_text(encoding="utf-8"))
BASE_CSS = (ASSETS / "pop-color-block.css").read_text(encoding="utf-8")
SALE_CSS = (ASSETS / "sale-pop.css").read_text(encoding="utf-8")
POP_JS = (ASSETS / "pop-color-block.js").read_text(encoding="utf-8")

FORMATS = {
    "banner-16x9": {
        "w": 1600, "h": 900, "cls": "fmt-16x9",
        "safe": "32 44 28 44", "file": "banner-16x9.png", "pdf": None,
    },
    "poster-3x4": {
        "w": 1080, "h": 1440, "cls": "fmt-3x4",
        "safe": "40 40 38 40", "file": "poster-3x4.png", "pdf": None,
    },
    "poster-9x16": {
        "w": 1080, "h": 1920, "cls": "fmt-9x16",
        "safe": "116 46 248 46", "file": "poster-9x16.png", "pdf": None,
    },
    "poster-1x1": {
        "w": 1080, "h": 1080, "cls": "fmt-1x1",
        "safe": "30 36 32 36", "file": "poster-1x1.png", "pdf": None,
    },
    "poster-a4": {
        "w": 1240, "h": 1740, "cls": "fmt-a4",
        "safe": "62 62 58 62", "file": "poster-a4-preview.png",
        "pdf": {"file": "poster-a4.pdf", "w_mm": 216, "h_mm": 303, "bleed_px": 17, "scale": 0.6580},
    },
    "poster-a3": {
        "w": 1240, "h": 1744, "cls": "fmt-a3",
        "safe": "62 62 58 62", "file": "poster-a3-preview.png",
        "pdf": {"file": "poster-a3.pdf", "w_mm": 303, "h_mm": 426, "bleed_px": 12, "scale": 0.9230},
    },
}
DEFAULT_FORMATS = ("banner-16x9", "poster-3x4", "poster-9x16", "poster-1x1", "poster-a4", "poster-a3")

READBACK_JS = r"""
(() => {
  const readback = async () => {
    const prices = [...document.querySelectorAll("[data-price]")].map(el => ({
      key: el.dataset.price,
      text: el.textContent.trim()
    }));
    const texts = [...document.querySelectorAll("[data-t]")].map(el => el.textContent.trim()).filter(Boolean);
    return { prices, texts };
  };
  readback.skName = "readback";
  window.skSteps.push(readback);
})();
"""


# ---------------------------------------------------------------- contrast & palette

def _lum(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    vals = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in vals]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast_ratio(fg: str, bg: str) -> float:
    l1, l2 = _lum(fg), _lum(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def resolve_palette(palette_name: str, brand_accent: str | None = None) -> tuple[dict, str | None]:
    """Return a copy of the palette dict, optionally applying a WCAG-checked brand_accent override."""
    pal = dict(TOKENS["palettes"][palette_name])
    note = None
    if brand_accent:
        cr_white = contrast_ratio("#FFFFFF", brand_accent)
        cr_ink = contrast_ratio("#111318", brand_accent)
        best_ink = "#FFFFFF" if cr_white >= cr_ink else "#111318"
        best_cr = max(cr_white, cr_ink)
        if best_cr >= 4.5:
            pal["primary"] = brand_accent
            pal["on_primary"] = best_ink
            note = "brand_accent %s applied to primary (contrast %.2f:1 with %s)." % (brand_accent, best_cr, best_ink)
        else:
            note = "brand_accent %s skipped (max contrast %.2f:1 < 4.5:1); kept palette primary %s." % (
                brand_accent, best_cr, pal["primary"])
    return pal, note


def check_palette_contrast(pal: dict, palette_name: str) -> list[dict]:
    pairs = [
        ("ink", "bg", 4.5),
        ("muted", "bg", 4.5),
        ("ink", "surface", 4.5),
        ("muted", "surface", 4.5),
        ("ink", "surface_alt", 4.5),
        ("on_primary", "primary", 4.5),
        ("on_flash", "flash", 4.5),
        ("on_pop", "pop", 4.5),
    ]
    results = []
    for fg_key, bg_key, need in pairs:
        ratio = round(contrast_ratio(pal[fg_key], pal[bg_key]), 2)
        if ratio < need:
            raise ValueError("Palette %s fails contrast for %s on %s (%.2f < %.1f)." % (
                palette_name, fg_key, bg_key, ratio, need))
        results.append({"pair": "%s/%s" % (fg_key, bg_key), "ratio": ratio, "min": need, "ok": True})
    return results


# ---------------------------------------------------------------- fonts

def font_needs_for(lang: str) -> list[sk_fonts.FontNeed]:
    spec = TOKENS["fonts"][lang]
    needs = []
    role_map = [
        ("pcb-display", "display", "display headlines and mega price numerals"),
        ("pcb-body", "body", "item names, subtitles and promo perks"),
        ("pcb-mono", "mono", "store pills, date tags, badges and fine print"),
    ]
    for css_key, role, purpose in role_map:
        entry = spec[role]
        needs.append(sk_fonts.FontNeed(
            css_key,
            entry["family"],
            tuple(entry["weights"]),
            purpose,
            entry["download"],
            tuple(entry.get("alternates") or ()),
        ))
    return needs


# ---------------------------------------------------------------- markup helpers

def accent_headline(title: str, lang: str) -> str:
    """Highlight one key promotional token (11·11, 12·12, discount or final word) in a flash block."""
    m = re.search(r"(11·11|12·12|\d+%|[\d.]+折)", title)
    if m:
        pre, mid, post = title[:m.start()], m.group(0), title[m.end():]
        return '%s<span class="sale-hl-accent">%s</span>%s' % (
            sk_layout.protect(pre), html.escape(mid), sk_layout.protect(post))
    if lang != "zh":
        words = title.split()
        if len(words) >= 2:
            return '%s <span class="sale-hl-accent">%s</span>' % (
                sk_layout.protect(" ".join(words[:-1])), html.escape(words[-1]))
    return sk_layout.protect(title)


def crop_marks_svg(w: int, h: int, bleed: int) -> str:
    """Four-corner trim marks inset by 3 mm bleed."""
    x0, y0, x1, y1 = bleed, bleed, w - bleed, h - bleed
    gap = 3
    lines = [
        (x0, 0, x0, y0 - gap), (0, y0, x0 - gap, y0),
        (x1, 0, x1, y0 - gap), (x1 + gap, y0, w, y0),
        (x0, y1 + gap, x0, h), (0, y1, x0 - gap, y1),
        (x1, y1 + gap, x1, h), (x1 + gap, y1, w, y1),
    ]
    body = "".join('<line x1="%d" y1="%d" x2="%d" y2="%d"/>' % ln for ln in lines)
    return '<svg class="crop-marks" viewBox="0 0 %d %d" aria-hidden="true">%s</svg>' % (w, h, body)


def palette_css(pal: dict, w: int, h: int) -> str:
    css_map = {
        "--pcb-w": "%dpx" % w,
        "--pcb-h": "%dpx" % h,
        "--pcb-bg": pal["bg"],
        "--pcb-bg-alt": pal["bg_alt"],
        "--pcb-primary": pal["primary"],
        "--pcb-on-primary": pal["on_primary"],
        "--pcb-flash": pal["flash"],
        "--pcb-on-flash": pal["on_flash"],
        "--pcb-pop": pal["pop"],
        "--pcb-on-pop": pal["on_pop"],
        "--pcb-ink": pal["ink"],
        "--pcb-muted": pal["muted"],
        "--pcb-border": pal["border"],
        "--pcb-shadow": pal["shadow"],
        "--pcb-surface": pal["surface"],
        "--pcb-surface-alt": pal["surface_alt"],
        "--pcb-stage-pad": pal["stage_pad"],
        "--pcb-line": pal["line"],
        "--pcb-grid-dot": pal["grid_dot"],
    }
    return ":root{" + ";".join("%s:%s" % (k, v) for k, v in css_map.items()) + "}"


def print_css(pdf_spec: dict | None) -> str:
    if not pdf_spec:
        return ""
    return (
        "@media print{"
        "@page{size:%dmm %dmm;margin:0}"
        "html,body{width:%dmm!important;height:%dmm!important;margin:0;padding:0;overflow:hidden;-webkit-print-color-adjust:exact;print-color-adjust:exact}"
        ".print-wrap{width:%dmm;height:%dmm;overflow:hidden;position:relative}"
        ".print-wrap>.sale-canvas{transform-origin:0 0;transform:scale(%.4f)}"
        "}"
    ) % (
        pdf_spec["w_mm"], pdf_spec["h_mm"],
        pdf_spec["w_mm"], pdf_spec["h_mm"],
        pdf_spec["w_mm"], pdf_spec["h_mm"],
        pdf_spec["scale"],
    )


def _item_card_html(v: dict, idx: int, pal: dict, horizontal: bool) -> str:
    alt = idx % 2 == 1
    card_bg = pal["surface_alt"] if alt else pal["surface"]
    use_flash = idx % 2 == 1
    badge_bg = pal["flash"] if use_flash else pal["primary"]
    cls = "sale-item-card" + (" is-alt" if alt else "") + (" is-flash-badge" if use_flash else "")

    was_html = ""
    if v["shows_was"] and v["was_full"]:
        was_html = '<span class="sale-item-was" data-t="was-%d" data-price="%s:was">%s %s</span>' % (
            idx, html.escape(v["id"]), html.escape(v["was_label"]), html.escape(v["was_full"]))
    limit_html = '<div class="sale-item-limit" data-t="lim-%d">%s</div>' % (idx, html.escape(v["limit"])) if v["limit"] else ""
    badge_html = '<div class="sale-item-badge" data-t="bdg-%d" data-bg-hex="%s">%s</div>' % (
        idx, badge_bg, html.escape(v["badge"]))
    name_html = '<div class="sale-item-name sk-text" data-t="nm-%d">%s</div>' % (idx, sk_layout.protect(v["name"]))
    now_html = '<span class="sale-item-now" data-t="pr-%d" data-price="%s:sale">%s</span>' % (
        idx, html.escape(v["id"]), html.escape(v["price_short"]))

    if horizontal:
        inner = (
            '<div class="sale-item-meta">%s%s%s</div>'
            '<div class="sale-item-price-row">%s%s</div>'
        ) % (badge_html, name_html, limit_html, now_html, was_html)
    else:
        inner = (
            '<div class="sale-item-top">%s%s</div>'
            '<div class="sale-item-bottom"><div class="sale-item-price-row">%s%s</div>%s</div>'
        ) % (badge_html, name_html, now_html, was_html, limit_html)
    return '<div class="%s" data-bg-hex="%s">%s</div>' % (cls, card_bg, inner)


def _perks_html(cp: Copy, pal: dict) -> str:
    boxes = []
    ss = cp.spend_save_line()
    cpline = cp.coupon_line()
    if ss:
        boxes.append(
            '<div class="sale-perk-box sale-perk-ss sk-text" data-t="perk-ss" data-bg-hex="%s"><span>%s</span></div>'
            % (pal["flash"], sk_layout.protect(ss))
        )
    if cpline:
        boxes.append(
            '<div class="sale-perk-box sale-perk-cp sk-text" data-t="perk-cp" data-bg-hex="%s"><span>%s</span></div>'
            % (pal["primary"], sk_layout.protect(cpline))
        )
    if not boxes:
        return ""
    return '<div class="sale-perks-row">' + "".join(boxes) + "</div>"


def build_format_html(campaign: dict, lang: str, pal: dict, fmt_key: str, plan: sk_fonts.FontPlan) -> str:
    spec = FORMATS[fmt_key]
    w, h = spec["w"], spec["h"]
    cp = Copy(campaign, lang)
    views = [cp.item_view(it) for it in campaign["items"]]
    hero_raw = next((it for it in campaign["items"] if it["id"] == campaign["hero_item"]), campaign["items"][0])
    hero = cp.item_view(hero_raw)

    others = [v for v in views if v["id"] != hero["id"]]
    if fmt_key == "banner-16x9":
        shown = others[:3] if others else [hero]
    elif fmt_key == "poster-1x1":
        shown = others[:2]
    else:
        shown = others[:3]

    title_sz = {
        "banner-16x9": 60 if lang == "zh" else 68,
        "poster-1x1": 58 if lang == "zh" else 66,
        "poster-3x4": 74 if lang == "zh" else 84,
        "poster-9x16": 76 if lang == "zh" else 86,
        "poster-a4": 82 if lang == "zh" else 92,
        "poster-a3": 82 if lang == "zh" else 92,
    }[fmt_key]
    title_min = 34 if fmt_key in ("banner-16x9", "poster-1x1") else 42
    title_h = int(title_sz * (2.65 if lang == "zh" else 2.45))

    topbar = (
        '<div class="sale-topbar">'
        '<div class="sale-store-pill" data-t="store" data-bg-hex="%s">%s</div>'
        '<div class="sale-date-pill" data-t="dates" data-bg-hex="%s">%s</div>'
        '</div>'
    ) % (pal["flash"], html.escape(campaign["store_name"]), pal["surface"], html.escape(cp.date_range()))

    tagline_html = ""
    if campaign["tagline"] and fmt_key != "poster-1x1":
        tagline_html = '<div class="sale-tagline sk-text" data-t="tagline">%s</div>' % sk_layout.protect(campaign["tagline"])

    hero_box = (
        '<div class="sale-hero-box" data-bg-hex="%s">'
        '<h1 class="sale-event-title sk-title" data-t="event" data-role="headline" data-fit data-min="%d" data-lines="2" '
        'style="font-size:%dpx;max-height:%dpx">%s</h1>'
        '%s'
        '</div>'
    ) % (pal["surface"], title_min, title_sz, title_h, accent_headline(campaign["event_name"], lang), tagline_html)

    kicker, burst_val = cp.hero_burst(hero_raw)
    burst_html = (
        '<div class="sale-burst-box" data-bg-hex="%s">'
        '<div class="sale-burst-kicker" data-t="burst-k">%s</div>'
        '<div class="sale-burst-big" data-t="burst-v">%s</div>'
        '</div>'
    ) % (pal["flash"], html.escape(kicker), html.escape(burst_val))

    hero_was = (
        '<span class="sale-hero-was" data-t="hero-was" data-price="%s:was">%s %s</span>'
        % (html.escape(hero["id"]), html.escape(hero["was_label"]), html.escape(hero["was_full"]))
        if hero["shows_was"] and hero["was_full"] else ""
    )
    hero_pill_text = "主推单品" if lang == "zh" else "HERO DEAL"
    hero_badge = '<div class="sale-hero-badge" data-t="hero-bdg" data-bg-hex="%s">%s</div>' % (
        pal["flash"], html.escape(hero_pill_text))
    hero_limit = '<div class="sale-hero-limit" data-t="hero-lim">%s</div>' % html.escape(hero["limit"]) if hero["limit"] else ""
    hero_tag = (
        '<div class="sale-hero-tag" data-bg-hex="%s">'
        '<div class="sale-hero-meta">%s<div class="sale-hero-name sk-text" data-t="hero-name">%s</div>%s</div>'
        '<div class="sale-hero-prices"><span class="sale-hero-now" data-t="hero-now" data-price="%s:sale">%s</span>%s</div>'
        '</div>'
    ) % (
        pal["pop"], hero_badge, sk_layout.protect(hero["name"]), hero_limit,
        html.escape(hero["id"]), html.escape(hero["price_short"]), hero_was,
    )
    offer_band = '<div class="sale-hero-offer">' + burst_html + hero_tag + "</div>"

    horizontal_cards = fmt_key in ("banner-16x9", "poster-9x16")
    cols = 1 if horizontal_cards else max(1, min(len(shown), 3))
    cards_html = "".join(_item_card_html(v, i, pal, horizontal_cards) for i, v in enumerate(shown))
    items_grid = ('<div class="sale-items-grid" style="--cols:%d">%s</div>' % (cols, cards_html)) if shown else ""

    perks = _perks_html(cp, pal)
    cta_pill = '<div class="sale-cta-pill" data-t="cta" data-bg-hex="%s">%s</div>' % (
        pal["pop"], html.escape(cp.cta_line()))
    fine_html = '<div class="sale-fine sk-text" data-t="fine" data-bg-hex="%s">%s</div>' % (
        pal["surface"], sk_layout.protect(cp.fine_print()))
    stripe = '<div class="sale-stripe-divider" aria-hidden="true"></div>'

    if fmt_key == "banner-16x9":
        geo = '<div class="pcb-geo-layer"><div class="sale-geo-left"></div><div class="sale-geo-corner"></div></div>'
        stage_body = (
            topbar
            + '<div class="banner-grid">'
            + '<div class="banner-left">' + hero_box + offer_band + cta_pill + "</div>"
            + '<div class="banner-right">' + stripe + items_grid + perks + "</div>"
            + "</div>"
            + fine_html
        )
    else:
        geo = '<div class="pcb-geo-layer"><div class="sale-geo-top"></div><div class="sale-geo-diag"></div></div>'
        stage_body = (
            topbar
            + hero_box
            + stripe
            + offer_band
            + items_grid
            + perks
            + '<div class="sale-footer">' + cta_pill + fine_html + "</div>"
        )

    marks = crop_marks_svg(w, h, spec["pdf"]["bleed_px"]) if spec["pdf"] else ""
    dark_cls = " is-dark" if pal.get("is_dark") else ""
    canvas_html = (
        '<div class="pcb-canvas sale-canvas %s%s" data-canvas data-safe="%s" data-bg-hex="%s">'
        '%s%s<div class="sale-stage">%s</div>'
        '</div>'
    ) % (spec["cls"], dark_cls, spec["safe"], pal["bg"], geo, marks, stage_body)
    if spec["pdf"]:
        canvas_html = '<div class="print-wrap">' + canvas_html + "</div>"

    css = "\n".join([
        plan.css(),
        sk_layout.CJK_CSS,
        palette_css(pal, w, h),
        BASE_CSS,
        SALE_CSS,
        print_css(spec["pdf"]),
    ])
    scripts = "\n".join([sk_layout.FIT_JS, sk_layout.AUDIT_JS, POP_JS, READBACK_JS])
    sample_chars = "Aa0123456789$¥£€%" + ("优惠折满减原价限时特惠" if lang == "zh" else "")
    return sk_browser.page_html(
        canvas_html,
        css=css,
        lang=lang,
        fonts=sk_browser.font_specs(plan, sample=sample_chars),
        scripts=scripts,
        title="%s — %s (%s)" % (campaign["store_name"], campaign["event_name"], fmt_key),
    )


def render_formats(
    campaign: dict,
    lang: str,
    pal: dict,
    formats: list[str],
    plan: sk_fonts.FontPlan,
    browser: sk_browser.Browser,
    stage: Path,
    *,
    keep_html: bool = False,
) -> tuple[dict, list[str], list[str]]:
    """Render each requested format, audit layout/WCAG contrast and read back every displayed price."""
    cp = Copy(campaign, lang)
    expected = {}
    for it in campaign["items"]:
        v = cp.item_view(it)
        expected[it["id"] + ":sale"] = v["price_short"]
        if v["shows_was"] and v["was_full"]:
            expected[it["id"] + ":was"] = "%s %s" % (v["was_label"], v["was_full"])

    html_dir = stage / ("html" if keep_html else "_tmp_html")
    html_dir.mkdir(parents=True, exist_ok=True)
    readback: dict = {}
    all_texts: list[str] = []
    layout_errors: list[str] = []

    for fmt_key in formats:
        spec = FORMATS[fmt_key]
        page_path = html_dir / ("%s.html" % fmt_key)
        page_path.write_text(build_format_html(campaign, lang, pal, fmt_key, plan), encoding="utf-8")

        report = browser.report(page_path, spec["w"], spec["h"])
        if not report.get("ready"):
            layout_errors.append("%s: page not ready (%s)" % (fmt_key, report.get("error") or "fonts did not load"))
            continue

        steps = report.get("steps") or {}
        audit = steps.get("audit") or {}
        issues = audit.get("issues", []) if isinstance(audit, dict) else []
        for iss in issues:
            other = " & %s" % iss["other"] if iss.get("other") else ""
            layout_errors.append("%s: %s (%s%s)" % (fmt_key, iss.get("kind"), iss.get("id"), other))
        for fitem in (steps.get("fit") or []):
            if not fitem.get("fits"):
                layout_errors.append("%s: title %s did not fit at %spx; shorten event_name" % (
                    fmt_key, fitem.get("id"), fitem.get("to")))

        pop = steps.get("pop") or {}
        c_issues = pop.get("contrastIssues") or []
        for ci in c_issues:
            layout_errors.append("%s: contrast %s (%.2f < %.1f)" % (
                fmt_key, ci.get("id"), ci.get("ratio", 0), ci.get("required", 4.5)))

        rb = steps.get("readback") or {}
        prices = rb.get("prices") or []
        all_texts.extend(rb.get("texts") or [])
        mismatches = []
        for p in prices:
            exp = expected.get(p["key"])
            if exp is None or p["text"] != exp:
                mismatches.append("%s got %r expected %r" % (p["key"], p["text"], exp))
        if mismatches:
            layout_errors.append("%s: price readback mismatch: %s" % (fmt_key, "; ".join(mismatches)))

        out_png = stage / spec["file"]
        browser.screenshot(page_path, out_png, spec["w"], spec["h"])
        if spec["pdf"]:
            browser.pdf(page_path, stage / spec["pdf"]["file"])

        readback[fmt_key] = {
            "width": spec["w"],
            "height": spec["h"],
            "price_count": len(prices),
            "prices_match": not mismatches,
            "layout_issues": len(issues),
            "contrast_issues": len(c_issues),
            "min_contrast": pop.get("minContrast"),
        }

    if not keep_html:
        for p in html_dir.glob("*"):
            p.unlink(missing_ok=True)
        html_dir.rmdir()
    return readback, all_texts, layout_errors
