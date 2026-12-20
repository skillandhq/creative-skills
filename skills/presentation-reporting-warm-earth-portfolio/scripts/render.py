"""Warm Earth Neutral Portfolio: formal entry point.

    python -B scripts/render.py --check-env [--lang en|zh|ja|ko] [--no-preview]
    python -B scripts/render.py --brief brief.json --out out-dir
        [--mood terracotta|olive-grove|kiln-charcoal] [--lang en|zh|ja|ko] [--paper grain|plain]
        [--no-preview] [--fonts-dir DIR] [--register-fonts] [--soffice PATH] [--browser PATH] [--dump-core-io DIR]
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

SKILL_NAME = "presentation-reporting-warm-earth-portfolio"
SKILL_VERSION = "0.9.0"

CJK = {"zh": ("Noto Sans SC", "Noto Serif SC"), "ja": ("Noto Sans JP", "Noto Serif JP"),
       "ko": ("Noto Sans KR", "Noto Serif KR")}

MSG = {
    "usage": {
        "en": "Give --brief <brief.json> and --out <new or empty folder>.",
        "zh": "请提供 --brief <brief.json> 和 --out <新建或空文件夹>。",
        "ja": "--brief <brief.json> と --out <新規または空のフォルダ> を指定してください。",
        "ko": "--brief <brief.json>과 --out <새 폴더 또는 빈 폴더>를 지정해 주세요.",
    },
    "out": {
        "en": "The output folder cannot be used (it must be new or empty): {d}",
        "zh": "输出文件夹不可用（需要新建或空文件夹）：{d}",
        "ja": "出力フォルダを使用できません（新規または空のフォルダが必要です）：{d}",
        "ko": "출력 폴더를 사용할 수 없습니다(새 폴더 또는 빈 폴더 필요): {d}",
    },
    "licence": {
        "en": "Stopped before reading or writing: {d}",
        "zh": "许可核验未通过，没有读取素材，也没有写出文件：{d}",
        "ja": "ライセンス確認が通りませんでした。素材の読み取りもファイル出力も行っていません：{d}",
        "ko": "라이선스 확인을 통과하지 못했습니다. 자료를 읽지 않았고 파일도 쓰지 않았습니다: {d}",
    },
    "brief": {
        "en": "The brief or one of its pictures cannot be used: {d}",
        "zh": "简报或其中的图片无法使用：{d}",
        "ja": "ブリーフまたは画像を使用できません：{d}",
        "ko": "브리프 또는 이미지를 사용할 수 없습니다: {d}",
    },
    "blocked": {
        "en": "The portfolio was stopped by {n} check(s):",
        "zh": "作品集被 {n} 项检查拦下：",
        "ja": "ポートフォリオは {n} 件のチェックで停止しました：",
        "ko": "포트폴리오가 {n}건의 점검에서 중단되었습니다:",
    },
    "retry": {
        "en": "Correct this and run again.",
        "zh": "修正后重新运行。",
        "ja": "修正後、再実行してください。",
        "ko": "수정한 뒤 다시 실행해 주세요.",
    },
    "build": {
        "en": "The portfolio could not be produced and no partial files were left: {d}",
        "zh": "未能生成作品集，也没有留下半成品：{d}",
        "ja": "ポートフォリオを生成できませんでした。途中のファイルは残していません：{d}",
        "ko": "포트폴리오를 만들지 못했으며 미완성 파일은 남기지 않았습니다: {d}",
    },
    "done": {
        "en": "Done: {n} slides in {o}",
        "zh": "完成：{n} 页，输出在 {o}",
        "ja": "完了：{n} スライドを {o} に出力しました",
        "ko": "완료: {n}장을 {o}에 저장했습니다",
    },
}


def say(lang: str, key: str, **kw) -> str:
    table = MSG[key]
    return (table.get(lang) or table["en"]).format(**kw)


def font_needs(lang: str) -> list:
    page = "fonts.google.com/noto/specimen/"
    needs = [
        sk_fonts.FontNeed("Noto Serif", "Noto Serif", (400,), "serif headings and statements", page + "Noto+Serif"),
        sk_fonts.FontNeed("Noto Sans", "Noto Sans", (400, 700), "captions, labels and body text", page + "Noto+Sans"),
    ]
    for family in CJK.get(lang, ()):
        needs.append(sk_fonts.FontNeed(family, family, (400,), "Chinese, Japanese or Korean text",
                                       page + family.replace(" ", "+")))
    return needs


def font_dirs(extra) -> list:
    dirs = [Path.cwd() / "fonts"] + [Path(raw).expanduser() for raw in extra or []]
    return [p for p in dirs if p.is_dir()]


def check_environment(args, lang: str) -> tuple:
    """Offline check of local tools: reads no material and sends no request."""
    gaps = list(sk_env.pillow_gap("measures and prepares your pictures for the slides", jpeg=True))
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


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="render.py", description="Warm Earth Neutral Portfolio: an editable 16:9 "
                                     "portfolio PPTX, the same deck as PDF, slide images and a rights audit.")
    parser.add_argument("--brief", help="UTF-8 JSON brief (see references/brief-format.md)")
    parser.add_argument("--out", help="New or empty output folder")
    parser.add_argument("--mood", choices=core.VALID_MOODS, default=None, help="Colour mood")
    parser.add_argument("--lang", choices=core.VALID_LANGS, default=None, help="Portfolio language")
    parser.add_argument("--paper", choices=core.VALID_PAPERS, default=None, help="Paper ground: grain or plain")
    parser.add_argument("--no-preview", action="store_true", help="Write the PPTX, notes and audit only (no PDF)")
    parser.add_argument("--fonts-dir", action="append", default=[], help="Extra folder with font files")
    parser.add_argument("--register-fonts", action="store_true",
                        help="Windows: register font files that are not installed for this session while the PDF renders")
    parser.add_argument("--soffice", default=None, help="Path to LibreOffice soffice")
    parser.add_argument("--browser", default=None, help="Path to Chrome or Edge")
    parser.add_argument("--dump-core-io", default=None, help="Folder for the layout step input and output JSON")
    parser.add_argument("--check-env", action="store_true", help="Check local tools offline and exit")
    return parser


def font_css_for(lang: str, extra) -> tuple:
    plan = sk_fonts.resolve(font_needs(lang), font_dirs(extra))
    rules, files = [], []
    for family, table in plan.faces.items():
        for weight, face in sorted(table.items()):
            rules.append(sk_fonts.face_rule(family, face, weight))
            if face.path not in files:
                files.append(face.path)
    return plan, "\n".join(dict.fromkeys(rules)), files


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
    # The brief and the pictures are read locally during rendering.
    import _materials  # noqa: E402

    brief_path = Path(args.brief).expanduser().resolve()
    try:
        brief = _materials.load_brief(brief_path)
        clean, picture_files = _materials.bind_slots(brief, brief_path.parent, Path.cwd())
    except _materials.MaterialError as exc:
        console(say(lang, "brief", d=str(exc)) + "\n" + say(lang, "retry", t=task), err=True)
        return 2
    payload = {"brief": clean}
    for key in ("mood", "lang", "paper"):
        if getattr(args, key):
            payload[key] = getattr(args, key)

    ir = core.assemble_warm_earth_portfolio(payload)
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

    font_css, font_files = "", []
    if not args.no_preview:
        plan, font_css, font_files = font_css_for(lang, args.fonts_dir)
        if plan.missing:
            framework_check((), extra_missing=plan.missing)
            console(say(lang, "retry", t=task), err=True)
            return 2

    from _pptx_writer import DeckBuildError, build_deck  # noqa: E402
    from _preview import PreviewError, render_previews  # noqa: E402

    try:
        with Staging(out_dir) as stage:
            sdir = stage.path
            used = {el["asset"] for s in ir["slides"] for el in s["elements"] if el["t"] == "pic"}
            pictures = {slot: _materials.prepare_picture(path, ir["palette"]["paper"])
                        for slot, path in picture_files.items() if slot in used}
            built = build_deck(ir, sdir, pictures)
            report = built.pop("_report")
            if not built["structureCheck"]["passed"]:
                raise DeckBuildError("structure check found %d error(s)" % built["structureCheck"]["errors"])
            preview = {"rendered": False, "pdf": None, "pngs": [], "reason": "--no-preview"}
            if not args.no_preview:
                preview = render_previews(sdir / built["pptx"], sdir, soffice=tools["soffice"], browser=tools["browser"],
                                          bg=ir["palette"]["paper"], font_css=font_css, font_files=font_files,
                                          register_fonts=args.register_fonts)
                if len(preview["pngs"]) != built["slideCount"] or not preview["sizesOk"]:
                    raise PreviewError("expected %d slide images, got %d" % (built["slideCount"], len(preview["pngs"])))
            audit = dict(ir["audit"])
            audit.update({
                "skill": SKILL_NAME, "version": SKILL_VERSION, "lang": lang, "mood": ir["meta"]["mood"],
                "pptx": {k: built[k] for k in ("pptx", "bytes", "sha256", "slideCount", "picturesPlaced")},
                "structureCheck": built["structureCheck"], "ooxmlAdditions": built["ooxmlAdditions"],
                "notesSynchronized": built["notesSynchronized"], "preview": preview,
                "picturesStayedLocal": True,
            })
            write_json(sdir / "audit-report.json", audit)
            extra = [
                "## PPTX",
                "",
                "- %s: %d slides, %d pictures, structure check errors %d, warnings %d" % (
                    built["pptx"], built["slideCount"], built["picturesPlaced"], built["structureCheck"]["errors"],
                    built["structureCheck"]["warnings"]),
                "- PDF: %s" % (preview["pdf"] or "not rendered (--no-preview)"),
                "- Slide images: %d" % len(preview["pngs"]),
                "- SHA-256: %s" % built["sha256"],
                "",
            ]
            (sdir / "audit-report.md").write_text(ir["auditMarkdown"] + "\n" + "\n".join(extra), encoding="utf-8",
                                                  newline="\n")
            (sdir / "structure-check.md").write_text(report.to_markdown("zh" if lang == "zh" else "en"),
                                                     encoding="utf-8", newline="\n")
            summary = {
                "skill": SKILL_NAME, "version": SKILL_VERSION, "step": core.STEP_NAME, "lang": lang,
                "mood": ir["meta"]["mood"], "slides": built["slideCount"],
                "files": {"pptx": built["pptx"], "pdf": preview["pdf"], "slideImages": preview["pngs"],
                          "speakerNotes": built["speakerNotes"], "audit": ["audit-report.json", "audit-report.md"],
                          "structureCheck": "structure-check.md"},
            }
            write_json(sdir / "run-summary.json", summary)
    except (DeckBuildError, PreviewError, _materials.MaterialError, OSError, ValueError) as exc:
        console(say(lang, "build", d=str(exc)) + "\n" + say(lang, "retry", t=task), err=True)
        return 1

    console(say(lang, "done", n=summary["slides"], o=str(out_dir)))
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
