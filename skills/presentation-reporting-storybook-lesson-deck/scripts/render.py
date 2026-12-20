"""Storybook Lesson Deck: formal entry point.

Takes a structured lesson brief (JSON) and delivers a 16:9 editable warm-watercolor
storybook PPTX with 100% original procedural characters & props, an ink-saving A4
portrait student handout PDF/HTML with family extension prompts, an A4 teacher answer
key PDF/HTML, exercises-and-key.md, fact-check.md, sk_numbers ledger (numbers.json),
slide PNG previews, back-row preview and check-report.md.

Order of operations (local offline run):
    python scripts/render.py --check-env [--language en] [--no-preview] [--fonts-dir DIR]
    python scripts/render.py brief.json <new or empty folder> [options]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _skill_environment import check_environment as framework_check  # noqa: E402
import sk_env  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402
from skilland_pptx import FitError, check, env as pptx_env, get_style, preview  # noqa: E402
from skilland_pptx.fonts import download_page  # noqa: E402
from skilland_pptx.i18n import normalize  # noqa: E402

SKILL_NAME = "presentation-reporting-storybook-lesson-deck"
SKILL_VERSION = "0.9.0"
LANGUAGES = ("en", "zh", "ja", "ko")
PALETTES = ("warm-cream", "forest-tale", "sunny-picnic")


class UserError(Exception):
    """A brief or target error the user can fix without a traceback."""


def add_product_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("brief", nargs="?", type=Path, help="UTF-8 JSON lesson brief (local brief JSON file)")
    parser.add_argument("out", nargs="?", type=Path, help="new or empty output folder")
    parser.add_argument("--language", choices=LANGUAGES, default="en", help="deck and handout language (default: en)")
    parser.add_argument(
        "--palette", choices=PALETTES, default=None,
        help="warm watercolor storybook palette: warm-cream, forest-tale or sunny-picnic",
    )
    parser.add_argument(
        "--no-preview", action="store_true",
        help="deliver PPTX, printable A4 HTML handout/answers, exercises-and-key.md, fact-check.md and reports without browser PDF/PNG rendering",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build an editable 16:9 Storybook Lesson Deck PPTX, A4 portrait storybook handout PDF, exercises & key, fact-check checklist and check report."
    )
    parser.add_argument("--check-env", action="store_true", help="verify local tools offline (offline local check)")
    parser.add_argument("--browser", help="path to Chrome or Edge if not found automatically")
    parser.add_argument(
        "--fonts-dir", action="append", default=[], metavar="DIR",
        help="extra folder with Noto Sans / Patrick Hand / Kalam / Nunito OFL font files (repeatable)",
    )
    add_product_arguments(parser)
    return parser


def _clean_page(url: str) -> str:
    return url.split("://", 1)[-1] if url else ""


def check_environment(args) -> tuple:
    """Offline check only: never reads the brief and never starts a browser."""
    tools: dict = {"python": ".".join(map(str, sys.version_info[:3])), "browser": None, "missing_fonts": []}
    gaps: list = []
    gaps += sk_env.python_gap((3, 9))
    font_dirs = [Path(f) for f in args.fonts_dir]
    if not args.no_preview:
        browser = sk_env.find_browser(args.browser)
        tools["browser"] = browser
        gaps += sk_env.browser_gap(
            browser,
            "prints A4 handout/answer PDFs and slide/back-row PNG previews (or add --no-preview for PPTX + printable A4 HTML + Markdown only)",
        )
        missing_fonts = pptx_env.missing_fonts(get_style("clarity"), normalize(args.language), font_dirs)
        tools["missing_fonts"] = missing_fonts
        for family in missing_fonts:
            page = _clean_page(download_page(family) or "")
            label = f"{family} font" + (f" ({page})" if page else "")
            gaps.append((label, "renders slide PNGs and A4 PDFs with allowed typography (install static fonts)"))
    code = framework_check((), extra_missing=gaps)
    return code, tools


def _with_profile(brief: dict, base: Path) -> tuple:
    ref = brief.get("profile")
    if not ref:
        return brief, None
    path = (base / str(ref)).resolve()
    if not path.is_file():
        raise UserError(f"profile file not found: {ref}")
    try:
        profile = json.loads(path.read_text(encoding="utf-8-sig"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise UserError("The profile is not a valid UTF-8 JSON deck-profile.json created by this Skill.") from None
    if not isinstance(profile, dict) or profile.get("kind") != "storybook-lesson-profile":
        raise UserError("The profile is not a storybook-lesson-profile file made by this Skill.")
    merged = dict(brief)
    for key in ("palette", "character", "seed", "room"):
        if key not in merged and profile.get(key) is not None:
            merged[key] = profile[key]
    if profile.get("accent") and not (isinstance(merged.get("brand"), dict) and merged["brand"].get("accent")):
        merged["brand"] = {**(merged.get("brand") or {}), "accent": profile["accent"]}
    return merged, path.name


def run_task(args, tools: dict, stage: Path, task: str) -> tuple[int, list[str]]:
    import storybook_plan as SP
    from storybook_check import classroom_check, inspect_a4_pdf, write_check_report
    from storybook_docs import (
        Fonts, answers_html, back_row_html, compare,
        exercises_and_key_md, fact_check_md, handout_html,
    )
    from storybook_slides import build_deck

    try:
        brief = SP.load_brief(args.brief)
        brief, profile_name = _with_profile(brief, args.brief.parent)
        plan = SP.build_plan(brief, args.language, args.brief.parent, palette_override=args.palette)
        kit = build_deck(plan)
    except FitError:
        raise
    except (SP.BriefError, ValueError) as exc:
        raise UserError(str(exc)) from None

    deck = kit.deck
    font_dirs = [Path(f) for f in args.fonts_dir]
    browser = tools.get("browser")

    saved = deck.save(stage / "deck.pptx")
    layout = deck.layout_report()
    (stage / "layout.json").write_text(json.dumps(layout, ensure_ascii=False, indent=1), encoding="utf-8")
    plan["ledger"].write(stage / "numbers.json", extra={"skill": SKILL_NAME, "language": args.language})

    s_min = plan["room"]["s_min"]
    pptx_report = check.check_file(stage / "deck.pptx", min_sizes={"body": s_min})
    (stage / "check.json").write_text(pptx_report.to_json(), encoding="utf-8")
    (stage / "check.md").write_text(pptx_report.to_markdown("zh" if args.language == "zh" else "en"), encoding="utf-8")

    fonts = Fonts(args.language, font_dirs)
    hand = handout_html(plan, kit.p, fonts)
    key = answers_html(plan, kit.p, fonts)
    md_key = exercises_and_key_md(plan)
    md_fact = fact_check_md(plan, kit.art_used)
    (stage / "handout.html").write_text(hand, encoding="utf-8")
    (stage / "answers.html").write_text(key, encoding="utf-8")
    (stage / "exercises-and-key.md").write_text(md_key, encoding="utf-8")
    (stage / "fact-check.md").write_text(md_fact, encoding="utf-8")

    agreement = compare(plan, layout, hand, key, md_key)
    if agreement["differences"]:
        raise UserError(
            "Deck, handout, answer key PDF and exercises-and-key.md do not agree item by item; nothing was delivered. "
            f"First difference: {agreement['differences'][0]}"
        )
    lesson = classroom_check(plan, kit, layout)

    made = {
        "png": 0, "preview_pdf": False, "handout_pdf": False, "answers_pdf": False,
        "handout_a4": None, "answers_a4": None, "back_row": False, "skipped": [],
    }
    if not args.no_preview:
        shown = preview.render(deck, stage, font_dirs=font_dirs, browser=browser, jobs=2, profile_root=stage)
        made["png"] = len(shown.get("png") or [])
        made["preview_pdf"] = bool(shown.get("pdf"))
        if shown.get("skipped"):
            made["skipped"].append("slides: " + shown["skipped"])
        if fonts.missing:
            made["skipped"].append("handout and answers: missing fonts " + ", ".join(fonts.missing))
        else:
            for name in ("handout", "answers"):
                info = preview.render_images(
                    stage / f"{name}.html", stage, count=1, width_pt=595.5, height_pt=842,
                    browser=browser, png=True, pdf=True, scale=1.5, jobs=1,
                    profile_root=stage, basename=f"{name}-page", pdf_name=f"{name}.pdf",
                )
                pdf_path = stage / f"{name}.pdf"
                made[f"{name}_pdf"] = bool(info.get("pdf")) and pdf_path.is_file()
                if made[f"{name}_pdf"]:
                    a4 = inspect_a4_pdf(pdf_path)
                    made[f"{name}_a4"] = a4
                    if a4 and not a4["is_a4"]:
                        lesson["errors"].append(f"{name}.pdf page size is {a4['width_pt']}x{a4['height_pt']} pt, not A4")
                first = stage / f"{name}-page-01.png"
                if first.is_file():
                    first.replace(stage / f"{name}-page1.png")
                if info.get("skipped"):
                    made["skipped"].append(f"{name}: {info['skipped']}")
        pngs = sorted(stage.glob("slide-*.png"))
        if pngs and len(pngs) == len(deck.slides):
            doc, wpx, hpx = back_row_html(pngs, plan["room"]["back_row_px"])
            (stage / "back-row.html").write_text(doc, encoding="utf-8")
            info = preview.render_images(
                stage / "back-row.html", stage, count=1, width_pt=wpx * 0.75, height_pt=hpx * 0.75,
                browser=browser, png=True, pdf=False, scale=1.0, jobs=1, profile_root=stage, basename="back-row",
            )
            (stage / "back-row.html").unlink()
            if (stage / "back-row-01.png").is_file():
                (stage / "back-row-01.png").replace(stage / "back-row.png")
                made["back_row"] = True
    else:
        made["skipped"].append("browser PDF/PNG rendering skipped (--no-preview); printable A4 handout.html and answers.html delivered")

    profile = {
        "kind": "storybook-lesson-profile",
        "palette": plan["palette"],
        "character": plan["character"],
        "seed": plan["seed"],
        "accent": plan["accent"],
        "room": brief.get("room"),
        "grade": plan["grade"] or None,
    }
    (stage / "deck-profile.json").write_text(json.dumps(profile, ensure_ascii=False, indent=1), encoding="utf-8")

    result = {
        "skill": SKILL_NAME,
        "version": SKILL_VERSION,
        "language": args.language,
        "palette": plan["palette"],
        "character": plan["character"],
        "seed": plan["seed"],
        "profile_used": profile_name,
        "slides": len(deck.slides),
        "storybook_layers": kit.storybook_layers,
        "deck_sha256": saved["sha256"],
        "numbers_verified": len(plan["ledger"].entries),
        "handout_handwritten_fonts": fonts.handwritten_used,
        "classroom": {
            "s_min_pt": s_min,
            "distance_ratio": plan["room"]["ratio"],
            "room_given": plan["room"]["given"],
            "back_row_px": plan["room"]["back_row_px"],
            "age_band": plan["band"],
            "grade": plan["grade"],
            "grade_assumed": plan["band_assumed"],
            "body_pt": plan["body"],
            "body_min_pt": plan["body_min"],
            "handout_pt": plan["rules"]["doc_pt"],
            "handout_line_mm": plan["rules"]["line_mm"],
        },
        "to_confirm": plan["tbc"] + [f"Brief text marked {m}" for m in plan["tbc_marks"]],
        "sources": plan["sources"],
        "child_flags": plan["child_flags"],
        "ip_flags": plan["ip_flags"],
        "draft_exercises": [ex["n"] for ex in plan["exercises"] if ex["generated"]],
        "answers": [{"n": ex["n"], "type": ex["type"], "status": ex["status"], "recomputed": bool(ex["computed"])} for ex in plan["exercises"]],
        "images": [dict(rec) for rec in plan["images"]],
        "brand": {"accent": plan["accent"], "accent_used": kit.p["accent"] if plan["accent"] else None, "lightness_adjusted": kit.brand_adjusted},
        "agreement": {"items": agreement["items"], "differences": len(agreement["differences"]), "details": agreement["differences"][:20]},
        "classroom_check": lesson,
        "check_report": {
            "errors": sum(1 for i in pptx_report.items if i["level"] == "error"),
            "warnings": sum(1 for i in pptx_report.items if i["level"] == "warning"),
        },
        "notes": plan["problems"] + plan["age_limits"],
        "variants": kit.variants,
        "art": sorted(set(kit.art_used)),
        "outputs": made,
    }
    (stage / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    write_check_report(stage / "check-report.md", result)

    lines = [
        f"Exported Storybook Lesson Deck: deck.pptx ({len(deck.slides)} slides, palette {plan['palette']}), "
        f"A4 handout, exercises-and-key.md, fact-check.md, numbers.json and check-report.md to {args.out}.",
        f"Classroom minimum size: {s_min} pt (ratio {plan['room']['ratio']}). "
        f"4-way agreement: {agreement['items']} items checked, 0 differences.",
    ]
    if result["to_confirm"]:
        lines.append("To confirm with the teacher: " + "; ".join(result["to_confirm"]))
    for note in result["notes"]:
        lines.append("Note: " + note)
    for item in made["skipped"]:
        lines.append("Skipped: " + item)
    errors = result["check_report"]["errors"] + len(lesson["errors"])
    return (1 if errors else 0), lines


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.check_env:
        if args.brief is not None or args.out is not None:
            parser.error("Run --check-env without the brief or output folder.")
        code, tools = check_environment(args)
        if code:
            return code
        if args.check_env:
            console("Local tools ready. Environment ready. Run with your brief and --out <folder>.")
            console(f"Python {tools['python']}; browser: {tools['browser'] or 'not needed (--no-preview)'}")
            return 0
    if not args.brief or not args.out:
        parser.error("Supply a UTF-8 JSON lesson brief and a new or empty output folder.")
    code, tools = check_environment(args)
    if code:
        return code
    problem = output_problem(args.out)
    if problem:
        return fail(problem)
    task = "local"
    try:
        with Staging(args.out) as stage:
            exit_code, lines = run_task(args, tools, stage.path, task)
    except FitError as exc:
        return fail(f"Text does not fit at classroom projection size: {exc}", code=1)
    except UserError as exc:
        return fail(str(exc), code=2)
    except PermissionError:
        return fail(f"Cannot write to {args.out}: permission denied. Choose a writable folder.", code=2)
    except OSError as exc:
        return fail(f"Could not read or write a file: {getattr(exc, 'filename', '') or ''} ({exc.strerror or exc}).", code=2)
    for line in lines:
        console(line)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
