"""Skilland scaffold: offline tool finder and missing-tool report (copy into <skill>/scripts/).

Purpose
- Find Python libraries, Chrome/Edge (all candidates, including Windows App Paths),
  FFmpeg (with required encoders) and LibreOffice without network access.
- Run a fast offline headless browser probe (about:blank, short timeout, cached
  positive result in the temp folder) so broken browsers are caught before a task
  starts and working alternates are picked automatically.
- Collect every gap as (name, purpose) and print them together in the rule-10
  format: one list, then the bilingual "not counted" lines, exit code 2.

What to change
- Nothing in this file. In a paid entry, find the tools here and hand the gaps
  to the framework component (render_entry.py does this):
    gaps = []
    chosen, browsers, detail = find_working_browser(args.browser)
    gaps += browser_gap(chosen, "renders PNG previews", detail=detail)
    gaps += sk_fonts.resolve(NEEDS, args.fonts_dir).missing
    framework_check(("pillow",), extra_missing=gaps)   # from _skill_environment import check_environment as framework_check
  The framework part (list printing, Python, Pillow, ffmpeg encoders) is tested
  once per environment; each Skill then
  tests only its own tool list.
- report() prints the same format; use it in standalone scripts when reporting missing tools.

Limits
- --check-env stays fast and offline: browser probing loads only about:blank
  with host lookups blocked and a short timeout, caching verified binaries in
  the system temp folder.
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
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
    hint = install or "Python package %s (pypi.org/project/%s; interpreter: %s)" % (package, package, sys.executable)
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
    return [("Pillow 9.1+ (%s)" % ", ".join(parts),
             "%s - %s (interpreter: %s)" % (purpose, DOWNLOADS["pillow"], sys.executable))]


# ---------------------------------------------------------------- browser

PROBE_CACHE_TTL = 7 * 24 * 3600
PROBE_FLAGS = [
    "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
    "--disable-extensions", "--disable-sync", "--disable-background-networking",
    "--disable-component-update", "--disable-default-apps", "--mute-audio", "--no-pings",
    "--host-resolver-rules=MAP * ~NOTFOUND",
]


def _dedupe_paths(paths) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in paths:
        if not raw:
            continue
        try:
            candidate = Path(str(raw))
            if not candidate.is_file():
                continue
            resolved = str(candidate.resolve())
        except OSError:
            continue
        key = resolved.lower() if WINDOWS else resolved
        if key not in seen:
            seen.add(key)
            out.append(str(candidate))
    return out


def _windows_app_paths(names=("chrome.exe", "msedge.exe")) -> list[Path]:
    if not WINDOWS:
        return []
    try:
        import winreg
    except ImportError:
        return []
    found: list[Path] = []
    subroot = "SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\App Paths\\"
    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        for exe in names:
            try:
                with winreg.OpenKey(hive, subroot + exe) as key:
                    value, _ = winreg.QueryValueEx(key, "")
                if isinstance(value, str) and value.strip():
                    found.append(Path(value.strip().strip('"')))
            except OSError:
                continue
    return found


def browser_candidates() -> list[Path]:
    if WINDOWS:
        roots = [Path("C:/Program Files"), Path("C:/Program Files (x86)"), HOME / "AppData/Local"]
        tails = ["Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe"]
        ordered = [root / tail for tail in tails for root in roots]
        ordered += _windows_app_paths(("chrome.exe", "msedge.exe"))
        return ordered
    if sys.platform == "darwin":
        apps = [Path("/Applications"), HOME / "Applications"]
        bundles = ["Google Chrome.app/Contents/MacOS/Google Chrome",
                   "Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                   "Chromium.app/Contents/MacOS/Chromium"]
        return [app / bundle for bundle in bundles for app in apps]
    names = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"]
    return [Path(found) for found in (shutil.which(n) for n in names) if found]


def find_browsers(explicit=None) -> list[str]:
    """All installed Chrome/Edge/Chromium executables in priority order."""
    given, found = _explicit(explicit)
    if given:
        return [found] if found else []
    via_path = [shutil.which(n) for n in ("chrome", "msedge", "chromium", "chromium-browser",
                                          "google-chrome", "google-chrome-stable", "microsoft-edge")]
    return _dedupe_paths(list(browser_candidates()) + via_path)


def find_browser(explicit=None) -> str | None:
    found = find_browsers(explicit)
    return found[0] if found else None


def _stop_tree(pid: int) -> None:
    if WINDOWS:
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    else:
        try:
            os.killpg(pid, signal.SIGKILL)
        except (OSError, AttributeError):
            pass


def _probe_cache_path() -> Path:
    return Path(tempfile.gettempdir()) / "sk-browser-probe-v1.json"


def _probe_signature(executable: str) -> str | None:
    try:
        resolved = Path(executable).resolve()
        stat = resolved.stat()
    except OSError:
        return None
    key = str(resolved).lower() if WINDOWS else str(resolved)
    return "%s|%d|%d" % (key, stat.st_size, stat.st_mtime_ns)


def _probe_cache_hit(signature: str | None) -> bool:
    if not signature:
        return False
    try:
        data = json.loads(_probe_cache_path().read_text(encoding="utf-8"))
        stamp = data.get(signature)
        return isinstance(stamp, (int, float)) and 0 <= time.time() - stamp < PROBE_CACHE_TTL
    except (OSError, ValueError, AttributeError):
        return False


def _probe_cache_store(signature: str | None) -> None:
    if not signature:
        return
    path = _probe_cache_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        if not isinstance(data, dict):
            data = {}
    except (OSError, ValueError):
        data = {}
    now = time.time()
    data = {k: v for k, v in data.items() if isinstance(v, (int, float)) and 0 <= now - v < PROBE_CACHE_TTL}
    data[signature] = now
    try:
        path.write_text(json.dumps(data, indent=1), encoding="utf-8")
    except OSError:
        pass


def _stderr_tail(data: bytes, lines: int = 3) -> str:
    parts = [line.strip() for line in data.decode("utf-8", "replace").splitlines() if line.strip()]
    return " | ".join(parts[-lines:]) if parts else ""


def probe_browser(executable: str, timeout: float = 10.0, use_cache: bool = True) -> tuple[bool, str]:
    """Fast offline check that `executable` can launch headless and dump about:blank."""
    sig = _probe_signature(executable)
    if sig is None:
        return False, "file not accessible"
    if use_cache and _probe_cache_hit(sig):
        return True, ""
    profile = Path(tempfile.mkdtemp(prefix="sk-probe-"))
    command = [executable] + PROBE_FLAGS + ["--user-data-dir=" + str(profile), "--dump-dom", "about:blank"]
    options = {} if WINDOWS else {"start_new_session": True}
    process = None
    try:
        process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, **options)
        out, err = process.communicate(timeout=timeout)
    except OSError as error:
        return False, "could not start (%s)" % (error.strerror or error)
    except subprocess.TimeoutExpired:
        if process is not None:
            _stop_tree(process.pid)
            process.communicate()
        return False, "timed out after %ds" % int(timeout)
    finally:
        if process is not None and process.poll() is None:
            _stop_tree(process.pid)
        for attempt in range(4):
            try:
                shutil.rmtree(profile)
                break
            except FileNotFoundError:
                break
            except OSError:
                time.sleep(0.2 * (attempt + 1))
    if process.returncode != 0:
        tail = _stderr_tail(err)
        low = tail.lower()
        hint = " (Linux sandbox blocked headless launch)" if ("no usable sandbox" in low or "zygote" in low) else ""
        detail = "exited with code %d%s%s" % (process.returncode, (": " + tail) if tail else "", hint)
        return False, detail
    if b"<html" not in out.lower() and not out.strip():
        return False, "produced empty output"
    if use_cache:
        _probe_cache_store(sig)
    return True, ""


def find_working_browser(explicit=None, *, probe: bool = True, timeout: float = 10.0,
                         use_cache: bool = True) -> tuple[str | None, list[str], str]:
    """Return (working_browser, ordered_candidates, failure_detail).

    Calls find_browser() first so existing monkeypatches of find_browser() still
    short-circuit cleanly. When probe=True, broken candidates are skipped so an
    alternate installed browser (e.g. Chrome when Edge is broken) is used.
    """
    first = find_browser(explicit)
    if first is None:
        return None, [], ""
    candidates = [first] if explicit else _dedupe_paths([first] + find_browsers(None))
    if not probe:
        return first, candidates, ""
    failures: list[str] = []
    for index, candidate in enumerate(candidates):
        ok, reason = probe_browser(candidate, timeout=timeout, use_cache=use_cache)
        if ok:
            return candidate, candidates[index:], ""
        failures.append("%s: %s" % (Path(candidate).name, reason))
    return None, [], "; ".join(failures)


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


def browser_gap(executable: str | None, purpose: str, minimum: int | None = None, detail: str = ""):
    label = "Google Chrome or Microsoft Edge" + (" %d+" % minimum if minimum else "")
    if not executable:
        if detail:
            return [(label, "%s (found browser could not run headless: %s; pass --browser <path> or download: %s)"
                     % (purpose, detail, DOWNLOADS["browser"]))]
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
