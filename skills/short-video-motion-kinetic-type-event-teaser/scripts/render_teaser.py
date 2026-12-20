"""Formal CLI entry for short-video-motion-kinetic-type-event-teaser (VID-164 — Style Series M).

Kinetic Type Event Teaser (动态大字 · 活动预告片) — HyperFrames 3-Stage M4-HTML-SVG Workflow:
  1. Offline environment check (`--check-env`, 0 material reads, 0 license calls)
  3. Formal delivery (`--brief <json>`, `--out <dir>`, `--mood`, `--ratio`, `--lang`):
     - Stage 1 (preflight): Event Fact Accuracy Guard (mandatory event_name, date_start, timezone,
       venue/format; ISO date & inverted range check), Event Photo Portrait Rights Guard
       (`contains_portraits` requires `portrait_rights_confirmed`), Photosensitive Strobe Guard
       (`<= 2.5 Hz`), Default Silent / Music License Guard, workspace `is_relative_to` boundary,
       non-empty `--out` reject.
     - Stage 2 (`--preview-only` / `--storyboard-only` / `--auto-degrade`): delivers `preview.html`
       (when not storyboard-only), `event-fact-sheet.md`, `lint-report.json/.md`, 4-lang
       `captions.srt` & `captions.ass`, and `storyboard.md/.json` without Chrome or FFmpeg.
     - Stage 3 (full): delivers `event-teaser.mp4` (14–20s, 30fps H.264 BT.709 `yuv420p` `+faststart`,
       silent by default), `cover.png`, `event-fact-sheet.md`, `lint-report.json/.md`,
       `captions.srt/.ass`, `storyboard.md/.json`, and single-file interactive `preview.html`.
"""

from __future__ import annotations

import argparse
from html.parser import HTMLParser
import json
import shutil
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _skill_environment import check_environment as framework_check  # noqa: E402
from core import (  # noqa: E402
    DEFAULT_BEAT_HZ,
    DEFAULT_BPM,
    MAX_FLASH_HZ,
    VALID_LANGS,
    VALID_MOODS,
    VALID_RATIOS,
    assemble_teaser,
)
import sk_assets  # noqa: E402
import sk_browser  # noqa: E402
import sk_env  # noqa: E402
import sk_ffmpeg  # noqa: E402
import sk_fonts  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

SKILL_NAME = "short-video-motion-kinetic-type-event-teaser"
SKILL_VERSION = "0.1.0"
IMAGE_EXTS = frozenset({".png", ".jpg", ".jpeg", ".webp", ".svg"})
AUDIO_EXTS = frozenset({".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg"})


class UserError(Exception):
    """Actionable input, fact-check, portrait-rights, strobe, boundary, or CLI problem (exit 2, 0 partial files)."""


class _SlotAuditParser(HTMLParser):
    """Verify every `data-asset-id` slot in assembled HTML/SVG before local hydration."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.slots: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for k, v in attrs:
            if k.lower() == "data-asset-id" and v:
                self.slots.add(v.strip())

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)


def _audit_assembled_slots(assembled: dict[str, Any]) -> list[str]:
    parser = _SlotAuditParser()
    parser.feed(str(assembled.get("coverHtml") or ""))
    timelines = [assembled.get("timeline")] + list((assembled.get("altTimelines") or {}).values())
    for tl in timelines:
        if not isinstance(tl, dict):
            continue
        for beat in tl.get("beats") or []:
            for k in ("bgHtml", "headHtml"):
                parser.feed(str(beat.get(k) or ""))
            for lk in ("linePlates", "statPlates", "cardPlates"):
                for item in beat.get(lk) or []:
                    parser.feed(str(item.get("html") or ""))
            for ok in ("subPlate", "pillsPlate", "datePlate", "tzPlate", "venuePlate", "titlePlate", "ctaPlate", "qrPlate", "marquee", "caption"):
                if isinstance(beat.get(ok), dict):
                    parser.feed(str(beat[ok].get("html") or ""))
    parser.close()
    return sorted(parser.slots)


def add_product_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--brief", help="Event brief JSON inside workspace")
    parser.add_argument("--out", help="new or empty output folder")
    parser.add_argument("--mood", choices=VALID_MOODS, help="Stage mood: config-obsidian-volt (default), keynote-ivory-ink, festival-vermilion-cream")
    parser.add_argument("--ratio", choices=VALID_RATIOS, help="Aspect ratio: 16:9 (default), 9:16, or 1:1")
    parser.add_argument("--lang", choices=VALID_LANGS, help="Language: en (default), zh, ja, ko")
    parser.add_argument("--fps", type=int, choices=(24, 30), help="Frame rate: 30 (default) or 24")
    parser.add_argument("--duration", type=float, help="Target teaser duration in seconds (14–20, default 15)")
    parser.add_argument("--bpm", type=float, help=f"Speech/rhythm tempo in BPM (default {DEFAULT_BPM:.0f}; visual pulse strictly <= {MAX_FLASH_HZ:.1f} Hz)")
    parser.add_argument("--beat-hz", type=float, help=f"Visual kinetic pulse cadence in Hz (default {DEFAULT_BEAT_HZ}, hard ceiling <= {MAX_FLASH_HZ})")
    parser.add_argument("--brand-profile", help="optional brand profile JSON inside workspace (auto WCAG >= 4.5:1)")
    parser.add_argument("--accent", help="optional #RRGGBB accent color override (auto WCAG >= 4.5:1 calibrated)")
    parser.add_argument("--venue-photo", help="optional local venue/event atmosphere photo inside workspace (bound via data-asset-id)")
    parser.add_argument("--event-logo", help="optional local event logo inside workspace (bound via data-asset-id)")
    parser.add_argument("--qr-image", help="optional local registration QR image inside workspace (bound via data-asset-id)")
    parser.add_argument("--contains-portraits", action="store_true", help="declare that attached event photo contains identifiable people")
    parser.add_argument("--portrait-rights-confirmed", action="store_true", help="confirm portrait rights clearance for attached people photos")
    parser.add_argument("--save-keyframes", action="store_true", help="also save settled beat keyframes under keyframes/")
    parser.add_argument("--music", help="optional local licensed BGM audio file inside workspace (default silent)")
    parser.add_argument("--music-license-confirmed", action="store_true", help="confirm commercial license for --music audio track")
    parser.add_argument("--preview-only", action="store_true", help="Stage 1+2 only: preview.html, event-fact-sheet.md, captions, storyboard, lint report (no Chrome/FFmpeg)")
    parser.add_argument("--storyboard-only", action="store_true", help="Text/fact kit only: event-fact-sheet.md, storyboard, captions, lint report (no Chrome/FFmpeg)")
    parser.add_argument("--auto-degrade", action="store_true", help="automatically degrade to preview-only when FFmpeg or Chrome is unavailable")
    parser.add_argument("--dump-core-io", help="optional directory to save exact pure-core input/output JSON snapshots")
    parser.add_argument("--export-snapshots", help="export deterministic golden snapshot JSON and exit")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Kinetic Type Event Teaser (VID-164): Apple Keynote / Figma Config-grade kinetic typography event teaser across 16:9, 9:16, and 1:1 with fact-check & portrait-rights guards."
    )
    parser.add_argument("--check-env", action="store_true", help="check local tools only (offline local check)")
    parser.add_argument("--browser", help="path to Chrome or Edge if not found automatically")
    parser.add_argument("--ffmpeg", help="path to ffmpeg if not found automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with OFL font files (repeatable)")
    add_product_arguments(parser)
    return parser


def font_needs(lang: str) -> list[sk_fonts.FontNeed]:
    needs: list[sk_fonts.FontNeed] = [
        sk_fonts.FontNeed(
            "kt-display", "Barlow Condensed", (700, 800, 900),
            "Monumental kinetic display typography, numerals, and date lockups",
            "fonts.google.com/specimen/Barlow+Condensed",
            alternates=("Anton", "Oswald", "Archivo Black", "Barlow"),
        ),
        sk_fonts.FontNeed(
            "kt-sans", "Inter", (600, 700, 800),
            "Crisp agenda cards, subtitles, CTA buttons, and venue lockups",
            "fonts.google.com/specimen/Inter",
            alternates=("Manrope", "Instrument Sans", "Work Sans"),
        ),
        sk_fonts.FontNeed(
            "kt-mono", "IBM Plex Mono", (500, 700),
            "Kinetic edge marquees, timezone badges, indices, and URLs",
            "fonts.google.com/specimen/IBM+Plex+Mono",
            alternates=("Space Mono", "JetBrains Mono"),
        ),
    ]
    if lang == "zh":
        needs.extend([
            sk_fonts.FontNeed(
                "kt-zh-black", "Noto Sans SC", (900, 700),
                "Chinese monumental display headlines and lockups",
                "fonts.google.com/noto/specimen/Noto+Sans+SC",
                alternates=("Microsoft YaHei", "PingFang SC"),
            ),
            sk_fonts.FontNeed(
                "kt-zh-bold", "Noto Sans SC", (700,),
                "Chinese agenda cards, pills, and subtitles",
                "fonts.google.com/noto/specimen/Noto+Sans+SC",
                alternates=("Microsoft YaHei", "PingFang SC"),
            ),
        ])
    elif lang == "ja":
        needs.append(
            sk_fonts.FontNeed(
                "kt-ja-bold", "Noto Sans JP", (700,),
                "Japanese kinetic display headlines and agenda cards",
                "fonts.google.com/noto/specimen/Noto+Sans+JP",
                alternates=("Yu Gothic",),
            )
        )
    elif lang == "ko":
        needs.extend([
            sk_fonts.FontNeed(
                "kt-ko-black", "Noto Sans KR", (900, 700),
                "Korean monumental display headlines",
                "fonts.google.com/noto/specimen/Noto+Sans+KR",
                alternates=("Malgun Gothic",),
            ),
            sk_fonts.FontNeed(
                "kt-ko-bold", "Noto Sans KR", (700,),
                "Korean agenda cards and subtitles",
                "fonts.google.com/noto/specimen/Noto+Sans+KR",
                alternates=("Malgun Gothic",),
            ),
        ])
    return needs


def _require_workspace_file(raw_path: str, roots: list[Path], allowed_exts: frozenset[str] | None = None) -> Path:
    p = Path(raw_path)
    p = (Path.cwd() / p).resolve() if not p.is_absolute() else p.resolve()
    if not any(p.is_relative_to(r.resolve()) for r in roots):
        raise UserError(f"Path escapes allowed workspace boundary: {Path(raw_path).name}")
    if not p.is_file():
        raise UserError(f"File not found inside workspace: {Path(raw_path).name}")
    if allowed_exts and p.suffix.lower() not in allowed_exts:
        raise UserError(f"Unsupported file format `{p.suffix}` for `{p.name}` (allowed: {', '.join(sorted(allowed_exts))})")
    return p


def _load_json_inside(raw_path: str, roots: list[Path]) -> dict[str, Any]:
    path = _require_workspace_file(raw_path, roots, frozenset({".json"}))
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except ValueError as exc:
        raise UserError(f"Invalid JSON in `{path.name}`: {exc}") from None
    if not isinstance(data, dict):
        raise UserError(f"`{path.name}` must contain a JSON object.")
    return data


def _find_ffmpeg(explicit: str | None) -> str | None:
    if explicit:
        cand = Path(explicit)
        return str(cand) if cand.is_file() else explicit
    found = shutil.which("ffmpeg")
    if found:
        return found
    for guess in (
        Path(r"D:\Programs\ffmpeg-9.1-essentials_build\bin\ffmpeg.exe"),
        Path(r"C:\ffmpeg\bin\ffmpeg.exe"),
    ):
        if guess.is_file():
            return str(guess)
    return None


def _check_environment(args: argparse.Namespace, *, need_browser: bool, need_ffmpeg: bool) -> tuple[bool, dict[str, Any]]:
    extra_missing: list[tuple[str, str]] = []
    reqs: list[str] = []
    if need_browser or need_ffmpeg:
        reqs.append("pillow")
    browser_path, browser_cands, b_err = sk_env.find_working_browser(args.browser, probe=False)
    if need_browser and not browser_path:
        extra_missing.append(("Chrome or Edge", b_err or "Install Chrome/Edge or pass --browser <path>"))
    ffmpeg_path = _find_ffmpeg(args.ffmpeg)
    if need_ffmpeg:
        reqs.append("ffmpeg-aac")
        if ffmpeg_path and Path(ffmpeg_path).is_file():
            ff_gap = sk_env.ffmpeg_gap(ffmpeg_path, encoders=("libx264",))
            if ff_gap:
                extra_missing.append(("FFmpeg H.264 encoder", ff_gap))
    code = framework_check(reqs, ffmpeg=ffmpeg_path or "ffmpeg", extra_missing=extra_missing)
    lang = str(args.lang or "en")
    font_plan = sk_fonts.resolve(font_needs(lang), fonts_dirs=args.fonts_dir or ())
    return code == 0, {
        "browser": browser_path,
        "browsers": browser_cands or ([browser_path] if browser_path else []),
        "ffmpeg": ffmpeg_path,
        "fonts": font_plan,
    }


def run_delivery(args: argparse.Namespace) -> int:
    if not args.brief:
        raise UserError("--brief <event-brief.json> is required.")
    if not args.out:
        raise UserError("--out <empty-dir> is required.")

    out_dir = Path(args.out).resolve()
    out_prob = output_problem(out_dir, allow_existing=False)
    if out_prob:
        raise UserError(out_prob)

    # 1. Local offline render
    cwd = Path.cwd().resolve()
    skill_root = Path(__file__).resolve().parent.parent
    roots = [cwd]
    raw_brief_path = Path(args.brief).resolve() if Path(args.brief).is_absolute() else (cwd / args.brief).resolve()
    if raw_brief_path.is_relative_to(skill_root):
        roots.append(skill_root)

    brief = _load_json_inside(args.brief, roots)

    brand_profile: dict[str, Any] | None = None
    if args.brand_profile:
        brand_profile = _load_json_inside(args.brand_profile, roots)

    asset_uris: dict[str, str] = {}
    if args.venue_photo:
        vp = _require_workspace_file(args.venue_photo, roots, IMAGE_EXTS)
        asset_uris["venue-photo"] = sk_assets.encode_image_data_uri(vp, roots, max_width=1920, max_height=1920)
    if args.event_logo:
        lp = _require_workspace_file(args.event_logo, roots, IMAGE_EXTS)
        asset_uris["event-logo"] = sk_assets.encode_image_data_uri(lp, roots, max_width=520, max_height=180)
    if args.qr_image:
        qp = _require_workspace_file(args.qr_image, roots, IMAGE_EXTS)
        asset_uris["qr-code"] = sk_assets.encode_image_data_uri(qp, roots, max_width=480, max_height=480)

    music_path: Path | None = None
    if args.music:
        music_path = _require_workspace_file(args.music, roots, AUDIO_EXTS)

    payload: dict[str, Any] = {
        "brief": brief,
        "mood": args.mood or brief.get("mood") or "config-obsidian-volt",
        "ratio": args.ratio or brief.get("ratio") or "16:9",
        "lang": args.lang or brief.get("lang") or "en",
        "fps": int(args.fps or 30),
        "hasVenuePhoto": bool(asset_uris.get("venue-photo")),
        "hasEventLogo": bool(asset_uris.get("event-logo")),
        "hasQrImage": bool(asset_uris.get("qr-code")),
        "hasMusic": music_path is not None,
        "musicLicenseConfirmed": bool(args.music_license_confirmed),
        "containsPortraits": bool(args.contains_portraits),
        "portraitRightsConfirmed": bool(args.portrait_rights_confirmed),
    }
    if args.duration is not None:
        payload["durationSec"] = float(args.duration)
    if args.bpm is not None:
        payload["bpm"] = float(args.bpm)
    if args.beat_hz is not None:
        payload["beatHz"] = float(args.beat_hz)
    if brand_profile is not None:
        payload["brandProfile"] = brand_profile
    if args.accent:
        payload["accent"] = str(args.accent).strip()

    # 2. Pure-function kinetic typography assembly & fact/rights/strobe verification (zero I/O)
    assembled = assemble_teaser(payload)

    if args.dump_core_io:
        dump_dir = Path(args.dump_core_io).resolve()
        dump_dir.mkdir(parents=True, exist_ok=True)
        (dump_dir / "core-input.json").write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
        )
        (dump_dir / "core-output.json").write_text(
            json.dumps(assembled, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
        )

    if not assembled.get("ok"):
        blocks = assembled.get("blocks") or []
        lines = ["Kinetic event teaser preflight blocked delivery (0 files written):"]
        for b in blocks:
            lines.append(f"  - [{b.get('code')}] {b.get('message')} -> {b.get('remedy')}")
        raise UserError("\n".join(lines))

    # 3. Verify asset slots via HTMLParser
    slots = _audit_assembled_slots(assembled)
    for sid in slots:
        if sid not in asset_uris:
            raise UserError(f"Unbound local asset slot `{sid}` in assembled markup.")

    storyboard_only = bool(args.storyboard_only)
    preview_only = bool(args.preview_only) or storyboard_only

    # 4. Resolve local tools (auto-degrade if requested)
    lang = str(assembled["meta"]["lang"])
    font_plan = sk_fonts.resolve(font_needs(lang), fonts_dirs=args.fonts_dir or ())
    browser_path, browser_cands, _ = sk_env.find_working_browser(args.browser, probe=False)
    ffmpeg_path = _find_ffmpeg(args.ffmpeg)

    if not preview_only:
        missing_tools = []
        if not browser_path:
            missing_tools.append("Chrome/Edge")
        if not ffmpeg_path or not Path(ffmpeg_path).is_file():
            missing_tools.append("FFmpeg")
        if missing_tools:
            if args.auto_degrade:
                console(f"[auto-degrade] Missing {', '.join(missing_tools)} -> delivering preview-only bundle.")
                preview_only = True
            else:
                raise UserError(
                    f"Missing required local tools for full MP4 export: {', '.join(missing_tools)}. "
                    "Pass --preview-only or --storyboard-only for browser/FFmpeg-free output, or --auto-degrade."
                )

    import teaser_renderer  # noqa: PLC0415

    # 5. Stage & atomically publish all deliverables
    with Staging(out_dir) as stg:
        assert stg.path is not None
        stage_dir = stg.path
        work_dir = out_dir.parent / f".vid164-work-{out_dir.name}"
        work_dir.mkdir(parents=True, exist_ok=True)
        try:
            (stage_dir / "event-fact-sheet.md").write_text(str(assembled["eventFactSheetMd"]), encoding="utf-8", newline="\n")
            (stage_dir / "lint-report.json").write_text(
                json.dumps(assembled["lintReport"], indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
            )
            (stage_dir / "lint-report.md").write_text(str(assembled["lintReportMd"]), encoding="utf-8", newline="\n")
            (stage_dir / "captions.srt").write_text(str(assembled["captionsSrt"]), encoding="utf-8", newline="\n")
            (stage_dir / "captions.ass").write_text(str(assembled["captionsAss"]), encoding="utf-8", newline="\n")
            (stage_dir / "storyboard.md").write_text(str(assembled["storyboardMd"]), encoding="utf-8", newline="\n")
            (stage_dir / "storyboard.json").write_text(
                json.dumps(assembled["storyboardJson"], indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
            )

            if not storyboard_only:
                teaser_renderer.write_preview_html(
                    assembled,
                    stage_dir / "preview.html",
                    asset_uris=asset_uris,
                    font_css=font_plan.css(),
                )

            manifest: dict[str, Any] = {
                "skill": SKILL_NAME,
                "planId": "VID-164",
                "mode": "storyboard-only" if storyboard_only else ("preview-only" if preview_only else "full"),
                "meta": assembled["meta"],
                "lintStatus": assembled["lintReport"]["status"],
                "factCount": assembled["lintReport"]["factCount"],
            }

            if not preview_only:
                browser = sk_browser.Browser(browser_cands or [browser_path], work_dir=str(work_dir), parallel=2)
                ff = sk_ffmpeg.FFmpeg(str(ffmpeg_path))
                cover_info = teaser_renderer.render_cover(
                    assembled,
                    stage_dir,
                    browser=browser,
                    work_dir=work_dir,
                    asset_uris=asset_uris,
                    font_plan=font_plan,
                )
                video_info = teaser_renderer.render_teaser_video(
                    assembled,
                    stage_dir,
                    browser=browser,
                    ffmpeg=ff,
                    work_dir=work_dir,
                    asset_uris=asset_uris,
                    font_plan=font_plan,
                    music_path=music_path,
                    save_keyframes=bool(args.save_keyframes),
                )
                manifest["cover"] = cover_info
                manifest["video"] = video_info

            (stage_dir / "manifest.json").write_text(
                json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
            )
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)

    console(
        f"[OK] Delivered VID-164 ({manifest['mode']}) -> {out_dir} "
        f"[{assembled['meta']['mood']} · {assembled['meta']['ratio']} · {assembled['meta']['lang']} · "
        f"{assembled['meta']['beatHz']:.2f}Hz · {assembled['meta']['dateLockup']} {assembled['meta']['timezone']}]"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.export_snapshots:
        import _export_snapshots  # noqa: PLC0415

        return _export_snapshots.main(["--export-snapshots", str(args.export_snapshots)])

    if args.check_env:
        need_media = not (bool(args.preview_only) or bool(args.storyboard_only))
        ok, _ = _check_environment(args, need_browser=need_media, need_ffmpeg=need_media)
        if not ok:
            return 2
        console("环境预检通过。")
        return 0

    try:
        return run_delivery(args)
    except (UserError, sk_assets.AssetBindingError, sk_browser.BrowserError, sk_ffmpeg.FFmpegError, ValueError) as exc:
        return fail(str(exc), code=2)


if __name__ == "__main__":
    raise SystemExit(main())
