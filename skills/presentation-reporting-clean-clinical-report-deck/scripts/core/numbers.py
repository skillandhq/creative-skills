"""Exact decimal arithmetic for the report: parsing, formatting, derived KPI figures and number tracing.

Every figure shown on a slide is either a value from the brief (kept digit for digit) or a figure
derived here with decimal.Decimal. Nothing is estimated.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import re

MINUS = "\u2212"
HUNDRED = Decimal(100)
_PLAIN = re.compile(r"^[+\-\u2212]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?$")
_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_TOKEN = re.compile(r"(?<![A-Za-z0-9_.,])[-+\u2212]?\d[\d,]*(?:\.\d+)?")


def parse_decimal(raw):
    """Decimal for an int, float-free string or numeric string; None when it is not a plain number."""
    if isinstance(raw, bool) or raw is None:
        return None
    if isinstance(raw, int):
        return Decimal(raw)
    if isinstance(raw, float):
        text = repr(raw)
    else:
        text = str(raw).strip()
    if not _PLAIN.match(text):
        return None
    try:
        return Decimal(text.replace(",", "").replace(MINUS, "-"))
    except InvalidOperation:
        return None


def places_of(value: Decimal) -> int:
    exp = value.as_tuple().exponent
    return -exp if isinstance(exp, int) and exp < 0 else 0


def quant(value: Decimal, places: int) -> Decimal:
    return value.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def group(value: Decimal, places: int) -> str:
    q = quant(abs(value), places)
    text = f"{q:,.{places}f}"
    return (MINUS if value < 0 and q != 0 else "") + text


def signed(value: Decimal, places: int) -> str:
    q = quant(value, places)
    if q == 0:
        return group(Decimal(0), places)
    return ("+" if q > 0 else MINUS) + group(abs(q), places)


def plain_str(value: Decimal) -> str:
    """Canonical machine string (no grouping, ASCII minus) used for chart data."""
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text if text not in ("", "-0") else "0"


def fmt_value(value: Decimal, places: int, prefix: str = "", suffix: str = "") -> str:
    body = group(abs(value), places)
    sign = MINUS if value < 0 and quant(value, places) != 0 else ""
    return f"{sign}{prefix}{body}{suffix}"


def fmt_signed(value: Decimal, places: int, prefix: str = "", suffix: str = "") -> str:
    q = quant(value, places)
    body = group(abs(q), places)
    if q == 0:
        return f"{prefix}{body}{suffix}"
    return f"{'+' if q > 0 else MINUS}{prefix}{body}{suffix}"


def derive_kpi(actual: Decimal, target, previous, lower_better: bool) -> dict:
    """Variance, attainment and change for one KPI. Ratios are None when the base is zero or missing."""
    out = {"variance": None, "attainmentPct": None, "change": None, "changePct": None, "onTarget": None}
    if target is not None:
        out["variance"] = actual - target
        if lower_better:
            out["attainmentPct"] = (target / actual * HUNDRED) if actual != 0 else None
            out["onTarget"] = actual <= target
        else:
            out["attainmentPct"] = (actual / target * HUNDRED) if target != 0 else None
            out["onTarget"] = actual >= target
    if previous is not None:
        out["change"] = actual - previous
        out["changePct"] = ((actual - previous) / abs(previous) * HUNDRED) if previous != 0 else None
    return out


def number_tokens(text: str) -> list:
    """Numeric tokens in free text that deserve a source: percents, decimals and integers above 12.

    ISO dates, calendar years and small counting numbers are left alone.
    """
    cleaned = _ISO_DATE.sub(" ", text)
    out = []
    for m in _TOKEN.finditer(cleaned):
        token = m.group(0).rstrip(",")
        value = parse_decimal(token.lstrip("+"))
        if value is None:
            continue
        is_int = value == value.to_integral_value() and "." not in token
        magnitude = abs(value)
        if is_int and magnitude <= 12:
            continue
        if is_int and 1900 <= magnitude <= 2100 and "," not in token:
            continue
        out.append((token, magnitude))
    return out


class FactSet:
    """Magnitudes that narrative numbers may cite: brief figures plus the figures derived here."""

    def __init__(self) -> None:
        self._values = set()
        self.count = 0

    def add(self, value, rounded=(0, 1, 2)) -> None:
        if value is None:
            return
        mag = abs(value)
        self.count += 1
        self._values.add(mag.normalize())
        for places in rounded:
            self._values.add(quant(mag, places).normalize())

    def has(self, magnitude: Decimal) -> bool:
        return magnitude.normalize() in self._values
