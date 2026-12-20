"""Find local tools (ffmpeg, ffprobe, Chrome or Edge, fonts) and run them for render.py.

Offline only: looks at paths on this computer and never downloads anything.
"""
from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HOME = Path.home()

FFMPEG_GLOBS = [
    "AppData/Local/Microsoft/WinGet/Links/ffmpeg.exe",
    "AppData/Local/Microsoft/WinGet/Packages/*FFmpeg*/*/bin/ffmpeg.exe",
    "scoop/shims/ffmpeg.exe",
    "scoop/apps/ffmpeg/current/bin/ffmpeg.exe",
]
FFMPEG_FIXED = [
    "C:/ProgramData/chocolatey/bin/ffmpeg.exe",
    "C:/ffmpeg/bin/ffmpeg.exe",
    "C:/Program Files/ffmpeg/bin/ffmpeg.exe",
    "/opt/homebrew/bin/ffmpeg",
    "/usr/local/bin/ffmpeg",
    "/usr/bin/ffmpeg",
]
FFMPEG_DRIVE_GLOBS = ["Programs/*ffmpeg*/bin/ffmpeg.exe", "*ffmpeg*/bin/ffmpeg.exe", "Tools/*ffmpeg*/bin/ffmpeg.exe"]

BROWSERS = [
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

FONT_PATTERNS = {
    "Inter": r"^inter(?:variable)?(?=[-_\[.])",
    "IBM Plex Sans": r"^ibmplexsans(?=[-_\[.])",
    "IBM Plex Mono": r"^ibmplexmono(?=[-_\[.])",
    "IBM Plex Sans JP": r"^ibmplexsansjp(?=[-_\[.])",
    "IBM Plex Sans KR": r"^ibmplexsanskr(?=[-_\[.])",
    "Kalam": r"^kalam(?=[-_\[.])",
    "Lexend": r"^lexend(?=[-_\[.])",
    "Noto Sans SC": r"^notosans(?:cjk)?sc(?=[-_\[.])",
    "Noto Sans JP": r"^notosans(?:cjk)?jp(?=[-_\[.])",
    "Noto Sans KR": r"^notosans(?:cjk)?kr(?=[-_\[.])",
    "Source Han Sans SC": r"^sourcehansanssc(?=[-_\[.])",
    "Source Han Sans JP": r"^sourcehansansjp(?=[-_\[.])",
    "Pretendard": r"^pretendard(?:variable|std)?(?=[-_\[.])",
    "ZCOOL KuaiLe": r"^zcoolkuaile(?=[-_\[.])",
    "Yusei Magic": r"^yuseimagic(?=[-_\[.])",
    "Gaegu": r"^gaegu(?=[-_\[.])",
}
FONT_SUFFIXES = {".ttf", ".otf", ".ttc", ".woff2", ".woff"}
WEIGHT_WORDS = [("extralight", 200), ("ultralight", 200), ("semibold", 600), ("demibold", 600), ("extrabold", 800),
                ("ultrabold", 800), ("thin", 100), ("light", 300), ("medium", 500), ("bold", 700), ("black", 900),
                ("heavy", 900), ("regular", 400)]


def system_font_dirs() -> list[Path]:
    return [Path("C:/Windows/Fonts"), HOME / "AppData/Local/Microsoft/Windows/Fonts", HOME / "Library/Fonts",
            Path("/Library/Fonts"), Path("/System/Library/Fonts"), HOME / ".local/share/fonts", HOME / ".fonts",
            Path("/usr/share/fonts"), Path("/usr/local/share/fonts")]


def find_ffmpeg(given: str | None) -> str | None:
    if given:
        path = Path(given)
        return str(path) if path.is_file() else None
    found = shutil.which("ffmpeg")
    if found:
        return found
    for pattern in FFMPEG_GLOBS:
        for hit in sorted(HOME.glob(pattern)):
            return str(hit)
    for fixed in FFMPEG_FIXED:
        if Path(fixed).is_file():
            return fixed
    if sys.platform == "win32":
        for drive in "CDEF":
            root = Path(f"{drive}:/")
            if not root.exists():
                continue
            for pattern in FFMPEG_DRIVE_GLOBS:
                for hit in sorted(root.glob(pattern), reverse=True):
                    return str(hit)
    return None


def find_ffprobe(ffmpeg: str | None, given: str | None) -> str | None:
    if given:
        return given if Path(given).is_file() else None
    if ffmpeg:
        sibling = Path(ffmpeg).with_name("ffprobe" + Path(ffmpeg).suffix)
        if sibling.is_file():
            return str(sibling)
    return shutil.which("ffprobe")


def find_browser(given: str | None) -> str | None:
    if given:
        return given if Path(given).is_file() else None
    for path in BROWSERS:
        if Path(path).is_file():
            return path
    for name in BROWSER_NAMES:
        found = shutil.which(name)
        if found:
            return found
    return None


def font_weight(name: str) -> str:
    low = name.lower()
    if "wght" in low or "variable" in low or "-vf" in low or "[" in low:
        return "100 900"
    for word, weight in WEIGHT_WORDS:
        if word in low:
            return str(weight)
    return "400"


def scan_fonts(dirs: list[Path]) -> dict[str, list[dict]]:
    found: dict[str, list[dict]] = {}
    compiled = {family: re.compile(pattern) for family, pattern in FONT_PATTERNS.items()}
    seen = set()
    for folder in dirs:
        if not folder.is_dir():
            continue
        try:
            files = [p for p in folder.rglob("*") if p.suffix.lower() in FONT_SUFFIXES]
        except OSError:
            continue
        for path in sorted(files):
            key = path.name.lower()
            if "italic" in key or key in seen:
                continue
            norm = key.replace(" ", "")
            for family, pattern in compiled.items():
                if pattern.match(norm):
                    seen.add(key)
                    found.setdefault(family, []).append({"file": str(path.resolve()), "weight": font_weight(path.name)})
                    break
    return found


def font_dirs(given: list[str] | None) -> list[Path]:
    dirs = [Path(p) for p in (given or [])]
    dirs.append(Path.cwd() / "fonts")
    return dirs + system_font_dirs()


def font_plan(style: dict, lang: str, fonts: dict[str, list[dict]]) -> tuple[dict, list[tuple[str, str]]]:
    """Choose font files for a preset and language. Returns (roles -> family, missing list)."""
    spec = style["fonts"]
    roles: dict[str, str] = {}
    missing: list[tuple[str, str]] = []
    preset = style["name"]["en"]
    role_zh = {"display": "标题", "text": "正文", "mono": "等宽"}
    gaps: dict[str, list[str]] = {}
    for role in ("display", "text", "mono"):
        if role not in spec:
            continue
        family = next((f for f in spec[role] if f in fonts), None)
        if family:
            roles[role] = family
        else:
            gaps.setdefault(spec[role][0], []).append(role)
    for family, which in gaps.items():
        missing.append((f"Font {family} (SIL OFL)",
                        f"{' and '.join(which)} type in {preset}; download links in references/fonts.md / "
                        f"{preset} 的{'、'.join(role_zh[w] for w in which)}字体，下载地址见 references/fonts.md"))
    if lang in ("zh", "ja", "ko"):
        family = next((f for f in spec[lang] if f in fonts), None)
        if family:
            roles["cjk"] = family
        else:
            missing.append((f"Font {spec[lang][-1]} or {spec[lang][0]}",
                            f"{lang} captions and steps; see references/fonts.md / {lang} 字幕和步骤文字，下载地址见 references/fonts.md"))
        hand = next((f for f in spec.get(lang + "_hand", []) if f in fonts), None)
        if hand:
            roles["cjk_hand"] = hand
    return roles, missing


def run(cmd: list[str], timeout: int = 3600) -> subprocess.CompletedProcess:
    result = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            timeout=timeout, check=False)
    if result.returncode:
        tail = result.stderr.decode("utf-8", "replace").strip().splitlines()[-6:]
        raise RuntimeError("Command failed: " + Path(cmd[0]).name + "\n" + "\n".join(tail))
    return result


def probe(ffprobe: str, recording: Path) -> dict:
    out = run([ffprobe, "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(recording)], 120)
    data = json.loads(out.stdout.decode("utf-8", "replace"))
    video = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    if not video:
        raise ValueError("No video stream in the recording.")
    audio = any(s.get("codec_type") == "audio" for s in data.get("streams", []))
    width, height = int(video["width"]), int(video["height"])
    rotation = 0
    for side in video.get("side_data_list", []) or []:
        if "rotation" in side:
            rotation = int(float(side["rotation"]))
    if "rotate" in (video.get("tags") or {}):
        rotation = int(video["tags"]["rotate"])
    if abs(rotation) % 180 == 90:
        width, height = height, width
    rate = video.get("avg_frame_rate") or video.get("r_frame_rate") or "30/1"
    num, _, den = rate.partition("/")
    fps = float(num) / float(den or 1) if float(den or 1) else 30.0
    duration = float(video.get("duration") or data.get("format", {}).get("duration") or 0)
    return {"width": width, "height": height, "fps": round(fps, 3), "duration": round(duration, 3),
            "rotation": rotation, "audio": audio, "codec": video.get("codec_name")}


def scene_changes(ffmpeg: str, recording: Path, threshold: float = 0.012) -> list[float]:
    result = subprocess.run([ffmpeg, "-hide_banner", "-nostdin", "-i", str(recording), "-an", "-vf",
                             f"scale=480:-2,select='gt(scene,{threshold})',showinfo", "-f", "null", "-"],
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=False)
    text = result.stderr.decode("utf-8", "replace")
    return [round(float(m), 3) for m in re.findall(r"pts_time:([0-9.]+)", text)]


BROWSER_FLAGS = ["--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check",
                 "--disable-extensions", "--mute-audio", "--allow-file-access-from-files", "--force-device-scale-factor=1",
                 "--disable-background-networking", "--disable-component-update", "--disable-sync",
                 # Light scheme even on a dark-mode system, so SVG logos with a dark media query keep their normal colours.
                 "--blink-settings=preferredColorScheme=1"]


def screenshot_sheets(browser: str, jobs: list[tuple[Path, Path]], size: tuple[int, int], work: Path,
                      workers: int, pid_log: list, budget: int = 4000) -> None:
    """Capture each HTML sheet to PNG with a headless browser; each worker has its own profile folder."""
    profiles = [work / f"browser-{i}" for i in range(max(1, workers))]

    def capture(item):
        index, (html, png) = item
        for attempt in range(3):
            proc = subprocess.Popen([browser, *BROWSER_FLAGS, f"--user-data-dir={profiles[index % len(profiles)]}",
                                     f"--window-size={size[0]},{size[1]}", f"--virtual-time-budget={budget}",
                                     f"--screenshot={png}", html.resolve().as_uri()],
                                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            pid_log.append(proc.pid)
            try:
                proc.wait(timeout=300)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            if png.is_file() and png.stat().st_size > 0:
                return
            time.sleep(0.5)
        raise RuntimeError("The browser did not capture " + html.name)

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        list(pool.map(capture, enumerate(jobs)))
    for folder in profiles:
        shutil.rmtree(folder, ignore_errors=True)


def dump_dom(browser: str, html: Path, profile: Path, pid_log: list, budget: int = 8000) -> str:
    """Load a page headless and return its final DOM (used to measure text that does not fit)."""
    proc = subprocess.Popen([browser, *BROWSER_FLAGS, f"--user-data-dir={profile}", "--window-size=1920,1080",
                             f"--virtual-time-budget={budget}", "--dump-dom", html.resolve().as_uri()],
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    pid_log.append(proc.pid)
    try:
        out, _ = proc.communicate(timeout=300)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, _ = proc.communicate()
    shutil.rmtree(profile, ignore_errors=True)
    return out.decode("utf-8", "replace")


def _segments(mask: dict, duration: float):
    """Split a mask into pieces with a fixed size and a linearly moving position."""
    frames = mask["keyframes"]
    start = mask["start"]
    end = mask["end"] if mask["end"] is not None else duration + 1
    if len(frames) == 1:
        return [(start, end, frames[0][1], frames[0][1])]
    out = []
    first_t, first_box = frames[0]
    if start < first_t:
        out.append((start, first_t, first_box, first_box))
    for (t0, b0), (t1, b1) in zip(frames, frames[1:]):
        out.append((max(t0, start), min(t1, end), b0, b1))
    last_t, last_box = frames[-1]
    if last_t < end:
        out.append((last_t, end, last_box, last_box))
    return [seg for seg in out if seg[1] > seg[0]]


def mask_graph(masks: list[dict], rec: dict, colour: str) -> tuple[str, str]:
    """ffmpeg filter graph that applies confirmed masks before any zoom. Returns (graph, output label)."""
    W, H = rec["width"], rec["height"]
    label = "m0"
    parts = []
    count = 0
    hexcol = "0x" + colour.lstrip("#")
    for mask in masks:
        if not mask["confirmed"]:
            continue
        for (t0, t1, b0, b1) in _segments(mask, rec["duration"]):
            w = int(math.ceil(max(b0[2], b1[2])))
            h = int(math.ceil(max(b0[3], b1[3])))
            w, h = max(2, min(w, W)), max(2, min(h, H))

            def pos(a, b, limit):
                a, b = max(0, min(limit, a)), max(0, min(limit, b))
                if abs(a - b) < 0.5 or t1 <= t0:
                    return str(int(round(a)))
                return f"{a:.1f}+({b - a:.1f})*(t-{t0:.3f})/{t1 - t0:.3f}"

            x = pos(b0[0], b1[0], W - w)
            y = pos(b0[1], b1[1], H - h)
            enable = f"between(t,{t0:.3f},{t1:.3f})"
            count += 1
            if mask["mode"] == "solid":
                parts.append(f"drawbox=x='{x}':y='{y}':w={w}:h={h}:color={hexcol}@1:t=fill:enable='{enable}'")
            else:
                cells_w, cells_h = max(1, math.ceil(w / 16)), max(1, math.ceil(h / 16))
                src, sub = f"s{count}", f"p{count}"
                parts.append(f"split[{src}a][{src}b];[{src}b]crop={w}:{h}:'{x}':'{y}':exact=1,scale={cells_w}:{cells_h}:flags=area,"
                             f"scale={cells_w * 16}:{cells_h * 16}:flags=neighbor,crop={w}:{h}:0:0:exact=1[{sub}];"
                             f"[{src}a][{sub}]overlay=x='{x}':y='{y}':eval=frame:format=rgb:enable='{enable}'")
    # RGB: odd mask sizes and positions are covered to the exact pixel, and the solid colour stays exact even when
    # FFmpeg negotiates full-range YUV for the JPEG frames (drawbox would then lift dark colours).
    graph = "[0:v]setsar=1,format=rgb24" + ("," + ",".join(parts) if parts else "") + f",fps=30[{label}]"
    return graph, label


def extract_frames(ffmpeg: str, recording: Path, out_dir: Path, masks: list[dict], rec: dict, colour: str) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    graph, label = mask_graph(masks, rec, colour)
    run([ffmpeg, "-hide_banner", "-nostdin", "-loglevel", "error", "-y", "-i", str(recording), "-filter_complex", graph,
         "-map", f"[{label}]", "-q:v", "2", "-start_number", "1", str(out_dir / "f_%05d.jpg")], 7200)
    return len(list(out_dir.glob("f_*.jpg")))


def region_rgb(ffmpeg: str, image: Path, rect) -> tuple[int, int, bytes]:
    """Raw RGB pixels of a rectangle of an image, read with ffmpeg (no imaging library needed)."""
    x, y, w, h = (int(round(v)) for v in rect)
    w, h = max(2, w), max(2, h)
    out = run([ffmpeg, "-hide_banner", "-nostdin", "-loglevel", "error", "-i", str(image), "-vf", f"format=rgb24,crop={w}:{h}:{x}:{y}:exact=1",
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], 120)
    return w, h, out.stdout


def verify_mask(ffmpeg: str, image: Path, rect, mode: str, colour: str) -> tuple[bool, str]:
    """Solid masks must be one colour; mosaic masks must be 16 px blocks of one colour each."""
    w, h, data = region_rgb(ffmpeg, image, rect)
    if len(data) < w * h * 3:
        return False, "could not read the masked area"

    def px(i, j):
        k = (j * w + i) * 3
        return data[k:k + 3]

    worst = 0
    if mode == "solid":
        target = tuple(int(colour.lstrip("#")[k:k + 2], 16) for k in (0, 2, 4))
        for j in range(2, h - 2, max(1, h // 12)):
            for i in range(2, w - 2, max(1, w // 24)):
                worst = max(worst, max(abs(a - b) for a, b in zip(px(i, j), target)))
        return worst <= 18, f"largest colour difference {worst}"
    for cj in range(0, h - 15, 16):
        for ci in range(0, w - 15, 16):
            ref = px(ci + 8, cj + 8)
            for dj in (4, 12):
                for di in (4, 12):
                    worst = max(worst, max(abs(a - b) for a, b in zip(px(ci + di, cj + dj), ref)))
    return worst <= 24, f"largest difference inside a 16 px block {worst}"
