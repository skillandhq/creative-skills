// Crayon Kids Story Video: procedural wax-crayon borders, rainbow ribbons, and layout audit.
// Runs inside window.skSteps after fonts load and sk_layout FIT_JS completes.
(() => {
  const punct = /[\s、。，．・：；？！）」』】〕〉》’”!,.:;?)\]}]/;
  const cjk = /[\u2E80-\u9FFF\uAC00-\uD7AF\uF900-\uFAFF]/;

  const prng = seed => {
    let a = (seed >>> 0) || 1;
    return () => {
      a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  };

  const cssVar = (el, name) => getComputedStyle(el).getPropertyValue(name).trim();
  const rel = (b, s) => ({ l: b.left - s.left, t: b.top - s.top, r: b.right - s.left, b: b.bottom - s.top });
  const box = u => [Math.round(u.l), Math.round(u.t), Math.round(u.r), Math.round(u.b)];
  const hit = (a, b, pad = 1) =>
    Math.min(a.r, b.r) - Math.max(a.l, b.l) > pad && Math.min(a.b, b.b) - Math.max(a.t, b.t) > pad;
  const union = rs =>
    rs.reduce((a, b) => ({ l: Math.min(a.l, b.l), t: Math.min(a.t, b.t), r: Math.max(a.r, b.r), b: Math.max(a.b, b.b) }));

  // Generate a hand-drawn rounded rectangle path with subtle wax-crayon wobble
  const crayonRoundedPath = (x, y, w, h, rad, r, amp, step) => {
    const cr = Math.min(rad, w * 0.25, h * 0.25);
    const pts = [];
    const pushSeg = (x0, y0, x1, y1) => {
      const len = Math.hypot(x1 - x0, y1 - y0);
      const n = Math.max(2, Math.round(len / step));
      const ux = (x1 - x0) / (len || 1), uy = (y1 - y0) / (len || 1);
      const nx = uy, ny = -ux;
      for (let i = 0; i < n; i++) {
        const f = i / n;
        const j = (r() * 2 - 1) * amp;
        pts.push([x0 + ux * len * f + nx * j, y0 + uy * len * f + ny * j]);
      }
    };
    const pushArc = (cx, cy, a0, a1) => {
      const steps = 6;
      for (let i = 0; i < steps; i++) {
        const a = a0 + (a1 - a0) * (i / steps);
        const radJ = cr + (r() * 2 - 1) * (amp * 0.65);
        pts.push([cx + Math.cos(a) * radJ, cy + Math.sin(a) * radJ]);
      }
    };
    pushSeg(x + cr, y, x + w - cr, y);
    pushArc(x + w - cr, y + cr, -Math.PI / 2, 0);
    pushSeg(x + w, y + cr, x + w, y + h - cr);
    pushArc(x + w - cr, y + h - cr, 0, Math.PI / 2);
    pushSeg(x + w - cr, y + h, x + cr, y + h);
    pushArc(x + cr, y + h - cr, Math.PI / 2, Math.PI);
    pushSeg(x, y + h - cr, x, y + cr);
    pushArc(x + cr, y + cr, Math.PI, Math.PI * 1.5);
    return "M" + pts.map(p => p[0].toFixed(1) + "," + p[1].toFixed(1)).join("L") + "Z";
  };

  // Generate a dry-crayon stipple dashed stroke along the same boundary for paper-tooth texture
  const drawCrayonCards = async () => {
    let drawn = 0;
    for (const card of document.querySelectorAll(".ck-card")) {
      const canvas = card.closest("[data-canvas]");
      const w = card.offsetWidth, h = card.offsetHeight;
      if (w < 8 || h < 8) continue;
      const m = 16;
      const r = prng(parseInt(card.dataset.seed || "17", 10));
      const strokeKey = card.dataset.crayon || "blue";
      const fillKey = card.dataset.fill || "card";
      const strokeColor = cssVar(canvas, "--ck-" + strokeKey) || "#1E5FB0";
      const fillColor = cssVar(canvas, "--ck-" + fillKey) || "#FFFFFF";
      const rad = parseFloat(card.dataset.radius || "26");
      const sw = parseFloat(card.dataset.stroke || "6.5");
      const showFrame = card.dataset.showFrame !== "0";

      const fillPath = crayonRoundedPath(m, m, w, h, rad, r, 1.3, 22);
      const outer1 = crayonRoundedPath(m, m, w, h, rad, r, 2.2, 16);
      const outer2 = crayonRoundedPath(m + 0.8, m + 0.6, w - 1.6, h - 1.2, rad, r, 2.7, 13);

      // Soft colored-pencil diagonal shading band along the bottom edge of the card
      const wash = card.dataset.wash === "1";
      let washMarkup = "";
      if (wash) {
        const yBase = m + h - 18;
        const lines = [];
        for (let sx = m + 22; sx < m + w - 26; sx += 14) {
          const j1 = (r() * 2 - 1) * 3;
          const j2 = (r() * 2 - 1) * 3;
          lines.push(
            '<line x1="' + sx.toFixed(1) + '" y1="' + (yBase + j1).toFixed(1) +
            '" x2="' + (sx + 10).toFixed(1) + '" y2="' + (yBase + 11 + j2).toFixed(1) +
            '" stroke="' + strokeColor + '" stroke-width="4.2" stroke-linecap="round" opacity="0.14"/>'
          );
        }
        washMarkup = lines.join("");
      }

      const strokeMarkup = showFrame
        ? '<path d="' + outer1 + '" fill="none" stroke="' + strokeColor + '" stroke-width="' + sw.toFixed(1) +
          '" stroke-linecap="round" stroke-linejoin="round" opacity="0.88" filter="url(#ck-wax-rough)"/>' +
          '<path d="' + outer2 + '" fill="none" stroke="' + strokeColor + '" stroke-width="' + (sw * 0.56).toFixed(1) +
          '" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="14 6 5 5 22 7" opacity="0.52"/>'
        : "";

      card.insertAdjacentHTML(
        "afterbegin",
        '<svg class="ck-card-svg" viewBox="0 0 ' + (w + 2 * m) + " " + (h + 2 * m) +
        '" preserveAspectRatio="none" aria-hidden="true">' +
        '<path d="' + fillPath + '" fill="' + fillColor + '"/>' +
        '<path d="' + fillPath + '" fill="url(#ck-pat-tooth)" opacity="0.48"/>' +
        washMarkup +
        strokeMarkup +
        "</svg>"
      );
      drawn++;
    }

    // Wavy crayon underlines inside headings or cards
    for (const ul of document.querySelectorAll(".ck-wavy-rule")) {
      const canvas = ul.closest("[data-canvas]");
      const w = ul.offsetWidth || 300, h = ul.offsetHeight || 16;
      const r = prng(parseInt(ul.dataset.seed || "33", 10));
      const color = cssVar(canvas, "--ck-" + (ul.dataset.crayon || "red")) || "#C8332B";
      const pts1 = [], pts2 = [];
      const steps = Math.max(10, Math.round(w / 24));
      for (let i = 0; i <= steps; i++) {
        const x = (w * i) / steps;
        const y = h * 0.5 + Math.sin(i * 1.15) * (h * 0.24) + (r() * 2 - 1) * 1.1;
        pts1.push(x.toFixed(1) + "," + y.toFixed(1));
        pts2.push(x.toFixed(1) + "," + (y + 1.8 + (r() * 2 - 1) * 1.0).toFixed(1));
      }
      ul.innerHTML =
        '<svg viewBox="0 0 ' + w + " " + h + '" width="100%" height="100%" preserveAspectRatio="none" aria-hidden="true">' +
        '<polyline points="' + pts1.join(" ") + '" fill="none" stroke="' + color +
        '" stroke-width="5.2" stroke-linecap="round" stroke-linejoin="round" opacity="0.88" filter="url(#ck-wax-rough)"/>' +
        '<polyline points="' + pts2.join(" ") + '" fill="none" stroke="' + color +
        '" stroke-width="2.6" stroke-linecap="round" stroke-dasharray="12 7 6 5" opacity="0.48"/></svg>';
      drawn++;
    }

    return { drawn };
  };
  drawCrayonCards.skName = "crayonDraw";

  const hasCjkOrphan = el => {
    const text = el.textContent.trim();
    if (!cjk.test(text) || text.length > 240) return false;
    const rows = new Map(), walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walk.nextNode())) {
      for (let i = 0; i < node.length; i++) {
        const ch = node.textContent[i];
        if (punct.test(ch)) continue;
        const range = document.createRange();
        range.setStart(node, i);
        range.setEnd(node, i + 1);
        const r = range.getBoundingClientRect();
        if (r.height < 0.5) continue;
        const key = [...rows.keys()].find(t => Math.abs(t - r.top) < r.height * 0.5);
        if (key === undefined) rows.set(r.top, [ch]);
        else rows.get(key).push(ch);
      }
    }
    if (rows.size < 2) return false;
    const last = rows.get(Math.max(...rows.keys()));
    return last.length === 1 && cjk.test(last[0]);
  };

  const multiAudit = async () => {
    const perCanvas = [];
    for (const canvas of document.querySelectorAll("[data-canvas]")) {
      if (canvas.dataset.audit !== "1") continue;
      const found = [];
      const S = canvas.getBoundingClientRect();
      const safe = (canvas.dataset.safe || "0 0 0 0").split(/\s+/).map(Number);
      const inner = { l: safe[3], t: safe[0], r: S.width - safe[1], b: S.height - safe[2] };

      const texts = [...canvas.querySelectorAll("[data-t]")].map(el => {
        const rects = window.skTextRects(el).map(b => rel(b, S));
        const ink = rects.map(u => {
          const d = (u.b - u.t) * 0.14;
          return { l: u.l, t: u.t + d, r: u.r, b: u.b - d };
        });
        return { el, id: el.dataset.t, group: el.dataset.group || "", rects, ink };
      });

      const keepouts = [...canvas.querySelectorAll("[data-keepout]")].map(el => ({
        el,
        id: el.dataset.keepout,
        rect: rel(el.getBoundingClientRect(), S),
      }));

      for (const t of texts) {
        if (!t.rects.length) continue;
        const u = union(t.rects);
        if (u.l < -1 || u.t < -1 || u.r > S.width + 1 || u.b > S.height + 1) {
          found.push({ kind: "outside-canvas", id: t.id, rect: box(u) });
        } else if (u.l < inner.l - 1 || u.t < inner.t - 1 || u.r > inner.r + 1 || u.b > inner.b + 1) {
          found.push({ kind: "outside-safe-area", id: t.id, rect: box(u) });
        }
        const style = getComputedStyle(t.el);
        if (style.overflow !== "visible" && (t.el.scrollWidth > t.el.clientWidth + 2 || t.el.scrollHeight > t.el.clientHeight + 2)) {
          found.push({ kind: "clipped", id: t.id });
        }
        if (t.el.hasAttribute("data-fit") || t.el.classList.contains("sk-title")) {
          if (hasCjkOrphan(t.el)) found.push({ kind: "orphan-last-line", id: t.id });
        }
        for (const k of keepouts) {
          if (t.el.contains(k.el) || k.el.contains(t.el)) continue;
          if (t.ink.some(r => hit(r, k.rect, 2))) {
            found.push({ kind: "over-keepout", id: t.id, other: k.id });
          }
        }
      }

      for (let i = 0; i < texts.length; i++) {
        for (let j = i + 1; j < texts.length; j++) {
          const a = texts[i], b = texts[j];
          if (a.el.contains(b.el) || b.el.contains(a.el) || (a.group && a.group === b.group)) continue;
          if (a.ink.some(ra => b.ink.some(rb => hit(ra, rb)))) {
            found.push({ kind: "text-overlap", id: a.id, other: b.id });
          }
        }
      }

      perCanvas.push({ scene: canvas.dataset.scene || "", issues: found });
    }
    return perCanvas;
  };
  multiAudit.skName = "multiAudit";

  window.skSteps.push(drawCrayonCards, multiAudit);
})();
