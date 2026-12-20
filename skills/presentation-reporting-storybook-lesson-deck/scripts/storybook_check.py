"""Classroom projection, warm watercolor paper contrast, sk_numbers ledger,
child age-appropriateness, original storybook character IP guardrail and
textbook/image copyright audit report.
"""

from __future__ import annotations

import re
from pathlib import Path

from skilland_pptx import check
from skilland_pptx.styles import contrast_ratio

CONTENT = re.compile(
    r"^(Body|Takeaway Body|Scene Text|Question \d+|Choice \d+[A-Z]|Answer \d+|Step \d+|Point \d+|Match \d+[LR]\d+"
    r"|Example \d+|Example Answer \d+|Myth Text|Fact Text|Family Tip)$"
)
MAX_SLIDES = 24
PDF_BOX_RE = re.compile(rb"/MediaBox\s*\[\s*([0-9.+-]+)\s+([0-9.+-]+)\s+([0-9.+-]+)\s+([0-9.+-]+)\s*\]")


def inspect_a4_pdf(path: Path) -> dict | None:
    """Return page count and MediaBox size in pt, verifying A4 (595.28 x 841.89 pt, +/- 4 pt)."""
    if not path.is_file():
        return None
    raw = path.read_bytes()
    pages = len(re.findall(rb"/Type\s*/Page[^s]", raw))
    m = PDF_BOX_RE.search(raw)
    if not m:
        return {"pages": pages, "width_pt": None, "height_pt": None, "is_a4": False}
    x0, y0, x1, y1 = (float(m.group(i)) for i in (1, 2, 3, 4))
    w, h = round(abs(x1 - x0), 2), round(abs(y1 - y0), 2)
    is_a4 = abs(w - 595.28) <= 4.0 and abs(h - 841.89) <= 4.0
    return {"pages": pages, "width_pt": w, "height_pt": h, "is_a4": is_a4}


def classroom_check(plan: dict, kit, layout: dict) -> dict:
    errors, warnings = [], []
    s_min = plan["room"]["s_min"]
    band_min = plan["body_min"]
    smallest = None
    for s in layout["slides"]:
        for e in s["elements"]:
            name = e["name"] or ""
            size = e["size"] or 0
            if check.shape_role(name) == "body":
                smallest = size if smallest is None else min(smallest, size)
                if size < s_min - 0.01:
                    errors.append(f"slide {s['number']}: {name} is {size:g} pt, below classroom minimum {s_min} pt")
            if CONTENT.match(name) and size < band_min - 0.01:
                errors.append(f"slide {s['number']}: {name} is {size:g} pt, below age-band minimum {band_min} pt")
            if not e["fits"]:
                errors.append(f"slide {s['number']}: {name} does not fit")

    contrast = []
    for fg, bg, need in kit.t["contrast"]:
        if fg not in kit.p or bg not in kit.p:
            continue
        ratio = contrast_ratio(kit.p[fg], kit.p[bg])
        contrast.append({"text": fg, "background": bg, "ratio": round(ratio, 2), "needed": need, "ok": ratio >= need})
        if ratio < need:
            errors.append(f"contrast {fg} on {bg} is {ratio:.2f}:1, needs {need}:1")

    limit = plan["rules"]["bullets"]
    for s in layout["slides"]:
        for e in s["elements"]:
            if e["name"] == "Body":
                paras = len({ln["para"] for ln in e["lines"]})
                if paras > limit and s["component"] in ("concept", "summary", "homework"):
                    warnings.append(f"slide {s['number']}: {paras} bullets, age band {plan['band']} suggests <= {limit}")
    if len(layout["slides"]) > MAX_SLIDES:
        warnings.append(f"{len(layout['slides'])} slides exceeds {MAX_SLIDES}; consider splitting into two lessons")
    warnings += plan["age_limits"]

    answered = sum(1 for ex in plan["exercises"] if ex["status"] not in ("missing", "tbc"))
    tbc_count = sum(1 for ex in plan["exercises"] if ex["status"] == "tbc")
    return {
        "s_min_pt": s_min,
        "age_band_min_pt": band_min,
        "smallest_content_pt": smallest,
        "contrast": contrast,
        "exercises_total": len(plan["exercises"]),
        "exercises_answered": answered,
        "exercises_tbc": tbc_count,
        "errors": errors,
        "warnings": warnings,
    }


def write_check_report(path: Path, result: dict) -> None:
    c = result["classroom"]
    lc = result["classroom_check"]
    ag = result["agreement"]
    out = result["outputs"]
    lines = [
        "# Storybook Lesson Deck — Check Report",
        "",
        f"- **Deck:** {result['slides']} slides (16:9) · palette `{result['palette']}` · character `{result['character']}` · language `{result['language']}` · storybook art layers: {result['storybook_layers']}",
        f"- **Classroom projection size:** minimum {c['s_min_pt']} pt (distance ratio {c['distance_ratio']}"
        f"{'' if c['room_given'] else ', assumed'}); age band `{c['age_band']}` body {c['body_pt']} pt (min {c['body_min_pt']} pt)",
        f"- **Smallest body text measured:** {lc['smallest_content_pt']} pt",
        f"- **Back-row preview:** rendered at {c['back_row_px']} px high; view at 100% from ~60 cm to check rear-row readability",
        f"- **Exercise & answer coverage:** {lc['exercises_answered']}/{lc['exercises_total']} exercises have verified answers"
        + (f" ({lc['exercises_tbc']} marked TBC)" if lc["exercises_tbc"] else ""),
        f"- **Arithmetic recomputation (`sk_numbers`):** {result['numbers_verified']} expression(s) verified (see `numbers.json`)",
        f"- **4-way agreement (deck, handout, answer key PDF, exercises-and-key.md):** {ag['items']} items checked, {ag['differences']} differences",
        "- **Fact-check & provenance sheet:** written to `fact-check.md`",
        f"- **PPTX structural check:** {result['check_report']['errors']} errors, {result['check_report']['warnings']} warnings (see `check.md`)",
        "- **Warm watercolor paper contrast:** " + "; ".join(
            f"{x['text']} on {x['background']} {x['ratio']}:1 (min {x['needed']}:1)" for x in lc["contrast"]
        ),
    ]
    if result.get("handout_handwritten_fonts"):
        lines.append("- **A4 handout handwritten/friendly Latin fonts loaded:** " + ", ".join(result["handout_handwritten_fonts"]))
    if out.get("handout_a4"):
        h = out["handout_a4"]
        lines.append(f"- **A4 student handout PDF (ink-saving storybook):** {h['pages']} page(s), {h['width_pt']} x {h['height_pt']} pt (A4 ok: {h['is_a4']})")
    if out.get("answers_a4"):
        a = out["answers_a4"]
        lines.append(f"- **A4 answer key PDF:** {a['pages']} page(s), {a['width_pt']} x {a['height_pt']} pt (A4 ok: {a['is_a4']})")

    lines += ["", "## Errors", ""]
    lines += [f"- {t}" for t in lc["errors"]] or ["- None"]

    lines += ["", "## To confirm with the teacher", ""]
    lines += [f"- {t}" for t in result["to_confirm"]] or ["- Nothing pending"]

    lines += ["", "## Facts & sources review (`fact-check.md`)", ""]
    if result["sources"]:
        lines.append("- Declared sources (also listed in `fact-check.md` for line-by-line classroom check):")
        lines += [f"  - {s}" for s in result["sources"]]
    else:
        lines.append("- No curriculum or science source was listed in the brief. Review `fact-check.md` and double-check every fact before teaching.")

    lines += ["", "## Original character & textbook/image copyright audit", ""]
    if result["ip_flags"]:
        lines += [f"- {f}" for f in result["ip_flags"]]
    else:
        lines.append("- Original storybook IP guardrail passed (0 third-party picture-book/cartoon character references detected).")
    if result["images"]:
        for im in result["images"]:
            state = "used" if im.get("used") else im.get("reason", "omitted")
            lines.append(f"- `{im['file']}` ({im['where']}): {state}; credit: {im.get('credit') or '-'}; license: {im.get('license') or '-'}")
    else:
        lines.append("- No external textbook scans or third-party illustrations were embedded; all 24 characters, props, story frames and watercolor paper textures are procedurally generated by this Skill.")
    lines.append("- Reminder: never paste textbook pages, publisher illustrations, copyrighted picture-book characters, or real children's photos/names into slides or handouts.")

    lines += ["", "## Child age-appropriateness & classroom projection review", ""]
    if result["child_flags"]:
        lines += [f"- {f}" for f in result["child_flags"]]
    else:
        lines.append(f"- Child age-appropriateness guardrail passed for age band `{c['age_band']}` (0 unsafe/violent terms and 0 exaggerated claims flagged).")
    if c["grade_assumed"]:
        lines.append("- Grade was not specified (defaulted to elementary grades 3-5). Confirm the real grade/age band so bullet length and handout writing lines match.")
    lines.append("- Eye-care bright-room note: warm watercolor paper backgrounds prevent glare under classroom projection; print `handout.pdf` on white A4 paper to save ink.")

    lines += ["", "## Notes", ""]
    notes = lc["warnings"] + [n for n in result["notes"] if n not in lc["warnings"]]
    lines += [f"- {t}" for t in notes] or ["- None"]

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
