"""Pure core of Warm Earth Neutral Portfolio: one JSON brief in, one Slide IR out.

Standard library only, no file or network access, deterministic. assemble_warm_earth_portfolio
checks rights, confidentiality and claims, lays out every page and returns the audit.
"""

from __future__ import annotations

import json

from . import audit as _audit
from . import i18n
from .guards import validate
from .messages import error
from .slides import build_slides
from .tokens import (
    EA_SANS, EA_SERIF, LANG_TAGS, MAX_RAW_BYTES, MIN_FONT_PT, MOOD_LABELS, MOODS, PAPER_GRAIN, SANS, SERIF,
    VALID_LANGS, VALID_MOODS, VALID_PAPERS, contrast_audit,
)

STEP_NAME = "assemble_warm_earth_portfolio"
STEP_VERSION = 1


def assemble_warm_earth_portfolio(payload: dict) -> dict:
    if not isinstance(payload, dict):
        payload = {}
    model, errors, info = validate(payload)
    lang = info["lang"]
    slides, notes, min_size, pal = [], [], None, None
    if model is not None:
        pal = dict(MOODS[model["mood"]])
        slides, notes, layout_errors, min_size = build_slides(model, pal)
        errors = errors + layout_errors
        if not errors:
            size = len(json.dumps(slides, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
            if size > MAX_RAW_BYTES:
                errors = [error(lang, "JOB_TOO_LARGE", "projects", "%d bytes of layout" % size)]
    blocked = bool(errors)
    audit = {"blocked": blocked, "errors": errors, "guards": list(_audit.GUARDS)}
    out = {"ok": not blocked, "schemaVersion": 1, "step": STEP_NAME, "stepVersion": STEP_VERSION, "errors": errors}
    if blocked:
        out["hint"] = i18n.BLOCK_HINT[lang]
        out["slides"] = []
        out["speakerNotes"] = []
        out["meta"] = {"lang": lang, "slideCount": 0}
    else:
        mood = model["mood"]
        audit["slideCount"] = len(slides)
        audit["minFontPt"] = max(min_size, MIN_FONT_PT)
        audit["contrast"] = contrast_audit(pal)
        audit["rightsLedger"] = _audit.rights_ledger(model)
        audit["imageSlots"] = info["imageCount"]
        out["meta"] = {
            "title": "%s \u2014 %s" % (model["owner"]["name"], i18n.label(lang, "portfolio")),
            "author": model["owner"]["name"], "lang": lang, "langTag": LANG_TAGS[lang], "mood": mood,
            "moodLabel": MOOD_LABELS[mood], "aspect": "16:9", "serif": SERIF, "sans": SANS,
            "eaSans": EA_SANS[lang], "eaSerif": EA_SERIF[lang], "slideCount": len(slides),
            "notesTitle": i18n.label(lang, "portfolio"),
        }
        out["palette"] = pal
        out["paper"] = dict(PAPER_GRAIN[mood], mode=model["paper"], base=pal["paper"], dark=pal["dark"])
        out["slides"] = slides
        out["speakerNotes"] = notes
    out["audit"] = audit
    out["auditMarkdown"] = _audit.markdown(lang, audit)
    return out


__all__ = ["STEP_NAME", "STEP_VERSION", "VALID_LANGS", "VALID_MOODS", "VALID_PAPERS", "assemble_warm_earth_portfolio"]
