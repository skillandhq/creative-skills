"""Skilland PPTX writer: editable PowerPoint files with the Python standard library (3.9+).

One reviewed copy of this package ships inside every PPT Skill (scripts/skilland_pptx/), with
VERSION and MANIFEST.sha256; premium/framework/tools/validate_pack.py checks that each copy is
byte-for-byte the released version. Developer guide: premium/framework/pptx-writer.md.
"""

from __future__ import annotations

from pathlib import Path

__version__ = Path(__file__).with_name("VERSION").read_text(encoding="utf-8").strip()

from .deck import Deck  # noqa: E402
from .images import ImageData, load_image  # noqa: E402
from .richtext import FitError, Insets, Paragraph, Run, TextFrame, TypeSpec, para  # noqa: E402
from .slide import Cell, Connector, Fill, Picture, Shape, Slide, Stroke, Table, solid  # noqa: E402
from .styles import Style, get as get_style  # noqa: E402

__all__ = [
    "Cell",
    "Connector",
    "Deck",
    "Fill",
    "FitError",
    "ImageData",
    "Insets",
    "Paragraph",
    "Picture",
    "Run",
    "Shape",
    "Slide",
    "Stroke",
    "Style",
    "Table",
    "TextFrame",
    "TypeSpec",
    "__version__",
    "get_style",
    "load_image",
    "para",
    "solid",
]
