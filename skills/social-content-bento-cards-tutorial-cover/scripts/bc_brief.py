"""Brief and channel profile parser for Bento Cards Tutorial Video Cover.

Opens no images (bc_crop handles image IO). Collects every validation problem in one pass
and raises BriefError so users can fix everything at once. All messages are English.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

LANGS = ("en", "zh", "ja", "ko")
CJK_LANGS = ("zh", "ja", "ko")
FORMATS = ("16x9", "9x16", "3x4")
SOURCES = ("own", "licensed", "permitted")
WHO = ("self", "consented", "stranger")
CUTOUT_KINDS = ("person", "product", "mascot", "object")
VARIANTS = ("A", "B")

LIMITS = {
    "topic_chars": 120,
    "main_words": 7,
    "main_chars": 14,
    "badge_words": 4,
    "badge_chars": 10,
    "duration_chars": 16,
    "outcome_words": 9,
    "outcome_chars": 20,
    "channel_chars": 24,
    "steps_max": 4,
    "step_chars": 36,
    "highlights_max": 4,
    "highlight_chars": 20,
    "tools_max": 3,
    "tool_chars": 18,
    "shots": 2,
}

HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
NUMBER = re.compile(r"\d+(?:[.,:]\d+)*")
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]")


class BriefError(Exception):
    def __init__(self, problems):
        self.problems = list(problems)
        super().__init__("; ".join(self.problems))


def load_json(path: Path) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise BriefError(["File not found: %s" % path])
    except (ValueError, UnicodeDecodeError) as error:
        raise BriefError(["%s is not valid UTF-8 JSON (%s)." % (Path(path).name, error)])
    if not isinstance(data, dict):
        raise BriefError(["%s must hold one JSON object." % Path(path).name])
    return data


def script_of(text: str) -> str:
    if re.search("[\u3040-\u30ff]", text):
        return "ja"
    if re.search("[\uac00-\ud7af\u1100-\u11ff]", text):
        return "ko"
    if re.search("[\u3400-\u9fff]", text):
        return "zh"
    return "en"


def is_cjk(lang: str) -> bool:
    return lang in CJK_LANGS


def visible_len(text: str) -> int:
    return len(re.sub(r"\s+", "", text))


def words(text: str) -> list[str]:
    return [w for w in re.split(r"\s+", text.strip()) if w]


def split_lines(text: str) -> list[str]:
    return [part.strip() for part in text.split("|") if part.strip()]


def claim_hits(text: str, entries: list[str], lang: str) -> list[str]:
    found = []
    low = text.lower()
    for entry in entries:
        item = entry.lower()
        if lang == "en" and re.match(r"^[\w' .-]+$", item):
            if re.search(r"(?<![\w])" + re.escape(item) + r"(?![\w])", low):
                found.append(entry)
        elif item in low:
            found.append(entry)
    return found


def box(value, where: str, problems: list) -> list[float] | None:
    if (
        not isinstance(value, (list, tuple))
        or len(value) != 4
        or not all(isinstance(v, (int, float)) for v in value)
    ):
        problems.append("%s must be [left, top, width, height] as fractions (0 to 1)." % where)
        return None
    left, top, width, height = (float(v) for v in value)
    if width <= 0 or height <= 0 or left < 0 or top < 0 or left + width > 1.0001 or top + height > 1.0001:
        problems.append("%s %s is outside the image; use fractions between 0 and 1." % (where, list(value)))
        return None
    return [left, top, width, height]


def file_field(value, base: Path, where: str, problems: list, suffixes) -> Path | None:
    if not isinstance(value, str) or not value.strip():
        problems.append("%s needs a file path." % where)
        return None
    path = Path(value)
    path = path if path.is_absolute() else (base / path)
    if path.suffix.lower() not in suffixes:
        problems.append("%s must be one of %s, got %s." % (where, ", ".join(suffixes), path.name))
        return None
    if not path.is_file():
        problems.append("%s: file not found (%s)." % (where, path.name))
        return None
    return path


def parse_formats(raw_formats) -> list[str]:
    if not raw_formats:
        return list(FORMATS)
    if isinstance(raw_formats, str):
        items = [x.strip() for x in raw_formats.split(",") if x.strip()]
    elif isinstance(raw_formats, list):
        items = [str(x).strip() for x in raw_formats if str(x).strip()]
    else:
        return []
    seen = []
    for item in items:
        if item not in seen:
            seen.append(item)
    return seen


def _clean_tags(raw_list, field: str, max_items: int, max_chars: int, problems: list) -> list[str]:
    if not raw_list:
        return []
    if not isinstance(raw_list, list):
        problems.append("%s must be a list of short strings (at most %d)." % (field, max_items))
        return []
    items = [str(x).strip() for x in raw_list if str(x).strip()]
    if len(items) > max_items:
        problems.append("%s has %d items; keep it to at most %d." % (field, len(items), max_items))
    for idx, val in enumerate(items, 1):
        if len(val) > max_chars:
            problems.append("%s[%d] is longer than %d characters." % (field, idx, max_chars))
        if EMOJI.search(val):
            problems.append("%s[%d] contains emoji; remove them." % (field, idx))
    return items[:max_items]


def normalise(
    raw: dict,
    base: Path,
    profile: dict | None,
    cli: dict,
    claims: dict,
    themes_known: list[str],
    default_theme: str,
) -> dict:
    problems: list[str] = []
    profile = profile or {}

    topic = str(raw.get("topic") or "").strip()
    if not topic:
        problems.append("topic is missing: give the tutorial video title as it will be published.")
    elif len(topic) > LIMITS["topic_chars"]:
        problems.append("topic has %d characters; keep it within %d." % (len(topic), LIMITS["topic_chars"]))

    text = raw.get("text") if isinstance(raw.get("text"), dict) else {}
    main = str(text.get("main") or raw.get("main") or "").strip()
    lang = cli.get("lang") or raw.get("lang") or profile.get("lang") or script_of(main or topic)
    if lang not in LANGS:
        problems.append("lang must be one of %s." % ", ".join(LANGS))
        lang = "en"

    if not main and topic:
        short = (
            visible_len(topic) <= LIMITS["main_chars"]
            if is_cjk(lang)
            else len(words(topic)) <= LIMITS["main_words"]
        )
        if short:
            main = topic
        else:
            problems.append(
                "text.main is missing and topic is too long for a cover: give 2 to %d words "
                "(up to %d characters in CJK) for the bento cover headline."
                % (LIMITS["main_words"], LIMITS["main_chars"])
            )

    lines = split_lines(main) if main else []
    joined = " ".join(lines)
    if lines:
        if is_cjk(lang) and visible_len(joined) > LIMITS["main_chars"]:
            problems.append(
                "text.main has %d characters; keep it to %d so it stays readable at phone list sizes."
                % (visible_len(joined), LIMITS["main_chars"])
            )
        if not is_cjk(lang) and len(words(joined)) > LIMITS["main_words"]:
            problems.append(
                "text.main has %d words; keep it to %d so it stays readable at phone list sizes."
                % (len(words(joined)), LIMITS["main_words"])
            )
        if len(lines) > 3:
            problems.append("text.main has %d lines (|); use at most 3." % len(lines))
        seen = script_of(joined)
        if seen != "en" and seen != lang and not (lang == "ja" and seen == "zh"):
            problems.append("text.main looks like %s but lang is %s; pass the matching --lang." % (seen, lang))

    accent = str(text.get("accent") or "").strip()
    if accent and accent.lower() not in joined.lower():
        problems.append("text.accent '%s' is not part of text.main." % accent)

    badge = str(text.get("badge") or text.get("step_badge") or "").strip()
    duration = str(text.get("duration") or text.get("time") or "").strip()
    outcome = str(text.get("outcome") or text.get("result") or "").strip()
    if not badge and not outcome:
        problems.append(
            "Provide text.badge (e.g. '3 STEPS', '5 MIN') or text.outcome (e.g. 'Ready in 4 min') "
            "so viewers see the step count or outcome at a glance."
        )
    if badge:
        too_long = visible_len(badge) > LIMITS["badge_chars"] if is_cjk(lang) else len(words(badge)) > LIMITS["badge_words"]
        if too_long:
            problems.append(
                "text.badge is too long; keep it to %d words or %d characters."
                % (LIMITS["badge_words"], LIMITS["badge_chars"])
            )
    if duration and len(duration) > LIMITS["duration_chars"]:
        problems.append("text.duration is longer than %d characters." % LIMITS["duration_chars"])
    if outcome:
        too_long = (
            visible_len(outcome) > LIMITS["outcome_chars"]
            if is_cjk(lang)
            else len(words(outcome)) > LIMITS["outcome_words"]
        )
        if too_long:
            problems.append(
                "text.outcome is too long; keep it to %d words or %d characters."
                % (LIMITS["outcome_words"], LIMITS["outcome_chars"])
            )

    steps = _clean_tags(raw.get("steps"), "steps", LIMITS["steps_max"], LIMITS["step_chars"], problems)
    highlights = _clean_tags(raw.get("highlights"), "highlights", LIMITS["highlights_max"], LIMITS["highlight_chars"], problems)
    tools_badges = _clean_tags(raw.get("tools"), "tools", LIMITS["tools_max"], LIMITS["tool_chars"], problems)

    theme = cli.get("theme") or raw.get("theme") or profile.get("theme") or default_theme
    if theme not in themes_known:
        problems.append("Unknown theme '%s'; available themes are %s." % (theme, ", ".join(themes_known)))
        theme = default_theme

    variant = (cli.get("variant") or raw.get("variant") or "A").upper()
    if variant not in VARIANTS:
        problems.append("variant must be one of %s." % ", ".join(VARIANTS))
        variant = "A"

    formats = parse_formats(cli.get("formats") or raw.get("formats"))
    if not formats:
        problems.append("formats cannot be empty; use any of %s." % ", ".join(FORMATS))
    else:
        bad_fmts = [f for f in formats if f not in FORMATS]
        if bad_fmts:
            problems.append("Unknown formats %s; supported are %s." % (", ".join(bad_fmts), ", ".join(FORMATS)))
            formats = [f for f in formats if f in FORMATS]

    brand = dict(profile.get("brand") or {})
    brand.update(raw.get("brand") or {})
    channel = str(brand.get("channel") or "").strip()
    if len(channel) > LIMITS["channel_chars"]:
        problems.append("brand.channel is longer than %d characters." % LIMITS["channel_chars"])
    colors = {}
    for key, value in (brand.get("colors") or {}).items():
        if not isinstance(value, str) or not HEX.match(value):
            problems.append("brand.colors.%s must be a hex colour like #1D56C8." % key)
        else:
            colors[key] = value.upper()
    logo = None
    if brand.get("logo"):
        logo_base = Path(cli.get("profile_dir") or base) if "logo" not in (raw.get("brand") or {}) else base
        logo = file_field(brand["logo"], logo_base, "brand.logo", problems, (".png", ".svg", ".jpg", ".jpeg", ".webp"))

    for label, value in (
        ("text.main", joined),
        ("text.badge", badge),
        ("text.duration", duration),
        ("text.outcome", outcome),
        ("brand.channel", channel),
    ):
        if value and EMOJI.search(value):
            problems.append("%s contains emoji; the cover fonts cannot draw them. Remove them." % label)

    no_screenshot = bool(raw.get("no_screenshot", False))
    shots = raw.get("screenshots")
    if isinstance(shots, dict):
        shots = [shots]
    if not shots and not no_screenshot:
        problems.append(
            "screenshots is missing: give 1-2 screenshots (PNG, JPG or WebP) with source, "
            "or set no_screenshot: true with steps for a typographic bento grid."
        )
        shots = []
    shots = shots or []
    if len(shots) > LIMITS["shots"]:
        problems.append("Give at most %d screenshots." % LIMITS["shots"])
    if no_screenshot and not shots and not steps:
        problems.append("no_screenshot mode needs 2-4 items in steps so the bento preview tile shows tutorial steps.")

    clean_shots = []
    for n, shot in enumerate(shots[: LIMITS["shots"]], 1):
        where = "screenshots[%d]" % n
        if not isinstance(shot, dict):
            problems.append("%s must be an object with file, source and optional focus." % where)
            continue
        path = file_field(shot.get("file"), base, where + ".file", problems, (".png", ".jpg", ".jpeg", ".webp"))
        source = shot.get("source")
        if source not in SOURCES:
            problems.append(
                "%s.source must be own (your screen, app or site), licensed or permitted (the owner agreed). "
                "Film, TV, game footage and other people's videos are not used." % where
            )
        focus = box(shot["focus"], where + ".focus", problems) if shot.get("focus") is not None else [0.0, 0.0, 1.0, 1.0]
        redact = []
        for m, item in enumerate(shot.get("redact") or [], 1):
            value = box(item.get("box") if isinstance(item, dict) else item, "%s.redact[%d]" % (where, m), problems)
            if value:
                redact.append(value)
        for m, person in enumerate(shot.get("people") or [], 1):
            spot = "%s.people[%d]" % (where, m)
            if not isinstance(person, dict) or person.get("who") not in WHO:
                problems.append("%s needs who: self, consented or stranger (strangers are blurred)." % spot)
                continue
            value = box(person.get("box"), spot + ".box", problems)
            if value and person["who"] == "stranger":
                redact.append(value)
        window_chrome = bool(shot.get("window_chrome", True))
        clean_shots.append(
            {
                "path": path,
                "source": source,
                "focus": focus,
                "redact": redact,
                "label": str(shot.get("label") or "").strip(),
                "window_chrome": window_chrome,
            }
        )

    cutout = None
    if raw.get("cutout"):
        item = raw["cutout"] if isinstance(raw["cutout"], dict) else {}
        path = file_field(item.get("file"), base, "cutout.file", problems, (".png", ".webp"))
        kind = item.get("kind")
        if kind not in CUTOUT_KINDS:
            problems.append("cutout.kind must be one of %s." % ", ".join(CUTOUT_KINDS))
        if kind == "person" and item.get("who") not in ("self", "consented"):
            problems.append(
                "cutout.who must be self or consented: a person goes on the cover only with their agreement."
            )
        cutout = {"path": path, "kind": kind, "who": item.get("who")}

    facts = [str(f) for f in (raw.get("facts") or [])]
    confirmed = [str(c).lower() for c in (raw.get("confirmed_claims") or [])]
    checked_text = " ".join([topic, joined, badge, duration, outcome] + highlights + tools_badges)
    for check_lang in {lang, "en"}:
        for word in claim_hits(checked_text, claims["bait"].get(check_lang, []), check_lang):
            problems.append("'%s' is a bait word and is not used on tutorial covers; reword it." % word)
        hits = claim_hits(checked_text, claims["absolute"].get(check_lang, []), check_lang)
        for word in hits:
            if any(word.lower() != other.lower() and word.lower() in other.lower() for other in hits):
                continue
            if not any(claim_hits(word, [c], check_lang) or word.lower() in c for c in confirmed if c):
                problems.append(
                    "'%s' is an absolute claim. Use it only if it is true and can be backed up, "
                    "then add it to confirmed_claims; otherwise reword." % word
                )

    sources_text = " ".join([topic] + facts + steps + ([str(len(steps))] if steps else []))
    for number in NUMBER.findall(" ".join([joined, badge, duration, outcome] + highlights)):
        if number not in sources_text:
            problems.append(
                "The number %s appears on the cover but not in topic, steps or facts. "
                "Add where it comes from to facts, or remove it." % number
            )

    if problems:
        raise BriefError(problems)

    return {
        "topic": topic,
        "lang": lang,
        "theme": theme,
        "variant": variant,
        "formats": formats,
        "lines": lines,
        "main": joined,
        "accent": accent,
        "badge": badge,
        "duration": duration,
        "outcome": outcome,
        "steps": steps,
        "highlights": highlights,
        "tools_badges": tools_badges,
        "channel": channel,
        "colors": colors,
        "logo": logo,
        "shots": clean_shots,
        "no_screenshot": no_screenshot,
        "cutout": cutout,
        "facts": facts,
        "confirmed_claims": confirmed,
    }
