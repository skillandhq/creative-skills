"""Formal entry for the Kinetic Type Carousel Video (VID-080).

Order of work:
  1. `--check-env`            offline tool check; reads no brief or media, sends nothing.
  3. `--brief ... --out ...`  tool check -> output folder check -> only then
     read the brief and images -> pure core -> lint -> interactive timeline preview ->
     browser audit and H.264 MP4 per ratio -> atomic publish.

The local shell holds no template, style sheet or word list: scene markup, keyframes, guards and
documents come from the core step. Asset slots (`data-asset-id`) are bound by `sk_assets`
(HTMLParser plus `Path.is_relative_to()` workspace checks) inside the unchanged `sk_motion` shell.
"""

from __future__ import annotations

import argparse
import shutil
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _skill_environment import check_environment as framework_check  # noqa: E402
import core  # noqa: E402
import sk_assets  # noqa: E402
import sk_browser  # noqa: E402
import sk_env  # noqa: E402
import sk_ffmpeg  # noqa: E402
import sk_fonts  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402
from stage_audit import (  # noqa: E402
    AUDIO_EXTS, IMAGE_EXTS, UserError, inside, intake_image, load_json, run_audit, timeline_slots, write_json,
    write_text,
)

SKILL_NAME = "short-video-motion-kinetic-type-carousel-video"
SKILL_VERSION = "0.9.0"
CJK_FONTS = {"zh": ("Noto Sans SC", "noto/specimen/Noto+Sans+SC", ("Source Han Sans SC", "Microsoft YaHei", "PingFang SC")),
             "ja": ("Noto Sans JP", "noto/specimen/Noto+Sans+JP", ("Source Han Sans JP", "Yu Gothic", "Hiragino Sans")),
             "ko": ("Noto Sans KR", "noto/specimen/Noto+Sans+KR", ("Source Han Sans KR", "Malgun Gothic", "Apple SD Gothic Neo"))}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Kinetic Type Carousel Video: turn carousel cards (headlines, points, images) into a big-type "
                    "video in 9:16, 4:5 and 1:1 with SRT captions, storyboard and a re-renderable project.")
    parser.add_argument("--check-env", action="store_true", help="check local tools only (offline local check)")
    parser.add_argument("--browser", help="path to Chrome or Edge if not found automatically")
    parser.add_argument("--ffmpeg", help="path to ffmpeg if not found automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with font files (repeatable)")
    parser.add_argument("--brief", help="carousel brief JSON inside the workspace")
    parser.add_argument("--out", help="new or empty output folder")
    parser.add_argument("--lang", choices=core.VALID_LANGS, help="video language: en (default), zh, ja, ko")
    parser.add_argument("--mood", choices=core.VALID_MOODS, help="press (default), cobalt, dusk")
    parser.add_argument("--ratios", help="comma list of 9:16, 4:5, 1:1 or `all` (default all)")
    parser.add_argument("--bpm", type=float, help="beat grid tempo 60-140 when the brief has no voice timestamps (default 100)")
    parser.add_argument("--fps", type=int, choices=core.VALID_FPS, help="30 (default) or 24")
    parser.add_argument("--voiceover", help="your own narration audio inside the workspace (default: silent video)")
    parser.add_argument("--preview-only", action="store_true",
                        help="storyboard, captions, audit and interactive preview only (no MP4)")
    parser.add_argument("--from-project", help="re-render a delivered project folder (no new assembly)")
    parser.add_argument("--crf", type=int, default=18, help="H.264 quality 14-28 (default 18; lower is larger)")
    parser.add_argument("--dump-core-io", help="folder for the exact core input and output JSON of this run")
    return parser


def font_needs(lang: str) -> list:
    needs = [
        sk_fonts.FontNeed("kc-display", "Barlow Condensed", (900,), "big type lines / 大字",
                          "fonts.google.com/specimen/Barlow+Condensed",
                          alternates=("Oswald", "Bebas Neue", "Anton", "Arial Narrow", "Impact")),
        sk_fonts.FontNeed("kc-text", "Barlow", (600, 700), "points, counter and closing rows / 要点与页码",
                          "fonts.google.com/specimen/Barlow",
                          alternates=("Inter", "Hanken Grotesk", "Work Sans", "Segoe UI", "Helvetica Neue", "Arial")),
    ]
    if lang == "en":
        needs.append(sk_fonts.FontNeed("kc-serif", "DM Serif Display", (400,), "emphasised words / 强调词",
                                       "fonts.google.com/specimen/DM+Serif+Display", italic=True,
                                       alternates=("Gloock", "Playfair Display", "Georgia", "Times New Roman")))
    else:
        family, page, alternates = CJK_FONTS[lang]
        needs.append(sk_fonts.FontNeed("kc-cjk", family, (900, 700), "Chinese, Japanese or Korean type / 中日韩文字",
                                       "fonts.google.com/" + page, alternates=alternates))
    return needs


def check_environment(args: argparse.Namespace, lang: str, *, need_media: bool) -> tuple:
    """Offline check of everything this run needs. Returns (ok, tools)."""
    missing: list = []
    browser, candidates, detail = sk_env.find_working_browser(args.browser, probe=False)
    ffmpeg = sk_env.find_ffmpeg(args.ffmpeg)
    if need_media:
        missing += sk_env.browser_gap(browser, "renders type plates and audits the layout / 渲染大字图层并核验版面", detail=detail)
        encoders = ("libx264", "aac") if args.voiceover else ("libx264",)
        missing += sk_env.ffmpeg_gap(ffmpeg, encoders, "encodes the H.264 video / 编码 H.264 成片")
    plan = sk_fonts.resolve(font_needs(lang), fonts_dirs=args.fonts_dir or ())
    missing += list(plan.missing)
    code = framework_check(["pillow"], extra_missing=missing)
    return code == 0, {"browser": browser, "browsers": candidates or ([browser] if browser else []),
                       "ffmpeg": ffmpeg, "fonts": plan}


def build_payload(brief: dict, roots: list, base: Path, work: Path, args: argparse.Namespace, ratios) -> tuple:
    """Read card images on this machine and build the text-only core request.

    Returns (payload, asset data URIs, local asset files). The core gets no file name and no pixel:
    only whether a card has an image and its width and height.
    """
    uris: dict = {}
    files: dict = {}
    sent = dict(brief)
    cards = []
    slots = []
    for i, card in enumerate(brief.get("cards") if isinstance(brief.get("cards"), list) else []):
        card = dict(card) if isinstance(card, dict) else {}
        slot = {"present": False}
        raw = card.pop("image", None)
        if raw:
            source = inside(str(raw), roots, base, IMAGE_EXTS)
            name = "card-%d" % (i + 1)
            dest = work / "assets" / (name + ".png")
            width, height = intake_image(source, dest)
            sk_assets.validate_workspace_path(dest, [work])
            uris[name] = sk_assets.encode_image_data_uri(dest, [work], max_width=1800, max_height=1800)
            files[name] = dest
            slot = {"present": True, "width": width, "height": height}
        cards.append(card)
        slots.append(slot)
    sent["cards"] = cards
    payload: dict = {"brief": sent, "assets": {"cards": slots}, "hasVoiceover": bool(args.voiceover)}
    for key, value in (("lang", args.lang), ("mood", args.mood), ("ratios", ratios), ("bpm", args.bpm), ("fps", args.fps)):
        if value is not None:
            payload[key] = value
    return payload, uris, files


def render_ratio(timeline: dict, css: str, stage: Path, work: Path, *, browser, ffmpeg, plan, uris: dict, lang: str,
                 crf: int, manifest, voiceover) -> dict:
    import sk_motion  # noqa: PLC0415

    key = timeline["key"]
    width, height = int(timeline["width"]), int(timeline["height"])
    result: dict = {"ratio": timeline["ratio"], "width": width, "height": height}
    if manifest is not None:
        result["layoutAudit"] = run_audit(browser, timeline, css, uris, plan, lang, manifest, work)
    name = "carousel-video-%s.mp4" % key
    target = stage / name
    silent = work / ("silent-%s.mp4" % key) if voiceover else target
    began = time.monotonic()
    info = sk_motion.render_timeline(dict(timeline, css=css), silent, browser=browser, ffmpeg=ffmpeg,
                                     work_dir=work / key, asset_uris=uris, font_plan=plan, lang=lang, crf=crf,
                                     keyframe_pngs_dir=stage / "frames" / key)
    if voiceover:
        ffmpeg.add_audio(silent, voiceover, target, fade_out=0.05)
    probe = ffmpeg.probe(target)
    if (probe["width"], probe["height"]) != (width, height):
        raise sk_ffmpeg.FFmpegError("%s is %sx%s, expected %dx%d." % (name, probe["width"], probe["height"], width, height))
    result.update({"video": name, "frames": info["frames"], "durationSec": probe["duration"], "fps": probe["fps"],
                   "hasAudio": probe["has_audio"], "bytes": target.stat().st_size,
                   "posterFrames": len(info["keyframes"]), "renderSeconds": round(time.monotonic() - began, 1)})
    return result


def deliver(args: argparse.Namespace, tools: dict, lang_hint: str) -> int:
    import sk_motion  # noqa: PLC0415

    out_dir = Path(args.out).resolve()
    cwd = Path.cwd().resolve()
    skill_root = Path(__file__).resolve().parent.parent
    work = out_dir.parent / (".kcv-work-" + out_dir.name)
    if not 14 <= int(args.crf) <= 28:
        raise UserError("--crf must be between 14 and 28.")
    wanted = None
    if args.ratios and args.ratios.strip().lower() != "all":
        wanted = [r.strip() for r in args.ratios.split(",") if r.strip()]
    try:
        work.mkdir(parents=True, exist_ok=True)
        voiceover = inside(args.voiceover, [cwd], cwd, AUDIO_EXTS) if args.voiceover else None
        assembled = None
        manifest = None
        payload: dict = {}
        if args.from_project:
            project = Path(args.from_project).resolve()
            if not project.is_relative_to(cwd) or not (project / "project.json").is_file():
                raise UserError("--from-project must be a delivered project folder inside the workspace.")
            index = load_json(project / "project.json")
            lang = str(index.get("lang") or "en")
            title = str(index.get("title") or "Carousel video")
            uris, files = {}, {}
            for slot, name in (index.get("assets") or {}).items():
                files[str(slot)] = sk_assets.validate_workspace_path(project / "assets" / str(name), [project])
                uris[str(slot)] = sk_assets.encode_image_data_uri(files[str(slot)], [project], max_width=1800, max_height=1800)
            timelines = [load_json(project / str(name)) for name in index.get("timelines") or []]
            timelines = [t for t in timelines if wanted is None or t.get("ratio") in wanted]
            if not timelines:
                raise UserError("No timeline in the project matches --ratios.")
            css = str(timelines[0].get("css") or "")
        else:
            brief_path = inside(args.brief, [cwd, skill_root], cwd, frozenset({".json"}))
            brief = load_json(brief_path)
            roots = [cwd] + ([skill_root] if brief_path.is_relative_to(skill_root) else [])
            payload, uris, files = build_payload(brief, roots, brief_path.parent, work, args, wanted)
            assembled = core.assemble_carousel_video(payload)
            if args.dump_core_io:
                dump = Path(args.dump_core_io).resolve()
                write_json(dump / "core-input.json", payload)
                write_json(dump / "core-output.json", assembled)
            if not assembled.get("ok"):
                lines = ["The brief did not pass the carousel-video guards; nothing was published:"]
                lines += ["  - [%s] %s" % (e["code"], e["message"]) for e in assembled.get("errors") or []]
                raise UserError("\n".join(lines))
            lang = assembled["meta"]["lang"]
            title = assembled["meta"]["title"]
            css = assembled["css"]
            timelines = assembled["timelines"]
            manifest = assembled["auditReport"]["textManifest"]
        if lang != lang_hint:
            plan = sk_fonts.resolve(font_needs(lang), fonts_dirs=args.fonts_dir or ())
            if plan.missing:
                raise UserError("Missing fonts for `%s`: %s" % (lang, "; ".join("%s (%s)" % m for m in plan.missing)))
            tools = dict(tools, fonts=plan)
        plan = tools["fonts"]
        lint_all = {}
        for timeline in timelines:
            unknown = [slot for slot in timeline_slots(timeline) if slot not in uris]
            if unknown:
                raise UserError("Unbound asset slot(s) in the timeline: %s" % ", ".join(unknown))
            lint = sk_motion.lint_timeline(dict(timeline, css=css), asset_files=files,
                                           workspace_roots=[work, cwd] if files else None)
            if not lint["ok"]:
                raise UserError("Timeline lint failed: " + "; ".join(lint["errors"][:6]))
            lint_all[timeline["key"]] = {"warnings": lint["warnings"], "totalFrames": lint["totalFrames"],
                                         "referencedAssets": lint["referencedAssets"]}

        with Staging(out_dir) as staging:
            stage = staging.path
            assert stage is not None
            for timeline in timelines:
                sk_motion.write_preview_html(dict(timeline, css=css), stage / ("preview-timeline-%s.html" % timeline["key"]),
                                             asset_uris=uris, font_css=plan.css(), title="%s %s" % (title, timeline["ratio"]))
            renders = []
            if not args.preview_only:
                browser = sk_browser.Browser(tools["browsers"], work_dir=str(work))
                ffmpeg = sk_ffmpeg.FFmpeg(str(tools["ffmpeg"]), timeout=1800.0, threads=4)
                for timeline in timelines:
                    renders.append(render_ratio(timeline, css, stage, work, browser=browser, ffmpeg=ffmpeg, plan=plan,
                                                uris=uris, lang=lang, crf=int(args.crf), manifest=manifest,
                                                voiceover=voiceover))
            if assembled:
                write_text(stage / "captions.srt", assembled["captionsSrt"])
                write_text(stage / "storyboard.md", assembled["storyboardMd"])
                report = dict(assembled["auditReport"])
                report.update({"mode": "preview-only" if args.preview_only else "full", "lint": lint_all,
                               "renders": renders, "fontNotes": list(plan.notes),
                               "voiceover": voiceover.name if voiceover else None})
                write_json(stage / "audit-report.json", report)
                write_text(stage / "audit-report.md", assembled["auditReportMd"])
                project = stage / "project"
                names = []
                for timeline in timelines:
                    write_json(project / ("timeline-%s.json" % timeline["key"]), dict(timeline, css=css))
                    names.append("timeline-%s.json" % timeline["key"])
                assets = {}
                for slot, path in sorted(files.items()):
                    (project / "assets").mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(path, project / "assets" / path.name)
                    assets[slot] = path.name
                write_json(project / "project.json", {"skill": SKILL_NAME, "version": SKILL_VERSION, "lang": lang,
                                                      "title": title, "timelines": names, "assets": assets})
                write_json(project / "brief.json", payload["brief"])
            else:
                write_json(stage / "rerender-report.json", {"mode": "from-project", "crf": int(args.crf), "renders": renders})
    finally:
        shutil.rmtree(work, ignore_errors=True)
    mode = "preview only" if args.preview_only else "%d video(s)" % len(timelines)
    console("[OK] Kinetic Type Carousel Video (%s, %s) -> %s" % (lang, mode, out_dir))
    for item in (assembled or {}).get("warnings") or []:
        console("  reminder [%s] %s" % (item["code"], item["message"]))
    return 0


def main(argv: list | None = None) -> int:
    args = build_parser().parse_args(argv)
    lang = args.lang or "en"
    need_media = not args.preview_only

    if args.check_env:
        ok, _tools = check_environment(args, lang, need_media=need_media)
        if not ok:
            return 2
        console("Environment ready. / 环境预检通过。")
        return 0

    if not args.out or not (args.brief or args.from_project):
        return fail("Give --brief <brief.json> (or --from-project <folder>) and --out <new folder>.")
    ok, tools = check_environment(args, lang, need_media=need_media)
    if not ok:
        return 2
    problem = output_problem(args.out)
    if problem:
        return fail(problem)
    try:
        return deliver(args, tools, lang)
    except (UserError, sk_assets.AssetBindingError, sk_browser.BrowserError, sk_ffmpeg.FFmpegError) as error:
        return fail(str(error))


if __name__ == "__main__":
    raise SystemExit(main())
