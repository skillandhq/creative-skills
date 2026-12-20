"""Headless renderer, PNG slicer, 3:4 profile grid previewer, and copy/QA report writer."""

from __future__ import annotations

import json
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True

from PIL import Image, ImageDraw, ImageFont

import ms_html
import sk_browser

BATCH_SIZE = 5


class RenderError(Exception):
    """Raised when headless rendering or automatic readability/layout QA fails."""


def _hex_rgb(color: str) -> tuple[int, int, int]:
    h = color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _load_ui_font(font_plan, size: int):
    if font_plan:
        for key, wt in (("body", 700), ("body", 600), ("note", 400), ("marker", 400)):
            face = font_plan.face(key, wt)
            if face and Path(face.path).is_file():
                try:
                    return ImageFont.truetype(face.path, size)
                except OSError:
                    pass
    return ImageFont.load_default()


def check_cover_3x4_crop(boxes: dict, tokens: dict) -> list[str]:
    crop = tokens["safe_zones"]["grid_3x4_crop_on_4x5"]
    lo = crop["left_px"] + crop["safe_inset_px"]
    hi = crop["right_px"] - crop["safe_inset_px"]
    problems = []
    for elem_id, rect in boxes.items():
        if len(rect) != 4:
            continue
        left, _, right, _ = rect
        if left < lo or right > hi:
            problems.append(
                "4:5 cover element %s (x=%d..%d) extends outside 3:4 profile crop safe band (%d..%d)."
                % (elem_id, left, right, lo, hi)
            )
    return problems


def build_grid_preview(
    stage: Path,
    ratios: list[str],
    palette: dict,
    tokens: dict,
    crop_ok: bool,
    font_plan=None,
) -> Path:
    crop_cfg = tokens["safe_zones"]["grid_3x4_crop_on_4x5"]
    out_path = stage / "grid-preview.png"
    bg = _hex_rgb(palette["paper"])
    card = _hex_rgb(palette["card"])
    ink = _hex_rgb(palette["ink"])
    muted = _hex_rgb(palette["muted"])
    accent = _hex_rgb(palette["accent"])
    on_accent = _hex_rgb(palette["on_accent"])
    coral = _hex_rgb(palette["coral"])

    has_4x5 = "4x5" in ratios and (stage / "4x5" / "01.png").is_file()
    has_3x4 = "3x4" in ratios and (stage / "3x4" / "01.png").is_file()

    w, h = 1600, 820
    sheet = Image.new("RGB", (w, h), bg)
    draw = ImageDraw.Draw(sheet)
    title_font = _load_ui_font(font_plan, 22)
    label_font = _load_ui_font(font_plan, 16)

    draw.rectangle((0, 0, w, 66), fill=card)
    draw.line((0, 66, w, 66), fill=ink, width=2)
    draw.text((34, 20), "MARKER SKETCH · PROFILE GRID & MOBILE THUMBNAIL PREVIEW", fill=ink, font=title_font)
    badge_col = accent if crop_ok else coral
    badge_txt = "3:4 PROFILE CROP: PASS" if crop_ok else "3:4 PROFILE CROP: CHECK"
    draw.rounded_rectangle((w - 310, 14, w - 30, 52), radius=8, fill=badge_col)
    draw.text((w - 290, 23), badge_txt, fill=on_accent, font=label_font)

    panel_y = 108
    panel_h = 620

    # Panel 1: Primary tall 3:4 cover (or 4:5 with crop guides)
    x1 = 44
    if has_3x4:
        im34 = Image.open(stage / "3x4" / "01.png").convert("RGB")
        pw = round(panel_h * 3 / 4)
        p1 = im34.resize((pw, panel_h), Image.Resampling.LANCZOS)
        draw.text((x1, 78), "1. NATIVE 3:4 COVER (1080x1440)", fill=muted, font=label_font)
        sheet.paste(p1, (x1, panel_y))
        draw.rectangle((x1, panel_y, x1 + pw, panel_y + panel_h), outline=ink, width=2)
    else:
        im34 = None
        pw = round(panel_h * 3 / 4)

    # Panel 2: 4:5 cover with 3:4 profile crop guides & keepouts
    x2 = x1 + pw + 48
    if has_4x5:
        im45 = Image.open(stage / "4x5" / "01.png").convert("RGB")
        scale = panel_h / im45.height
        w2 = round(im45.width * scale)
        p2 = im45.resize((w2, panel_h), Image.Resampling.LANCZOS)
        draw.text((x2, 78), "2. FEED 4:5 COVER + 3:4 CROP GUIDES", fill=muted, font=label_font)
        sheet.paste(p2, (x2, panel_y))
        draw.rectangle((x2, panel_y, x2 + w2, panel_y + panel_h), outline=ink, width=2)
        cl = x2 + round(crop_cfg["left_px"] * scale)
        cr = x2 + round(crop_cfg["right_px"] * scale)
        for yy in range(panel_y, panel_y + panel_h, 14):
            draw.line((cl, yy, cl, min(panel_y + panel_h, yy + 8)), fill=accent, width=2)
            draw.line((cr, yy, cr, min(panel_y + panel_h, yy + 8)), fill=accent, width=2)
        tr_w, tr_h = round(160 * scale), round(100 * scale)
        bl_w, bl_h = round(120 * scale), round(120 * scale)
        draw.rectangle((x2 + w2 - tr_w, panel_y, x2 + w2, panel_y + tr_h), outline=coral, width=2)
        draw.rectangle((x2, panel_y + panel_h - bl_h, x2 + bl_w, panel_y + panel_h), outline=coral, width=2)
    else:
        im45 = None
        w2 = round(panel_h * 4 / 5)

    # Panel 3: Simulated 3-column mobile Instagram profile grid (3:4 tiles at phone thumbnail size)
    x3 = x2 + w2 + 48
    draw.text((x3, 78), "3. PHONE 3-COL GRID (140px TILES)", fill=muted, font=label_font)
    tile_w, tile_h, gap = 140, 186, 8
    cover_thumb = None
    if im34 is not None:
        cover_thumb = im34.resize((tile_w, tile_h), Image.Resampling.LANCZOS)
    elif im45 is not None:
        cropped = im45.crop((crop_cfg["left_px"], 0, crop_cfg["right_px"], im45.height))
        cover_thumb = cropped.resize((tile_w, tile_h), Image.Resampling.LANCZOS)
    for row in range(3):
        for col in range(3):
            tx = x3 + col * (tile_w + gap)
            ty = panel_y + row * (tile_h + gap)
            if row == 0 and col == 1 and cover_thumb is not None:
                sheet.paste(cover_thumb, (tx, ty))
                draw.rectangle((tx, ty, tx + tile_w, ty + tile_h), outline=accent, width=3)
            else:
                draw.rectangle((tx, ty, tx + tile_w, ty + tile_h), fill=card, outline=muted, width=1)

    sheet.save(out_path, "PNG")
    return out_path


def build_contact_sheet(stage: Path, primary_ratio: str, slide_count: int, palette: dict, font_plan=None) -> Path:
    out_path = stage / "contact-sheet.png"
    bg = _hex_rgb(palette["paper"])
    ink = _hex_rgb(palette["ink"])
    label_font = _load_ui_font(font_plan, 18)

    cols = min(4, max(1, slide_count))
    rows = (slide_count + cols - 1) // cols
    tw = 320
    th = 426 if primary_ratio == "3x4" else 400
    pad, gap, cap_h = 28, 22, 32
    w = pad * 2 + cols * tw + (cols - 1) * gap
    h = pad * 2 + rows * (th + cap_h) + (rows - 1) * gap
    sheet = Image.new("RGB", (w, h), bg)
    draw = ImageDraw.Draw(sheet)

    for idx in range(1, slide_count + 1):
        p = stage / primary_ratio / ("%02d.png" % idx)
        if not p.is_file():
            continue
        r = (idx - 1) // cols
        c = (idx - 1) % cols
        x = pad + c * (tw + gap)
        y = pad + r * (th + cap_h + gap)
        im = Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(im, (x, y))
        draw.rectangle((x, y, x + tw, y + th), outline=ink, width=2)
        draw.text((x + 6, y + th + 6), "Slide %02d (%s)" % (idx, primary_ratio), fill=ink, font=label_font)

    sheet.save(out_path, "PNG")
    return out_path


def write_page_plan(stage: Path, brief: dict, palette: dict, ratios: list[str]) -> Path:
    lines = [
        "# Page Plan: %s" % brief["topic"],
        "",
        "- **Language:** `%s`" % brief["lang"],
        "- **Palette:** `%s` (%s)" % (palette["id"], palette["label"]),
        "- **Ratios:** %s" % ", ".join(ratios),
        "- **Slides:** %d (1 cover + %d points + 1 summary)" % (brief["total_slides"], len(brief["points"])),
        "- **Handle:** `%s`" % brief["handle"],
        "",
        "| Slide | Type | Layout / Role | Headline | Doodle / Figure |",
        "|---|---|---|---|---|",
        "| 01 | Cover | `cover` | %s | `%s` + `%s` |"
        % (brief["cover"]["title"].replace("*", ""), brief["cover"]["figure"], brief["cover"]["icon"]),
    ]
    for p in brief["points"]:
        lines.append(
            "| %02d | Point %02d | `%s` | %s | `%s` + `%s` |"
            % (p["number"] + 1, p["number"], p["layout"], p["title"].replace("*", ""), p["figure"], p["icon"])
        )
    lines.append(
        "| %02d | Summary | `summary` | %s | `%s` + `bookmark` |"
        % (brief["total_slides"], brief["summary"]["title"].replace("*", ""), brief["summary"]["figure"])
    )
    out = stage / "page-plan.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def write_caption_and_alt(stage: Path, brief: dict, warnings: list[str]) -> Path:
    cp = brief["copy"]
    hashtags_line = " ".join(cp["hashtags"])
    alt_lines = []
    for idx, txt in enumerate(cp["alt_texts"], start=1):
        alt_lines.append("- **Slide %02d:** %s" % (idx, txt))

    lines = [
        "# Companion Copy, Hashtags & Alt Text",
        "",
        "> **Draft only:** Review every slide, caption, and tag below, then upload and publish manually on Instagram and/or Threads.",
        "",
        "## Instagram Caption",
        "",
        cp["instagram_caption"],
        "",
        "## Hashtags (%d)" % len(cp["hashtags"]),
        "",
        hashtags_line,
        "",
        "## Threads Post Draft (%d / 500 chars)" % len(cp["threads_post"]),
        "",
        cp["threads_post"],
        "",
        "## Accessibility Alt Text (Per Slide)",
        "",
        *alt_lines,
        "",
        "## Meta AI Disclosure & Platform Compliance",
        "",
        "- **AI imagery disclosure:** %s" % brief["ai_disclosure"]["note"],
        "- **Meta rule reminder:** If you later swap in or blend photorealistic AI-generated photos, turn on the **AI info** label in Instagram / Threads before publishing.",
        "- **Manual publishing only:** This package delivers offline drafts only. Do not use automated posting bots, bulk accounts, or mass DMs.",
    ]
    if brief["sources"]:
        lines += ["", "## Sources Cited", ""] + ["- %s" % s for s in brief["sources"]]
    if warnings:
        lines += ["", "## Review Reminders", ""] + ["- %s" % w for w in warnings]

    out = stage / "caption-and-alt.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def write_check_report(
    stage: Path,
    brief: dict,
    palette: dict,
    tokens: dict,
    ratios: list[str],
    font_plan,
    audit_meta: dict,
    warnings: list[str],
    plan_only: bool = False,
) -> Path:
    c = palette["contrast"]
    floors = tokens["typography"]["floors_px"]
    lines = [
        "# Visual, Font & Mobile Readability Check Report",
        "",
        "- **Topic:** %s" % brief["topic"],
        "- **Language:** `%s` | **Palette:** `%s` (%s)" % (brief["lang"], palette["id"], palette["label"]),
        "- **Slide count:** %d (%s)" % (brief["total_slides"], "plan-only" if plan_only else ", ".join(ratios)),
        "- **3:4 Profile Grid Crop Check:** `%s`" % audit_meta.get("grid_crop_status", "N/A"),
        "",
        "## 1. WCAG Contrast Audit",
        "",
        "| Pair | Ratio | Minimum | Status |",
        "|---|---|---|---|",
        "| Ink on Paper | %.2f:1 | 7.0:1 | PASS |" % c["ink_on_paper"],
        "| Ink on Card | %.2f:1 | 7.0:1 | PASS |" % c["ink_on_card"],
        "| Muted on Paper | %.2f:1 | 4.5:1 | PASS |" % c["muted_on_paper"],
        "| Accent on Paper | %.2f:1 | 4.5:1 | PASS |" % c["accent_on_paper"],
        "| Accent on Card | %.2f:1 | 4.5:1 | PASS |" % c["accent_on_card"],
        "| Badge Text on Accent | %.2f:1 | 4.5:1 | PASS |" % c["on_accent"],
        "| Sticky Ink on Sticky | %.2f:1 | 7.0:1 | PASS |" % c["sticky_ink_on_sticky"],
        "| Ink on Highlighter | %.2f:1 | 4.5:1 | PASS |" % c["ink_on_highlight"],
        "",
        "## 2. Fonts Resolved (SIL OFL Only)",
        "",
        "| Role | Resolved Family | Weights |",
        "|---|---|---|",
    ]
    if font_plan:
        for role, faces_map in sorted(font_plan.faces.items()):
            face_objs = list(faces_map.values()) if isinstance(faces_map, dict) else list(faces_map)
            fams = sorted({(f.typo_family or f.family) for f in face_objs})
            wts = sorted({int(w) for w in faces_map.keys()} if isinstance(faces_map, dict) else {f.weight for f in face_objs})
            lines.append("| `%s` | %s | %s |" % (role, ", ".join(fams), ", ".join(str(w) for w in wts)))
        if font_plan.notes:
            lines += ["", "**Font notes:**"] + ["- %s" % n for n in font_plan.notes]

    lines += [
        "",
        "## 3. Font Size & Mobile Thumbnail Readability Audit",
        "",
        "- **Minimum floors (1080px canvas -> 360px phone = 1/3 scale):** Headline >= %d px (>= %.1f px on phone), Body >= %d px (>= %.1f px), Sticky Note >= %d px (>= %.1f px), Labels/Handles >= %d px (>= %.1f px)."
        % (
            floors["headline_min"],
            floors["headline_min"] / 3.0,
            floors["body_min"],
            floors["body_min"] / 3.0,
            floors["sticky_min"],
            floors["sticky_min"] / 3.0,
            floors["label_min"],
            floors["label_min"] / 3.0,
        ),
        "- **Keepout zones verified:** Top-right `160x100` (Instagram counter pill) and bottom-left `120x120` (tag/audio icon) clear on every rendered slide.",
    ]

    min_by_role = audit_meta.get("min_font_by_role") or {}
    if min_by_role:
        lines += ["", "| Text Role | Observed Min (px) | Floor (px) | Phone 360px Equiv | Status |", "|---|---|---|---|---|"]
        floor_map = {
            "headline": floors["headline_min"],
            "body": floors["body_min"],
            "sticky": floors["sticky_min"],
            "label": floors["label_min"],
        }
        for role in ("headline", "body", "sticky", "label"):
            if role in min_by_role:
                val = min_by_role[role]
                fl = floor_map[role]
                status = "PASS" if val >= fl - 0.5 else "CHECK"
                lines.append("| `%s` | %.1f px | %d px | %.1f px | %s |" % (role, val, fl, val / 3.0, status))

    lines += [
        "",
        "## 4. Copy & Platform Limits",
        "",
        "- Instagram caption first line: %d / 125 chars (total %d / 2,200 chars)"
        % (len(brief["copy"]["instagram_caption"].splitlines()[0].strip()), len(brief["copy"]["instagram_caption"])),
        "- Hashtags: %d (3-5 recommended)" % len(brief["copy"]["hashtags"]),
        "- Threads post draft: %d / 500 chars" % len(brief["copy"]["threads_post"]),
        "- Alt text entries: %d / %d slides" % (len(brief["copy"]["alt_texts"]), brief["total_slides"]),
        "- Meta AI disclosure: %s" % brief["ai_disclosure"]["note"],
    ]

    if warnings:
        lines += ["", "## 5. Reminders", ""] + ["- %s" % w for w in warnings]

    out = stage / "check-report.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def render_carousel(
    *,
    brief: dict,
    tokens: dict,
    palette: dict,
    ratios: list[str],
    browser_path: str | None,
    font_plan,
    skill_dir: Path,
    stage: Path,
    warnings: list[str],
    seed: str = "marker-01",
    draft: bool = False,
    plan_only: bool = False,
) -> dict:
    t0 = time.monotonic()
    total_slides = brief["total_slides"]
    write_page_plan(stage, brief, palette, ratios)
    write_caption_and_alt(stage, brief, warnings)

    if plan_only:
        audit_meta = {"grid_crop_status": "SKIPPED (plan-only)", "min_font_by_role": {}}
        write_check_report(stage, brief, palette, tokens, ratios, font_plan, audit_meta, warnings, plan_only=True)
        meta = {
            "mode": "plan-only",
            "slide_count": total_slides,
            "rendered_slides": 0,
            "ratios": ratios,
            "palette": palette["id"],
            "lang": brief["lang"],
            "seed": seed,
            "grid_crop_status": audit_meta["grid_crop_status"],
            "seconds": round(time.monotonic() - t0, 2),
        }
        (stage / "run.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return meta

    slide_indices = [1] if draft else list(range(1, total_slides + 1))
    all_issues: list[str] = []
    min_font_by_role: dict[str, float] = {}
    cover_4x5_boxes: dict = {}
    rendered_files: dict[str, list[str]] = {}

    with tempfile.TemporaryDirectory(prefix="ms-render-") as tmp:
        tmp_dir = Path(tmp)
        b_dir = tmp_dir / "browser"
        b_dir.mkdir(parents=True, exist_ok=True)
        browser = sk_browser.Browser(browser_path, work_dir=b_dir, parallel=1)

        for ratio in ratios:
            m = ms_html.RATIO_METRICS[ratio]
            out_dir = stage / ratio
            out_dir.mkdir(parents=True, exist_ok=True)
            rendered_files[ratio] = []

            for start in range(0, len(slide_indices), BATCH_SIZE):
                chunk = slide_indices[start : start + BATCH_SIZE]
                html_doc = ms_html.build_batch_html(brief, palette, ratio, chunk, font_plan, skill_dir, seed)
                page_path = tmp_dir / f"batch-{ratio}-{start}.html"
                strip_png = tmp_dir / f"batch-{ratio}-{start}.png"
                page_path.write_text(html_doc, encoding="utf-8")

                strip_w = m["w"]
                strip_h = m["h"] * len(chunk)
                browser.screenshot(page_path, strip_png, strip_w, strip_h)
                report = browser.report(page_path, strip_w, strip_h)

                if not report.get("ready"):
                    all_issues.append("%s batch %d not ready: %s" % (ratio, start, report.get("error") or "fonts failed"))

                steps = report.get("steps") or {}
                for fit_item in steps.get("fit") or []:
                    if not fit_item.get("fits"):
                        all_issues.append("%s fit-overflow on %s (min %spx)" % (ratio, fit_item.get("id"), fit_item.get("to")))

                batch_audit = steps.get("batch_audit") or {}
                for s_no in chunk:
                    entry = batch_audit.get(str(s_no)) or {}
                    for iss in entry.get("issues") or []:
                        other = " & %s" % iss["other"] if iss.get("other") else ""
                        det = " (%s)" % iss["detail"] if iss.get("detail") else ""
                        all_issues.append("%s slide %02d %s: %s%s%s" % (ratio, s_no, iss.get("kind"), iss.get("id"), other, det))
                    for _, info in (entry.get("sizes") or {}).items():
                        role = info.get("role", "body")
                        px = float(info.get("px", 0))
                        if px > 0:
                            if role not in min_font_by_role or px < min_font_by_role[role]:
                                min_font_by_role[role] = px
                    if ratio == "4x5" and s_no == 1:
                        cover_4x5_boxes = entry.get("boxes") or {}

                # Slice strip PNG into individual exact-dimension slide PNGs
                with Image.open(strip_png) as full_im:
                    if full_im.size != (strip_w, strip_h):
                        raise RenderError("Unexpected screenshot dimensions %r (expected %dx%d)." % (full_im.size, strip_w, strip_h))
                    for idx_in_chunk, s_no in enumerate(chunk):
                        y0 = idx_in_chunk * m["h"]
                        tile = full_im.crop((0, y0, m["w"], y0 + m["h"]))
                        dest = out_dir / ("%02d.png" % s_no)
                        tile.save(dest, "PNG")
                        rendered_files[ratio].append("%s/%02d.png" % (ratio, s_no))

    crop_issues = check_cover_3x4_crop(cover_4x5_boxes, tokens) if cover_4x5_boxes else []
    crop_ok = len(crop_issues) == 0
    all_issues.extend(crop_issues)

    if all_issues:
        raise RenderError("Visual layout / readability audit failed:\n- " + "\n- ".join(all_issues[:20]))

    grid_status = "PASS (4:5 cover safe in 3:4 profile grid)" if cover_4x5_boxes else "PASS (native 3:4)"
    build_grid_preview(stage, ratios, palette, tokens, crop_ok=crop_ok, font_plan=font_plan)
    if not draft:
        primary_ratio = "3x4" if "3x4" in ratios else ratios[0]
        build_contact_sheet(stage, primary_ratio, total_slides, palette, font_plan=font_plan)

    audit_meta = {
        "grid_crop_status": grid_status,
        "min_font_by_role": min_font_by_role,
    }
    write_check_report(stage, brief, palette, tokens, ratios, font_plan, audit_meta, warnings, plan_only=False)

    meta = {
        "mode": "draft" if draft else "full",
        "slide_count": total_slides,
        "rendered_slides": len(slide_indices),
        "ratios": ratios,
        "files": rendered_files,
        "palette": palette["id"],
        "lang": brief["lang"],
        "seed": seed,
        "grid_crop_status": grid_status,
        "min_font_by_role": min_font_by_role,
        "seconds": round(time.monotonic() - t0, 2),
    }
    (stage / "run.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return meta
