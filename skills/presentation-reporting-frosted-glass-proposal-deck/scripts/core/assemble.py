"""assemble_frosted_proposal: brief in, whole deck plan out (Slide IR, quote sheet, CSV, audit)."""

from __future__ import annotations

import json

from . import slides as sa
from . import slides_b as sb
from . import slides_c as sc
from .guards import check_brief
from .i18n import VALID_LANGS, duration, fmt_date, lab
from .messages import error, warning
from .report import audit_markdown
from .sheet import build_csv, build_sheet
from .tokens import (DEFAULT_MOOD, EA_FONTS, FONT_LATIN, LANG_TAGS, MIN_PT, VALID_MOODS, contrast_report, nudge, palette)

STEP_NAME = "assemble_frosted_proposal"
STEP_VERSION = 1
BUDGET_BYTES = 236000


def _blocked(lang: str, mood: str, errors: list, warnings: list, audit: dict) -> dict:
    audit = dict(audit)
    audit.update({"blocked": True, "errors": errors, "warnings": warnings})
    return {"ok": False, "schemaVersion": 1, "step": STEP_NAME, "stepVersion": STEP_VERSION, "lang": lang, "mood": mood,
            "errors": errors, "warnings": warnings, "slides": [], "audit": audit}


def _texts(slide: dict) -> list:
    out = []
    for el in slide["els"]:
        if el["t"] == "text":
            out.append(el["s"] if "s" in el else "".join(run[0] for p in el["p"] for run in p["r"]))
        elif el["t"] == "table":
            for row in el["rows"]:
                for cell in row["cells"]:
                    out.append(cell["s"] if "s" in cell else "".join(run[0] for p in cell["p"] for run in p["r"]))
    return out


def assemble_frosted_proposal(payload: dict) -> dict:
    if not isinstance(payload, dict) or not isinstance(payload.get("brief"), dict):
        return _blocked("en", DEFAULT_MOOD, [error("PAYLOAD_INVALID", "brief", "en")], [], {})
    brief = payload["brief"]
    lang = str(payload.get("lang") or brief.get("lang") or "en").strip().lower()
    mood = str(payload.get("mood") or brief.get("mood") or DEFAULT_MOOD).strip().lower()
    if lang not in VALID_LANGS:
        return _blocked("en", DEFAULT_MOOD, [error("LANG_INVALID", "lang", "en")], [], {})
    if mood not in VALID_MOODS:
        return _blocked(lang, DEFAULT_MOOD, [error("MOOD_INVALID", "mood", lang)], [], {})

    model, errors, warnings, audit = check_brief(brief, payload.get("assets"), lang)
    if errors:
        return _blocked(lang, mood, errors, warnings, audit)

    quote = model["quote"]
    pal = palette(mood)
    stones = model["milestones"]["items"]
    start, finish = stones[0]["startObj"], max(s["endObj"] for s in stones)
    days = (finish - start).days + 1
    facts = {
        "totalShown": quote["totalShown"],
        "totalSub": "%s · %s" % (lab("items_count", lang) % len(quote["items"]), quote["currency"]),
        "duration": duration(days, lang),
        "span": "%s – %s" % (fmt_date(start, lang), fmt_date(finish, lang)),
        "kickoff": fmt_date(start, lang), "finish": fmt_date(finish, lang), "firstStone": stones[0]["name"],
    }
    foot = "%s  ×  %s" % (model["studio"]["name"], model["client"]["name"])
    if model["proposal"]["reference"]:
        foot += "  ·  " + model["proposal"]["reference"]

    slides = [sa.cover(model, pal, lang), sa.summary(model, pal, lang, 1, foot, facts),
              sa.problem(model, pal, lang, 2, foot), sa.solution(model, pal, lang, 3, foot),
              sa.scope(model, pal, lang, 4, foot), sb.milestones(model, pal, lang, 5, foot, facts)]
    quote_slides = sb.investment(model, pal, lang, 6, foot)
    slides += quote_slides
    index = 7
    if quote["payment"] or quote["terms"]:
        slides.append(sc.payment(model, pal, lang, index, foot))
        index += 1
    slides.append(sc.next_steps(model, pal, lang, index, foot))
    slides.append(sc.closing(model, pal, lang))
    if len(quote_slides) > 1:
        warnings.append(warning("QUOTE_CONTINUED", lang, rows=len(quote["items"]), pages=len(quote_slides)))
    smallest = 99.0
    orbs = panes = 0
    for number, slide in enumerate(slides, start=1):
        for el in slide["els"]:
            # No two orbs and no two pane shadows in the deck are exactly alike: each slide gets
            # its own orb sizes, and every orb and shadow a colour one or two steps apart from
            # the others (invisible to the eye, distinct to a renderer that pools equal bitmaps).
            if el["t"] == "orb":
                grow = (number - 1) * 3.0
                el.update({"x": round(el["x"] - grow / 2, 2), "y": round(el["y"] - grow / 2, 2),
                           "w": round(el["w"] + grow, 2), "h": round(el["h"] + grow, 2), "c": nudge(el["c"], orbs)})
                orbs += 1
            elif el["t"] == "pane" and el.get("sh"):
                el["sh"][2] = nudge(el["sh"][2], panes)
                panes += 1
            if el.pop("pg", None):
                el["s"] = "%d / %d" % (number, len(slides))
            if el["t"] == "text":
                smallest = min(smallest, el["mn"])

    shown = [t for s in slides for t in _texts(s)]
    contrast = contrast_report(mood)
    audit.update({
        "blocked": False, "errors": [], "warnings": warnings,
        "pricing": {
            "currency": quote["currency"], "decimalPlaces": quote["places"], "arithmetic": "decimal, half-up rounding",
            "lineItems": len(quote["items"]),
            "lines": [{"no": i["no"], "qty": i["qty"], "unitPrice": i["unitPrice"], "amount": i["amount"]}
                      for i in quote["items"]],
            "subtotal": quote["subtotal"], "discount": quote["discount"]["amount"] if quote["discount"] else "0",
            "net": quote["net"], "tax": quote["tax"]["amount"] if quote["tax"] else "0", "total": quote["total"],
            "statedChecks": quote["statedChecks"], "allStatedMatch": all(c["match"] for c in quote["statedChecks"]),
            "paymentSumsToTotal": quote["paymentSumsToTotal"],
            "totalShownOnSlides": sum(1 for t in shown if quote["totalShown"] in t),
            "everyAmountShownIsComputed": all(i["amountShown"] in shown for i in quote["items"]),
        },
        "derived": [{"what": "timeline", "value": facts["duration"], "from": "first milestone start to last milestone end",
                     "days": days},
                    {"what": "total", "value": quote["totalShown"], "from": "quote items, discount and tax in the brief"}],
        "contrast": {"pairs": contrast, "allPass": all(row["pass"] for row in contrast)},
        "deck": {"slides": len(slides), "quoteSlides": len(quote_slides), "aspect": "16:9", "smallestTextPt": smallest,
                 "minimumAllowedPt": MIN_PT, "kinds": [s["kind"] for s in slides]},
    })
    meta = {"title": model["proposal"]["title"], "author": model["studio"]["name"], "aspect": "16:9", "lang": lang,
            "langTag": LANG_TAGS[lang], "mood": mood, "fonts": {"latin": FONT_LATIN, "ea": EA_FONTS[lang]},
            "slideCount": len(slides), "minPt": MIN_PT, "client": model["client"]["name"],
            "reference": model["proposal"]["reference"]}
    public_quote = {k: v for k, v in quote.items() if k != "statedChecks"}
    result = {
        "ok": True, "schemaVersion": 1, "step": STEP_NAME, "stepVersion": STEP_VERSION, "lang": lang, "mood": mood,
        "errors": [], "warnings": warnings, "meta": meta, "palette": pal, "slides": slides, "quote": public_quote,
        "sheet": build_sheet(model, quote, lang), "csv": build_csv(quote, lang), "audit": audit,
        "auditMarkdown": audit_markdown(audit, meta),
    }
    size = len(json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    if size > BUDGET_BYTES:
        return _blocked(lang, mood, [error("JOB_TOO_LARGE", "brief", lang, have="%d bytes" % size,
                                           limit="%d bytes" % BUDGET_BYTES)], warnings, {})
    return result
