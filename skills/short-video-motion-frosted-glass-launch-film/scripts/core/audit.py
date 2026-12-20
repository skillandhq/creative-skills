"""Pure-function privacy, compliance, trademark, AI disclosure & number-lineage audit for VID-227.

Pure-function contract:
- Pure Python only: JSON dict in -> JSON dict out.
- 0 file I/O, 0 network, 0 PIL/Chrome/FFmpeg imports or calls.
"""

from __future__ import annotations

import re
from typing import Any

# Privacy & credential leak rules
PRIVACY_RULES: list[tuple[str, str, re.Pattern[str], str]] = [
    (
        "high",
        "Private key block",
        re.compile(r"-----BEGIN\s+[A-Z0-9 ]*PRIVATE KEY-----"),
        "Remove private key material from launch copy immediately.",
    ),
    (
        "high",
        "API or cloud secret token",
        re.compile(
            r"\b(?:sk-(?:proj-|live-|test-)?[A-Za-z0-9_-]{14,}|gh[pousr]_[A-Za-z0-9]{18,}|"
            r"AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{28,}|xox[baprs]-[0-9A-Za-z-]{14,})\b"
        ),
        "Replace with a synthetic placeholder (e.g. sk-demo-xxxx) or enable --redact-sensitive-text.",
    ),
    (
        "high",
        "Bearer auth token",
        re.compile(r"\bBearer\s+[A-Za-z0-9._-]{16,}\b"),
        "Replace with Bearer <DEMO-TOKEN>.",
    ),
    (
        "high",
        "Database URI with embedded password",
        re.compile(
            r"(?i)(?:\bdatabase_url\s*=\s*[^\s'\"]{8,}|"
            r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis)://[^:\s]+:[^@\s]+@[^\s]+)"
        ),
        "Strip credentials from database URLs before publishing.",
    ),
    (
        "high",
        "Inline password or secret assignment",
        re.compile(r"(?i)\b(?:password|passwd|pwd|api_key|secret_key)\s*[:=]\s*['\"]?[^\s'\"]{6,}['\"]?"),
        "Use a synthetic placeholder instead of a literal password or secret.",
    ),
    (
        "medium",
        "Personal or customer email address",
        re.compile(
            r"\b[A-Za-z0-9._%+-]+@(?!example\.com\b|example\.org\b|example\.net\b|skilland\.app\b)"
            r"[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
        ),
        "Confirm this email is intentionally public or swap for hello@example.com.",
    ),
    (
        "medium",
        "Phone number",
        re.compile(
            r"(?<!\d)(?:\+\d{1,3}[\s-]?)?(?:1[3-9]\d[\s-]?\d{4}[\s-]?\d{4}|\(\d{3}\)\s?\d{3}-\d{4}|\d{3}-\d{3}-\d{4})(?!\d)"
        ),
        "Verify this phone number is fictional or public before publishing.",
    ),
    (
        "medium",
        "Local OS user path",
        re.compile(r"(?:[A-Za-z]:\\Users\\[^\\\s\"']+|/Users/[^/\s\"']+|/home/[^/\s\"']+)"),
        "Remove personal OS directory paths from launch copy.",
    ),
]

# Third-party endorsement & trademark/superlative compliance rules
COMPLIANCE_RULES: list[tuple[str, str, re.Pattern[str], str]] = [
    (
        "high",
        "Unauthorized official endorsement claim",
        re.compile(
            r"(?i)\b(?:officially\s+endorsed\s+by|official\s+partner\s+of|certified\s+by\s+(?:apple|google|microsoft|openai|anthropic|meta))\b|"
            r"(?:苹果官方出品|谷歌官方合作|官方指定|官方授权出品)"
        ),
        "Remove unverified official-endorsement or partnership claims; state only factual compatibility.",
    ),
    (
        "medium",
        "Third-party brand or trademark mention",
        re.compile(
            r"(?i)\b(?:Apple|iOS|macOS|Liquid\s+Glass|Figma|Notion|Linear|Slack|Stripe|Vercel|OpenAI|ChatGPT|Claude|GitHub|YouTube|TikTok|Instagram|LinkedIn)\b"
        ),
        "Ensure any third-party trademark is strictly factual compatibility (no logo reuse, no implied endorsement).",
    ),
    (
        "medium",
        "Absolute / unverified ad superlative",
        re.compile(
            r"(?i)\b(?:#1\s+in\s+the\s+world|world'?s\s+best|100%\s+guaranteed|zero\s+bugs?\s+ever)\b|"
            r"(?:全网第一|世界第一|全球最佳|国家级|永久零故障|100%保证)"
        ),
        "Replace absolute superlatives with verifiable product specs backed by your brief.",
    ),
]

NUMBER_RE = re.compile(r"(?<![A-Za-z0-9_.])[-+\u2212]?\d[\d,\uff0c]*(?:\.\d+)?")
TRIVIAL_NUMBERS = frozenset({"0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "100"})

CHECKLIST_BY_LANG: dict[str, list[str]] = {
    "en": [
        "Confirm every UI screenshot shows only your own product interface with zero real customer PII, passwords, or live API keys.",
        "Verify every number displayed in the Metrics scene matches your internal source sheet or release benchmark.",
        "If you supply custom --bgm audio, verify you hold a valid commercial license for all target platforms.",
        "If any product screenshot or visual includes AI-generated imagery, add the required platform AI-content disclosure label.",
    ],
    "zh": [
        "核对全部界面截图仅为您自有产品界面，未露出真实客户数据、密码、邮箱或生产 API Key。",
        "逐项确认数据证明页展示的所有数字均来自本次简报的真实指标或实测基准，无虚构数据。",
        "若通过 --bgm 混入自定义配乐，请确认拥有全平台商用授权（默认交付静音成片）。",
        "若任何界面或画面包含 AI 生成视觉内容，请按发布平台规范添加 AI 生成标识。",
    ],
    "ja": [
        "すべてのUIスクリーンショットが自社製品画面であり、顧客情報・パスワード・APIキーが映り込んでいないか確認してください。",
        "数値シーンに表示されるすべての値がブリーフ記載の検証済みデータと一致するか確認してください。",
        "--bgm で音楽を追加する場合は商用利用ライセンスをご確認ください（既定は無音出力です）。",
        "AI生成ビジュアルを含む場合は、公開先プラットフォームの規約に従い明示ラベルを付与してください。",
    ],
    "ko": [
        "모든 UI 스크린샷이 자사 제품 화면이며 실제 고객 정보, 비밀번호, API 키가 노출되지 않았는지 확인하세요.",
        "지표 장면에 표시된 모든 수치가 브리프의 검증된 원본 데이터와 일치하는지 확인하세요.",
        "--bgm으로 배경음악을 추가하는 경우 상업용 라이선스를 보유하고 있는지 확인하세요(기본값은 무음).",
        "AI 생성 시각 요소가 포함된 경우 게시 플랫폼 규정에 따라 AI 생성 표시를 추가하세요.",
    ],
}


def _excerpt(text: str) -> str:
    if len(text) <= 8:
        return "[REDACTED]"
    return text[:4] + "..." + text[-3:]


def _canon_num(token: str) -> str:
    s = token.replace(",", "").replace("\uff0c", "").replace("\u2212", "-").lstrip("+")
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s or "0"


def extract_numbers(text: str) -> list[str]:
    return [_canon_num(m.group(0)) for m in NUMBER_RE.finditer(text or "")]


def collect_brief_text_fields(payload: dict[str, Any]) -> list[tuple[str, str]]:
    fields: list[tuple[str, str]] = []
    for k in (
        "product", "version", "releaseDate", "headline", "tagline",
        "problemTitle", "problemSummary", "shiftTitle", "shiftSummary",
        "metricsTitle", "metricsSub",
        "ctaTitle", "ctaLabel", "url", "availability", "bgmNote",
    ):
        val = payload.get(k)
        if isinstance(val, str) and val.strip():
            fields.append((k, val))
    for k in ("problemPoints", "shiftPoints"):
        for idx, item in enumerate(payload.get(k) or [], 1):
            if isinstance(item, str) and item.strip():
                fields.append((f"{k}[{idx}]", item))
    for idx, feat in enumerate(payload.get("features") or [], 1):
        if not isinstance(feat, dict):
            continue
        for fk in ("badge", "title", "detail", "windowTitle", "caption"):
            v = feat.get(fk)
            if isinstance(v, str) and v.strip():
                fields.append((f"features[{idx}].{fk}", v))
        for cidx, chip in enumerate(feat.get("callouts") or [], 1):
            if isinstance(chip, str) and chip.strip():
                fields.append((f"features[{idx}].callouts[{cidx}]", chip))
    for idx, met in enumerate(payload.get("metrics") or [], 1):
        if not isinstance(met, dict):
            continue
        for mk in ("value", "label", "note", "unit"):
            v = met.get(mk)
            if isinstance(v, str) and v.strip():
                fields.append((f"metrics[{idx}].{mk}", v))
            elif isinstance(v, (int, float)) and not isinstance(v, bool):
                fields.append((f"metrics[{idx}].{mk}", str(v)))
    for idx, cap in enumerate(payload.get("sceneCaptions") or [], 1):
        if isinstance(cap, str) and cap.strip():
            fields.append((f"sceneCaptions[{idx}]", cap))
    return fields


def scan_privacy_fields(payload: dict[str, Any]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for fname, text in collect_brief_text_fields(payload):
        for severity, label, pattern, advice in PRIVACY_RULES:
            for m in pattern.finditer(text):
                findings.append({
                    "category": "privacy",
                    "severity": severity,
                    "label": label,
                    "field": fname,
                    "excerpt": _excerpt(m.group(0)),
                    "advice": advice,
                })
    return findings


def scan_compliance_fields(payload: dict[str, Any]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for fname, text in collect_brief_text_fields(payload):
        for severity, label, pattern, advice in COMPLIANCE_RULES:
            for m in pattern.finditer(text):
                findings.append({
                    "category": "compliance",
                    "severity": severity,
                    "label": label,
                    "field": fname,
                    "excerpt": m.group(0),
                    "advice": advice,
                })
    return findings


def scrub_sensitive_text(text: str, *, include_medium: bool = False) -> tuple[str, int]:
    out = text
    total = 0
    for severity, _, pattern, _ in PRIVACY_RULES:
        if severity != "high" and not include_medium:
            continue
        out, n = pattern.subn("[REDACTED]", out)
        total += n
    return out, total


def verify_output_numbers(
    payload: dict[str, Any],
    rendered_texts: list[str],
) -> dict[str, Any]:
    """Verify 100% of non-trivial on-screen numbers trace directly back to the user's input brief."""
    input_nums: set[str] = set()
    for _, txt in collect_brief_text_fields(payload):
        input_nums.update(extract_numbers(txt))

    shown_nums: list[str] = []
    unmatched: list[str] = []
    for txt in rendered_texts:
        for num in extract_numbers(txt):
            shown_nums.append(num)
            if num not in TRIVIAL_NUMBERS and num not in input_nums:
                if num not in unmatched:
                    unmatched.append(num)

    unique_shown = sorted(set(shown_nums))
    return {
        "verified": len(unmatched) == 0,
        "inputNumbers": sorted(input_nums),
        "shownNumbers": unique_shown,
        "unmatchedNumbers": unmatched,
    }


def build_audit_report(
    payload: dict[str, Any],
    rendered_texts: list[str],
    *,
    lang: str = "en",
    redacted_text_count: int = 0,
    strict_privacy: bool = False,
    has_bgm: bool = False,
    ai_generated_screens: bool = False,
) -> dict[str, Any]:
    """Build structured compliance, privacy, AI-disclosure, and number-verification report."""
    privacy_findings = scan_privacy_fields(payload)
    compliance_findings = scan_compliance_fields(payload)
    number_audit = verify_output_numbers(payload, rendered_texts)

    high_priv = sum(1 for f in privacy_findings if f["severity"] == "high")
    med_priv = sum(1 for f in privacy_findings if f["severity"] == "medium")
    high_comp = sum(1 for f in compliance_findings if f["severity"] == "high")
    med_comp = sum(1 for f in compliance_findings if f["severity"] == "medium")

    if high_priv > 0 or not number_audit["verified"]:
        status = "blocked" if strict_privacy else "warning-high"
    elif high_comp > 0:
        status = "warning-high"
    elif med_priv > 0 or med_comp > 0:
        status = "warning-medium"
    else:
        status = "clean"

    notices: list[str] = []
    if ai_generated_screens:
        notices.append(
            "AI-Visual Disclosure Reminder: Brief indicates one or more product screens/visuals contain AI-generated elements. "
            "Apply platform-required AI-generated content labels before publishing."
        )
    if has_bgm:
        notices.append(
            "BGM Commercial License Reminder: Custom local audio was muxed via --bgm. Confirm commercial rights for all target platforms."
        )
    else:
        notices.append("Audio Track: Silent by default (0 audio streams). Add licensed music with --bgm if desired.")

    checklist = CHECKLIST_BY_LANG.get(lang) or CHECKLIST_BY_LANG["en"]
    md = [
        "# Frosted Glass Launch Film — Compliance, Privacy & Number Audit",
        "",
        f"- **Status:** `{status}`",
        f"- **Privacy Findings:** {high_priv} high, {med_priv} medium (auto-masked: {redacted_text_count})",
        f"- **Compliance / Trademark Findings:** {high_comp} high, {med_comp} medium",
        f"- **On-Screen Number Lineage:** `{'PASS (100% traced to brief)' if number_audit['verified'] else 'FAIL'}`",
        f"- **AI-Generated Visual Flag:** `{str(bool(ai_generated_screens)).lower()}`",
        f"- **Audio Track:** `{'custom --bgm (verify commercial license)' if has_bgm else 'silent (default)'}`",
        "",
        "## 1. Privacy & Secret Scan",
    ]
    if not privacy_findings:
        md.append("- No leaked secrets, credentials, emails, phone numbers, or local user paths found in brief copy.")
    else:
        for f in privacy_findings:
            md.append(f"- **[{f['severity'].upper()}]** `{f['field']}` — {f['label']} (`{f['excerpt']}`): {f['advice']}")

    md.extend(["", "## 2. Trademark, Endorsement & Ad Compliance Scan"])
    if not compliance_findings:
        md.append("- No unauthorized endorsement claims, third-party trademarks, or unverified superlatives flagged.")
    else:
        for f in compliance_findings:
            md.append(f"- **[{f['severity'].upper()}]** `{f['field']}` — {f['label']} (`{f['excerpt']}`): {f['advice']}")

    md.extend([
        "",
        "## 3. Verified On-Screen Numbers",
        f"- **Input brief numbers:** {', '.join(number_audit['inputNumbers']) or '(none)'}",
        f"- **Shown on-screen numbers:** {', '.join(number_audit['shownNumbers']) or '(none)'}",
        f"- **Unmatched / fabricated numbers:** {', '.join(number_audit['unmatchedNumbers']) or '0 (PASS)'}",
        "",
        "## 4. Disclosure & Licensing Notices",
    ])
    for n in notices:
        md.append(f"- {n}")

    md.extend(["", "## 5. Pre-Publish Checklist"])
    for item in checklist:
        md.append(f"- [ ] {item}")

    return {
        "status": status,
        "privacyFindings": privacy_findings,
        "complianceFindings": compliance_findings,
        "numberAudit": number_audit,
        "redactedTextCount": redacted_text_count,
        "aiGeneratedScreens": bool(ai_generated_screens),
        "hasBgm": bool(has_bgm),
        "notices": notices,
        "checklist": checklist,
        "markdown": "\n".join(md) + "\n",
    }
