"""Local page checks for the poster kit: in-page fit and layout audit steps, and PDF structure facts.

The two JavaScript strings run inside the headless browser page that renders each card. They carry no
layout of their own: sizes, limits and safe zones are read from data attributes written by the assembly step.
"""

from __future__ import annotations

from pathlib import Path
import re
import zlib

FIT_JS = r"""
(() => {
  const squeezed = card => [...card.querySelectorAll(".pad,.mid,.lft,.bm")]
    .some(e => e.scrollHeight > e.clientHeight + 1 || e.scrollWidth > e.clientWidth + 1);
  const fit = async () => {
    const out = [];
    for (const card of document.querySelectorAll("[data-card]")) {
      const H = +card.dataset.h;
      const u = parseFloat(getComputedStyle(card).getPropertyValue("--u"));
      for (const el of card.querySelectorAll("[data-fit]")) {
        const floor = parseFloat(el.dataset.min) * u;
        const most = +el.dataset.lines;
        let size = parseFloat(getComputedStyle(el).fontSize);
        const first = size;
        const lines = () => Math.round(el.getBoundingClientRect().height / parseFloat(getComputedStyle(el).lineHeight));
        const over = () => lines() > most || el.scrollWidth > el.clientWidth + 1 ||
          card.scrollHeight > H + 1 || squeezed(card);
        let steps = 0;
        while (over() && size > floor && steps < 90) {
          size = Math.max(floor, size * 0.97);
          el.style.fontSize = size + "px";
          steps += 1;
        }
        out.push({card: card.dataset.card, from: Math.round(first), to: Math.round(size), lines: lines()});
      }
    }
    return out;
  };
  fit.skName = "fit";
  window.skSteps.push(fit);
})();
"""

AUDIT_JS = r"""
(() => {
  const hit = (a, b) =>
    Math.min(a.right, b.right) - Math.max(a.left, b.left) > 2 &&
    Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 2;
  const audit = async () => {
    const cards = [];
    for (const card of document.querySelectorAll("[data-card]")) {
      const W = +card.dataset.w, H = +card.dataset.h;
      const u = parseFloat(getComputedStyle(card).getPropertyValue("--u"));
      const area = card.getBoundingClientRect();
      const k = area.width / W;
      const issues = [];
      let smallest = 999;
      const texts = [...card.querySelectorAll("[data-t]")].map(el => {
        const cs = getComputedStyle(el);
        const fs = parseFloat(cs.fontSize);
        const lh = parseFloat(cs.lineHeight) || fs * 1.2;
        const trim = el.dataset.deco ? 0.15 : (lh < fs * 1.16 ? 0.12 : 0.03);
        const rects = [];
        const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
        let node;
        while ((node = walk.nextNode())) {
          if (!node.textContent.trim()) continue;
          const range = document.createRange();
          range.selectNodeContents(node);
          for (const b of range.getClientRects()) {
            if (b.width < 0.5 || b.height < 0.5) continue;
            const cut = b.height * trim;
            rects.push({left: (b.left - area.left) / k, right: (b.right - area.left) / k,
                        top: (b.top + cut - area.top) / k, bottom: (b.bottom - cut - area.top) / k});
          }
        }
        if (rects.length) smallest = Math.min(smallest, fs);
        return {el, id: el.dataset.t, rects, fs};
      });
      const st = +(card.dataset.st || 0), sb = +(card.dataset.sb || 0);
      for (const x of texts) {
        if (!x.rects.length) { issues.push({kind: "empty-text", id: x.id}); continue; }
        const box = x.rects.reduce((a, b) => ({left: Math.min(a.left, b.left), top: Math.min(a.top, b.top),
          right: Math.max(a.right, b.right), bottom: Math.max(a.bottom, b.bottom)}));
        if (box.left < 2 || box.top < 2 || box.right > W - 2 || box.bottom > H - 2)
          issues.push({kind: "outside-canvas", id: x.id});
        if (st && box.top < st) issues.push({kind: "top-safe-zone", id: x.id});
        if (sb && box.bottom > H - sb) issues.push({kind: "bottom-safe-zone", id: x.id});
        if (x.fs < 1.6 * u - 0.2) issues.push({kind: "text-too-small", id: x.id, px: x.fs});
        if (x.el.scrollWidth > x.el.clientWidth + 2 && getComputedStyle(x.el).display !== "inline")
          issues.push({kind: "text-wider-than-box", id: x.id});
      }
      for (let i = 0; i < texts.length; i++) {
        for (let j = i + 1; j < texts.length; j++) {
          const a = texts[i], b = texts[j];
          if (a.el.contains(b.el) || b.el.contains(a.el)) continue;
          if (a.rects.some(r => b.rects.some(q => hit(r, q)))) issues.push({kind: "text-overlap", id: a.id, other: b.id});
        }
      }
      for (const box of card.querySelectorAll(".pad,.mid,.lft,.bm,.band")) {
        if (box.scrollHeight > box.clientHeight + 1 || box.scrollWidth > box.clientWidth + 1)
          issues.push({kind: "content-overflow", id: box.className});
      }
      if (card.scrollHeight > H + 1 || card.scrollWidth > W + 1) issues.push({kind: "card-overflow", id: card.dataset.card});
      for (const img of card.querySelectorAll("img")) {
        if (!img.complete || !img.naturalWidth) issues.push({kind: "image-not-loaded", id: img.className});
      }
      const title = card.querySelector("[data-fit]");
      cards.push({card: card.dataset.card, issues, smallestPx: Math.round(smallest * 10) / 10,
                  wordBreak: title ? getComputedStyle(title).wordBreak : "", texts: texts.length});
    }
    return cards;
  };
  audit.skName = "cards";
  window.skSteps.push(audit);
})();
"""

POINTS_PER_MM = 72.0 / 25.4


def pdf_facts(path) -> dict:
    """Page count, page size and whether the page holds live text, read from the PDF structure."""
    raw = Path(path).read_bytes()
    pages = len(re.findall(rb"/Type\s*/Page(?![a-zA-Z])", raw))
    boxes = [tuple(float(v) for v in m) for m in re.findall(
        rb"/MediaBox\s*\[\s*(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s*\]", raw)]
    text_runs = 0
    fonts = len(set(re.findall(rb"/FontName\s*/([A-Za-z0-9+_-]+)", raw)))
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw, re.S):
        try:
            body = zlib.decompress(match.group(1))
        except zlib.error:
            continue
        text_runs += len(re.findall(rb"\bT[jJ]\b", body))
    size_mm = None
    if boxes:
        box = boxes[0]
        size_mm = [round((box[2] - box[0]) / POINTS_PER_MM, 1), round((box[3] - box[1]) / POINTS_PER_MM, 1)]
    return {"pages": pages, "page_mm": size_mm, "text_runs": text_runs, "embedded_fonts": fonts,
            "bytes": len(raw)}


def pdf_problem(facts: dict, want_mm) -> str:
    if facts["pages"] != 1:
        return "the print file has %d pages instead of 1" % facts["pages"]
    size = facts["page_mm"]
    if not size or abs(size[0] - want_mm[0]) > 1.0 or abs(size[1] - want_mm[1]) > 1.0:
        return "the print page is %s mm instead of %s x %s mm" % (size, want_mm[0], want_mm[1])
    if facts["text_runs"] < 5:
        return "the print page holds no live text (the page was captured before it finished loading)"
    return ""
