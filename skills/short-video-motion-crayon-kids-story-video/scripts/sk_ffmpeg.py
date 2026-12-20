"""Skilland scaffold: FFmpeg wrapper (copy into <skill>/scripts/ unchanged).

Purpose
- Run FFmpeg with a hard timeout, stop the exact process tree it started,
  keep the stderr tail for clear errors, and log PID and seconds.
- One FFmpeg at a time per process (re-entrant lock: an encoder may call
  probe/frame in the same thread).
- Common jobs: probe without ffprobe, grab one frame as RGB bytes (respects the
  source colour range; JPEG grabs of full-range video come out wrong),
  encode raw RGB frames to H.264 MP4 tagged BT.709, concatenate, add music with
  a fade, and shrink a preview to the sample limits (20 s, 4 MiB).

What to change
- Nothing in this file. Find the executable with sk_env.find_ffmpeg() and check
  encoders with sk_env.ffmpeg_gap() during --check-env; then:
    ff = FFmpeg(path)
    with ff.encoder(out_mp4, 1080, 1920, 30) as enc:
        for frame in frames: enc.write(frame_rgb_bytes)
    info = ff.probe(out_mp4)

Limits
- Encoder settings are a sane default (libx264, yuv420p, CRF 18, faststart).
  Pass extra arguments for anything else.
"""

from __future__ import annotations

import os
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

WINDOWS = sys.platform.startswith("win")
SAMPLE_SECONDS = 20.0
SAMPLE_BYTES = 4 * 1024 * 1024
_ONE = threading.RLock()


class FFmpegError(RuntimeError):
    pass


def stop_tree(pid: int) -> None:
    if WINDOWS:
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    else:
        try:
            os.killpg(pid, signal.SIGKILL)
        except (OSError, AttributeError):
            pass


def _popen(command, **kwargs):
    if not WINDOWS:
        kwargs["start_new_session"] = True
    return subprocess.Popen(command, **kwargs)


def _tail(data: bytes, lines: int = 6) -> str:
    text = data.decode("utf-8", "replace").strip().splitlines()
    return " | ".join(text[-lines:])


class Encoder:
    """Raw RGB24 frames in, H.264 MP4 out. Use as a context manager."""

    def __init__(self, ff: "FFmpeg", out, width: int, height: int, fps: float, crf: int = 18,
                 preset: str = "medium", extra=()):
        self.ff, self.out, self.size, self.frames = ff, Path(out), width * height * 3, 0
        self.command = [ff.executable, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (width, height),
                        "-r", str(fps), "-i", "pipe:0",
                        "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                        "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
                        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-color_range", "tv", "-threads", str(ff.threads), "-movflags", "+faststart",
                        *extra, str(self.out)]

    def __enter__(self) -> "Encoder":
        _ONE.acquire()
        self.out.parent.mkdir(parents=True, exist_ok=True)
        self.errors = tempfile.TemporaryFile()
        self.started = time.monotonic()
        self.process = _popen(self.command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=self.errors)
        return self

    def write(self, frame: bytes) -> None:
        if len(frame) != self.size:
            raise FFmpegError("Frame has %d bytes, expected %d." % (len(frame), self.size))
        try:
            self.process.stdin.write(frame)
        except OSError:
            raise FFmpegError("FFmpeg stopped while encoding: " + self._errors())
        self.frames += 1

    def _errors(self) -> str:
        self.errors.seek(0)
        return _tail(self.errors.read())

    def __exit__(self, kind, value, trace) -> bool:
        try:
            try:
                self.process.stdin.close()
            except OSError:
                pass
            try:
                code = self.process.wait(timeout=self.ff.timeout)
            except subprocess.TimeoutExpired:
                stop_tree(self.process.pid)
                self.process.wait()
                code = "timeout"
            self.ff.log.append({"pid": self.process.pid, "job": "encode", "code": code,
                                "frames": self.frames, "seconds": round(time.monotonic() - self.started, 2)})
            if kind is None and code != 0:
                raise FFmpegError("FFmpeg could not encode %s: %s" % (self.out.name, self._errors() or code))
        finally:
            self.errors.close()
            _ONE.release()
        return False


class FFmpeg:
    def __init__(self, executable: str, timeout: float = 600.0, threads: int = 2):
        self.executable, self.timeout, self.threads = executable, timeout, threads
        self.log: list = []

    def run(self, args, timeout: float | None = None, job: str = "ffmpeg") -> bytes:
        """Run `ffmpeg -nostdin -hide_banner -y <args>`; return stdout. Raises FFmpegError."""
        command = [self.executable, "-nostdin", "-hide_banner", "-y", *[str(a) for a in args]]
        with _ONE:
            started = time.monotonic()
            process = _popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            try:
                out, err = process.communicate(timeout=timeout or self.timeout)
                code = process.returncode
            except subprocess.TimeoutExpired:
                stop_tree(process.pid)
                out, err = process.communicate()
                code = "timeout"
            self.log.append({"pid": process.pid, "job": job, "code": code,
                             "seconds": round(time.monotonic() - started, 2)})
        if code == "timeout":
            raise FFmpegError("FFmpeg (%s) did not finish within %d seconds." % (job, timeout or self.timeout))
        if code != 0 and job != "probe":
            raise FFmpegError("FFmpeg (%s) failed: %s" % (job, _tail(err)))
        return out if job != "probe" else err

    def probe(self, path) -> dict:
        """Duration (s), width, height, fps, has_audio, from `ffmpeg -i` (no ffprobe needed)."""
        text = self.run(["-i", str(path)], timeout=60, job="probe").decode("utf-8", "replace")
        info = {"duration": None, "width": None, "height": None, "fps": None, "has_audio": False}
        match = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", text)
        if match:
            h, m, s = match.groups()
            info["duration"] = int(h) * 3600 + int(m) * 60 + float(s)
        video = re.search(r"Stream #.*?Video: .*?(\d{2,5})x(\d{2,5})", text)
        if video:
            info["width"], info["height"] = int(video.group(1)), int(video.group(2))
        fps = re.search(r"([\d.]+) fps", text)
        if fps:
            info["fps"] = float(fps.group(1))
        info["has_audio"] = bool(re.search(r"Stream #.*?Audio:", text))
        if info["duration"] is None and info["width"] is None:
            raise FFmpegError("FFmpeg cannot read %s: %s" % (Path(str(path)).name, _tail(text.encode())))
        return info

    def frame(self, path, seconds: float, width: int, height: int) -> bytes:
        """One frame at `seconds`, scaled to width x height, as RGB24 bytes."""
        data = self.run(["-ss", "%.3f" % seconds, "-i", str(path), "-frames:v", "1",
                         "-vf", "scale=%d:%d:flags=bicubic" % (width, height),
                         "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"], job="frame")
        if len(data) != width * height * 3:
            raise FFmpegError("No frame at %.2f s in %s." % (seconds, Path(str(path)).name))
        return data

    def encoder(self, out, width: int, height: int, fps: float, **options) -> Encoder:
        return Encoder(self, out, width, height, fps, **options)

    def concat(self, parts, out) -> Path:
        """Join MP4 parts with identical settings without re-encoding."""
        out = Path(out)
        listing = out.with_suffix(".concat.txt")
        lines = ["file '%s'" % Path(p).resolve().as_posix().replace("'", "'\\''") for p in parts]
        listing.write_text("\n".join(lines) + "\n", encoding="utf-8")
        try:
            self.run(["-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy",
                      "-movflags", "+faststart", str(out)], job="concat")
        finally:
            listing.unlink(missing_ok=True)
        return out

    def add_audio(self, video, audio, out, fade_out: float = 1.0, volume: float = 1.0) -> Path:
        """Mux music under a video, trimmed to the video length with a fade-out (AAC 160k)."""
        duration = self.probe(video)["duration"] or 0
        start = max(0.0, duration - fade_out)
        self.run(["-i", str(video), "-i", str(audio), "-map", "0:v:0", "-map", "1:a:0",
                  "-af", "volume=%s,afade=t=out:st=%.3f:d=%.3f" % (volume, start, fade_out),
                  "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
                  "-movflags", "+faststart", str(out)], job="audio")
        return Path(out)

    def preview(self, src, out, max_seconds: float = SAMPLE_SECONDS, max_bytes: int = SAMPLE_BYTES,
                width: int | None = None) -> dict:
        """Re-encode a sample within the limits, raising CRF until it fits."""
        info = self.probe(src)
        scale = ["-vf", "scale=%d:-2" % width] if width else []
        for crf in (23, 26, 29, 32, 35):
            self.run(["-i", str(src), "-t", "%.3f" % max_seconds, *scale, "-c:v", "libx264",
                      "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p",
                      "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(out)], job="preview")
            size = Path(out).stat().st_size
            if size <= max_bytes:
                return {"crf": crf, "bytes": size, "seconds": min(info["duration"] or 0, max_seconds)}
        raise FFmpegError("%s stays above %d bytes even at CRF 35." % (Path(str(src)).name, max_bytes))


def sample_problems(ff: FFmpeg, path, max_seconds: float = SAMPLE_SECONDS, max_bytes: int = SAMPLE_BYTES):
    """English problems if a sample video breaks the length or size limit."""
    problems = []
    size = Path(path).stat().st_size
    if size > max_bytes:
        problems.append("%s is %d bytes (limit %d)." % (Path(path).name, size, max_bytes))
    duration = ff.probe(path)["duration"] or 0
    if duration > max_seconds + 0.05:
        problems.append("%s lasts %.2f s (limit %.0f s)." % (Path(path).name, duration, max_seconds))
    return problems
