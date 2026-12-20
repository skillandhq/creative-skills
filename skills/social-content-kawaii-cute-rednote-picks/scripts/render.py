"""Kawaii Cute RedNote Product Picks formal entry point (SOC-011).

Order:
  1. --check-env              offline tool & font check (exit 2 on gaps)
  3. --brief ... --out ... 
                              tool check -> output folder check -> read brief & render
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from _skill_environment import check_environment as framework_check  # noqa: E402
import core  # noqa: E402
from core.styles import SUPPORTED_AD_MODES, SUPPORTED_LANGS, SUPPORTED_MOODS  # noqa: E402
import sk_assets  # noqa: E402
import sk_browser  # noqa: E402
import sk_env  # noqa: E402
import sk_fonts  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

SKILL_NAME = "social-content-kawaii-cute-rednote-picks"
SKILL_VERSION = "0.9.0"
REQUIREMENTS = ("pillow",)


class UserError(Exception):
    """Actionable user problem (ad-law block, invalid slide count, bad local photo path)."""


def font_needs_for(lang: str) -> list[sk_fonts.FontNeed]:
    needs = [
        sk_fonts.FontNeed(
            "latin-display", "Lilita One", (400,),
            "Chunky kawaii display numerals, price stickers & English headings",
            "fonts.google.com/specimen/Lilita+One",
        ),
        sk_fonts.FontNeed(
            "latin-sans", "DM Sans", (400, 700),
            "Clean rounded-friendly Latin body text & pill tags",
            "fonts.google.com/specimen/DM+Sans",
        ),
    ]
    if lang == "zh":
        needs.extend([
            sk_fonts.FontNeed(
                "sc-display", "ZCOOL QingKe HuangYou", (400,),
                "Cute rounded Simplified Chinese cover & sticker titles",
                "fonts.google.com/specimen/ZCOOL+QingKe+HuangYou",
            ),
            sk_fonts.FontNeed(
                "sc-sans", "Noto Sans SC", (700,),
                "Legible Simplified Chinese card reasons & comparison table",
                "fonts.google.com/noto/specimen/Noto+Sans+SC",
            ),
        ])
    elif lang == "ja":
        needs.extend([
            sk_fonts.FontNeed(
                "jp-display", "Mochiy Pop One", (400,),
                "Kawaii Japanese pop display headlines & price badges",
                "fonts.google.com/specimen/Mochiy+Pop+One",
            ),
            sk_fonts.FontNeed(
                "jp-sans", "Noto Sans JP", (400, 700),
                "Japanese body copy, speech bubbles & summary table",
                "fonts.google.com/noto/specimen/Noto+Sans+JP",
            ),
        ])
    elif lang == "ko":
        needs.extend([
            sk_fonts.FontNeed(
                "kr-display", "Do Hyeon", (400,),
                "Rounded kawaii Korean display headlines & badges",
                "fonts.google.com/specimen/Do+Hyeon",
            ),
            sk_fonts.FontNeed(
                "kr-sans", "Noto Sans KR", (400, 700),
                "Korean body copy & keep-all summary table",
                "fonts.google.com/noto/specimen/Noto+Sans+KR",
            ),
        ])
    return needs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate a Kawaii Cute 3:4 (1080x1440) Xiaohongshu / RedNote product-picks carousel: "
            "high-CTR cover, alternating polaroid/split/arch product pick cards, comparison recap card, "
            "plus 4-language post-copy.md (<=20 char titles, body, hashtags, alt-text) and audit-report.json."
        )
    )
    parser.add_argument("--check-env", action="store_true", help="check local tools and fonts only (offline local check)")
    parser.add_argument("--browser", help="path to Chrome or Edge if not detected automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder containing SIL OFL font files (repeatable)")
    parser.add_argument("--brief", help="product picks brief JSON file (read only after licence authorization)")
    parser.add_argument("--out", help="new or empty output directory")
    parser.add_argument("--mood", default="strawberry-cream", choices=list(SUPPORTED_MOODS),
                        help="built-in kawaii palette mood (default: strawberry-cream)")
    parser.add_argument("--lang", default="zh", choices=list(SUPPORTED_LANGS),
                        help="carousel & copy language (default: zh)")
    parser.add_argument("--ad-mode", default="strict", choices=list(SUPPORTED_AD_MODES),
                        help="advertising-law gate: strict (hard-block prohibited superlatives) or warn (flag with rewrite advice)")
    parser.add_argument("--max-slides", type=int, default=18,
                        help="maximum slides allowed (RedNote range: 1-18, default: 18)")
    parser.add_argument("--ai-generated", action="store_true",
                        help="explicitly apply platform AI-generated content disclosure badge & copy notice")
    parser.add_argument("--brand-profile", help="optional brand profile JSON with WCAG >=4.5:1 auto-contrast guard")
    parser.add_argument("--preflight", action="store_true",
                        help="validate brief, ad-law compliance, title lengths & pricing without rendering PNGs")
    parser.add_argument("--dump-core-io", help="optional folder to write pure-core input/output JSON snapshots for debugging")
    return parser


def check_environment(args) -> tuple[int, dict]:
    """Offline tool & font check: zero material reads, zero network calls."""
    tools: dict = {}
    gaps: list[tuple[str, str]] = []
    browser, browsers, detail = sk_env.find_working_browser(args.browser)
    tools["browsers"] = browsers
    gaps += sk_env.browser_gap(browser, "renders 1080x1440 3:4 Kawaii Cute RedNote PNG slides", detail=detail)
    plan = sk_fonts.resolve(font_needs_for(args.lang), args.fonts_dir)
    tools["fonts"] = plan
    gaps += plan.missing
    code = framework_check(list(REQUIREMENTS), extra_missing=gaps)
    return code, tools


def _load_json(path: Path, label: str) -> dict:
    if not path.is_file():
        raise UserError(f"{label} file not found: {path.name}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        raise UserError(f"Could not read {label} JSON ({path.name}): {err}") from err
    if not isinstance(data, dict):
        raise UserError(f"{label} JSON must be an object.")
    return data


def _resolve_local_photos(
    brief: dict,
    brief_dir: Path,
    ws_root: Path,
) -> tuple[dict[str, str], dict[str, dict[str, bool]]]:
    """Validate optional product photos strictly inside workspace roots using is_relative_to."""
    roots = [ws_root.resolve(), brief_dir.resolve()]
    asset_uris: dict[str, str] = {}
    item_flags: dict[str, bool] = {}

    raw_items = brief.get("items")
    if not isinstance(raw_items, list):
        return asset_uris, {"item_photos": item_flags}

    for idx, item in enumerate(raw_items):
        if not isinstance(item, dict):
            continue
        slot = f"item_{idx}"
        raw_photo = item.get("photo")
        if not raw_photo or not str(raw_photo).strip():
            item_flags[slot] = False
            continue
        candidate = Path(str(raw_photo).strip())
        if not candidate.is_absolute():
            candidate = brief_dir / candidate
        try:
            resolved = sk_assets.validate_workspace_path(candidate, roots)
            asset_uris[slot] = sk_assets.encode_image_data_uri(resolved, roots, max_width=1400, max_height=1400)
            item_flags[slot] = True
        except sk_assets.AssetBindingError as err:
            raise UserError(f"Invalid local product photo for `{slot}`: {err}") from err

    return asset_uris, {"item_photos": item_flags}


def _strip_photo_paths(brief: dict) -> dict:
    """Keep local file paths out of pure-core payload; only pass anonymous boolean slot flags."""
    cleaned = dict(brief)
    items = brief.get("items")
    if isinstance(items, list):
        safe_items = []
        for it in items:
            if isinstance(it, dict):
                copy_it = {k: v for k, v in it.items() if k != "photo"}
                safe_items.append(copy_it)
            else:
                safe_items.append(it)
        cleaned["items"] = safe_items
    return cleaned


def run_task(args, tools: dict, stage: Path) -> tuple[int, list[str]]:
    ws_root = Path.cwd().resolve()
    brief_path = Path(args.brief).expanduser().resolve()
    brief_dir = brief_path.parent
    brief = _load_json(brief_path, "brief")

    brand_profile = None
    if args.brand_profile:
        bp_path = Path(args.brand_profile).expanduser().resolve()
        brand_profile = _load_json(bp_path, "brand-profile")

    asset_uris, asset_flags = _resolve_local_photos(brief, brief_dir, ws_root)

    payload = {
        "mood": args.mood,
        "lang": args.lang,
        "ad_mode": args.ad_mode,
        "max_slides": args.max_slides,
        "ai_generated_content": bool(args.ai_generated),
        "brief": _strip_photo_paths(brief),
        "assets": asset_flags,
        "brand_profile": brand_profile,
    }
    assembled = core.assemble_kawaii_rednote_picks(payload)

    if args.dump_core_io:
        dump_dir = Path(args.dump_core_io).expanduser().resolve()
        dump_dir.mkdir(parents=True, exist_ok=True)
        (dump_dir / "core-input.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (dump_dir / "core-output.json").write_text(json.dumps(assembled, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if not assembled.get("ok"):
        lines = ["Kawaii RedNote Picks verification hard-blocked:"]
        for err in assembled.get("errors") or []:
            lines.append(f"- [{err.get('code')}] ({err.get('field')}): {err.get('message')}")
        raise UserError("\n".join(lines))

    audit_report = {
        "skill": SKILL_NAME,
        "version": SKILL_VERSION,
        "meta": assembled["meta"],
        "brand": assembled["brand"],
        "pricing": assembled["pricing"],
        "titles": assembled["titles"],
        "compliance": assembled["compliance"],
        "calibrations": assembled["calibrations"],
        "warnings": assembled["warnings"],
        "manual_publish_only": True,
        "files": [],
    }

    if args.preflight:
        (stage / "post-copy.md").write_text(assembled["post_copy_md"], encoding="utf-8")
        (stage / "audit-report.json").write_text(
            json.dumps(audit_report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        return 0, [
            "Preflight PASS (no PNG slides rendered).",
            f"Mood: {assembled['meta']['mood']}, Lang: {args.lang}, Slides: {assembled['meta']['slide_count']}, Warnings: {len(assembled['warnings'])}.",
        ]

    plan: sk_fonts.FontPlan = tools["fonts"]
    common_css = plan.css() + "\n" + assembled["common_css"]
    svg_defs = assembled.get("svg_defs") or ""
    sample_map = {
        "zh": "打工人桌面幸福感好物百元内自用Aa0123456789",
        "ja": "かわいい愛用品まとめ本音レビューAa0123456789",
        "ko": "귀여운내돈내산데스크꿀템솔직후기Aa0123456789",
        "en": "KawaiiDeskPicks0123456789",
    }
    fspecs = sk_browser.font_specs(plan, sample=sample_map.get(args.lang, "Aa0123"))
    written_files: list[str] = []

    with tempfile.TemporaryDirectory(prefix="soc011-html-", dir=str(stage.parent)) as html_tmp:
        tmp_dir = Path(html_tmp)
        browser = sk_browser.Browser(tools["browsers"], work_dir=tmp_dir, timeout=90, parallel=4)
        jobs: list[tuple[Path, Path, int, int, str]] = []

        for pg in assembled["pages"]:
            pg_id = pg["id"]
            try:
                bound_body = sk_assets.bind_asset_slots(pg["body_html"], asset_uris, strict=True)
            except sk_assets.AssetBindingError as err:
                raise UserError(f"Asset slot binding failed on {pg_id}: {err}") from err

            html_str = sk_browser.page_html(
                svg_defs + bound_body,
                css=common_css,
                lang=args.lang,
                fonts=fspecs,
                title=f"SOC-011 - {pg_id}",
            )
            pg_file = tmp_dir / f"{pg_id}.html"
            pg_file.write_text(html_str, encoding="utf-8")
            out_path = stage / pg["filename"]
            jobs.append((pg_file, out_path, int(pg["width"]), int(pg["height"]), pg["filename"]))

        browser.map(lambda job: browser.screenshot(job[0], job[1], job[2], job[3]), jobs)
        written_files.extend(job[4] for job in jobs)

    written_files.extend(["post-copy.md", "audit-report.json"])
    audit_report["files"] = written_files
    (stage / "post-copy.md").write_text(assembled["post_copy_md"], encoding="utf-8")
    (stage / "audit-report.json").write_text(
        json.dumps(audit_report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return 0, [
        f"Rendered {len(written_files)} files ({assembled['meta']['mood']}, {args.lang}, {assembled['meta']['slide_count']} slides 1080x1440).",
        f"Ad-law mode: {args.ad_mode}, AI disclosure: {assembled['meta']['ai_generated_content']}, Warnings: {len(assembled['warnings'])}. Review and post manually in RedNote.",
    ]


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    # 1. Offline environment check (0 reads, 0 network calls)
    if args.check_env:
        code, _ = check_environment(args)
        return code

    # 2. Check tools before licence authorization
    code, tools = check_environment(args)
    if code != 0:
        return code

    # 3. Start task only
    # 4. Formal run: verify arguments & --out before reading brief
    if not args.brief:
        return fail("Missing --brief <brief.json>. Pass --help for usage.")
    if not args.out:
        return fail("Missing --out <new-or-empty-folder>.")
    problem = output_problem(args.out)
    if problem:
        return fail(problem)

    task = "local"
    try:
        with Staging(args.out) as stage:
            rc, summary = run_task(args, tools, stage.path)
            if rc != 0:
                raise UserError("\n".join(summary))
    except UserError as err:
        return fail(str(err), task=task)
    except sk_browser.BrowserError as err:
        return fail(f"Headless browser error: {err}", task=task)

    for line in summary:
        console(line)
    console(f"Output folder: {Path(args.out).resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
