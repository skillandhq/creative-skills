"""Formal CLI entry for App Store Screenshot Kit (IMG-224, Anchor / L-tier, M4-HTML-SVG).

Execution order:
  1. --check-env              offline tool & SIL OFL font check, no brief read, runs 100% locally offline, exit 2 on gaps
  3. --brief ...  tool check, output check, read brief/profile/screenshots and render
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from core import ALL_FORMATS, DEFAULT_FORMATS, FORMAT_SPECS, LANGS, THEMES, assemble_kit  # noqa: E402
from _skill_environment import check_environment as framework_check  # noqa: E402
import sk_assets  # noqa: E402
import sk_browser  # noqa: E402
import sk_env  # noqa: E402
import sk_fonts  # noqa: E402
import sk_layout  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

SKILL_NAME = "commercial-imagery-app-store-screenshot-kit"
SKILL_VERSION = "0.9.0"
REQUIREMENTS = ("pillow",)

READBACK_JS = r"""
(() => {
  const readback = async () => {
    const facts = [...document.querySelectorAll("[data-fact]")].map(el => ({
      key: el.dataset.fact,
      text: el.textContent.trim()
    }));
    const sheet = document.querySelector(".sheet");
    const cw = sheet ? sheet.clientWidth : 0;
    const ch = sheet ? sheet.clientHeight : 0;
    const hdr = sheet ? sheet.querySelector(".hdr, .banner-copy") : null;
    const hdrOverflow = hdr ? (hdr.scrollHeight - hdr.clientHeight > 6 || hdr.scrollWidth - hdr.clientWidth > 6) : false;
    const overflow = (sheet ? (sheet.scrollWidth - sheet.clientWidth > 8) : false) || hdrOverflow;
    let textArea = 0;
    if (sheet && cw > 0 && ch > 0) {
      const sRect = sheet.getBoundingClientRect();
      const blocks = [...sheet.querySelectorAll("[data-text-block]")];
      for (const el of blocks) {
        const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
        let node;
        while ((node = walker.nextNode())) {
          if (!node.nodeValue || !node.nodeValue.trim()) continue;
          const range = document.createRange();
          range.selectNodeContents(node);
          for (const r of range.getClientRects()) {
            const w = Math.max(0, Math.min(r.right, sRect.right) - Math.max(r.left, sRect.left));
            const h = Math.max(0, Math.min(r.bottom, sRect.bottom) - Math.max(r.top, sRect.top));
            textArea += w * h;
          }
        }
      }
    }
    const textCoveragePct = (cw > 0 && ch > 0) ? Math.round((textArea / (cw * ch)) * 1000) / 10 : 0;
    return {
      facts,
      overflow,
      hdrOverflow,
      textCoveragePct,
      scrollH: hdr ? hdr.scrollHeight : 0,
      clientH: hdr ? hdr.clientHeight : 0,
      scrollW: sheet ? sheet.scrollWidth : 0,
      clientW: cw
    };
  };
  readback.skName = "readback";
  window.skSteps.push(readback);
})();
"""

_LATIN_FONTS = [
    sk_fonts.FontNeed(
        "disp-bold", "Barlow", (700, 800),
        "high-contrast App Store headlines (Clean Editorial & Dark Glass Pro)",
        "fonts.google.com/specimen/Barlow",
        ("IBM Plex Sans", "Inter", "Montserrat"),
    ),
    sk_fonts.FontNeed(
        "disp-serif", "DM Serif Display", (400,),
        "expressive editorial lifestyle headlines (Warm Consumer)",
        "fonts.google.com/specimen/DM+Serif+Display",
        ("Newsreader", "EB Garamond", "IBM Plex Sans"),
    ),
    sk_fonts.FontNeed(
        "sans", "IBM Plex Sans", (400, 500, 600, 700),
        "crisp store subheadlines, feature bullets and callout chips",
        "fonts.google.com/specimen/IBM+Plex+Sans",
        ("Inter", "DM Sans", "Work Sans"),
    ),
    sk_fonts.FontNeed(
        "mono", "IBM Plex Mono", (400, 500, 600, 700),
        "tabular store metrics, badges and platform pills",
        "fonts.google.com/specimen/IBM+Plex+Mono",
        ("Space Mono", "JetBrains Mono", "IBM Plex Sans"),
    ),
]

_CJK_FONT_GROUPS = {
    "zh": [
        sk_fonts.FontNeed(
            "zh-bold", "Noto Sans SC", (700,),
            "Simplified Chinese bold App Store headlines",
            "fonts.google.com/noto/specimen/Noto+Sans+SC",
        ),
        sk_fonts.FontNeed(
            "zh-serif", "Noto Serif SC", (600,),
            "Simplified Chinese Warm Consumer serif headlines",
            "fonts.google.com/noto/specimen/Noto+Serif+SC",
            ("Noto Sans SC",),
        ),
        sk_fonts.FontNeed(
            "zh-sans", "Noto Sans SC", (400, 700),
            "Simplified Chinese subheadlines, callouts and metric labels",
            "fonts.google.com/noto/specimen/Noto+Sans+SC",
        ),
    ],
    "ja": [
        sk_fonts.FontNeed(
            "ja-sans", "Noto Sans JP", (400, 700),
            "Japanese App Store headlines, subheadlines and callout chips",
            "fonts.google.com/noto/specimen/Noto+Sans+JP",
        ),
        sk_fonts.FontNeed(
            "ja-serif", "Noto Serif JP", (400, 700),
            "Japanese Warm Consumer serif headlines",
            "fonts.google.com/noto/specimen/Noto+Serif+JP",
            ("Noto Sans JP",),
        ),
    ],
    "ko": [
        sk_fonts.FontNeed(
            "ko-sans", "Noto Sans KR", (400, 700),
            "Korean App Store headlines, subheadlines and callout chips",
            "fonts.google.com/noto/specimen/Noto+Sans+KR",
        ),
        sk_fonts.FontNeed(
            "ko-serif", "Noto Serif KR", (400, 700),
            "Korean Warm Consumer serif headlines",
            "fonts.google.com/noto/specimen/Noto+Serif+KR",
            ("Noto Sans KR",),
        ),
    ],
}


class UserError(Exception):
    """Actionable problem the user can resolve and retry."""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "App Store Screenshot Kit (IMG-224, Anchor / L-tier): multi-store screenshot suites "
            "for Apple App Store (iPhone 6.9\", iPhone 6.5\", iPad Pro 13\"), Google Play (9:16 Phone, "
            "1024x500 Feature Graphic), and 1200x630 Launch Share OG cards with 4-language copy swap "
            "(en/zh/ja/ko), real screenshot binding, size manifest, and store compliance audit."
        )
    )
    parser.add_argument("--check-env", action="store_true", help="check local tools and SIL OFL fonts offline (offline local check)")
    parser.add_argument("--browser", help="path to Chrome, Edge or Chromium if not found automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with SIL OFL font files (repeatable)")
    parser.add_argument("--brief", help="app screenshot brief JSON file (local brief JSON file)")
    parser.add_argument("--out", help="new or empty output folder")
    parser.add_argument(
        "--theme",
        default="clean-editorial",
        choices=list(THEMES),
        help="Anchor style: clean-editorial (default), dark-glass-pro, or warm-consumer",
    )
    parser.add_argument(
        "--lang",
        default="en",
        help="locale(s): en, zh, ja, ko, comma-separated (e.g. en,zh), or all (default: en)",
    )
    parser.add_argument(
        "--formats",
        default="default",
        help="default, all, or comma list from: " + ",".join(ALL_FORMATS),
    )
    parser.add_argument("--brand-profile", help="optional skilland.brand-profile/1 JSON inside workspace")
    parser.add_argument("--app-icon", help="optional local app icon PNG/JPG inside workspace (data-asset-id=app_icon)")
    parser.add_argument("--logo", help="optional local brand logo inside workspace (data-asset-id=logo)")
    parser.add_argument("--jpg", action="store_true", help="also export progressive JPEG (quality 90) copies alongside PNGs")
    parser.add_argument("--strict-compliance", action="store_true", help="hard-block on prohibited superlatives, cross-store trademarks, or unverified store ratings")
    parser.add_argument("--plan", action="store_true", help="run store compliance, resolution & readability audit only (writes compliance-report.json/.md)")
    parser.add_argument("--keep-html", action="store_true", help="keep assembled HTML pages inside out/html/")
    parser.add_argument("--export-snapshot", help="optional path inside workspace to write the pure-core input/output JSON snapshot of this run")
    return parser


def _parse_langs(raw: str, raw_brief: dict | None = None) -> list[str]:
    val = (raw or "en").strip().lower()
    if val == "all":
        if isinstance(raw_brief, dict) and isinstance(raw_brief.get("locales"), dict) and raw_brief["locales"]:
            picked = [k for k in LANGS if k in raw_brief["locales"]]
            if picked:
                return picked
        return list(LANGS)
    parts = [p.strip().lower() for p in val.split(",") if p.strip()]
    bad = [p for p in parts if p not in LANGS]
    if bad or not parts:
        raise UserError(f"Unknown language(s): {', '.join(bad) or raw}. Choose from: {', '.join(LANGS)}, or all.")
    return list(dict.fromkeys(parts))


def _parse_formats(raw: str) -> list[str]:
    val = (raw or "default").strip().lower()
    if val == "default":
        return list(DEFAULT_FORMATS)
    if val == "all":
        return list(ALL_FORMATS)
    parts = [p.strip().lower() for p in val.split(",") if p.strip()]
    bad = [p for p in parts if p not in ALL_FORMATS]
    if bad or not parts:
        raise UserError(f"Unknown format(s): {', '.join(bad) or raw}. Choose from: {', '.join(ALL_FORMATS)}.")
    return list(dict.fromkeys(parts))


def _fonts_for_langs(langs: list[str]) -> list[sk_fonts.FontNeed]:
    needs: list[sk_fonts.FontNeed] = []
    seen: set[str] = set()
    for lg in langs:
        for fn in _CJK_FONT_GROUPS.get(lg, []):
            if fn.key not in seen:
                needs.append(fn)
                seen.add(fn.key)
    for fn in _LATIN_FONTS:
        if fn.key not in seen:
            needs.append(fn)
            seen.add(fn.key)
    return needs


def _sample_chars(lang: str) -> str:
    base = "AaBb0123456789%·—–/:+★"
    if lang == "zh":
        return base + "专注节奏应用商店截图效率习惯同步多端平板横幅发布"
    if lang == "ja":
        return base + "集中タイマー習慣管理アプリストア画面同期タブレット"
    if lang == "ko":
        return base + "집중타이머습관관리앱스토어스크린샷동기화태블릿"
    return base


def check_environment(args) -> tuple[int, dict]:
    """Offline check of Python/Pillow, headless browser, and SIL OFL fonts. Never opens the brief."""
    tools: dict = {}
    gaps: list = []
    langs = _parse_langs(getattr(args, "lang", "en"))
    if not getattr(args, "plan", False):
        tools["browser"], tools["browsers"], browser_detail = sk_env.find_working_browser(args.browser)
        gaps += sk_env.browser_gap(
            tools["browser"],
            "renders Apple App Store, Google Play & share banner PNG/JPG assets via headless Chromium",
            detail=browser_detail,
        )
        plan = sk_fonts.resolve(_fonts_for_langs(langs), args.fonts_dir)
        tools["fonts"] = plan
        gaps += plan.missing
    code = framework_check(list(REQUIREMENTS), extra_missing=gaps)
    return code, tools


def _resolve_brand_profile(args, roots: list[Path]) -> tuple[dict | None, Path | None]:
    if not args.brand_profile:
        return None, None
    p = Path(args.brand_profile)
    if not p.is_absolute():
        p = Path.cwd() / p
    validated = sk_assets.validate_workspace_path(p, roots)
    try:
        data = json.loads(validated.read_text(encoding="utf-8-sig"))
    except ValueError as err:
        raise UserError(f"Invalid JSON in brand profile {validated.name}: {err}") from None
    if not isinstance(data, dict):
        raise UserError(f"Brand profile {validated.name} must be a JSON object.")
    schema = str(data.get("schema") or "")
    if schema and not schema.startswith("skilland.brand-profile/"):
        raise UserError(f"Unsupported brand profile schema '{schema}'. Expected skilland.brand-profile/1.")
    return data, validated.parent


def _inspect_and_encode_image(
    raw_path: str | None,
    base_dir: Path,
    roots: list[Path],
    max_w: int,
    max_h: int,
) -> tuple[str | None, dict | None]:
    """Validate path via is_relative_to, inspect original dimensions, and return data URI + meta."""
    if not raw_path:
        return None, None
    p = Path(raw_path)
    if not p.is_absolute():
        p = (base_dir / p) if (base_dir / p).exists() else (Path.cwd() / p)
    validated = sk_assets.validate_workspace_path(p, roots)
    meta: dict | None = None
    if validated.suffix.lower() != ".svg":
        from PIL import Image, ImageOps  # noqa: PLC0415

        with Image.open(validated) as opened:
            im = ImageOps.exif_transpose(opened)
            meta = {"width": int(im.width), "height": int(im.height)}
    uri = sk_assets.encode_image_data_uri(validated, roots, max_width=max_w, max_height=max_h, jpeg_quality=92)
    return uri, meta


def _resolve_local_assets(
    args,
    raw_brief: dict,
    brief_dir: Path,
    brand_profile: dict | None,
    profile_dir: Path | None,
    roots: list[Path],
) -> tuple[dict[str, str], dict[str, dict]]:
    """Load local workspace screenshots & icon/logo strictly inside workspace boundaries."""
    uris: dict[str, str] = {}
    metas: dict[str, dict] = {}

    icon_arg = args.app_icon or raw_brief.get("app_icon")
    uri_ic, meta_ic = _inspect_and_encode_image(icon_arg, brief_dir, roots, 512, 512)
    if uri_ic:
        uris["app_icon"] = uri_ic
        if meta_ic:
            metas["app_icon"] = meta_ic

    logo_arg = args.logo or raw_brief.get("logo")
    logo_base = brief_dir
    if not logo_arg and isinstance(brand_profile, dict) and profile_dir is not None:
        logo_arg = brand_profile.get("logo_file") or brand_profile.get("logo")
        logo_base = profile_dir
    uri_lg, meta_lg = _inspect_and_encode_image(logo_arg, logo_base, roots, 640, 320)
    if uri_lg:
        uris["logo"] = uri_lg
        if meta_lg:
            metas["logo"] = meta_lg

    # Named screenshot dictionary: brief.screenshots = {"screen_01": "screens/01.png", ...}
    raw_screens = raw_brief.get("screenshots") if isinstance(raw_brief.get("screenshots"), dict) else {}
    for slot_id, rel_path in raw_screens.items():
        if not isinstance(rel_path, str) or not rel_path.strip():
            continue
        uri, meta = _inspect_and_encode_image(rel_path, brief_dir, roots, 2200, 2900)
        if uri:
            uris[str(slot_id)] = uri
            if meta:
                metas[str(slot_id)] = meta

    # Per-slide inline screenshot path fallback
    for idx, s in enumerate(raw_brief.get("slides") or []):
        if not isinstance(s, dict):
            continue
        sid = str(s.get("id") or f"{idx + 1:02d}").strip()
        slot = str(s.get("screenshot_slot") or f"screen_{sid}").strip()
        if slot not in uris and isinstance(s.get("screenshot"), str) and s["screenshot"].strip():
            uri, meta = _inspect_and_encode_image(s["screenshot"], brief_dir, roots, 2200, 2900)
            if uri:
                uris[slot] = uri
                if meta:
                    metas[slot] = meta
        sec_slot = str(s.get("secondary_screenshot_slot") or "").strip()
        if sec_slot and sec_slot not in uris and isinstance(s.get("secondary_screenshot"), str):
            uri, meta = _inspect_and_encode_image(s["secondary_screenshot"], brief_dir, roots, 2200, 2900)
            if uri:
                uris[sec_slot] = uri
                if meta:
                    metas[sec_slot] = meta

    for idx, ts in enumerate(raw_brief.get("tablet_slides") or []):
        if not isinstance(ts, dict):
            continue
        tid = str(ts.get("id") or f"{idx + 1:02d}").strip()
        slot = str(ts.get("screenshot_slot") or f"tablet_{tid}").strip()
        if slot not in uris and isinstance(ts.get("screenshot"), str) and ts["screenshot"].strip():
            uri, meta = _inspect_and_encode_image(ts["screenshot"], brief_dir, roots, 2200, 2900)
            if uri:
                uris[slot] = uri
                if meta:
                    metas[slot] = meta

    return uris, metas


def _sanitize_brief_for_core(raw_brief: dict) -> dict:
    """Strip all local filesystem paths before sending payload to the pure layout core."""
    clean = {k: v for k, v in raw_brief.items() if k not in ("screenshots", "app_icon", "logo")}
    if isinstance(raw_brief.get("slides"), list):
        clean_slides = []
        for s in raw_brief["slides"]:
            if isinstance(s, dict):
                clean_slides.append({k: v for k, v in s.items() if k not in ("screenshot", "secondary_screenshot")})
        clean["slides"] = clean_slides
    if isinstance(raw_brief.get("tablet_slides"), list):
        clean_tab = []
        for t in raw_brief["tablet_slides"]:
            if isinstance(t, dict):
                clean_tab.append({k: v for k, v in t.items() if k != "screenshot"})
        clean["tablet_slides"] = clean_tab
    return clean


def _save_jpg(png_path: Path) -> Path:
    from PIL import Image  # noqa: PLC0415

    jpg_path = png_path.with_suffix(".jpg")
    with Image.open(png_path) as im:
        im.convert("RGB").save(jpg_path, format="JPEG", quality=90, optimize=True, progressive=True)
    return jpg_path


def _build_size_manifest_md(manifest: dict) -> str:
    lines = [
        f"# App Store Screenshot Kit — Size Manifest ({manifest['app_name']})",
        "",
        f"- **Theme:** `{manifest['theme']}` | **Languages:** `{', '.join(manifest['langs'])}` | **JPG Copies:** `{manifest['jpg_enabled']}`",
        f"- **Total Image Deliverables:** `{len(manifest['files'])}` file(s)",
        "",
        "| File | Locale | Platform | Dimensions | Aspect | Size (KiB) | Format | Store Requirement |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for f in manifest["files"]:
        lines.append(
            f"| `{f['file']}` | `{f['lang']}` | `{f['platform']}` | {f['width']}x{f['height']} | "
            f"{f['aspect']} | {f['size_kib']:.1f} | {f['format']} | {f['platform_note']} |"
        )
    lines += [
        "",
        "> Verify target Apple App Store Connect and Google Play Console upload requirements before submission.",
    ]
    return "\n".join(lines) + "\n"


def run_task(args, tools: dict, stage: Path, task: str) -> list[str]:
    brief_path = Path(args.brief)
    if not brief_path.is_file():
        raise UserError(f"App Store screenshot brief not found: {args.brief}")
    try:
        raw_brief = json.loads(brief_path.read_text(encoding="utf-8-sig"))
    except ValueError as err:
        raise UserError(f"Invalid JSON in {brief_path.name}: {err}") from None
    if not isinstance(raw_brief, dict):
        raise UserError(f"Brief {brief_path.name} must be a JSON object.")

    langs = _parse_langs(args.lang, raw_brief)
    formats = _parse_formats(args.formats)
    roots = [Path.cwd().resolve(), brief_path.resolve().parent]
    brand_profile, profile_dir = _resolve_brand_profile(args, roots)
    if profile_dir is not None:
        roots.append(profile_dir.resolve())

    asset_uris, asset_metas = _resolve_local_assets(
        args, raw_brief, brief_path.resolve().parent, brand_profile, profile_dir, roots
    )
    clean_brief = _sanitize_brief_for_core(raw_brief)
    clean_profile = None
    if isinstance(brand_profile, dict):
        clean_profile = {k: v for k, v in brand_profile.items() if k not in ("logo", "logo_file")}

    locale_results: dict[str, dict] = {}
    snapshots_out: list[dict] = []

    for lg in langs:
        payload = {
            "brief": clean_brief,
            "theme": args.theme,
            "lang": lg,
            "formats": formats,
            "plan_only": bool(args.plan),
            "strict_compliance": bool(getattr(args, "strict_compliance", False)),
            "brand_profile": clean_profile,
            "has_assets": {k: True for k in asset_uris},
            "asset_meta": asset_metas,
        }
        res = assemble_kit(payload)
        if args.export_snapshot:
            snapshots_out.append({"name": f"{args.theme}-{lg}", "input": payload, "output": res})
        if res.get("status") == "blocked":
            raise UserError(res.get("summary") or f"Blocked by compliance gateway for lang={lg}.")
        if res.get("status") != "ok":
            raise UserError(f"Assembly core returned unexpected status: {res.get('status')}")
        locale_results[lg] = res

    if args.export_snapshot:
        snap_p = Path(args.export_snapshot)
        if not snap_p.is_absolute():
            snap_p = Path.cwd() / snap_p
        snap_resolved = snap_p.resolve()
        if not any(snap_resolved.is_relative_to(r) for r in roots):
            raise UserError(f"Snapshot export path escapes workspace boundary: {snap_p.name}")
        snap_resolved.parent.mkdir(parents=True, exist_ok=True)
        snap_resolved.write_text(
            json.dumps({"skill": SKILL_NAME, "version": SKILL_VERSION, "cases": snapshots_out}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    # Combine compliance reports across locales
    combined_reports = {lg: locale_results[lg]["compliance_report"] for lg in langs}
    combined_md = "\n---\n\n".join(locale_results[lg]["compliance_report_md"] for lg in langs)
    first_meta = locale_results[langs[0]]["kit_meta"]

    if args.plan:
        (stage / "compliance-report.json").write_text(
            json.dumps({"skill": SKILL_NAME, "version": SKILL_VERSION, "locales": combined_reports}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        (stage / "compliance-report.md").write_text(combined_md, encoding="utf-8")
        total_hits = sum(r["compliance_hit_count"] for r in combined_reports.values())
        total_warns = sum(r["warning_count"] for r in combined_reports.values())
        return [
            f"Store compliance preflight PASS for {first_meta['app_name']} ({len(langs)} locale(s): {', '.join(langs)}, "
            f"0 blocking errors, {total_hits} policy hit(s), {total_warns} warning(s)). "
            f"Review compliance-report.md/.json, then run without --plan using."
        ]

    plan: sk_fonts.FontPlan = tools["fonts"]
    html_root = stage / ("html" if args.keep_html else "_tmp_html")
    html_root.mkdir(parents=True, exist_ok=True)

    manifest_files: list[dict] = []
    render_summary: dict[str, dict] = {}
    layout_errors: list[str] = []
    coverage_by_locale: dict[str, dict] = {}

    with tempfile.TemporaryDirectory(prefix="sk-appstore-") as tmp:
        browser = sk_browser.Browser(tools["browsers"], work_dir=tmp)
        for lg in langs:
            res = locale_results[lg]
            common_css = res["common_css"]
            expected_facts = res["expected_facts"]
            fmt_notes = res["format_notes"]
            cov_map: dict[str, dict] = {}
            coverage_by_locale[lg] = cov_map

            for page_key in res["page_order"]:
                page = res["pages"][page_key]
                bound_body = sk_assets.bind_asset_slots(page["body"], asset_uris, strict=True)
                full_css = "\n".join([plan.css(), sk_layout.CJK_CSS, common_css])
                scripts = "\n".join([sk_layout.FIT_JS, READBACK_JS])
                page_doc = sk_browser.page_html(
                    bound_body,
                    css=full_css,
                    lang=lg,
                    fonts=sk_browser.font_specs(plan, sample=_sample_chars(lg)),
                    scripts=scripts,
                    title=page["title"],
                )
                page_html_path = html_root / f"{lg}-{page_key}.html"
                page_html_path.write_text(page_doc, encoding="utf-8")

                report = browser.report(page_html_path, page["width"], page["height"])
                if not report.get("ready"):
                    layout_errors.append(f"{lg}/{page_key}: page not ready ({report.get('error') or 'fonts did not load'})")
                    continue

                steps = report.get("steps") or {}
                rb = steps.get("readback") or {}
                if rb.get("overflow"):
                    layout_errors.append(
                        f"{lg}/{page_key}: overflow detected (hdrOverflow={rb.get('hdrOverflow')}, "
                        f"scrollW={rb.get('scrollW')}/{rb.get('clientW')})"
                    )

                seen_facts = {f["key"]: f["text"] for f in (rb.get("facts") or [])}
                mismatches = []
                for k, val in seen_facts.items():
                    exp = expected_facts.get(k)
                    if exp is not None and exp.lower() not in val.lower():
                        mismatches.append(f"{k} expected {exp!r} got {val!r}")
                if mismatches:
                    layout_errors.append(f"{lg}/{page_key}: fact readback mismatch ({'; '.join(mismatches[:4])})")

                rel_dir = Path(lg) / page["folder"]
                out_dir = stage / rel_dir
                out_dir.mkdir(parents=True, exist_ok=True)
                png_path = out_dir / page["filename"]
                browser.screenshot(page_html_path, png_path, page["width"], page["height"])

                cov = float(rb.get("textCoveragePct", 0.0))
                cov_lim = float(page.get("text_coverage_limit", 32.0))
                cov_map[page_key] = {
                    "text_coverage_pct": cov,
                    "store_threshold_pct": cov_lim,
                    "within_threshold": cov <= cov_lim,
                }

                p_note = fmt_notes.get(page["format"]) or FORMAT_SPECS[page["format"]]["platform_note"]["en"]
                rel_png = (rel_dir / page["filename"]).as_posix()
                png_sz = png_path.stat().st_size
                manifest_files.append({
                    "file": rel_png,
                    "lang": lg,
                    "platform": page["format"],
                    "width": page["width"],
                    "height": page["height"],
                    "aspect": page["aspect"],
                    "size_bytes": png_sz,
                    "size_kib": round(png_sz / 1024.0, 2),
                    "format": "PNG",
                    "platform_note": p_note,
                })

                jpg_rel = None
                if args.jpg:
                    jp = _save_jpg(png_path)
                    jpg_rel = (rel_dir / jp.name).as_posix()
                    jp_sz = jp.stat().st_size
                    manifest_files.append({
                        "file": jpg_rel,
                        "lang": lg,
                        "platform": page["format"],
                        "width": page["width"],
                        "height": page["height"],
                        "aspect": page["aspect"],
                        "size_bytes": jp_sz,
                        "size_kib": round(jp_sz / 1024.0, 2),
                        "format": "JPG",
                        "platform_note": p_note,
                    })

                render_summary[f"{lg}/{page_key}"] = {
                    "png": rel_png,
                    "jpg": jpg_rel,
                    "width": page["width"],
                    "height": page["height"],
                    "overflow": bool(rb.get("overflow")),
                    "text_coverage_pct": cov,
                    "fact_match": not mismatches,
                }

    if not args.keep_html:
        for f in html_root.glob("*"):
            f.unlink(missing_ok=True)
        html_root.rmdir()

    if layout_errors:
        raise UserError("Rendered App Store screenshot kit failed layout/readback checks: " + "; ".join(layout_errors[:6]))

    # Append DOM text coverage into compliance report
    for lg in langs:
        combined_reports[lg]["text_coverage"] = coverage_by_locale.get(lg, {})
        combined_reports[lg]["assets_bound"] = sorted(asset_uris.keys())

    cov_md_lines = ["", "## Measured Text Coverage & Safe-Zone DOM Readback", ""]
    for lg in langs:
        for pk, cv in (coverage_by_locale.get(lg) or {}).items():
            cov_md_lines.append(
                f"- `{lg}/{pk}`: text coverage `{cv['text_coverage_pct']}%` "
                f"(threshold <= `{cv['store_threshold_pct']}%`, pass=`{cv['within_threshold']}`)"
            )

    (stage / "compliance-report.json").write_text(
        json.dumps(
            {"skill": SKILL_NAME, "version": SKILL_VERSION, "locales": combined_reports},
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )
    (stage / "compliance-report.md").write_text(combined_md + "\n".join(cov_md_lines) + "\n", encoding="utf-8")

    size_manifest = {
        "skill": SKILL_NAME,
        "version": SKILL_VERSION,
        "app_name": first_meta["app_name"],
        "theme": args.theme,
        "langs": langs,
        "formats": formats,
        "jpg_enabled": bool(args.jpg),
        "files": manifest_files,
    }
    (stage / "size-manifest.json").write_text(
        json.dumps(size_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (stage / "size-manifest.md").write_text(_build_size_manifest_md(size_manifest), encoding="utf-8")

    meta = {
        "skill": SKILL_NAME,
        "version": SKILL_VERSION,
        "app_name": first_meta["app_name"],
        "theme": args.theme,
        "langs": langs,
        "formats": formats,
        "jpg": bool(args.jpg),
        "rendered_count": len(render_summary),
        "pages": render_summary,
        "fonts_used": {k: {str(w): f.family for w, f in v.items()} for k, v in plan.faces.items()},
        "assets_bound": sorted(asset_uris.keys()),
    }
    (stage / "run-meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return [
        f"Rendered {len(render_summary)} screenshot asset(s) ({len(manifest_files)} total image files) "
        f"in theme={args.theme} lang={','.join(langs)} formats={','.join(formats)} jpg={bool(args.jpg)}.",
        f"Outputs written to {args.out} (manifest: size-manifest.md/.json, audit: compliance-report.md/.json).",
    ]


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.check_env:
        try:
            code, _ = check_environment(args)
        except UserError as err:
            return fail(str(err))
        if code == 0:
            console("All tools found. Environment ready. Run with your brief and --out <folder>.")
        return code
    if not args.brief or not args.out:
        parser.error("pass --brief <brief.json> and --out <output folder>")
    try:
        code, tools = check_environment(args)
    except UserError as err:
        return fail(str(err))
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
            f"Could not read or write a file: {getattr(error, 'filename', '') or ''} ({error.strerror or error}).",
        )
    for line in lines or []:
        console(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
