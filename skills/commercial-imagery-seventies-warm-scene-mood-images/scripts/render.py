"""Seventies Warm Scene Mood Images: formal entry point (IMG-069).

Order:
  1. --check-env              offline tool and font check (exit 2 on gaps)
  3. --brief ... --out ... 
                              tool check -> output folder check -> read brief and photos
                              -> pure-core assembly -> data-asset-id slot binding -> DOM audit
                              -> PNG render -> size and colour fidelity checks -> reports -> atomic commit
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
import sv_checks  # noqa: E402

SKILL_NAME = "commercial-imagery-seventies-warm-scene-mood-images"
SKILL_VERSION = "0.9.0"
REQUIREMENTS = ("pillow",)
LANGS = ("en", "zh", "ja", "ko")
PHOTO_CAP = 2400
COLOUR_MEAN_LIMIT = 5.0
PATH_KEYS = ("image", "image_path", "path", "file")


class UserError(Exception):
    """Brief, path boundary or guard problem the user can fix."""


class CheckFailed(Exception):
    """A rendered image failed layout, size or product fidelity checks."""


def font_needs_for(lang: str) -> list:
    needs = [
        sk_fonts.FontNeed("sv-disp", "Lilita One", (400,), "rounded bold headlines",
                          "fonts.google.com/specimen/Lilita+One"),
        sk_fonts.FontNeed("sv-body", "DM Sans", (500, 600, 700), "brand line, taglines and labels",
                          "fonts.google.com/specimen/DM+Sans"),
    ]
    if lang == "zh":
        needs.append(sk_fonts.FontNeed("sv-cjkd", "Noto Sans SC", (900,), "Chinese heavy headlines",
                                       "fonts.google.com/noto/specimen/Noto+Sans+SC"))
        needs.append(sk_fonts.FontNeed("sv-cjk", "Noto Sans SC", (700,), "Chinese taglines and labels",
                                       "fonts.google.com/noto/specimen/Noto+Sans+SC"))
    elif lang == "ja":
        needs.append(sk_fonts.FontNeed("sv-cjkd", "Mochiy Pop One", (400,), "Japanese rounded headlines",
                                       "fonts.google.com/specimen/Mochiy+Pop+One"))
        needs.append(sk_fonts.FontNeed("sv-cjk", "Noto Sans JP", (500, 700), "Japanese taglines and labels",
                                       "fonts.google.com/noto/specimen/Noto+Sans+JP"))
    elif lang == "ko":
        needs.append(sk_fonts.FontNeed("sv-cjkd", "Do Hyeon", (400,), "Korean rounded headlines",
                                       "fonts.google.com/specimen/Do+Hyeon"))
        needs.append(sk_fonts.FontNeed("sv-cjk", "Noto Sans KR", (500, 700), "Korean taglines and labels",
                                       "fonts.google.com/noto/specimen/Noto+Sans+KR"))
    return needs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Seventies Warm scene mood images: place a real product photo into rainbow-arc, sun-halo, "
                    "wave-band and arch-stage scenes at 1:1, 4:5, 3:4 and 16:9, with an audit report.")
    parser.add_argument("--check-env", action="store_true", help="check local tools and fonts only (offline local check)")
    parser.add_argument("--browser", help="path to Chrome or Edge if not detected automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with the free fonts (repeatable)")
    parser.add_argument("--brief", help="brief JSON file (read only after licence authorization)")
    parser.add_argument("--out", help="new or empty output directory")
    parser.add_argument("--lang", default="en", choices=LANGS, help="language of copy, labels and report (default: en)")
    parser.add_argument("--mood", help="mustard-sun, tangerine-glow, cocoa-dusk, auto, or a comma list (default: mustard-sun)")
    parser.add_argument("--scenes", help="comma list of sun-halo, rainbow-arc, wave-band, arch-stage (default: all)")
    parser.add_argument("--ratios", help="comma list of 1x1, 4x5, 3x4, 16x9 (default: all)")
    parser.add_argument("--copy", default="on", choices=("on", "off"), help="print brand, headline and tagline (default: on)")
    parser.add_argument("--usage", choices=("secondary", "main"), help="intended slot for the images (default: secondary)")
    parser.add_argument("--format", default="png", choices=("png", "jpg", "both"), help="image files to keep (default: png)")
    parser.add_argument("--product", help="product photo inside the workspace (overrides product.image in the brief)")
    parser.add_argument("--backdrop", help="optional backdrop photo inside the workspace for the scene window")
    parser.add_argument("--compliance-mode", default="strict", choices=("strict", "warn"),
                        help="absolute-claim wording: strict stops, warn reports (default: strict)")
    parser.add_argument("--preflight", action="store_true", help="run the guards and write the reports without rendering")
    parser.add_argument("--dump-core-io", help="optional folder for the pure-core input and output JSON")
    return parser


def check_environment(args) -> tuple:
    """Offline check: reads no brief or photo and sends nothing."""
    tools: dict = {}
    gaps: list = []
    browser, browsers, detail = sk_env.find_working_browser(args.browser)
    tools["browsers"] = browsers
    gaps += sk_env.browser_gap(browser, "renders the scene images on this device", detail=detail)
    plan = sk_fonts.resolve(font_needs_for(args.lang), args.fonts_dir)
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


def _photo_path(cli_value, section, brief_dir: Path, ws_root: Path):
    raw = cli_value
    base = ws_root
    if not raw and isinstance(section, dict):
        raw = next((section.get(k) for k in PATH_KEYS if section.get(k)), None)
        base = brief_dir
    if not raw or not str(raw).strip():
        return None
    candidate = Path(str(raw).strip())
    return candidate if candidate.is_absolute() else base / candidate


def _resolve_photos(args, brief: dict, brief_dir: Path, ws_root: Path) -> tuple:
    """Check both photos stay inside the workspace; return data URIs, slot facts and the product reference."""
    roots = [ws_root.resolve(), brief_dir.resolve()]
    uris: dict = {}
    facts: dict = {"product": {"present": False}, "backdrop": {"present": False}}
    reference = None
    for slot, cli_value in (("product", args.product), ("backdrop", args.backdrop)):
        candidate = _photo_path(cli_value, brief.get(slot), brief_dir, ws_root)
        if candidate is None:
            continue
        try:
            resolved = sk_assets.validate_workspace_path(candidate, roots)
            if resolved.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp"):
                raise sk_assets.AssetBindingError("use a PNG, JPG or WebP photo: %s" % resolved.name)
            uris[slot] = sk_assets.encode_image_data_uri(resolved, roots, max_width=PHOTO_CAP, max_height=PHOTO_CAP,
                                                         jpeg_quality=95)
            image, cutout = sv_checks.load_reference(resolved, PHOTO_CAP)
        except sk_assets.AssetBindingError as err:
            raise UserError("Photo for `%s` rejected: %s" % (slot, err)) from err
        except OSError as err:
            raise UserError("Photo for `%s` could not be opened: %s" % (slot, err)) from err
        facts[slot] = {"present": True, "w": image.width, "h": image.height, "alpha": cutout}
        if slot == "product":
            reference = image
    return uris, facts, reference


def _strip_paths(brief: dict) -> dict:
    cleaned = dict(brief)
    for slot in ("product", "backdrop"):
        if isinstance(cleaned.get(slot), dict):
            cleaned[slot] = {k: v for k, v in cleaned[slot].items() if k not in PATH_KEYS}
    return cleaned


def _split(value):
    return [part.strip() for part in value.split(",") if part.strip()] if value else None


def run_task(args, tools: dict, stage: Path) -> list:
    ws_root = Path.cwd().resolve()
    brief_path = Path(args.brief).expanduser().resolve()
    brief = _load_json(brief_path, "brief")
    uris, facts, reference = _resolve_photos(args, brief, brief_path.parent, ws_root)

    payload = {"lang": args.lang, "copy": args.copy, "compliance_mode": args.compliance_mode,
               "brief": _strip_paths(brief), "assets": facts}
    for key, value in (("mood", args.mood), ("usage", args.usage)):
        if value:
            payload[key] = value
    for key, value in (("scenes", _split(args.scenes)), ("ratios", _split(args.ratios))):
        if value:
            payload[key] = value
    if payload.get("mood") and "," in payload["mood"]:
        payload["mood"] = _split(payload["mood"])
    assembled = core.assemble_scene_mood_images(payload)

    if args.dump_core_io:
        dump_dir = Path(args.dump_core_io).expanduser().resolve()
        dump_dir.mkdir(parents=True, exist_ok=True)
        for name, value in (("core-input.json", payload), ("core-output.json", assembled)):
            (dump_dir / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if not assembled.get("ok"):
        lines = ["The brief was stopped by the guards; nothing was rendered:"]
        for err in assembled.get("errors") or []:
            lines.append("- [%s] (%s): %s" % (err.get("code"), err.get("field"), err.get("message")))
        raise UserError("\n".join(lines))

    report = {"skill": SKILL_NAME, "version": SKILL_VERSION, "meta": assembled["meta"], "audit": assembled["audit"],
              "warnings": assembled["warnings"], "images": [], "files": []}

    def finish(files: list) -> None:
        (stage / "audit-report.md").write_text(assembled["audit_md"], encoding="utf-8", newline="\n")
        report["files"] = files + ["audit-report.md", "audit-report.json"]
        (stage / "audit-report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                                                 encoding="utf-8", newline="\n")

    if args.preflight:
        finish([])
        return ["Preflight passed: guards are clear. Wrote audit-report.md and audit-report.json; no images rendered."]

    plan = tools["fonts"]
    css = plan.css() + "\n" + assembled["common_css"]
    samples = {"en": "Aa0123456789", "zh": "暖调场景商品0123456789", "ja": "あア暖かい商品0123456789", "ko": "가나다따뜻한제품0123456789"}
    fspecs = sk_browser.font_specs(plan, sample=samples[args.lang])
    files: list = []
    with tempfile.TemporaryDirectory(prefix="sv-html-", dir=str(stage.parent)) as html_tmp:
        tmp_dir = Path(html_tmp)
        browser = sk_browser.Browser(tools["browsers"], work_dir=tmp_dir, timeout=120, parallel=3)
        jobs = []
        for card in assembled["cards"]:
            try:
                bound = sk_assets.bind_asset_slots(card["body_html"], uris, strict=True)
            except sk_assets.AssetBindingError as err:
                raise UserError("Photo slot binding failed on %s: %s" % (card["id"], err)) from err
            page = tmp_dir / (card["id"] + ".html")
            page.write_text(sk_browser.page_html(bound, css=css, lang=args.lang, fonts=fspecs,
                                                 scripts=sv_checks.AUDIT_JS, title=card["id"]), encoding="utf-8")
            jobs.append((card, page, tmp_dir / card["filename"]))

        issues = []
        for card, rep in browser.map(lambda j: (j[0], browser.report(j[1], j[0]["width"], j[0]["height"])), jobs):
            if not rep.get("ready"):
                issues.append({"card": card["id"], "kind": "not-ready", "detail": rep.get("error", "not ready")})
            for row in (rep.get("steps") or {}).get("cards") or []:
                if args.lang == "ko" and row.get("wordBreak") != "keep-all":
                    issues.append({"card": card["id"], "kind": "keep-all-missing"})
                issues += [dict(item, card=card["id"]) for item in row.get("issues") or []]
        if issues:
            raise CheckFailed("Layout or product fidelity check failed: %s" % json.dumps(issues[:6], ensure_ascii=False))

        browser.map(lambda j: browser.screenshot(j[1], j[2], j[0]["width"], j[0]["height"], scale=1.0), jobs)
        sheet_items = []
        for card, _, png in jobs:
            size = sk_browser.png_size(png)
            if size != (card["width"], card["height"]):
                raise CheckFailed("Size mismatch on %s: %s" % (card["filename"], size))
            probe = sv_checks.colour_probe(reference, png, card["product_box"])
            if probe.get("measured") and probe["mean_delta"] > COLOUR_MEAN_LIMIT:
                raise CheckFailed("Product colour drifted on %s: %s" % (card["filename"], probe))
            kept = []
            if args.format in ("png", "both"):
                (stage / card["filename"]).write_bytes(png.read_bytes())
                kept.append(card["filename"])
            if args.format in ("jpg", "both"):
                jpg_name = card["filename"][:-4] + ".jpg"
                sv_checks.write_jpg(png, stage / jpg_name)
                kept.append(jpg_name)
            files += kept
            sheet_items.append((png, card["width"], card["height"]))
            report["images"].append({"id": card["id"], "files": kept, "mood": card["mood"], "scene": card["scene"],
                                     "ratio": card["ratio"], "width": card["width"], "height": card["height"],
                                     "product_box": card["product_box"], "text": card["text"], "colour_probe": probe})
        per_row = len(assembled["meta"]["ratios"])
        sv_checks.write_contact_sheet(sheet_items, stage / "contact-sheet.jpg", per_row=per_row)
        files.append("contact-sheet.jpg")
    report["dom_audit"] = {"cards_checked": len(assembled["cards"]), "issues": []}
    finish(files)
    meta = assembled["meta"]
    return [
        "Rendered %d scene images (%s) plus contact-sheet.jpg, audit-report.md and audit-report.json."
        % (len(assembled["cards"]), ", ".join(meta["ratios"])),
        "Mood: %s. Language: %s. Notes: %d. Review each image before you publish it yourself."
        % (", ".join(meta["moods"]), args.lang, len(assembled["warnings"])),
    ]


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
        return fail("Headless browser error: %s" % err, task=task)

    for line in summary:
        console(line)
    console("Output folder: %s" % Path(args.out).resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
