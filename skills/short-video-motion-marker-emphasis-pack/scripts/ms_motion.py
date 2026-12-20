"""Marker Sketch live-stroke compositor, alpha clip encoder (MOV/WebM), green-screen chromakey, MP4 muxer, and HTML plan preview."""

from __future__ import annotations

import csv
import html as html_lib
import math
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

import sk_ffmpeg
from ms_art import Box
from ms_styles import hex_to_rgb
from ms_subtitles import Cue, EffectSpec


def _cubic_bezier(p1x: float, p1y: float, p2x: float, p2y: float, t: float) -> float:
    t = max(0.0, min(1.0, t))
    if t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0
    u = t
    for _ in range(6):
        inv = 1.0 - u
        x = 3 * inv * inv * u * p1x + 3 * inv * u * u * p2x + u * u * u
        dx = 3 * inv * inv * p1x + 6 * inv * u * (p2x - p1x) + 3 * u * u * (1.0 - p2x)
        if abs(dx) < 1e-6:
            break
        u = max(0.0, min(1.0, u - (x - t) / dx))
    inv = 1.0 - u
    return 3 * inv * inv * u * p1y + 3 * inv * u * u * p2y + u * u * u


def ease_sketch(t: float) -> float:
    return _cubic_bezier(0.28, 1.38, 0.58, 1.0, t)


def ease_paper(t: float) -> float:
    return _cubic_bezier(0.18, 1.0, 0.32, 1.0, t)


def ease_exit(t: float) -> float:
    return _cubic_bezier(0.55, 0.0, 1.0, 0.45, t)


def _scale_rgba(img: Image.Image, scale: float, alpha_mul: float = 1.0) -> Image.Image:
    scale = max(0.08, scale)
    nw = max(2, int(round(img.width * scale)))
    nh = max(2, int(round(img.height * scale)))
    resized = img if (nw == img.width and nh == img.height) else img.resize((nw, nh), Image.Resampling.BILINEAR)
    if alpha_mul >= 0.995:
        return resized
    if alpha_mul <= 0.01:
        return Image.new("RGBA", (nw, nh), (0, 0, 0, 0))
    r, g, b, a = resized.split()
    a = a.point(lambda p: int(p * alpha_mul))
    return Image.merge("RGBA", (r, g, b, a))


def _paste_clamped(canvas: Image.Image, layer: Image.Image, x: int, y: int) -> None:
    cw, ch = canvas.size
    lw, lh = layer.size
    sx1 = max(0, -x)
    sy1 = max(0, -y)
    dx1 = max(0, x)
    dy1 = max(0, y)
    w = min(lw - sx1, cw - dx1)
    h = min(lh - sy1, ch - dy1)
    if w <= 0 or h <= 0:
        return
    crop = layer if (sx1 == 0 and sy1 == 0 and w == lw and h == lh) else layer.crop((sx1, sy1, sx1 + w, sy1 + h))
    canvas.alpha_composite(crop, dest=(dx1, dy1))


def _draw_marker_oval(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    progress: float,
    rgba: tuple[int, int, int, int],
    width: int = 8,
) -> None:
    """Draw a hand-drawn organic marker oval loop progressively (0.0 -> 1.0, slight overshoot loop)."""
    if progress <= 0.02:
        return
    steps = 44
    n_pts = max(2, int(round(steps * min(1.0, progress))))
    pts: list[tuple[float, float]] = []
    # Slight hand-drawn overshoot (1.08 full turns) with subtle organic wobble
    for i in range(n_pts + 1):
        frac = i / float(steps)
        ang = -math.pi * 0.72 + frac * (math.pi * 2.16)
        wobble = 1.0 + 0.04 * math.sin(ang * 3.0) + 0.025 * math.cos(ang * 2.0)
        x = cx + math.cos(ang) * rx * wobble
        y = cy + math.sin(ang) * ry * (1.0 + 0.03 * math.sin(ang * 2.0 + 0.6))
        pts.append((x, y))
    if len(pts) >= 2:
        draw.line(pts, fill=rgba, width=width, joint="curve")


def _draw_marker_checkmark(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    size: float,
    progress: float,
    rgba: tuple[int, int, int, int],
    width: int = 7,
) -> None:
    """Draw a crisp two-segment hand-drawn marker checkmark progressively."""
    if progress <= 0.02:
        return
    p0 = (x + size * 0.14, y + size * 0.54)
    p1 = (x + size * 0.42, y + size * 0.84)
    p2 = (x + size * 0.96, y + size * 0.14)
    if progress <= 0.38:
        u = progress / 0.38
        mid = (p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u)
        draw.line([p0, mid], fill=rgba, width=width)
    else:
        u = min(1.0, (progress - 0.38) / 0.62)
        end = (p1[0] + (p2[0] - p1[0]) * u, p1[1] + (p2[1] - p1[1]) * u)
        draw.line([p0, p1, end], fill=rgba, width=width, joint="curve")


def _draw_marker_crossout(
    draw: ImageDraw.ImageDraw,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    progress: float,
    rgba: tuple[int, int, int, int],
    width: int = 9,
) -> None:
    """Draw a vigorous two-stroke hand-drawn coral marker X cross-out over the old comparison card."""
    if progress <= 0.02:
        return
    # First diagonal stroke (top-left -> bottom-right)
    p1 = min(1.0, progress / 0.52)
    sx1, sy1 = x1 + 26, y1 + 30
    ex1, ey1 = x2 - 26, y2 - 26
    cur1_x = sx1 + (ex1 - sx1) * ease_paper(p1)
    cur1_y = sy1 + (ey1 - sy1) * ease_paper(p1)
    draw.line([(sx1, sy1), (cur1_x, cur1_y)], fill=rgba, width=width)

    # Second diagonal stroke (top-right -> bottom-left)
    if progress > 0.46:
        p2 = min(1.0, (progress - 0.46) / 0.54)
        sx2, sy2 = x2 - 28, y1 + 28
        ex2, ey2 = x1 + 28, y2 - 28
        cur2_x = sx2 + (ex2 - sx2) * ease_paper(p2)
        cur2_y = sy2 + (ey2 - sy2) * ease_paper(p2)
        draw.line([(sx2, sy2), (cur2_x, cur2_y)], fill=rgba, width=width)


def render_effect_frame(
    effect: EffectSpec,
    t_rel: float,
    dur: float,
    canvas_w: int,
    canvas_h: int,
    ef_meta: dict[str, Any],
    layers: dict[str, Image.Image],
    theme: dict[str, Any],
    style_spec: dict[str, Any],
    canvas_name: str,
) -> Image.Image:
    """Render one RGBA overlay frame for `effect` at relative time `t_rel` in [0, dur]."""
    frame = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    if t_rel < 0.0 or t_rel > dur:
        return frame
    motion = style_spec["motion"]
    enter_s = float(motion.get("sketch_enter_ms", 220)) / 1000.0
    paper_s = float(motion.get("paper_snap_ms", 190)) / 1000.0
    exit_s = float(motion.get("exit_ms", 160)) / 1000.0
    exit_alpha = 1.0
    exit_scale = 1.0
    if dur - t_rel < exit_s:
        u = max(0.0, min(1.0, (exit_s - (dur - t_rel)) / max(0.01, exit_s)))
        e = ease_exit(u)
        exit_alpha = max(0.0, 1.0 - e)
        exit_scale = 1.0 - 0.08 * e

    bx = ef_meta["box"]
    box = Box(bx[0], bx[1], bx[2], bx[3])
    cx = (box.x1 + box.x2) // 2
    cy = (box.y1 + box.y2) // 2
    slots = ef_meta["slots"]
    colors = theme["colors"]
    accent_rgb = hex_to_rgb(colors["accent"])
    marker_rgb = hex_to_rgb(colors["marker"])
    coral_rgb = hex_to_rgb(colors["coral"])
    is_vertical = canvas_name == "9x16"

    if effect.effect_type == "marker-sheet":
        split_t = min(0.55, dur * 0.26)
        if t_rel < split_t:
            p = min(1.0, t_rel / max(0.05, enter_s))
            sc = 0.62 + 0.38 * ease_sketch(p)
            hook = layers[slots["hook"]]
            scaled = _scale_rgba(hook, sc, min(1.0, p * 2.2))
            _paste_clamped(frame, scaled, canvas_w // 2 - scaled.width // 2, int(canvas_h * 0.46) - scaled.height // 2)
        else:
            p = min(1.0, (t_rel - split_t) / max(0.05, paper_s))
            e = ease_paper(p)
            sheet = layers[slots["sheet"]]
            sc = (0.90 + 0.10 * e) * exit_scale
            scaled = _scale_rgba(sheet, sc, min(1.0, e * 1.45) * exit_alpha)
            _paste_clamped(frame, scaled, canvas_w // 2 - scaled.width // 2, canvas_h // 2 - scaled.height // 2)
            # Animated mint highlighter progress band across top edge of the sheet
            if p < 1.0:
                draw = ImageDraw.Draw(frame)
                bar_w = int(canvas_w * e)
                draw.rectangle((0, 0, bar_w, 14), fill=(marker_rgb[0], marker_rgb[1], marker_rgb[2], int(240 * exit_alpha)))
        return frame

    if effect.effect_type == "marker-circle":
        word_slots: list[str] = slots["words"]
        n = len(word_slots)
        if n == 0:
            return frame
        kw_idx = int(ef_meta.get("keyword_index", n - 1))
        w_times = effect.word_times or [(effect.start + i * (dur * 0.60 / n), effect.end) for i in range(n)]
        visible = []
        for wi, sid in enumerate(word_slots):
            wt_start = max(0.0, w_times[wi][0] - effect.start)
            if t_rel >= wt_start:
                visible.append((wi, sid, t_rel - wt_start))
        visible = visible[-3:]
        row_h = min(124, max(86, box.h // max(1, len(visible))))
        total_h = row_h * len(visible)
        start_y = cy - total_h // 2 + row_h // 2
        draw = ImageDraw.Draw(frame)

        for rank, (wi, sid, age) in enumerate(visible):
            img = layers[sid]
            p = min(1.0, age / max(0.05, enter_s))
            is_newest = rank == len(visible) - 1
            sc = (0.58 + 0.42 * ease_sketch(p)) if is_newest else 0.96
            sc *= exit_scale
            rise = int((1.0 - ease_paper(p)) * 22)
            scaled = _scale_rgba(img, sc, min(1.0, p * 2.4) * exit_alpha)
            px = cx - scaled.width // 2
            py = start_y + rank * row_h - scaled.height // 2 + rise
            _paste_clamped(frame, scaled, px, py)

            # Draw animated hand-drawn marker oval around the keyword pill
            if wi == kw_idx and age >= 0.08:
                bbox = scaled.getbbox()
                if bbox:
                    bx1, by1, bx2, by2 = bbox
                    ocx = px + (bx1 + bx2) / 2.0
                    ocy = py + (by1 + by2) / 2.0
                    rx = (bx2 - bx1) * 0.54 + 12
                    ry = (by2 - by1) * 0.56 + 10
                    oval_p = min(1.0, (age - 0.08) / 0.34)
                    _draw_marker_oval(
                        draw, ocx, ocy, rx, ry, oval_p,
                        (coral_rgb[0], coral_rgb[1], coral_rgb[2], int(235 * exit_alpha)),
                        width=7,
                    )
        return frame

    if effect.effect_type == "sticky-checklist":
        p_card = min(1.0, t_rel / max(0.05, paper_s))
        card = layers[slots["card"]]
        sc_card = (0.88 + 0.12 * ease_sketch(p_card)) * exit_scale
        card_s = _scale_rgba(card, sc_card, min(1.0, p_card * 2.2) * exit_alpha)
        dx = cx - card_s.width // 2
        dy = cy - card_s.height // 2
        _paste_clamped(frame, card_s, dx, dy)

        row_slots: list[str] = slots["rows"]
        n_rows = len(row_slots)
        if n_rows == 0:
            return frame
        draw = ImageDraw.Draw(frame)
        # Rows sit neatly below sticky header line with comfortable bottom padding for up to 4 items
        top_offset = int(104 * sc_card)
        row_step = int(min(64, (card_s.height - top_offset - 28) / max(1, n_rows)))
        reveal_span = max(0.35, dur * 0.66)
        beat_step = reveal_span / max(1, n_rows)

        for ri, sid in enumerate(row_slots):
            r_start = 0.08 + ri * beat_step
            if t_rel < r_start:
                continue
            age = t_rel - r_start
            p_r = min(1.0, age / 0.18)
            row_img = layers[sid]
            row_s = _scale_rgba(row_img, sc_card, min(1.0, p_r * 2.2) * exit_alpha)
            rx = dx + int(54 * sc_card) + int((1.0 - ease_paper(p_r)) * 22)
            ry = dy + top_offset + ri * row_step
            _paste_clamped(frame, row_s, rx, ry)

            # Live hand-drawn checkmark inside the checkbox after row lands
            if age >= 0.12:
                chk_p = min(1.0, (age - 0.12) / 0.20)
                cb_x = rx + int(10 * sc_card)
                cb_y = ry + int(12 * sc_card)
                cb_sz = max(20.0, 34.0 * sc_card)
                _draw_marker_checkmark(
                    draw, cb_x, cb_y, cb_sz, chk_p,
                    (accent_rgb[0], accent_rgb[1], accent_rgb[2], int(245 * exit_alpha)),
                    width=max(5, int(7 * sc_card)),
                )
        return frame

    if effect.effect_type == "number-callout":
        p_card = min(1.0, t_rel / max(0.05, paper_s))
        card = layers[slots["card"]]
        sc_card = (0.88 + 0.12 * ease_sketch(p_card)) * exit_scale
        card_s = _scale_rgba(card, sc_card, min(1.0, p_card * 2.2) * exit_alpha)
        _paste_clamped(frame, card_s, cx - card_s.width // 2, cy - card_s.height // 2)

        val_slots: list[str] = slots["values"]
        count_dur = max(0.20, dur * float(motion.get("metric_count_ratio", 0.44)))
        if t_rel < count_dur and len(val_slots) > 1:
            idx = min(len(val_slots) - 1, int((t_rel / count_dur) * len(val_slots)))
            val_scale = 0.94 + 0.08 * (t_rel / count_dur)
            circle_p = 0.0
        else:
            idx = len(val_slots) - 1
            peak_age = max(0.0, t_rel - count_dur)
            p_peak = min(1.0, peak_age / 0.22)
            val_scale = 1.0 + 0.18 * math.sin(p_peak * math.pi) * (1.0 - p_peak * 0.5)
            circle_p = min(1.0, peak_age / 0.34)
        val_img = layers[val_slots[idx]]
        val_s = _scale_rgba(val_img, val_scale * sc_card, exit_alpha)
        val_cy = cy - int(card_s.height * 0.16)
        vx = cx - val_s.width // 2
        vy = val_cy - val_s.height // 2
        _paste_clamped(frame, val_s, vx, vy)

        # Draw bold hand-drawn marker oval & accent double-underline around the final figure
        if circle_p > 0.02:
            bbox = val_s.getbbox()
            if bbox:
                draw = ImageDraw.Draw(frame)
                bx1, by1, bx2, by2 = bbox
                ocx = vx + (bx1 + bx2) / 2.0
                ocy = vy + (by1 + by2) / 2.0
                rx = max(72.0, (bx2 - bx1) * 0.62 + 24)
                ry = max(56.0, (by2 - by1) * 0.62 + 16)
                _draw_marker_oval(
                    draw, ocx, ocy, rx, ry, circle_p,
                    (accent_rgb[0], accent_rgb[1], accent_rgb[2], int(235 * exit_alpha)),
                    width=7,
                )
        return frame

    if effect.effect_type == "paper-compare":
        left_img = layers[slots["left"]]
        right_img = layers[slots["right"]]
        arrow_img = layers[slots["arrow"]]
        flip_t = dur * float(motion.get("compare_flip_ratio", 0.44))
        p_l = min(1.0, t_rel / max(0.05, paper_s))
        e_l = ease_paper(p_l)

        if is_vertical:
            lx = cx - left_img.width // 2 - int((1.0 - e_l) * 140)
            ly = box.y1 + 6
            rx = cx - right_img.width // 2
            ry = box.y1 + left_img.height + 16
        else:
            pair_w = left_img.width + 44 + right_img.width
            base_x = cx - pair_w // 2
            lx = base_x - int((1.0 - e_l) * 120)
            ly = cy - left_img.height // 2
            rx = base_x + left_img.width + 44
            ry = cy - right_img.height // 2

        left_alpha = min(1.0, p_l * 2.0) * exit_alpha
        _paste_clamped(frame, _scale_rgba(left_img, exit_scale, left_alpha), lx, ly)

        # Coral-red hand-drawn marker X cross-out on the old card
        strike_start = flip_t * 0.52
        if t_rel >= strike_start:
            sp = min(1.0, (t_rel - strike_start) / 0.26)
            draw = ImageDraw.Draw(frame)
            _draw_marker_crossout(
                draw, lx + 12, ly + 12, lx + left_img.width - 12, ly + left_img.height - 12,
                sp, (coral_rgb[0], coral_rgb[1], coral_rgb[2], int(225 * exit_alpha)), width=9,
            )

        if t_rel >= flip_t:
            p_r = min(1.0, (t_rel - flip_t) / max(0.05, enter_s))
            e_r = ease_sketch(p_r)
            sc_r = (0.84 + 0.16 * e_r) * exit_scale
            off_r = int((1.0 - min(1.0, e_r)) * 130)
            r_s = _scale_rgba(right_img, sc_r, min(1.0, p_r * 2.2) * exit_alpha)
            _paste_clamped(
                frame, r_s,
                rx + off_r + (right_img.width - r_s.width) // 2,
                ry + (right_img.height - r_s.height) // 2,
            )
            if not is_vertical:
                arr_s = _scale_rgba(arrow_img, exit_scale, min(1.0, p_r * 2.0) * exit_alpha)
                mid_x = (lx + left_img.width + rx) // 2 - arr_s.width // 2
                _paste_clamped(frame, arr_s, mid_x, cy - arr_s.height // 2 - 42)
        return frame

    if effect.effect_type == "behind-subject":
        key = "giant" if "giant" in slots else "safe"
        img = layers[slots[key]]
        p = min(1.0, t_rel / max(0.05, enter_s))
        sc_from = float(motion.get("behind_scale_from", 0.84))
        sc_enter = sc_from + (1.0 - sc_from) * ease_sketch(p)
        drift = 1.0 + 0.03 * (t_rel / max(0.1, dur))
        scaled = _scale_rgba(img, sc_enter * drift * exit_scale, min(1.0, p * 2.1) * exit_alpha)
        _paste_clamped(frame, scaled, cx - scaled.width // 2, cy - scaled.height // 2)
        return frame

    return frame


def detect_green_screen_corners(
    ff: sk_ffmpeg.FFmpeg, video_path: Path, src_w: int, src_h: int, duration: float, gs_cfg: dict[str, Any]
) -> dict[str, Any]:
    """Sample top-left and top-right corners at 50% duration to inspect green-screen presence."""
    t = max(0.1, duration * 0.5)
    raw = ff.frame(video_path, t, src_w, src_h)
    im = Image.frombytes("RGB", (src_w, src_h), raw)
    patch = min(int(gs_cfg.get("corner_patch", 64)), src_w // 4, src_h // 4)
    min_delta = int(gs_cfg.get("min_green_delta", 32))
    corners = [
        im.crop((8, 8, 8 + patch, 8 + patch)),
        im.crop((src_w - 8 - patch, 8, src_w - 8, 8 + patch)),
    ]
    greens = []
    deltas = []
    for c in corners:
        buf = c.tobytes()
        n = max(1, len(buf) // 3)
        rs = sum(buf[0::3]) / n
        gs = sum(buf[1::3]) / n
        bs = sum(buf[2::3]) / n
        greens.append((int(round(rs)), int(round(gs)), int(round(bs))))
        deltas.append(gs - max(rs, bs))
    avg_r = int(round(sum(x[0] for x in greens) / len(greens)))
    avg_g = int(round(sum(x[1] for x in greens) / len(greens)))
    avg_b = int(round(sum(x[2] for x in greens) / len(greens)))
    min_d = min(deltas)
    detected = min_d >= min_delta and avg_g >= 110
    return {
        "detected": detected,
        "key_hex": "#%02X%02X%02X" % (avg_r, avg_g, avg_b),
        "green_delta": round(min_d, 1),
        "corners_rgb": greens,
    }


def write_inspection_frames(
    ff: sk_ffmpeg.FFmpeg, video_path: Path, src_w: int, src_h: int, duration: float, out_dir: Path
) -> list[Path]:
    """Export 3 gridded inspection frames at 10%, 50%, 90% so user/Agent can read head box."""
    out_dir.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []
    for idx, ratio in enumerate((0.10, 0.50, 0.90), start=1):
        ts = max(0.0, min(max(0.0, duration - 0.05), duration * ratio))
        raw = ff.frame(video_path, ts, src_w, src_h)
        im = Image.frombytes("RGB", (src_w, src_h), raw)
        draw = ImageDraw.Draw(im)
        step = 100
        for x in range(step, src_w, step):
            draw.line((x, 0, x, src_h), fill=(255, 255, 0), width=1)
        for y in range(step, src_h, step):
            draw.line((0, y, src_w, y), fill=(255, 255, 0), width=1)
        out_p = out_dir / ("frame-%d-%dpct.png" % (idx, int(ratio * 100)))
        im.save(out_p, "PNG")
        saved.append(out_p)
    return saved


def _encode_alpha_clip(
    ff: sk_ffmpeg.FFmpeg,
    out_path: Path,
    width: int,
    height: int,
    fps: float,
    frames_rgba: list[bytes],
    fmt: str,
) -> Path:
    """Encode raw RGBA bytes into ProRes 4444 (.mov) or VP9 Alpha (.webm)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if fmt == "mov":
        codec_args = ["-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", "-vendor", "apl0"]
    else:
        codec_args = ["-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "28", "-deadline", "good", "-cpu-used", "4"]
    cmd = [
        ff.executable, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "%dx%d" % (width, height), "-r", "%.3f" % fps,
        "-i", "pipe:0",
        *codec_args,
        "-threads", str(ff.threads),
        str(out_path),
    ]
    started = time.monotonic()
    err_f = tempfile.TemporaryFile()
    proc = sk_ffmpeg._popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err_f)
    try:
        for buf in frames_rgba:
            proc.stdin.write(buf)
        proc.stdin.close()
        code = proc.wait(timeout=ff.timeout)
    except subprocess.TimeoutExpired:
        sk_ffmpeg.stop_tree(proc.pid)
        proc.wait()
        code = "timeout"
    finally:
        err_f.seek(0)
        err_txt = err_f.read().decode("utf-8", "replace").strip()
        err_f.close()
    ff.log.append({"pid": proc.pid, "job": "alpha_" + fmt, "code": code, "seconds": round(time.monotonic() - started, 2)})
    if code != 0:
        raise sk_ffmpeg.FFmpegError("Failed encoding alpha clip %s: %s" % (out_path.name, err_txt[-400:]))
    return out_path


def _stream_source_frames(
    ff: sk_ffmpeg.FFmpeg,
    video_path: Path,
    dst_w: int,
    dst_h: int,
    fps: float,
    vf_extra: str | None = None,
    pix_fmt: str = "rgb24",
):
    vf = "scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,fps=%.3f" % (dst_w, dst_h, dst_w, dst_h, fps)
    if vf_extra:
        vf = vf + "," + vf_extra
    cmd = [
        ff.executable, "-nostdin", "-hide_banner", "-loglevel", "error",
        "-i", str(video_path),
        "-vf", vf,
        "-f", "rawvideo", "-pix_fmt", pix_fmt, "pipe:1",
    ]
    bpp = 4 if pix_fmt == "rgba" else 3
    frame_size = dst_w * dst_h * bpp
    proc = sk_ffmpeg._popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        while True:
            chunk = proc.stdout.read(frame_size)
            if not chunk or len(chunk) < frame_size:
                break
            yield chunk
    finally:
        try:
            proc.stdout.close()
        except OSError:
            pass
        code = proc.wait(timeout=30)
        ff.log.append({"pid": proc.pid, "job": "decode_" + pix_fmt, "code": code})


def _measure_green_fringe(fg_rgba: Image.Image) -> float:
    raw = fg_rgba.tobytes()
    opaque = 0
    green_spill = 0
    for i in range(0, len(raw), 16):
        r, g, b, a = raw[i], raw[i + 1], raw[i + 2], raw[i + 3]
        if a > 120:
            opaque += 1
            if g > 130 and (g - max(r, b)) > 35:
                green_spill += 1
    return round(green_spill / max(1, opaque), 5)


def render_canvas_deliverables(
    ff: sk_ffmpeg.FFmpeg,
    video_path: Path,
    video_info: dict[str, Any],
    canvas_name: str,
    cues: list[Cue],
    effects: list[EffectSpec],
    art_meta: dict[str, Any],
    layers: dict[str, Image.Image],
    theme: dict[str, Any],
    style_spec: dict[str, Any],
    stage: Path,
    clip_format: str,
    burn_captions: bool,
    green_screen_active: bool,
    gs_key_hex: str,
    plate_hex: str | None,
    draft: bool = False,
) -> dict[str, Any]:
    """Composite MP4 (with optional green-screen behind-subject), encode alpha clips, and export check stills."""
    cfg = style_spec["canvases"][canvas_name]
    w, h = int(cfg["width"]), int(cfg["height"])
    src_fps = float(video_info.get("fps") or 30.0)
    fps = min(30.0, max(15.0, round(src_fps, 2)))
    duration = float(video_info.get("duration") or 10.0)
    has_audio = bool(video_info.get("has_audio"))
    lead_s = int(style_spec["motion"].get("lead_frames", 2)) / fps

    overlays_dir = stage / "overlays"
    checks_dir = stage / "checks"
    overlays_dir.mkdir(parents=True, exist_ok=True)
    checks_dir.mkdir(parents=True, exist_ok=True)

    overlay_rows: list[dict[str, Any]] = []
    formats = ["mov", "webm"] if clip_format == "both" else [clip_format]
    check_targets: dict[int, float] = {}

    for ef in effects:
        ef_meta = art_meta["effects"][ef.index]
        ef_start = max(0.0, ef.start - lead_s)
        ef_dur = max(0.4, ef.end - ef_start)
        n_frames = max(2, int(round(ef_dur * fps)))
        clip_frames: list[bytes] = []
        peak_idx = int(n_frames * 0.72)
        check_targets[ef.index] = round(ef_start + peak_idx / fps, 3)

        for fi in range(n_frames):
            t_rel = fi / fps
            im_rgba = render_effect_frame(
                ef, t_rel, ef_dur, w, h, ef_meta, layers, theme, style_spec, canvas_name
            )
            if fi == peak_idx:
                im_rgba.save(checks_dir / ("effect_%02d_%s_%s_alpha.png" % (ef.index, ef.effect_type, canvas_name)), "PNG")
            clip_frames.append(im_rgba.tobytes())

        layer_kind = "behind-subject" if (ef.effect_type == "behind-subject" and green_screen_active) else "foreground"
        for fmt in formats:
            ext = ".mov" if fmt == "mov" else ".webm"
            clip_name = "effect_%02d_%s_%s%s" % (ef.index, ef.effect_type, canvas_name, ext)
            clip_path = overlays_dir / clip_name
            _encode_alpha_clip(ff, clip_path, w, h, fps, clip_frames, fmt)
            overlay_rows.append({
                "file": "overlays/" + clip_name,
                "effect_index": ef.index,
                "effect_type": ef.effect_type,
                "layer": layer_kind,
                "canvas": canvas_name,
                "format": fmt,
                "start": "%.3f" % ef_start,
                "end": "%.3f" % ef.end,
                "width": w,
                "height": h,
            })

    video_noaudio = stage / ("_tmp_%s.mp4" % canvas_name)
    final_mp4 = stage / ("marker_emphasis_%s.mp4" % canvas_name)
    crf = 24 if draft else 19
    preset = "veryfast" if draft else "medium"
    plate_rgb = hex_to_rgb(plate_hex or theme["colors"]["plate"])
    plate_bg = Image.new("RGBA", (w, h), (plate_rgb[0], plate_rgb[1], plate_rgb[2], 255))

    gs_cfg = style_spec["green_screen"]
    fringe_samples: list[float] = []
    if green_screen_active:
        hex_no_hash = "0x" + gs_key_hex.lstrip("#")
        vf_gs = "format=rgba,chromakey=%s:%.2f:%.2f,despill=type=green:mix=%.2f:expand=%.2f" % (
            hex_no_hash, float(gs_cfg["similarity"]), float(gs_cfg["blend"]),
            float(gs_cfg["despill_mix"]), float(gs_cfg["despill_expand"]),
        )
        src_stream = _stream_source_frames(ff, video_path, w, h, fps, vf_extra=vf_gs, pix_fmt="rgba")
    else:
        src_stream = _stream_source_frames(ff, video_path, w, h, fps, vf_extra=None, pix_fmt="rgb24")

    cap_items = art_meta["captions"]
    saved_checks: dict[int, str] = {}
    frame_idx = 0

    with ff.encoder(video_noaudio, w, h, fps, crf=crf, preset=preset) as enc:
        for raw_frame in src_stream:
            t_now = frame_idx / fps
            if green_screen_active:
                fg_subject = Image.frombytes("RGBA", (w, h), raw_frame)
                if frame_idx in (int(fps * 0.5), int(fps * min(duration - 0.2, 2.0))):
                    fringe_samples.append(_measure_green_fringe(fg_subject))
                canvas = plate_bg.copy()
                for ef in effects:
                    if ef.effect_type == "behind-subject":
                        ef_start = max(0.0, ef.start - lead_s)
                        if ef_start <= t_now <= ef.end:
                            ov = render_effect_frame(
                                ef, t_now - ef_start, max(0.4, ef.end - ef_start),
                                w, h, art_meta["effects"][ef.index], layers, theme, style_spec, canvas_name
                            )
                            canvas.alpha_composite(ov)
                canvas.alpha_composite(fg_subject)
            else:
                canvas = Image.frombytes("RGB", (w, h), raw_frame).convert("RGBA")

            active_fullscreen = False
            for ef in effects:
                if ef.effect_type == "behind-subject" and green_screen_active:
                    continue
                ef_start = max(0.0, ef.start - lead_s)
                if ef_start <= t_now <= ef.end:
                    ov = render_effect_frame(
                        ef, t_now - ef_start, max(0.4, ef.end - ef_start),
                        w, h, art_meta["effects"][ef.index], layers, theme, style_spec, canvas_name
                    )
                    canvas.alpha_composite(ov)
                    if ef.effect_type == "marker-sheet" and (t_now - ef_start) >= min(0.55, (ef.end - ef_start) * 0.26):
                        active_fullscreen = True

            if burn_captions and not active_fullscreen:
                for ci in cap_items:
                    if ci["start"] <= t_now <= ci["end"]:
                        cap_img = layers[ci["slot"]]
                        cb = ci["box"]
                        canvas.alpha_composite(cap_img, dest=(cb[0], cb[1]))
                        break

            rgb_out = canvas.convert("RGB")
            for ef_id, target_t in check_targets.items():
                if ef_id not in saved_checks and abs(t_now - target_t) <= (0.6 / fps):
                    ef_obj = next(e for e in effects if e.index == ef_id)
                    still_p = checks_dir / ("effect_%02d_%s_%s_final.png" % (ef_id, ef_obj.effect_type, canvas_name))
                    rgb_out.save(still_p, "PNG")
                    saved_checks[ef_id] = "checks/" + still_p.name

            enc.write(rgb_out.tobytes())
            frame_idx += 1

    if has_audio:
        ff.run([
            "-i", str(video_noaudio), "-i", str(video_path),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
            "-movflags", "+faststart", str(final_mp4),
        ], job="mux_audio")
        video_noaudio.unlink(missing_ok=True)
    else:
        video_noaudio.replace(final_mp4)

    out_probe = ff.probe(final_mp4)
    max_fringe = max(fringe_samples) if fringe_samples else 0.0
    return {
        "canvas": canvas_name,
        "mp4": final_mp4.name,
        "width": out_probe.get("width"),
        "height": out_probe.get("height"),
        "duration": out_probe.get("duration"),
        "has_audio": out_probe.get("has_audio"),
        "frames": frame_idx,
        "overlays": overlay_rows,
        "check_stills": saved_checks,
        "green_screen_active": green_screen_active,
        "green_fringe_ratio": max_fringe,
    }


def write_overlays_csv(path: Path, rows: list[dict[str, Any]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = ["file", "effect_index", "effect_type", "layer", "canvas", "format", "start", "end", "width", "height"]
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return path


def render_plan_preview_stills(
    effects: list[EffectSpec],
    canvas_name: str,
    art_meta: dict[str, Any],
    layers: dict[str, Image.Image],
    theme: dict[str, Any],
    style_spec: dict[str, Any],
    stage: Path,
) -> list[str]:
    """Render static preview PNGs for --plan-only / --no-video runs without needing FFmpeg."""
    cfg = style_spec["canvases"][canvas_name]
    w, h = int(cfg["width"]), int(cfg["height"])
    bg_rgb = hex_to_rgb(theme["colors"]["plate"])
    out_dir = stage / "plan-previews"
    out_dir.mkdir(parents=True, exist_ok=True)
    saved: list[str] = []
    for ef in effects:
        ef_meta = art_meta["effects"][ef.index]
        ef_dur = max(0.8, ef.end - ef.start)
        base = Image.new("RGBA", (w, h), (bg_rgb[0], bg_rgb[1], bg_rgb[2], 255))
        ov = render_effect_frame(ef, ef_dur * 0.72, ef_dur, w, h, ef_meta, layers, theme, style_spec, canvas_name)
        base.alpha_composite(ov)
        p = out_dir / ("plan_%02d_%s_%s.png" % (ef.index, ef.effect_type, canvas_name))
        base.convert("RGB").save(p, "PNG")
        saved.append("plan-previews/" + p.name)
    return saved


def write_plan_preview_html(
    path: Path,
    effects: list[EffectSpec],
    plan_previews: dict[str, list[str]],
    theme: dict[str, Any],
    lang: str,
) -> Path:
    """Write a standalone offline HTML preview page for --plan-only / --no-video mode."""
    colors = theme["colors"]
    cards: list[str] = []
    for cname, imgs in plan_previews.items():
        for rel_img in imgs:
            cards.append(
                '<figure class="card"><img src="%s" alt="%s"/>'
                '<figcaption>%s · %s</figcaption></figure>'
                % (html_lib.escape(rel_img), html_lib.escape(Path(rel_img).name), html_lib.escape(cname), html_lib.escape(Path(rel_img).name))
            )
    rows = []
    for ef in effects:
        rows.append(
            "<tr><td>%d</td><td><code>%s</code></td><td>%.2fs – %.2fs</td><td>%s</td></tr>"
            % (ef.index, html_lib.escape(ef.effect_type), ef.start, ef.end, html_lib.escape(ef.text or ef.value or ef.left_text))
        )
    doc = """<!doctype html>
<html lang="%s">
<head>
<meta charset="utf-8"/>
<title>Marker Sketch Emphasis Plan Preview</title>
<style>
body { font-family: sans-serif; background: %s; color: %s; margin: 28px; }
h1 { margin-bottom: 8px; }
p.meta { color: %s; margin-bottom: 20px; }
table { border-collapse: collapse; width: 100%%; max-width: 960px; margin-bottom: 24px; background: #fff; }
th, td { border: 2px solid %s; padding: 8px 12px; text-align: left; }
th { background: %s; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 18px; }
.card { border: 3px solid %s; border-radius: 12px; padding: 10px; background: #fff; margin: 0; }
.card img { width: 100%%; height: auto; display: block; border-radius: 6px; }
.card figcaption { margin-top: 8px; font-size: 13px; }
</style>
</head>
<body>
<h1>Marker Sketch Emphasis — Offline Plan Preview</h1>
<p class="meta">Palette: %s (seed %s) · Language: %s · Storyboard: storyboard.md · Audit: timeline-report.md</p>
<table>
<thead><tr><th>#</th><th>Effect</th><th>Window</th><th>Content</th></tr></thead>
<tbody>%s</tbody>
</table>
<div class="grid">%s</div>
</body>
</html>
""" % (
        html_lib.escape(lang),
        colors["paper"], colors["ink"], colors["muted"],
        colors["ink"], colors["marker"], colors["ink"],
        html_lib.escape(theme["palette_id"]), html_lib.escape(str(theme["seed"])), html_lib.escape(lang),
        "".join(rows), "".join(cards),
    )
    path.write_text(doc, encoding="utf-8")
    return path
