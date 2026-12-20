"""Store compliance, ad-law superlative, trademark, resolution & readability audit (pure stdlib)."""

from __future__ import annotations

import re

from .specs import FORMAT_SPECS

# Ad-law & store policy prohibited superlative patterns across EN / ZH / JA / KO
SUPERLATIVE_PATTERNS: tuple[tuple[str, re.Pattern[str], str], ...] = (
    ("superlative_en_rank", re.compile(r"(?:^|[\s(])(?:#\s*1|no\.?\s*1|number\s+one)\b", re.IGNORECASE), "Unverified #1 / No. 1 ranking claim"),
    ("superlative_en_best", re.compile(r"\b(?:the\s+best\s+app|world'?s\s+best|best\s+in\s+the\s+world|unbeatable|guaranteed\s+results?)\b", re.IGNORECASE), "Unverified absolute superlative or guarantee"),
    ("superlative_en_free", re.compile(r"\b100%\s*free\b", re.IGNORECASE), "Absolute '100% free' claim (verify IAP / subscription disclosures)"),
    ("superlative_zh", re.compile(r"(?:全网第一|行业第一|排名第一|史上最强|全网最强|绝对最好|最佳应用|100%\s*免费|永久免费无内购|国家级|顶级权威)"), "广告法与商店政策高风险绝对化用语"),
    ("superlative_ja", re.compile(r"(?:業界\s*No\.?\s*1|日本一|世界一|絶対(?:に)?(?:効く|痩せる|儲かる)|完全無料(?:で)?無制限)"), "景品表示法・ストア審査上の根拠なき最上級表現"),
    ("superlative_ko", re.compile(r"(?:국내\s*1위|세계\s*최고|업계\s*1위|100%\s*무료|무조건\s*보장)"), "표시광고법 및 스토어 심사상 근거 없는 최상급 표현"),
)

RATING_CLAIM_RE = re.compile(
    r"(?:\b[45]\.\d\s*(?:★|stars?|/5)\b|\b5[-\s]*star\s+(?:app|rated|reviews?)\b|editor'?s\s+choice|app\s+of\s+the\s+day|"
    r"[45]\.\d\s*分|五星好评|苹果官方推荐|编辑精选|앱\s*오브\s*더\s*데이|5점\s*만점|星\s*[45](?:\.\d)?)",
    re.IGNORECASE,
)

# Cross-store & official-endorsement trademark rules
APPLE_STORE_FORBIDDEN_RE = re.compile(
    r"(?:\bgoogle\s+play\b|\bplay\s+store\b|\bandroid\b|\bapple\s+official\b|\bapproved\s+by\s+apple\b|苹果官方|谷歌商店)",
    re.IGNORECASE,
)
GOOGLE_PLAY_FORBIDDEN_RE = re.compile(
    r"(?:\bapp\s+store\b|\biphone\b|\bipad\b|\bios\b|\bgoogle\s+official\b|\bgoogle\s+recommended\b|谷歌官方|苹果商店)",
    re.IGNORECASE,
)

UPSCALE_WARN_LIMIT = 1.35
ASPECT_MISMATCH_LIMIT = 1.38


def _is_cjk_lang(lang: str) -> bool:
    return lang in ("zh", "ja", "ko")


def _collect_copy_fields(brief: dict) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for key in ("app_name", "tagline", "trust_badge", "feature_headline", "feature_subheadline", "share_headline", "share_subheadline"):
        val = brief.get(key)
        if val:
            out.append((key, str(val)))
    for s in brief.get("slides") or []:
        sid = s["id"]
        for key in ("eyebrow", "headline", "subheadline", "badge", "caption"):
            if s.get(key):
                out.append((f"slide.{sid}.{key}", str(s[key])))
        for i, c in enumerate(s.get("callouts") or []):
            if c.get("label"):
                out.append((f"slide.{sid}.callout[{i}].label", str(c["label"])))
            if c.get("detail"):
                out.append((f"slide.{sid}.callout[{i}].detail", str(c["detail"])))
        for i, b in enumerate(s.get("bullets") or []):
            out.append((f"slide.{sid}.bullet[{i}]", str(b)))
        for i, m in enumerate(s.get("metrics") or []):
            txt = f"{m.get('value', '')} {m.get('label', '')}".strip()
            if txt:
                out.append((f"slide.{sid}.metric[{i}]", txt))
    for t in brief.get("tablet_slides") or []:
        tid = t["id"]
        for key in ("eyebrow", "headline", "subheadline"):
            if t.get(key):
                out.append((f"tablet.{tid}.{key}", str(t[key])))
        for i, ch in enumerate(t.get("chips") or []):
            out.append((f"tablet.{tid}.chip[{i}]", str(ch)))
    return out


def run_compliance_audit(
    brief: dict,
    formats: list[str],
    asset_meta: dict[str, dict],
    contrast_info: dict,
    strict_compliance: bool = False,
) -> tuple[dict, str]:
    """Run deterministic validation, store-policy, resolution & readability checks."""
    lang = brief.get("lang", "en")
    blocking: list[dict] = []
    warnings: list[dict] = []
    compliance_hits: list[dict] = []
    resolution_checks: list[dict] = []

    if not brief.get("app_name"):
        blocking.append({"code": "missing_app_name", "field": "app_name", "message": "Missing required field: app_name."})

    slides = brief.get("slides") or []
    if not slides:
        blocking.append({"code": "missing_slides", "field": "slides", "message": "At least 1 slide with headline is required."})
    else:
        for s in slides:
            if not s.get("headline"):
                blocking.append({
                    "code": "missing_slide_headline",
                    "field": f"slide.{s['id']}.headline",
                    "message": f"Slide {s['id']} is missing a headline.",
                })

    # 1. Superlative, unverified rating & cross-store trademark scan
    has_ios = any(FORMAT_SPECS[f]["store"] == "apple-app-store" for f in formats if f in FORMAT_SPECS)
    has_play = any(FORMAT_SPECS[f]["store"] == "google-play" for f in formats if f in FORMAT_SPECS)
    has_verified_source = bool(brief.get("verified_rating_source"))

    for field, text in _collect_copy_fields(brief):
        for rule_id, pat, reason in SUPERLATIVE_PATTERNS:
            m = pat.search(text)
            if m:
                hit = {
                    "severity": "high",
                    "code": rule_id,
                    "field": field,
                    "match": m.group(0).strip(),
                    "message": reason,
                }
                compliance_hits.append(hit)

        rm = RATING_CLAIM_RE.search(text)
        if rm and not has_verified_source:
            compliance_hits.append({
                "severity": "high",
                "code": "unverified_rating_or_award",
                "field": field,
                "match": rm.group(0).strip(),
                "message": "Store rating or editorial award claim without verified_rating_source in brief.",
            })

        # Cross-store trademark conflict check (only skip share_headline/availability)
        if not field.startswith("share_"):
            if has_ios and not field.startswith("feature_"):
                am = APPLE_STORE_FORBIDDEN_RE.search(text)
                if am:
                    compliance_hits.append({
                        "severity": "high",
                        "code": "cross_store_trademark_ios",
                        "field": field,
                        "match": am.group(0).strip(),
                        "message": "Apple App Store screenshots must not mention Android / Google Play or imply Apple endorsement.",
                    })
            if has_play:
                gm = GOOGLE_PLAY_FORBIDDEN_RE.search(text)
                if gm:
                    compliance_hits.append({
                        "severity": "high",
                        "code": "cross_store_trademark_play",
                        "field": field,
                        "match": gm.group(0).strip(),
                        "message": "Google Play screenshots must not mention App Store / iPhone / iOS or imply Google endorsement.",
                    })

    # 2. Readability & CJK/Latin headline length check
    hl_limit = 22 if _is_cjk_lang(lang) else 46
    sub_limit = 42 if _is_cjk_lang(lang) else 96
    for s in slides:
        hl = s.get("headline") or ""
        sub = s.get("subheadline") or ""
        if len(hl) > hl_limit:
            warnings.append({
                "code": "headline_length",
                "field": f"slide.{s['id']}.headline",
                "message": f"Headline length {len(hl)} exceeds recommended {hl_limit} chars for store thumbnail legibility.",
            })
        if len(sub) > sub_limit:
            warnings.append({
                "code": "subheadline_length",
                "field": f"slide.{s['id']}.subheadline",
                "message": f"Subheadline length {len(sub)} exceeds recommended {sub_limit} chars.",
            })

    # 3. Screenshot resolution, upscale > 1.35x & aspect ratio distortion check
    needed_slots: list[tuple[str, str, int, int, str]] = []
    for fmt in formats:
        spec = FORMAT_SPECS.get(fmt)
        if not spec:
            continue
        vw, vh = spec["viewport_w"], spec["viewport_h"]
        if fmt in ("ios-iphone-69", "ios-iphone-65", "play-phone"):
            for s in slides:
                needed_slots.append((fmt, s["screenshot_slot"], vw, vh, s["fit"]))
                if s["layout"] == "dual" and s.get("secondary_screenshot_slot"):
                    needed_slots.append((fmt, s["secondary_screenshot_slot"], int(vw * 0.72), int(vh * 0.72), s["fit"]))
        elif fmt == "ios-ipad-13":
            for t in brief.get("tablet_slides") or []:
                needed_slots.append((fmt, t["screenshot_slot"], vw, vh, t["fit"]))
        elif fmt == "play-feature":
            needed_slots.append((fmt, brief["feature_screenshot_slot"], vw, vh, "cover"))
        elif fmt == "share-og":
            needed_slots.append((fmt, brief["feature_screenshot_slot"], vw, vh, "cover"))
            if brief.get("share_secondary_slot"):
                needed_slots.append((fmt, brief["share_secondary_slot"], int(vw * 0.85), int(vh * 0.85), "cover"))

    seen_pairs: set[tuple[str, str]] = set()
    for fmt, slot_id, req_w, req_h, fit_mode in needed_slots:
        if (fmt, slot_id) in seen_pairs:
            continue
        seen_pairs.add((fmt, slot_id))
        meta = asset_meta.get(slot_id)
        if not isinstance(meta, dict) or not meta.get("width") or not meta.get("height"):
            resolution_checks.append({
                "format": fmt,
                "slot_id": slot_id,
                "status": "missing",
                "required_px": f"{req_w}x{req_h}",
                "source_px": None,
                "upscale_ratio": None,
                "fit": fit_mode,
            })
            warnings.append({
                "code": "missing_screenshot_asset",
                "field": f"{fmt}:{slot_id}",
                "message": f"No local screenshot bound for slot '{slot_id}' (rendering clean placeholder frame).",
            })
            continue

        sw = int(meta["width"])
        sh = int(meta["height"])
        up_w = req_w / float(max(1, sw))
        up_h = req_h / float(max(1, sh))
        upscale = round(max(up_w, up_h) if fit_mode == "cover" else min(up_w, up_h), 2)
        src_ar = sw / float(max(1, sh))
        slot_ar = req_w / float(max(1, req_h))
        ar_ratio = round(max(src_ar / slot_ar, slot_ar / src_ar), 2)

        status = "ok"
        if upscale > UPSCALE_WARN_LIMIT:
            status = "upscale_warning"
            warnings.append({
                "code": "screenshot_upscale_warning",
                "field": f"{fmt}:{slot_id}",
                "message": f"Slot '{slot_id}' ({sw}x{sh}) upscales {upscale}x into {fmt} viewport ({req_w}x{req_h}, > {UPSCALE_WARN_LIMIT}x threshold).",
            })
        if ar_ratio > ASPECT_MISMATCH_LIMIT:
            if status == "ok":
                status = "aspect_warning"
            warnings.append({
                "code": "screenshot_aspect_mismatch",
                "field": f"{fmt}:{slot_id}",
                "message": f"Slot '{slot_id}' aspect ({sw}x{sh}) differs {ar_ratio}x from {fmt} device viewport ({req_w}x{req_h}); object-fit:{fit_mode} prevents stretching.",
            })

        resolution_checks.append({
            "format": fmt,
            "slot_id": slot_id,
            "status": status,
            "required_px": f"{req_w}x{req_h}",
            "source_px": f"{sw}x{sh}",
            "upscale_ratio": upscale,
            "aspect_mismatch_ratio": ar_ratio,
            "fit": fit_mode,
        })

    if strict_compliance and compliance_hits:
        for h in compliance_hits:
            blocking.append({
                "code": f"strict_{h['code']}",
                "field": h["field"],
                "message": f"[strict-compliance] {h['message']} (matched: {h['match']!r})",
            })

    status = "blocked" if blocking else ("warn" if (compliance_hits or warnings) else "pass")
    report = {
        "status": status,
        "app_name": brief.get("app_name", ""),
        "lang": lang,
        "formats": formats,
        "strict_compliance": bool(strict_compliance),
        "blocking_count": len(blocking),
        "compliance_hit_count": len(compliance_hits),
        "warning_count": len(warnings),
        "blocking": blocking,
        "compliance_hits": compliance_hits,
        "warnings": warnings,
        "resolution_checks": resolution_checks,
        "contrast": contrast_info,
        "disclaimer": (
            "Automated pre-publish self-check for Apple App Store, Google Play, and ad-wording hygiene. "
            "Not formal legal advice; developers remain responsible for store review compliance."
        ),
    }

    md_lines = [
        f"# App Store Screenshot Kit — Compliance & Readability Report ({brief.get('app_name') or 'Untitled'})",
        "",
        f"- **Status:** `{status.upper()}` | **Language:** `{lang}` | **Theme:** `{contrast_info['theme']}` | **Strict Compliance:** `{strict_compliance}`",
        f"- **Blocking Errors:** `{len(blocking)}` | **Store/Ad Policy Hits:** `{len(compliance_hits)}` | **Resolution/Readability Warnings:** `{len(warnings)}`",
        f"- **WCAG 2.1 Contrast:** ink/bg `{contrast_info['ink_vs_bg']}:1`, muted/bg `{contrast_info['muted_vs_bg']}:1`, accent-text/bg `{contrast_info['accent_text_vs_bg']}:1`",
        "",
    ]
    if blocking:
        md_lines += ["## Blocking Errors", ""]
        for b in blocking:
            md_lines.append(f"- `{b['code']}` (`{b['field']}`): {b['message']}")
        md_lines.append("")
    if compliance_hits:
        md_lines += ["## Store Policy & Ad-Wording Hits", ""]
        for h in compliance_hits:
            md_lines.append(f"- **[{h['severity'].upper()}]** `{h['code']}` at `{h['field']}` (matched `{h['match']}`): {h['message']}")
        md_lines.append("")
    else:
        md_lines += ["## Store Policy & Ad-Wording Hits", "", "- None detected across superlatives, cross-store trademarks, or unverified ratings.", ""]

    if resolution_checks:
        md_lines += [
            "## Screenshot Resolution & Aspect Integrity",
            "",
            "| Format | Slot | Source px | Viewport px | Upscale | Fit | Status |",
            "|---|---|---|---|---|---|---|",
        ]
        for rc in resolution_checks:
            up_str = f"{rc['upscale_ratio']}x" if rc["upscale_ratio"] is not None else "-"
            md_lines.append(
                f"| `{rc['format']}` | `{rc['slot_id']}` | {rc['source_px'] or 'missing'} | {rc['required_px']} | {up_str} | `{rc['fit']}` | `{rc['status']}` |"
            )
        md_lines.append("")

    if warnings:
        md_lines += ["## Warnings", ""]
        for w in warnings:
            md_lines.append(f"- `{w['code']}` (`{w['field']}`): {w['message']}")
        md_lines.append("")

    md_lines.append(f"> {report['disclaimer']}")
    return report, "\n".join(md_lines) + "\n"
