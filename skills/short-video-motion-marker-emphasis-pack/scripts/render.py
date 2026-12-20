"""Skilland Marker Sketch Emphasis Motion Pack (VID-303): formal entry point."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _skill_environment import check_environment as framework_check  # noqa: E402
import sk_browser  # noqa: E402
import sk_env  # noqa: E402
import sk_ffmpeg  # noqa: E402
import sk_fonts  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

import ms_art  # noqa: E402
import ms_motion  # noqa: E402
import ms_styles  # noqa: E402
import ms_subtitles  # noqa: E402

SKILL_NAME = "short-video-motion-marker-emphasis-pack"
SKILL_VERSION = "0.9.0"
REQUIREMENTS = ("pillow",)


class UserError(Exception):
    """Actionable user-fixable error printed without a traceback."""

    def __init__(self, message: str, exit_code: int = 2):
        super().__init__(message)
        self.exit_code = exit_code


def add_product_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--brief", help="brief JSON file containing cues and/or marker emphasis effects")
    parser.add_argument("--video", help="user's own talking-head video (MP4/MOV/MKV/WebM)")
    parser.add_argument("--timing", help="transcript timing file (.srt, .vtt, or word-timestamp .json)")
    parser.add_argument("--script", help="marked transcript text file (.txt/.md) with marker tags")
    parser.add_argument("--out", help="new or empty output folder")
    parser.add_argument("--lang", default="en", choices=list(ms_subtitles.SUPPORTED_LANGS),
                        help="caption and emphasis language (en, zh, ja, ko)")
    parser.add_argument("--canvas", default="both", choices=["both", "9x16", "16x9"],
                        help="target aspect ratios (default: both)")
    parser.add_argument("--clip-format", default="mov", choices=["mov", "webm", "both"],
                        help="transparent overlay clip format: ProRes 4444 .mov, VP9 .webm, or both")
    parser.add_argument("--palette", choices=["mint-paper", "butter-notebook", "kraft-chalk"],
                        help="marker sketch palette preset")
    parser.add_argument("--seed", type=int, default=1, help="style variation seed (1, 2, or 3)")
    parser.add_argument("--accent", help="custom brand accent colour in #RRGGBB (auto WCAG-calibrated on paper)")
    parser.add_argument("--face", action="append", default=[],
                        help="speaker head box in source pixels as X,Y,W,H (repeatable; union is used)")
    parser.add_argument("--green-screen", default="no", choices=["no", "yes", "auto"],
                        help="green-screen mode for behind-subject marker banner (default: no)")
    parser.add_argument("--plate", help="background colour #RRGGBB behind keyed green-screen speaker")
    parser.add_argument("--no-burn-captions", action="store_true",
                        help="omit burned-in captions on MP4 while still delivering ASS files")
    parser.add_argument("--fix-overlaps", action="store_true",
                        help="auto-trim tiny subtitle overlaps up to 250 ms")
    parser.add_argument("--auto-propose", action="store_true",
                        help="accept auto-proposed emphasis marks when no marks are supplied")
    parser.add_argument("--inspect", action="store_true",
                        help="export 3 gridded inspection frames and green-screen corner hint, then stop")
    parser.add_argument("--plan-only", "--no-video", dest="plan_only", action="store_true",
                        help="offline plan mode without FFmpeg: writes ASS, storyboard, audit report, PNGs, and HTML preview")
    parser.add_argument("--draft", action="store_true",
                        help="faster lower-bitrate MP4 encode for quick review")
    parser.add_argument("--profile", help="load saved account profile JSON")
    parser.add_argument("--save-profile", help="save resolved style/format settings to profile JSON")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Marker Sketch Emphasis Motion Pack: 6 hand-drawn marker emphasis effects for talking-head videos."
    )
    parser.add_argument("--check-env", action="store_true", help="check local tools only (offline local check)")
    parser.add_argument("--browser", help="path to Chrome or Edge if not found automatically")
    parser.add_argument("--ffmpeg", help="path to ffmpeg if not found automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with font files (repeatable)")
    add_product_arguments(parser)
    return parser


def font_needs(args) -> list[sk_fonts.FontNeed]:
    if args.inspect:
        return []
    return ms_styles.build_font_needs(args.lang)


def check_environment(args) -> tuple[int, dict[str, Any]]:
    """Offline environment check. Reads no user media or brief and sends zero network calls."""
    tools: dict[str, Any] = {}
    gaps: list[tuple[str, str]] = []
    requirements = list(REQUIREMENTS)

    if not args.inspect:
        tools["browser"] = sk_env.find_browser(args.browser)
        gaps += sk_env.browser_gap(tools["browser"], "renders marker sketch artwork, SVG doodles, and alpha mattes")
        plan = sk_fonts.resolve(font_needs(args), args.fonts_dir)
        tools["fonts"] = plan
        gaps += plan.missing
    else:
        tools["browser"] = None
        tools["fonts"] = None

    if not args.plan_only:
        tools["ffmpeg"] = sk_env.find_ffmpeg(args.ffmpeg)
        if tools["ffmpeg"]:
            encoders = ["libx264"]
            if not args.inspect:
                if args.clip_format in ("mov", "both"):
                    encoders.append("prores_ks")
                if args.clip_format in ("webm", "both"):
                    encoders.append("libvpx-vp9")
            gaps += sk_env.ffmpeg_gap(tools["ffmpeg"], encoders, "encodes MP4 and alpha overlay clips")
            requirements.append("ffmpeg")
        else:
            gaps += sk_env.ffmpeg_gap(None, (), "encodes MP4, alpha overlay clips, and green-screen keying")
    else:
        tools["ffmpeg"] = None

    code = framework_check(requirements, ffmpeg=tools.get("ffmpeg") or "ffmpeg", extra_missing=gaps)
    return code, tools


def _resolve_canvases(canvas_arg: str) -> list[str]:
    if canvas_arg == "both":
        return ["9x16", "16x9"]
    return [canvas_arg]


def run_task(args, tools: dict[str, Any], stage: Path, task: str) -> tuple[list[str], dict[str, Any] | None]:
    style_spec = ms_styles.load_style_spec()

    profile_data: dict[str, Any] = {}
    if args.profile:
        try:
            profile_data = ms_styles.load_profile(args.profile)
        except ValueError as exc:
            raise UserError(str(exc), exit_code=2)

    palette_arg = args.palette or profile_data.get("palette")
    seed_arg = args.seed if args.seed != 1 else int(profile_data.get("seed", 1))
    accent_arg = args.accent or profile_data.get("accent")
    canvas_arg = args.canvas if args.canvas != "both" else str(profile_data.get("canvas", "both"))
    clip_fmt = args.clip_format if args.clip_format != "mov" else str(profile_data.get("clip_format", "mov"))
    burn_captions = (not args.no_burn_captions) and bool(profile_data.get("burn_captions", True))

    if args.inspect:
        if not args.video:
            raise UserError("Inspection mode requires --video.", exit_code=2)
        video_path = Path(args.video)
        if not video_path.is_file():
            raise UserError("Video file not found: %s" % video_path, exit_code=2)
        ff = sk_ffmpeg.FFmpeg(tools["ffmpeg"])
        info = ff.probe(video_path)
        src_w, src_h = int(info["width"]), int(info["height"])
        dur = float(info["duration"] or 5.0)
        inspect_dir = stage / "inspect"
        frames = ms_motion.write_inspection_frames(ff, video_path, src_w, src_h, dur, inspect_dir)
        gs_hint = ms_motion.detect_green_screen_corners(ff, video_path, src_w, src_h, dur, style_spec["green_screen"])
        (inspect_dir / "green-screen-hint.json").write_text(
            json.dumps(
                {"video": video_path.name, "width": src_w, "height": src_h, "duration": dur, "green_screen": gs_hint},
                indent=2, ensure_ascii=False,
            ) + "\n",
            encoding="utf-8",
        )
        return [
            "Inspection complete (%dx%d, %.2fs). Gridded frames written to inspect/." % (src_w, src_h, dur),
            "Green-screen corner hint: detected=%s (key=%s, green_delta=%.1f). Always confirm with the user."
            % (gs_hint["detected"], gs_hint["key_hex"], gs_hint["green_delta"]),
            "Saved %d frames: %s" % (len(frames), ", ".join(p.name for p in frames)),
        ], None

    brief_data: dict[str, Any] = {}
    cues: list[ms_subtitles.Cue] = []
    if args.brief:
        bp = Path(args.brief)
        if not bp.is_file():
            raise UserError("Brief file not found: %s" % bp, exit_code=2)
        try:
            brief_data = json.loads(bp.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as exc:
            raise UserError("Invalid JSON in brief file: %s" % exc, exit_code=2)
        if not isinstance(brief_data, dict):
            raise UserError("Brief file must contain a JSON object.", exit_code=2)
        if "palette" in brief_data and not palette_arg:
            palette_arg = brief_data["palette"]
        if "seed" in brief_data and args.seed == 1:
            seed_arg = int(brief_data["seed"])
        if "accent" in brief_data and not accent_arg:
            accent_arg = brief_data["accent"]
        brief_lang = str(brief_data.get("language", "")).strip().lower()
        if brief_lang and brief_lang in ms_subtitles.SUPPORTED_LANGS and brief_lang != args.lang:
            raise UserError(
                "Brief specifies language '%s', but --lang is '%s'. Re-run with --lang %s using the same matching fonts are verified."
                % (brief_lang, args.lang, brief_lang),
                exit_code=2,
            )

    timing_path = args.timing or brief_data.get("timing")
    if timing_path:
        try:
            cues, _, _ = ms_subtitles.parse_timing_file(timing_path)
        except ValueError as exc:
            raise UserError(str(exc), exit_code=2)
    elif brief_data:
        try:
            cues, _ = ms_subtitles.parse_timing_json(brief_data)
        except ValueError as exc:
            raise UserError(str(exc), exit_code=2)
    else:
        raise UserError("Supply --brief <file.json> or --timing <file.srt|vtt|json>.", exit_code=2)

    joined_sample = " ".join(c.text for c in cues[:8])
    detected_lang = ms_subtitles.detect_language_hint(joined_sample)
    if args.lang == "en" and detected_lang in ("zh", "ja", "ko"):
        raise UserError(
            "Timing text appears to be '%s', but --lang is 'en'. Re-run with --lang %s."
            % (detected_lang, detected_lang),
            exit_code=2,
        )

    try:
        theme = ms_styles.resolve_theme(style_spec, palette_name=palette_arg, seed=seed_arg, accent=accent_arg)
    except ValueError as exc:
        raise UserError(str(exc), exit_code=2)

    effects: list[ms_subtitles.EffectSpec] = []
    if brief_data.get("effects"):
        try:
            effects = ms_subtitles.parse_effects_from_brief(brief_data, cues, args.lang)
        except ValueError as exc:
            raise UserError(str(exc), exit_code=2)
    elif args.script:
        sp = Path(args.script)
        if not sp.is_file():
            raise UserError("Marked script file not found: %s" % sp, exit_code=2)
        effects = ms_subtitles.parse_marked_transcript(sp.read_text(encoding="utf-8-sig"), cues, args.lang)

    if not effects:
        proposals = ms_subtitles.propose_effects(cues, args.lang)
        if not proposals:
            raise UserError("No emphasis marks found and no suitable cues to propose marks.", exit_code=2)
        if not args.auto_propose:
            ms_subtitles.write_proposal_files(stage, proposals, args.lang)
            return [
                "No emphasis marks supplied. Proposed %d marker effects written to proposed-marks.json and proposed-marks.md."
                % len(proposals),
                "Review or edit proposed-marks.json, then re-run with --brief proposed-marks.json (or pass --auto-propose).",
            ], None
        effects = proposals

    video_path: Path | None = None
    video_info: dict[str, Any] = {}
    duration: float | None = float(brief_data["duration"]) if "duration" in brief_data else None
    src_w, src_h = 1920, 1080
    gs_hint: dict[str, Any] = {"detected": False, "key_hex": "#00B140", "green_delta": 0.0}
    green_screen_active = False
    green_screen_note = "Plan-only mode (no source video)."

    if not args.plan_only:
        v_raw = args.video or brief_data.get("video")
        if not v_raw:
            raise UserError("Full render requires --video <file> (or pass --plan-only / --no-video for offline planning).", exit_code=2)
        video_path = Path(v_raw)
        if not video_path.is_file():
            raise UserError("Video file not found: %s" % video_path, exit_code=2)
        ff = sk_ffmpeg.FFmpeg(tools["ffmpeg"])
        try:
            video_info = ff.probe(video_path)
        except sk_ffmpeg.FFmpegError as exc:
            raise UserError("Could not read source video: %s" % exc, exit_code=2)
        src_w = int(video_info["width"] or 1920)
        src_h = int(video_info["height"] or 1080)
        duration = float(video_info["duration"] or 0.0)
        if duration <= 0.4:
            raise UserError("Source video duration is too short (%.2fs)." % duration, exit_code=2)

        gs_hint = ms_motion.detect_green_screen_corners(ff, video_path, src_w, src_h, duration, style_spec["green_screen"])
        if args.green_screen == "yes":
            if gs_hint["detected"]:
                green_screen_active = True
                green_screen_note = "Confirmed green screen keyed via FFmpeg chromakey+despill over warm paper plate (key %s, delta %.1f)." % (
                    gs_hint["key_hex"], gs_hint["green_delta"]
                )
            else:
                green_screen_active = False
                green_screen_note = (
                    "User specified --green-screen yes, but corners did not show a uniform green screen "
                    "(key %s, delta %.1f); fell back to taped foreground safe-zone banner."
                    % (gs_hint["key_hex"], gs_hint["green_delta"])
                )
        elif args.green_screen == "auto":
            green_screen_active = bool(gs_hint["detected"])
            if green_screen_active:
                green_screen_note = "Auto-detected green screen keyed via FFmpeg chromakey+despill (key %s)." % gs_hint["key_hex"]
            else:
                green_screen_note = "No green screen detected; behind-subject effect uses taped foreground safe-zone banner."
        else:
            green_screen_active = False
            green_screen_note = "No green screen (--green-screen no); behind-subject effect uses taped foreground safe-zone banner."
    else:
        ff = None

    audit = ms_subtitles.audit_timeline(
        cues, effects, args.lang, style_spec, duration=duration, fix_overlaps=args.fix_overlaps
    )
    canvases = _resolve_canvases(canvas_arg)
    report_path = stage / "timeline-report.md"
    ms_subtitles.write_timeline_report(
        report_path, audit, cues, effects, theme, green_screen_note, canvases, style_spec
    )
    storyboard_path = stage / "storyboard.md"
    ms_subtitles.write_storyboard_md(storyboard_path, cues, effects, theme, canvases, style_spec)
    if not audit.ok:
        raise UserError(
            "Timeline audit failed with %d blocking error(s): %s"
            % (len(audit.errors), "; ".join(audit.errors[:4])),
            exit_code=2,
        )

    try:
        raw_face = ms_art.parse_face_boxes(args.face or brief_data.get("face"))
    except ValueError as exc:
        raise UserError(str(exc), exit_code=2)

    font_plan: sk_fonts.FontPlan = tools["fonts"]
    cjk_family = {"zh": "Noto Sans SC", "ja": "Noto Sans JP", "ko": "Noto Sans KR"}.get(args.lang, "Plus Jakarta Sans")
    ass_files: dict[str, str] = {}
    for cname in canvases:
        ass_p = stage / ("captions_%s.ass" % cname)
        ms_subtitles.write_ass_file(ass_p, cues, cname, style_spec, theme, args.lang, cjk_family)
        ass_files[cname] = ass_p.name

    layout_notes: list[str] = []
    all_overlay_rows: list[dict[str, Any]] = []
    canvas_results: dict[str, Any] = {}
    plan_previews: dict[str, list[str]] = {}
    plan_html_name: str | None = None

    with tempfile.TemporaryDirectory(prefix="ms-art-") as tmp_str:
        tmp_dir = Path(tmp_str)
        browser = sk_browser.Browser(tools["browser"], work_dir=str(tmp_dir), parallel=1)

        for cname in canvases:
            cfg = style_spec["canvases"][cname]
            c_face = ms_art.map_face_to_canvas(raw_face, src_w, src_h, int(cfg["width"]), int(cfg["height"]))
            zone_map: dict[int, tuple[str, ms_art.Box]] = {}
            for ef in effects:
                zname, zbox, znotes = ms_art.select_effect_zone(
                    ef, cname, style_spec, c_face, green_screen_active
                )
                zone_map[ef.index] = (zname, zbox)
                layout_notes.extend(znotes)

            slots, art_meta = ms_art.build_effect_slots(
                effects, cues, cname, style_spec, theme, args.lang, zone_map, green_screen_active
            )
            layers, _ = ms_art.render_slots_to_rgba(
                slots, browser, font_plan, theme, args.lang, tmp_dir / cname, cname
            )

            if args.plan_only:
                plan_previews[cname] = ms_motion.render_plan_preview_stills(
                    effects, cname, art_meta, layers, theme, style_spec, stage
                )
            else:
                res = ms_motion.render_canvas_deliverables(
                    ff=ff,
                    video_path=video_path,
                    video_info=video_info,
                    canvas_name=cname,
                    cues=cues,
                    effects=effects,
                    art_meta=art_meta,
                    layers=layers,
                    theme=theme,
                    style_spec=style_spec,
                    stage=stage,
                    clip_format=clip_fmt,
                    burn_captions=burn_captions,
                    green_screen_active=green_screen_active,
                    gs_key_hex=gs_hint["key_hex"],
                    plate_hex=args.plate,
                    draft=args.draft,
                )
                canvas_results[cname] = res
                all_overlay_rows.extend(res["overlays"])

    if args.plan_only:
        plan_html = stage / "plan-preview.html"
        ms_motion.write_plan_preview_html(plan_html, effects, plan_previews, theme, args.lang)
        plan_html_name = plan_html.name

    if all_overlay_rows:
        ms_motion.write_overlays_csv(stage / "overlays" / "overlays.csv", all_overlay_rows)

    profile_payload = None
    if args.save_profile:
        profile_payload = {
            "palette": theme["palette_id"],
            "seed": theme["seed"],
            "accent": accent_arg,
            "language": args.lang,
            "canvas": canvas_arg,
            "clip_format": clip_fmt,
            "burn_captions": burn_captions,
        }
        out_abs = Path(args.out).resolve()
        sp_abs = Path(args.save_profile).resolve()
        try:
            rel = sp_abs.relative_to(out_abs)
            ms_styles.save_profile(stage / rel, profile_payload)
            profile_payload = None
        except ValueError:
            pass

    summary = {
        "schema": 1,
        "skill": SKILL_NAME,
        "version": SKILL_VERSION,
        "task_id": task,
        "mode": "plan-only" if args.plan_only else "full",
        "language": args.lang,
        "palette": theme["palette_id"],
        "seed": theme["seed"],
        "accent_contrast": theme["accent_contrast"],
        "canvases": canvases,
        "clip_format": clip_fmt,
        "green_screen_mode": args.green_screen,
        "green_screen_active": green_screen_active,
        "green_screen_note": green_screen_note,
        "green_screen_hint": gs_hint,
        "cues_count": audit.cues_count,
        "effects_count": audit.effects_count,
        "effect_types": [e.effect_type for e in effects],
        "kinsoku_violations": audit.kinsoku_violations,
        "max_cps": audit.max_cps,
        "fixed_overlaps": audit.fixed_overlaps,
        "number_ledger": audit.number_ledger,
        "ass_files": ass_files,
        "timeline_report": report_path.name,
        "storyboard": storyboard_path.name,
        "plan_preview_html": plan_html_name,
        "plan_previews": plan_previews,
        "canvas_results": canvas_results,
        "overlays_count": len(all_overlay_rows),
        "warnings": audit.warnings + theme.get("notes", []) + layout_notes,
        "fonts_used": {k: {str(w): Path(f.path).name for w, f in v.items()} for k, v in font_plan.faces.items()},
    }
    (stage / "render-summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    lines = [
        "Checks passed: %s mode completed (%d cues, %d marker effects, lang=%s, palette=%s, seed=%d)."
        % (summary["mode"], audit.cues_count, audit.effects_count, args.lang, theme["palette_id"], theme["seed"]),
        "Canvases: %s | ASS: %s | Storyboard: storyboard.md | Report: timeline-report.md"
        % (", ".join(canvases), ", ".join(ass_files.values())),
        "Green-screen status: %s" % green_screen_note,
    ]
    if plan_html_name:
        lines.append("Offline HTML preview written to %s." % plan_html_name)
    if all_overlay_rows:
        lines.append("Delivered %d transparent overlay clips (%s) + overlays/overlays.csv." % (len(all_overlay_rows), clip_fmt))
    for note in (theme.get("notes", []) + layout_notes)[:6]:
        lines.append("Note: %s" % note)
    return lines, profile_payload


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.check_env:
        code, _ = check_environment(args)
        if code == 0:
            console("All tools found. Environment ready. Run with your brief and --out <folder>.")
        return code
    if not args.out:
        parser.error("provide --out <folder>")
    if not args.inspect and not args.brief and not args.timing:
        parser.error("provide --brief <file.json> or --timing <file.srt|vtt|json>")
    code, tools = check_environment(args)
    if code:
        return code
    problem = output_problem(args.out)
    if problem:
        return fail(problem)
    task = "local"
    try:
        with Staging(args.out) as stage:
            lines, deferred_profile = run_task(args, tools, stage.path, task)
        if deferred_profile and args.save_profile:
            ms_styles.save_profile(args.save_profile, deferred_profile)
    except UserError as error:
        return fail(str(error)) if error.exit_code == 2 else (console("ERROR: " + str(error)) or error.exit_code)
    except (OSError, sk_ffmpeg.FFmpegError, sk_browser.BrowserError) as error:
        return fail(str(error))
    for line in lines or []:
        console(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
