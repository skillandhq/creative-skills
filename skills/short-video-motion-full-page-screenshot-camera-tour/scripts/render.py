"""Formal entry: Full-Page Screenshot Camera Tour.

Step 1  --check-env                offline tool check (reads no material, sends nothing, not counted)
Step 3  --brief B --out DIR    builds the tour

Three local stages once the plan is assembled: lint, interactive timeline preview, frame-exact MP4.
Re-exports with another quality setting and cuts of the delivered files stay local.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _skill_environment import check_environment as framework_check  # noqa: E402
import sk_assets  # noqa: E402
import sk_browser  # noqa: E402
import sk_env  # noqa: E402
import sk_ffmpeg  # noqa: E402
import sk_fonts  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

SKILL_NAME = "short-video-motion-full-page-screenshot-camera-tour"
SKILL_VERSION = "0.9.0"
LANGS = ("en", "zh", "ja", "ko")
STYLES = ("studio", "drafting", "graphite")
IMAGE_EXTS = frozenset({".png", ".jpg", ".jpeg", ".webp"})
CJK_FAMILY = {"zh": "Noto Sans SC", "ja": "Noto Sans JP", "ko": "Noto Sans KR"}
CJK_ALTERNATES = {"zh": ("Source Han Sans SC", "Microsoft YaHei"), "ja": ("Source Han Sans JP", "Yu Gothic"),
                  "ko": ("Source Han Sans KR", "Malgun Gothic")}
TEXT_KEYS = ("demo", "lang", "style", "durationSec", "fps", "ratios", "skipShots", "stopTiltDeg", "site", "rights", "privacy",
             "regionsConfirmed", "regions", "redact", "brandProfile")
PAGE_KEYS = ("label", "url", "frame", "bodyTextPx")


class UserError(Exception):
    """A problem the user can fix; nothing is written to the output folder."""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Full-Page Screenshot Camera Tour: 1-4 full-page screenshots and 3-4 marked regions in; a 15-40 s "
                    "camera tour out in 16:9 and 9:16, with 6-8 separate shot clips, SRT captions, three showcase PNGs "
                    "and a project folder.")
    parser.add_argument("--check-env", action="store_true", help="check local tools only (offline local check)")
    parser.add_argument("--brief", help="brief JSON inside the workspace")
    parser.add_argument("--out", help="new or empty output folder")
    parser.add_argument("--lang", choices=LANGS, help="language of built-in wording and documents: en (default), zh, ja, ko")
    parser.add_argument("--style", choices=STYLES, help="bench style: studio (light grey, default), drafting (warm), graphite (dark)")
    parser.add_argument("--ratios", help="comma list of 16:9 and 9:16, or all (default all)")
    parser.add_argument("--duration", type=float, help="film length in seconds, 15-40 (default 24)")
    parser.add_argument("--fps", type=int, choices=(30, 24), help="frame rate (default 30)")
    parser.add_argument("--skip-shots", help="comma list of optional shots to leave out: skim, edge")
    parser.add_argument("--stop-tilt", type=float, help="tilt kept at reading stops in degrees, 0-30 (default 0)")
    parser.add_argument("--brand-profile", help="brand profile JSON inside the workspace (primary colour, contrast is calibrated)")
    parser.add_argument("--preview-only", action="store_true",
                        help="storyboard, captions, region check sheet and interactive previews only (no browser or FFmpeg)")
    parser.add_argument("--no-clips", action="store_true", help="skip the separate shot clips")
    parser.add_argument("--crf", type=int, default=18, help="H.264 quality 14-28 (default 18; re-export is local)")
    parser.add_argument("--browser", help="path to Chrome or Edge if not found automatically")
    parser.add_argument("--ffmpeg", help="path to ffmpeg if not found automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with font files (repeatable)")
    parser.add_argument("--dump-core-io", help="folder that receives the exact core input and output JSON")
    return parser


def font_needs(lang: str) -> list:
    needs = [
        sk_fonts.FontNeed("ct-sans", "Instrument Sans", (500, 700), "caption bar and showcase titles",
                          "fonts.google.com/specimen/Instrument+Sans", alternates=("Inter", "Hanken Grotesk", "DM Sans")),
        sk_fonts.FontNeed("ct-mono", "IBM Plex Mono", (500, 700), "numbers and web address",
                          "fonts.google.com/specimen/IBM+Plex+Mono", alternates=("JetBrains Mono", "Space Mono")),
    ]
    if lang in CJK_FAMILY:
        needs.append(sk_fonts.FontNeed(
            "ct-cjk", CJK_FAMILY[lang], (700,), "Chinese, Japanese or Korean text",
            "fonts.google.com/noto/specimen/" + CJK_FAMILY[lang].replace(" ", "+"), alternates=CJK_ALTERNATES[lang]))
    return needs


def pillow_gap() -> list:
    """The region sheet and plates need Pillow 10.1 or newer."""
    try:
        import PIL  # noqa: PLC0415
    except (ImportError, OSError):
        return []
    parts = tuple(int(p) for p in PIL.__version__.split(".")[:2] if p.isdigit())
    if parts >= (10, 1):
        return []
    return [("Pillow 10.1+", "projects every frame / 逐帧投影画面 (python: %s)" % sys.executable)]


def check_environment(args: argparse.Namespace, lang: str) -> tuple:
    """Offline check of everything this run needs. Returns (exit_code, tools)."""
    missing: list = []
    requirements = ["pillow"]
    tools: dict[str, Any] = {"browser": None, "browsers": [], "ffmpeg": None}
    missing += pillow_gap()
    if not args.preview_only:
        browser, candidates, detail = sk_env.find_working_browser(args.browser)
        tools["browser"], tools["browsers"] = browser, candidates
        missing += sk_env.browser_gap(browser, "draws the framed pages and captions / 绘制页面外框与字幕图层", detail=detail)
        ffmpeg = sk_env.find_ffmpeg(args.ffmpeg)
        tools["ffmpeg"] = ffmpeg
        gaps = sk_env.ffmpeg_gap(ffmpeg, encoders=("libx264",),
                                 purpose="encodes the MP4 files / 压制 MP4 (or rerun with --preview-only for storyboard, "
                                         "captions and HTML preview)")
        if gaps:
            missing += gaps
        else:
            requirements.append("ffmpeg")
    plan = sk_fonts.resolve(font_needs(lang), fonts_dirs=args.fonts_dir or ())
    tools["fonts"] = plan
    missing += [(name, purpose + " (or put the font files in ./fonts or pass --fonts-dir)") for name, purpose in plan.missing]
    code = framework_check(requirements, ffmpeg=tools["ffmpeg"] or "ffmpeg", extra_missing=missing)
    return code, tools


def _inside(raw: str, roots: list, exts: frozenset, what: str) -> Path:
    path = Path(raw)
    path = path if path.is_absolute() else (roots[-1] / path)
    try:
        resolved = sk_assets.validate_workspace_path(path, roots)
    except sk_assets.AssetBindingError as error:
        raise UserError("%s: %s" % (what, error)) from None
    if not any(resolved.is_relative_to(root) for root in roots):
        raise UserError("%s must stay inside the workspace." % what)
    if resolved.suffix.lower() not in exts:
        raise UserError("%s has an unsupported type `%s` (use %s)." % (what, resolved.suffix, ", ".join(sorted(exts))))
    return resolved


def load_json(raw: str, roots: list, what: str) -> tuple:
    path = _inside(raw, roots, frozenset({".json"}), what)
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except ValueError as error:
        raise UserError("%s is not valid JSON: %s" % (what, error)) from None
    if not isinstance(data, dict):
        raise UserError("%s must be a JSON object." % what)
    return data, path


def build_payload(brief: dict, facts: list, profile: dict | None, args: argparse.Namespace) -> dict:
    """Words, choices and screenshot sizes only; file paths and pixels stay on this computer."""
    text = {key: brief[key] for key in TEXT_KEYS if key in brief}
    pages = brief.get("pages") if isinstance(brief.get("pages"), list) else []
    text["pages"] = [{key: page[key] for key in PAGE_KEYS if key in page} if isinstance(page, dict) else {} for page in pages]
    options: dict[str, Any] = {"mode": "preview" if args.preview_only else "full"}
    for key, value in (("lang", args.lang), ("style", args.style), ("ratios", args.ratios), ("fps", args.fps),
                       ("durationSec", args.duration), ("skipShots", args.skip_shots), ("stopTiltDeg", args.stop_tilt)):
        if value is not None:
            options[key] = value
    payload = {"brief": text, "options": options, "assets": {"pages": facts}}
    if profile is not None:
        payload["brandProfile"] = {key: profile[key] for key in ("primary", "brandName") if key in profile}
    return payload


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def local_section(labels: dict, local: dict) -> str:
    lines = ["", "## %s" % labels["local"], ""]
    for ratio, dom in sorted((local.get("domAudit") or {}).items()):
        lines.append("- DOM %s: %d / %d" % (ratio, dom["measured"] - len(dom["problems"]), dom["measured"]))
    for video in local.get("videos") or []:
        lines.append("- %s: %sx%s, %s frames, %.2f s" % (video["file"], video["width"], video["height"], video["frames"],
                                                        video["seconds"] or 0.0))
    if local.get("clips"):
        lines.append("- clips: %d" % len(local["clips"]))
    for name in local.get("images") or []:
        lines.append("- %s: %s" % (labels["files"], name))
    return "\n".join(lines) + "\n"


def run(args: argparse.Namespace) -> int:
    if not args.brief:
        raise UserError("--brief <brief.json> is required.")
    lang_hint = args.lang or "en"
    code, tools = check_environment(args, lang_hint)
    if code:
        return code
    problem = output_problem(args.out)
    if problem:
        raise UserError(problem)
    # Only now are the brief and the screenshots read.
    cwd = Path.cwd().resolve()
    brief, brief_path = load_json(args.brief, [cwd], "The brief")
    roots = [cwd, brief_path.parent]
    profile = load_json(args.brand_profile, roots, "The brand profile")[0] if args.brand_profile else None
    lang = args.lang or str(brief.get("lang") or "en").lower()
    if lang not in LANGS:
        raise UserError("Language `%s` is not offered; use en, zh, ja or ko." % lang)
    if lang != lang_hint:
        plan = sk_fonts.resolve(font_needs(lang), fonts_dirs=args.fonts_dir or ())
        if plan.missing:
            raise UserError("Fonts for `%s` are missing: %s. Put them in ./fonts or pass --fonts-dir."
                            % (lang, "; ".join("%s (%s)" % item for item in plan.missing)))
        tools["fonts"] = plan
    plan = tools["fonts"]

    import tour_stage as stage  # noqa: PLC0415

    pages = brief.get("pages") if isinstance(brief.get("pages"), list) else []
    files: dict[int, Path] = {}
    facts: list = []
    for number, page in enumerate(pages[:4], 1):
        if not isinstance(page, dict) or not page.get("file"):
            raise UserError("pages[%d].file is missing: give the path of a full-page screenshot." % number)
        files[number] = _inside(str(page["file"]), roots, IMAGE_EXTS, "Screenshot %d" % number)
        facts.append(stage.image_facts(files[number]))
    payload = build_payload(brief, facts, profile, args)
    payload["options"].setdefault("lang", lang)

    import core  # noqa: PLC0415

    result = core.assemble_camera_tour(payload)
    if args.dump_core_io:
        dump = Path(args.dump_core_io).resolve()
        dump.mkdir(parents=True, exist_ok=True)
        write_text(dump / "core-input.json", json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
        write_text(dump / "core-output.json", json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    if not result.get("ok"):
        lines = ["The brief was stopped by %d check(s); nothing was rendered:" % len(result.get("errors") or [])]
        lines += ["- [%s] %s: %s" % (e["code"], e["field"], e["message"]) for e in result.get("errors") or []]
        raise UserError("\n".join(lines))

    import sk_motion  # noqa: PLC0415
    import tour_camera  # noqa: PLC0415
    import tour_extras as extras  # noqa: PLC0415

    audit = dict(result["audit"])
    local: dict[str, Any] = {"mode": "preview-only" if args.preview_only else "full", "fonts": list(plan.notes)}
    crf = max(14, min(28, int(args.crf)))
    outputs: list[str] = ["storyboard.md", "captions.srt", "region-check.png", "audit-report.json", "audit-report.md"]
    started = time.monotonic()

    with Staging(args.out) as staging:
        out_dir = staging.path
        work = Path(tempfile.mkdtemp(prefix=".ct-work-", dir=str(out_dir.parent)))
        try:
            # Privacy masks are painted on working copies before anything else looks at the pixels.
            project = out_dir / "project"
            (project / "screens").mkdir(parents=True, exist_ok=True)
            sources: dict[int, Path] = {}
            for number, path in files.items():
                rects = [item["rect"] for item in result["redact"] if item["page"] == number]
                target = project / "screens" / ("page-%d%s" % (number, ".png" if rects else path.suffix.lower()))
                if rects:
                    stage.masked_copy(path, rects, target)
                else:
                    shutil.copyfile(path, target)
                sources[number] = target
            slot_files = {"page-%d" % n: p for n, p in sources.items()}

            # Stage 1: local lint of every timeline before anything is drawn.
            specs = []
            for canvas in result["canvases"]:
                spec = extras.expand(result, canvas)
                lint = sk_motion.lint_timeline(spec, asset_files=slot_files, workspace_roots=[out_dir])
                if not lint["ok"]:
                    raise UserError("Timeline %s failed the local lint: %s" % (canvas["ratio"], "; ".join(lint["errors"])))
                specs.append((canvas, spec, lint))
            local["lint"] = {c["ratio"]: {"frames": lint["totalFrames"], "scenes": len(lint["scenes"])} for c, _s, lint in specs}

            write_text(out_dir / "storyboard.md", result["storyboardMd"])
            write_text(out_dir / "captions.srt", result["srt"])
            stage.region_sheet(result["regionSheet"], sources, out_dir / "region-check.png")
            project_brief = dict(brief)
            project_brief["pages"] = [dict(page, file="screens/" + sources[n].name) for n, page in enumerate(pages[:4], 1)]
            project_brief["redact"] = []
            stage.write_json(project / "brief.json", project_brief)
            write_text(project / "README.md", result["projectReadmeMd"])
            outputs += ["project/brief.json", "project/README.md", "project/screens/ (%d)" % len(sources)]

            # Stage 2: one self-contained interactive preview per canvas, with the camera seek appended.
            preview_uris = {}
            for number, path in sources.items():
                small = stage.preview_copy(path, work / ("preview-page-%d.jpg" % number))
                preview_uris["page-%d" % number] = sk_assets.encode_image_data_uri(small, [work], max_width=1200, max_height=16000,
                                                                                    jpeg_quality=80)
            for canvas, spec, _lint in specs:
                name = "preview-timeline-%s.html" % canvas["file"]
                sk_motion.write_preview_html(spec, out_dir / name, asset_uris=preview_uris, font_css=plan.css(),
                                             title="%s - %s" % (audit["site"], canvas["ratio"]))
                extras.add_camera(out_dir / name, result, canvas)
                stage.write_json(project / ("camera-%s.json" % canvas["file"]), extras.camera_plan(result, canvas))
                outputs += [name, "project/camera-%s.json" % canvas["file"]]

            # Stage 3: frame-exact render.
            if not args.preview_only:
                browser = sk_browser.Browser(tools["browsers"] or tools["browser"], work_dir=str(work), parallel=3)
                ffmpeg = sk_ffmpeg.FFmpeg(str(tools["ffmpeg"]), timeout=3600.0, threads=4)
                local.update({"domAudit": {}, "videos": [], "clips": [], "images": []})
                uris = {slot: sk_assets.validate_workspace_path(path, [out_dir]).as_uri() for slot, path in slot_files.items()}
                plates = stage.plane_plates(result, browser, plan, work, uris)
                for canvas, _spec, _lint in specs:
                    fragments = [(shot["id"] + "/" + layer["id"], layer["html"]) for shot in canvas["shots"]
                                 for layer in shot["layers"] if layer["role"] == "caption"]
                    dom = stage.dom_audit(result, canvas["file"], canvas["width"], canvas["height"], canvas["safeZone"],
                                          float(canvas["minFontPx"]), fragments, browser, plan, work)
                    local["domAudit"][canvas["ratio"]] = dom
                    if dom["problems"]:
                        raise UserError("Layout audit failed on %s with the fonts found on this computer:\n- %s\n"
                                        "Shorten the text, or install the fonts listed in references/fonts.md."
                                        % (canvas["ratio"], "\n- ".join(dom["problems"][:8])))
                    bench, overlays = stage.screen_layers(result, canvas, browser, plan, work)
                    mp4 = out_dir / ("tour-%s.mp4" % canvas["file"])
                    clips_dir = None if args.no_clips else out_dir / "shots" / canvas["file"]
                    if clips_dir is not None:
                        clips_dir.mkdir(parents=True, exist_ok=True)
                    info = tour_camera.render_film(canvas, int(result["fps"]), float(result["duration"]), plates, bench, overlays,
                                                   ffmpeg, mp4, clips_dir, crf)
                    probe = ffmpeg.probe(mp4)
                    if probe.get("width") != canvas["width"] or probe.get("height") != canvas["height"] or probe.get("has_audio"):
                        raise sk_ffmpeg.FFmpegError("%s came out as %sx%s." % (mp4.name, probe.get("width"), probe.get("height")))
                    local["videos"].append({"file": mp4.name, "ratio": canvas["ratio"], "width": probe["width"],
                                            "height": probe["height"], "frames": info["frames"], "fps": result["fps"],
                                            "seconds": probe.get("duration")})
                    outputs.append(mp4.name)
                    for clip in info["clips"]:
                        local["clips"].append("shots/%s/%s" % (canvas["file"], clip.name))
                    if info["clips"]:
                        outputs.append("shots/%s/ (%d MP4)" % (canvas["file"], len(info["clips"])))
                    del bench, overlays
                names, measured, problems = extras.render_stills(result, plates, browser, plan, work, out_dir)
                local["domAudit"]["stills"] = {"measured": measured, "problems": problems}
                if problems:
                    raise UserError("Showcase layout audit failed:\n- %s\nShorten the site name or captions."
                                    % "\n- ".join(problems[:8]))
                local["images"] += names
                outputs += names
            local["renderSeconds"] = round(time.monotonic() - started, 1)
            audit["local"] = local
            stage.write_json(out_dir / "audit-report.json", audit)
            write_text(out_dir / "audit-report.md", result["auditMd"] + local_section(result["labels"], local))
        finally:
            shutil.rmtree(work, ignore_errors=True)
    console("Done: %s" % Path(args.out).resolve())
    console("Files: " + ", ".join(outputs))
    for warning in result.get("warnings") or []:
        console("Note [%s]: %s" % (warning["code"], warning["message"]))
    if args.preview_only:
        console("Preview only. Show region-check.png to the user, open a preview-timeline HTML, then set regionsConfirmed "
                "and rerun without --preview-only.")
    return 0


def main(argv: list | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.check_env:
        code, _tools = check_environment(args, args.lang or "en")
        if code == 0:
            console("Environment ready. / 环境就绪。")
        return code
    try:
        return run(args)
    except UserError as error:
        return fail(str(error))
    except (sk_assets.AssetBindingError, sk_browser.BrowserError, sk_ffmpeg.FFmpegError) as error:
        return fail("%s" % error)
    except ValueError as error:
        if type(error).__name__ != "StageError":
            raise
        return fail("%s" % error)
if __name__ == "__main__":
    raise SystemExit(main())
