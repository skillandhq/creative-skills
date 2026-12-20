"""Formal CLI entry for Airy Light Minimal Restaurant Menu (IMG-140).

Execution order:
  1. --check-env              offline tool & SIL OFL font check, 0 brief reads, runs 100% locally offline, exit 2 on gaps
  3. --menu ...   tool check, output check, read brief/assets and render
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _skill_environment import check_environment as framework_check  # noqa: E402
from core import (  # noqa: E402
    ALL_FORMATS,
    MOTIF_NAMES,
    PALETTE_NAMES,
    SUPPORTED_LANGS,
    assemble_airy_light_menu,
)
import sk_assets  # noqa: E402
import sk_browser  # noqa: E402
import sk_env  # noqa: E402
import sk_fonts  # noqa: E402
import sk_layout  # noqa: E402
import sk_numbers  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

SKILL_NAME = "commercial-imagery-airy-light-restaurant-menu"
SKILL_VERSION = "0.9.0"
REQUIREMENTS = ()

READBACK_JS = r"""
(() => {
  const readback = async () => {
    const prices = [...document.querySelectorAll("[data-price]")].map(el => ({
      key: el.dataset.price,
      text: el.textContent.trim()
    }));
    const texts = [...document.querySelectorAll("[data-t]")].map(el => el.textContent.trim()).filter(Boolean);
    return { prices, texts };
  };
  readback.skName = "readback";
  window.skSteps.push(readback);
})();
"""

_LATIN_FONTS = [
    sk_fonts.FontNeed(
        "al-serif-en", "Newsreader", (400, 600),
        "airy editorial Latin serif for venue titles, section headings, and dish names",
        "fonts.google.com/specimen/Newsreader",
        ("EB Garamond", "DM Serif Display", "Noto Serif", "Liberation Serif", "DejaVu Serif"),
    ),
    sk_fonts.FontNeed(
        "al-sans-en", "IBM Plex Sans", (400, 600),
        "clean humanist sans-serif for tasting notes, allergen pills, and tabular numerals",
        "fonts.google.com/specimen/IBM+Plex+Sans",
        ("Inter", "DM Sans", "Noto Sans", "Liberation Sans", "DejaVu Sans"),
    ),
]

_CJK_FONTS: dict[str, list[sk_fonts.FontNeed]] = {
    "zh": [
        sk_fonts.FontNeed(
            "al-serif-zh", "Noto Serif SC", (400, 600),
            "Simplified Chinese Song serif for vertical seasonal accents and dish titles",
            "fonts.google.com/noto/specimen/Noto+Serif+SC",
            ("Noto Sans SC",),
        ),
        sk_fonts.FontNeed(
            "al-sans-zh", "Noto Sans SC", (400, 700),
            "Simplified Chinese sans-serif for dish notes, allergens, and footer legends",
            "fonts.google.com/noto/specimen/Noto+Sans+SC",
        ),
    ],
    "ja": [
        sk_fonts.FontNeed(
            "al-serif-ja", "Noto Serif JP", (400, 600),
            "Japanese Mincho serif for vertical seasonal accents and dish names",
            "fonts.google.com/noto/specimen/Noto+Serif+JP",
            ("Zen Old Mincho", "Noto Sans JP"),
        ),
        sk_fonts.FontNeed(
            "al-sans-ja", "Noto Sans JP", (400, 600),
            "Japanese Gothic sans-serif for tasting notes, allergens, and service notices",
            "fonts.google.com/noto/specimen/Noto+Sans+JP",
        ),
    ],
    "ko": [
        sk_fonts.FontNeed(
            "al-serif-ko", "Noto Serif KR", (400, 600),
            "Korean Batang serif for airy editorial restaurant headings and dish titles",
            "fonts.google.com/noto/specimen/Noto+Serif+KR",
            ("Gowun Batang", "Noto Sans KR"),
        ),
        sk_fonts.FontNeed(
            "al-sans-ko", "Noto Sans KR", (400, 600),
            "Korean sans-serif for descriptions, allergen disclosures, and keep-all body copy",
            "fonts.google.com/noto/specimen/Noto+Sans+KR",
        ),
    ],
}


class UserError(Exception):
    """Actionable problem the user can fix and retry."""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Airy Light Minimal Restaurant Menu (IMG-140): Japanese Airy Light 16:9 menu board, "
            "A4/A5/A3 3 mm bleed print PDFs, 3:4 mobile card, exact Decimal price & allergen audit."
        )
    )
    parser.add_argument("--check-env", action="store_true", help="check local tools and SIL OFL fonts offline (offline local check)")
    parser.add_argument("--browser", help="path to Chrome, Edge or Chromium if not found automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with SIL OFL font files (repeatable)")
    parser.add_argument("--menu", "--brief", dest="menu", help="menu brief JSON file (local brief JSON file)")
    parser.add_argument("--out", help="new or empty output folder")
    parser.add_argument(
        "--lang", default="en", choices=list(SUPPORTED_LANGS),
        help="primary menu & guide language: en, zh, ja, or ko (default: en)",
    )
    parser.add_argument(
        "--palette", "--theme", dest="palette", default="washi-matcha",
        choices=list(PALETTE_NAMES),
        help="Japanese Airy Light palette: washi-matcha (default), shio-cerulean, or kinako-sand",
    )
    parser.add_argument(
        "--accent", default="",
        help="optional #RRGGBB accent override (automatically guarded to WCAG >= 4.5:1)",
    )
    parser.add_argument(
        "--motif", default="auto", choices=["auto", *MOTIF_NAMES],
        help="minimal line-art culinary SVG motif when --dish-photo is omitted (default: auto)",
    )
    parser.add_argument(
        "--formats", default="all",
        help="all or comma list: board-16x9,print-a4,mobile-3x4,stand-a5,print-a3",
    )
    parser.add_argument(
        "--print-size", default="a4", choices=["a4", "a3", "both"],
        help="main print sheet when --formats all: a4 (default), a3, or both",
    )
    parser.add_argument(
        "--dish-photo", "--hero-image", dest="dish_photo",
        help="optional local dish photo inside workspace (bound safely via data-asset-id)",
    )
    parser.add_argument("--logo", help="optional local restaurant logo inside workspace (bound via data-asset-id)")
    parser.add_argument("--no-bleed", action="store_true", help="export A4/A5/A3 PDFs at trim size without 3 mm bleed or trim marks")
    parser.add_argument("--strict-allergens", action="store_true", help="block if any dish omits an explicit allergens array")
    parser.add_argument("--plan", action="store_true", help="verify prices, allergens & health claims only (writes print-guide.md & menu-audit.json)")
    parser.add_argument("--keep-html", action="store_true", help="keep rendered HTML pages in out/html/")
    return parser


def _font_needs(lang: str) -> list[sk_fonts.FontNeed]:
    needs = list(_LATIN_FONTS)
    if lang in _CJK_FONTS:
        needs.extend(_CJK_FONTS[lang])
    return needs


def _optional_bilingual_fonts(lang: str, fonts_dirs: list[str]) -> sk_fonts.FontPlan | None:
    """When rendering bilingual EN menus with CJK subtitles, load available JP/ZH fonts without failing if absent."""
    if lang != "en":
        return None
    extra = list(_CJK_FONTS["ja"]) + list(_CJK_FONTS["zh"])
    plan = sk_fonts.resolve(extra, fonts_dirs)
    return plan if plan.faces else None


def parse_formats(raw: str, print_size: str) -> list[str]:
    if (raw or "all").strip().lower() == "all":
        base = ["board-16x9"]
        if print_size in ("a4", "both"):
            base.append("print-a4")
        if print_size in ("a3", "both"):
            base.append("print-a3")
        base.extend(["mobile-3x4", "stand-a5"])
        return base
    chosen = [part.strip() for part in raw.split(",") if part.strip()]
    bad = [x for x in chosen if x not in ALL_FORMATS]
    if bad or not chosen:
        raise UserError(
            "Unknown format(s): %s. Choose from: %s."
            % (", ".join(bad) or raw, ", ".join(ALL_FORMATS))
        )
    return list(dict.fromkeys(chosen))


def check_environment(args) -> tuple[int, dict]:
    """Offline check of headless browser and SIL OFL fonts. Never reads the menu brief."""
    tools: dict = {}
    gaps: list = []
    if not getattr(args, "plan", False):
        tools["browser"], tools["browsers"], browser_detail = sk_env.find_working_browser(args.browser)
        gaps += sk_env.browser_gap(
            tools["browser"],
            "renders Japanese Airy Light menu PNGs, 16:9 board, and A4/A5/A3 bleed print PDFs",
            detail=browser_detail,
        )
        plan = sk_fonts.resolve(_font_needs(args.lang), args.fonts_dir)
        tools["fonts"] = plan
        gaps += plan.missing
    code = framework_check(list(REQUIREMENTS), extra_missing=gaps)
    return code, tools


def _resolve_local_assets(args, raw_brief: dict, menu_path: Path) -> dict[str, str]:
    """Validate optional dish photo and venue logo strictly inside workspace roots via sk_assets."""
    roots = [Path.cwd().resolve(), menu_path.resolve().parent]
    uris: dict[str, str] = {}
    photo_raw = args.dish_photo or raw_brief.get("dish_photo") or raw_brief.get("hero_image")
    logo_raw = args.logo or raw_brief.get("logo")
    if photo_raw:
        p = Path(str(photo_raw))
        if not p.is_absolute():
            p = (menu_path.parent / p) if (menu_path.parent / p).exists() else (Path.cwd() / p)
        uris["dish-photo"] = sk_assets.encode_image_data_uri(p, roots, max_width=1400, max_height=1000)
    if logo_raw:
        p = Path(str(logo_raw))
        if not p.is_absolute():
            p = (menu_path.parent / p) if (menu_path.parent / p).exists() else (Path.cwd() / p)
        uris["logo"] = sk_assets.encode_image_data_uri(p, roots, max_width=640, max_height=320)
    return uris


def _sample_chars(lang: str) -> str:
    extra = {
        "zh": "素空小厨初秋旬味菜单主厨荐微辣中辣过敏原套餐立省和纸抹茶",
        "ja": "素空小厨季節のお品書き旬味おすすめアレルゲン単品合計お得和紙",
        "ko": "소라테이블계절메뉴제철추천알레르기단품합계절약와시말차",
    }.get(lang, "")
    return "AaBb0123456789$¥€£₩·–-" + extra


def run_task(args, tools: dict, stage: Path, task: str) -> list[str]:
    menu_path = Path(args.menu)
    if not menu_path.is_file():
        raise UserError("Menu brief not found: %s" % args.menu)
    try:
        raw_brief = json.loads(menu_path.read_text(encoding="utf-8-sig"))
    except ValueError as err:
        raise UserError("Invalid JSON in %s: %s" % (menu_path.name, err))
    if not isinstance(raw_brief, dict):
        raise UserError("Menu brief root must be a JSON object.")

    formats = parse_formats(args.formats, args.print_size)
    bleed = not getattr(args, "no_bleed", False)
    asset_uris = {} if args.plan else _resolve_local_assets(args, raw_brief, menu_path)

    clean_brief = {k: v for k, v in raw_brief.items() if k not in ("dish_photo", "hero_image", "logo")}
    payload = {
        "brief": clean_brief,
        "lang": args.lang,
        "palette": args.palette,
        "accent_override": (args.accent or "").strip(),
        "motif": args.motif,
        "formats": [] if args.plan else formats,
        "bleed": bleed,
        "strict_allergens": bool(getattr(args, "strict_allergens", False)),
        "has_dish_photo": "dish-photo" in asset_uris,
        "has_logo": "logo" in asset_uris,
    }

    result = assemble_airy_light_menu(payload)

    if result.get("status") == "blocked":
        raise UserError(result.get("summary") or "Blocked by menu verification/compliance guardrails.")

    if result.get("status") != "ok":
        raise UserError("Assembly core returned unexpected status: %s" % result.get("status"))

    (stage / "print-guide.md").write_text(result["print_guide_md"], encoding="utf-8")
    (stage / "menu.json").write_text(json.dumps(result["menu"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (stage / "numbers.json").write_text(json.dumps(result["numbers"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    audit = dict(result["menu_audit"])
    if args.plan:
        (stage / "menu-audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return [
            "Menu plan verified (0 blocking issues, %d warning(s)). Review print-guide.md and menu-audit.json, then re-run without --plan."
            % audit["warning_count"]
        ]

    plan: sk_fonts.FontPlan = tools["fonts"]
    opt_cjk = _optional_bilingual_fonts(args.lang, args.fonts_dir)
    font_css = plan.css() + ("\n" + opt_cjk.css() if opt_cjk else "")
    font_specs = sk_browser.font_specs(plan, sample=_sample_chars(args.lang))

    expected_prices: dict[str, str] = result["expected_prices"]
    common_css: str = result["common_css"]
    html_dir = stage / ("html" if args.keep_html else "_tmp_html")
    html_dir.mkdir(parents=True, exist_ok=True)

    readback_summary: dict = {}
    all_texts: list[str] = []
    layout_errors: list[str] = []

    with tempfile.TemporaryDirectory(prefix="sk-airy-menu-") as tmp:
        browser = sk_browser.Browser(tools["browsers"], work_dir=tmp)
        for fmt_key in formats:
            page = result["pages"][fmt_key]
            bound_body = sk_assets.bind_asset_slots(page["body"], asset_uris, strict=True)
            full_css = "\n".join([font_css, sk_layout.CJK_CSS, common_css, page.get("page_css", "")])
            scripts = "\n".join([sk_layout.FIT_JS, sk_layout.AUDIT_JS, READBACK_JS])
            page_doc = sk_browser.page_html(
                bound_body,
                css=full_css,
                lang=args.lang,
                fonts=font_specs,
                scripts=scripts,
                title=page["title"],
            )
            page_path = html_dir / f"{fmt_key}.html"
            page_path.write_text(page_doc, encoding="utf-8")

            report = browser.report(page_path, page["width"], page["height"])
            if not report.get("ready"):
                layout_errors.append("%s: page not ready (%s)" % (fmt_key, report.get("error") or "fonts did not load"))
                continue

            steps = report.get("steps") or {}
            for iss in (steps.get("audit") or {}).get("issues", []):
                other = " & %s" % iss["other"] if iss.get("other") else ""
                layout_errors.append("%s: %s (%s%s)" % (fmt_key, iss.get("kind"), iss.get("id"), other))
            for fitem in (steps.get("fit") or []):
                if not fitem.get("fits"):
                    layout_errors.append("%s: text %s did not fit at %spx" % (fmt_key, fitem.get("id"), fitem.get("to")))

            rb = steps.get("readback") or {}
            seen_prices = {p["key"]: p["text"] for p in (rb.get("prices") or [])}
            mismatches = []
            for k, val in seen_prices.items():
                exp = expected_prices.get(k)
                if exp is not None and val != exp:
                    mismatches.append("%s expected %r got %r" % (k, exp, val))
            if mismatches:
                layout_errors.append("%s: price readback mismatch (%s)" % (fmt_key, "; ".join(mismatches)))

            all_texts.extend(rb.get("texts") or [])
            browser.screenshot(page_path, stage / page["png"], page["width"], page["height"])
            pdf_written = None
            if page.get("pdf"):
                browser.pdf(page_path, stage / page["pdf"])
                pdf_written = page["pdf"]

            readback_summary[fmt_key] = {
                "png": page["png"],
                "pdf": pdf_written,
                "width": page["width"],
                "height": page["height"],
                "prices_checked": len(seen_prices),
                "price_match": not mismatches,
                "layout_issues": len((steps.get("audit") or {}).get("issues", [])),
            }

    if not args.keep_html:
        for f in html_dir.glob("*"):
            f.unlink(missing_ok=True)
        html_dir.rmdir()

    if layout_errors:
        raise UserError("Rendered menu failed layout/readback checks: %s." % "; ".join(layout_errors[:6]))

    sources = sk_numbers.values_from(clean_brief)
    derived = {}
    for entry in result["numbers"]["numbers"]:
        for tok in sk_numbers.numbers_in(entry["display"]) or [entry["value"]]:
            derived[tok] = entry["formula"]
    untraced = sk_numbers.trace(all_texts, sources, derived, ignore=set(result["trace_ignore"]))
    if untraced:
        raise UserError("Untraced number(s) found in rendered menu: %s." % ", ".join(
            "%s (%s)" % (u["number"], u["text"]) for u in untraced[:5]
        ))

    audit["dom_price_readback"] = readback_summary
    audit["untraced_numbers"] = untraced
    audit["bleed"] = bleed
    audit["assets_bound"] = sorted(asset_uris.keys())
    audit["contrast"] = result["contrast"]
    (stage / "menu-audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    meta = {
        "skill": SKILL_NAME,
        "version": SKILL_VERSION,
        "lang": args.lang,
        "palette": result["palette"],
        "motif": result["motif"],
        "bleed": bleed,
        "formats": readback_summary,
        "fonts_used": {k: {str(w): f.family for w, f in v.items()} for k, v in plan.faces.items()},
        "font_notes": plan.notes,
        "assets_bound": sorted(asset_uris.keys()),
    }
    (stage / "run-meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return [
        "Rendered %d format(s) (%s) in palette=%s lang=%s bleed=%s; all %d prices matched and 0 untraced numbers."
        % (len(formats), ", ".join(formats), result["palette"], args.lang, bleed, len(expected_prices)),
        "Outputs written to %s (guide: print-guide.md, audit: menu-audit.json)." % args.out,
    ]


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.check_env:
        code, _ = check_environment(args)
        if code == 0:
            console("All tools found. Environment ready. Run with your brief and --out <folder>.")
        return code
    if not args.menu or not args.out:
        parser.error("pass --menu <menu.json> and --out <output folder>")
    code, tools = check_environment(args)
    if code:
        return code
    problem = output_problem(args.out)
    if problem:
        return fail(problem)
    task = "local"
    try:
        with Staging(args.out) as stage:
            lines = run_task(args, tools, stage.path, task)
    except (UserError, sk_browser.BrowserError, sk_assets.AssetBindingError, ValueError) as error:
        return fail(str(error))
    except OSError as error:
        return fail(
            "Could not read or write a file: %s (%s)."
            % (getattr(error, "filename", "") or "", error.strerror or error),
        )
    for line in lines or []:
        console(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
