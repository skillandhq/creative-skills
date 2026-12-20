"""Small helpers for writing XML text: escaping, namespace names and declarations.

The names come from ooxml.json next to this file, so every module and the checker share them.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

_DATA = json.loads(Path(__file__).with_name("ooxml.json").read_text(encoding="utf-8"))

NS: dict[str, str] = dict(_DATA["namespaces"])
REL: dict[str, str] = dict(_DATA["relationships"])
CT: dict[str, str] = dict(_DATA["content_types"])
GRAPHIC_TABLE: str = _DATA["graphic_data"]["table"]

XML_DECL = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'

# Characters XML 1.0 cannot carry, plus lone surrogates and the two non-characters.
_INVALID = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


def clean(text: str) -> str:
    """Drop characters XML cannot store; tabs become spaces (slides do not use tab stops)."""
    return _INVALID.sub("", str(text).replace("\t", " "))


def esc(text: str) -> str:
    """Escape text content."""
    return clean(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def attr(text: str) -> str:
    """Escape an attribute value (always written in double quotes)."""
    return esc(text).replace('"', "&quot;").replace("\n", "&#10;").replace("\r", "&#13;")


def xmlns(*prefixes: str) -> str:
    """Namespace declarations for the given prefixes, e.g. xmlns("a", "r", "p")."""
    return " ".join(f'xmlns:{p}="{NS[p]}"' for p in prefixes)


def qname(prefix: str, local: str) -> str:
    """Clark notation for ElementTree: {namespace}local."""
    return "{" + NS[prefix] + "}" + local


def bool_attr(value: bool) -> str:
    """Booleans are written as "1" or "0"; some viewers ignore the shorter forms."""
    return "1" if value else "0"
