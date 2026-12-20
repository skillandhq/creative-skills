"""Skilland scaffold: headless Chrome/Edge wrapper (copy into <skill>/scripts/ unchanged).

Purpose
- Render local HTML pages to PNG, PDF or a DOM dump with a private profile
  folder per run, a hard timeout, whole-tree stop by the exact PID it started,
  a concurrency cap and one retry with a fresh profile.
- Ready protocol: pages built with page_html() show #FF00FF until fonts have
  loaded and every step in window.skSteps (e.g. sk_layout fitting) finished.
  A screenshot whose first pixel is still #FF00FF is retried with a larger
  --virtual-time-budget (10000, 30000, 60000 ms).
- report() reads the JSON written into <pre id="sk-report"> (fit and overlap
  results, font status) from a DOM dump.

What to change
- Nothing in this file. Use:
    browser = Browser(path, work_dir=tmp)          # tmp: a folder you own
    html = page_html(body, css=plan.css() + my_css, lang="zh", fonts=font_specs(plan))
    Path(page).write_text(html, encoding="utf-8")
    browser.screenshot(page, out_png, 1080, 1350)
    data = browser.report(page, 1080, 1350)
- Network is blocked inside the browser (host resolver maps every host to
  nothing), so pages must only use local files.

Limits
- Never call this from --check-env: probing a browser under load times out.
- One browser at a time by default (parallel=1); raise it only if the item
  has measured that the machine copes.
"""

from __future__ import annotations

import html as html_lib
import json
import os
import re
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import threading
import time
import zlib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

NOT_READY = (255, 0, 255)
BUDGETS = (10000, 30000, 60000)
FLAGS = [
    "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
    "--disable-extensions", "--disable-sync", "--disable-background-networking",
    "--disable-component-update", "--disable-default-apps", "--hide-scrollbars",
    "--mute-audio", "--no-pings", "--allow-file-access-from-files",
    "--force-color-profile=srgb", "--host-resolver-rules=MAP * ~NOTFOUND",
    "--run-all-compositor-stages-before-draw",
    # Lay pages out in the light scheme whatever the computer uses: an SVG logo with its own
    # prefers-color-scheme: dark styles would otherwise switch to its dark version.
    "--blink-settings=preferredColorScheme=1",
]
WINDOWS = sys.platform.startswith("win")


class BrowserError(RuntimeError):
    pass


def stop_tree(pid: int) -> None:
    """Stop the process tree rooted at `pid` (a process this module started)."""
    if WINDOWS:
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    else:
        try:
            os.killpg(pid, signal.SIGKILL)
        except (OSError, AttributeError):
            pass


def png_size(path) -> tuple[int, int] | None:
    with open(path, "rb") as handle:
        head = handle.read(24)
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", head[16:24])


def png_first_pixel(path) -> tuple[int, int, int] | None:
    """RGB of the top-left pixel of an 8-bit RGB/RGBA PNG, using zlib only."""
    data = Path(path).read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    at, color, depth, stream = 8, None, None, zlib.decompressobj()
    while at + 8 <= len(data):
        length, kind = struct.unpack(">I4s", data[at:at + 8])
        body = data[at + 8:at + 8 + length]
        at += 12 + length
        if kind == b"IHDR":
            depth, color = body[8], body[9]
        elif kind == b"IDAT":
            raw = stream.decompress(body, 16)
            if depth == 8 and color in (2, 6) and len(raw) >= 4:
                return raw[1], raw[2], raw[3]
            if raw:
                return None
    return None


@dataclass
class Shot:
    path: str
    budget: int
    seconds: float
    attempts: int


@dataclass
class Browser:
    executable: str
    work_dir: str | None = None
    timeout: float = 90.0
    budgets: tuple = BUDGETS
    parallel: int = 1
    slot_dir: str | None = None
    log: list = field(default_factory=list)

    def __post_init__(self):
        self._gate = threading.BoundedSemaphore(max(1, self.parallel))
        self._lock = threading.Lock()

    # ------------------------------------------------------------ running

    def _acquire_slot(self) -> Path | None:
        if not self.slot_dir:
            return None
        folder = Path(self.slot_dir)
        folder.mkdir(parents=True, exist_ok=True)
        deadline = time.monotonic() + self.timeout * 4
        while time.monotonic() < deadline:
            for number in range(max(1, self.parallel)):
                token = folder / ("browser-slot-%d.lock" % number)
                try:
                    if token.exists() and time.time() - token.stat().st_mtime > self.timeout * 3:
                        token.unlink()
                    os.close(os.open(str(token), os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                    return token
                except OSError:
                    continue
            time.sleep(0.5)
        raise BrowserError("No free browser slot in %s." % folder)

    def run(self, args, timeout: float | None = None) -> tuple[int, bytes, bytes]:
        """Run the browser once with a private profile. Raises BrowserError on timeout."""
        timeout = timeout or self.timeout
        with self._gate:
            token = self._acquire_slot()
            profile = Path(tempfile.mkdtemp(prefix="sk-profile-", dir=self.work_dir))
            command = [self.executable] + FLAGS + [
                "--user-data-dir=" + str(profile),
            ] + list(args)
            started = time.monotonic()
            options = {} if WINDOWS else {"start_new_session": True}
            process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, **options)
            entry = {"pid": process.pid, "args": [a for a in args if not a.startswith("file:")][-3:]}
            try:
                out, err = process.communicate(timeout=timeout)
                entry["code"] = process.returncode
            except subprocess.TimeoutExpired:
                stop_tree(process.pid)
                out, err = process.communicate()
                entry["code"] = "timeout"
            finally:
                entry["seconds"] = round(time.monotonic() - started, 2)
                if process.poll() is None:
                    stop_tree(process.pid)
                entry["profile_left"] = not _remove(profile)
                with self._lock:
                    self.log.append(entry)
                if token:
                    token.unlink(missing_ok=True)
            if entry["code"] == "timeout":
                raise BrowserError("The browser did not finish within %d seconds." % timeout)
            return process.returncode, out, err

    def map(self, func, items):
        with ThreadPoolExecutor(max_workers=max(1, self.parallel)) as pool:
            return list(pool.map(func, items))

    def write_log(self, path) -> None:
        Path(path).write_text(json.dumps(self.log, indent=1), encoding="utf-8")

    # ------------------------------------------------------------ outputs

    def screenshot(self, page, out, width: int, height: int, scale: float = 1.0) -> Shot:
        out = Path(out).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        want = (round(width * scale), round(height * scale))
        problem = "no image"
        started = time.monotonic()
        for attempt, budget in enumerate(self.budgets, 1):
            temp = out.with_name(out.stem + ".tmp-%d.png" % attempt)
            try:
                self.run(["--window-size=%d,%d" % (width, height),
                          "--force-device-scale-factor=%s" % scale,
                          "--virtual-time-budget=%d" % budget,
                          "--screenshot=" + str(temp), _uri(page)])
            except BrowserError as error:
                problem = str(error)
                continue
            if not temp.is_file():
                problem = "no image written"
                continue
            size, first = png_size(temp), png_first_pixel(temp)
            if size != want:
                problem = "image is %s, expected %s" % (size, want)
            elif first == NOT_READY:
                problem = "page not ready (fonts or layout steps unfinished)"
            else:
                os.replace(temp, out)
                return Shot(str(out), budget, round(time.monotonic() - started, 2), attempt)
            temp.unlink(missing_ok=True)
        raise BrowserError("Could not render %s: %s." % (Path(str(page)).name, problem))

    def dump_dom(self, page, width: int = 1280, height: int = 800, budget: int | None = None) -> str:
        code, out, _ = self.run(["--window-size=%d,%d" % (width, height),
                                 "--virtual-time-budget=%d" % (budget or self.budgets[0]),
                                 "--dump-dom", _uri(page)])
        return out.decode("utf-8", "replace")

    def report(self, page, width: int = 1280, height: int = 800) -> dict:
        """JSON from <pre id="sk-report">, retrying with larger budgets until ready."""
        last = {}
        for budget in self.budgets:
            try:
                last = parse_report(self.dump_dom(page, width, height, budget))
            except BrowserError as error:
                last = {"ready": False, "error": str(error)}
                continue
            if last.get("ready"):
                return last
        return last

    def pdf(self, page, out, budget: int | None = None) -> str:
        out = Path(out).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        for attempt, wait in enumerate(self.budgets if budget is None else (budget,), 1):
            out.unlink(missing_ok=True)
            try:
                self.run(["--virtual-time-budget=%d" % wait, "--no-pdf-header-footer",
                          "--print-to-pdf=" + str(out), _uri(page)])
            except BrowserError:
                continue
            if out.is_file() and out.read_bytes()[:5] == b"%PDF-":
                return str(out)
        raise BrowserError("Could not print %s to PDF." % Path(str(page)).name)


def _uri(page) -> str:
    text = str(page)
    return text if text.startswith(("file:", "data:", "about:")) else Path(text).resolve().as_uri()


def _remove(path: Path) -> bool:
    for attempt in range(6):
        try:
            shutil.rmtree(path)
            return True
        except FileNotFoundError:
            return True
        except OSError:
            time.sleep(0.25 * (attempt + 1))
    return False


REPORT_RE = re.compile(r'<pre id="sk-report"[^>]*>(.*?)</pre>', re.S)


def parse_report(dom: str) -> dict:
    match = REPORT_RE.search(dom or "")
    if not match or not match.group(1).strip():
        return {"ready": False, "error": "no report in page"}
    try:
        return json.loads(html_lib.unescape(match.group(1)))
    except ValueError:
        return {"ready": False, "error": "report is not JSON"}


# ---------------------------------------------------------------- page shell

READY_JS = """
(async () => {
  const report = {ready: false, fonts: [], steps: {}};
  const root = document.documentElement;
  try {
    const specs = window.skFonts || [];
    await Promise.all(specs.map(s => document.fonts.load(s[0], s[1]).catch(() => [])));
    await document.fonts.ready;
    report.fonts = specs.map(s => ({font: s[0], ok: document.fonts.check(s[0], s[1])}));
    for (const step of (window.skSteps || [])) {
      report.steps[step.skName || step.name || "step"] = await step();
    }
    report.ready = report.fonts.every(f => f.ok);
  } catch (error) {
    report.error = String(error);
  }
  document.getElementById("sk-report").textContent = JSON.stringify(report);
  if (report.ready) root.classList.remove("sk-wait");
})();
"""

WAIT_CSS = ("html.sk-wait,html.sk-wait body{background:#FF00FF!important}"
            "html.sk-wait body>*{visibility:hidden!important}")


def font_specs(plan, sample: str = "Aa") -> list[list[str]]:
    """[CSS font shorthand, sample text] for every face in an sk_fonts.FontPlan."""
    specs = []
    for key, table in plan.faces.items():
        for weight, face in sorted(table.items()):
            style = "italic " if face.italic else ""
            specs.append(['%s%d 32px "%s"' % (style, weight, key), sample])
    return specs


def page_html(body: str, css: str = "", lang: str = "en", fonts=None, head: str = "",
              scripts: str = "", title: str = "render") -> str:
    """Complete HTML page using the ready protocol. `scripts` may push to window.skSteps."""
    return ("<!doctype html><html lang=\"%s\" class=\"sk-wait\"><head><meta charset=\"utf-8\">"
            "<title>%s</title><style>%s\n%s</style>%s</head><body>%s"
            "<pre id=\"sk-report\" hidden></pre><script>window.skFonts=%s;window.skSteps=[];</script>"
            "<script>%s</script><script>%s</script></body></html>"
            % (html_lib.escape(lang), html_lib.escape(title), WAIT_CSS, css, head, body,
               json.dumps(fonts or [], ensure_ascii=False).replace("</", "<\\/"), scripts, READY_JS))
