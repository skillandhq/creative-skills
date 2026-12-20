"""Skilland scaffold: offline tool finder and missing-tool report (copy into <skill>/scripts/).

Purpose
- Find Python libraries, Chrome/Edge, FFmpeg (with required encoders) and
  LibreOffice without network access and without launching a browser.
- Collect every gap as (name, purpose) and print them together in the rule-10
  format: one list, then the bilingual "not counted" lines, exit code 2.

What to change
- Nothing in this file. In a paid entry, find the tools here and hand the gaps
  to the framework component (render_entry.py does this):
    gaps = []
    browser = find_browser(args.browser); gaps += browser_gap(browser, "renders PNG previews")
    gaps += sk_fonts.resolve(NEEDS, args.fonts_dir).missing
    framework_check(("pillow",), extra_missing=gaps)   # from _skill_environment import check_environment as framework_check
  The framework part (list printing, Python, Pillow, ffmpeg encoders) is tested
  once per environment; each Skill then
  tests only its own tool list.
- report() prints the same format; use it in standalone scripts when reporting missing tools.

Limits
- --check-env must stay fast and offline: this module only looks at files and
  runs `ffmpeg -encoders`. It never starts a browser; the first real render
  proves the browser works.
"""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

DOWNLOADS = {
    "python": "python.org/downloads",
    "pillow": "Python package Pillow (pypi.org/project/Pillow)",
    "browser": "google.com/chrome or microsoft.com/edge",
    "ffmpeg": "ffmpeg.org/download.html",
    "libreoffice": "libreoffice.org/download",
}
WINDOWS = sys.platform.startswith("win")
HOME = Path.home()


def _first(paths) -> str | None:
    for path in paths:
        try:
            if path and Path(path).is_file():
                return str(Path(path))
        except OSError:
            continue
    return None


def _drives() -> list[Path]:
    if not WINDOWS:
        return []
    return [Path("%s:/" % letter) for letter in "CDEFGH" if Path("%s:/" % letter).exists()]


def _explicit(path) -> tuple[bool, str | None]:
    """(given, found). A given path that does not exist is a gap, not a fallback."""
    if not path:
        return False, None
    candidate = Path(str(path)).expanduser()
    return True, (str(candidate) if candidate.is_file() else shutil.which(str(path)))


# ---------------------------------------------------------------- Python

def python_gap(minimum=(3, 9)) -> list[tuple[str, str]]:
    if sys.version_info[:2] >= tuple(minimum):
        return []
    return [("Python %d.%d+" % tuple(minimum), "runs the Skill - download: " + DOWNLOADS["python"])]


def module_gap(module: str, label: str, purpose: str, install: str = "") -> list[tuple[str, str]]:
    if importlib.util.find_spec(module) is not None:
        return []
    package = label.split()[0]
    hint = install or "Python package %s (pypi.org/project/%s)" % (package, package)
    return [(label, purpose + " - " + hint)]


def pillow_gap(purpose: str = "draws images and text", jpeg: bool = False, webp: bool = False):
    try:
        from PIL import Image, features  # noqa: F401
        ok = hasattr(Image, "Resampling") and features.check("freetype2")
        ok = ok and (not jpeg or features.check("jpg")) and (not webp or features.check("webp"))
    except (ImportError, OSError, AttributeError, ValueError):
        ok = False
    if ok:
        return []
    parts = ["FreeType"] + (["JPEG"] if jpeg else []) + (["WebP"] if webp else [])
    return [("Pillow 9.1+ (%s)" % ", ".join(parts), purpose + " - " + DOWNLOADS["pillow"])]


# ---------------------------------------------------------------- browser

def browser_candidates() -> list[Path]:
    if WINDOWS:
        roots = [Path("C:/Program Files"), Path("C:/Program Files (x86)"), HOME / "AppData/Local"]
        tails = ["Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe"]
        return [root / tail for tail in tails for root in roots]
    if sys.platform == "darwin":
        apps = [Path("/Applications"), HOME / "Applications"]
        bundles = ["Google Chrome.app/Contents/MacOS/Google Chrome",
                   "Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                   "Chromium.app/Contents/MacOS/Chromium"]
        return [app / bundle for bundle in bundles for app in apps]
    names = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"]
    return [Path(found) for found in (shutil.which(n) for n in names) if found]


def find_browser(explicit=None) -> str | None:
    given, found = _explicit(explicit)
    if given:
        return found
    return _first(browser_candidates()) or _first(shutil.which(n) for n in ("chrome", "msedge"))


def browser_major(executable: str | None) -> int | None:
    """Major version from the version folder beside chrome.exe/msedge.exe (Windows)."""
    if not executable:
        return None
    best = None
    try:
        for child in Path(executable).parent.iterdir():
            head = child.name.split(".")[0]
            if child.is_dir() and head.isdigit() and child.name.count(".") == 3:
                best = max(best or 0, int(head))
    except OSError:
        return None
    return best


def browser_gap(executable: str | None, purpose: str, minimum: int | None = None):
    label = "Google Chrome or Microsoft Edge" + (" %d+" % minimum if minimum else "")
    if not executable:
        return [(label, purpose + " - download: " + DOWNLOADS["browser"])]
    major = browser_major(executable)
    if minimum and major is not None and major < minimum:
        return [(label, purpose + " (found version %d; update the browser)" % major)]
    return []


# ---------------------------------------------------------------- FFmpeg

def ffmpeg_candidates(tool: str = "ffmpeg") -> list[Path]:
    exe = tool + (".exe" if WINDOWS else "")
    places: list[Path] = []
    if WINDOWS:
        winget = HOME / "AppData/Local/Microsoft/WinGet"
        places.append(winget / "Links" / exe)
        if (winget / "Packages").is_dir():
            places += sorted((winget / "Packages").glob("*FFmpeg*/*/bin/" + exe))
        places += [Path("C:/ProgramData/chocolatey/bin") / exe, HOME / "scoop/shims" / exe]
        roots = [d for drive in _drives() for d in (drive, drive / "Programs", drive / "Program Files", drive / "Tools")]
        roots += [HOME / "Downloads", HOME / "Desktop", HOME / "AppData/Local/Programs"]
        for root in roots:
            try:
                places += sorted(root.glob("ffmpeg*/bin/" + exe)) + sorted(root.glob("ffmpeg*/*/bin/" + exe))
            except OSError:
                continue
    else:
        places += [Path("/opt/homebrew/bin") / exe, Path("/usr/local/bin") / exe, Path("/usr/bin") / exe]
    return places


def find_ffmpeg(explicit=None, tool: str = "ffmpeg") -> str | None:
    given, found = _explicit(explicit)
    if given:
        if found and tool != "ffmpeg":
            sibling = Path(found).with_name(tool + Path(found).suffix)
            return str(sibling) if sibling.is_file() else None
        return found
    return shutil.which(tool) or _first(ffmpeg_candidates(tool))


def ffmpeg_encoders(ffmpeg: str) -> set[str] | None:
    try:
        result = subprocess.run([ffmpeg, "-nostdin", "-hide_banner", "-encoders"],
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, timeout=15, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode:
        return None
    names = set()
    for line in result.stdout.decode("utf-8", "replace").splitlines():
        fields = line.split()
        if len(fields) >= 2 and len(fields[0]) == 6 and fields[0][0] in "VAS":
            names.add(fields[1])
    return names


def ffmpeg_gap(ffmpeg: str | None, encoders=("libx264",), purpose: str = "encodes video"):
    label = "FFmpeg (" + ", ".join(encoders) + ")" if encoders else "FFmpeg"
    if not ffmpeg:
        return [(label, purpose + " - download: " + DOWNLOADS["ffmpeg"])]
    found = ffmpeg_encoders(ffmpeg)
    if found is None:
        return [(label, purpose + " (found %s but it does not run)" % ffmpeg)]
    absent = [name for name in encoders if name not in found]
    if absent:
        return [("FFmpeg (" + ", ".join(absent) + ")",
                 purpose + " (this build lacks it; use a full build from " + DOWNLOADS["ffmpeg"] + ")")]
    return []


# ---------------------------------------------------------------- LibreOffice

def find_soffice(explicit=None) -> str | None:
    given, found = _explicit(explicit)
    if given:
        return found
    places = []
    if WINDOWS:
        places = [Path(root) / "LibreOffice/program/soffice.exe"
                  for root in ("C:/Program Files", "C:/Program Files (x86)")]
    elif sys.platform == "darwin":
        places = [Path("/Applications/LibreOffice.app/Contents/MacOS/soffice")]
    return _first(places) or shutil.which("soffice") or shutil.which("libreoffice")


def soffice_gap(soffice: str | None, purpose: str):
    if soffice:
        return []
    return [("LibreOffice", purpose + " - download: " + DOWNLOADS["libreoffice"])]


# ---------------------------------------------------------------- report

def report(missing) -> int:
    """Print every missing dependency together and return 2; return 0 when nothing is missing."""
    missing = list(dict.fromkeys(tuple(item) for item in missing))
    if not missing:
        return 0
    lines = ["Missing or unusable tools / 以下工具缺少或不可用"]
    lines += ["- %s — %s" % (name, purpose) for name, purpose in missing]
    lines += ["Reply 'help me install' to continue.",
              "环境检查完成，回复『帮我安装』即可继续。"]
    encoding = sys.stderr.encoding or "utf-8"
    print("\n".join(lines).encode(encoding, errors="replace").decode(encoding), file=sys.stderr)
    return 2
