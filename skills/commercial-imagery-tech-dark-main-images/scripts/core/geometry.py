"""Layout geometry: photo fitting, crossing-free callout leader routing, dimension lines and slice planning."""

from __future__ import annotations

from typing import Any


def px(value: float) -> str:
    """Compact number for SVG and CSS coordinates."""
    text = "%.1f" % value
    return text[:-2] if text.endswith(".0") else text


def half(value: float) -> float:
    """Snap to the half-pixel grid so 1 px strokes stay crisp."""
    return int(value) + 0.5


def contain(box: tuple[float, float, float, float], w: int, h: int) -> tuple[float, float, float, float]:
    """Largest rect with aspect w:h centred inside box (x, y, width, height)."""
    bx, by, bw, bh = box
    if w <= 0 or h <= 0:
        return bx, by, bw, bh
    scale = min(bw / w, bh / h)
    fw, fh = w * scale, h * scale
    return round(bx + (bw - fw) / 2, 1), round(by + (bh - fh) / 2, 1), round(fw, 1), round(fh, 1)


def _split(callouts: list[dict[str, Any]], axis: str) -> tuple[list[int], list[int]]:
    """Split callout indexes into a near side and a far side along `axis`, at most 3 per side."""
    order = sorted(range(len(callouts)), key=lambda i: (callouts[i][axis], i))
    near = [i for i in order if callouts[i][axis] < 0.5]
    far = [i for i in order if callouts[i][axis] >= 0.5]
    while len(near) > 3:
        far.insert(0, near.pop())
    while len(far) > 3:
        near.append(far.pop(0))
    if not near and len(far) >= 2:
        near.append(far.pop(0))
    if not far and len(near) >= 2:
        far.insert(0, near.pop())
    return near, far


def _levels(starts: list[float], ends: list[float]) -> list[int]:
    """Elbow level per leader so that no two leaders of one side cross or overlap.

    Leaders are ordered along the side. One that travels forward (end > start) must bend closer to the photo than
    every later forward leader; backward leaders mirror that rule.
    """
    count = len(starts)
    levels = [0] * count
    forward = [i for i in range(count) if ends[i] > starts[i] + 0.5]
    backward = [i for i in range(count) if ends[i] < starts[i] - 0.5]
    for rank, i in enumerate(reversed(forward)):
        levels[i] = rank
    for rank, i in enumerate(backward):
        levels[i] = rank
    return levels


def route_callouts(callouts: list[dict[str, Any]], photo: tuple[float, float, float, float], *,
                   lo: float, hi: float, near_edge: float, far_edge: float, horizontal: bool,
                   step: float = 9.0, one_side: bool = False) -> list[dict[str, Any]]:
    """Place labels on two opposite sides of the photo and route elbow leaders to each anchor.

    horizontal=True  : labels sit in a row above (near) and below (far) the photo; lo/hi are the x extent of the rows,
                       near_edge / far_edge the y where leaders leave the labels.
    horizontal=False : labels sit in a column left (near) and right (far); lo/hi are the y extent,
                       near_edge / far_edge the x where leaders leave the labels.
    one_side=True    : every label goes to the far side (used when there are few callouts, so the photo can grow).
    Returns one dict per callout: side, slot (0-based), count (labels on that side), at (label position along the
    side), span (slot size), points (leader polyline as [x, y] pairs) and anchor [x, y].
    """
    fx, fy, fw, fh = photo
    axis, cross = ("ay", "ax") if horizontal else ("ax", "ay")
    near, far = ([], list(range(len(callouts)))) if one_side else _split(callouts, axis)
    out: list[dict[str, Any] | None] = [None] * len(callouts)
    for side, members in (("near", near), ("far", far)):
        if not members:
            continue
        members = sorted(members, key=lambda i: (callouts[i][cross], i))
        count = len(members)
        span = (hi - lo) / count
        starts = [half(lo + n * span) for n in range(count)]
        anchors = []
        for i in members:
            ax = fx + callouts[i]["ax"] * fw
            ay = fy + callouts[i]["ay"] * fh
            anchors.append((half(ax), half(ay)))
        ends = [a[0] if horizontal else a[1] for a in anchors]
        levels = _levels(starts, ends)
        edge = near_edge if side == "near" else far_edge
        direction = 1 if side == "near" else -1
        for n, i in enumerate(members):
            bend = half(edge + direction * (12 + levels[n] * step))
            ax, ay = anchors[n]
            if horizontal:
                pts = [[starts[n], edge], [starts[n], bend], [ax, bend], [ax, ay]]
            else:
                pts = [[edge, starts[n]], [bend, starts[n]], [bend, ay], [ax, ay]]
            if abs(starts[n] - ends[n]) < 1:
                pts = [pts[0], pts[-1]]
            out[i] = {"side": side, "slot": n, "count": count, "at": starts[n], "span": round(span, 1),
                      "points": pts, "anchor": [ax, ay]}
    return [o for o in out if o is not None]


def polyline(points: list[list[float]]) -> str:
    return " ".join("%s,%s" % (px(x), px(y)) for x, y in points)


def dimension_lines(product: tuple[float, float, float, float], gap: float = 20.0) -> dict[str, Any]:
    """Width line under the product and depth line on its right, each with end ticks."""
    x, y, w, h = product
    wy = half(y + h + gap)
    dx = half(x + w + gap)
    return {
        "width": {"x1": half(x), "x2": half(x + w), "y": wy, "mid": round(x + w / 2, 1)},
        "depth": {"y1": half(y), "y2": half(y + h), "x": dx, "mid": round(y + h / 2, 1)},
    }


def plan_slices(heights: list[int], scale_num: int = 1, scale_den: int = 1) -> list[dict[str, int]]:
    """Cut the long image only on module boundaries; coordinates are output pixels after integer-ratio scaling."""
    out = []
    top = 0
    for n, h in enumerate(heights):
        y0 = (top * scale_num + scale_den // 2) // scale_den
        y1 = ((top + h) * scale_num + scale_den // 2) // scale_den
        out.append({"index": n + 1, "y": y0, "height": y1 - y0})
        top += h
    return out
