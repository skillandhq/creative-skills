"""Christmas Social Set formal entry point (SOC-297).

Order:
  1. --check-env              offline tool and font check (exit 2 on gaps)
  3. --brief ... --out ... 
                              tool check -> output folder check -> read brief
                              -> pure-core assembly -> logo slot binding -> DOM audit -> PNG render
                              -> captions.md + audit-report.md + audit-report.json -> atomic commit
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
import sk_assets  # noqa: E402
import sk_browser  # noqa: E402
import sk_env  # noqa: E402
import sk_fonts  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

SKILL_NAME = "social-content-christmas-social-set"
SKILL_VERSION = "0.9.0"
REQUIREMENTS = ("pillow",)
LANGS = ("en", "zh", "ja", "ko")
MOODS = ("holly-red", "pine-green", "snow-paper")
MARKETS = ("global", "cn", "jp", "kr", "all")
KINDS = ("both", "campaign", "greeting")

# Runs inside the local headless browser only; it reports layout facts and changes nothing.
AUDIT_JS = r"""
(() => {
  const textRects = el => {
    const out = [], walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walk.nextNode())) {
      if (!node.textContent.trim()) continue;
      const r = document.createRange();
      r.selectNodeContents(node);
      for (const b of r.getClientRects()) if (b.width > 0.5 && b.height > 0.5) out.push(b);
    }
    return out;
  };
  const hit = (a, b) =>
    Math.min(a.right, b.right) - Math.max(a.left, b.left) > 2 &&
    Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 2;
  const audit = async () => {
    const cards = [];
    for (const card of document.querySelectorAll("[data-card]")) {
      const W = +card.dataset.w, H = +card.dataset.h, issues = [];
      const area = card.getBoundingClientRect();
      const texts = [...card.querySelectorAll("[data-t]")].map(el => ({
        el, id: el.dataset.t, rects: textRects(el), size: parseFloat(getComputedStyle(el).fontSize)
      }));
      const scale = area.width / (card.querySelector(".stage").offsetWidth || area.width);
      let minFont = 999;
      for (const t of texts) {
        if (!t.rects.length) continue;
        minFont = Math.min(minFont, t.size * scale);
        for (const r of t.rects) {
          if (r.left < area.left - 1 || r.top < area.top - 1 || r.right > area.left + W + 1 || r.bottom > area.top + H + 1) {
            issues.push({kind: "outside-canvas", id: t.id});
            break;
          }
        }
        const zone = t.el.closest("[data-zone]");
        if (zone) {
          const z = zone.getBoundingClientRect();
          const slack = 4 + t.size * scale * 0.16;
          const over = t.rects.map(r => Math.max(z.left - 4 - r.left, r.right - z.right - 4, z.top - slack - r.top, r.bottom - z.bottom - slack));
          const worst = Math.max(...over);
          if (worst > 0) issues.push({kind: "outside-zone", id: t.id, zone: zone.dataset.zone, by: Math.round(worst)});
        }
      }
      for (let i = 0; i < texts.length; i++) {
        for (let j = i + 1; j < texts.length; j++) {
          const a = texts[i], b = texts[j];
          if (a.el.contains(b.el) || b.el.contains(a.el)) continue;
          if (a.rects.some(r => b.rects.some(q => hit(r, q)))) issues.push({kind: "text-overlap", id: a.id, other: b.id});
        }
      }
      for (const img of card.querySelectorAll("img")) {
        if (!img.complete || !img.naturalWidth) issues.push({kind: "image-not-loaded", id: img.dataset.assetId || ""});
      }
      cards.push({card: card.dataset.card, issues, minFont: Math.round(minFont * 10) / 10,
                  wordBreak: getComputedStyle(document.body).wordBreak,
                  flakes: card.querySelectorAll("svg use").length});
    }
    return cards;
  };
  audit.skName = "cards";
  window.skSteps.push(audit);
})();
"""

FONT_SAMPLES = {
    "en": "Christmas pre-orders Holiday 0123456789",
    "zh": "圣诞节日预订营业时间祝福快乐0123456789",
    "ja": "クリスマスご予約締切営業時間0123456789",
    "ko": "크리스마스예약마감영업안내0123456789",
}


class UserError(Exception):
    """A problem the user can fix in the brief or the command."""


class CheckFailed(Exception):
    """A rendered image did not pass the layout or size checks."""


def font_needs_for(lang: str) -> list:
    needs = [
        sk_fonts.FontNeed("cs-disp", "Archivo", (900,), "heavy display headlines, prices and dates",
                          "fonts.google.com/specimen/Archivo"),
        sk_fonts.FontNeed("cs-body", "Instrument Sans", (500, 700), "body copy, labels and captions on the images",
                          "fonts.google.com/specimen/Instrument+Sans"),
    ]
    if lang == "zh":
        needs.append(sk_fonts.FontNeed("cs-cjk", "Noto Sans SC", (700, 900), "Simplified Chinese headlines and body copy",
                                       "fonts.google.com/noto/specimen/Noto+Sans+SC"))
    elif lang == "ja":
        needs.append(sk_fonts.FontNeed("cs-cjk", "Noto Sans JP", (500, 700, 900), "Japanese headlines and body copy",
                                       "fonts.google.com/noto/specimen/Noto+Sans+JP"))
    elif lang == "ko":
        needs.append(sk_fonts.FontNeed("cs-cjk", "Noto Sans KR", (500, 700, 900), "Korean headlines and body copy",
                                       "fonts.google.com/noto/specimen/Noto+Sans+KR"))
    return needs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Christmas Social Set (SOC-297): one brief in, a full set of campaign and greeting images for the "
            "chosen market (Xiaohongshu 3:4, Instagram 4:5 and 1:1, X 16:9, LINE 1040, KakaoTalk 800 and 800x400), "
            "plus captions.md for manual posting and an audit report."
        )
    )
    parser.add_argument("--check-env", action="store_true", help="check local tools and fonts only (offline local check)")
    parser.add_argument("--browser", help="path to Chrome, Edge or Chromium if it is not found automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with the free fonts (repeatable)")
    parser.add_argument("--brief", help="brief JSON file (local brief JSON file)")
    parser.add_argument("--out", help="new or empty output folder")
    parser.add_argument("--market", default="global", choices=MARKETS, help="size bundle: global, cn, jp, kr or all (default: global)")
    parser.add_argument("--formats", help="comma-separated format ids to use instead of a market bundle")
    parser.add_argument("--kind", default="both", choices=KINDS, help="campaign, greeting or both (default: both)")
    parser.add_argument("--mood", default="holly-red", choices=MOODS, help="paper palette (default: holly-red)")
    parser.add_argument("--lang", default="en", choices=LANGS, help="language of labels, dates and guard messages (default: en)")
    parser.add_argument("--greeting-style", choices=("christmas", "neutral"),
                        help="christmas, or neutral for a non-religious seasonal greeting (default: from the brief, else christmas)")
    parser.add_argument("--claims", default="strict", choices=("strict", "warn"), help="absolute advertising claims: block (strict) or notice (warn)")
    parser.add_argument("--seed", help="optional text that changes the generated snowflakes")
    parser.add_argument("--logo", help="optional logo image inside the workspace (PNG, JPG, WebP or SVG)")
    parser.add_argument("--preflight", action="store_true", help="run every guard and write captions and audit only, without images")
    parser.add_argument("--dump-core-io", help="optional folder for the assembly input and output JSON")
    return parser


def check_environment(args):
    """Offline tool and font check. Reads no brief or image and sends nothing."""
    tools: dict = {}
    gaps: list = []
    browser, browsers, detail = sk_env.find_working_browser(args.browser)
    tools["browsers"] = browsers
    gaps += sk_env.browser_gap(browser, "renders the social images to PNG on this computer", detail=detail)
    plan = sk_fonts.resolve(font_needs_for(args.lang), args.fonts_dir)
    tools["fonts"] = plan
    gaps += plan.missing
    code = framework_check(list(REQUIREMENTS), extra_missing=gaps)
    return code, tools


def _load_brief(path: Path) -> dict:
    if not path.is_file():
        raise UserError("Brief file not found: %s" % path.name)
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise UserError("Could not read the brief JSON (%s): %s" % (path.name, error)) from error
    if not isinstance(data, dict):
        raise UserError("The brief JSON must be an object.")
    return data


def _logo_uri(args, brief: dict, brief_dir: Path, ws_root: Path) -> dict:
    """Resolve the optional logo strictly inside the workspace or the brief folder."""
    assets = brief.get("assets") if isinstance(brief.get("assets"), dict) else {}
    raw = args.logo or assets.get("logo")
    if not raw or not str(raw).strip():
        return {}
    candidate = Path(str(raw).strip())
    if not candidate.is_absolute():
        candidate = (ws_root / candidate) if args.logo else (brief_dir / candidate)
    roots = [ws_root.resolve(), brief_dir.resolve()]
    try:
        resolved = sk_assets.validate_workspace_path(candidate, roots)
        return {"logo": sk_assets.encode_image_data_uri(resolved, roots, max_width=640, max_height=320)}
    except sk_assets.AssetBindingError as error:
        raise UserError("Logo could not be used: %s" % error) from error


def _write_text(path: Path, text: str) -> None:
    path.write_bytes(text.replace("\r\n", "\n").encode("utf-8"))


def run_task(args, tools: dict, stage: Path):
    ws_root = Path.cwd().resolve()
    brief_path = Path(args.brief).expanduser().resolve()
    brief = _load_brief(brief_path)
    asset_uris = _logo_uri(args, brief, brief_path.parent, ws_root)

    clean_brief = {k: v for k, v in brief.items() if k != "assets"}
    payload = {
        "lang": args.lang, "mood": args.mood, "market": args.market, "kind": args.kind,
        "claims": args.claims, "brief": clean_brief, "assets": {"slots": {"logo": bool(asset_uris)}},
    }
    if args.greeting_style:
        payload["greeting_style"] = args.greeting_style
    if args.formats:
        payload["formats"] = [part.strip() for part in args.formats.split(",") if part.strip()]
    if args.seed:
        payload["seed"] = args.seed

    assembled = core.assemble_christmas_social_set(payload)

    if args.dump_core_io:
        dump_dir = Path(args.dump_core_io).expanduser().resolve()
        dump_dir.mkdir(parents=True, exist_ok=True)
        _write_text(dump_dir / "core-input.json", json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
        _write_text(dump_dir / "core-output.json", json.dumps(assembled, indent=2, ensure_ascii=False) + "\n")

    if not assembled.get("ok"):
        lines = ["Christmas Social Set stopped before rendering; nothing was written:"]
        for error in assembled.get("errors") or []:
            lines.append("- [%s] %s: %s" % (error.get("code"), error.get("field"), error.get("message")))
        raise UserError("\n".join(lines))

    cards = assembled["cards"]
    report = {
        "skill": SKILL_NAME, "version": SKILL_VERSION, "meta": assembled["meta"],
        "audit": assembled["audit"], "warnings": assembled["warnings"], "files": [],
    }
    text_files = ["captions.md", "audit-report.md", "audit-report.json"]

    if args.preflight:
        _write_text(stage / "captions.md", assembled["captions_md"])
        _write_text(stage / "audit-report.md", assembled["audit_md"])
        report["files"] = text_files
        report["preflight_only"] = True
        _write_text(stage / "audit-report.json", json.dumps(report, indent=2, ensure_ascii=False) + "\n")
        return ["Preflight passed: guards ran, captions.md and the audit were written, no images rendered."]

    plan = tools["fonts"]
    css = plan.css() + "\n" + assembled["common_css"]
    specs = sk_browser.font_specs(plan, sample=FONT_SAMPLES.get(args.lang, "Aa0123456789"))
    rendered: dict = {}
    dom: list = []
    issues: list = []

    with tempfile.TemporaryDirectory(prefix="soc297-html-", dir=str(stage.parent)) as html_tmp:
        tmp_dir = Path(html_tmp)
        browser = sk_browser.Browser(tools["browsers"], work_dir=tmp_dir, timeout=90, parallel=3)
        jobs = []
        for card in cards:
            try:
                bound = sk_assets.bind_asset_slots(card["body_html"], asset_uris, strict=True)
            except sk_assets.AssetBindingError as error:
                raise UserError("Logo slot binding failed on %s: %s" % (card["id"], error)) from error
            page = tmp_dir / (card["id"] + ".html")
            page.write_text(sk_browser.page_html(
                assembled["svg_defs"] + bound, css=css, lang=args.lang, fonts=specs,
                scripts=AUDIT_JS, title="SOC-297 " + card["id"]), encoding="utf-8")
            jobs.append((card, page, stage / card["filename"]))

        reports = browser.map(lambda job: (job[0], browser.report(job[1], job[0]["width"], job[0]["height"])), jobs)
        for card, rep in reports:
            if not rep.get("ready"):
                issues.append({"card": card["id"], "kind": "not-ready", "detail": rep.get("error", "fonts or layout not ready")})
            for entry in (rep.get("steps") or {}).get("cards") or []:
                dom.append({"card": entry.get("card"), "min_font_px": entry.get("minFont"),
                            "word_break": entry.get("wordBreak"), "issues": len(entry.get("issues") or [])})
                for issue in entry.get("issues") or []:
                    issues.append(dict(issue, card=card["id"]))
                if (entry.get("minFont") or 99) < 16.5:
                    issues.append({"card": card["id"], "kind": "text-too-small", "px": entry.get("minFont")})
        if issues:
            fields = sorted({str(i.get("id") or i.get("kind")) for i in issues})
            raise CheckFailed(
                "Layout check failed, nothing was written. Shorten these texts in the brief and rerun: %s. Details: %s"
                % (", ".join(fields), json.dumps(issues[:8], ensure_ascii=False)))

        browser.map(lambda job: browser.screenshot(job[1], job[2], job[0]["width"], job[0]["height"], scale=1.0), jobs)

        from PIL import Image  # noqa: PLC0415

        for card, _, out_png in jobs:
            with Image.open(out_png) as image:
                if image.size != (card["width"], card["height"]):
                    raise CheckFailed("Size mismatch on %s: %s" % (card["filename"], image.size))
            rendered[card["filename"]] = {"width": card["width"], "height": card["height"],
                                          "bytes": out_png.stat().st_size, "platform": card["platform"], "kind": card["kind"]}

    report["dom_audit"] = {"cards_checked": len(cards), "issues": [], "cards": dom}
    report["rendered_files"] = rendered
    report["files"] = [card["filename"] for card in cards] + text_files
    _write_text(stage / "captions.md", assembled["captions_md"])
    _write_text(stage / "audit-report.md", assembled["audit_md"])
    _write_text(stage / "audit-report.json", json.dumps(report, indent=2, ensure_ascii=False) + "\n")

    meta = assembled["meta"]
    lines = [
        "Rendered %d PNG images (%s, market %s, mood %s, lang %s) plus captions.md and the audit report."
        % (len(cards), meta["kind"], meta["market"], meta["mood"], meta["lang"]),
        "Notices: %d. Post by hand, and re-check dates, times and prices on the day you post." % len(assembled["warnings"]),
    ]
    for warning in assembled["warnings"]:
        lines.append("- [%s] %s" % (warning["code"], warning["message"]))
    return lines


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
    except UserError as error:
        return fail(str(error), task=task)
    except CheckFailed as error:
        return fail(str(error), code=1, task=task)
    except sk_browser.BrowserError as error:
        return fail("The local browser could not render the images: %s" % error, task=task)

    for line in summary:
        console(line)
    console("Output folder: %s" % Path(args.out).resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
