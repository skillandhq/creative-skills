"""Clean Clinical Report Deck: formal entry point.

    python -B scripts/render.py --check-env [--lang en|zh|ja|ko] [--no-preview]
    python -B scripts/render.py --brief brief.json --out out-dir
        [--mood clear-sky|aqua-mint|polar-indigo] [--lang en|zh|ja|ko] [--aspect 16:9|4:3]
        [--no-preview] [--fonts-dir DIR] [--soffice PATH] [--browser PATH] [--dump-core-io DIR]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from _skill_environment import check_environment as framework_check  # noqa: E402
import core  # noqa: E402
import sk_env  # noqa: E402
import sk_fonts  # noqa: E402
from sk_workspace import Staging, console, output_problem  # noqa: E402

SKILL_NAME = "presentation-reporting-clean-clinical-report-deck"
SKILL_VERSION = "0.9.0"
MAX_BRIEF_BYTES = 120 * 1024

CJK = {"zh": "Noto Sans SC", "ja": "Noto Sans JP", "ko": "Noto Sans KR"}
FONT_PAGES = {
    "Noto Sans": "fonts.google.com/noto/specimen/Noto+Sans",
    "Noto Sans SC": "fonts.google.com/noto/specimen/Noto+Sans+SC",
    "Noto Sans JP": "fonts.google.com/noto/specimen/Noto+Sans+JP",
    "Noto Sans KR": "fonts.google.com/noto/specimen/Noto+Sans+KR",
}

MSG = {
    "usage": {
        "en": "Give --brief <brief.json> and --out <new or empty folder>.",
        "zh": "请提供 --brief <brief.json> 和 --out <新建或空文件夹>。",
        "ja": "--brief <brief.json> と --out <新規または空のフォルダ> を指定してください。",
        "ko": "--brief <brief.json>과 --out <새 폴더 또는 빈 폴더>를 지정해 주세요.",
    },
    "out": {
        "en": "Output folder problem: {d}",
        "zh": "\u8f93\u51fa\u6587\u4ef6\u5939\u6709\u95ee\u9898\uff08\u9700\u8981\u65b0\u5efa\u6216\u7a7a\u6587\u4ef6\u5939\uff09\uff1a{d}",
        "ja": "\u51fa\u529b\u30d5\u30a9\u30eb\u30c0\u306b\u554f\u984c\u304c\u3042\u308a\u307e\u3059\uff08\u65b0\u898f\u307e\u305f\u306f\u7a7a\u306e\u30d5\u30a9\u30eb\u30c0\u304c\u5fc5\u8981\uff09\uff1a{d}",
        "ko": "\ucd9c\ub825 \ud3f4\ub354\uc5d0 \ubb38\uc81c\uac00 \uc788\uc2b5\ub2c8\ub2e4(\uc0c8 \ud3f4\ub354 \ub610\ub294 \ube48 \ud3f4\ub354 \ud544\uc694): {d}",
    },
    "licence": {
        "en": "Stopped before reading or writing: {d}",
        "zh": "\u8bb8\u53ef\u6838\u9a8c\u672a\u901a\u8fc7\uff0c\u672a\u8bfb\u53d6\u7d20\u6750\u3001\u672a\u751f\u6210\u6587\u4ef6\uff1a{d}",
        "ja": "\u30e9\u30a4\u30bb\u30f3\u30b9\u78ba\u8a8d\u304c\u901a\u3089\u306a\u304b\u3063\u305f\u305f\u3081\u3001\u8aad\u307f\u53d6\u308a\u3082\u51fa\u529b\u3082\u884c\u3063\u3066\u3044\u307e\u305b\u3093\uff1a{d}",
        "ko": "\ub77c\uc774\uc120\uc2a4 \ud655\uc778\uc774 \ud1b5\uacfc\ub418\uc9c0 \uc54a\uc544 \uc77d\uae30\uc640 \uc0dd\uc131\uc744 \ud558\uc9c0 \uc54a\uc558\uc2b5\ub2c8\ub2e4: {d}",
    },
    "brief": {
        "en": "The brief could not be used: {d}",
        "zh": "\u7b80\u62a5\u65e0\u6cd5\u4f7f\u7528\uff1a{d}",
        "ja": "\u30d6\u30ea\u30fc\u30d5\u3092\u4f7f\u7528\u3067\u304d\u307e\u305b\u3093\uff1a{d}",
        "ko": "\ube0c\ub9ac\ud504\ub97c \uc0ac\uc6a9\ud560 \uc218 \uc5c6\uc2b5\ub2c8\ub2e4: {d}",
    },
    "blocked": {
        "en": "The brief was stopped by {n} check(s):",
        "zh": "\u7b80\u62a5\u88ab {n} \u9879\u68c0\u67e5\u62e6\u4e0b\uff1a",
        "ja": "\u30d6\u30ea\u30fc\u30d5\u306f {n} \u4ef6\u306e\u30c1\u30a7\u30c3\u30af\u3067\u505c\u6b62\u3057\u307e\u3057\u305f\uff1a",
        "ko": "\ube0c\ub9ac\ud504\uac00 {n}\uac74\uc758 \uc810\uac80\uc5d0\uc11c \uc911\ub2e8\ub418\uc5c8\uc2b5\ub2c8\ub2e4:",
    },
    "retry": {
        "en": "Fix this and rerun with the same.",
        "zh": "\u4fee\u6b63\u540e\u7528\u540c\u4e00\u4e2a \u91cd\u65b0\u8fd0\u884c\uff0c\u4e0d\u4f1a\u91cd\u590d\u8ba1\u5165\u7528\u91cf\u3002",
        "ja": "\u4fee\u6b63\u5f8c\u3001\u540c\u3058 \u3067\u518d\u5b9f\u884c\u3057\u3066\u304f\u3060\u3055\u3044\u3002\u518d\u30ab\u30a6\u30f3\u30c8\u306f\u3055\u308c\u307e\u305b\u3093\u3002",
        "ko": "\uc218\uc815\ud55c \ub4a4 \uac19\uc740\ub85c \ub2e4\uc2dc \uc2e4\ud589\ud558\uc138\uc694. \ub2e4\uc2dc \ucc28\uac10\ub418\uc9c0 \uc54a\uc2b5\ub2c8\ub2e4.",
    },
    "build": {
        "en": "The deck could not be produced, and no partial files were left: {d}",
        "zh": "\u672a\u80fd\u751f\u6210\u6f14\u793a\u6587\u7a3f\uff0c\u4e5f\u6ca1\u6709\u7559\u4e0b\u534a\u6210\u54c1\uff1a{d}",
        "ja": "\u30c7\u30c3\u30ad\u3092\u751f\u6210\u3067\u304d\u307e\u305b\u3093\u3067\u3057\u305f\u3002\u9014\u4e2d\u306e\u30d5\u30a1\u30a4\u30eb\u306f\u6b8b\u3057\u3066\u3044\u307e\u305b\u3093\uff1a{d}",
        "ko": "\ub371\uc744 \ub9cc\ub4e4\uc9c0 \ubabb\ud588\uc73c\uba70 \ubbf8\uc644\uc131 \ud30c\uc77c\uc740 \ub0a8\uae30\uc9c0 \uc54a\uc558\uc2b5\ub2c8\ub2e4: {d}",
    },
    "font": {
        "en": "Font {f} is not installed; previews for this language need it. Download: {u}. Put the files in ./fonts or pass --fonts-dir, or add --no-preview.",
        "zh": "\u672a\u5b89\u88c5\u5b57\u4f53 {f}\uff0c\u8be5\u8bed\u8a00\u7684\u9884\u89c8\u56fe\u9700\u8981\u5b83\u3002\u5b98\u65b9\u4e0b\u8f7d\uff1a{u}\u3002\u628a\u5b57\u4f53\u6587\u4ef6\u653e\u8fdb ./fonts \u6216\u7528 --fonts-dir \u6307\u5b9a\uff0c\u4e5f\u53ef\u4ee5\u52a0 --no-preview\u3002",
        "ja": "\u30d5\u30a9\u30f3\u30c8 {f} \u304c\u898b\u3064\u304b\u308a\u307e\u305b\u3093\u3002\u3053\u306e\u8a00\u8a9e\u306e\u30d7\u30ec\u30d3\u30e5\u30fc\u306b\u5fc5\u8981\u3067\u3059\u3002\u30c0\u30a6\u30f3\u30ed\u30fc\u30c9\uff1a{u}\u3002./fonts \u306b\u7f6e\u304f\u304b --fonts-dir \u3067\u6307\u5b9a\u3059\u308b\u304b\u3001--no-preview \u3092\u4ed8\u3051\u3066\u304f\u3060\u3055\u3044\u3002",
        "ko": "{f} \uae00\uaf34\uc774 \uc5c6\uc2b5\ub2c8\ub2e4. \uc774 \uc5b8\uc5b4\uc758 \ubbf8\ub9ac\ubcf4\uae30\uc5d0 \ud544\uc694\ud569\ub2c8\ub2e4. \ub2e4\uc6b4\ub85c\ub4dc: {u}. ./fonts\uc5d0 \ub123\uac70\ub098 --fonts-dir\ub85c \uc9c0\uc815\ud558\uac70\ub098 --no-preview\ub97c \ucd94\uac00\ud558\uc138\uc694.",
    },
    "done": {
        "en": "Done: {n} slides in {o}",
        "zh": "\u5b8c\u6210\uff1a{n} \u9875\uff0c\u8f93\u51fa\u5728 {o}",
        "ja": "\u5b8c\u4e86\uff1a{n} \u30b9\u30e9\u30a4\u30c9\u3092 {o} \u306b\u51fa\u529b\u3057\u307e\u3057\u305f",
        "ko": "\uc644\ub8cc: {n}\uc7a5\uc744 {o}\uc5d0 \uc800\uc7a5\ud588\uc2b5\ub2c8\ub2e4",
    },
}


def say(lang: str, key: str, **kw) -> str:
    table = MSG[key]
    return (table.get(lang) or table["en"]).format(**kw)


def font_needs(lang: str) -> list:
    needs = [sk_fonts.FontNeed("Noto Sans", "Noto Sans", (400, 700), "slide text and tabular figures",
                               FONT_PAGES["Noto Sans"])]
    if lang in CJK:
        fam = CJK[lang]
        needs.append(sk_fonts.FontNeed(fam, fam, (400, 700), "Chinese, Japanese or Korean slide text", FONT_PAGES[fam]))
    return needs


def font_dirs(extra) -> list:
    dirs = []
    for raw in extra or []:
        p = Path(raw).expanduser()
        if p.is_dir():
            dirs.append(p)
    return dirs


def check_environment(args, lang: str) -> tuple:
    """Offline check of local tools: reads no materials and sends no request."""
    gaps = []
    info = {"soffice": None, "browser": None, "plan": None}
    if not args.no_preview:
        info["soffice"] = sk_env.find_soffice(args.soffice)
        gaps += sk_env.soffice_gap(info["soffice"], "renders the saved PPTX to PDF and per-slide PNG previews")
        browser, _, detail = sk_env.find_working_browser(args.browser)
        info["browser"] = browser
        gaps += sk_env.browser_gap(browser, "captures each rendered slide as a PNG", detail=detail)
        plan = sk_fonts.resolve(font_needs(lang), font_dirs(args.fonts_dir))
        info["plan"] = plan
        gaps += plan.missing
    return framework_check((), extra_missing=gaps), info


def load_brief(path: Path) -> dict:
    if not path.is_file():
        raise ValueError("file not found: %s" % path.name)
    if path.stat().st_size > MAX_BRIEF_BYTES:
        raise ValueError("the brief is larger than %d KB" % (MAX_BRIEF_BYTES // 1024))
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("not valid UTF-8 JSON (%s)" % exc) from None
    if not isinstance(data, dict):
        raise ValueError("the top level must be a JSON object")
    return data


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="render.py", description="Clean Clinical Report Deck: editable PPTX with "
                                     "native charts, per-slide PNG previews, speaker notes and an audit report.")
    parser.add_argument("--brief", help="UTF-8 JSON brief (see references/brief-format.md)")
    parser.add_argument("--out", help="New or empty output folder")
    parser.add_argument("--mood", choices=core.VALID_MOODS, default=None, help="Colour mood")
    parser.add_argument("--lang", choices=core.VALID_LANGS, default=None, help="Deck language")
    parser.add_argument("--aspect", choices=core.VALID_ASPECTS, default=None, help="Slide size")
    parser.add_argument("--no-preview", action="store_true", help="Write the PPTX, notes and audit only")
    parser.add_argument("--fonts-dir", action="append", default=[], help="Extra folder with font files")
    parser.add_argument("--soffice", default=None, help="Path to LibreOffice soffice")
    parser.add_argument("--browser", default=None, help="Path to Chrome or Edge")
    parser.add_argument("--dump-core-io", default=None, help="Folder for the core input and output JSON")
    parser.add_argument("--check-env", action="store_true", help="Check local tools offline and exit")
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    lang = args.lang or "en"

    if args.check_env:
        code, _ = check_environment(args, lang)
        return code

    if not args.brief or not args.out:
        console(say(lang, "usage"), err=True)
        return 2

    code, tools = check_environment(args, lang)
    if code:
        return code
    out_dir = Path(args.out).expanduser().resolve()
    problem = output_problem(out_dir)
    if problem:
        console(say(lang, "out", d=problem), err=True)
        return 2

    task = "local"
    # Materials are read locally during rendering.
    try:
        brief = load_brief(Path(args.brief).expanduser().resolve())
    except ValueError as exc:
        console(say(lang, "brief", d=str(exc)) + "\n" + say(lang, "retry", t=task), err=True)
        return 2
    payload = {"brief": brief}
    for key in ("mood", "lang", "aspect"):
        if getattr(args, key):
            payload[key] = getattr(args, key)

    ir = core.assemble_clean_clinical_report(payload)
    lang = (ir.get("meta") or {}).get("lang") or lang
    if args.dump_core_io:
        dump = Path(args.dump_core_io).expanduser().resolve()
        dump.mkdir(parents=True, exist_ok=True)
        write_json(dump / "core-input.json", payload)
        write_json(dump / "core-output.json", ir)

    if not ir.get("ok"):
        lines = [say(lang, "blocked", n=len(ir["errors"]))]
        lines += ["- [%s] %s" % (e["code"], e["message"]) for e in ir["errors"]]
        lines += [ir.get("hint") or "", say(lang, "retry", t=task)]
        console("\n".join(line for line in lines if line), err=True)
        return 3

    plan = tools.get("plan")
    font_css, font_files = "", []
    if not args.no_preview:
        if lang in CJK:
            plan = sk_fonts.resolve(font_needs(lang), font_dirs(args.fonts_dir))
            if plan.missing:
                console(say(lang, "font", f=CJK[lang], u=FONT_PAGES[CJK[lang]]) + "\n" + say(lang, "retry", t=task), err=True)
                return 2
        rules = []
        for family, table in plan.faces.items():
            for weight, face in sorted(table.items()):
                rules.append(sk_fonts.face_rule(family, face, weight))
                if face.path not in font_files:
                    font_files.append(face.path)
        font_css = "\n".join(dict.fromkeys(rules))

    from _pptx_writer import DeckBuildError, build_deck  # noqa: E402
    from _preview import PreviewError, render_previews  # noqa: E402

    try:
        with Staging(out_dir) as stage:
            sdir = stage.path
            built = build_deck(ir, sdir)
            report = built.pop("_report")
            if not built["structureCheck"]["passed"] or not built["charts"]["allMatch"]:
                raise DeckBuildError("structure check: %d error(s); chart data match: %s"
                                     % (built["structureCheck"]["errors"], built["charts"]["allMatch"]))
            preview = {"rendered": False, "pdf": None, "pngs": [], "reason": "--no-preview"}
            if not args.no_preview:
                preview = render_previews(sdir / built["pptx"], sdir, soffice=tools["soffice"], browser=tools["browser"],
                                          aspect=ir["meta"]["aspect"], bg=ir["palette"]["bg"], font_css=font_css,
                                          font_files=font_files)
                if len(preview["pngs"]) != built["slideCount"] or not preview["sizesOk"]:
                    raise PreviewError("expected %d slide images at %s, got %d"
                                       % (built["slideCount"], preview["pixelSize"], len(preview["pngs"])))
            audit = dict(ir["audit"])
            audit.update({
                "skill": SKILL_NAME, "version": SKILL_VERSION, "lang": lang, "mood": ir["meta"]["mood"],
                "aspect": ir["meta"]["aspect"], "pptx": {k: built[k] for k in ("pptx", "bytes", "sha256", "slideCount")},
                "structureCheck": built["structureCheck"], "nativeCharts": built["charts"],
                "notesSynchronized": built["notesSynchronized"], "preview": preview,
            })
            write_json(sdir / "audit-report.json", audit)
            extra = [
                "## PPTX",
                "",
                "- %s: %d slides, structure check errors %d, warnings %d" % (
                    built["pptx"], built["slideCount"], built["structureCheck"]["errors"], built["structureCheck"]["warnings"]),
                "- Native charts: %d, chart values matched after reopening: %d / %d" % (
                    len(built["charts"]["charts"]), built["charts"]["valuesMatched"], built["charts"]["valuesChecked"]),
                "- Slide images: %d%s" % (len(preview["pngs"]), "" if preview["rendered"] else " (preview skipped)"),
                "- SHA-256: %s" % built["sha256"],
                "",
            ]
            (sdir / "audit-report.md").write_text(ir["auditMarkdown"] + "\n" + "\n".join(extra), encoding="utf-8", newline="\n")
            (sdir / "structure-check.md").write_text(report.to_markdown("zh" if lang == "zh" else "en"), encoding="utf-8", newline="\n")
            summary = {
                "skill": SKILL_NAME, "version": SKILL_VERSION, "step": core.STEP_NAME, "lang": lang,
                "mood": ir["meta"]["mood"], "aspect": ir["meta"]["aspect"], "slides": built["slideCount"],
                "files": {"pptx": built["pptx"], "pdf": preview["pdf"], "slideImages": preview["pngs"],
                          "speakerNotes": built["speakerNotes"], "audit": ["audit-report.json", "audit-report.md"],
                          "structureCheck": "structure-check.md"},
            }
            write_json(sdir / "run-summary.json", summary)
    except (DeckBuildError, PreviewError, OSError, ValueError) as exc:
        console(say(lang, "build", d=str(exc)) + "\n" + say(lang, "retry", t=task), err=True)
        return 1

    console(say(lang, "done", n=summary["slides"], o=str(out_dir)))
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
