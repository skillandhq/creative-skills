"""Talk & Workshop Poster formal entry point (IMG-168).

Order:
  1. --check-env              offline tool and font check (exit 2 on gaps)
  3. --brief ... --out ... 
                              tool check -> output folder check -> read brief and images
                              -> assembly (M4-HTML-SVG) -> safe data-asset-id binding -> in-page fit and
                              layout audit -> PNG set + print PDF -> PDF structure check -> audit report
                              -> atomic commit
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import tempfile
from typing import Any

sys.dont_write_bytecode = True
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from _skill_environment import check_environment as framework_check  # noqa: E402
import core  # noqa: E402
import page_checks  # noqa: E402
import sk_assets  # noqa: E402
import sk_browser  # noqa: E402
import sk_env  # noqa: E402
import sk_fonts  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

SKILL_NAME = "commercial-imagery-talk-workshop-poster"
SKILL_VERSION = "0.9.0"
REQUIREMENTS = ("pillow",)
STYLES = ("marquee", "lecture-hall", "night-signal")
LANGS = ("en", "zh", "ja", "ko")
FORMATS = ("all", "posters", "social")
PAPERS = ("a3", "a4")
MAX_PORTRAITS = 4
SAMPLE = {
    "en": "Talk Workshop Register 0123456789",
    "zh": "讲座工作坊报名截止时间地点0123456789",
    "ja": "講座ワークショップ申込締切日時会場0123456789",
    "ko": "강연워크숍신청마감일시장소0123456789",
}


class UserError(Exception):
    """Brief, path, rights or wording problem the user can fix."""


class CheckFailed(Exception):
    """A rendered page, image size or print file did not pass its check."""


def font_needs_for(style: str, lang: str) -> list:
    need = sk_fonts.FontNeed
    needs = [
        need("tw-body", "Hanken Grotesk", (400, 500, 600, 700, 800), "body copy, names and info band",
             "fonts.google.com/specimen/Hanken+Grotesk"),
        need("tw-mono", "IBM Plex Mono", (500, 600), "dates, times and small labels",
             "fonts.google.com/specimen/IBM+Plex+Mono"),
    ]
    if style == "lecture-hall":
        needs.append(need("tw-disp", "Newsreader", (400, 500, 600), "Lecture Hall serif titles and date numerals",
                          "fonts.google.com/specimen/Newsreader"))
    elif style == "night-signal":
        needs.append(need("tw-disp", "Archivo", (800,), "Night Signal titles and date numerals",
                          "fonts.google.com/specimen/Archivo"))
    cjk = {
        "zh": ("Noto Sans SC", "fonts.google.com/noto/specimen/Noto+Sans+SC", ("Microsoft YaHei", "PingFang SC", "Source Han Sans SC", "Noto Sans CJK SC"),
               "Noto Serif SC", "fonts.google.com/noto/specimen/Noto+Serif+SC"),
        "ja": ("Noto Sans JP", "fonts.google.com/noto/specimen/Noto+Sans+JP", ("Yu Gothic", "Hiragino Sans", "Noto Sans CJK JP"),
               "Noto Serif JP", "fonts.google.com/noto/specimen/Noto+Serif+JP"),
        "ko": ("Noto Sans KR", "fonts.google.com/noto/specimen/Noto+Sans+KR", ("Malgun Gothic", "Apple SD Gothic Neo", "Noto Sans CJK KR"),
               "Noto Serif KR", "fonts.google.com/noto/specimen/Noto+Serif+KR"),
    }.get(lang)
    if cjk:
        sans, sans_url, alternates, serif, serif_url = cjk
        needs.append(need("tw-cjk", sans, (400, 700, 900), "%s text" % lang, sans_url, alternates=alternates))
        if style == "lecture-hall":
            needs.append(need("tw-cjkd", serif, (600,), "%s serif titles" % lang, serif_url))
    return needs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=(
        "Talk & Workshop Poster: A3/A4 print poster (PNG + PDF), 3:4 poster, speaker cards, agenda card, "
        "registration deadline reminder, 9:16 story, 1:1 square and 16:9 banner from one event brief."))
    parser.add_argument("--check-env", action="store_true", help="check local tools and fonts only (offline local check)")
    parser.add_argument("--browser", help="path to Chrome or Edge if not detected automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with SIL OFL font files (repeatable)")
    parser.add_argument("--brief", help="event brief JSON (read only after licence authorization)")
    parser.add_argument("--out", help="new or empty output directory")
    parser.add_argument("--style", default="marquee", choices=STYLES, help="base style (default: marquee)")
    parser.add_argument("--lang", default="en", choices=LANGS, help="language of labels and dates (default: en)")
    parser.add_argument("--formats", default="all", choices=FORMATS, help="all, posters (print + 3:4) or social")
    parser.add_argument("--paper", default="a3", choices=PAPERS, help="print poster paper size (default: a3)")
    parser.add_argument("--brand-profile", help="brand profile JSON: name, primary and optional secondary hex colour")
    parser.add_argument("--logo", help="organiser logo image inside the workspace (needs organizer.logo_authorized)")
    parser.add_argument("--portrait", action="append", default=[], metavar="N=PATH",
                        help="portrait for speaker N (1-based) inside the workspace; needs portrait_authorized and portrait_owner")
    parser.add_argument("--preflight", action="store_true", help="run all brief checks and write the audit report without rendering")
    parser.add_argument("--dump-core-io", help="optional folder for the assembly input and output JSON")
    return parser


def check_environment(args) -> tuple:
    """Offline tool and font check: no material is read and no request is sent."""
    tools: dict = {}
    gaps: list = []
    browser, browsers, detail = sk_env.find_working_browser(args.browser)
    tools["browsers"] = browsers
    gaps += sk_env.browser_gap(browser, "renders the poster set and prints the PDF locally", detail=detail)
    plan = sk_fonts.resolve(font_needs_for(args.style, args.lang), args.fonts_dir)
    tools["fonts"] = plan
    gaps += plan.missing
    code = framework_check(list(REQUIREMENTS), extra_missing=gaps)
    return code, tools


def _load_json(path: Path, label: str) -> dict:
    if not path.is_file():
        raise UserError("%s file not found: %s" % (label, path.name))
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as err:
        raise UserError("Could not read %s JSON (%s): %s" % (label, path.name, err)) from err
    if not isinstance(data, dict):
        raise UserError("%s JSON must be an object." % label)
    return data


def _resolve_assets(args, brief_dir: Path, ws_root: Path) -> tuple:
    """Encode the optional logo and portraits; every path must stay inside the workspace."""
    roots = [ws_root.resolve(), brief_dir.resolve()]
    uris: dict = {}
    slots = {"logo": False, "portraits": [False] * MAX_PORTRAITS}
    wanted = []
    if args.logo:
        wanted.append(("logo", "logo", args.logo, 600))
    for item in args.portrait:
        number, _, raw = str(item).partition("=")
        if not number.strip().isdigit() or not raw.strip() or not 1 <= int(number) <= MAX_PORTRAITS:
            raise UserError("Write --portrait as N=PATH with N from 1 to %d (got `%s`)." % (MAX_PORTRAITS, item))
        wanted.append(("portrait", "portrait-%d" % int(number), raw.strip(), 1000))
    for kind, slot_id, raw, edge in wanted:
        candidate = Path(raw)
        if not candidate.is_absolute():
            candidate = ws_root / candidate
        try:
            uris[slot_id] = sk_assets.encode_image_data_uri(candidate, roots, max_width=edge, max_height=edge)
        except sk_assets.AssetBindingError as err:
            raise UserError("Cannot use the %s image: %s" % (kind, err)) from err
        if kind == "logo":
            slots["logo"] = True
        else:
            slots["portraits"][int(slot_id.rsplit("-", 1)[1]) - 1] = True
    return uris, slots


def _write_reports(stage: Path, report: dict, markdown: str) -> None:
    (stage / "audit-report.md").write_text(markdown, encoding="utf-8", newline="\n")
    (stage / "audit-report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                                             encoding="utf-8", newline="\n")


def run_task(args, tools: dict, stage: Path) -> list:
    ws_root = Path.cwd().resolve()
    brief_path = Path(args.brief).expanduser().resolve()
    brief = _load_json(brief_path, "brief")
    profile = _load_json(Path(args.brand_profile).expanduser().resolve(), "brand profile") if args.brand_profile else None
    uris, slots = _resolve_assets(args, brief_path.parent, ws_root)

    payload = {"style": args.style, "lang": args.lang, "formats": args.formats, "paper": args.paper,
               "brief": brief, "assets": {"slots": slots}, "brand_profile": profile}
    assembled = core.assemble_talk_workshop_poster(payload)
    if args.dump_core_io:
        dump = Path(args.dump_core_io).expanduser().resolve()
        dump.mkdir(parents=True, exist_ok=True)
        for name, value in (("core-input.json", payload), ("core-output.json", assembled)):
            (dump / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    if not assembled.get("ok"):
        lines = ["The brief did not pass its checks; nothing was rendered:"]
        lines += ["- [%s] %s: %s" % (e.get("code"), e.get("field"), e.get("message")) for e in assembled.get("errors") or []]
        raise UserError("\n".join(lines))

    report: dict = {"skill": SKILL_NAME, "version": SKILL_VERSION, "meta": assembled["meta"],
                    "brand": assembled["brand"], "audit": assembled["audit"], "warnings": assembled["warnings"],
                    "files": ["audit-report.md", "audit-report.json"]}
    if args.preflight:
        report["rendered"] = False
        _write_reports(stage, report, assembled["audit_md"])
        return ["Preflight passed: all brief checks are clean. Wrote audit-report.md and audit-report.json (no images rendered)."]

    plan = tools["fonts"]
    css = plan.css() + "\n" + assembled["common_css"]
    specs = sk_browser.font_specs(plan, sample=SAMPLE[args.lang])
    scripts = page_checks.FIT_JS + page_checks.AUDIT_JS
    defs = assembled["svg_defs"]
    printing = assembled.get("print")
    rendered: dict = {}
    fit_log: list = []
    issues: list = []
    word_break = ""

    with tempfile.TemporaryDirectory(prefix="tw-pages-", dir=str(stage.parent)) as folder:
        pages_dir = Path(folder)
        browser = sk_browser.Browser(tools["browsers"], work_dir=str(pages_dir), timeout=120, parallel=3)
        jobs = []
        print_job = None
        for card in assembled["cards"]:
            try:
                bound = sk_assets.bind_asset_slots(card["body_html"], uris, strict=True)
            except sk_assets.AssetBindingError as err:
                raise UserError("Image slot binding failed on %s: %s" % (card["id"], err)) from err
            page = pages_dir / (card["id"] + ".html")
            page.write_text(sk_browser.page_html(defs + bound, css=css, lang=args.lang, fonts=specs, scripts=scripts,
                                                 title=card["id"]), encoding="utf-8")
            jobs.append((card, page))
            if printing and printing["card_id"] == card["id"]:
                sheet = pages_dir / "print-sheet.html"
                sheet.write_text(sk_browser.page_html(defs + '<div class="sheet">' + bound + "</div>",
                                                      css=css + "\n" + printing["css"], lang=args.lang, fonts=specs,
                                                      scripts=page_checks.FIT_JS, title=printing["filename"]), encoding="utf-8")
                print_job = sheet

        for card, rep in browser.map(lambda job: (job[0], browser.report(job[1], job[0]["width"], job[0]["height"])), jobs):
            if not rep.get("ready"):
                issues.append({"card": card["id"], "kind": "not-ready", "detail": rep.get("error", "fonts or layout unfinished")})
                continue
            steps = rep.get("steps") or {}
            fit_log += steps.get("fit") or []
            for row in steps.get("cards") or []:
                word_break = row.get("wordBreak") or word_break
                issues += [dict(issue, card=card["id"]) for issue in row.get("issues") or []]
                rendered[card["filename"]] = {"smallest_text_px": row.get("smallestPx")}
        if issues:
            raise CheckFailed("Layout check failed (shorten the named text, then rerun): %s"
                              % json.dumps(issues[:8], ensure_ascii=False))

        browser.map(lambda job: browser.screenshot(job[1], stage / job[0]["filename"], job[0]["width"],
                                                   job[0]["height"], scale=float(job[0]["scale"])), jobs)
        for card, _ in jobs:
            want = (card["width"] * card["scale"], card["height"] * card["scale"])
            got = sk_browser.png_size(stage / card["filename"])
            if got != want:
                raise CheckFailed("Size mismatch on %s: %s instead of %s." % (card["filename"], got, want))
            rendered[card["filename"]].update({"width": want[0], "height": want[1],
                                               "bytes": (stage / card["filename"]).stat().st_size})
            report["files"].append(card["filename"])
        if print_job is not None:
            target = stage / printing["filename"]
            browser.pdf(print_job, target, budget=sk_browser.BUDGETS[1])
            facts = page_checks.pdf_facts(target)
            problem = page_checks.pdf_problem(facts, printing["page_mm"])
            if problem:
                raise CheckFailed("Print file check failed: %s." % problem)
            report["print"] = dict(facts, file=printing["filename"], expected_mm=printing["page_mm"])
            report["files"].append(printing["filename"])

    report["rendered"] = True
    report["rendered_files"] = rendered
    report["dom_audit"] = {"cards_checked": len(jobs), "issues": [], "title_fit": fit_log,
                           "title_word_break": word_break}
    _write_reports(stage, report, assembled["audit_md"])
    meta = assembled["meta"]
    summary = ["Rendered %d PNG files%s, plus audit-report.md and audit-report.json." % (
        len(jobs), " and %s (1 page)" % printing["filename"] if print_job is not None else "")]
    summary.append("Style: %s, language: %s, event date: %s. Read the audit report, then publish by hand." % (
        meta["style"], meta["lang"], meta["event_date"]))
    for warning in assembled["warnings"]:
        summary.append("Note [%s]: %s" % (warning["code"], warning["message"]))
    return summary


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.check_env:
        code, _ = check_environment(args)
        return code

    code, tools = check_environment(args)
    if code != 0:
        return code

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
            summary = run_task(args, tools, stage.path)
    except UserError as err:
        return fail(str(err), task=task)
    except CheckFailed as err:
        return fail(str(err), code=1, task=task)
    except sk_browser.BrowserError as err:
        return fail("Headless browser error: %s Rerun." % err, task=task)

    for line in summary:
        console(line)
    console("Output folder: %s" % Path(args.out).resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
