"""Brief validation: calendar facts, order of times, rights confirmations and wording checks."""

from __future__ import annotations

import re
from datetime import date

from . import i18n
from .lexicon import CATEGORY_NAMES, scan_wording, unsafe_message, unsafe_reason

MAX_SPEAKERS = 4
MAX_AGENDA = 8
MAX_CONDITIONS = 5
LIMITS = {
    "event.series": 40, "event.edition": 24, "event.title": 110, "event.subtitle": 200,
    "event.timezone": 24, "event.venue": 80, "event.address": 110, "event.format": 28,
    "event.language": 28, "organizer.name": 60, "organizer.contact": 80,
    "registration.fee": 44, "registration.capacity": 44, "registration.how": 90,
    "registration.cta": 28, "demo_note": 90,
}
TIME_RE = re.compile(r"([01]?\d|2[0-3]):([0-5]\d)")


class Checker:
    def __init__(self) -> None:
        self.errors = []
        self.warnings = []

    def error(self, code: str, field: str, message: str) -> None:
        self.errors.append({"code": code, "field": field, "message": message})

    def warn(self, code: str, field: str, message: str) -> None:
        self.warnings.append({"code": code, "field": field, "message": message})


def _text(checker: Checker, node, key: str, path: str, limit: int, required: bool = False) -> str:
    raw = node.get(key) if isinstance(node, dict) else None
    if raw is None or raw == "":
        if required:
            checker.error("MISSING_FIELD", path, "Add `%s` to the brief." % path)
        return ""
    if not isinstance(raw, (str, int)) or isinstance(raw, bool):
        checker.error("FIELD_TYPE", path, "`%s` must be text." % path)
        return ""
    value = str(raw).strip()
    if path != "event.title":
        value = re.sub(r"\s+", " ", value)
    reason = unsafe_reason(value)
    if reason:
        checker.error("UNSAFE_TEXT", path, unsafe_message(reason, path))
        return ""
    if len(value) > limit:
        checker.error("FIELD_TOO_LONG", path, "`%s` has %d characters; the layout holds %d. Shorten it - facts are never cut off or abbreviated." % (path, len(value), limit))
        return ""
    return value


def _clock(checker: Checker, value: str, path: str):
    match = TIME_RE.fullmatch(value or "")
    if not match:
        if value:
            checker.error("TIME_FORMAT", path, "Use 24-hour HH:MM for `%s` (got `%s`)." % (path, value))
        return None
    return int(match.group(1)) * 60 + int(match.group(2))


def _day(checker: Checker, value: str, path: str):
    if not value:
        return None
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        checker.error("DATE_FORMAT", path, "Use an ISO date YYYY-MM-DD for `%s` (got `%s`)." % (path, value))
        return None
    try:
        return date(int(value[:4]), int(value[5:7]), int(value[8:10]))
    except ValueError:
        checker.error("DATE_INVALID", path, "`%s` is not a real calendar date." % value)
        return None


def _weekday(checker: Checker, stated: str, day, path: str, date_path: str):
    if not stated or day is None:
        return None
    index = i18n.weekday_index(stated)
    if index is None:
        checker.error("WEEKDAY_UNRECOGNIZED", path, "Could not read the weekday `%s`; write it in full, e.g. Thursday." % stated)
        return None
    if index != day.weekday():
        checker.error("DATE_WEEKDAY_MISMATCH", path, "%s is a %s, but the brief says %s. Fix `%s` or `%s`." % (
            day.isoformat(), i18n.WEEKDAYS["en"][day.weekday()], stated, date_path, path))
        return False
    return True


def _scan(checker: Checker, text: str, path: str, basis: str, flagged: list) -> None:
    for hit in scan_wording(text):
        entry = {"field": path, "category": hit["category"], "match": hit["match"]}
        flagged.append(entry)
        message = "`%s` in `%s` limits who may take part by %s." % (hit["match"], path, CATEGORY_NAMES[hit["category"]])
        if basis:
            checker.warn("EXCLUSIONARY_WORDING_JUSTIFIED", path, message + " Kept because `registration.eligibility_basis` states a reason; confirm it is lawful where you publish.")
        else:
            checker.error("DISCRIMINATORY_WORDING", path, message + " Describe the skill or preparation needed instead, or state the lawful reason in `registration.eligibility_basis`.")


def validate(brief: dict, slots: dict, lang: str) -> dict:
    checker = Checker()
    audit = {"weekday_checks": [], "order_checks": [], "rights": [], "wording_hits": []}
    event = brief.get("event") if isinstance(brief.get("event"), dict) else {}
    organizer = brief.get("organizer") if isinstance(brief.get("organizer"), dict) else {}
    reg = brief.get("registration") if isinstance(brief.get("registration"), dict) else {}
    if not event:
        checker.error("MISSING_FIELD", "event", "Add the `event` object (title, date, times, timezone, venue).")
    if brief.get("auto_publish") or brief.get("auto_post"):
        checker.error("MANUAL_ONLY", "auto_publish", "This kit makes files only; publishing and messaging stay manual.")

    def ev(key, required=False):
        return _text(checker, event, key, "event." + key, LIMITS["event." + key], required)

    data = {
        "series": ev("series"), "edition": ev("edition"), "title": ev("title", True),
        "subtitle": ev("subtitle"), "timezone": ev("timezone"), "venue": ev("venue", True),
        "address": ev("address"), "format": ev("format"), "language": ev("language"),
        "org_name": _text(checker, organizer, "name", "organizer.name", 60, True),
        "org_contact": _text(checker, organizer, "contact", "organizer.contact", 80),
        "fee": _text(checker, reg, "fee", "registration.fee", 44),
        "capacity": _text(checker, reg, "capacity", "registration.capacity", 44),
        "how": _text(checker, reg, "how", "registration.how", 90, True),
        "cta": _text(checker, reg, "cta", "registration.cta", 28),
        "demo_note": _text(checker, brief, "demo_note", "demo_note", 90),
    }
    kind = str(event.get("kind") or "talk").strip().lower()
    if kind not in i18n.KINDS:
        checker.error("KIND_UNKNOWN", "event.kind", "Use one of: %s." % ", ".join(sorted(i18n.KINDS)))
        kind = "talk"
    data["kind"] = kind
    if not data["timezone"]:
        checker.error("MISSING_TIMEZONE", "event.timezone", "State the timezone (for example UTC+8, CET or JST) so the time cannot be misread.")

    # ---- calendar facts
    day = _day(checker, _text(checker, event, "date", "event.date", 10, True), "event.date")
    start_raw = _text(checker, event, "start_time", "event.start_time", 5, True)
    end_raw = _text(checker, event, "end_time", "event.end_time", 5, True)
    start, end = _clock(checker, start_raw, "event.start_time"), _clock(checker, end_raw, "event.end_time")
    stated = _text(checker, event, "weekday", "event.weekday", 16)
    ok = _weekday(checker, stated, day, "event.weekday", "event.date")
    if day is not None:
        audit["weekday_checks"].append({"field": "event.date", "date": day.isoformat(),
                                        "computed": i18n.WEEKDAYS["en"][day.weekday()], "stated": stated or None,
                                        "match": ok})
    overnight = event.get("ends_next_day") is True
    if start is not None and end is not None:
        if (end <= start) != overnight:
            checker.error("TIME_ORDER", "event.end_time", "End time %s is not after start time %s. Fix the times, or set `event.ends_next_day` to true for a session that runs past midnight." % (end_raw, start_raw))
        audit["order_checks"].append({"check": "start before end", "start": start_raw, "end": end_raw,
                                      "ends_next_day": overnight})
    span_end = (end + 1440) if (overnight and end is not None) else end

    dl_day = _day(checker, _text(checker, reg, "deadline_date", "registration.deadline_date", 10, True),
                  "registration.deadline_date")
    dl_time_raw = _text(checker, reg, "deadline_time", "registration.deadline_time", 5)
    dl_time = _clock(checker, dl_time_raw, "registration.deadline_time")
    dl_stated = _text(checker, reg, "deadline_weekday", "registration.deadline_weekday", 16)
    ok = _weekday(checker, dl_stated, dl_day, "registration.deadline_weekday", "registration.deadline_date")
    if dl_day is not None:
        audit["weekday_checks"].append({"field": "registration.deadline_date", "date": dl_day.isoformat(),
                                        "computed": i18n.WEEKDAYS["en"][dl_day.weekday()],
                                        "stated": dl_stated or None, "match": ok})
    if day is not None and dl_day is not None:
        late = dl_day > day or (dl_day == day and dl_time is not None and start is not None and dl_time > start)
        if late:
            checker.error("DEADLINE_AFTER_EVENT", "registration.deadline_date", "Registration closes (%s) after the event starts (%s). Check both dates." % (dl_day.isoformat(), day.isoformat()))
        audit["order_checks"].append({"check": "deadline not after start", "deadline": dl_day.isoformat(),
                                      "event": day.isoformat(), "pass": not late})
    data.update({"day": day, "start": start_raw, "end": end_raw, "overnight": overnight,
                 "dl_day": dl_day, "dl_time": dl_time_raw})

    basis = _text(checker, reg, "eligibility_basis", "registration.eligibility_basis", 200)
    from .guards_lists import collect_lists
    collect_lists(checker, brief, slots, data, audit, start, span_end)

    # ---- wording scan over everything that is printed
    scan_targets = [("event.title", data["title"]), ("event.subtitle", data["subtitle"]),
                    ("registration.how", data["how"]), ("registration.fee", data["fee"]),
                    ("registration.capacity", data["capacity"])]
    scan_targets += [("registration.conditions[%d]" % n, c) for n, c in enumerate(data.get("conditions", []))]
    for n, sp in enumerate(data.get("speakers", [])):
        scan_targets += [("speakers[%d].bio" % n, sp["bio"]), ("speakers[%d].topic" % n, sp["topic"])]
    for n, row in enumerate(data.get("agenda", [])):
        scan_targets.append(("agenda[%d].title" % n, row["title"]))
    for path, text in scan_targets:
        _scan(checker, text, path, basis, audit["wording_hits"])
    audit["eligibility_basis"] = basis or None

    confirmed = brief.get("confirmations") if isinstance(brief.get("confirmations"), dict) else {}
    if confirmed.get("details_verified") is not True:
        checker.error("DETAILS_NOT_CONFIRMED", "confirmations.details_verified", "Check the date, time, venue and sign-up conditions with the organiser, then set `confirmations.details_verified` to true.")
    return {"ok": not checker.errors, "errors": checker.errors, "warnings": checker.warnings,
            "audit": audit, "data": data}
