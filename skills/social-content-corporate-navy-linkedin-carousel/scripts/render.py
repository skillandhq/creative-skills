"""Corporate Navy Industry Insight Carousel for LinkedIn (SOC-093).

Execution order:
  --check-env              offline tool & font check, 0 material reads, 0 network, exit 2 on gaps
  <brief> --out DIR 
                           tool check -> output dir check -> read brief/images
                           -> pure-function M4-HTML-SVG assembly -> safe data-asset-id slot binding
                           -> headless Chrome/Edge PDF + PNGs + 16:9 overview + DOM/PDF audit -> atomic commit.

Exit codes: 0 success, 1 layout/DOM/PDF verification failed (nothing written), 2 tool/licence/input error.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _core_assembly import (  # noqa: E402
    InsightValidationError,
    SUPPORTED_LANGS,
    SUPPORTED_SIZES,
    THEME_NAMES,
    assemble_corporate_navy_carousel,
)
from _skill_environment import check_environment as framework_check  # noqa: E402
import cn_pdf  # noqa: E402
import sk_assets  # noqa: E402
import sk_browser  # noqa: E402
import sk_env  # noqa: E402
import sk_fonts  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

SKILL_NAME = "social-content-corporate-navy-linkedin-carousel"
SKILL_VERSION = "0.9.0"
ASSETS = Path(__file__).resolve().parents[1] / "assets"
REQUIREMENTS = ("pillow",)

AUDIT_JS = r"""
(() => {
  const textRects = el => {
    const out = [], walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walk.nextNode())) {
      if (!node.textContent.trim()) continue;
      const r = document.createRange();
      r.selectNodeContents(node);
      for (const b of r.getClientRects()) {
        if (b.width > 0.5 && b.height > 0.5) out.push(b);
      }
    }
    return out;
  };
  const hit = (a, b) =>
    Math.min(a.right, b.right) - Math.max(a.left, b.left) > 2.0 &&
    Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 2.0;

  const audit = async () => {
    const slides = [];
    for (const card of document.querySelectorAll("[data-slide]")) {
      const W = +card.dataset.w, H = +card.dataset.h;
      const area = card.getBoundingClientRect();
      const safe = (card.dataset.safe || "16 16 16 16").split(" ").map(Number);
      const issues = [];
      const rel = b => ({
        left: b.left - area.left,
        top: b.top - area.top,
        right: b.right - area.left,
        bottom: b.bottom - area.top
      });
      const texts = [...card.querySelectorAll("[data-t]")].map(el => ({
        el,
        id: el.dataset.t,
        rects: textRects(el).map(rel)
      }));
      for (const x of texts) {
        if (!x.rects.length) continue;
        const u = x.rects.reduce((a, b) => ({
          left: Math.min(a.left, b.left),
          top: Math.min(a.top, b.top),
          right: Math.max(a.right, b.right),
          bottom: Math.max(a.bottom, b.bottom)
        }));
        if (u.left < -2 || u.top < -2 || u.right > W + 2 || u.bottom > H + 2) {
          issues.push({kind: "outside-canvas", id: x.id, box: [Math.round(u.left), Math.round(u.top), Math.round(u.right), Math.round(u.bottom)]});
        } else if (u.left < safe[3] - 4 || u.top < safe[0] - 4 || u.right > W - safe[1] + 4 || u.bottom > H - safe[2] + 4) {
          issues.push({kind: "outside-safe-area", id: x.id});
        }
        if (x.el.scrollHeight > x.el.clientHeight + 4 || x.el.scrollWidth > x.el.clientWidth + 4) {
          const ov = getComputedStyle(x.el).overflow;
          if (ov === "hidden" || ov === "clip") {
            issues.push({kind: "clipped", id: x.id});
          }
        }
      }
      for (let i = 0; i < texts.length; i++) {
        for (let j = i + 1; j < texts.length; j++) {
          const a = texts[i], b = texts[j];
          if (a.el.contains(b.el) || b.el.contains(a.el)) continue;
          if (a.rects.some(r => b.rects.some(q => hit(r, q)))) {
            issues.push({kind: "text-overlap", id: a.id, other: b.id});
          }
        }
      }
      if (card.scrollHeight > H + 3 || card.scrollWidth > W + 3) {
        issues.push({kind: "slide-overflow", scrollW: card.scrollWidth, scrollH: card.scrollHeight, W, H});
      }
      slides.push({
        slide: card.dataset.slide,
        kind: card.dataset.kind,
        issues,
        svgCount: card.querySelectorAll("svg").length
      });
    }
    return slides;
  };
  audit.skName = "slides";
  window.skSteps.push(audit);
})();
"""


class UserError(Exception):
    """Input, policy, validation, or tool error the user can fix (exit 2)."""


class CheckFailed(Exception):
    """Layout, DOM, or PDF verification failed; nothing published (exit 1)."""


def load_style_config() -> dict[str, Any]:
    return json.loads((ASSETS / "styles" / "navy-themes.json").read_text(encoding="utf-8"))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate Corporate Navy Industry Insight Carousels for LinkedIn (PDF + PNGs + 16:9 overview + post copy + audit)."
    )
    parser.add_argument("--check-env", action="store_true", help="check local tools and fonts offline (offline local check)")
    parser.add_argument("--check-brief", action="store_true", help="validate sources, arithmetic, and copy without rendering PDF/PNG")
    parser.add_argument("--browser", help="path to Chrome or Edge if not found automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with SIL OFL font files (repeatable)")
    parser.add_argument("brief", nargs="?", help="brief JSON file (local brief JSON file)")
    parser.add_argument("--out", help="new or empty output folder")
    parser.add_argument("--lang", "--language", dest="lang", default="en", choices=SUPPORTED_LANGS,
                        help="delivery language whose fonts are checked (en, zh, ja, ko; default en)")
    parser.add_argument("--size", choices=SUPPORTED_SIZES, default=None,
                        help="LinkedIn document carousel aspect ratio override (4x5 or 1x1)")
    parser.add_argument("--theme", choices=THEME_NAMES, default=None,
                        help="Corporate Navy theme override (corporate-navy, slate-executive, oxford-gold)")
    return parser


def font_needs(lang: str) -> list[sk_fonts.FontNeed]:
    fonts = load_style_config()["fonts"]
    keys = ["corp-serif", "corp-sans", "corp-mono"]
    if lang != "en":
        keys.append(f"{lang}-sans")
    needs = []
    for key in dict.fromkeys(keys):
        spec = fonts[key]
        needs.append(
            sk_fonts.FontNeed(
                key,
                spec["family"],
                tuple(spec["weights"]),
                spec["purpose"],
                spec["download"],
                tuple(spec.get("alternates", ())),
            )
        )
    return needs


def check_tools(args: argparse.Namespace, lang: str) -> tuple[list[str], sk_fonts.FontPlan]:
    chosen, browsers, detail = sk_env.find_working_browser(args.browser)
    gaps = sk_env.browser_gap(chosen, "lays out HTML/CSS/SVG slides and prints the LinkedIn PDF offline", detail=detail)
    plan = sk_fonts.resolve(font_needs(lang), args.fonts_dir)
    gaps += plan.missing
    code = framework_check(REQUIREMENTS, extra_missing=gaps)
    if code != 0:
        raise SystemExit(code)
    return browsers or ([chosen] if chosen else []), plan


def resolve_local_assets(raw_brief: dict[str, Any], brief_path: Path) -> tuple[dict[str, Any], dict[str, str]]:
    """Validate optional local org_logo / author_avatar strictly inside workspace bounds and strip paths."""
    clean = json.loads(json.dumps(raw_brief))
    assets_in = clean.get("assets") or {}
    if not isinstance(assets_in, dict):
        raise UserError("`assets` in brief must be a JSON object.")

    roots = [Path.cwd().resolve(), brief_path.resolve().parent]
    uris: dict[str, str] = {}
    sanitized_flags: dict[str, bool] = {"has_org_logo": False, "has_author_avatar": False}

    for slot, flag_key, max_dim in (
        ("org_logo", "has_org_logo", 640),
        ("author_avatar", "has_author_avatar", 400),
    ):
        raw_path = assets_in.get(slot)
        if raw_path:
            p = Path(str(raw_path))
            candidate = p if p.is_absolute() else (brief_path.resolve().parent / p)
            try:
                uris[slot] = sk_assets.encode_image_data_uri(candidate, roots, max_width=max_dim, max_height=max_dim)
            except sk_assets.AssetBindingError as exc:
                raise UserError(f"Asset `{slot}` rejected: {exc}") from None
            sanitized_flags[flag_key] = True
        elif assets_in.get(flag_key):
            raise UserError(f"`assets.{flag_key}` is true, but no local image path was given in `assets.{slot}`.")

    clean["assets"] = sanitized_flags
    return clean, uris


def make_contact_sheet(slide_pngs: list[Path], out_path: Path) -> None:
    from PIL import Image, ImageDraw  # noqa: PLC0415

    if not slide_pngs:
        return
    cols = min(4, len(slide_pngs))
    rows = (len(slide_pngs) + cols - 1) // cols
    thumb_w = 340
    gap = 20
    pad = 24
    thumbs: list[Image.Image] = []
    for p in slide_pngs:
        with Image.open(p) as im:
            im.load()
            ratio = thumb_w / float(im.width)
            th = max(1, int(round(im.height * ratio)))
            thumbs.append(im.convert("RGB").resize((thumb_w, th), Image.Resampling.LANCZOS))
    thumb_h = max(t.height for t in thumbs)
    canvas_w = pad * 2 + cols * thumb_w + (cols - 1) * gap
    canvas_h = pad * 2 + rows * thumb_h + (rows - 1) * gap
    sheet = Image.new("RGB", (canvas_w, canvas_h), (236, 241, 248))
    draw = ImageDraw.Draw(sheet)
    for idx, t in enumerate(thumbs):
        r, c = divmod(idx, cols)
        x = pad + c * (thumb_w + gap)
        y = pad + r * (thumb_h + gap)
        sheet.paste(t, (x, y))
        draw.rectangle([x, y, x + t.width - 1, y + t.height - 1], outline=(182, 198, 218), width=2)
    sheet.save(out_path, format="PNG", optimize=True)


def make_phone_check(slide_pngs: list[Path], out_path: Path) -> None:
    from PIL import Image, ImageDraw  # noqa: PLC0415

    if not slide_pngs:
        return
    picks = [slide_pngs[0]]
    if len(slide_pngs) >= 3:
        picks.append(slide_pngs[2])
    if len(slide_pngs) >= 2 and slide_pngs[-1] not in picks:
        picks.append(slide_pngs[-1])
    feed_w = 390
    gap = 24
    pad = 24
    imgs: list[Image.Image] = []
    for p in picks:
        with Image.open(p) as im:
            im.load()
            ratio = feed_w / float(im.width)
            nh = max(1, int(round(im.height * ratio)))
            imgs.append(im.convert("RGB").resize((feed_w, nh), Image.Resampling.LANCZOS))
    max_h = max(i.height for i in imgs)
    board = Image.new("RGB", (pad * 2 + len(imgs) * feed_w + (len(imgs) - 1) * gap, pad * 2 + max_h), (242, 244, 248))
    draw = ImageDraw.Draw(board)
    for idx, im in enumerate(imgs):
        x = pad + idx * (feed_w + gap)
        board.paste(im, (x, pad))
        draw.rectangle([x, pad, x + im.width - 1, pad + im.height - 1], outline=(190, 202, 218), width=2)
    board.save(out_path, format="PNG", optimize=True)


def render_carousel(args: argparse.Namespace) -> int:
    if not args.brief:
        raise UserError("Pass a brief JSON file (or use --check-env).")
    out_dir: Path | None = Path(args.out).resolve() if args.out else None
    if not args.check_brief:
        if out_dir is None:
            raise UserError("Pass --out <new-or-empty-folder> when rendering.")
        prob = output_problem(out_dir)
        if prob:
            raise UserError(prob)

    # Step 1: Offline tool & font check (uses CLI --lang first)
    browsers, font_plan = check_tools(args, args.lang)

    # Step 2: Prepare local offline render
    # Step 3: Read brief JSON and resolve optional local asset slots safely
    brief_path = Path(args.brief).resolve()
    if not brief_path.is_file():
        raise UserError(f"Brief file not found: {brief_path}")
    try:
        raw_brief = json.loads(brief_path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise UserError(f"Could not read JSON brief `{brief_path.name}`: {exc}") from None
    if not isinstance(raw_brief, dict):
        raise UserError("Brief JSON root must be an object.")

    effective_lang = str(args.lang or raw_brief.get("lang") or "en").strip().lower()
    if raw_brief.get("lang") and args.lang == "en" and "--lang" not in sys.argv and "--language" not in sys.argv:
        effective_lang = str(raw_brief["lang"]).strip().lower()
    if effective_lang not in SUPPORTED_LANGS:
        raise UserError(f"Unsupported lang `{effective_lang}`.")
    if effective_lang != args.lang:
        browsers, font_plan = check_tools(args, effective_lang)

    clean_brief, asset_uris = resolve_local_assets(raw_brief, brief_path)
    clean_brief["lang"] = effective_lang
    if args.size:
        clean_brief["size"] = args.size
    if args.theme:
        clean_brief["theme"] = args.theme

    style_config = load_style_config()

    # Step 4: Pure-function M4-HTML-SVG assembly & hard data/source/arithmetic audit
    try:
        assembled = assemble_corporate_navy_carousel(clean_brief, style_config=style_config)
    except InsightValidationError as exc:
        raise UserError(f"[{exc.code}] {exc}") from None

    if args.check_brief:
        summary = assembled["audit"]
        if out_dir is not None:
            prob = output_problem(out_dir)
            if prob:
                raise UserError(prob)
            with Staging(out_dir) as stage:
                assert stage.path is not None
                (stage.path / "insight-audit.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                (stage.path / "linkedin-post.md").write_text(assembled["linkedin_post_md"], encoding="utf-8")
        console(
            f"Brief OK: {summary['slug']} | {summary['slide_count']} slides ({summary['size']}, {summary['theme']}, {summary['lang']}) | "
            f"{summary['chart_count']} sourced charts | {len(summary['arithmetic_checks'])} arithmetic checks verified."
        )
        return 0

    # Step 5: Safe local asset binding via sk_assets (HTMLParser + is_relative_to verified URIs)
    try:
        bound_slides: list[dict[str, Any]] = []
        for s in assembled["slides"]:
            bound_html = sk_assets.bind_asset_slots(s["html"], asset_uris, strict=True)
            bound_slides.append({**s, "html": bound_html})
        bound_overview = sk_assets.bind_asset_slots(assembled["overview_html"], asset_uris, strict=True)
    except sk_assets.AssetBindingError as exc:
        raise UserError(f"Safe asset binding failed: {exc}") from None

    meta = assembled["meta"]
    width, height = int(meta["width"]), int(meta["height"])
    ov_w, ov_h = int(meta["overview_width"]), int(meta["overview_height"])
    size_spec = style_config["sizes"][meta["size"]]
    pdf_w_in = float(size_spec["pdf_width_in"])
    pdf_h_in = float(size_spec["pdf_height_in"])
    expected_pt = (round(pdf_w_in * 72.0, 2), round(pdf_h_in * 72.0, 2))
    print_h = height - 0.5

    font_css = font_plan.css()
    base_css = font_css + "\n" + assembled["css"]
    print_css = (
        f"@page{{size:{pdf_w_in}in {pdf_h_in}in;margin:0}}"
        f"@media print{{html,body{{margin:0;padding:0;-webkit-print-color-adjust:exact;print-color-adjust:exact}}"
        f".slide{{width:{width}px;height:{print_h}px;overflow:hidden;page-break-after:always;break-after:page}}"
        f".slide:last-child{{page-break-after:auto;break-after:auto}}}}"
    )
    f_specs = sk_browser.font_specs(font_plan, "Aa0123456789%—")

    assert out_dir is not None
    with Staging(out_dir) as stage:
        assert stage.path is not None
        sdir = stage.path
        tmp_dir = sdir / "_work"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        png_dir = sdir / "png"
        png_dir.mkdir(parents=True, exist_ok=True)

        browser = sk_browser.Browser(browsers, work_dir=str(tmp_dir))
        dom_issues: list[dict[str, Any]] = []
        slide_pngs: list[Path] = []

        # 5a. Render individual slides PNG + DOM layout audit
        for s in bound_slides:
            idx = int(s["index"])
            page_file = tmp_dir / f"slide-{idx:02d}.html"
            html_doc = sk_browser.page_html(
                s["html"], css=base_css, lang=meta["lang"], fonts=f_specs,
                scripts=AUDIT_JS, title=f"Slide {idx:02d}",
            )
            page_file.write_text(html_doc, encoding="utf-8")
            png_path = png_dir / f"slide-{idx:02d}.png"
            browser.screenshot(page_file, png_path, width, height)
            rep = browser.report(page_file, width, height)
            if not rep.get("ready"):
                dom_issues.append({"slide": f"{idx:02d}", "kind": "not-ready", "detail": rep.get("error", "fonts/steps not ready")})
            for sr in (rep.get("steps") or {}).get("slides") or []:
                for iss in sr.get("issues") or []:
                    dom_issues.append({"slide": f"{idx:02d}", **iss})
            slide_pngs.append(png_path)

        # 5b. Render 16:9 Executive Summary Overview PNG + DOM audit
        ov_page = tmp_dir / "overview-16x9.html"
        ov_doc = sk_browser.page_html(
            bound_overview, css=base_css, lang=meta["lang"], fonts=f_specs,
            scripts=AUDIT_JS, title="Executive Overview 16:9",
        )
        ov_page.write_text(ov_doc, encoding="utf-8")
        ov_png = sdir / "overview-16x9.png"
        browser.screenshot(ov_page, ov_png, ov_w, ov_h)
        ov_rep = browser.report(ov_page, ov_w, ov_h)
        if not ov_rep.get("ready"):
            dom_issues.append({"slide": "overview-16x9", "kind": "not-ready", "detail": ov_rep.get("error", "not ready")})
        for sr in (ov_rep.get("steps") or {}).get("slides") or []:
            for iss in sr.get("issues") or []:
                dom_issues.append({"slide": "overview-16x9", **iss})

        # 5c. Render single-size multi-page LinkedIn Document PDF & verify geometry/fonts/text
        pdf_page = tmp_dir / "carousel-all.html"
        all_slides_body = "\n".join(s["html"] for s in bound_slides)
        pdf_doc = sk_browser.page_html(
            all_slides_body, css=base_css + "\n" + print_css, lang=meta["lang"], fonts=f_specs,
            title=meta["document_title"],
        )
        pdf_page.write_text(pdf_doc, encoding="utf-8")
        pdf_name = f"{meta['slug']}_{meta['lang']}_{meta['size']}.pdf"
        pdf_path = sdir / pdf_name
        browser.pdf(pdf_page, pdf_path)
        cn_pdf.set_info(pdf_path, meta["document_title"], meta["author_name"])

        facts = cn_pdf.inspect(pdf_path)
        pdf_issues: list[str] = []
        if facts.pages != meta["page_count"]:
            pdf_issues.append(f"PDF page count {facts.pages} != expected {meta['page_count']}")
        for p_idx, box in enumerate(facts.boxes, 1):
            if abs(box[0] - expected_pt[0]) > 2.0 or abs(box[1] - expected_pt[1]) > 2.0:
                pdf_issues.append(f"Page {p_idx} MediaBox {box} != expected {expected_pt}")
        unique_boxes = {(round(b[0], 1), round(b[1], 1)) for b in facts.boxes}
        if len(unique_boxes) != 1:
            pdf_issues.append(f"Non-uniform PDF page sizes detected: {sorted(unique_boxes)}")
        if facts.encrypted:
            pdf_issues.append("Output PDF must not be encrypted")
        unembedded = [f["name"] for f in facts.fonts if not f.get("embedded")]
        if unembedded:
            pdf_issues.append(f"Unembedded PDF fonts: {unembedded}")
        empty_text_pages = [i for i, t in enumerate(facts.texts, 1) if not t.strip()]
        if empty_text_pages:
            pdf_issues.append(f"Pages without selectable text: {empty_text_pages}")

        if dom_issues or pdf_issues:
            raise CheckFailed(
                f"Verification failed: dom_issues={dom_issues[:5]}, pdf_issues={pdf_issues[:5]}"
            )

        # 5d. Build review sheets and write companion deliverables
        make_contact_sheet(slide_pngs, sdir / "contact-sheet.png")
        make_phone_check(slide_pngs, sdir / "phone-check.png")
        (sdir / "linkedin-post.md").write_text(assembled["linkedin_post_md"], encoding="utf-8")

        full_audit = dict(assembled["audit"])
        full_audit["pdf"] = {
            "file": pdf_name,
            "pages": facts.pages,
            "uniform_mediabox_pt": list(facts.boxes[0]) if facts.boxes else [],
            "expected_mediabox_pt": list(expected_pt),
            "all_fonts_embedded": not unembedded,
            "font_count": len(facts.fonts),
            "selectable_text_pages": sum(1 for t in facts.texts if t.strip()),
            "size_bytes": facts.size_bytes,
            "title": facts.title,
            "author": facts.author,
        }
        full_audit["dom_audit"] = {"issues": [], "slides_checked": len(slide_pngs) + 1}
        full_audit["fonts_resolved"] = {
            key: {str(w): Path(face.path).name for w, face in table.items()}
            for key, table in font_plan.faces.items()
        }
        full_audit["outputs"] = {
            "pdf": pdf_name,
            "overview_16x9": "overview-16x9.png",
            "slide_pngs": [f"png/{p.name}" for p in slide_pngs],
            "linkedin_post": "linkedin-post.md",
            "contact_sheet": "contact-sheet.png",
            "phone_check": "phone-check.png",
        }
        (sdir / "insight-audit.json").write_text(json.dumps(full_audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        # Clean up temporary working HTML/browser profile dir before atomic commit
        import shutil  # noqa: PLC0415
        shutil.rmtree(tmp_dir, ignore_errors=True)

    console(
        f"Delivered {meta['page_count']}-page LinkedIn PDF ({pdf_name}), {len(slide_pngs)} PNG slides, "
        f"overview-16x9.png, linkedin-post.md, and insight-audit.json -> {out_dir}"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.check_env:
            check_tools(args, args.lang)
            console(f"Environment ready for lang={args.lang} (offline local check).")
            return 0
        return render_carousel(args)
    except sk_browser.BrowserError as exc:
        return fail(f"Browser rendering error: {exc}", code=2)
    except UserError as exc:
        return fail(str(exc), code=2)
    except OSError as exc:
        return fail(f"File error: {exc}", code=2)
if __name__ == "__main__":
    raise SystemExit(main())
