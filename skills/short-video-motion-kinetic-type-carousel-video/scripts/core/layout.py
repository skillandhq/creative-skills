"""Frame geometry: meta row, big-type stack, the image tile between the lines, points and closing rows."""

from __future__ import annotations

from .messages import issue
from .textfit import fit_stack, strip_marks, tokenize, wrap_count
from .tokens import RATIOS

HEAD_FLOOR = {"en": 84, "zh": 68, "ja": 68, "ko": 68}


def _r(value: float) -> float:
    return round(value, 1)


def layout_scene(scene: dict, ratio: str, lang: str) -> tuple:
    """Return (geometry, errors) for one scene in one frame."""
    frame = RATIOS[ratio]
    width, height, safe = frame["w"], frame["h"], frame["safe"]
    x0 = safe["left"]
    inner = width - safe["left"] - safe["right"]
    top = safe["top"]
    bottom = height - safe["bottom"]
    meta = frame["meta"]
    errors = []

    content_top = top + 14 + meta * 1.3 + 30
    point_size = frame["point"]
    indent = round(point_size * 0.95)
    points = []
    for k, text in enumerate(scene["points"]):
        plain = strip_marks(text)
        lines = wrap_count(plain, lang, point_size, (inner - indent) * 0.96)
        if lines > 2:
            errors.append(issue("TEXT_DOES_NOT_FIT", lang, "%s.points[%d]" % (scene["field"], k),
                                limit=point_size, ratio=ratio))
        points.append({"text": plain, "lines": min(2, lines), "h": min(2, lines) * point_size * 1.2})
    point_gap = point_size * 0.42
    closing_rows = []
    if scene["kind"] == "closing":
        if scene["url"]:
            closing_rows.append({"kind": "url", "text": scene["url"], "size": round(point_size * 1.5),
                                 "h": point_size * 1.5 * 1.9})
        if scene["note"]:
            lines = wrap_count(scene["note"], lang, meta, inner * 0.96)
            closing_rows.append({"kind": "note", "text": scene["note"], "size": meta, "h": lines * meta * 1.35})
    tail_h = sum(p["h"] for p in points) + point_gap * max(0, len(points) - 1)
    tail_h += sum(r["h"] for r in closing_rows) + 26 * max(0, len(closing_rows) - 1)
    tail_gap = 34 if tail_h else 0
    avail = bottom - content_top - tail_h - tail_gap

    image = scene["image"]
    tile_gap = 24
    tile_min = 0.0
    if image:
        widest = 2.7 if ratio == "1:1" else 2.3
        tile_min = inner / widest
    head_budget = avail - (tile_min + 2 * tile_gap if image else 0)
    tokens = tokenize(scene["headline"], lang)
    max_lines = 4 if ratio != "1:1" or not image else 3
    stack = fit_stack(tokens, lang, float(inner), max(60.0, head_budget), max_lines)
    if stack["minSize"] < HEAD_FLOOR[lang] - 0.5:
        errors.append(issue("TEXT_DOES_NOT_FIT", lang, scene["field"] + ".headline",
                            limit=HEAD_FLOOR[lang], ratio=ratio))

    tile_h = 0.0
    if image:
        aspect = max(0.95 if ratio == "9:16" else 1.25, min(2.7, image["w"] / float(image["h"])))
        tile_h = max(tile_min, min(inner / aspect, avail - stack["height"] - 2 * tile_gap))
    block = stack["height"] + (tile_h + 2 * tile_gap if image else 0)
    spare = max(0.0, avail - block)
    if scene["kind"] == "closing":
        y = content_top + spare * 0.42
    else:
        y = content_top + spare * (0.3 if tail_h else 0.42)

    rows = stack["rows"]
    split = 1 if len(rows) >= 2 else len(rows)
    lines = []
    tile = None
    for k, row in enumerate(rows):
        if image and k == split:
            tile = {"x": x0, "y": _r(y + tile_gap - row_gap), "w": inner, "h": _r(tile_h)}
            y = tile["y"] + tile_h + tile_gap
        lines.append({"x": x0, "y": _r(y), "w": row["width"], "h": row["box"], "size": row["size"],
                      "runs": row["runs"], "flush": row["flush"], "hasEm": row["hasEm"]})
        row_gap = row["gap"]
        y += row["box"] + row["gap"]
    if image and tile is None:
        tile = {"x": x0, "y": _r(y + tile_gap), "w": inner, "h": _r(tile_h)}
        y = tile["y"] + tile_h

    cursor = bottom - tail_h
    if scene["kind"] == "closing":
        cursor = min(cursor, y + 44) if closing_rows and closing_rows[0]["kind"] == "url" else cursor
    point_boxes = []
    for point in points:
        point_boxes.append({"x": x0, "y": _r(cursor), "w": inner, "h": _r(point["h"]), "size": point_size,
                            "indent": indent, "text": point["text"]})
        cursor += point["h"] + point_gap
    extra = []
    for row in closing_rows:
        if row["kind"] == "note":
            cursor = max(cursor, bottom - row["h"])
        extra.append({"kind": row["kind"], "x": x0, "y": _r(cursor), "w": inner, "h": _r(row["h"]),
                      "size": row["size"], "text": row["text"]})
        cursor += row["h"] + 26
    return {
        "w": width, "h": height, "safe": safe, "x0": x0, "inner": inner, "metaY": top + 14, "meta": meta,
        "barY": top, "lines": lines, "tile": tile, "points": point_boxes, "extra": extra,
        "headMin": stack["minSize"],
    }, errors
