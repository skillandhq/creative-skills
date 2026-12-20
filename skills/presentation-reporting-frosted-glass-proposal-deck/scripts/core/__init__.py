"""Pure core of Frosted Glass Proposal Deck (PPT-054): JSON dict in, JSON dict out.

assemble_frosted_proposal(payload) checks the brief (prices recomputed with decimal arithmetic,
dates, sources, promise wording, client-logo permission), then returns the Slide IR of the whole
deck in the frosted-glass style, the quote sheet plan, the quote CSV and the audit.
Same input, same bytes out. No file, network, clock or random access.
"""

from __future__ import annotations

from .assemble import STEP_NAME, STEP_VERSION, assemble_frosted_proposal
from .i18n import VALID_LANGS
from .tokens import VALID_MOODS

__all__ = ["STEP_NAME", "STEP_VERSION", "VALID_LANGS", "VALID_MOODS", "assemble_frosted_proposal"]
