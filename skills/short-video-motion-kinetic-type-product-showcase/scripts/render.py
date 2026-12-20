"""Formal entry: Kinetic Type Product Showcase Motion.

Step 1  --check-env                offline tool check (reads no material, sends nothing, not counted)
Step 3  --brief B --out DIR    builds the films

Three local stages after the core plan arrives: lint, interactive timeline preview, frame-exact MP4.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from html.parser import HTMLParser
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

SKILL_NAME = "short-video-motion-kinetic-type-product-showcase"
SKILL_VERSION = "0.9.0"
LANGS = ("en", "zh", "ja", "ko")
MOODS = ("volt", "blaze", "cobalt")
IMAGE_EXTS = frozenset({".jpg", ".jpeg", ".png", ".webp"})
AUDIO_EXTS = frozenset({".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg"})
FIT_PROBE = "HAMBURGEFONTSIV 0123456789"
CJK_FAMILY = {"zh": "Noto Sans SC", "ja": "Noto Sans JP", "ko": "Noto Sans KR"}
CJK_ALTERNATES = {
    "zh": ("Source Han Sans SC", "Microsoft YaHei", "PingFang SC"),
    "ja": ("Source Han Sans JP", "Yu Gothic", "Hiragino Sans"),
    "ko": ("Source Han Sans KR", "Malgun Gothic", "Apple SD Gothic Neo"),
}

# Static layout audit run inside the page: every text block must stay on the canvas and in the safe box.
DOM_AUDIT_JS = """
window.skSteps.push(async function domAudit() {
  const stage = document.getElementById('kt-audit');
  const W = Number(stage.dataset.w), H = Number(stage.dataset.h);
  const safe = JSON.parse(stage.dataset.safe);
  const out = {texts: 0, offCanvas: [], offSafe: [], images: 0, brokenImages: 0};
  for (const scene of stage.querySelectorAll('[data-scene]')) {
    scene.style.display = 'block';
    const origin = scene.getBoundingClientRect();
    for (const el of scene.querySelectorAll('.kt')) {
      const r = el.getBoundingClientRect();
      if (!r.width || !r.height) continue;
      out.texts += 1;
      const box = {l: r.left - origin.left, t: r.top - origin.top, r: r.right - origin.left, b: r.bottom - origin.top};
      const label = scene.dataset.scene + ': ' + el.textContent.slice(0, 28);
      if (box.l < -2 || box.t < -2 || box.r > W + 2 || box.b > H + 2) out.offCanvas.push(label);
      else if (box.l < safe.left - 14 || box.r > W - safe.right + 14) out.offSafe.push(label);
    }
    for (const img of scene.querySelectorAll('img')) {
      out.images += 1;
      if (!img.complete || !img.naturalWidth) out.brokenImages += 1;
    }
    scene.style.display = 'none';
  }
  return out;
});
"""


class SheetBrowser:
    """Serves the plate screenshots sk_motion asks for from one sheet screenshot per shot (few browser launches)."""

    def __init__(self, real: Any, folder: Path) -> None:
        self.real = real
        self.folder = folder
        self.tiles: dict[str, Path] = {}

    def prepare(self, spec: dict, uris: dict, plan: Any, lang: str) -> None:
        from PIL import Image  # noqa: PLC0415
        import sk_motion  # noqa: PLC0415

        bound = sk_motion._bind_spec_assets(spec, uris)
        width, height = int(spec["width"]), int(spec["height"])
        ground = str(spec.get("background") or "#000000")
        css = "html,body{margin:0;padding:0;background:#000}" + plan.css() + "\n" + str(spec.get("css") or "")
        fonts = sk_browser.font_specs(plan)
        jobs = []
        for s_idx, scene in enumerate(bound["scenes"]):
            sid = str(scene.get("id"))
            tiles = [("%02d-%s-bg" % (s_idx, sid), str(scene.get("bgHtml") or ""), ground)]
            for l_idx, layer in enumerate(scene.get("layers") or []):
                stem = "%02d-%s-%02d-%s" % (s_idx, sid, l_idx, layer.get("id"))
                if layer.get("opaque"):
                    tiles.append((stem, str(layer["html"]), ground))
                else:
                    tiles.append((stem + "-b", str(layer["html"]), "#000000"))
                    tiles.append((stem + "-w", str(layer["html"]), "#ffffff"))
            cols = max(1, min(len(tiles), 7000 // width))
            rows = (len(tiles) + cols - 1) // cols
            body = "".join(
                '<div style="position:absolute;left:%dpx;top:%dpx;width:%dpx;height:%dpx;overflow:hidden;background:%s">%s</div>'
                % ((i % cols) * width, (i // cols) * height, width, height, color, html)
                for i, (_stem, html, color) in enumerate(tiles))
            page = sk_browser.page_html(
                '<div style="position:relative;width:%dpx;height:%dpx;overflow:hidden">%s</div>' % (cols * width, rows * height, body),
                css=css, lang=lang, fonts=fonts, title="plates")
            page_path = self.folder / ("sheet-%02d.html" % s_idx)
            page_path.write_text(page, encoding="utf-8")
            jobs.append((page_path, tiles, cols, rows))

        def shoot(job: tuple) -> None:
            page_path, tiles, cols, rows = job
            png = page_path.with_suffix(".png")
            self.real.screenshot(page_path, png, cols * width, rows * height)
            with Image.open(png) as sheet:
                sheet.load()
                for i, (stem, _html, _color) in enumerate(tiles):
                    left, top = (i % cols) * width, (i // cols) * height
                    tile_path = self.folder / (stem + ".png")
                    sheet.crop((left, top, left + width, top + height)).convert("RGB").save(tile_path, "PNG", compress_level=1)
                    self.tiles[stem] = tile_path
            png.unlink()
            page_path.unlink()

        self.real.map(shoot, jobs)

    def screenshot(self, page: Any, out: Any, width: int, height: int, scale: float = 1.0) -> Any:
        tile = self.tiles.get(Path(str(page)).stem)
        if tile is None:
            return self.real.screenshot(page, out, width, height, scale)
        shutil.copyfile(tile, out)
        return sk_browser.Shot(str(out), 0, 0.0, 1)


class UserError(Exception):
    """A problem the user can fix; nothing is written to the output folder."""


class _SlotAudit(HTMLParser):
    """Collect every data-asset-id slot of the assembled markup before local photos are bound."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.slots: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list) -> None:
        for name, value in attrs:
            if name.lower() in ("data-asset-id", "data-asset-bg") and value:
                self.slots.add(value.strip())

    def handle_startendtag(self, tag: str, attrs: list) -> None:
        self.handle_starttag(tag, attrs)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Kinetic Type Product Showcase Motion: product photos and selling points in, "
                    "15-30 s kinetic-type films (9:16, 1:1, 3:4, 16:9), storyboard and captions out.")
    parser.add_argument("--check-env", action="store_true", help="check local tools only (offline local check)")
    parser.add_argument("--brief", help="brief JSON inside the workspace")
    parser.add_argument("--out", help="new or empty output folder")
    parser.add_argument("--lang", choices=LANGS, help="language of the film: en (default), zh, ja, ko")
    parser.add_argument("--mood", choices=MOODS, help="mood: volt (default), blaze, cobalt")
    parser.add_argument("--ratios", help="comma list of 9:16, 1:1, 3:4, 16:9, or all (default 9:16,1:1,16:9)")
    parser.add_argument("--bpm", type=float, help="tempo in beats per minute (88-152, default 120)")
    parser.add_argument("--duration", type=float, help="target length in seconds (15-30) instead of --bpm")
    parser.add_argument("--fps", type=int, choices=(30, 24), help="frame rate (default 30)")
    parser.add_argument("--accent", help="brand accent colour #RRGGBB (contrast is calibrated)")
    parser.add_argument("--audio", help="your own or licensed audio file inside the workspace (default: silent)")
    parser.add_argument("--audio-licence-confirmed", action="store_true", help="confirm you may use --audio commercially")
    parser.add_argument("--preview-only", action="store_true",
                        help="storyboard, captions, audit and interactive preview only (no browser or FFmpeg needed)")
    parser.add_argument("--crf", type=int, default=18, help="H.264 quality 14-28 (default 18; re-export is local)")
    parser.add_argument("--browser", help="path to Chrome or Edge if not found automatically")
    parser.add_argument("--ffmpeg", help="path to ffmpeg if not found automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with font files (repeatable)")
    parser.add_argument("--dump-core-io", help="folder that receives the exact core input and output JSON")
    return parser


def font_needs(lang: str) -> list:
    needs = [
        sk_fonts.FontNeed("kt-display", "Anton", (400,), "giant display type",
                          "fonts.google.com/specimen/Anton", alternates=("Bebas Neue", "Oswald", "Impact")),
        sk_fonts.FontNeed("kt-label", "Barlow Condensed", (600, 700), "labels and small print",
                          "fonts.google.com/specimen/Barlow+Condensed",
                          alternates=("Oswald", "IBM Plex Sans Condensed", "Arial Narrow")),
    ]
    if lang in CJK_FAMILY:
        needs.append(sk_fonts.FontNeed(
            "kt-cjk", CJK_FAMILY[lang], (900, 700), "Chinese, Japanese or Korean type",
            "fonts.google.com/noto/specimen/" + CJK_FAMILY[lang].replace(" ", "+"), alternates=CJK_ALTERNATES[lang]))
    return needs


def check_environment(args: argparse.Namespace, lang: str, *, quiet_ok: bool = False) -> tuple:
    """Offline check of everything this run needs. Returns (exit_code, tools)."""
    missing: list = []
    requirements = ["pillow"]
    tools: dict[str, Any] = {"browser": None, "browsers": [], "ffmpeg": None}
    if not args.preview_only:
        browser, candidates, detail = sk_env.find_working_browser(args.browser)
        tools["browser"], tools["browsers"] = browser, candidates
        missing += sk_env.browser_gap(browser, "renders each type plate / 渲染文字与照片图层", detail=detail)
        ffmpeg = sk_env.find_ffmpeg(args.ffmpeg)
        tools["ffmpeg"] = ffmpeg
        if ffmpeg:
            requirements.append("ffmpeg-aac" if args.audio else "ffmpeg")
        else:
            missing += sk_env.ffmpeg_gap(None, purpose="encodes the H.264 MP4 / 编码 H.264 MP4")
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


def load_brief(args: argparse.Namespace) -> tuple:
    cwd = Path.cwd().resolve()
    brief_path = _inside(args.brief, [cwd], frozenset({".json"}), "The brief")
    try:
        brief = json.loads(brief_path.read_text(encoding="utf-8-sig"))
    except ValueError as error:
        raise UserError("The brief is not valid JSON: %s" % error) from None
    if not isinstance(brief, dict):
        raise UserError("The brief must be a JSON object.")
    return brief, [cwd, brief_path.parent]


def gather_assets(brief: dict, roots: list, args: argparse.Namespace) -> tuple:
    """Read local photos (size only goes to the core) and build data URIs for the local plates."""
    from PIL import Image  # noqa: PLC0415

    slots, uris, files = [], {}, {}
    raw_photos = brief.get("photos")
    for item in raw_photos if isinstance(raw_photos, list) else []:
        if not isinstance(item, dict) or not item.get("file"):
            raise UserError("Each entry of `photos` needs `id` and `file`.")
        pid = str(item.get("id") or "")
        path = _inside(str(item["file"]), roots, IMAGE_EXTS, "Photo `%s`" % pid)
        try:
            with Image.open(path) as image:
                width, height = image.size
        except OSError:
            raise UserError("Photo `%s` cannot be opened as an image." % pid) from None
        slot = {"id": pid, "width": int(width), "height": int(height), "kind": item.get("kind") or "photo"}
        if isinstance(item.get("focus"), list):
            slot["focus"] = item["focus"]
        slots.append(slot)
        if sk_assets.ASSET_ID_RE.fullmatch(pid):
            uris[pid] = sk_assets.encode_image_data_uri(path, roots, max_width=1600, max_height=1600, jpeg_quality=86)
            files[pid] = path
    audio_cfg = brief.get("audio") if isinstance(brief.get("audio"), dict) else {}
    audio_raw = args.audio or audio_cfg.get("file")
    audio_path = _inside(str(audio_raw), roots, AUDIO_EXTS, "The audio file") if audio_raw else None
    confirmed = bool(args.audio_licence_confirmed or audio_cfg.get("licenceConfirmed") is True)
    return slots, uris, files, audio_path, confirmed


def build_payload(brief: dict, slots: list, args: argparse.Namespace, has_audio: bool, confirmed: bool, plan: Any) -> dict:
    text_brief = {key: value for key, value in brief.items() if key not in ("photos", "audio")}
    options: dict[str, Any] = {}
    for key, value in (("lang", args.lang), ("mood", args.mood), ("ratios", args.ratios), ("fps", args.fps), ("accent", args.accent)):
        if value:
            options[key] = value
    if args.bpm is not None or args.duration is not None:
        options["rhythm"] = {k: v for k, v in (("bpm", args.bpm), ("durationSec", args.duration)) if v is not None}
    probe = {}
    for key, name in (("kt-display", "display"), ("kt-label", "label")):
        face = plan.face(key, 400 if name == "display" else 600) if plan is not None else None
        if face is not None:
            probe[name] = round(face.measure(FIT_PROBE, 1000.0) / 1000.0, 3)
    return {"brief": text_brief, "options": options,
            "assets": {"photos": slots, "hasAudio": has_audio, "audioLicenceConfirmed": confirmed},
            "fontProbe": probe}


def audit_slots(result: dict, uris: dict) -> None:
    parser = _SlotAudit()
    for timeline in result["timelines"]:
        for scene in timeline["spec"]["scenes"]:
            parser.feed(str(scene.get("bgHtml") or ""))
            for layer in scene.get("layers") or []:
                parser.feed(str(layer.get("html") or ""))
    parser.close()
    unknown = sorted(parser.slots - set(uris))
    if unknown:
        raise UserError("The plan refers to photo slots that were not supplied: %s" % ", ".join(unknown))


def dom_audit(browser: Any, spec: dict, uris: dict, plan: Any, lang: str, work: Path, stem: str) -> dict:
    import sk_motion  # noqa: PLC0415

    bound = sk_motion._bind_spec_assets(spec, uris)
    width, height = int(spec["width"]), int(spec["height"])
    parts = []
    for scene in bound["scenes"]:
        layers = "".join('<div style="position:absolute;inset:0">%s</div>' % layer["html"] for layer in scene["layers"])
        parts.append('<div data-scene="%s" style="position:absolute;left:0;top:0;width:%dpx;height:%dpx;display:none">%s%s</div>'
                     % (scene["id"], width, height, scene["bgHtml"], layers))
    safe = json.dumps(spec["safeZone"]).replace('"', "&quot;")
    body = '<div id="kt-audit" data-w="%d" data-h="%d" data-safe="%s" style="position:relative;width:%dpx;height:%dpx">%s</div>' % (
        width, height, safe, width, height, "".join(parts))
    page = sk_browser.page_html(body, css=plan.css() + "\n" + spec["css"], lang=lang,
                                fonts=sk_browser.font_specs(plan), scripts=DOM_AUDIT_JS, title="layout audit")
    page_path = work / ("audit-%s.html" % stem)
    page_path.write_text(page, encoding="utf-8")
    report = browser.report(page_path, width, height)
    if not report.get("ready"):
        raise sk_browser.BrowserError("The layout audit page did not finish (%s). Pass --browser <path> to use another browser."
                                      % (report.get("error") or "fonts not ready"))
    return (report.get("steps") or {}).get("domAudit") or {}


def write_text(path: Path, text: str) -> None:
    path.write_bytes(text.encode("utf-8"))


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
    # Only now are the brief and the photos read.
    brief, roots = load_brief(args)
    lang = args.lang or str(brief.get("lang") or "en").lower()
    if lang not in LANGS:
        raise UserError("Language `%s` is not offered; use en, zh, ja or ko." % lang)
    if lang != lang_hint:
        plan = sk_fonts.resolve(font_needs(lang), fonts_dirs=args.fonts_dir or ())
        if plan.missing:
            lines = "; ".join("%s (%s)" % item for item in plan.missing)
            raise UserError("Fonts for `%s` are missing: %s. Put them in ./fonts or pass --fonts-dir." % (lang, lines))
        tools["fonts"] = plan
    plan = tools["fonts"]
    slots, uris, files, audio_path, confirmed = gather_assets(brief, roots, args)
    payload = build_payload(brief, slots, args, audio_path is not None, confirmed, plan)

    import core  # noqa: PLC0415

    result = core.assemble_kinetic_showcase(payload)
    if args.dump_core_io:
        dump = Path(args.dump_core_io).resolve()
        dump.mkdir(parents=True, exist_ok=True)
        write_text(dump / "core-input.json", json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
        write_text(dump / "core-output.json", json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    if not result.get("ok"):
        lines = ["The brief was stopped by %d check(s); nothing was rendered:" % len(result.get("errors") or [])]
        lines += ["- [%s] %s: %s" % (e["code"], e["field"], e["message"]) for e in result.get("errors") or []]
        raise UserError("\n".join(lines))
    audit_slots(result, uris)

    import sk_motion  # noqa: PLC0415

    # Stage 1: local lint of every timeline before anything is drawn.
    lint_reports = {}
    for timeline in result["timelines"]:
        lint = sk_motion.lint_timeline(timeline["spec"], asset_files=files, workspace_roots=roots)
        lint_reports[timeline["ratio"]] = lint
        if not lint["ok"]:
            raise UserError("Timeline %s failed the local lint: %s" % (timeline["ratio"], "; ".join(lint["errors"])))

    audit = dict(result["audit"])
    audit["lint"] = {ratio: {"frames": lint["totalFrames"], "warnings": lint["warnings"]} for ratio, lint in lint_reports.items()}
    audit["fonts"] = {"notes": list(plan.notes), "probe": payload["fontProbe"]}
    audit["mode"] = "preview-only" if args.preview_only else "full"
    outputs: list[str] = []
    crf = max(14, min(28, int(args.crf)))
    title = "%s - Kinetic Type" % (brief.get("product", {}).get("name") if isinstance(brief.get("product"), dict) else brief.get("brand"))

    with Staging(args.out) as staging:
        stage_dir = staging.path
        work = Path(tempfile.mkdtemp(prefix=".kt-work-", dir=str(stage_dir.parent)))
        try:
            write_text(stage_dir / "storyboard.md", result["storyboardMd"])
            write_text(stage_dir / "storyboard.csv", "\ufeff" + result["storyboardCsv"])
            write_text(stage_dir / "captions.srt", result["captionsSrt"])
            write_text(stage_dir / "captions.vtt", result["captionsVtt"])
            # Stage 2: one self-contained interactive preview per canvas.
            for timeline in result["timelines"]:
                name = "preview-timeline-%s.html" % timeline["file"]
                sk_motion.write_preview_html(timeline["spec"], stage_dir / name, asset_uris=uris,
                                             font_css=plan.css(), title="%s %s" % (title, timeline["ratio"]))
                outputs.append(name)
            # Stage 3: frame-exact render.
            if not args.preview_only:
                browser = sk_browser.Browser(tools["browsers"] or tools["browser"], work_dir=str(work), parallel=3)
                ffmpeg = sk_ffmpeg.FFmpeg(str(tools["ffmpeg"]))
                audit["domAudit"] = {}
                audit["videos"] = []
                for timeline in result["timelines"]:
                    stem = timeline["file"]
                    dom = dom_audit(browser, timeline["spec"], uris, plan, lang, work, stem)
                    audit["domAudit"][timeline["ratio"]] = dom
                    if dom.get("offCanvas") or dom.get("offSafe") or dom.get("brokenImages"):
                        raise UserError(
                            "Layout audit failed on %s with the fonts found on this computer (off canvas: %s; outside safe box: %s; "
                            "broken images: %s). Install the listed fonts or shorten the text."
                            % (timeline["ratio"], dom.get("offCanvas"), dom.get("offSafe"), dom.get("brokenImages")))
                    target = stage_dir / ("kinetic-%s.mp4" % stem)
                    silent = (work / ("silent-%s.mp4" % stem)) if audio_path else target
                    (work / stem).mkdir(parents=True, exist_ok=True)
                    plates = SheetBrowser(browser, work / stem)
                    plates.prepare(timeline["spec"], uris, plan, lang)
                    info = sk_motion.render_timeline(
                        timeline["spec"], silent, browser=plates, ffmpeg=ffmpeg, work_dir=work / stem,
                        asset_uris=uris, font_plan=plan, lang=lang, crf=crf,
                        keyframe_pngs_dir=stage_dir / "stills" / stem)
                    if audio_path:
                        ffmpeg.add_audio(silent, audio_path, target, fade_out=0.8)
                    probe = ffmpeg.probe(target)
                    if probe.get("width") != timeline["width"] or probe.get("height") != timeline["height"]:
                        raise sk_ffmpeg.FFmpegError("%s came out as %sx%s." % (target.name, probe.get("width"), probe.get("height")))
                    audit["videos"].append({"file": target.name, "ratio": timeline["ratio"], "width": probe["width"],
                                            "height": probe["height"], "frames": info["frames"], "fps": info["fps"],
                                            "seconds": probe.get("duration"), "audio": bool(probe.get("has_audio"))})
                    outputs.append(target.name)
            write_text(stage_dir / "audit-report.json", json.dumps(audit, ensure_ascii=False, indent=2) + "\n")
            write_text(stage_dir / "audit-report.md", result["auditMd"])
        finally:
            shutil.rmtree(work, ignore_errors=True)
    console("Done: %s" % Path(args.out).resolve())
    console("Files: storyboard.md, storyboard.csv, captions.srt, captions.vtt, audit-report.json, audit-report.md, "
            + ", ".join(outputs))
    for warning in result.get("warnings") or []:
        console("Note [%s]: %s" % (warning["code"], warning["message"]))
    if args.preview_only:
        console("Preview only. Open the preview-timeline HTML, then rerun without --preview-only and the same MP4.")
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
if __name__ == "__main__":
    raise SystemExit(main())
