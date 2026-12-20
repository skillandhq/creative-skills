/* Mesh Gradient Static Ad Creative browser-side audit step.
 * Measures text bounding area share, mobile readability at 330 px,
 * WCAG 2.1 contrast on every text node, and CTA pill clarity.
 */
(() => {
  const parseRgb = (str) => {
    if (!str) return null;
    const m = str.match(/rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)(?:\s*,\s*([\d.]+))?\s*\)/);
    if (!m) return null;
    return [Number(m[1]), Number(m[2]), Number(m[3]), m[4] === undefined ? 1 : Number(m[4])];
  };

  const hexToRgb = (hexStr) => {
    const h = (hexStr || "").replace("#", "").trim();
    if (h.length !== 6) return [18, 22, 48, 1];
    return [
      parseInt(h.slice(0, 2), 16),
      parseInt(h.slice(2, 4), 16),
      parseInt(h.slice(4, 6), 16),
      1,
    ];
  };

  const blendOver = (fg, bg) => {
    const a = fg[3];
    return [
      fg[0] * a + bg[0] * (1 - a),
      fg[1] * a + bg[1] * (1 - a),
      fg[2] * a + bg[2] * (1 - a),
      1,
    ];
  };

  const relLum = (rgb) => {
    const ch = rgb.slice(0, 3).map((v) => {
      const s = v / 255;
      return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2];
  };

  const contrastRatio = (fg, bg) => {
    const l1 = relLum(fg);
    const l2 = relLum(bg);
    const hi = Math.max(l1, l2);
    const lo = Math.min(l1, l2);
    return (hi + 0.05) / (lo + 0.05);
  };

  const effectiveBg = (el) => {
    const canvas = document.querySelector("[data-canvas]");
    const baseRgb = hexToRgb(canvas && canvas.dataset ? canvas.dataset.bgHex : "#141834");
    const stack = [];
    let cur = el;
    while (cur && cur.nodeType === 1 && cur !== canvas) {
      const bg = parseRgb(getComputedStyle(cur).backgroundColor);
      if (bg && bg[3] > 0.02) {
        stack.unshift(bg);
        if (bg[3] > 0.98) break;
      }
      cur = cur.parentElement;
    }
    let acc = baseRgb;
    for (const layer of stack) {
      acc = blendOver(layer, acc);
    }
    return acc;
  };

  const meshAudit = async () => {
    const canvas = document.querySelector("[data-canvas]") || document.documentElement;
    const rect = canvas.getBoundingClientRect();
    const canvasW = rect.width || 1080;
    const canvasH = rect.height || 1080;
    const canvasArea = canvasW * canvasH;
    const mobileScale = 330 / canvasW;
    const minFontReq = parseFloat((canvas.dataset && canvas.dataset.minFont) || "20") || 20;
    const largePxReq = parseFloat((canvas.dataset && canvas.dataset.largePx) || "48") || 48;

    const nodes = [...document.querySelectorAll("[data-t]")];
    let textArea = 0;
    let minFontPx = 9999;
    let headlinePx = 0;
    let minContrast = 99;
    let ctaContrast = null;
    let ctaFontPx = null;
    const contrastIssues = [];
    const readabilityIssues = [];
    const textsFound = [];

    for (const el of nodes) {
      const txt = (el.textContent || "").trim();
      if (!txt) continue;
      textsFound.push({ id: el.dataset.t, text: txt });
      const cs = getComputedStyle(el);
      const fs = parseFloat(cs.fontSize) || 0;
      if (fs > 0 && fs < minFontPx) minFontPx = fs;
      if (el.dataset.role === "headline" && fs > headlinePx) headlinePx = fs;

      const box = el.getBoundingClientRect();
      textArea += Math.max(0, box.width) * Math.max(0, box.height);

      const fg = parseRgb(cs.color);
      const bg = effectiveBg(el);
      if (fg && bg) {
        const cr = contrastRatio(fg, bg);
        if (cr < minContrast) minContrast = cr;
        const isCta = el.dataset.t === "cta";
        if (isCta) {
          ctaContrast = Math.round(cr * 100) / 100;
          ctaFontPx = Math.round(fs);
        }
        const req = isCta ? 4.5 : (fs >= largePxReq ? 3.0 : 4.5);
        if (cr < req - 0.05) {
          contrastIssues.push({
            id: el.dataset.t,
            ratio: Math.round(cr * 100) / 100,
            required: req,
            fontSize: Math.round(fs),
          });
        }
      }

      if (fs > 0 && fs < minFontReq) {
        readabilityIssues.push({
          id: el.dataset.t,
          fontSize: Math.round(fs),
          at330: Math.round(fs * mobileScale * 10) / 10,
        });
      }
    }

    const textAreaPct = Math.round((textArea / Math.max(1, canvasArea)) * 1000) / 10;
    const headlineAt330 = Math.round(headlinePx * mobileScale * 10) / 10;
    const minBodyAt330 = minFontPx < 9999 ? Math.round(minFontPx * mobileScale * 10) / 10 : 0;

    return {
      canvas: [Math.round(canvasW), Math.round(canvasH)],
      textAreaPct,
      headlinePx: Math.round(headlinePx),
      headlineAt330,
      minFontPx: minFontPx < 9999 ? Math.round(minFontPx) : 0,
      minBodyAt330,
      minContrast: minContrast < 99 ? Math.round(minContrast * 100) / 100 : null,
      ctaContrast,
      ctaFontPx,
      contrastIssues,
      readabilityIssues,
      textsFound,
    };
  };

  meshAudit.skName = "mesh";
  window.skSteps.push(meshAudit);
})();
