"""Pure core of the Full-Page Screenshot Camera Tour.

JSON in, JSON out, deterministic. No file, network, image or browser access: the plan holds
shot-level camera keyframes and static HTML/CSS/SVG with image slots, never per-frame tables.
"""

from __future__ import annotations

from .assemble import assemble_camera_tour

__all__ = ["assemble_camera_tour"]
