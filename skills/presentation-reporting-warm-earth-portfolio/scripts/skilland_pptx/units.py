"""Units and slide sizes. Layout works in points (1/72 inch); the file stores EMU integers."""

from __future__ import annotations

EMU_PER_PT = 12700
EMU_PER_INCH = 914400
EMU_PER_CM = 360000
PX_PER_PT = 96 / 72

# Width and height in points. "16:9" is PowerPoint's widescreen page (13.333 x 7.5 in).
SLIDE_SIZES = {
    "16:9": (960.0, 540.0),
    "4:3": (720.0, 540.0),
}
NOTES_SIZE = (540.0, 720.0)  # portrait 7.5 x 10 in


def emu(points: float) -> int:
    """Points to EMU, rounded to a whole EMU."""
    return int(round(points * EMU_PER_PT))


def pt(value_emu: int) -> float:
    return value_emu / EMU_PER_PT


def hundredths(points: float) -> int:
    """Font sizes and exact spacing are stored in hundredths of a point."""
    return int(round(points * 100))


def round_half(points: float) -> float:
    """Round to the nearest half point, the step used for font sizes and line pitch."""
    return round(points * 2) / 2


def slide_size(name: str) -> tuple[float, float]:
    try:
        return SLIDE_SIZES[name]
    except KeyError:
        raise ValueError(f"Unknown slide size {name!r}; use one of {', '.join(SLIDE_SIZES)}") from None
