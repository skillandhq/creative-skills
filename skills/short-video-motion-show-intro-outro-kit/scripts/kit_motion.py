"""Frame compositing for the show package: easing curves and transformed, clipped, faded sprite drawing.

Imported by the look modules. Sprites come from the browser; this module only moves finished pixels.
"""
from __future__ import annotations

import math

from PIL import Image

try:
    BICUBIC = Image.Resampling.BICUBIC
    AFFINE = Image.Transform.AFFINE
except AttributeError:  # Pillow < 9.1
    BICUBIC = Image.BICUBIC
    AFFINE = Image.AFFINE


def bezier(p1x, p1y, p2x, p2y):
    """CSS cubic-bezier timing function."""
    def sample(t, a, b):
        return ((1 - 3 * b + 3 * a) * t + (3 * b - 6 * a)) * t * t + 3 * a * t

    def ease(x):
        if x <= 0:
            return 0.0
        if x >= 1:
            return 1.0
        lo, hi, t = 0.0, 1.0, x
        for _ in range(40):
            v = sample(t, p1x, p2x)
            if abs(v - x) < 1e-5:
                break
            if v < x:
                lo = t
            else:
                hi = t
            t = (lo + hi) / 2
        return sample(t, p1y, p2y)
    return ease


def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else hi if v > hi else v


def progress(t, start, duration):
    if duration <= 0:
        return 1.0 if t >= start - 1e-6 else 0.0
    k = (t - start) / duration
    if k > 1 - 1e-6:
        return 1.0
    return 0.0 if k < 1e-6 else k


def lerp(a, b, k):
    return a + (b - a) * k


LINEAR = lambda x: clamp(x)  # noqa: E731
EASE_OUT = bezier(0.22, 1, 0.36, 1)


_alpha_cache: dict = {}


def faded(image: Image.Image, alpha: float) -> Image.Image:
    if alpha >= 0.999:
        return image
    level = int(round(clamp(alpha) * 255))
    lut = _alpha_cache.get(level)
    if lut is None:
        lut = _alpha_cache[level] = [v * level // 255 for v in range(256)]
    out = image.copy()
    out.putalpha(image.getchannel("A").point(lut))
    return out


def blit(frame: Image.Image, image: Image.Image, x: int, y: int, clip=None):
    """Alpha-composite `image` with its top-left at integer (x, y), limited to the frame and an optional clip."""
    x0, y0, x1, y1 = x, y, x + image.width, y + image.height
    cx0, cy0, cx1, cy1 = 0, 0, frame.width, frame.height
    if clip is not None:
        cx0, cy0 = max(cx0, int(math.floor(clip[0]))), max(cy0, int(math.floor(clip[1])))
        cx1, cy1 = min(cx1, int(math.ceil(clip[2]))), min(cy1, int(math.ceil(clip[3])))
    ix0, iy0, ix1, iy1 = max(x0, cx0), max(y0, cy0), min(x1, cx1), min(y1, cy1)
    if ix0 >= ix1 or iy0 >= iy1:
        return
    part = image if (ix0, iy0, ix1, iy1) == (x0, y0, x1, y1) else image.crop((ix0 - x, iy0 - y, ix1 - x, iy1 - y))
    frame.alpha_composite(part, (ix0, iy0))


def draw(frame: Image.Image, image: Image.Image, x: float, y: float, *, alpha: float = 1.0, scale: float = 1.0,
         rot: float = 0.0, anchor=None, clip=None):
    """Draw `image` whose untransformed top-left sits at (x, y) in frame pixels.
    scale and rot (degrees, clockwise) act around `anchor` (frame pixels; default the image centre)."""
    if alpha <= 0.001 or scale <= 0.001:
        return
    image = faded(image, alpha)
    if abs(scale - 1) < 1e-4 and abs(rot) < 1e-3 and abs(x - round(x)) < 1e-3 and abs(y - round(y)) < 1e-3:
        blit(frame, image, int(round(x)), int(round(y)), clip)
        return
    if anchor is None:
        anchor = (x + image.width / 2, y + image.height / 2)
    ax, ay = anchor
    angle = math.radians(rot)
    cos, sin = math.cos(angle) * scale, math.sin(angle) * scale

    def forward(px, py):
        dx, dy = px + x - ax, py + y - ay
        return ax + cos * dx - sin * dy, ay + sin * dx + cos * dy

    corners = [forward(0, 0), forward(image.width, 0), forward(0, image.height), forward(image.width, image.height)]
    bx0 = int(math.floor(min(c[0] for c in corners)))
    by0 = int(math.floor(min(c[1] for c in corners)))
    bx1 = int(math.ceil(max(c[0] for c in corners)))
    by1 = int(math.ceil(max(c[1] for c in corners)))
    if bx1 <= 0 or by1 <= 0 or bx0 >= frame.width or by0 >= frame.height:
        return
    det = cos * cos + sin * sin
    ic, is_ = cos / det, -sin / det
    # inverse: image point = R^-1 (frame point - anchor) + anchor - (x, y)
    a, b = ic, -is_
    d, e = is_, ic
    ox, oy = bx0 - ax, by0 - ay
    c = a * ox + b * oy + ax - x
    f = d * ox + e * oy + ay - y
    out = image.transform((bx1 - bx0, by1 - by0), AFFINE, (a, b, c, d, e, f), resample=BICUBIC)
    blit(frame, out, bx0, by0, clip)


def blank(size) -> Image.Image:
    return Image.new("RGBA", size, (0, 0, 0, 0))


def sine(t, period, phase=0.0):
    return math.sin(2 * math.pi * t / period + phase)
