"""Report writers: ad-policy-and-sizing-audit.md, sizes.csv, copy.md, numbers.json, preflight.md, style_run.json, report.md."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from ad_brief import BriefData
import sk_numbers


def write_ad_policy_and_sizing_audit(
    out_dir: Path,
    brief: BriefData,
    records: list[dict],
    tokens: dict,
    langs: list[str],
    untraced_numbers: list[dict],
) -> Path:
    passed = sum(1 for r in records if r["status"] == "pass")
    blocked_hits = [h for h in brief.compliance_hits if h.status == "blocked"]
    lines = [
        "# Ad Policy & Sizing Audit (`ad-policy-and-sizing-audit.md`)",
        "",
        "- **Campaign:** `%s` (%s — %s)" % (brief.campaign_slug, brief.brand_name or "(missing)", brief.product_name or "(missing)"),
        "- **Brief:** `%s`" % brief.brief_path.name,
        "- **Mesh palette:** `%s` — %s" % (brief.palette_name, brief.accent_note),
        "- **Anti-banding grain:** %s" % ("enabled" if brief.grain else "disabled"),
        "- **Languages:** %s" % ", ".join(langs),
        "- **Policy blockers:** **%d** | **Rendered sizes passed:** **%d / %d**" % (len(blocked_hits), passed, len(records)),
        "",
        "## 1. Ad-Law & Major Ad-Platform Policy Check (Meta / Google Ads / TikTok / Ocean Engine)",
        "",
    ]
    if not brief.compliance_hits:
        lines.append("No prohibited superlatives, exaggerated efficacy claims, disparaging comparisons, fake countdowns, or fake-editorial prefixes were detected.")
    else:
        lines += [
            "| Lang | Field | Matched | Category | Status | Policy Reason / Evidence |",
            "|---|---|---|---|---|---|",
        ]
        for h in brief.compliance_hits:
            detail = h.reason + (" (source: %s)" % h.source if h.source else "")
            lines.append(
                "| %s | `%s` | `%s` | %s | **%s** | %s |"
                % (h.lang, h.field_name, h.matched, h.category, h.status, detail)
            )

    lines += [
        "",
        "## 2. Multi-Size Placement, Text-Share, CTA Readability & Safe-Zone Audit",
        "",
    ]
    if not records:
        lines.append("_Preflight-only run: no images rendered yet._")
    else:
        lines += [
            "| File | Size | Placement | Lang | Format / KB | Text Share | Min Contrast | CTA Contrast | Safe Area | Status | Notes |",
            "|---|---|---|---|---|---|---|---|---|---|---|",
        ]
        for r in records:
            size_str = "%dx%d (%s)" % (r["width"], r["height"], r["ratio"])
            kb_str = "%s %.1f / %d KB" % (r["format"].upper(), r["kb"], r["cap_kb"])
            txt_str = "%.1f%% / %.0f%%" % (r["text_area_pct"], r["text_cap_pct"])
            cr_str = "%.2f:1" % r["min_contrast"] if r["min_contrast"] is not None else "n/a"
            cta_str = "%.2f:1" % r["cta_contrast"] if r["cta_contrast"] is not None else "n/a"
            safe_str = "PASS" if r["safe_area_ok"] else "FAIL"
            lines.append(
                "| `%s` | %s | %s | %s | %s | %s | %s | %s | %s | **%s** | %s |"
                % (
                    r["file"],
                    size_str,
                    r["name"],
                    r["language"],
                    kb_str,
                    txt_str,
                    cr_str,
                    cta_str,
                    safe_str,
                    r["status"].upper(),
                    r["issues"] or "OK",
                )
            )

    lines += [
        "",
        "### Platform Safe-Zone & Readability Rules Checked",
        "",
        "- **9:16 Stories / Reels / TikTok (`1080x1920`):** Top 269 px (14%) and bottom 672 px (35%) remain completely free of text and CTA buttons to avoid UI chrome occlusion.",
        "- **1200x630 Link Share (`1200x630`):** Bottom-left 480x90 px region remains free of text to avoid platform domain overlays.",
        "- **Feed Text Area (`1:1`, `4:5`, `9:16`):** Measured bounding-box text area is audited against the <= 20% paid-feed legibility guideline.",
        "- **CTA Pill Legibility:** CTA text contrast is audited at >= 4.5:1 WCAG AA across all sizes.",
        "- **Display Weight Caps (`300x250`, `728x90`):** Audited against the 150 KB display ad network limit (auto-switches from PNG to optimized JPEG when needed).",
        "",
        "## 3. Numeric Integrity (`sk_numbers`)",
        "",
        "- Verified price/discount entries in `numbers.json`: **%d**" % len(brief.ledger.entries),
        "- Untraced numbers detected in rendered DOM text: **%d**" % len(untraced_numbers),
    ]
    if untraced_numbers:
        for item in untraced_numbers:
            lines.append("  - Untraced `%s` in: %s" % (item["number"], item["text"]))

    lines += [
        "",
        "## 4. Owned Asset & Portrait Licensing Reminder",
        "",
        "- `rights.product_image`: **%s**" % (brief.rights.get("product_image") or "missing"),
        "- `rights.has_portrait`: **%s**" % ("yes" if brief.rights.get("has_portrait") else "no"),
        "- `rights.portrait_release`: **%s**" % (brief.rights.get("portrait_release") or "not_specified"),
        "- `rights.source_note`: %s" % (brief.rights.get("source_note") or "(none provided)"),
        "",
        "> **Advertiser reminder:** Retain proof of ownership or paid commercial ad licensing for the product artwork/screenshot, brand marks, and any identifiable individual before launching paid campaigns. This automated check is a pre-flight policy aid, not legal advice.",
    ]
    if brief.rights_issues:
        lines += ["", "### Rights Blockers", ""]
        for issue in brief.rights_issues:
            lines.append("- %s" % issue)

    lines += [
        "",
        "## 5. SIL OFL Font Licensing Registry",
        "",
        "| Language | Role | Font Family | License | Official Source |",
        "|---|---|---|---|---|",
    ]
    seen_fonts: set[tuple[str, str]] = set()
    for lang in langs:
        lf = (tokens.get("fonts") or {}).get(lang) or {}
        for role in ("display", "body", "mono"):
            entry = lf.get(role)
            if not entry:
                continue
            key = (lang, role)
            if key in seen_fonts:
                continue
            seen_fonts.add(key)
            lines.append(
                "| %s | %s | %s | %s | `%s` |"
                % (
                    lang.upper(),
                    role,
                    entry.get("family", ""),
                    entry.get("license", "SIL OFL 1.1"),
                    entry.get("download", ""),
                )
            )

    path = out_dir / "ad-policy-and-sizing-audit.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def write_copy_md(out_dir: Path, brief: BriefData) -> Path:
    lines = [
        "# Ad Copy Used",
        "",
        "- **Brand:** %s" % brief.brand_name,
        "- **Product:** %s" % brief.product_name,
        "",
    ]
    for lang, lc in brief.copies.items():
        lines += [
            "## %s" % lang.upper(),
            "",
            "- **Kicker:** %s" % (lc.kicker or "(none)"),
            "- **Headline:** %s" % lc.headline,
            "- **Short headline:** %s%s"
            % (lc.short_headline, " *(auto-drafted — confirm before upload)*" if lc.short_headline_drafted else ""),
            "- **Subhead:** %s" % (lc.subhead or "(none)"),
            "- **CTA:** %s" % (lc.cta or "(none)"),
            "- **Specs:** %s" % (", ".join(lc.specs) if lc.specs else "(none)"),
        ]
        if lc.price:
            p = lc.price
            price_line = "%s" % p.sale_str
            if p.regular_str:
                price_line += " (was %s, save %s / %s)" % (p.regular_str, p.savings_str, p.discount_pct_str)
            if p.label:
                price_line = "%s: %s" % (p.label, price_line)
            lines.append("- **Price:** %s" % price_line)
            if p.offer_terms:
                lines.append("- **Offer terms:** %s" % p.offer_terms)
        if lc.landing_domain:
            lines.append("- **Landing domain:** %s" % lc.landing_domain)
        lines.append("")
    path = out_dir / "copy.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def write_sizes_csv(out_dir: Path, records: list[dict]) -> Path:
    path = out_dir / "sizes.csv"
    fieldnames = [
        "file",
        "size_id",
        "ratio",
        "width",
        "height",
        "group",
        "language",
        "format",
        "kb",
        "cap_kb",
        "text_area_pct",
        "text_cap_pct",
        "min_contrast",
        "cta_contrast",
        "safe_area_ok",
        "status",
        "issues",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for rec in records:
            writer.writerow({k: rec.get(k, "") for k in fieldnames})
    return path


def write_preflight_md(out_dir: Path, brief: BriefData, sizes: list[dict], langs: list[str]) -> Path:
    status = "BLOCKED" if brief.errors else "READY"
    lines = [
        "# Preflight Check",
        "",
        "- **Status:** **%s**" % status,
        "- **Campaign:** `%s` (%s — %s)" % (brief.campaign_slug, brief.brand_name or "(missing)", brief.product_name or "(missing)"),
        "- **Languages:** %s" % ", ".join(langs),
        "- **Sizes (%d):** %s" % (len(sizes), ", ".join(s["id"] for s in sizes)),
        "- **Mesh palette:** `%s` — %s" % (brief.palette_name, brief.accent_note),
        "- **Product asset:** %s" % (brief.asset.note if brief.asset else "unavailable"),
        "",
    ]
    if brief.errors:
        lines += ["## Blockers (resolve before rendering)", ""]
        for err in brief.errors:
            lines.append("- %s" % err)
        lines.append("")
    if brief.warnings:
        lines += ["## Warnings (review before upload)", ""]
        for warn in brief.warnings:
            lines.append("- %s" % warn)
        lines.append("")
    if not brief.errors:
        lines.append("All preflight checks passed. Rerun without `--preflight` using the same `` to generate the ad suite.")
    path = out_dir / "preflight.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def write_master_report(
    out_dir: Path,
    brief: BriefData,
    records: list[dict],
    font_notes: list[str],
    untraced_numbers: list[dict],
    contact_sheets: list[str],
) -> Path:
    failed = [r for r in records if r["status"] != "pass"]
    overall = "PASS" if not failed and not untraced_numbers and not brief.errors else "NEEDS ATTENTION"
    lines = [
        "# Mesh Gradient Static Ad Creative — Run Report",
        "",
        "- **Overall status:** **%s**" % overall,
        "- **Campaign:** `%s` (%s — %s)" % (brief.campaign_slug, brief.brand_name, brief.product_name),
        "- **Mesh palette:** `%s` (%s)" % (brief.palette_name, brief.accent_note),
        "- **Product image:** %s" % (brief.asset.note if brief.asset else "n/a"),
        "- **Anti-banding grain:** %s" % ("enabled" if brief.grain else "disabled"),
        "- **Deliverables:** %d ad images (%d passed, %d flagged)" % (len(records), len(records) - len(failed), len(failed)),
    ]
    if contact_sheets:
        lines.append("- **Contact sheets:** %s" % ", ".join("`%s`" % s for s in contact_sheets))
    lines += [
        "- **Audit & inventory:** `ad-policy-and-sizing-audit.md`, `sizes.csv`, `copy.md`, `numbers.json`, `style_run.json`",
        "",
    ]
    if failed:
        lines += ["## Flagged Sizes", ""]
        for r in failed:
            lines.append("- `%s` (%s): %s" % (r["file"], r["size_id"], r["issues"]))
        lines.append("")
    if untraced_numbers:
        lines += ["## Untraced Numbers", ""]
        for u in untraced_numbers:
            lines.append("- `%s` in `%s`" % (u["number"], u["text"]))
        lines.append("")
    if brief.warnings:
        lines += ["## Warnings", ""]
        for w in brief.warnings:
            lines.append("- %s" % w)
        lines.append("")
    if font_notes:
        lines += ["## Font Notes", ""]
        for note in font_notes:
            lines.append("- %s" % note)
        lines.append("")

    path = out_dir / "report.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def write_style_run(
    out_dir: Path,
    brief: BriefData,
    records: list[dict],
    font_plan,
    browser_log: list[dict],
    untraced_numbers: list[dict],
) -> Path:
    payload = {
        "style": "mesh-gradient",
        "palette": brief.palette_name,
        "accent": brief.palette["accent"],
        "on_accent": brief.palette["on_accent"],
        "accent_note": brief.accent_note,
        "grain": brief.grain,
        "product_kind": brief.asset.kind if brief.asset else None,
        "fonts": {
            key: {
                str(w): {"family": f.family, "path": Path(f.path).name, "variable": f.wght is not None}
                for w, f in tbl.items()
            }
            for key, tbl in font_plan.faces.items()
        },
        "font_notes": font_plan.notes,
        "untraced_numbers": untraced_numbers,
        "sizes": records,
        "browser_runs": len(browser_log),
    }
    path = out_dir / "style_run.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def trace_rendered_numbers(brief: BriefData, rendered_texts: list[str]) -> list[dict]:
    return sk_numbers.trace(rendered_texts, brief.source_numbers, brief.ledger.derived())
