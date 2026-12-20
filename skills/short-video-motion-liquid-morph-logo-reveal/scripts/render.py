"""Liquid Morph Logo Reveal (VID-283) — Formal entry point.

Follows the Skilland paid Skill runtime order:
  1. --check-env              Offline tool & font check; reads zero user materials, runs 100% locally offline.
  3. --brief ... --out ... 
                              Checks tools & output folder, calls reads materials
                              and renders Liquid Morph dark/light MP4s, transparent WebM/MOV overlays,
                              contact sheets, preview.html, storyboard.md, EDITOR-GUIDE.md, and reveal-report.json.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))

from _skill_environment import check_environment as framework_check  # noqa: E402
import sk_env  # noqa: E402
import sk_fonts  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

try:
    import lmlr_art as art_mod  # noqa: E402
    import lmlr_brief as brief_mod  # noqa: E402
    import lmlr_docs as docs_mod  # noqa: E402
    import lmlr_motion as motion_mod  # noqa: E402
    import lmlr_styles as styles_mod  # noqa: E402
    import sk_browser  # noqa: E402
except ImportError as exc:
    if exc.name != "PIL":
        raise
    art_mod = brief_mod = docs_mod = motion_mod = styles_mod = sk_browser = None  # type: ignore[assignment]

SKILL_NAME = "short-video-motion-liquid-morph-logo-reveal"
SKILL_VERSION = "0.9.0"


class UserError(Exception):
    """Actionable problem the user can fix; printed without a traceback."""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Render 3-6 s Liquid Morph dark/light and transparent-background logo reveal animations (16:9, 1:1, 9:16)."
    )
    parser.add_argument("--check-env", action="store_true", help="Check local tools and fonts only (offline, uncounted)")

    # Tool paths
    parser.add_argument("--browser", help="Path to Google Chrome or Microsoft Edge if not found automatically")
    parser.add_argument("--ffmpeg", help="Path to ffmpeg if not found automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="Extra folder containing SIL OFL font files (repeatable)")

    # Brief & overrides
    parser.add_argument("--brief", help="Path to brief.json (local brief JSON file)")
    parser.add_argument("--profile", help="Path to a skilland.brand-profile/1 JSON file")
    parser.add_argument("--logo", help="User's own logo file (SVG, PNG, WebP, or JPG)")
    parser.add_argument("--logo-dark", help="Optional dedicated logo file for dark backgrounds")
    parser.add_argument("--logo-light", help="Optional dedicated logo file for light backgrounds")
    parser.add_argument("--brand-name", help="Brand name text")
    parser.add_argument("--tagline", help="Optional tagline beneath the brand lockup")
    parser.add_argument("--url", help="Optional short URL or handle")
    parser.add_argument("--accent", help="Primary brand accent color #RRGGBB")
    parser.add_argument("--accent-secondary", help="Optional secondary liquid gradient color #RRGGBB")
    parser.add_argument("--usage", choices=("intro", "outro", "both"), help="Reveal role: intro, outro, or both")
    parser.add_argument("--ending", choices=("auto", "exit", "hold"), help="Final phase behavior (default: auto)")
    parser.add_argument("--duration", type=float, help="Reveal duration in seconds (3.0 to 6.0, default 4.0)")
    parser.add_argument("--ratios", help="Comma-separated ratios: 16:9,1:1,9:16 (default 16:9,1:1)")
    parser.add_argument("--themes", help="Comma-separated themes: dark,light (default dark,light)")
    parser.add_argument("--no-alpha", action="store_true", help="Skip transparent-background video export")
    parser.add_argument("--alpha-format", choices=("webm", "mov", "both"), help="Alpha codec: webm (default), mov (ProRes 4444), or both")
    parser.add_argument("--mov", action="store_true", help="Also export Apple ProRes 4444 MOV with alpha")
    parser.add_argument("--png-seq", action="store_true", help="Also export lossless RGBA PNG frame sequence")
    parser.add_argument("--logo-adapt", choices=("auto", "plate", "monochrome", "none"),
                        help="Dark/light contrast adaptation mode (default: auto)")
    parser.add_argument("--language", default=None, choices=("en", "zh", "ja", "ko"),
                        help="Deliverable text language (default: en)")
    parser.add_argument("--seed", type=int, help="Deterministic liquid droplet orbit seed (0-9999)")

    # Degradation modes
    parser.add_argument("--no-video", action="store_true",
                        help="Skip FFmpeg encoding: render keyframes, contact sheets, preview.html, storyboard.md, and EDITOR-GUIDE.md")
    parser.add_argument("--plan-only", action="store_true",
                        help="Skip FFmpeg and browser: validate logo integrity/contrast and output storyboard.md, preview.html, and EDITOR-GUIDE.md")

    # Output
    parser.add_argument("--out", help="New or empty output folder")
    parser.add_argument("--keep-work", action="store_true", help="Keep temporary intermediate files inside output/.work")
    return parser


def _required_encoders(args: argparse.Namespace) -> tuple[str, ...]:
    if args.no_video or args.plan_only:
        return ()
    enc = ["libx264"]
    if not args.no_alpha:
        fmt = args.alpha_format or ("both" if args.mov else "webm")
        if fmt in ("webm", "both"):
            enc.append("libvpx-vp9")
        if fmt in ("mov", "both") or args.mov:
            enc.append("prores_ks")
    if args.png_seq:
        enc.append("png")
    return tuple(dict.fromkeys(enc))


def check_environment(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    """Offline environment check: zero material reads, runs 100% locally offline, exit 2 on any gap."""
    tools: dict[str, Any] = {}
    gaps: list[tuple[str, str]] = []
    requirements = ["pillow"]

    need_browser = not args.plan_only
    need_ffmpeg = not (args.no_video or args.plan_only)

    if need_browser:
        tools["browser"] = sk_env.find_browser(args.browser)
        gaps += sk_env.browser_gap(tools["browser"], "renders SVG logos, rounded typography lockups, and liquid stages")

    if need_ffmpeg:
        encoders = _required_encoders(args)
        tools["ffmpeg"] = sk_env.find_ffmpeg(args.ffmpeg)
        tools["ffprobe"] = sk_env.find_ffmpeg(args.ffmpeg, tool="ffprobe")
        gaps += sk_env.ffmpeg_gap(tools["ffmpeg"], encoders=encoders, purpose="encodes MP4 and transparent alpha video")

    if styles_mod is not None and need_browser:
        lang = args.language or "en"
        needs = styles_mod.font_needs_for(lang)
        plan = sk_fonts.resolve(needs, args.fonts_dir)
        tools["fonts"] = plan
        gaps += plan.missing

    code = framework_check(requirements, ffmpeg=tools.get("ffmpeg") or "ffmpeg", extra_missing=gaps)
    if code and need_ffmpeg:
        console(
            "Tip: without FFmpeg you can still generate keyframes, contact sheets, preview.html, and EDITOR-GUIDE.md with --no-video (or --plan-only without a browser).",
            err=True,
        )
    return code, tools


def run_task(args: argparse.Namespace, tools: dict[str, Any], stage: Path, task_id: str) -> list[str]:
    assert brief_mod is not None and styles_mod is not None and docs_mod is not None
    started = time.monotonic()

    overrides = {
        "profile": args.profile,
        "logo": args.logo,
        "logo_dark": args.logo_dark,
        "logo_light": args.logo_light,
        "brand_name": args.brand_name,
        "tagline": args.tagline,
        "url": args.url,
        "accent": args.accent,
        "accent_secondary": args.accent_secondary,
        "usage": args.usage,
        "ending": args.ending,
        "duration_sec": args.duration,
        "ratios": args.ratios,
        "themes": args.themes,
        "no_alpha": args.no_alpha,
        "alpha_format": args.alpha_format,
        "mov": args.mov,
        "logo_adapt": args.logo_adapt,
        "language": args.language,
        "seed": args.seed,
    }
    try:
        brief = brief_mod.load_brief(Path(args.brief) if args.brief else None, overrides)
    except brief_mod.BriefError as exc:
        raise UserError("Invalid brief:\n- " + "\n- ".join(exc.problems))

    mode = "plan-only" if args.plan_only else ("no-video" if args.no_video else "full")
    style = styles_mod.load_style(brief["style"])
    notes = list(brief["notes"])

    font_plan = None
    if mode != "plan-only":
        needs = styles_mod.font_needs_for(brief["language"])
        font_plan = sk_fonts.resolve(needs, args.fonts_dir)
        if font_plan.missing:
            missing_lines = ["%s (%s)" % (n, p) for n, p in font_plan.missing]
            raise UserError(
                "Missing SIL OFL font(s) for language '%s':\n- %s\n"
                "Install them from references/fonts-and-tools.md or pass --fonts-dir."
                % (brief["language"], "\n- ".join(missing_lines))
            )
        notes.extend(font_plan.notes)

    if mode == "full":
        need_enc = ["libx264"]
        if brief["alpha"]:
            if brief["alpha_format"] in ("webm", "both"):
                need_enc.append("libvpx-vp9")
            if brief["alpha_format"] in ("mov", "both"):
                need_enc.append("prores_ks")
        if args.png_seq:
            need_enc.append("png")
        ff_gaps = sk_env.ffmpeg_gap(tools.get("ffmpeg"), encoders=tuple(need_enc), purpose="encodes requested video formats")
        if ff_gaps:
            raise UserError("FFmpeg check failed: " + "; ".join("%s — %s" % g for g in ff_gaps))

    palettes: dict[str, dict[str, Any]] = {}
    accent_adjustments: list[dict[str, Any]] = []
    for theme in brief["themes"]:
        pal, adjs = styles_mod.resolve_theme_palette(
            style, theme, brief["accent"], brief.get("accent_secondary")
        )
        palettes[theme] = pal
        accent_adjustments.extend(adjs)

    work_dir = stage / ".work"
    work_dir.mkdir(parents=True, exist_ok=True)
    browser = None
    if mode != "plan-only":
        assert sk_browser is not None
        browser = sk_browser.Browser(tools["browser"], work_dir=str(work_dir))

    logo_rgba_by_theme: dict[str, Any] = {}
    logo_meta_by_theme: dict[str, dict[str, Any]] = {}
    contrast_by_theme: dict[str, dict[str, Any]] = {}
    cache_rgba: dict[str, tuple[Any, dict[str, Any]]] = {}

    for theme in brief["themes"]:
        dedicated = brief["logos"].get(theme) is not None
        src_info = brief["logos"].get(theme) or brief["logos"]["primary"]
        assert src_info is not None
        cache_key = src_info["path"]
        if mode == "plan-only":
            if src_info["kind"] == "raster":
                rgba = src_info["rgba_image"].convert("RGBA")
                stats = styles_mod.analyze_logo_rgba(rgba)
                meta = {
                    "kind": "raster",
                    "source_size": [src_info["src_w"], src_info["src_h"]],
                    "raster_size": list(rgba.size),
                    "source_aspect": src_info["aspect_ratio"],
                    "raster_aspect": round(rgba.size[0] / rgba.size[1], 6),
                    "aspect_error": round(
                        abs((rgba.size[0] / rgba.size[1]) - src_info["aspect_ratio"]) / src_info["aspect_ratio"], 6
                    ),
                    "bbox_clipped": False,
                }
            else:
                stats = {
                    "empty": False,
                    "is_monochrome": False,
                    "mean_luminance": 0.35,
                    "p25_luminance": 0.15,
                    "p75_luminance": 0.65,
                }
                meta = {
                    "kind": "svg",
                    "source_size": [src_info["src_w"], src_info["src_h"]],
                    "raster_size": [src_info["norm_w"], src_info["norm_h"]],
                    "source_aspect": src_info["aspect_ratio"],
                    "raster_aspect": round(src_info["norm_w"] / src_info["norm_h"], 6),
                    "aspect_error": round(
                        abs((src_info["norm_w"] / src_info["norm_h"]) - src_info["aspect_ratio"]) / src_info["aspect_ratio"],
                        6,
                    ),
                    "bbox_clipped": False,
                }
            logo_meta_by_theme[theme] = meta
            contrast_by_theme[theme] = styles_mod.evaluate_logo_contrast(
                stats, palettes[theme]["bg_mid"], theme, brief["logo_adapt"], dedicated, palettes[theme]
            )
            continue

        assert art_mod is not None
        if cache_key not in cache_rgba:
            cache_rgba[cache_key] = art_mod.rasterize_logo(src_info, browser, work_dir, theme)
        raw_rgba, meta = cache_rgba[cache_key]
        stats = styles_mod.analyze_logo_rgba(raw_rgba)
        if stats.get("empty"):
            raise UserError("Logo file '%s' rendered with zero visible opaque pixels." % src_info["file_name"])
        decision = styles_mod.evaluate_logo_contrast(
            stats, palettes[theme]["bg_mid"], theme, brief["logo_adapt"], dedicated, palettes[theme]
        )
        final_rgba = (
            styles_mod.recolor_monochrome(raw_rgba, decision["recolor_hex"])
            if decision.get("recolor_hex")
            else raw_rgba
        )
        logo_rgba_by_theme[theme] = final_rgba
        logo_meta_by_theme[theme] = {**meta, "stats": stats}
        contrast_by_theme[theme] = decision

    has_text = bool((brief["show_brand_name"] and brief["brand_name"]) or brief["tagline"] or brief["url"])
    placements: dict[str, dict[str, Any]] = {}
    ref_theme = brief["themes"][0]
    ref_info = brief["logos"].get(ref_theme) or brief["logos"]["primary"]
    assert ref_info is not None
    ref_raster_size = tuple(logo_meta_by_theme[ref_theme]["raster_size"])

    for rk in brief["ratios"]:
        assert art_mod is not None
        pl = art_mod.compute_logo_placement(
            (int(ref_raster_size[0]), int(ref_raster_size[1])),
            ref_info["kind"],
            (float(ref_info["src_w"]), float(ref_info["src_h"])),
            rk,
            brief["logo_has_name"],
            has_text,
        )
        placements[rk] = pl
        if not pl["aspect_preserved"]:
            raise UserError(
                "Logo aspect-ratio check failed on %s (error %.4f > 0.005)." % (rk, pl["aspect_error"])
            )

    ending_mode = "hold" if brief["ending"] == "hold" else "exit"
    rendered_files: list[str] = []
    layout_audits: dict[str, Any] = {}
    motion_audits: list[dict[str, Any]] = []
    ffmpeg_pids: list[int] = []

    if mode != "plan-only":
        assert browser is not None and font_plan is not None and art_mod is not None and motion_mod is not None
        checks_dir = stage / "checks"
        checks_dir.mkdir(parents=True, exist_ok=True)

        for rk in brief["ratios"]:
            ratio_dir = stage / rk
            ratio_dir.mkdir(parents=True, exist_ok=True)
            theme_frames: dict[str, dict[str, Any]] = {}

            for theme in brief["themes"]:
                pal = palettes[theme]
                decision = contrast_by_theme[theme]
                stage_png = work_dir / ("stage_%s_%s.png" % (rk, theme))
                art_mod.render_liquid_stage(browser, pal, rk, theme, brief["seed"], stage_png, work_dir)

                sprites, l_audit = art_mod.render_lockup_sprites(
                    browser, font_plan, style, pal, brief, rk, theme, placements[rk],
                    needs_plate=bool(decision.get("needs_plate")), work_dir=work_dir,
                )
                layout_audits["%s_%s" % (rk, theme)] = l_audit
                if l_audit["issues"]:
                    raise UserError(
                        "Typography layout audit failed on %s %s: %s"
                        % (rk, theme, "; ".join(l_audit["issues"]))
                    )

                animator = motion_mod.LiquidMorphAnimator(
                    style=style,
                    palette=pal,
                    canvas_key=rk,
                    theme_name=theme,
                    duration_sec=brief["duration_sec"],
                    ending_mode=ending_mode,
                    logo_rgba=logo_rgba_by_theme[theme],
                    placement=placements[rk],
                    sprites=sprites,
                    seed=brief["seed"],
                )

                if mode == "full":
                    outputs: dict[str, Path] = {"mp4": ratio_dir / ("%s.mp4" % theme)}
                    if brief["alpha"]:
                        if brief["alpha_format"] in ("webm", "both"):
                            outputs["webm"] = ratio_dir / ("alpha-for-%s.webm" % theme)
                        if brief["alpha_format"] in ("mov", "both"):
                            outputs["mov"] = ratio_dir / ("alpha-for-%s.mov" % theme)
                    if args.png_seq:
                        seq_dir = ratio_dir / ("alpha-for-%s-png" % theme)
                        seq_dir.mkdir(parents=True, exist_ok=True)
                        outputs["png"] = seq_dir / "frame_%04d.png"

                    m_audit, kframes = motion_mod.encode_variant(
                        animator,
                        tools["ffmpeg"],
                        tools.get("ffprobe"),
                        stage_png,
                        outputs,
                        work_dir,
                        ffmpeg_pids,
                    )
                    motion_audits.append(m_audit)
                    for ok_key, ok_path in outputs.items():
                        if ok_key == "png":
                            rendered_files.append(ok_path.parent.relative_to(stage).as_posix() + "/")
                        else:
                            rendered_files.append(ok_path.relative_to(stage).as_posix())
                else:
                    from PIL import Image
                    with Image.open(stage_png) as bg_im:
                        bg_rgba = bg_im.convert("RGBA")
                        sample_fracs = (0.17, 0.34, 0.42, 0.64, 0.78, 0.90)
                        samples_opaque = []
                        for f in sample_fracs:
                            fi = min(animator.total_frames - 2, max(1, int(round(f * animator.total_frames))))
                            ov = animator.render_overlay_frame(fi)
                            samples_opaque.append(Image.alpha_composite(bg_rgba, ov).convert("RGB"))
                        hold_ov = animator.render_overlay_frame(animator.hold_frame_index)
                        hold_op = Image.alpha_composite(bg_rgba, hold_ov).convert("RGB")
                    kframes = {
                        "hold_opaque": hold_op,
                        "hold_overlay": hold_ov,
                        "morph_peak": samples_opaque[1],
                        "samples_opaque": samples_opaque,
                    }

                hold_png = checks_dir / ("%s-%s-hold.png" % (rk, theme))
                kframes["hold_opaque"].save(hold_png, "PNG", optimize=True)
                rendered_files.append(hold_png.relative_to(stage).as_posix())

                morph_png = checks_dir / ("%s-%s-morph.png" % (rk, theme))
                kframes["morph_peak"].save(morph_png, "PNG", optimize=True)
                rendered_files.append(morph_png.relative_to(stage).as_posix())

                alpha_png = checks_dir / ("%s-%s-alpha.png" % (rk, theme))
                kframes["hold_overlay"].save(alpha_png, "PNG", optimize=True)
                rendered_files.append(alpha_png.relative_to(stage).as_posix())

                four_up = docs_mod.build_four_up_alpha(kframes["hold_overlay"])
                four_up_path = checks_dir / ("%s-%s-alpha-4up.png" % (rk, theme))
                four_up.save(four_up_path, "PNG", optimize=True)
                rendered_files.append(four_up_path.relative_to(stage).as_posix())

                theme_frames[theme] = kframes

            cs_path = stage / ("contact-sheet-%s.png" % rk)
            docs_mod.build_contact_sheet(rk, theme_frames, cs_path)
            rendered_files.append(cs_path.relative_to(stage).as_posix())

    sb_path = docs_mod.write_storyboard(
        stage / "storyboard.md", brief, style, palettes, contrast_by_theme, placements, mode
    )
    rendered_files.append(sb_path.relative_to(stage).as_posix())

    eg_path = docs_mod.write_editor_guide(stage / "EDITOR-GUIDE.md", brief, rendered_files)
    rendered_files.append(eg_path.relative_to(stage).as_posix())

    pv_path = docs_mod.write_preview_html(
        stage / "preview.html", brief, style, palettes, contrast_by_theme, {"all": rendered_files}, mode
    )
    rendered_files.append(pv_path.relative_to(stage).as_posix())

    all_aspect_ok = all(pl["aspect_preserved"] and pl["inside_safe_area"] for pl in placements.values())
    all_bbox_ok = all(not m.get("bbox_clipped", False) for m in logo_meta_by_theme.values())
    all_layout_ok = all(not v.get("issues") for v in layout_audits.values())
    all_motion_ok = all(m.get("pass", False) for m in motion_audits)
    all_contrast_ok = all(c.get("pass", False) for c in contrast_by_theme.values()) if brief["logo_adapt"] != "none" else True

    report = {
        "skill": SKILL_NAME,
        "version": SKILL_VERSION,
        "mode": mode,
        "style": brief["style"],
        "language": brief["language"],
        "usage": brief["usage"],
        "ending": ending_mode,
        "duration_sec": brief["duration_sec"],
        "ratios": brief["ratios"],
        "themes": brief["themes"],
        "alpha_exported": bool(brief["alpha"] and mode == "full"),
        "alpha_format": brief["alpha_format"],
        "brand_profile_used": bool(brief["brand_profile"]),
        "logo_integrity": {
            "aspect_preserved": all_aspect_ok,
            "zero_clipping": all_bbox_ok,
            "per_theme": {
                k: {kk: vv for kk, vv in v.items() if kk != "stats"} for k, v in logo_meta_by_theme.items()
            },
            "placements": placements,
        },
        "contrast_audit": {
            "pass": all_contrast_ok,
            "accent_adjustments": accent_adjustments,
            "palettes": palettes,
            "per_theme": contrast_by_theme,
        },
        "layout_audit": {
            "pass": all_layout_ok,
            "per_canvas_theme": layout_audits,
        },
        "motion_audit": {
            "pass": all_motion_ok,
            "variants": motion_audits,
        },
        "all_checks_passed": bool(all_aspect_ok and all_bbox_ok and all_layout_ok and all_motion_ok and all_contrast_ok),
        "files": sorted(set(rendered_files + ["reveal-report.json"])),
        "notes": notes,
        "seconds": round(time.monotonic() - started, 2),
    }
    (stage / "reveal-report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if not args.keep_work:
        shutil.rmtree(work_dir, ignore_errors=True)

    summary = [
        "Liquid Morph Logo Reveal (%s) completed in %.1f s [mode=%s, style=%s, duration=%.1fs]"
        % (SKILL_VERSION, report["seconds"], mode, brief["style"], brief["duration_sec"]),
        "Outputs: %d files in %s" % (len(report["files"]), Path(args.out).resolve()),
        "Checks: aspect_preserved=%s, zero_clipping=%s, contrast_ok=%s, layout_ok=%s, motion_ok=%s"
        % (all_aspect_ok, all_bbox_ok, all_contrast_ok, all_layout_ok, all_motion_ok),
    ]
    for adj in accent_adjustments:
        summary.append(
            "Accent adjusted (%s/%s): %s -> %s (contrast %.2f -> %.2f)"
            % (adj.get("theme", ""), adj.get("field", "accent"), adj["from"], adj["to"], adj["contrast_before"], adj["contrast_after"])
        )
    for th, cr in contrast_by_theme.items():
        summary.append("Logo adaptation (%s): %s (contrast %.2f:1 -> %.2f:1)" % (th, cr["action"], cr["contrast_raw"], cr["contrast_final"]))
    for note in notes:
        summary.append("Note: %s" % note)
    if not report["all_checks_passed"]:
        reasons: list[str] = []
        if not all_aspect_ok:
            reasons.append("logo_integrity.aspect_preserved/inside_safe_area failed")
        if not all_bbox_ok:
            reasons.append("logo_integrity.zero_clipping failed")
        if not all_layout_ok:
            reasons.append("layout_audit failed")
        if not all_contrast_ok:
            reasons.append("contrast_audit failed: " + "; ".join(c["note"] for c in contrast_by_theme.values() if not c.get("pass")))
        if not all_motion_ok:
            reasons.append("motion_audit failed: " + "; ".join(
                "%s %s: %s" % (m["canvas"], m["theme"], ", ".join(m["failed"])) for m in motion_audits if not m.get("pass")
            ))
        raise UserError("Automated checks failed: " + " | ".join(reasons))
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.check_env:
        code, _ = check_environment(args)
        if code == 0:
            console("Environment ready. Ready to render locally.")
        return code

    if not args.out:
        return fail("Pass a new or empty output folder with --out <folder>.")
    if not (args.brief or args.logo or args.logo_dark or args.logo_light or args.profile):
        return fail("Supply --brief <brief.json>, --logo <file>, or --profile <brand-profile.json>.")

    code, tools = check_environment(args)
    if code:
        return code

    problem = output_problem(args.out)
    if problem:
        return fail(problem)

    task = "local"
    try:
        with Staging(args.out) as stage:
            assert stage.path is not None
            lines = run_task(args, tools, stage.path, task)
    except UserError as exc:
        return fail(str(exc))
    except OSError as exc:
        return fail(
            "File error: %s (%s)." % (getattr(exc, "filename", "") or "", exc.strerror or exc),
        )
    except RuntimeError as exc:
        return fail("Render stopped: %s" % exc, code=1)

    for line in lines:
        console(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
