"""Formal entry for Pop Color Block Sale Key Visual (IMG-090).

Execution order:
  1. --check-env              offline tool check, no brief read, runs 100% locally offline, exit 2 on gaps
  3. --offer ...  tool check, output check, read brief and render
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _skill_environment import check_environment as framework_check  # noqa: E402
import compose  # noqa: E402
import pricing  # noqa: E402
import sk_browser  # noqa: E402
import sk_env  # noqa: E402
import sk_fonts  # noqa: E402
import texts  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

SKILL_NAME = "commercial-imagery-pop-color-sale-visual"
SKILL_VERSION = "0.9.0"
REQUIREMENTS = ()


class UserError(Exception):
    """Actionable problem the user can fix (invalid brief, blocked wording, overflow)."""


def add_product_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--offer", help="offer brief JSON file (local brief JSON file)")
    parser.add_argument("--out", help="new or empty output folder")
    parser.add_argument("--lang", default="en", choices=["en", "zh"], help="artwork and rules language (default: en)")
    parser.add_argument(
        "--palette", default="volt-cobalt",
        choices=["volt-cobalt", "coral-lime", "cyber-tangerine"],
        help="Pop Color Block palette (default: volt-cobalt)",
    )
    parser.add_argument(
        "--formats", default="all",
        help="all or comma list: banner-16x9,poster-3x4,poster-9x16,poster-1x1,poster-a4,poster-a3",
    )
    parser.add_argument("--brand-accent", help="optional 6-digit hex color override for primary block (WCAG AA checked)")
    parser.add_argument("--plan", action="store_true", help="verify prices and write rules/report only (no browser render)")
    parser.add_argument("--keep-html", action="store_true", help="keep generated HTML files in out/html/")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Pop Color Block Sale Key Visual: verified sale posters, banner, A4/A3 print PDFs and rules."
    )
    parser.add_argument("--check-env", action="store_true", help="check local tools only (offline local check)")
    parser.add_argument("--browser", help="path to Chrome, Edge or Chromium if not found automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with font files (repeatable)")
    add_product_arguments(parser)
    return parser


def parse_formats(raw: str) -> list[str]:
    if raw.strip().lower() == "all":
        return list(compose.DEFAULT_FORMATS)
    chosen = [part.strip() for part in raw.split(",") if part.strip()]
    bad = [x for x in chosen if x not in compose.FORMATS]
    if bad or not chosen:
        raise UserError("Unknown format(s): %s. Choose from: %s." % (
            ", ".join(bad) or raw, ", ".join(compose.DEFAULT_FORMATS)))
    return list(dict.fromkeys(chosen))


def font_needs(args) -> list:
    return compose.font_needs_for(args.lang)


def check_environment(args) -> tuple:
    """Offline check of browser and fonts. Never opens the brief or starts the browser."""
    tools: dict = {}
    gaps: list = []
    if not getattr(args, "plan", False):
        tools["browser"] = sk_env.find_browser(args.browser)
        gaps += sk_env.browser_gap(tools["browser"], "renders posters, banner and A4/A3 print PDFs")
        plan = sk_fonts.resolve(font_needs(args), args.fonts_dir)
        tools["fonts"] = plan
        gaps += plan.missing
    code = framework_check(list(REQUIREMENTS), extra_missing=gaps)
    return code, tools


def run_task(args, tools: dict, stage: Path, task: str) -> list:
    offer_path = Path(args.offer)
    if not offer_path.is_file():
        raise UserError("Offer brief not found: %s" % args.offer)
    try:
        raw = json.loads(offer_path.read_text(encoding="utf-8-sig"))
    except ValueError as err:
        raise UserError("Invalid JSON in %s: %s" % (offer_path.name, err))

    if args.brand_accent:
        raw = dict(raw)
        raw["brand_accent"] = args.brand_accent

    formats = parse_formats(args.formats)
    campaign, ledger, problems = pricing.build(raw)
    if problems.blocks:
        prob_path = Path(args.out).resolve().parent / (Path(args.out).name + "-offer-problems.md")
        try:
            prob_path.write_text(texts.render_problems_md(problems), encoding="utf-8")
            hint = " Details written to %s." % prob_path.name
        except OSError:
            hint = ""
        summary = "; ".join("%s: %s" % (b["field"], b["en"]) for b in problems.blocks[:5])
        if len(problems.blocks) > 5:
            summary += " (+%d more)" % (len(problems.blocks) - 5)
        raise UserError("Offer verification failed (%d blocking issues): %s%s" % (len(problems.blocks), summary, hint))

    pal, accent_note = compose.resolve_palette(args.palette, campaign.get("brand_accent"))
    if accent_note:
        problems.note("brand_accent", accent_note, accent_note)
    contrast = compose.check_palette_contrast(pal, args.palette)

    rules_name = "rules-%s.md" % args.lang
    rules_text = texts.render_rules_md(campaign, args.lang)

    (stage / "campaign.json").write_text(json.dumps(campaign, ensure_ascii=False, indent=2), encoding="utf-8")
    ledger.write(stage / "numbers.json", extra={"store": campaign["store_name"], "event": campaign["event_name"]})
    (stage / rules_name).write_text(rules_text, encoding="utf-8")

    if args.plan:
        (stage / "offer-check.md").write_text(texts.render_check_md(campaign, problems), encoding="utf-8")
        return [
            "Plan verified (0 blocking issues). Review offer-check.md and %s, then re-run without --plan."
            % rules_name
        ]

    plan: sk_fonts.FontPlan = tools["fonts"]
    with tempfile.TemporaryDirectory(prefix="sk-pcb-sale-") as tmp:
        browser = sk_browser.Browser(tools["browser"], work_dir=tmp)
        try:
            readback, all_texts, layout_errors = compose.render_formats(
                campaign, args.lang, pal, formats, plan, browser, stage, keep_html=args.keep_html,
            )
        except sk_browser.BrowserError as err:
            raise UserError("Browser rendering failed: %s" % err)

    if layout_errors:
        raise UserError(
            "Rendered artwork failed layout/contrast/price checks: %s. Shorten the named text or adjust brief."
            % "; ".join(layout_errors[:5])
        )

    untraced = pricing.audit_rendered_numbers(all_texts, raw, ledger, campaign=campaign)
    if untraced:
        raise UserError(
            "Untraced number(s) found in rendered artwork: %s."
            % ", ".join("%s (%s)" % (u["number"], u["text"]) for u in untraced)
        )

    (stage / "offer-check.md").write_text(texts.render_check_md(campaign, problems, readback, untraced), encoding="utf-8")
    meta = {
        "skill": SKILL_NAME,
        "version": SKILL_VERSION,
        "lang": args.lang,
        "palette": args.palette,
        "brand_accent": campaign.get("brand_accent"),
        "formats": readback,
        "contrast": contrast,
        "fonts_used": {k: {str(w): f.family for w, f in v.items()} for k, v in plan.faces.items()},
        "font_notes": plan.notes,
    }
    (stage / "run-meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return [
        "Rendered %d format(s) (%s) in palette=%s lang=%s; all prices verified and 0 untraced numbers."
        % (len(formats), ", ".join(formats), args.palette, args.lang),
        "Outputs written to %s (rules: %s, report: offer-check.md)." % (args.out, rules_name),
    ]


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.check_env:
        code, _ = check_environment(args)
        if code == 0:
            console("All tools found. Environment ready. Run with your brief and --out <folder>.")
        return code
    if not args.offer or not args.out:
        parser.error("pass --offer <brief.json> and --out <output folder>")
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
        return fail("Could not read or write a file: %s (%s)." % (
            getattr(error, "filename", "") or "", error.strerror or error))
    for line in lines or []:
        console(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
