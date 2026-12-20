"""Mid-Century Poster feature article headers: flat geometric SVG motifs, multi-canvas HTML, layout audit, PNG crops.

Used by render.py after licence authorization. Visual rules: references/style-spec.md.
"""

from __future__ import annotations

import html
import json
from pathlib import Path

import sk_layout

ASSETS = Path(__file__).resolve().parents[1] / "assets"

# kind: (width, height, scale, safe "t r b l", centre-square x1 x2 or None, min text px)
KINDS = {
    "cover-wide": (900, 383, 2, "16 20 16 20", (258, 641), 9),
    "cover-square": (900, 900, 1, "44 48 44 48", None, 13),
    "note": (1280, 670, 1, "38 44 38 44", None, 13),
    "naver": (1080, 720, 1, "36 44 36 44", (180, 900), 12),
    "quote": (1080, 720, 1, "44 56 44 56", None, 13),
}
KIND_CLASS = {
    "cover-wide": "cw",
    "cover-square": "cs",
    "note": "nt",
    "naver": "nv",
    "quote": "q",
}


def esc(text) -> str:
    return html.escape(str(text or ""), quote=True)


def t(cls: str, key: str, inner: str, *, fit: tuple | None = None, data_key: bool = False) -> str:
    """One audited text element. fit = (min_px, max_lines); max_lines 0 checks box height only."""
    attrs = [
        'class="%s sk-text%s"' % (cls, " sk-title" if cls.startswith("title") else ""),
        'data-t="%s"' % key,
    ]
    if fit:
        attrs += ["data-fit", 'data-min="%s"' % fit[0], 'data-lines="%s"' % fit[1]]
    if data_key:
        attrs.append("data-key")
    return "<div %s>%s</div>" % (" ".join(attrs), inner)


def deco(cls: str, inner: str = "", keepout: bool = False) -> str:
    ko = " data-keepout" if keepout else ""
    return '<div class="%s"%s aria-hidden="true">%s</div>' % (cls, ko, inner)


def stripe_html(cls: str = "top-stripe") -> str:
    return deco(
        "stripe " + cls,
        '<span class="s1"></span><span class="s2"></span><span class="s3"></span>',
    )


def bars_html() -> str:
    return deco("bars", '<span class="b1"></span><span class="b2"></span><span class="b3"></span>')


def keep_tail(text: str, tail: str = "") -> str:
    """Protect CJK punctuation and keep the last two CJK characters together to prevent single-char orphans."""
    cut = len(text)
    while cut > 0 and text[cut - 1] in sk_layout.NO_START:
        cut -= 1
    count = 0
    while cut > 0 and count < 2 and sk_layout._is_cjk(text[cut - 1]):
        cut -= 1
        count += 1
    if count < 2:
        return sk_layout.protect(text) + tail
    return '%s<span class="sk-nb">%s%s</span>' % (
        sk_layout.protect(text[:cut]),
        html.escape(text[cut:]),
        tail,
    )


def title_markup(text: str) -> str:
    """Respect explicit line breaks from the brief; balance each line individually."""
    parts = [p.strip() for p in text.split("\n") if p.strip()]
    if len(parts) == 1:
        return keep_tail(parts[0])
    return "".join('<span class="ln">%s</span>' % keep_tail(p) for p in parts)


def deck_markup(text: str) -> str:
    return keep_tail(text.strip())


QUOTE_SVG = (
    '<svg viewBox="0 0 112 64" width="112" height="64">'
    '<circle cx="24" cy="40" r="20" fill="var(--primary)"/>'
    '<path d="M4 40 A36 36 0 0 1 40 4 L40 16 A24 24 0 0 0 16 40 Z" fill="var(--ink)"/>'
    '<circle cx="80" cy="40" r="20" fill="var(--secondary)"/>'
    '<path d="M60 40 A36 36 0 0 1 96 4 L96 16 A24 24 0 0 0 72 40 Z" fill="var(--ink)"/>'
    "</svg>"
)


# ---------------------------------------------------------------- mid-century SVG motifs

def _svg_wrap(vb: str, inner: str) -> str:
    return '<svg viewBox="%s" preserveAspectRatio="xMidYMid slice">%s</svg>' % (vb, inner)


def motif_panel(motif: str, slot: str) -> str:
    """Flat geometric mid-century poster composition for a given motif and slot shape."""
    if slot in ("note-panel", "wide-side", "quote-band"):
        if motif == "arch":
            inner = (
                '<rect width="400" height="560" fill="var(--surface)"/>'
                '<path d="M56 560 L56 230 A144 144 0 0 1 344 230 L344 560 Z" fill="var(--primary)"/>'
                '<path d="M126 560 L126 300 A74 74 0 0 1 274 300 L274 560 Z" fill="var(--paper)"/>'
                '<circle cx="200" cy="118" r="64" fill="var(--secondary)" class="overprint"/>'
                '<rect x="56" y="420" width="288" height="34" fill="var(--tertiary)" class="overprint"/>'
                '<circle cx="200" cy="300" r="28" fill="var(--ink)"/>'
                '<rect x="56" y="54" width="92" height="14" fill="var(--ink)"/>'
                '<circle cx="322" cy="72" r="22" fill="var(--tertiary)"/>'
            )
        elif motif == "sunburst":
            inner = (
                '<rect width="400" height="560" fill="var(--surface)"/>'
                '<path d="M0 310 L400 310 L400 560 L0 560 Z" fill="var(--tertiary)"/>'
                '<path d="M50 310 A150 150 0 0 1 350 310 Z" fill="var(--secondary)"/>'
                '<path d="M112 310 A88 88 0 0 1 288 310 Z" fill="var(--primary)" class="overprint"/>'
                '<rect x="192" y="48" width="16" height="72" fill="var(--ink)"/>'
                '<rect x="192" y="48" width="16" height="72" fill="var(--ink)" transform="rotate(32 200 310)"/>'
                '<rect x="192" y="48" width="16" height="72" fill="var(--ink)" transform="rotate(-32 200 310)"/>'
                '<rect x="192" y="48" width="16" height="72" fill="var(--ink)" transform="rotate(64 200 310)"/>'
                '<rect x="192" y="48" width="16" height="72" fill="var(--ink)" transform="rotate(-64 200 310)"/>'
                '<rect x="56" y="366" width="288" height="22" fill="var(--paper)"/>'
                '<rect x="96" y="416" width="208" height="22" fill="var(--secondary)"/>'
                '<circle cx="200" cy="488" r="24" fill="var(--primary)"/>'
            )
        elif motif == "blocks":
            inner = (
                '<rect width="400" height="560" fill="var(--surface)"/>'
                '<rect x="44" y="44" width="156" height="220" fill="var(--primary)"/>'
                '<rect x="200" y="132" width="156" height="220" fill="var(--secondary)" class="overprint"/>'
                '<rect x="96" y="296" width="208" height="220" fill="var(--tertiary)" class="overprint"/>'
                '<circle cx="278" cy="96" r="46" fill="var(--ink)"/>'
                '<polygon points="44,516 184,516 44,376" fill="var(--paper)"/>'
                '<circle cx="122" cy="154" r="32" fill="var(--paper)"/>'
                '<rect x="230" y="438" width="126" height="22" fill="var(--ink)"/>'
            )
        else:  # orbit
            inner = (
                '<rect width="400" height="560" fill="var(--surface)"/>'
                '<circle cx="200" cy="280" r="146" fill="none" stroke="var(--ink)" stroke-width="10"/>'
                '<circle cx="200" cy="280" r="96" fill="var(--secondary)"/>'
                '<circle cx="264" cy="212" r="58" fill="var(--primary)" class="overprint"/>'
                '<circle cx="122" cy="364" r="48" fill="var(--tertiary)" class="overprint"/>'
                '<line x1="40" y1="280" x2="360" y2="280" stroke="var(--ink)" stroke-width="6"/>'
                '<line x1="200" y1="68" x2="200" y2="492" stroke="var(--ink)" stroke-width="6"/>'
                '<circle cx="200" cy="280" r="20" fill="var(--paper)"/>'
                '<circle cx="318" cy="112" r="18" fill="var(--ink)"/>'
            )
        return _svg_wrap("0 0 400 560", inner)

    if slot == "square-corner":
        if motif == "arch":
            inner = (
                '<rect width="260" height="220" fill="var(--surface)"/>'
                '<path d="M36 220 L36 112 A94 94 0 0 1 224 112 L224 220 Z" fill="var(--primary)"/>'
                '<path d="M84 220 L84 140 A46 46 0 0 1 176 140 L176 220 Z" fill="var(--paper)"/>'
                '<circle cx="130" cy="54" r="38" fill="var(--secondary)" class="overprint"/>'
                '<rect x="36" y="176" width="188" height="18" fill="var(--tertiary)" class="overprint"/>'
            )
        elif motif == "sunburst":
            inner = (
                '<rect width="260" height="220" fill="var(--surface)"/>'
                '<rect x="0" y="138" width="260" height="82" fill="var(--tertiary)"/>'
                '<path d="M40 138 A90 90 0 0 1 220 138 Z" fill="var(--secondary)"/>'
                '<path d="M78 138 A52 52 0 0 1 182 138 Z" fill="var(--primary)" class="overprint"/>'
                '<rect x="125" y="18" width="10" height="32" fill="var(--ink)"/>'
                '<rect x="125" y="18" width="10" height="32" fill="var(--ink)" transform="rotate(38 130 138)"/>'
                '<rect x="125" y="18" width="10" height="32" fill="var(--ink)" transform="rotate(-38 130 138)"/>'
                '<rect x="44" y="168" width="172" height="16" fill="var(--paper)"/>'
            )
        elif motif == "blocks":
            inner = (
                '<rect width="260" height="220" fill="var(--surface)"/>'
                '<rect x="24" y="24" width="104" height="114" fill="var(--primary)"/>'
                '<rect x="98" y="68" width="138" height="106" fill="var(--secondary)" class="overprint"/>'
                '<rect x="42" y="128" width="132" height="68" fill="var(--tertiary)" class="overprint"/>'
                '<circle cx="194" cy="48" r="24" fill="var(--ink)"/>'
                '<circle cx="76" cy="80" r="18" fill="var(--paper)"/>'
            )
        else:  # orbit
            inner = (
                '<rect width="260" height="220" fill="var(--surface)"/>'
                '<circle cx="130" cy="110" r="76" fill="none" stroke="var(--ink)" stroke-width="7"/>'
                '<circle cx="130" cy="110" r="48" fill="var(--secondary)"/>'
                '<circle cx="170" cy="72" r="32" fill="var(--primary)" class="overprint"/>'
                '<circle cx="84" cy="148" r="28" fill="var(--tertiary)" class="overprint"/>'
                '<line x1="22" y1="110" x2="238" y2="110" stroke="var(--ink)" stroke-width="4"/>'
                '<circle cx="130" cy="110" r="12" fill="var(--paper)"/>'
            )
        return _svg_wrap("0 0 260 220", inner)

    if slot in ("naver-left", "naver-right"):
        flip = ' transform="translate(160 0) scale(-1 1)"' if slot == "naver-right" else ""
        if motif == "arch":
            inner = (
                '<g%s><rect width="160" height="720" fill="var(--surface)"/>'
                '<path d="M0 100 A110 110 0 0 1 110 210 A110 110 0 0 1 0 320 Z" fill="var(--primary)"/>'
                '<path d="M0 360 A96 96 0 0 1 96 456 A96 96 0 0 1 0 552 Z" fill="var(--secondary)"/>'
                '<circle cx="96" cy="340" r="38" fill="var(--tertiary)" class="overprint"/>'
                '<rect x="24" y="610" width="112" height="22" fill="var(--ink)"/>'
                '<circle cx="80" cy="54" r="18" fill="var(--ink)"/></g>' % flip
            )
        elif motif == "sunburst":
            inner = (
                '<g%s><rect width="160" height="720" fill="var(--surface)"/>'
                '<path d="M0 200 A128 128 0 0 1 128 328 A128 128 0 0 1 0 456 Z" fill="var(--secondary)"/>'
                '<path d="M0 256 A72 72 0 0 1 72 328 A72 72 0 0 1 0 400 Z" fill="var(--primary)" class="overprint"/>'
                '<rect x="0" y="510" width="160" height="210" fill="var(--tertiary)"/>'
                '<rect x="26" y="560" width="108" height="18" fill="var(--paper)"/>'
                '<rect x="26" y="600" width="76" height="18" fill="var(--secondary)"/>'
                '<circle cx="80" cy="94" r="30" fill="var(--ink)"/></g>' % flip
            )
        elif motif == "blocks":
            inner = (
                '<g%s><rect width="160" height="720" fill="var(--surface)"/>'
                '<rect x="22" y="42" width="116" height="176" fill="var(--primary)"/>'
                '<rect x="44" y="250" width="94" height="196" fill="var(--secondary)"/>'
                '<rect x="22" y="476" width="116" height="188" fill="var(--tertiary)"/>'
                '<circle cx="80" cy="130" r="28" fill="var(--paper)"/>'
                '<circle cx="80" cy="456" r="34" fill="var(--ink)" class="overprint"/></g>' % flip
            )
        else:  # orbit
            inner = (
                '<g%s><rect width="160" height="720" fill="var(--surface)"/>'
                '<line x1="80" y1="36" x2="80" y2="684" stroke="var(--ink)" stroke-width="6"/>'
                '<circle cx="80" cy="176" r="52" fill="var(--primary)"/>'
                '<circle cx="80" cy="360" r="64" fill="none" stroke="var(--ink)" stroke-width="8"/>'
                '<circle cx="80" cy="360" r="36" fill="var(--secondary)"/>'
                '<circle cx="80" cy="548" r="46" fill="var(--tertiary)"/>'
                '<circle cx="80" cy="360" r="12" fill="var(--paper)"/></g>' % flip
            )
        return _svg_wrap("0 0 160 720", inner)

    # mini strip for cover-wide left header
    inner = (
        '<rect x="0" y="10" width="72" height="14" rx="7" fill="var(--primary)"/>'
        '<circle cx="94" cy="17" r="9" fill="var(--secondary)"/>'
        '<rect x="116" y="10" width="40" height="14" fill="var(--tertiary)"/>'
        '<circle cx="176" cy="17" r="6" fill="var(--ink)"/>'
    )
    return _svg_wrap("0 0 204 36", inner)


# ---------------------------------------------------------------- shared pieces

def folio(c: dict, cls: str = "folio") -> str:
    left = esc(c["column"]) if c["column"] else "&nbsp;"
    right = " · ".join(esc(x) for x in (c["issue"], c["date"]) if x) or "&nbsp;"
    if cls == "folio folio-c":
        joined = " · ".join(esc(x) for x in (c["column"], c["issue"], c["date"]) if x)
        if not joined:
            return ""
        return t(cls, "folio", '<span>%s</span>' % joined)
    return t(cls, "folio", '<span class="fl">%s</span><span class="fr">%s</span>' % (left, right))


def kicker(c: dict) -> str:
    return t(
        "kicker",
        "kicker",
        '<span class="dot" aria-hidden="true"></span><span>%s</span><span class="pill" aria-hidden="true"></span>'
        % esc(c["kicker"]),
    )


def byline(c: dict) -> str:
    return t("byline", "byline", esc(c["byline"])) if c["byline"] else ""


# ---------------------------------------------------------------- canvas layouts

def card_html(kind: str, c: dict) -> str:
    """Inner HTML for one canvas. c holds the text and style choice for this edition."""
    fit = c["fit"][kind]
    motif = c["motif"]

    if kind == "cover-wide":
        out = [stripe_html("top-stripe"), deco("left-band")]
        out.append(deco("left-geo", motif_panel(motif, "mini")))
        if c["cover_point"]:
            out.append('<div class="left-box">%s</div>' % t("deck", "point", deck_markup(c["cover_point"]), fit=(10, 0)))
        out.append(
            deco(
                "left-foot",
                '<i style="width:36px;background:var(--primary)"></i>'
                '<i style="width:18px;background:var(--secondary)"></i>'
                '<i style="width:10px;background:var(--tertiary)"></i>',
            )
        )
        fc = folio(c, "folio folio-c")
        if fc:
            out.append(fc)
        out.append(
            '<div class="centre">%s%s%s%s</div>'
            % (
                kicker(c),
                t("title", "title", title_markup(c["cover_title"]), fit=fit, data_key=True),
                bars_html(),
                byline(c),
            )
        )
        out.append(
            deco(
                "centre-foot",
                '<span class="c1"></span><span class="c2"></span><span class="c3"></span>',
            )
        )
        out.append(deco("art right-art", motif_panel(motif, "wide-side"), keepout=True))
        return "".join(out)

    if kind == "cover-square":
        return "".join([
            stripe_html("top-stripe"),
            folio(c),
            kicker(c),
            t("title", "title", title_markup(c["title"]), fit=fit, data_key=True),
            deco("spacer"),
            '<div class="lower"><div class="lower-left">%s<div class="sign">%s%s</div></div>%s</div>'
            % (
                t("deck", "point", deck_markup(c["point"]), fit=(15, 0)),
                bars_html(),
                byline(c),
                deco("sq-art", motif_panel(motif, "square-corner"), keepout=True),
            ),
        ])

    if kind == "note":
        return "".join([
            stripe_html("top-stripe"),
            folio(c),
            '<div class="lcol">%s%s%s%s<div class="sign">%s%s</div></div>'
            % (
                kicker(c),
                t("title", "title", title_markup(c["title"]), fit=fit, data_key=True),
                deco("spacer"),
                t("deck", "point", deck_markup(c["point"]), fit=(15, 0)),
                bars_html(),
                byline(c),
            ),
            deco("art note-art", motif_panel(motif, "note-panel"), keepout=True),
        ])

    if kind == "naver":
        return "".join([
            stripe_html("top-stripe"),
            deco("art side-l", motif_panel(motif, "naver-left"), keepout=True),
            deco("art side-r", motif_panel(motif, "naver-right"), keepout=True),
            '<div class="mid">%s<div class="mid-body">%s%s%s%s%s</div>%s</div>'
            % (
                folio(c),
                kicker(c),
                t("title", "title", title_markup(c["title"]), fit=fit, data_key=True),
                bars_html(),
                t("deck", "point", deck_markup(c["point"]), fit=(14, 0)),
                byline(c),
                deco("mid-foot", '<span class="f1"></span><span class="f2"></span><span class="f3"></span>'),
            ),
        ])

    if kind == "quote":
        return "".join([
            stripe_html("top-stripe"),
            deco("art q-band", motif_panel(motif, "quote-band"), keepout=True),
            '<div class="q-main">%s%s%s%s%s<div class="q-foot">%s%s</div></div>'
            % (
                folio(c),
                deco("spacer"),
                deco("q-mark", QUOTE_SVG),
                t("quote", "quote", keep_tail(c["quote"]), fit=fit),
                deco("spacer"),
                bars_html(),
                t("attr", "quote-by", esc(c["quote_by"])) if c["quote_by"] else deco("attr-empty"),
            ),
        ])

    raise ValueError(kind)


# ---------------------------------------------------------------- page and audit

AUDIT_JS = r"""
(() => {
  const noStart = /[、。，．・：；？！）」』】〕〉》’”\u3001\u3002\uFF0C\uFF0E\uFF1A\uFF1B\uFF1F\uFF01]/;
  const punct = /[\s、。，．・：；？！）」』】〕〉》’”!,.:;?)\]}…]/;
  const cjk = /[\u2E80-\u9FFF\uAC00-\uD7AF\uF900-\uFAFF]/;
  const textRects = el => {
    const out = [], walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walk.nextNode())) {
      if (!node.textContent.trim()) continue;
      const r = document.createRange(); r.selectNodeContents(node);
      for (const b of r.getClientRects()) if (b.width > 0.5 && b.height > 0.5) out.push(b);
    }
    return out;
  };
  const inspectRows = el => {
    const rows = new Map(), walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walk.nextNode())) {
      for (let i = 0; i < node.length; i++) {
        const ch = node.textContent[i];
        if (/^\s$/.test(ch)) continue;
        const r = document.createRange(); r.setStart(node, i); r.setEnd(node, i + 1);
        const b = r.getBoundingClientRect();
        if (b.height < 0.5) continue;
        const key = [...rows.keys()].find(k => Math.abs(k - b.top) < b.height * 0.5);
        if (key === undefined) rows.set(b.top, [ch]); else rows.get(key).push(ch);
      }
    }
    const keys = [...rows.keys()].sort((a, b) => a - b);
    const ordered = keys.map(k => rows.get(k));
    let kinsoku = false;
    for (let i = 1; i < ordered.length; i++) {
      if (ordered[i].length && noStart.test(ordered[i][0])) kinsoku = true;
    }
    let orphan = false;
    if (ordered.length >= 2) {
      const last = ordered[ordered.length - 1].filter(ch => !punct.test(ch));
      if (last.length === 1 && cjk.test(last[0])) orphan = true;
    }
    return {orphan, kinsoku};
  };
  const hit = (a, b) => Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1
    && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1;
  const audit = async () => {
    const cards = [];
    for (const card of document.querySelectorAll("[data-card]")) {
      const s = parseFloat(card.dataset.scale), W = +card.dataset.w, H = +card.dataset.h;
      const area = card.getBoundingClientRect();
      const safe = card.dataset.safe.split(" ").map(Number);
      const zone = card.dataset.zone ? card.dataset.zone.split(" ").map(Number) : null;
      const minpx = +(card.dataset.minpx || 0);
      const issues = [], boxes = {}, lines = {};
      const rel = b => ({left: (b.left - area.left) / s, top: (b.top - area.top) / s,
                         right: (b.right - area.left) / s, bottom: (b.bottom - area.top) / s});
      const keepouts = [...card.querySelectorAll("[data-keepout]")].map(el => rel(el.getBoundingClientRect()));
      const texts = [...card.querySelectorAll("[data-t]")].map(el => ({el, id: el.dataset.t, rects: textRects(el).map(rel)}));
      for (const x of texts) {
        if (!x.rects.length) continue;
        const u = x.rects.reduce((a, b) => ({left: Math.min(a.left, b.left), top: Math.min(a.top, b.top),
          right: Math.max(a.right, b.right), bottom: Math.max(a.bottom, b.bottom)}));
        boxes[x.id] = [u.left, u.top, u.right, u.bottom].map(v => Math.round(v));
        if (u.left < -1 || u.top < -1 || u.right > W + 1 || u.bottom > H + 1)
          issues.push({kind: "outside-canvas", id: x.id});
        else if (u.left < safe[3] - 1 || u.top < safe[0] - 1 || u.right > W - safe[1] + 1 || u.bottom > H - safe[2] + 1)
          issues.push({kind: "outside-safe-area", id: x.id});
        if (zone && x.el.hasAttribute("data-key") && (u.left < zone[0] - 1 || u.right > zone[1] + 1))
          issues.push({kind: "outside-centre-square", id: x.id});
        if (x.el.scrollWidth > x.el.clientWidth + 1 || x.el.scrollHeight > x.el.clientHeight + 1)
          if (getComputedStyle(x.el).overflow !== "visible" || x.el.hasAttribute("data-fit"))
            issues.push({kind: "clipped", id: x.id});
        if (minpx) {
          const walk = document.createTreeWalker(x.el, NodeFilter.SHOW_TEXT); let node, small = false;
          while ((node = walk.nextNode())) if (node.textContent.trim()
            && parseFloat(getComputedStyle(node.parentElement).fontSize) < minpx - 0.01) small = true;
          if (small) issues.push({kind: "text-below-minimum", id: x.id});
        }
        if (x.rects.some(r => keepouts.some(k => hit(r, k))))
          issues.push({kind: "keepout-overlap", id: x.id});
        if (x.el.hasAttribute("data-fit") && cjk.test(x.el.textContent)) {
          const rowInfo = inspectRows(x.el);
          if (rowInfo.orphan) issues.push({kind: "orphan-last-line", id: x.id});
          if (rowInfo.kinsoku) issues.push({kind: "kinsoku-line-start", id: x.id});
        }
        if (x.el.hasAttribute("data-fit")) lines[x.id] = window.skLineCount(x.el);
      }
      for (let i = 0; i < texts.length; i++) for (let j = i + 1; j < texts.length; j++) {
        const a = texts[i], b = texts[j];
        if (a.el.contains(b.el) || b.el.contains(a.el)) continue;
        if (a.rects.some(r => b.rects.some(q => hit(r, q)))) issues.push({kind: "text-overlap", id: a.id, other: b.id});
      }
      const sizes = {};
      for (const el of card.querySelectorAll("[data-fit]")) sizes[el.dataset.t] = parseFloat(getComputedStyle(el).fontSize);
      cards.push({card: card.dataset.card, issues, boxes, sizes, lines});
    }
    return cards;
  };
  audit.skName = "cards";
  window.skSteps.push(audit);
})();
"""


def card_block(spec: dict, palette: dict, y: int) -> str:
    w, h, scale, safe, zone, minpx = KINDS[spec["kind"]]
    css_vars = ";".join("--%s:%s" % (k.replace("_", "-"), v) for k, v in palette.items())
    attrs = (
        'data-card="%s" data-w="%d" data-h="%d" data-scale="%s" data-safe="%s" data-minpx="%d" lang="%s"%s'
        % (spec["id"], w, h, scale, safe, minpx, spec["lang"], ' data-zone="%d %d"' % zone if zone else "")
    )
    style = "%s;width:%dpx;height:%dpx;%s" % (
        css_vars,
        w,
        h,
        "transform:scale(%s);transform-origin:0 0;" % scale if scale != 1 else "",
    )
    return (
        '<div class="slot" style="top:%dpx;width:%dpx;height:%dpx">'
        '<div class="card %s L-%s" %s style="%s">%s</div></div>'
        % (y, w * scale, h * scale, KIND_CLASS[spec["kind"]], spec["lang"], attrs, style, spec["html"])
    )


def page(specs: list, palette: dict, font_css: str, lang: str, font_specs: list) -> tuple:
    """Composite page stacking every requested canvas; returns (html, width, height, offsets)."""
    import sk_browser

    y, blocks, offsets, width = 0, [], {}, 0
    for spec in specs:
        w, h, scale = KINDS[spec["kind"]][:3]
        offsets[spec["id"]] = (y, w * scale, h * scale)
        blocks.append(card_block(spec, palette, y))
        y += h * scale
        width = max(width, w * scale)
    body = '<div class="sheet" style="width:%dpx;height:%dpx">%s</div>' % (width, y, "".join(blocks))
    css = font_css + "\n" + sk_layout.CJK_CSS + "\n" + (ASSETS / "cards" / "mid-century.css").read_text(encoding="utf-8")
    doc = sk_browser.page_html(
        body,
        css=css,
        lang=lang,
        fonts=font_specs,
        scripts=sk_layout.FIT_JS + AUDIT_JS,
        title="mid-century-cards",
    )
    return doc, width, y, offsets


def card_issues(report: dict) -> list:
    problems = []
    for card in ((report.get("steps") or {}).get("cards") or []):
        for item in card["issues"]:
            other = " and %s" % item["other"] if item.get("other") else ""
            problems.append("%s: %s (%s%s)" % (card["card"], item["kind"], item["id"], other))
    for item in ((report.get("steps") or {}).get("fit") or []):
        if not item.get("fits"):
            problems.append("text %s does not fit even at its minimum size" % item.get("id"))
    if not report.get("ready"):
        problems.append("page not ready: %s" % (report.get("error") or "fonts did not load"))
    return problems


def crop(sheet_png: Path, offsets: dict, out_dir: Path, names: dict) -> dict:
    """Crop each canvas from the composite screenshot. Returns {card_id: (path, (w, h), bytes)}."""
    from PIL import Image

    result = {}
    with Image.open(sheet_png) as sheet:
        sheet = sheet.convert("RGB")
        for card_id, (y, w, h) in offsets.items():
            target = out_dir / names[card_id]
            sheet.crop((0, y, w, y + h)).save(target, "PNG", optimize=True)
            result[card_id] = (target, (w, h), target.stat().st_size)
    return result


def centre_crop(wide_png: Path, target: Path) -> tuple:
    """Extract the default centred 1:1 crop from the 2.35:1 WeChat cover."""
    from PIL import Image

    with Image.open(wide_png) as image:
        w, h = image.size
        left = (w - h) // 2
        image.crop((left, 0, left + h, h)).save(target, "PNG", optimize=True)
    return (h, h)


def dump_json(data) -> str:
    return json.dumps(data, ensure_ascii=False, indent=1)
