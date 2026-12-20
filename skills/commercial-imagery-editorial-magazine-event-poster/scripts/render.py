"""Editorial Magazine Cultural Event Poster: formal entry point (IMG-172).

Order:
  1. --check-env              offline tool and font check (exit 2 on gaps)
  3. --brief ... --out ... 
                              tool check -> output folder check -> read brief
                              -> pure-core M4-HTML-SVG assembly -> safe data-asset-id binding
                              -> headline fit + DOM overflow / overlap / safe-zone audit
                              -> PNG surfaces + A3 PDF -> audit-report.json / audit-report.md
                              -> atomic commit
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
from core.styles import (  # noqa: E402
    SUPPORTED_COMPLIANCE,
    SUPPORTED_LANGS,
    SUPPORTED_MOODS,
    SUPPORTED_SURFACES,
    SUPPORTED_TREATMENTS,
)
import sk_assets  # noqa: E402
import sk_browser  # noqa: E402
import sk_env  # noqa: E402
import sk_fonts  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

SKILL_NAME = "commercial-imagery-editorial-magazine-event-poster"
SKILL_VERSION = "0.9.0"
REQUIREMENTS = ("pillow",)
A3_MM = (297.0, 420.0)
MM_TO_PX = 96.0 / 25.4
MM_TO_PT = 72.0 / 25.4

FIT_AUDIT_JS = r"""
(() => {
  const TIGHT = new Set(["title", "day", "month", "heading", "name", "deadline-time"]);
  const inkRects = el => {
    const out = [], walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    const tight = TIGHT.has(el.dataset.t || "");
    let node;
    while ((node = walk.nextNode())) {
      if (!node.textContent.trim()) continue;
      const fs = parseFloat(getComputedStyle(node.parentElement).fontSize) || 0;
      const r = document.createRange();
      r.selectNodeContents(node);
      for (const b of r.getClientRects()) {
        if (b.width < 0.5 || b.height < 0.5) continue;
        const cut = tight ? fs : 0;
        const low = el.dataset.t === "day" ? 0.33 : 0.12;
        out.push({left: b.left, right: b.right, top: b.top + cut * 0.28, bottom: b.bottom - cut * low});
      }
    }
    return out;
  };
  const hit = (a, b) =>
    Math.min(a.right, b.right) - Math.max(a.left, b.left) > 2 &&
    Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 2;

  const fit = async () => {
    const out = [];
    for (const card of document.querySelectorAll("[data-card]")) {
      const area = card.getBoundingClientRect();
      const note = {card: card.dataset.card, titleScale: 1, zones: {}};
      const title = card.querySelector('[data-fit="title"]');
      if (title) {
        const limit = +card.dataset.titleRight, floor = +card.dataset.titleMin;
        const zoneTop = title.getBoundingClientRect().top;
        let ts = parseFloat(card.style.getPropertyValue("--ts"));
        const start = ts;
        card.style.setProperty("--ti", "0px");
        for (let i = 0; i < 10; i++) {
          let right = 0, top = 1e9;
          for (const b of inkRects(title)) { right = Math.max(right, b.right - area.left); top = Math.min(top, b.top); }
          const wide = right > limit + 1, tall = top < zoneTop - 2;
          if ((!wide && !tall) || ts <= floor) break;
          const f = Math.max(0.86, wide ? (limit - 2) / right : 0.95);
          ts = Math.max(floor, Math.floor(ts * f));
          card.style.setProperty("--ts", ts + "px");
        }
        const last = title.querySelector(".em-l-last");
        if (last) {
          let lo = 1e9, hi = 0;
          for (const b of inkRects(last)) { lo = Math.min(lo, b.left - area.left); hi = Math.max(hi, b.right - area.left); }
          const width = hi - lo, edge = +card.dataset.photoX;
          const ti = Math.round(Math.max(0, Math.min(edge - lo - 0.42 * width, limit - hi)));
          card.style.setProperty("--ti", ti + "px");
          note.titleIndent = ti;
        }
        note.titleScale = Math.round(ts / start * 1000) / 1000;
        note.titlePx = ts;
      }
      for (const zone of card.querySelectorAll("[data-shrink]")) {
        const first = parseFloat(getComputedStyle(zone).getPropertyValue("--k")) || 1;
        let k = first;
        while (zone.scrollHeight > zone.clientHeight + 1 && k > first * 0.72) {
          k = Math.round((k - 0.03) * 100) / 100;
          zone.style.setProperty("--k", k);
        }
        note.zones[zone.dataset.zone || "zone"] = k;
      }
      out.push(note);
    }
    return out;
  };
  fit.skName = "fit";

  const audit = async () => {
    const cards = [];
    for (const card of document.querySelectorAll("[data-card]")) {
      const W = +card.dataset.w, H = +card.dataset.h;
      const area = card.getBoundingClientRect();
      const issues = [];
      const rel = b => ({left: b.left - area.left, top: b.top - area.top, right: b.right - area.left, bottom: b.bottom - area.top});
      const safeTop = card.dataset.safeTop ? +card.dataset.safeTop : null;
      const safeBottom = card.dataset.safeBottom ? +card.dataset.safeBottom : null;
      let minFont = 999;
      const texts = [...card.querySelectorAll("[data-t]")].map(el => ({el, id: el.dataset.t, rects: inkRects(el).map(rel)}));
      for (const x of texts) {
        if (!x.rects.length) continue;
        const fs = parseFloat(getComputedStyle(x.el).fontSize);
        minFont = Math.min(minFont, fs);
        if (fs < 16.5) issues.push({kind: "small-text", id: x.id, px: fs});
        const u = x.rects.reduce((a, b) => ({left: Math.min(a.left, b.left), top: Math.min(a.top, b.top),
          right: Math.max(a.right, b.right), bottom: Math.max(a.bottom, b.bottom)}));
        if (u.left < -2 || u.top < -2 || u.right > W + 2 || u.bottom > H + 2) {
          issues.push({kind: "outside-canvas", id: x.id, box: [u.left, u.top, u.right, u.bottom].map(Math.round)});
        }
        if (safeTop !== null && (u.top < safeTop - 1 || u.bottom > safeBottom + 1)) {
          issues.push({kind: "outside-safe-zone", id: x.id, box: [Math.round(u.top), Math.round(u.bottom)]});
        }
      }
      for (let i = 0; i < texts.length; i++) {
        for (let j = i + 1; j < texts.length; j++) {
          const a = texts[i], b = texts[j];
          if (a.el.contains(b.el) || b.el.contains(a.el)) continue;
          if (a.rects.some(r => b.rects.some(q => hit(r, q)))) issues.push({kind: "text-overlap", id: a.id, other: b.id});
        }
      }
      for (const zone of card.querySelectorAll("[data-zone]")) {
        const fixed = zone.style.height !== "";
        if (fixed && zone.scrollHeight > zone.clientHeight + 2) {
          issues.push({kind: "zone-overflow", id: zone.dataset.zone, need: zone.scrollHeight, have: zone.clientHeight});
        }
        const zb = rel(zone.getBoundingClientRect());
        if (zb.bottom > H + 1 || (safeBottom !== null && zb.bottom > safeBottom + 1)) {
          issues.push({kind: "zone-below-canvas", id: zone.dataset.zone, bottom: Math.round(zb.bottom)});
        }
      }
      const zones = [...card.querySelectorAll("[data-zone]")].map(z => ({id: z.dataset.zone, b: rel(z.getBoundingClientRect())}));
      for (let i = 0; i < zones.length; i++) {
        for (let j = i + 1; j < zones.length; j++) {
          if (hit(zones[i].b, zones[j].b)) issues.push({kind: "zone-overlap", id: zones[i].id, other: zones[j].id});
        }
      }
      for (const img of card.querySelectorAll("img")) {
        if (!(img.complete && img.naturalWidth > 0)) issues.push({kind: "image-not-loaded", id: img.dataset.assetId || ""});
      }
      cards.push({card: card.dataset.card, width: W, height: H, issues, minFontPx: Math.round(minFont * 10) / 10,
        wordBreak: getComputedStyle(document.body).wordBreak, lineBreak: getComputedStyle(document.body).lineBreak});
    }
    return cards;
  };
  audit.skName = "cards";
  window.skSteps.push(fit);
  window.skSteps.push(audit);
})();
"""


class UserError(Exception):
    """Actionable brief, path, rights or guard problem."""


class CheckFailed(Exception):
    """Rendered layout, safe-zone, PDF page or pixel-size check failed."""


def font_needs_for(lang: str) -> list:
    needs = [
        sk_fonts.FontNeed("em-disp", "DM Serif Display", (400,),
                          "High-contrast serif headlines and large numerals",
                          "fonts.google.com/specimen/DM+Serif+Display"),
        sk_fonts.FontNeed("em-dispi", "DM Serif Display", (400,),
                          "Italic headline emphasis, subtitles and pull quotes",
                          "fonts.google.com/specimen/DM+Serif+Display", italic=True),
        sk_fonts.FontNeed("em-text", "Newsreader", (400, 600),
                          "Narrow-column body text and fact values",
                          "fonts.google.com/specimen/Newsreader", alternates=("Newsreader 16pt", "Newsreader 14pt")),
        sk_fonts.FontNeed("em-sans", "Instrument Sans", (500, 600),
                          "Small capital labels, links and credits",
                          "fonts.google.com/specimen/Instrument+Sans"),
    ]
    cjk = {
        "zh": ("Noto Serif SC", "Noto Sans SC", "Simplified Chinese"),
        "ja": ("Noto Serif JP", "Noto Sans JP", "Japanese"),
        "ko": ("Noto Serif KR", "Noto Sans KR", "Korean"),
    }.get(lang)
    if cjk:
        serif, sans, name = cjk
        needs.append(sk_fonts.FontNeed("em-cjk-serif", serif, (400, 600, 900),
                                       "%s headlines and body text" % name,
                                       "fonts.google.com/noto/specimen/" + serif.replace(" ", "+")))
        needs.append(sk_fonts.FontNeed("em-cjk-sans", sans, (500, 600),
                                       "%s labels and credits" % name,
                                       "fonts.google.com/noto/specimen/" + sans.replace(" ", "+")))
    return needs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Editorial Magazine Cultural Event Poster (IMG-172): A3 poster (PNG + PDF), 3:4 poster, 9:16 story, "
            "1:1 square, 16:9 banner, one card per speaker, programme card, registration deadline reminder, "
            "audit-report.json and audit-report.md."
        )
    )
    parser.add_argument("--check-env", action="store_true", help="check local tools and fonts only (offline local check)")
    parser.add_argument("--browser", help="path to Chrome or Edge if not detected automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with SIL OFL font files (repeatable)")
    parser.add_argument("--brief", help="event brief JSON file (local brief JSON file)")
    parser.add_argument("--out", help="new or empty output directory")
    parser.add_argument("--mood", default="ink-paper", choices=list(SUPPORTED_MOODS),
                        help="ink-paper (default), midnight-press or olive-review")
    parser.add_argument("--lang", default="en", choices=list(SUPPORTED_LANGS), help="en (default), zh, ja or ko")
    parser.add_argument("--surfaces", default="all", choices=list(SUPPORTED_SURFACES),
                        help="all (default), posters (A3 + 3:4), social (9:16 + 1:1 + 16:9) or cards")
    parser.add_argument("--photo-treatment", default="auto", choices=list(SUPPORTED_TREATMENTS),
                        help="auto (mood default), original, mono or duotone")
    parser.add_argument("--hero", help="hero photograph inside the workspace (needs hero.rights_confirmed=true)")
    parser.add_argument("--logo", help="organiser logo inside the workspace (needs organizer.logo_rights_confirmed=true)")
    parser.add_argument("--compliance-mode", default="strict", choices=list(SUPPORTED_COMPLIANCE),
                        help="exclusionary-wording check: strict (default, stops) or warn (reports)")
    parser.add_argument("--preflight", action="store_true", help="run every guard and write the audit files without rendering")
    parser.add_argument("--dump-core-io", help="optional folder for the pure-core input and output JSON")
    return parser


def check_environment(args) -> tuple:
    """Offline tool and font check: reads no brief or image, sends nothing."""
    tools: dict = {}
    gaps: list = []
    browser, browsers, detail = sk_env.find_working_browser(args.browser)
    tools["browsers"] = browsers
    gaps += sk_env.browser_gap(browser, "renders the posters, cards and the A3 PDF locally", detail=detail)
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


def _resolve_assets(args, brief: dict, brief_dir: Path, ws_root: Path) -> tuple:
    """Validate optional hero and logo paths inside the workspace; return data URIs and slot facts."""
    from PIL import Image  # noqa: PLC0415

    roots = [ws_root.resolve(), brief_dir.resolve()]
    uris: dict = {}
    slots: dict = {"hero": {"present": False}, "logo": {"present": False}}
    hero = brief.get("hero") if isinstance(brief.get("hero"), dict) else {}
    organizer = brief.get("organizer") if isinstance(brief.get("organizer"), dict) else {}
    wanted = (("hero", args.hero, hero.get("path")), ("logo", args.logo, organizer.get("logo_path")))
    for slot, cli_value, brief_value in wanted:
        raw = cli_value or brief_value
        if not raw or not str(raw).strip():
            continue
        candidate = Path(str(raw).strip()).expanduser()
        if not candidate.is_absolute():
            candidate = (ws_root / candidate) if cli_value else (brief_dir / candidate)
        try:
            resolved = sk_assets.validate_workspace_path(candidate, roots)
            if slot == "hero":
                with Image.open(resolved) as im:
                    tiny = im.convert("L").resize((48, 48))
                    luma = int(round(sum(tiny.tobytes()) / float(48 * 48)))
                    slots[slot] = {"present": True, "width": int(im.width), "height": int(im.height), "luma": max(1, luma)}
                uris["hero"] = sk_assets.encode_image_data_uri(resolved, roots, max_width=1800, max_height=1800, jpeg_quality=88)
                uris["hero@print"] = sk_assets.encode_image_data_uri(resolved, roots, max_width=2800, max_height=2800, jpeg_quality=90)
            else:
                slots[slot] = {"present": True}
                uris["logo"] = sk_assets.encode_image_data_uri(resolved, roots, max_width=600, max_height=600)
        except sk_assets.AssetBindingError as err:
            raise UserError("Invalid local image for `%s`: %s" % (slot, err)) from err
        except OSError as err:
            raise UserError("Could not open the `%s` image: %s" % (slot, err)) from err
    return uris, {"slots": slots}


def _strip_local_paths(brief: dict) -> dict:
    cleaned = dict(brief)
    if isinstance(cleaned.get("hero"), dict):
        cleaned["hero"] = {k: v for k, v in cleaned["hero"].items() if k != "path"}
    if isinstance(cleaned.get("organizer"), dict):
        cleaned["organizer"] = {k: v for k, v in cleaned["organizer"].items() if k != "logo_path"}
    return cleaned


def _pdf_facts(path: Path) -> dict:
    raw = path.read_bytes()
    pages = len(re.findall(rb"/Type\s*/Page(?![s\w])", raw))
    box = re.search(rb"/MediaBox\s*\[\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*\]", raw)
    size = [round(float(box.group(3)) - float(box.group(1)), 1), round(float(box.group(4)) - float(box.group(2)), 1)] if box else None
    return {"pages": pages, "media_box_pt": size, "bytes": len(raw)}


def _write_reports(stage: Path, report: dict, audit_md: str) -> None:
    (stage / "audit-report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (stage / "audit-report.md").write_text(audit_md, encoding="utf-8")


def run_task(args, tools: dict, stage: Path) -> tuple:
    ws_root = Path.cwd().resolve()
    brief_path = Path(args.brief).expanduser().resolve()
    brief = _load_json(brief_path, "brief")
    uris, asset_flags = _resolve_assets(args, brief, brief_path.parent, ws_root)

    payload = {
        "lang": args.lang, "mood": args.mood, "surfaces": args.surfaces,
        "photo_treatment": args.photo_treatment, "compliance_mode": args.compliance_mode,
        "brief": _strip_local_paths(brief), "assets": asset_flags,
    }
    assembled = core.assemble_event_poster_kit(payload)

    if args.dump_core_io:
        dump_dir = Path(args.dump_core_io).expanduser().resolve()
        dump_dir.mkdir(parents=True, exist_ok=True)
        (dump_dir / "core-input.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (dump_dir / "core-output.json").write_text(json.dumps(assembled, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if not assembled.get("ok"):
        lines = ["The event kit was not generated. Fix the brief and run again:"]
        for err in assembled.get("errors") or []:
            lines.append("- [%s] %s: %s" % (err.get("code"), err.get("field"), err.get("message")))
        raise UserError("\n".join(lines))

    report: dict = {
        "skill": SKILL_NAME, "version": SKILL_VERSION, "meta": assembled["meta"], "facts": assembled["facts"],
        "audit": assembled["audit"], "warnings": assembled["warnings"], "files": [],
    }
    if args.preflight:
        report["files"] = ["audit-report.json", "audit-report.md"]
        _write_reports(stage, report, assembled["audit_md"])
        return 0, ["Preflight PASS: every guard passed; wrote audit-report.json and audit-report.md (nothing rendered)."]

    plan = tools["fonts"]
    css = plan.css() + "\n" + assembled["common_css"]
    fspecs = sk_browser.font_specs(plan, sample="Aa0123456789")
    cards = []
    for card in assembled["cards"]:
        local = {"logo": uris["logo"]} if "logo" in uris else {}
        if "hero" in uris:
            local["hero"] = uris["hero@print"] if card.get("pdf") else uris["hero"]
        try:
            bound = sk_assets.bind_asset_slots(card["body_html"], local, strict=True)
        except sk_assets.AssetBindingError as err:
            raise UserError("Image slot binding failed on %s: %s" % (card["id"], err)) from err
        cards.append(dict(card, bound_html=bound))

    from PIL import Image  # noqa: PLC0415

    rendered: dict = {}
    fit_notes: dict = {}
    font_floor = None
    with tempfile.TemporaryDirectory(prefix="img172-html-", dir=str(stage.parent)) as html_tmp:
        tmp_dir = Path(html_tmp)
        browser = sk_browser.Browser(tools["browsers"], work_dir=tmp_dir, timeout=120, parallel=3)
        jobs = []
        for card in cards:
            page = tmp_dir / ("%s.html" % card["id"])
            page.write_text(sk_browser.page_html(card["bound_html"], css=css, lang=args.lang, fonts=fspecs,
                                                 scripts=FIT_AUDIT_JS, title=card["id"]), encoding="utf-8")
            jobs.append((card, page))

        issues: list = []
        for card, rep in browser.map(lambda job: (job[0], browser.report(job[1], job[0]["width"], job[0]["height"])), jobs):
            if not rep.get("ready"):
                issues.append({"card": card["id"], "kind": "not-ready", "detail": str(rep.get("error", "fonts or layout not ready"))[:200]})
                continue
            steps = rep.get("steps") or {}
            for note in steps.get("fit") or []:
                fit_notes[note.get("card")] = {"title_scale": note.get("titleScale"), "zones": note.get("zones")}
            for item in steps.get("cards") or []:
                if type(item.get("minFontPx")) in (int, float) and item["minFontPx"] < 900:
                    font_floor = item["minFontPx"] if font_floor is None else min(font_floor, item["minFontPx"])
                if args.lang == "ko" and item.get("wordBreak") != "keep-all":
                    issues.append({"card": card["id"], "kind": "keep-all-missing"})
                for issue in item.get("issues") or []:
                    issues.append(dict(issue, card=card["id"]))
        if issues:
            raise CheckFailed("Layout check failed; shorten the named fields or pick fewer programme rows: %s"
                              % json.dumps(issues[:8], ensure_ascii=False))

        browser.map(lambda job: browser.screenshot(job[1], stage / job[0]["filename"], job[0]["width"],
                                                   job[0]["height"], scale=float(job[0]["scale"])), jobs)
        for card, _page in jobs:
            out_png = stage / card["filename"]
            want = (card["width"] * card["scale"], card["height"] * card["scale"])
            with Image.open(out_png) as im:
                if im.size != want:
                    raise CheckFailed("Pixel size mismatch on %s: %s, expected %s" % (card["filename"], im.size, want))
            rendered[card["filename"]] = {"width": want[0], "height": want[1], "bytes": out_png.stat().st_size}
            report["files"].append(card["filename"])

        for card, _page in jobs:
            pdf = card.get("pdf")
            if not pdf:
                continue
            page_w, page_h = pdf["page_mm"]
            ratio = (page_w * MM_TO_PX) / float(card["width"])
            print_css = ("@page{size:%smm %smm;margin:0}html,body{width:%smm;height:%smm;overflow:hidden}"
                         ".em-print{width:%dpx;height:%dpx;transform:scale(%.6f);transform-origin:0 0}"
                         "*{-webkit-print-color-adjust:exact;print-color-adjust:exact}"
                         % (page_w, page_h, page_w, page_h, card["width"], card["height"], ratio))
            pdf_page = tmp_dir / ("%s-print.html" % card["id"])
            pdf_page.write_text(sk_browser.page_html('<div class="em-print">%s</div>' % card["bound_html"],
                                                     css=css + "\n" + print_css, lang=args.lang, fonts=fspecs,
                                                     scripts=FIT_AUDIT_JS, title=card["id"]), encoding="utf-8")
            out_pdf = stage / pdf["filename"]
            browser.pdf(pdf_page, out_pdf)
            facts = _pdf_facts(out_pdf)
            want_pt = [round(page_w * MM_TO_PT, 1), round(page_h * MM_TO_PT, 1)]
            box = facts["media_box_pt"]
            if facts["pages"] != 1 or not box or abs(box[0] - want_pt[0]) > 1.5 or abs(box[1] - want_pt[1]) > 1.5:
                raise CheckFailed("PDF check failed on %s: %s, expected 1 page of %s pt" % (pdf["filename"], facts, want_pt))
            rendered[pdf["filename"]] = dict(facts, page_mm=[page_w, page_h])
            report["files"].append(pdf["filename"])

    report["files"] += ["audit-report.json", "audit-report.md"]
    report["dom_audit"] = {"cards_checked": len(cards), "issues": [], "fit": fit_notes, "min_font_px": font_floor}
    report["rendered_files"] = rendered
    _write_reports(stage, report, assembled["audit_md"])

    meta = assembled["meta"]
    pngs = sum(1 for name in rendered if name.endswith(".png"))
    pdfs = sum(1 for name in rendered if name.endswith(".pdf"))
    return 0, [
        "Rendered the event kit: %d PNG + %d PDF, plus audit-report.json and audit-report.md." % (pngs, pdfs),
        "Mood: %s, language: %s, photo: %s, notes: %d. Check the facts once more, then post and print the files yourself."
        % (meta["mood"], args.lang, meta["photo_treatment"], len(assembled["warnings"])),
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
            rc, summary = run_task(args, tools, stage.path)
            if rc != 0:
                raise UserError("\n".join(summary))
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
