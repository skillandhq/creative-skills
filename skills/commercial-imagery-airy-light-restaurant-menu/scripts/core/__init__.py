"""Pure-function M4-HTML-SVG core package for Airy Light Minimal Restaurant Menu (IMG-140)."""

from .assemble import STEP_NAME, STEP_VERSION, assemble_airy_light_menu
from .styles import ALL_FORMATS, DEFAULT_FORMATS, MOTIF_NAMES, PALETTE_NAMES, SUPPORTED_LANGS

__all__ = [
    "ALL_FORMATS",
    "DEFAULT_FORMATS",
    "MOTIF_NAMES",
    "PALETTE_NAMES",
    "STEP_NAME",
    "STEP_VERSION",
    "SUPPORTED_LANGS",
    "assemble_airy_light_menu",
]
