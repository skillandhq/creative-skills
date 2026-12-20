"""Native 3:4 (1080x1440) and 4:5 (1080x1350) Marker Sketch carousel HTML/SVG builder & DOM auditor."""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True

import ms_doodles as doodles
import sk_browser
from sk_layout import CJK_CSS, FIT_JS, protect

HTML_LANG = {"en": "en", "zh": "zh-Hans", "ja": "ja", "ko": "ko"}
LATIN_UNIT = re.compile(r"(\d[\d,.]*)\s+(?=[A-Za-z%])")

RATIO_METRICS = {
    "3x4": {
        "w": 1080,
        "h": 1440,
        "pad_t": 50,
        "pad_x": 66,
        "pad_b": 46,
        "safe": "42 54 38 54",
        "gap": 34,
        "fig_w": 230,
        "fig_h": 254,
        "card_pad": 40,
    },
    "4x5": {
        "w": 1080,
        "h": 1350,
        "pad_t": 44,
        "pad_x": 66,
        "pad_b": 40,
        "safe": "38 54 34 54",
        "gap": 24,
        "fig_w": 202,
        "fig_h": 224,
        "card_pad": 32,
    },
}

BATCH_AUDIT_JS = r"""
(() => {
  const batchAudit = async () => {
    const out = {};
    const slides = document.querySelectorAll('.ms-slide[data-slide]');
    for (const slide of slides) {
      const num = slide.getAttribute('data-slide');
      const sr = slide.getBoundingClientRect();
      const safeParts = (slide.getAttribute('data-safe') || '44 54 40 54').trim().split(/\s+/).map(Number);
      const [st, sri, sb, sl] = safeParts.length === 4 ? safeParts : [44, 54, 40, 54];
      const safeRect = { l: sr.left + sl, t: sr.top + st, r: sr.right - sri, b: sr.bottom - sb };
      const keepouts = [
        { id: 'ig-counter-top-right', l: sr.right - 160, t: sr.top, r: sr.right, b: sr.top + 100 },
        { id: 'ig-badge-bottom-left', l: sr.left, t: sr.bottom - 120, r: sr.left + 120, b: sr.bottom }
      ];
      const issues = [];
      const boxes = {};
      const sizes = {};
      const nodes = Array.from(slide.querySelectorAll('[data-t]'));
      const rects = [];
      for (const el of nodes) {
        const id = el.getAttribute('data-t');
        const role = el.getAttribute('data-role') || 'body';
        const r = el.getBoundingClientRect();
        if (r.width <= 0 || r.height <= 0) continue;
        const rel = [
          Math.round(r.left - sr.left),
          Math.round(r.top - sr.top),
          Math.round(r.right - sr.left),
          Math.round(r.bottom - sr.top)
        ];
        boxes[id] = rel;
        const cs = getComputedStyle(el);
        const fs = Math.round(parseFloat(cs.fontSize || '0') * 10) / 10;
        sizes[id] = { role, px: fs };
        const minPx = Number(el.getAttribute('data-floor') || '0');
        if (minPx > 0 && fs < minPx - 0.5) {
          issues.push({ kind: 'font-below-floor', id, detail: fs + 'px < ' + minPx + 'px' });
        }
        if (r.left < safeRect.l - 2 || r.top < safeRect.t - 2 || r.right > safeRect.r + 2 || r.bottom > safeRect.b + 2) {
          issues.push({ kind: 'outside-safe', id, detail: rel.join(',') });
        }
        if (el.scrollHeight > el.clientHeight + 4 || el.scrollWidth > el.clientWidth + 4) {
          issues.push({ kind: 'clipped', id, detail: el.scrollWidth + 'x' + el.scrollHeight + ' > ' + el.clientWidth + 'x' + el.clientHeight });
        }
        for (const ko of keepouts) {
          const ox = Math.min(r.right, ko.r) - Math.max(r.left, ko.l);
          const oy = Math.min(r.bottom, ko.b) - Math.max(r.top, ko.t);
          if (ox > 4 && oy > 4) {
            issues.push({ kind: 'keepout-overlap', id, other: ko.id });
          }
        }
        rects.push({ id, el, r });
      }
      for (let i = 0; i < rects.length; i++) {
        for (let j = i + 1; j < rects.length; j++) {
          const a = rects[i], b = rects[j];
          if (a.el.contains(b.el) || b.el.contains(a.el)) continue;
          const ox = Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left);
          const oy = Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top);
          if (ox > 6 && oy > 6) {
            issues.push({ kind: 'text-overlap', id: a.id, other: b.id });
          }
        }
      }
      out[num] = { issues, boxes, sizes };
    }
    return out;
  };
  batchAudit.skName = 'batch_audit';
  (window.skSteps = window.skSteps || []).push(batchAudit);
})();
"""


def _keep(text: str, lang: str) -> str:
    if lang == "en":
        return LATIN_UNIT.sub("\\1\u00a0", html.escape(text))
    return protect(text)


def rich_text(text: str, lang: str, alt_hi: bool = False) -> str:
    """Turn *starred phrases* into slanted hand-drawn highlighter swipes."""
    cls = "ms-hi-alt" if alt_hi else "ms-hi"
    parts = re.split(r"(\*[^*]+\*)", text or "")
    out = []
    for part in parts:
        if part.startswith("*") and part.endswith("*") and len(part) > 2:
            out.append('<span class="%s">%s</span>' % (cls, _keep(part[1:-1], lang)))
        else:
            out.append(_keep(part, lang))
    return "".join(out)


def _font_vars(lang: str) -> str:
    cjk_key = "cjk_" + lang if lang in ("zh", "ja", "ko") else ""
    if cjk_key:
        marker_stack = f"'{cjk_key}', 'marker', 'body'"
        note_stack = f"'{cjk_key}', 'note', 'body'"
        body_stack = f"'body', '{cjk_key}'"
        cjk_stack = f"'{cjk_key}', 'body'"
    else:
        marker_stack = "'marker', 'body'"
        note_stack = "'note', 'body'"
        body_stack = "'body'"
        cjk_stack = "'marker', 'body'"
    return (
        f"--font-marker: {marker_stack};"
        f"--font-note: {note_stack};"
        f"--font-body: {body_stack};"
        f"--font-cjk: {cjk_stack};"
    )


def _palette_vars(pal: dict) -> str:
    return (
        f"--paper: {pal['paper']};"
        f"--dot: {pal['dot']};"
        f"--card: {pal['card']};"
        f"--ink: {pal['ink']};"
        f"--muted: {pal['muted']};"
        f"--accent: {pal['accent']};"
        f"--on-accent: {pal['on_accent']};"
        f"--highlight: {pal['highlight']};"
        f"--highlight-alt: {pal['highlight_alt']};"
        f"--sticky: {pal['sticky']};"
        f"--sticky-border: {pal['sticky_border']};"
        f"--sticky-ink: {pal['sticky_ink']};"
        f"--sticky-accent: {pal.get('sticky_accent', pal['accent'])};"
        f"--tape: {pal['tape']};"
        f"--coral: {pal['coral']};"
        f"--coral-wash: {pal['coral_wash']};"
        f"--wash: {pal['wash']};"
    )


def _extra_layout_css(ratio: str, pal: dict, lang: str) -> str:
    m = RATIO_METRICS[ratio]
    is_cjk = lang in ("zh", "ja", "ko")
    cov_title_sz = 68 if is_cjk else 88
    pt_title_sz = 56 if is_cjk else 70
    sub_sz = 35 if ratio == "3x4" else 32
    body_sz = 35 if ratio == "3x4" else 32
    if is_cjk:
        sub_sz = 32 if ratio == "3x4" else 30
        body_sz = 32 if ratio == "3x4" else 30

    return f"""
:root {{
  {_palette_vars(pal)}
  {_font_vars(lang)}
}}
.ms-slide {{
  width: {m['w']}px;
  height: {m['h']}px;
  padding: {m['pad_t']}px {m['pad_x']}px {m['pad_b']}px {m['pad_x']}px;
}}
.ms-cover-title {{
  font-size: {cov_title_sz}px;
  margin-top: {30 if ratio == '3x4' else 22}px;
  max-height: {280 if ratio == '3x4' else 245}px;
}}
.ms-cover-sub {{
  font-size: {sub_sz}px;
  margin-top: {18 if ratio == '3x4' else 14}px;
  max-height: {130 if ratio == '3x4' else 115}px;
}}
.ms-pt-title {{
  font-size: {pt_title_sz}px;
  margin-top: {28 if ratio == '3x4' else 20}px;
  max-height: {195 if ratio == '3x4' else 172}px;
}}
.ms-pt-body {{
  font-size: {body_sz}px;
  margin-top: {16 if ratio == '3x4' else 12}px;
}}
.ms-stage {{
  display: flex;
  flex-direction: column;
  justify-content: space-evenly;
  gap: {m['gap']}px;
  margin-top: {20 if ratio == '3x4' else 14}px;
  margin-bottom: {14 if ratio == '3x4' else 10}px;
  flex: 1 1 auto;
}}
.ms-card-pad {{
  padding: {m['card_pad']}px {m['card_pad'] + 4}px;
}}
.ms-cover-stage {{
  margin-top: {22 if ratio == '3x4' else 16}px;
  margin-bottom: {14 if ratio == '3x4' else 10}px;
  display: flex;
  flex-direction: column;
  justify-content: space-evenly;
  gap: {26 if ratio == '3x4' else 18}px;
  flex: 1 1 auto;
}}
.ms-cover-preview-list {{
  display: grid;
  grid-template-columns: 1fr;
  gap: {20 if ratio == '3x4' else 14}px;
}}
.ms-cover-preview-row {{
  display: flex;
  align-items: center;
  gap: 16px;
  font-size: {33 if ratio == '3x4' else 30}px;
  font-weight: 700;
  color: var(--ink);
  line-height: 1.3;
}}
.ms-mini-num {{
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 44px;
  height: 44px;
  border-radius: 50%;
  background: var(--highlight);
  border: 2.6px solid var(--ink);
  font-family: var(--font-marker);
  font-size: 28px;
  font-weight: 700;
  color: var(--ink);
  flex: 0 0 44px;
}}
.ms-cover-bottom {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
}}
.ms-sticky-row {{
  display: flex;
  align-items: center;
  gap: 18px;
}}
.ms-sticky-box {{
  flex: 1 1 auto;
  padding: {28 if ratio == '3x4' else 22}px 30px;
  transform: rotate(-0.7deg);
  border: 2.8px solid var(--ink);
}}
.ms-sticky-box-right {{
  transform: rotate(0.7deg);
}}
.ms-sticky-body {{
  font-size: {35 if ratio == '3x4' else 31}px;
  line-height: 1.44;
}}
.ms-compare-grid {{
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 26px;
}}
.ms-compare-col {{
  padding: {30 if ratio == '3x4' else 24}px 26px;
}}
.ms-compare-head {{
  display: flex;
  align-items: center;
  gap: 10px;
  font-family: var(--font-marker);
  font-size: {38 if not is_cjk else 33}px;
  font-weight: 700;
  margin-bottom: 18px;
}}
.ms-steps-col {{
  display: flex;
  flex-direction: column;
  gap: {16 if ratio == '3x4' else 11}px;
}}
.ms-step-row {{
  display: flex;
  align-items: center;
  gap: 18px;
  padding: {22 if ratio == '3x4' else 16}px 26px;
}}
.ms-step-title {{
  font-family: var(--font-marker);
  font-size: {38 if not is_cjk else 33}px;
  font-weight: 700;
  color: var(--ink);
  line-height: 1.2;
}}
.ms-step-detail {{
  font-size: {32 if ratio == '3x4' else 30}px;
  color: var(--muted);
  font-weight: 600;
  line-height: 1.32;
  margin-top: 3px;
}}
.ms-step-arrow-wrap {{
  display: flex;
  justify-content: center;
  margin: -6px 0;
}}
.ms-ann-list {{
  display: flex;
  flex-direction: column;
  gap: {18 if ratio == '3x4' else 13}px;
}}
.ms-ann-row {{
  display: flex;
  align-items: flex-start;
  gap: 16px;
  padding: {16 if ratio == '3x4' else 12}px 20px;
  border-radius: 12px;
  background: var(--wash);
  border: 2.2px solid var(--ink);
}}
.ms-ann-badge {{
  flex: 0 0 auto;
  min-width: 56px;
  height: 46px;
  padding: 0 12px;
  border-radius: 999px;
  background: var(--accent);
  color: var(--on-accent);
  font-family: var(--font-marker);
  font-size: 28px;
  font-weight: 700;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}}
.ms-ann-label {{
  font-size: {32 if ratio == '3x4' else 30}px;
  font-weight: 700;
  color: var(--ink);
  line-height: 1.25;
}}
.ms-ann-note {{
  font-size: {30 if ratio == '3x4' else 30}px;
  font-weight: 600;
  color: var(--muted);
  line-height: 1.32;
  margin-top: 4px;
}}
.ms-recap-list {{
  display: flex;
  flex-direction: column;
  gap: {18 if ratio == '3x4' else 12}px;
}}
.ms-recap-row {{
  display: flex;
  align-items: flex-start;
  gap: 14px;
  font-size: {32 if ratio == '3x4' else 30}px;
  font-weight: 700;
  color: var(--ink);
  line-height: 1.34;
}}
.ms-stamp-row {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
}}
"""


def _render_cover(brief: dict, pal: dict, ratio: str, seed: str) -> str:
    m = RATIO_METRICS[ratio]
    lang = brief["lang"]
    cov = brief["cover"]
    is_cjk = lang in ("zh", "ja", "ko")
    title_cls = "ms-title ms-title-cjk ms-cover-title sk-text sk-title" if is_cjk else "ms-title ms-cover-title sk-text sk-title"

    # Show all points when <= 5, otherwise 4 points + concise overflow line
    preview_rows = []
    shown = brief["points"] if len(brief["points"]) <= 5 else brief["points"][:4]
    for p in shown:
        plain = p["title"].replace("*", "")
        preview_rows.append(
            f'<div class="ms-cover-preview-row">'
            f'<span class="ms-mini-num">{p["number"]:02d}</span>'
            f'<span class="sk-text" data-t="cov-p{p["number"]}" data-role="body" data-floor="30">{_keep(plain, lang)}</span>'
            f"</div>"
        )
    if len(brief["points"]) > 5:
        extra = len(brief["points"]) - 4
        more_label = (
            f"+ {extra} more {'point' if extra == 1 else 'points'} & recap"
            if lang == "en"
            else (f"+ 其余 {extra} 个要点与总结" if lang == "zh" else f"+ {extra}")
        )
        preview_rows.append(
            f'<div class="ms-cover-preview-row" style="color:var(--accent)">'
            f'<span class="ms-mini-num">+</span>'
            f'<span class="sk-text" data-t="cov-more" data-role="label" data-floor="24">{_keep(more_label, lang)}</span>'
            f"</div>"
        )

    card_w = m["w"] - m["pad_x"] * 2
    card_h = 340 if ratio == "3x4" else 300
    card_svg = doodles.sketch_box_svg(card_w, card_h, pal["ink"], pal["wash"], (seed, "cov-card"), card_fill=pal["card"])
    fig_svg = doodles.draw_figure_svg(
        cov["figure"], pal["ink"], pal["accent"], pal["highlight"], pal["card"], (seed, "cov-fig"), m["fig_w"], m["fig_h"]
    )
    icon_svg = doodles.draw_icon_svg(cov["icon"], pal["ink"], pal["highlight_alt"], size=52)
    ul_svg = doodles.marker_underline_svg(240, pal["accent"], (seed, "cov-ul"))
    swipe_svg = doodles.swipe_arrow_svg(pal["accent"], (seed, "cov-sw"))
    bg_svg = doodles.page_doodle_accents_svg(m["w"], m["h"], pal["accent"], pal["highlight"], pal["dot"], (seed, 1))

    hook_txt = cov["hook_note"] or (
        "%d points + 1 recap" % len(brief["points"])
        if lang == "en"
        else ("%d 个要点 + 末页总结" % len(brief["points"]) if lang == "zh" else "%d points" % len(brief["points"]))
    )

    return f"""
<section class="ms-slide" data-slide="1" data-safe="{m['safe']}">
  {bg_svg}
  <div class="ms-layer">
    <div class="ms-header">
      <div class="ms-eyebrow-wrap">
        {icon_svg}
        <span class="ms-pill sk-text" data-t="cov-eyebrow" data-role="label" data-floor="24">{_keep(cov['eyebrow'], lang)}</span>
      </div>
    </div>

    <h1 class="{title_cls}" data-t="cov-title" data-role="headline" data-floor="50" data-fit data-min="52" data-lines="3">{rich_text(cov['title'], lang)}</h1>
    <div style="margin-top:4px">{ul_svg}</div>
    <p class="ms-sub ms-cover-sub sk-text" data-t="cov-sub" data-role="body" data-floor="30" data-fit data-min="30" data-lines="3">{_keep(cov['subtitle'], lang)}</p>

    <div class="ms-cover-stage">
      <div class="ms-sketch-card ms-card-pad">
        {card_svg}
        <div class="ms-card-inner ms-cover-preview-list">
          {''.join(preview_rows)}
        </div>
      </div>

      <div class="ms-cover-bottom">
        <div style="flex:0 0 auto">{fig_svg}</div>
        <div style="flex:0 0 auto">{doodles.marker_arrow_svg(72, 46, pal['accent'], (seed, 'cov-arr'), 'curved-right')}</div>
        <div class="ms-sticky ms-sticky-box ms-sticky-box-right">
          <div class="ms-sticky-tape"></div>
          <div class="ms-sticky-label sk-text" data-t="cov-note-lbl" data-role="label" data-floor="24">{_keep(brief['series'], lang)}</div>
          <div class="ms-note-text ms-sticky-body sk-text" data-t="cov-hook" data-role="sticky" data-floor="28" data-fit data-min="28" data-lines="3">{_keep(hook_txt, lang)}</div>
        </div>
      </div>
    </div>

    <div class="ms-footer">
      <span class="ms-handle sk-text" data-t="cov-handle" data-role="label" data-floor="24">{html.escape(brief['handle'])}</span>
      <span class="ms-swipe sk-text" data-t="cov-swipe" data-role="label" data-floor="24">{_keep(brief['ui']['swipe'], lang)} {swipe_svg}</span>
    </div>
  </div>
</section>
"""


def _render_point(brief: dict, point: dict, slide_no: int, pal: dict, ratio: str, seed: str) -> str:
    m = RATIO_METRICS[ratio]
    lang = brief["lang"]
    is_cjk = lang in ("zh", "ja", "ko")
    title_cls = "ms-title ms-title-cjk ms-pt-title sk-text sk-title" if is_cjk else "ms-title ms-pt-title sk-text sk-title"
    p_prefix = f"p{slide_no}"

    badge_svg = doodles.step_badge_svg(pal["accent"], pal["ink"], (seed, slide_no))
    icon_svg = doodles.draw_icon_svg(point["icon"], pal["ink"], pal["highlight_alt"], size=52)
    bg_svg = doodles.page_doodle_accents_svg(m["w"], m["h"], pal["accent"], pal["highlight"], pal["dot"], (seed, slide_no))
    swipe_svg = doodles.swipe_arrow_svg(pal["accent"], (seed, slide_no))
    card_w = m["w"] - m["pad_x"] * 2
    fig_svg = doodles.draw_figure_svg(
        point["figure"], pal["ink"], pal["accent"], pal["highlight"], pal["card"], (seed, slide_no, "fig"), m["fig_w"], m["fig_h"]
    )

    layout = point["layout"]
    stage_html = ""

    if layout == "compare-notes":
        col_w = (card_w - 24) / 2
        avoid_svg = doodles.sketch_box_svg(
            col_w, 330, pal["ink"], pal["coral_wash"], (seed, slide_no, "av"), card_fill=pal["card"], dashed=True, border_color=pal["coral"]
        )
        prefer_svg = doodles.sketch_box_svg(
            col_w, 330, pal["ink"], pal["wash"], (seed, slide_no, "pr"), card_fill=pal["card"], border_color=pal["accent"]
        )
        av_lis = "".join(
            f'<li class="ms-bullet-item">{doodles.marker_cross_svg(pal["coral"], (seed, slide_no, "x", i))}'
            f'<span class="ms-body sk-text" style="font-size:{31 if ratio=="3x4" else 30}px" data-t="{p_prefix}-av{i}" data-role="body" data-floor="30">{_keep(txt, lang)}</span></li>'
            for i, txt in enumerate(point["avoid_items"])
        )
        pr_lis = "".join(
            f'<li class="ms-bullet-item">{doodles.marker_check_svg(pal["accent"], (seed, slide_no, "c", i))}'
            f'<span class="ms-body sk-text" style="font-size:{31 if ratio=="3x4" else 30}px" data-t="{p_prefix}-pr{i}" data-role="body" data-floor="30">{_keep(txt, lang)}</span></li>'
            for i, txt in enumerate(point["prefer_items"])
        )
        stage_html = f"""
        <div class="ms-compare-grid">
          <div class="ms-sketch-card ms-compare-col">
            {avoid_svg}
            <div class="ms-card-inner">
              <div class="ms-compare-head" style="color:var(--coral)">
                {doodles.marker_cross_svg(pal['coral'], (seed, slide_no, 'hx'))}
                <span class="sk-text" data-t="{p_prefix}-avlbl" data-role="label" data-floor="26">{_keep(point['avoid_label'], lang)}</span>
              </div>
              <ul class="ms-bullet-list">{av_lis}</ul>
            </div>
          </div>
          <div class="ms-sketch-card ms-compare-col">
            {prefer_svg}
            <div class="ms-card-inner">
              <div class="ms-compare-head" style="color:var(--accent)">
                {doodles.marker_check_svg(pal['accent'], (seed, slide_no, 'hc'))}
                <span class="sk-text" data-t="{p_prefix}-prlbl" data-role="label" data-floor="26">{_keep(point['prefer_label'], lang)}</span>
              </div>
              <ul class="ms-bullet-list">{pr_lis}</ul>
            </div>
          </div>
        </div>
        """

    elif layout == "sketch-steps":
        rows = []
        for s_idx, st in enumerate(point["steps"]):
            st_svg = doodles.sketch_box_svg(card_w, 122, pal["ink"], pal["wash"] if s_idx % 2 == 0 else pal["highlight_alt"], (seed, slide_no, "st", s_idx), card_fill=pal["card"])
            st_icon = doodles.draw_icon_svg(st["icon"], pal["ink"], pal["highlight"], size=52)
            rows.append(
                f'<div class="ms-sketch-card ms-step-row">{st_svg}'
                f'<div class="ms-card-inner" style="display:flex;align-items:center;gap:18px;width:100%">'
                f'<span class="ms-mini-num">{s_idx + 1}</span>'
                f'<div style="flex:0 0 auto">{st_icon}</div>'
                f'<div style="flex:1 1 auto">'
                f'<div class="ms-step-title sk-text" data-t="{p_prefix}-st{s_idx}t" data-role="body" data-floor="30">{_keep(st["title"], lang)}</div>'
                f'<div class="ms-step-detail sk-text" data-t="{p_prefix}-st{s_idx}d" data-role="body" data-floor="28">{_keep(st["detail"], lang)}</div>'
                f"</div></div></div>"
            )
            if s_idx < len(point["steps"]) - 1:
                rows.append(
                    f'<div class="ms-step-arrow-wrap">{doodles.marker_arrow_svg(36, 36, pal["accent"], (seed, slide_no, "sa", s_idx), "down")}</div>'
                )
        stage_html = f'<div class="ms-steps-col">{"".join(rows)}</div>'

    elif layout == "annotated-card":
        ann_rows = []
        for a_idx, an in enumerate(point["annotations"]):
            ann_rows.append(
                f'<div class="ms-ann-row">'
                f'<span class="ms-ann-badge">{html.escape(an["badge"])}</span>'
                f'<div style="flex:1 1 auto">'
                f'<div class="ms-ann-label sk-text" data-t="{p_prefix}-an{a_idx}l" data-role="body" data-floor="28">{_keep(an["label"], lang)}</div>'
                f'<div class="ms-ann-note sk-text" data-t="{p_prefix}-an{a_idx}n" data-role="body" data-floor="26">{_keep(an["note"], lang)}</div>'
                f"</div></div>"
            )
        box_svg = doodles.sketch_box_svg(card_w, 420, pal["ink"], pal["wash"], (seed, slide_no, "ann"), card_fill=pal["card"])
        hdr = (
            f'<div class="ms-sticky-label sk-text" style="margin-bottom:14px" data-t="{p_prefix}-ct" data-role="label" data-floor="26">{_keep(point["card_title"], lang)}</div>'
            if point["card_title"]
            else ""
        )
        stage_html = f"""
        <div class="ms-sketch-card ms-card-pad">
          {box_svg}
          <div class="ms-card-inner">
            {hdr}
            <div class="ms-ann-list">{"".join(ann_rows)}</div>
          </div>
        </div>
        """

    else:  # sticky-callout
        box_svg = doodles.sketch_box_svg(card_w, 320, pal["ink"], pal["wash"], (seed, slide_no, "main"), card_fill=pal["card"])
        bul_lis = "".join(
            f'<li class="ms-bullet-item">{doodles.marker_check_svg(pal["accent"], (seed, slide_no, "b", i))}'
            f'<span class="ms-body sk-text" style="font-size:{32 if ratio=="3x4" else 30}px" data-t="{p_prefix}-b{i}" data-role="body" data-floor="30">{_keep(txt, lang)}</span></li>'
            for i, txt in enumerate(point["bullets"])
        )
        stamp_html = (
            f'<div style="flex:0 0 auto">{doodles.marker_oval_stamp_svg(point["circle_word"], pal["accent"], pal["ink"], pal["highlight_alt"], (seed, slide_no))}</div>'
            if point["circle_word"]
            else ""
        )
        stage_html = f"""
        <div class="ms-sketch-card ms-card-pad">
          {box_svg}
          <div class="ms-card-inner">
            <div class="ms-stamp-row" style="margin-bottom:{18 if bul_lis else 0}px">
              <p class="ms-body sk-text" style="font-size:{34 if ratio=='3x4' else 32}px;flex:1 1 auto" data-t="{p_prefix}-body" data-role="body" data-floor="30" data-fit data-min="30" data-lines="5">{rich_text(point['body'], lang, alt_hi=True)}</p>
              {stamp_html}
            </div>
            {f'<ul class="ms-bullet-list">{bul_lis}</ul>' if bul_lis else ''}
          </div>
        </div>
        """

    # Top body line for non-sticky-callout layouts
    top_body = ""
    if layout != "sticky-callout":
        top_body = f'<p class="ms-body ms-pt-body sk-text" data-t="{p_prefix}-body" data-role="body" data-floor="30" data-fit data-min="30" data-lines="3">{rich_text(point["body"], lang, alt_hi=True)}</p>'

    # Sticky note + stick figure bottom band
    sticky_band = ""
    if point["sticky_note"]:
        sticky_band = f"""
        <div class="ms-sticky-row">
          <div style="flex:0 0 auto">{fig_svg}</div>
          <div style="flex:0 0 auto">{doodles.marker_arrow_svg(66, 42, pal['accent'], (seed, slide_no, 'arr'), 'curved-right')}</div>
          <div class="ms-sticky ms-sticky-box">
            <div class="ms-sticky-tape"></div>
            <div class="ms-sticky-label sk-text" data-t="{p_prefix}-slbl" data-role="label" data-floor="24">{_keep(point['sticky_label'], lang)}</div>
            <div class="ms-note-text ms-sticky-body sk-text" data-t="{p_prefix}-snote" data-role="sticky" data-floor="28" data-fit data-min="28" data-lines="4">{_keep(point['sticky_note'], lang)}</div>
          </div>
        </div>
        """
    else:
        sticky_band = f'<div class="ms-sticky-row" style="justify-content:flex-end"><div style="flex:0 0 auto">{fig_svg}</div></div>'

    return f"""
<section class="ms-slide" data-slide="{slide_no}" data-safe="{m['safe']}">
  {bg_svg}
  <div class="ms-layer">
    <div class="ms-header">
      <div class="ms-eyebrow-wrap">
        <span class="ms-step-badge">{badge_svg}<span class="ms-step-num">{point['number']:02d}</span></span>
        <span class="ms-pill sk-text" data-t="{p_prefix}-tag" data-role="label" data-floor="24">{_keep(point['tag'], lang)}</span>
        {icon_svg}
      </div>
    </div>

    <h2 class="{title_cls}" data-t="{p_prefix}-title" data-role="headline" data-floor="50" data-fit data-min="50" data-lines="2">{rich_text(point['title'], lang)}</h2>
    {top_body}

    <div class="ms-stage">
      {stage_html}
      {sticky_band}
    </div>

    <div class="ms-footer">
      <span class="ms-handle sk-text" data-t="{p_prefix}-handle" data-role="label" data-floor="24">{html.escape(brief['handle'])}</span>
      <span class="ms-swipe sk-text" data-t="{p_prefix}-swipe" data-role="label" data-floor="24">{_keep(brief['ui']['swipe'], lang)} {swipe_svg}</span>
    </div>
  </div>
</section>
"""


def _render_summary(brief: dict, slide_no: int, pal: dict, ratio: str, seed: str) -> str:
    m = RATIO_METRICS[ratio]
    lang = brief["lang"]
    sm = brief["summary"]
    is_cjk = lang in ("zh", "ja", "ko")
    title_cls = "ms-title ms-title-cjk ms-pt-title sk-text sk-title" if is_cjk else "ms-title ms-pt-title sk-text sk-title"
    card_w = m["w"] - m["pad_x"] * 2

    # Keep recap list clean even on extended 10+ point carousels by showing up to 7 concise lines
    items = sm["items"][:7]
    item_font = 31 if (ratio == "3x4" and len(items) <= 5) else 30
    recap_rows = "".join(
        f'<div class="ms-recap-row" style="font-size:{item_font}px">'
        f'{doodles.marker_check_svg(pal["accent"], (seed, "sum", i))}'
        f'<span class="sk-text" data-t="sum-i{i}" data-role="body" data-floor="30">{_keep(txt, lang)}</span>'
        f"</div>"
        for i, txt in enumerate(items)
    )
    box_svg = doodles.sketch_box_svg(card_w, 460, pal["ink"], pal["wash"], (seed, "sum-box"), card_fill=pal["card"])
    fig_svg = doodles.draw_figure_svg(
        sm["figure"], pal["ink"], pal["accent"], pal["highlight"], pal["card"], (seed, "sum-fig"), m["fig_w"], m["fig_h"]
    )
    icon_svg = doodles.draw_icon_svg("bookmark", pal["ink"], pal["highlight_alt"], size=52)
    ul_svg = doodles.marker_underline_svg(220, pal["accent"], (seed, "sum-ul"))
    bg_svg = doodles.page_doodle_accents_svg(m["w"], m["h"], pal["accent"], pal["highlight"], pal["dot"], (seed, slide_no))

    detail_html = (
        f'<div class="ms-body sk-text" style="font-size:28px;color:var(--sticky-ink);margin-top:14px;opacity:0.9" data-t="sum-ctad" data-role="sticky" data-floor="28">{_keep(sm["cta_detail"], lang)}</div>'
        if sm["cta_detail"]
        else ""
    )

    return f"""
<section class="ms-slide" data-slide="{slide_no}" data-safe="{m['safe']}">
  {bg_svg}
  <div class="ms-layer">
    <div class="ms-header">
      <div class="ms-eyebrow-wrap">
        {icon_svg}
        <span class="ms-pill sk-text" data-t="sum-eyebrow" data-role="label" data-floor="24">{_keep(sm['eyebrow'], lang)}</span>
      </div>
    </div>

    <h2 class="{title_cls}" data-t="sum-title" data-role="headline" data-floor="50" data-fit data-min="50" data-lines="2">{rich_text(sm['title'], lang)}</h2>
    <div style="margin-top:4px">{ul_svg}</div>

    <div class="ms-stage">
      <div class="ms-sketch-card ms-card-pad">
        {box_svg}
        <div class="ms-card-inner ms-recap-list">
          {recap_rows}
        </div>
      </div>

      <div class="ms-sticky-row">
        <div class="ms-sticky ms-sticky-box">
          <div class="ms-sticky-tape"></div>
          <div class="ms-sticky-label sk-text" data-t="sum-ctalbl" data-role="label" data-floor="24">{_keep(sm['cta_label'], lang)}</div>
          <div class="ms-note-text ms-sticky-body sk-text" data-t="sum-ctat" data-role="sticky" data-floor="28" data-fit data-min="28" data-lines="3">{_keep(sm['cta_title'], lang)}</div>
          {detail_html}
        </div>
        <div style="flex:0 0 auto">{fig_svg}</div>
      </div>
    </div>

    <div class="ms-footer">
      <span class="ms-handle sk-text" data-t="sum-handle" data-role="label" data-floor="24">{html.escape(brief['handle'])}</span>
      <span class="ms-handle sk-text" data-t="sum-series" data-role="label" data-floor="24">{_keep(brief['series'], lang)}</span>
    </div>
  </div>
</section>
"""


def build_batch_html(
    brief: dict,
    palette: dict,
    ratio: str,
    slide_indices: list[int],
    font_plan,
    skill_dir: Path,
    seed: str,
) -> str:
    """Build a vertical HTML strip containing the requested 1-based slide numbers."""
    base_css = (skill_dir / "assets" / "marker-sketch.css").read_text(encoding="utf-8")
    extra_css = _extra_layout_css(ratio, palette, brief["lang"])
    full_css = font_plan.css() + "\n" + CJK_CSS + "\n" + base_css + "\n" + extra_css

    total = brief["total_slides"]
    sections = []
    for num in slide_indices:
        if num == 1:
            sections.append(_render_cover(brief, palette, ratio, seed))
        elif num == total:
            sections.append(_render_summary(brief, num, palette, ratio, seed))
        else:
            point = brief["points"][num - 2]
            sections.append(_render_point(brief, point, num, palette, ratio, seed))

    body = '<div class="sk-strip">' + "\n".join(sections) + "</div>"
    return sk_browser.page_html(
        body,
        css=full_css,
        lang=HTML_LANG.get(brief["lang"], "en"),
        fonts=sk_browser.font_specs(font_plan),
        scripts=FIT_JS + "\n" + BATCH_AUDIT_JS,
    )
