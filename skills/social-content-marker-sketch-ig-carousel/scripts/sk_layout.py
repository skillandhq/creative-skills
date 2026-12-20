"""Skilland scaffold: CJK line breaking, shrink-to-fit and text overlap checks (copy into <skill>/scripts/).

Purpose
- CSS for Chinese, Japanese and Korean line breaking (strict kinsoku, Korean
  keep-all, Japanese phrase breaks, balanced titles, no one-character last line).
- protect(): keep numbers with units and caller keywords on one line.
- Browser steps for sk_browser.page_html():
    FIT_JS   shrinks every [data-fit] element (data-min px, data-lines) until it fits.
    AUDIT_JS reports text outside the canvas or safe area, clipped text,
             text over text or over [data-keepout] boxes, and orphan last lines.
  issues(report) turns the JSON report into English problem lines.
- wrap() / fit_lines(): the same rules for engines without a browser
  (Pillow, PPTX text boxes), given a measure(text, size) function such as
  sk_fonts.Face.measure.

What to change
- Nothing in this file. Mark up your page:
    <div class="sk-canvas" data-canvas data-safe="64 64 96 64">
      <h1 class="sk-text sk-title" data-t="title" data-fit data-min="40" data-lines="2">...</h1>
      <img data-keepout="logo" ...>
  and pass scripts=FIT_JS + AUDIT_JS, css=CJK_CSS + your CSS to page_html().

Limits
- No dictionary word segmentation for Chinese: breaks fall between characters
  following kinsoku rules; keep names and terms together with protect(keep=...).
- AUDIT_JS checks elements marked data-t only; unmarked text is ignored.
"""

from __future__ import annotations

import html
import re

CJK_CSS = """
.sk-text{overflow-wrap:break-word;text-wrap:pretty}
.sk-title{text-wrap:balance}
:lang(zh) .sk-text,.sk-text:lang(zh){line-break:strict;word-break:normal}
:lang(ja) .sk-text,.sk-text:lang(ja){line-break:strict;word-break:auto-phrase}
:lang(ko) .sk-text,.sk-text:lang(ko){word-break:keep-all;line-break:strict}
.sk-nb{white-space:nowrap}
"""

NO_START = set("、。，．・：；？！）」』】〕〉》〗〙〛’”｝］ー…‥〜～ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶ々!%),.:;?]}·")
NO_END = set("（「『【〔〈《〖〘〚‘“｛［([{")
UNIT_RUN = re.compile(r"[-+−]?[$¥￥€£]?\d[\d,，.]*(?:\s?(?:%|％|‰|[万亿千百]|元|円|원|[A-Za-z]{1,4}))?")
LATIN_RUN = re.compile(r"[A-Za-z0-9][A-Za-z0-9'’&./+_-]*")


def _is_cjk(ch: str) -> bool:
    code = ord(ch)
    return (0x2E80 <= code <= 0x9FFF or 0xAC00 <= code <= 0xD7AF or 0xF900 <= code <= 0xFAFF
            or 0xFF00 <= code <= 0xFFEF or 0x20000 <= code <= 0x3FFFF)


def _runs(text: str, keep=()) -> list[tuple[int, int]]:
    spans = []
    for word in sorted({k for k in keep if k}, key=len, reverse=True):
        start = text.find(word)
        while start >= 0:
            spans.append((start, start + len(word)))
            start = text.find(word, start + len(word))
    spans += [m.span() for m in UNIT_RUN.finditer(text)]
    merged: list[tuple[int, int]] = []
    for start, end in sorted(spans):
        if merged and start < merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        elif end - start > 1:
            merged.append((start, end))
    return merged


def protect(text: str, keep=()) -> str:
    """HTML-escaped text with numbers+units and `keep` words wrapped in <span class="sk-nb">."""
    out, at = [], 0
    for start, end in _runs(text, keep):
        out.append(html.escape(text[at:start]))
        out.append('<span class="sk-nb">%s</span>' % html.escape(text[start:end]))
        at = end
    out.append(html.escape(text[at:]))
    return "".join(out)


def break_points(text: str, keep=()) -> list[int]:
    """Indices where a line may break (before text[i]), following kinsoku and kept runs."""
    blocked = set()
    for start, end in _runs(text, keep) + [m.span() for m in LATIN_RUN.finditer(text)]:
        blocked.update(range(start + 1, end))
    points = []
    for i in range(1, len(text)):
        if i in blocked:
            continue
        before, here = text[i - 1], text[i]
        if here in NO_START or before in NO_END:
            continue
        if before.isspace() or _is_cjk(before) or _is_cjk(here):
            points.append(i)
    return points


def wrap(text: str, width: float, measure, size: float, keep=()) -> list[str]:
    """Greedy wrap by measured width. Explicit newlines are kept; lines are right-stripped.

    A single unbreakable run wider than `width` stays on its own line (callers
    then shrink the size or ask the user to shorten).
    """
    lines: list[str] = []
    for paragraph in text.split("\n"):
        points = break_points(paragraph, keep) + [len(paragraph)]
        start = 0
        if not paragraph:
            lines.append("")
        while start < len(paragraph):
            best = None
            for point in points:
                if point <= start:
                    continue
                if measure(paragraph[start:point].rstrip(), size) <= width:
                    best = point
                else:
                    break
            if best is None:
                best = next(point for point in points if point > start)
            lines.append(paragraph[start:best].rstrip())
            start = best
            while start < len(paragraph) and paragraph[start] == " ":
                start += 1
    return lines


def fit_lines(text: str, width: float, measure, size: float, min_size: float,
              max_lines: int, step: float = 1.0, keep=()) -> tuple[float | None, list[str]]:
    """Largest size from `size` down to `min_size` whose wrap fits in max_lines.

    Returns (size, lines); size is None when even min_size does not fit
    (then lines are the min_size wrap, longer than max_lines: ask the user to shorten).
    """
    current = size
    while current >= min_size - 1e-9:
        lines = wrap(text, width, measure, current, keep)
        if len(lines) <= max_lines and not _orphan(lines):
            return current, lines
        current -= step
    return None, wrap(text, width, measure, min_size, keep)


def _orphan(lines: list[str]) -> bool:
    if len(lines) < 2:
        return False
    last = [ch for ch in lines[-1] if not ch.isspace() and ch not in NO_START]
    return len(last) == 1 and _is_cjk(last[0])


def boxes_overlap(a, b, tolerance: float = 1.0) -> bool:
    """Boxes as (left, top, right, bottom). True when they share more than `tolerance` px each way."""
    return min(a[2], b[2]) - max(a[0], b[0]) > tolerance and min(a[3], b[3]) - max(a[1], b[1]) > tolerance


def issues(report: dict) -> list[str]:
    """English problem lines from the page report (FIT_JS and AUDIT_JS results)."""
    steps = report.get("steps") or {}
    lines = []
    for item in (steps.get("fit") or []):
        if not item.get("fits"):
            lines.append("Text %s does not fit even at %spx; shorten it." % (item.get("id"), item.get("to")))
    for item in (steps.get("audit") or {}).get("issues", []):
        other = " and %s" % item["other"] if item.get("other") else ""
        lines.append("%s: %s%s" % (item.get("kind"), item.get("id"), other))
    if not report.get("ready"):
        lines.append("Page was not ready: %s" % (report.get("error") or "fonts did not load"))
    return lines


HELPERS_JS = r"""
window.skTextRects = window.skTextRects || (el => {
  const out = [], walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  let node;
  while ((node = walk.nextNode())) {
    if (!node.textContent.trim()) continue;
    const range = document.createRange(); range.selectNodeContents(node);
    for (const b of range.getClientRects()) if (b.width > 0.5 && b.height > 0.5) out.push(b);
  }
  return out;
});
window.skLineCount = window.skLineCount || (el => {
  const tops = [];
  for (const b of window.skTextRects(el)) if (!tops.some(t => Math.abs(t - b.top) < b.height * 0.5)) tops.push(b.top);
  return tops.length;
});
"""

FIT_JS = HELPERS_JS + r"""
(() => {
  const lineCount = window.skLineCount;
  const fits = (el, lines) => el.scrollWidth <= el.clientWidth + 1 && el.scrollHeight <= el.clientHeight + 1
    && (!lines || lineCount(el) <= lines);
  const fit = async () => {
    const done = [];
    for (const el of document.querySelectorAll("[data-fit]")) {
      const start = parseFloat(getComputedStyle(el).fontSize);
      const min = parseFloat(el.dataset.min || String(Math.max(8, start * 0.5)));
      const lines = parseInt(el.dataset.lines || "0", 10);
      let low = min, high = start, best = null;
      if (fits(el, lines)) best = start;
      else {
        while (high - low > 0.5) {
          const mid = (low + high) / 2;
          el.style.fontSize = mid + "px";
          if (fits(el, lines)) { best = mid; low = mid; } else high = mid;
        }
        if (best === null) { el.style.fontSize = min + "px"; if (fits(el, lines)) best = min; }
      }
      const size = best === null ? min : Math.floor(best * 2) / 2;
      el.style.fontSize = size + "px";
      done.push({id: el.dataset.t || el.id || el.tagName, from: start, to: size,
                 lines: lineCount(el), fits: best !== null && fits(el, lines)});
    }
    return done;
  };
  fit.skName = "fit";
  window.skSteps.push(fit);
})();
"""

AUDIT_JS = HELPERS_JS + r"""
(() => {
  const punct = /[\s、。，．・：；？！）」』】〕〉》’”!,.:;?)\]}]/;
  const cjk = /[\u2E80-\u9FFF\uAC00-\uD7AF\uF900-\uFAFF]/;
  const box = b => [Math.round(b.left), Math.round(b.top), Math.round(b.right), Math.round(b.bottom)];
  const hit = (a, b) => Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1
    && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1;
  const orphan = el => {
    const text = el.textContent.trim();
    if (!cjk.test(text) || text.length > 240) return false;
    const rows = new Map(), walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walk.nextNode())) {
      for (let i = 0; i < node.length; i++) {
        const ch = node.textContent[i];
        if (punct.test(ch)) continue;
        const range = document.createRange(); range.setStart(node, i); range.setEnd(node, i + 1);
        const r = range.getBoundingClientRect();
        if (r.height < 0.5) continue;
        const key = [...rows.keys()].find(t => Math.abs(t - r.top) < r.height * 0.5);
        if (key === undefined) rows.set(r.top, [ch]); else rows.get(key).push(ch);
      }
    }
    if (rows.size < 2) return false;
    const last = rows.get(Math.max(...rows.keys()));
    return last.length === 1 && cjk.test(last[0]);
  };
  const audit = async () => {
    const found = [], boxes = {};
    const canvas = document.querySelector("[data-canvas]") || document.documentElement;
    const area = canvas.getBoundingClientRect();
    const safe = (canvas.dataset && canvas.dataset.safe || "0 0 0 0").split(/\s+/).map(Number);
    const inner = {left: area.left + safe[3], top: area.top + safe[0],
                   right: area.right - safe[1], bottom: area.bottom - safe[2]};
    const texts = [...document.querySelectorAll("[data-t]")].map(el => ({el, id: el.dataset.t,
      group: el.dataset.group || "", rects: window.skTextRects(el)}));
    const keepouts = [...document.querySelectorAll("[data-keepout]")].map(el => ({el,
      id: el.dataset.keepout, rect: el.getBoundingClientRect()}));
    for (const t of texts) {
      if (!t.rects.length) continue;
      const u = t.rects.reduce((a, b) => ({left: Math.min(a.left, b.left), top: Math.min(a.top, b.top),
        right: Math.max(a.right, b.right), bottom: Math.max(a.bottom, b.bottom)}));
      boxes[t.id] = box(u);
      if (u.left < area.left - 1 || u.top < area.top - 1 || u.right > area.right + 1 || u.bottom > area.bottom + 1)
        found.push({kind: "outside-canvas", id: t.id, rect: box(u)});
      else if (u.left < inner.left - 1 || u.top < inner.top - 1 || u.right > inner.right + 1 || u.bottom > inner.bottom + 1)
        found.push({kind: "outside-safe-area", id: t.id, rect: box(u)});
      const style = getComputedStyle(t.el);
      if (style.overflow !== "visible" && (t.el.scrollWidth > t.el.clientWidth + 1 || t.el.scrollHeight > t.el.clientHeight + 1))
        found.push({kind: "clipped", id: t.id});
      if (t.el.hasAttribute("data-fit") || t.el.classList.contains("sk-title")) {
        if (orphan(t.el)) found.push({kind: "orphan-last-line", id: t.id});
      }
      for (const k of keepouts) {
        if (t.el.contains(k.el) || k.el.contains(t.el)) continue;
        if (t.rects.some(r => hit(r, k.rect))) found.push({kind: "over-keepout", id: t.id, other: k.id});
      }
    }
    for (let i = 0; i < texts.length; i++) for (let j = i + 1; j < texts.length; j++) {
      const a = texts[i], b = texts[j];
      if (a.el.contains(b.el) || b.el.contains(a.el) || (a.group && a.group === b.group)) continue;
      if (a.rects.some(r => b.rects.some(s => hit(r, s)))) found.push({kind: "text-overlap", id: a.id, other: b.id});
    }
    return {issues: found, boxes};
  };
  audit.skName = "audit";
  window.skSteps.push(audit);
})();
"""
