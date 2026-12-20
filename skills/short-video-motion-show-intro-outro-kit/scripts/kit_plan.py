"""Read and check show.json, fill localized default lines, and keep the season look stable.

Imported by render.py. Never invents names, titles or episode facts: only the labelled default lines below.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import kit_page as page
import kit_styles as styles

LANGS = ("en", "zh", "ja", "ko")
DEFAULTS = {
    "subtitle": {"en": "with {host}", "zh": "主持：{host}", "ja": "ホスト：{host}", "ko": "진행: {host}"},
    "subtitle_ep": {"en": "with {host} · Episode {n}", "zh": "主持：{host} · 第 {n} 期",
                    "ja": "ホスト：{host}・第{n}回", "ko": "진행: {host} · {n}회"},
    "outro": {"en": "See you next time", "zh": "下期见", "ja": "また次回", "ko": "다음에 또 만나요"},
    "next": {"en": "Next episode", "zh": "下期预告", "ja": "次回予告", "ko": "다음 회"},
    "thanks": {"en": "Thanks for watching", "zh": "感谢收看", "ja": "ご視聴ありがとうございました", "ko": "시청해 주셔서 감사합니다"},
    "chapter": {"en": "Part {n}", "zh": "第 {n} 章", "ja": "第{n}章", "ko": "{n}장"},
    "chapter_word": {"en": "Part", "zh": "章节", "ja": "チャプター", "ko": "파트"},
    "host_label": {"en": "Host", "zh": "主持", "ja": "ホスト", "ko": "진행"},
    "guest_label": {"en": "Guest", "zh": "嘉宾", "ja": "ゲスト", "ko": "게스트"},
}
MAX = {"show": 60, "name": 48, "title": 60, "chapter": 70, "line": 70, "label": 16, "handle": 48, "roman": 48}
HOLD_LIMITS = (3.0, 10.0)
OUTRO_HOLDS = (5, 10, 20)


class Problem(Exception):
    """Input the user has to fix. Printed without a traceback; exit code 2."""


def _text(value, field, limit, problems, required=False):
    if value is None or (isinstance(value, str) and not value.strip()):
        if required:
            problems.append(field)
        return None
    if not isinstance(value, (str, int, float)):
        raise Problem("%s must be text." % field)
    text = re.sub(r"\s+", " ", str(value)).strip()
    if re.search(r"[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]", text):
        raise Problem("%s contains invisible control characters; retype it." % field)
    if len(text) > limit:
        raise Problem("%s is %d characters; keep it within %d (give a shorter form)." % (field, len(text), limit))
    return text


def _person(item, field, problems):
    if isinstance(item, str):
        item = {"name": item}
    if not isinstance(item, dict):
        raise Problem("%s must be a name or an object with name and title." % field)
    name = _text(item.get("name"), field + ".name", MAX["name"], problems, required=True)
    return {"name": name or "",
            "title": _text(item.get("title"), field + ".title", MAX["title"], problems),
            "label": _text(item.get("label"), field + ".label", MAX["label"], problems),
            "roman": _text(item.get("romanized"), field + ".romanized", MAX["roman"], problems),
            "lang": item.get("lang") if item.get("lang") in LANGS else None}


def read_show(path: Path) -> dict:
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
    except OSError as error:
        raise Problem("show.json could not be read: %s" % error) from None
    except ValueError as error:
        raise Problem("show.json is not valid JSON (%s). Check quotes and commas." % error) from None
    if not isinstance(raw, dict):
        raise Problem("show.json must be a JSON object.")
    return raw


def normalise(raw: dict, base: Path) -> tuple[dict, list[str]]:
    """Return (show, missing). `missing` lists required fields the user must supply."""
    problems: list[str] = []
    lang = raw.get("lang") or "en"
    if lang not in LANGS:
        raise Problem("lang must be one of en, zh, ja, ko.")
    show = {"lang": lang}
    show["show"] = _text(raw.get("show"), "show", MAX["show"], problems, required=True)
    host = raw.get("host")
    show["host"] = _person(host, "host", problems) if host else None
    if not host:
        problems.append("host")
    episode = raw.get("episode") or {}
    if isinstance(episode, (int, str)):
        episode = {"number": episode}
    number = episode.get("number")
    if number is not None and not re.fullmatch(r"[0-9]{1,4}[A-Za-z]?", str(number)):
        raise Problem("episode.number should be a short number such as 12.")
    show["episode_no"] = str(number) if number is not None else None
    show["episode_title"] = _text(episode.get("title"), "episode.title", MAX["line"], problems)
    show["next_episode"] = _text(raw.get("next_episode"), "next_episode", MAX["line"], problems)
    show["handle"] = _text(raw.get("handle"), "handle", MAX["handle"], problems)
    show["subtitle"] = _text(raw.get("subtitle"), "subtitle", MAX["line"], problems)
    show["outro_line"] = _text(raw.get("outro_line"), "outro_line", MAX["line"], problems)
    guests = raw.get("guests") or []
    if not isinstance(guests, list):
        raise Problem("guests must be a list.")
    if len(guests) > 12:
        raise Problem("Up to 12 guests per run; split larger line-ups into two runs.")
    show["guests"] = [_person(g, "guests[%d]" % n, problems) for n, g in enumerate(guests)]
    chapters = raw.get("chapters") or []
    if not isinstance(chapters, list):
        raise Problem("chapters must be a list of titles.")
    if len(chapters) > 20:
        raise Problem("Up to 20 chapter cards per run.")
    show["chapters"] = [_text(c if not isinstance(c, dict) else c.get("title"), "chapters[%d]" % n, MAX["chapter"],
                              problems, required=True) or "" for n, c in enumerate(chapters)]
    options = raw.get("options") or {}
    show["lowercase_title"] = bool(options.get("lowercase_title"))
    hold = options.get("lower_third_seconds", 6.0)
    try:
        hold = float(hold)
    except (TypeError, ValueError):
        raise Problem("options.lower_third_seconds must be a number of seconds.") from None
    if not 4.2 <= hold <= 11.2:
        raise Problem("options.lower_third_seconds must be between 4.2 and 11.2 (3–10 s on screen).")
    show["lt_seconds"] = round(hold * 30) / 30
    outro = options.get("outro_seconds", 5)
    if outro not in OUTRO_HOLDS:
        raise Problem("options.outro_seconds must be 5, 10 or 20.")
    show["outro_seconds"] = int(outro)
    brand = raw.get("brand") or {}
    if isinstance(brand, str):
        brand_path = (base / brand)
        try:
            brand = json.loads(brand_path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as error:
            raise Problem("The brand profile %s could not be read: %s" % (brand, error)) from None
    if not isinstance(brand, dict):
        raise Problem("brand must be an object or the path of a brand profile JSON.")
    accent = brand.get("accent")
    if accent is not None and not styles.is_hex(accent):
        raise Problem("brand.accent must be written #RRGGBB, for example #2A9D8F.")
    show["accent"] = accent.upper() if accent else None
    show["logo_given"] = bool(brand.get("logo"))
    if not show["handle"] and brand.get("handle"):
        show["handle"] = _text(brand.get("handle"), "brand.handle", MAX["handle"], problems)
    show["look"] = raw.get("look") if isinstance(raw.get("look"), dict) else None
    return show, problems


def initials(name: str) -> str:
    words = [w for w in re.split(r"[\s\-·・]+", name) if w]
    if not words:
        return "?"
    if page.text_lang(name) != "en":
        return name.strip()[0]
    letters = [w[0] for w in words if w[0].isalpha()]
    return ("".join(letters[:1] + letters[-1:]) if len(letters) > 1 else "".join(letters[:1])).upper() or "?"


def people(show: dict) -> list[dict]:
    lang = show["lang"]
    host = dict(show["host"])
    host["role"] = "host"
    host["label_default"] = not host["label"]
    host["label"] = host["label"] or DEFAULTS["host_label"][lang]
    out = [host]
    for guest in show["guests"]:
        item = dict(guest)
        item["role"] = "guest"
        item["label_default"] = not item["label"]
        item["label"] = item["label"] or DEFAULTS["guest_label"][lang]
        out.append(item)
    for n, item in enumerate(out, 1):
        item["index"] = n
        item["lang"] = item["lang"] or page.text_lang(item["name"], lang)
        item["title_lang"] = page.text_lang(item["title"], item["lang"]) if item["title"] else item["lang"]
        item["initials"] = initials(item["name"])
    return out


def lines(show: dict) -> dict:
    """Every on-screen line, with a flag for the localized defaults the user did not write."""
    lang, host = show["lang"], show["host"]["name"]
    defaults = []
    if show["subtitle"]:
        subtitle = show["subtitle"]
    elif show["episode_no"]:
        subtitle = DEFAULTS["subtitle_ep"][lang].format(host=host, n=show["episode_no"])
        defaults.append("subtitle")
    else:
        subtitle = DEFAULTS["subtitle"][lang].format(host=host)
        defaults.append("subtitle")
    if show["outro_line"]:
        outro_label, outro_main = None, show["outro_line"]
    elif show["next_episode"]:
        outro_label, outro_main = DEFAULTS["next"][lang], show["next_episode"]
        defaults.append("outro label")
    else:
        outro_label, outro_main = DEFAULTS["thanks"][lang], DEFAULTS["outro"][lang]
        defaults.extend(["outro label", "outro line"])
    subtitle_host = subtitle if show["subtitle"] else DEFAULTS["subtitle"][lang].format(host=host)
    small = show["show"] + (" · " + show["handle"] if show["handle"] else "")
    chapters = []
    for n, title in enumerate(show["chapters"], 1):
        chapters.append({"n": n, "label": DEFAULTS["chapter"][lang].format(n=n), "word": DEFAULTS["chapter_word"][lang],
                         "title": title, "lang": page.text_lang(title, lang)})
    if chapters:
        defaults.append("chapter labels")
    return {"show": show["show"].lower() if show["lowercase_title"] else show["show"], "subtitle": subtitle,
            "subtitle_host": subtitle_host,
            "outro_label": outro_label, "outro_main": outro_main, "outro_small": small, "chapters": chapters,
            "people": people(show), "defaults": defaults, "lang": lang,
            "show_lang": page.text_lang(show["show"], lang), "subtitle_lang": page.text_lang(subtitle, lang),
            "outro_lang": page.text_lang(outro_main, lang)}


def all_text_langs(text: dict) -> list[str]:
    langs = {text["show_lang"], text["subtitle_lang"], text["outro_lang"], text["lang"]}
    langs |= {p["lang"] for p in text["people"]} | {p["title_lang"] for p in text["people"]}
    langs |= {c["lang"] for c in text["chapters"]}
    return sorted(langs)


def season_look(show: dict, preset: str | None, seed: int | None, notes: list) -> dict:
    """Keep the look written into show.json; command-line choices replace it and are reported."""
    saved = show.get("look") or {}
    look = {"preset": saved.get("preset") if saved.get("preset") in styles.LOOKS else None,
            "seed": saved.get("seed") if isinstance(saved.get("seed"), int) else None,
            "card": saved.get("card") if saved.get("card") in ("dark", "light", "dark-keyline") else None}
    if preset and look["preset"] and preset != look["preset"]:
        notes.append("The season look was %s; this run uses %s as asked." % (look["preset"], preset))
    if seed is not None and look["seed"] is not None and seed != look["seed"]:
        notes.append("The season variation seed was %d; this run uses %d as asked." % (look["seed"], seed))
    look["preset"] = preset or look["preset"] or styles.DEFAULT_LOOK
    look["seed"] = seed if seed is not None else (look["seed"] if look["seed"] is not None else 0)
    tokens = styles.load_look(look["preset"])
    look["palette"] = styles.season_palette(tokens, look["seed"])
    look["rhythm"] = styles.season_rhythm(tokens, look["seed"])
    return look


def season_file(raw: dict, look: dict) -> dict:
    out = {k: v for k, v in raw.items() if k != "look"}
    out["look"] = {"preset": look["preset"], "seed": look["seed"], "palette": look["palette"],
                   "rhythm": look["rhythm"]}
    if look.get("card"):
        out["look"]["card"] = look["card"]
    return out
