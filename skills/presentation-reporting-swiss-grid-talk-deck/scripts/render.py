"""Build a Swiss Grid keynote / launch talk deck (12-column asymmetric grid, oversized bold
sans-serif titles, prominent section numerals 01/02/03, hairline dividers, strictly one
high-saturation accent color, stage safe zones and portrait rights guard) as an editable
PPTX with per-slide PNGs, PDF preview, speaker notes and layout audit report.

    python scripts/render.py --check-env [--language en] [--no-preview] [--fonts-dir DIR]
    python scripts/render.py brief.json <new or empty folder>
        [--palette signal-red|cobalt-dark|warm-orange] [--variant A|B|C] [--seed N]
        [--size 16:9|4:3|both] [--stage-safe none|subtitles|ultrawide-21x9|ultrawide-32x9]
        [--profile deck-profile.json] [--language en|zh|ja|ko] [--draft]
        [--no-preview] [--fonts-dir DIR] [--browser PATH]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True

from _skill_environment import check_environment  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402
from skilland_pptx import Deck, FitError, check, env, preview  # noqa: E402
from skilland_pptx.i18n import normalize  # noqa: E402
from skilland_pptx.images import ImageError, load_image  # noqa: E402

import sg_layouts as L  # noqa: E402
import sg_style as S  # noqa: E402

SKILL_NAME = "presentation-reporting-swiss-grid-talk-deck"
SKILL_VERSION = "0.9.0"
LANGUAGES = ("en", "zh", "ja", "ko")
SIZES = ("16:9", "4:3", "both")
SLIDE_TYPES = ("thesis", "speaker", "quote", "compare", "timeline", "architecture", "metrics")
TBC = "[TBC]"
MIN_CHAPTERS, MAX_CHAPTERS = 2, 8
MAX_SLIDES_PER_CHAPTER = 6
HEX = re.compile(r"^#?[0-9A-Fa-f]{6}$")


# --------------------------------------------------------------------------- parsing


def _text(value, field: str, *, multiline: bool = False) -> str:
    if value is None:
        return ""
    if not isinstance(value, (str, int, float)):
        raise ValueError(f"{field} must be text.")
    raw = str(value).strip()
    return raw if multiline else " ".join(raw.split())


def _str_list(value, field: str) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        text = _text(value, field)
        return [text] if text else []
    if not isinstance(value, list):
        raise ValueError(f"{field} must be a list of strings.")
    out = []
    for i, item in enumerate(value):
        t = _text(item, f"{field}[{i}]")
        if t:
            out.append(t)
    return out


def _color(value, field: str) -> str:
    if not isinstance(value, str) or not HEX.match(value.strip()):
        raise ValueError(f"{field} must be a 6-digit hex color like #E11D48.")
    return value.strip().lstrip("#").upper()


def _image(base: Path, value, field: str):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be the path to a PNG or JPEG file.")
    path = (base / value).resolve() if not Path(value).is_absolute() else Path(value)
    if not path.is_file():
        raise ValueError(f"{field}: file not found: {value}")
    try:
        return load_image(path)
    except ImageError as exc:
        raise ValueError(f"{field}: {exc}") from None


def read_json(path: Path, what: str) -> dict:
    try:
        with path.open(encoding="utf-8-sig") as handle:
            data = json.load(handle)
    except FileNotFoundError:
        raise ValueError(f"The {what} file was not found: {path}") from None
    except json.JSONDecodeError as exc:
        raise ValueError(f"The {what} is not valid JSON (line {exc.lineno}): {exc.msg}.") from None
    if not isinstance(data, dict):
        raise ValueError(f"The {what} must be a JSON object.")
    return data


def _parse_slide(raw, ch_idx: int, s_idx: int, base: Path, person_images: list[str]) -> dict:
    prefix = f"chapters[{ch_idx}].slides[{s_idx}]"
    if not isinstance(raw, dict):
        raise ValueError(f"{prefix} must be a JSON object.")
    stype = _text(raw.get("type"), f"{prefix}.type").lower()
    if stype not in SLIDE_TYPES:
        raise ValueError(f"{prefix}.type must be one of {', '.join(SLIDE_TYPES)}.")

    img = None
    img_alt = _text(raw.get("image_alt"), f"{prefix}.image_alt")
    if raw.get("image"):
        depicts_person = (stype == "speaker") or (raw.get("image_contains_person") is True)
        if depicts_person and raw.get("image_permission") is not True:
            raise ValueError(
                f"{prefix}.image: set image_permission to true only after the speaker or person depicted "
                "confirmed written consent; otherwise omit image to use the geometric monogram placeholder."
            )
        if not img_alt:
            raise ValueError(f"{prefix}.image_alt is required whenever image is supplied.")
        img = _image(base, raw["image"], f"{prefix}.image")
        if depicts_person:
            person_images.append(f"{prefix}.image")

    slide = {
        "type": stype,
        "kicker": _text(raw.get("kicker"), f"{prefix}.kicker"),
        "title": _text(raw.get("title"), f"{prefix}.title"),
        "support": _text(raw.get("support") or raw.get("lead"), f"{prefix}.support"),
        "footnote": _text(raw.get("footnote") or raw.get("foundation"), f"{prefix}.footnote"),
        "body": _str_list(raw.get("body"), f"{prefix}.body"),
        "points": _str_list(raw.get("points"), f"{prefix}.points"),
        "speaker_name": _text(raw.get("speaker_name"), f"{prefix}.speaker_name"),
        "speaker_role": _text(raw.get("speaker_role"), f"{prefix}.speaker_role"),
        "organization": _text(raw.get("organization"), f"{prefix}.organization"),
        "quote": _text(raw.get("quote"), f"{prefix}.quote"),
        "attribution": _text(raw.get("attribution"), f"{prefix}.attribution"),
        "context": _text(raw.get("context"), f"{prefix}.context"),
        "image": img,
        "image_alt": img_alt,
        "notes": _text(raw.get("notes"), f"{prefix}.notes", multiline=True),
        "columns": [],
        "highlight_index": 1,
        "steps": [],
        "blocks": [],
        "metrics": [],
    }

    if stype == "thesis":
        if not slide["title"]:
            raise ValueError(f"{prefix}.title is required for a thesis slide.")
    elif stype == "speaker":
        if not (slide["speaker_name"] or slide["title"]):
            raise ValueError(f"{prefix}: provide speaker_name or title for a speaker slide.")
        if not slide["points"] and not slide["body"]:
            raise ValueError(f"{prefix}: provide 2-4 bio points or body lines for a speaker slide.")
        if len(slide["points"] or slide["body"]) > 4:
            raise ValueError(f"{prefix}: keep speaker bio points to at most 4 concise items for stage legibility.")
    elif stype == "quote":
        if not slide["quote"]:
            raise ValueError(f"{prefix}.quote is required for a quote slide.")
    elif stype == "compare":
        if not slide["title"]:
            raise ValueError(f"{prefix}.title is required for a compare slide.")
        cols_raw = raw.get("columns")
        if not isinstance(cols_raw, list) or len(cols_raw) != 2:
            raise ValueError(f"{prefix}.columns must contain exactly 2 column objects for asymmetric comparison.")
        cols = []
        hi_idx = raw.get("highlight_index", 1)
        if not isinstance(hi_idx, int) or isinstance(hi_idx, bool) or hi_idx not in (0, 1):
            raise ValueError(f"{prefix}.highlight_index must be 0 or 1.")
        for ci, col in enumerate(cols_raw):
            if not isinstance(col, dict):
                raise ValueError(f"{prefix}.columns[{ci}] must be an object with heading and body.")
            heading = _text(col.get("heading"), f"{prefix}.columns[{ci}].heading")
            body = _str_list(col.get("body"), f"{prefix}.columns[{ci}].body")
            if not heading or not body:
                raise ValueError(f"{prefix}.columns[{ci}] requires both heading and body.")
            if len(body) > 5:
                raise ValueError(f"{prefix}.columns[{ci}].body has {len(body)} items; keep at most 5 per column.")
            cols.append({"number": _text(col.get("number"), f"{prefix}.columns[{ci}].number"), "heading": heading, "body": body})
        slide["columns"] = cols
        slide["highlight_index"] = hi_idx
    elif stype == "timeline":
        if not slide["title"]:
            raise ValueError(f"{prefix}.title is required for a timeline slide.")
        steps_raw = raw.get("steps")
        if not isinstance(steps_raw, list) or not (3 <= len(steps_raw) <= 5):
            raise ValueError(f"{prefix}.steps must be a list of 3 to 5 timeline milestones.")
        steps = []
        for si, st in enumerate(steps_raw):
            if not isinstance(st, dict):
                raise ValueError(f"{prefix}.steps[{si}] must be an object with heading.")
            heading = _text(st.get("heading"), f"{prefix}.steps[{si}].heading")
            if not heading:
                raise ValueError(f"{prefix}.steps[{si}].heading is required.")
            steps.append(
                {
                    "date": _text(st.get("date") or st.get("phase"), f"{prefix}.steps[{si}].date"),
                    "heading": heading,
                    "detail": _text(st.get("detail"), f"{prefix}.steps[{si}].detail"),
                }
            )
        slide["steps"] = steps
    elif stype == "architecture":
        if not slide["title"]:
            raise ValueError(f"{prefix}.title is required for an architecture slide.")
        blks_raw = raw.get("blocks")
        if not isinstance(blks_raw, list) or not (2 <= len(blks_raw) <= 4):
            raise ValueError(f"{prefix}.blocks must be a list of 2 to 4 architecture modules.")
        blocks = []
        for bi, blk in enumerate(blks_raw):
            if not isinstance(blk, dict):
                raise ValueError(f"{prefix}.blocks[{bi}] must be an object with heading and body.")
            heading = _text(blk.get("heading"), f"{prefix}.blocks[{bi}].heading")
            body = _str_list(blk.get("body"), f"{prefix}.blocks[{bi}].body")
            if not heading or not body:
                raise ValueError(f"{prefix}.blocks[{bi}] requires heading and body.")
            blocks.append(
                {
                    "number": _text(blk.get("number"), f"{prefix}.blocks[{bi}].number"),
                    "heading": heading,
                    "body": body,
                    "highlight": bool(blk.get("highlight")),
                }
            )
        slide["blocks"] = blocks
    elif stype == "metrics":
        if not slide["title"]:
            raise ValueError(f"{prefix}.title is required for a metrics slide.")
        m_raw = raw.get("metrics")
        if not isinstance(m_raw, list) or not (1 <= len(m_raw) <= 4):
            raise ValueError(f"{prefix}.metrics must be a list of 1 to 4 milestone numbers.")
        metrics = []
        for mi, m in enumerate(m_raw):
            if not isinstance(m, dict):
                raise ValueError(f"{prefix}.metrics[{mi}] must be an object with value and label.")
            val = _text(m.get("value"), f"{prefix}.metrics[{mi}].value")
            lbl = _text(m.get("label"), f"{prefix}.metrics[{mi}].label")
            if not val or not lbl:
                raise ValueError(f"{prefix}.metrics[{mi}] requires both value and label.")
            metrics.append(
                {
                    "value": val,
                    "label": lbl,
                    "detail": _text(m.get("detail"), f"{prefix}.metrics[{mi}].detail"),
                    "highlight": bool(m.get("highlight")),
                }
            )
        slide["metrics"] = metrics
    return slide


def read_brief(path: Path, profile: dict, draft: bool) -> tuple[dict, list[str]]:
    brief = read_json(path, "brief")
    base = path.parent
    speaker_p = profile.get("speaker") if isinstance(profile.get("speaker"), dict) else {}
    brand_p = profile.get("brand") if isinstance(profile.get("brand"), dict) else {}
    brand_b = brief.get("brand") if isinstance(brief.get("brand"), dict) else {}

    S.validate_single_accent(brand_p)
    S.validate_single_accent(brand_b)

    info = {
        "title": _text(brief.get("talk_title"), "talk_title"),
        "subtitle": _text(brief.get("subtitle"), "subtitle"),
        "kicker": _text(brief.get("kicker"), "kicker"),
        "speaker_name": _text(brief.get("speaker_name") or speaker_p.get("name"), "speaker_name"),
        "speaker_role": _text(brief.get("speaker_role") or speaker_p.get("role"), "speaker_role"),
        "organization": _text(brief.get("organization") or speaker_p.get("organization") or brand_p.get("name"), "organization"),
        "event": _text(brief.get("event_name") or profile.get("event_name"), "event_name"),
        "date": _text(brief.get("date_venue"), "date_venue"),
        "agenda_title": _text(brief.get("agenda_title"), "agenda_title"),
        "cover_notes": _text(brief.get("cover_notes"), "cover_notes", multiline=True),
        "transitions": brief.get("transitions", False),
    }
    if not isinstance(info["transitions"], bool):
        raise ValueError("transitions must be true or false.")

    missing: list[str] = []
    for key, field in (("title", "talk_title"), ("speaker_name", "speaker_name")):
        if not info[key]:
            missing.append(field)
            info[key] = TBC

    chapters_raw = brief.get("chapters")
    if chapters_raw is None or chapters_raw == []:
        missing.append("chapters")
        chapters_raw = [TBC] * MIN_CHAPTERS
    if not isinstance(chapters_raw, list):
        raise ValueError("chapters must be a list of chapter titles or chapter objects.")

    person_images: list[str] = []
    chapters = []
    for i, ch in enumerate(chapters_raw):
        if isinstance(ch, str):
            ch = {"title": ch}
        if not isinstance(ch, dict):
            raise ValueError(f"chapters[{i}] must be a string title or an object.")
        title = _text(ch.get("title"), f"chapters[{i}].title")
        if not title:
            missing.append(f"chapters[{i}].title")
            title = TBC
        slides_raw = ch.get("slides") or []
        if not isinstance(slides_raw, list):
            raise ValueError(f"chapters[{i}].slides must be a list.")
        if len(slides_raw) > MAX_SLIDES_PER_CHAPTER:
            raise ValueError(
                f"chapters[{i}].slides has {len(slides_raw)} slides; keep at most {MAX_SLIDES_PER_CHAPTER} per chapter "
                "or split into another section for stage pacing."
            )
        slides = [_parse_slide(sp, i, si, base, person_images) for si, sp in enumerate(slides_raw)]
        chapters.append(
            {
                "title": title,
                "prompt": _text(ch.get("prompt") or ch.get("deck"), f"chapters[{i}].prompt"),
                "notes": _text(ch.get("notes"), f"chapters[{i}].notes", multiline=True),
                "slides": slides,
            }
        )

    if len(chapters) < MIN_CHAPTERS or len(chapters) > MAX_CHAPTERS:
        raise ValueError(
            f"chapters: {len(chapters)} given; Swiss Grid Talk Deck supports {MIN_CHAPTERS} to {MAX_CHAPTERS} chapters. "
            + ("Merge related chapters or split into two talks." if len(chapters) > MAX_CHAPTERS else "Add at least one more chapter.")
        )
    info["chapters"] = chapters

    if missing and not draft:
        raise ValueError(
            "The brief is missing required fields: "
            + ", ".join(missing)
            + ". Ask the user for them, or rerun with --draft to mark missing fields [TBC]."
        )

    closing = brief.get("closing", True)
    if closing is False or closing is None:
        info["closing"] = None
    elif closing is True:
        info["closing"] = {}
    elif isinstance(closing, dict):
        qr_img = None
        if closing.get("qr_image"):
            qr_img = _image(base, closing["qr_image"], "closing.qr_image")
        info["closing"] = {
            "title": _text(closing.get("title"), "closing.title"),
            "subtitle": _text(closing.get("subtitle"), "closing.subtitle"),
            "cta": _text(closing.get("cta"), "closing.cta"),
            "contact": _text(closing.get("contact"), "closing.contact"),
            "qr_label": _text(closing.get("qr_label"), "closing.qr_label"),
            "qr_url": _text(closing.get("qr_url"), "closing.qr_url"),
            "qr_image": qr_img,
            "qr_alt": _text(closing.get("qr_alt"), "closing.qr_alt"),
            "notes": _text(closing.get("notes"), "closing.notes", multiline=True),
        }
    else:
        raise ValueError("closing must be true, false, or an object.")

    info["portrait"] = None
    info["portrait_focus"] = (0.5, 0.35)
    if brief.get("portrait"):
        if brief.get("portrait_permission") is not True:
            raise ValueError(
                "portrait: set portrait_permission to true only after the speaker confirmed written consent "
                "to appear on these slides; otherwise omit portrait to use the geometric monogram placeholder."
            )
        info["portrait"] = _image(base, brief["portrait"], "portrait")
        person_images.append("portrait")
        focus = brief.get("portrait_focus")
        if isinstance(focus, list) and len(focus) == 2 and all(isinstance(v, (int, float)) and 0 <= v <= 1 for v in focus):
            info["portrait_focus"] = (float(focus[0]), float(focus[1]))

    info["person_images"] = person_images

    logo = brief.get("logo") or brand_b.get("logo") or brand_p.get("logo")
    info["logo"] = None
    info["logo_alt"] = ""
    if logo:
        logo_base = base if (brief.get("logo") or brand_b.get("logo")) else Path(profile.get("_dir", base))
        info["logo"] = _image(logo_base, logo, "logo")
        info["logo_alt"] = _text(
            brief.get("logo_alt") or brand_b.get("logo_alt") or brand_p.get("logo_alt") or f"{info['organization'] or 'Event'} logo",
            "logo_alt",
        )

    accent = brand_b.get("accent") or brand_p.get("accent")
    if not accent and isinstance(brand_b.get("accents"), list) and brand_b["accents"]:
        accent = brand_b["accents"][0]
    info["accent"] = _color(accent, "brand.accent") if accent else None

    for key in ("palette", "variant", "size", "stage_safe", "output_language"):
        info["want_" + key] = brief.get(key)
    info["want_seed"] = brief.get("seed")
    return info, missing


# --------------------------------------------------------------------------- options & build


def resolve_options(args, info: dict, profile: dict) -> dict:
    def pick(name: str, allowed: tuple[str, ...]):
        for val in (getattr(args, name, None), info.get("want_" + name), profile.get(name)):
            if val is not None:
                if val not in allowed:
                    raise ValueError(f"{name} must be one of {', '.join(allowed)}.")
                return val
        return None

    palette = pick("palette", S.PALETTES) or "signal-red"
    variant = pick("variant", S.VARIANTS)
    seed = args.seed if args.seed is not None else (info.get("want_seed") or profile.get("seed") or 1)
    if not isinstance(seed, int) or isinstance(seed, bool) or seed < 1 or seed > 999999:
        raise ValueError("seed must be an integer from 1 to 999999.")
    choice = S.choose_layout(seed, palette, variant)
    size = pick("size", SIZES) or "16:9"
    stage_safe = pick("stage_safe", S.STAGE_SAFE_MODES) or "none"
    return {"palette": palette, "choice": choice, "size": size, "stage_safe": stage_safe}


def format_speaker_notes_md(info: dict, slide_notes: list[dict]) -> str:
    lines = [
        f"# Speaker Notes — {info['title']}",
        "",
        f"- Speaker: {info['speaker_name']}",
        f"- Total slides: {len(slide_notes)}",
        "",
    ]
    for item in slide_notes:
        lines.append(f"## Slide {item['slide']:02d}: {item['title']}")
        lines.append("")
        for note in item["notes"]:
            lines.append(note)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def build_and_save_one(
    info: dict,
    lang: str,
    resolved: dict,
    pal: dict,
    stage: Path,
    font_dirs: list[Path],
    want_preview: bool,
    browser_arg: str | None,
) -> dict:
    style = S.build_theme_style(resolved["palette"], pal)
    footer = info["event"] if info["event"] and info["event"] != TBC else info["title"]
    if len(footer) > 64:
        footer = footer[:61].rstrip() + "..."
    deck = Deck(
        size=resolved["size_one"],
        style=style,
        lang=lang,
        title=info["title"],
        author=info["speaker_name"],
        footer=footer,
    )
    S.apply_swiss_cjk_fonts(deck, lang)
    builder = L.build_deck(deck, pal, resolved["choice"], info, safe_mode=resolved["stage_safe"])

    stage.mkdir(parents=True, exist_ok=True)
    pptx_path = stage / "deck.pptx"
    deck.save(pptx_path)
    (stage / "layout.json").write_text(json.dumps(deck.layout_report(), ensure_ascii=False, indent=1), encoding="utf-8")
    (stage / "speaker-notes.md").write_text(format_speaker_notes_md(info, builder.slide_notes), encoding="utf-8")

    report = check.check_file(pptx_path, require_notes=True)
    check_data = json.loads(report.to_json())
    check_data["file"] = "deck.pptx"
    (stage / "check.json").write_text(json.dumps(check_data, ensure_ascii=False, indent=2), encoding="utf-8")
    (stage / "check.md").write_text(report.to_markdown("zh" if lang.startswith("zh") else "en"), encoding="utf-8")

    shown = None
    if want_preview:
        shown = preview.render(
            deck,
            stage,
            font_dirs=tuple(font_dirs),
            browser=browser_arg,
            png=True,
            pdf=True,
            scale=1.5,
            jobs=1,
            profile_root=stage,
        )
    else:
        shown = preview.render_html(deck, stage / "preview.html", font_dirs=tuple(font_dirs))
    return {"deck": deck, "builder": builder, "report": report, "shown": shown}


def delivery_notes_md(info: dict, missing: list[str], resolved: dict, runs: dict, brand_note: str | None) -> str:
    choice = resolved["choice"]
    sm = S.TOKENS["stage_safe_modes"][resolved["stage_safe"]]
    lines = [
        "# Delivery Notes",
        "",
        f"- Style: Swiss Grid Talk — {S.PALETTE_LABELS[resolved['palette']]} (`{resolved['palette']}`), layout variant `{choice['variant']}`, seed `{choice['seed']}`.",
        f"- Single-accent discipline: verified strictly 1 accent color (`#{info['accent']}` override)" if info["accent"] else f"- Single-accent discipline: verified strictly 1 accent color (palette default `#{S.TOKENS['palettes'][resolved['palette']]['accent']}`).",
        f"- Aspect ratio & stage safe zone: `{resolved['size']}` with `--stage-safe {resolved['stage_safe']}` ({sm['label']}). Underlying PPTX slide geometry uses standard 16:9 (960x540 pt) or 4:3 (720x540 pt); ultra-wide LED stage screens are protected via the centered safe-band grid guides.",
    ]
    for sz, run in runs.items():
        deck = run["deck"]
        rep = run["report"]
        verdict = "PASS (0 errors)" if rep.exit_code == 0 else f"FAIL ({rep.errors} errors; see check.md)"
        lines.append(f"- `{sz}`: {len(deck.slides)} slides ({', '.join(run['builder'].slide_types)}); structure & layout check: {verdict}.")
        grouped: dict[tuple[str, float], list[float]] = {}
        for item in run["builder"].shrunk:
            grouped.setdefault((item["field"], item["preferred"]), []).append(item["size"])
        for (field, pref), sizes in grouped.items():
            lo, hi = min(sizes), max(sizes)
            at = f"{lo:g} pt" if lo == hi else f"{lo:g}-{hi:g} pt"
            lines.append(f"- `{sz}`: `{field}` auto-fitted at {at} (preferred {pref:g} pt) inside its 12-column grid cell.")
        for sw in run["builder"].stage_warnings:
            lines.append(
                f"- `{sz}` stage-distance legibility notice: slide {sw['slide']:02d} `{sw['field']}` fitted at "
                f"{sw['size']:g} pt (below back-row floor {sw['recommended_floor']:g} pt); consider shortening text for large auditoriums."
            )
        shown = run["shown"] or {}
        if "png" not in shown:
            lines.append(f"- `{sz}`: PNG and PDF previews skipped (`--no-preview`); `preview.html` was generated.")
        elif shown.get("skipped"):
            lines.append(f"- `{sz}`: preview images skipped: {shown['skipped']}.")
    if brand_note:
        lines.append(f"- Brand accent check: {brand_note}.")
    if info["person_images"]:
        lines.append(
            "- Portrait & speaker rights reminder: confirmed permitted person photo(s) placed in "
            + ", ".join(info["person_images"])
            + ". Keep written portrait consent on file and remove the photo immediately if consent is withdrawn."
        )
    else:
        lines.append(
            "- Portrait & speaker rights reminder: no speaker or guest photo was placed; clean geometric monogram placeholders were used instead. "
            "If you add real speaker portraits later, verify written portrait consent first."
        )
    if missing:
        lines.append("- Draft `[TBC]` placeholders still to fill in: " + ", ".join(missing) + ".")
    lines += [
        "",
        "All text boxes, section numerals, hairline dividers, architecture blocks and QR frames are natively editable in PowerPoint, WPS Presentation and LibreOffice Impress.",
        "To export stage PNGs via LibreOffice Impress on another machine, convert `deck.pptx` to PDF with LibreOffice headless mode and rasterize each page.",
    ]
    return "\n".join(lines) + "\n"


def check_local_tools(lang_key: str, need_preview: bool, font_dirs: list[Path], browser_arg: str | None) -> int:
    lang = normalize(lang_key or "en")
    missing: list[tuple[str, str]] = []
    if not env.python_ok():
        missing.append(("Python 3.9+", "runs the PPTX generator / 运行 PPTX 生成程序"))
    if need_preview:
        missing.extend(S.missing_swiss_fonts(lang, font_dirs))
        if env.find_browser(browser_arg) is None:
            missing.append(
                (
                    "Google Chrome or Microsoft Edge",
                    "draws per-slide PNG and PDF previews; without it pass --no-preview for PPTX, notes and HTML preview / "
                    "用于生成逐页 PNG 和 PDF 预览；没有时可加 --no-preview 只交付 PPTX、讲稿与 HTML 预览",
                )
            )
    missing = [item for item in missing if not item[0].startswith("Python")] if env.python_ok() else missing
    return check_environment((), extra_missing=missing)


def run_build(args) -> int:
    profile: dict = {}
    if args.profile is not None:
        profile = read_json(args.profile, "deck profile")
        profile["_dir"] = str(args.profile.parent)
    info, missing = read_brief(args.brief, profile, args.draft)
    brief_lang = info.get("want_output_language")
    if brief_lang is not None and brief_lang not in LANGUAGES:
        raise ValueError(f"output_language must be one of {', '.join(LANGUAGES)}.")
    if args.language and brief_lang and args.language != brief_lang:
        raise ValueError("The brief's output_language and --language differ. Rerun with one consistent language.")
    lang_key = args.language or brief_lang or "en"
    lang = normalize(lang_key)

    resolved = resolve_options(args, info, profile)
    pal, brand_note = S.resolve_palette(resolved["palette"], info["accent"])
    font_dirs = [Path(d) for d in (args.fonts_dir or [])]
    sizes = ["16:9", "4:3"] if resolved["size"] == "both" else [resolved["size"]]

    runs: dict = {}
    with Staging(args.output) as stage:
        assert stage.path is not None
        for sz in sizes:
            sub = stage.path / sz.replace(":", "x") if len(sizes) > 1 else stage.path
            sub.mkdir(parents=True, exist_ok=True)
            resolved["size_one"] = sz
            runs[sz] = build_and_save_one(info, lang, resolved, pal, sub, font_dirs, not args.no_preview, args.browser)

        choice = resolved["choice"]
        style_run = {
            "skill": SKILL_NAME,
            "version": SKILL_VERSION,
            "language": lang_key,
            "palette": resolved["palette"],
            "variant": choice["variant"],
            "seed": choice["seed"],
            "size": resolved["size"],
            "stage_safe": resolved["stage_safe"],
            "single_accent": "#" + pal["accent"],
            "single_accent_text": "#" + pal["accent_text"],
            "brand_accent": info["accent"],
            "tbc": missing,
            "person_images": info["person_images"],
            "fonts": {
                "latin_heading": S.LATIN_HEADING,
                "latin_body": S.LATIN_BODY,
                "cjk": S.cjk_sans_for(lang) or None,
            },
            "runs": {
                sz: {
                    "slides": len(r["deck"].slides),
                    "slide_types": r["builder"].slide_types,
                    "check_exit": r["report"].exit_code,
                    "errors": r["report"].errors,
                    "warnings": r["report"].warnings,
                    "shrunk": r["builder"].shrunk,
                    "stage_warnings": r["builder"].stage_warnings,
                    "png": len((r["shown"] or {}).get("png") or []),
                    "pdf": bool((r["shown"] or {}).get("pdf")),
                }
                for sz, r in runs.items()
            },
        }
        (stage.path / "style-run.json").write_text(json.dumps(style_run, ensure_ascii=False, indent=2), encoding="utf-8")

        deck_profile = {
            "palette": resolved["palette"],
            "variant": choice["variant"],
            "seed": choice["seed"],
            "size": resolved["size"],
            "stage_safe": resolved["stage_safe"],
        }
        brand_out: dict = {}
        if info["accent"]:
            brand_out["accent"] = "#" + info["accent"]
        if info["logo"] is not None:
            logo_name = "brand-logo." + ("png" if info["logo"].kind == "png" else "jpg")
            (stage.path / logo_name).write_bytes(info["logo"].data)
            brand_out.update({"logo": logo_name, "logo_alt": info["logo_alt"]})
        if brand_out:
            deck_profile["brand"] = brand_out
        speaker_out = {
            k: v
            for k, v in (
                ("name", info["speaker_name"]),
                ("role", info["speaker_role"]),
                ("organization", info["organization"]),
            )
            if v and v != TBC
        }
        if speaker_out:
            deck_profile["speaker"] = speaker_out
        if info["event"]:
            deck_profile["event_name"] = info["event"]
        (stage.path / "deck-profile.json").write_text(json.dumps(deck_profile, ensure_ascii=False, indent=2), encoding="utf-8")
        (stage.path / "delivery-notes.md").write_text(delivery_notes_md(info, missing, resolved, runs, brand_note), encoding="utf-8")

    total = sum(len(r["deck"].slides) for r in runs.values())
    console(f"Exported {len(runs)} Swiss Grid talk deck(s) ({total} slides) with speaker-notes.md, check.md and delivery-notes.md to {args.output}.")
    for sz, r in runs.items():
        shown = r["shown"] or {}
        if shown.get("skipped"):
            console(f"{sz}: preview images skipped: {shown['skipped']}")
    if missing:
        console("Marked [TBC]: " + ", ".join(missing))
    return 1 if any(r["report"].exit_code for r in runs.values()) else 0


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build a Swiss Grid keynote/talk deck (editable PPTX, per-slide PNGs, speaker notes and check report)."
    )
    parser.add_argument("brief", nargs="?", type=Path, help="UTF-8 JSON brief (see references/brief-format.md)")
    parser.add_argument("output", nargs="?", type=Path, help="new or empty output folder")
    parser.add_argument("--language", choices=LANGUAGES, default=None, help="deck language (default: brief output_language, else en)")
    parser.add_argument("--palette", choices=S.PALETTES, help="Swiss Grid single-accent palette (default: signal-red)")
    parser.add_argument("--variant", choices=S.VARIANTS, help="Swiss Grid cover/divider layout variant (A, B or C)")
    parser.add_argument("--seed", type=int, help="layout seed 1..999999 (default: brief, profile, else 1)")
    parser.add_argument("--size", choices=SIZES, help="slide ratio: 16:9, 4:3 or both")
    parser.add_argument("--stage-safe", dest="stage_safe", choices=S.STAGE_SAFE_MODES, help="stage safe-zone mode for subtitles or ultra-wide LED screens")
    parser.add_argument("--profile", type=Path, help="deck-profile.json from a previous talk in the series")
    parser.add_argument("--draft", action="store_true", help="mark missing required fields [TBC] instead of stopping")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with Noto Sans / CJK static fonts (repeatable)")
    parser.add_argument("--browser", type=str, default=None, help="explicit Chrome or Edge executable path for previews")
    parser.add_argument("--no-preview", action="store_true", help="deliver PPTX, notes, check report and HTML without PNG/PDF")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check-env", action="store_true", help="verify local tools offline before opening project files")
    args = parser.parse_args()

    if args.check_env:
        if args.brief is not None or args.output is not None:
            parser.error("Run --check-env without brief or output folder.")
    elif args.brief is None or args.output is None:
        parser.error("Supply a JSON brief and a new or empty output folder.")

    font_dirs: list[Path] = []
    for raw_dir in args.fonts_dir or []:
        p = Path(raw_dir)
        if not p.is_dir():
            parser.error(f"--fonts-dir is not a folder: {raw_dir}")
        font_dirs.append(p)

    # Check output writability before building.
    if not args.check_env:
        problem = output_problem(args.output)
        if problem:
            sys.exit(fail(problem, code=2))

    env_status = check_local_tools(args.language or "en", not args.no_preview, font_dirs, args.browser)
    if env_status:
        parser.exit(env_status)

    if args.check_env:
        console("Local tools ready.")
        return

    task = "local"
    try:
        code = run_build(args)
    except L.TitleFit as exc:
        sys.exit(fail(f"Text does not fit: {exc}", task, code=1))
    except FitError as exc:
        sys.exit(fail(f"Text does not fit: {exc}", task, code=1))
    except PermissionError as exc:
        target = exc.filename or args.output
        sys.exit(fail(f"No permission to access {target}. Choose files and an output folder you can read and write.", task, code=2))
    except (OSError, ValueError) as exc:
        sys.exit(fail(str(exc), task, code=2))
    sys.exit(code)


if __name__ == "__main__":
    main()
