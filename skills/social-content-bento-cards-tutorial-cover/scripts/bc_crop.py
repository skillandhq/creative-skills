"""Image utilities for Bento Cards Tutorial Video Cover: EXIF transpose, redaction, focus crop, cutout."""
from __future__ import annotations

from pathlib import Path

MIN_SIDE = 450
SOFT_UPSCALE = 1.6
MAX_UPSCALE = 2.6


class CropError(Exception):
    pass


def _pil():
    from PIL import Image, ImageFilter, ImageOps

    return Image, ImageFilter, ImageOps


def _pixels(image):
    getter = getattr(image, "get_flattened_data", None)
    return list(getter() if getter else image.getdata())


def open_image(path: Path, min_side: int = MIN_SIDE, keep_alpha: bool = False):
    Image, _, ImageOps = _pil()
    try:
        with Image.open(path) as handle:
            handle.load()
            image = ImageOps.exif_transpose(handle)
    except (OSError, ValueError) as error:
        raise CropError("%s could not be opened as an image (%s)." % (Path(path).name, error))
    has_alpha = image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info)
    image = image.convert("RGBA" if (keep_alpha and has_alpha) else "RGB")
    if min(image.size) < min_side:
        raise CropError(
            "%s is %dx%d; give a screenshot at least %d px on its shorter side so the cover stays sharp."
            % (Path(path).name, image.size[0], image.size[1], min_side)
        )
    return image


def to_px(box, size) -> tuple[int, int, int, int]:
    width, height = size
    left, top, w, h = box
    return (
        max(0, round(left * width)),
        max(0, round(top * height)),
        min(width, round((left + w) * width)),
        min(height, round((top + h) * height)),
    )


def redact(image, boxes):
    """Pixelate and blur each box so private details, third-party marks or strangers cannot be read back."""
    if not boxes:
        return image
    Image, ImageFilter, _ = _pil()
    out = image.copy()
    for value in boxes:
        l, t, r, b = to_px(value, out.size)
        if r - l < 2 or b - t < 2:
            continue
        part = out.crop((l, t, r, b))
        step = max(6, min(r - l, b - t) // 6)
        small = part.resize((max(1, (r - l) // step), max(1, (b - t) // step)), Image.BILINEAR)
        part = small.resize(part.size, Image.NEAREST).filter(ImageFilter.GaussianBlur(max(3, step / 2)))
        out.paste(part, (l, t))
    return out


def crop_box(size, focus, aspect: float, pad: float = 0.05) -> tuple[tuple[int, int, int, int], str]:
    width, height = size
    l, t, r, b = to_px(focus, size)
    fw, fh = max(1, r - l), max(1, b - t)
    grow = pad * max(fw, fh)
    fw2, fh2 = fw + 2 * grow, fh + 2 * grow
    if fw2 / fh2 < aspect:
        w, h = fh2 * aspect, fh2
    else:
        w, h = fw2, fw2 / aspect
    fit = "cover"
    if w > width or h > height:
        shrink = min(width / w, height / h)
        w, h = w * shrink, h * shrink
        if w + 1 < fw or h + 1 < fh:
            fit = "contain"
            w, h = min(width, fw2), min(height, fh2)
    cx, cy = (l + r) / 2, (t + b) / 2
    left = min(max(0, cx - w / 2), width - w)
    top = min(max(0, cy - h / 2), height - h)
    return (round(left), round(top), round(left + w), round(top + h)), fit


def crop_for_slot(image, focus, slot: tuple[int, int], scale: int, pad: float = 0.05) -> dict:
    box, fit = crop_box(image.size, focus, slot[0] / slot[1], pad)
    part = image.crop(box)
    cw, ch = part.size
    sx, sy = slot[0] * scale / cw, slot[1] * scale / ch
    factor = max(sx, sy) if fit == "cover" else min(sx, sy)
    base = max(slot[0] / cw, slot[1] / ch) if fit == "cover" else min(slot[0] / cw, slot[1] / ch)
    return {
        "image": part,
        "box": list(box),
        "fit": fit,
        "upscale": round(factor, 2),
        "upscale_1x": round(base, 2),
    }


def cutout(image):
    """Trim a transparent cut-out (person, product, mascot). Refuses opaque images."""
    if image.mode != "RGBA":
        raise CropError(
            "The cut-out has no transparent background. Supply a pre-cut PNG or WebP; "
            "this Skill does not remove backgrounds."
        )
    alpha = image.getchannel("A")
    values = _pixels(alpha.resize((64, 64)))
    clear = sum(1 for v in values if v < 16) / len(values)
    if clear < 0.05:
        raise CropError(
            "The cut-out is nearly opaque. Supply a pre-cut PNG or WebP; "
            "this Skill does not remove backgrounds."
        )
    bounds = alpha.point(lambda v: 255 if v > 16 else 0).getbbox()
    return image.crop(bounds) if bounds else image


def save_png(image, path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, "PNG")
    return path
