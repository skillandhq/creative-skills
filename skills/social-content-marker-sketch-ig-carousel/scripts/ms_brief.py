"""Brief loader, schema validator, contrast checker, and compliance auditor for Marker Sketch IG Carousel."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True

VALID_LANGS = ("en", "zh", "ja", "ko")
VALID_RATIOS = ("3x4", "4x5")
VALID_LAYOUTS = ("sticky-callout", "sketch-steps", "compare-notes", "annotated-card")
VALID_FIGURES = (
    "pointing",
    "lightbulb",
    "magnifying",
    "checklist",
    "building",
    "compare",
    "celebrate",
    "waving",
)
VALID_ICONS = (
    "lightbulb",
    "shield",
    "checklist",
    "folder",
    "magnifier",
    "rocket",
    "compass",
    "gear",
    "globe",
    "clock",
    "book",
    "sparkle",
    "target",
    "lock",
    "layers",
    "chat",
    "pen",
    "bookmark",
    "code",
    "chart",
    "puzzle",
    "arrow_loop",
    "flag",
    "heart_note",
)

HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
STAT_RE = re.compile(r"\b\d+(?:\.\d+)?\s*(?:%|x\b|X\b|k\b|K\b|M\b|B\b|\+|倍|万|亿|万円|원(?![가-힣]))")

DEFAULT_UI = {
    "en": {
        "swipe": "SWIPE",
        "recap_badge": "RECAP",
        "avoid_default": "Skip this",
        "prefer_default": "Do this",
        "note_default": "Quick note",
        "cta_label": "NEXT STEP",
        "point_prefix": "POINT",
    },
    "zh": {
        "swipe": "左滑继续",
        "recap_badge": "总结",
        "avoid_default": "少这样做",
        "prefer_default": "改这样做",
        "note_default": "手写便签",
        "cta_label": "行动提示",
        "point_prefix": "要点",
    },
    "ja": {
        "swipe": "スワイプ",
        "recap_badge": "まとめ",
        "avoid_default": "避けたい例",
        "prefer_default": "おすすめ",
        "note_default": "メモ",
        "cta_label": "次のステップ",
        "point_prefix": "ポイント",
    },
    "ko": {
        "swipe": "넘겨보기",
        "recap_badge": "요약",
        "avoid_default": "피할 방식",
        "prefer_default": "추천 방식",
        "note_default": "메모",
        "cta_label": "다음 단계",
        "point_prefix": "포인트",
    },
}


class BriefError(Exception):
    """Raised when the user's brief JSON is missing required data or violates safety/style limits."""


def load_style_tokens(skill_dir: Path) -> dict:
    path = skill_dir / "assets" / "styles" / "marker-sketch.json"
    return json.loads(path.read_text(encoding="utf-8"))


def load_wordlists(skill_dir: Path) -> dict:
    path = skill_dir / "assets" / "wordlists.json"
    if not path.is_file():
        return {"engagement_bait": {}, "superlative_ad_claims": {}}
    return json.loads(path.read_text(encoding="utf-8"))


# ------------------------------------------------------------------ WCAG contrast math

def _srgb_channel(val: int) -> float:
    c = val / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def relative_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return 0.2126 * _srgb_channel(r) + 0.7152 * _srgb_channel(g) + 0.0722 * _srgb_channel(b)


def contrast_ratio(c1: str, c2: str) -> float:
    l1, l2 = relative_luminance(c1), relative_luminance(c2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def mix_hex(c1: str, c2: str, t: float) -> str:
    h1, h2 = c1.lstrip("#"), c2.lstrip("#")
    r = round(int(h1[0:2], 16) * (1 - t) + int(h2[0:2], 16) * t)
    g = round(int(h1[2:4], 16) * (1 - t) + int(h2[2:4], 16) * t)
    b = round(int(h1[4:6], 16) * (1 - t) + int(h2[4:6], 16) * t)
    return "#%02X%02X%02X" % (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))


def resolve_palette(tokens: dict, palette_name: str, accent_override: str | None = None) -> dict:
    palettes = tokens["palettes"]
    if palette_name not in palettes:
        raise BriefError(
            "Unknown palette %r. Choose one of: %s." % (palette_name, ", ".join(palettes.keys()))
        )
    pal = dict(palettes[palette_name])
    pal["id"] = palette_name

    if accent_override:
        cand = accent_override.strip()
        if not HEX_RE.match(cand):
            raise BriefError("Invalid --accent color %r. Use 6-digit hex like #0F7A5A." % accent_override)
        pal["accent"] = cand.upper()
        on_white = contrast_ratio("#FFFFFF", pal["accent"])
        on_dark = contrast_ratio("#151A18", pal["accent"])
        pal["on_accent"] = "#FFFFFF" if on_white >= on_dark else "#151A18"
        if pal["mode"] == "light":
            pal["sticky_accent"] = pal["accent"]
            pal["wash"] = mix_hex(pal["accent"], pal["paper"], 0.84)
            pal["highlight"] = mix_hex(pal["accent"], pal["paper"], 0.68)
        else:
            pal["wash"] = mix_hex(pal["accent"], pal["paper"], 0.72)
            pal["highlight"] = mix_hex(pal["accent"], pal["paper"], 0.62)

    ink_on_paper = contrast_ratio(pal["ink"], pal["paper"])
    ink_on_card = contrast_ratio(pal["ink"], pal["card"])
    muted_on_paper = contrast_ratio(pal["muted"], pal["paper"])
    accent_on_paper = contrast_ratio(pal["accent"], pal["paper"])
    accent_on_card = contrast_ratio(pal["accent"], pal["card"])
    on_accent_ratio = contrast_ratio(pal["on_accent"], pal["accent"])
    sticky_ratio = contrast_ratio(pal["sticky_ink"], pal["sticky"])
    hi_ratio = contrast_ratio(pal["ink"], pal["highlight"])

    errors = []
    if ink_on_paper < 7.0 or ink_on_card < 7.0:
        errors.append("Ink contrast is too low (paper %.2f:1, card %.2f:1; need >= 7.0:1)." % (ink_on_paper, ink_on_card))
    if muted_on_paper < 4.5:
        errors.append("Muted text contrast %.2f:1 on paper is below WCAG AA 4.5:1." % muted_on_paper)
    if accent_on_paper < 4.5 or accent_on_card < 4.5:
        errors.append(
            "Accent %s contrast is %.2f:1 on paper and %.2f:1 on card (need >= 4.5:1; pick a %s accent)."
            % (pal["accent"], accent_on_paper, accent_on_card, "darker" if pal["mode"] == "light" else "brighter")
        )
    if on_accent_ratio < 4.5:
        errors.append("Badge text contrast %.2f:1 on accent %s is below 4.5:1." % (on_accent_ratio, pal["accent"]))
    if sticky_ratio < 7.0:
        errors.append("Sticky-note text contrast %.2f:1 is below 7.0:1." % sticky_ratio)
    if hi_ratio < 4.5:
        errors.append("Highlighted text contrast %.2f:1 is below 4.5:1." % hi_ratio)

    if errors:
        raise BriefError("Palette contrast check failed:\n- " + "\n- ".join(errors))

    pal["contrast"] = {
        "ink_on_paper": round(ink_on_paper, 2),
        "ink_on_card": round(ink_on_card, 2),
        "muted_on_paper": round(muted_on_paper, 2),
        "accent_on_paper": round(accent_on_paper, 2),
        "accent_on_card": round(accent_on_card, 2),
        "on_accent": round(on_accent_ratio, 2),
        "sticky_ink_on_sticky": round(sticky_ratio, 2),
        "ink_on_highlight": round(hi_ratio, 2),
    }
    return pal


# ------------------------------------------------------------------ text helpers

def _clean(value) -> str:
    return str(value or "").strip()


def _strip_markers(text: str) -> str:
    return text.replace("*", "")


def _check_len(label: str, text: str, limit: int, errors: list[str]) -> None:
    plain = _strip_markers(text)
    if len(plain) > limit:
        errors.append("%s is too long (%d chars; keep <= %d chars)." % (label, len(plain), limit))


def _scan_compliance(texts: list[tuple[str, str]], lang: str, wordlists: dict, errors: list[str], warnings: list[str]) -> None:
    bait = list(wordlists.get("engagement_bait", {}).get(lang, []))
    if lang != "en":
        bait += list(wordlists.get("engagement_bait", {}).get("en", []))
    ads = list(wordlists.get("superlative_ad_claims", {}).get(lang, []))

    for label, raw in texts:
        low = raw.lower()
        for phrase in bait:
            if phrase.lower() in low:
                errors.append("%s contains engagement-bait wording (%r). Replace with a calm save/reflection CTA." % (label, phrase))
        for phrase in ads:
            if phrase in raw:
                warnings.append("%s contains absolute ad-claim wording (%r); review for local advertising rules." % (label, phrase))


def _scan_numbers(texts: list[tuple[str, str]], allowed: set[str], sources: list[str], errors: list[str]) -> None:
    for label, raw in texts:
        for match in STAT_RE.finditer(raw):
            token = match.group(0).strip()
            if token in allowed or any(token in s for s in sources):
                continue
            errors.append(
                "%s uses quantified figure %r without a matching entry in 'sources' or 'allowed_numbers'. "
                "Add its source or remove unverified figures." % (label, token)
            )


def load_and_validate(
    brief_path: Path,
    tokens: dict,
    wordlists: dict,
    *,
    lang_override: str | None = None,
    palette_override: str | None = None,
    accent_override: str | None = None,
    allow_extended: bool = False,
) -> tuple[dict, dict, list[str]]:
    if not brief_path.is_file():
        raise BriefError("Brief file not found: %s" % brief_path)
    try:
        raw = json.loads(brief_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BriefError("Could not parse brief JSON %s: %s" % (brief_path, exc))
    if not isinstance(raw, dict):
        raise BriefError("Brief root must be a JSON object.")

    errors: list[str] = []
    warnings: list[str] = []

    lang = (lang_override or _clean(raw.get("lang")) or "en").lower()
    if lang not in VALID_LANGS:
        errors.append("Unsupported language %r. Use one of: %s." % (lang, ", ".join(VALID_LANGS)))
        lang = "en"

    palette_name = (palette_override or _clean(raw.get("palette")) or tokens["default_palette"]).lower()
    palette = resolve_palette(tokens, palette_name, accent_override=accent_override)

    handle = _clean(raw.get("handle"))
    if not handle:
        errors.append("Missing required 'handle' (e.g. '@your.account'). Provide your real handle.")
    elif not handle.startswith("@"):
        handle = "@" + handle

    topic = _clean(raw.get("topic"))
    if not topic:
        errors.append("Missing required 'topic' (the core concept for this explainer carousel).")

    series = _clean(raw.get("series")) or DEFAULT_UI[lang]["point_prefix"]

    # Budgets scale cleanly between Latin and CJK
    is_cjk = lang in ("zh", "ja", "ko")
    b_cover_title = 46 if is_cjk else 72
    b_cover_sub = 90 if is_cjk else 150
    b_pt_title = 42 if is_cjk else 66
    b_pt_body = 140 if is_cjk else 230
    b_bullet = 75 if is_cjk else 115
    b_sticky = 85 if is_cjk else 135
    b_step_detail = 42 if is_cjk else 72
    b_summary_item = 62 if is_cjk else 96

    cover_raw = raw.get("cover") if isinstance(raw.get("cover"), dict) else {}
    cover = {
        "eyebrow": _clean(cover_raw.get("eyebrow")) or series,
        "title": _clean(cover_raw.get("title")) or topic,
        "subtitle": _clean(cover_raw.get("subtitle")),
        "hook_note": _clean(cover_raw.get("hook_note")),
        "figure": _clean(cover_raw.get("figure")) or "pointing",
        "icon": _clean(cover_raw.get("icon")) or "pen",
    }
    if not cover["title"]:
        errors.append("Missing 'cover.title'.")
    if not cover["subtitle"]:
        errors.append("Missing 'cover.subtitle' (one clear sentence explaining why the reader should swipe).")
    if cover["figure"] not in VALID_FIGURES:
        errors.append("Unknown cover.figure %r. Valid figures: %s." % (cover["figure"], ", ".join(VALID_FIGURES)))
    if cover["icon"] not in VALID_ICONS:
        errors.append("Unknown cover.icon %r." % cover["icon"])
    _check_len("cover.title", cover["title"], b_cover_title, errors)
    _check_len("cover.subtitle", cover["subtitle"], b_cover_sub, errors)
    if cover["hook_note"]:
        _check_len("cover.hook_note", cover["hook_note"], b_sticky, errors)

    points_raw = raw.get("points")
    if not isinstance(points_raw, list):
        errors.append("Missing required 'points' list (3-7 key points by default, or 0-18 with --allow-extended).")
        points_raw = []
    else:
        min_pts = 0 if allow_extended else 3
        max_pts = 18 if allow_extended else 7
        if len(points_raw) < min_pts or len(points_raw) > max_pts:
            errors.append(
                "Expected %d-%d key points (%d-%d slides total), got %d points%s."
                % (
                    min_pts,
                    max_pts,
                    min_pts + 2,
                    max_pts + 2,
                    len(points_raw),
                    "" if allow_extended else " (pass --allow-extended for 2-20 slides)",
                )
            )

    auto_layouts = ("sticky-callout", "compare-notes", "sketch-steps", "annotated-card")
    auto_figures = ("lightbulb", "magnifying", "checklist", "building", "compare", "pointing", "celebrate")
    auto_icons = ("lightbulb", "shield", "folder", "checklist", "globe", "target", "rocket")

    points: list[dict] = []
    for idx, item in enumerate(points_raw):
        pnum = idx + 1
        if not isinstance(item, dict):
            errors.append("points[%d] must be a JSON object." % idx)
            continue
        layout = _clean(item.get("layout")) or auto_layouts[idx % len(auto_layouts)]
        if layout not in VALID_LAYOUTS:
            errors.append("points[%d].layout %r invalid. Choose from: %s." % (idx, layout, ", ".join(VALID_LAYOUTS)))
            layout = "sticky-callout"
        title = _clean(item.get("title"))
        body = _clean(item.get("body"))
        if not title:
            errors.append("points[%d] is missing 'title'." % idx)
        if not body:
            errors.append("points[%d] is missing 'body'." % idx)
        _check_len("points[%d].title" % idx, title, b_pt_title, errors)
        _check_len("points[%d].body" % idx, body, b_pt_body, errors)

        fig = _clean(item.get("figure")) or auto_figures[idx % len(auto_figures)]
        if fig not in VALID_FIGURES:
            errors.append("points[%d].figure %r is invalid." % (idx, fig))
            fig = "pointing"
        icon = _clean(item.get("icon")) or auto_icons[idx % len(auto_icons)]
        if icon not in VALID_ICONS:
            errors.append("points[%d].icon %r is invalid." % (idx, icon))
            icon = "lightbulb"

        bullets = [_clean(b) for b in (item.get("bullets") or []) if _clean(b)]
        if len(bullets) > 4:
            errors.append("points[%d].bullets has %d items; keep <= 4 for mobile readability." % (idx, len(bullets)))
        for b_idx, b_txt in enumerate(bullets):
            _check_len("points[%d].bullets[%d]" % (idx, b_idx), b_txt, b_bullet, errors)

        steps_clean = []
        if layout == "sketch-steps":
            raw_steps = item.get("steps") or []
            if not isinstance(raw_steps, list) or not (2 <= len(raw_steps) <= 3):
                errors.append("points[%d] uses 'sketch-steps' and needs 2-3 'steps' items." % idx)
            else:
                for s_idx, st in enumerate(raw_steps):
                    if not isinstance(st, dict) or not _clean(st.get("title")):
                        errors.append("points[%d].steps[%d] needs a 'title'." % (idx, s_idx))
                        continue
                    s_icon = _clean(st.get("icon")) or auto_icons[(idx + s_idx) % len(auto_icons)]
                    if s_icon not in VALID_ICONS:
                        s_icon = "sparkle"
                    s_detail = _clean(st.get("detail"))
                    _check_len("points[%d].steps[%d].detail" % (idx, s_idx), s_detail, b_step_detail, errors)
                    steps_clean.append({"title": _clean(st.get("title")), "detail": s_detail, "icon": s_icon})

        avoid_items = [_clean(x) for x in (item.get("avoid_items") or []) if _clean(x)]
        prefer_items = [_clean(x) for x in (item.get("prefer_items") or []) if _clean(x)]
        if layout == "compare-notes":
            if not (1 <= len(avoid_items) <= 3) or not (1 <= len(prefer_items) <= 3):
                errors.append("points[%d] uses 'compare-notes' and needs 1-3 'avoid_items' and 1-3 'prefer_items'." % idx)
            for c_idx, c_txt in enumerate(avoid_items):
                _check_len("points[%d].avoid_items[%d]" % (idx, c_idx), c_txt, b_bullet, errors)
            for c_idx, c_txt in enumerate(prefer_items):
                _check_len("points[%d].prefer_items[%d]" % (idx, c_idx), c_txt, b_bullet, errors)

        annotations_clean = []
        if layout == "annotated-card":
            raw_ann = item.get("annotations") or []
            if not isinstance(raw_ann, list) or not (2 <= len(raw_ann) <= 4):
                errors.append("points[%d] uses 'annotated-card' and needs 2-4 'annotations' items." % idx)
            else:
                for a_idx, an in enumerate(raw_ann):
                    if not isinstance(an, dict) or not _clean(an.get("label")):
                        errors.append("points[%d].annotations[%d] needs a 'label'." % (idx, a_idx))
                        continue
                    a_note = _clean(an.get("note"))
                    _check_len("points[%d].annotations[%d].note" % (idx, a_idx), a_note, b_bullet, errors)
                    annotations_clean.append(
                        {
                            "badge": _clean(an.get("badge")) or ("0%d" % (a_idx + 1)),
                            "label": _clean(an.get("label")),
                            "note": a_note,
                        }
                    )

        sticky_note = _clean(item.get("sticky_note"))
        if sticky_note:
            _check_len("points[%d].sticky_note" % idx, sticky_note, b_sticky, errors)

        points.append(
            {
                "number": pnum,
                "layout": layout,
                "tag": _clean(item.get("tag")) or ("%s %02d" % (DEFAULT_UI[lang]["point_prefix"], pnum)),
                "title": title,
                "body": body,
                "bullets": bullets,
                "steps": steps_clean,
                "avoid_label": _clean(item.get("avoid_label")) or DEFAULT_UI[lang]["avoid_default"],
                "avoid_items": avoid_items,
                "prefer_label": _clean(item.get("prefer_label")) or DEFAULT_UI[lang]["prefer_default"],
                "prefer_items": prefer_items,
                "annotations": annotations_clean,
                "card_title": _clean(item.get("card_title")),
                "sticky_label": _clean(item.get("sticky_label")) or DEFAULT_UI[lang]["note_default"],
                "sticky_note": sticky_note,
                "circle_word": _clean(item.get("circle_word")),
                "figure": fig,
                "icon": icon,
            }
        )

    sum_raw = raw.get("summary") if isinstance(raw.get("summary"), dict) else {}
    sum_items = [_clean(x) for x in (sum_raw.get("items") or []) if _clean(x)]
    if not sum_items and points:
        sum_items = [_strip_markers(p["title"]) for p in points]
    for s_idx, s_txt in enumerate(sum_items):
        _check_len("summary.items[%d]" % s_idx, s_txt, b_summary_item, errors)

    summary = {
        "eyebrow": _clean(sum_raw.get("eyebrow")) or DEFAULT_UI[lang]["recap_badge"],
        "title": _clean(sum_raw.get("title")),
        "items": sum_items,
        "cta_label": _clean(sum_raw.get("cta_label")) or DEFAULT_UI[lang]["cta_label"],
        "cta_title": _clean(sum_raw.get("cta_title")),
        "cta_detail": _clean(sum_raw.get("cta_detail")),
        "figure": _clean(sum_raw.get("figure")) or "waving",
    }
    if not summary["title"]:
        errors.append("Missing 'summary.title'.")
    if not summary["cta_title"]:
        errors.append("Missing 'summary.cta_title' (calm, concrete closing action).")
    if summary["figure"] not in VALID_FIGURES:
        errors.append("Unknown summary.figure %r." % summary["figure"])
    _check_len("summary.title", summary["title"], b_pt_title, errors)
    _check_len("summary.cta_title", summary["cta_title"], b_sticky, errors)
    if summary["cta_detail"]:
        _check_len("summary.cta_detail", summary["cta_detail"], b_sticky, errors)

    total_slides = len(points) + 2

    copy_raw = raw.get("copy") if isinstance(raw.get("copy"), dict) else {}
    ig_caption = _clean(copy_raw.get("instagram_caption"))
    hashtags = [_clean(h) for h in (copy_raw.get("hashtags") or []) if _clean(h)]
    threads_post = _clean(copy_raw.get("threads_post"))
    alt_texts = [_clean(a) for a in (copy_raw.get("alt_texts") or []) if _clean(a)]

    if not ig_caption:
        errors.append("Missing 'copy.instagram_caption'.")
    else:
        first_line = ig_caption.splitlines()[0].strip()
        if len(first_line) > 125:
            errors.append("Instagram caption first line is %d chars (keep <= 125 so the hook stays visible before '... more')." % len(first_line))
        if len(ig_caption) > 2200:
            errors.append("Instagram caption is %d chars (Instagram limit is 2,200 chars)." % len(ig_caption))

    if not (3 <= len(hashtags) <= 5):
        errors.append("Provide 3-5 hashtags in 'copy.hashtags' (got %d)." % len(hashtags))
    else:
        for h_idx, tag in enumerate(hashtags):
            if not tag.startswith("#") or " " in tag:
                errors.append("copy.hashtags[%d] %r must start with '#' and contain no spaces." % (h_idx, tag))

    if not threads_post:
        errors.append("Missing 'copy.threads_post' (keep <= 500 chars for Threads).")
    elif len(threads_post) > 500:
        errors.append("copy.threads_post is %d chars (Threads limit is 500 chars)." % len(threads_post))

    if len(alt_texts) != total_slides:
        errors.append(
            "copy.alt_texts must have exactly %d entries (one per slide), got %d." % (total_slides, len(alt_texts))
        )
    else:
        for a_idx, alt in enumerate(alt_texts):
            if len(alt) > 160:
                warnings.append("copy.alt_texts[%d] is %d chars (recommended <= 140 chars for concise screen-reader pacing)." % (a_idx, len(alt)))

    sources = [_clean(s) for s in (raw.get("sources") or []) if _clean(s)]
    allowed_numbers = {_clean(n) for n in (raw.get("allowed_numbers") or []) if _clean(n)}

    # Collect text for compliance & number provenance audit
    all_texts: list[tuple[str, str]] = [
        ("cover.title", cover["title"]),
        ("cover.subtitle", cover["subtitle"]),
        ("cover.hook_note", cover["hook_note"]),
        ("summary.title", summary["title"]),
        ("summary.cta_title", summary["cta_title"]),
        ("summary.cta_detail", summary["cta_detail"]),
        ("copy.instagram_caption", ig_caption),
        ("copy.threads_post", threads_post),
    ]
    for p in points:
        pref = "points[%d]" % (p["number"] - 1)
        all_texts.append((pref + ".title", p["title"]))
        all_texts.append((pref + ".body", p["body"]))
        all_texts.append((pref + ".sticky_note", p["sticky_note"]))
        for b in p["bullets"]:
            all_texts.append((pref + ".bullets", b))
        for st in p["steps"]:
            all_texts.append((pref + ".steps", st["title"] + " " + st["detail"]))
        for c in p["avoid_items"] + p["prefer_items"]:
            all_texts.append((pref + ".compare", c))
        for an in p["annotations"]:
            all_texts.append((pref + ".annotations", an["label"] + " " + an["note"]))

    _scan_compliance(all_texts, lang, wordlists, errors, warnings)
    _scan_numbers(all_texts, allowed_numbers, sources, errors)

    ai_raw = raw.get("ai_disclosure") if isinstance(raw.get("ai_disclosure"), dict) else {}
    uses_photo_ai = bool(ai_raw.get("uses_photorealistic_ai_images", False))
    ai_note = _clean(ai_raw.get("note")) or (
        "Photorealistic AI imagery flagged: enable Meta's 'AI info' label on Instagram and Threads before posting."
        if uses_photo_ai
        else "All slides are rendered locally via HTML/CSS/SVG vector code; no photorealistic AI imagery is included."
    )
    if uses_photo_ai:
        warnings.append("Meta AI disclosure reminder: apply the 'AI info' label in Instagram/Threads before publishing.")
    if lang in ("ja", "ko"):
        warnings.append("Native review reminder: have a native %s speaker review slide copy and captions before posting." % ("Japanese" if lang == "ja" else "Korean"))

    if errors:
        raise BriefError("Brief validation failed:\n- " + "\n- ".join(errors))

    brief = {
        "lang": lang,
        "palette": palette["id"],
        "handle": handle,
        "series": series,
        "topic": topic,
        "cover": cover,
        "points": points,
        "summary": summary,
        "total_slides": total_slides,
        "sources": sources,
        "allowed_numbers": sorted(allowed_numbers),
        "copy": {
            "instagram_caption": ig_caption,
            "hashtags": hashtags,
            "threads_post": threads_post,
            "alt_texts": alt_texts,
        },
        "ai_disclosure": {
            "uses_photorealistic_ai_images": uses_photo_ai,
            "note": ai_note,
        },
        "ui": DEFAULT_UI[lang],
    }
    return brief, palette, warnings
