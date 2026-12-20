"""Chalkboard Mechanism Explainer Cards (SOC-170): multi-ratio hand-drawn chalkboard mechanism decks.

Execution order:
    --check-env              offline tool & font check, no brief, runs 100% locally offline, exit 2 on gaps
    <brief> --out DIR 
                             tool check, output folder check, read the brief is opened,
                             pure-function assembly, safe local logo slot binding, headless PNG render
                             + DOM/SVG verification in an atomic staging folder.

Exit codes: 0 done, 1 layout/contrast/DOM audit failed (nothing written), 2 input/tool/policy problem.
"""

from __future__ import annotations

import argparse
import html as html_lib
import json
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _core_assembly import (  # noqa: E402
    MechanismValidationError,
    RATIO_SPECS,
    SUPPORTED_LANGS,
    SUPPORTED_RATIOS,
    THEME_NAMES,
    assemble_chalkboard_mechanism,
)
from _skill_environment import check_environment as framework_check  # noqa: E402
import sk_assets  # noqa: E402
import sk_browser  # noqa: E402
import sk_env  # noqa: E402
import sk_fonts  # noqa: E402
import sk_layout  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

SKILL_NAME = "social-content-chalkboard-mechanism-cards"
SKILL_VERSION = "0.9.0"
ASSETS = Path(__file__).resolve().parents[1] / "assets"
REQUIREMENTS = ("pillow",)

AUDIT_JS = r"""
(() => {
  const noStart = /[、。，．・：；？！）」』】〕〉》’”\u3001\u3002\uFF0C\uFF0E\uFF1A\uFF1B\uFF1F\uFF01]/;
  const punct = /[\s、。，．・：；？！）」』】〕〉》’”!,.:;?)\]}…]/;
  const cjk = /[\u2E80-\u9FFF\uAC00-\uD7AF\uF900-\uFAFF]/;
  const textRects = el => {
    const out = [], walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walk.nextNode())) {
      if (!node.textContent.trim()) continue;
      const r = document.createRange(); r.selectNodeContents(node);
      for (const b of r.getClientRects()) if (b.width > 0.5 && b.height > 0.5) out.push(b);
    }
    return out;
  };
  const inspectRows = el => {
    const rows = new Map(), walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walk.nextNode())) {
      for (let i = 0; i < node.length; i++) {
        const ch = node.textContent[i];
        if (/^\s$/.test(ch)) continue;
        const r = document.createRange(); r.setStart(node, i); r.setEnd(node, i + 1);
        const b = r.getBoundingClientRect();
        if (b.height < 0.5) continue;
        const key = [...rows.keys()].find(k => Math.abs(k - b.top) < b.height * 0.5);
        if (key === undefined) rows.set(b.top, [ch]); else rows.get(key).push(ch);
      }
    }
    const keys = [...rows.keys()].sort((a, b) => a - b);
    const ordered = keys.map(k => rows.get(k));
    let kinsoku = false;
    for (let i = 1; i < ordered.length; i++) {
      if (ordered[i].length && noStart.test(ordered[i][0])) kinsoku = true;
    }
    let orphan = false;
    if (ordered.length >= 2) {
      const last = ordered[ordered.length - 1].filter(ch => !punct.test(ch));
      if (last.length === 1 && cjk.test(last[0])) orphan = true;
    }
    return {orphan, kinsoku};
  };
  const hit = (a, b) => Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1.5
    && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1.5;
  const audit = async () => {
    const cards = [];
    for (const card of document.querySelectorAll("[data-card]")) {
      const W = +card.dataset.w, H = +card.dataset.h;
      const area = card.getBoundingClientRect();
      const safe = card.dataset.safe.split(" ").map(Number);
      const minpx = +(card.dataset.minpx || 0);
      const issues = [], boxes = {}, lines = {};
      const rel = b => ({
        left: b.left - area.left,
        top: b.top - area.top,
        right: b.right - area.left,
        bottom: b.bottom - area.top
      });
      const texts = [...card.querySelectorAll("[data-t]")].map(el => ({
        el, id: el.dataset.t, rects: textRects(el).map(rel)
      }));
      for (const x of texts) {
        if (!x.rects.length) continue;
        const u = x.rects.reduce((a, b) => ({
          left: Math.min(a.left, b.left), top: Math.min(a.top, b.top),
          right: Math.max(a.right, b.right), bottom: Math.max(a.bottom, b.bottom)
        }));
        boxes[x.id] = [u.left, u.top, u.right, u.bottom].map(v => Math.round(v));
        if (u.left < -1 || u.top < -1 || u.right > W + 1 || u.bottom > H + 1)
          issues.push({kind: "outside-canvas", id: x.id});
        else if (u.left < safe[3] - 4 || u.top < safe[0] - 4 || u.right > W - safe[1] + 4 || u.bottom > H - safe[2] + 4)
          issues.push({kind: "outside-safe-area", id: x.id});
        if (x.el.scrollWidth > x.el.clientWidth + 3 || x.el.scrollHeight > x.el.clientHeight + 3) {
          if (getComputedStyle(x.el).overflow !== "visible" || x.el.hasAttribute("data-fit"))
            issues.push({kind: "clipped", id: x.id});
        }
        if (minpx) {
          const walk = document.createTreeWalker(x.el, NodeFilter.SHOW_TEXT);
          let node, small = false;
          while ((node = walk.nextNode())) {
            if (node.textContent.trim() && parseFloat(getComputedStyle(node.parentElement).fontSize) < minpx - 0.5)
              small = true;
          }
          if (small) issues.push({kind: "text-below-minimum", id: x.id});
        }
        if (x.el.hasAttribute("data-fit") && cjk.test(x.el.textContent)) {
          const rowInfo = inspectRows(x.el);
          if (rowInfo.orphan) issues.push({kind: "orphan-last-line", id: x.id});
          if (rowInfo.kinsoku) issues.push({kind: "kinsoku-line-start", id: x.id});
        }
        if (x.el.hasAttribute("data-fit")) lines[x.id] = window.skLineCount(x.el);
      }
      for (let i = 0; i < texts.length; i++) {
        for (let j = i + 1; j < texts.length; j++) {
          const a = texts[i], b = texts[j];
          if (a.el.contains(b.el) || b.el.contains(a.el)) continue;
          if (a.rects.some(r => b.rects.some(q => hit(r, q))))
            issues.push({kind: "text-overlap", id: a.id, other: b.id});
        }
      }
      const svgParts = [...card.querySelectorAll("[data-svg-part]")].map(el => ({
        id: el.dataset.svgPart,
        name: el.dataset.partName,
        box: rel(el.getBoundingClientRect())
      }));
      const svgEdges = [...card.querySelectorAll("[data-svg-edge]")].map(el => ({
        code: el.dataset.svgEdge,
        from: el.dataset.edgeFrom,
        to: el.dataset.edgeTo,
        kind: el.dataset.edgeKind,
        label: el.dataset.edgeLabel
      }));
      for (const sp of svgParts) {
        if (sp.box.left < -1 || sp.box.top < -1 || sp.box.right > W + 1 || sp.box.bottom > H + 1)
          issues.push({kind: "svg-part-outside", id: sp.id});
      }
      cards.push({
        card: card.dataset.card,
        issues,
        boxes,
        lines,
        svgPartCount: svgParts.length,
        svgEdgeCount: svgEdges.length,
        svgPartIds: svgParts.map(p => p.id),
        svgEdges
      });
    }
    return cards;
  };
  audit.skName = "cards";
  window.skSteps.push(audit);
})();
"""


class UserError(Exception):
    """Input, policy, validation, or tool error the user can fix (exit 2)."""


class CheckFailed(Exception):
    """Layout, contrast, or DOM/SVG audit failed; nothing published (exit 1)."""


def load_style_config() -> dict[str, Any]:
    return json.loads((ASSETS / "styles" / "chalkboard-themes.json").read_text(encoding="utf-8"))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate Chalkboard Mechanism Explainer Cards across 16:9, 3:4, 4:5, and 1:1 with causal audit and sources."
    )
    parser.add_argument("--check-env", action="store_true", help="check local tools and fonts offline (offline local check)")
    parser.add_argument("--check-brief", action="store_true", help="validate brief and mechanism integrity without rendering PNGs")
    parser.add_argument("--browser", help="path to Chrome or Edge if not found automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with font files (repeatable)")
    parser.add_argument("brief", nargs="?", help="brief JSON file (local brief JSON file)")
    parser.add_argument("--out", help="new or empty output folder")
    parser.add_argument("--language", "--lang", dest="language", default="en",
                        help="comma list of languages whose fonts are checked (en, zh, ja, ko; default en)")
    parser.add_argument("--theme", choices=THEME_NAMES, default=None,
                        help="chalkboard theme override (classic-slate, charcoal-studio, midnight-lecture)")
    parser.add_argument("--ratios", default=None,
                        help="comma list of 16x9, 3x4, 4x5, 1x1 (default all four)")
    return parser


def language_list(text: str) -> list[str]:
    langs = [x.strip().lower() for x in str(text or "").split(",") if x.strip()]
    bad = [x for x in langs if x not in SUPPORTED_LANGS]
    if bad or not langs:
        raise UserError(f"--language takes {', '.join(SUPPORTED_LANGS)} (comma list); got {text!r}.")
    return list(dict.fromkeys(langs))


def ratio_list(text: str | None) -> list[str] | None:
    if not text:
        return None
    ratios = [x.strip().lower() for x in str(text).split(",") if x.strip()]
    bad = [x for x in ratios if x not in SUPPORTED_RATIOS]
    if bad or not ratios:
        raise UserError(f"--ratios takes {', '.join(SUPPORTED_RATIOS)} (comma list); got {text!r}.")
    return list(dict.fromkeys(ratios))


def font_needs(languages: list[str]) -> list[sk_fonts.FontNeed]:
    fonts = load_style_config()["fonts"]
    keys = ["chalk-head", "chalk-body", "chalk-mono"]
    for lang in languages:
        if lang != "en":
            keys.append(f"{lang}-sans")
    needs = []
    for key in dict.fromkeys(keys):
        spec = fonts[key]
        needs.append(
            sk_fonts.FontNeed(
                key,
                spec["family"],
                tuple(spec["weights"]),
                spec["purpose"],
                spec["download"],
                tuple(spec.get("alternates", ())),
                tuple(spec.get("hints", ())),
                bool(spec.get("italic")),
            )
        )
    return needs


def check_environment(args) -> tuple[int, dict[str, Any]]:
    """Offline tool and font check: reads no brief and contacts no server."""
    tools: dict[str, Any] = {}
    gaps: list = []
    best, candidates, _ = sk_env.find_working_browser(args.browser)
    tools["browser"] = best
    tools["browsers"] = candidates
    gaps += sk_env.browser_gap(best, "renders Chalkboard Mechanism Explainer Card PNGs")
    try:
        languages = language_list(args.language)
    except UserError as error:
        console(str(error), err=True)
        return 2, tools
    plan = sk_fonts.resolve(font_needs(languages), args.fonts_dir)
    tools["fonts"] = plan
    tools["languages"] = languages
    gaps += plan.missing
    code = framework_check(list(REQUIREMENTS), extra_missing=gaps)
    return code, tools


def _wrap_card_section(
    inner_html: str,
    chalk_tray_svg: str,
    card_id: str,
    card_class: str,
    ratio: str,
    spec: dict[str, Any],
) -> str:
    safe = " ".join(str(v) for v in spec["safe"])
    return (
        f'<section class="board-card ratio-{ratio} {card_class}" data-card="{card_id}" '
        f'data-w="{spec["width"]}" data-h="{spec["height"]}" data-safe="{safe}" data-minpx="14">'
        f'<div class="board-frame">'
        f'<div class="board-surface">{inner_html}</div>'
        f'{chalk_tray_svg}'
        f'</div>'
        f'</section>'
    )


def _build_review_html(assembled: dict[str, Any], rendered_files: dict[str, list[str]]) -> str:
    title = html_lib.escape(str(assembled["audit"]["step"]), quote=True)
    sections = []
    for ratio in assembled["ratios"]:
        imgs = []
        for rel in rendered_files[ratio]:
            esc_rel = html_lib.escape(rel, quote=True)
            imgs.append(
                f'<figure><img src="{esc_rel}" alt="{esc_rel}" /><figcaption>{esc_rel}</figcaption></figure>'
            )
        sections.append(f'<section><h2>{html_lib.escape(ratio)}</h2><div class="grid">{"".join(imgs)}</div></section>')
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        f"<title>Chalkboard Mechanism Review — {title}</title>"
        "<style>"
        "body{font-family:system-ui,sans-serif;background:#111815;color:#f3f1e8;margin:0;padding:24px}"
        "h1{font-size:24px;margin:0 0 8px}p.meta{color:#b8c7be;margin:0 0 24px}"
        "h2{font-size:18px;margin:28px 0 12px;color:#ffe07d;border-bottom:1px dashed #355548;padding-bottom:6px}"
        ".grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:16px}"
        "figure{margin:0;background:#182b23;border:1px solid #355548;border-radius:10px;padding:10px}"
        "img{width:100%;height:auto;display:block;border-radius:6px}"
        "figcaption{font-family:monospace;font-size:12px;color:#d6dcd8;margin-top:8px}"
        "</style></head><body>"
        f"<h1>Chalkboard Mechanism Explainer Cards — Review Sheet</h1>"
        f"<p class='meta'>Theme: {html_lib.escape(assembled['theme'])} · "
        f"Parts: {len(assembled['audit']['components'])} · "
        f"Edges: {len(assembled['audit']['edges'])} · "
        f"Ratios: {', '.join(assembled['ratios'])}</p>"
        f"{''.join(sections)}</body></html>"
    )


def _bind_assets(html_fragment: str, asset_uris: dict[str, str]) -> str:
    slots = sk_assets.extract_asset_slots(html_fragment)
    if not slots:
        return html_fragment
    return sk_assets.bind_asset_slots(html_fragment, asset_uris, strict=True)


def run_generation(args, tools: dict[str, Any]) -> int:
    brief_path = Path(args.brief)
    if not brief_path.is_file():
        raise UserError(f"Brief file not found: {brief_path}")
    try:
        raw_brief = json.loads(brief_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise UserError(f"Could not read brief JSON ({brief_path.name}): {exc}") from None
    if not isinstance(raw_brief, dict):
        raise UserError("Brief JSON root must be an object.")

    payload = dict(raw_brief)
    if args.theme:
        payload["theme"] = args.theme
    cli_ratios = ratio_list(args.ratios)
    if cli_ratios:
        payload["ratios"] = cli_ratios

    # Optional local brand logo: resolve strictly inside workspace roots via sk_assets
    asset_uris: dict[str, str] = {}
    logo_val = payload.pop("logo", None)
    if logo_val:
        roots = [Path.cwd().resolve(), brief_path.resolve().parent]
        candidate = Path(str(logo_val))
        if not candidate.is_absolute():
            candidate = (brief_path.resolve().parent / candidate)
        try:
            asset_uris["brand_logo"] = sk_assets.encode_image_data_uri(
                candidate, roots, max_width=480, max_height=240
            )
        except sk_assets.AssetBindingError as exc:
            raise UserError(f"Logo asset rejected: {exc}") from None
        payload["has_logo"] = True
    else:
        payload["has_logo"] = False

    # Ensure required language fonts exist if brief lang differs from --language
    brief_lang = str(payload.get("lang") or "en").strip().lower()
    if brief_lang in SUPPORTED_LANGS and brief_lang not in tools["languages"]:
        merged_langs = list(dict.fromkeys(tools["languages"] + [brief_lang]))
        plan = sk_fonts.resolve(font_needs(merged_langs), args.fonts_dir)
        if plan.missing:
            code = framework_check(list(REQUIREMENTS), extra_missing=plan.missing)
            return code
        tools["fonts"] = plan
        tools["languages"] = merged_langs

    # Pure M4-HTML-SVG assembly step (Local deterministic assembly)
    try:
        assembled = assemble_chalkboard_mechanism(payload)
    except MechanismValidationError as exc:
        raise UserError(f"[{exc.code}] {exc}") from None

    if args.check_brief:
        summary = {
            "ok": True,
            "theme": assembled["theme"],
            "lang": assembled["lang"],
            "ratios": assembled["ratios"],
            "cards_per_ratio": assembled["cards_per_ratio"],
            "parts": len(assembled["audit"]["components"]),
            "edges": len(assembled["audit"]["edges"]),
            "min_contrast": assembled["audit"]["contrast"]["min_ratio"],
            "all_verified": assembled["audit"]["all_verified"],
        }
        console(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    out_dir = Path(args.out)
    font_plan: sk_fonts.FontPlan = tools["fonts"]
    shared_css = font_plan.css() + "\n" + assembled["shared_css"]
    tray_svg = assembled["chalk_tray_svg"]

    rendered_files: dict[str, list[str]] = {r: [] for r in assembled["ratios"]}
    dom_audits: list[dict[str, Any]] = []
    all_issues: list[dict[str, Any]] = []

    with Staging(out_dir) as stage:
        stage_dir = stage.path
        assert stage_dir is not None
        render_tmp = stage_dir / "_render_tmp"
        chrome_dir = render_tmp / "chrome"
        chrome_dir.mkdir(parents=True, exist_ok=True)
        browser = sk_browser.Browser(
            tools["browsers"] or tools["browser"],
            work_dir=chrome_dir,
            parallel=1,
        )
        expected_part_ids = [c["id"] for c in assembled["audit"]["components"]]
        expected_edges = [(e["from"], e["to"], e["label"], e["kind"]) for e in assembled["audit"]["edges"]]

        for ratio in assembled["ratios"]:
            spec = assembled["ratio_specs"][ratio]
            rdir = stage_dir / ratio
            rdir.mkdir(parents=True, exist_ok=True)

            # Expand deduplicated card sequence for this ratio
            card_specs = [assembled["overview_by_ratio"][ratio]] + list(assembled["step_cards"]) + [assembled["recap_card"]]
            bound_sections: list[str] = []
            for card in card_specs:
                section_html = _wrap_card_section(
                    card["inner_html"],
                    tray_svg,
                    card["id"],
                    card["card_class"],
                    ratio,
                    spec,
                )
                try:
                    bound_html = _bind_assets(section_html, asset_uris)
                except sk_assets.AssetBindingError as exc:
                    raise UserError(f"Asset slot binding failed: {exc}") from None
                bound_sections.append(bound_html)

                page = sk_browser.page_html(
                    bound_html,
                    css=shared_css,
                    lang=assembled["lang"],
                    fonts=sk_browser.font_specs(font_plan),
                    scripts=sk_layout.FIT_JS,
                )
                html_path = render_tmp / f"{ratio}-{card['id']}.html"
                html_path.write_text(page, encoding="utf-8")
                png_path = rdir / card["filename"]

                try:
                    browser.screenshot(html_path, png_path, spec["width"], spec["height"])
                except sk_browser.BrowserError as exc:
                    raise UserError(f"Headless browser render failed for {ratio}/{card['filename']}: {exc}") from None
                rendered_files[ratio].append(f"{ratio}/{card['filename']}")

            # Batch DOM & SVG audit across all cards of this ratio in one Chromium pass
            audit_page = sk_browser.page_html(
                "\n".join(bound_sections),
                css=shared_css,
                lang=assembled["lang"],
                fonts=sk_browser.font_specs(font_plan),
                scripts=sk_layout.FIT_JS + "\n" + AUDIT_JS,
            )
            audit_html_path = render_tmp / f"{ratio}-audit.html"
            audit_html_path.write_text(audit_page, encoding="utf-8")
            try:
                report = browser.report(audit_html_path, spec["width"], spec["height"])
            except sk_browser.BrowserError as exc:
                raise UserError(f"Headless browser audit failed for {ratio}: {exc}") from None

            card_reports = (report.get("steps") or {}).get("cards") or []
            if len(card_reports) != len(card_specs):
                raise CheckFailed(f"Incomplete DOM audit report for {ratio}: expected {len(card_specs)}, got {len(card_reports)}.")
            for card, cr in zip(card_specs, card_reports):
                dom_entry = {
                    "ratio": ratio,
                    "card": card["id"],
                    "file": f"{ratio}/{card['filename']}",
                    "size": [spec["width"], spec["height"]],
                    "issues": cr.get("issues") or [],
                    "svgPartCount": cr.get("svgPartCount", 0),
                    "svgEdgeCount": cr.get("svgEdgeCount", 0),
                }
                if card["kind"] == "overview":
                    got_parts = cr.get("svgPartIds") or []
                    got_edges = [
                        (e.get("from"), e.get("to"), e.get("label"), e.get("kind"))
                        for e in (cr.get("svgEdges") or [])
                    ]
                    if got_parts != expected_part_ids:
                        dom_entry["issues"].append({"kind": "svg-parts-mismatch", "expected": expected_part_ids, "got": got_parts})
                    if got_edges != expected_edges:
                        dom_entry["issues"].append({"kind": "svg-edges-mismatch", "expected": len(expected_edges), "got": len(got_edges)})
                if dom_entry["issues"]:
                    all_issues.append({"card": f"{ratio}/{card['filename']}", "issues": dom_entry["issues"]})
                dom_audits.append(dom_entry)

        if all_issues:
            raise CheckFailed("Layout/SVG audit issues detected:\n" + json.dumps(all_issues, ensure_ascii=False, indent=2))

        # Remove internal render temp folder before staging commits to out_dir
        import shutil  # noqa: PLC0415
        shutil.rmtree(render_tmp, ignore_errors=True)

        full_audit = dict(assembled["audit"])
        full_audit["fonts"] = {
            "families": font_plan.families,
            "notes": font_plan.notes,
        }
        full_audit["dom_audit"] = dom_audits
        full_audit["dom_all_passed"] = True
        full_audit["rendered_files"] = rendered_files

        (stage_dir / "mechanism-audit.json").write_text(
            json.dumps(full_audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        (stage_dir / "sources.md").write_text(assembled["sources_md"], encoding="utf-8")
        (stage_dir / "review.html").write_text(_build_review_html(assembled, rendered_files), encoding="utf-8")

    total_pngs = sum(len(v) for v in rendered_files.values())
    console(
        f"Done: {total_pngs} PNGs ({', '.join(assembled['ratios'])}), mechanism-audit.json, "
        f"sources.md, and review.html -> {out_dir}"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.check_env:
        code, _ = check_environment(args)
        return code

    if not args.brief:
        return fail("Provide a brief JSON file, or run --check-env.", code=2)

    if not args.check_brief:
        if not args.out:
            return fail("Provide --out <new-or-empty-folder>.", code=2)
        prob = output_problem(Path(args.out))
        if prob:
            return fail(prob, code=2)

    code, tools = check_environment(args)
    if code != 0:
        return code

    # Authorize strictly BEFORE reading the brief or any local media!
    try:
        return run_generation(args, tools)
    except UserError as error:
        return fail(str(error), code=2)
    except CheckFailed as error:
        return fail(str(error), code=1)
    except sk_browser.BrowserError as error:
        return fail(f"Browser error: {error}", code=2)


if __name__ == "__main__":
    raise SystemExit(main())
