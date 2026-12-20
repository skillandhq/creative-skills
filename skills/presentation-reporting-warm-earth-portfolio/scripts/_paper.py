"""Paper grain tile: a small seamless PNG drawn from the numbers the layout step returns.

Standard library only. The same numbers always give the same bytes, so a deck can be rebuilt
identically. The tile wraps on all four edges and is laid as the slide master background.
"""

from __future__ import annotations

import struct
import zlib


def _lcg(seed: int):
    state = (seed * 2654435761 + 97) & 0xFFFFFFFF
    while True:
        state = (state * 1664525 + 1013904223) & 0xFFFFFFFF
        yield state / 4294967296.0


def _chunk(tag: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def grain_tile_png(base_hex: str, size: int, amp: int, fibre: int, seed: int) -> bytes:
    size = max(32, min(512, int(size)))
    rnd = _lcg(seed)
    base = [int(base_hex[i:i + 2], 16) for i in (0, 2, 4)]
    # fine grain, softened with its wrapped neighbours
    raw = [[next(rnd) * 2 - 1 for _ in range(size)] for _ in range(size)]
    field = [[0.0] * size for _ in range(size)]
    for y in range(size):
        up, row, down = raw[y - 1], raw[y], raw[(y + 1) % size]
        for x in range(size):
            field[y][x] = (row[x] * 2 + row[x - 1] + row[(x + 1) % size] + up[x] + down[x]) / 6.0 * 1.7
    # slow mottling from a coarse wrapped grid
    cells = 8
    grid = [[next(rnd) * 2 - 1 for _ in range(cells)] for _ in range(cells)]
    step = size / float(cells)
    for y in range(size):
        gy = y / step
        y0 = int(gy) % cells
        ty = gy - int(gy)
        ty = ty * ty * (3 - 2 * ty)
        for x in range(size):
            gx = x / step
            x0 = int(gx) % cells
            tx = gx - int(gx)
            tx = tx * tx * (3 - 2 * tx)
            a = grid[y0][x0] * (1 - tx) + grid[y0][(x0 + 1) % cells] * tx
            b = grid[(y0 + 1) % cells][x0] * (1 - tx) + grid[(y0 + 1) % cells][(x0 + 1) % cells] * tx
            field[y][x] += (a * (1 - ty) + b * ty) * 0.30
    # short fibres
    for _ in range(max(0, fibre) * size // 8):
        x, y = int(next(rnd) * size), int(next(rnd) * size)
        length = 6 + int(next(rnd) * 22)
        tone = (next(rnd) * 2 - 1) * 0.9
        slope = (next(rnd) - 0.5) * 0.5
        for k in range(length):
            fy = int(y + k * slope) % size
            field[fy][(x + k) % size] += tone * (1 - abs(k / length - 0.5) * 2)
    rows = bytearray()
    for y in range(size):
        rows.append(0)
        for x in range(size):
            delta = field[y][x] * amp
            for c in base:
                rows.append(max(0, min(255, int(round(c + delta)))))
    head = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", head) + _chunk(b"IDAT", zlib.compress(bytes(rows), 9))
            + _chunk(b"IEND", b""))
