"""Font files with the standard library: read sfnt tables (TrueType, OpenType, collections),
find allowed faces in a Skill's fonts/ folder and in the system font folders, and check that a
bundled face carries the SIL Open Font License.

Only metrics and names are read. Nothing here draws glyphs, and nothing falls back to a font
that is not on the allowed list.
"""

from __future__ import annotations

import json
import struct
import sys
from functools import lru_cache
from pathlib import Path

FONT_SUFFIXES = (".ttf", ".otf", ".ttc", ".otc")
_ALLOWLIST = json.loads(Path(__file__).with_name("allowlist.json").read_text(encoding="utf-8"))


class FontError(ValueError):
    """A file that is not a usable sfnt font."""


def _u16(data: bytes, offset: int) -> int:
    return struct.unpack_from(">H", data, offset)[0]


def _u32(data: bytes, offset: int) -> int:
    return struct.unpack_from(">I", data, offset)[0]


def face_offsets(data: bytes) -> list[int]:
    """Offsets of the table directories in a font or font collection."""
    if len(data) < 12:
        raise FontError("file too short for a font")
    tag = data[:4]
    if tag == b"ttcf":
        count = _u32(data, 8)
        if count < 1 or count > 256 or len(data) < 12 + 4 * count:
            raise FontError("broken font collection header")
        return [_u32(data, 12 + 4 * i) for i in range(count)]
    if tag in (b"\x00\x01\x00\x00", b"OTTO", b"true"):
        return [0]
    raise FontError("not a TrueType or OpenType font")


def _decode_name(platform: int, encoding: int, raw: bytes) -> str | None:
    if platform == 0 or (platform == 3 and encoding in (0, 1, 10)):
        try:
            return raw.decode("utf-16-be")
        except UnicodeDecodeError:
            return None
    if platform == 1 and encoding == 0:
        return raw.decode("mac_roman", errors="replace")
    return None


class FontFace:
    """One face of a font file. Tables are parsed when first needed."""

    def __init__(self, path: Path, index: int = 0, data: bytes | None = None) -> None:
        self.path = Path(path)
        self.index = index
        self._data = data if data is not None else self.path.read_bytes()
        offsets = face_offsets(self._data)
        if index >= len(offsets):
            raise FontError(f"collection has {len(offsets)} faces, asked for {index}")
        base = offsets[index]
        if base + 12 > len(self._data):
            raise FontError("table directory outside the file")
        count = _u16(self._data, base + 4)
        self.tables: dict[str, tuple[int, int]] = {}
        for i in range(count):
            entry = base + 12 + 16 * i
            if entry + 16 > len(self._data):
                raise FontError("table directory truncated")
            tag, _checksum, offset, length = struct.unpack_from(">4sIII", self._data, entry)
            if offset + length > len(self._data):
                raise FontError(f"table {tag!r} outside the file")
            self.tables[tag.decode("latin-1")] = (offset, length)
        for required in ("head", "name", "cmap", "hhea", "hmtx"):
            if required not in self.tables:
                raise FontError(f"missing {required} table")
        head = self.tables["head"][0]
        self.units_per_em = _u16(self._data, head + 18) or 1000
        self.mac_style = _u16(self._data, head + 44)
        hhea = self.tables["hhea"][0]
        self.ascender, self.descender, self.line_gap = struct.unpack_from(">hhh", self._data, hhea + 4)
        self._num_hmetrics = _u16(self._data, hhea + 34)
        self._names: list[tuple[int, int, int, int, str]] | None = None
        self._cmap: dict[int, int] | None = None
        self._advances: list[int] | None = None

    # ------------------------------------------------------------------ names

    def _read_names(self) -> list[tuple[int, int, int, int, str]]:
        if self._names is None:
            data = self._data
            off = self.tables["name"][0]
            count = _u16(data, off + 2)
            storage = off + _u16(data, off + 4)
            names = []
            for i in range(count):
                rec = off + 6 + 12 * i
                platform, encoding, language, name_id, length, str_off = struct.unpack_from(">HHHHHH", data, rec)
                start = storage + str_off
                text = _decode_name(platform, encoding, data[start:start + length])
                if text is not None:
                    names.append((name_id, platform, encoding, language, text))
            self._names = names
        return self._names

    def name(self, name_id: int) -> str | None:
        """English name if present, otherwise the first decodable one."""
        best = None
        for nid, platform, _encoding, language, text in self._read_names():
            if nid != name_id:
                continue
            english = (platform == 3 and language == 0x409) or (platform == 1 and language == 0)
            if english:
                return text
            if best is None:
                best = text
        return best

    def names(self, name_id: int) -> set[str]:
        return {text for nid, _p, _e, _l, text in self._read_names() if nid == name_id}

    @property
    def family(self) -> str:
        return self.name(16) or self.name(1) or self.path.stem

    @property
    def subfamily(self) -> str:
        return self.name(17) or self.name(2) or "Regular"

    @property
    def families(self) -> set[str]:
        """Every family name the face answers to (typographic and legacy, all languages)."""
        return self.names(16) | self.names(1)

    @property
    def full_name(self) -> str:
        return self.name(4) or f"{self.family} {self.subfamily}"

    @property
    def postscript_name(self) -> str:
        return self.name(6) or ""

    @property
    def version(self) -> str:
        return self.name(5) or ""

    @property
    def license_text(self) -> str:
        return " ".join(filter(None, (self.name(13), self.name(14))))

    @property
    def is_variable(self) -> bool:
        return "fvar" in self.tables

    @property
    def weight(self) -> int:
        if "OS/2" in self.tables:
            return _u16(self._data, self.tables["OS/2"][0] + 4)
        return 700 if self.mac_style & 1 else 400

    @property
    def is_bold(self) -> bool:
        return self.weight >= 600 or bool(self.mac_style & 1)

    @property
    def is_italic(self) -> bool:
        return bool(self.mac_style & 2) or "italic" in self.subfamily.lower() or "oblique" in self.subfamily.lower()

    @property
    def embedding(self) -> int:
        """OS/2 fsType: 0 installable, 2 restricted, 4 preview and print, 8 editable."""
        if "OS/2" in self.tables:
            return _u16(self._data, self.tables["OS/2"][0] + 8)
        return 0

    def is_ofl(self) -> bool:
        text = self.license_text.lower()
        return "open font license" in text or "scripts.sil.org/ofl" in text or "openfontlicense.org" in text

    # ---------------------------------------------------------------- metrics

    def _read_cmap(self) -> dict[int, int]:
        data = self._data
        off = self.tables["cmap"][0]
        count = _u16(data, off + 2)
        best = None
        for i in range(count):
            platform, encoding, sub = struct.unpack_from(">HHI", data, off + 4 + 8 * i)
            fmt = _u16(data, off + sub)
            rank = {(3, 10, 12): 0, (0, 4, 12): 1, (0, 6, 12): 1, (3, 1, 4): 2, (0, 3, 4): 3, (0, 1, 4): 4}.get(
                (platform, encoding, fmt)
            )
            if rank is not None and (best is None or rank < best[0]):
                best = (rank, off + sub, fmt)
        if best is None:
            raise FontError("no Unicode character map")
        _rank, sub, fmt = best
        mapping: dict[int, int] = {}
        if fmt == 4:
            seg2 = _u16(data, sub + 6)
            n = seg2 // 2
            ends = struct.unpack_from(f">{n}H", data, sub + 14)
            starts = struct.unpack_from(f">{n}H", data, sub + 16 + seg2)
            deltas = struct.unpack_from(f">{n}h", data, sub + 16 + 2 * seg2)
            ro_base = sub + 16 + 3 * seg2
            ranges = struct.unpack_from(f">{n}H", data, ro_base)
            for k in range(n):
                start, end, delta, ro = starts[k], ends[k], deltas[k], ranges[k]
                if start > end:
                    continue
                for code in range(start, end + 1):
                    if code == 0xFFFF:
                        continue
                    if ro == 0:
                        glyph = (code + delta) & 0xFFFF
                    else:
                        where = ro_base + 2 * k + ro + 2 * (code - start)
                        if where + 2 > len(data):
                            continue
                        glyph = _u16(data, where)
                        if glyph:
                            glyph = (glyph + delta) & 0xFFFF
                    if glyph:
                        mapping[code] = glyph
        else:
            groups = _u32(data, sub + 12)
            for k in range(groups):
                start, end, first = struct.unpack_from(">III", data, sub + 16 + 12 * k)
                if end - start > 0x10FFFF:
                    continue
                for code in range(start, end + 1):
                    mapping[code] = first + (code - start)
        return mapping

    def has_char(self, char: str) -> bool:
        if self._cmap is None:
            self._cmap = self._read_cmap()
        return ord(char) in self._cmap

    def advance_em(self, char: str) -> float | None:
        """Advance width of a character in em, or None when the face has no glyph for it."""
        if self._cmap is None:
            self._cmap = self._read_cmap()
        glyph = self._cmap.get(ord(char))
        if glyph is None:
            return None
        if self._advances is None:
            off = self.tables["hmtx"][0]
            n = self._num_hmetrics
            self._advances = [_u16(self._data, off + 4 * i) for i in range(n)]
        if not self._advances:
            return None
        width = self._advances[glyph] if glyph < len(self._advances) else self._advances[-1]
        return width / self.units_per_em

    def natural_line_height(self) -> float:
        """hhea ascender + descender + line gap, in em."""
        return (self.ascender - self.descender + self.line_gap) / self.units_per_em

    def describe(self) -> dict:
        return {
            "file": self.path.name,
            "index": self.index,
            "family": self.family,
            "subfamily": self.subfamily,
            "version": self.version,
            "variable": self.is_variable,
            "weight": self.weight,
            "ofl": self.is_ofl(),
        }


def faces_in(path: Path) -> list[FontFace]:
    """All faces in a font file; an empty list when it is not a readable font."""
    try:
        data = Path(path).read_bytes()
        return [FontFace(path, i, data) for i in range(len(face_offsets(data)))]
    except (OSError, FontError, struct.error):
        return []


# --------------------------------------------------------------------------- allowed families


def allowed_families() -> dict[str, dict]:
    """The families the generator may name in a deck or use for previews (allowlist.json)."""
    return dict(_ALLOWLIST["families"])


def family_info(family: str) -> dict | None:
    return _ALLOWLIST["families"].get(family)


def download_page(family: str) -> str | None:
    info = family_info(family)
    return info.get("download") if info else None


def _norm(name: str) -> str:
    return "".join(ch for ch in name.lower() if ch.isalnum())


def system_font_dirs() -> list[Path]:
    home = Path.home()
    if sys.platform.startswith("win"):
        return [Path("C:/Windows/Fonts"), home / "AppData/Local/Microsoft/Windows/Fonts"]
    if sys.platform == "darwin":
        return [Path("/System/Library/Fonts"), Path("/Library/Fonts"), home / "Library/Fonts"]
    return [Path("/usr/share/fonts"), Path("/usr/local/share/fonts"), home / ".local/share/fonts", home / ".fonts"]


def _font_files(folder: Path) -> list[Path]:
    found = []
    try:
        for path in sorted(folder.rglob("*")):
            if path.suffix.lower() in FONT_SUFFIXES and path.is_file():
                found.append(path)
    except OSError:
        pass
    return found


class FontLibrary:
    """Finds faces of allowed families: first in the given folders (a Skill's fonts/ folder, a
    folder the user named), then in the system font folders."""

    def __init__(self, folders: tuple | list = (), include_system: bool = True) -> None:
        self.folders = [Path(f) for f in folders if f]
        self.include_system = include_system
        self._files: list[Path] | None = None
        self._faces: dict[Path, list[FontFace]] = {}
        self._found: dict[tuple, FontFace | None] = {}

    def files(self) -> list[Path]:
        if self._files is None:
            files: list[Path] = []
            for folder in self.folders:
                files += _font_files(folder)
            if self.include_system:
                for folder in system_font_dirs():
                    if folder.is_dir():
                        files += _font_files(folder)
            self._files = files
        return self._files

    def _faces_of(self, path: Path) -> list[FontFace]:
        if path not in self._faces:
            self._faces[path] = faces_in(path)
        return self._faces[path]

    def find(self, family: str, bold: bool = False, *, render: bool = False) -> FontFace | None:
        """A face of `family` (or, with render=True, of a family the allowlist accepts as the same
        design for previews). Static faces of the right weight are preferred; a variable face is
        used when it is the only one."""
        key = (family, bold, render)
        if key in self._found:
            return self._found[key]
        names = [family]
        info = family_info(family) or {}
        if render:
            names += list(info.get("render_aliases", []))
        wanted = {_norm(n) for n in names}
        files = self.files()
        hinted = [p for p in files if any(_norm(p.stem).startswith(w[: max(6, len(w) - 2)]) for w in wanted)]
        best = self._pick(hinted, wanted, bold)
        if best is None:
            best = self._pick(files, wanted, bold)
        self._found[key] = best
        return best

    def _pick(self, files: list[Path], wanted: set[str], bold: bool) -> FontFace | None:
        candidates = []
        for path in files:
            for face in self._faces_of(path):
                if not ({_norm(f) for f in face.families} & wanted):
                    continue
                if face.is_italic:
                    continue
                if face.is_variable:
                    score = 2
                elif face.is_bold == bold:
                    score = 0
                else:
                    score = 3
                # Prefer the folder order given (bundled first), then the regular weight 400/700.
                candidates.append((score, abs(face.weight - (700 if bold else 400)), str(path), face.index, face))
        if not candidates:
            return None
        candidates.sort(key=lambda c: c[:4])
        return candidates[0][4]


@lru_cache(maxsize=None)
def _system_library() -> FontLibrary:
    return FontLibrary(())


def library(folders: tuple = ()) -> FontLibrary:
    """A FontLibrary for the folders; the system-only library is shared."""
    if not folders:
        return _system_library()
    return FontLibrary(folders)


# --------------------------------------------------------------------------- bundled fonts

OFL_MARKERS = (
    "SIL OPEN FONT LICENSE",
    "Version 1.1",
    "PREAMBLE",
    "PERMISSION & CONDITIONS",
    "TERMINATION",
    "DISCLAIMER",
)


def check_bundled_folder(folder: Path, max_bytes: int = 1024 * 1024) -> list[str]:
    """Problems with a Skill's fonts/ folder: every font is an OFL face of at most max_bytes and
    has the full OFL text beside it. Returns readable problems (empty when fine)."""
    problems = []
    folder = Path(folder)
    if not folder.is_dir():
        return problems
    licenses = [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".txt"]
    full = []
    for path in licenses:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            problems.append(f"{path.name}: not UTF-8 text")
            continue
        upper = text.upper()
        if all(marker.upper() in upper for marker in OFL_MARKERS):
            full.append(path)
    for path in sorted(folder.iterdir()):
        if not path.is_file() or path.suffix.lower() == ".txt":
            continue
        if path.suffix.lower() not in (".ttf", ".otf"):
            problems.append(f"{path.name}: only .ttf/.otf fonts and OFL texts belong in fonts/")
            continue
        if path.stat().st_size > max_bytes:
            problems.append(f"{path.name}: {path.stat().st_size} bytes, more than {max_bytes}")
        faces = faces_in(path)
        if not faces:
            problems.append(f"{path.name}: not a readable TrueType/OpenType font")
            continue
        if not all(face.is_ofl() for face in faces):
            problems.append(f"{path.name}: the font's name table does not name the SIL Open Font License")
    if any(p.suffix.lower() in (".ttf", ".otf") for p in folder.iterdir()) and not full:
        problems.append("fonts/: no full SIL OFL 1.1 text (e.g. OFL.txt) beside the fonts")
    return problems
