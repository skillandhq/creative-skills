"""Mid-Century Poster Feature Article Header: one article title and core point, headers for WeChat, note and Naver.

Execution order:
    --check-env              offline tool check, no brief, runs 100% locally offline, exit 2 on gaps
    <brief> --out DIR 
                             tool check, output folder check, read the brief
                             is opened, then render in a staging folder

Exit codes: 0 done, 1 layout check failed (nothing written), 2 input or tool problem.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html as html_lib
import json
import re
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _skill_environment import check_environment as framework_check  # noqa: E402
import sk_env  # noqa: E402
import sk_fonts  # noqa: E402
from sk_workspace import Staging, console, fail, output_problem  # noqa: E402

SKILL_NAME = "social-content-mid-century-feature-header"
SKILL_VERSION = "0.9.0"
LANGUAGES = ("en", "zh", "ja", "ko")
PLATFORMS = ("wechat", "note", "naver")
PALETTES = ("terracotta", "ochre", "cobalt")
MOTIFS = ("arch", "sunburst", "blocks", "orbit")
ASSETS = Path(__file__).resolve().parents[1] / "assets"
FIELDS = (
    "language",
    "title",
    "short_title",
    "point",
    "cover_point",
    "kicker",
    "column",
    "issue",
    "date",
    "author",
    "quote",
    "quote_by",
)
ALIASES = {
    "deck": "point",
    "standfirst": "point",
    "core_point": "point",
    "headline": "title",
}
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
MONTHS = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)


class UserError(Exception):
    """Input or configuration error the user can fix (exit 2)."""


class CheckFailed(Exception):
    """Layout or output quality check failed; nothing published (exit 1)."""


def load_style() -> dict:
    return json.loads((ASSETS / "styles" / "mid-century-poster.json").read_text(encoding="utf-8"))


def add_product_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("brief", nargs="?", help="brief JSON file (local brief JSON file)")
    parser.add_argument("--out", help="new or empty output folder")
    parser.add_argument(
        "--language",
        default="en",
        help="languages whose fonts are checked, comma list of en, zh, ja, ko (default en); "
             "the brief decides the language of each header",
    )
    parser.add_argument(
        "--palette",
        choices=PALETTES,
        default=None,
        help="mid-century warm colour set (terracotta, ochre, cobalt; default terracotta or brief palette)",
    )
    parser.add_argument(
        "--motif",
        choices=MOTIFS,
        default=None,
        help="simplified geometric poster motif (arch, sunburst, blocks, orbit; default arch or brief motif)",
    )
    parser.add_argument(
        "--platforms",
        default="wechat,note,naver",
        help="comma list of wechat, note, naver (default all three)",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Make mid-century geometric poster headers for a feature article "
                    "(WeChat 2.35:1 and 1:1, note 1280x670, Naver 1080x720)."
    )
    parser.add_argument("--check-env", action="store_true", help="check local tools only (offline local check)")
    parser.add_argument("--browser", help="path to Chrome or Edge if not found automatically")
    parser.add_argument("--fonts-dir", action="append", default=[], help="extra folder with font files (repeatable)")
    add_product_arguments(parser)
    return parser


def language_list(text: str) -> list:
    langs = [x.strip() for x in str(text or "").split(",") if x.strip()]
    bad = [x for x in langs if x not in LANGUAGES]
    if bad or not langs:
        raise UserError("--language takes en, zh, ja and ko (comma list); got %r." % text)
    return list(dict.fromkeys(langs))


def font_needs(languages) -> list:
    fonts = load_style()["fonts"]
    keys = []
    for lang in languages:
        keys += ["lat-title", "lat-text"] if lang == "en" else ["%s-sans" % lang]
    needs = []
    for key in dict.fromkeys(keys):
        spec = fonts[key]
        needs.append(
            sk_fonts.FontNeed(
                key,
                spec["family"],
                tuple(spec["weights"]),
                spec["purpose"],
                spec["download"],
                tuple(spec["alternates"]),
                tuple(spec.get("hints", ())),
                bool(spec.get("italic")),
            )
        )
    return needs


REQUIREMENTS = ("pillow",)


def check_environment(args) -> tuple:
    """Offline check: inspects local tools and fonts only; never opens the brief or starts the browser."""
    tools: dict = {}
    gaps: list = []
    tools["browser"] = sk_env.find_browser(args.browser)
    gaps += sk_env.browser_gap(tools["browser"], "renders the poster header PNG images")
    try:
        languages = language_list(args.language)
    except UserError as error:
        console(str(error), err=True)
        return 2, tools
    plan = sk_fonts.resolve(font_needs(languages), args.fonts_dir)
    tools["fonts"] = plan
    tools["languages"] = languages
    gaps += plan.missing
    code = framework_check(list(REQUIREMENTS), ffmpeg="ffmpeg", extra_missing=gaps)
    return code, tools


# ---------------------------------------------------------------- colour & contrast

def _rgb(hex_color: str) -> tuple:
    value = hex_color.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def luminance(hex_color: str) -> float:
    def channel(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(c) for c in _rgb(hex_color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def shade_to(color: str, against: str, target: float) -> str:
    """Darken `color` against light paper until it reaches `target` WCAG contrast."""
    r, g, b = _rgb(color)
    for step in range(0, 101):
        k = step / 100
        candidate = "#%02X%02X%02X" % tuple(int(v * (1 - k)) for v in (r, g, b))
        if contrast(candidate, against) >= target:
            return candidate
    return "#1D1B18"


def make_palette(style: dict, name: str, accent: str) -> tuple:
    palette = dict(style["palettes"][name])
    notes = []
    if accent:
        accent = accent.upper()
        if contrast(accent, palette["paper"]) < 1.6:
            raise UserError(
                "The accent colour %s is too close to the %s paper colour %s; pick a darker accent or another --palette."
                % (accent, name, palette["paper"])
            )
        palette["accent"] = accent
        palette["primary"] = accent
        if contrast(accent, palette["paper"]) >= 4.5:
            palette["accent_text"] = accent
        else:
            palette["accent_text"] = shade_to(accent, palette["paper"], 4.5)
            notes.append(
                "Accent %s is under 4.5:1 on the %s paper; small accent labels use %s."
                % (accent, name, palette["accent_text"])
            )
    return palette, notes


# ---------------------------------------------------------------- brief parsing

def char_len(text: str, lang: str) -> float:
    """Effective character count: in zh, ja and ko, ASCII characters count as half."""
    if lang == "en":
        return len(text)
    return sum(0.5 if ch.isascii() else 1 for ch in text)


def detect_language(text: str) -> str:
    if re.search(r"[\uAC00-\uD7AF\u1100-\u11FF]", text):
        return "ko"
    if re.search(r"[\u3040-\u30FF]", text):
        return "ja"
    if re.search(r"[\u4E00-\u9FFF]", text):
        return "zh"
    return "en"


def clean(value, key: str, where: str) -> str:
    if value is None:
        return ""
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise UserError("%s%r must be text." % (where, key))
    text = str(value).replace("\r\n", "\n").strip()
    if any(ord(ch) < 32 and ch != "\n" for ch in text):
        raise UserError("%s%r contains control characters; remove them." % (where, key))
    return text


def read_fields(raw: dict, where: str, notes: list) -> dict:
    out = {}
    for key, value in raw.items():
        name = ALIASES.get(key, key)
        if name in FIELDS:
            out[name] = clean(value, key, where)
        elif key not in ("editions", "accent", "palette", "motif"):
            notes.append("%sfield %r is not used by this Skill and was ignored." % (where, key))
    return out


def read_brief(path: str) -> tuple:
    file = Path(path)
    if not file.is_file():
        raise UserError("The brief %s does not exist." % path)
    try:
        brief = json.loads(file.read_text(encoding="utf-8-sig"))
    except (ValueError, UnicodeDecodeError) as error:
        raise UserError("The brief is not valid UTF-8 JSON (%s)." % error)
    if not isinstance(brief, dict):
        raise UserError("The brief must be a JSON object.")
    notes: list = []
    base = read_fields(brief, "", notes)
    editions = brief.get("editions") or {}
    if not isinstance(editions, dict) or any(k not in PLATFORMS for k in editions):
        raise UserError('"editions" must be an object whose keys are wechat, note or naver.')
    extra = {}
    for platform, raw in editions.items():
        if not isinstance(raw, dict):
            raise UserError("editions.%s must be an object." % platform)
        extra[platform] = read_fields(raw, "editions.%s." % platform, notes)
    accent = clean(brief.get("accent"), "accent", "")
    if accent and not HEX.match(accent):
        raise UserError('accent must be a 6-digit hex colour like "#C84B31"; got %r.' % accent)
    palette = clean(brief.get("palette"), "palette", "")
    if palette and palette not in PALETTES:
        raise UserError("palette in the brief must be one of %s; got %r." % (", ".join(PALETTES), palette))
    motif = clean(brief.get("motif"), "motif", "")
    if motif and motif not in MOTIFS:
        raise UserError("motif in the brief must be one of %s; got %r." % (", ".join(MOTIFS), motif))
    return base, extra, accent, palette, motif, notes


def format_date(text: str, lang: str) -> str:
    try:
        day = dt.date.fromisoformat(text)
    except ValueError:
        raise UserError("date must be YYYY-MM-DD; got %r." % text)
    return {
        "en": "%s %d, %d" % (MONTHS[day.month - 1], day.day, day.year),
        "zh": "%d年%d月%d日" % (day.year, day.month, day.day),
        "ja": "%d年%d月%d日" % (day.year, day.month, day.day),
        "ko": "%d년 %d월 %d일" % (day.year, day.month, day.day),
    }[lang]


def edition(base: dict, extra: dict, platform: str, style: dict, notes: list, motif: str) -> dict:
    """Merge base fields with platform overrides and validate every length limit."""
    own = {k: v for k, v in extra.get(platform, {}).items() if v != ""}
    where = "editions.%s." % platform if own else ""
    base_lang = base.get("language") or detect_language(base.get("title", "") + base.get("point", ""))
    lang = own.get("language") or (
        detect_language(own.get("title", "") + own.get("point", "")) if own.get("title") else base_lang
    )
    if lang not in LANGUAGES:
        raise UserError("%slanguage must be en, zh, ja or ko; got %r." % (where, lang))
    if lang == base_lang:
        data = dict(base)
    else:
        data = {k: base[k] for k in ("issue", "date") if base.get(k)}
    data.update(own)
    if own and lang != base_lang:
        lacking = [k for k in ("title", "point") if not own.get(k)]
        if lacking:
            raise UserError(
                "editions.%s is in %s but has no %s of its own; provide the translated %s or remove the edition's language."
                % (platform, lang, " or ".join(lacking), " and ".join(lacking))
            )
    title, point = data.get("title", ""), data.get("point", "")
    if not title:
        raise UserError("The brief needs 'title' (the article headline). Ask the user for it; nothing was made.")
    if not point:
        raise UserError(
            "The brief needs 'point' (the article's core idea in one or two sentences). Ask the user, or suggest a "
            "sentence from their article for approval; nothing was made."
        )
    lim = style["limits"]

    def limit(key: str, text: str, label: str, hint: str) -> None:
        if char_len(text, lang) > lim[key][lang]:
            raise UserError(
                "%s%s is %d characters; this poster layout allows %d in %s. %s"
                % (where, label, round(char_len(text, lang)), lim[key][lang], lang, hint)
            )

    limit("title", title.replace("\n", ""), "title", "Offer the user a shorter headline with the same meaning.")
    limit("point", point, "point", "Offer one shorter sentence with the same meaning.")
    quote = data.get("quote", "")
    if quote:
        limit("quote", quote, "quote", "Choose a shorter sentence for the pull-quote card.")
    labels = style["labels"]
    kicker = data.get("kicker") or labels["kicker"][lang]
    for key, text in (("kicker", kicker), ("column", data.get("column", "")), ("author", data.get("author", ""))):
        if text and char_len(text, lang) > lim["label"][lang]:
            raise UserError(
                "%s%s is %d characters; labels allow %d."
                % (where, key, round(char_len(text, lang)), lim["label"][lang])
            )
    cover_title = data.get("short_title") or title
    if platform == "wechat" and char_len(cover_title.replace("\n", ""), lang) > lim["cover_title"][lang]:
        raise UserError(
            "%sThe WeChat 2.35:1 cover keeps the headline inside the centre 1:1 square, which fits %d characters in "
            "%s; this one has %d. Propose two short_title options (same meaning), let the user pick one, put it in "
            "short_title and rerun."
            % (where, lim["cover_title"][lang], lang, round(char_len(cover_title.replace("\n", ""), lang)))
        )
    cover_point = data.get("cover_point") or ""
    if cover_point:
        limit("cover_point", cover_point, "cover_point", "Shorten cover_point.")
    elif char_len(point, lang) <= lim["cover_point"][lang]:
        cover_point = point
    elif platform == "wechat":
        notes.append(
            "The point is too long for the WeChat 2.35:1 side panel, so that cover shows the headline only; "
            "add a shorter 'cover_point' to display a summary in the left panel."
        )
    issue = data.get("issue", "")
    if issue and len(issue) > 6:
        raise UserError('%sissue %r is too long; give the issue number only, for example "04".' % (where, issue))
    date_text = format_date(data["date"], lang) if data.get("date") else ""
    author = data.get("author", "")
    return {
        "platform": platform,
        "lang": lang,
        "motif": motif,
        "title": title,
        "cover_title": cover_title,
        "point": point,
        "cover_point": cover_point,
        "kicker": kicker,
        "column": data.get("column", ""),
        "issue": labels["issue"][lang].format(n=issue) if issue else "",
        "date": date_text,
        "byline": labels["byline"][lang].format(name=author) if author else "",
        "author": author,
        "quote": quote,
        "quote_by": labels["quote_by"][lang].format(name=data.get("quote_by") or author)
        if (data.get("quote_by") or author)
        else "",
    }


def glyph_gaps(plan, ed: dict) -> list:
    if ed["lang"] == "en":
        keys = {
            "title": "lat-title",
            "cover_title": "lat-title",
            "point": "lat-text",
            "quote": "lat-title",
            "kicker": "lat-title",
            "byline": "lat-text",
            "column": "lat-text",
        }
    else:
        keys = dict.fromkeys(
            ("title", "cover_title", "point", "quote", "kicker", "byline", "column"),
            "%s-sans" % ed["lang"],
        )
    gaps = []
    for field, key in keys.items():
        text = ed.get(field) or ""
        missing = [ch for ch in plan.uncovered(key, text) if not ch.isspace()]
        if missing:
            gaps.append("%s (%s): %s" % (field, ed["lang"], " ".join(sorted(set(missing))[:12])))
    return gaps


# ---------------------------------------------------------------- pasteable HTML & MD

ALLOWED_TAGS = {"section", "p", "span", "strong", "br"}
ALLOWED_PROPS = {
    "margin",
    "padding",
    "background-color",
    "font-size",
    "line-height",
    "letter-spacing",
    "font-weight",
    "color",
    "border-left",
    "border-top",
    "border-bottom",
    "text-align",
}


def opening_html(ed: dict, palette: dict) -> str:
    e = html_lib.escape
    p = palette
    meta = e(ed["kicker"]) + ((" · " + e(ed["column"])) if ed["column"] else "")
    parts = [
        '<section style="margin:0 0 28px;padding:20px 22px;background-color:%s;border-left:6px solid %s;border-top:3px solid %s;">'
        % (p["paper"], p["primary"], p["secondary"]),
        '<p style="margin:0 0 10px;font-size:12px;letter-spacing:2px;font-weight:bold;color:%s;">%s</p>'
        % (p["accent_text"], meta),
        '<p style="margin:0 0 14px;font-size:25px;line-height:1.28;font-weight:bold;color:%s;">%s</p>'
        % (p["ink"], e(ed["title"].replace("\n", " "))),
        '<p style="margin:0 0 14px;font-size:16px;line-height:1.75;color:%s;">%s</p>'
        % (p["muted"], e(ed["point"])),
    ]
    if ed["byline"]:
        parts.append('<p style="margin:0;font-size:13px;font-weight:bold;color:%s;">%s</p>' % (p["ink"], e(ed["byline"])))
    parts.append("</section>")
    if ed["quote"]:
        parts += [
            '<section style="margin:24px 0;padding:18px 22px;background-color:%s;border-left:6px solid %s;border-bottom:2px solid %s;">'
            % (p["surface"], p["tertiary"], p["rule"]),
            '<p style="margin:0;font-size:19px;line-height:1.55;font-weight:bold;color:%s;">%s</p>'
            % (p["ink"], e(ed["quote"])),
        ]
        if ed["quote_by"]:
            parts.append(
                '<p style="margin:10px 0 0;font-size:13px;font-weight:bold;color:%s;text-align:right;">%s</p>'
                % (p["accent_text"], e(ed["quote_by"]))
            )
        parts.append("</section>")
    return "\n".join(parts) + "\n"


def lint_html(fragment: str) -> list:
    problems = []
    for tag in re.findall(r"</?\s*([a-zA-Z0-9]+)", fragment):
        if tag.lower() not in ALLOWED_TAGS:
            problems.append("tag <%s> is not allowed" % tag)
    for attrs in re.findall(r"<[a-zA-Z0-9]+(\s[^>]*)?>", fragment):
        for name in re.findall(r"([a-zA-Z-]+)\s*=", attrs or ""):
            if name.lower() != "style":
                problems.append("attribute %s is not allowed" % name)
    for style in re.findall(r'style="([^"]*)"', fragment):
        for rule in filter(None, (r.strip() for r in style.split(";"))):
            prop, _, value = rule.partition(":")
            if prop.strip() not in ALLOWED_PROPS:
                problems.append("CSS property %s is not allowed" % prop.strip())
            if re.search(r"url\(|var\(|calc\(|expression", value):
                problems.append("CSS value %r is not allowed" % value)
            for color in re.findall(r"#[0-9A-Fa-f]+", value):
                if not HEX.match(color):
                    problems.append("colour %s is not a 6-digit hex" % color)
    return problems


def opening_md(ed: dict) -> str:
    lines = [
        "**%s**%s" % (ed["kicker"], (" · " + ed["column"]) if ed["column"] else ""),
        "",
        "# " + ed["title"].replace("\n", " "),
        "",
        ed["point"],
        "",
    ]
    if ed["byline"]:
        lines += [ed["byline"], ""]
    if ed["quote"]:
        lines += ["> " + ed["quote"]] + (([">", "> " + ed["quote_by"]]) if ed["quote_by"] else []) + [""]
    return "\n".join(lines)


# ---------------------------------------------------------------- render run

FILES = {
    "cover-wide": "wechat-cover-2.35x1.png",
    "cover-square": "wechat-cover-1x1.png",
    "note": "note-header.png",
    "naver": "naver-header.png",
    "quote": "quote-card.png",
}
FIT = {
    "en": {"cover-wide": (20, 4), "cover-square": (42, 4), "note": (36, 4), "naver": (32, 4), "quote": (28, 5)},
    "cjk": {"cover-wide": (20, 3), "cover-square": (44, 4), "note": (38, 3), "naver": (32, 3), "quote": (28, 5)},
}


def run_task(args, tools: dict, stage: Path, task: str) -> list:
    import mcp_cards as cards
    import sk_browser

    style = load_style()
    base, extra, accent, brief_palette, brief_motif, notes = read_brief(args.brief)
    platforms = [p.strip() for p in args.platforms.split(",") if p.strip()]
    if not platforms or any(p not in PLATFORMS for p in platforms):
        raise UserError("--platforms takes wechat, note and naver; got %r." % args.platforms)
    platforms = list(dict.fromkeys(platforms))

    palette_name = args.palette or brief_palette or "terracotta"
    motif_name = args.motif or brief_motif or "arch"

    editions = {p: edition(base, extra, p, style, notes, motif_name) for p in platforms}
    main = editions["wechat"] if "wechat" in editions else editions[platforms[0]]

    languages = sorted({e["lang"] for e in editions.values()})
    plan = tools["fonts"]
    if any(lang not in tools["languages"] for lang in languages):
        plan = sk_fonts.resolve(font_needs(sorted(set(languages) | set(tools["languages"]))), args.fonts_dir)
        if plan.missing:
            gaps = "; ".join("%s (%s)" % gap for gap in plan.missing)
            raise UserError(
                "The brief uses %s, which needs fonts that are not installed: %s. Install them, rerun "
                "--check-env --language %s, then rerun."
                % (", ".join(languages), gaps, ",".join(languages))
            )
    gaps = [g for e in editions.values() for g in glyph_gaps(plan, e)]
    if gaps:
        raise UserError(
            "Some characters are not covered by the fonts for their language: %s. Set 'language' for that text "
            "(en, zh, ja or ko) or replace the characters." % "; ".join(gaps)
        )
    notes += plan.notes
    palette, color_notes = make_palette(style, palette_name, accent)
    notes += color_notes

    specs, names = [], {}
    for platform, kinds in (
        ("wechat", ("cover-wide", "cover-square")),
        ("note", ("note",)),
        ("naver", ("naver",)),
    ):
        if platform not in editions:
            continue
        ed = editions[platform]
        for kind in kinds:
            c = dict(ed)
            c["fit"] = FIT["en" if ed["lang"] == "en" else "cjk"]
            specs.append({"id": kind, "kind": kind, "lang": ed["lang"], "html": cards.card_html(kind, c)})
            names[kind] = FILES[kind]
    if main["quote"]:
        c = dict(main)
        c["fit"] = FIT["en" if main["lang"] == "en" else "cjk"]
        specs.append({"id": "quote", "kind": "quote", "lang": main["lang"], "html": cards.card_html("quote", c)})
        names["quote"] = FILES["quote"]

    work = stage / ".work"
    work.mkdir()
    browser = sk_browser.Browser(tools["browser"], work_dir=str(work), timeout=120)
    doc, width, height, offsets = cards.page(
        specs,
        palette,
        plan.css(),
        main["lang"],
        sk_browser.font_specs(plan, "Aa"),
    )
    page_file = work / "cards.html"
    page_file.write_text(doc, encoding="utf-8")
    page_report = browser.report(page_file, width, height)
    problems = cards.card_issues(page_report)
    if problems:
        raise CheckFailed(
            "Layout check failed (nothing written):\n- "
            + "\n- ".join(problems)
            + "\nShorten the text named above (or add short_title / cover_point) and rerun."
        )
    sheet = work / "sheet.png"
    browser.screenshot(page_file, sheet, width, height)
    made = cards.crop(sheet, offsets, stage, names)
    if "cover-wide" in made:
        centre_path = stage / "wechat-cover-centre-square.png"
        size = cards.centre_crop(made["cover-wide"][0], centre_path)
        made["cover-centre-square"] = (centre_path, size, centre_path.stat().st_size)
    shutil.rmtree(work, ignore_errors=True)

    report = {
        "skill": SKILL_NAME,
        "version": SKILL_VERSION,
        "task": task,
        "palette": palette_name,
        "motif": motif_name,
        "platforms": platforms,
        "languages": {p: e["lang"] for p, e in editions.items()},
        "files": {},
        "fonts": {
            k: {str(w): "%s (%s)" % (f.family, Path(f.path).name) for w, f in t.items()}
            for k, t in plan.faces.items()
        },
        "layout": {
            c["card"]: {"sizes": c["sizes"], "lines": c["lines"]}
            for c in (page_report.get("steps") or {}).get("cards") or []
        },
        "notes": notes,
    }
    for cid, (path, size, length) in made.items():
        report["files"][path.name] = {"width": size[0], "height": size[1], "bytes": length}
        if length > 10 * 1024 * 1024:
            raise CheckFailed("%s is %d bytes, over the 10 MB image limit." % (path.name, length))

    fragment = opening_html(main, palette)
    lint = lint_html(fragment)
    if lint:
        raise CheckFailed("Pasteable HTML check failed:\n- " + "\n- ".join(lint))
    (stage / "opening.html").write_text(fragment, encoding="utf-8")
    (stage / "opening.md").write_text(opening_md(main), encoding="utf-8")
    (stage / "header-check.md").write_text(check_md(report, platforms), encoding="utf-8")
    (stage / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    files = sorted(p.name for p in stage.iterdir() if p.is_file())
    lines = [
        "Made %d files in %s: %s" % (len(files), args.out, ", ".join(files)),
        "Palette %s; motif %s; languages %s."
        % (palette_name, motif_name, ", ".join("%s=%s" % (p, e["lang"]) for p, e in editions.items())),
    ]
    lines += ["Note: " + n for n in notes]
    return lines


def check_md(report: dict, platforms: list) -> str:
    out = [
        "# Mid-Century Poster Header Check",
        "",
        "Automatic checks (render.py): all text inside canvas and safe area, no text overlap, no collision with "
        "geometric art panels, nothing clipped, CJK kinsoku line-start and single-character orphan checks passed, "
        "WeChat 2.35:1 and Naver headlines inside the centre square, every PNG under 10 MB, and opening.html "
        "restricted to safe inline-styled tags: pass.",
        "",
        "## Files",
        "",
    ]
    for name, info in sorted(report["files"].items()):
        out.append("- %s: %dx%d, %d bytes" % (name, info["width"], info["height"], info["bytes"]))
    out += ["", "## Upload (manual)", ""]
    if "wechat" in platforms:
        out.append(
            "- WeChat Official Accounts: upload wechat-cover-2.35x1.png as the cover and check both the 2.35:1 and "
            "1:1 crops in the editor. wechat-cover-centre-square.png shows the default centred 1:1 crop; "
            "wechat-cover-1x1.png is a standalone square poster. Paste opening.html at the top of the article body "
            "with Ctrl+V and verify in the editor preview (WeChat does not publish which inline styles survive)."
        )
    if "note" in platforms:
        out.append(
            "- note: upload note-header.png as the header image (1280x670). All text keeps at least 38-44 px of "
            "margin from the edges."
        )
    if "naver" in platforms:
        out.append(
            "- Naver Blog: Naver publishes no pixel size; insert naver-header.png (1080x720, under 10 MB) as the "
            "first image of the post. Its headline stays inside the centre 720x720 square for square list thumbnails "
            "(list crop behaviour not verified)."
        )
    if "quote-card.png" in report["files"]:
        out.append("- quote-card.png: in-article pull-quote card (1080x720); place it beside the quoted passage.")
    out += [
        "",
        "## Check before publishing",
        "",
        "1. [ ] Headline, standfirst, names and dates match your article.",
        "2. [ ] Any reprinted content or pull quote has permission or author attribution.",
        "3. [ ] Each platform header uses that audience's language.",
        "4. [ ] Viewed at phone width, the headline reads immediately.",
    ]
    if report["notes"]:
        out += ["", "## Notes", ""] + ["- " + n for n in report["notes"]]
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.check_env:
        code, _ = check_environment(args)
        if code == 0:
            console("All tools found. Environment ready. Run with your brief and --out <folder>.")
        return code
    if not args.brief or not args.out:
        parser.error("give the brief file and --out")
    code, tools = check_environment(args)
    if code:
        return code
    problem = output_problem(args.out)
    if problem:
        return fail(problem)
    task = "local"
    try:
        with Staging(args.out) as stage:
            lines = run_task(args, tools, stage.path, task)
    except UserError as error:
        return fail(str(error))
    except CheckFailed as error:
        return fail(str(error), code=1)
    except OSError as error:
        return fail(
            "Could not read or write a file: %s (%s)." % (getattr(error, "filename", "") or "", error.strerror or error),
        )
    for line in lines or []:
        console(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
