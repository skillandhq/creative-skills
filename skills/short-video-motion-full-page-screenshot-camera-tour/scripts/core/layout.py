"""Bench plane layout: where each framed page and each numbered note sits, in plane units."""

from __future__ import annotations

from typing import Any

from .tokens import r

BROWSER_WIDTH = 1280.0     # plane units given to a desktop screenshot
PHONE_WIDTH = 420.0        # plane units given to a phone screenshot
BROWSER_BAR = 48.0
PHONE_BEZEL = 16.0
PAGE_GAP = 250.0
PLATE_PAD = 96.0           # room around a frame for its shadow
PHONE_SOURCE_MAX = 900     # source width at or below this is framed as a phone when frame = auto
MAX_ASPECT = 12.0
PLATE_MAX_SIDE = 11000.0
PLATE_MAX_AREA = 26.0e6
DOT = 58.0
NOTE_PAD = 14.0
LEADER = 44.0


def frame_kind(wanted: str, source_width: int) -> str:
    if wanted in ("browser", "phone"):
        return wanted
    return "phone" if source_width <= PHONE_SOURCE_MAX else "browser"


def layout_pages(pages: list) -> list:
    """`pages`: [{index, width, height, frame}] in source pixels. Returns frames in plane units."""
    out: list = []
    cursor = 0.0
    for page in pages:
        kind = frame_kind(page.get("frame") or "auto", page["width"])
        content_w = PHONE_WIDTH if kind == "phone" else BROWSER_WIDTH
        scale = content_w / page["width"]
        content_h = page["height"] * scale
        if kind == "phone":
            inset_l, inset_t = PHONE_BEZEL, PHONE_BEZEL
            fw, fh = content_w + 2 * PHONE_BEZEL, content_h + 2 * PHONE_BEZEL
        else:
            inset_l, inset_t = 0.0, BROWSER_BAR
            fw, fh = content_w, content_h + BROWSER_BAR
        plate = min(2.0, max(1.0, page["width"] / content_w))
        box_w, box_h = fw + 2 * PLATE_PAD, fh + 2 * PLATE_PAD
        plate = min(plate, PLATE_MAX_SIDE / box_h, (PLATE_MAX_AREA / (box_w * box_h)) ** 0.5)
        out.append({
            "index": page["index"], "kind": kind, "x": r(cursor, 2), "y": 0.0, "fw": r(fw, 2), "fh": r(fh, 2),
            "cx": r(cursor + inset_l, 2), "cy": r(inset_t, 2), "cw": r(content_w, 2), "ch": r(content_h, 2),
            "scale": scale, "plateScale": r(max(0.4, plate), 3),
            "sourceWidth": page["width"], "sourceHeight": page["height"],
        })
        cursor += fw + PAGE_GAP
    return out


def place_region(frame: dict, rect: list, index: int) -> dict:
    """Region rectangle (source pixels) on the plane, with its dot on a short leader to the left."""
    scale = frame["scale"]
    x, y = frame["cx"] + rect[0] * scale, frame["cy"] + rect[1] * scale
    w, h = rect[2] * scale, rect[3] * scale
    dot_x = x - 6.0 - LEADER - DOT * 0.5
    dot_y = y + min(h / 2.0, DOT * 0.5 + 6.0)
    left = dot_x - DOT / 2.0 - NOTE_PAD
    return {
        "index": index, "page": frame["index"], "x": r(x, 2), "y": r(y, 2), "w": r(w, 2), "h": r(h, 2),
        "dot": [r(dot_x, 2), r(dot_y, 2)],
        "box": [r(left, 2), r(y - NOTE_PAD, 2), r(x + w + NOTE_PAD - left, 2), r(h + 2 * NOTE_PAD, 2)],
    }


def page_item(frame: dict) -> dict[str, Any]:
    return {"x": r(frame["x"] - PLATE_PAD, 2), "y": r(frame["y"] - PLATE_PAD, 2),
            "w": r(frame["fw"] + 2 * PLATE_PAD, 2), "h": r(frame["fh"] + 2 * PLATE_PAD, 2)}
