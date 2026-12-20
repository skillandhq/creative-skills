"""Local tools a PPT Skill may use, checked without opening any project file.

Returns (name, purpose) pairs in the format of the framework's _skill_environment.check_environment
(extra_missing=...), so a Skill lists every missing item in one message. The PPTX itself needs
only Python; previews need an installed Chrome or Edge and the allowed fonts of the deck's
language.
"""

from __future__ import annotations

import shutil
import sys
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


def find_browser(explicit=None) -> Path | None:
    """An installed Chrome, Edge or Chromium for headless previews, or None."""
    if explicit:
        path = Path(explicit)
        return path if path.is_file() else None
    candidates = []
    if sys.platform.startswith("win"):
        candidates += [Path(p) for p in _WINDOWS_BROWSERS]
        candidates += [Path.home() / p for p in _WINDOWS_USER_BROWSERS]
    elif sys.platform == "darwin":
        candidates += [Path(p) for p in _MAC_BROWSERS]
        candidates += [Path.home() / p.lstrip("/") for p in _MAC_BROWSERS]
    for path in candidates:
        if path.is_file():
            return path
    for name in _PATH_BROWSERS:
        found = shutil.which(name)
        if found:
            return Path(found)
    return None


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


def missing_fonts(style, lang: str, font_dirs=()) -> list:
    """Allowed families of the deck that are neither bundled nor installed (by family name)."""
    library = FontLibrary(tuple(font_dirs))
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
    found_browser = find_browser(browser) if need_preview else None
    if need_preview:
        for family in fonts:
            page = download_page(family) or ""
            missing.append((f"{family} font" + (f" ({page})" if page else ""),
                            "shows the slides as designed and draws the PNG and PDF previews / 让幻灯片按设计显示，并用于 PNG 和 PDF 预览"))
        if found_browser is None:
            missing.append(("Google Chrome or Microsoft Edge",
                            "draws PNG and PDF previews; without it you get PPTX, the check report and an HTML preview / "
                            "用于生成 PNG 和 PDF 预览；没有时只交付 PPTX、检查报告和 HTML 预览"))
    return {
        "python": ".".join(map(str, sys.version_info[:3])),
        "browser": str(found_browser) if found_browser else None,
        "missing_fonts": fonts,
        "missing": missing,
    }
