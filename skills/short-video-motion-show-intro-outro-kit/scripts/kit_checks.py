"""Readability and delivery checks for the show package, measured on the rendered pixels.

Imported by render.py. Every transparent element is laid over four test backgrounds (#000000, #808080,
#FFFFFF, 64 px checkerboard); text plates are measured against each background pixel by pixel.
"""
from __future__ import annotations

import math
import statistics

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import kit_styles as styles

BACKGROUNDS = ("black", "grey", "white", "checker")
LABELS = {"black": "#000000", "grey": "#808080", "white": "#FFFFFF", "checker": "64 px checker"}


def background(name: str, size) -> Image.Image:
    w, h = size
    if name == "black":
        return Image.new("RGBA", size, (0, 0, 0, 255))
    if name == "grey":
        return Image.new("RGBA", size, (128, 128, 128, 255))
    if name == "white":
        return Image.new("RGBA", size, (255, 255, 255, 255))
    image = Image.new("RGBA", size, (255, 255, 255, 255))
    draw = ImageDraw.Draw(image)
    for y in range(0, h, 64):
        for x in range(0, w, 64):
            if (x // 64 + y // 64) % 2 == 0:
                draw.rectangle((x, y, x + 63, y + 63), fill=(0, 0, 0, 255))
    return image


_bg_cache: dict = {}


def cached_background(name, size):
    key = (name, size)
    if key not in _bg_cache:
        _bg_cache[key] = background(name, size)
    return _bg_cache[key]


def composite(frame: Image.Image, name: str) -> Image.Image:
    out = cached_background(name, frame.size).copy()
    out.alpha_composite(frame)
    return out


def four_up(frame: Image.Image, width: int = 1600) -> Image.Image:
    """2 × 2 sheet of the frame over the four test backgrounds, with a small label strip under each."""
    cell_w = width // 2
    cell_h = int(frame.height * cell_w / frame.width)
    sheet = Image.new("RGB", (cell_w * 2, (cell_h + 28) * 2), (40, 40, 40))
    draw = ImageDraw.Draw(sheet)
    for n, name in enumerate(BACKGROUNDS):
        tile = composite(frame, name).convert("RGB").resize((cell_w, cell_h), Image.LANCZOS)
        x, y = (n % 2) * cell_w, (n // 2) * (cell_h + 28)
        sheet.paste(tile, (x, y))
        draw.text((x + 10, y + cell_h + 7), LABELS[name], fill=(235, 235, 235))
    return sheet


_ratio_cache: dict = {}


def _ratio(a, b):
    key = (a, b)
    value = _ratio_cache.get(key)
    if value is None:
        if len(_ratio_cache) > 200000:
            _ratio_cache.clear()
        value = _ratio_cache[key] = styles.contrast(a, b)
    return value


def _grow(mask: Image.Image, steps: int, shrink: bool) -> Image.Image:
    out = mask
    for _ in range(steps):
        out = out.filter(ImageFilter.MinFilter(3) if shrink else ImageFilter.MaxFilter(3))
    return out


def _points(band: Image.Image, origin, limit=6000):
    data = band.load()
    w, h = band.size
    pts = [(x, y) for y in range(h) for x in range(w) if data[x, y]]
    if len(pts) > limit:
        pts = pts[:: len(pts) // limit + 1]
    return [(x + origin[0], y + origin[1]) for x, y in pts]


def plate_scores(frame: Image.Image, plates) -> list[dict]:
    """For each text plate, given its own alpha mask at the hold frame: the edge score (best of the keyline band
    0–2 px inside, the deep band 8–12 px inside and the ring 2–5 px outside, each the median per-pixel contrast
    against the background pixel behind it) and the text contrast on its measured fill (median of the deep band)."""
    results = []
    W, H = frame.size
    for label, mask, text_colour in plates:
        solid = mask.point(lambda v: 255 if v >= 250 else 0)
        box = solid.getbbox()
        row = {"plate": label, "text": text_colour, "edge": {}, "text_contrast": {}}
        if box is None:
            row.update(edge_min=0, text_min=0)
            row["pass"] = False
            results.append(row)
            continue
        x0, y0 = max(0, box[0] - 8), max(0, box[1] - 8)
        x1, y1 = min(W, box[2] + 8), min(H, box[3] + 8)
        crop = solid.crop((x0, y0, x1, y1))
        e2 = _grow(crop, 2, True)
        e8 = _grow(e2, 6, True)
        e12 = _grow(e8, 4, True)
        d2 = _grow(crop, 2, False)
        d5 = _grow(d2, 3, False)
        bands = {"keyline": ImageChops.subtract(crop, e2), "deep": ImageChops.subtract(e8, e12),
                 "ring": ImageChops.subtract(d5, d2)}
        pts = {k: _points(v, (x0, y0)) for k, v in bands.items()}
        row["rect"] = [box[0], box[1], box[2] - box[0], box[3] - box[1]]
        for name in BACKGROUNDS:
            comp = composite(frame, name).load()
            bg = cached_background(name, frame.size).load()
            scores = {}
            for key, points in pts.items():
                values = [_ratio(comp[p][:3], bg[p][:3]) for p in points]
                scores[key] = statistics.median(values) if values else 0.0
            row["edge"][name] = round(max(scores.values()), 2)
            fills = [comp[p][:3] for p in pts["deep"]]
            fill = tuple(int(statistics.median(c)) for c in zip(*fills)) if fills else (0, 0, 0)
            row["text_contrast"][name] = round(_ratio(styles.hex_rgb(text_colour), fill), 2)
        row["edge_min"] = min(row["edge"].values())
        row["text_min"] = min(row["text_contrast"].values())
        row["pass"] = row["edge_min"] >= styles.EDGE_TARGET and row["text_min"] >= styles.TEXT_TARGET
        results.append(row)
    return results


def alpha_max(frame: Image.Image) -> int:
    return frame.getchannel("A").getextrema()[1]


def _lab(rgb):
    def lin(c):
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb[:3])
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883

    def f(t):
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def edge_delta(expected: Image.Image, decoded: Image.Image) -> dict:
    """ΔE (CIE76) between the expected RGBA frame and the decoded transparent file, both laid over white and
    black, on the pixels within 2 px of the shape edges (where light or dark fringes would show)."""
    alpha = expected.getchannel("A")
    mask = alpha.point(lambda v: 255 if v >= 128 else 0)
    edges = ImageChops.difference(mask.filter(ImageFilter.MaxFilter(5)), mask.filter(ImageFilter.MinFilter(5)))
    box = edges.getbbox()
    out = {}
    if box is None:
        return {"white": None, "black": None, "pixels": 0}
    data = edges.load()
    points = [(x, y) for y in range(box[1], box[3], 2) for x in range(box[0], box[2], 2) if data[x, y]]
    if len(points) > 40000:
        points = points[:: len(points) // 40000 + 1]
    for name in ("white", "black"):
        a = composite(expected, name).load()
        b = composite(decoded, name).load()
        values = sorted(math.dist(_lab(a[p]), _lab(b[p])) for p in points)
        if not values:
            out[name] = None
            continue
        out[name] = {"median": round(values[len(values) // 2], 2), "p95": round(values[int(len(values) * 0.95)], 2),
                     "max": round(values[-1], 2)}
    out["pixels"] = len(points)
    return out


def overlaps(rect, area) -> bool:
    return rect[0] < area[2] and rect[2] > area[0] and rect[1] < area[3] and rect[3] > area[1]


def inside(rect, area) -> bool:
    return rect[0] >= area[0] - 0.5 and rect[1] >= area[1] - 0.5 and rect[2] <= area[2] + 0.5 and rect[3] <= area[3] + 0.5


def corners_clear(rect, size, corner=(160, 90)) -> bool:
    W, H = size
    cw, ch = corner
    for cx0, cy0, cx1, cy1 in ((0, 0, cw, ch), (W - cw, 0, W, ch), (0, H - ch, cw, H), (W - cw, H - ch, W, H)):
        if rect[0] < cx1 and rect[2] > cx0 and rect[1] < cy1 and rect[3] > cy0:
            return False
    return True


def dhash(image: Image.Image, width: int = 256) -> int:
    small = image.convert("L").resize((width, max(1, int(image.height * width / image.width))), Image.LANCZOS)
    tiny = small.resize((9, 8), Image.LANCZOS)
    px = list(tiny.getdata())
    bits = 0
    for row in range(8):
        for col in range(8):
            bits = (bits << 1) | (1 if px[row * 9 + col] > px[row * 9 + col + 1] else 0)
    return bits


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def mean_lightness(image: Image.Image, box=None) -> float:
    region = image.convert("RGB")
    if box:
        region = region.crop(box)
    small = region.resize((64, max(1, int(64 * region.height / max(1, region.width)))))
    values = [styles.lab_l(p) for p in small.getdata()]
    return sum(values) / len(values)
