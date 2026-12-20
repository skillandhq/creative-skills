"""Readability verification and mobile thumbnail preview-check sheet for Bento Cards Tutorial Video Cover."""
from __future__ import annotations

import html
from pathlib import Path

import bc_color
import sk_browser

TEXT_IDS = {
    "main": "main title",
    "badge": "step/metric badge",
    "duration": "duration/tool badge",
    "outcome": "outcome summary",
    "channel": "channel name",
}


def problems(report: dict, zones: list[dict]) -> list[str]:
    hard = {z["id"]: z["label"] for z in zones if z.get("hard")}
    soft = {z["id"]: z["label"] for z in zones if not z.get("hard")}
    found = []
    steps = report.get("steps") or {}
    if not report.get("ready"):
        found.append("page was not ready (%s)" % (report.get("error") or "fonts did not load"))
    for item in steps.get("fit") or []:
        if not item.get("fits"):
            ident = TEXT_IDS.get(item.get("id"), item.get("id"))
            found.append("%s does not fit at minimum readable size (%s px)" % (ident, item.get("to")))
    for item in (steps.get("audit") or {}).get("issues", []):
        kind, ident, other = item.get("kind"), item.get("id"), item.get("other")
        name = TEXT_IDS.get(ident, ident)
        if kind == "over-keepout":
            if other in hard:
                found.append("%s overlaps the %s" % (name, hard[other]))
            elif other in soft:
                if ident == "main":
                    found.append("main title overlaps the %s" % soft[other])
            else:
                found.append("%s covers the %s" % (name, "screenshot tile" if other == "shot" else other))
        elif kind == "outside-canvas":
            found.append("%s runs off the cover canvas" % name)
        elif kind == "outside-safe-area":
            found.append("%s enters the platform edge margin" % name)
        elif kind == "clipped":
            found.append("%s is clipped inside its bento card" % name)
        elif kind == "orphan-last-line":
            found.append("%s ends with a single orphan character on the last line" % name)
        elif kind == "text-overlap":
            found.append("%s overlaps %s" % (name, TEXT_IDS.get(other, other)))
    return list(dict.fromkeys(found))


def main_px(report: dict) -> float:
    for item in (report.get("steps") or {}).get("fit") or []:
        if item.get("id") == "main":
            return float(item.get("to") or 0)
    return 0.0


def main_box(report: dict) -> list[int] | None:
    return ((report.get("steps") or {}).get("audit") or {}).get("boxes", {}).get("main")


def min_main_px(fmt_cfg: dict, cjk: bool) -> int:
    width = fmt_cfg["canvas"][0]
    smallest = min(e["size"][0] for e in fmt_cfg["list_sizes"])
    need = fmt_cfg["min_text_px"]["cjk" if cjk else "latin"]
    return int(-(-need * width // smallest))


def list_verdicts(px: float, fmt_cfg: dict, cjk: bool) -> list[dict]:
    width = fmt_cfg["canvas"][0]
    need = fmt_cfg["min_text_px"]["cjk" if cjk else "latin"]
    rows = []
    for entry in fmt_cfg["list_sizes"]:
        shown = px * entry["size"][0] / width
        rows.append(
            {
                "id": entry["id"],
                "label": entry["label"],
                "size": entry["size"],
                "shown_px": round(shown, 1),
                "needs_px": need,
                "pass": shown >= need - 0.05,
            }
        )
    return rows


def _pixels(image):
    getter = getattr(image, "get_flattened_data", None)
    return list(getter() if getter else image.getdata())


def small_contrast(png: Path, box, fmt_cfg: dict) -> float:
    """Measure luminance contrast inside the main title box at the smallest list width."""
    from PIL import Image

    width, height = fmt_cfg["canvas"]
    smallest = min(fmt_cfg["list_sizes"], key=lambda e: e["size"][0])
    tw, th = smallest["size"]
    with Image.open(png) as image:
        rgb = image.convert("RGB")
        if smallest.get("crop") == "grid" and "grid_crop" in fmt_cfg:
            gx, gy, gw, gh = fmt_cfg["grid_crop"]
            sx = rgb.width / width
            sy = rgb.height / height
            rgb = rgb.crop((round(gx * sx), round(gy * sy), round((gx + gw) * sx), round((gy + gh) * sy)))
            l, t, r, b = box[0] - gx, box[1] - gy, box[2] - gx, box[3] - gy
            base_w, base_h = gw, gh
        else:
            l, t, r, b = box
            base_w, base_h = width, height
        small = rgb.resize((tw, th), Image.LANCZOS)
    kx, ky = tw / base_w, th / base_h
    cl = max(0, int(l * kx))
    ct = max(0, int(t * ky))
    cr = min(tw, max(cl + 1, round(r * kx)))
    cb = min(th, max(ct + 1, round(b * ky)))
    part = small.crop((cl, ct, cr, cb))
    values = sorted(_pixels(part.convert("L")))
    if not values:
        return 0.0
    dark = values[int(len(values) * 0.08)]
    light = values[min(len(values) - 1, int(len(values) * 0.92))]
    return round(bc_color.contrast((dark, dark, dark), (light, light, light)), 2)


def esc(text) -> str:
    return html.escape(str(text), quote=True)


def _save_thumb(img, path: Path) -> str:
    img.save(path, "PNG")
    return path.resolve().as_uri()


def _zone_overlays(fmt_cfg: dict, disp_w: int, disp_h: int) -> str:
    cw, ch = fmt_cfg["canvas"]
    kx, ky = disp_w / cw, disp_h / ch
    parts = []
    for z in fmt_cfg["keepouts"]:
        l, t, w, h = z["box"]
        cls = "zone" if z.get("hard") else "zone soft"
        parts.append(
            '<i class="%s" style="left:%.1fpx;top:%.1fpx;width:%.1fpx;height:%.1fpx"></i>'
            % (cls, l * kx, t * ky, w * kx, h * ky)
        )
    if "grid_crop" in fmt_cfg:
        gx, gy, gw, gh = fmt_cfg["grid_crop"]
        parts.append(
            '<i class="grid-box" style="left:%.1fpx;top:%.1fpx;width:%.1fpx;height:%.1fpx"></i>'
            % (gx * kx, gy * ky, gw * kx, gh * ky)
        )
    return "".join(parts)


def preview_sheet(
    items: list[dict],
    info: dict,
    platforms: dict,
    work: Path,
    out: Path,
    browser,
    fonts_css: str,
    family: str,
    specs,
) -> Path:
    """Build combined preview-check PNG with safe-zone overlays and phone list thumbnails on light/dark UI."""
    from PIL import Image

    sheet_w = 1920
    top_cards = []
    list_rows = []
    all_ok = all(row["pass"] for item in items for row in item["verdicts"])

    for item in items:
        fmt = item["format"]
        cfg = platforms["formats"][fmt]
        cw, ch = cfg["canvas"]
        target_h = 340
        disp_w = round(target_h * cw / ch)
        if disp_w > 640:
            disp_w = 640
            target_h = round(disp_w * ch / cw)
        with Image.open(item["png"]) as img:
            rgb = img.convert("RGB")
            big_uri = _save_thumb(rgb.resize((disp_w, target_h), Image.LANCZOS), work / ("chk-%s-big.png" % fmt))
            small_uris = {}
            for entry in cfg["list_sizes"]:
                src = rgb
                if entry.get("crop") == "grid" and "grid_crop" in cfg:
                    gx, gy, gw, gh = cfg["grid_crop"]
                    sx, sy = rgb.width / cw, rgb.height / ch
                    src = rgb.crop((round(gx * sx), round(gy * sy), round((gx + gw) * sx), round((gy + gh) * sy)))
                tw, th = entry["size"]
                small_uris[entry["id"]] = _save_thumb(
                    src.resize((tw, th), Image.LANCZOS), work / ("chk-%s-%s.png" % (fmt, entry["id"]))
                )

        top_cards.append(
            '<div class="top-card">'
            '<div class="cap"><b>%s</b> &middot; %dx%d &middot; layout %s &middot; title %d px &middot; contrast %.1f:1</div>'
            '<div class="big" style="width:%dpx;height:%dpx">'
            '<img src="%s" width="%d" height="%d">%s</div>'
            '</div>'
            % (
                esc(cfg["label"]),
                item["pixel_size"][0],
                item["pixel_size"][1],
                item["variant"],
                round(item["main_px"]),
                item["small_contrast"],
                disp_w,
                target_h,
                big_uri,
                disp_w,
                target_h,
                _zone_overlays(cfg, disp_w, target_h),
            )
        )

        tone_blocks = []
        badge_cfg = cfg.get("badge")
        for tone in ("light", "dark"):
            cells = []
            for row in item["verdicts"]:
                tw, th = row["size"]
                badge_div = ""
                if badge_cfg:
                    bw, bh = badge_cfg["size"]
                    bm = badge_cfg["margin"]
                    badge_div = '<i class="dur" style="right:%dpx;bottom:%dpx;width:%dpx;height:%dpx"></i>' % (bm, bm, bw, bh)
                mark = "readable" if row["pass"] else "too small"
                cells.append(
                    '<div class="cell" style="width:%dpx">'
                    '<div class="th" style="width:%dpx;height:%dpx">'
                    '<img src="%s" width="%d" height="%d">%s</div>'
                    '<div class="vl">%s (%d&times;%d)<br>%.1f px &middot; <b class="%s">%s</b></div>'
                    '</div>'
                    % (
                        max(tw, 134),
                        tw,
                        th,
                        small_uris[row["id"]],
                        tw,
                        th,
                        badge_div,
                        esc(row["label"]),
                        tw,
                        th,
                        row["shown_px"],
                        "ok" if row["pass"] else "no",
                        mark,
                    )
                )
            tone_blocks.append('<div class="tone %s">%s</div>' % (tone, "".join(cells)))

        row_h = 410 if fmt == "9x16" else (330 if fmt == "3x4" else 300)
        list_rows.append(
            '<div class="row" style="min-height:%dpx">'
            '<div class="lab"><b>%s</b><br><span>%s</span></div>%s</div>'
            % (row_h, esc(fmt), esc(cfg["label"]), "".join(tone_blocks))
        )

    sheet_h = 560 + sum((428 if i["format"] == "9x16" else (348 if i["format"] == "3x4" else 318)) for i in items)
    css = fonts_css + """
*{box-sizing:border-box;margin:0;padding:0}
html{color-scheme:light}
html,body{width:%(w)dpx;height:%(h)dpx;overflow:hidden;background:#EDF2F8;color:#101828;font-family:"%(family)s",sans-serif}
.head{height:84px;padding:24px 40px;display:flex;justify-content:space-between;align-items:baseline;font-size:26px;font-weight:700}
.head .verdict{font-size:21px;font-weight:700}
.head .pass{color:#15803D}.head .fail{color:#DC2626}
.tops{display:flex;gap:34px;padding:4px 40px 10px;align-items:flex-end}
.cap{font-size:17px;margin-bottom:8px;color:#1F2937}
.big{position:relative;border-radius:14px;overflow:hidden;box-shadow:0 4px 16px rgba(16,24,40,.14);background:#FFFFFF;border:1px solid #D2DCEB}
.big img{display:block}
.zone{position:absolute;background:rgba(220,38,38,.16);outline:2px solid rgba(220,38,38,.86);outline-offset:-2px}
.zone.soft{background:rgba(234,88,12,.10);outline:2px dashed rgba(234,88,12,.90)}
.grid-box{position:absolute;outline:2px dashed rgba(29,86,200,.85);outline-offset:-2px;pointer-events:none}
.note{padding:8px 40px 14px;font-size:16px;color:#475467}
.row{display:flex;align-items:stretch;margin:0 40px 16px;border-radius:16px;overflow:hidden;box-shadow:0 2px 10px rgba(16,24,40,.08);border:1px solid #D2DCEB}
.lab{width:152px;padding:16px 14px;background:#E2E8F2;font-size:15px;flex-shrink:0}
.lab b{font-size:22px;display:block;margin-bottom:6px}
.lab span{color:#344054;line-height:1.35}
.tone{flex:1;display:flex;gap:14px;align-items:flex-start;padding:16px 14px}
.tone.light{background:#FFFFFF;color:#101828}
.tone.dark{background:#0D1117;color:#F3F4F6}
.th{position:relative;border-radius:8px;overflow:hidden;box-shadow:0 2px 6px rgba(0,0,0,.18)}
.th img{display:block}
.dur{position:absolute;background:rgba(0,0,0,.84);border-radius:4px}
.vl{font-size:14px;margin-top:8px;line-height:1.35}
.ok{color:#16A34A}.no{color:#E11D48}
""" % {"w": sheet_w, "h": sheet_h, "family": family}

    verdict = "All formats clear keepouts and pass phone list readability" if all_ok else "Some list sizes are too small"
    body = (
        '<div class="head"><div>Bento Cards Readability &amp; Safe-Zone Check &middot; %s</div>'
        '<span class="verdict %s">%s</span></div>'
        '<div class="tops">%s</div>'
        '<div class="note">Red overlays: hard platform keepouts (YouTube duration badge &amp; progress bar; '
        'Shorts/Reels/Douyin rails &amp; captions; WeChat 3:4 margins &amp; bottom strip). '
        'Orange dashes: secondary keepouts. Blue dashes on 9:16: center 3:4 grid crop. '
        'Below: mobile feed &amp; channel list previews on light and dark grounds.</div>%s'
        % (
            esc(info["topic"]),
            "pass" if all_ok else "fail",
            verdict,
            "".join(top_cards),
            "".join(list_rows),
        )
    )
    page = work / "preview-check.html"
    page.write_text(
        sk_browser.page_html(body, css=css, lang=info["lang"], fonts=specs, title="preview-check"),
        encoding="utf-8",
    )
    browser.screenshot(page, out, sheet_w, sheet_h)
    return out
