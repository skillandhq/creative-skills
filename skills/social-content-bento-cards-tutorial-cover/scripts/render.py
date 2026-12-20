"""Bento Cards Tutorial Video Cover: formal CLI entry script.

Order (do not change):
  render.py --check-env [--lang L] [--fonts-dir DIR]              offline tool check, not counted
  render.py brief.json --out DIR  [options]           tool + output check, licence, run
  render.py brief.json --check-brief  [options]       same task, checks brief & images only
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _skill_environment import check_environment as framework_check  # noqa: E402
import bc_brief  # noqa: E402
import bc_crop  # noqa: E402
import bc_engine  # noqa: E402
import sk_browser  # noqa: E402
import sk_env  # noqa: E402
import sk_fonts  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

SKILL_NAME = "social-content-bento-cards-tutorial-cover"
SKILL_VERSION = "0.9.0"
REQUIREMENTS = ("pillow",)


class UserError(Exception):
    """A problem the user can fix (invalid brief, text too long); printed without a traceback."""


def add_product_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("brief", nargs="?", help="brief JSON file (local brief JSON file)")
    parser.add_argument("--out", help="new or empty output folder")
    parser.add_argument(
        "--formats",
        help="comma-separated formats to render: 16x9,9x16,3x4 (default: all three)",
    )
    parser.add_argument(
        "--theme",
        choices=("studio-light", "warm-paper", "obsidian-dark"),
        help="bento card colour theme (default: from brief or studio-light)",
    )
    parser.add_argument(
        "--variant",
        choices=bc_brief.VARIANTS,
        help="bento layout variant A or B (default: from brief or A)",
    )
    parser.add_argument(
        "--lang",
        choices=bc_brief.LANGS,
        help="cover text language (default: from brief or en during --check-env)",
    )
    parser.add_argument("--profile", help="optional channel profile JSON (theme, brand colours, channel name, logo)")
    parser.add_argument(
        "--scale",
        type=int,
        choices=(1, 2),
        default=1,
        help="1 = 1920x1080 / 1080x1920 / 1080x1440 (default); 2 = 3840x2160 (4K) / 2160x3840 / 2160x2880",
    )
    parser.add_argument("--check-brief", action="store_true", help="validate brief and images only; writes nothing")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Render Bento Cards tutorial video covers (16:9, 9:16, 3:4) with safe-zone and phone readability checks."
    )
    parser.add_argument("--check-env", action="store_true", help="check local tools only (offline local check)")
    parser.add_argument("--browser", help="path to Chrome or Edge if it is not found automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with font files (repeatable)")
    add_product_arguments(parser)
    return parser


def font_needs(args) -> list:
    data = bc_engine.assets()
    return bc_engine.font_needs(args.lang or "en", data)


def check_environment(args) -> tuple:
    """Offline: checks local tools and fonts only, never reads the brief, never launches browser."""
    tools: dict = {}
    gaps: list = []
    tools["browser"] = sk_env.find_browser(args.browser)
    gaps += sk_env.browser_gap(tools["browser"], "renders the bento-cards tutorial covers and readability check sheet")
    plan = sk_fonts.resolve(font_needs(args), bc_engine.fonts_dirs(args))
    tools["fonts"] = plan
    gaps += plan.missing
    code = framework_check(list(REQUIREMENTS), extra_missing=gaps)
    return code, tools


def run_task(args, tools: dict, stage: Path, task: str) -> list:
    return bc_engine.run(args, str(tools["browser"]), stage)


def explain(error) -> str:
    if isinstance(error, bc_brief.BriefError):
        return "The brief needs changes:\n" + "\n".join("- " + p for p in error.problems)
    if isinstance(error, bc_engine.RunError):
        return "\n".join(error.problems)
    if isinstance(error, bc_engine.MissingFonts):
        return (
            "Fonts for this language are missing:\n"
            + "\n".join("- %s: %s" % pair for pair in error.missing)
            + "\nInstall them or pass --fonts-dir."
        )
    return str(error)


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.check_env:
            code, _ = check_environment(args)
            if code == 0:
                console("All tools found. Environment ready. Run with your brief and --out <folder>.")
            return code
    except UserError as error:
        return fail(str(error))

    if not args.brief or not (args.out or args.check_brief):
        parser.error("give the brief file and --out (or --check-brief)")
    try:
        code, tools = check_environment(args)
    except UserError as error:
        return fail(str(error))
    if code:
        return code
    if not args.check_brief:
        problem = output_problem(args.out)
        if problem:
            return fail(problem)

    task = "local"
    user_errors = (UserError, bc_brief.BriefError, bc_crop.CropError, bc_engine.RunError)
    try:
        if args.check_brief:
            lines = bc_engine.check_brief(args)
        else:
            with Staging(args.out) as stage:
                lines = run_task(args, tools, stage.path, task)
    except bc_engine.MissingFonts as error:
        return fail(explain(error), code=2)
    except sk_browser.BrowserError as error:
        return fail(
            "The browser could not render the covers: %s Close other browser windows or pass --browser, then retry."
            % error,
            code=2,
        )
    except user_errors as error:
        return fail(explain(error), code=1)
    except OSError as error:
        return fail(
            "Could not read or write a file: %s (%s)."
            % (getattr(error, "filename", "") or "", error.strerror or error),
        )
    for line in lines or []:
        console(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
