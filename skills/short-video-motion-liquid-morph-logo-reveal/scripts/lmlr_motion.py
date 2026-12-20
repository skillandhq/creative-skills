"""30 fps analytical Liquid Morph (metaball scalar-field) motion engine and single-pass FFmpeg multi-output encoder."""

from __future__ import annotations

import hashlib
import json
import math
import subprocess
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import lmlr_styles as styles

FPS = 30
BITEXACT = ["-fflags", "+bitexact", "-flags:v", "+bitexact"]


# ---------- easing curves ----------

def clamp01(x: float) -> float:
    return 0.0 if x <= 0.0 else (1.0 if x >= 1.0 else x)


def smoothstep(t: float) -> float:
    t = clamp01(t)
    return t * t * (3.0 - 2.0 * t)


def ease_out_cubic(t: float) -> float:
    t = clamp01(t)
    u = 1.0 - t
    return 1.0 - u * u * u


def ease_in_out_cubic(t: float) -> float:
    t = clamp01(t)
    return 4.0 * t * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def ease_out_expo(t: float) -> float:
    t = clamp01(t)
    return 1.0 if t >= 1.0 else 1.0 - pow(2.0, -10.0 * t)


def ease_in_cubic(t: float) -> float:
    t = clamp01(t)
    return t * t * t


def ease_out_back(t: float, s: float = 1.2) -> float:
    t = clamp01(t)
    u = t - 1.0
    return 1.0 + (s + 1.0) * (u ** 3) + s * (u ** 2)


def seg(t: float, start: float, end: float) -> float:
    if end <= start:
        return 1.0 if t >= end else 0.0
    return clamp01((t - start) / (end - start))


# ---------- alpha & compositing helpers ----------

def bleed_alpha(frame: Image.Image) -> Image.Image:
    """Spread shape edge RGB into neighboring alpha=0 pixels so 4:2:0 VP9 alpha has zero dark halo."""
    box = frame.getchannel("A").getbbox()
    if box is None:
        return frame
    x0 = max(0, box[0] - 4)
    y0 = max(0, box[1] - 4)
    x1 = min(frame.width, box[2] + 4)
    y1 = min(frame.height, box[3] + 4)
    crop = frame.crop((x0, y0, x1, y1))
    spread = crop.convert("RGBa").filter(ImageFilter.BoxBlur(2)).convert("RGBA")
    alpha = crop.getchannel("A")
    filled = Image.composite(crop, spread, alpha.point(lambda v: 255 if v else 0))
    filled.putalpha(alpha)
    out = frame.copy()
    out.paste(filled, (x0, y0))
    return out


def scale_alpha(im: Image.Image, factor: float) -> Image.Image:
    if factor >= 0.999:
        return im
    if factor <= 0.001:
        return Image.new("RGBA", im.size, (0, 0, 0, 0))
    out = im.copy()
    a = out.getchannel("A").point(lambda v: int(round(v * factor)))
    out.putalpha(a)
    return out


def paste_alpha(canvas: Image.Image, layer: Image.Image, x: int, y: int) -> None:
    """Fast bounded alpha composite onto canvas at (x, y)."""
    cw, ch = canvas.size
    lw, lh = layer.size
    sx0 = max(0, -x)
    sy0 = max(0, -y)
    dx0 = max(0, x)
    dy0 = max(0, y)
    w = min(lw - sx0, cw - dx0)
    h = min(lh - sy0, ch - dy0)
    if w <= 0 or h <= 0:
        return
    sub = layer if (sx0 == 0 and sy0 == 0 and w == lw and h == lh) else layer.crop((sx0, sy0, sx0 + w, sy0 + h))
    canvas.alpha_composite(sub, dest=(dx0, dy0))


# ---------- Metaball scalar-field liquid shader ----------

def _build_gaussian_kernel(size: int = 96, peak: int = 215) -> Image.Image:
    """Pre-compute a smooth isotropic metaball potential kernel."""
    im = Image.new("L", (size, size), 0)
    px = im.load()
    half = (size - 1) / 2.0
    for y in range(size):
        dy = (y - half) / half
        for x in range(size):
            dx = (x - half) / half
            r2 = dx * dx + dy * dy
            if r2 < 1.0:
                # Smooth compactly supported kernel so edge goes cleanly to 0
                val = ((1.0 - r2) ** 2.4) * peak
                px[x, y] = max(0, min(255, int(round(val))))
    return im


def _build_gradient_texture(
    size: tuple[int, int],
    c1: tuple[int, int, int],
    c2: tuple[int, int, int],
    rim_rgb: tuple[int, int, int],
    seed: int,
) -> Image.Image:
    """Pre-compute a rich two-tone diagonal liquid color texture with a soft highlight sheen."""
    w, h = size
    low_w, low_h = 96, max(48, int(round(96 * h / max(1, w))))
    im = Image.new("RGB", (low_w, low_h))
    px = im.load()
    phase = (seed % 11) * 0.28
    ca = math.cos(0.65 + phase * 0.15)
    sa = math.sin(0.65 + phase * 0.15)
    for y in range(low_h):
        ny = (y / max(1, low_h - 1)) - 0.5
        for x in range(low_w):
            nx = (x / max(1, low_w - 1)) - 0.5
            t = clamp01(0.5 + (nx * ca + ny * sa) * 1.15)
            # Blend primary -> secondary liquid hue
            base = styles.blend_rgb(c1, c2, smoothstep(t))
            # Subtle upper-left specular liquid sheen
            d_spec = math.hypot(nx + 0.22, ny + 0.24)
            sheen = max(0.0, 1.0 - d_spec * 1.6) ** 2.2 * 0.22
            px[x, y] = styles.blend_rgb(base, rim_rgb, sheen)
    return im.resize((w, h), Image.Resampling.BICUBIC)


def _make_radial_halo(size: int, c1: tuple[int, int, int], c2: tuple[int, int, int], max_alpha: int) -> Image.Image:
    """Pre-compute a soft dual-tone ambient liquid glow behind the unveiled mark."""
    low = 96
    im = Image.new("RGBA", (low, low), (0, 0, 0, 0))
    px = im.load()
    half = (low - 1) / 2.0
    for yy in range(low):
        dy = (yy - half) / half
        for xx in range(low):
            dx = (xx - half) / half
            r = math.hypot(dx, dy)
            if r < 1.0:
                mix = clamp01(0.5 + 0.5 * (dx * 0.7 - dy * 0.7))
                rgb = styles.blend_rgb(c1, c2, mix)
                val = ((1.0 - r * r) ** 2.1) * max_alpha
                px[xx, yy] = (rgb[0], rgb[1], rgb[2], int(round(val)))
    return im.resize((size, size), Image.Resampling.BICUBIC)


def _make_soft_iris_mask(size: tuple[int, int], progress: float) -> Image.Image:
    """Create a soft-edged circular liquid reveal mask that opens outward from center."""
    w, h = size
    low_w = 96
    low_h = max(32, int(round(96 * h / max(1, w))))
    im = Image.new("L", (low_w, low_h), 0)
    px = im.load()
    cx = (low_w - 1) / 2.0
    cy = (low_h - 1) / 2.0
    max_r = math.hypot(cx, cy) + 2.0
    cur_r = progress * max_r * 1.18
    feather = max(6.0, max_r * 0.22)
    for y in range(low_h):
        dy = y - cy
        for x in range(low_w):
            dx = x - cx
            dist = math.hypot(dx, dy)
            v = clamp01((cur_r - dist) / feather)
            px[x, y] = int(round(smoothstep(v) * 255))
    return im.resize((w, h), Image.Resampling.BILINEAR)


def _build_luts(max_body_alpha: int, theme_name: str) -> tuple[list[int], list[int], list[int]]:
    """Pre-compute 256-entry LUTs for metaball body alpha, glass specular rim, and caustic inner glow."""
    body_lut: list[int] = []
    rim_lut: list[int] = []
    core_lut: list[int] = []
    rim_peak = 185 if theme_name == "dark" else 205
    core_peak = 78 if theme_name == "dark" else 64
    for v in range(256):
        # Smooth anti-aliased isosurface around potential = 114..136
        bt = smoothstep((v - 108.0) / 26.0)
        body_lut.append(int(round(bt * max_body_alpha)))

        # Narrow glass refraction rim hugging the isosurface contour
        if 108 <= v <= 160:
            rt = math.sin(clamp01((v - 108.0) / 52.0) * math.pi) ** 1.3
            rim_lut.append(int(round(rt * rim_peak)))
        else:
            rim_lut.append(0)

        # Luminous core highlight in deepest fused regions
        ct = smoothstep((v - 168.0) / 78.0)
        core_lut.append(int(round(ct * core_peak)))
    return body_lut, rim_lut, core_lut


# ---------- Liquid Morph Animator ----------

class LiquidMorphAnimator:
    """Deterministic 30 fps Liquid Morph frame compositor for one (ratio, theme)."""

    def __init__(
        self,
        style: dict[str, Any],
        palette: dict[str, Any],
        canvas_key: str,
        theme_name: str,
        duration_sec: float,
        ending_mode: str,
        logo_rgba: Image.Image,
        placement: dict[str, Any],
        sprites: dict[str, Image.Image],
        seed: int = 0,
    ):
        self.style = style
        self.palette = palette
        self.canvas_key = canvas_key
        self.theme_name = theme_name
        self.cfg = styles.CANVASES[canvas_key]
        self.w = int(self.cfg["width"])
        self.h = int(self.cfg["height"])
        self.duration = float(duration_sec)
        self.total_frames = max(90, int(round(self.duration * FPS)))
        self.ending_mode = ending_mode  # "exit" or "hold"
        self.seed = seed

        tw, th = placement["target_size"]
        self.logo_w, self.logo_h = tw, th
        self.logo_base = logo_rgba.convert("RGBA").resize((tw, th), Image.Resampling.LANCZOS)
        self.cx, self.cy = placement["center"]
        self.clear_space = int(placement["clear_space_px"])
        self.sprites = sprites

        # Vertical lockup stack: logo -> liquid pill rule -> brand_name -> tagline -> url
        self.logo_top = self.cy - th // 2
        self.logo_bottom = self.logo_top + th

        plate = sprites.get("plate")
        self.plate = plate
        plate_extra_bottom = ((plate.height - th) // 2) if plate is not None else 0

        gap_rule = max(26, int(round(self.clear_space * 0.95)))
        self.rule_y = self.logo_bottom + plate_extra_bottom + gap_rule
        cursor_y = self.rule_y + 36

        def tight_vbounds(im: Image.Image) -> tuple[int, int]:
            box = im.getchannel("A").point(lambda v: 255 if v >= 16 else 0).getbbox()
            return (box[1], box[3]) if box else (0, im.height)

        self.positions: dict[str, tuple[int, int]] = {}
        if "brand" in sprites:
            im = sprites["brand"]
            top_px, bot_px = tight_vbounds(im)
            self.positions["brand"] = (self.cx - im.width // 2, cursor_y - top_px)
            cursor_y += (bot_px - top_px) + 26
        if "tagline" in sprites:
            im = sprites["tagline"]
            top_px, bot_px = tight_vbounds(im)
            self.positions["tagline"] = (self.cx - im.width // 2, cursor_y - top_px)
            cursor_y += (bot_px - top_px) + 26
        if "url" in sprites:
            im = sprites["url"]
            top_px, bot_px = tight_vbounds(im)
            safe_b = int(self.cfg["safe"][2])
            url_y = min(cursor_y + 4 - top_px, self.h - safe_b - bot_px)
            self.positions["url"] = (self.cx - im.width // 2, url_y)

        # Recenter entire lockup vertically if text pushed it low, strictly inside safe bounds
        safe_t, safe_r, safe_b, safe_l = self.cfg["safe"]
        top_bound = self.logo_top - plate_extra_bottom
        bottom_bound = cursor_y
        if "url" in self.positions:
            bottom_bound = max(bottom_bound, self.positions["url"][1] + sprites["url"].height)
        avail_top = safe_t + 16
        avail_bot = self.h - safe_b - 16
        if bottom_bound > avail_bot:
            shift = min(top_bound - avail_top, bottom_bound - avail_bot)
            if shift > 0:
                self.cy -= shift
                self.logo_top -= shift
                self.logo_bottom -= shift
                self.rule_y -= shift
                for k, (px, py) in list(self.positions.items()):
                    self.positions[k] = (px, py - shift)

        self.accent_rgb = styles.hex_to_rgb(palette["accent"])
        self.secondary_rgb = styles.hex_to_rgb(palette["accent_secondary"])
        self.rim_rgb = styles.hex_to_rgb(palette["rim_tint"])
        self.ink_rgb = styles.hex_to_rgb(palette["ink"])

        # Metaball simulation grid (1/2 canvas scale for vector-smooth anti-aliased liquid curves)
        self.field_scale = 2
        self.fw = max(240, self.w // self.field_scale)
        self.fh = max(240, self.h // self.field_scale)
        self.fcx = self.cx / self.field_scale
        self.fcy = self.cy / self.field_scale
        self.base_kernel = _build_gaussian_kernel(128, peak=215)
        self._kernel_cache: dict[tuple[int, int], Image.Image] = {}

        self.grad_tex = _build_gradient_texture(
            (self.fw, self.fh), self.accent_rgb, self.secondary_rgb, self.rim_rgb, seed
        )
        self.rim_solid = Image.new("RGB", (self.fw, self.fh), self.rim_rgb)
        self.core_solid = Image.new(
            "RGB",
            (self.fw, self.fh),
            styles.blend_rgb(self.rim_rgb, self.secondary_rgb, 0.25),
        )
        max_body_alpha = int(round(255 * float(palette.get("blob_opacity", 0.90))))
        self.body_lut, self.rim_lut, self.core_lut = _build_luts(max_body_alpha, theme_name)

        # Deterministic droplet specs driven by seed
        n_drops = int(style["motion"].get("droplet_count", 6))
        seed_angle = ((seed * 37) % 360) * math.pi / 180.0
        self.droplets: list[dict[str, float]] = []
        base_r = max(tw, th) * 0.44 / self.field_scale
        orbit_r = min(self.fw, self.fh) * 0.34
        for idx in range(n_drops):
            ang = seed_angle + (idx * (2.0 * math.pi / n_drops)) + (0.14 if idx % 2 else -0.10)
            size_mult = 0.72 + 0.34 * ((idx * 3 + seed) % 4) / 3.0
            stagger_in = (idx % 3) * 0.028
            self.droplets.append({
                "angle": ang,
                "orbit_r": orbit_r * (0.86 + 0.24 * (idx % 2)),
                "radius": max(24.0, base_r * size_mult),
                "stagger": stagger_in,
                "spin": 0.95 if idx % 2 == 0 else -0.82,
            })

        # 3 gentle orbital micro-droplets confined strictly to the upper & lateral flanks (never entering text/rule area)
        self.micro_droplets: list[dict[str, float]] = []
        plate_extra_x = ((plate.width - tw) // 2) if plate is not None else 0
        plate_extra_y = ((plate.height - th) // 2) if plate is not None else 0
        safe_ring_x = (tw * 0.5 + plate_extra_x + self.clear_space + 68) / self.field_scale
        safe_ring_y = (th * 0.5 + plate_extra_y + self.clear_space + 56) / self.field_scale
        # Keep angles in upper-left (-158 deg), upper-right (-28 deg), and right-flank (-8 deg) arcs
        base_arcs = (-2.72, -1.92, -0.34)
        seed_jitter = (((seed % 11) - 5) * 0.035)
        for idx, base_ang in enumerate(base_arcs):
            self.micro_droplets.append({
                "base_angle": base_ang + seed_jitter,
                "arc_amp": 0.16 + 0.04 * (idx % 2),
                "rx": safe_ring_x * (1.06 + 0.10 * (idx % 2)),
                "ry": safe_ring_y * (1.04 + 0.10 * ((idx + 1) % 2)),
                "radius": max(15.0, min(self.fw, self.fh) * (0.040 + 0.008 * (idx % 2))),
                "phase": idx * 2.05 + (seed % 7) * 0.3,
            })

        # Soft ambient dual-tone halo for P2-P3
        halo_size = int(round(max(tw, th) * 2.15))
        self.halo = _make_radial_halo(
            halo_size, self.accent_rgb, self.secondary_rgb, 68 if theme_name == "dark" else 46
        )

        # Pre-rendered rounded liquid-pill rule gradient bar
        rule_w = int(self.cfg["rule_w"])
        rule_h = 8
        self.rule_bar = _build_gradient_texture(
            (rule_w, rule_h), self.accent_rgb, self.secondary_rgb, self.rim_rgb, seed + 3
        ).convert("RGBA")
        mask_bar = Image.new("L", (rule_w, rule_h), 0)
        ImageDraw.Draw(mask_bar).rounded_rectangle((0, 0, rule_w - 1, rule_h - 1), radius=4, fill=255)
        self.rule_bar.putalpha(mask_bar)

        self.hold_frame_index = min(self.total_frames - 2, int(round(self.total_frames * 0.64)))

    def _get_kernel(self, radius_px: int, strength: float) -> Image.Image:
        r = max(8, min(280, radius_px))
        s_bucket = max(1, min(32, int(round(strength * 32))))
        key = (r, s_bucket)
        im = self._kernel_cache.get(key)
        if im is None:
            diam = r * 2
            scaled = self.base_kernel.resize((diam, diam), Image.Resampling.BILINEAR)
            if s_bucket < 32:
                fac = s_bucket / 32.0
                scaled = scaled.point(lambda v: int(round(v * fac)))
            self._kernel_cache[key] = scaled
            im = scaled
        return im

    def _stamp_potential(self, field: Image.Image, cx: float, cy: float, radius: float, strength: float) -> None:
        if radius < 4.0 or strength <= 0.03:
            return
        k = self._get_kernel(int(round(radius)), clamp01(strength))
        kw, kh = k.size
        x0 = int(round(cx - kw / 2.0))
        y0 = int(round(cy - kh / 2.0))
        # Compute intersection with field
        sx0 = max(0, -x0)
        sy0 = max(0, -y0)
        dx0 = max(0, x0)
        dy0 = max(0, y0)
        w = min(kw - sx0, self.fw - dx0)
        h = min(kh - sy0, self.fh - dy0)
        if w <= 0 or h <= 0:
            return
        sub_k = k if (sx0 == 0 and sy0 == 0 and w == kw and h == kh) else k.crop((sx0, sy0, sx0 + w, sy0 + h))
        dst_crop = field.crop((dx0, dy0, dx0 + w, dy0 + h))
        summed = ImageChops.add(dst_crop, sub_k)
        field.paste(summed, (dx0, dy0))

    def _render_metaball_layer(self, u: float, global_alpha: float, exit_lift: int) -> Image.Image | None:
        """Render the liquid metaball color-block field at 1/4 scale and upscale cleanly."""
        field = Image.new("L", (self.fw, self.fh), 0)
        fcx = self.fcx
        fcy = self.fcy + (exit_lift / self.field_scale)
        any_stamped = False

        # --- P1 -> P2: Converging droplets fuse into central liquid cushion, then morph open ---
        if u < 0.56:
            # Cushion bloom peaks around u=0.27 then disperses smoothly as logo unveils
            morph_in = seg(u, 0.01, 0.27)
            morph_out = seg(u, 0.28, 0.52)
            cushion_strength = smoothstep(seg(u, 0.14, 0.26)) * (1.0 - ease_in_out_cubic(morph_out))
            base_cushion_r = max(self.logo_w, self.logo_h) * 0.44 / self.field_scale

            for d in self.droplets:
                dt = seg(u, 0.01 + d["stagger"], 0.30 + d["stagger"] * 0.5)
                if dt <= 0.005:
                    continue
                e = ease_in_out_cubic(dt)
                # Spiral inward to center, then fling gently outward & fade as cushion opens
                out_e = ease_out_cubic(morph_out)
                dist = d["orbit_r"] * (1.0 - e) + out_e * (d["orbit_r"] * 0.88)
                ang = d["angle"] + (1.0 - e) * d["spin"] * 0.95 + out_e * d["spin"] * 0.55
                px = fcx + math.cos(ang) * dist
                py = fcy + math.sin(ang) * dist
                fade_in = smoothstep(seg(u, 0.01 + d["stagger"], 0.10 + d["stagger"]))
                fade_out = 1.0 - smoothstep(seg(u, 0.32, 0.52))
                rad = d["radius"] * (0.45 + 0.65 * fade_in) * (1.0 - 0.58 * out_e)
                str_val = fade_in * fade_out
                if str_val > 0.04:
                    self._stamp_potential(field, px, py, rad, str_val)
                    any_stamped = True

            # Central organic morph cushion (asymmetric tri-lobe silhouette so fusion looks fluid, never a stiff circle)
            if cushion_strength > 0.04:
                breath = 1.0 + 0.09 * math.sin(morph_in * math.pi * 2.0)
                exp_r = base_cushion_r * (0.76 + 0.44 * ease_out_back(seg(u, 0.14, 0.30), s=0.9)) * breath
                ang_rot = u * math.pi * 2.4 + (self.seed % 7) * 0.5
                lobe_d = exp_r * 0.28
                self._stamp_potential(
                    field, fcx + math.cos(ang_rot) * lobe_d, fcy + math.sin(ang_rot) * lobe_d,
                    exp_r * 0.88, cushion_strength * 0.86,
                )
                self._stamp_potential(
                    field, fcx + math.cos(ang_rot + 2.1) * lobe_d * 0.92, fcy + math.sin(ang_rot + 2.1) * lobe_d * 0.92,
                    exp_r * 0.84, cushion_strength * 0.82,
                )
                self._stamp_potential(
                    field, fcx + math.cos(ang_rot + 4.2) * lobe_d * 0.85, fcy + math.sin(ang_rot + 4.2) * lobe_d * 0.85,
                    exp_r * 0.78, cushion_strength * 0.78,
                )
                any_stamped = True

        # --- P2.5 -> P4: Subtle orbital micro-droplets strictly in upper/lateral flanks (never near typography) ---
        micro_in = smoothstep(seg(u, 0.36, 0.52))
        if micro_in > 0.02:
            pull_in = ease_in_cubic(seg(u, 0.83, 0.99)) if self.ending_mode == "exit" else 0.0
            max_micro_y = (self.rule_y - 44 + exit_lift) / self.field_scale
            for idx, md in enumerate(self.micro_droplets):
                ang = md["base_angle"] + md["arc_amp"] * math.sin(u * math.pi * 2.6 + md["phase"])
                rx = md["rx"] * (1.0 - 0.36 * pull_in)
                ry = md["ry"] * (1.0 - 0.36 * pull_in)
                mx = fcx + math.cos(ang) * rx
                my = min(max_micro_y, fcy + math.sin(ang) * ry)
                kiss = 0.60 + 0.40 * math.sin(u * math.pi * 5.0 + md["phase"])
                mr = md["radius"] * (0.65 + 0.35 * micro_in) * (1.0 - 0.55 * pull_in)
                str_m = micro_in * (1.0 - pull_in) * 0.84
                self._stamp_potential(field, mx, my, mr, str_m)
                self._stamp_potential(
                    field,
                    mx + math.cos(ang + 1.05) * mr * 0.66 * kiss,
                    min(max_micro_y, my + math.sin(ang + 1.05) * mr * 0.66 * kiss),
                    mr * 0.60,
                    str_m * 0.76,
                )
                any_stamped = True

        if not any_stamped:
            return None

        body_alpha = field.point(self.body_lut)
        if body_alpha.getextrema()[1] < 3:
            return None

        # Composite gradient body + specular glass rim + inner caustic glow at 1/4 resolution
        blob_rgba = self.grad_tex.copy()
        blob_rgba.putalpha(body_alpha)
        blob_rgba = blob_rgba.convert("RGBA")

        rim_alpha = field.point(self.rim_lut)
        if rim_alpha.getextrema()[1] > 4:
            rim_layer = self.rim_solid.copy()
            rim_layer.putalpha(rim_alpha)
            blob_rgba = Image.alpha_composite(blob_rgba, rim_layer.convert("RGBA"))

        core_alpha = field.point(self.core_lut)
        if core_alpha.getextrema()[1] > 4:
            core_layer = self.core_solid.copy()
            core_layer.putalpha(core_alpha)
            blob_rgba = Image.alpha_composite(blob_rgba, core_layer.convert("RGBA"))

        if global_alpha < 0.995:
            blob_rgba = scale_alpha(blob_rgba, global_alpha)

        return blob_rgba.resize((self.w, self.h), Image.Resampling.BICUBIC)

    def _uniform_scaled_logo(self, scale: float) -> Image.Image:
        if abs(scale - 1.0) < 0.002:
            return self.logo_base
        nw = max(4, int(round(self.logo_w * scale)))
        nh = max(4, int(round(self.logo_h * scale)))
        return self.logo_base.resize((nw, nh), Image.Resampling.LANCZOS)

    def render_overlay_frame(self, frame_idx: int) -> Image.Image:
        """Render frame `frame_idx` onto a pure transparent RGBA canvas."""
        canvas = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        if frame_idx == 0:
            return canvas
        if self.ending_mode == "exit" and frame_idx == self.total_frames - 1:
            return canvas

        u = frame_idx / max(1, self.total_frames - 1)
        if self.ending_mode == "exit":
            out_p = seg(u, 0.83, 0.99)
            global_alpha = 1.0 - ease_in_cubic(out_p)
            exit_lift = -int(round(18 * ease_in_cubic(out_p)))
        else:
            out_p = 0.0
            global_alpha = 1.0
            exit_lift = 0

        if global_alpha <= 0.004:
            return canvas

        # 1. Soft dual-tone liquid ambient halo behind logo
        halo_in = smoothstep(seg(u, 0.14, 0.42))
        if halo_in > 0.02:
            shimmer = 0.88 + 0.12 * math.sin(u * math.pi * 3.0)
            h_im = scale_alpha(self.halo, halo_in * shimmer * global_alpha)
            paste_alpha(canvas, h_im, self.cx - h_im.width // 2, self.cy - h_im.height // 2 + exit_lift)

        # 2. Contrast backing cushion plate (only if multicolor mark had < 3.0:1 contrast)
        if self.plate is not None:
            p_in = ease_out_back(seg(u, 0.22, 0.44), s=0.8)
            if p_in > 0.01:
                p_scale = 0.86 + 0.14 * min(1.02, p_in)
                if 0.48 <= u <= 0.82:
                    p_scale = 1.0
                pw = max(16, int(round(self.plate.width * p_scale)))
                ph = max(16, int(round(self.plate.height * p_scale)))
                pl = self.plate if abs(p_scale - 1.0) < 0.003 else self.plate.resize((pw, ph), Image.Resampling.LANCZOS)
                pl = scale_alpha(pl, clamp01(seg(u, 0.22, 0.38)) * global_alpha)
                paste_alpha(canvas, pl, self.cx - pl.width // 2, self.cy - pl.height // 2 + exit_lift)

        # 3. User Logo — strictly uniform scaling (sx == sy), soft liquid iris unveil, zero distortion on hold
        l_t = seg(u, 0.22, 0.46)
        if l_t > 0.005:
            e = ease_out_back(l_t, s=1.05)
            sc = 0.84 + 0.16 * e
            if u >= 0.47:
                sc = 1.0  # rock-solid exact aspect ratio lock throughout hold & exit
            l_im = self._uniform_scaled_logo(sc)
            op = clamp01(smoothstep(seg(u, 0.22, 0.38))) * global_alpha
            if l_t < 0.90:
                iris = _make_soft_iris_mask(l_im.size, ease_out_cubic(l_t))
                a_orig = l_im.getchannel("A")
                combined_a = ImageChops.multiply(a_orig, iris)
                if op < 0.995:
                    combined_a = combined_a.point(lambda v: int(round(v * op)))
                l_masked = l_im.copy()
                l_masked.putalpha(combined_a)
                paste_alpha(canvas, l_masked, self.cx - l_im.width // 2, self.cy - l_im.height // 2 + exit_lift)
            else:
                paste_alpha(canvas, scale_alpha(l_im, op), self.cx - l_im.width // 2, self.cy - l_im.height // 2 + exit_lift)

        # 4. Metaball Liquid Morph foreground/orbital layer (wraps P1-P2 transition & P3 micro-droplets)
        meta_layer = self._render_metaball_layer(u, global_alpha, exit_lift)
        if meta_layer is not None:
            canvas = Image.alpha_composite(canvas, meta_layer)

        # 5. Rounded Liquid Pill divider rule with satellite drop beads & traveling glass glint
        if self.style["motion"].get("pill_rule") and self.positions:
            r_t = ease_out_back(seg(u, 0.28, 0.50), s=0.75)
            if r_t > 0.02:
                bar_w = max(12, int(round(self.rule_bar.width * clamp01(r_t))))
                bar_h = self.rule_bar.height
                ry = self.rule_y + exit_lift
                scaled_bar = self.rule_bar.resize((bar_w, bar_h), Image.Resampling.LANCZOS)
                ra = clamp01(seg(u, 0.28, 0.42)) * global_alpha
                paste_alpha(canvas, scale_alpha(scaled_bar, ra), self.cx - bar_w // 2, ry)

                draw = ImageDraw.Draw(canvas)
                bead_a = int(round(220 * ra))
                # Two tiny rounded liquid satellite drops flanking the pill rule
                off = bar_w // 2 + 12
                draw.ellipse(
                    (self.cx - off - 4, ry + 1, self.cx - off + 3, ry + bar_h - 1),
                    fill=(self.accent_rgb[0], self.accent_rgb[1], self.accent_rgb[2], bead_a),
                )
                draw.ellipse(
                    (self.cx + off - 3, ry + 1, self.cx + off + 4, ry + bar_h - 1),
                    fill=(self.secondary_rgb[0], self.secondary_rgb[1], self.secondary_rgb[2], bead_a),
                )

                # Soft liquid glint bead gliding across the pill during P3 brand hold
                if 0.48 <= u <= 0.82:
                    gp = seg(u, 0.50, 0.80)
                    gx = int(round((self.cx - bar_w / 2.0 + 8) + gp * max(4, bar_w - 16)))
                    ga = int(round(235 * math.sin(gp * math.pi) * global_alpha))
                    draw.rounded_rectangle(
                        (gx - 10, ry + 1, gx + 10, ry + bar_h - 1),
                        radius=3,
                        fill=(255, 255, 255, ga),
                    )

        # 6. Staggered rounded typography lockup (brand_name -> tagline -> url pill)
        stagger = (("brand", 0.30, 0.50), ("tagline", 0.37, 0.56), ("url", 0.43, 0.60))
        for key, s0, s1 in stagger:
            if key not in self.positions:
                continue
            kt = seg(u, s0, s1)
            if kt <= 0.005:
                continue
            ke = ease_out_cubic(kt)
            dy = int(round((1.0 - ke) * 22)) + exit_lift
            px, py = self.positions[key]
            im = scale_alpha(self.sprites[key], ke * global_alpha)
            paste_alpha(canvas, im, px, py + dy)

        return canvas


# ---------- FFmpeg multi-output encoder & verification ----------

class MultiEncoder:
    """Pipes RGBA overlay frames once to encode opaque MP4 + VP9 Alpha WebM + optional ProRes 4444 MOV."""

    def __init__(
        self,
        ffmpeg: str,
        size: tuple[int, int],
        outputs: dict[str, Path],
        background: Path | None = None,
        pids: list[int] | None = None,
        log: Path | None = None,
    ):
        w, h = size
        cmd = [
            ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "%dx%d" % (w, h),
            "-r", str(FPS), "-i", "pipe:0",
        ]
        alpha_keys = [k for k in ("webm", "mov", "png") if k in outputs]
        branches = len(alpha_keys) + (1 if "mp4" in outputs else 0)
        graph: list[str] = []
        labels = ["v%d" % i for i in range(branches)]
        if branches > 1:
            graph.append("[0:v]split=%d%s" % (branches, "".join("[%s]" % lb for lb in labels)))
        else:
            graph.append("[0:v]null[%s]" % labels[0])

        maps: list[tuple[str, str]] = []
        idx = 0
        if "mp4" in outputs:
            if background is None:
                raise ValueError("Opaque MP4 requires a stage background image.")
            cmd += ["-framerate", str(FPS), "-loop", "1", "-i", str(background)]
            graph.append("[1:v]format=rgba[bg]")
            graph.append(
                "[bg][%s]overlay=shortest=1:format=auto,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[mp4]"
                % labels[idx]
            )
            maps.append(("mp4", "[mp4]"))
            idx += 1
        for k in alpha_keys:
            maps.append((k, "[%s]" % labels[idx]))
            idx += 1

        cmd += ["-filter_complex", ";".join(graph)]
        for k, lb in maps:
            cmd += ["-map", lb, "-an"]
            if k == "mp4":
                cmd += [
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                    "-pix_fmt", "yuv420p", "-profile:v", "high",
                    "-colorspace", "bt709", "-color_primaries", "bt709",
                    "-color_trc", "bt709", "-color_range", "tv",
                    "-movflags", "+faststart", str(outputs["mp4"]),
                ]
            elif k == "webm":
                cmd += [
                    "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p",
                    "-b:v", "0", "-crf", "16", "-auto-alt-ref", "0",
                    "-deadline", "good", "-cpu-used", "3", "-row-mt", "1",
                    *BITEXACT, str(outputs["webm"]),
                ]
            elif k == "mov":
                cmd += [
                    "-c:v", "prores_ks", "-profile:v", "4",
                    "-pix_fmt", "yuva444p10le", "-vendor", "apl0",
                    *BITEXACT, str(outputs["mov"]),
                ]
            elif k == "png":
                cmd += ["-c:v", "png", "-pix_fmt", "rgba", "-start_number", "1", str(outputs["png"])]

        self.cmd = cmd
        self._stderr = log.open("ab") if log else subprocess.DEVNULL
        self.process = subprocess.Popen(
            cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=self._stderr
        )
        if pids is not None:
            pids.append(self.process.pid)

    def write(self, frame: Image.Image) -> None:
        assert self.process.stdin is not None
        self.process.stdin.write(bleed_alpha(frame).tobytes())

    def close(self) -> int:
        try:
            if self.process.stdin:
                self.process.stdin.close()
        except OSError:
            pass
        code = self.process.wait(timeout=300)
        if self._stderr not in (subprocess.DEVNULL, None):
            self._stderr.close()
        return code


def probe_video(ffprobe: str | None, path: Path) -> dict[str, Any]:
    if not ffprobe or not path.is_file():
        return {}
    try:
        done = subprocess.run(
            [
                ffprobe, "-v", "error", "-show_entries",
                "format=duration:stream=codec_type,codec_name,pix_fmt,width,height,r_frame_rate,nb_frames:stream_tags=alpha_mode",
                "-of", "json", str(path),
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=60,
            check=False,
        )
        data = json.loads(done.stdout.decode("utf-8", "replace") or "{}")
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return {}
    streams = data.get("streams") or []
    vid = next((s for s in streams if s.get("codec_type") == "video"), {})
    return {
        "duration": round(float((data.get("format") or {}).get("duration") or 0), 3),
        "codec": vid.get("codec_name"),
        "pix_fmt": vid.get("pix_fmt"),
        "width": vid.get("width"),
        "height": vid.get("height"),
        "alpha_mode": (vid.get("tags") or {}).get("alpha_mode"),
        "audio_streams": sum(1 for s in streams if s.get("codec_type") == "audio"),
        "bytes": path.stat().st_size,
    }


def decode_alpha_frame(ffmpeg: str, path: Path, frame_index: int, out_png: Path) -> Image.Image | None:
    cmd = [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y"]
    if path.suffix.lower() == ".webm":
        cmd += ["-c:v", "libvpx-vp9"]
    cmd += ["-i", str(path), "-vf", "select=eq(n\\,%d)" % frame_index, "-frames:v", "1", "-pix_fmt", "rgba", str(out_png)]
    try:
        subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if not out_png.is_file():
        return None
    with Image.open(out_png) as im:
        return im.convert("RGBA")


def encode_variant(
    animator: LiquidMorphAnimator,
    ffmpeg: str,
    ffprobe: str | None,
    stage_png: Path,
    outputs: dict[str, Path],
    work_dir: Path,
    pids: list[int],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Render all frames for one (ratio, theme), encode requested formats, and return audit + keyframe images."""
    log = work_dir / ("ffmpeg_%s_%s.log" % (animator.canvas_key, animator.theme_name))
    enc = MultiEncoder(
        ffmpeg, (animator.w, animator.h), outputs,
        background=stage_png if "mp4" in outputs else None, pids=pids, log=log
    )

    # Capture P1 convergence, P2 viscous liquid bridge, P2 morph-open unveil, P3 brand hold, P3 micro-flow, P4 resolve
    sample_fracs = (0.17, 0.34, 0.42, 0.64, 0.78, 0.90)
    sample_indices = {
        min(animator.total_frames - 2, max(1, int(round(f * animator.total_frames)))): idx
        for idx, f in enumerate(sample_fracs)
    }
    hold_idx = animator.hold_frame_index

    first_frame: Image.Image | None = None
    last_frame: Image.Image | None = None
    hold_overlay: Image.Image | None = None
    samples_overlay: dict[int, Image.Image] = {}
    hashes: list[bytes] = []

    try:
        for i in range(animator.total_frames):
            ov = animator.render_overlay_frame(i)
            enc.write(ov)
            hashes.append(hashlib.blake2b(ov.tobytes(), digest_size=10).digest())
            if i == 0:
                first_frame = ov
            if i == animator.total_frames - 1:
                last_frame = ov
            if i == hold_idx:
                hold_overlay = ov
            if i in sample_indices:
                samples_overlay[sample_indices[i]] = ov
    finally:
        code = enc.close()
    if code != 0:
        raise RuntimeError("FFmpeg exited with code %d on %s %s." % (code, animator.canvas_key, animator.theme_name))

    assert first_frame is not None and last_frame is not None and hold_overlay is not None
    with Image.open(stage_png) as bg_im:
        bg_rgba = bg_im.convert("RGBA")
        hold_opaque = Image.alpha_composite(bg_rgba, hold_overlay).convert("RGB")
        samples_opaque = [
            Image.alpha_composite(bg_rgba, samples_overlay[k]).convert("RGB")
            for k in sorted(samples_overlay)
        ]

    first_alpha_max = first_frame.getchannel("A").getextrema()[1]
    last_alpha_max = last_frame.getchannel("A").getextrema()[1]
    hold_alpha_max = hold_overlay.getchannel("A").getextrema()[1]
    entrance_moves = len(set(hashes[0:min(24, len(hashes))])) > 6
    hold_window = hashes[hold_idx : min(len(hashes), hold_idx + 12)]
    hold_alive = len(set(hold_window)) >= 2

    probes: dict[str, Any] = {}
    failed: list[str] = []
    if first_alpha_max != 0:
        failed.append("frame 0 alpha_max is %d (expected 0)" % first_alpha_max)
    if animator.ending_mode == "exit" and last_alpha_max != 0:
        failed.append("final frame alpha_max is %d (expected 0 in exit mode)" % last_alpha_max)
    if hold_alpha_max < 200:
        failed.append("hold frame alpha_max is %d (logo not visible)" % hold_alpha_max)
    if not entrance_moves:
        failed.append("entrance liquid-morph motion too static")

    for k, path in outputs.items():
        if k == "png":
            frames = sorted(path.parent.glob("*.png"))
            probes["png"] = {"frames": len(frames)}
            if len(frames) != animator.total_frames:
                failed.append("PNG sequence count %d != %d" % (len(frames), animator.total_frames))
            continue
        info = probe_video(ffprobe, path)
        probes[k] = info
        if info:
            if abs(info["duration"] - animator.duration) > (2.0 / FPS + 0.05):
                failed.append("%s duration %.3fs != %.2fs" % (k, info["duration"], animator.duration))
            if info["audio_streams"] != 0:
                failed.append("%s unexpectedly contains %d audio stream(s)" % (k, info["audio_streams"]))
            if k == "webm":
                if not (info.get("alpha_mode") == "1" or info.get("pix_fmt") == "yuva420p"):
                    failed.append("WebM missing alpha channel")
                dec = decode_alpha_frame(
                    ffmpeg, path, hold_idx, work_dir / ("dec_%s_%s.png" % (animator.canvas_key, animator.theme_name))
                )
                if dec is None:
                    failed.append("WebM failed alpha decode check")
                else:
                    dec_extrema = dec.getchannel("A").getextrema()
                    probes["webm"]["decoded_alpha_min_max"] = list(dec_extrema)
                    if dec_extrema[1] < 200 or dec_extrema[0] > 5:
                        failed.append("WebM decoded alpha range invalid: %s" % (dec_extrema,))
            if k == "mov":
                if info.get("pix_fmt") not in ("yuva444p10le", "yuva444p12le"):
                    failed.append("MOV pix_fmt %s lacks ProRes 4444 alpha" % info.get("pix_fmt"))
                dec_mov = decode_alpha_frame(
                    ffmpeg, path, hold_idx, work_dir / ("dec_mov_%s_%s.png" % (animator.canvas_key, animator.theme_name))
                )
                if dec_mov is None:
                    failed.append("MOV failed alpha decode check")
                else:
                    dec_ext = dec_mov.getchannel("A").getextrema()
                    probes["mov"]["decoded_alpha_min_max"] = list(dec_ext)
                    if dec_ext[1] < 200 or dec_ext[0] > 5:
                        failed.append("MOV decoded alpha range invalid: %s" % (dec_ext,))

    audit = {
        "canvas": animator.canvas_key,
        "theme": animator.theme_name,
        "frames": animator.total_frames,
        "duration_sec": animator.duration,
        "ending_mode": animator.ending_mode,
        "first_alpha_max": int(first_alpha_max),
        "last_alpha_max": int(last_alpha_max),
        "hold_alpha_max": int(hold_alpha_max),
        "entrance_moves": bool(entrance_moves),
        "hold_alive": bool(hold_alive),
        "probes": probes,
        "failed": failed,
        "pass": len(failed) == 0,
    }
    return audit, {
        "hold_opaque": hold_opaque,
        "hold_overlay": hold_overlay,
        "morph_peak": samples_opaque[1] if len(samples_opaque) > 1 else hold_opaque,
        "samples_opaque": samples_opaque,
    }
