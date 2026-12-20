"""Local checks for the scene images: DOM audit script, colour fidelity probe, JPG copies, contact sheet.

This helper holds no templates or styles. It measures what the browser rendered and compares
the product pixels in each PNG with the photo that was supplied.
"""

from __future__ import annotations

from pathlib import Path

AUDIT_JS = r"""
(() => {
  const textRects = el => {
    const out = [], walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walk.nextNode())) {
      if (!node.textContent.trim()) continue;
      const r = document.createRange();
      r.selectNodeContents(node);
      for (const b of r.getClientRects()) if (b.width > 0.5 && b.height > 0.5) out.push(b);
    }
    return out;
  };
  const hit = (a, b) =>
    Math.min(a.right, b.right) - Math.max(a.left, b.left) > 2 &&
    Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 2;
  const audit = async () => {
    const cards = [];
    for (const card of document.querySelectorAll("[data-card]")) {
      const W = +card.dataset.w, H = +card.dataset.h, issues = [];
      const texts = [...card.querySelectorAll("[data-t]")].map(el => ({
        id: el.dataset.t, rects: textRects(el), size: parseFloat(getComputedStyle(el).fontSize),
      }));
      const prod = card.querySelector("[data-prod]");
      let product = null;
      if (prod) {
        const b = prod.getBoundingClientRect(), cs = getComputedStyle(prod);
        const nw = prod.naturalWidth, nh = prod.naturalHeight;
        product = { x: b.left, y: b.top, w: b.width, h: b.height, nw, nh };
        if (!nw || !nh) issues.push({ kind: "product-not-loaded" });
        else {
          if (nw !== +prod.dataset.nw || nh !== +prod.dataset.nh) issues.push({ kind: "product-size-mismatch", nw, nh });
          const drift = Math.abs(b.width / b.height - nw / nh) / (nw / nh);
          if (drift > 0.004) issues.push({ kind: "product-stretched", drift });
          if (b.width > nw + 1 || b.height > nh + 1) issues.push({ kind: "product-upscaled" });
        }
        if (cs.filter !== "none" || cs.opacity !== "1" || cs.mixBlendMode !== "normal" || cs.transform !== "none")
          issues.push({ kind: "product-style-altered" });
        if (b.left < -1 || b.top < -1 || b.right > W + 1 || b.bottom > H + 1) issues.push({ kind: "product-outside-canvas" });
        for (const t of texts) if (t.rects.some(r => hit(r, b))) issues.push({ kind: "text-over-product", id: t.id });
      } else issues.push({ kind: "product-missing" });
      for (const t of texts) {
        if (t.size < 21.5) issues.push({ kind: "text-too-small", id: t.id, size: t.size });
        for (const r of t.rects)
          if (r.left < 8 || r.top < 8 || r.right > W - 8 || r.bottom > H - 8) { issues.push({ kind: "text-outside-canvas", id: t.id }); break; }
      }
      for (let i = 0; i < texts.length; i++) for (let j = i + 1; j < texts.length; j++)
        if (texts[i].rects.some(r => texts[j].rects.some(q => hit(r, q))))
          issues.push({ kind: "text-overlap", id: texts[i].id, other: texts[j].id });
      for (const img of card.querySelectorAll("img")) if (!img.complete || !img.naturalWidth) issues.push({ kind: "image-not-loaded" });
      cards.push({ card: card.dataset.card, issues, product, wordBreak: getComputedStyle(document.body).wordBreak });
    }
    return cards;
  };
  audit.skName = "cards";
  window.skSteps.push(audit);
})();
"""


def load_reference(path: Path, cap: int = 2400):
    """Open the product photo the same way it is embedded: EXIF upright, capped, alpha kept."""
    from PIL import Image, ImageOps  # noqa: PLC0415

    with Image.open(path) as opened:
        img = ImageOps.exif_transpose(opened)
        img.load()
    if img.width > cap or img.height > cap:
        ratio = min(cap / float(img.width), cap / float(img.height))
        img = img.resize((max(1, int(round(img.width * ratio))), max(1, int(round(img.height * ratio)))),
                         Image.Resampling.LANCZOS)
    has_alpha = img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info)
    rgba = img.convert("RGBA")
    cutout = bool(has_alpha and rgba.getchannel("A").getextrema()[0] < 250)
    return rgba, cutout


def colour_probe(reference, png_path: Path, box: dict, grid: int = 7, patch: int = 12) -> dict:
    """Mean colour difference between the supplied photo and the product area of a rendered PNG."""
    from PIL import Image  # noqa: PLC0415

    x0, y0, w, h = box["x"], box["y"], box["w"], box["h"]
    ref = reference.resize((w, h), Image.Resampling.LANCZOS)
    with Image.open(png_path) as opened:
        shot = opened.convert("RGB").crop((x0, y0, x0 + w, y0 + h))
    diffs = []
    for gy in range(1, grid + 1):
        for gx in range(1, grid + 1):
            px = int(w * gx / (grid + 1.0)) - patch // 2
            py = int(h * gy / (grid + 1.0)) - patch // 2
            area = (px, py, px + patch, py + patch)
            if px < 0 or py < 0 or px + patch > w or py + patch > h:
                continue
            piece = ref.crop(area)
            if piece.getchannel("A").getextrema()[0] < 255:
                continue
            a = piece.convert("RGB").resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))
            b = shot.crop(area).resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))
            diffs.append(max(abs(a[i] - b[i]) for i in range(3)))
    if len(diffs) < 4:
        return {"measured": False, "patches": len(diffs)}
    diffs.sort()
    return {"measured": True, "patches": len(diffs), "mean_delta": round(sum(diffs) / len(diffs), 2),
            "p90_delta": diffs[int(len(diffs) * 0.9) - 1], "max_delta": diffs[-1]}


def write_jpg(png_path: Path, jpg_path: Path, quality: int = 92) -> None:
    from PIL import Image  # noqa: PLC0415

    with Image.open(png_path) as opened:
        opened.convert("RGB").save(jpg_path, format="JPEG", quality=quality, optimize=True, subsampling=0)


def write_contact_sheet(items: list, out_path: Path, row_h: int = 360, gap: int = 18, per_row: int = 4) -> None:
    """items: [(png path, width, height)]. A plain overview of the rendered files, nothing redrawn."""
    from PIL import Image  # noqa: PLC0415

    rows = [items[i:i + per_row] for i in range(0, len(items), per_row)]
    widths = [sum(int(round(w * row_h / float(h))) for _, w, h in row) + gap * (len(row) + 1) for row in rows]
    sheet = Image.new("RGB", (max(widths), gap + len(rows) * (row_h + gap)), (43, 20, 10))
    y = gap
    for row in rows:
        x = gap
        for path, w, h in row:
            tw = int(round(w * row_h / float(h)))
            with Image.open(path) as opened:
                sheet.paste(opened.convert("RGB").resize((tw, row_h), Image.Resampling.LANCZOS), (x, y))
            x += tw + gap
        y += row_h + gap
    sheet.save(out_path, format="JPEG", quality=88, optimize=True)
