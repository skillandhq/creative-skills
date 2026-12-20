"""Local tools a PPT Skill may use, checked without opening any project file.

Returns (name, purpose) pairs in the format of the framework's _skill_environment.check_environment
(extra_missing=...), so a Skill lists every missing item in one message. The PPTX itself needs
only Python; previews need an installed Chrome or Edge and the allowed fonts of the deck's
language.
"""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

from .fonts import FontLibrary, download_page
from .masters import cjk_font_for

_WINDOWS_BROWSERS = (
    "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    "C:/Program Files/Microsoft/Edge/Application/msedge.exe",
    "C:/Program Files/Google/Chrome/Application/chrome.exe",
    "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
)
_WINDOWS_USER_BROWSERS = (
    "AppData/Local/Google/Chrome/Application/chrome.exe",
    "AppData/Local/Microsoft/Edge/Application/msedge.exe",
)
_MAC_BROWSERS = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
)
_PATH_BROWSERS = ("msedge", "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "chrome")
_WINDOWS_APP_NAMES = ("msedge.exe", "chrome.exe", "chromium.exe")
_WINDOWS = sys.platform.startswith("win")
_LAUNCH_FAILED = -127
_TIMED_OUT = -9


def _windows_app_paths() -> list[Path]:
    import winreg

    candidates = []
    for executable in _WINDOWS_APP_NAMES:
        key_path = rf"Software\Microsoft\Windows\CurrentVersion\App Paths\{executable}"
        for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            for view in (0, winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
                try:
                    with winreg.OpenKey(hive, key_path, 0, winreg.KEY_READ | view) as key:
                        value, _ = winreg.QueryValueEx(key, None)
                except OSError:
                    continue
                if isinstance(value, str) and value.strip(' "'):
                    candidates.append(Path(os.path.expandvars(value.strip(' "'))))
    return candidates


def _existing_unique(candidates) -> list[Path]:
    found = []
    seen = set()
    for path in candidates:
        if not path.is_file():
            continue
        try:
            key = os.path.normcase(str(path.resolve()))
        except (OSError, RuntimeError):
            key = os.path.normcase(str(path.absolute()))
        if key not in seen:
            found.append(path)
            seen.add(key)
    return found


def find_browsers(explicit=None) -> list[Path]:
    """Return installed browsers in priority order, with an explicit file first."""
    candidates = [Path(explicit)] if explicit else []
    if _WINDOWS:
        candidates.extend(Path(path) for path in _WINDOWS_BROWSERS)
        candidates.extend(Path.home() / path for path in _WINDOWS_USER_BROWSERS)
        candidates.extend(_windows_app_paths())
    elif sys.platform == "darwin":
        candidates.extend(Path(path) for path in _MAC_BROWSERS)
        candidates.extend(Path.home() / path.lstrip("/") for path in _MAC_BROWSERS)
    for name in _PATH_BROWSERS:
        if found := shutil.which(name):
            candidates.append(Path(found))
    return _existing_unique(candidates)


def find_browser(explicit=None) -> Path | None:
    """An installed Chrome, Edge or Chromium for headless previews, or None."""
    if explicit:
        path = Path(explicit)
        return path if path.is_file() else None
    return next(iter(find_browsers()), None)


def _stop_browser(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    try:
        if _WINDOWS:
            subprocess.run(["taskkill.exe", "/PID", str(proc.pid), "/T", "/F"],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=10, check=False, creationflags=subprocess.CREATE_NO_WINDOW)
        else:
            os.killpg(proc.pid, signal.SIGKILL)
    except (OSError, subprocess.TimeoutExpired):
        pass
    if proc.poll() is None:
        try:
            proc.kill()
        except OSError:
            pass
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        pass


def _run_browser(args: list, timeout: float, pids=None, *, capture_dom: bool = False) -> tuple[int, bytes]:
    """Run a browser in its own process group on POSIX and track the exact Windows parent PID."""
    options = {"creationflags": subprocess.CREATE_NO_WINDOW} if _WINDOWS else {"start_new_session": True}
    try:
        proc = subprocess.Popen(args, stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                stdout=subprocess.PIPE if capture_dom else subprocess.DEVNULL, **options)
    except OSError:
        return _LAUNCH_FAILED, b""
    if pids is not None:
        pids.append(proc.pid)
    try:
        output, _ = proc.communicate(timeout=timeout)
        return proc.returncode, output or b""
    except subprocess.TimeoutExpired:
        _stop_browser(proc)
        return _TIMED_OUT, b""


def probe_browser(browser: Path, timeout: float = 10.0) -> bool:
    """Verify that the candidate really renders a local blank page."""
    try:
        profile = tempfile.mkdtemp(prefix="skilland-pptx-probe-")
    except OSError:
        return False
    try:
        status, dom = _run_browser([
            str(browser.resolve()), "--headless=new", "--disable-gpu", "--no-first-run",
            "--no-default-browser-check", "--disable-background-networking",
            "--host-resolver-rules=MAP * ~NOTFOUND", f"--user-data-dir={profile}", "--dump-dom", "about:blank",
        ], timeout, capture_dom=True)
    finally:
        shutil.rmtree(profile, ignore_errors=True)
    return status == 0 and b"<html" in dom.lower()


def python_ok() -> bool:
    return sys.version_info[:2] >= (3, 9)


def deck_families(style, lang: str) -> list:
    """(family, bold) pairs a deck in this style and language draws with."""
    out = {(style.heading_family, True), (style.body_family, False), (style.body_family, True)}
    cjk = cjk_font_for(lang)
    if cjk:
        out.add((cjk, False))
        out.add((cjk, True))
    return sorted(out)


def local_font_dirs(explicit=()) -> tuple[Path, ...]:
    """Prefer explicit font folders and also use ./fonts when present."""
    folders = [Path(folder) for folder in explicit]
    local = Path.cwd() / "fonts"
    if local.is_dir() and all(folder.resolve() != local.resolve() for folder in folders):
        folders.append(local)
    return tuple(folders)


def missing_fonts(style, lang: str, font_dirs=()) -> list:
    """Allowed families of the deck that are neither bundled nor installed (by family name)."""
    library = FontLibrary(local_font_dirs(font_dirs))
    missing = []
    for family, bold in deck_families(style, lang):
        if library.find(family, bold, render=True) is None:
            if family not in missing:
                missing.append(family)
    return missing


def check(style, lang: str, *, need_preview: bool = True, font_dirs=(), browser=None) -> dict:
    """Environment summary and the (name, purpose) pairs that are missing."""
    missing = []
    if not python_ok():
        missing.append(("Python 3.9+", "runs the PPTX generator / 运行 PPTX 生成程序"))
    fonts = missing_fonts(style, lang, font_dirs)
    invalid_explicit = need_preview and browser is not None and not Path(browser).is_file()
    candidates = find_browsers(browser) if need_preview and not invalid_explicit else []
    found_browser = next((candidate for candidate in candidates if probe_browser(candidate)), None)
    if need_preview:
        for family in fonts:
            page = download_page(family) or ""
            missing.append((f"{family} font" + (f" ({page})" if page else ""),
                            "shows the slides as designed and draws the PNG and PDF previews / 让幻灯片按设计显示，并用于 PNG 和 PDF 预览"))
        if found_browser is None:
            if invalid_explicit:
                reason = "the explicit browser path does not exist / 指定的浏览器路径不存在"
            elif candidates:
                reason = "installed browsers failed the headless probe / 已安装的浏览器无法启动无头预览"
            else:
                reason = "no installed browser was found / 未找到已安装的浏览器"
            missing.append(("Google Chrome or Microsoft Edge", reason +
                            "; choose a working browser with --browser <path> or use --no-preview / "
                            "请用 --browser <path> 指定可用浏览器，或用 --no-preview 跳过预览"))
    return {
        "python": ".".join(map(str, sys.version_info[:3])),
        "browser": str(found_browser) if found_browser else None,
        "missing_fonts": fonts,
        "missing": missing,
    }
