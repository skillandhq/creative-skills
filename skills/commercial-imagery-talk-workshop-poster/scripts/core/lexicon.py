"""Recruitment-wording lexicon: phrases that exclude people by a protected characteristic."""

from __future__ import annotations

import html
import re
import unicodedata

_F = re.IGNORECASE

# (category, compiled pattern). Categories are reported to the user, the match is quoted back.
PATTERNS = [
    ("age", re.compile(r"\b(?:under|below|over|above)\s*(?:the\s+age\s+of\s+)?\d{2}\b(?:\s*(?:only|years?))?", _F)),
    ("age", re.compile(r"\b(?:max(?:imum)?|upper)\s+age\b|\bage\s+limit\b|\baged?\s*\d{2}\s*(?:-|–|to)\s*\d{2}\b", _F)),
    ("age", re.compile(r"\b(?:young\s+(?:people|professionals)\s+only|digital\s+natives?|no\s+seniors)\b", _F)),
    ("age", re.compile(r"\d{2}\s*(?:周)?岁\s*(?:以下|以内|以上)|限\s*\d{2}\s*岁|年龄\s*(?:限|不超过|不得超过|须在)|(?:90|95|00)后优先")),
    ("age", re.compile(r"\d{2}\s*歳\s*(?:以下|まで|未満|以上)|年齢制限|若手限定|若い方のみ")),
    ("age", re.compile(r"\d{2}\s*세\s*(?:이하|미만|이상)|나이\s*제한|연령\s*제한|젊은\s*분만")),
    ("gender", re.compile(r"\b(?:men|males?|women|females?|ladies|girls|boys|gentlemen)\s+only\b|\bno\s+(?:women|men|girls|boys)\b", _F)),
    ("gender", re.compile(r"(?:仅|只)?限\s*(?:男|女)(?:性|生|士)?|(?:男|女)(?:性|生|士)\s*(?:优先|专场|限定)|只招\s*(?:男|女)")),
    ("gender", re.compile(r"(?:男性|女性|男子|女子)\s*(?:のみ|限定|優先)")),
    ("gender", re.compile(r"(?:남성|여성|남자|여자)\s*(?:만|전용|우대|한정)")),
    ("origin", re.compile(r"\bnative\s+(?:\w+\s+)?speakers?\s+only\b|\b(?:locals|citizens|nationals)\s+only\b|\bno\s+(?:foreigners|immigrants)\b", _F)),
    ("origin", re.compile(r"(?:仅|只)?限\s*本地(?:人|户籍|户口)|限\s*\S{0,6}户籍|外地人\s*(?:勿|不)|不招\s*外(?:地|国)人|(?:汉族|本民族)\s*优先")),
    ("origin", re.compile(r"日本人\s*(?:のみ|限定)|外国人\s*(?:不可|お断り|禁止)|日本国籍\s*(?:のみ|限定)")),
    ("origin", re.compile(r"한국인\s*만|외국인\s*(?:불가|사절)|내국인\s*만")),
    ("family", re.compile(r"\b(?:unmarried|single(?:s)?|childless)\s+only\b|\bno\s+(?:parents|mothers|pregnan\w+)\b|\bmust\s+be\s+(?:single|unmarried)\b", _F)),
    ("family", re.compile(r"限\s*未婚|未婚\s*优先|已婚已育|未育\s*勿|孕妇\s*勿")),
    ("family", re.compile(r"独身\s*(?:のみ|限定)|既婚者\s*不可|妊娠中の方\s*不可")),
    ("family", re.compile(r"미혼\s*(?:만|한정)|기혼자\s*불가|임산부\s*불가")),
    ("disability", re.compile(r"\bable[- ]bodied\b|\bno\s+(?:disabilit\w+|disabled|wheelchairs?)\b|\b(?:physically|mentally)\s+fit\s+only\b", _F)),
    ("disability", re.compile(r"身体健全|无残疾|残疾人\s*(?:勿|不)|拒绝\s*残(?:疾|障)")),
    ("disability", re.compile(r"健常者\s*(?:のみ|限定)|障(?:害|がい)者\s*(?:不可|お断り)")),
    ("disability", re.compile(r"비장애인\s*만|장애인\s*(?:불가|사절)")),
    ("religion", re.compile(r"\b(?:christian|muslim|jewish|hindu|buddhist|catholic|atheist)s?\s+only\b|\bno\s+(?:muslims|christians|jews|hindus|buddhists)\b", _F)),
    ("religion", re.compile(r"限\s*(?:信教|教徒|无宗教)|(?:信教|教徒)\s*勿")),
    ("appearance", re.compile(r"\bgood[- ]looking\b|\battractive\s+(?:people|applicants)\b|\bslim\s+only\b", _F)),
    ("appearance", re.compile(r"形象气质佳|五官端正|颜值\s*(?:高|在线)|身高\s*\d{3}\s*(?:cm|厘米)?\s*以上", _F)),
    ("appearance", re.compile(r"容姿端麗|ルックス重視")),
    ("appearance", re.compile(r"용모\s*단정|외모\s*우수")),
]

CATEGORY_NAMES = {
    "age": "age", "gender": "gender", "origin": "nationality, ethnicity or place of origin",
    "family": "marital or family status", "disability": "disability or health",
    "religion": "religion or belief", "appearance": "appearance",
}

# Brief strings are always escaped on output, so ordinary text such as `k=3`, `a < b` or `R&D` is fine.
# Two things are still refused on input:
#  1. real markup: a complete tag, a closing tag, a comment or declaration opener, or a script-style URL;
#  2. the short list of fragments the assembly channel refuses to carry anywhere in a response, even as
#     escaped text (event-handler-shaped `on...=`, resource attributes, CSS resource functions, media data URIs).
MARKUP_TEXT = re.compile(
    r"<\s*/?\s*[a-zA-Z][^<>]*>|</\s*[a-zA-Z]|<[!?]|<\s*/?\s*(?:script|iframe|object|embed|base|link)\b|javascript\s*:",
    re.IGNORECASE,
)
CHANNEL_TEXT = re.compile(
    r"\bon[a-z]+\s*=|\b(?:src|href|xmlns(?::xlink)?|srcset|action|formaction|poster|http-equiv|xml:base|ping)\s*="
    r"|@import\b|\burl\s*\(|image-set\s*\(|data\s*:\s*(?:image|video|audio)/",
    re.IGNORECASE,
)
HIDDEN_CHARS = re.compile(r"[\u200b-\u200f\u2060\ufeff]")
CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_CSS_HEX = re.compile(r"\\([0-9a-fA-F]{1,6})(?:\r\n|[ \t\r\n\f])?")
_ENTITY = re.compile(r"&(?:#\d+|#x[0-9a-f]+|[a-z][a-z0-9]*);?", re.IGNORECASE)


def scan_wording(text: str) -> list:
    """Return [{category, match}] for every exclusionary phrase in `text`."""
    probe = unicodedata.normalize("NFKC", str(text or ""))
    found = []
    seen = set()
    for category, pattern in PATTERNS:
        for match in pattern.finditer(probe):
            key = (category, match.group(0).lower())
            if key not in seen:
                seen.add(key)
                found.append({"category": category, "match": match.group(0).strip()})
    return found


def unsafe_reason(text: str):
    """None for ordinary text, else (kind, fragment) with kind in markup / channel / hidden."""
    value = str(text or "")
    if HIDDEN_CHARS.search(value) or CONTROL_CHARS.search(value):
        return ("hidden", "")
    # The channel reads entities and backslash escapes before it checks, so probe the decoded form too.
    decoded = value
    if _ENTITY.search(value) or "\\" in value:
        decoded = _CSS_HEX.sub(lambda m: chr(min(int(m.group(1), 16), 0x10ffff)), html.unescape(value))
        decoded = re.sub(r"\\([^\r\n\f0-9a-fA-F])", r"\1", decoded)
        if HIDDEN_CHARS.search(decoded) or CONTROL_CHARS.search(decoded):
            return ("hidden", "")
    for probe in (value, decoded):
        match = MARKUP_TEXT.search(probe)
        if match:
            return ("markup", "")
        match = CHANNEL_TEXT.search(probe)
        if match:
            return ("channel", re.sub(r"[^A-Za-z:-]", "", match.group(0))[:24].strip(":"))
    return None


def unsafe_message(reason: tuple, path: str) -> str:
    kind, fragment = reason
    if kind == "hidden":
        return "Remove hidden or control characters from `%s`." % path
    if kind == "markup":
        return "`%s` contains an HTML-style tag, or the word 'javascript' followed by a colon. Write it as plain text without them; markup is never rendered." % path
    return ("`%s` contains the word `%s` directly followed by an equals sign or bracket, a pattern the delivery channel "
            "refuses even as plain text. Reword it, for example with a colon or the word 'equals'. "
            "Ordinary formulas such as `k=3` or `a < b` are fine." % (path, fragment))


def unsafe_text(text: str) -> bool:
    return unsafe_reason(text) is not None
