"""Year-in-Data Poster formal entry point (IMG-270).

Order:
  1. --check-env              offline tool and font check (exit 2 on gaps)
  3. --brief ... --out ... 
                              tool check -> output folder check -> read brief
                              -> pure-core figure checks and M4-HTML-SVG assembly
                              -> safe data-asset-id binding of the optional logo
                              -> DOM overflow / overlap audit -> PNG pages + A3 vector PDF
                              -> data-check.md/.csv + audit-report.json/.md -> atomic commit
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import tempfile
import zlib
from typing import Any

sys.dont_write_bytecode = True
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from _skill_environment import check_environment as framework_check  # noqa: E402
import core  # noqa: E402
from core import SUPPORTED_FORMATS, SUPPORTED_LANGS, SUPPORTED_MOODS  # noqa: E402
import sk_assets  # noqa: E402
import sk_browser  # noqa: E402
import sk_env  # noqa: E402
import sk_fonts  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

SKILL_NAME = "commercial-imagery-year-in-data-poster"
SKILL_VERSION = "0.9.0"
REQUIREMENTS = ("pillow",)

AUDIT_JS = r"""
(() => {
  const hit = (a, b) =>
    Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1.5 &&
    Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1.5;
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
  const audit = async () => {
    const cards = [];
    for (const card of document.querySelectorAll("[data-card]")) {
      const W = +card.dataset.w, H = +card.dataset.h;
      const area = card.getBoundingClientRect();
      const issues = [];
      let minFont = 999;
      const inside = (b, id, kind) => {
        if (b.left < area.left - 1 || b.top < area.top - 1 || b.right > area.left + W + 1 || b.bottom > area.top + H + 1) {
          issues.push({kind, id, box: [Math.round(b.left), Math.round(b.top), Math.round(b.right), Math.round(b.bottom)]});
        }
      };
      const shrink = r => ({left: r.left, right: r.right, top: r.top + r.height * 0.24, bottom: r.bottom - r.height * 0.24});
      const texts = [...card.querySelectorAll("[data-t]")].map(el => {
        const rects = textRects(el);
        return {el, id: el.dataset.t, rects, core: rects.map(shrink)};
      });
      for (const t of texts) {
        if (t.id !== "year") minFont = Math.min(minFont, parseFloat(getComputedStyle(t.el).fontSize));
        for (const r of t.rects) inside(r, t.id, "text-outside-canvas");
      }
      for (let i = 0; i < texts.length; i++) {
        for (let j = i + 1; j < texts.length; j++) {
          const a = texts[i], b = texts[j];
          if (a.el.contains(b.el) || b.el.contains(a.el)) continue;
          if (a.core.some(r => b.core.some(q => hit(r, q)))) issues.push({kind: "text-overlap", id: a.id, other: b.id});
        }
      }
      for (const el of card.querySelectorAll("[data-fit]")) {
        const wide = el.scrollWidth > el.clientWidth + 1.5;
        const tall = el.dataset.fit !== "w" && el.scrollHeight > el.clientHeight + 1.5;
        if (wide || tall) {
          issues.push({kind: wide ? "overflow-x" : "overflow-y", id: el.dataset.t || el.className,
                       scroll: [el.scrollWidth, el.scrollHeight], client: [el.clientWidth, el.clientHeight]});
        }
      }
      const svgTexts = [...card.querySelectorAll("svg text")].map(el => ({el, box: el.getBoundingClientRect()}));
      for (const s of svgTexts) inside(s.box, s.el.textContent, "chart-label-outside-canvas");
      const values = svgTexts.filter(s => /\b(v|vp|mo|mop|tk)\b/.test(s.el.getAttribute("class") || ""));
      for (let i = 0; i < values.length; i++) {
        for (let j = i + 1; j < values.length; j++) {
          if (hit(values[i].box, values[j].box)) {
            issues.push({kind: "chart-label-overlap", id: values[i].el.textContent, other: values[j].el.textContent});
          }
        }
      }
      for (const img of card.querySelectorAll("img")) {
        if (!(img.complete && img.naturalWidth > 0)) issues.push({kind: "image-not-loaded", id: img.dataset.assetId || ""});
      }
      if (card.scrollHeight > H + 2 || card.scrollWidth > W + 2) {
        issues.push({kind: "card-overflow", scroll: [card.scrollWidth, card.scrollHeight], W, H});
      }
      cards.push({card: card.dataset.card, width: W, height: H, issues,
                  minFontPx: Math.round(minFont * 100) / 100,
                  wordBreak: getComputedStyle(document.body).wordBreak,
                  lineBreak: getComputedStyle(document.body).lineBreak,
                  textCount: texts.length, svgCount: card.querySelectorAll("svg").length});
    }
    return cards;
  };
  audit.skName = "cards";
  window.skSteps.push(audit);
})();
"""

FONT_SAMPLES = {
    "en": "YearInDataPosterKilometresTotal0123456789",
    "zh": "年度数据回顾海报合计占比同比月均里程碑0123456789",
    "ja": "データで振り返る一年合計構成比前年比月平均0123456789",
    "ko": "데이터로보는한해합계비중전년대비월평균0123456789",
}


class UserError(Exception):
    """Actionable problem with the brief, a local file path, or a figure check."""


class CheckFailed(Exception):
    """A rendered page failed the DOM, pixel-size or PDF verification."""


def font_needs_for(lang: str) -> list[sk_fonts.FontNeed]:
    needs = [
        sk_fonts.FontNeed(
            "yd-disp", "Big Shoulders Display", (700, 800, 900),
            "condensed display numerals for the headline figure, year and stat numbers",
            "fonts.google.com/specimen/Big+Shoulders+Display",
            alternates=("Big Shoulders",),
        ),
        sk_fonts.FontNeed(
            "yd-text", "Hanken Grotesk", (400, 600, 700),
            "labels, legends, notes and source lines",
            "fonts.google.com/specimen/Hanken+Grotesk",
        ),
        sk_fonts.FontNeed(
            "yd-mono", "JetBrains Mono", (400, 600, 700),
            "tabular chart values, axis ticks and module tags",
            "fonts.google.com/specimen/JetBrains+Mono",
        ),
    ]
    cjk = {
        "zh": ("Noto Sans SC", "Simplified Chinese titles, labels and notes", "fonts.google.com/noto/specimen/Noto+Sans+SC"),
        "ja": ("Noto Sans JP", "Japanese titles, labels and notes", "fonts.google.com/noto/specimen/Noto+Sans+JP"),
        "ko": ("Noto Sans KR", "Korean titles, labels and notes", "fonts.google.com/noto/specimen/Noto+Sans+KR"),
    }
    if lang in cjk:
        family, purpose, download = cjk[lang]
        needs.append(sk_fonts.FontNeed("yd-cjk", family, (400, 700, 900), purpose, download))
    return needs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Year-in-Data Poster (IMG-270): turn one year of figures into a gold-and-navy data poster as "
            "A3 PNG + vector PDF, 3:4, long image and 16:9, with a data-check table and an audit report."
        )
    )
    parser.add_argument("--check-env", action="store_true", help="check local tools and fonts only (offline local check)")
    parser.add_argument("--browser", help="path to Chrome or Edge if not detected automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with the free fonts (repeatable)")
    parser.add_argument("--brief", help="year-in-data brief JSON (local brief JSON file)")
    parser.add_argument("--out", help="new or empty output folder")
    parser.add_argument("--mood", default="midnight-gold", choices=list(SUPPORTED_MOODS),
                        help="gold-and-navy mood: midnight-gold (default), gilt-paper or royal-ink")
    parser.add_argument("--lang", default="en", choices=list(SUPPORTED_LANGS), help="poster language: en, zh, ja or ko")
    parser.add_argument("--formats", default="all", choices=list(SUPPORTED_FORMATS),
                        help="all (default), a3, 3x4, long or wide")
    parser.add_argument("--logo", help="optional local logo image inside the workspace (PNG, JPG, WebP or SVG)")
    parser.add_argument("--no-pdf", action="store_true", help="skip the A3 vector PDF")
    parser.add_argument("--preflight", action="store_true",
                        help="run the figure checks and write the data-check and audit files without rendering pages")
    parser.add_argument("--dump-core-io", help="optional folder for the pure-core input and output JSON")
    return parser


def check_environment(args) -> tuple[int, dict]:
    """Offline tool and font check: reads no brief or image and sends nothing."""
    tools: dict = {}
    gaps: list[tuple[str, str]] = []
    browser, browsers, detail = sk_env.find_working_browser(args.browser)
    tools["browsers"] = browsers
    gaps += sk_env.browser_gap(browser, "renders the poster pages and the A3 PDF locally", detail=detail)
    plan = sk_fonts.resolve(font_needs_for(args.lang), args.fonts_dir)
    tools["fonts"] = plan
    gaps += plan.missing
    code = framework_check(list(REQUIREMENTS), extra_missing=gaps)
    return code, tools


def _load_json(path: Path, what: str) -> dict:
    if not path.is_file():
        raise UserError("%s file not found: %s" % (what, path.name))
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as err:
        raise UserError("Could not read %s JSON (%s): %s" % (what, path.name, err)) from err
    if not isinstance(data, dict):
        raise UserError("%s JSON must be an object." % what)
    return data


def _resolve_logo(args, brief: dict, brief_dir: Path, ws_root: Path) -> dict[str, str]:
    """Optional logo, accepted only from inside the workspace or the brief folder."""
    org = brief.get("org") if isinstance(brief.get("org"), dict) else {}
    raw = args.logo or org.get("logo")
    if not raw or not str(raw).strip():
        return {}
    candidate = Path(str(raw).strip())
    if not candidate.is_absolute():
        candidate = (ws_root / candidate) if args.logo else (brief_dir / candidate)
    roots = [ws_root.resolve(), brief_dir.resolve()]
    try:
        resolved = sk_assets.validate_workspace_path(candidate, roots)
        return {"logo": sk_assets.encode_image_data_uri(resolved, roots, max_width=600, max_height=600)}
    except sk_assets.AssetBindingError as err:
        raise UserError("Invalid logo file: %s" % err) from err


def _strip_local_paths(brief: dict) -> dict:
    cleaned = dict(brief)
    if isinstance(cleaned.get("org"), dict):
        cleaned["org"] = {k: v for k, v in cleaned["org"].items() if k != "logo"}
    return cleaned


def inspect_pdf(path: Path, page_mm: list) -> dict:
    """Stdlib check of the printed PDF: one page, A3 media box, text drawn as vector text."""
    raw = path.read_bytes()
    text_ops = 0
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw, re.S):
        try:
            text_ops += len(re.findall(rb"\bT[jJ]\b", zlib.decompress(match.group(1))))
        except zlib.error:
            continue
    pages = len(re.findall(rb"/Type\s*/Page(?![s\w])", raw))
    box = re.search(rb"/MediaBox\s*\[\s*([0-9.\-]+)\s+([0-9.\-]+)\s+([0-9.\-]+)\s+([0-9.\-]+)\s*\]", raw)
    size_mm = None
    if box:
        w_pt = float(box.group(3)) - float(box.group(1))
        h_pt = float(box.group(4)) - float(box.group(2))
        size_mm = [round(w_pt * 25.4 / 72, 1), round(h_pt * 25.4 / 72, 1)]
    return {
        "bytes": len(raw), "pages": pages, "size_mm": size_mm,
        "size_ok": bool(size_mm) and abs(size_mm[0] - page_mm[0]) <= 1.0 and abs(size_mm[1] - page_mm[1]) <= 1.0,
        "font_objects": raw.count(b"/Font"), "text_operators": text_ops,
    }


def run_task(args, tools: dict, stage: Path) -> list[str]:
    ws_root = Path.cwd().resolve()
    brief_path = Path(args.brief).expanduser().resolve()
    brief = _load_json(brief_path, "brief")
    asset_uris = _resolve_logo(args, brief, brief_path.parent, ws_root)

    payload = {
        "mood": args.mood,
        "lang": args.lang,
        "formats": args.formats,
        "brief": _strip_local_paths(brief),
        "assets": {"slots": {"logo": "logo" in asset_uris}},
    }
    assembled = core.assemble_year_in_data_poster(payload)

    if args.dump_core_io:
        dump_dir = Path(args.dump_core_io).expanduser().resolve()
        dump_dir.mkdir(parents=True, exist_ok=True)
        (dump_dir / "core-input.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (dump_dir / "core-output.json").write_text(json.dumps(assembled, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if not assembled.get("ok"):
        lines = ["Year-in-Data Poster blocked by the figure checks; nothing was written:"]
        for err in assembled.get("errors") or []:
            lines.append("- [%s] %s" % (err.get("code"), err.get("message")))
        raise UserError("\n".join(lines))

    report: dict[str, Any] = {
        "skill": SKILL_NAME,
        "version": SKILL_VERSION,
        "meta": assembled["meta"],
        "audit": assembled["audit"],
        "warnings": assembled["warnings"],
        "check_rows": assembled["check_rows"],
        "files": [],
    }
    text_files = {
        "data-check.md": assembled["data_check_md"],
        "data-check.csv": assembled["data_check_csv"],
        "audit-report.md": assembled["audit_report_md"],
    }

    def write_texts() -> None:
        for name, text in text_files.items():
            (stage / name).write_text(text, encoding="utf-8", newline="\n")
        (stage / "audit-report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if args.preflight:
        report["files"] = sorted(text_files) + ["audit-report.json"]
        write_texts()
        return ["Preflight passed: %d rows checked, %d warning(s). No pages rendered." % (
            assembled["audit"]["rows_checked"], len(assembled["warnings"]))]

    plan: sk_fonts.FontPlan = tools["fonts"]
    fspecs = sk_browser.font_specs(plan, sample=FONT_SAMPLES.get(args.lang, "Aa0123456789"))
    written: list[str] = []
    rendered: dict[str, dict[str, Any]] = {}
    dom_cards: list[dict[str, Any]] = []
    issues: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="img270-html-", dir=str(stage.parent)) as html_tmp:
        tmp_dir = Path(html_tmp)
        browser = sk_browser.Browser(tools["browsers"], work_dir=tmp_dir, timeout=180, parallel=2)
        jobs = []
        for page in assembled["pages"]:
            try:
                bound = sk_assets.bind_asset_slots(page["body_html"], asset_uris, strict=True)
            except sk_assets.AssetBindingError as err:
                raise UserError("Asset slot binding failed on %s: %s" % (page["id"], err)) from err
            css = plan.css() + "\n" + page["css"]
            html = sk_browser.page_html(bound, css=css, lang=args.lang, fonts=fspecs, scripts=AUDIT_JS,
                                        title="Year in data - %s" % page["id"])
            html_path = tmp_dir / ("%s.html" % page["id"])
            html_path.write_text(html, encoding="utf-8")
            pdf_path = None
            if page.get("pdf") and not args.no_pdf:
                pdf_html = sk_browser.page_html(bound, css=css + "\n" + page["pdf"]["print_css"], lang=args.lang,
                                                fonts=fspecs, title="Year in data - A3")
                pdf_path = tmp_dir / ("%s-print.html" % page["id"])
                pdf_path.write_text(pdf_html, encoding="utf-8")
            jobs.append((page, html_path, pdf_path))

        reports = browser.map(lambda j: (j[0]["id"], browser.report(j[1], j[0]["width"], j[0]["height"])), jobs)
        for page_id, rep in reports:
            if not rep.get("ready"):
                issues.append({"card": page_id, "kind": "not-ready", "detail": rep.get("error", "fonts not ready")})
            for card in (rep.get("steps") or {}).get("cards") or []:
                dom_cards.append({k: v for k, v in card.items() if k != "issues"})
                for issue in card.get("issues") or []:
                    issues.append(dict(issue, card=page_id))
        if issues:
            raise CheckFailed("Layout verification failed; nothing was written: %s" % json.dumps(issues[:6], ensure_ascii=False))

        browser.map(lambda j: browser.screenshot(j[1], stage / j[0]["filename"], j[0]["width"], j[0]["height"],
                                                 scale=float(j[0]["scale"])), jobs)

        from PIL import Image  # noqa: PLC0415

        for page, _, pdf_page in jobs:
            out_png = stage / page["filename"]
            want = (page["pixels"][0], page["pixels"][1])
            with Image.open(out_png) as im:
                if im.size != want:
                    raise CheckFailed("Size mismatch on %s: %s, expected %s" % (page["filename"], im.size, want))
            written.append(page["filename"])
            rendered[page["filename"]] = {"width": want[0], "height": want[1], "bytes": out_png.stat().st_size}
            if pdf_page is not None:
                pdf_out = stage / page["pdf"]["filename"]
                info: dict[str, Any] = {}
                for budget in (15000, 40000):
                    browser.pdf(pdf_page, pdf_out, budget=budget)
                    info = inspect_pdf(pdf_out, page["pdf"]["page_mm"])
                    if info["pages"] == 1 and info["text_operators"] > 0:
                        break
                if info.get("pages") != 1 or not info.get("text_operators") or (info.get("size_mm") and not info["size_ok"]):
                    raise CheckFailed("PDF verification failed on %s: %s" % (page["pdf"]["filename"], info))
                written.append(page["pdf"]["filename"])
                rendered[page["pdf"]["filename"]] = info

    report["dom_audit"] = {"pages_checked": len(dom_cards), "issues": [], "pages": dom_cards}
    report["rendered_files"] = rendered
    report["files"] = written + sorted(text_files) + ["audit-report.json"]
    write_texts()
    meta = assembled["meta"]
    return [
        "Rendered %d page(s)%s + data-check.md, data-check.csv, audit-report.md and audit-report.json." % (
            len(assembled["pages"]), " and the A3 PDF" if "poster-a3.pdf" in written else ""),
        "Mood: %s, language: %s, rows checked: %d, warnings: %d. Check the dates and wording before you publish." % (
            meta["mood"], meta["lang"], assembled["audit"]["rows_checked"], len(assembled["warnings"])),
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
