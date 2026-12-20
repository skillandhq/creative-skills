"""Tech Dark Main Image Layout formal entry point (IMG-016).

Order:
  1. --check-env              offline tool and font check (exit 2 on gaps)
  3. --brief ... --out ... 
                              tool check -> output folder check -> read brief and photos
                              -> pure-core assembly -> safe photo slot binding -> DOM audit
                              -> PNG/JPG render -> detail slices -> reports -> atomic publish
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
import sk_assets  # noqa: E402
import sk_browser  # noqa: E402
import sk_env  # noqa: E402
import sk_fonts  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

SKILL_NAME = "commercial-imagery-tech-dark-main-images"
SKILL_VERSION = "0.9.0"
REQUIREMENTS = ("pillow",)
MOODS = ("cyan-trace", "phosphor-green", "signal-orange")
LANGS = ("zh", "en", "ja", "ko")
MARKETS = ("cn", "amazon", "rakuten", "coupang")
PHOTO_SLOTS = ("hero", "top", "detail")
PHOTO_SUFFIXES = (".png", ".jpg", ".jpeg", ".webp")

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
  const trim = b => {
    const cut = (b.bottom - b.top) * 0.18;
    return {left: b.left, right: b.right, top: b.top + cut, bottom: b.bottom - cut};
  };
  const hit = (a, b) =>
    Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1.5 &&
    Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1.5;
  const audit = async () => {
    await Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(done => {
      i.addEventListener("load", done); i.addEventListener("error", done);
    })));
    const cards = [];
    for (const card of document.querySelectorAll("[data-card]")) {
      const W = +card.dataset.w, H = +card.dataset.h;
      const area = card.getBoundingClientRect();
      const issues = [];
      const mins = {t1: +card.dataset.min1 || 0, t2: +card.dataset.min2 || 0, t3: +card.dataset.min3 || 0};
      const smallest = {};
      if (Math.abs(area.width - W) > 0.5 || Math.abs(area.height - H) > 0.5)
        issues.push({kind: "card-size", got: [area.width, area.height], want: [W, H]});
      const texts = [...card.querySelectorAll("[data-t]")].map(el => ({
        el, id: el.dataset.t, tier: el.dataset.tier || "",
        size: parseFloat(getComputedStyle(el).fontSize),
        rects: textRects(el).map(trim),
      }));
      for (const x of texts) {
        if (x.tier) {
          smallest[x.tier] = Math.min(smallest[x.tier] || 1e9, x.size);
          if (x.size + 0.01 < mins[x.tier]) issues.push({kind: "font-too-small", id: x.id, size: x.size, min: mins[x.tier]});
        }
        for (const r of x.rects) {
          if (r.left < area.left - 1 || r.right > area.right + 1 || r.top < area.top - 1 || r.bottom > area.bottom + 1) {
            issues.push({kind: "outside-canvas", id: x.id});
            break;
          }
        }
      }
      for (let i = 0; i < texts.length; i++) {
        for (let j = i + 1; j < texts.length; j++) {
          const a = texts[i], b = texts[j];
          if (a.el.contains(b.el) || b.el.contains(a.el)) continue;
          if (a.rects.some(r => b.rects.some(q => hit(r, q)))) issues.push({kind: "text-overlap", id: a.id, other: b.id});
        }
      }
      for (const el of card.querySelectorAll("[data-fit]")) {
        const slack = 2 + parseFloat(getComputedStyle(el).fontSize) * 0.3;
        if (el.scrollHeight > el.clientHeight + slack || el.scrollWidth > el.clientWidth + 2)
          issues.push({kind: "text-overflow", id: el.dataset.t || el.className,
                       need: [el.scrollWidth, el.scrollHeight], have: [el.clientWidth, el.clientHeight]});
      }
      for (const img of card.querySelectorAll("img")) {
        if (!(img.naturalWidth > 0)) issues.push({kind: "image-not-loaded", id: img.dataset.assetId || ""});
      }
      cards.push({card: card.dataset.card, issues, smallest, wordBreak: getComputedStyle(document.body).wordBreak,
                  lineBreak: getComputedStyle(document.body).lineBreak});
    }
    return cards;
  };
  audit.skName = "cards";
  window.skSteps.push(audit);
})();
"""


class UserError(Exception):
    """A problem the user can fix: brief content, file paths, rights or wording."""


class CheckFailed(Exception):
    """A rendered page failed the layout, legibility or pixel-size checks."""


def font_needs_for(lang: str) -> list:
    needs = [
        sk_fonts.FontNeed(
            "td-mono", "JetBrains Mono", (400, 500, 600, 700, 800),
            "monospaced headlines, figures, labels and spec values",
            "fonts.google.com/specimen/JetBrains+Mono", alternates=("IBM Plex Mono",),
        ),
    ]
    cjk = {
        "zh": ("Noto Sans SC", "Simplified Chinese headlines and labels", "fonts.google.com/noto/specimen/Noto+Sans+SC"),
        "ja": ("Noto Sans JP", "Japanese headlines and labels", "fonts.google.com/noto/specimen/Noto+Sans+JP"),
        "ko": ("Noto Sans KR", "Korean headlines and labels", "fonts.google.com/noto/specimen/Noto+Sans+KR"),
    }.get(lang)
    if cjk:
        needs.append(sk_fonts.FontNeed("td-cjk", cjk[0], (400, 500, 700, 900), cjk[1], cjk[2]))
    return needs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Tech Dark Main Image Layout (IMG-016): five 1:1 listing images in a near-black, monospaced style with "
            "1 px accent leader lines, a 750/790 px detail long image with slices, a mobile thumbnail pre-check sheet, "
            "listing copy and an audit report."
        )
    )
    parser.add_argument("--check-env", action="store_true", help="check local tools and fonts only (offline local check)")
    parser.add_argument("--browser", help="path to Chrome or Edge if not detected automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with font files (repeatable)")
    parser.add_argument("--brief", help="brief JSON file (local brief JSON file)")
    parser.add_argument("--out", help="new or empty output folder")
    parser.add_argument("--mood", default="cyan-trace", choices=list(MOODS), help="accent mood (default: cyan-trace)")
    parser.add_argument("--lang", default="zh", choices=list(LANGS), help="language of fixed labels and reports (default: zh)")
    parser.add_argument("--market", default="cn", choices=list(MARKETS),
                        help="hero image profile: cn (photo first, short text), amazon/coupang (white, no text), rakuten (photo only)")
    parser.add_argument("--size", type=int, default=1600, choices=[800, 1200, 1600, 2000], help="main image edge in px (default: 1600)")
    parser.add_argument("--detail-width", type=int, default=750, choices=[750, 790], help="detail long image width in px (default: 750)")
    parser.add_argument("--parts", default="all", choices=["all", "main", "detail"], help="what to render (default: all)")
    parser.add_argument("--accent", help="optional #RRGGBB accent; calibrated to 4.5:1 contrast on the dark ground")
    parser.add_argument("--compliance-mode", default="strict", choices=["strict", "warn"],
                        help="ad wording findings stop the run (strict, default) or are reported as warnings (warn)")
    parser.add_argument("--preflight", action="store_true", help="run all guards and write the reports without rendering images")
    parser.add_argument("--dump-core-io", help="optional folder for the pure-core input and output JSON of this run")
    return parser


def check_environment(args) -> tuple:
    """Offline tool and font check: reads no brief or photo, sends nothing."""
    tools: dict = {}
    gaps: list = []
    browser, browsers, detail = sk_env.find_working_browser(args.browser)
    tools["browsers"] = browsers
    gaps += sk_env.browser_gap(browser, "renders the main images, detail page and pre-check sheet locally", detail=detail)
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


def _resolve_photos(brief: dict, brief_dir: Path, ws_root: Path) -> tuple:
    """Check every photo stays inside the workspace, measure it, and keep its pixels on this machine."""
    from PIL import Image, ImageOps  # noqa: PLC0415

    roots = [ws_root.resolve(), brief_dir.resolve()]
    uris: dict = {}
    slots: dict = {}
    photos = brief.get("photos") if isinstance(brief.get("photos"), dict) else {}
    for slot in PHOTO_SLOTS:
        meta = photos.get(slot) if isinstance(photos.get(slot), dict) else {}
        raw = str(meta.get("file") or "").strip()
        if not raw:
            slots[slot] = {"present": False, "width": 0, "height": 0}
            continue
        candidate = Path(raw)
        if not candidate.is_absolute():
            candidate = brief_dir / candidate
        try:
            resolved = sk_assets.validate_workspace_path(candidate, roots)
            if resolved.suffix.lower() not in PHOTO_SUFFIXES:
                raise sk_assets.AssetBindingError("use a PNG, JPEG or WebP photo: %s" % resolved.name)
            with Image.open(resolved) as opened:
                width, height = ImageOps.exif_transpose(opened).size
            uris[slot] = sk_assets.encode_image_data_uri(resolved, roots, max_width=2000, max_height=2000, jpeg_quality=92)
        except sk_assets.AssetBindingError as err:
            raise UserError("Photo `%s`: %s" % (slot, err)) from err
        except OSError as err:
            raise UserError("Photo `%s` could not be opened as an image (%s)." % (slot, candidate.name)) from err
        slots[slot] = {"present": True, "width": int(width), "height": int(height)}
    return uris, slots


def _strip_local_paths(brief: dict) -> dict:
    """File names stay local: the core only learns which slots exist and their pixel size."""
    cleaned = dict(brief)
    if isinstance(cleaned.get("photos"), dict):
        cleaned["photos"] = {
            slot: {k: v for k, v in meta.items() if k != "file"} if isinstance(meta, dict) else meta
            for slot, meta in cleaned["photos"].items()
        }
    return cleaned


def _write_reports(stage: Path, assembled: dict, report: dict) -> None:
    (stage / "listing-copy.md").write_text(assembled["listing_copy_md"], encoding="utf-8", newline="\n")
    (stage / "audit-report.md").write_text(assembled["audit_report_md"], encoding="utf-8", newline="\n")
    (stage / "audit-report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def run_task(args, tools: dict, stage: Path) -> list:
    from PIL import Image  # noqa: PLC0415

    ws_root = Path.cwd().resolve()
    brief_path = Path(args.brief).expanduser().resolve()
    brief = _load_json(brief_path, "brief")
    uris, slots = _resolve_photos(brief, brief_path.parent, ws_root)

    payload = {
        "mood": args.mood, "lang": args.lang, "market": args.market, "size": args.size,
        "detail_width": args.detail_width, "parts": args.parts, "accent": args.accent or None,
        "compliance_mode": args.compliance_mode,
        "brief": _strip_local_paths(brief),
        "assets": {"slots": slots},
    }
    assembled = core.assemble_tech_dark_main_images(payload)

    if args.dump_core_io:
        dump_dir = Path(args.dump_core_io).expanduser().resolve()
        dump_dir.mkdir(parents=True, exist_ok=True)
        (dump_dir / "core-input.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (dump_dir / "core-output.json").write_text(json.dumps(assembled, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if not assembled.get("ok"):
        lines = ["The brief did not pass the checks; nothing was rendered:"]
        for err in assembled.get("errors") or []:
            lines.append("- [%s] %s: %s" % (err.get("code"), err.get("field"), err.get("message")))
        raise UserError("\n".join(lines))

    report: dict = {
        "skill": SKILL_NAME, "version": SKILL_VERSION, "meta": assembled["meta"], "audit": assembled["audit"],
        "warnings": assembled["warnings"], "files": [],
    }
    if args.preflight:
        report["files"] = ["listing-copy.md", "audit-report.md", "audit-report.json"]
        _write_reports(stage, assembled, report)
        return ["Preflight passed: guards ran and the reports were written; no image was rendered.",
                "Warnings: %d." % len(assembled["warnings"])]

    plan = tools["fonts"]
    css = plan.css() + "\n" + assembled["common_css"]
    sample = {"zh": "深色科技主图规格参数0123456789", "ja": "製品仕様ポイント0123456789", "ko": "제품사양포인트0123456789"}
    fspecs = sk_browser.font_specs(plan, sample=sample.get(args.lang, "Aa0123456789"))
    cards = assembled["cards"]
    scale = args.size / 800.0
    files: list = []
    rendered: dict = {}
    dom: list = []
    smallest: dict = {}

    with tempfile.TemporaryDirectory(prefix="td-pages-", dir=str(stage.parent)) as tmp:
        tmp_dir = Path(tmp)
        browser = sk_browser.Browser(tools["browsers"], work_dir=tmp_dir, timeout=120, parallel=3)

        def page_for(card: dict, bindings: dict) -> Path:
            try:
                body = sk_assets.bind_asset_slots(card["body_html"], bindings, strict=True)
            except sk_assets.AssetBindingError as err:
                raise UserError("Photo slot binding failed on %s: %s" % (card["id"], err)) from err
            html = sk_browser.page_html(body, css=css, lang=args.lang, fonts=fspecs, scripts=AUDIT_JS, title=card["id"])
            page = tmp_dir / (card["id"] + ".html")
            page.write_text(html, encoding="utf-8")
            return page

        def audit(card: dict, page: Path) -> None:
            rep = browser.report(page, int(card["width"]), int(card["height"]))
            if not rep.get("ready"):
                dom.append({"card": card["id"], "kind": "not-ready", "detail": rep.get("error", "fonts or layout not ready")})
                return
            for item in (rep.get("steps") or {}).get("cards") or []:
                smallest[item.get("card")] = item.get("smallest")
                for issue in item.get("issues") or []:
                    dom.append({"card": item.get("card"), **issue})
                if args.lang == "ko" and item.get("wordBreak") != "keep-all":
                    dom.append({"card": item.get("card"), "kind": "keep-all-missing"})

        first = [c for c in cards if c["kind"] in ("main", "detail")]
        pages = {c["id"]: page_for(c, uris) for c in first}
        browser.map(lambda c: audit(c, pages[c["id"]]), first)
        if dom:
            raise CheckFailed("Layout check failed; shorten the named text or adjust the anchors: %s" % json.dumps(dom[:8], ensure_ascii=False))

        def shoot(card: dict) -> None:
            if card["kind"] == "main":
                browser.screenshot(pages[card["id"]], stage / card["filename"], 800, 800, scale=scale)
            else:
                (stage / "detail").mkdir(exist_ok=True)
                factor = 1.0 if card["out_width"] == card["width"] else 2.0
                browser.screenshot(pages[card["id"]], stage / "detail" / card["filename"], int(card["width"]),
                                   int(card["height"]), scale=factor)

        browser.map(shoot, first)

        for card in first:
            if card["kind"] == "main":
                path = stage / card["filename"]
                with Image.open(path) as im:
                    if im.size != (args.size, args.size):
                        raise CheckFailed("%s is %s, expected %d px square." % (card["filename"], im.size, args.size))
                    (stage / "jpg").mkdir(exist_ok=True)
                    jpg = stage / "jpg" / (path.stem + ".jpg")
                    im.convert("RGB").save(jpg, quality=92, optimize=True, subsampling=0)
                files += [card["filename"], "jpg/" + jpg.name]
                rendered[card["filename"]] = {"width": args.size, "height": args.size, "bytes": path.stat().st_size,
                                              "jpg_bytes": jpg.stat().st_size}
            else:
                path = stage / "detail" / card["filename"]
                want = (int(card["out_width"]), int(card["out_height"]))
                with Image.open(path) as im:
                    long_image = im.convert("RGB")
                if long_image.size != want:
                    long_image = long_image.resize(want, Image.Resampling.LANCZOS)
                    long_image.save(path, optimize=True)
                (stage / "detail" / "slices").mkdir(exist_ok=True)
                files.append("detail/" + card["filename"])
                rendered["detail/" + card["filename"]] = {"width": want[0], "height": want[1], "bytes": path.stat().st_size}
                covered = 0
                for part in card["slices"]:
                    piece = long_image.crop((0, part["y"], want[0], part["y"] + part["height"]))
                    piece.save(stage / "detail" / "slices" / part["filename"], optimize=True)
                    files.append("detail/slices/" + part["filename"])
                    rendered["detail/slices/" + part["filename"]] = {"width": want[0], "height": part["height"]}
                    covered += part["height"]
                if covered != want[1]:
                    raise CheckFailed("Detail slices cover %d px of %d px." % (covered, want[1]))

        sheet = next((c for c in cards if c["kind"] == "sheet"), None)
        if sheet:
            shots = {}
            for card in first:
                if card["kind"] == "main":
                    shots["shot-" + card["id"][-2:]] = sk_assets.encode_image_data_uri(
                        stage / card["filename"], [stage.resolve()], max_width=800, max_height=800, jpeg_quality=92)
            page = page_for(sheet, shots)
            audit(sheet, page)
            if dom:
                raise CheckFailed("Pre-check sheet failed its layout check: %s" % json.dumps(dom[:6], ensure_ascii=False))
            browser.screenshot(page, stage / sheet["filename"], int(sheet["width"]), int(sheet["height"]), scale=1.0)
            files.append(sheet["filename"])
            rendered[sheet["filename"]] = {"width": sheet["width"], "height": sheet["height"]}

    files += ["listing-copy.md", "audit-report.md", "audit-report.json"]
    report["dom_audit"] = {"pages_checked": len(first) + (1 if sheet else 0), "issues": [], "smallest_font_px": smallest}
    report["rendered_files"] = rendered
    report["files"] = files
    _write_reports(stage, assembled, report)
    meta = assembled["meta"]
    return [
        "Rendered %d main images (%d px) %s+ reports." % (
            sum(1 for c in first if c["kind"] == "main"), args.size,
            "+ detail long image with slices " if any(c["kind"] == "detail" for c in first) else ""),
        "Mood: %s, language: %s, marketplace profile: %s, warnings: %d. Check the files and upload them by hand."
        % (meta["mood"], meta["lang"], meta["market"], len(assembled["warnings"])),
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
