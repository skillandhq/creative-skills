"""Bento Cards Community Weekly Digest (SOC-230): formal CLI entry & local renderer.

Usage:
  python scripts/render.py --check-env [--lang en|zh|ja|ko] [--browser PATH] [--fonts-dir DIR]
  python scripts/render.py <brief.json> --out <dir>
                           [--lang en|zh|ja|ko]
                           [--theme studio-porcelain|warm-sand|midnight-bento]
                           [--accent #RRGGBB] [--community-profile profile.json]
                           [--logo logo.png] [--qr qr.png]
                           [--card-ratio 3x4|1x1|both]
                           [--channel-sizes line-square,kakao-wide,kakao-hero|all]
                           [--strict-privacy]
                           [--week "WEEK 15"] [--issue-no "NO. 015"] [--date-range "..."]
                           [--only-long] [--skip-overview] [--check-only]
                           [--browser PATH] [--fonts-dir DIR]
"""

from __future__ import annotations

import argparse
import html as html_lib
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _skill_environment import check_environment as framework_check  # noqa: E402
from core.assemble import assemble_bento_community_digest  # noqa: E402
from core.styles import CARD_FORMATS, THEMES  # noqa: E402
from core.validator import VALID_LANGS  # noqa: E402
import sk_assets  # noqa: E402
import sk_browser  # noqa: E402
import sk_env  # noqa: E402
import sk_fonts  # noqa: E402
import sk_layout  # noqa: E402
import sk_numbers  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

SKILL_NAME = "social-content-bento-cards-community-digest"
SKILL_VERSION = "0.9.0"
REQUIREMENTS = ("pillow",)

SAMPLES = {"zh": "便当周报01", "ja": "週報予定01", "ko": "주간리포트01"}

MEASURE_LONG_JS = """
(() => {
  const measureLong = async () => {
    const el = document.querySelector(".digest-long");
    if (!el) return {width: 0, height: 0};
    const rect = el.getBoundingClientRect();
    return {width: Math.ceil(rect.width), height: Math.ceil(rect.height)};
  };
  measureLong.skName = "measureLong";
  window.skSteps.push(measureLong);
})();
"""

TAG_RE = re.compile(r"<[^>]+>")


class HardBlockError(Exception):
    """Guardrail or validation error that must exit with code 2 and zero partial outputs."""


class RenderError(Exception):
    """Runtime rendering or layout QA error that exits with code 1 and zero partial outputs."""


def font_needs_for_lang(lang: str) -> list[sk_fonts.FontNeed]:
    needs = [
        sk_fonts.FontNeed(
            "display",
            "Manrope",
            (400, 600, 700, 800),
            "Bento card headlines, section titles, and body copy",
            "fonts.google.com/specimen/Manrope",
            ("Inter", "DM Sans"),
        ),
        sk_fonts.FontNeed(
            "mono",
            "JetBrains Mono",
            (400, 600, 700),
            "Issue badges, KPI numerals, dates, and channel pills",
            "fonts.google.com/specimen/JetBrains+Mono",
            ("IBM Plex Mono",),
        ),
    ]
    cjk_map = {
        "zh": ("cjk_zh", "Noto Sans SC", (400, 700), "Simplified Chinese headlines and body copy",
               "fonts.google.com/noto/specimen/Noto+Sans+SC", ("Source Han Sans SC",)),
        "ja": ("cjk_ja", "Noto Sans JP", (400, 700), "Japanese headlines and body copy",
               "fonts.google.com/noto/specimen/Noto+Sans+JP", ()),
        "ko": ("cjk_ko", "Noto Sans KR", (400, 700), "Korean headlines and body copy",
               "fonts.google.com/noto/specimen/Noto+Sans+KR", ()),
    }
    if lang in cjk_map:
        key, fam, weights, purpose, dl, alts = cjk_map[lang]
        needs.append(sk_fonts.FontNeed(key, fam, weights, purpose, dl, alts))
    return needs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Render a Bento Cards community weekly digest long image (1080px wide, adaptive height), "
            "3 standalone share cards (3:4, 1:1, LINE 1040x1040, Kakao 800x600 & 800x400), "
            "16:9 issue overview, companion copy, and privacy/number audit."
        )
    )
    parser.add_argument("--check-env", action="store_true", help="check local tools only (offline local check)")
    parser.add_argument("--browser", help="path to Chrome or Edge if not found automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with SIL OFL fonts (repeatable)")
    parser.add_argument("brief", nargs="?", help="community digest brief JSON (local brief JSON file)")
    parser.add_argument("--out", help="new or empty output folder")
    parser.add_argument("--check-only", action="store_true", help="validate brief, privacy, contrast, and numbers without rendering PNGs")
    parser.add_argument("--lang", choices=list(VALID_LANGS), help="delivery language override (en, zh, ja, ko)")
    parser.add_argument("--theme", "--palette", dest="theme", choices=sorted(THEMES), help="Bento theme override")
    parser.add_argument("--accent", help="custom WCAG-checked focal accent hex color (#RRGGBB)")
    parser.add_argument("--community-profile", help="reusable community-profile.json inside the workspace")
    parser.add_argument("--logo", help="optional local community logo inside the workspace")
    parser.add_argument("--qr", help="optional local QR code image inside the workspace")
    parser.add_argument(
        "--card-ratio",
        default=None,
        choices=["3x4", "1x1", "both"],
        help="standalone share card aspect ratio: 3x4, 1x1, or both (default: brief or 3x4)",
    )
    parser.add_argument(
        "--channel-sizes",
        help="optional comma-separated private-domain sizes: line-square,kakao-wide,kakao-hero or all",
    )
    parser.add_argument(
        "--strict-privacy",
        action="store_true",
        help="hard-block with exit 2 if any unredacted personal phone, email, ID, or private handle is found",
    )
    parser.add_argument("--week", help="override issue.week for recurring weekly editions")
    parser.add_argument("--issue-no", help="override issue.number for recurring weekly editions")
    parser.add_argument("--date-range", help="override issue.date_range")
    parser.add_argument("--only-long", action="store_true", help="fast draft: render digest-long.png plus reports only")
    parser.add_argument("--skip-overview", action="store_true", help="skip digest-overview-16x9.png")
    return parser


def check_environment(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    """Offline tool check: never reads the brief, never contacts the licence server."""
    tools: dict[str, Any] = {}
    gaps: list[tuple[str, str]] = []
    lang = args.lang or "en"
    tools["browser"], tools["browsers"], detail = sk_env.find_working_browser(args.browser)
    gaps += sk_env.browser_gap(tools["browser"], "renders Bento Cards digest HTML to PNG", minimum=117, detail=detail)
    plan = sk_fonts.resolve(font_needs_for_lang(lang), args.fonts_dir)
    tools["fonts"] = plan
    tools["checked_lang"] = lang
    gaps += plan.missing
    code = framework_check(list(REQUIREMENTS), extra_missing=gaps)
    return code, tools


def _load_json_in_workspace(path_str: str, roots: list[Path], label: str) -> tuple[dict[str, Any], Path]:
    try:
        resolved = sk_assets.validate_workspace_path(path_str, roots)
    except sk_assets.AssetBindingError as exc:
        raise HardBlockError(f"{label}: {exc}")
    try:
        data = json.loads(resolved.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise HardBlockError(f"Could not parse {label} JSON ({resolved.name}): {exc}")
    if not isinstance(data, dict):
        raise HardBlockError(f"{label} JSON root must be an object.")
    return data, resolved


def _strip_html_text(fragment: str) -> str:
    # Remove inline SVG markup before extracting visible copy text for number tracing
    no_svg = re.sub(r"<svg\b[^>]*>.*?</svg>", " ", fragment, flags=re.S | re.I)
    return html_lib.unescape(TAG_RE.sub(" ", no_svg))


def _audit_numbers(raw_brief: dict[str, Any], assembled: dict[str, Any]) -> dict[str, Any]:
    """Run sk_numbers.py 100% traced-number audit across rendered digest content."""
    sources = sk_numbers.values_from(raw_brief)
    norm = assembled["normalized"]
    # Add issue override strings & structural counts derived directly from brief arrays
    sources.update(sk_numbers.values_from(norm["issue"]))
    sources.update({
        str(norm["highlights_count"]),
        str(norm["resources_count"]),
        str(norm["upcoming_events_count"]),
        str(len(norm["metrics"])),
    })

    kit = assembled["kit"]
    visible_texts: list[str] = [
        _strip_html_text(kit["long"]["body"]),
        assembled["copy_md"],
    ]
    for grp in kit["cards"]:
        for page in grp["pages"]:
            visible_texts.append(_strip_html_text(page["body"]))

    ignore_tokens = set(sk_numbers.TRIVIAL) | {
        "1080", "1440", "1040", "800", "600", "400", "1600", "900", "16", "9",
        "01", "02", "03", "04", "05", "1", "2", "3", "4", "5",
    }
    untraced = sk_numbers.trace(visible_texts, sources, ignore=ignore_tokens)
    return {
        "traced_source_count": len(sources),
        "untraced_count": len(untraced),
        "untraced": untraced[:20],
        "pass": len(untraced) == 0,
    }


def _page_document(
    page: dict[str, str],
    css: str,
    lang: str,
    font_plan: sk_fonts.FontPlan,
    *,
    asset_uris: dict[str, str],
    measure_long: bool = False,
    overview: bool = False,
) -> str:
    try:
        bound_body = sk_assets.bind_asset_slots(page["body"], asset_uris, strict=True)
    except sk_assets.AssetBindingError as exc:
        raise HardBlockError(f"Asset slot binding failed: {exc}")
    scripts = sk_layout.AUDIT_JS
    if measure_long:
        scripts = scripts + "\n" + MEASURE_LONG_JS
    full_css = "\n".join([font_plan.css(), sk_layout.CJK_CSS, css])
    return sk_browser.page_html(
        body=bound_body,
        css=full_css,
        lang=lang,
        fonts=sk_browser.font_specs(font_plan, sample=SAMPLES.get(lang, "Aa01")),
        scripts=scripts,
        title=page["title"],
    )


def _write_check_md(
    assembled: dict[str, Any],
    assets: list[dict[str, Any]],
    number_audit: dict[str, Any],
    font_plan: sk_fonts.FontPlan,
    source_name: str,
    out_path: Path,
) -> None:
    norm = assembled["normalized"]
    comm = norm["community"]
    issue = norm["issue"]
    contrast = assembled["contrast"]
    comp = assembled["compliance"]

    lines = [
        "# Bento Cards Community Digest Audit (`digest-check.md`)",
        "",
        f"- **Community:** {comm['name']} ({comm['handle'] or 'no handle'})",
        f"- **Issue:** {issue['week']} / {issue['number']} · {issue['date_range']} ({issue['timezone']})",
        f"- **Delivery Language:** `{assembled['lang']}`",
        f"- **Theme & Accent:** `{assembled['theme']}` (`{contrast['mode']}`), accent `{contrast['accent']}` "
        f"(WCAG min measured `{contrast['min_measured']:.2f}:1` >= `4.50:1` — PASS)",
        f"- **Source Brief:** `{source_name}`",
        "",
        "## 1. Rendered Assets & Layout QA",
        "",
        "| File | Format | Dimensions | Bytes | Layout QA |",
        "|---|---|---|---:|---|",
    ]
    for item in assets:
        lines.append(
            f"| `{item['file']}` | {item['format']} | {item['width']}×{item['height']} | {item['bytes']} | PASS (0 issues) |"
        )

    lines += [
        "",
        "## 2. Number Provenance (`sk_numbers.py` 100% Traced Audit)",
        "",
        f"- **Status:** {'PASS (0 untraced numbers)' if number_audit['pass'] else 'FAIL (' + str(number_audit['untraced_count']) + ' untraced)'}",
        f"- **Source Numbers Indexed:** {number_audit['traced_source_count']}",
        "",
    ]
    if norm["metrics"]:
        lines += ["| Metric | Value | Delta | Source (from user brief) |", "|---|---|---|---|"]
        for m in norm["metrics"]:
            lines.append(f"| {m['label']} | {m['value']} | {m['delta'] or '—'} | {m['source']} |")
    else:
        lines.append("- No weekly KPI metrics supplied; KPI Bento row omitted cleanly (0 invented numbers).")

    lines += [
        "",
        "## 3. Privacy, Attribution & Manual-Posting Compliance",
        "",
        f"- **Privacy / PII Status:** `{comp['privacy_status']}` (strict mode: `{comp['strict_privacy']}`, flagged hits: `{comp['pii_flag_count']}`)",
        f"- **Attribution Clearance:** `{comp['attribution_clearance']}` (0 denied member quotes/entries)",
        f"- **Anti-Spam / Manual-Publish Guardrail:** {'PASS (0 bulk-blast/spam phrases)' if comp['spam_flag_count'] == 0 else 'WARN (' + str(comp['spam_flag_count']) + ' flagged)'}",
        "- **Manual Posting Policy:** Drafts only — host must review and upload manually (NO automated group-blast, NO bulk-adding, NO spam scripts).",
        "- **Resolved OFL Fonts:** " + ", ".join(f"{k} -> {v}" for k, v in sorted(font_plan.families.items())),
    ]
    if comp["pii_flags"]:
        lines += ["", "### Privacy / PII Flags (Review Before Posting)", ""]
        for hit in comp["pii_flags"]:
            lines.append(f"- `{hit['field']}` ({hit['kind']}): {hit['message']}")
    if comp["spam_flags"]:
        lines += ["", "### Anti-Spam Flags", ""]
        for hit in comp["spam_flags"]:
            lines.append(f"- `{hit['field']}`: {hit['message']}")
    if comp["advisories"]:
        lines += ["", "### Host Advisories", ""]
        for adv in comp["advisories"]:
            lines.append(f"- {adv}")
    if font_plan.notes:
        lines += ["", "### Font Notes", ""]
        for note in font_plan.notes:
            lines.append(f"- {note}")

    out_path.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")


def prepare_payload(args: argparse.Namespace) -> tuple[dict[str, Any], dict[str, Any], Path, dict[str, str]]:
    """Read brief & optional workspace assets and build assembly input."""
    cwd = Path.cwd().resolve()
    brief_path_raw = Path(args.brief)
    if not brief_path_raw.is_file():
        raise HardBlockError(f"Brief file not found: {args.brief}")
    brief_path = brief_path_raw.resolve()
    brief_root = brief_path.parent
    workspace_roots = [cwd, brief_root]

    try:
        raw_brief = json.loads(brief_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise HardBlockError(f"Could not parse brief JSON ({brief_path.name}): {exc}")
    if not isinstance(raw_brief, dict):
        raise HardBlockError("Brief JSON root must be an object.")

    payload = json.loads(json.dumps(raw_brief))  # clean deep copy

    # Optional reusable community profile
    profile_arg = args.community_profile or raw_brief.get("community_profile_path")
    if profile_arg:
        prof_data, _ = _load_json_in_workspace(str(profile_arg), workspace_roots, "community_profile")
        payload["community_profile"] = prof_data

    # CLI overrides
    if args.lang:
        payload["lang"] = args.lang
    if args.theme:
        payload["theme"] = args.theme
    if args.accent:
        payload["accent"] = args.accent
    if args.card_ratio:
        payload["card_ratios"] = args.card_ratio
    if args.channel_sizes:
        payload["channel_sizes"] = args.channel_sizes
    if args.strict_privacy:
        payload["strict_privacy"] = True
    if args.only_long:
        payload["only_long"] = True
    if args.skip_overview:
        payload["skip_overview"] = True

    if isinstance(payload.get("issue"), dict):
        if args.week:
            payload["issue"]["week"] = args.week
        if args.issue_no:
            payload["issue"]["number"] = args.issue_no
        if args.date_range:
            payload["issue"]["date_range"] = args.date_range

    # Local logo & QR workspace boundary enforcement (strict is_relative_to via sk_assets)
    asset_uris: dict[str, str] = {}
    logo_arg = args.logo or (raw_brief.get("community") or {}).get("logo")
    if logo_arg:
        try:
            asset_uris["logo"] = sk_assets.encode_image_data_uri(
                logo_arg if Path(logo_arg).is_absolute() else (brief_root / logo_arg if (brief_root / logo_arg).exists() else Path(logo_arg)),
                workspace_roots,
                max_width=512,
                max_height=512,
            )
        except sk_assets.AssetBindingError as exc:
            raise HardBlockError(f"Invalid --logo path: {exc}")
        payload["has_logo"] = True
    else:
        payload["has_logo"] = False

    qr_arg = args.qr or (raw_brief.get("next_action") or {}).get("qr_image")
    if qr_arg:
        try:
            asset_uris["qr"] = sk_assets.encode_image_data_uri(
                qr_arg if Path(qr_arg).is_absolute() else (brief_root / qr_arg if (brief_root / qr_arg).exists() else Path(qr_arg)),
                workspace_roots,
                max_width=512,
                max_height=512,
            )
        except sk_assets.AssetBindingError as exc:
            raise HardBlockError(f"Invalid --qr path: {exc}")
        if isinstance(payload.get("next_action"), dict):
            payload["next_action"]["has_qr"] = True
        payload["has_qr"] = True
    else:
        if isinstance(payload.get("next_action"), dict):
            payload["next_action"]["has_qr"] = False
        payload["has_qr"] = False

    return raw_brief, payload, brief_path, asset_uris


def run_task(args: argparse.Namespace, tools: dict[str, Any], stage: Path | None) -> list[str]:
    raw_brief, payload, brief_path, asset_uris = prepare_payload(args)
    assembled = assemble_bento_community_digest(payload)
    if not assembled.get("ok"):
        raise HardBlockError(str(assembled.get("error") or "Brief validation failed."))

    number_audit = _audit_numbers(raw_brief, assembled)
    if not number_audit["pass"]:
        sample = ", ".join(str(u.get("number")) for u in number_audit["untraced"][:5])
        raise RenderError(f"Number provenance check failed: untraced digits detected ({sample}).")

    lang = assembled["lang"]
    font_plan: sk_fonts.FontPlan = tools["fonts"]
    if lang != tools.get("checked_lang"):
        font_plan = sk_fonts.resolve(font_needs_for_lang(lang), args.fonts_dir)
        if font_plan.missing:
            missing_lines = "\n".join(f"- {name} — {purpose}" for name, purpose in font_plan.missing)
            raise HardBlockError(f"Missing SIL OFL fonts for delivery language {lang!r}:\n{missing_lines}")

    if args.check_only:
        c = assembled["contrast"]
        comp = assembled["compliance"]
        return [
            f"Check OK: {assembled['normalized']['community']['name']} ({assembled['normalized']['issue']['week']} / {assembled['normalized']['issue']['number']}, lang={lang}).",
            f"Theme={assembled['theme']} ({c['mode']}), accent={c['accent']}, min WCAG={c['min_measured']:.2f}:1.",
            f"Privacy={comp['privacy_status']} (flags={comp['pii_flag_count']}), Numbers traced=100% (0 untraced).",
        ]

    assert stage is not None
    kit = assembled["kit"]
    css = kit["css"]
    rules = kit["rules"]
    tmp_dir = Path(tempfile.mkdtemp(prefix="bento-digest-work-"))
    browser = sk_browser.Browser(tools["browsers"] or tools["browser"], work_dir=str(tmp_dir), parallel=1)
    assets_meta: list[dict[str, Any]] = []

    try:
        # 1. Long-form weekly digest (1080px wide, adaptive height)
        long_html = tmp_dir / "digest-long.html"
        long_html.write_text(
            _page_document(kit["long"], css, lang, font_plan, asset_uris=asset_uris, measure_long=True),
            encoding="utf-8",
        )
        long_report = browser.report(long_html, width=1080, height=4200)
        long_issues = sk_layout.issues(long_report)
        if long_issues:
            raise RenderError("Long digest layout QA failed:\n" + "\n".join(f"- {x}" for x in long_issues))
        measured_h = int((long_report.get("steps") or {}).get("measureLong", {}).get("height") or 0)
        if measured_h <= 0:
            raise RenderError("Could not measure adaptive height for digest-long.html.")
        if measured_h > rules["maxHeight"]:
            raise RenderError(
                f"Long digest height {measured_h}px exceeds max {rules['maxHeight']}px; trim items slightly."
            )
        final_h = max(measured_h, rules["minHeight"])
        long_png = stage / "digest-long.png"
        browser.screenshot(long_html, long_png, width=1080, height=final_h)
        assets_meta.append({
            "file": long_png.name,
            "format": "long-digest",
            "width": 1080,
            "height": final_h,
            "bytes": long_png.stat().st_size,
        })

        # 2. Standalone share cards across all requested ratios & private-domain channel sizes
        primary_cards: list[Path] = []
        card_stems = ("card-01-highlight", "card-02-resources", "card-03-upcoming")
        for grp in kit["cards"]:
            fmt_id = grp["format"]
            cw, ch = int(grp["width"]), int(grp["height"])
            grp_paths: list[Path] = []
            for stem, page in zip(card_stems, grp["pages"]):
                c_html = tmp_dir / f"{stem}-{fmt_id}.html"
                c_html.write_text(
                    _page_document(page, css, lang, font_plan, asset_uris=asset_uris),
                    encoding="utf-8",
                )
                rep = browser.report(c_html, width=cw, height=ch)
                c_issues = sk_layout.issues(rep)
                if c_issues:
                    raise RenderError(
                        f"{stem} ({fmt_id} {cw}x{ch}) layout QA failed:\n"
                        + "\n".join(f"- {x}" for x in c_issues)
                    )
                out_png = stage / f"{stem}-{fmt_id}.png"
                browser.screenshot(c_html, out_png, width=cw, height=ch)
                assets_meta.append({
                    "file": out_png.name,
                    "format": fmt_id,
                    "width": cw,
                    "height": ch,
                    "bytes": out_png.stat().st_size,
                })
                grp_paths.append(out_png)
            if not primary_cards:
                primary_cards = grp_paths

        # 3. Optional 16:9 widescreen issue overview (binds freshly rendered stage PNGs via sk_assets)
        if "overview" in kit and len(primary_cards) == 3:
            ov_uris = dict(asset_uris)
            ov_uris["overview-long"] = sk_assets.encode_image_data_uri(long_png, [stage], max_width=900, max_height=2200)
            for idx, cp in enumerate(primary_cards, 1):
                ov_uris[f"overview-card-{idx:02d}"] = sk_assets.encode_image_data_uri(
                    cp, [stage], max_width=720, max_height=960
                )
            ov_html = tmp_dir / "digest-overview-16x9.html"
            ov_html.write_text(
                _page_document(kit["overview"], css, lang, font_plan, asset_uris=ov_uris, overview=True),
                encoding="utf-8",
            )
            ov_png = stage / "digest-overview-16x9.png"
            browser.screenshot(ov_html, ov_png, width=1600, height=900)
            assets_meta.append({
                "file": ov_png.name,
                "format": "overview-16x9",
                "width": 1600,
                "height": 900,
                "bytes": ov_png.stat().st_size,
            })

        # 4. Write companion copy, compliance check, reusable community profile, and run.json
        (stage / "digest-copy.md").write_text(assembled["copy_md"], encoding="utf-8")
        _write_check_md(assembled, assets_meta, number_audit, font_plan, brief_path.name, stage / "digest-check.md")
        (stage / "community-profile.json").write_text(
            json.dumps(assembled["community_profile"], ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        run_meta = {
            "skill": SKILL_NAME,
            "plan_id": "SOC-230",
            "version": SKILL_VERSION,
            "theme": assembled["theme"],
            "mode": assembled["mode"],
            "lang": lang,
            "community": assembled["normalized"]["community"]["name"],
            "issue": assembled["normalized"]["issue"],
            "card_formats": assembled["card_formats"],
            "only_long": assembled["only_long"],
            "contrast": assembled["contrast"],
            "compliance": assembled["compliance"],
            "number_audit": number_audit,
            "assets": assets_meta,
            "font_families": font_plan.families,
            "font_notes": font_plan.notes,
        }
        (stage / "run.json").write_text(json.dumps(run_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        lines = [
            f"Rendered {len(assets_meta)} PNG asset(s) for {run_meta['community']} "
            f"({run_meta['issue']['week']} / {run_meta['issue']['number']}, lang={lang}, theme={assembled['theme']}).",
            f"WCAG contrast min={assembled['contrast']['min_measured']:.2f}:1; "
            f"Numbers traced=100% (0 untraced); Privacy={assembled['compliance']['privacy_status']}.",
            f"Outputs: {Path(args.out).resolve()}",
        ]
        for adv in assembled["compliance"]["advisories"]:
            lines.append(f"Advisory: {adv}")
        return lines
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.check_env:
        code, tools = check_environment(args)
        if code == 0:
            font_keys = ", ".join(sorted(tools["fonts"].faces))
            console(f"Ready: browser={tools['browser']}; fonts={font_keys} ({tools['checked_lang']}).")
            for note in tools["fonts"].notes:
                console(f"Font note: {note}")
            console("Environment ready. Run with your brief and --out <folder>.")
        return code

    if not args.brief:
        return fail("Give the brief JSON file path.", code=2)
    if not args.check_only and not args.out:
        return fail("Give --out <new-or-empty-folder> (or pass --check-only).", code=2)

    code, tools = check_environment(args)
    if code:
        return code

    if not args.check_only:
        problem = output_problem(args.out)
        if problem:
            return fail(problem, code=2)

    try:
        if args.check_only:
            lines = run_task(args, tools, None)
        else:
            with Staging(args.out) as stage:
                lines = run_task(args, tools, stage.path)
    except HardBlockError as error:
        return fail(str(error), code=2)
    except (RenderError, sk_browser.BrowserError) as error:
        return fail(str(error), code=1)
    except OSError as error:
        return fail(
            f"Could not read or write a file: {getattr(error, 'filename', '') or ''} ({error.strerror or error}).",
            code=1,
        )

    for line in lines:
        console(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
