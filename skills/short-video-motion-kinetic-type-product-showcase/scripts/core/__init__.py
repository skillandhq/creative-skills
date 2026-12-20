"""Pure core of Kinetic Type Product Showcase Motion (JSON in, JSON out, no I/O)."""

from __future__ import annotations

from .assemble import assemble_kinetic_showcase
from .tokens import DEFAULT_MOOD, DEFAULT_RATIOS, FIT_PROBE, LANGS, MOODS, RATIOS

__all__ = ["assemble_kinetic_showcase", "DEFAULT_MOOD", "DEFAULT_RATIOS", "FIT_PROBE", "LANGS", "MOODS", "RATIOS"]
