"""Pure M4-HTML-SVG core for Seventies Warm Scene Mood Images (IMG-069).

Standard library only: JSON-serialisable dict in, dict out, deterministic. No file, network,
image or browser access. Photos are referenced through data-asset-id slots only.
"""

from __future__ import annotations

from .assemble import assemble_scene_mood_images

__all__ = ["assemble_scene_mood_images"]
