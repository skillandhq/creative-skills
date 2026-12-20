"""Formal entry point for Dashboard Panels Data Report Deck (PPT-155).

Usage:
    python -B scripts/render.py --check-env [--lang en|zh] [--no-preview] [--soffice PATH] [--browser PATH] [--fonts-dir DIR]
    python -B scripts/render.py brief.json <new-or-empty-dir>
        [--theme slate-analytics|obsidian-terminal|ivory-executive] [--lang en|zh] [--size 16:9|4:3]
        [--accent #RRGGBB] [--csv metrics.csv] [--no-preview] [--soffice PATH] [--browser PATH] [--fonts-dir DIR]
    python -B scripts/render.py --export-snapshots <out.json>
    python -B scripts/render.py --export-golden <out-dir>
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

from _core_assembly import SUPPORTED_LANGS, SUPPORTED_SIZES, plan_deck  # noqa: E402
from _lo_preview import render_previews_via_libreoffice  # noqa: E402
from _pptx_builder import build_pptx_from_ir  # noqa: E402
from _skill_environment import check_environment as framework_check  # noqa: E402
import sk_env  # noqa: E402
import sk_fonts  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

SKILL_NAME = "presentation-reporting-dashboard-panels-data-report-deck"
SKILL_VERSION = "0.9.0"
THEMES_PATH = SKILL_DIR / "assets" / "styles" / "analytics-themes.json"
THEMES = ("slate-analytics", "obsidian-terminal", "ivory-executive")

_SENSITIVE_KEY_RE = re.compile(r"(password|secret|token|api[_-]?key|ssn|id[_-]?card|credit[_-]?card|bank[_-]?account|phone|mobile|email)", re.IGNORECASE)
_EMAIL_VAL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


class UserError(Exception):
    """Actionable input or CLI error."""


def _font_needs(lang: str) -> list[sk_fonts.FontNeed]:
    needs = [
        sk_fonts.FontNeed(
            "body",
            "Noto Sans",
            (400, 700),
            "analytics dashboard typography and tabular numerals",
            "fonts.google.com/noto/specimen/Noto+Sans",
        )
    ]
    if lang == "zh":
        needs.append(
            sk_fonts.FontNeed(
                "cjk",
                "Noto Sans SC",
                (400, 700),
                "Simplified Chinese analytics report text",
                "fonts.google.com/noto/specimen/Noto+Sans+SC",
            )
        )
    return needs


def _discover_font_dirs(extra: list[str] | None) -> list[Path]:
    dirs: list[Path] = []
    local_fonts = Path.cwd() / "fonts"
    if local_fonts.is_dir():
        dirs.append(local_fonts)
    bundled = SKILL_DIR / "fonts"
    if bundled.is_dir():
        dirs.append(bundled)
    for raw in extra or []:
        p = Path(raw).expanduser()
        if p.is_dir():
            dirs.append(p)
    return dirs


def _scan_sensitive_fields(obj, path: str = "") -> list[str]:
    """Local pre-flight warning for accidental PII/credential fields before assembly."""
    hits: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            cur = f"{path}.{k}" if path else str(k)
            if _SENSITIVE_KEY_RE.search(str(k)):
                hits.append(f"sensitive key name '{cur}'")
            hits.extend(_scan_sensitive_fields(v, cur))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            hits.extend(_scan_sensitive_fields(item, f"{path}[{idx}]"))
    elif isinstance(obj, str) and _EMAIL_VAL_RE.search(obj):
        hits.append(f"email-like value at '{path}'")
    return hits


def _load_metrics_csv(csv_path: Path) -> list[dict]:
    """Parse an optional CSV KPI table (name,unit,current,prior,target,basis,higher_is_better,note)."""
    rows: list[dict] = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for idx, r in enumerate(reader):
            name = (r.get("name") or r.get("metric") or "").strip()
            if not name:
                continue
            def _opt_float(key: str) -> float | None:
                raw = (r.get(key) or "").strip()
                if not raw:
                    return None
                return float(raw.replace(",", ""))

            cur = _opt_float("current")
            if cur is None:
                raise UserError(f"CSV row {idx + 2} ('{name}') missing numeric 'current' value.")
            hib_raw = (r.get("higher_is_better") or "true").strip().lower()
            rows.append({
                "id": (r.get("id") or f"csv_kpi_{idx + 1}").strip(),
                "name": name,
                "unit": (r.get("unit") or "").strip(),
                "current": cur,
                "prior": _opt_float("prior"),
                "target": _opt_float("target"),
                "decimals": int(r["decimals"]) if (r.get("decimals") or "").strip().isdigit() else (1 if (r.get("unit") or "").strip() == "%" else 0),
                "higher_is_better": hib_raw not in ("false", "0", "no"),
                "is_rate": (r.get("unit") or "").strip() == "%",
                "basis": (r.get("basis") or "").strip(),
                "note": (r.get("note") or "").strip(),
            })
    return rows


def check_local_tools(args) -> tuple[int, dict]:
    """Offline environment check: zero material reads, zero network calls."""
    lang = args.lang or "en"
    gaps: list[tuple[str, str]] = []
    soffice_bin = None
    browser_bin = None

    if not args.no_preview:
        soffice_bin = sk_env.find_soffice(args.soffice)
        gaps += sk_env.soffice_gap(soffice_bin, "renders real PPTX slides and native charts to PDF/SVG previews")
        browser_bin, _, detail = sk_env.find_working_browser(args.browser)
        gaps += sk_env.browser_gap(browser_bin, "rasterizes LibreOffice slide previews to PNG", detail=detail)

    font_dirs = _discover_font_dirs(args.fonts_dir)
    font_res = sk_fonts.resolve(_font_needs(lang), font_dirs)
    gaps += font_res.missing

    code = framework_check((), extra_missing=gaps)
    return code, {"soffice": soffice_bin, "browser": browser_bin, "font_dirs": font_dirs}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build editable Dashboard Panels Data Report PPTX with native editable OOXML charts, sparklines, funnel/cohort views, speaker notes, and CSV/MD data audit."
    )
    parser.add_argument("brief", nargs="?", type=Path, help="UTF-8 JSON analytics report brief")
    parser.add_argument("output", nargs="?", type=Path, help="New or empty output folder")
    parser.add_argument("--theme", choices=THEMES, help="Analytics theme (default: slate-analytics)")
    parser.add_argument("--lang", choices=SUPPORTED_LANGS, help="Deliverable language: en or zh")
    parser.add_argument("--size", choices=SUPPORTED_SIZES, help="Slide aspect ratio: 16:9 (default) or 4:3")
    parser.add_argument("--accent", help="Optional custom brand accent hex (#RRGGBB)")
    parser.add_argument("--csv", type=Path, help="Optional UTF-8 CSV KPI table to merge/replace brief metrics")
    parser.add_argument("--soffice", help="Explicit LibreOffice soffice executable path")
    parser.add_argument("--browser", help="Explicit Chrome or Edge executable path for PNG rasterization")
    parser.add_argument("--fonts-dir", action="append", default=[], help="Extra folder containing static Noto TTF/OTF fonts")
    parser.add_argument("--no-preview", action="store_true", help="Deliver PPTX, speaker notes, and CSV/MD data audit without LibreOffice PNG/PDF previews")

    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check-env", action="store_true", help="Check local tools offline before opening inputs")
    return parser


def _load_theme_dict(theme_id: str) -> dict:
    data = json.loads(THEMES_PATH.read_text(encoding="utf-8"))
    themes = data.get("themes") or {}
    if theme_id not in themes:
        raise UserError(f"Unknown theme '{theme_id}'. Choose one of: {', '.join(sorted(themes))}.")
    return themes[theme_id]


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.check_env:
        code, _ = check_local_tools(args)
        if code == 0:
            console("Environment OK.")
        return code

    if not args.brief or not args.output:
        parser.print_usage(sys.stderr)
        return fail("Provide both <brief.json> and <output-dir>, or use --check-env.", code=2)

    # Check local tools before opening user inputs
    env_code, env_info = check_local_tools(args)
    if env_code != 0:
        return env_code

    task_id = "local"
    prob = output_problem(args.output)
    if prob:
        return fail(prob, task=task_id, code=2)

    brief_path = args.brief.resolve()
    if not brief_path.is_file():
        return fail(f"Brief file not found: {brief_path}", task=task_id, code=2)

    try:
        raw_brief = json.loads(brief_path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        return fail(f"Could not parse brief JSON: {exc}", task=task_id, code=2)

    if not isinstance(raw_brief, dict):
        return fail("Brief JSON must be an object.", task=task_id, code=2)

    if args.csv:
        csv_p = args.csv.resolve()
        if not csv_p.is_file():
            return fail(f"CSV file not found: {csv_p}", task=task_id, code=2)
        try:
            csv_metrics = _load_metrics_csv(csv_p)
        except (OSError, ValueError, UserError) as exc:
            return fail(f"Could not parse metrics CSV: {exc}", task=task_id, code=2)
        if csv_metrics:
            raw_brief["metrics"] = csv_metrics

    privacy_notes = _scan_sensitive_fields(raw_brief)
    if privacy_notes:
        console("Privacy notice: detected potentially sensitive field(s) in local brief — consider anonymizing before sharing:")
        for pn in privacy_notes[:5]:
            console(f"  - {pn}")

    lang = args.lang or str(raw_brief.get("output_language") or "en").strip().lower()
    size = args.size or str(raw_brief.get("size") or "16:9").strip()
    theme_id = args.theme or str(raw_brief.get("theme") or "slate-analytics").strip()
    try:
        theme_dict = _load_theme_dict(theme_id)
    except UserError as exc:
        return fail(str(exc), task=task_id, code=2)

    payload = {
        "brief": raw_brief,
        "theme": theme_dict,
        "lang": lang,
        "size": size,
    }
    if args.accent:
        payload["accent"] = args.accent

    ir = plan_deck(payload)
    if not ir.get("ok"):
        console("Validation failed — no files were written:")
        for err in ir.get("validationErrors") or []:
            console(f"  - {err}")
        return 2

    primary_fonts_dir = env_info["font_dirs"][0] if env_info["font_dirs"] else None
    with Staging(args.output) as stage:
        stage_dir = stage.path
        build_info = build_pptx_from_ir(ir, stage_dir, fonts_dir=primary_fonts_dir)
        preview_info = {"rendered": False, "reason": "skipped via --no-preview", "pdf": None, "pngs": [], "sheet": None}
        if not args.no_preview:
            preview_info = render_previews_via_libreoffice(
                stage_dir / "deck.pptx",
                stage_dir,
                title=ir["meta"]["title"],
                size=size,
                soffice=env_info.get("soffice"),
                browser=env_info.get("browser"),
            )
        run_manifest = {
            "skill": SKILL_NAME,
            "version": SKILL_VERSION,
            "taskId": task_id,
            "theme": theme_id,
            "lang": lang,
            "size": size,
            "slides": build_info["slides"],
            "chartsInjected": build_info["chartsInjected"],
            "chartParityOk": build_info["chartParityOk"],
            "chartCellsMatched": build_info["chartCellsMatched"],
            "pptxBytes": build_info["bytes"],
            "pptxContentSha256": build_info["contentSha256"],
            "preview": preview_info,
            "warnings": ir.get("warnings") or [],
            "privacyNotices": privacy_notes,
        }
        (stage_dir / "run-summary.json").write_text(json.dumps(run_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(run_manifest, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
