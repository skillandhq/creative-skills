"""Pure-function M4-HTML-SVG core for IMG-168 (Talk & Workshop Poster).

Standard library only: no file access, no network, no clock, no randomness.
A JSON-serialisable dict goes in, a JSON-serialisable dict comes out, byte-identical for equal input.
"""

from __future__ import annotations

from .assemble import assemble_talk_workshop_poster

__all__ = ["assemble_talk_workshop_poster"]
