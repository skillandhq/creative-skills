"""PNG and JPEG pictures with the standard library: pixel size, EXIF orientation and cover crops.

Pixels are never decoded. A JPEG's EXIF orientation is reset to 1 in the embedded copy and the
rotation or mirroring is applied to the picture shape instead, so viewers that honour EXIF and
viewers that ignore it show the same thing.
"""

from __future__ import annotations

import hashlib
import struct
from dataclasses import dataclass
from pathlib import Path

LARGE_IMAGE_BYTES = 8 * 1024 * 1024

# EXIF orientation -> (rotation in degrees clockwise, mirror horizontally)
_ORIENTATION = {1: (0, False), 2: (0, True), 3: (180, False), 4: (180, True), 5: (90, True), 6: (90, False), 7: (270, True), 8: (270, False)}


class ImageError(ValueError):
    pass


@dataclass
class ImageData:
    data: bytes
    kind: str  # "png" or "jpeg"
    width: int  # stored pixels
    height: int
    rotation: int = 0  # clockwise degrees to show it upright
    mirror: bool = False
    source: str = ""

    @property
    def ext(self) -> str:
        return "png" if self.kind == "png" else "jpeg"

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.data).hexdigest()

    @property
    def upright_size(self) -> tuple[int, int]:
        if self.rotation in (90, 270):
            return self.height, self.width
        return self.width, self.height

    @property
    def aspect(self) -> float:
        w, h = self.upright_size
        return w / h if h else 1.0

    @property
    def is_large(self) -> bool:
        """Pictures are embedded as they are (never resampled); warn the user above this size."""
        return len(self.data) > LARGE_IMAGE_BYTES


def _png_size(data: bytes) -> tuple[int, int]:
    if len(data) < 24 or data[12:16] != b"IHDR":
        raise ImageError("broken PNG header")
    return struct.unpack(">II", data[16:24])


def _jpeg_info(data: bytes) -> tuple[int, int, int, int | None]:
    """(width, height, orientation, offset of the orientation value or None)."""
    i = 2
    orientation, where = 1, None
    width = height = 0
    n = len(data)
    while i + 4 <= n:
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        if marker == 0xD9:
            break
        length = struct.unpack(">H", data[i + 2:i + 4])[0]
        segment = i + 4
        if marker == 0xE1 and data[segment:segment + 6] == b"Exif\x00\x00":
            found = _exif_orientation(data, segment + 6, length - 8)
            if found:
                orientation, where = found
        if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            height, width = struct.unpack(">HH", data[segment + 1:segment + 5])
            break
        i = segment + length - 2
    if not width or not height:
        raise ImageError("could not read the JPEG size")
    return width, height, orientation, where


def _exif_orientation(data: bytes, tiff: int, length: int) -> tuple[int, int] | None:
    order = data[tiff:tiff + 2]
    if order not in (b"II", b"MM"):
        return None
    fmt = "<" if order == b"II" else ">"
    try:
        ifd = struct.unpack(fmt + "I", data[tiff + 4:tiff + 8])[0]
        count = struct.unpack(fmt + "H", data[tiff + ifd:tiff + ifd + 2])[0]
        for k in range(count):
            entry = tiff + ifd + 2 + 12 * k
            tag, typ = struct.unpack(fmt + "HH", data[entry:entry + 4])
            if tag == 0x0112 and typ == 3:
                value = struct.unpack(fmt + "H", data[entry + 8:entry + 10])[0]
                return value, entry + 8
    except struct.error:
        return None
    return None


def load_image(source, *, name: str = "") -> ImageData:
    """Read a PNG or JPEG from a path or bytes. Other formats are refused."""
    if isinstance(source, (str, Path)):
        path = Path(source)
        data = path.read_bytes()
        name = name or path.name
    else:
        data = bytes(source)
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        width, height = _png_size(data)
        return ImageData(data, "png", width, height, source=name)
    if data[:2] == b"\xff\xd8":
        width, height, orientation, where = _jpeg_info(data)
        rotation, mirror = _ORIENTATION.get(orientation, (0, False))
        if where is not None and orientation != 1:
            # Reset the orientation tag to 1, in the byte order of the file's EXIF block.
            patched = bytearray(data)
            big = _byte_order_big(data, where)
            patched[where:where + 2] = (1).to_bytes(2, "big" if big else "little")
            data = bytes(patched)
        return ImageData(data, "jpeg", width, height, rotation, mirror, source=name)
    raise ImageError("only PNG and JPEG pictures are supported")


def _byte_order_big(data: bytes, where: int) -> bool:
    exif = data.rfind(b"Exif\x00\x00", 0, where)
    return data[exif + 6:exif + 8] == b"MM"


def cover_crop(image: ImageData, box_w: float, box_h: float, focus: tuple[float, float] = (0.5, 0.5)) -> tuple[float, float, float, float]:
    """Crop fractions (left, top, right, bottom) of the upright picture that fill box_w x box_h
    without distortion, keeping the focus point (0..1, 0..1) as central as possible."""
    if box_w <= 0 or box_h <= 0:
        return (0.0, 0.0, 0.0, 0.0)
    img = image.aspect
    box = box_w / box_h
    fx, fy = focus
    if img > box:  # wider: crop left and right
        keep = box / img
        left = min(max(fx - keep / 2, 0.0), 1.0 - keep)
        return (left, 0.0, 1.0 - keep - left, 0.0)
    keep = img / box
    top = min(max(fy - keep / 2, 0.0), 1.0 - keep)
    return (0.0, top, 0.0, 1.0 - keep - top)


def stored_crop(image: ImageData, upright: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
    """Map a crop of the upright picture to the stored pixels (srcRect is applied before rotation)."""
    left, top, right, bottom = upright
    if image.mirror:
        left, right = right, left
    rot = image.rotation
    if rot == 90:
        # stored top edge is shown on the right
        return (top, right, bottom, left)
    if rot == 180:
        return (right, bottom, left, top)
    if rot == 270:
        return (bottom, left, top, right)
    return (left, top, right, bottom)
