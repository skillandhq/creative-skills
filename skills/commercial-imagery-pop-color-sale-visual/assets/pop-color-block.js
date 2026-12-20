/* Pop Color Block (撞色快闪) browser-side audit step (version 1).
 * Reusable across Pop Color Block skills (IMG-008, IMG-090, IMG-227).
 * Measures text coverage, mobile readability at 330px width, font sizes,
 * WCAG 2.1 contrast against opaque block backgrounds, and unaltered product imaging.
 */
(() => {
  const parseRgb = (str) => {
    if (!str) return null;
    const m = str.match(
      /rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)(?:\s*,\s*([\d.]+))?\s*\)/
    );
    if (!m) return null;
    return [Number(m[1]), Number(m[2]), Number(m[3]), m[4] === undefined ? 1 : Number(m[4])];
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

  const hexToRgb = (hex) => {
    const h = (hex || "").replace("#", "");
    if (h.length !== 6) return null;
    return [
      parseInt(h.slice(0, 2), 16),
      parseInt(h.slice(2, 4), 16),
      parseInt(h.slice(4, 6), 16),
      1,
    ];
  };

  const effectiveBg = (el) => {
    const canvas = document.querySelector("[data-canvas]");
    let cur = el;
    while (cur && cur.nodeType === 1 && cur !== canvas) {
      if (cur.dataset && cur.dataset.bgHex) {
        const parsed = hexToRgb(cur.dataset.bgHex);
        if (parsed) return parsed;
      }
      const bg = parseRgb(getComputedStyle(cur).backgroundColor);
      if (bg && bg[3] > 0.85) return bg;
      cur = cur.parentElement;
    }
    if (canvas && canvas.dataset && canvas.dataset.bgHex) {
      const parsed = hexToRgb(canvas.dataset.bgHex);
      if (parsed) return parsed;
    }
    return [249, 248, 242, 1];
  };

  const popAudit = async () => {
    const canvas = document.querySelector("[data-canvas]") || document.documentElement;
    const rect = canvas.getBoundingClientRect();
    const canvasW = rect.width || 1600;
    const canvasH = rect.height || 1600;
    const canvasArea = canvasW * canvasH;
    const mobileScale = 330 / canvasW;
    const minFontThreshold = canvasW <= 850 ? 18 : 34;
    const largeTextThreshold = canvasW <= 850 ? 36 : 72;

    const nodes = [...document.querySelectorAll("[data-t]")];
    let textArea = 0;
    let minFontPx = 9999;
    let headlinePx = 0;
    let minContrast = 99;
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
        const req = fs >= largeTextThreshold ? 3.0 : 4.5;
        if (cr < req - 0.05) {
          contrastIssues.push({
            id: el.dataset.t,
            ratio: Math.round(cr * 100) / 100,
            required: req,
            fontSize: Math.round(fs),
          });
        }
      }

      if (fs > 0 && fs < minFontThreshold) {
        readabilityIssues.push({
          id: el.dataset.t,
          fontSize: Math.round(fs),
          at330: Math.round(fs * mobileScale * 10) / 10,
        });
      }
    }

    // Verify product photos have zero CSS color mutation or distortion
    let productColorIntact = true;
    for (const img of document.querySelectorAll("img.pcb-product-img, img.pcb-product-photo")) {
      const cs = getComputedStyle(img);
      if (cs.filter !== "none" || cs.mixBlendMode !== "normal" || parseFloat(cs.opacity) < 0.99) {
        productColorIntact = false;
      }
    }

    // Measure detail sections if present
    const sections = [...document.querySelectorAll("[data-section]")].map((sec) => {
      const r = sec.getBoundingClientRect();
      return {
        id: sec.dataset.section,
        top: Math.round(r.top - rect.top),
        bottom: Math.round(r.bottom - rect.top),
        height: Math.round(r.height),
      };
    });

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
      contrastIssues,
      readabilityIssues,
      productColorIntact,
      sections,
      textsFound,
    };
  };

  popAudit.skName = "pop";
  window.skSteps.push(popAudit);
})();
