"""Watercolor Wash Birthday & Anniversary Card formal entry point (IMG-272).

Order:
  1. --check-env              offline tool and font check (exit 2 on gaps)
  3. --brief ... --out ... 
                              tool check -> output folder check -> read brief and photo
                              -> pure-core M4-HTML-SVG assembly -> safe data-asset-id binding
                              -> DOM fit and safe-area audit -> 300 dpi print PNG, bleed PDF with crop
                              marks, 1:1 and 9:16 e-cards -> notes and audit -> atomic commit
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import tempfile
from typing import Any

sys.dont_write_bytecode = True
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from _skill_environment import check_environment as framework_check  # noqa: E402
import core  # noqa: E402
from core.tokens import (  # noqa: E402
    SUPPORTED_BACKS,
    SUPPORTED_FORMATS,
    SUPPORTED_LANGS,
    SUPPORTED_MOODS,
    SUPPORTED_MOTIFS,
    SUPPORTED_PRINT_SIZES,
    SUPPORTED_TONES,
)
import sk_assets  # noqa: E402
import sk_browser  # noqa: E402
import sk_env  # noqa: E402
import sk_fonts  # noqa: E402
import sk_layout  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

SKILL_NAME = "commercial-imagery-watercolor-birthday-anniversary-card"
SKILL_VERSION = "0.9.0"
REQUIREMENTS = ("pillow",)
BLOCKING = ("outside-canvas", "outside-safe-area", "clipped", "text-overlap", "over-keepout")
PHOTO_KEYS = ("photo", "photo_path")
SAMPLES = {
    "en": "Happy Birthday Anniversary 0123456789",
    "zh": "生日快乐结婚周年纪念亲爱的0123456789",
    "ja": "お誕生日おめでとう結婚周年記念0123456789",
    "ko": "생일 축하해요 결혼 주년 기념일 0123456789",
}


class UserError(Exception):
    """Actionable brief, path, photo-rights or wording problem."""


class CheckFailed(Exception):
    """Layout audit, pixel size or PDF check failed after rendering."""


def font_needs_for(lang: str) -> list[sk_fonts.FontNeed]:
    needs = [
        sk_fonts.FontNeed(
            "wc-script", "Caveat", (500, 700),
            "handwritten headline, name and sign-off",
            "fonts.google.com/specimen/Caveat",
        ),
        sk_fonts.FontNeed(
            "wc-hand", "Kalam", (300, 400),
            "handwritten message, date line and print slug",
            "fonts.google.com/specimen/Kalam",
        ),
    ]
    if lang == "zh":
        needs.append(sk_fonts.FontNeed(
            "wc-cjk", "Noto Serif SC", (600,),
            "Simplified Chinese headline and message (Songti-style serif)",
            "fonts.google.com/noto/specimen/Noto+Serif+SC",
        ))
    elif lang == "ja":
        needs.append(sk_fonts.FontNeed(
            "wc-cjk", "Noto Serif JP", (400, 700),
            "Japanese headline and message (Mincho-style serif)",
            "fonts.google.com/noto/specimen/Noto+Serif+JP",
        ))
    elif lang == "ko":
        needs.append(sk_fonts.FontNeed(
            "wc-cjk", "Noto Serif KR", (400, 700),
            "Korean headline and message (Myeongjo-style serif)",
            "fonts.google.com/noto/specimen/Noto+Serif+KR",
        ))
    return needs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Paint a watercolour birthday or anniversary card (IMG-272): a 148 x 100 mm print PDF with "
            "3 mm bleed and crop marks, 300 dpi bleed PNGs, a 1:1 and a 9:16 e-card, greeting notes and an audit."
        )
    )
    parser.add_argument("--check-env", action="store_true", help="check local tools and fonts only (offline local check)")
    parser.add_argument("--browser", help="path to Chrome or Edge if not detected automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with SIL OFL font files (repeatable)")
    parser.add_argument("--brief", help="card brief JSON file (read only after licence authorization)")
    parser.add_argument("--out", help="new or empty output directory")
    parser.add_argument("--lang", default="en", choices=list(SUPPORTED_LANGS), help="card language (default: en)")
    parser.add_argument("--mood", default="peony-blush", choices=list(SUPPORTED_MOODS),
                        help="pigment mood: peony-blush, meadow-sun or indigo-dusk")
    parser.add_argument("--motif", default="auto", choices=list(SUPPORTED_MOTIFS),
                        help="auto picks balloons for birthdays and a wreath for anniversaries")
    parser.add_argument("--formats", default="all", choices=list(SUPPORTED_FORMATS), help="all, print or digital")
    parser.add_argument("--print-size", default="148x100", choices=list(SUPPORTED_PRINT_SIZES),
                        help="trim size: 148x100 (default), a6 or 5x7")
    parser.add_argument("--back", default="note", choices=list(SUPPORTED_BACKS),
                        help="print back: note (default), postcard or none")
    parser.add_argument("--tone", default=None, choices=list(SUPPORTED_TONES), help="warm (default) or formal wording")
    parser.add_argument("--variant", type=int, default=0, help="0-999; repaints the brushwork for the same brief")
    parser.add_argument("--photo", help="optional local photo inside the workspace (needs photo_authorized: true)")
    parser.add_argument("--dump-core-io", help="optional folder for the pure-core input and output JSON")
    return parser


def check_environment(args) -> tuple[int, dict]:
    """Offline tool and font check: reads no material, sends nothing."""
    tools: dict = {}
    gaps: list[tuple[str, str]] = []
    browser, browsers, detail = sk_env.find_working_browser(args.browser)
    tools["browsers"] = browsers
    gaps += sk_env.browser_gap(browser, "renders the painted card to PNG and PDF offline", detail=detail)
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


def _resolve_photo(args, brief: dict, brief_dir: Path, ws_root: Path) -> dict[str, str]:
    """Validate the optional photo strictly inside the workspace and encode it for its slot."""
    raw = args.photo
    from_cli = bool(raw)
    if not raw:
        for key in PHOTO_KEYS:
            if isinstance(brief.get(key), str) and brief[key].strip():
                raw = brief[key]
                break
    if not raw or not str(raw).strip():
        return {}
    candidate = Path(str(raw).strip())
    if not candidate.is_absolute():
        candidate = (ws_root if from_cli else brief_dir) / candidate
    roots = [ws_root.resolve(), brief_dir.resolve()]
    try:
        resolved = sk_assets.validate_workspace_path(candidate, roots)
        return {"photo": sk_assets.encode_image_data_uri(resolved, roots, max_width=1600, max_height=1600)}
    except sk_assets.AssetBindingError as err:
        raise UserError("Photo cannot be used: %s" % err) from err


def _pdf_page_boxes(path: Path, sheet: dict) -> dict:
    """Append TrimBox and BleedBox to every page with an incremental update; verify the page size."""
    raw = path.read_bytes()
    pt = 72.0 / 25.4
    want_w, want_h = sheet["sheet_mm"][0] * pt, sheet["sheet_mm"][1] * pt
    margin = sheet["mark_margin_mm"]
    trim_w, trim_h = sheet["trim_mm"]
    bleed = sheet["bleed_mm"]
    info: dict[str, Any] = {"pages": 0, "media_box_pt": None, "boxes": "not-set"}
    pages = []
    for match in re.finditer(rb"(?<![\d.])(\d+) 0 obj\b", raw):
        end = raw.find(b"endobj", match.end())
        chunk = raw[match.end():end].strip() if end > 0 else b""
        if not (chunk.startswith(b"<<") and chunk.endswith(b">>")) or b"stream" in chunk:
            continue
        body = chunk[2:-2]
        if re.search(rb"/Type\s*/Page\b", body) and b"/MediaBox" in body:
            pages.append((int(match.group(1)), body))
    info["pages"] = len(pages)
    if not pages:
        return info
    box = re.search(rb"/MediaBox\s*\[\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*\]", pages[0][1])
    if box:
        width, height = float(box.group(3)) - float(box.group(1)), float(box.group(4)) - float(box.group(2))
        info["media_box_pt"] = [round(width, 2), round(height, 2)]
        info["media_box_mm"] = [round(width / pt, 2), round(height / pt, 2)]
        info["size_ok"] = abs(width - want_w) < 1.5 and abs(height - want_h) < 1.5
    trailer = re.search(rb"trailer\s*<<(.*?)>>\s*startxref\s*(\d+)\s*%%EOF\s*$", raw, re.S)
    if not trailer or any(b"/TrimBox" in body for _, body in pages):
        return info
    root = re.search(rb"/Root\s+(\d+ \d+ R)", trailer.group(1))
    size = re.search(rb"/Size\s+(\d+)", trailer.group(1))
    if not root or not size:
        return info
    trim = (margin * pt, margin * pt, (margin + trim_w) * pt, (margin + trim_h) * pt)
    bled = ((margin - bleed) * pt, (margin - bleed) * pt, (margin + trim_w + bleed) * pt, (margin + trim_h + bleed) * pt)
    extra = ("\n/TrimBox [%.3f %.3f %.3f %.3f]\n/BleedBox [%.3f %.3f %.3f %.3f]" % (trim + bled)).encode("ascii")
    out = bytearray(raw)
    if not raw.endswith(b"\n"):
        out += b"\n"
    offsets = []
    for number, body in pages:
        offsets.append((number, len(out)))
        out += b"%d 0 obj\n<<" % number + body.rstrip() + extra + b">>\nendobj\n"
    xref_at = len(out)
    out += b"xref\n"
    for number, offset in offsets:
        out += b"%d 1\n%010d 00000 n \n" % (number, offset)
    out += (b"trailer\n<</Size " + size.group(1) + b" /Root " + root.group(1)
            + b" /Prev " + trailer.group(2) + b">>\nstartxref\n%d\n%%%%EOF\n" % xref_at)
    path.write_bytes(bytes(out))
    info["boxes"] = "TrimBox+BleedBox"
    info["trim_box_pt"] = [round(v, 2) for v in trim]
    info["bleed_box_pt"] = [round(v, 2) for v in bled]
    return info


def run_task(args, tools: dict, stage: Path) -> list[str]:
    ws_root = Path.cwd().resolve()
    brief_path = Path(args.brief).expanduser().resolve()
    brief = _load_json(brief_path, "brief")
    asset_uris = _resolve_photo(args, brief, brief_path.parent, ws_root)

    payload = {
        "lang": args.lang,
        "mood": args.mood,
        "motif": args.motif,
        "formats": args.formats,
        "print_size": args.print_size,
        "back": args.back,
        "tone": args.tone,
        "variant": args.variant,
        "brief": {k: v for k, v in brief.items() if k not in PHOTO_KEYS},
        "assets": {"slots": {"photo": bool(asset_uris)}},
    }
    assembled = core.assemble_watercolor_card(payload)

    if args.dump_core_io:
        dump_dir = Path(args.dump_core_io).expanduser().resolve()
        dump_dir.mkdir(parents=True, exist_ok=True)
        (dump_dir / "core-input.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (dump_dir / "core-output.json").write_text(json.dumps(assembled, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if not assembled.get("ok"):
        lines = ["The card was not painted. Please fix the brief:"]
        for err in assembled.get("errors") or []:
            lines.append("- [%s] (%s): %s" % (err.get("code"), err.get("field"), err.get("message")))
        raise UserError("\n".join(lines))

    plan: sk_fonts.FontPlan = tools["fonts"]
    font_css = plan.css()
    css = font_css + "\n" + sk_layout.CJK_CSS + "\n" + assembled["common_css"]
    fspecs = sk_browser.font_specs(plan, sample=SAMPLES.get(args.lang, "Aa0123456789"))
    scripts = sk_layout.FIT_JS + sk_layout.AUDIT_JS

    bound = []
    for card in assembled["cards"]:
        try:
            body = sk_assets.bind_asset_slots(card["body_html"], asset_uris, strict=True)
        except sk_assets.AssetBindingError as err:
            raise UserError("Asset slot binding failed on %s: %s" % (card["id"], err)) from err
        bound.append({**card, "bound": body})

    rendered: dict[str, dict[str, Any]] = {}
    dom: dict[str, Any] = {"cards_checked": 0, "issues": [], "notes": [], "fits": []}
    pdf_info: dict[str, Any] = {}

    with tempfile.TemporaryDirectory(prefix="img272-", dir=str(stage.parent)) as tmp:
        tmp_dir = Path(tmp)
        browser = sk_browser.Browser(tools["browsers"], work_dir=tmp_dir, timeout=150, parallel=2)

        jobs = []
        for card in bound:
            page = tmp_dir / ("%s.html" % card["id"])
            page.write_text(sk_browser.page_html(card["bound"], css=css, lang=args.lang, fonts=fspecs,
                                                 scripts=scripts, title=card["id"]), encoding="utf-8")
            jobs.append((card, page))

        reports = browser.map(lambda job: (job[0], browser.report(job[1], job[0]["width"], job[0]["height"])), jobs)
        for card, rep in reports:
            dom["cards_checked"] += 1
            if not rep.get("ready"):
                dom["issues"].append({"card": card["id"], "kind": "not-ready", "detail": rep.get("error", "fonts not ready")})
                continue
            steps = rep.get("steps") or {}
            for item in steps.get("fit") or []:
                dom["fits"].append({"card": card["id"], "id": item.get("id"), "from": item.get("from"), "to": item.get("to")})
                if not item.get("fits"):
                    dom["issues"].append({"card": card["id"], "kind": "does-not-fit", "id": item.get("id")})
            for item in (steps.get("audit") or {}).get("issues") or []:
                target = dom["issues"] if item.get("kind") in BLOCKING else dom["notes"]
                target.append({"card": card["id"], **item})
        if dom["issues"]:
            raise CheckFailed("Layout check failed (shorten the text or name): %s" % dom["issues"][:6])

        def shoot(job):
            card, page = job
            out_png = stage / card["filename"]
            browser.screenshot(page, out_png, card["width"], card["height"], scale=card["scale"])
            return card, out_png

        from PIL import Image  # noqa: PLC0415

        for card, out_png in browser.map(shoot, jobs):
            with Image.open(out_png) as im:
                if list(im.size) != list(card["pixels"]):
                    raise CheckFailed("Size mismatch on %s: %s != %s" % (card["filename"], im.size, card["pixels"]))
            rendered[card["filename"]] = {"width": card["pixels"][0], "height": card["pixels"][1],
                                          "bytes": out_png.stat().st_size}

        sheet = assembled.get("sheet") or {}
        if sheet.get("html"):
            art_uris = {}

            def shoot_art(card):
                page = tmp_dir / ("%s-art.html" % card["id"])
                page.write_text(sk_browser.page_html('<div class="artonly">%s</div>' % card["bound"], css=css,
                                                     lang=args.lang, fonts=fspecs, title=card["id"] + " art"),
                                encoding="utf-8")
                art_png = tmp_dir / ("%s-art.png" % card["id"])
                browser.screenshot(page, art_png, card["width"], card["height"], scale=card["scale"])
                return card["id"], art_png

            for cid, art_png in browser.map(shoot_art, [c for c in bound if c["kind"] == "print"]):
                art_uris[cid] = sk_assets.encode_image_data_uri(art_png, [tmp_dir], max_width=4200, max_height=4200,
                                                                jpeg_quality=95)
            try:
                sheet_body = sk_assets.bind_asset_slots(sheet["html"], art_uris, strict=True)
            except sk_assets.AssetBindingError as err:
                raise CheckFailed("Print sheet binding failed: %s" % err) from err
            sheet_page = tmp_dir / "sheet.html"
            sheet_page.write_text(sk_browser.page_html(sheet_body, css=css + "\n" + sheet["css"], lang=args.lang,
                                                       fonts=fspecs, scripts=sk_layout.FIT_JS, title="print sheet"),
                                  encoding="utf-8")
            pdf_path = stage / sheet["filename"]
            browser.pdf(sheet_page, pdf_path)
            pdf_info = _pdf_page_boxes(pdf_path, sheet)
            if pdf_info.get("pages") != sheet["pages"] or not pdf_info.get("size_ok"):
                raise CheckFailed("Print PDF check failed: %s" % pdf_info)
            rendered[sheet["filename"]] = {"pages": pdf_info["pages"], "bytes": pdf_path.stat().st_size}

    audit_report = {
        "skill": SKILL_NAME,
        "version": SKILL_VERSION,
        "meta": assembled["meta"],
        "audit": assembled["audit"],
        "warnings": assembled["warnings"],
        "dom_audit": dom,
        "pdf": pdf_info,
        "rendered_files": rendered,
        "files": assembled["files"],
    }
    (stage / "greeting-notes.md").write_text(assembled["notes_md"], encoding="utf-8", newline="\n")
    (stage / "audit-report.md").write_text(assembled["audit_md"], encoding="utf-8", newline="\n")
    (stage / "audit-report.json").write_text(json.dumps(audit_report, indent=2, ensure_ascii=False) + "\n",
                                             encoding="utf-8", newline="\n")
    missing = [name for name in assembled["files"] if not (stage / name).is_file()]
    if missing:
        raise CheckFailed("Expected files were not written: %s" % missing)

    meta = assembled["meta"]
    lines = [
        "Painted %d sheet(s): %s." % (len(bound), ", ".join(c["id"] for c in bound)),
        "Mood %s, motif %s, language %s, brush seed %s." % (meta["mood"], meta["motif"], meta["lang"], meta["seed"]),
    ]
    for warn in assembled["warnings"]:
        lines.append("Note [%s]: %s" % (warn["code"], warn["message"]))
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
