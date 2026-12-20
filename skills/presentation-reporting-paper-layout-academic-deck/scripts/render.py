"""Paper Layout Academic Deck (PPT-110) formal entry (Academic & Defense line, M-tier style series).

Order enforced on every run (local offline run):
    python scripts/render.py --check-env [--language en] [--preset journal-white] [--no-preview] [--fonts-dir DIR]
    python scripts/render.py brief.json <new or empty folder>
        [--language en|zh|ja|ko] [--preset journal-white|slate-academic|humanities-ivory]
        [--size 16:9|4:3] [--citation-style apa|gbt7714] [--seed N] [--brand profile.json]
        [--fonts-dir DIR] [--no-preview]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _skill_environment import check_environment as framework_check  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402
from skilland_pptx import Deck, FitError, check, env, preview  # noqa: E402
from skilland_pptx.i18n import normalize  # noqa: E402

import paper_check  # noqa: E402
import paper_text as PT  # noqa: E402
from paper_layouts import PaperLayoutBuilder  # noqa: E402
from paper_model import BriefError, PaperModel, parse_paper_brief  # noqa: E402
from paper_style import (  # noqa: E402
    DEFAULT_PRESET,
    PRESETS,
    deck_style,
    load_tokens,
    make_look,
    parse_brand_profile,
)

SKILL_NAME = "presentation-reporting-paper-layout-academic-deck"
SKILL_VERSION = "0.9.0"
LANGUAGES = PT.LANGS
SIZES = ("16:9", "4:3")
CITATION_STYLES = PT.CITATION_STYLES
PREVIEW_JOBS = 2
REQUIREMENTS = ()


class UserError(Exception):
    """Actionable user error (brief validation, numbering gap, missing evidence, or mismatch)."""


def load_json(path: Path, what: str) -> dict:
    try:
        with Path(path).open(encoding="utf-8-sig") as handle:
            return json.load(handle)
    except json.JSONDecodeError as exc:
        raise UserError(f"The {what} is not valid JSON (line {exc.lineno}, column {exc.colno}): {exc.msg}.") from None


def pick(name: str, cli, brief: dict, profile: dict, allowed, default):
    value = cli if cli is not None else brief.get(name, profile.get(name, default))
    if value not in allowed:
        raise UserError(f"{name}: use one of {', '.join(allowed)} (got {value!r}).")
    return value


def resolve_settings(args, brief: dict, profile: dict):
    if not isinstance(brief, dict):
        raise UserError("The brief must be a JSON object describing the academic paper presentation.")
    lang = brief.get("output_language", profile.get("output_language"))
    if args.language and lang and args.language != lang:
        raise UserError(
            f"The brief asks for {lang} but --language is {args.language}. "
            "Rerun with the intended language and the same task ID."
        )
    lang = args.language or lang or "en"
    if lang not in LANGUAGES:
        raise UserError(f"output_language: use one of {', '.join(LANGUAGES)}.")
    preset = pick("preset", args.preset, brief, profile, PRESETS, DEFAULT_PRESET)
    size = pick("size", args.size, brief, profile, SIZES, "16:9")
    default_cite = "gbt7714" if lang == "zh" else "apa"
    cite_style = pick("citation_style", args.citation_style, brief, profile, CITATION_STYLES, default_cite)
    seed = args.seed if args.seed is not None else brief.get("seed", 1)
    if isinstance(seed, bool) or not isinstance(seed, int) or not 1 <= seed <= 9999:
        raise UserError("seed: use a whole number from 1 to 9999.")
    return lang, preset, size, cite_style, seed


def build_deck(brief: dict, profile: dict, lang: str, preset: str, size: str, cite_style: str,
               seed: int, *, brief_dir: Path | None = None):
    try:
        model = parse_paper_brief(brief, profile, lang, cite_style, brief_dir=brief_dir)
    except BriefError as exc:
        raise UserError(f"[{exc.code}] {exc}") from None

    look = make_look(
        preset, lang, size, seed, profile or None,
        force_formal_degree=bool(model.info.chinese_degree_cover and seed == 1),
    )
    style = deck_style(look)
    footer_custom = str(brief.get("footer") or profile.get("footer") or "").strip()
    clean_parts = lambda seq: " · ".join(x for x in seq if x and not x.startswith(("[", "【")))
    candidates = [footer_custom] if footer_custom else [
        clean_parts((model.info.venue or model.info.institution, model.info.author, model.info.date)),
        clean_parts((model.info.institution, model.info.author)),
        clean_parts((model.info.author,)),
        "",
    ]
    deck = None
    for cand in candidates:
        try:
            deck = Deck(
                size=size, style=style, lang=normalize(lang), title=model.info.title,
                author=model.info.author[:80], fonts_dir=None, footer=cand,
            )
            break
        except FitError:
            continue
    if deck is None:
        deck = Deck(
            size=size, style=style, lang=normalize(lang), title=model.info.title,
            author=model.info.author[:80], fonts_dir=None, footer="",
        )
    builder = PaperLayoutBuilder(deck, look, model)
    builder.build()
    return deck, builder, look, model


def numbers_payload(model: PaperModel) -> dict:
    metrics_out = []
    for m in model.metrics:
        metrics_out.append({
            "name": m.name,
            "evidence_ref": m.evidence_ref,
            "input": {
                "value": m.value.raw,
                "baseline": m.baseline.raw,
                "unit": m.unit,
                "higher_is_better": m.higher_is_better,
                "rate": m.rate,
                "decimals": m.decimals,
                "p_value": m.p_value,
            },
            "computed": {
                "delta": None if m.delta is None else str(m.delta),
                "relative_pct": None if m.rel_pct is None else str(m.rel_pct),
                "tone": m.tone,
            },
            "shown": {
                "value": m.value_shown,
                "baseline": m.baseline_shown,
                "delta": m.delta_shown,
                "relative": m.rel_shown,
            },
        })
    return {
        "rules": {"rounding": "half up, only when shown", "no_fabrication": True},
        "verified_statements": list(model.verified_statements),
        "metrics": metrics_out,
    }


def speaker_notes_md(deck, builder: PaperLayoutBuilder, timing: list, lang: str, title: str) -> str:
    head = PT.t("notes_heading", lang)
    main_sec = sum(t["seconds"] for t in timing if t["part"] == "main")
    backup_sec = sum(t["seconds"] for t in timing if t["part"] == "backup")
    main_min = max(1, round(main_sec / 60))
    about = {
        "en": f"Estimated presentation time: ~{main_min} min for main slides ({main_sec} s); backup Q&A notes: ~{backup_sec} s.",
        "zh": f"正片预计汇报约 {main_min} 分钟（{main_sec} 秒）；备用页问答参考约 {backup_sec} 秒。",
        "ja": f"本編の想定発表時間：約 {main_min} 分（{main_sec} 秒）、補足スライド参考約 {backup_sec} 秒。",
        "ko": f"본편 예상 발표 시간: 약 {main_min}분({main_sec}초), 보충 슬라이드 참고 약 {backup_sec}초.",
    }[lang]
    lines = [f"# {head}: {title}", "", about, ""]
    for n, (slide, meta, t_item) in enumerate(zip(deck.slides, builder.meta, timing), 1):
        part_lbl = PT.t("part_backup", lang) if meta["part"] == "backup" else PT.t("part_main", lang)
        lines.append(f"## {n}. {slide.title or '-'} ({part_lbl})")
        lines.append("")
        lines.append(" ".join(p.text for p in slide.notes).strip() or "-")
        lines.append("")
        lines.append(f"_~{t_item['seconds']} s_")
        lines.append("")
    return "\n".join(lines)


def add_product_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("brief", nargs="?", type=Path, help="UTF-8 JSON research brief (local brief JSON file)")
    parser.add_argument("out", nargs="?", type=Path, help="new or empty output folder")
    parser.add_argument("--language", choices=LANGUAGES, help="deck language (default: brief output_language, else en)")
    parser.add_argument("--preset", choices=PRESETS, help=f"Paper Layout palette (default: brief preset, else {DEFAULT_PRESET})")
    parser.add_argument("--size", choices=SIZES, help="slide aspect ratio: 16:9 or 4:3 (default: brief size, else 16:9)")
    parser.add_argument("--citation-style", choices=CITATION_STYLES, help="reference format: apa or gbt7714")
    parser.add_argument("--seed", type=int, help="cover/results layout & palette variation 1-9999 (default 1)")
    parser.add_argument("--brand", type=Path, help="optional institution/lab profile JSON (skilland.brand-profile/1 or flat)")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with SIL OFL font files for previews")
    parser.add_argument("--no-preview", action="store_true", help="deliver PPTX, notes and audit without PNG/PDF previews")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build an editable Paper Layout Academic Deck (PPTX with booktabs tables, numbered figures, references, backup slides, PDF/PNG previews, speaker notes, and evidence audit)."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check-env", action="store_true", help="check local tools only (offline local check)")
    add_product_arguments(parser)
    return parser


def check_environment(args) -> tuple:
    font_dirs = []
    for folder in args.fonts_dir or []:
        p = Path(folder)
        if not p.is_dir():
            return fail(f"--fonts-dir {folder} is not a folder."), {}
        font_dirs.append(p)
    look = make_look(args.preset or DEFAULT_PRESET, args.language or "en", "16:9", 1, None, load_tokens())
    found = env.check(
        deck_style(look), normalize(args.language or "en"),
        need_preview=not args.no_preview, font_dirs=font_dirs,
    )
    code = framework_check(REQUIREMENTS, extra_missing=found["missing"])
    found["font_dirs"] = font_dirs
    return code, found


def run_task(args, tools: dict, stage: Path, task: str) -> tuple:
    brief = load_json(args.brief, "brief")
    brief_dir = Path(args.brief).resolve().parent
    raw_lang = args.language or (brief.get("output_language") if isinstance(brief, dict) else None) or "en"
    profile = {}
    if args.brand:
        try:
            brand_path = Path(args.brand).resolve()
            profile = parse_brand_profile(
                load_json(brand_path, "institution/brand profile"),
                base_dir=brand_path.parent, lang=raw_lang,
            )
        except ValueError as exc:
            raise UserError(str(exc)) from None

    lang, preset, size, cite_style, seed = resolve_settings(args, brief, profile)
    deck, builder, look, model = build_deck(brief, profile, lang, preset, size, cite_style, seed, brief_dir=brief_dir)

    style_run = {
        "preset": preset,
        "name": look.name,
        "seed": seed,
        "cover_variant": look.cover_variant,
        "results_variant": look.results_variant,
        "rotation": look.rotation,
        "size": size,
        "language": lang,
        "citation_style": cite_style,
        "chinese_degree_cover": model.info.chinese_degree_cover,
        "brand_note": look.brand_note,
        "colors": look.c,
        "fonts": look.fonts,
        "skill": SKILL_NAME,
        "version": SKILL_VERSION,
    }
    audit = paper_check.run(deck, builder, brief, model, lang)
    saved = deck.save(stage / "deck.pptx")
    (stage / "layout.json").write_text(json.dumps(deck.layout_report(), ensure_ascii=False, indent=1), encoding="utf-8")
    framework = check.check_file(stage / "deck.pptx")
    model.ledger.write(stage / "numbers.json", extra=numbers_payload(model))
    (stage / "evidence-audit.json").write_text(
        json.dumps({
            "findings": audit["evidence_matrix"],
            "numbering": audit["numbering"],
            "citations": audit["citations"],
        }, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    (stage / "speaker-notes.md").write_text(
        speaker_notes_md(deck, builder, audit["timing"], lang, model.info.title), encoding="utf-8"
    )
    style_run["pptx_sha256"] = saved["sha256"]
    style_run["content_sha256"] = saved["content_sha256"]
    (stage / "style-run.json").write_text(json.dumps(style_run, ensure_ascii=False, indent=1), encoding="utf-8")
    (stage / "check-report.json").write_text(
        json.dumps({"paper": audit, "pptx": framework.to_dict()}, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    (stage / "check-report.md").write_text(
        paper_check.markdown(audit, framework, style_run, model.info.title), encoding="utf-8"
    )
    shown = None
    if not args.no_preview:
        shown = preview.render(deck, stage, font_dirs=tools.get("font_dirs") or [], jobs=PREVIEW_JOBS, profile_root=stage)

    main_n = audit["main_slides"]
    extra = f" + {audit['backup_slides']} backup" if audit["backup_slides"] else ""
    lines = [
        f"Exported deck.pptx ({main_n} main slides{extra}), speaker-notes.md, numbers.json, evidence-audit.json and check-report.md to {args.out}."
    ]
    if shown is not None:
        if shown.get("skipped"):
            lines.append("Preview images were not made: " + shown["skipped"] + ". preview.html is included.")
        else:
            lines.append(f"Previews: {len(shown.get('png') or [])} slide PNGs and preview.pdf.")
    if audit["to_confirm"]:
        n = len(audit["to_confirm"])
        lines.append(f"{n} item{'s' if n != 1 else ''} to confirm {'are' if n != 1 else 'is'} listed in check-report.md.")
    ok = audit["passed"] and framework.passed
    if not ok:
        lines.append("The check found problems; see check-report.md.")
    return (0 if ok else 1), lines


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.check_env:
        if args.brief is not None or args.out is not None:
            parser.error("Run --check-env without the brief or output folder.")
    if args.check_env:
        code, found = check_environment(args)
        if code == 0:
            if args.no_preview:
                console(f"Local tools ready: Python {found['python']}; previews off (PPTX, speaker notes and audit only).")
            else:
                console(
                    f"Local tools ready: Python {found['python']}; previews with {found['browser']}; "
                    f"fonts for {args.language or 'en'} found."
                )
        return code
    if not args.brief or not args.out:
        parser.error("Supply a JSON brief and an output folder.")
    code, tools = check_environment(args)
    if code:
        return code
    problem = output_problem(args.out)
    if problem:
        return fail(problem)
    task = "local"
    try:
        with Staging(args.out) as stage:
            exit_code, lines = run_task(args, tools, stage.path, task)
    except FitError as error:
        return fail(f"Text does not fit: {error}. Shorten that text.", task, code=1)
    except UserError as error:
        return fail(str(error), task, code=2)
    except OSError as error:
        return fail(
            "Could not read or write a file: %s (%s)." % (getattr(error, "filename", "") or "", error.strerror or error),
            task, code=2,
        )
    for line in lines or []:
        console(line)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
