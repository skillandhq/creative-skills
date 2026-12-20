"""List-shaped parts of the brief: speakers, agenda rows, sign-up conditions, partners and rights."""

from __future__ import annotations

import re

from .lexicon import unsafe_message, unsafe_reason

TIME_RE = re.compile(r"([01]?\d|2[0-3]):([0-5]\d)")


def _line(checker, raw, path: str, limit: int, required: bool = False) -> str:
    if raw is None or raw == "":
        if required:
            checker.error("MISSING_FIELD", path, "Add `%s` to the brief." % path)
        return ""
    if not isinstance(raw, (str, int)) or isinstance(raw, bool):
        checker.error("FIELD_TYPE", path, "`%s` must be text." % path)
        return ""
    value = re.sub(r"\s+", " ", str(raw).strip())
    reason = unsafe_reason(value)
    if reason:
        checker.error("UNSAFE_TEXT", path, unsafe_message(reason, path))
        return ""
    if len(value) > limit:
        checker.error("FIELD_TOO_LONG", path, "`%s` has %d characters; the layout holds %d. Shorten it - facts are never cut off or abbreviated." % (path, len(value), limit))
        return ""
    return value


def _items(checker, brief_node, key: str, path: str, most: int) -> list:
    raw = brief_node.get(key) if isinstance(brief_node, dict) else None
    if raw is None:
        return []
    if not isinstance(raw, list):
        checker.error("FIELD_TYPE", path, "`%s` must be a list." % path)
        return []
    if len(raw) > most:
        checker.error("JOB_TOO_LARGE", path, "`%s` has %d entries; one run holds %d. Split the event into two runs or trim the list." % (path, len(raw), most))
        return []
    return raw


def _minutes(value: str):
    match = TIME_RE.fullmatch(value or "")
    return int(match.group(1)) * 60 + int(match.group(2)) if match else None


def collect_lists(checker, brief, slots, data, audit, start, span_end) -> None:
    from .guards import MAX_AGENDA, MAX_CONDITIONS, MAX_SPEAKERS

    reg = brief.get("registration") if isinstance(brief.get("registration"), dict) else {}
    organizer = brief.get("organizer") if isinstance(brief.get("organizer"), dict) else {}
    portrait_slots = slots.get("portraits") if isinstance(slots.get("portraits"), list) else []

    # ---- speakers and portrait rights
    speakers = []
    raw_speakers = _items(checker, brief, "speakers", "speakers", MAX_SPEAKERS)
    if not raw_speakers and not any(e["field"] == "speakers" for e in checker.errors):
        checker.error("MISSING_FIELD", "speakers", "Add at least one speaker with a name.")
    for n, item in enumerate(raw_speakers):
        base = "speakers[%d]" % n
        if not isinstance(item, dict):
            checker.error("FIELD_TYPE", base, "Each speaker must be an object.")
            continue
        speaker = {
            "name": _line(checker, item.get("name"), base + ".name", 48, True),
            "role": _line(checker, item.get("role"), base + ".role", 70),
            "org": _line(checker, item.get("org"), base + ".org", 60),
            "bio": _line(checker, item.get("bio"), base + ".bio", 300),
            "topic": _line(checker, item.get("topic"), base + ".topic", 130),
            "portrait": bool(portrait_slots[n]) if n < len(portrait_slots) else False,
        }
        if speaker["portrait"]:
            owner = _line(checker, item.get("portrait_owner"), base + ".portrait_owner", 90)
            granted = item.get("portrait_authorized") is True and bool(owner)
            if not granted:
                checker.error("PORTRAIT_UNAUTHORIZED", base + ".portrait_authorized", "A portrait file was supplied for %s. Set `portrait_authorized` to true and name the rights holder in `portrait_owner` once you have written consent, or remove the file to use the drawn placeholder." % (speaker["name"] or base))
            audit["rights"].append({"asset": "portrait", "subject": speaker["name"], "confirmed": granted,
                                    "owner": owner or None})
        speakers.append(speaker)
    data["speakers"] = speakers

    # ---- organiser logo and partner names
    data["logo"] = bool(slots.get("logo"))
    if data["logo"]:
        granted = organizer.get("logo_authorized") is True
        if not granted:
            checker.error("LOGO_UNAUTHORIZED", "organizer.logo_authorized", "A logo file was supplied. Set `organizer.logo_authorized` to true once the mark's owner has agreed to this use, or remove the file.")
        audit["rights"].append({"asset": "logo", "subject": data.get("org_name", ""), "confirmed": granted, "owner": None})
    partners = [_line(checker, p, "partners[%d]" % n, 40) for n, p in enumerate(_items(checker, brief, "partners", "partners", 4))]
    partners = [p for p in partners if p]
    if partners:
        granted = brief.get("partners_authorized") is True
        if not granted:
            checker.error("PARTNER_UNAUTHORIZED", "partners_authorized", "Partner names appear on the poster. Set `partners_authorized` to true once each named organisation has agreed, or remove `partners`.")
        audit["rights"].append({"asset": "partner names", "subject": ", ".join(partners), "confirmed": granted, "owner": None})
    data["partners"] = partners

    # ---- sign-up conditions (printed verbatim)
    data["conditions"] = [c for c in (_line(checker, c, "registration.conditions[%d]" % n, 100)
                                      for n, c in enumerate(_items(checker, reg, "conditions", "registration.conditions", MAX_CONDITIONS))) if c]

    # ---- agenda order
    agenda = []
    previous = None
    for n, item in enumerate(_items(checker, brief, "agenda", "agenda", MAX_AGENDA)):
        base = "agenda[%d]" % n
        if not isinstance(item, dict):
            checker.error("FIELD_TYPE", base, "Each agenda row must be an object.")
            continue
        row = {"start": _line(checker, item.get("start"), base + ".start", 5, True),
               "end": _line(checker, item.get("end"), base + ".end", 5),
               "title": _line(checker, item.get("title"), base + ".title", 80, True),
               "speaker": _line(checker, item.get("speaker"), base + ".speaker", 48)}
        begin, finish = _minutes(row["start"]), _minutes(row["end"])
        if row["start"] and begin is None:
            checker.error("TIME_FORMAT", base + ".start", "Use 24-hour HH:MM (got `%s`)." % row["start"])
        if row["end"] and finish is None:
            checker.error("TIME_FORMAT", base + ".end", "Use 24-hour HH:MM (got `%s`)." % row["end"])
        if begin is not None and start is not None and span_end is not None:
            if begin < start and span_end > 1440:
                begin += 1440
            if finish is not None and finish < begin:
                finish += 1440 if span_end > 1440 else 0
            if begin < start or begin >= span_end or (finish is not None and finish > span_end):
                checker.error("AGENDA_OUTSIDE_EVENT", base, "Agenda row %d (%s) falls outside the event hours %s-%s." % (n + 1, row["start"], data.get("start"), data.get("end")))
            elif finish is not None and finish <= begin:
                checker.error("AGENDA_ORDER", base + ".end", "Agenda row %d ends (%s) before it starts (%s)." % (n + 1, row["end"], row["start"]))
            elif previous is not None and begin < previous:
                checker.error("AGENDA_ORDER", base + ".start", "Agenda row %d starts at %s, before the previous row has finished. List rows in running order." % (n + 1, row["start"]))
            previous = finish if finish is not None else begin
        agenda.append(row)
    data["agenda"] = agenda
    audit["order_checks"].append({"check": "agenda rows in running order inside event hours", "rows": len(agenda),
                                  "pass": not any(e["code"].startswith("AGENDA") for e in checker.errors)})
