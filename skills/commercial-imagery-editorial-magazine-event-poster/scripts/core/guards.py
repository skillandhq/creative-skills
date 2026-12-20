"""Brief validation and hard guards for the event poster kit (IMG-172).

Checks facts before anything is laid out: calendar date and weekday, time order, timezone,
registration deadline, programme order, times and dates quoted in free copy, image and logo
rights, exclusionary wording, manual posting only, and layout capacity.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
import re
import unicodedata

from . import i18n

TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
COPY_TIME_RE = re.compile(r"(?<![\d:.])([01]?\d|2[0-3])[:\uff1a]([0-5]\d)(?![\d:])")
COPY_ISO_RE = re.compile(r"(?<!\d)(\d{4})-(\d{1,2})-(\d{1,2})(?!\d)")
COPY_CJK_DATE_RE = re.compile(r"(?<!\d)(\d{1,2})\s*[\u6708\uc6d4]\s*(\d{1,2})\s*[\u65e5\uc77c]")
MONTH_ABBR = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_MONTH_ALT = "(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\\.?"
COPY_EN_DMY_RE = re.compile(r"(?<!\d)(\d{1,2})(?:st|nd|rd|th)?\s+" + _MONTH_ALT + r"(?![a-z])")
COPY_EN_MDY_RE = re.compile(r"(?<![A-Za-z])" + _MONTH_ALT + r"\s+(\d{1,2})(?:st|nd|rd|th)?(?![\d:])")
SCHEME_RE = re.compile(r"^[a-z][a-z0-9+.-]*://", re.I)

EXCLUSION_PATTERNS = (
    r"\b(?:men|males?|women|females?|boys|girls)\s+only\b",
    r"\bno\s+(?:foreigners|immigrants|women|men|disabled|elderly|seniors|wheelchairs?)\b",
    r"\bnative\s+(?:english\s+)?speakers?\s+only\b",
    r"\b(?:whites?|blacks?|asians?|locals?|citizens)\s+only\b",
    r"\byoung\s+(?:people|applicants|candidates)\s+only\b",
    r"\bunder\s+\d{2}\s+only\b",
    r"\bable[- ]bodied\b",
    r"\b(?:unmarried|singles)\s+only\b",
    r"\bgood[- ]looking\b",
    r"(?:\u4ec5|\u53ea)?\u9650(?:\u7537|\u5973)(?:\u6027|\u58eb|\u751f)",
    r"\u4e0d(?:\u62db|\u6536|\u8981|\u63a5\u53d7)(?:\u5916\u5730\u4eba|\u5973\u6027|\u7537\u6027|\u6b8b\u75be\u4eba|\u5916\u56fd\u4eba|\u5c11\u6570\u6c11\u65cf)",
    r"\u9650\s*\d{2}\s*(?:\u5468)?\u5c81\u4ee5\u4e0b",
    r"\d{2}\s*\u5c81\u4ee5\u4e0a(?:\u52ff\u6270|\u514d\u8c08|\u4e0d\u8981)",
    r"\u5f62\u8c61\u6c14\u8d28\u4f73|\u4e94\u5b98\u7aef\u6b63|\u5df2\u5a5a\u5df2\u80b2|\u672a\u5a5a\u4f18\u5148|\u8c22\u7edd\u5916\u5730|\u9650\u672c\u5730\u6237\u53e3",
    r"(?:\u7537\u6027|\u5973\u6027|\u65e5\u672c\u4eba|\u72ec\u8eab)(?:\u306e\u307f|\u9650\u5b9a)",
    r"\u5916\u56fd\u4eba(?:\u4e0d\u53ef|\u304a\u65ad\u308a)|\u5bb9\u59ff\u7aef\u9e97|\u82e5\u3044\u65b9\u306e\u307f|\u969c\u5bb3\u8005\u4e0d\u53ef",
    r"\d{2}\s*\u6b73\u4ee5\u4e0b\u9650\u5b9a",
    r"(?:\ub0a8\uc131|\uc5ec\uc131|\ub0a8\uc790|\uc5ec\uc790|\ub0b4\uad6d\uc778|\ubbf8\ud63c)\s*\ub9cc(?![\uac00-\ud7a3])",
    r"(?:\uc678\uad6d\uc778|\uc7a5\uc560\uc778)\s*(?:\ubd88\uac00|\uc0ac\uc808)|\uc6a9\ubaa8\s*\ub2e8\uc815",
    r"\d{2}\s*\uc138\s*\uc774\ud558\ub9cc",
)
EXCLUSION_RES = tuple(re.compile(p, re.I) for p in EXCLUSION_PATTERNS)

LIMITS = {
    "event.title": 36, "event.subtitle": 96, "event.kicker": 72, "event.edition": 18, "event.intro": 300,
    "event.quote.text": 190, "event.quote.attribution": 48, "event.timezone": 12, "event.admission": 60,
    "event.venue.name": 48, "event.venue.address": 84, "organizer.name": 44,
    "registration.condition": 84, "registration.link": 52, "hero.credit": 64,
}
SPEAKER_LIMITS = {"name": 30, "role": 64, "topic": 84, "bio": 260}
SCHEDULE_LIMITS = {"title": 52, "detail": 96, "speaker": 30}
MAX_SPEAKERS = 4
MAX_SCHEDULE = 8


def units(text: str) -> int:
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in text)


def clean(value) -> str:
    if value is None or isinstance(value, (dict, list, bool)):
        return ""
    text = unicodedata.normalize("NFC", str(value))
    text = "".join(ch if ch.isprintable() else " " for ch in text)
    return re.sub(r"\s+", " ", text).strip()


def _initials(name: str) -> str:
    words = [w for w in re.split(r"[\s\u00b7\u30fb.]+", name) if w]
    if not words:
        return "?"
    first = words[0][0]
    if unicodedata.east_asian_width(first) in ("W", "F"):
        return first
    if len(words) == 1:
        return first.upper()
    return (first + words[-1][0]).upper()


class _Check:
    def __init__(self, lang: str, strict: bool):
        self.lang = lang
        self.strict = strict
        self.errors: list = []
        self.warnings: list = []

    def error(self, code: str, field: str, **values) -> None:
        self.errors.append({"code": code, "field": field, "severity": "error",
                            "message": i18n.message(code, self.lang, field=field, **values)})

    def warn(self, code: str, field: str, **values) -> None:
        self.warnings.append({"code": code, "field": field, "severity": "warning",
                              "message": i18n.message(code, self.lang, field=field, **values)})

    def text(self, value, field: str, required: bool = False, limit_key: str = "", limit: int = 0) -> str:
        text = clean(value)
        if not text:
            if required:
                self.error("MISSING_FIELD", field)
            return ""
        cap = limit or LIMITS.get(limit_key or field, 0)
        if cap and units(text) > cap:
            self.error("TEXT_TOO_LONG", field, size=units(text), limit=cap)
        return text

    def when(self, value, field: str, required: bool = False) -> str:
        text = clean(value)
        if not text:
            if required:
                self.error("MISSING_FIELD", field)
            return ""
        if not TIME_RE.match(text):
            self.error("BAD_TIME", field, value=text[:20])
            return ""
        return text

    def day(self, value, field: str, required: bool = False):
        text = clean(value)
        if not text:
            if required:
                self.error("MISSING_FIELD", field)
            return None
        match = DATE_RE.match(text)
        parsed = None
        if match:
            try:
                parsed = date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
            except ValueError:
                parsed = None
        if parsed is None:
            self.error("BAD_DATE", field, value=text[:20])
        return parsed

    def flag(self, node: dict, key: str, field: str) -> bool:
        value = node.get(key) if isinstance(node, dict) else None
        if value is None:
            return False
        if type(value) is not bool:
            self.error("BOOLEAN_REQUIRED", field)
            return False
        return value


def _minutes(hhmm: str) -> int:
    return int(hhmm[:2]) * 60 + int(hhmm[3:5])


def _copy_dates(text: str) -> list:
    found = []
    for match in COPY_ISO_RE.finditer(text):
        found.append((int(match.group(2)), int(match.group(3)), match.group(0)))
    for match in COPY_CJK_DATE_RE.finditer(text):
        found.append((int(match.group(1)), int(match.group(2)), match.group(0)))
    for match in COPY_EN_DMY_RE.finditer(text):
        found.append((MONTH_ABBR.index(match.group(2)) + 1, int(match.group(1)), match.group(0)))
    for match in COPY_EN_MDY_RE.finditer(text):
        found.append((MONTH_ABBR.index(match.group(1)) + 1, int(match.group(2)), match.group(0)))
    return [item for item in found if 1 <= item[0] <= 12 and 1 <= item[1] <= 31]


def validate(brief: dict, lang: str, compliance_mode: str, slots: dict, auto_publish: bool) -> dict:
    """Return {"ok", "errors", "warnings", "data", "audit"}; `data` holds only checked facts."""
    chk = _Check(lang, compliance_mode != "warn")
    event = brief.get("event") if isinstance(brief.get("event"), dict) else {}
    venue = event.get("venue") if isinstance(event.get("venue"), dict) else {}
    quote = event.get("quote") if isinstance(event.get("quote"), dict) else {}
    organizer = brief.get("organizer") if isinstance(brief.get("organizer"), dict) else {}
    reg = brief.get("registration") if isinstance(brief.get("registration"), dict) else {}
    hero = brief.get("hero") if isinstance(brief.get("hero"), dict) else {}
    confirm = brief.get("confirmations") if isinstance(brief.get("confirmations"), dict) else {}
    labels = brief.get("labels") if isinstance(brief.get("labels"), dict) else {}

    if auto_publish or brief.get("auto_publish") or event.get("auto_publish"):
        chk.error("MANUAL_ONLY", "auto_publish")

    title = chk.text(event.get("title"), "event.title", required=True)
    subtitle = chk.text(event.get("subtitle"), "event.subtitle")
    kicker = chk.text(event.get("kicker"), "event.kicker")
    edition = chk.text(event.get("edition"), "event.edition")
    intro = chk.text(event.get("intro"), "event.intro")
    quote_text = chk.text(quote.get("text"), "event.quote.text")
    quote_by = chk.text(quote.get("attribution"), "event.quote.attribution")
    org_name = chk.text(organizer.get("name"), "organizer.name", required=True)
    venue_name = chk.text(venue.get("name"), "event.venue.name", required=True)
    address = chk.text(venue.get("address"), "event.venue.address")
    admission = chk.text(event.get("admission"), "event.admission")
    timezone = chk.text(event.get("timezone"), "event.timezone")
    if not timezone:
        chk.error("MISSING_TIMEZONE", "event.timezone")
    emphasis = clean(event.get("title_emphasis"))
    raw_lines = event.get("title_lines")
    title_lines = [clean(x) for x in raw_lines if clean(x)] if isinstance(raw_lines, list) else []
    if len(title_lines) > 3:
        chk.error("TOO_MANY_ITEMS", "event.title_lines", size=len(title_lines), limit=3)
    if title_lines and units("".join(title_lines)) > LIMITS["event.title"]:
        chk.error("TEXT_TOO_LONG", "event.title_lines", size=units("".join(title_lines)), limit=LIMITS["event.title"])

    day = chk.day(event.get("date"), "event.date", required=True)
    start = chk.when(event.get("start_time"), "event.start_time", required=True)
    end = chk.when(event.get("end_time"), "event.end_time")
    doors = chk.when(event.get("doors_time"), "event.doors_time")
    overnight = chk.flag(event, "ends_next_day", "event.ends_next_day")
    date_style = "mdy" if clean(event.get("date_style")).lower() == "mdy" else "dmy"
    time_format = "12h" if clean(event.get("time_format")).lower() == "12h" else "24h"

    if start and end:
        if overnight != (_minutes(end) <= _minutes(start)):
            chk.error("TIME_ORDER", "event.end_time", start=start, end=end)
    if start and doors and _minutes(doors) > _minutes(start):
        chk.error("DOORS_AFTER_START", "event.doors_time", doors=doors, start=start)

    given_weekday = clean(event.get("weekday"))
    if day and given_weekday:
        index = i18n.WEEKDAY_ALIASES.get(given_weekday.lower())
        if index is None or index != day.weekday():
            chk.error("WEEKDAY_MISMATCH", "event.weekday", given=given_weekday[:16], date=day.isoformat(),
                      actual=i18n.weekday_name(day, lang))

    # Registration deadline
    reg_data = None
    dl_day = chk.day(reg.get("deadline_date"), "registration.deadline_date")
    dl_time = chk.when(reg.get("deadline_time"), "registration.deadline_time")
    condition = chk.text(reg.get("condition"), "registration.condition")
    link_raw = clean(reg.get("link"))
    link = SCHEME_RE.sub("", link_raw).rstrip("/")
    if link_raw and link != link_raw:
        chk.warn("LINK_SCHEME_STRIPPED", "registration.link", value=link[:60])
    if link and units(link) > LIMITS["registration.link"]:
        chk.error("TEXT_TOO_LONG", "registration.link", size=units(link), limit=LIMITS["registration.link"])
    if dl_day and day and start:
        dl_dt = datetime(dl_day.year, dl_day.month, dl_day.day) + timedelta(minutes=_minutes(dl_time or "23:59"))
        ev_dt = datetime(day.year, day.month, day.day) + timedelta(minutes=_minutes(start))
        if dl_dt > ev_dt:
            chk.error("DEADLINE_AFTER_EVENT", "registration.deadline_date",
                      deadline=("%s %s" % (dl_day.isoformat(), dl_time)).strip(),
                      start="%s %s" % (day.isoformat(), start))
    if dl_day and day:
        gap = (day - dl_day).days
        reg_data = {
            "iso": dl_day.isoformat(), "time": dl_time,
            "date_long": i18n.date_long(dl_day, lang, date_style),
            "date_short": i18n.date_short(dl_day, lang, date_style),
            "day_num": "%d" % dl_day.day, "month": i18n.month_name(dl_day, lang),
            "weekday": i18n.weekday_name(dl_day, lang),
            "clock": i18n.clock(dl_time, lang, time_format) if dl_time else "",
            "time_text": ("%s %s" % (i18n.clock(dl_time, lang, time_format), timezone)).strip() if dl_time else "",
            "gap_days": gap, "gap_text": i18n.days_before(gap, lang),
        }
    elif not chk.errors or not any(e["field"].startswith("registration.deadline") for e in chk.errors):
        if not dl_day:
            chk.warn("NO_REGISTRATION", "registration.deadline_date")

    # Speakers (monograms only)
    speakers = []
    raw_speakers = brief.get("speakers") if isinstance(brief.get("speakers"), list) else []
    if len(raw_speakers) > MAX_SPEAKERS:
        chk.error("TOO_MANY_ITEMS", "speakers", size=len(raw_speakers), limit=MAX_SPEAKERS)
    for n, item in enumerate(raw_speakers[:MAX_SPEAKERS]):
        if not isinstance(item, dict):
            continue
        root = "speakers[%d]" % n
        name = chk.text(item.get("name"), root + ".name", required=True, limit=SPEAKER_LIMITS["name"])
        for key in ("portrait", "photo", "headshot", "image", "avatar"):
            if item.get(key):
                chk.warn("SPEAKER_PORTRAIT_IGNORED", "%s.%s" % (root, key))
        initials = clean(item.get("initials"))[:3] or _initials(name)
        speakers.append({
            "name": name,
            "role": chk.text(item.get("role"), root + ".role", limit=SPEAKER_LIMITS["role"]),
            "topic": chk.text(item.get("topic"), root + ".topic", limit=SPEAKER_LIMITS["topic"]),
            "bio": chk.text(item.get("bio"), root + ".bio", limit=SPEAKER_LIMITS["bio"]),
            "initials": initials,
        })

    # Programme
    schedule = []
    raw_schedule = brief.get("schedule") if isinstance(brief.get("schedule"), list) else []
    if len(raw_schedule) > MAX_SCHEDULE:
        chk.error("TOO_MANY_ITEMS", "schedule", size=len(raw_schedule), limit=MAX_SCHEDULE)
    window_lo = _minutes(doors or start) if start else None
    window_hi = None
    if start and end:
        window_hi = _minutes(end) + (1440 if overnight else 0)
    previous = None
    for n, item in enumerate(raw_schedule[:MAX_SCHEDULE]):
        if not isinstance(item, dict):
            continue
        root = "schedule[%d]" % n
        moment = chk.when(item.get("time"), root + ".time", required=True)
        row = {
            "time": moment,
            "title": chk.text(item.get("title"), root + ".title", required=True, limit=SCHEDULE_LIMITS["title"]),
            "detail": chk.text(item.get("detail"), root + ".detail", limit=SCHEDULE_LIMITS["detail"]),
            "speaker": chk.text(item.get("speaker"), root + ".speaker", limit=SCHEDULE_LIMITS["speaker"]),
        }
        if moment and window_lo is not None:
            minute = _minutes(moment)
            if overnight and minute < window_lo:
                minute += 1440
            if previous is not None and minute < previous:
                chk.error("SCHEDULE_ORDER", root + ".time", index=n + 1, time=moment)
            elif minute < window_lo or (window_hi is not None and minute > window_hi):
                chk.error("SCHEDULE_OUTSIDE_WINDOW", root + ".time", index=n + 1, time=moment,
                          window="%s\u2013%s" % (doors or start, end or "?"))
            previous = minute if previous is None else max(previous, minute)
        schedule.append(row)

    # Rights
    has_hero = bool(slots.get("hero"))
    has_logo = bool(slots.get("logo"))
    hero_ok = chk.flag(hero, "rights_confirmed", "hero.rights_confirmed")
    logo_ok = chk.flag(organizer, "logo_rights_confirmed", "organizer.logo_rights_confirmed")
    if has_hero and not hero_ok:
        chk.error("HERO_RIGHTS_UNCONFIRMED", "hero.rights_confirmed")
    if has_logo and not logo_ok:
        chk.error("LOGO_RIGHTS_UNCONFIRMED", "organizer.logo_rights_confirmed")
    credit = chk.text(hero.get("credit"), "hero.credit") if has_hero else ""
    if not has_hero:
        chk.warn("NO_HERO_TYPOGRAPHIC", "hero")
    hero_w, hero_h = int(slots.get("hero_width") or 0), int(slots.get("hero_height") or 0)
    if has_hero and hero_w and hero_h and max(hero_w, hero_h) < 2400:
        chk.warn("HERO_LOW_RES_FOR_PRINT", "hero", w=hero_w, h=hero_h)

    if not chk.flag(confirm, "facts_verified", "confirmations.facts_verified"):
        if not any(e["field"] == "confirmations.facts_verified" for e in chk.errors):
            chk.error("FACTS_UNVERIFIED", "confirmations.facts_verified")

    # Free copy must not contradict the facts or exclude people
    copy_fields = [("event.title", title), ("event.subtitle", subtitle), ("event.kicker", kicker),
                   ("event.intro", intro), ("event.quote.text", quote_text), ("event.admission", admission),
                   ("registration.condition", condition)]
    for n, sp in enumerate(speakers):
        copy_fields += [("speakers[%d].role" % n, sp["role"]), ("speakers[%d].topic" % n, sp["topic"]),
                        ("speakers[%d].bio" % n, sp["bio"])]
    for n, row in enumerate(schedule):
        copy_fields += [("schedule[%d].title" % n, row["title"]), ("schedule[%d].detail" % n, row["detail"])]
    known_times = sorted({t for t in [start, end, doors, dl_time] + [r["time"] for r in schedule] if t})
    known_days = [d for d in (day, dl_day) if d]
    known_pairs = {(d.month, d.day) for d in known_days}
    exclusion_hits = 0
    for field, text in copy_fields:
        if not text:
            continue
        probe = unicodedata.normalize("NFKC", text)
        for match in COPY_TIME_RE.finditer(probe):
            value = "%02d:%s" % (int(match.group(1)), match.group(2))
            if known_times and value not in known_times:
                chk.error("COPY_TIME_CONFLICT", field, value=match.group(0), known=", ".join(known_times))
        for month, dom, shown in _copy_dates(probe):
            if known_pairs and (month, dom) not in known_pairs:
                chk.error("COPY_DATE_CONFLICT", field, value=shown,
                          known=", ".join(d.isoformat() for d in known_days))
        for pattern in EXCLUSION_RES:
            hit = pattern.search(probe)
            if hit:
                exclusion_hits += 1
                if chk.strict:
                    chk.error("DISCRIMINATORY_TERM", field, value=hit.group(0))
                else:
                    chk.warn("DISCRIMINATORY_TERM", field, value=hit.group(0))
                break

    audit = {
        "status": "BLOCKED" if chk.errors else "PASS",
        "compliance_mode": "strict" if chk.strict else "warn",
        "checks": {
            "calendar_date_valid": day is not None,
            "weekday_computed": i18n.weekday_name(day, "en") if day else None,
            "time_order_ok": not any(e["code"] in ("TIME_ORDER", "DOORS_AFTER_START", "BAD_TIME") for e in chk.errors),
            "timezone_stated": bool(timezone),
            "deadline_before_event": not any(e["code"] == "DEADLINE_AFTER_EVENT" for e in chk.errors),
            "programme_in_order": not any(e["code"].startswith("SCHEDULE_") for e in chk.errors),
            "copy_matches_facts": not any(e["code"].startswith("COPY_") for e in chk.errors),
            "exclusionary_terms_found": exclusion_hits,
            "hero_rights_confirmed": bool(hero_ok) if has_hero else None,
            "logo_rights_confirmed": bool(logo_ok) if has_logo else None,
            "speaker_portraits_used": 0,
            "facts_verified_by_organiser": confirm.get("facts_verified") is True,
            "manual_posting_only": True,
        },
        "known_times": known_times,
    }
    if chk.errors:
        return {"ok": False, "errors": chk.errors, "warnings": chk.warnings, "data": None, "audit": audit}

    time_text = i18n.time_range(start, end, lang, time_format)
    data = {
        "title": title, "title_lines": title_lines, "emphasis": emphasis, "subtitle": subtitle,
        "kicker": kicker, "edition": edition, "intro": intro, "quote_text": quote_text, "quote_by": quote_by,
        "organizer": org_name, "venue_name": venue_name, "address": address, "admission": admission,
        "timezone": timezone, "date_iso": day.isoformat(),
        "date_long": i18n.date_long(day, lang, date_style), "date_short": i18n.date_short(day, lang, date_style),
        "date_mast": i18n.date_mast(day, lang, date_style), "weekday": i18n.weekday_name(day, lang),
        "time_range": time_text, "time_text": "%s %s" % (time_text, timezone),
        "start_text": "%s %s" % (i18n.clock(start, lang, time_format), timezone),
        "doors_text": i18n.clock(doors, lang, time_format) if doors else "",
        "registration": reg_data, "condition": condition, "link": link,
        "speakers": speakers,
        "schedule": [dict(row, time_text=i18n.clock(row["time"], lang, time_format)) for row in schedule],
        "credit": credit, "has_hero": has_hero, "has_logo": has_logo,
        "focus_x": _percent(hero.get("focus_x"), 50), "focus_y": _percent(hero.get("focus_y"), 50),
        "labels": {k: clean(v) for k, v in labels.items() if isinstance(k, str) and clean(v)},
    }
    return {"ok": True, "errors": [], "warnings": chk.warnings, "data": data, "audit": audit}


def _percent(value, default: int) -> int:
    if type(value) in (int, float) and 0 <= value <= 100:
        return int(round(value))
    return default
