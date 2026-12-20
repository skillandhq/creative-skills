"""Brief checks for the proposal deck: required fields, text budgets, dates, sources, promise
wording, client-logo permission and the confirmation that prices and scope are the sender's own.
Returns a normalised model; problems are collected, never raised.
"""

from __future__ import annotations

import re
import unicodedata

from .i18n import parse_date
from .messages import error, warning
from .pricing import compute_quote

_SPACE = re.compile(r"[ \t\r\n\u3000]+")
_CONTROL = re.compile(r"[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f\u200b-\u200f\u2028-\u202e\u2060\ufeff]")
PROMISE_TERMS = (
    ("en", re.compile(r"\b(guarantee[ds]?|we promise|risk[- ]free|no risk|will definitely|assured results?)\b", re.I)),
    ("zh", re.compile(r"保证|承诺|包过|零风险|稳赚|一定能|绝对")),
    ("ja", re.compile(r"保証|確約|必ず|絶対に")),
    ("ko", re.compile(r"보장|확약|반드시|무조건")),
)


def units(text: str) -> int:
    """Layout length: wide (CJK) characters count as 2, everything else as 1."""
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in text)


class Checker:
    def __init__(self, lang: str) -> None:
        self.lang = lang
        self.errors: list = []
        self.warnings: list = []
        self.texts: list = []

    def text(self, raw, field: str, limit: int, required: bool = False) -> str:
        if raw is None or raw == "":
            if required:
                self.errors.append(error("FIELD_REQUIRED", field, self.lang))
            return ""
        if not isinstance(raw, (str, int)) or type(raw) is bool:
            self.errors.append(error("FIELD_TYPE", field, self.lang, want="text"))
            return ""
        value = _SPACE.sub(" ", _CONTROL.sub("", str(raw))).strip()
        if not value:
            if required:
                self.errors.append(error("FIELD_REQUIRED", field, self.lang))
            return ""
        have = units(value)
        if have > limit:
            self.errors.append(error("TEXT_TOO_LONG", field, self.lang, have=have, limit=limit))
        self.texts.append((field, value))
        return value

    def items(self, raw, field: str, low: int, high: int) -> list:
        if raw is None and low == 0:
            return []
        if not isinstance(raw, list) or not low <= len(raw) <= high:
            have = len(raw) if isinstance(raw, list) else 0
            self.errors.append(error("LIST_SIZE", field, self.lang, min=low, max=high, have=have))
            return list(raw[:high]) if isinstance(raw, list) else []
        return list(raw)

    def date(self, raw, field: str, required: bool = True):
        if raw is None or raw == "":
            if required:
                self.errors.append(error("FIELD_REQUIRED", field, self.lang))
            return None
        value = parse_date(raw)
        if value is None:
            self.errors.append(error("DATE_INVALID", field, self.lang))
        return value

    def order(self, later, field: str, earlier, other: str) -> None:
        if later is not None and earlier is not None and later < earlier:
            self.errors.append(error("DATE_ORDER", field, self.lang, have=later.isoformat(), other=other,
                                     than=earlier.isoformat()))


def _obj(value) -> dict:
    return value if isinstance(value, dict) else {}


def check_brief(brief: dict, assets: dict, lang: str) -> tuple:
    """-> (model, errors, warnings, audit)."""
    ck = Checker(lang)
    t = ck.text
    conf = _obj(brief.get("confirmations"))

    p = _obj(brief.get("proposal"))
    proposal = {"title": t(p.get("title"), "proposal.title", 64, True),
                "subtitle": t(p.get("subtitle"), "proposal.subtitle", 150),
                "reference": t(p.get("reference"), "proposal.reference", 24),
                "note": t(p.get("note"), "proposal.note", 60),
                "dateObj": ck.date(p.get("date"), "proposal.date"),
                "validObj": ck.date(p.get("validUntil"), "proposal.validUntil")}
    ck.order(proposal["validObj"], "proposal.validUntil", proposal["dateObj"], "proposal.date")

    s = _obj(brief.get("studio"))
    studio = {"name": t(s.get("name"), "studio.name", 36, True), "tagline": t(s.get("tagline"), "studio.tagline", 70),
              "contact": t(s.get("contact"), "studio.contact", 36, True), "role": t(s.get("role"), "studio.role", 44),
              "email": t(s.get("email"), "studio.email", 50), "phone": t(s.get("phone"), "studio.phone", 30),
              "website": t(s.get("website"), "studio.website", 44)}
    c = _obj(brief.get("client"))
    wants_logo = bool(c.get("logo"))
    client = {"name": t(c.get("name"), "client.name", 36, True), "contact": t(c.get("contact"), "client.contact", 36),
              "role": t(c.get("role"), "client.role", 44), "logo": None}
    logo_ok = conf.get("clientLogoAuthorized") is True
    if wants_logo and not logo_ok:
        ck.errors.append(error("LOGO_NOT_AUTHORIZED", "confirmations.clientLogoAuthorized", lang))
    slot = _obj(_obj(assets).get("clientLogo"))
    if wants_logo and logo_ok and slot.get("present") is True:
        w, h = slot.get("w"), slot.get("h")
        if type(w) is int and type(h) is int and 8 <= w <= 20000 and 8 <= h <= 20000:
            client["logo"] = {"w": w, "h": h}
    if not wants_logo:
        ck.warnings.append(warning("LOGO_TEXT_ONLY", lang))

    sm = _obj(brief.get("summary"))
    summary = {"headline": t(sm.get("headline"), "summary.headline", 80, True),
               "body": t(sm.get("body"), "summary.body", 330, True)}

    pr = _obj(brief.get("problem"))
    problem = {"headline": t(pr.get("headline"), "problem.headline", 80, True), "points": [], "evidence": []}
    for i, raw in enumerate(ck.items(pr.get("points"), "problem.points", 2, 3)):
        raw = _obj(raw)
        problem["points"].append({"title": t(raw.get("title"), "problem.points[%d].title" % i, 48, True),
                                  "body": t(raw.get("body"), "problem.points[%d].body" % i, 150, True)})
    for i, raw in enumerate(ck.items(pr.get("evidence"), "problem.evidence", 0, 3)):
        raw = _obj(raw)
        base = "problem.evidence[%d]" % i
        row = {"value": t(raw.get("value"), base + ".value", 9, True), "label": t(raw.get("label"), base + ".label", 64, True),
               "source": t(raw.get("source"), base + ".source", 70)}
        if not row["source"]:
            ck.errors.append(error("SOURCE_MISSING", base + ".source", lang))
        problem["evidence"].append(row)

    so = _obj(brief.get("solution"))
    solution = {"headline": t(so.get("headline"), "solution.headline", 80, True),
                "summary": t(so.get("summary"), "solution.summary", 190), "pillars": [], "outcomes": []}
    for i, raw in enumerate(ck.items(so.get("pillars"), "solution.pillars", 2, 4)):
        raw = _obj(raw)
        solution["pillars"].append({"title": t(raw.get("title"), "solution.pillars[%d].title" % i, 40, True),
                                    "body": t(raw.get("body"), "solution.pillars[%d].body" % i, 170, True)})
    for i, raw in enumerate(ck.items(so.get("outcomes"), "solution.outcomes", 0, 3)):
        solution["outcomes"].append(t(raw, "solution.outcomes[%d]" % i, 60, True))

    sc = _obj(brief.get("scope"))
    scope = {"headline": t(sc.get("headline"), "scope.headline", 80, True), "included": [], "excluded": [], "assumptions": []}
    for i, raw in enumerate(ck.items(sc.get("included"), "scope.included", 2, 6)):
        raw = raw if isinstance(raw, dict) else {"title": raw}
        scope["included"].append({"title": t(raw.get("title"), "scope.included[%d].title" % i, 52, True),
                                  "detail": t(raw.get("detail"), "scope.included[%d].detail" % i, 84)})
    for i, raw in enumerate(ck.items(sc.get("excluded"), "scope.excluded", 1, 5)):
        scope["excluded"].append(t(raw, "scope.excluded[%d]" % i, 84, True))
    for i, raw in enumerate(ck.items(sc.get("assumptions"), "scope.assumptions", 0, 3)):
        scope["assumptions"].append(t(raw, "scope.assumptions[%d]" % i, 110, True))

    ms = _obj(brief.get("milestones"))
    stones = {"headline": t(ms.get("headline"), "milestones.headline", 80, True), "items": []}
    previous = None
    for i, raw in enumerate(ck.items(ms.get("items"), "milestones.items", 2, 6)):
        raw = _obj(raw)
        base = "milestones.items[%d]" % i
        row = {"name": t(raw.get("name"), base + ".name", 34, True),
               "deliverable": t(raw.get("deliverable"), base + ".deliverable", 86, True),
               "startObj": ck.date(raw.get("start"), base + ".start"), "endObj": ck.date(raw.get("end"), base + ".end")}
        ck.order(row["endObj"], base + ".end", row["startObj"], base + ".start")
        if previous is not None:
            ck.order(row["startObj"], base + ".start", previous, "milestones.items[%d].start" % (i - 1))
        previous = row["startObj"] or previous
        stones["items"].append(row)
    first = stones["items"][0]["startObj"] if stones["items"] else None
    if first is not None and proposal["dateObj"] is not None:
        ck.order(first, "milestones.items[0].start", proposal["dateObj"], "proposal.date")
    if first is not None and proposal["validObj"] is not None and first < proposal["validObj"]:
        ck.warnings.append(warning("MILESTONE_AFTER_VALIDITY", lang))

    nx = _obj(brief.get("nextSteps"))
    nxt = {"headline": t(nx.get("headline"), "nextSteps.headline", 80, True), "steps": []}
    previous = None
    for i, raw in enumerate(ck.items(nx.get("steps"), "nextSteps.steps", 2, 4)):
        raw = _obj(raw)
        base = "nextSteps.steps[%d]" % i
        row = {"title": t(raw.get("title"), base + ".title", 46, True), "detail": t(raw.get("detail"), base + ".detail", 110),
               "owner": t(raw.get("owner"), base + ".owner", 30, True), "dueObj": ck.date(raw.get("due"), base + ".due")}
        if previous is not None:
            ck.order(row["dueObj"], base + ".due", previous, "nextSteps.steps[%d].due" % (i - 1))
        if row["dueObj"] is not None and proposal["dateObj"] is not None and row["dueObj"] < proposal["dateObj"]:
            ck.warnings.append(warning("DUE_BEFORE_PROPOSAL", lang, field=base + ".due"))
        previous = row["dueObj"] or previous
        nxt["steps"].append(row)

    cl = _obj(brief.get("closing"))
    closing = {"headline": t(cl.get("headline"), "closing.headline", 56, True),
               "message": t(cl.get("message"), "closing.message", 170)}

    quote = compute_quote(brief.get("pricing"), lang, ck.errors, ck.warnings, ck.text)
    pricing_headline = t(_obj(brief.get("pricing")).get("headline"), "pricing.headline", 80, True)
    if conf.get("pricesAndScopeConfirmed") is not True:
        ck.errors.append(error("CONFIRM_REQUIRED", "confirmations.pricesAndScopeConfirmed", lang))

    approved = conf.get("commitmentsApproved") is True
    promises = []
    for field, value in ck.texts:
        for _, pattern in PROMISE_TERMS:
            found = pattern.search(value)
            if found:
                promises.append({"field": field, "term": found.group(0), "kept": approved})
                if approved:
                    ck.warnings.append(warning("COMMITMENT_KEPT", lang, term=found.group(0), field=field))
                else:
                    ck.errors.append(error("PROMISE_WORDING", field, lang, term=found.group(0)))
                break

    model = {"proposal": proposal, "studio": studio, "client": client, "summary": summary, "problem": problem,
             "solution": solution, "scope": scope, "milestones": stones, "next": nxt, "closing": closing,
             "quote": quote, "pricingHeadline": pricing_headline}
    audit = {
        "confirmations": {"pricesAndScopeConfirmed": conf.get("pricesAndScopeConfirmed") is True,
                          "clientLogoAuthorized": logo_ok, "commitmentsApproved": approved},
        "clientLogo": {"requested": wants_logo, "authorized": logo_ok, "placed": client["logo"] is not None},
        "promiseWording": {"textsScanned": len(ck.texts), "found": promises},
        "sources": {"figures": len(problem["evidence"]),
                    "withSource": sum(1 for e in problem["evidence"] if e["source"])},
        "dates": {"proposal": proposal["dateObj"].isoformat() if proposal["dateObj"] else None,
                  "validUntil": proposal["validObj"].isoformat() if proposal["validObj"] else None,
                  "orderChecked": True},
    }
    return model, ck.errors, ck.warnings, audit
