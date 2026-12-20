"""Skilland scaffold: offline font finder (copy into <skill>/scripts/ unchanged).

Purpose
- Find installed fonts (system and per-user folders), workspace `./fonts`, and
  fonts in `--fonts-dir` folders by family name and weight, without bundling
  any font.
- Report a missing static weight instead of letting the browser fake bold.
- Check which characters a font cannot draw, measure text advances for
  engines without a browser, and write @font-face CSS that loads installed
  fonts with local() first (large CJK files loaded by url() can miss the
  headless time budget), falling back to the file.

What to change
- Nothing in this file. Declare what your Skill needs in the entry script:
    NEEDS = [FontNeed("title", "Noto Sans SC", (400, 700), "Chinese headings",
                      "fonts.google.com/noto/specimen/Noto+Sans+SC")]
    plan = resolve(NEEDS, args.fonts_dir)
    plan.missing  -> [(name, purpose)] for check_environment(extra_missing=...)
    plan.css()    -> @font-face rules using the need keys as private families
- Write download pages without a scheme (no "http" prefix): validate_pack
  rejects URLs in shipped files.

Limits
- Reads the name, OS/2, fvar, cmap, head, hhea and hmtx tables only. No
  kerning or shaping: measure() is an estimate for layout planning.
- WOFF/WOFF2 are skipped (browsers and office apps need installed TTF/OTF).
"""

from __future__ import annotations

import struct
import sys
from dataclasses import dataclass, field
from pathlib import Path

FONT_SUFFIXES = {".ttf", ".otf", ".ttc", ".otc"}
WEIGHT_WORDS = {
    "thin": 100, "hairline": 100, "extralight": 200, "ultralight": 200,
    "light": 300, "regular": 400, "normal": 400, "book": 400, "medium": 500,
    "semibold": 600, "demibold": 600, "bold": 700, "extrabold": 800,
    "ultrabold": 800, "black": 900, "heavy": 900,
}
WEIGHT_TOLERANCE = 50


def system_font_dirs() -> list[Path]:
    """Font folders to search, per OS. Tests may replace this function."""
    home = Path.home()
    if sys.platform.startswith("win"):
        return [Path("C:/Windows/Fonts"), home / "AppData/Local/Microsoft/Windows/Fonts"]
    if sys.platform == "darwin":
        return [Path("/System/Library/Fonts"), Path("/Library/Fonts"), home / "Library/Fonts"]
    return [Path("/usr/share/fonts"), Path("/usr/local/share/fonts"),
            home / ".local/share/fonts", home / ".fonts"]


def _compact(text: str) -> str:
    return "".join(ch for ch in text.lower() if ch.isalnum())


@dataclass
class Face:
    path: str
    index: int
    family: str
    typo_family: str
    subfamily: str
    full: str
    postscript: str
    weight: int
    italic: bool
    wght: tuple[float, float] | None
    names: set[str] = field(default_factory=set)
    _cmap: dict[int, int] | None = None
    _metrics: tuple[int, list[int]] | None = None

    def families(self) -> set[str]:
        return {_compact(n) for n in self.names if n}

    def covers_weight(self, weight: int) -> bool:
        if self.wght:
            return self.wght[0] - 1 <= weight <= self.wght[1] + 1
        return abs(self.weight - weight) <= WEIGHT_TOLERANCE

    def cmap(self) -> dict[int, int]:
        if self._cmap is None:
            self._cmap = _read_cmap(self.path, self.index)
        return self._cmap

    def uncovered(self, text: str) -> list[str]:
        table = self.cmap()
        return sorted({ch for ch in text if ord(ch) > 32 and not ch.isspace() and ord(ch) not in table})

    def measure(self, text: str, size: float) -> float:
        """Sum of glyph advances in pixels at font size `size` (no kerning)."""
        if self._metrics is None:
            self._metrics = _read_metrics(self.path, self.index)
        units, advances = self._metrics
        if not advances:
            return len(text) * size * 0.6
        table = self.cmap()
        last = advances[-1]
        total = 0
        for ch in text:
            gid = table.get(ord(ch), 0)
            total += advances[gid] if gid < len(advances) else last
        return total * size / units


# ---------------------------------------------------------------- reading

def _offsets(handle) -> list[int]:
    head = handle.read(12)
    if len(head) < 12:
        return []
    if head[:4] == b"ttcf":
        count = struct.unpack(">I", head[8:12])[0]
        if not 0 < count < 512:
            return []
        return list(struct.unpack(">%dI" % count, handle.read(4 * count)))
    if head[:4] in (b"\x00\x01\x00\x00", b"OTTO", b"true"):
        return [0]
    return []


def _tables(handle, offset: int) -> dict[bytes, tuple[int, int]]:
    handle.seek(offset)
    head = handle.read(12)
    if len(head) < 12:
        return {}
    count = struct.unpack(">H", head[4:6])[0]
    raw = handle.read(16 * count)
    tables = {}
    for i in range(min(count, len(raw) // 16)):
        tag, _, start, length = struct.unpack(">4sIII", raw[16 * i:16 * i + 16])
        tables[tag] = (start, length)
    return tables


def _table(handle, tables, tag: bytes, limit: int = 64 << 20) -> bytes:
    if tag not in tables:
        return b""
    start, length = tables[tag]
    handle.seek(start)
    return handle.read(min(length, limit))


def _names(data: bytes) -> dict[int, list[str]]:
    found: dict[int, list[tuple[int, str]]] = {}
    if len(data) < 6:
        return {}
    count, storage = struct.unpack(">HH", data[2:6])
    for i in range(count):
        rec = data[6 + 12 * i:18 + 12 * i]
        if len(rec) < 12:
            break
        platform, encoding, language, name_id, length, offset = struct.unpack(">6H", rec)
        if name_id not in (1, 2, 4, 6, 16, 17):
            continue
        raw = data[storage + offset:storage + offset + length]
        if platform == 3 and encoding in (0, 1, 10):
            text, rank = raw.decode("utf-16-be", "replace"), 0 if language == 0x409 else 1
        elif platform == 1 and encoding == 0:
            text, rank = raw.decode("latin-1", "replace"), 2
        elif platform == 0:
            text, rank = raw.decode("utf-16-be", "replace"), 3
        else:
            continue
        found.setdefault(name_id, []).append((rank, text.strip()))
    return {k: [t for _, t in sorted(v, key=lambda item: item[0])] for k, v in found.items()}


def _read_faces(path: Path) -> list[Face]:
    faces = []
    try:
        with path.open("rb") as handle:
            for index, offset in enumerate(_offsets(handle)):
                tables = _tables(handle, offset)
                names = _names(_table(handle, tables, b"name", 1 << 20))
                if not names:
                    continue
                os2 = _table(handle, tables, b"OS/2", 128)
                weight = struct.unpack(">H", os2[4:6])[0] if len(os2) >= 6 else 400
                italic = bool(struct.unpack(">H", os2[62:64])[0] & 1) if len(os2) >= 64 else False
                wght = None
                fvar = _table(handle, tables, b"fvar", 1 << 16)
                if len(fvar) >= 16:
                    axes_at, _, axis_count, axis_size = struct.unpack(">HHHH", fvar[4:12])
                    for a in range(axis_count):
                        rec = fvar[axes_at + a * axis_size:axes_at + a * axis_size + 20]
                        if len(rec) >= 16 and rec[:4] == b"wght":
                            low, _, high = struct.unpack(">iii", rec[4:16])
                            wght = (low / 65536, high / 65536)
                first = lambda key, default="": (names.get(key) or [default])[0]
                family = first(1)
                sub = first(2, "Regular")
                italic = italic or "italic" in sub.lower() or "oblique" in sub.lower()
                every = {n for key in (1, 4, 16) for n in names.get(key, [])}
                faces.append(Face(str(path), index, family, first(16, family), first(17, sub),
                                  first(4, family), first(6), weight, italic, wght, every))
    except (OSError, struct.error, ValueError):
        return []
    return faces


def _read_cmap(path: str, index: int) -> dict[int, int]:
    with open(path, "rb") as handle:
        offsets = _offsets(handle)
        if index >= len(offsets):
            return {}
        tables = _tables(handle, offsets[index])
        data = _table(handle, tables, b"cmap")
    if len(data) < 4:
        return {}
    best = None
    count = struct.unpack(">H", data[2:4])[0]
    for i in range(count):
        platform, encoding, offset = struct.unpack(">HHI", data[4 + 8 * i:12 + 8 * i])
        if offset + 2 > len(data):
            continue
        fmt = struct.unpack(">H", data[offset:offset + 2])[0]
        rank = {12: 0, 4: 1}.get(fmt)
        if rank is not None and platform in (0, 3) and (best is None or rank < best[0]):
            best = (rank, fmt, offset)
    table: dict[int, int] = {}
    if best is None:
        return table
    _, fmt, at = best
    if fmt == 12:
        groups = struct.unpack(">I", data[at + 12:at + 16])[0]
        for g in range(groups):
            start, end, gid = struct.unpack(">III", data[at + 16 + 12 * g:at + 28 + 12 * g])
            for code in range(start, min(end, 0x10FFFF) + 1):
                table[code] = gid + code - start
        return table
    seg2 = struct.unpack(">H", data[at + 6:at + 8])[0]
    ends = at + 14
    starts = ends + seg2 + 2
    deltas = starts + seg2
    ranges = deltas + seg2
    for s in range(seg2 // 2):
        end, = struct.unpack(">H", data[ends + 2 * s:ends + 2 * s + 2])
        start, = struct.unpack(">H", data[starts + 2 * s:starts + 2 * s + 2])
        delta, = struct.unpack(">h", data[deltas + 2 * s:deltas + 2 * s + 2])
        roff, = struct.unpack(">H", data[ranges + 2 * s:ranges + 2 * s + 2])
        for code in range(start, end + 1):
            if code == 0xFFFF:
                continue
            if roff == 0:
                gid = (code + delta) & 0xFFFF
            else:
                spot = ranges + 2 * s + roff + 2 * (code - start)
                gid = struct.unpack(">H", data[spot:spot + 2])[0] if spot + 2 <= len(data) else 0
                gid = (gid + delta) & 0xFFFF if gid else 0
            if gid:
                table[code] = gid
    return table


def _read_metrics(path: str, index: int) -> tuple[int, list[int]]:
    with open(path, "rb") as handle:
        offsets = _offsets(handle)
        tables = _tables(handle, offsets[index]) if index < len(offsets) else {}
        head = _table(handle, tables, b"head", 64)
        hhea = _table(handle, tables, b"hhea", 64)
        hmtx = _table(handle, tables, b"hmtx")
    units = struct.unpack(">H", head[18:20])[0] if len(head) >= 20 else 1000
    count = struct.unpack(">H", hhea[34:36])[0] if len(hhea) >= 36 else 0
    count = min(count, len(hmtx) // 4)
    advances = [struct.unpack(">H", hmtx[4 * i:4 * i + 2])[0] for i in range(count)]
    return units or 1000, advances


# ---------------------------------------------------------------- lookup

@dataclass
class FontNeed:
    """One font role. `key` becomes the private CSS family name."""
    key: str
    family: str
    weights: tuple[int, ...] = (400,)
    purpose: str = "text"
    download: str = ""
    alternates: tuple[str, ...] = ()
    file_hints: tuple[str, ...] = ()
    italic: bool = False


class FontIndex:
    """Lazy index. Hinted file names are read first; a full scan only when needed."""

    def __init__(self, extra_dirs=(), include_cwd_fonts: bool = True):
        extras = [Path(d) for d in extra_dirs or () if d]
        if include_cwd_fonts:
            try:
                local_fonts = Path.cwd() / "fonts"
                if local_fonts.is_dir() and all(local_fonts.resolve() != d.resolve() for d in extras if d.exists()):
                    extras.append(local_fonts)
            except OSError:
                pass
        self.extra = extras
        self._files: list[Path] | None = None
        self._faces: dict[str, list[Face]] = {}
        self._found: dict[tuple, list[Face]] = {}

    def files(self) -> list[Path]:
        if self._files is None:
            found: list[Path] = []
            for folder in self.extra:
                if folder.is_dir():
                    found += [p for p in sorted(folder.rglob("*")) if p.suffix.lower() in FONT_SUFFIXES]
            for folder in system_font_dirs():
                if not folder.is_dir():
                    continue
                walker = folder.iterdir() if sys.platform.startswith("win") else folder.rglob("*")
                try:
                    found += [p for p in sorted(walker) if p.suffix.lower() in FONT_SUFFIXES]
                except OSError:
                    continue
            self._files = found
        return self._files

    def faces(self, path: Path) -> list[Face]:
        key = str(path)
        if key not in self._faces:
            self._faces[key] = _read_faces(path)
        return self._faces[key]

    def candidates(self, family: str, hints=()) -> list[Face]:
        target = _compact(family)
        key = (target, tuple(hints))
        if key in self._found:
            return self._found[key]
        stems = [_compact(h) for h in hints] or [target]
        extra = tuple(str(d) for d in self.extra)

        def matches(face: Face) -> bool:
            if target in face.families():
                return True
            fam = _compact(face.family)
            return fam.startswith(target) and fam[len(target):] in WEIGHT_WORDS

        def pick(paths):
            return [f for p in paths for f in self.faces(p) if matches(f)]

        own, hinted, rest = [], [], []
        for path in self.files():
            if extra and str(path).startswith(extra):
                own.append(path)
            elif any(s in _compact(path.stem) for s in stems):
                hinted.append(path)
            else:
                rest.append(path)
        found = pick(own) + pick(hinted)
        if not found:
            found = pick(rest)
        self._found[key] = found
        return found


def _best(faces: list[Face], weight: int, italic: bool) -> Face | None:
    usable = [f for f in faces if f.italic == italic and f.covers_weight(weight)]
    if not usable:
        return None
    return min(usable, key=lambda f: (0 if f.wght is None else 1, abs(f.weight - weight)))


@dataclass
class FontPlan:
    faces: dict[str, dict[int, Face]] = field(default_factory=dict)
    families: dict[str, str] = field(default_factory=dict)
    missing: list[tuple[str, str]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def face(self, key: str, weight: int = 400) -> Face | None:
        table = self.faces.get(key) or {}
        if weight in table:
            return table[weight]
        return min(table.values(), key=lambda f: abs(f.weight - weight)) if table else None

    def uncovered(self, key: str, text: str) -> list[str]:
        face = self.face(key)
        return face.uncovered(text) if face else sorted(set(text))

    def css(self) -> str:
        """@font-face rules: font-family is the need key; local() first, file second."""
        rules = []
        for key, table in self.faces.items():
            seen = set()
            for weight, face in sorted(table.items()):
                ident = (face.path, face.index, weight if face.wght is None else "v")
                if ident not in seen:
                    seen.add(ident)
                    rules.append(face_rule(key, face, weight))
        return "\n".join(rules)


def _css_text(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def face_rule(family: str, face: Face, weight: int | None = None) -> str:
    """One @font-face rule for `face` under the private name `family` (local() first, then the file)."""
    span = "%d %d" % (int(face.wght[0]), int(face.wght[1])) if face.wght else str(weight or face.weight)
    sources = ['local("%s")' % _css_text(n) for n in dict.fromkeys([face.full, face.postscript]) if n]
    if face.index == 0:
        sources.append('url("%s")' % Path(face.path).resolve().as_uri())
    style = "italic" if face.italic else "normal"
    return ('@font-face{font-family:"%s";font-style:%s;font-weight:%s;font-display:block;src:%s}'
            % (_css_text(family), style, span, ",".join(sources)))


def weight_name(weight: int) -> str:
    names = {100: "Thin", 200: "ExtraLight", 300: "Light", 400: "Regular", 500: "Medium",
             600: "SemiBold", 700: "Bold", 800: "ExtraBold", 900: "Black"}
    return names.get(weight, str(weight))


def resolve(needs, fonts_dirs=(), index: FontIndex | None = None) -> FontPlan:
    """Find every need. Alternates are tried in order; gaps name the first family."""
    index = index or FontIndex(fonts_dirs)
    plan = FontPlan()
    for need in needs:
        table: dict[int, Face] = {}
        gaps = []
        for weight in need.weights:
            chosen = None
            for number, family in enumerate((need.family,) + tuple(need.alternates)):
                hints = need.file_hints if number == 0 else ()
                chosen = _best(index.candidates(family, hints), weight, need.italic)
                if chosen:
                    if number:
                        plan.notes.append("%s %s: using installed %s instead of %s."
                                          % (need.key, weight, family, need.family))
                    break
            if chosen:
                table[weight] = chosen
            else:
                gaps.append(weight)
        if table:
            plan.faces[need.key] = table
            plan.families[need.key] = need.family
        if gaps:
            label = ", ".join("%s (%d)" % (weight_name(w), w) for w in gaps)
            purpose = need.purpose + (" - download: " + need.download if need.download else "")
            plan.missing.append(("%s %s" % (need.family, label), purpose))
    return plan
