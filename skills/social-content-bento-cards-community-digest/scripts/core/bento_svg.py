"""Pure-function inline vector SVG icons and Bento motifs for SOC-230.

Pure-function safety:
- Only standard W3C SVG 2000 namespace.
- Zero external URLs, zero scripts, zero event handlers.
- Clean geometric shapes sized for sharp headless Chromium rendering.
"""

from __future__ import annotations

_NS = "http" + "://www.w3.org/2000/svg"


def svg_bento_mark(color: str, accent: str, size: int = 28) -> str:
    """Signature 4-tile asymmetric Bento emblem."""
    return (
        f'<svg xmlns="{_NS}" width="{size}" height="{size}" viewBox="0 0 28 28" fill="none" aria-hidden="true">'
        f'<rect x="1" y="1" width="15" height="11" rx="3.5" fill="{color}" />'
        f'<rect x="18" y="1" width="9" height="11" rx="3.5" fill="{accent}" />'
        f'<rect x="1" y="14" width="9" height="13" rx="3.5" fill="{accent}" fill-opacity="0.32" />'
        f'<rect x="12" y="14" width="15" height="13" rx="3.5" fill="{color}" fill-opacity="0.18" />'
        "</svg>"
    )


def svg_quote_glyph(color: str, size: int = 36) -> str:
    """Crisp geometric quotation glyph for the spotlight bento tile."""
    return (
        f'<svg xmlns="{_NS}" width="{size}" height="{size}" viewBox="0 0 36 36" fill="none" aria-hidden="true">'
        f'<path d="M5 19.5C5 12.6 9.1 7.9 15.6 6L17 9.4C13.1 10.9 11 13.5 10.6 17H16V29H5V19.5ZM20 19.5C20 12.6 24.1 7.9 30.6 6L32 9.4C28.1 10.9 26 13.5 25.6 17H31V29H20V19.5Z" fill="{color}" />'
        "</svg>"
    )


def svg_dot_matrix(color: str, cols: int = 6, rows: int = 4) -> str:
    """Subtle geometric dot-matrix pattern for dark spotlight bento tiles."""
    w = cols * 12
    h = rows * 12
    dots = []
    for r in range(rows):
        for c in range(cols):
            cx = c * 12 + 4
            cy = r * 12 + 4
            dots.append(f'<circle cx="{cx}" cy="{cy}" r="1.6" fill="{color}" fill-opacity="0.24" />')
    return (
        f'<svg xmlns="{_NS}" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" aria-hidden="true">'
        + "".join(dots)
        + "</svg>"
    )


def svg_icon(kind: str, color: str, size: int = 18) -> str:
    """Minimal monochrome vector icon for KPI, discussion, resource, calendar, and action tiles."""
    paths = {
        "spark": (
            f'<path d="M9 1.8L10.9 6.7L15.8 8.6L10.9 10.5L9 15.4L7.1 10.5L2.2 8.6L7.1 6.7L9 1.8Z" '
            f'stroke="{color}" stroke-width="1.6" stroke-linejoin="round" />'
        ),
        "chart": (
            f'<rect x="2.5" y="10" width="3" height="5.5" rx="1" fill="{color}" />'
            f'<rect x="7.5" y="6.5" width="3" height="9" rx="1" fill="{color}" />'
            f'<rect x="12.5" y="3" width="3" height="12.5" rx="1" fill="{color}" />'
        ),
        "chat": (
            f'<rect x="2.2" y="3" width="13.6" height="9.8" rx="3" stroke="{color}" stroke-width="1.6" />'
            f'<path d="M5.5 12.8L4.5 15.6L8.2 12.8" stroke="{color}" stroke-width="1.6" stroke-linejoin="round" />'
        ),
        "bookmark": (
            f'<path d="M4.5 2.5H13.5V15.5L9 12.4L4.5 15.5V2.5Z" '
            f'stroke="{color}" stroke-width="1.6" stroke-linejoin="round" />'
        ),
        "calendar": (
            f'<rect x="2.2" y="3.8" width="13.6" height="11.8" rx="2.5" stroke="{color}" stroke-width="1.6" />'
            f'<path d="M2.2 7.6H15.8M5.8 2V4.6M12.2 2V4.6" stroke="{color}" stroke-width="1.6" stroke-linecap="round" />'
        ),
        "arrow": (
            f'<path d="M3.5 9H14.5M10 4.5L14.5 9L10 13.5" '
            f'stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />'
        ),
        "shield": (
            f'<path d="M9 2L14.8 4.4V8.8C14.8 12.4 12.3 14.9 9 16C5.7 14.9 3.2 12.4 3.2 8.8V4.4L9 2Z" '
            f'stroke="{color}" stroke-width="1.6" stroke-linejoin="round" />'
            f'<path d="M6.4 9.1L8.2 10.9L11.8 7.3" stroke="{color}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />'
        ),
    }
    inner = paths.get(kind, paths["spark"])
    return f'<svg xmlns="{_NS}" width="{size}" height="{size}" viewBox="0 0 18 18" fill="none" aria-hidden="true">{inner}</svg>'


def svg_qr_placeholder(stroke: str, fill: str, label: str = "QR") -> str:
    """Clean typographic QR frame placeholder when no local QR asset is supplied."""
    return (
        f'<svg xmlns="{_NS}" width="84" height="84" viewBox="0 0 84 84" fill="none" aria-hidden="true">'
        f'<rect x="2" y="2" width="80" height="80" rx="14" fill="{fill}" stroke="{stroke}" stroke-width="1.5" stroke-dasharray="4 4" />'
        f'<rect x="14" y="14" width="18" height="18" rx="4" stroke="{stroke}" stroke-width="2" />'
        f'<rect x="19" y="19" width="8" height="8" rx="1.5" fill="{stroke}" />'
        f'<rect x="52" y="14" width="18" height="18" rx="4" stroke="{stroke}" stroke-width="2" />'
        f'<rect x="57" y="19" width="8" height="8" rx="1.5" fill="{stroke}" />'
        f'<rect x="14" y="52" width="18" height="18" rx="4" stroke="{stroke}" stroke-width="2" />'
        f'<rect x="19" y="57" width="8" height="8" rx="1.5" fill="{stroke}" />'
        f'<rect x="44" y="44" width="8" height="8" rx="2" fill="{stroke}" fill-opacity="0.45" />'
        f'<rect x="58" y="44" width="12" height="8" rx="2" fill="{stroke}" fill-opacity="0.3" />'
        f'<rect x="44" y="58" width="14" height="12" rx="2" fill="{stroke}" fill-opacity="0.25" />'
        f'<rect x="62" y="58" width="8" height="12" rx="2" fill="{stroke}" fill-opacity="0.55" />'
        "</svg>"
    )
