"""Pure core of the Watercolor Wash Birthday & Anniversary Card (IMG-272).

JSON dict in, JSON dict out. No file, network, clock or random access: the brush
jitter is derived from the brief, so one brief always paints the same card.
"""

from .assemble import assemble_watercolor_card

__all__ = ["assemble_watercolor_card"]
