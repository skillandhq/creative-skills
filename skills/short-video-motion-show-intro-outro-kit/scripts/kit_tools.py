"""Find and run the local tools of the show package: FFmpeg, a Chromium browser (Chrome or Edge) and fonts.

Imported by render.py. Everything here works offline and only reads font files and the pages it is given.
"""
from __future__ import annotations

import glob
import os
import re
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

HOME = Path.home()

FFMPEG_PLACES = [
    "C:/ffmpeg/bin/ffmpeg.exe",
    "C:/Program Files/ffmpeg/bin/ffmpeg.exe",
    "C:/ProgramData/chocolatey/bin/ffmpeg.exe",
    str(HOME / "AppData/Local/Microsoft/WinGet/Links/ffmpeg.exe"),
    str(HOME / "scoop/shims/ffmpeg.exe"),
    "/opt/homebrew/bin/ffmpeg",
    "/usr/local/bin/ffmpeg",
    "/usr/bin/ffmpeg",
    "/snap/bin/ffmpeg",
]
# Unzipped Windows builds (gyan.dev, BtbN) keep ffmpeg.exe in <folder>/bin.
FFMPEG_UNZIPPED = [
    "C:/ffmpeg*/bin/ffmpeg.exe", "C:/Program Files/ffmpeg*/bin/ffmpeg.exe", "C:/Programs/ffmpeg*/bin/ffmpeg.exe",
    "C:/Tools/ffmpeg*/bin/ffmpeg.exe", "D:/ffmpeg*/bin/ffmpeg.exe", "D:/Programs/ffmpeg*/bin/ffmpeg.exe",
    "D:/Tools/ffmpeg*/bin/ffmpeg.exe", str(HOME / "ffmpeg*/bin/ffmpeg.exe"),
    str(HOME / "Downloads/ffmpeg*/bin/ffmpeg.exe"),
    str(HOME / "AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg*/ffmpeg-*/bin/ffmpeg.exe"),
]
BROWSER_PLACES = [
    "C:/Program Files/Google/Chrome/Application/chrome.exe",
    "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
    str(HOME / "AppData/Local/Google/Chrome/Application/chrome.exe"),
    "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    "C:/Program Files/Microsoft/Edge/Application/msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
]
BROWSER_NAMES = ["chrome", "msedge", "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
                 "microsoft-edge", "microsoft-edge-stable"]
FONT_DIRS = [
    Path("C:/Windows/Fonts"),
    HOME / "AppData/Local/Microsoft/Windows/Fonts",
    Path("/Library/Fonts"), HOME / "Library/Fonts", Path("/System/Library/Fonts"),
    Path("/usr/share/fonts"), Path("/usr/local/share/fonts"), HOME / ".local/share/fonts", HOME / ".fonts",
]
FILE_HINTS = ("noto", "source", "han", "plex", "bungee", "archivo", "quicksand", "zcool", "qingke", "lxgw",
              "wenkai", "klee", "reggae", "gowun", "blackhan", "black_han", "pretendard")
# The same design under its other published family names.
ALIASES = {
    "Noto Sans SC": ["Noto Sans CJK SC", "Source Han Sans SC", "Source Han Sans CN"],
    "Noto Serif SC": ["Noto Serif CJK SC", "Source Han Serif SC", "Source Han Serif CN"],
    "Noto Sans JP": ["Noto Sans CJK JP", "Source Han Sans JP", "Source Han Sans"],
    "Noto Sans KR": ["Noto Sans CJK KR", "Source Han Sans KR", "Source Han Sans K"],
}
REQUIRED_ENCODERS = {"libx264": "H.264 MP4 (opaque intro, outro and chapter cards)",
                     "libvpx-vp9": "WebM with transparency (VP9 + alpha)",
                     "png": "PNG sequences with transparency"}
OPTIONAL_ENCODERS = {"prores_ks": "MOV ProRes 4444 with transparency (--mov)"}


# ---------------------------------------------------------------- FFmpeg

def ffmpeg_candidates(explicit: str | None = None) -> list[str]:
    found = []
    if explicit:
        path = Path(explicit).expanduser()
        if path.is_dir():
            path = path / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
        found.append(str(path))
    on_path = shutil.which("ffmpeg")
    if on_path:
        found.append(on_path)
    found.extend(p for p in FFMPEG_PLACES if Path(p).is_file())
    if os.name == "nt":
        for pattern in FFMPEG_UNZIPPED:
            found.extend(str(Path(p)) for p in sorted(glob.glob(pattern), reverse=True))
    unique = []
    for item in found:
        if item not in unique and Path(item).is_file():
            unique.append(item)
    return unique


def ffmpeg_encoders(ffmpeg: str) -> set[str]:
    try:
        result = subprocess.run([ffmpeg, "-nostdin", "-hide_banner", "-encoders"], stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=15, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return set()
    names = set()
    for line in result.stdout.decode("utf-8", "replace").splitlines():
        fields = line.split()
        if len(fields) >= 2 and len(fields[0]) == 6 and fields[0][0] in "VAS":
            names.add(fields[1])
    return names


def locate_ffmpeg(explicit: str | None, need: list[str]) -> tuple[str | None, list[str]]:
    """Return (ffmpeg, missing encoders). The first candidate with every needed encoder wins."""
    best, best_missing = None, list(need)
    for candidate in ffmpeg_candidates(explicit):
        encoders = ffmpeg_encoders(candidate)
        if not encoders:
            continue
        missing = [name for name in need if name not in encoders]
        if not missing:
            return candidate, []
        if best is None or len(missing) < len(best_missing):
            best, best_missing = candidate, missing
    return best, best_missing


def ffprobe_of(ffmpeg: str) -> str | None:
    folder = Path(ffmpeg).parent
    for name in ("ffprobe.exe", "ffprobe"):
        if (folder / name).is_file():
            return str(folder / name)
    return shutil.which("ffprobe")


# ---------------------------------------------------------------- browser

def locate_browser(explicit: str | None = None) -> str | None:
    if explicit:
        path = Path(explicit).expanduser()
        if path.is_file():
            return str(path)
        return shutil.which(explicit)
    for place in BROWSER_PLACES:
        if Path(place).is_file():
            return place
    for name in BROWSER_NAMES:
        found = shutil.which(name)
        if found:
            return found
    return None


def run_browser(browser: str, page: Path, size: tuple[int, int], profile: Path, *, screenshot: Path | None = None,
                dump: bool = False, budget_ms: int = 5000, timeout: int = 240, pids: list | None = None) -> str:
    """Load one local page in a throwaway headless profile that cannot reach the internet."""
    profile.mkdir(parents=True, exist_ok=True)
    args = [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--mute-audio", "--no-first-run",
            "--no-default-browser-check", "--disable-extensions", "--disable-sync", "--disable-background-networking",
            "--disable-component-update", "--disable-default-apps", "--disable-domain-reliability", "--no-pings",
            "--allow-file-access-from-files", "--force-device-scale-factor=1",
            "--host-resolver-rules=MAP * ~NOTFOUND", "--proxy-server=127.0.0.1:9",
            "--default-background-color=00000000", "--window-size=%d,%d" % size,
            "--virtual-time-budget=%d" % budget_ms, "--user-data-dir=" + str(profile)]
    if screenshot is not None:
        args.append("--screenshot=" + str(screenshot))
    if dump:
        args.append("--dump-dom")
    args.append(page.resolve().as_uri())
    process = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    if pids is not None:
        pids.append(process.pid)
    try:
        out, _ = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        process.kill()
        process.communicate()
        raise RuntimeError("The browser did not finish the page in time.") from None
    finally:
        for _ in range(20):
            try:
                shutil.rmtree(profile)
                break
            except OSError:
                time.sleep(0.25)
    if screenshot is not None and not screenshot.is_file():
        raise RuntimeError("The browser did not write a screenshot.")
    return out.decode("utf-8", "replace")


# ---------------------------------------------------------------- fonts

class Face:
    def __init__(self, path: Path, index: int, families: set, weight: int, variable: bool, italic: bool,
                 full: str, cmap: set | None):
        self.path, self.index, self.families = path, index, families
        self.weight, self.variable, self.italic, self.full = weight, variable, italic, full
        self._cmap = cmap

    def covers(self, char: str) -> bool:
        if self._cmap is None:
            self._cmap = read_cmap(self.path, self.index)
        return ord(char) in self._cmap

    @property
    def css_src(self) -> str:
        if self.path.suffix.lower() == ".ttc":
            return "local(%s)" % css_string(self.full)
        return "url(%s)" % css_string(self.path.resolve().as_uri())


def css_string(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _tables(data: bytes, offset: int) -> dict:
    count = struct.unpack_from(">H", data, offset + 4)[0]
    tables = {}
    for i in range(count):
        tag, _, start, length = struct.unpack_from(">4sIII", data, offset + 12 + 16 * i)
        tables[tag.decode("latin-1")] = (start, length)
    return tables


def _face_offsets(data: bytes) -> list[int]:
    if data[:4] == b"ttcf":
        count = struct.unpack_from(">I", data, 8)[0]
        return list(struct.unpack_from(">%dI" % count, data, 12))
    return [0]


def _names(data: bytes, table: tuple) -> dict:
    start, _ = table
    _, count, strings = struct.unpack_from(">HHH", data, start)
    names = {}
    for i in range(count):
        platform, encoding, language, name_id, length, offset = struct.unpack_from(">6H", data, start + 6 + 12 * i)
        raw = data[start + strings + offset:start + strings + offset + length]
        if platform == 3 or platform == 0:
            text = raw.decode("utf-16-be", "replace")
        elif platform == 1 and encoding == 0:
            text = raw.decode("mac_roman", "replace")
        else:
            continue
        names.setdefault(name_id, []).append((language, text))
    return names


def read_header(path: Path, size_limit: int = 64 * 1024 * 1024) -> list[Face]:
    try:
        if path.stat().st_size > size_limit:
            return []
        with path.open("rb") as stream:
            data = stream.read()
    except OSError:
        return []
    faces = []
    try:
        for index, offset in enumerate(_face_offsets(data)):
            tables = _tables(data, offset)
            if "name" not in tables or "cmap" not in tables:
                continue
            names = _names(data, tables["name"])
            families = {text.strip() for key in (16, 1) for _, text in names.get(key, []) if text.strip()}
            english = [t for lang, t in names.get(16, []) + names.get(1, []) if lang in (0x409, 0)]
            full = next((t for lang, t in names.get(4, []) if lang in (0x409, 0)), "")
            weight, italic = 400, False
            if "OS/2" in tables:
                start = tables["OS/2"][0]
                weight = struct.unpack_from(">H", data, start + 4)[0]
                italic = bool(struct.unpack_from(">H", data, start + 62)[0] & 1)
            subfamily = " ".join(t for _, t in names.get(2, []) + names.get(17, [])).lower()
            if "italic" in subfamily or "oblique" in subfamily:
                italic = True
            faces.append(Face(path, index, families | set(english), weight, "fvar" in tables, italic, full, None))
    except (struct.error, UnicodeDecodeError, ValueError):
        return []
    return faces


def read_cmap(path: Path, index: int = 0) -> set:
    with path.open("rb") as stream:
        data = stream.read()
    offset = _face_offsets(data)[index]
    start = _tables(data, offset)["cmap"][0]
    count = struct.unpack_from(">H", data, start + 2)[0]
    best = None
    for i in range(count):
        platform, encoding, sub = struct.unpack_from(">HHI", data, start + 4 + 8 * i)
        fmt = struct.unpack_from(">H", data, start + sub)[0]
        rank = {(3, 10, 12): 0, (0, 4, 12): 0, (0, 6, 12): 0, (3, 1, 4): 1, (0, 3, 4): 1}.get((platform, encoding, fmt))
        if rank is not None and (best is None or rank < best[0]):
            best = (rank, start + sub, fmt)
    codes = set()
    if best is None:
        return codes
    _, at, fmt = best
    if fmt == 4:
        segs = struct.unpack_from(">H", data, at + 6)[0] // 2
        ends = struct.unpack_from(">%dH" % segs, data, at + 14)
        starts = struct.unpack_from(">%dH" % segs, data, at + 16 + 2 * segs)
        deltas = struct.unpack_from(">%dh" % segs, data, at + 16 + 4 * segs)
        ranges_at = at + 16 + 6 * segs
        offsets = struct.unpack_from(">%dH" % segs, data, ranges_at)
        for s in range(segs):
            for code in range(starts[s], ends[s] + 1):
                if code == 0xFFFF:
                    continue
                if offsets[s] == 0:
                    glyph = (code + deltas[s]) & 0xFFFF
                else:
                    where = ranges_at + 2 * s + offsets[s] + 2 * (code - starts[s])
                    glyph = struct.unpack_from(">H", data, where)[0]
                    glyph = (glyph + deltas[s]) & 0xFFFF if glyph else 0
                if glyph:
                    codes.add(code)
    else:
        groups = struct.unpack_from(">I", data, at + 12)[0]
        for g in range(groups):
            first, last, glyph = struct.unpack_from(">III", data, at + 16 + 12 * g)
            codes.update(range(first, last + 1) if glyph else range(first + 1, last + 1))
    return codes


class FontIndex:
    """Faces of the allowlisted families found in the given folders and the usual font folders."""

    def __init__(self, extra_dirs: list[Path]):
        self.faces: list[Face] = []
        seen = set()
        for root in [d for d in extra_dirs if d and d.is_dir()]:
            self._scan(root, seen, hint=False)
        for root in [d for d in FONT_DIRS if d.is_dir()]:
            self._scan(root, seen, hint=True)

    def _scan(self, root: Path, seen: set, hint: bool):
        try:
            files = [p for p in root.rglob("*") if p.suffix.lower() in (".ttf", ".otf", ".ttc")]
        except OSError:
            return
        for path in files[:30000]:
            key = str(path).lower()
            if key in seen:
                continue
            seen.add(key)
            if hint and not any(h in path.name.lower().replace(" ", "") for h in FILE_HINTS):
                continue
            self.faces.extend(f for f in read_header(path) if not f.italic)

    def find(self, family: str, weight: int) -> Face | None:
        names = {family.lower()} | {a.lower() for a in ALIASES.get(family, [])}
        matches = [f for f in self.faces if names & {n.lower() for n in f.families}]
        if not matches:
            return None
        primary = [f for f in matches if family.lower() in {n.lower() for n in f.families}] or matches
        variable = [f for f in primary if f.variable]
        if variable:
            return sorted(variable, key=lambda f: (f.path.suffix.lower() == ".ttc", len(f.path.name)))[0]
        return sorted(primary, key=lambda f: (abs(f.weight - weight), f.path.suffix.lower() == ".ttc"))[0]


def console(text: str = "") -> None:
    encoding = sys.stdout.encoding or "utf-8"
    print(str(text).encode(encoding, errors="replace").decode(encoding), flush=True)


def slug(text: str, fallback: str = "item") -> str:
    value = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return value[:40] or fallback
