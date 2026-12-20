"""Mesh Gradient Static Ad Creative — formal licensed entry script.

Execution order:
  1. --check-env              offline tool check (no brief, no licence call, exit 2 on gaps)
  3. --brief ... --out ... 
                              tool check -> output check -> read brief -> stage -> publish
"""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _skill_environment import check_environment as framework_check  # noqa: E402
import ad_brief  # noqa: E402
import ad_layout  # noqa: E402
import ad_report  # noqa: E402
import sk_browser  # noqa: E402
import sk_env  # noqa: E402
import sk_fonts  # noqa: E402
import sk_layout  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

SKILL_NAME = "commercial-imagery-mesh-gradient-static-ads"
SKILL_VERSION = "0.9.0"
SKILL_DIR = Path(__file__).resolve().parent.parent
REQUIREMENTS = ("pillow",)


class UserError(Exception):
    """Actionable problem the user can fix; printed without a traceback."""


def add_product_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--brief", help="campaign brief JSON file (local brief JSON file)")
    parser.add_argument("--out", help="new or empty output folder")
    parser.add_argument(
        "--sizes",
        default="all",
        help="size preset (all, feed, wide, display) or comma-separated IDs (e.g. 1080x1080,1080x1350,1080x1920)",
    )
    parser.add_argument(
        "--langs",
        default="en",
        help="comma-separated output languages: en, zh, ja, ko (default: en)",
    )
    parser.add_argument(
        "--palette",
        choices=list(ad_brief.PALETTE_NAMES),
        help="override mesh gradient palette: aurora-violet, sunset-coral, mint-cobalt",
    )
    parser.add_argument(
        "--format",
        dest="img_format",
        default="auto",
        choices=["auto", "png", "jpg"],
        help="output image format (auto keeps PNG and switches to JPG when needed to meet KB cap)",
    )
    parser.add_argument("--no-grain", action="store_true", help="disable subtle anti-banding film grain overlay")
    parser.add_argument(
        "--preflight",
        action="store_true",
        help="check brief, rights, ad wording and numbers without rendering",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Render Mesh Gradient multi-size static ad creatives with safe-zone, text-share, CTA readability and 4-language ad-policy checks."
    )
    parser.add_argument("--check-env", action="store_true", help="check local tools only (offline local check)")
    parser.add_argument("--browser", help="path to Chrome or Edge if not found automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with font files (repeatable)")
    add_product_arguments(parser)
    return parser


def font_needs(args) -> list[sk_fonts.FontNeed]:
    tokens = ad_brief.load_style_tokens(SKILL_DIR)
    raw_langs = [item.strip().lower() for item in (args.langs or "en").split(",") if item.strip()]
    langs = [lang for lang in raw_langs if lang in ad_brief.SUPPORTED_LANGS] or ["en"]
    needs: list[sk_fonts.FontNeed] = []
    mono_added = False

    lang_labels = {
        "en": "English",
        "zh": "Simplified Chinese",
        "ja": "Japanese",
        "ko": "Korean",
    }

    for lang in langs:
        lf = tokens["fonts"][lang]
        disp_role = "mg-display" if len(langs) == 1 else ("mg-display-%s" % lang)
        body_role = "mg-body" if len(langs) == 1 else ("mg-body-%s" % lang)
        label = lang_labels.get(lang, lang.upper())
        needs.append(
            sk_fonts.FontNeed(
                disp_role,
                lf["display"]["family"],
                tuple(lf["display"]["weights"]),
                "%s Mesh Gradient ad headlines and CTA labels" % label,
                lf["display"]["download"],
                tuple(lf["display"]["alternates"]),
            )
        )
        needs.append(
            sk_fonts.FontNeed(
                body_role,
                lf["body"]["family"],
                tuple(lf["body"]["weights"]),
                "%s Mesh Gradient ad subheads and supporting copy" % label,
                lf["body"]["download"],
                tuple(lf["body"]["alternates"]),
            )
        )
        if not mono_added:
            needs.append(
                sk_fonts.FontNeed(
                    "mg-mono",
                    lf["mono"]["family"],
                    tuple(lf["mono"]["weights"]),
                    "Kickers, spec chips, domains and tabular badges",
                    lf["mono"]["download"],
                    tuple(lf["mono"]["alternates"]),
                )
            )
            mono_added = True
    return needs


def _lang_font_plan(plan: sk_fonts.FontPlan, lang: str) -> sk_fonts.FontPlan:
    sub = sk_fonts.FontPlan(notes=list(plan.notes))
    disp_key = "mg-display-%s" % lang
    body_key = "mg-body-%s" % lang
    if disp_key in plan.faces:
        sub.faces["mg-display"] = plan.faces[disp_key]
    elif "mg-display" in plan.faces:
        sub.faces["mg-display"] = plan.faces["mg-display"]
    if body_key in plan.faces:
        sub.faces["mg-body"] = plan.faces[body_key]
    elif "mg-body" in plan.faces:
        sub.faces["mg-body"] = plan.faces["mg-body"]
    if "mg-mono" in plan.faces:
        sub.faces["mg-mono"] = plan.faces["mg-mono"]
    return sub


def check_environment(args) -> tuple[int, dict]:
    tools: dict = {}
    gaps: list = []
    tools["browser"] = sk_env.find_browser(args.browser)
    gaps += sk_env.browser_gap(tools["browser"], "renders Mesh Gradient ad layouts to PNG/JPG")
    gaps += sk_env.pillow_gap("trims cutouts and optimizes JPG/PNG exports", jpeg=True)
    plan = sk_fonts.resolve(font_needs(args), args.fonts_dir)
    tools["fonts"] = plan
    gaps += plan.missing
    code = framework_check(list(REQUIREMENTS), extra_missing=gaps)
    return code, tools


def _export_final_image(raw_png: Path, target_base: Path, fmt: str, cap_kb: int) -> tuple[Path, str, float]:
    from PIL import Image

    if fmt == "jpg":
        out_path = target_base.with_suffix(".jpg")
        with Image.open(raw_png) as img:
            rgb = img.convert("RGB")
            for q in (92, 86, 80, 72):
                rgb.save(out_path, format="JPEG", quality=q, optimize=True)
                kb = out_path.stat().st_size / 1024.0
                if kb <= cap_kb or q == 72:
                    return out_path, "jpg", round(kb, 1)
    if fmt == "png":
        out_path = target_base.with_suffix(".png")
        out_path.write_bytes(raw_png.read_bytes())
        return out_path, "png", round(out_path.stat().st_size / 1024.0, 1)

    png_kb = raw_png.stat().st_size / 1024.0
    if png_kb <= cap_kb:
        out_path = target_base.with_suffix(".png")
        out_path.write_bytes(raw_png.read_bytes())
        return out_path, "png", round(png_kb, 1)

    out_path = target_base.with_suffix(".jpg")
    with Image.open(raw_png) as img:
        rgb = img.convert("RGB")
        for q in (92, 86, 80, 72):
            rgb.save(out_path, format="JPEG", quality=q, optimize=True)
            kb = out_path.stat().st_size / 1024.0
            if kb <= cap_kb or q == 72:
                return out_path, "jpg", round(kb, 1)
    return out_path, "jpg", round(out_path.stat().st_size / 1024.0, 1)


def run_task(args, tools: dict, stage: Path, task: str) -> list[str]:
    try:
        langs = ad_brief.parse_langs(args.langs)
        sizes_cfg = ad_brief.load_sizes_config(SKILL_DIR)
        sizes = ad_brief.resolve_sizes(args.sizes, sizes_cfg)
    except ad_brief.BriefError as err:
        raise UserError(str(err)) from err

    tokens = ad_brief.load_style_tokens(SKILL_DIR)
    work_dir = stage / "_work"
    work_dir.mkdir(parents=True, exist_ok=True)

    try:
        brief = ad_brief.load_brief(
            Path(args.brief).expanduser().resolve(),
            SKILL_DIR,
            langs,
            sizes,
            palette_override=args.palette,
            no_grain=args.no_grain,
            work_dir=work_dir,
        )
    except ad_brief.BriefError as err:
        raise UserError(str(err)) from err

    ad_report.write_preflight_md(stage, brief, sizes, langs)
    ad_report.write_ad_policy_and_sizing_audit(stage, brief, [], tokens, langs, [])
    if brief.copies:
        ad_report.write_copy_md(stage, brief)
    brief.ledger.write(stage / "numbers.json", extra={"untraced": []})

    if args.preflight:
        if brief.errors:
            return [
                "Preflight found %d blocker(s). See preflight.md and ad-policy-and-sizing-audit.md."
                % len(brief.errors),
                *["- %s" % err for err in brief.errors],
            ]
        return [
            "Preflight passed (%d sizes x %d lang(s)). See preflight.md and ad-policy-and-sizing-audit.md."
            % (len(sizes), len(langs))
        ]

    if brief.errors:
        raise UserError(
            "Cannot render because %d blocker(s) were found:\n- %s"
            % (len(brief.errors), "\n- ".join(brief.errors))
        )

    mesh_css = (SKILL_DIR / "assets" / "mesh-gradient.css").read_text(encoding="utf-8")
    mesh_js = (SKILL_DIR / "assets" / "mesh-gradient.js").read_text(encoding="utf-8")

    profile_root = Path(tempfile.mkdtemp(prefix="sk-img228-"))
    browser = sk_browser.Browser(tools["browser"], work_dir=str(profile_root), parallel=1)
    records: list[dict] = []
    all_rendered_texts: list[str] = []
    contact_sheets: list[str] = []

    try:
        for lang in langs:
            lc = brief.copies[lang]
            lang_plan = _lang_font_plan(tools["fonts"], lang)
            lang_dir = stage / lang
            lang_dir.mkdir(parents=True, exist_ok=True)
            for size_spec in sizes:
                sid = size_spec["id"]
                w, h = int(size_spec["w"]), int(size_spec["h"])
                page_path = work_dir / ("%s_%s.html" % (sid, lang))
                raw_png = work_dir / ("%s_%s.raw.png" % (sid, lang))
                html_doc = ad_layout.build_ad_html(
                    brief, lc, size_spec, tokens, lang_plan, mesh_css, mesh_js
                )
                page_path.write_text(html_doc, encoding="utf-8")

                try:
                    browser.screenshot(page_path, raw_png, w, h)
                    dom_report = browser.report(page_path, w, h)
                except sk_browser.BrowserError as err:
                    raise UserError("Headless browser failed on %s (%s): %s" % (sid, lang, err)) from err

                target_base = lang_dir / ("%s_%s_%s" % (brief.campaign_slug, sid, lang))
                final_path, fmt_used, kb = _export_final_image(
                    raw_png, target_base, args.img_format, int(size_spec["cap_kb"])
                )
                rel_file = "%s/%s" % (lang, final_path.name)

                layout_issues = sk_layout.issues(dom_report)
                mesh_step = (dom_report.get("steps") or {}).get("mesh") or {}
                text_pct = float(mesh_step.get("textAreaPct") or 0.0)
                min_cr = mesh_step.get("minContrast")
                cta_cr = mesh_step.get("ctaContrast")
                contrast_issues = mesh_step.get("contrastIssues") or []
                read_issues = mesh_step.get("readabilityIssues") or []
                for item in mesh_step.get("textsFound") or []:
                    if item.get("text"):
                        all_rendered_texts.append(item["text"])

                issues: list[str] = list(layout_issues)
                if text_pct > float(size_spec["text_cap_pct"]):
                    issues.append("text-share %.1f%% exceeds %.0f%% cap" % (text_pct, size_spec["text_cap_pct"]))
                if kb > float(size_spec["cap_kb"]):
                    issues.append("file size %.1f KB exceeds %d KB cap" % (kb, size_spec["cap_kb"]))
                for ci in contrast_issues:
                    issues.append("low-contrast %s (%.2f:1 < %.1f:1)" % (ci["id"], ci["ratio"], ci["required"]))
                for ri in read_issues:
                    issues.append("small-font %s (%dpx)" % (ri["id"], ri["fontSize"]))

                safe_ok = not any(
                    msg.startswith(("outside-canvas", "outside-safe-area", "over-keepout", "clipped"))
                    for msg in layout_issues
                )
                status = "pass" if not issues else "fail"
                records.append(
                    {
                        "file": rel_file,
                        "size_id": sid,
                        "ratio": size_spec["ratio"],
                        "name": size_spec["name"],
                        "width": w,
                        "height": h,
                        "group": size_spec["group"],
                        "language": lang,
                        "format": fmt_used,
                        "kb": kb,
                        "cap_kb": int(size_spec["cap_kb"]),
                        "text_area_pct": text_pct,
                        "text_cap_pct": float(size_spec["text_cap_pct"]),
                        "min_contrast": min_cr,
                        "cta_contrast": cta_cr,
                        "safe_area_ok": safe_ok,
                        "status": status,
                        "issues": "; ".join(issues),
                    }
                )

            cs_html_path = work_dir / ("contact-sheet_%s.html" % lang)
            cs_png_path = stage / ("contact-sheet_%s.png" % lang)
            cs_html = ad_layout.build_contact_sheet_html(
                brief, lang, records, stage, tokens, lang_plan, mesh_css
            )
            cs_html_path.write_text(cs_html, encoding="utf-8")
            browser.screenshot(cs_html_path, cs_png_path, 1600, 1000)
            contact_sheets.append(cs_png_path.name)
    finally:
        browser.write_log(work_dir / "browser-log.json")
        shutil.rmtree(profile_root, ignore_errors=True)

    untraced = ad_report.trace_rendered_numbers(brief, all_rendered_texts)
    brief.ledger.write(stage / "numbers.json", extra={"untraced": untraced})
    ad_report.write_ad_policy_and_sizing_audit(stage, brief, records, tokens, langs, untraced)
    ad_report.write_sizes_csv(stage, records)
    ad_report.write_style_run(stage, brief, records, tools["fonts"], browser.log, untraced)
    ad_report.write_master_report(stage, brief, records, tools["fonts"].notes, untraced, contact_sheets)

    failed = [r for r in records if r["status"] != "pass"]
    if failed or untraced:
        details = ["%s: %s" % (r["file"], r["issues"]) for r in failed]
        if untraced:
            details.append("untraced numbers: %s" % ", ".join(u["number"] for u in untraced))
        return [
            "Rendered %d image(s) with %d flagged item(s). See ad-policy-and-sizing-audit.md and report.md."
            % (len(records), len(failed) + len(untraced)),
            *details,
        ]
    return [
        "Rendered %d mesh-gradient ad image(s) + %d contact sheet(s) in %s. All checks passed."
        % (len(records), len(contact_sheets), args.out)
    ]


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.check_env:
        code, _ = check_environment(args)
        if code == 0:
            console("All tools found. Environment ready. Run with your brief and --out <folder>.")
        return code
    if not args.brief or not args.out:
        parser.error("provide --brief and --out")
    code, tools = check_environment(args)
    if code:
        return code
    problem = output_problem(args.out)
    if problem:
        return fail(problem)
    task = "local"
    try:
        with Staging(args.out) as stage:
            lines = run_task(args, tools, stage.path, task)
    except UserError as error:
        return fail(str(error))
    except OSError as error:
        return fail(
            "Could not read or write a file: %s (%s)."
            % (getattr(error, "filename", "") or "", error.strerror or error),
        )
    for line in lines or []:
        console(line)
    if any(("flagged item" in line or "Preflight found" in line) for line in lines or []):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
