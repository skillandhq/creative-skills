"""Guards of the portfolio brief: rights, confidentiality, likeness, truthful claims, years.

validate() turns the raw brief into a normalised model or a list of errors. It never raises.
"""

from __future__ import annotations

import re
import unicodedata

from .messages import error
from .tokens import DEFAULT_MOOD, MAX_IMAGES_PER_PROJECT, MAX_PROJECTS, VALID_LANGS, VALID_MOODS, VALID_PAPERS

RIGHTS = ("own_work", "client_work", "under_nda")
IMAGE_SOURCES = ("own", "client_supplied", "licensed")
SLOT_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,31}$")
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+$")

CONFIDENTIAL_MARKERS = (
    "confidential", "internal only", "internal use only", "do not distribute", "not for distribution",
    "under embargo", "机密", "绝密", "内部资料", "仅限内部", "请勿外传", "保密资料",
    "社外秘", "部外秘", "取扱注意", "関係者外秘", "대외비", "사내 한정", "외부 유출 금지", "기밀",
)
ABSOLUTE_CLAIMS = (
    "world's best", "worlds best", "best in the world", "world's leading", "number one", "no.1", "no. 1", "#1",
    "unrivalled", "unrivaled", "second to none", "世界第一", "全球第一", "业界第一", "行业第一", "全国第一",
    "最顶尖", "顶级大师", "世界一", "業界一", "業界No.1", "日本一", "세계 최고", "업계 최고", "업계 1위", "국내 최고",
)
AWARD_WORDS = (
    "award-winning", "award winning", "prize-winning", "prizewinning", "award winner", "获奖", "屡获殊荣", "得奖",
    "受賞", "수상작", "수상 경력", "수상한",
)

# Longest text each place can hold, counted with wide characters as two.
LIMITS = {
    "owner.name": 44, "owner.discipline": 64, "owner.tagline": 150, "owner.location": 48,
    "portfolio.label": 56, "profile.statement": 560, "fact.label": 22, "fact.value": 84,
    "project.title": 56, "project.category": 30, "project.role": 64, "project.materials": 84,
    "project.dimensions": 64, "project.location": 56, "project.client": 56, "project.description": 420,
    "project.note": 300, "image.alt": 160, "image.caption": 96, "image.credit": 64,
    "step.title": 30, "step.text": 170, "record.title": 64, "record.venue": 60, "client.name": 40,
    "contact.email": 60, "contact.website": 60, "contact.social": 48, "contact.phone": 32,
    "contact.availability": 120, "contact.closing_line": 72, "permission_note": 200,
}


def wlen(text: str) -> int:
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in text)


def clean(value) -> str:
    if value is None or isinstance(value, (dict, list, bool)):
        return ""
    text = unicodedata.normalize("NFC", str(value))
    text = "".join(ch for ch in text if ch in "\n" or unicodedata.category(ch)[0] != "C")
    text = re.sub(r"[ \t\u00a0\u3000]+", " ", text)
    return re.sub(r"\s*\n\s*", "\n", text).strip()


class _Check:
    def __init__(self, lang: str) -> None:
        self.lang = lang
        self.errors: list = []
        self.scanned: list = []

    def add(self, code: str, field: str, detail: str = "") -> None:
        self.errors.append(error(self.lang, code, field, detail))

    def text(self, value, field: str, limit_key: str, *, required: bool = False, one_line: bool = True) -> str:
        if value is not None and not isinstance(value, (str, int, float)):
            self.add("BRIEF_INVALID", field, "text expected")
            return ""
        text = clean(value)
        if one_line:
            text = text.replace("\n", " ")
        if not text:
            if required:
                self.add("BRIEF_INVALID", field, "required")
            return ""
        limit = LIMITS[limit_key]
        if wlen(text) > limit:
            self.add("TEXT_TOO_LONG", field, "%d > %d" % (wlen(text), limit))
        self.scanned.append((field, text))
        return text

    def year(self, value, field: str, top: int):
        if isinstance(value, bool) or not isinstance(value, int) and not (isinstance(value, str) and value.strip().isdigit()):
            self.add("YEAR_INVALID", field, "whole year expected")
            return None
        year = int(value)
        if year < 1900 or year > 2100:
            self.add("YEAR_INVALID", field, str(year))
            return None
        if top and year > top:
            self.add("DATE_ORDER", field, "%d is after the portfolio year %d" % (year, top))
            return None
        return year


def _image(chk: _Check, raw, field: str, used: set, *, consent_key: str = "likeness_consent"):
    if not isinstance(raw, dict):
        chk.add("BRIEF_INVALID", field, "object expected")
        return None
    slot = raw.get("slot")
    sid = clean(slot.get("id")) if isinstance(slot, dict) else ""
    w = slot.get("w") if isinstance(slot, dict) else None
    h = slot.get("h") if isinstance(slot, dict) else None
    ok_size = all(isinstance(v, int) and not isinstance(v, bool) and 16 <= v <= 30000 for v in (w, h))
    if not SLOT_RE.match(sid) or sid in used or not ok_size:
        chk.add("SLOT_INVALID", field + ".slot", "id, w and h are set by the local reader")
        return None
    used.add(sid)
    alt = chk.text(raw.get("alt"), field + ".alt", "image.alt")
    if not alt:
        chk.add("ALT_REQUIRED", field + ".alt")
    source = clean(raw.get("source")).lower()
    credit = chk.text(raw.get("credit"), field + ".credit", "image.credit")
    if source not in IMAGE_SOURCES or (source != "own" and not credit):
        chk.add("IMAGE_SOURCE_REQUIRED", field + ".source")
    people = raw.get("people") is True
    if people and raw.get(consent_key) is not True:
        chk.add("LIKENESS_CONSENT_REQUIRED", field + "." + consent_key)
    focus = raw.get("focus")
    fx, fy = 0.5, 0.5
    if isinstance(focus, list) and len(focus) == 2 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in focus):
        fx, fy = min(1.0, max(0.0, float(focus[0]))), min(1.0, max(0.0, float(focus[1])))
    return {
        "id": sid, "w": w, "h": h, "alt": alt, "source": source, "credit": credit, "people": people,
        "ai": raw.get("ai_generated") is True, "focus": [round(fx, 3), round(fy, 3)],
        "caption": chk.text(raw.get("caption"), field + ".caption", "image.caption"),
    }


def _project(chk: _Check, raw, idx: int, top_year: int, used: set):
    f = "projects[%d]" % idx
    if not isinstance(raw, dict):
        chk.add("BRIEF_INVALID", f, "object expected")
        return None
    p = {"n": idx + 1}
    p["title"] = chk.text(raw.get("title"), f + ".title", "project.title", required=True)
    for key in ("category", "role", "materials", "dimensions", "location", "client"):
        p[key] = chk.text(raw.get(key), "%s.%s" % (f, key), "project." + key)
    p["description"] = chk.text(raw.get("description"), f + ".description", "project.description", one_line=False)
    p["note"] = chk.text(raw.get("note"), f + ".note", "project.note", one_line=False)
    start = raw.get("year_start", raw.get("year"))
    end = raw.get("year_end", raw.get("year"))
    ys = chk.year(start, f + ".year", top_year)
    ye = chk.year(end, f + ".year_end", top_year) if end != start else ys
    if ys is not None and ye is not None and ye < ys:
        chk.add("DATE_ORDER", f + ".year_end", "%d is before %d" % (ye, ys))
    p["year"] = "" if ys is None else (str(ys) if ye in (None, ys) else "%d\u2013%d" % (ys, ye))
    p["sortYear"] = ye or ys or 0

    rights = raw.get("rights") if isinstance(raw.get("rights"), dict) else {}
    status = clean(rights.get("status")).lower()
    note = chk.text(rights.get("permission_note"), f + ".rights.permission_note", "permission_note")
    if note:
        chk.scanned.pop()  # the note stays in the audit and is never printed on a slide
    if status not in RIGHTS:
        chk.add("RIGHTS_REQUIRED", f + ".rights.status")
    elif status == "under_nda" and (rights.get("nda_cleared") is not True or not note):
        chk.add("NDA_NOT_CLEARED", f + ".rights")
    elif status == "client_work" and not note:
        chk.add("PERMISSION_NOTE_REQUIRED", f + ".rights.permission_note")
    p["rights"] = status if status in RIGHTS else ""
    p["permissionNote"] = note

    images = raw.get("images")
    if images is None:
        images = []
    if not isinstance(images, list) or len(images) > MAX_IMAGES_PER_PROJECT:
        chk.add("BRIEF_INVALID", f + ".images", "a list of at most %d pictures" % MAX_IMAGES_PER_PROJECT)
        images = []
    p["images"] = [im for im in (_image(chk, r, "%s.images[%d]" % (f, i), used) for i, r in enumerate(images)) if im]
    return p


def _scan_claims(chk: _Check, has_recognition: bool) -> None:
    for field, text in chk.scanned:
        low = text.lower()
        for word in CONFIDENTIAL_MARKERS:
            if word in low:
                chk.add("CONFIDENTIAL_MARKER", field, word)
                break
        for word in ABSOLUTE_CLAIMS:
            if word in low:
                chk.add("ABSOLUTE_CLAIM", field, word)
                break
        if not has_recognition and not field.startswith("record.recognition"):
            for word in AWARD_WORDS:
                if word in low:
                    chk.add("UNSUPPORTED_AWARD_CLAIM", field, word)
                    break


def _record(chk: _Check, raw, top_year: int) -> dict:
    out = {"exhibitions": [], "recognition": [], "clients": []}
    if raw is None:
        return out
    if not isinstance(raw, dict):
        chk.add("BRIEF_INVALID", "record", "object expected")
        return out
    for key, place in (("exhibitions", "venue"), ("recognition", "issuer")):
        rows = raw.get(key) or []
        if not isinstance(rows, list) or len(rows) > 6:
            chk.add("BRIEF_INVALID", "record." + key, "a list of at most 6 entries")
            continue
        for i, row in enumerate(rows):
            f = "record.%s[%d]" % (key, i)
            if not isinstance(row, dict):
                chk.add("BRIEF_INVALID", f, "object expected")
                continue
            title = chk.text(row.get("title"), f + ".title", "record.title")
            where = chk.text(row.get(place), "%s.%s" % (f, place), "record.venue")
            if not title or not where or row.get("year") is None:
                chk.add("RECORD_INCOMPLETE", f, "year, title, " + place)
                continue
            year = chk.year(row.get("year"), f + ".year", top_year)
            if year is not None:
                out[key].append({"year": year, "title": title, "where": where})
    clients = raw.get("clients") or []
    if not isinstance(clients, list) or len(clients) > 8:
        chk.add("BRIEF_INVALID", "record.clients", "a list of at most 8 entries")
        clients = []
    for i, row in enumerate(clients):
        f = "record.clients[%d]" % i
        name = chk.text(row.get("name") if isinstance(row, dict) else None, f + ".name", "client.name", required=True)
        if isinstance(row, dict) and name and row.get("named_with_permission") is not True:
            chk.add("CLIENT_NOT_CLEARED", f)
        elif name:
            out["clients"].append(name)
    return out


def validate(payload: dict):
    brief = payload.get("brief") if isinstance(payload.get("brief"), dict) else {}
    lang = clean(payload.get("lang") or brief.get("lang")).lower() or "en"
    lang = lang if lang in VALID_LANGS else "en"
    chk = _Check(lang)
    for key, valid in (("lang", VALID_LANGS), ("mood", VALID_MOODS), ("paper", VALID_PAPERS)):
        given = clean(payload.get(key) or brief.get(key)).lower()
        if given and given not in valid:
            chk.add("BRIEF_INVALID", key, "one of " + ", ".join(valid))
    mood = clean(payload.get("mood") or brief.get("mood")).lower() or DEFAULT_MOOD
    paper = clean(payload.get("paper") or brief.get("paper")).lower() or "grain"
    info = {"lang": lang}
    if not isinstance(payload.get("brief"), dict):
        chk.add("BRIEF_INVALID", "brief", "object expected")
        return None, chk.errors, info

    owner = brief.get("owner") if isinstance(brief.get("owner"), dict) else {}
    pf = brief.get("portfolio") if isinstance(brief.get("portfolio"), dict) else {}
    top_year = chk.year(pf.get("year"), "portfolio.year", 0) or 0
    model = {"lang": lang, "mood": mood if mood in VALID_MOODS else DEFAULT_MOOD, "year": top_year,
             "paper": paper if paper in VALID_PAPERS else "grain"}
    model["owner"] = {
        "name": chk.text(owner.get("name"), "owner.name", "owner.name", required=True),
        "discipline": chk.text(owner.get("discipline"), "owner.discipline", "owner.discipline", required=True),
        "tagline": chk.text(owner.get("tagline"), "owner.tagline", "owner.tagline"),
        "location": chk.text(owner.get("location"), "owner.location", "owner.location"),
    }
    model["label"] = chk.text(pf.get("label"), "portfolio.label", "portfolio.label")

    decl = brief.get("declarations") if isinstance(brief.get("declarations"), dict) else {}
    if decl.get("content_is_accurate") is not True:
        chk.add("DECLARATION_REQUIRED", "declarations.content_is_accurate",
                {"en": "every name, date, client and award is true", "zh": "所有姓名、日期、客户与奖项属实",
                 "ja": "氏名・日付・クライアント・受賞がすべて事実であること", "ko": "이름, 날짜, 클라이언트, 수상이 모두 사실인지"}[lang])
    if decl.get("rights_confirmed") is not True:
        chk.add("DECLARATION_REQUIRED", "declarations.rights_confirmed",
                {"en": "you may show every work and picture", "zh": "你有权展示每件作品和每张图片",
                 "ja": "すべての作品と画像を掲載する権利があること", "ko": "모든 작업과 이미지를 게재할 권리가 있는지"}[lang])

    used: set = set()
    model["cover"] = _image(chk, brief["cover_image"], "cover_image", used) if brief.get("cover_image") else None
    profile = brief.get("profile") if isinstance(brief.get("profile"), dict) else {}
    facts = profile.get("facts") or []
    if not isinstance(facts, list) or len(facts) > 6:
        chk.add("BRIEF_INVALID", "profile.facts", "a list of at most 6 label and value pairs")
        facts = []
    model["profile"] = {
        "statement": chk.text(profile.get("statement"), "profile.statement", "profile.statement", one_line=False),
        "facts": [],
        "portrait": _image(chk, profile["portrait"], "profile.portrait", used, consent_key="consent")
        if profile.get("portrait") else None,
    }
    if profile.get("portrait") and isinstance(profile["portrait"], dict) and profile["portrait"].get("consent") is not True:
        chk.add("LIKENESS_CONSENT_REQUIRED", "profile.portrait.consent")
    for i, row in enumerate(facts):
        row = row if isinstance(row, dict) else {}
        lab = chk.text(row.get("label"), "profile.facts[%d].label" % i, "fact.label", required=True)
        val = chk.text(row.get("value"), "profile.facts[%d].value" % i, "fact.value", required=True)
        if lab and val:
            model["profile"]["facts"].append([lab, val])

    projects = brief.get("projects")
    if not isinstance(projects, list) or not projects:
        chk.add("BRIEF_INVALID", "projects", "a list of 1 to %d works" % MAX_PROJECTS)
        projects = []
    if len(projects) > MAX_PROJECTS:
        chk.add("JOB_TOO_LARGE", "projects", "%d works, at most %d" % (len(projects), MAX_PROJECTS))
        projects = []
    model["projects"] = [p for p in (_project(chk, r, i, top_year, used) for i, r in enumerate(projects)) if p]

    steps = (brief.get("process") or {}).get("steps") if isinstance(brief.get("process"), dict) else None
    model["steps"] = []
    if steps is not None:
        if not isinstance(steps, list) or not 2 <= len(steps) <= 4:
            chk.add("BRIEF_INVALID", "process.steps", "2 to 4 steps")
        else:
            for i, row in enumerate(steps):
                row = row if isinstance(row, dict) else {}
                model["steps"].append([
                    chk.text(row.get("title"), "process.steps[%d].title" % i, "step.title", required=True),
                    chk.text(row.get("text"), "process.steps[%d].text" % i, "step.text", required=True),
                ])
    model["record"] = _record(chk, brief.get("record"), top_year)

    contact = brief.get("contact") if isinstance(brief.get("contact"), dict) else {}
    model["contact"] = {k: chk.text(contact.get(k), "contact." + k, "contact." + k)
                        for k in ("email", "website", "social", "phone", "availability", "closing_line")}
    if not model["contact"]["email"] and not model["contact"]["website"]:
        chk.add("BRIEF_INVALID", "contact", "an email or a website")
    if model["contact"]["email"] and not EMAIL_RE.match(model["contact"]["email"]):
        chk.add("CONTACT_INVALID", "contact.email", "name@example.com")
    site = model["contact"]["website"]
    if site and (" " in site or "." not in site):
        chk.add("CONTACT_INVALID", "contact.website", "example.com/portfolio")
    _scan_claims(chk, bool(model["record"]["recognition"]))
    info["imageCount"] = len(used)
    return (None if chk.errors else model), chk.errors, info
