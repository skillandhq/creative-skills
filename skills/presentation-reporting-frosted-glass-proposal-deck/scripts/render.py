"""Frosted Glass Proposal Deck (PPT-054): formal entry point.

  1. --check-env                 offline tool check; reads no brief, sends no request
  3. --brief B --out DIR 
                                 tool check -> output folder check -> licence -> read brief ->
                                 pure core -> PPTX, quote sheet, previews -> audit -> publish

Options: --lang en|zh|ja|ko, --mood dusk|aurora|ember, --no-preview, --soffice PATH,
--browser PATH, --fonts-dir DIR (repeatable), --dump-core-io DIR.
"""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from _skill_environment import check_environment as framework_check  # noqa: E402
from core import STEP_NAME, STEP_VERSION, VALID_LANGS, VALID_MOODS, assemble_frosted_proposal  # noqa: E402
import sk_assets  # noqa: E402
import sk_browser  # noqa: E402
import sk_env  # noqa: E402
import sk_fonts  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

SKILL_NAME = "presentation-reporting-frosted-glass-proposal-deck"
SKILL_VERSION = "0.9.0"
MAX_BRIEF_BYTES = 120 * 1024
MAX_LOGO_BYTES = 4 * 1024 * 1024
CJK_FAMILY = {"zh": "Noto Sans SC", "ja": "Noto Sans JP", "ko": "Noto Sans KR"}
FONT_PAGES = {"Noto Sans": "fonts.google.com/noto/specimen/Noto+Sans",
              "Noto Sans SC": "fonts.google.com/noto/specimen/Noto+Sans+SC",
              "Noto Sans JP": "fonts.google.com/noto/specimen/Noto+Sans+JP",
              "Noto Sans KR": "fonts.google.com/noto/specimen/Noto+Sans+KR"}
LANG_INDEX = {"en": 0, "zh": 1, "ja": 2, "ko": 3}
MESSAGES = {
    "brief_missing": ("Brief file not found: %s", "找不到简报文件：%s", "ブリーフが見つかりません：%s", "브리프 파일을 찾을 수 없습니다: %s"),
    "brief_bad": ("The brief is not readable JSON (UTF-8, one object, at most 120 KB): %s",
                  "简报不是可读取的 JSON（UTF-8、单个对象、不超过 120 KB）：%s",
                  "ブリーフを JSON として読めません（UTF-8、オブジェクト一つ、120 KB 以内）：%s",
                  "브리프를 JSON으로 읽을 수 없습니다(UTF-8, 객체 하나, 120 KB 이하): %s"),
    "logo_bad": ("The client logo cannot be used (%s). Give a PNG or JPEG inside the brief's folder or the workspace, "
                 "at most 4 MB.", "客户标志无法使用（%s）。请提供位于简报所在目录或工作区内、不超过 4 MB 的 PNG 或 JPEG。",
                 "クライアントのロゴを使えません（%s）。ブリーフのフォルダーか作業フォルダー内の PNG / JPEG（4 MB 以内）を指定してください。",
                 "고객 로고를 사용할 수 없습니다(%s). 브리프 폴더나 작업 폴더 안의 PNG 또는 JPEG(4 MB 이하)를 지정하세요."),
    "blocked": ("Nothing was written. Fix these %d item(s) in the brief:", "没有生成任何文件。请先修改简报里的这 %d 处：",
                "ファイルは作成していません。ブリーフの次の %d 件を直してください：", "파일을 만들지 않았습니다. 브리프의 다음 %d건을 고쳐 주세요:"),
    "no_fit": ("Text does not fit its place on slide %s (%s, brief field %s). Shorten it.",
               "第 %s 页的文字放不下（%s，简报字段 %s），请缩短。",
               "スライド %s の文字が入りきりません（%s、ブリーフの項目 %s）。短くしてください。",
               "슬라이드 %s의 글자가 들어가지 않습니다(%s, 브리프 항목 %s). 줄여 주세요."),
    "structure": ("The saved deck did not pass the structure check: %s", "生成的演示文稿没有通过结构检查：%s",
                  "保存したスライドが構造チェックを通りませんでした：%s", "저장한 슬라이드가 구조 검사를 통과하지 못했습니다: %s"),
    "retry": ("Fix this and run the same command again with.",
              "修改后重新运行同一条命令。",
              "修正後、同じコマンドをもう一度実行してください。",
              "고친 뒤 같은 명령을 다시 실행하세요."),
    "font_late": ("This proposal is in %s and needs the font %s. Install it (%s) or pass --fonts-dir.",
                  "这份提案的语言是 %s，需要字体 %s。请安装（%s）或用 --fonts-dir 指定字体目录。",
                  "この提案書は %s で、フォント %s が必要です。インストールするか（%s）、--fonts-dir を指定してください。",
                  "이 제안서는 %s 이며 글꼴 %s 이(가) 필요합니다. 설치하거나(%s) --fonts-dir 를 지정하세요."),
}


def say(key: str, lang: str, *values) -> str:
    return MESSAGES[key][LANG_INDEX.get(lang, 0)] % values


def font_needs(lang: str) -> list:
    needs = [sk_fonts.FontNeed("GlassSans", "Noto Sans", (400, 700), "slide text", FONT_PAGES["Noto Sans"])]
    family = CJK_FAMILY.get(lang)
    if family:
        needs.append(sk_fonts.FontNeed("GlassCJK", family, (400, 700), "Chinese, Japanese or Korean text",
                                       FONT_PAGES[family]))
    return needs


def font_dirs(extra) -> list:
    out = []
    local = Path.cwd() / "fonts"
    if local.is_dir():
        out.append(local)
    for raw in extra or []:
        folder = Path(raw).expanduser()
        if folder.is_dir():
            out.append(folder)
    return out


def check_environment(args, lang: str) -> tuple:
    """Offline check of the tools this run needs. Returns (exit code, found tools)."""
    gaps = list(sk_env.python_gap((3, 9)))
    found = {"soffice": None, "browser": None, "fallbacks": [], "font_dirs": font_dirs(args.fonts_dir)}
    requirements = []
    if not args.no_preview:
        requirements.append("pillow")
        found["soffice"] = sk_env.find_soffice(args.soffice)
        gaps += sk_env.soffice_gap(found["soffice"], "renders the slides to PDF and per-slide PNG")
        browser, candidates, detail = sk_env.find_working_browser(args.browser)
        found["browser"], found["fallbacks"] = browser, candidates[1:]
        gaps += sk_env.browser_gap(browser, "rasterises the slide previews", detail=detail)
    plan = sk_fonts.resolve(font_needs(lang), found["font_dirs"])
    found["font_plan"] = plan
    if not args.no_preview:
        gaps += plan.missing
    return framework_check(requirements, extra_missing=gaps), found


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="render.py", description="Frosted glass proposal deck: editable PPTX, "
                                     "per-slide PNG, quote sheet (XLSX and CSV) and audit.")
    parser.add_argument("--brief", help="UTF-8 proposal brief JSON (see references/brief-format.md)")
    parser.add_argument("--out", help="New or empty output folder")
    parser.add_argument("--lang", choices=VALID_LANGS, default=None, help="Output language; default comes from the brief")
    parser.add_argument("--mood", choices=VALID_MOODS, default=None, help="Colour mood; default comes from the brief")
    parser.add_argument("--no-preview", action="store_true", help="Write PPTX, quote sheet and audit only (no PDF or PNG)")
    parser.add_argument("--soffice", default=None, help="Path to the LibreOffice soffice program")
    parser.add_argument("--browser", default=None, help="Path to Chrome or Edge")
    parser.add_argument("--fonts-dir", action="append", default=[], help="Extra folder with OFL fonts")
    parser.add_argument("--dump-core-io", default=None, help="Folder that receives the pure-core input and output JSON")
    parser.add_argument("--check-env", action="store_true", help="Check local tools offline and exit")
    return parser


def _load_brief(path: Path, lang: str) -> dict:
    if not path.is_file():
        raise ValueError(say("brief_missing", lang, path))
    try:
        raw = path.read_bytes()
        if len(raw) > MAX_BRIEF_BYTES:
            raise ValueError("too large")
        data = json.loads(raw.decode("utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise ValueError(say("brief_bad", lang, exc)) from None
    if not isinstance(data, dict):
        raise ValueError(say("brief_bad", lang, "not an object"))
    return data


def _client_logo(brief: dict, brief_path: Path, lang: str) -> tuple:
    """Measure the client logo on this computer. The core receives only its presence and size."""
    client = brief.get("client") if isinstance(brief.get("client"), dict) else {}
    logo = client.get("logo")
    if not logo:
        return brief, {}, {}
    name = logo.get("file") if isinstance(logo, dict) else logo
    sent = copy.deepcopy(brief)
    sent["client"]["logo"] = {"requested": True}
    confirmed = isinstance(brief.get("confirmations"), dict) and brief["confirmations"].get("clientLogoAuthorized") is True
    if not confirmed or not isinstance(name, str) or not name.strip():
        return sent, {}, {}
    try:
        candidate = Path(name.strip()).expanduser()
        if not candidate.is_absolute():
            candidate = brief_path.parent / candidate
        path = sk_assets.validate_workspace_path(candidate, [brief_path.parent, Path.cwd()])
        if path.suffix.lower() not in (".png", ".jpg", ".jpeg") or path.stat().st_size > MAX_LOGO_BYTES:
            raise ValueError("type or size")
        from PIL import Image

        with Image.open(path) as im:
            width, height = im.size
    except (sk_assets.AssetBindingError, OSError, ValueError) as exc:
        raise ValueError(say("logo_bad", lang, exc)) from None
    return sent, {"clientLogo": {"present": True, "w": int(width), "h": int(height)}}, {"clientLogo": path}


def _overview(png_paths: list, target: Path, background: str) -> dict:
    """Contact sheet of the slide previews; also confirms every preview is a full, non-blank frame."""
    from PIL import Image

    cols, tw, th, gap = 4, 480, 270, 16
    rows = (len(png_paths) + cols - 1) // cols
    colour = tuple(int(background[i:i + 2], 16) for i in (0, 2, 4))
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * gap, rows * th + (rows + 1) * gap), colour)
    blank = []
    for index, path in enumerate(png_paths):
        with Image.open(path) as im:
            if im.size != (1920, 1080):
                raise ValueError("%s is %sx%s, expected 1920x1080." % (path.name, im.size[0], im.size[1]))
            small = im.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        if len(small.getcolors(maxcolors=200000) or [1] * 99) < 32:
            blank.append(path.name)
        sheet.paste(small, (gap + (index % cols) * (tw + gap), gap + (index // cols) * (th + gap)))
    sheet.save(target, optimize=True)
    return {"file": target.name, "frames": len(png_paths), "blankFrames": blank}


def _write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    ui_lang = args.lang or "en"

    if args.check_env:
        code, _ = check_environment(args, ui_lang)
        if code == 0:
            console("Environment ready. Nothing was read and no request was sent.")
        return code

    if not args.brief or not args.out:
        return fail("Usage: render.py --brief <brief.json> --out <folder>")
    code, tools = check_environment(args, ui_lang)
    if code != 0:
        return code
    problem = output_problem(args.out)
    if problem:
        return fail(problem)
    task = "local"

    # Only now are the brief and the optional logo opened.
    try:
        brief_path = Path(args.brief).expanduser().resolve()
        brief = _load_brief(brief_path, ui_lang)
        sent, slots, local_assets = _client_logo(brief, brief_path, ui_lang)
    except ValueError as exc:
        return fail(str(exc), task)
    payload = {"brief": sent}
    if slots:
        payload["assets"] = slots
    if args.lang:
        payload["lang"] = args.lang
    if args.mood:
        payload["mood"] = args.mood
    ir = assemble_frosted_proposal(payload)
    lang = ir.get("lang") or ui_lang
    if args.dump_core_io:
        dump = Path(args.dump_core_io).expanduser().resolve()
        dump.mkdir(parents=True, exist_ok=True)
        for name, value in (("core-input.json", payload), ("core-output.json", ir)):
            _write(dump / name, json.dumps(value, ensure_ascii=False, indent=1) + "\n")
    if not ir.get("ok"):
        lines = [say("blocked", lang, len(ir["errors"]))]
        lines += ["- [%s] %s: %s" % (e["code"], e["field"], e["message"]) for e in ir["errors"]]
        lines.append(say("retry", lang, task))
        console("\n".join(lines), err=True)
        return 3

    plan = tools["font_plan"]
    if lang != ui_lang:
        plan = sk_fonts.resolve(font_needs(lang), tools["font_dirs"])
        if plan.missing and not args.no_preview:
            family = CJK_FAMILY.get(lang, "Noto Sans")
            return fail(say("font_late", lang, lang, family, FONT_PAGES[family]), task)

    from _deck_writer import DeckWriteError, build_deck
    from _lo_preview import PreviewError, render_previews
    from _quote_writer import QuoteWriteError, verify_xlsx, write_csv, write_xlsx

    browser_dir = None
    summary = {}
    try:
        with Staging(args.out) as stage:
            out = stage.path
            deck_info = build_deck(ir, out / "proposal-deck.pptx", assets=local_assets)
            check = deck_info["structureCheck"]
            if check["errors"]:
                raise DeckWriteError(say("structure", lang, "; ".join(i["message"] for i in check["items"][:3])))
            xlsx = write_xlsx(ir["sheet"], out / "quote.xlsx", ir["meta"]["fonts"]["latin"])
            xlsx["readBack"] = verify_xlsx(out / "quote.xlsx", ir["sheet"], ir["quote"])
            csv_info = write_csv(ir["csv"], out / "quote.csv")
            notes = ["# Speaker notes — %s" % ir["meta"]["title"], ""]
            for number, slide in enumerate(ir["slides"], start=1):
                notes += ["## %d. %s" % (number, slide["title"]), "", slide["notes"], ""]
            _write(out / "speaker-notes.md", "\n".join(notes))

            previews = {"pdf": None, "pngs": [], "skipped": "--no-preview"}
            overview = None
            if not args.no_preview:
                browser_dir = Path(tempfile.mkdtemp(prefix="sk-glass-br-"))
                browser = sk_browser.Browser(tools["browser"], work_dir=str(browser_dir), parallel=4,
                                             fallbacks=tuple(tools["fallbacks"]), timeout=150.0)
                named = "".join(sk_fonts.face_rule(plan.families[key], face, weight)
                                for key, table in plan.faces.items() for weight, face in sorted(table.items()))
                previews = render_previews(out / "proposal-deck.pptx", out, tools["soffice"], browser,
                                           ir["palette"]["bg"][0], font_css=named)
                if len(previews["pngs"]) != len(ir["slides"]):
                    raise PreviewError("LibreOffice rendered %d of %d slides." % (len(previews["pngs"]), len(ir["slides"])))
                overview = _overview([out / name for name in previews["pngs"]], out / "slides-overview.png",
                                     ir["palette"]["bg"][0])
                if overview["blankFrames"]:
                    raise PreviewError("Blank slide previews: %s" % ", ".join(overview["blankFrames"]))

            audit = dict(ir["audit"])
            audit.update({"skill": SKILL_NAME, "version": SKILL_VERSION, "step": STEP_NAME,
                          "stepVersion": STEP_VERSION, "lang": lang, "mood": ir["mood"], "deckFile": deck_info,
                          "quoteSheet": xlsx, "quoteCsv": csv_info, "slidePreviews": previews,
                          "slidesOverview": overview,
                          "renderNote": "Previews are drawn by LibreOffice Impress. Translucent fills, soft edges and "
                                        "shadows may look slightly different in other presentation editors."})
            _write(out / "audit-report.json", json.dumps(audit, ensure_ascii=False, indent=2) + "\n")
            added = deck_info["ooxmlAdditions"]
            back = xlsx["readBack"]
            extra = [
                "## Files checked after writing", "",
                "- `proposal-deck.pptx`: %d slides · structure check: %d error(s), %d warning(s) · smallest text %s pt · "
                "text boxes shrunk to fit: %d" % (deck_info["slides"], check["errors"], check["warnings"],
                                                  deck_info["smallestTextPt"], deck_info["textBoxesShrunk"]),
                "- Glass effects written as native shape properties: %d soft-edged orbs, %d panes with a translucent rim, "
                "%d soft shadows" % (added["softEdge"], added["rimAlpha"], added["outerShadow"]),
                "- `quote.xlsx` read back: %d rows · %d formula cells · line amounts match: %s · subtotal matches: %s · "
                "total matches: %s" % (back["rows"], back["formulaCells"], back["lineAmountsMatch"],
                                       back["subtotalMatches"], back["totalMatches"]),
                "- Slide previews: %d PNG at 1920 x 1080, drawn by LibreOffice Impress" % len(previews["pngs"]), "",
            ]
            _write(out / "audit-report.md", ir["auditMarkdown"] + "\n" + "\n".join(extra))
            summary = {
                "skill": SKILL_NAME, "version": SKILL_VERSION, "lang": lang, "mood": ir["mood"],
                "deck": "proposal-deck.pptx", "slides": deck_info["slides"], "deckPdf": previews["pdf"],
                "slidePngs": len(previews["pngs"]), "slidesOverview": overview["file"] if overview else None,
                "quoteXlsx": "quote.xlsx", "quoteCsv": "quote.csv", "total": ir["quote"]["totalShown"],
                "speakerNotes": "speaker-notes.md", "audit": ["audit-report.json", "audit-report.md"],
                "warnings": [w["code"] for w in ir["warnings"]], "structureWarnings": check["warnings"],
            }
            _write(out / "run-summary.json", json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    except DeckWriteError as exc:
        if exc.problems:
            lines = [say("no_fit", lang, p["slide"], p["name"], p["field"] or "-") for p in exc.problems[:8]]
            lines.append(say("retry", lang, task))
            return fail("\n".join(lines), task)
        return fail(str(exc), task)
    except (QuoteWriteError, PreviewError, sk_browser.BrowserError, ValueError, OSError) as exc:
        return fail(str(exc), task)
    finally:
        if browser_dir is not None:
            shutil.rmtree(browser_dir, ignore_errors=True)
    console(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
