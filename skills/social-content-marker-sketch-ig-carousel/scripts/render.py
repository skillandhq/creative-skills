"""Marker Sketch Instagram Explainer Carousel: formal CLI entry script.

Usage:
  python scripts/render.py --check-env [--lang en|zh|ja|ko] [--browser PATH] [--fonts-dir DIR]
  python scripts/render.py <brief.json> --out <dir>
                           [--lang en|zh|ja|ko] [--palette mint-paper|sunny-notepad|kraft-studio|chalk-marker]
                           [--accent #RRGGBB] [--ratios 3x4,4x5] [--seed TEXT]
                           [--draft | --plan-only] [--allow-extended]
                           [--browser PATH] [--fonts-dir DIR]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _skill_environment import check_environment as framework_check  # noqa: E402
import ms_brief  # noqa: E402
import sk_env  # noqa: E402
import sk_fonts  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

SKILL_NAME = "social-content-marker-sketch-ig-carousel"
SKILL_VERSION = "0.9.0"
SKILL_DIR = Path(__file__).resolve().parent.parent
REQUIREMENTS = ("pillow",)


class UserError(Exception):
    """A problem the user can fix (invalid brief, missing font, or visual readability error)."""


def add_product_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("brief", nargs="?", help="brief JSON file (local brief JSON file)")
    parser.add_argument("--out", help="new or empty output folder")
    parser.add_argument(
        "--lang",
        choices=list(ms_brief.VALID_LANGS),
        help="delivery language for font check and optional brief override (default: en for --check-env)",
    )
    parser.add_argument(
        "--palette",
        choices=["mint-paper", "sunny-notepad", "kraft-studio", "chalk-marker"],
        help="marker-sketch palette override (default from brief or mint-paper)",
    )
    parser.add_argument(
        "--accent",
        help="custom primary marker accent hex color like #0F7A5A (checked for WCAG AA contrast)",
    )
    parser.add_argument(
        "--ratios",
        default="3x4,4x5",
        help="comma-separated ratios to render: 3x4, 4x5, or 3x4,4x5 (default: 3x4,4x5)",
    )
    parser.add_argument(
        "--seed",
        default="marker-01",
        help="deterministic seed for hand-drawn marker jitter (same seed reproduces identical paths)",
    )
    parser.add_argument(
        "--draft",
        action="store_true",
        help="fast draft mode: render Slide 1 + grid-preview + caption-and-alt.md + check-report.md",
    )
    parser.add_argument(
        "--plan-only",
        action="store_true",
        help="validate brief and write page-plan.md, caption-and-alt.md, and check-report.md without rendering PNGs",
    )
    parser.add_argument(
        "--allow-extended",
        action="store_true",
        help="allow 0-18 points (2-20 slides total) for extended Instagram and Threads carousels",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Render a Marker Sketch Instagram/Threads explainer carousel (3:4 and 4:5 PNGs, caption-and-alt.md, readability checks)."
    )
    parser.add_argument("--check-env", action="store_true", help="check local tools only (offline local check)")
    parser.add_argument("--browser", help="path to Chrome or Edge if not found automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with OFL font files (repeatable)")
    add_product_arguments(parser)
    return parser


def font_needs_for_lang(lang: str) -> list:
    tokens = ms_brief.load_style_tokens(SKILL_DIR)
    fcfg = tokens["typography"]["fonts"]
    needs = [
        sk_fonts.FontNeed(
            "marker",
            fcfg["marker"]["family"],
            tuple(fcfg["marker"]["weights"]),
            "Marker Sketch display headlines, step numbers, and circled stamps",
            fcfg["marker"]["download"],
            tuple(fcfg["marker"]["alternates"]),
        ),
        sk_fonts.FontNeed(
            "note",
            fcfg["note"]["family"],
            tuple(fcfg["note"]["weights"]),
            "Handwritten sticky notes, tags, and handle annotations",
            fcfg["note"]["download"],
            tuple(fcfg["note"]["alternates"]),
        ),
        sk_fonts.FontNeed(
            "body",
            fcfg["body"]["family"],
            tuple(fcfg["body"]["weights"]),
            "High-legibility rounded sans-serif body text and recap bullets",
            fcfg["body"]["download"],
            tuple(fcfg["body"]["alternates"]),
        ),
    ]
    if lang in fcfg["cjk"]:
        c = fcfg["cjk"][lang]
        label_map = {"zh": "Chinese", "ja": "Japanese", "ko": "Korean"}
        needs.append(
            sk_fonts.FontNeed(
                "cjk_" + lang,
                c["family"],
                tuple(c["weights"]),
                "%s headings, sticky notes, and body copy" % label_map[lang],
                c["download"],
                tuple(c["alternates"]),
            )
        )
    return needs


def check_environment(args) -> tuple:
    """Offline tool check: never reads the brief, never launches a browser, never contacts the network."""
    tools: dict = {}
    gaps: list = []
    lang = args.lang or "en"
    tools["browser"] = sk_env.find_browser(args.browser)
    gaps += sk_env.browser_gap(tools["browser"], "renders Marker Sketch HTML/SVG slides to PNG", minimum=117)
    plan = sk_fonts.resolve(font_needs_for_lang(lang), args.fonts_dir)
    tools["fonts"] = plan
    tools["checked_lang"] = lang
    gaps += plan.missing
    code = framework_check(list(REQUIREMENTS), extra_missing=gaps)
    return code, tools


def _parse_ratios(raw: str) -> list[str]:
    parts = [p.strip().lower() for p in (raw or "").split(",") if p.strip()]
    if not parts or any(p not in ms_brief.VALID_RATIOS for p in parts):
        raise UserError("Invalid --ratios %r. Use 3x4, 4x5, or 3x4,4x5." % raw)
    return list(dict.fromkeys(parts))


def run_task(args, tools: dict, stage: Path, task: str) -> list[str]:
    ratios = _parse_ratios(args.ratios)
    tokens = ms_brief.load_style_tokens(SKILL_DIR)
    wordlists = ms_brief.load_wordlists(SKILL_DIR)
    try:
        brief, palette, warnings = ms_brief.load_and_validate(
            Path(args.brief),
            tokens,
            wordlists,
            lang_override=args.lang,
            palette_override=args.palette,
            accent_override=args.accent,
            allow_extended=bool(args.allow_extended),
        )
    except ms_brief.BriefError as exc:
        raise UserError(str(exc))

    font_plan = tools["fonts"]
    if brief["lang"] != tools.get("checked_lang"):
        font_plan = sk_fonts.resolve(font_needs_for_lang(brief["lang"]), args.fonts_dir)
        if font_plan.missing:
            missing_lines = "\n".join("- %s -- %s" % item for item in font_plan.missing)
            raise UserError("Missing OFL fonts for delivery language %r:\n%s" % (brief["lang"], missing_lines))

    import ms_render  # imported only after check_environment confirms Pillow

    try:
        meta = ms_render.render_carousel(
            brief=brief,
            tokens=tokens,
            palette=palette,
            ratios=ratios,
            browser_path=tools["browser"],
            font_plan=font_plan,
            skill_dir=SKILL_DIR,
            stage=stage,
            warnings=warnings,
            seed=args.seed or "marker-01",
            draft=bool(args.draft),
            plan_only=bool(args.plan_only),
        )
    except ms_render.RenderError as exc:
        raise UserError(str(exc))

    lines = [
        "Mode: %s | Rendered %d/%d slides (%s) for %r in %s."
        % (meta["mode"], meta["rendered_slides"], meta["slide_count"], ", ".join(ratios), brief["topic"], brief["lang"]),
        "Palette: %s (%s, accent contrast %.2f:1 on paper)."
        % (palette["label"], palette["accent"], palette["contrast"]["accent_on_paper"]),
        "Grid check: %s" % meta["grid_crop_status"],
        "Outputs: %s" % Path(args.out).resolve(),
    ]
    for note in font_plan.notes:
        lines.append("Font note: %s" % note)
    for warn in warnings:
        lines.append("Reminder: %s" % warn)
    return lines


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.check_env:
        code, tools = check_environment(args)
        if code == 0:
            font_keys = ", ".join(sorted(tools["fonts"].faces))
            console("Ready: browser=%s; fonts=%s (%s)." % (tools["browser"], font_keys, tools["checked_lang"]))
            for note in tools["fonts"].notes:
                console("Font note: %s" % note)
            console("Environment ready. Run with your brief and --out <folder>.")
        return code
    if not args.brief or not args.out:
        parser.error("give the brief JSON file and --out <folder>")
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
        return fail(str(error), code=1)
    except OSError as error:
        return fail(
            "Could not read or write a file: %s (%s)."
            % (getattr(error, "filename", "") or "", error.strerror or error),
            code=1,
        )
    for line in lines or []:
        console(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
