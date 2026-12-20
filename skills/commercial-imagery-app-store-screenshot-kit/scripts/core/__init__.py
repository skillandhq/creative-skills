"""Pure-function core package for App Store Screenshot Kit (IMG-224, M4-HTML-SVG).

Strictly JSON dict in -> JSON dict out:
- 0 filesystem I/O
- 0 network imports
- 0 media/browser/Pillow/subprocess calls
"""

from __future__ import annotations

from .assemble import assemble_kit
from .specs import ALL_FORMATS, DEFAULT_FORMATS, FORMAT_SPECS, LANGS
from .styles import THEMES

__all__ = [
    "ALL_FORMATS",
    "DEFAULT_FORMATS",
    "FORMAT_SPECS",
    "LANGS",
    "THEMES",
    "assemble_kit",
]
