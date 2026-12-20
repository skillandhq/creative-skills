"""Pure-function assembly core for SOC-011 Kawaii Cute RedNote Product Picks.

Zero I/O, zero network, zero browser/media imports — strictly JSON dict in/out.
"""

from __future__ import annotations

from .assemble import assemble_kawaii_rednote_picks
from .styles import SUPPORTED_AD_MODES, SUPPORTED_LANGS, SUPPORTED_MOODS

__all__ = [
    "SUPPORTED_AD_MODES",
    "SUPPORTED_LANGS",
    "SUPPORTED_MOODS",
    "assemble_kawaii_rednote_picks",
]
