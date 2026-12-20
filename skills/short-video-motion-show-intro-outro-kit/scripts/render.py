"""Render a show package: intro, outro, lower thirds and chapter cards that stay readable on any footage.

Formal entry of the Skilland skill short-video-motion-show-intro-outro-kit. Everything runs on this computer:
a headless Chrome or Edge sets the type and draws the plates, Python moves the pixels, FFmpeg encodes.
No music, no image model, no online service.

    python scripts/render.py --check-env [--preset P] [--langs en,zh]
    python scripts/render.py  --show show.json [options]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

from _skill_environment import check_environment  # noqa: E402

import kit_styles as styles  # noqa: E402
import kit_tools as tools  # noqa: E402

try:
    import kit_checks as checks  # noqa: E402
    import kit_docs as docs  # noqa: E402
    import kit_encode as encode  # noqa: E402
    import kit_looks as looks  # noqa: E402
    import kit_page as page  # noqa: E402
    import kit_plan as plan  # noqa: E402
except ImportError as error:
    # Without Pillow the entry still lists every missing tool in one message instead of a traceback.
    if error.name != "PIL":
        raise
    checks = docs = encode = looks = page = plan = None

SKILL_NAME = "short-video-motion-show-intro-outro-kit"
SKILL_VERSION = "0.9.0"
SKILL_DIR = SCRIPTS.parent
KINDS = ("intro", "outro", "lower-third", "chapter", "bug")


def say(text=""):
    tools.console(text)


class Stop(Exception):
    """A problem the user can fix; printed without a traceback, exit code 2."""


def look_class(name):
    if name == "broadcast-desk":
        from look_broadcast import BroadcastDesk
        return BroadcastDesk
    if name == "marquee-night":
        from look_marquee import MarqueeNight
        return MarqueeNight
    from look_lofi import LofiStudio
    return LofiStudio


# ---------- arguments ----------

def build_parser():
    parser = argparse.ArgumentParser(
        description="Render a show package (intro, outro, lower thirds, chapter cards) with transparent overlays.")
    parser.add_argument("--check-env", action="store_true", help="Check FFmpeg, the browser and fonts only; reads no material")
    parser.add_argument("--show", help="show.json with the show name, host, guests and chapters")
    parser.add_argument("--preset", choices=styles.LOOKS, help="marquee-night, broadcast-desk (default) or lo-fi-studio")
    parser.add_argument("--langs", default="en", help="Languages used in show.json, e.g. en,zh (fonts are checked for these)")
    parser.add_argument("--seed", type=int, help="Season variation (0, 1, 2 ...); kept in show.json once chosen")
    parser.add_argument("--accent", help="Brand accent #RRGGBB (overrides brand.accent; adjusted to keep 7:1)")
    parser.add_argument("--aspects", default="16x9,9x16", help="16x9, 9x16 or both (default both)")
    parser.add_argument("--only", default="", help="Comma-separated element names to re-render, e.g. lower-third-02")
    parser.add_argument("--parts", default="", help="Element kinds to render: intro,outro,lower-third,chapter,bug")
    parser.add_argument("--png", choices=("lower-thirds", "all", "none"), default="lower-thirds",
                        help="Which overlays also get a PNG sequence (default lower-thirds)")
    parser.add_argument("--mov", action="store_true", help="Also write ProRes 4444 MOV files with transparency")
    parser.add_argument("--no-bug", action="store_true", help="Skip the corner bug (Broadcast Desk makes one by default)")
    parser.add_argument("--bug", action="store_true", help="Add a corner bug to Marquee Night or Lo-fi Studio")
    parser.add_argument("--footage", help="A still from the user's video: picks Lo-fi card brightness and adds check frames")
    parser.add_argument("--card", choices=("dark", "light", "dark-keyline"), help="Lo-fi Studio card version")
    parser.add_argument("--storyboard-only", action="store_true",
                        help="No browser or FFmpeg: write the timing sheet, text table, cue file and an HTML preview")
    parser.add_argument("--fonts-dir", help="Extra folder with the fonts listed in references/fonts.md")
    parser.add_argument("--ffmpeg", help="Path to ffmpeg (or its folder) when it is not found automatically")
    parser.add_argument("--browser", help="Path to Chrome or Edge when it is not found automatically")
    parser.add_argument("--out", help="Output folder (default ./show-kit-output/<show>)")
    parser.add_argument("--keep-work", action="store_true", help="Keep the browser pages and sprite sheets")
    return parser


def parse_langs(value):
    langs = [v.strip() for v in (value or "en").split(",") if v.strip()]
    bad = [v for v in langs if v not in plan.LANGS]
    if bad:
        raise Stop("--langs accepts en, zh, ja, ko (got %s)." % ", ".join(bad))
    return sorted(set(langs) | {"en"})


def parse_aspects(value):
    items = [v.strip().replace(":", "x") for v in (value or "").split(",") if v.strip()]
    bad = [v for v in items if v not in looks.ASPECTS]
    if bad or not items:
        raise Stop("--aspects accepts 16x9 and 9x16.")
    return [a for a in looks.ASPECTS if a in items]


def font_folders(args):
    folders = [Path.cwd() / "fonts"]
    if args.fonts_dir:
        folders.insert(0, Path(args.fonts_dir).expanduser())
    return folders


# ---------- environment (no material is read here) ----------

def writable(folder: Path) -> bool:
    """True when a file can be created in the folder, or in its nearest existing parent."""
    folder = folder.expanduser().resolve()
    while not folder.exists() and folder.parent != folder:
        folder = folder.parent
    try:
        with tempfile.TemporaryFile(dir=folder):
            return True
    except OSError:
        return False


def output_target(args) -> Path:
    return Path(args.out) if args.out else Path.cwd()


def tool_gaps(args, found):
    """FFmpeg and the browser; neither needs Pillow."""
    extra = []
    if not args.storyboard_only:
        need = list(tools.REQUIRED_ENCODERS) + (list(tools.OPTIONAL_ENCODERS) if args.mov else [])
        ffmpeg, missing = tools.locate_ffmpeg(args.ffmpeg, need)
        found["ffmpeg"] = ffmpeg
        if ffmpeg is None:
            extra.append(("FFmpeg (libx264, libvpx-vp9, png%s)" % (", prores_ks" if args.mov else ""),
                          "encodes MP4, transparent WebM and PNG sequences / 编码 MP4、透明 WebM 和 PNG 序列"))
        elif missing:
            extra.append(("FFmpeg encoders: %s" % ", ".join(missing),
                          "this FFmpeg build lacks them; install a full build / 当前 FFmpeg 缺少这些编码器，请装完整版"))
        elif args.ffmpeg and Path(ffmpeg) != Path(args.ffmpeg) and Path(ffmpeg).parent != Path(args.ffmpeg):
            found["notes"].append("--ffmpeg %s was not usable; using %s." % (args.ffmpeg, ffmpeg))
        browser = tools.locate_browser(args.browser)
        found["browser"] = browser
        if browser is None:
            extra.append(("Google Chrome or Microsoft Edge", "sets the type and draws the plates / 排字并画衬底"))
    return extra


def write_check(args) -> int:
    target = output_target(args).expanduser().resolve()
    if writable(target):
        return 0
    print("The output folder cannot be written to: %s. Choose a folder you can write to with --out; this run added "
          "nothing to usage. / 输出文件夹不可写，请用 --out 换一个可写的文件夹；本次运行没有增加用量。" % target,
          file=sys.stderr)
    return 2


def environment(args, presets, langs, report):
    """Return (code, tools dict). Every missing item is reported at once; nothing from the task is read."""
    found = {"ffmpeg": None, "browser": None, "index": None, "notes": []}
    requirements = ["pillow"]
    extra = tool_gaps(args, found)
    if page is None:
        check_environment(requirements, extra_missing=extra)
        print("The fonts of the chosen look are checked once Pillow is installed (references/fonts.md).",
              file=sys.stderr)
        write_check(args)
        return 2, found
    index = tools.FontIndex(font_folders(args))
    found["index"] = index
    missing_fonts = []
    for preset in presets:
        plan_ = page.FontPlan(styles.load_look(preset), index, langs)
        for name, purpose in plan_.missing:
            if name not in [m[0] for m in missing_fonts]:
                missing_fonts.append((name + " — official pages: references/fonts.md", purpose))
        found["notes"].extend(n for n in plan_.notes if n not in found["notes"])
        found.setdefault("fonts", {}).update({preset: plan_.used})
    if not args.storyboard_only:
        extra.extend(missing_fonts)
    elif missing_fonts:
        found["notes"].append("Fonts missing for the final render (the preview uses whatever is installed): "
                              + "; ".join(n.split(" — ")[0] for n, _ in missing_fonts))
    code = check_environment(requirements, ffmpeg=str(found["ffmpeg"] or "ffmpeg"), extra_missing=extra)
    if code and not args.storyboard_only:
        print("Without FFmpeg or a browser the skill can still write the timing sheet, text table and an HTML "
              "preview: add --storyboard-only.", file=sys.stderr)
    code = max(code, write_check(args))
    if report and code == 0:
        say("Environment ready / 环境就绪")
        say("- Python %d.%d" % sys.version_info[:2])
        if not args.storyboard_only:
            say("- FFmpeg: %s" % found["ffmpeg"])
            say("- Browser: %s" % found["browser"])
        for preset, used in found.get("fonts", {}).items():
            for alias, name in used.items():
                say("- %s %s: %s" % (preset, alias[2:], name))
        for note in found["notes"]:
            say("- Note: " + note)
    return code, found


# ---------- main ----------

def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if page is None:
        return environment(args, [], [], report=False)[0]
    try:
        langs = parse_langs(args.langs)
        aspects = parse_aspects(args.aspects)
        presets = [args.preset or styles.DEFAULT_LOOK]
        if args.check_env:
            code, _ = environment(args, presets, langs, report=True)
            return code
        if not args.show:
            raise Stop("Give the show details with --show show.json (see references/show-format.md). It needs at "
                       "least the show name and the host.")
        for label, value in (("--show", args.show), ("--footage", args.footage)):
            if value and not Path(value).is_file():
                raise Stop("%s file not found: %s" % (label, value))
        if args.accent and not styles.is_hex(args.accent):
            raise Stop("--accent is written #RRGGBB, for example #2A9D8F.")
        code, found = environment(args, presets, langs, report=False)
        if code:
            return code
        task = "local"
        return run(args, langs, aspects, found, task)
    except (Stop, plan.Problem) as problem:
        print(str(problem), file=sys.stderr)
        return 2
    except RuntimeError as problem:
        print("Rendering stopped: %s Run again with the same task ID." % problem, file=sys.stderr)
        return 1


def run(args, langs, aspects, found, task):
    started = time.time()
    notes = list(found["notes"])
    show_path = Path(args.show).resolve()
    raw = plan.read_show(show_path)
    show, missing = plan.normalise(raw, show_path.parent)
    if missing:
        raise Stop("show.json is missing: %s. Ask the user for these; nothing is invented." % ", ".join(
            dict.fromkeys(missing)))
    if args.accent:
        show["accent"] = args.accent.upper()
    look_choice = plan.season_look(show, args.preset, args.seed, notes)
    preset = look_choice["preset"]
    tokens = styles.load_look(preset)
    text = plan.lines(show)
    text_langs = plan.all_text_langs(text)
    extra_langs = [l for l in text_langs if l not in langs]
    index = found["index"]
    fonts = page.FontPlan(tokens, index, sorted(set(text_langs) | set(langs)))
    if fonts.missing and args.storyboard_only:
        note = ("Fonts missing for the final render (the preview uses whatever is installed): "
                + "; ".join(n for n, _ in fonts.missing))
        if note not in notes:
            notes.append(note)
    elif fonts.missing:
        raise Stop("Fonts are missing for this show (%s): %s. Run --check-env --preset %s --langs %s first; "
                   "official download pages are in references/fonts.md." % (
                       ", ".join(extra_langs) or preset, "; ".join(n for n, _ in fonts.missing), preset,
                       ",".join(text_langs)))
    notes.extend(n for n in fonts.notes if n not in notes)
    pal = styles.palette_for(tokens, look_choice["palette"], show["accent"], notes)

    footage = None
    if args.footage:
        from PIL import Image
        with Image.open(args.footage) as opened:
            footage = opened.convert("RGB")
    card = args.card or look_choice.get("card")
    card_reason = "chosen with --card" if args.card else ("kept from show.json" if card else "")
    if preset == "lo-fi-studio" and not card:
        if footage is not None:
            card, card_reason = docs.pick_card(tokens, footage)
        else:
            card, card_reason = "dark", "no footage still given (default dark card)"
    look_choice["card"] = card if preset == "lo-fi-studio" else None

    only = [v.strip() for v in args.only.split(",") if v.strip()]
    kinds = [v.strip() for v in args.parts.split(",") if v.strip()]
    bad = [k for k in kinds if k not in KINDS]
    if bad:
        raise Stop("--parts accepts %s." % ", ".join(KINDS))
    want_bug = (preset == "broadcast-desk" and not args.no_bug) or args.bug
    options = {"episode": show["episode_no"], "outro_seconds": show["outro_seconds"], "lt_seconds": show["lt_seconds"],
               "card": card, "bug": want_bug, "seed": look_choice["seed"]}
    if show["logo_given"]:
        notes.append("brand.logo is not placed by this version; the show name is set in type. Add the logo in the "
                     "editor if needed.")

    out = Path(args.out).resolve() if args.out else Path.cwd() / "show-kit-output" / tools.slug(show["show"], "show")
    try:
        out.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=out):
            pass
    except OSError as problem:
        raise Stop("Cannot write to the output folder %s (%s). Choose a folder you can write to with --out and "
                   "run again with the same task ID." % (out, problem.strerror or problem)) from None
    partial = bool(only or kinds)

    built = {}
    problems = []
    for aspect in aspects:
        look = look_class(preset)(tokens, pal, look_choice["rhythm"], text, aspect, fonts, options)
        look.build_fits()
        for fit in look.f.values():
            gaps = fonts.uncovered(fit.role, fit.lang, fit.text)
            if gaps:
                problems.append("No installed font draws %s in \"%s\". Install the font listed for %s in "
                                "references/fonts.md, or remove the characters." % (" ".join(gaps), fit.text, fit.lang))
        built[aspect] = look
    if problems and args.storyboard_only:
        notes.append("%d text lines have no installed font that draws them yet; the preview falls back to system "
                     "fonts. Install the fonts above before the full render." % len(set(problems)))
    elif problems:
        raise Stop("\n".join(dict.fromkeys(problems)))

    if args.storyboard_only:
        for look in built.values():
            docs.estimate(look)
            look.build_cells()
        return storyboard_only(args, out, show, raw, text, look_choice, pal, tokens, built, notes, fonts, task, started)

    work = out / ".work"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    pids = []
    browser = found["browser"]
    for aspect, look in built.items():
        loaded = page.measure(list(look.f.values()), fonts, browser, work, work / ("profile-m-" + aspect), pids)
        failed = [alias for alias, ok in loaded.items() if not ok]
        if failed:
            raise Stop("The browser could not load these fonts: %s. Reinstall them (references/fonts.md)." % ", ".join(
                fonts.used.get(a, a) for a in failed))
        look.overflow_check()
        look.build_cells()
        problems.extend(look.problems)
    if problems:
        raise Stop("Stopped before rendering — text does not fit:\n- " + "\n- ".join(dict.fromkeys(problems)))

    ffmpeg = found["ffmpeg"]
    ffprobe = tools.ffprobe_of(ffmpeg)
    report = {"skill": SKILL_NAME, "version": SKILL_VERSION, "task": "recorded", "preset": preset,
              "palette": look_choice["palette"], "rhythm": look_choice["rhythm"], "seed": look_choice["seed"],
              "card": look_choice.get("card"), "card_reason": card_reason or None, "lang": show["lang"],
              "langs": text_langs, "fonts": fonts.used, "contrast": styles.contrast_table(tokens, pal),
              "defaults": text["defaults"], "elements": [], "notes": notes}
    written = []
    for aspect, look in built.items():
        sprites = page.render_cells(look.cells, fonts, browser, work, work / ("profile-s-" + aspect), pids)
        look.sp = sprites
        bg_png = out / aspect / "background.png"
        (out / aspect).mkdir(parents=True, exist_ok=True)
        if not partial or not bg_png.is_file():
            docs.render_background(look, fonts, browser, work, bg_png, pids)
            written.append(bg_png)
        elements = [e for e in look.elements() if e.kind != "bug" or want_bug]
        if only:
            unknown = [o for o in only if o not in {e.eid for e in elements}]
            if unknown:
                raise Stop("--only names not in this show: %s. Names: %s" % (
                    ", ".join(unknown), ", ".join(e.eid for e in elements)))
            elements = [e for e in elements if e.eid in only]
        if kinds:
            elements = [e for e in elements if e.kind.split("-corner")[0] in kinds or
                        (e.kind == "chapter-corner" and "chapter" in kinds)]
        for element in elements:
            say("Rendering %s %s (%.1f s)" % (aspect, element.eid, element.seconds))
            row = render_element(args, out, aspect, look, element, ffmpeg, ffprobe, bg_png, work, pids, footage)
            report["elements"].append(row)
            written.extend(out / f for f in row["files"])
        if footage is not None and not partial:
            reel_path = review_reel(out, aspect, look, elements, ffmpeg, Path(args.footage), work, pids)
            if reel_path:
                report.setdefault("review_reels", []).append(reel_path.relative_to(out).as_posix())
            else:
                notes.append("The %s review reel could not be written (see .work logs with --keep-work)." % aspect)
    if not partial:
        report["docs"] = docs.write_package_docs(out, show, raw, text, look_choice, pal, tokens, built,
                                                          report, fonts)
    report["seconds"] = round(time.time() - started, 1)
    name = "kit-report.json" if not partial else "kit-report-%s.json" % tools.slug("-".join(only or kinds))
    (out / name).write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    if not args.keep_work:
        shutil.rmtree(work, ignore_errors=True)
    failures = [r for r in report["elements"] if not r["checks"]["pass"]]
    say("Output folder: %s" % out)
    say("Elements: %d rendered, %d with failed checks" % (len(report["elements"]), len(failures)))
    for row in failures:
        say("  check failed: %s %s — %s" % (row["aspect"], row["id"], ", ".join(row["checks"]["failed"])))
    for note in notes:
        say("Note: " + note)
    if text["defaults"] and not partial:
        say("Default lines used (marked in TEMPLATE.md): " + ", ".join(text["defaults"]))
    return 0 if not failures else 1


def review_reel(out, aspect, look, elements, ffmpeg, footage_path, work, pids):
    """One of each part in viewing order: intro, first lower third and chapter corner over the footage still,
    outro."""
    folder = out / aspect
    picks = []
    for kind in ("intro", "lower-third", "chapter-corner", "outro"):
        element = next((e for e in elements if e.kind == kind), None)
        if element is None:
            continue
        if element.opaque and (folder / (element.eid + ".mp4")).is_file():
            picks.append((folder / (element.eid + ".mp4"), False))
        elif (folder / (element.eid + ".webm")).is_file():
            picks.append((folder / (element.eid + ".webm"), True))
    if not picks:
        return None
    target = folder / "review-reel.mp4"
    say("Rendering %s review reel" % aspect)
    code = encode.reel(ffmpeg, picks, footage_path, (look.W, look.H), target, pids,
                       log=work / ("ffmpeg-reel-%s.log" % aspect))
    return target if code == 0 and target.is_file() else None


def render_element(args, out, aspect, look, element, ffmpeg, ffprobe, bg_png, work, pids, footage):
    folder = out / aspect
    folder.mkdir(parents=True, exist_ok=True)
    size = (look.W, look.H)
    outputs = {}
    if element.opaque:
        outputs["mp4"] = folder / (element.eid + ".mp4")
    if element.overlay:
        outputs["webm"] = folder / (element.eid + ".webm")
        want_png = args.png == "all" or (args.png == "lower-thirds" and element.png_default)
        if want_png:
            seq = folder / (element.eid + "-png")
            shutil.rmtree(seq, ignore_errors=True)
            seq.mkdir()
            outputs["png"] = seq / (element.eid.replace("-", "_") + "_%04d.png")
        if args.mov:
            outputs["mov"] = folder / (element.eid + ".mov")
    log = work / ("ffmpeg-%s-%s.log" % (aspect, element.eid))
    encoder = encode.Encoder(ffmpeg, size, outputs, background=bg_png if element.opaque else None,
                             grain=look.grain(), pids=pids, log=log)
    hold_index = min(element.frames - 1, int(round(element.hold * looks.FPS)))
    hashes, name_hashes = [], []
    first = last = hold = None
    try:
        for i in range(element.frames):
            frame = element.frame(size, i)
            encoder.write(frame)
            digest = hashlib.blake2b(frame.tobytes(), digest_size=12).digest()
            hashes.append(digest)
            if element.name_rect:
                crop = frame.crop(tuple(int(v) for v in element.name_rect))
                visible = crop.getchannel("A").getextrema()[1] > 0
                name_hashes.append(hashlib.blake2b(crop.tobytes(), digest_size=12).digest() if visible else None)
            if i == 0:
                first = frame
            if i == element.frames - 1:
                last = frame
            if i == hold_index:
                hold = frame
    finally:
        code = encoder.close()
    if code:
        raise Stop("FFmpeg failed on %s %s; see the log in %s (run with --keep-work)." % (aspect, element.eid, log))
    files = [p.relative_to(out).as_posix() for k, p in outputs.items() if k != "png"]
    if "png" in outputs:
        files.append(outputs["png"].parent.relative_to(out).as_posix() + "/")
    key_dir = out / "keyframes" / aspect
    key_dir.mkdir(parents=True, exist_ok=True)
    hold.save(key_dir / (element.eid + ".png"))
    files.append((key_dir / (element.eid + ".png")).relative_to(out).as_posix())
    check_dir = out / "checks" / aspect
    check_dir.mkdir(parents=True, exist_ok=True)
    result = {"id": element.eid, "aspect": aspect, "kind": element.kind, "label": element.label,
              "seconds": element.seconds, "frames": element.frames, "files": files, "story": element.story}
    failed = []
    c = {}
    if element.overlay:
        c["first_alpha_max"] = checks.alpha_max(first)
        c["last_alpha_max"] = checks.alpha_max(last)
        if c["first_alpha_max"] or c["last_alpha_max"]:
            failed.append("first or last frame not fully transparent")
        sheet = checks.four_up(hold)
        sheet_path = check_dir / (element.eid + "-four-up.png")
        sheet.save(sheet_path, optimize=True)
        files.append(sheet_path.relative_to(out).as_posix())
        hold_t = hold_index / looks.FPS
        masks = [("+".join(cids), look.plate_mask(element, cids, hold_t), colour) for cids, colour in element.plates]
        c["plates"] = checks.plate_scores(hold, masks)
        if not all(p["pass"] for p in c["plates"]):
            failed.append("plate edge or text contrast below target")
        decoded = encode.decode_frame(ffmpeg, outputs["webm"], hold_index, work / ("dec-%s-%s.png" % (aspect, element.eid)), pids)
        if decoded is not None:
            c["webm_edge_delta_e"] = checks.edge_delta(hold, decoded)
            worst = max((v["p95"] for k, v in c["webm_edge_delta_e"].items() if isinstance(v, dict)), default=0)
            c["webm_edge_delta_e_p95"] = worst
            if worst > 6:
                failed.append("WebM edge colour differs (ΔE p95 %.1f > 6)" % worst)
        else:
            failed.append("WebM could not be decoded with alpha")
        if footage is not None:
            shot = footage.resize(size).convert("RGBA")
            shot.alpha_composite(hold)
            fpath = check_dir / (element.eid + "-on-footage.jpg")
            shot.convert("RGB").save(fpath, quality=88)
            files.append(fpath.relative_to(out).as_posix())
    motion_ok = len(hashes) >= 4 and hashes[0] != hashes[1] and hashes[1] != hashes[2] and \
        hashes[-1] != hashes[-2] and hashes[-2] != hashes[-3]
    c["moving_first_last_two_frames"] = motion_ok
    if not motion_ok:
        failed.append("first or last two frames do not move")
    window = hashes[hold_index:hold_index + 9]
    c["hold_moves"] = len(set(window)) > 1
    if not c["hold_moves"] and not element.still:
        failed.append("nothing moves during the hold")
    if element.name_rect:
        best = run_len = 0
        for n in range(1, len(name_hashes)):
            if name_hashes[n] is not None and name_hashes[n] == name_hashes[n - 1]:
                run_len += 1
                best = max(best, run_len)
            else:
                run_len = 0
        c["name_still_seconds"] = round((best + 1) / looks.FPS, 2) if best else 0
        if c["name_still_seconds"] < 1.6:
            failed.append("show name still for less than 1.6 s")
    area = looks.SAFE[aspect]
    c["inside_safe_area"] = all(checks.inside(r, area) for r in element.texts if r)
    if not c["inside_safe_area"]:
        failed.append("text outside the safe area")
    rail = looks.RAIL.get(aspect)
    if rail:
        c["clear_of_right_buttons"] = not any(checks.overlaps(r, rail) for r in element.texts if r)
        if not c["clear_of_right_buttons"]:
            failed.append("text under the platform's right-hand buttons")
    c["corners_clear"] = element.kind == "bug" or all(checks.corners_clear(r, size) for r in element.texts if r)
    if not c["corners_clear"]:
        failed.append("text in a 160×90 corner")
    if element.kind == "lower-third":
        box = element.texts[0]
        default_zone, zone = looks.LT_ZONES[aspect]
        c["lower_third_zone"] = checks.inside(box, zone)
        c["lower_third_default_zone"] = checks.inside(box, default_zone)
        if not c["lower_third_zone"]:
            failed.append("lower third outside its zone")
    probes = {}
    for key, path in outputs.items():
        if key == "png":
            frames = sorted(path.parent.glob("*.png"))
            probes["png"] = {"frames": len(frames)}
            if frames:
                from PIL import Image
                with Image.open(frames[0]) as im:
                    probes["png"]["mode"] = im.mode
            if probes["png"]["frames"] != element.frames or probes["png"].get("mode") != "RGBA":
                failed.append("PNG sequence frame count or mode wrong")
            continue
        info = encode.probe(ffprobe, path)
        probes[key] = info
        if info:
            if abs(info["duration"] - element.seconds) > 1 / looks.FPS + 0.002:
                failed.append("%s duration %.3f s" % (key, info["duration"]))
            if info["audio_streams"]:
                failed.append("%s has an audio stream" % key)
            if key == "webm" and not (info.get("alpha_mode") == "1" or info.get("pix_fmt") == "yuva420p"):
                failed.append("WebM has no alpha")
    c["probe"] = probes
    c["failed"] = failed
    c["pass"] = not failed
    result["checks"] = c
    (check_dir / (element.eid + ".json")).write_text(json.dumps(result, indent=2, ensure_ascii=False, default=str)
                                                     + "\n", encoding="utf-8")
    result["files"].append((check_dir / (element.eid + ".json")).relative_to(out).as_posix())
    return result


def storyboard_only(args, out, show, raw, text, look_choice, pal, tokens, built, notes, fonts, task, started):
    files = docs.write_package_docs(out, show, raw, text, look_choice, pal, tokens, built, None, fonts,
                                    storyboard_only=True)
    say("Output folder: %s" % out)
    say("Storyboard only: timing sheet, text table, cue file and an approximate HTML preview (no video).")
    for name in files:
        say("- " + name)
    for note in notes:
        say("Note: " + note)
    if text["defaults"]:
        say("Default lines used (marked in TEMPLATE.md): " + ", ".join(text["defaults"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
