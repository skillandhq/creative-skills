"""Pure core of Clean Clinical Report Deck: one JSON brief in, one Slide IR out.

Standard library only, no file or network access, deterministic. assemble_clean_clinical_report
validates the brief, checks every figure, lays out the slides and returns the audit.
"""

from __future__ import annotations

from . import audit as _audit
from . import i18n
from .guards import validate
from .slide_ir import build_slides
from .tokens import (
    EA_FONTS, FONT_LATIN, LANG_TAGS, MIN_FONT_PT, MOOD_LABELS, MOODS, VALID_ASPECTS, VALID_MOODS, contrast_audit,
)

STEP_NAME = "assemble_clean_clinical_report"
STEP_VERSION = 1
VALID_LANGS = i18n.VALID_LANGS


def assemble_clean_clinical_report(payload: dict) -> dict:
    if not isinstance(payload, dict):
        payload = {}
    model, errors, parts = validate(payload)
    lang = parts["lang"]
    slides, notes, min_size = [], [], None
    pal = None
    if model is not None and not errors:
        pal = dict(MOODS[model["mood"]])
        slides, notes, layout_errors, min_size = build_slides(model, pal)
        errors = errors + layout_errors
    blocked = bool(errors)
    audit = {
        "blocked": blocked,
        "errors": errors,
        "guards": list(_audit.GUARDS),
        "numberTrace": parts.get("numberTrace"),
        "dateChecks": parts.get("dateChecks") or [],
        "declaredFacts": parts.get("declaredFacts") or [],
    }
    out = {
        "ok": not blocked,
        "schemaVersion": 1,
        "step": STEP_NAME,
        "stepVersion": STEP_VERSION,
        "errors": errors,
    }
    if blocked:
        out["hint"] = i18n.BLOCK_HINT[lang]
        out["slides"] = []
        out["speakerNotes"] = []
        out["meta"] = {"lang": lang, "slideCount": 0}
    else:
        rep = model["report"]
        audit["slideCount"] = len(slides)
        audit["minFontPt"] = max(min_size, MIN_FONT_PT) if min_size is not None else MIN_FONT_PT
        audit["contrast"] = contrast_audit(pal)
        audit["kpiLedger"] = _audit.kpi_ledger(model["kpis"])
        audit["chartLedger"] = _audit.chart_ledger(model["charts"])
        out["meta"] = {
            "title": rep["title"], "organization": rep["organization"], "period": rep["periodLabel"],
            "author": rep["presenter"] or rep["organization"],
            "lang": lang, "langTag": LANG_TAGS[lang], "mood": model["mood"], "moodLabel": MOOD_LABELS[model["mood"]],
            "aspect": model["aspect"], "fontFamily": FONT_LATIN, "eaFont": EA_FONTS[lang],
            "slideCount": len(slides), "chartCount": len(model["charts"]),
            "notesTitle": i18n.label(lang, "kicker"),
        }
        out["palette"] = pal
        out["slides"] = slides
        out["speakerNotes"] = notes
    out["audit"] = audit
    out["auditMarkdown"] = _audit.markdown(lang, audit)
    return out


__all__ = [
    "STEP_NAME", "STEP_VERSION", "VALID_ASPECTS", "VALID_LANGS", "VALID_MOODS", "assemble_clean_clinical_report",
]
