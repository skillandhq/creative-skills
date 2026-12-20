"""Formal CLI entry for short-video-motion-frosted-glass-launch-film (VID-227).

Three-stage Frosted Glass Launch Film workflow:
  1. Offline tool check (`--check-env`, never reads brief/media, 0 license calls)
  3. Formal run (`--brief <json> --out <dir>`):
     - Stage 1 (`lint`): validates brief, duration (30-60s, or 12-20s via explicit
       `--preview-seconds`), UI screenshots (`is_relative_to` + resolution check),
       privacy/secret scan (`--strict-privacy` / `--redact-sensitive-text`),
       on-screen number verification via `sk_numbers.py`, and safe zones across
       `16x9`, `9x16`, and `1x1`.
     - Stage 2 (`preview`): binds local screenshots & optional logo strictly via
       `sk_assets.py` (`data-asset-id` + `HTMLParser` + `is_relative_to`), writes
       zero-dependency interactive `preview.html`, high-res Cover PNGs
       (`cover-16x9.png`, `cover-9x16.png`, `cover-1x1.png`), `storyboard.json/.md`,
       4-language SRT/ASS subtitles (`subtitles/`), `audit-report.json/.md`, and
       re-renderable `project/` folder (`brief.json`, `timeline.json`, `render-command.txt`).
     - Stage 3 (`export`): deterministic `seek(t)` frame rendering via headless
       Chrome + FFmpeg H.264 BT.709 `yuv420p` MP4 encoding across `16x9`, `9x16`, `1x1`
       (silent by default, optional `--bgm` with `is_relative_to` + license notice;
       graceful `--preview-only` fallback without FFmpeg).
"""

from __future__ import annotations

import argparse
import html as html_lib
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _skill_environment import check_environment as framework_check  # noqa: E402
from core import assembly as core_assembly  # noqa: E402
from core import audit as core_audit  # noqa: E402
import fg_compositor  # noqa: E402
import sk_assets  # noqa: E402
import sk_browser  # noqa: E402
import sk_env  # noqa: E402
import sk_ffmpeg  # noqa: E402
import sk_fonts  # noqa: E402
import sk_motion  # noqa: E402
import sk_numbers  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

SKILL_NAME = "short-video-motion-frosted-glass-launch-film"
SKILL_VERSION = "0.1.0"
VALID_THEMES = ("arctic-glass", "aurora-obsidian", "sunset-prism")
VALID_ASPECTS = ("16x9", "9x16", "1x1")
VALID_LANGS = ("en", "zh", "ja", "ko")
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".svg"}
AUDIO_SUFFIXES = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"}
REQUIREMENTS = ("pillow",)
TAG_RE = re.compile(r"<[^>]+>")


class UserError(Exception):
    """A fixable input, duration, privacy, or workspace boundary error (exit code 2)."""


def add_product_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--brief", help="launch brief JSON file (local brief JSON file)")
    parser.add_argument("--screen", action="append", default=[], help="local UI screenshot inside workspace (repeatable, 1-2)")
    parser.add_argument("--logo", help="optional local product logo (SVG/PNG/WebP inside workspace)")
    parser.add_argument("--bgm", help="optional local background music file inside workspace")
    parser.add_argument("--out", help="new or empty output folder")
    parser.add_argument("--aspects", default="", help="comma-separated ratios: 16x9,9x16,1x1")
    parser.add_argument("--theme", choices=VALID_THEMES, help="Frosted Glass palette preset")
    parser.add_argument("--accent", help="optional #RRGGBB accent color override (auto WCAG calibrated)")
    parser.add_argument("--duration", type=float, help="launch film duration in seconds (30.0-60.0, default 36.0)")
    parser.add_argument(
        "--preview-seconds",
        type=float,
        help="optional compact preview duration in seconds (12.0-20.0) for fast review cuts",
    )
    parser.add_argument("--fps", type=int, choices=(24, 30), help="frame rate (24 or 30, default 30)")
    parser.add_argument("--lang", choices=VALID_LANGS, help="output language (en, zh, ja, ko)")
    parser.add_argument("--crf", type=int, default=20, help="H.264 CRF quality (16-28, default 20)")
    parser.add_argument(
        "--strict-privacy",
        action="store_true",
        help="exit with code 2 and 0 partial outputs if any high or medium privacy finding appears in brief text",
    )
    parser.add_argument(
        "--redact-sensitive-text",
        action="store_true",
        help="auto-mask high-severity secrets in brief text with [REDACTED]",
    )
    parser.add_argument(
        "--preview-only",
        action="store_true",
        help="deliver lint-report.json, interactive preview.html, Cover PNGs, storyboard, SRT/ASS subtitles, audit-report, and project/ without FFmpeg",
    )
    parser.add_argument(
        "--export-snapshot",
        "--export-snapshots",
        dest="export_snapshot",
        help="export deterministic pure-core golden JSON snapshots to path and exit",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate a Frosted Glass Product Launch Film across 16:9, 9:16, and 1:1 (30-60s MP4, Cover PNGs, 4-language SRT/ASS subtitles, storyboard, audit report, and re-renderable project/)."
    )
    parser.add_argument("--check-env", action="store_true", help="check local tools only (offline local check)")
    parser.add_argument("--browser", help="path to Chrome or Edge if not found automatically")
    parser.add_argument("--ffmpeg", help="path to ffmpeg if not found automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with font files (repeatable)")
    add_product_arguments(parser)
    return parser


def font_needs(args: argparse.Namespace) -> list[sk_fonts.FontNeed]:
    mono = sk_fonts.FontNeed(
        "mono", "JetBrains Mono", (400, 700),
        "tabular launch metrics, version pills, and URL badges",
        "github.com/JetBrains/JetBrainsMono",
        alternates=("IBM Plex Mono", "Cascadia Mono", "DejaVu Sans Mono", "Consolas", "SF Mono", "Menlo"),
    )
    lang = getattr(args, "lang", None) or "en"
    if lang == "zh":
        sans = sk_fonts.FontNeed(
            "sans", "Noto Sans SC", (400, 700), "Simplified Chinese Frosted Glass launch headlines and captions",
            "fonts.google.com/noto/specimen/Noto+Sans+SC",
            alternates=("Microsoft YaHei", "PingFang SC", "Source Han Sans SC"),
        )
    elif lang == "ja":
        sans = sk_fonts.FontNeed(
            "sans", "Noto Sans JP", (400, 700), "Japanese Frosted Glass launch headlines and captions",
            "fonts.google.com/noto/specimen/Noto+Sans+JP",
            alternates=("Yu Gothic", "Hiragino Sans", "MS Gothic", "Noto Sans SC"),
        )
    elif lang == "ko":
        sans = sk_fonts.FontNeed(
            "sans", "Noto Sans KR", (400, 700), "Korean Frosted Glass launch headlines and captions",
            "fonts.google.com/noto/specimen/Noto+Sans+KR",
            alternates=("Malgun Gothic", "Apple SD Gothic Neo"),
        )
    else:
        sans = sk_fonts.FontNeed(
            "sans", "Inter", (400, 700), "English Frosted Glass keynote headlines, callouts, and captions",
            "fonts.google.com/specimen/Inter",
            alternates=("IBM Plex Sans", "DM Sans", "Noto Sans", "Segoe UI", "Helvetica Neue"),
        )
    return [mono, sans]


def check_environment(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    """Offline tool check: never reads brief or user media, 0 license calls."""
    tools: dict[str, Any] = {}
    gaps: list[tuple[str, str]] = []
    requirements = list(REQUIREMENTS)

    chosen, browsers, detail = sk_env.find_working_browser(args.browser)
    tools["browser"] = chosen
    tools["browsers"] = browsers
    gaps += sk_env.browser_gap(chosen, "renders Frosted Glass HTML/CSS/SVG scenes and Cover PNGs", detail=detail)

    ff = sk_env.find_ffmpeg(args.ffmpeg)
    tools["ffmpeg"] = ff
    if not args.preview_only:
        if ff:
            requirements.append("ffmpeg")
            gaps += sk_env.ffmpeg_gap(ff, ("libx264",), "encodes 16:9, 9:16, and 1:1 H.264 BT.709 launch film MP4s")
        else:
            gaps += sk_env.ffmpeg_gap(None, ("libx264",), "encodes launch film MP4s (or pass --preview-only)")

    plan = sk_fonts.resolve(font_needs(args), args.fonts_dir)
    tools["fonts"] = plan
    gaps += plan.missing

    code = framework_check(requirements, ffmpeg=tools.get("ffmpeg") or "ffmpeg", extra_missing=gaps)
    return code, tools


def _load_themes_cfg() -> dict[str, Any]:
    path = Path(__file__).resolve().parents[1] / "assets" / "styles" / "frosted-glass-launch-themes.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _resolve_workspace_file(raw_path: str, roots: list[Path], base_dir: Path, allowed_suffixes: set[str], label: str) -> Path:
    cand = Path(str(raw_path))
    if not cand.is_absolute():
        cand = base_dir / cand
    try:
        resolved = sk_assets.validate_workspace_path(cand, roots)
    except sk_assets.AssetBindingError as exc:
        raise UserError(f"Invalid {label} path ({exc}). Keep all media inside the current workspace.") from None
    if resolved.suffix.lower() not in allowed_suffixes:
        raise UserError(f"Unsupported {label} format `{resolved.suffix}` for `{resolved.name}`.")
    return resolved


def _parse_aspects(raw: str | None, fallback: Any = None) -> list[str]:
    if not raw:
        if isinstance(fallback, list) and fallback:
            raw = ",".join(str(x) for x in fallback)
        else:
            return list(VALID_ASPECTS)
    out: list[str] = []
    for item in raw.split(","):
        tok = item.strip().lower()
        if not tok:
            continue
        if tok not in VALID_ASPECTS:
            raise UserError(f"Unsupported aspect `{tok}`. Choose from {', '.join(VALID_ASPECTS)}.")
        if tok not in out:
            out.append(tok)
    if not out:
        raise UserError("At least one aspect (`16x9`, `9x16`, `1x1`) is required.")
    return out


def _scrub_brief_in_place(brief: dict[str, Any]) -> int:
    total = 0
    for k in (
        "product", "version", "releaseDate", "release_date", "headline", "tagline",
        "problemTitle", "problem_title", "shiftTitle", "shift_title",
        "ctaTitle", "cta_title", "ctaLabel", "cta_label", "url", "availability",
    ):
        if isinstance(brief.get(k), str):
            brief[k], n = core_audit.scrub_sensitive_text(brief[k])
            total += n
    for k in ("problemPoints", "problem_points", "shiftPoints", "shift_points", "sceneCaptions", "scene_captions"):
        if isinstance(brief.get(k), list):
            new_list = []
            for item in brief[k]:
                if isinstance(item, str):
                    s, n = core_audit.scrub_sensitive_text(item)
                    total += n
                    new_list.append(s)
                else:
                    new_list.append(item)
            brief[k] = new_list
    for feat in brief.get("features") or []:
        if not isinstance(feat, dict):
            continue
        for fk in ("badge", "title", "detail", "caption", "windowTitle", "window_title"):
            if isinstance(feat.get(fk), str):
                feat[fk], n = core_audit.scrub_sensitive_text(feat[fk])
                total += n
        if isinstance(feat.get("callouts"), list):
            new_c = []
            for c in feat["callouts"]:
                if isinstance(c, str):
                    s, n = core_audit.scrub_sensitive_text(c)
                    total += n
                    new_c.append(s)
                else:
                    new_c.append(c)
            feat["callouts"] = new_c
    return total


def _canonical_payload_from_brief(
    brief: dict[str, Any],
    *,
    lang: str,
    theme: str,
    accent: str | None,
    aspects: list[str],
    fps: int,
    duration: float | None,
    preview_seconds: float | None,
    has_logo: bool,
    screen_count: int,
    has_bgm: bool,
    strict_privacy: bool,
    redacted_text_count: int,
) -> dict[str, Any]:
    feats_out = []
    for f in brief.get("features") or []:
        if not isinstance(f, dict):
            continue
        feats_out.append({
            "badge": f.get("badge", ""),
            "title": f.get("title", ""),
            "detail": f.get("detail", ""),
            "windowTitle": f.get("windowTitle", f.get("window_title", "")),
            "callouts": f.get("callouts") or [],
            "caption": f.get("caption", ""),
        })
    return {
        "product": brief.get("product", ""),
        "version": brief.get("version", ""),
        "releaseDate": brief.get("releaseDate", brief.get("release_date", "")),
        "headline": brief.get("headline", ""),
        "tagline": brief.get("tagline", ""),
        "problemTitle": brief.get("problemTitle", brief.get("problem_title", "")),
        "problemPoints": brief.get("problemPoints", brief.get("problem_points")) or [],
        "shiftTitle": brief.get("shiftTitle", brief.get("shift_title", "")),
        "shiftPoints": brief.get("shiftPoints", brief.get("shift_points")) or [],
        "features": feats_out,
        "metrics": brief.get("metrics") or [],
        "metricsTitle": brief.get("metricsTitle", brief.get("metrics_title", "")),
        "metricsSub": brief.get("metricsSub", brief.get("metrics_sub", "")),
        "ctaTitle": brief.get("ctaTitle", brief.get("cta_title", "")),
        "ctaLabel": brief.get("ctaLabel", brief.get("cta_label", "")),
        "availability": brief.get("availability", ""),
        "url": brief.get("url", ""),
        "sceneCaptions": brief.get("sceneCaptions", brief.get("scene_captions")) or [],
        "lang": lang,
        "theme": theme,
        "accent": accent,
        "aspects": aspects,
        "fps": fps,
        "duration": duration,
        "previewSeconds": preview_seconds,
        "hasLogo": has_logo,
        "screenCount": screen_count,
        "hasBgm": has_bgm,
        "aiGeneratedScreens": bool(brief.get("aiGeneratedScreens", brief.get("ai_generated_screens", False))),
        "strictPrivacy": strict_privacy,
        "redactedTextCount": redacted_text_count,
    }


def run_task(args: argparse.Namespace, tools: dict[str, Any], stage: Path, task: str) -> list[str]:
    brief_path = Path(args.brief).expanduser().resolve()
    if not brief_path.is_file():
        raise UserError(f"Brief file not found: {brief_path.name}")
    try:
        brief = json.loads(brief_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise UserError(f"Could not parse brief JSON ({exc}).") from None
    if not isinstance(brief, dict):
        raise UserError("Brief JSON root must be an object.")

    # Workspace path boundary roots (`is_relative_to`)
    cwd_root = Path.cwd().resolve()
    if brief_path.parent.resolve().is_relative_to(cwd_root):
        workspace_roots = [cwd_root]
    else:
        workspace_roots = [cwd_root, brief_path.parent.resolve()]

    aspects = _parse_aspects(args.aspects, brief.get("aspects"))
    lang = args.lang or str(brief.get("lang") or "en").strip().lower()
    theme = args.theme or str(brief.get("theme") or "arctic-glass").strip()
    accent = args.accent or brief.get("accent")
    fps = int(args.fps or brief.get("fps") or 30)
    duration = args.duration if args.duration is not None else brief.get("duration")
    preview_seconds = args.preview_seconds if args.preview_seconds is not None else brief.get("preview_seconds", brief.get("previewSeconds"))
    crf = max(16, min(28, int(args.crf)))

    # Early privacy scan BEFORE opening media or rendering
    redacted_text_count = 0
    prelim_payload = _canonical_payload_from_brief(
        brief, lang=lang, theme=theme, accent=accent, aspects=aspects, fps=fps,
        duration=duration, preview_seconds=preview_seconds, has_logo=False,
        screen_count=1, has_bgm=False, strict_privacy=bool(args.strict_privacy),
        redacted_text_count=0,
    )
    priv_findings = core_audit.scan_privacy_fields(prelim_payload)
    high_priv = [f for f in priv_findings if f["severity"] == "high"]

    if args.redact_sensitive_text and high_priv:
        redacted_text_count = _scrub_brief_in_place(brief)
        prelim_payload = _canonical_payload_from_brief(
            brief, lang=lang, theme=theme, accent=accent, aspects=aspects, fps=fps,
            duration=duration, preview_seconds=preview_seconds, has_logo=False,
            screen_count=1, has_bgm=False, strict_privacy=bool(args.strict_privacy),
            redacted_text_count=redacted_text_count,
        )
        priv_findings = core_audit.scan_privacy_fields(prelim_payload)
        high_priv = [f for f in priv_findings if f["severity"] == "high"]

    if args.strict_privacy and priv_findings:
        summary = "; ".join(f"{f['field']} ({f['label']}: {f['excerpt']})" for f in priv_findings[:3])
        raise UserError(
            f"Strict privacy check blocked sensitive data in brief copy: {summary}. "
            "Clean the brief or re-run with --redact-sensitive-text."
        )
    if high_priv and not args.redact_sensitive_text:
        summary = "; ".join(f"{f['field']} ({f['label']}: {f['excerpt']})" for f in high_priv[:3])
        raise UserError(
            f"High-severity secret detected in brief copy: {summary}. "
            "Remove it or re-run with --redact-sensitive-text."
        )

    # Resolve UI screenshots (1-2 required!) & optional logo/BGM strictly inside workspace
    raw_screens = list(args.screen or []) or list(brief.get("screens") or [])
    if not raw_screens:
        raise UserError("At least 1 local UI screenshot is required (`screens` in brief.json or --screen <path>).")

    project_dir = stage / "project"
    assets_out = project_dir / "assets"
    assets_out.mkdir(parents=True, exist_ok=True)

    asset_files: dict[str, Path] = {}
    asset_uris: dict[str, str] = {}
    screen_checks: list[dict[str, Any]] = []

    for idx, raw_s in enumerate(raw_screens[:2], 1):
        src_s = _resolve_workspace_file(str(raw_s), workspace_roots, brief_path.parent, IMAGE_SUFFIXES, f"UI screenshot {idx}")
        dst_s = assets_out / f"screen-{idx:02d}{src_s.suffix.lower()}"
        shutil.copy2(src_s, dst_s)
        w_img, h_img = 0, 0
        if dst_s.suffix.lower() != ".svg":
            with Image.open(dst_s) as im:
                im = ImageOps.exif_transpose(im)
                w_img, h_img = im.size
            if w_img < 640 or h_img < 360:
                raise UserError(
                    f"UI screenshot `{src_s.name}` is too small ({w_img}x{h_img}). Provide crisp screenshots at least 640x360 (1280x800+ recommended)."
                )
        aid = f"screen_{idx:02d}"
        asset_files[aid] = dst_s
        asset_uris[aid] = sk_assets.encode_image_data_uri(dst_s, [assets_out], max_width=1920, max_height=1200)
        screen_checks.append({"id": aid, "file": dst_s.name, "width": w_img, "height": h_img})

    logo_raw = args.logo or brief.get("logo")
    has_logo = False
    if logo_raw:
        src_l = _resolve_workspace_file(str(logo_raw), workspace_roots, brief_path.parent, IMAGE_SUFFIXES, "product logo")
        dst_l = assets_out / f"brand-logo{src_l.suffix.lower()}"
        shutil.copy2(src_l, dst_l)
        asset_files["brand_logo"] = dst_l
        asset_uris["brand_logo"] = sk_assets.encode_image_data_uri(dst_l, [assets_out], max_width=512, max_height=512)
        has_logo = True

    bgm_raw = args.bgm or brief.get("bgm")
    bgm_path: Path | None = None
    if bgm_raw:
        src_bgm = _resolve_workspace_file(str(bgm_raw), workspace_roots, brief_path.parent, AUDIO_SUFFIXES, "BGM audio")
        bgm_path = assets_out / f"bgm{src_bgm.suffix.lower()}"
        shutil.copy2(src_bgm, bgm_path)

    # Pure-Function Core Assembly (JSON dict in -> JSON dict out)
    themes_cfg = _load_themes_cfg()
    pure_payload = _canonical_payload_from_brief(
        brief,
        lang=lang,
        theme=theme,
        accent=accent,
        aspects=aspects,
        fps=fps,
        duration=duration,
        preview_seconds=preview_seconds,
        has_logo=has_logo,
        screen_count=len(screen_checks),
        has_bgm=bgm_path is not None,
        strict_privacy=bool(args.strict_privacy),
        redacted_text_count=redacted_text_count,
    )
    try:
        assembled = core_assembly.assemble(pure_payload, themes_cfg)
    except ValueError as exc:
        raise UserError(str(exc)) from None

    # Local sk_numbers.py double-check of every rendered on-screen number against input brief
    allowed_sk_nums = sk_numbers.values_from(brief)
    rendered_strings: list[str] = []
    first_asp = assembled["aspects"][aspects[0]]
    for sc in first_asp["timeline"]["scenes"]:
        for lyr in sc.get("layers") or []:
            rendered_strings.append(html_lib.unescape(TAG_RE.sub(" ", str(lyr.get("html") or ""))))
    for row in assembled["storyboard"]:
        rendered_strings.append(str(row.get("caption") or ""))
    sk_unmatched = sk_numbers.trace(rendered_strings, allowed_sk_nums)

    # Re-resolve fonts for brief language if --lang omitted on CLI
    if not args.lang and lang != "en":
        tools["fonts"] = sk_fonts.resolve(font_needs(argparse.Namespace(lang=lang)), args.fonts_dir)

    # Stage 1: Offline Lint Precheck across all aspects
    lint_reports: dict[str, Any] = {}
    for asp, aobj in assembled["aspects"].items():
        rep = sk_motion.lint_timeline(
            {**aobj["timeline"], "css": assembled["sharedCss"]},
            asset_files=asset_files,
            workspace_roots=[stage],
        )
        lint_reports[asp] = rep
        if not rep["ok"]:
            raise UserError(f"Timeline lint failed for {asp}: {'; '.join(rep['errors'][:3])}")
    (stage / "lint-report.json").write_text(
        json.dumps({"ok": True, "screens": screen_checks, "aspects": lint_reports}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    # Write Audit Report (JSON + Markdown) including sk_numbers.py verification
    audit_rep = dict(assembled["auditReport"])
    audit_rep["skNumbersTrace"] = {"verified": len(sk_unmatched) == 0, "unmatched": sk_unmatched}
    audit_md = audit_rep.pop("markdown", "")
    audit_md += f"\n- **Local `sk_numbers.trace()` check:** `{'PASS (0 unmatched)' if not sk_unmatched else 'FAIL: ' + ', '.join(sk_unmatched)}`\n"
    (stage / "audit-report.json").write_text(json.dumps(audit_rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (stage / "audit-report.md").write_text(audit_md, encoding="utf-8")

    # Write Storyboard (JSON + Markdown) & 4-language Subtitles (SRT + ASS)
    (stage / "storyboard.json").write_text(
        json.dumps({"meta": assembled["meta"], "scenes": assembled["storyboard"]}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (stage / "storyboard.md").write_text(assembled["storyboardMarkdown"], encoding="utf-8")

    sub_dir = stage / "subtitles"
    sub_dir.mkdir(parents=True, exist_ok=True)
    for asp, sobj in assembled["subtitles"].items():
        (sub_dir / f"launch-{asp}-{lang}.srt").write_text(sobj["srt"], encoding="utf-8")
        (sub_dir / f"launch-{asp}-{lang}.ass").write_text(sobj["ass"], encoding="utf-8")
    # Also write primary root subtitles.srt & subtitles.ass (from first aspect) for instant convenience
    first_sub = assembled["subtitles"][aspects[0]]
    (stage / "subtitles.srt").write_text(first_sub["srt"], encoding="utf-8")
    (stage / "subtitles.ass").write_text(first_sub["ass"], encoding="utf-8")

    # Stage 2: Interactive Preview HTML + Re-renderable project/ folder
    fg_compositor.write_interactive_preview_html(
        assembled,
        stage / "preview.html",
        asset_uris=asset_uris,
        font_plan=tools.get("fonts"),
    )
    shutil.copy2(stage / "preview.html", project_dir / "preview.html")

    # Save normalized re-renderable project/ brief.json, timeline.json & render-command.txt
    rel_brief = dict(brief)
    rel_brief["screens"] = [f"assets/{sc['file']}" for sc in screen_checks]
    if has_logo:
        rel_brief["logo"] = f"assets/{asset_files['brand_logo'].name}"
    if bgm_path is not None:
        rel_brief["bgm"] = f"assets/{bgm_path.name}"
    rel_brief["theme"] = theme
    rel_brief["lang"] = lang
    rel_brief["fps"] = fps
    rel_brief["aspects"] = aspects
    if preview_seconds is not None:
        rel_brief["preview_seconds"] = assembled["meta"]["duration"]
    else:
        rel_brief["duration"] = assembled["meta"]["duration"]
    (project_dir / "brief.json").write_text(json.dumps(rel_brief, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (project_dir / "timeline.json").write_text(
        json.dumps(
            {
                "meta": assembled["meta"],
                "storyboard": assembled["storyboard"],
                "timelines": {asp: aobj["timeline"] for asp, aobj in assembled["aspects"].items()},
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    rerun_cmd = (
        f'python -B "<skill>/scripts/render.py" --brief project/brief.json --out rerender-out '
        f'--aspects {",".join(aspects)} --theme {theme} --lang {lang} --fps {fps} '
        + (f"--preview-seconds {assembled['meta']['duration']} " if preview_seconds is not None else f"--duration {assembled['meta']['duration']} ")
        + '\n'
    )
    (project_dir / "render-command.txt").write_text(rerun_cmd, encoding="utf-8")

    # Stage 3: Render Cover PNGs & H.264 BT.709 MP4s
    ff = sk_ffmpeg.FFmpeg(tools["ffmpeg"]) if (tools.get("ffmpeg") and not args.preview_only) else None
    profile_dir = stage / "_chrome_profile"
    work_dir = stage / "_work"
    profile_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    browser = sk_browser.Browser(tools.get("browsers") or tools["browser"], work_dir=str(profile_dir))
    comp_report = fg_compositor.export_launch_films(
        assembled,
        stage_dir=stage,
        keyframes_root=project_dir / "keyframes",
        work_dir=work_dir,
        browser=browser,
        ffmpeg=ff,
        bgm_path=bgm_path,
        asset_uris=asset_uris,
        font_plan=tools.get("fonts"),
        render_videos=not bool(args.preview_only),
        crf=crf,
    )

    shutil.rmtree(profile_dir, ignore_errors=True)
    shutil.rmtree(work_dir, ignore_errors=True)

    render_report = {
        "skill": SKILL_NAME,
        "version": SKILL_VERSION,
        "taskId": task,
        "mode": "preview-only" if args.preview_only else "full-launch-film",
        "meta": assembled["meta"],
        "covers": comp_report["covers"],
        "videos": comp_report["videos"],
        "keyframes": comp_report["keyframes"],
        "auditStatus": audit_rep["status"],
        "numbersVerified": bool(audit_rep["numberAudit"]["verified"] and not sk_unmatched),
    }
    (stage / "render-report.json").write_text(json.dumps(render_report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    notes = [
        f"Rendered Frosted Glass Launch Film ({theme}, {lang}, {assembled['meta']['duration']:.2f}s @ {fps}fps).",
        f"Cover PNGs: {', '.join(comp_report['covers'].values())} | Interactive preview: preview.html | Re-renderable: project/",
        f"Audit: audit-report.md (status={audit_rep['status']}, numbersVerified={render_report['numbersVerified']})",
    ]
    for asp, vrep in comp_report["videos"].items():
        notes.append(
            f"Video {asp}: {vrep['mp4']} ({vrep['width']}x{vrep['height']} @ {vrep['fps']}fps, "
            f"{vrep['duration']:.2f}s, audio={vrep['hasAudio']}, {vrep['bytes'] / (1024 * 1024):.2f} MiB)"
        )
    return notes


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.export_snapshot:
        themes_cfg = _load_themes_cfg()
        snaps = core_assembly.build_golden_cases(themes_cfg)
        out_p = Path(args.export_snapshot)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(snaps, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        return 0

    if args.check_env:
        code, _ = check_environment(args)
        return code

    if not args.brief or not args.out:
        return fail("Provide --brief and --out (or run --check-env first).")

    code, tools = check_environment(args)
    if code != 0:
        return code

    out_dir = Path(args.out).expanduser().resolve()
    prob = output_problem(out_dir)
    if prob:
        return fail(prob)

    # Local offline execution
    task = "local"
    try:
        with Staging(out_dir) as stage:
            assert stage.path is not None
            notes = run_task(args, tools, stage.path, task)
    except UserError as exc:
        return fail(str(exc), code=2)
    except sk_browser.BrowserError as exc:
        return fail(
            f"Browser rendering failed: {exc} Pass --browser <path> and retry.",
            code=2,
        )
    except sk_ffmpeg.FFmpegError as exc:
        return fail(
            f"FFmpeg encoding failed: {exc} Check --ffmpeg <path> or use --preview-only.",
            code=2,
        )
    except sk_assets.AssetBindingError as exc:
        return fail(f"Workspace asset security check failed: {exc}", code=2)

    for line in notes:
        console(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
