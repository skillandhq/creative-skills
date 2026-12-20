"""Pure-function brief schema, privacy/PII, attribution, and 4-language validator for SOC-230.

Zero filesystem I/O, zero network, zero third-party imports.
"""

from __future__ import annotations

import re
from typing import Any

from .styles import CARD_FORMATS, CHANNEL_FORMAT_IDS

VALID_LANGS = ("en", "zh", "ja", "ko")
VALID_CARD_RATIOS = ("3x4", "1x1")
VALID_CLEARANCES = ("approved", "anonymized", "pending", "denied")

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
CN_MOBILE_RE = re.compile(r"(?<!\d)(?:\+?86[\s-]?)?1[3-9]\d[\s-]?\d{4}[\s-]?\d{4}(?!\d)")
INTL_PHONE_RE = re.compile(
    r"(?<!\d)(?:\+\d{1,3}[\s-]?)?(?:\(\d{2,4}\)|\d{2,4})[\s-]\d{3,4}[\s-]\d{4}(?!\d)"
)
ID_NUMBER_RE = re.compile(r"(?<!\d)\d{15}(?:\d{2}[\dXx])?(?!\d)")
PRIVATE_HANDLE_RE = re.compile(
    r"(?:微信(?:号)?|wechat|wx|line\s*id|kakao\s*id|phone|tel|手机(?:号)?)\s*[:：]\s*[A-Za-z0-9_+-]{5,}",
    re.IGNORECASE,
)

SPAM_PATTERNS = (
    re.compile(r"\b(?:bulk[\s-]?add|auto[\s-]?dm|mass[\s-]?dm|group[\s-]?blast|scrape\s+members?)\b", re.I),
    re.compile(r"\bcomment\s+[\"']?(?:yes|me|link|1)[\"']?\s+to\s+get\b", re.I),
    re.compile(r"\btag\s+\d+\s+friends?\b", re.I),
    re.compile(r"批量拉群|自动加群|强制拉人|群发骚扰|机器人群发|自动群发"),
    re.compile(r"评论区?(?:扣|回复|留言)\s*[1一YESyes要领]|转发抽(?:奖|送)"),
)

COPY_LIMITS: dict[str, dict[str, int]] = {
    "en": {
        "headline": 86,
        "subtitle": 180,
        "highlight_title": 92,
        "highlight_summary": 200,
        "quote_text": 200,
        "resource_title": 84,
        "resource_note": 150,
        "event_title": 84,
        "event_detail": 140,
        "action_title": 84,
        "action_detail": 170,
    },
    "zh": {
        "headline": 38,
        "subtitle": 88,
        "highlight_title": 44,
        "highlight_summary": 105,
        "quote_text": 100,
        "resource_title": 40,
        "resource_note": 80,
        "event_title": 40,
        "event_detail": 72,
        "action_title": 40,
        "action_detail": 88,
    },
    "ja": {
        "headline": 44,
        "subtitle": 100,
        "highlight_title": 48,
        "highlight_summary": 115,
        "quote_text": 110,
        "resource_title": 44,
        "resource_note": 88,
        "event_title": 44,
        "event_detail": 80,
        "action_title": 42,
        "action_detail": 96,
    },
    "ko": {
        "headline": 44,
        "subtitle": 96,
        "highlight_title": 46,
        "highlight_summary": 110,
        "quote_text": 108,
        "resource_title": 44,
        "resource_note": 84,
        "event_title": 44,
        "event_detail": 78,
        "action_title": 42,
        "action_detail": 92,
    },
}


class BriefValidationError(ValueError):
    """Hard validation error (maps to CLI exit code 2 with zero partial outputs)."""

    def __init__(self, message: str, *, code: str = "invalid_brief") -> None:
        super().__init__(message)
        self.code = code


def detect_language(text: str) -> str:
    """Auto-detect en / zh / ja / ko from headline/body text."""
    if not text:
        return "en"
    if re.search(r"[\uAC00-\uD7A3]", text):
        return "ko"
    if re.search(r"[\u3040-\u30FF]", text):
        return "ja"
    if re.search(r"[\u4E00-\u9FFF]", text):
        return "zh"
    return "en"


def _clean_str(value: Any, field_name: str, *, required: bool = True) -> str:
    if value is None:
        if required:
            raise BriefValidationError(f"Missing required field: {field_name}.", code="missing_field")
        return ""
    if not isinstance(value, str):
        raise BriefValidationError(f"Field {field_name} must be a string.", code="invalid_type")
    cleaned = " ".join(value.strip().split())
    if required and not cleaned:
        raise BriefValidationError(f"Field {field_name} cannot be empty.", code="missing_field")
    return cleaned


def _scan_pii_hits(text: str, field_name: str) -> list[dict[str, str]]:
    """Detect raw personal email, phone, national ID, or private handle disclosures."""
    hits: list[dict[str, str]] = []
    if not text:
        return hits
    if EMAIL_RE.search(text):
        hits.append({"field": field_name, "kind": "email", "message": f"{field_name} contains an unredacted email address"})
    if CN_MOBILE_RE.search(text) or INTL_PHONE_RE.search(text):
        hits.append({"field": field_name, "kind": "phone", "message": f"{field_name} contains an unredacted phone number"})
    if ID_NUMBER_RE.search(text):
        hits.append({"field": field_name, "kind": "id_number", "message": f"{field_name} contains a long personal ID number"})
    if PRIVATE_HANDLE_RE.search(text):
        hits.append({"field": field_name, "kind": "private_handle", "message": f"{field_name} contains a private personal handle"})
    return hits


def _scan_spam_hits(text: str, field_name: str) -> list[dict[str, str]]:
    hits: list[dict[str, str]] = []
    if not text:
        return hits
    for pat in SPAM_PATTERNS:
        if pat.search(text):
            hits.append({
                "field": field_name,
                "kind": "spam_or_automation",
                "message": f"{field_name} contains disallowed bulk-messaging, scraping, or engagement-bait wording",
            })
            break
    return hits


def _check_clearance(raw_obj: dict[str, Any], field_name: str) -> str:
    clearance = str(raw_obj.get("attribution_clearance") or "approved").strip().lower()
    if clearance not in VALID_CLEARANCES:
        raise BriefValidationError(
            f"Invalid {field_name}.attribution_clearance {clearance!r}; use approved, anonymized, pending, or denied.",
            code="invalid_clearance",
        )
    if clearance == "denied":
        raise BriefValidationError(
            f"Member attribution clearance is 'denied' at {field_name}; remove or anonymize this member quote/entry before rendering.",
            code="attribution_denied",
        )
    return clearance


def _normalize_formats(raw_ratios: Any, raw_channels: Any) -> list[str]:
    formats: list[str] = []
    if isinstance(raw_ratios, str):
        parts = [p.strip().lower() for p in raw_ratios.split(",") if p.strip()]
    elif isinstance(raw_ratios, list):
        parts = [str(p).strip().lower() for p in raw_ratios if str(p).strip()]
    else:
        parts = ["3x4"]

    for item in parts:
        if item == "both":
            for r in VALID_CARD_RATIOS:
                if r not in formats:
                    formats.append(r)
        elif item in VALID_CARD_RATIOS:
            if item not in formats:
                formats.append(item)
        else:
            raise BriefValidationError(
                f"Unsupported card ratio {item!r}. Choose 3x4, 1x1, or both.",
                code="invalid_format",
            )

    if isinstance(raw_channels, str):
        ch_parts = [p.strip().lower() for p in raw_channels.split(",") if p.strip()]
    elif isinstance(raw_channels, list):
        ch_parts = [str(p).strip().lower() for p in raw_channels if str(p).strip()]
    else:
        ch_parts = []

    for item in ch_parts:
        if item == "all":
            for cid in CHANNEL_FORMAT_IDS:
                if cid not in formats:
                    formats.append(cid)
        elif item in CARD_FORMATS:
            if item not in formats:
                formats.append(item)
        else:
            valid_ch = ", ".join(CHANNEL_FORMAT_IDS)
            raise BriefValidationError(
                f"Unsupported channel size {item!r}. Choose from: {valid_ch}, or all.",
                code="invalid_format",
            )

    return formats or ["3x4"]


def validate_and_normalize(
    payload: dict[str, Any],
    profile: dict[str, Any],
) -> dict[str, Any]:
    """Validate and normalize a Bento Cards community digest payload."""
    if not isinstance(payload, dict):
        raise BriefValidationError("Brief payload must be a JSON object.")

    strict_privacy = bool(payload.get("strict_privacy", False))
    pii_approved = bool(payload.get("pii_approved", False))
    only_long = bool(payload.get("only_long", False))
    skip_overview = bool(payload.get("skip_overview", False))
    has_logo = bool(payload.get("has_logo", False))
    has_qr = bool(payload.get("has_qr", False))

    # Top-level clearance check
    top_clearance = _check_clearance(payload, "brief")

    # Community metadata (can fall back to community_profile)
    comm_raw = payload.get("community")
    if not isinstance(comm_raw, dict):
        comm_raw = {}
    comm_name = _clean_str(
        comm_raw.get("name") or profile.get("community_name"),
        "community.name",
        required=True,
    )
    community = {
        "name": comm_name,
        "handle": _clean_str(
            comm_raw.get("handle") or profile.get("community_handle"),
            "community.handle",
            required=False,
        ),
        "tagline": _clean_str(
            comm_raw.get("tagline") or profile.get("tagline"),
            "community.tagline",
            required=False,
        ),
        "footer_note": _clean_str(
            comm_raw.get("footer_note") or profile.get("footer_note"),
            "community.footer_note",
            required=False,
        ),
    }

    # Issue metadata
    issue_raw = payload.get("issue")
    if not isinstance(issue_raw, dict):
        raise BriefValidationError("Missing required object: issue (week, number, date_range).", code="missing_field")
    issue = {
        "week": _clean_str(issue_raw.get("week"), "issue.week"),
        "number": _clean_str(issue_raw.get("number"), "issue.number"),
        "date_range": _clean_str(issue_raw.get("date_range"), "issue.date_range"),
        "timezone": _clean_str(
            issue_raw.get("timezone") or profile.get("timezone") or "UTC+0",
            "issue.timezone",
            required=False,
        ) or "UTC+0",
    }

    headline = _clean_str(payload.get("headline"), "headline")
    subtitle = _clean_str(payload.get("subtitle"), "subtitle")

    raw_lang = payload.get("lang") or payload.get("language")
    if raw_lang is not None and str(raw_lang).strip():
        lang = str(raw_lang).strip().lower()
        if lang not in VALID_LANGS:
            raise BriefValidationError(
                f"Unsupported language {lang!r}. Choose one of: {', '.join(VALID_LANGS)}.",
                code="invalid_lang",
            )
    else:
        lang = detect_language(f"{headline} {subtitle} {comm_name}")

    limits = COPY_LIMITS[lang]
    length_warnings: list[str] = []

    def _check_len(val: str, field_name: str, limit_key: str) -> None:
        lim = limits[limit_key]
        if len(val) > lim:
            length_warnings.append(
                f"{field_name} is {len(val)} chars (recommended <= {lim} for {lang} Bento tiles)"
            )

    _check_len(headline, "headline", "headline")
    _check_len(subtitle, "subtitle", "subtitle")

    # Highlights (2-5 items)
    hl_raw = payload.get("highlights")
    if not isinstance(hl_raw, list) or not (2 <= len(hl_raw) <= 5):
        raise BriefValidationError(
            "Field highlights must be a list of 2 to 5 discussion highlights.",
            code="missing_field",
        )
    highlights: list[dict[str, Any]] = []
    for idx, item in enumerate(hl_raw, 1):
        if not isinstance(item, dict):
            raise BriefValidationError(f"highlights[{idx}] must be an object.")
        item_clearance = _check_clearance(item, f"highlights[{idx}]")
        ch = _clean_str(item.get("channel"), f"highlights[{idx}].channel")
        title = _clean_str(item.get("title"), f"highlights[{idx}].title")
        summary = _clean_str(item.get("summary"), f"highlights[{idx}].summary")
        author = _clean_str(item.get("author"), f"highlights[{idx}].author")
        _check_len(title, f"highlights[{idx}].title", "highlight_title")
        _check_len(summary, f"highlights[{idx}].summary", "highlight_summary")
        highlights.append({
            "index": f"{idx:02d}",
            "channel": ch,
            "title": title,
            "summary": summary,
            "author": author,
            "attribution_clearance": item_clearance,
        })

    # Quote of the week (required)
    q_raw = payload.get("quote")
    if not isinstance(q_raw, dict):
        raise BriefValidationError("Missing required object: quote (text, author, context).", code="missing_field")
    q_clearance = _check_clearance(q_raw, "quote")
    quote = {
        "text": _clean_str(q_raw.get("text"), "quote.text"),
        "author": _clean_str(q_raw.get("author"), "quote.author"),
        "context": _clean_str(q_raw.get("context"), "quote.context", required=False),
        "attribution_clearance": q_clearance,
    }
    _check_len(quote["text"], "quote.text", "quote_text")

    # Metrics (0-3 items; EVERY supplied metric MUST have explicit source!)
    m_raw = payload.get("metrics")
    metrics: list[dict[str, str]] = []
    if m_raw is not None:
        if not isinstance(m_raw, list) or len(m_raw) > 3:
            raise BriefValidationError("Field metrics must be a list of 0 to 3 sourced KPI items.")
        for idx, item in enumerate(m_raw, 1):
            if not isinstance(item, dict):
                raise BriefValidationError(f"metrics[{idx}] must be an object.")
            label = _clean_str(item.get("label"), f"metrics[{idx}].label")
            val_raw = item.get("value")
            if isinstance(val_raw, (int, float)) and not isinstance(val_raw, bool):
                val_str = str(val_raw)
            else:
                val_str = _clean_str(val_raw, f"metrics[{idx}].value")
            source = _clean_str(item.get("source"), f"metrics[{idx}].source")
            delta = _clean_str(item.get("delta"), f"metrics[{idx}].delta", required=False)
            metrics.append({
                "label": label,
                "value": val_str,
                "source": source,
                "delta": delta,
            })

    # Curated resources (2-5 items)
    r_raw = payload.get("resources")
    if not isinstance(r_raw, list) or not (2 <= len(r_raw) <= 5):
        raise BriefValidationError(
            "Field resources must be a list of 2 to 5 curated community resources.",
            code="missing_field",
        )
    resources: list[dict[str, str]] = []
    for idx, item in enumerate(r_raw, 1):
        if not isinstance(item, dict):
            raise BriefValidationError(f"resources[{idx}] must be an object.")
        _check_clearance(item, f"resources[{idx}]")
        kind = _clean_str(item.get("kind") or item.get("tag") or "Guide", f"resources[{idx}].kind")
        title = _clean_str(item.get("title"), f"resources[{idx}].title")
        note = _clean_str(item.get("note"), f"resources[{idx}].note")
        shared_by = _clean_str(item.get("shared_by"), f"resources[{idx}].shared_by")
        _check_len(title, f"resources[{idx}].title", "resource_title")
        _check_len(note, f"resources[{idx}].note", "resource_note")
        resources.append({
            "kind": kind,
            "title": title,
            "note": note,
            "shared_by": shared_by,
        })

    # Upcoming events (1-4 items)
    e_raw = payload.get("upcoming_events")
    if not isinstance(e_raw, list) or not (1 <= len(e_raw) <= 4):
        raise BriefValidationError(
            "Field upcoming_events must be a list of 1 to 4 confirmed upcoming events.",
            code="missing_field",
        )
    upcoming_events: list[dict[str, str]] = []
    for idx, item in enumerate(e_raw, 1):
        if not isinstance(item, dict):
            raise BriefValidationError(f"upcoming_events[{idx}] must be an object.")
        date = _clean_str(item.get("date"), f"upcoming_events[{idx}].date")
        time_str = _clean_str(item.get("time"), f"upcoming_events[{idx}].time")
        title = _clean_str(item.get("title"), f"upcoming_events[{idx}].title")
        host = _clean_str(item.get("host"), f"upcoming_events[{idx}].host")
        detail = _clean_str(item.get("detail"), f"upcoming_events[{idx}].detail", required=False)
        _check_len(title, f"upcoming_events[{idx}].title", "event_title")
        if detail:
            _check_len(detail, f"upcoming_events[{idx}].detail", "event_detail")
        upcoming_events.append({
            "date": date,
            "time": time_str,
            "title": title,
            "host": host,
            "detail": detail,
        })

    # Next-week action
    a_raw = payload.get("next_action")
    if not isinstance(a_raw, dict):
        raise BriefValidationError("Missing required object: next_action (title, detail).", code="missing_field")
    next_action = {
        "title": _clean_str(a_raw.get("title"), "next_action.title"),
        "detail": _clean_str(a_raw.get("detail"), "next_action.detail"),
        "cta_label": _clean_str(a_raw.get("cta_label"), "next_action.cta_label", required=False),
        "has_qr": bool(a_raw.get("has_qr", has_qr)),
    }
    _check_len(next_action["title"], "next_action.title", "action_title")
    _check_len(next_action["detail"], "next_action.detail", "action_detail")

    # Copy notes (optional)
    cn_raw = payload.get("copy_notes")
    if not isinstance(cn_raw, dict):
        cn_raw = {}
    raw_tags = cn_raw.get("share_hashtags")
    hashtags: list[str] = []
    if isinstance(raw_tags, list):
        for t in raw_tags[:6]:
            if isinstance(t, str) and t.strip():
                tok = t.strip()
                hashtags.append(tok if tok.startswith("#") else "#" + tok)
    copy_notes = {
        "group_intro": _clean_str(cn_raw.get("group_intro"), "copy_notes.group_intro", required=False),
        "share_hashtags": hashtags,
    }

    # Privacy/PII & Anti-Spam Scan across every text field
    fields_to_scan: list[tuple[str, str]] = [
        ("community.name", community["name"]),
        ("community.handle", community["handle"]),
        ("community.tagline", community["tagline"]),
        ("community.footer_note", community["footer_note"]),
        ("headline", headline),
        ("subtitle", subtitle),
        ("quote.text", quote["text"]),
        ("quote.author", quote["author"]),
        ("quote.context", quote["context"]),
        ("next_action.title", next_action["title"]),
        ("next_action.detail", next_action["detail"]),
        ("copy_notes.group_intro", copy_notes["group_intro"]),
    ]
    for i, h in enumerate(highlights, 1):
        fields_to_scan.extend([
            (f"highlights[{i}].title", h["title"]),
            (f"highlights[{i}].summary", h["summary"]),
            (f"highlights[{i}].author", h["author"]),
        ])
    for i, r in enumerate(resources, 1):
        fields_to_scan.extend([
            (f"resources[{i}].title", r["title"]),
            (f"resources[{i}].note", r["note"]),
            (f"resources[{i}].shared_by", r["shared_by"]),
        ])
    for i, e in enumerate(upcoming_events, 1):
        fields_to_scan.extend([
            (f"upcoming_events[{i}].title", e["title"]),
            (f"upcoming_events[{i}].host", e["host"]),
            (f"upcoming_events[{i}].detail", e["detail"]),
        ])

    pii_flags: list[dict[str, str]] = []
    spam_flags: list[dict[str, str]] = []
    for fname, text in fields_to_scan:
        pii_flags.extend(_scan_pii_hits(text, fname))
        spam_flags.extend(_scan_spam_hits(text, fname))

    if pii_flags and strict_privacy and not pii_approved:
        summary_list = "; ".join(f["message"] for f in pii_flags[:4])
        raise BriefValidationError(
            f"Strict privacy guardrail blocked unredacted PII ({len(pii_flags)} hit(s)): {summary_list}. "
            "Replace raw phone numbers/emails/private handles with masked community nicknames.",
            code="privacy_pii_blocked",
        )

    if spam_flags and strict_privacy:
        summary_list = "; ".join(f["message"] for f in spam_flags[:3])
        raise BriefValidationError(
            f"Manual-publish guardrail blocked spam/automation wording: {summary_list}.",
            code="spam_blocked",
        )

    card_formats = _normalize_formats(
        payload.get("card_ratios") or payload.get("card_ratio") or "3x4",
        payload.get("channel_sizes"),
    )

    return {
        "lang": lang,
        "community": community,
        "issue": issue,
        "headline": headline,
        "subtitle": subtitle,
        "highlights": highlights,
        "quote": quote,
        "metrics": metrics,
        "resources": resources,
        "upcoming_events": upcoming_events,
        "next_action": next_action,
        "copy_notes": copy_notes,
        "card_formats": card_formats,
        "only_long": only_long,
        "skip_overview": skip_overview,
        "has_logo": has_logo,
        "has_qr": next_action["has_qr"],
        "strict_privacy": strict_privacy,
        "pii_approved": pii_approved,
        "attribution_clearance": top_clearance,
        "pii_flags": pii_flags,
        "spam_flags": spam_flags,
        "length_warnings": length_warnings,
    }
