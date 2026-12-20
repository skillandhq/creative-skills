"""Original hand-drawn marker SVG doodles and paper accents for VID-303 (inline HTML5 SVG, no external refs)."""

from __future__ import annotations


def doodle_lightbulb_figure(ink: str, marker: str, accent: str, size: int = 126) -> str:
    """Original minimal marker stick-figure holding up a glowing idea lightbulb."""
    return (
        '<svg width="%d" height="%d" viewBox="0 0 120 130" fill="none">'
        '<circle cx="88" cy="24" r="14" fill="%s"/>'
        '<path d="M88 12 C79 12 76 22 81 29 C83 32 84 35 84 38 L92 38 C92 35 93 32 95 29 C100 22 97 12 88 12 Z" '
        'stroke="%s" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
        '<path d="M84 42 L92 42 M88 4 L88 8 M104 14 L108 11 M106 27 L111 28 M71 14 L67 11" '
        'stroke="%s" stroke-width="3" stroke-linecap="round"/>'
        '<circle cx="44" cy="40" r="14" stroke="%s" stroke-width="4.2" fill="none"/>'
        '<circle cx="40" cy="38" r="2" fill="%s"/>'
        '<circle cx="49" cy="38" r="2" fill="%s"/>'
        '<path d="M39 45 Q44 49 50 44" stroke="%s" stroke-width="2.8" stroke-linecap="round"/>'
        '<path d="M44 54 C43 70 43 82 44 96" stroke="%s" stroke-width="4.4" stroke-linecap="round"/>'
        '<path d="M44 66 C56 62 67 53 76 43" stroke="%s" stroke-width="4.2" stroke-linecap="round"/>'
        '<path d="M44 67 C33 74 26 80 21 86" stroke="%s" stroke-width="4.2" stroke-linecap="round"/>'
        '<path d="M44 96 C38 108 34 116 30 122" stroke="%s" stroke-width="4.4" stroke-linecap="round"/>'
        '<path d="M44 96 C51 108 56 116 61 122" stroke="%s" stroke-width="4.4" stroke-linecap="round"/>'
        '</svg>'
    ) % (size, int(size * 130 / 120), marker, ink, accent, ink, ink, ink, ink, ink, ink, ink, ink, ink)


def doodle_pointer_figure(ink: str, marker: str, accent: str, size: int = 126) -> str:
    """Original minimal marker stick-figure gesturing eagerly toward the headline."""
    return (
        '<svg width="%d" height="%d" viewBox="0 0 120 130" fill="none">'
        '<path d="M74 36 C86 30 98 32 108 38" stroke="%s" stroke-width="10" stroke-linecap="round" opacity="0.72"/>'
        '<circle cx="44" cy="34" r="14" stroke="%s" stroke-width="4.2" fill="none"/>'
        '<circle cx="41" cy="32" r="2" fill="%s"/>'
        '<circle cx="50" cy="32" r="2" fill="%s"/>'
        '<path d="M41 39 Q46 43 52 38" stroke="%s" stroke-width="2.8" stroke-linecap="round"/>'
        '<path d="M44 48 C45 64 46 78 44 95" stroke="%s" stroke-width="4.4" stroke-linecap="round"/>'
        '<path d="M45 62 C61 56 76 47 93 39" stroke="%s" stroke-width="4.2" stroke-linecap="round"/>'
        '<path d="M87 33 L97 38 L89 47" stroke="%s" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M44 63 C31 66 23 73 19 82" stroke="%s" stroke-width="4.2" stroke-linecap="round"/>'
        '<path d="M44 95 C36 108 32 116 28 122" stroke="%s" stroke-width="4.4" stroke-linecap="round"/>'
        '<path d="M44 95 C52 108 58 115 64 122" stroke="%s" stroke-width="4.4" stroke-linecap="round"/>'
        '</svg>'
    ) % (size, int(size * 130 / 120), marker, ink, ink, ink, ink, ink, ink, accent, ink, ink, ink)


def doodle_spark_figure(ink: str, marker: str, accent: str, size: int = 126) -> str:
    """Original minimal marker stick-figure raising both arms with hand-drawn sparkles."""
    return (
        '<svg width="%d" height="%d" viewBox="0 0 120 130" fill="none">'
        '<circle cx="60" cy="38" r="16" fill="%s" opacity="0.55"/>'
        '<circle cx="60" cy="38" r="13.5" stroke="%s" stroke-width="4.2" fill="none"/>'
        '<circle cx="55" cy="36" r="2" fill="%s"/>'
        '<circle cx="65" cy="36" r="2" fill="%s"/>'
        '<path d="M54 43 Q60 48 66 43" stroke="%s" stroke-width="2.8" stroke-linecap="round"/>'
        '<path d="M60 52 C59 68 60 82 60 95" stroke="%s" stroke-width="4.4" stroke-linecap="round"/>'
        '<path d="M60 66 C45 60 33 49 25 38" stroke="%s" stroke-width="4.2" stroke-linecap="round"/>'
        '<path d="M60 66 C75 60 87 49 95 38" stroke="%s" stroke-width="4.2" stroke-linecap="round"/>'
        '<path d="M60 95 C52 108 47 116 42 122" stroke="%s" stroke-width="4.4" stroke-linecap="round"/>'
        '<path d="M60 95 C68 108 73 116 78 122" stroke="%s" stroke-width="4.4" stroke-linecap="round"/>'
        '<path d="M22 18 L22 28 M17 23 L27 23 M98 18 L98 28 M93 23 L103 23" '
        'stroke="%s" stroke-width="3.2" stroke-linecap="round"/>'
        '</svg>'
    ) % (size, int(size * 130 / 120), marker, ink, ink, ink, ink, ink, ink, ink, ink, ink, accent)


def doodle_character(kind: str, ink: str, marker: str, accent: str, size: int = 126) -> str:
    if kind == "pointer":
        return doodle_pointer_figure(ink, marker, accent, size)
    if kind == "spark":
        return doodle_spark_figure(ink, marker, accent, size)
    return doodle_lightbulb_figure(ink, marker, accent, size)


def doodle_star_badge(ink: str, marker: str, size: int = 58) -> str:
    """Original hand-drawn marker star & sparkle badge for index cards."""
    return (
        '<svg width="%d" height="%d" viewBox="0 0 64 64" fill="none">'
        '<path d="M32 6 L38 24 L56 26 L42 38 L46 56 L32 46 L18 56 L22 38 L8 26 L26 24 Z" '
        'fill="%s" stroke="%s" stroke-width="3.6" stroke-linejoin="round"/>'
        '</svg>'
    ) % (size, size, marker, ink)


def doodle_curved_arrow(ink: str, accent: str, width: int = 84, height: int = 52) -> str:
    """Original hand-drawn curved connector arrow."""
    return (
        '<svg width="%d" height="%d" viewBox="0 0 90 56" fill="none">'
        '<path d="M8 42 C26 14 54 12 78 24" stroke="%s" stroke-width="4.4" stroke-linecap="round"/>'
        '<path d="M66 13 L80 24 L65 34" stroke="%s" stroke-width="4.4" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M12 46 C28 24 52 21 71 29" stroke="%s" stroke-width="2.4" stroke-linecap="round" opacity="0.7"/>'
        '</svg>'
    ) % (width, height, ink, ink, accent)


def doodle_underline(marker: str, accent: str, width: int = 280) -> str:
    """Original double-pass marker underline swipe."""
    return (
        '<svg width="%d" height="22" viewBox="0 0 280 22" fill="none">'
        '<path d="M6 12 Q88 5 174 11 T274 9" stroke="%s" stroke-width="11" stroke-linecap="round" opacity="0.85"/>'
        '<path d="M14 16 Q116 11 264 15" stroke="%s" stroke-width="3.2" stroke-linecap="round"/>'
        '</svg>'
    ) % (width, marker, accent)
