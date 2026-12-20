"""FFmpeg encoding for the show package: one process per element writes every requested format at once.

Imported by render.py. Opaque MP4 = the overlay composited on the look background; WebM keeps the alpha
channel (VP9, yuva420p); PNG sequences are RGBA; optional MOV is ProRes 4444 with alpha.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from PIL import Image, ImageFilter

FPS = 30
# Same frames give the same file (the WebM muxer otherwise writes random IDs), so --only and reruns leave
# unchanged parts byte-identical.
BITEXACT = ["-fflags", "+bitexact", "-flags:v", "+bitexact"]


def bleed(frame: Image.Image) -> Image.Image:
    """Give fully transparent pixels next to shapes the colour of the shape. 4:2:0 video averages colour
    over 2 × 2 pixels; without this, the black of empty pixels darkens or tints edges on odd rows."""
    box = frame.getchannel("A").getbbox()
    if box is None:
        return frame
    box = (max(0, box[0] - 4), max(0, box[1] - 4), min(frame.width, box[2] + 4), min(frame.height, box[3] + 4))
    crop = frame.crop(box)
    spread = crop.convert("RGBa").filter(ImageFilter.BoxBlur(2)).convert("RGBA")
    alpha = crop.getchannel("A")
    filled = Image.composite(crop, spread, alpha.point(lambda v: 255 if v else 0))
    filled.putalpha(alpha)
    out = frame.copy()
    out.paste(filled, box[:2])
    return out


class Encoder:
    def __init__(self, ffmpeg: str, size: tuple[int, int], outputs: dict, background: Path | None = None,
                 grain: bool = False, pids: list | None = None, log: Path | None = None):
        """outputs: {"mp4": path, "webm": path, "png": folder/pattern, "mov": path} (any subset)."""
        w, h = size
        cmd = [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
               "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "%dx%d" % (w, h), "-r", str(FPS), "-i", "pipe:0"]
        alpha_outs = [k for k in ("webm", "png", "mov") if k in outputs]
        branches = len(alpha_outs) + (1 if "mp4" in outputs else 0)
        graph = []
        labels = ["v%d" % n for n in range(branches)]
        if branches > 1:
            graph.append("[0:v]split=%d%s" % (branches, "".join("[%s]" % l for l in labels)))
        else:
            graph.append("[0:v]null[%s]" % labels[0])
        maps = []
        n = 0
        if "mp4" in outputs:
            if background is None:
                raise ValueError("An opaque MP4 needs a background")
            cmd += ["-framerate", str(FPS), "-loop", "1", "-i", str(background)]
            bg = "[1:v]format=rgba"
            if grain:
                bg += ",fps=15,noise=alls=9:allf=t+u,fps=%d" % FPS
            graph.append(bg + "[bg]")
            graph.append("[bg][%s]overlay=shortest=1:format=auto,format=yuv420p[mp4]" % labels[n])
            maps.append(("mp4", "[mp4]"))
            n += 1
        for key in alpha_outs:
            maps.append((key, "[%s]" % labels[n]))
            n += 1
        cmd += ["-filter_complex", ";".join(graph)]
        for key, label in maps:
            cmd += ["-map", label, "-an"]
            if key == "mp4":
                cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-profile:v",
                        "high", "-movflags", "+faststart", str(outputs["mp4"])]
            elif key == "webm":
                cmd += ["-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "12", "-auto-alt-ref", "0",
                        "-deadline", "good", "-cpu-used", "2", "-row-mt", "1", *BITEXACT, str(outputs["webm"])]
            elif key == "png":
                cmd += ["-c:v", "png", "-pix_fmt", "rgba", "-start_number", "1", str(outputs["png"])]
            elif key == "mov":
                cmd += ["-c:v", "prores_ks", "-profile:v", "4", "-pix_fmt", "yuva444p10le", "-vendor", "apl0",
                        *BITEXACT, str(outputs["mov"])]
        self.cmd = cmd
        self.log = log
        stderr = log.open("ab") if log else subprocess.DEVNULL
        self._stderr = stderr
        self.process = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=stderr)
        if pids is not None:
            pids.append(self.process.pid)

    def write(self, frame: Image.Image):
        self.process.stdin.write(bleed(frame).tobytes())

    def close(self) -> int:
        try:
            self.process.stdin.close()
        except OSError:
            pass
        code = self.process.wait()
        if self.log:
            self._stderr.close()
        return code


def probe(ffprobe: str | None, path: Path) -> dict:
    if not ffprobe:
        return {}
    try:
        result = subprocess.run([ffprobe, "-v", "error", "-show_entries",
                                 "format=duration:stream=codec_type,codec_name,pix_fmt,width,height,r_frame_rate,"
                                 "nb_frames:stream_tags=alpha_mode", "-of", "json", str(path)],
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                timeout=60, check=False)
        data = json.loads(result.stdout.decode("utf-8", "replace") or "{}")
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return {}
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), {})
    return {"duration": float(data.get("format", {}).get("duration") or 0), "codec": video.get("codec_name"),
            "pix_fmt": video.get("pix_fmt"), "width": video.get("width"), "height": video.get("height"),
            "alpha_mode": (video.get("tags") or {}).get("alpha_mode"),
            "audio_streams": sum(1 for s in streams if s.get("codec_type") == "audio")}


def decode_frame(ffmpeg: str, path: Path, index: int, out: Path, pids: list | None = None) -> Image.Image | None:
    """Decode one frame keeping the alpha channel (libvpx-vp9 decoder for WebM)."""
    cmd = [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y"]
    if path.suffix.lower() == ".webm":
        cmd += ["-c:v", "libvpx-vp9"]
    cmd += ["-i", str(path), "-vf", "select=eq(n\\,%d)" % index, "-frames:v", "1", "-pix_fmt", "rgba", str(out)]
    try:
        process = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if pids is not None:
            pids.append(process.pid)
        process.wait(timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if not out.is_file():
        return None
    with Image.open(out) as image:
        return image.convert("RGBA")


def reel(ffmpeg: str, clips: list[tuple[Path, bool]], backdrop: Path, size: tuple[int, int], out: Path,
         pids: list | None = None, log: Path | None = None) -> int:
    """Play the clips one after another: full-frame MP4s as they are, overlay WebMs over the user's still
    (scaled to fill the frame). A review copy for the user; the deliverables stay the separate files."""
    w, h = size
    cmd = [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y"]
    for clip, overlay in clips:
        if overlay:
            cmd += ["-c:v", "libvpx-vp9"]
        cmd += ["-i", str(clip)]
    cmd += ["-framerate", str(FPS), "-loop", "1", "-i", str(backdrop)]
    graph, parts = [], []
    back = len(clips)
    overlays = [n for n, (_, overlay) in enumerate(clips) if overlay]
    if overlays:
        graph.append("[%d:v]scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,setsar=1,format=rgba,"
                     "split=%d%s" % (back, w, h, w, h, len(overlays), "".join("[b%d]" % n for n in overlays)))
    for n, (_, overlay) in enumerate(clips):
        if overlay:
            graph.append("[b%d][%d:v]overlay=shortest=1:format=auto,format=yuv420p,setsar=1[c%d]" % (n, n, n))
        else:
            graph.append("[%d:v]scale=%d:%d,format=yuv420p,setsar=1[c%d]" % (n, w, h, n))
        parts.append("[c%d]" % n)
    graph.append("%sconcat=n=%d:v=1:a=0[out]" % ("".join(parts), len(clips)))
    cmd += ["-filter_complex", ";".join(graph), "-map", "[out]", "-an", "-c:v", "libx264", "-preset", "medium",
            "-crf", "24", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]
    stderr = log.open("ab") if log else subprocess.DEVNULL
    try:
        process = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=stderr)
        if pids is not None:
            pids.append(process.pid)
        return process.wait(timeout=900)
    finally:
        if log:
            stderr.close()

