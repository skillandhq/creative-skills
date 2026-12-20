"""Numbers on slides: formatting by language and tracing every shown number back to the input.

Reports, proposals and reviews promise that numbers match the input. Format numbers with these
helpers and call trace() on the slide texts with the input values and the values the Skill
computed (with how it computed them); anything else is reported for the user to confirm.
"""

from __future__ import annotations

import math
import re
from decimal import ROUND_HALF_UP, Decimal

# Not right after a Latin letter, digit or point ("Q3", "v2.1"); right after CJK text is a number
# ("完成率103%", "売上高は12,800"), so the lookbehind cannot be \w (CJK letters are \w).
NUMBER_RE = re.compile(r"(?<![A-Za-z0-9_.])[-+−]?\d[\d,，]*(?:\.\d+)?")


def _round(value: float, decimals: int) -> Decimal:
    q = Decimal(1).scaleb(-decimals) if decimals > 0 else Decimal(1)
    return Decimal(str(value)).quantize(q, rounding=ROUND_HALF_UP)


def fmt_number(value, decimals: int | None = None, *, grouping: bool = True) -> str:
    """1234567.891 -> 1,234,567.89 (decimals None keeps up to two, trimming zeros)."""
    if value is None:
        return ""
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise TypeError("fmt_number needs a number")
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        raise ValueError("not a finite number")
    if decimals is None:
        d = _round(float(value), 2)
        text = f"{d:,.2f}" if grouping else f"{d:.2f}"
        if "." in text:
            text = text.rstrip("0").rstrip(".")
        return text.replace("-", "−") if text.startswith("-") else text
    d = _round(float(value), decimals)
    text = f"{d:,.{decimals}f}" if grouping else f"{d:.{decimals}f}"
    return text.replace("-", "−") if text.startswith("-") else text


def fmt_percent(ratio, decimals: int = 1, *, sign: bool = False) -> str:
    """0.1253 -> 12.5% (ratio, not percent points)."""
    if ratio is None:
        return ""
    text = fmt_number(float(ratio) * 100, decimals, grouping=False) + "%"
    if sign and float(ratio) > 0:
        text = "+" + text
    return text


def fmt_delta(value, decimals: int | None = None, unit: str = "") -> str:
    """Signed difference: +160, −3.5 pt."""
    if value is None:
        return ""
    body = fmt_number(abs(float(value)) if decimals is not None else abs(value), decimals)
    sign = "+" if float(value) > 0 else ("−" if float(value) < 0 else "±")
    return f"{sign}{body}{(' ' + unit) if unit and not unit.startswith('%') else unit}"


CURRENCY = {
    "CNY": ("¥", "", 2),
    "JPY": ("¥", "", 0),
    "KRW": ("₩", "", 0),
    "USD": ("$", "", 2),
    "EUR": ("€", "", 2),
    "TWD": ("NT$", "", 0),
    "HKD": ("HK$", "", 2),
}


def fmt_currency(value, currency: str = "CNY", decimals: int | None = None) -> str:
    symbol, suffix, default = CURRENCY.get(currency.upper(), (currency.upper() + " ", "", 2))
    if value is None:
        return ""
    places = default if decimals is None else decimals
    body = fmt_number(abs(float(value)), places)
    sign = "−" if float(value) < 0 else ""
    return f"{sign}{symbol}{body}{suffix}"


def ratio(done, target) -> float | None:
    """Completion ratio; None when the target is zero or missing."""
    if done is None or target in (None, 0):
        return None
    return float(done) / float(target)


def canonical(token: str) -> str | None:
    """Normalise a number as shown ('1,280', '−3.50', '+12') for comparison."""
    t = token.replace(",", "").replace("，", "").replace("−", "-").replace("+", "")
    try:
        d = Decimal(t)
    except Exception:
        return None
    text = format(d.normalize(), "f")
    return text


def numbers_in(text: str) -> list:
    out = []
    for m in NUMBER_RE.finditer(text or ""):
        c = canonical(m.group(0))
        if c is not None:
            out.append(c)
    return out


def values_from(data) -> set:
    """Every number found in input data (dicts, lists, strings, numbers), canonicalised."""
    found: set = set()

    def walk(v):
        if isinstance(v, bool) or v is None:
            return
        if isinstance(v, (int, float, Decimal)):
            if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
                return
            c = canonical(repr(v) if isinstance(v, float) else str(v))
            if c is not None:
                found.add(c)
                found.add(canonical(str(abs(Decimal(str(v))))) or c)
            return
        if isinstance(v, str):
            for c in numbers_in(v):
                found.add(c)
                found.add(c.lstrip("-"))
            return
        if isinstance(v, dict):
            for item in v.values():
                walk(item)
            return
        if isinstance(v, (list, tuple, set)):
            for item in v:
                walk(item)

    walk(data)
    return found


TRIVIAL = {"0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "100"}


def trace(texts, sources: set, derived: dict | None = None, *, ignore=TRIVIAL) -> list:
    """Numbers in texts that are neither in sources nor in derived (value -> how it was computed).
    Returns [{"number": ..., "text": ...}] to report; slide numbers and small counts are ignored."""
    derived_values = set()
    for key in (derived or {}):
        c = canonical(str(key))
        if c:
            derived_values.add(c)
            derived_values.add(c.lstrip("-"))
    missing = []
    seen = set()
    for text in texts:
        for c in numbers_in(text):
            bare = c.lstrip("-")
            if c in ignore or bare in ignore:
                continue
            if c in sources or bare in sources or c in derived_values or bare in derived_values:
                continue
            if c in seen:
                continue
            seen.add(c)
            missing.append({"number": c, "text": text[:80]})
    return missing
