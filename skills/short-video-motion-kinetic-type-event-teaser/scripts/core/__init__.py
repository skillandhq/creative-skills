"""Pure-function core package for VID-164 (Kinetic Type Event Teaser)."""

from .assemble import (
    DEFAULT_BEAT_HZ,
    DEFAULT_BPM,
    MAX_DURATION_SEC,
    MAX_FLASH_HZ,
    MIN_DURATION_SEC,
    VALID_LANGS,
    VALID_MOODS,
    VALID_RATIOS,
    assemble_teaser,
)

__all__ = [
    "DEFAULT_BEAT_HZ",
    "DEFAULT_BPM",
    "MAX_DURATION_SEC",
    "MAX_FLASH_HZ",
    "MIN_DURATION_SEC",
    "VALID_LANGS",
    "VALID_MOODS",
    "VALID_RATIOS",
    "assemble_teaser",
]
