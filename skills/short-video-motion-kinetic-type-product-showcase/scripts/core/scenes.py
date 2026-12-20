"""Kinetic Type shot builders: static HTML/SVG plates plus keyframe tracks for each shot and canvas."""

from __future__ import annotations

from typing import Any

from .stage import Stage, Track, num, rgba
from .textfit import esc, glyph_box, halve, has_cjk
from .tokens import label

EXPO = "easeOutExpo"
INOUT = "easeInOutCubic"
OUT = "easeOutCubic"
LINEAR = "linear"
SPRING = "spring"
BACK = "easeOutBack"


def _layer(lid: str, html: str, track: Track, opaque: bool = False) -> dict[str, Any]:
    out: dict[str, Any] = {"id": lid, "html": html, "keyframes": track.out()}
    if opaque:
        out["opaque"] = True
    return out


def _scene(st: Stage, shot: dict[str, Any], bg: str, layers: list[dict[str, Any]], texts: list[str],
           photo: str, motion: str, hits: list[float]) -> dict[str, Any]:
    return {
        "id": shot["id"], "label": shot["id"], "start": shot["start"], "end": shot["end"],
        "bgHtml": bg, "layers": layers,
        "meta": {"texts": [t for t in texts if t], "photo": photo, "motion": motion,
                 "hits": [num(shot["start"] + h, 2) for h in hits]},
    }


def _slam(st: Stage, track: Track, t: float, start_scale: float = 3.0, drift: float = 0.0) -> None:
    track.key(t, scale=start_scale, op=0.0)
    track.key(t + 0.2, EXPO, scale=1.0, op=1.0)
    if drift:
        track.key(st.dur, LINEAR, scale=1.0 + drift)


def _rise(st: Stage, track: Track, t: float, top: float, height: float, drift: float = 0.0) -> None:
    """Mask rise: the line climbs out of a fixed slot at its own baseline."""
    bottom = top + height * 1.12
    travel = height * 1.15
    track.key(t, dy=travel, clip=(0.0, 0.0, (st.H - (bottom - travel)) / st.H * 100.0, 0.0))
    track.key(t + 0.34, EXPO, dy=0.0, clip=(0.0, 0.0, max(0.0, (st.H - bottom - st.H * 0.02) / st.H * 100.0), 0.0))
    if drift:
        track.key(st.dur, LINEAR, dx=drift)


def _fade(st: Stage, track: Track, t: float, dx: float = 0.0, dy: float = 0.0, dur: float = 0.26) -> None:
    track.key(t, op=0.0, dx=dx, dy=dy)
    track.key(t + dur, OUT, op=1.0, dx=0.0, dy=0.0)


def _spring(st: Stage, track: Track, t: float, rot: float = 0.0) -> None:
    track.key(t, scale=0.3, op=0.0, rot=rot)
    track.key(t + 0.1, OUT, scale=0.72, op=1.0, rot=rot * 0.6)
    track.key(t + 0.55, SPRING, scale=1.0, rot=0.0)


def _wipe_out(st: Stage, color: str, from_top: bool) -> dict[str, Any]:
    track = Track(st)
    clip0 = (0.0, 0.0, 100.0, 0.0) if from_top else (100.0, 0.0, 0.0, 0.0)
    track.key(max(0.0, st.dur - 0.24), clip=clip0)
    track.key(st.dur, INOUT, clip=(0.0, 0.0, 0.0, 0.0))
    return _layer("wipe", st.rect(0, 0, st.W, st.H, color), track, opaque=True)


def _hit_times(shot: dict[str, Any], count: int, first: float, step_beats: float, given: list[float] | None) -> list[float]:
    dur, beat = shot["duration"], shot["beatSec"]
    if given:
        local = [h - shot["start"] for h in given]
        if all(0.0 <= h <= dur - 0.6 for h in local):
            return local
    step = beat * step_beats
    last_allowed = dur - 1.0
    if count > 1 and first + step * (count - 1) > last_allowed:
        step = max(0.2, (last_allowed - first) / (count - 1))
    return [first + step * i for i in range(count)]


def _stack(st: Stage, chunks: list[str], x: float, top: float, width: float, height: float, max_cap: float,
           gap_ratio: float = 0.17) -> list[dict[str, Any]]:
    """Justified block: every chunk is fitted to the column width, then the block is centred vertically."""
    factor = 1.0
    lines: list[dict[str, Any]] = []
    for _ in range(6):
        lines = []
        for chunk in chunks:
            fs, w, cap = st.fit(chunk, width, max_cap * factor)
            lines.append({"text": chunk, "fs": fs, "w": w, "cap": cap})
        gap = gap_ratio * sum(line["cap"] for line in lines) / max(1, len(lines))
        total = sum(line["cap"] for line in lines) + gap * (len(lines) - 1)
        if total <= height:
            break
        factor *= height / total * 0.995
    y = top + (height - total) / 2.0
    for line in lines:
        line["x"], line["y"] = x, y
        y += line["cap"] + gap
    return lines


# ------------------------------------------------------------------ hook
def hook(st: Stage, shot: dict[str, Any], model: dict[str, Any]) -> dict[str, Any]:
    c = st.c
    st.dur = shot["duration"]
    chunks = model["hookChunks"]
    words = [w for chunk in chunks for w in chunk.split(" ") if w]
    if st.H / st.W > 1.6 and len(chunks) < len(words) <= 4:
        chunks = words
    elif st.lang == "zh" and st.H / st.W > 1.6 and len(chunks) <= 2 and all(has_cjk(c) and " " not in c and len(c) >= 4 for c in chunks):
        chunks = [part for chunk in chunks for part in halve(chunk)]
    if st.H / st.W <= 1.6 and len(chunks) > 2:
        joiner = "" if (st.lang in ("zh", "ja") and all(has_cjk(c) for c in chunks)) else " "
        cut = min(range(1, len(chunks)), key=lambda i: (abs(st.dw(joiner.join(chunks[:i])) - st.dw(joiner.join(chunks[i:]))), i))
        chunks = [joiner.join(chunks[:cut]), joiner.join(chunks[cut:])]
    top = st.y0 + st.hud_h() + st.ch * 0.035
    height = st.y1 - top
    share = {1: 0.6, 2: 0.46, 3: 0.31}.get(len(chunks), 0.235)
    lines = _stack(st, chunks, st.x0, top, st.cw, height, height * share)
    hits = _hit_times(shot, len(lines), 0.0, 1.0 if len(lines) >= 3 else 1.5, None)
    layers = []
    for i, line in enumerate(lines):
        color = c["hi"] if (len(lines) > 1 and i >= (len(lines) + 1) // 2) else c["paper"]
        html = st.disp(line["text"], line["x"], line["y"], line["fs"], color, "hook line %d" % (i + 1))
        track = Track(st, line["x"] + line["w"] / 2.0, line["y"] + line["cap"] / 2.0)
        if i == 0:
            track.key(0.0, scale=1.08).key(0.2, EXPO, scale=1.0)
        elif i % 2 == 0:
            _slam(st, track, hits[i])
        else:
            _rise(st, track, hits[i], line["y"], line["cap"])
        layers.append(_layer("w%d" % (i + 1), html, track))
    layers.append(_wipe_out(st, c["accent"], from_top=False))
    bg = st.hud("ink", brand=model["brand"])
    return _scene(st, shot, bg, layers, chunks, "", "hook", hits)


# ------------------------------------------------------------------ product reveal
def name(st: Stage, shot: dict[str, Any], model: dict[str, Any]) -> dict[str, Any]:
    c = st.c
    st.dur = shot["duration"]
    beat = shot["beatSec"]
    hero = model["photos"][0]["id"]
    chunks = model["nameChunks"]
    two = st.shape != "wide" and len(chunks) == 2
    centre = st.H * (0.47 if st.shape == "tall" else 0.5)
    if two:
        max_cap = st.H * (0.2 if st.shape == "tall" else 0.27)
        lines = _stack(st, chunks, st.x0, centre - st.H * 0.3, st.cw, st.H * 0.6, max_cap, gap_ratio=0.2)
        mid = (lines[0]["y"] + lines[0]["cap"] + lines[1]["y"]) / 2.0
    else:
        text = " ".join(chunks)
        fs, w, cap = st.fit(text, st.cw, st.H * (0.36 if st.shape == "wide" else 0.22))
        lines = [{"text": text, "fs": fs, "w": w, "cap": cap, "x": st.x0, "y": centre - cap / 2.0}]
        mid = centre
    for line in lines:
        line["x"] = st.x0 + (st.cw - line["w"]) / 2.0
        st.note(line["x"], line["y"], line["w"], line["cap"], "product name", cap=line["cap"])
    mask_id = "ko-%s" % st.ratio.replace(":", "x")
    texts = "".join(
        '<text class="d" x="%s" y="%s" font-size="%s" fill="#000">%s</text>' % (
            num(line["x"]), num(line["y"] + (glyph_box(line["text"])["baseline"] - glyph_box(line["text"])["top"]) * line["fs"]),
            num(line["fs"], 2), esc(line["text"]))
        for line in lines)
    panel = (
        '<svg class="ko" width="%d" height="%d" viewBox="0 0 %d %d"><defs>'
        '<mask id="%s" maskUnits="userSpaceOnUse" x="0" y="0" width="%d" height="%d">'
        '<rect width="%d" height="%d" fill="#fff"/>%s</mask></defs>'
        '<rect width="%d" height="%d" fill="%s" mask="url(#%s)"/></svg>'
    ) % (st.W, st.H, st.W, st.H, mask_id, st.W, st.H, st.W, st.H, texts, st.W, st.H, c["accent"], mask_id)

    layers = []
    photo_track = Track(st).key(0.0, scale=1.14).key(st.dur, OUT, scale=1.0)
    layers.append(_layer("photo", st.photo(hero, 0, 0, st.W, st.H), photo_track, opaque=True))
    split_at = min(beat * 1.6, st.dur * 0.36)
    split_len = 0.5
    top_clip = (0.0, 0.0, (st.H - mid) / st.H * 100.0, 0.0)
    bottom_clip = (mid / st.H * 100.0, 0.0, 0.0, 0.0)
    upper = Track(st).key(0.0, clip=top_clip).key(split_at, clip=top_clip).key(split_at + split_len, INOUT, dy=-mid - 4)
    lower = Track(st).key(0.0, clip=bottom_clip).key(split_at, clip=bottom_clip).key(split_at + split_len, INOUT, dy=st.H - mid + 4)
    layers.append(_layer("panel-top", panel, upper))
    layers.append(_layer("panel-bottom", panel, lower))

    # Name plate and tagline chip sit on solid colour so they read on any photo.
    plate_cap = st.H * (0.058 if st.shape == "tall" else (0.06 if st.shape == "square" else 0.075))
    text = " ".join(chunks)
    fs, w, cap = st.fit(text, st.cw * 0.8, plate_cap)
    pad_x, pad_y = cap * 0.34, cap * 0.3
    tag_size = st.L(34)
    tag_lines = st.wrap(model["tagline"], tag_size, st.cw * 0.86 - tag_size, 1, "product.tagline")
    tag_h = tag_size * 1.62 if tag_lines else 0.0
    plate_h = cap + pad_y * 2
    plate_y = st.y1 - tag_h - plate_h
    st.note(st.x0, plate_y, w + pad_x * 2, plate_h, "name plate")
    plate_html = st.rect(st.x0, plate_y, w + pad_x * 2, plate_h, c["ink"]) + st.disp(
        text, st.x0 + pad_x, plate_y + pad_y, fs, c["paper"], check=False)
    t_plate = split_at + split_len - 0.12
    slide = -(st.x0 + w + pad_x * 2 + 30)
    plate_track = Track(st).key(t_plate, dx=slide).key(t_plate + 0.34, EXPO, dx=0.0)
    layers.append(_layer("name-plate", plate_html, plate_track))
    if tag_lines:
        tag_html, tag_w, _ = st.chip(tag_lines[0], st.x0, st.y1 - tag_h, tag_size, c["accent"], c["onAccent"], what="tagline")
        t_tag = t_plate + 0.16
        tag_track = Track(st).key(t_tag, dx=-(st.x0 + tag_w + 30)).key(t_tag + 0.34, EXPO, dx=0.0)
        layers.append(_layer("tagline", tag_html, tag_track))
    hud_track = Track(st)
    _fade(st, hud_track, split_at + split_len, dy=-12.0)
    layers.append(_layer("hud", st.hud("photo", brand=model["brand"]), hud_track))
    return _scene(st, shot, "", layers, [text, model["tagline"]], hero, "name", [0.0, split_at, t_plate])


# ------------------------------------------------------------------ selling points
def _point_items(st: Stage, point: dict[str, Any], width: float, caps: dict[str, float], colors: dict[str, str],
                 sub_lines_max: int = 2) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    ks = st.L(34)
    if point["kicker"]:
        items.append({"k": "label", "id": "kicker", "lines": [point["kicker"].upper()], "size": ks, "gap": ks * 0.75})
    if point["statValue"]:
        unit = point["statUnit"] + ("*" if point["basis"] else "")
        items.append({"k": "stat", "id": "stat", "value": point["statValue"], "unit": unit, "max_cap": caps["stat"],
                      "gap": caps["stat"] * 0.2, "w": width})
    for i, chunk in enumerate(point["chunks"]):
        last = i == len(point["chunks"]) - 1
        items.append({"k": "disp", "id": "h%d" % i, "text": chunk, "max_cap": caps["head"],
                      "gap": caps["head"] * (0.34 if last else 0.17), "w": width})
    ss = st.L(38)
    sub = st.wrap(point["sub"], ss, width, sub_lines_max, "sub line")
    if sub:
        items.append({"k": "label", "id": "sub", "lines": sub, "size": ss, "gap": ss * 0.8})
    return items


def _footnote(st: Stage, point: dict[str, Any], width: float) -> tuple[list[str], int]:
    size = st.L(27)
    if not point["basis"]:
        return [], size
    return st.wrap("* " + point["basis"], size, width, 2, "basis line"), size


def _counter(shot: dict[str, Any], total: int) -> str:
    return "%02d / %02d" % (shot["index"] + 1, total)


def point_wall(st: Stage, shot: dict[str, Any], model: dict[str, Any]) -> dict[str, Any]:
    c = st.c
    st.dur = shot["duration"]
    beat = shot["beatSec"]
    point = model["points"][shot["index"]]
    top = st.y0 + st.hud_h() + st.ch * 0.04
    if st.shape == "wide":
        col_w = st.cw * 0.52
        band = (st.W * 0.6, 0.0, st.W * 0.4 + 30, float(st.H))
        col_bottom = st.y1
        caps = {"stat": st.H * 0.3, "head": st.H * 0.13}
    else:
        col_w = st.cw
        band_h = st.H * (0.19 if st.shape == "tall" else 0.25)
        band = (-30.0, st.y1 - band_h, st.W + 60.0, band_h + st.safe["bottom"])
        col_bottom = band[1] - st.ch * 0.035
        caps = {"stat": st.H * (0.17 if st.shape == "tall" else 0.2), "head": st.H * (0.09 if st.shape == "tall" else 0.09)}
    note_lines, note_size = _footnote(st, point, col_w if st.shape == "wide" else st.cw - note_size_pad(st))
    if st.shape == "wide" and note_lines:
        col_bottom -= st.lab_h(note_lines, note_size) + note_size
    items = _point_items(st, point, col_w, caps, {})
    placed = st.flow(st.x0, top, col_w, col_bottom, items, valign="center" if st.shape == "wide" else "top")
    layers: list[dict[str, Any]] = []
    head_ids = [k for k in placed if k.startswith("h")]
    first_hit = beat if point["statValue"] else 0.0
    hits = _hit_times(shot, len(head_ids), first_hit, 1.0, point["hitTimes"])

    if "kicker" in placed:
        k = placed["kicker"]
        track = Track(st)
        _fade(st, track, 0.0, dx=-40.0)
        layers.append(_layer("kicker", st.lab(k["lines"], k["x"], k["y"], k["size"], c["paper"], True, "kicker"), track))
    if "stat" in placed:
        s = placed["stat"]
        html = st.disp(s["value"], s["x"], s["y"], s["fs"], c["hi"], "stat")
        if s["unit"]:
            unit_cap = glyph_box(s["unit"])["height"] * s["unit_fs"]
            html += st.disp(s["unit"], s["x"] + s["unit_x"], s["y"] + s["h"] - unit_cap, s["unit_fs"], c["paper"], "stat unit")
        track = Track(st, s["x"] + s["w"] / 2.0, s["y"] + s["h"] / 2.0)
        _slam(st, track, 0.0, 2.8)
        layers.append(_layer("stat", html, track))
    for i, hid in enumerate(head_ids):
        h = placed[hid]
        color = c["paper"] if point["statValue"] else (c["hi"] if i == len(head_ids) - 1 else c["paper"])
        html = st.disp(h["text"], h["x"], h["y"], h["fs"], color, "headline")
        track = Track(st, h["x"] + h["w"] / 2.0, h["y"] + h["h"] / 2.0)
        if point["statValue"]:
            _rise(st, track, hits[i], h["y"], h["h"])
        else:
            _slam(st, track, hits[i], 2.6, 0.0)
        layers.append(_layer(hid, html, track))
    t_band = min(st.dur - 1.3, max(hits[-1] + beat * 0.5 if hits else 0.0, beat * 2.0))
    bx, by, bw, bh = band
    band_html = st.photo(point["photo"], bx, by, bw, bh)
    band_track = Track(st)
    if st.shape == "wide":
        band_track.key(t_band, clip=(0.0, 0.0, 100.0, 0.0), dx=0.0)
        band_track.key(t_band + 0.42, INOUT, clip=(0.0, 0.0, 0.0, 0.0))
    else:
        band_track.key(t_band, clip=(0.0, 100.0, 0.0, 0.0), dx=0.0)
        band_track.key(t_band + 0.42, INOUT, clip=(0.0, 0.0, 0.0, 0.0))
    layers.append(_layer("photo-band", band_html, band_track))
    if "sub" in placed:
        s = placed["sub"]
        track = Track(st)
        _fade(st, track, t_band + 0.1, dy=24.0)
        layers.append(_layer("sub", st.lab(s["lines"], s["x"], s["y"], s["size"], rgba(c["paper"], 0.86), False, "sub line"), track))
    if note_lines:
        track = Track(st)
        _fade(st, track, t_band + 0.3)
        if st.shape == "wide":
            y = st.y1 - st.lab_h(note_lines, note_size)
            html = st.lab(note_lines, st.x0, y, note_size, rgba(c["paper"], 0.66), False, "basis line")
        else:
            html = _note_chip(st, note_lines, note_size, st.x0, st.y1 - note_size * 0.5, c["ink"], c["paper"])
        layers.append(_layer("basis", html, track))
    bg = st.hud("ink", _counter(shot, len(model["points"])), model["brand"])
    return _scene(st, shot, bg, layers, _texts(point), point["photo"], "point-wall", hits)


def note_size_pad(st: Stage) -> float:
    return st.L(27) * 1.2


def _note_chip(st: Stage, lines: list[str], size: float, x: float, bottom: float, bg: str, fg: str) -> str:
    """Basis line on a solid chip anchored by its bottom edge."""
    pad = size * 0.5
    height = st.lab_h(lines, size) + pad * 2
    width = max(st.lw(line, size) for line in lines) + pad * 2
    y = bottom - height
    st.note(x, y, width, height, "basis line", label_px=size)
    return st.rect(x, y, width, height, bg) + st.lab(lines, x + pad, y + pad, size, fg, False, check=False)


def _texts(point: dict[str, Any]) -> list[str]:
    stat = (point["statValue"] + (" " + point["statUnit"] if point["statUnit"] else "")) if point["statValue"] else ""
    return [point["kicker"], stat, " ".join(point["chunks"]), point["sub"], ("* " + point["basis"]) if point["basis"] else ""]


def point_plates(st: Stage, shot: dict[str, Any], model: dict[str, Any]) -> dict[str, Any]:
    c = st.c
    st.dur = shot["duration"]
    beat = shot["beatSec"]
    point = model["points"][shot["index"]]
    layers: list[dict[str, Any]] = []
    photo_track = Track(st).key(0.0, scale=1.12).key(st.dur, OUT, scale=1.0)
    layers.append(_layer("photo", st.photo(point["photo"], 0, 0, st.W, st.H), photo_track, opaque=True))

    # Bottom info bar: sub line plus basis line on solid ink.
    sub_size, note_size = st.L(38), st.L(27)
    pad = sub_size * 0.6
    sub = st.wrap(point["sub"], sub_size, st.cw - pad * 2, 2, "sub line")
    note = st.wrap("* " + point["basis"], note_size, st.cw - pad * 2, 2, "basis line") if point["basis"] else []
    bar_h = 0.0
    if sub or note:
        bar_h = pad * 2 + (st.lab_h(sub, sub_size) if sub else 0.0) + (st.lab_h(note, note_size) if note else 0.0)
        bar_h += note_size * 0.7 if (sub and note) else 0.0
    bar_y = st.y1 - bar_h

    cap = st.H * (0.1 if st.shape == "tall" else (0.11 if st.shape == "square" else 0.14))
    widest = max(st.dw(chunk) for chunk in point["chunks"])
    max_w = st.cw * (0.86 if st.shape != "wide" else 0.56)
    plates = []
    for chunk in point["chunks"]:
        box = glyph_box(chunk)
        fs = min(cap / box["height"], (max_w / 1.14) / max(0.2, widest))
        plates.append({"text": chunk, "fs": fs, "cap": box["height"] * fs, "w": st.dw(chunk) * fs})
    line_cap = max(p["cap"] for p in plates)
    pad_x, pad_y = line_cap * 0.3, line_cap * 0.24
    plate_h = line_cap + pad_y * 2
    step = plate_h * 0.94
    block_h = step * (len(plates) - 1) + plate_h
    kick_size = st.L(32)
    kick_h = kick_size * 1.62 if point["kicker"] else 0.0
    block_bottom = bar_y - st.ch * 0.045
    y = block_bottom - block_h
    if st.shape == "wide":
        y = min(y, st.y0 + st.ch * 0.36)
    hits = _hit_times(shot, len(plates), beat * 0.4, 1.0, point["hitTimes"])
    if point["kicker"]:
        html, kw, _ = st.chip(point["kicker"].upper(), st.x0, y - kick_h - line_cap * 0.12, kick_size, c["ink"], c["paper"], what="kicker")
        track = Track(st).key(hits[0] - 0.05, dx=-(st.x0 + kw + 30)).key(hits[0] + 0.25, EXPO, dx=0.0)
        layers.append(_layer("kicker", html, track))
    for i, plate in enumerate(plates):
        accent = i % 2 == 1
        bg, fg = (c["accent"], c["onAccent"]) if accent else (c["ink"], c["paper"])
        w = plate["w"] + pad_x * 2
        x = st.x0 + (line_cap * 0.35 if accent else 0.0)
        py = y + step * i
        st.note(x, py, w, plate_h, "headline plate", cap=plate["cap"])
        rot = -2.2 if not accent else 1.6
        html = ('<div class="bx" style="left:%spx;top:%spx;width:%spx;height:%spx;background:%s;transform:rotate(%sdeg)">'
                '<div class="kt d" style="left:%spx;top:%spx;font-size:%spx;color:%s">%s</div></div>') % (
                    num(x), num(py), num(w), num(plate_h), bg, num(rot, 1), num(pad_x),
                    num(pad_y + (line_cap - plate["cap"]) / 2.0 - glyph_box(plate["text"])["top"] * plate["fs"]),
                    num(plate["fs"], 2), fg, esc(plate["text"]))
        track = Track(st)
        travel = -(x + w + 60) if i % 2 == 0 else (st.W - x + 60)
        track.key(hits[i], dx=travel).key(hits[i] + 0.3, EXPO, dx=0.0)
        layers.append(_layer("plate%d" % (i + 1), html, track))
    t_after = (hits[-1] if hits else 0.0) + beat
    if point["statValue"]:
        d = min(st.W, st.H) * (0.34 if st.shape != "wide" else 0.36)
        cx = st.x1 - d / 2.0
        cy = st.y0 + st.hud_h() + st.ch * 0.04 + d / 2.0
        if st.shape == "wide":
            cy = st.y0 + st.ch * 0.5 - bar_h * 0.3
        st.note(cx - d / 2.0, cy - d / 2.0, d, d, "stat badge")
        unit = point["statUnit"] + ("*" if point["basis"] else "")
        fs, w, vcap = st.fit(point["statValue"], d * 0.66, d * 0.34)
        unit_size = max(st.L(40), d * 0.13)
        gap = d * 0.06
        total = vcap + (gap + unit_size * 0.86 if unit else 0.0)
        ty = cy - total / 2.0
        html = ('<div class="bx" style="left:%spx;top:%spx;width:%spx;height:%spx;background:%s;border-radius:50%%"></div>'
                % (num(cx - d / 2.0), num(cy - d / 2.0), num(d), num(d), c["accent"]))
        html += st.disp(point["statValue"], cx - w / 2.0, ty, fs, c["onAccent"], check=False)
        if unit:
            ufs = unit_size / glyph_box(unit)["height"] * 0.86
            html += st.disp(unit, cx - st.dw(unit) * ufs / 2.0, ty + vcap + gap, ufs, c["onAccent"], check=False)
        track = Track(st, cx, cy)
        _spring(st, track, min(t_after, st.dur - 1.2), rot=-16.0)
        layers.append(_layer("stat", html, track))
    if bar_h:
        html = st.rect(st.x0, bar_y, st.cw, bar_h, c["ink"])
        st.note(st.x0, bar_y, st.cw, bar_h, "info bar")
        ty = bar_y + pad
        if sub:
            html += st.lab(sub, st.x0 + pad, ty, sub_size, c["paper"], False, "sub line")
            ty += st.lab_h(sub, sub_size) + note_size * 0.7
        if note:
            html += st.lab(note, st.x0 + pad, ty, note_size, rgba(c["paper"], 0.7), False, "basis line")
        track = Track(st)
        t_bar = min(t_after + beat * 0.5, st.dur - 1.0)
        track.key(t_bar, dy=bar_h + 60.0, op=0.0).key(t_bar + 0.32, EXPO, dy=0.0, op=1.0)
        layers.append(_layer("info", html, track))
    layers.append(_layer("hud", st.hud("photo", _counter(shot, len(model["points"])), model["brand"]), Track(st).key(0.0)))
    return _scene(st, shot, "", layers, _texts(point), point["photo"], "point-plates", hits)


def point_split(st: Stage, shot: dict[str, Any], model: dict[str, Any]) -> dict[str, Any]:
    c = st.c
    st.dur = shot["duration"]
    beat = shot["beatSec"]
    point = model["points"][shot["index"]]
    fg = c["onAccent"]
    if st.shape == "wide":
        photo_box = (0.0, 0.0, st.W * 0.45, float(st.H))
        col_x = st.W * 0.45 + st.W * 0.04
        col_top, col_bottom = st.y0 + st.hud_h() + st.ch * 0.05, st.y1
        caps = {"stat": st.H * 0.11, "head": st.H * 0.17}
    else:
        ph = st.H * (0.37 if st.shape == "tall" else 0.36)
        photo_box = (0.0, 0.0, float(st.W), ph)
        col_x = st.x0
        col_top, col_bottom = ph + st.ch * 0.04, st.y1
        caps = {"stat": st.H * (0.06 if st.shape == "tall" else 0.075), "head": st.H * (0.13 if st.shape == "tall" else 0.125)}
    col_w = st.x1 - col_x
    note_lines, note_size = _footnote(st, point, col_w)
    if note_lines:
        col_bottom -= st.lab_h(note_lines, note_size) + note_size
    items: list[dict[str, Any]] = []
    ks = st.L(34)
    if point["kicker"]:
        items.append({"k": "label", "id": "kicker", "lines": [point["kicker"].upper()], "size": ks, "gap": ks * 0.7})
    for i, chunk in enumerate(point["chunks"]):
        items.append({"k": "disp", "id": "h%d" % i, "text": chunk, "max_cap": caps["head"], "gap": caps["head"] * 0.18, "w": col_w})
    plate_cap = caps["stat"]
    if point["statValue"]:
        items.append({"k": "box", "id": "stat", "h": plate_cap * 1.5, "gap": plate_cap * 0.36})
    ss = st.L(38)
    sub = st.wrap(point["sub"], ss, col_w, 2, "sub line")
    if sub:
        items.append({"k": "label", "id": "sub", "lines": sub, "size": ss, "gap": ss * 0.6})
    placed = st.flow(col_x, col_top, col_w, col_bottom, items, valign="center" if st.shape == "wide" else "top")
    layers: list[dict[str, Any]] = []
    px, py, pw, ph_ = photo_box
    photo_track = Track(st)
    if st.shape == "wide":
        photo_track.key(0.0, clip=(0.0, 100.0, 0.0, 0.0)).key(0.42, EXPO, clip=(0.0, 0.0, 0.0, 0.0))
    else:
        photo_track.key(0.0, clip=(0.0, 0.0, 100.0, 0.0)).key(0.42, EXPO, clip=(0.0, 0.0, 0.0, 0.0))
    layers.append(_layer("photo", st.photo(point["photo"], px, py, pw, ph_), photo_track))
    head_ids = [k for k in placed if k.startswith("h")]
    hits = _hit_times(shot, len(head_ids), beat * 0.5, 1.0, point["hitTimes"])
    if "kicker" in placed:
        k = placed["kicker"]
        track = Track(st)
        _fade(st, track, 0.1, dx=-40.0)
        layers.append(_layer("kicker", st.lab(k["lines"], k["x"], k["y"], k["size"], fg, True, "kicker"), track))
    for i, hid in enumerate(head_ids):
        h = placed[hid]
        track = Track(st, h["x"] + h["w"] / 2.0, h["y"] + h["h"] / 2.0)
        if i % 2 == 0:
            _slam(st, track, hits[i], 2.5, 0.0)
        else:
            _rise(st, track, hits[i], h["y"], h["h"])
        layers.append(_layer(hid, st.disp(h["text"], h["x"], h["y"], h["fs"], fg, "headline"), track))
    t_after = (hits[-1] if hits else 0.0) + beat
    if "stat" in placed:
        s = placed["stat"]
        unit = point["statUnit"] + ("*" if point["basis"] else "")
        text = point["statValue"] + ((" " + unit) if unit else "")
        fs, w, cap = st.fit(text, col_w - plate_cap, plate_cap)
        pw_ = w + plate_cap * 0.8
        st.note(s["x"], s["y"], pw_, s["h"], "stat plate", cap=cap)
        html = st.rect(s["x"], s["y"], pw_, s["h"], c["ink"], ";transform:rotate(-1.5deg)") + st.disp(
            text, s["x"] + plate_cap * 0.4, s["y"] + (s["h"] - cap) / 2.0, fs, c["hi"], check=False,
            extra=";transform:rotate(-1.5deg)")
        track = Track(st, s["x"] + pw_ / 2.0, s["y"] + s["h"] / 2.0)
        _spring(st, track, min(t_after, st.dur - 1.3), rot=-8.0)
        layers.append(_layer("stat", html, track))
    if "sub" in placed:
        s = placed["sub"]
        track = Track(st)
        _fade(st, track, min(t_after + beat * 0.5, st.dur - 1.0), dy=24.0)
        layers.append(_layer("sub", st.lab(s["lines"], s["x"], s["y"], s["size"], fg, False, "sub line"), track))
    if note_lines:
        track = Track(st)
        _fade(st, track, min(t_after + beat * 0.8, st.dur - 0.9))
        y = st.y1 - st.lab_h(note_lines, note_size)
        layers.append(_layer("basis", st.lab(note_lines, col_x, y, note_size, rgba(fg, 0.74), False, "basis line"), track))
    layers.append(_layer("hud", st.hud("photo", _counter(shot, len(model["points"])), model["brand"]), Track(st).key(0.0)))
    return _scene(st, shot, st.rect(0, 0, st.W, st.H, c["accent"]), layers, _texts(point), point["photo"], "point-split", hits)


# ------------------------------------------------------------------ price
def price(st: Stage, shot: dict[str, Any], model: dict[str, Any]) -> dict[str, Any]:
    c = st.c
    st.dur = shot["duration"]
    beat = shot["beatSec"]
    p = model["price"]
    fg = c["onAccent"]
    hero = model["photos"][0]["id"]
    top = st.y0 + st.hud_h() + st.ch * 0.04
    amount = p["symbol"] + p["amountText"]
    ks = st.L(36)
    row_size = st.L(60)
    note_size = st.L(28)
    notes = []
    if p["note"]:
        notes += st.wrap(p["note"], note_size, st.cw * (0.56 if st.shape == "wide" else 1.0), 2, "price.note")
    if p["basis"]:
        notes += st.wrap("* " + p["basis"], note_size, st.cw * (0.56 if st.shape == "wide" else 1.0), 2, "price.originalBasis")
    notes_h = st.lab_h(notes, note_size) if notes else 0.0
    col_bottom = st.y1 - (notes_h + note_size * 1.2 if notes else 0.0)
    if st.shape == "wide":
        col_w = st.cw * 0.56
        d = st.ch * 0.66
        sx, sy = st.x1 - d / 2.0 - st.cw * 0.02, st.y0 + st.ch * 0.52
        col_top = top
        max_cap = st.H * 0.36
    else:
        col_w = st.cw
        d = min(st.cw * 0.62, st.ch * (0.38 if st.shape == "tall" else 0.3))
        sx, sy = st.x1 - d / 2.0 - st.cw * 0.02, top + d / 2.0
        col_top = top + d * (1.0 if st.shape == "tall" else 0.96)
        max_cap = st.H * (0.23 if st.shape == "tall" else 0.22)
    items: list[dict[str, Any]] = [
        {"k": "label", "id": "kicker", "lines": [(p["label"] or label("price", st.lang)).upper()], "size": ks, "gap": ks * 0.7},
        {"k": "disp", "id": "amount", "text": amount, "max_cap": max_cap, "gap": max_cap * 0.16,
         "w": col_w},
    ]
    if p["originalText"]:
        items.append({"k": "box", "id": "row", "h": row_size * 1.62, "gap": 0.0})
    placed = st.flow(st.x0, col_top, col_w, col_bottom, items, valign="center" if st.shape == "wide" else "top")
    layers: list[dict[str, Any]] = []
    k = placed["kicker"]
    track = Track(st)
    _fade(st, track, 0.0, dx=-40.0)
    layers.append(_layer("kicker", st.lab(k["lines"], k["x"], k["y"], k["size"], fg, True, "price label"), track))
    a = placed["amount"]
    track = Track(st, a["x"] + a["w"] / 2.0, a["y"] + a["h"] / 2.0)
    _slam(st, track, 0.0, 3.2)
    layers.append(_layer("amount", st.disp(a["text"], a["x"], a["y"], a["fs"], fg, "price"), track))
    ring = max(8.0, d * 0.03)
    st.note(sx - d / 2.0, sy - d / 2.0, d, d, "product sticker")
    sticker = st.photo(hero, sx - d / 2.0, sy - d / 2.0, d, d,
                       ";border-radius:50%%;box-shadow:0 0 0 %spx %s" % (num(ring), fg))
    track = Track(st, sx, sy)
    _spring(st, track, beat, rot=-14.0)
    layers.append(_layer("sticker", sticker, track))
    hits = [0.0, beat]
    if "row" in placed:
        r = placed["row"]
        was = "%s %s%s" % (label("was", st.lang), p["symbol"], p["originalText"])
        was_w = st.lw(was, row_size)
        cap_top = r["y"] + (r["h"] - row_size * 0.7) / 2.0
        st.note(r["x"], cap_top, was_w, row_size * 0.7, "original price", label_px=row_size)
        t_row = min(beat * 1.6, st.dur - 1.6)
        track = Track(st)
        _fade(st, track, t_row, dy=20.0)
        layers.append(_layer("was", st.lab([was], r["x"], cap_top, row_size, rgba(fg, 0.82), True, check=False), track))
        strike_h = max(5.0, row_size * 0.09)
        sy_ = cap_top + row_size * 0.35 - strike_h / 2.0
        track = Track(st)
        right0 = (st.W - (r["x"] - 6)) / st.W * 100.0
        right1 = (st.W - (r["x"] + was_w + 10)) / st.W * 100.0
        track.key(t_row + beat * 0.5, clip=(0.0, right0, 0.0, 0.0)).key(t_row + beat * 0.5 + 0.26, INOUT, clip=(0.0, max(0.0, right1 - 1), 0.0, 0.0))
        layers.append(_layer("strike", st.rect(r["x"] - 6, sy_, was_w + 14, strike_h, fg), track))
        save = label("save", st.lang).replace("{amt}", p["symbol"] + p["saveText"])
        fs, w, cap = st.fit(save, col_w - was_w - row_size * 2.2, row_size * 0.86)
        plate_w, plate_h = w + cap * 0.9, r["h"]
        plate_x = r["x"] + was_w + row_size * 0.7
        st.note(plate_x, r["y"], plate_w, plate_h, "saving plate")
        html = st.rect(plate_x, r["y"], plate_w, plate_h, fg, ";transform:rotate(-2deg)") + st.disp(
            save, plate_x + cap * 0.45, r["y"] + (plate_h - cap) / 2.0, fs, c["accent"], check=False,
            extra=";transform:rotate(-2deg)")
        track = Track(st, plate_x + plate_w / 2.0, r["y"] + plate_h / 2.0)
        t_save = min(t_row + beat, st.dur - 1.1)
        _spring(st, track, t_save, rot=-9.0)
        layers.append(_layer("save", html, track))
        hits += [t_row, t_save]
    if notes:
        track = Track(st)
        _fade(st, track, min(beat * 3.2, st.dur - 0.9))
        layers.append(_layer("notes", st.lab(notes, st.x0, st.y1 - notes_h, note_size, rgba(fg, 0.78), False, "price notes"), track))
    layers.append(_wipe_out(st, c["ink"], from_top=True))
    bg = st.rect(0, 0, st.W, st.H, c["accent"]) + st.hud("accent", brand=model["brand"])
    texts = [amount, ("%s %s%s" % (label("was", st.lang), p["symbol"], p["originalText"])) if p["originalText"] else "",
             label("save", st.lang).replace("{amt}", p["symbol"] + p["saveText"]) if p["saveText"] else "",
             p["note"], ("* " + p["basis"]) if p["basis"] else ""]
    return _scene(st, shot, bg, layers, texts, hero, "price", hits)


# ------------------------------------------------------------------ end card
def end(st: Stage, shot: dict[str, Any], model: dict[str, Any]) -> dict[str, Any]:
    c = st.c
    st.dur = shot["duration"]
    beat = shot["beatSec"]
    hero = model["photos"][0]["id"]
    cta = model["ctaLabel"] or label("cta", st.lang)
    cta = cta.upper() if st.lang == "en" else cta
    if st.shape == "wide":
        photo_box = (st.W * 0.58, 0.0, st.W * 0.42, float(st.H))
        col_w = st.W * 0.58 - st.x0 - st.W * 0.04
        col_top = st.y0
        max_cap = st.H * 0.26
    else:
        ph = st.H * (0.44 if st.shape == "tall" else 0.36)
        photo_box = (0.0, 0.0, float(st.W), ph)
        col_w = st.cw
        col_top = ph + st.ch * 0.05
        max_cap = st.H * (0.2 if st.shape == "tall" else 0.2)
    note_size = st.L(27)
    disc = st.wrap(model["disclaimer"], note_size, col_w, 2, "disclaimer")
    col_bottom = st.y1 - (st.lab_h(disc, note_size) + note_size * 1.3 if disc else 0.0)
    cta_cap = st.H * (0.04 if st.shape == "tall" else 0.052)
    ds = st.L(38)
    items: list[dict[str, Any]] = [
        {"k": "disp", "id": "brand", "text": model["brand"].upper() if st.lang == "en" else model["brand"],
         "max_cap": max_cap, "gap": max_cap * 0.16, "w": col_w},
        {"k": "box", "id": "bar", "h": max(8.0, st.H * 0.008), "gap": st.ch * 0.045},
        {"k": "box", "id": "cta", "h": cta_cap * 2.0, "gap": ds * 0.9},
    ]
    detail = st.wrap(model["ctaDetail"], ds, col_w, 1, "cta.detail")
    if detail:
        items.append({"k": "label", "id": "detail", "lines": detail, "size": ds, "gap": 0.0})
    placed = st.flow(st.x0, col_top, col_w, col_bottom, items, valign="center" if st.shape == "wide" else "top")
    layers: list[dict[str, Any]] = []
    px, py, pw, ph_ = photo_box
    track = Track(st)
    if st.shape == "wide":
        track.key(0.0, clip=(0.0, 0.0, 0.0, 100.0)).key(0.5, EXPO, clip=(0.0, 0.0, 0.0, 0.0))
    else:
        track.key(0.0, clip=(0.0, 0.0, 100.0, 0.0)).key(0.5, EXPO, clip=(0.0, 0.0, 0.0, 0.0))
    layers.append(_layer("photo", st.photo(hero, px, py, pw, ph_), track))
    b = placed["brand"]
    track = Track(st, b["x"] + b["w"] / 2.0, b["y"] + b["h"] / 2.0)
    t_brand = beat * 0.3
    bottom = b["y"] + b["h"] * 1.12
    travel = b["h"] * 1.15
    track.key(t_brand, dy=travel, clip=(0.0, 0.0, (st.H - (bottom - travel)) / st.H * 100.0, 0.0))
    track.key(t_brand + 0.4, EXPO, dy=0.0, clip=(0.0, 0.0, max(0.0, (st.H - bottom - st.H * 0.02) / st.H * 100.0), 0.0))
    layers.append(_layer("brand", st.disp(b["text"], b["x"], b["y"], b["fs"], c["paper"], "brand"), track))
    bar = placed["bar"]
    track = Track(st)
    t_bar = beat
    track.key(t_bar, clip=(0.0, (st.W - bar["x"]) / st.W * 100.0, 0.0, 0.0)).key(t_bar + 0.4, INOUT, clip=(0.0, 0.0, 0.0, 0.0))
    layers.append(_layer("bar", st.rect(bar["x"], bar["y"], col_w, bar["h"], c["hi"]), track))
    ct = placed["cta"]
    fs, w, cap = st.fit(cta, col_w - cta_cap * 1.2, cta_cap)
    plate_w = w + cta_cap * 1.3
    st.note(ct["x"], ct["y"], plate_w, ct["h"], "call-to-action plate", cap=cap)
    html = st.rect(ct["x"], ct["y"], plate_w, ct["h"], c["accent"]) + st.disp(
        cta, ct["x"] + cta_cap * 0.65, ct["y"] + (ct["h"] - cap) / 2.0, fs, c["onAccent"], check=False)
    track = Track(st, ct["x"] + plate_w / 2.0, ct["y"] + ct["h"] / 2.0)
    t_cta = min(beat * 1.5, st.dur - 1.4)
    _spring(st, track, t_cta, rot=-5.0)
    layers.append(_layer("cta", html, track))
    if "detail" in placed:
        dd = placed["detail"]
        track = Track(st)
        _fade(st, track, t_cta + 0.3, dy=16.0)
        layers.append(_layer("detail", st.lab(dd["lines"], dd["x"], dd["y"], dd["size"], c["paper"], True, "cta.detail"), track))
    if disc:
        track = Track(st)
        _fade(st, track, t_cta + 0.45)
        y = st.y1 - st.lab_h(disc, note_size)
        layers.append(_layer("disclaimer", st.lab(disc, st.x0, y, note_size, rgba(c["paper"], 0.62), False, "disclaimer"), track))
    return _scene(st, shot, "", layers, [model["brand"], cta, model["ctaDetail"], model["disclaimer"]], hero, "end",
                  [t_brand, t_cta])


POINT_BUILDERS = (point_wall, point_plates, point_split)


def build(st: Stage, shot: dict[str, Any], model: dict[str, Any]) -> dict[str, Any]:
    kind = shot["kind"]
    if kind == "hook":
        return hook(st, shot, model)
    if kind == "name":
        return name(st, shot, model)
    if kind == "price":
        return price(st, shot, model)
    if kind == "end":
        return end(st, shot, model)
    return POINT_BUILDERS[shot["index"] % len(POINT_BUILDERS)](st, shot, model)
