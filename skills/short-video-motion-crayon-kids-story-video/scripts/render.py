"""Crayon Kids Story Video — formal entry point.

Follows the required Skilland paid Skill lifecycle:
  1. --check-env              offline tool & font check (no brief read, runs 100% locally offline, exit 2 on gaps)
  3. --brief ... --out ... 
                              tool check, output folder check, open brief,
                              then render into a staging folder and publish atomically on success.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.dont_write_bytecode = True
SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

from _skill_environment import check_environment as framework_check  # noqa: E402
import ck_plan  # noqa: E402
import ck_render  # noqa: E402
import sk_env  # noqa: E402
import sk_fonts  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

SKILL_NAME = "short-video-motion-crayon-kids-story-video"
SKILL_VERSION = "0.9.0"

REQUIREMENTS = ("pillow",)


class UserError(Exception):
    """User-fixable problem printed cleanly without a traceback."""


def add_product_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--brief", help="story brief JSON file (local brief JSON file)")
    parser.add_argument("--out", help="new or empty output folder")
    parser.add_argument(
        "--aspects",
        default="16x9,9x16",
        help="comma-separated aspect ratios: 16x9, 9x16, or 16x9,9x16 (default: 16x9,9x16)",
    )
    parser.add_argument(
        "--lang",
        choices=list(ck_plan.VALID_LANGS),
        help="story & font language override (en, zh, ja, ko); defaults to brief lang or en",
    )
    parser.add_argument(
        "--subtitle-langs",
        help="comma-separated SRT subtitle languages to export (default: story language plus any in brief)",
    )
    parser.add_argument(
        "--palette",
        choices=["drawing-pad", "cream-sketch", "sky-notebook"],
        help="crayon paper palette override",
    )
    parser.add_argument("--accent", help="optional 6-digit hex crayon accent color override, e.g. #C8332B")
    parser.add_argument("--seed", type=int, help="integer crayon stroke & wiggle seed")
    parser.add_argument(
        "--plan-only",
        "--no-video",
        dest="plan_only",
        action="store_true",
        help="skip FFmpeg video encoding; output storyboard, SRT captions, sources, covers, keyframes and HTML preview",
    )
    parser.add_argument(
        "--scene",
        type=int,
        help="1-based scene number to force re-render while reusing unchanged scene clips from --reuse-from or --out",
    )
    parser.add_argument(
        "--reuse-from",
        help="existing project output folder whose unchanged scene MP4 clips can be reused",
    )
    parser.add_argument(
        "--allow-existing",
        action="store_true",
        help="allow writing back into an existing output folder (useful with --scene)",
    )
    parser.add_argument(
        "--allow-short",
        action="store_true",
        help="allow total duration under 30 seconds for short drafts or quick checks",
    )
    parser.add_argument(
        "--excerpt-start",
        type=float,
        default=0.0,
        help="start offset in seconds when exporting an excerpt MP4 (default: 0)",
    )
    parser.add_argument(
        "--excerpt-seconds",
        type=float,
        help="also export a compact preview excerpt MP4 up to this many seconds (max 20 s, <= 4 MiB)",
    )
    parser.add_argument(
        "--audio",
        help="optional local audio file (requires audio.license_confirmed: true in the brief)",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Render a Crayon Kids Story Video in 16:9 and 9:16 with storyboard, 4-language SRT captions, verified sources, covers, and offline HTML preview."
    )
    parser.add_argument("--check-env", action="store_true", help="check local tools and fonts only (offline local check)")
    parser.add_argument("--browser", help="path to Chrome or Edge if not found automatically")
    parser.add_argument("--ffmpeg", help="path to ffmpeg if not found automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder containing font files (repeatable)")
    add_product_arguments(parser)
    return parser


def _parse_aspects(raw: str) -> list[str]:
    parts = [p.strip().lower().replace(":", "x") for p in (raw or "").split(",") if p.strip()]
    if not parts:
        return ["16x9", "9x16"]
    out: list[str] = []
    for p in parts:
        if p not in ck_plan.VALID_ASPECTS:
            raise UserError(f"Unsupported aspect ratio '{p}'. Use 16x9, 9x16, or 16x9,9x16.")
        if p not in out:
            out.append(p)
    return out


def font_needs(args, lang: str | None = None) -> list[sk_fonts.FontNeed]:
    """Declare required SIL OFL fonts for the target language without bundling font binaries."""
    tokens = ck_plan.load_style_tokens(SKILL_ROOT)
    chosen_lang = (lang or args.lang or "en").lower()
    needs: list[sk_fonts.FontNeed] = []
    for info in tokens["fonts"]["latin"]:
        needs.append(
            sk_fonts.FontNeed(
                key=info["key"],
                family=info["family"],
                weights=tuple(info["weights"]),
                purpose=info["purpose"],
                download=info["download"],
                alternates=tuple(info.get("alternates") or ()),
            )
        )
    if chosen_lang in tokens["fonts"]["cjk"]:
        for info in tokens["fonts"]["cjk"][chosen_lang]:
            needs.append(
                sk_fonts.FontNeed(
                    key=info["key"],
                    family=info["family"],
                    weights=tuple(info["weights"]),
                    purpose=info["purpose"],
                    download=info["download"],
                )
            )
    return needs


def check_environment(args) -> tuple[int, dict]:
    """Offline tool & font check; never reads the brief and never contacts the license service."""
    tools: dict = {}
    gaps: list = []
    requirements = list(REQUIREMENTS)

    tools["browser"] = sk_env.find_browser(args.browser)
    gaps += sk_env.browser_gap(tools["browser"], "renders Crayon Kids storybook spreads, covers, and keyframes")

    if not args.plan_only:
        tools["ffmpeg"] = sk_env.find_ffmpeg(args.ffmpeg)
        if tools["ffmpeg"]:
            requirements.append("ffmpeg")
        else:
            gaps.append(
                (
                    "FFmpeg (libx264)",
                    "encodes 16:9 and 9:16 H.264 MP4 videos (or pass --plan-only / --no-video for storyboard, SRT, covers and HTML preview without FFmpeg) - download: ffmpeg.org/download.html",
                )
            )
    else:
        tools["ffmpeg"] = sk_env.find_ffmpeg(args.ffmpeg)

    plan = sk_fonts.resolve(font_needs(args), args.fonts_dir)
    tools["fonts"] = plan
    gaps += plan.missing

    code = framework_check(requirements, ffmpeg=tools.get("ffmpeg") or "ffmpeg", extra_missing=gaps)
    return code, tools


def run_task(args, tools: dict, stage: Path, task: str) -> list[str]:
    """Read brief, enforce fact-source & safety rules, render all deliverables into `stage`."""
    brief_path = Path(args.brief).expanduser().resolve()
    if not brief_path.is_file():
        raise UserError(f"Brief file not found: {args.brief}")

    aspects = _parse_aspects(args.aspects)
    tokens = ck_plan.load_style_tokens(SKILL_ROOT)
    try:
        plan = ck_plan.load_and_validate_brief(
            brief_path,
            tokens,
            lang_override=args.lang,
            palette_override=args.palette,
            accent_override=args.accent,
            seed_override=args.seed,
            plan_only=args.plan_only,
            allow_short_cli=args.allow_short,
            audio_cli=args.audio,
        )
    except ck_plan.PlanError as exc:
        raise UserError(str(exc))

    font_plan = tools["fonts"]
    if not args.lang and plan["lang"] != "en":
        font_plan = sk_fonts.resolve(font_needs(args, lang=plan["lang"]), args.fonts_dir)
        if font_plan.missing:
            missing_lines = "; ".join(f"{n} ({p})" for n, p in font_plan.missing)
            raise UserError(f"Missing fonts for language '{plan['lang']}': {missing_lines}")

    if args.scene is not None and not (1 <= args.scene <= len(plan["scenes"])):
        raise UserError(f"--scene must be between 1 and {len(plan['scenes'])}, got {args.scene}.")

    if args.subtitle_langs:
        sub_langs = []
        for s in args.subtitle_langs.split(","):
            sl = s.strip().lower()
            if sl not in ck_plan.VALID_LANGS:
                raise UserError(f"Unsupported subtitle language '{sl}'. Choose from {', '.join(ck_plan.VALID_LANGS)}.")
            if sl not in sub_langs:
                sub_langs.append(sl)
        if plan["lang"] not in sub_langs:
            sub_langs.insert(0, plan["lang"])
    else:
        sub_langs = [plan["lang"]]
        for sc in plan["scenes"]:
            for sl in sc["subtitles"]:
                if sl not in sub_langs:
                    sub_langs.append(sl)

    text_out = ck_plan.write_text_outputs(plan, tokens, stage, aspects, sub_langs)

    cache_source: Path | None = None
    if args.reuse_from:
        cache_source = Path(args.reuse_from).expanduser().resolve()
    elif args.allow_existing:
        cand = Path(args.out).expanduser().resolve()
        if cand.is_dir():
            cache_source = cand

    report = ck_render.render_story(
        skill_root=SKILL_ROOT,
        plan=plan,
        tokens=tokens,
        out_dir=stage,
        aspects=aspects,
        captions_by_aspect=text_out["captions"],
        browser_path=tools["browser"],
        ffmpeg_path=tools.get("ffmpeg"),
        font_plan=font_plan,
        plan_only=args.plan_only,
        scene_only=args.scene,
        cache_source_dir=cache_source,
        excerpt_start=args.excerpt_start,
        excerpt_seconds=args.excerpt_seconds,
    )

    mode = "plan-only (no MP4)" if args.plan_only else "full video + story kit"
    lines = [
        f"Done ({mode}): '{plan['title']}' [{plan['lang']}, {plan['palette_name']}, {plan['total_duration']:.1f} s, {len(plan['scenes'])} scenes]",
        f"Aspects: {', '.join(aspects)} | SRT files: {', '.join(text_out['srt_files'])}",
        f"Layout audit: {report['layout_audit']['checked_pages']} pages checked, {report['layout_audit']['pages_with_issues']} with issues",
        f"Sources: {report['verified_facts_count']} verified facts, {len(report['needs_source'])} needing source",
        f"Output folder: {Path(args.out).expanduser().resolve()}",
    ]
    for asp, meta in report["mp4"].items():
        lines.append(
            f"MP4 {asp}: story-{asp}.mp4 ({meta.get('width')}x{meta.get('height')}, {meta.get('duration')}s, {meta.get('bytes')} bytes, audio={meta.get('has_audio')})"
        )
    return lines


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.check_env:
        code, _ = check_environment(args)
        if code == 0:
            console("All tools found. Environment ready. Run with your brief and --out <folder>.")
        return code
    if not args.brief or not args.out:
        parser.error("provide --brief <brief.json> and --out <output-folder>")
    code, tools = check_environment(args)
    if code:
        return code
    problem = output_problem(args.out, allow_existing=args.allow_existing)
    if problem:
        return fail(problem)
    task = "local"
    try:
        with Staging(args.out, allow_existing=args.allow_existing) as stage:
            lines = run_task(args, tools, stage.path, task)
    except UserError as error:
        return fail(str(error))
    except (OSError, RuntimeError) as error:
        return fail(f"Render error: {error}")
    for line in lines or []:
        console(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
