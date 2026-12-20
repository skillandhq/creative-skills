"""Thin wrapper entry for short-video-motion-kinetic-type-event-teaser (VID-164)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from render_teaser import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
