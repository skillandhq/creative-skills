"""Headless Chrome/Edge dual-matte lossless RGBA renderer and safe-zone layout engine for Marker Sketch Emphasis."""

from __future__ import annotations

import html as html_lib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image

import sk_browser
import sk_fonts
import sk_layout

from ms_doodles import doodle_character, doodle_curved_arrow, doodle_star_badge, doodle_underline
from ms_styles import font_family_stacks
from ms_subtitles import Cue, EffectSpec, wrap_caption_lines


@dataclass
class Box:
    x1: int
    y1: int
    x2: int
    y2: int

    @property
    def w(self) -> int:
        return max(0, self.x2 - self.x1)

    @property
    def h(self) -> int:
        return max(0, self.y2 - self.y1)

    def expanded(self, pad: int) -> "Box":
        return Box(self.x1 - pad, self.y1 - pad, self.x2 + pad, self.y2 + pad)

    def intersection_area(self, other: "Box") -> int:
        ix1 = max(self.x1, other.x1)
        iy1 = max(self.y1, other.y1)
        ix2 = min(self.x2, other.x2)
        iy2 = min(self.y2, other.y2)
        if ix2 <= ix1 or iy2 <= iy1:
            return 0
        return (ix2 - ix1) * (iy2 - iy1)


@dataclass
class SlotSpec:
    slot_id: str
    width: int
    height: int
    body_html: str


def parse_face_boxes(raw_faces: list[str] | None) -> Box | None:
    if not raw_faces:
        return None
    boxes: list[Box] = []
    for item in raw_faces:
        parts = [p.strip() for p in item.split(",")]
        if len(parts) != 4:
            raise ValueError("Invalid --face value '%s'. Expected X,Y,W,H." % item)
        x, y, w, h = (int(round(float(p))) for p in parts)
        if w <= 0 or h <= 0:
            raise ValueError("Invalid --face dimensions in '%s'." % item)
        boxes.append(Box(x, y, x + w, y + h))
    return Box(
        min(b.x1 for b in boxes),
        min(b.y1 for b in boxes),
        max(b.x2 for b in boxes),
        max(b.y2 for b in boxes),
    )


def map_face_to_canvas(
    face: Box | None, src_w: int, src_h: int, dst_w: int, dst_h: int
) -> Box | None:
    """Map source face box through cover-crop scaling onto target canvas."""
    if face is None or src_w <= 0 or src_h <= 0:
        return None
    scale = max(dst_w / src_w, dst_h / src_h)
    scaled_w = src_w * scale
    scaled_h = src_h * scale
    off_x = (dst_w - scaled_w) / 2.0
    off_y = (dst_h - scaled_h) / 2.0
    x1 = max(0, min(dst_w, int(round(face.x1 * scale + off_x))))
    y1 = max(0, min(dst_h, int(round(face.y1 * scale + off_y))))
    x2 = max(0, min(dst_w, int(round(face.x2 * scale + off_x))))
    y2 = max(0, min(dst_h, int(round(face.y2 * scale + off_y))))
    if x2 <= x1 or y2 <= y1:
        return None
    return Box(x1, y1, x2, y2)


def select_effect_zone(
    effect: EffectSpec,
    canvas_name: str,
    style_spec: dict[str, Any],
    canvas_face: Box | None,
    green_screen_active: bool,
) -> tuple[str, Box, list[str]]:
    """Choose a safe-area box for an effect that avoids face, right UI buttons, and captions."""
    notes: list[str] = []
    cfg = style_spec["canvases"][canvas_name]
    w, h = int(cfg["width"]), int(cfg["height"])

    if effect.effect_type == "marker-sheet":
        return "fullscreen", Box(0, 0, w, h), notes

    if effect.effect_type == "behind-subject" and green_screen_active:
        bx = cfg["behind_box"]
        return "behind", Box(bx[0], bx[1], bx[2], bx[3]), notes

    zones: dict[str, list[int]] = cfg["zones"]
    margin = int(cfg.get("face_margin", 36))
    face_guard = canvas_face.expanded(margin) if canvas_face else None

    if canvas_name == "9x16":
        order = ["lower", "top", "middle"] if effect.effect_type != "behind-subject" else ["top", "lower", "middle"]
    else:
        if face_guard is None:
            order = ["center", "top", "right", "left", "lower"] if effect.effect_type != "behind-subject" else ["top", "center", "lower"]
        else:
            order = ["right", "left", "lower", "top"] if effect.effect_type != "behind-subject" else ["top", "lower", "right", "left"]

    best_name = order[0]
    best_box = Box(*zones[best_name])
    best_overlap = 10**12
    for zname in order:
        if zname not in zones:
            continue
        zbox = Box(*zones[zname])
        overlap = zbox.intersection_area(face_guard) if face_guard else 0
        if overlap == 0:
            best_name = zname
            best_box = zbox
            best_overlap = 0
            break
        if overlap < best_overlap:
            best_overlap = overlap
            best_name = zname
            best_box = zbox

    if best_overlap > 0 and face_guard:
        notes.append(
            "Effect #%d (%s) on %s: tight framing overlaps head guard by %d px^2; placed in least-overlapping zone '%s'."
            % (effect.index, effect.effect_type, canvas_name, best_overlap, best_name)
        )
    if effect.effect_type == "behind-subject" and not green_screen_active:
        notes.append(
            "Effect #%d (behind-subject) on %s: no confirmed green screen; placed in taped foreground safe zone '%s'."
            % (effect.index, canvas_name, best_name)
        )
    return best_name, best_box, notes


def _esc(text: str) -> str:
    return html_lib.escape(text, quote=True)


def _metric_steps(value_str: str) -> list[str]:
    """Generate 5 progressive counter frames ending verbatim with the user's exact value."""
    m = re.search(r"([+-]?\d+(?:[.,]\d+)?)", value_str)
    if not m:
        return [value_str]
    prefix = value_str[:m.start()]
    raw_num = m.group(1)
    suffix = value_str[m.end():]
    has_comma = "," in raw_num
    cleaned = raw_num.replace(",", "")
    decimals = len(cleaned.split(".")[1]) if "." in cleaned else 0
    target = float(cleaned)
    ratios = (0.0, 0.28, 0.56, 0.82, 1.0)
    steps: list[str] = []
    for r in ratios:
        if r >= 0.999:
            steps.append(value_str)
            continue
        cur = target * r
        if decimals > 0:
            fmt = ("{:,.%df}" if has_comma else "{:.%df}") % decimals
            num_txt = fmt.format(cur)
        else:
            iv = int(round(cur))
            num_txt = "{:,d}".format(iv) if has_comma else str(iv)
        steps.append("%s%s%s" % (prefix, num_txt, suffix))
    return steps


def build_effect_slots(
    effects: list[EffectSpec],
    cues: list[Cue],
    canvas_name: str,
    style_spec: dict[str, Any],
    theme: dict[str, Any],
    lang: str,
    zone_map: dict[int, tuple[str, Box]],
    green_screen_active: bool,
) -> tuple[list[SlotSpec], dict[str, Any]]:
    """Build HTML slots for every Marker Sketch effect layer and bottom caption."""
    slots: list[SlotSpec] = []
    meta: dict[str, Any] = {"effects": {}, "captions": []}
    colors = theme["colors"]
    cfg = style_spec["canvases"][canvas_name]
    w, h = int(cfg["width"]), int(cfg["height"])
    is_vertical = canvas_name == "9x16"
    tilt = float(theme.get("tilt_deg", -1.8))

    for ef in effects:
        zname, zbox = zone_map[ef.index]
        ef_meta: dict[str, Any] = {
            "zone": zname,
            "box": [zbox.x1, zbox.y1, zbox.x2, zbox.y2],
            "slots": {},
        }
        sw = max(240, zbox.w)
        sh = max(140, zbox.h)

        if ef.effect_type == "marker-sheet":
            # Layer 1: foreground taped paper hook strip before full-sheet takeover
            hook_w = min(w - 130, 920 if is_vertical else 1320)
            hook_h = 280 if is_vertical else 260
            hook_fs = 86 if is_vertical else 98
            if len(ef.text) > 20:
                hook_fs = int(hook_fs * 0.78)
            hook_html = (
                '<div class="ms-slot ms-center">'
                '<div class="ms-hook-card" style="transform:rotate(%.1fdeg)">'
                '<div class="ms-tape ms-tape-top"></div>'
                '<div class="ms-hook-text" style="font-size:%dpx">%s</div>'
                '%s'
                '</div></div>'
                % (tilt, hook_fs, _esc(ef.text), doodle_underline(colors["marker"], colors["accent"], 240))
            )
            s_hook = "e%d_hook" % ef.index
            slots.append(SlotSpec(s_hook, hook_w, hook_h, hook_html))
            ef_meta["slots"]["hook"] = s_hook

            # Layer 2: full-frame warm dot-grid paper sheet with masking tape & original doodle
            sheet_fs = 108 if is_vertical else 124
            if len(ef.text) > 18:
                sheet_fs = int(sheet_fs * 0.80)
            if len(ef.text) > 30:
                sheet_fs = int(sheet_fs * 0.82)
            sub_html = '<div class="ms-sheet-sub">%s</div>' % _esc(ef.subtext) if ef.subtext else ""
            doodle_svg = doodle_character(
                theme.get("doodle", "lightbulb"), colors["ink"], colors["marker"], colors["accent"],
                size=142 if is_vertical else 156,
            )
            sheet_html = (
                '<div class="ms-sheet-full">'
                '<div class="ms-dot-grid"></div>'
                '<div class="ms-sheet-frame">'
                '<div class="ms-tape ms-tape-tl"></div>'
                '<div class="ms-tape ms-tape-tr"></div>'
                '<div class="ms-sheet-kicker">MARKER NOTE // M1</div>'
                '<div class="ms-sheet-title-wrap">'
                '<div class="ms-sheet-title" style="font-size:%dpx">%s</div>'
                '%s'
                '</div>'
                '%s'
                '<div class="ms-sheet-doodle">%s</div>'
                '</div></div>'
                % (
                    sheet_fs,
                    _esc(ef.text),
                    doodle_underline(colors["marker"], colors["accent"], 340),
                    sub_html,
                    doodle_svg,
                )
            )
            s_sheet = "e%d_sheet" % ef.index
            slots.append(SlotSpec(s_sheet, w, h, sheet_html))
            ef_meta["slots"]["sheet"] = s_sheet

        elif ef.effect_type == "marker-circle":
            words = ef.words or [ef.text]
            kw_low = ef.keyword.lower().strip()
            word_slots: list[str] = []
            kw_idx = -1
            w_slot_w = min(sw, 860 if is_vertical else 780)
            w_slot_h = 136 if is_vertical else 126
            base_fs = 74 if is_vertical else 68
            for wi, word in enumerate(words):
                is_kw = bool(kw_low and (kw_low in word.lower() or word.lower() in kw_low))
                if not kw_low and wi == len(words) - 1:
                    is_kw = True
                if is_kw and kw_idx < 0:
                    kw_idx = wi
                fs = int(base_fs * (1.12 if is_kw else 0.94))
                if len(word) > 10:
                    fs = int(fs * 0.78)
                cls = "ms-circle-pill ms-circle-kw" if is_kw else "ms-circle-pill"
                ang = (-1.6 if wi % 2 == 0 else 1.4) if not is_kw else (tilt * 0.7)
                w_html = (
                    '<div class="ms-slot ms-center">'
                    '<div class="%s" style="font-size:%dpx;transform:rotate(%.1fdeg)">%s</div>'
                    '</div>' % (cls, fs, ang, _esc(word))
                )
                sid = "e%d_w%d" % (ef.index, wi)
                slots.append(SlotSpec(sid, w_slot_w, w_slot_h, w_html))
                word_slots.append(sid)
            ef_meta["slots"]["words"] = word_slots
            ef_meta["keyword_index"] = kw_idx if kw_idx >= 0 else max(0, len(words) - 1)

        elif ef.effect_type == "sticky-checklist":
            card_w = min(sw, 840 if is_vertical else 780)
            items = ef.items[:4] if ef.items else [ef.text or "Step 1"]
            card_h = min(sh, 385 if is_vertical else 390)
            title_txt = ef.text or ("Key Steps" if lang == "en" else "核心步骤")
            star_svg = doodle_star_badge(colors["ink"], colors["marker"], 48)
            card_html = (
                '<div class="ms-slot ms-center">'
                '<div class="ms-sticky-card" style="width:%dpx;height:%dpx;transform:rotate(%.1fdeg)">'
                '<div class="ms-tape ms-tape-top"></div>'
                '<div class="ms-sticky-head">'
                '<span class="ms-sticky-title">%s</span>'
                '<span class="ms-sticky-star">%s</span>'
                '</div>'
                '<div class="ms-sticky-rule"></div>'
                '</div></div>' % (card_w - 36, card_h - 32, tilt * 0.65, _esc(title_txt), star_svg)
            )
            s_card = "e%d_cl_card" % ef.index
            slots.append(SlotSpec(s_card, card_w, card_h, card_html))
            ef_meta["slots"]["card"] = s_card

            row_slots: list[str] = []
            row_w = card_w - 110
            row_h = 64
            row_fs = 36 if is_vertical else 34
            if any(len(it) > 22 for it in items):
                row_fs = 30 if is_vertical else 28
            for ri, it_txt in enumerate(items):
                r_html = (
                    '<div class="ms-slot ms-cl-row">'
                    '<div class="ms-cl-box"></div>'
                    '<div class="ms-cl-text" style="font-size:%dpx">%s</div>'
                    '</div>' % (row_fs, _esc(it_txt))
                )
                sid = "e%d_cl_r%d" % (ef.index, ri)
                slots.append(SlotSpec(sid, row_w, row_h, r_html))
                row_slots.append(sid)
            ef_meta["slots"]["rows"] = row_slots

        elif ef.effect_type == "number-callout":
            card_w = min(sw, 840 if is_vertical else 760)
            card_h = min(sh, 380 if is_vertical else 360)
            unit_html = '<div class="ms-num-unit">%s</div>' % _esc(ef.unit) if ef.unit else ""
            label_html = '<div class="ms-num-label">%s</div>' % _esc(ef.label) if ef.label else ""
            star_svg = doodle_star_badge(colors["ink"], colors["marker"], 54)
            card_html = (
                '<div class="ms-slot ms-center">'
                '<div class="ms-num-card" style="width:%dpx;height:%dpx">'
                '<div class="ms-tape ms-tape-top"></div>'
                '<div class="ms-num-star">%s</div>'
                '<div class="ms-num-spacer"></div>'
                '%s%s'
                '</div></div>' % (card_w - 30, card_h - 28, star_svg, unit_html, label_html)
            )
            s_card = "e%d_n_card" % ef.index
            slots.append(SlotSpec(s_card, card_w, card_h, card_html))
            ef_meta["slots"]["card"] = s_card

            steps = _metric_steps(ef.value)
            val_slots: list[str] = []
            val_fs = 148 if is_vertical else 138
            if len(ef.value) > 5:
                val_fs = int(val_fs * 0.78)
            for si, val_txt in enumerate(steps):
                v_html = (
                    '<div class="ms-slot ms-center">'
                    '<div class="ms-num-val" style="font-size:%dpx">%s</div>'
                    '</div>' % (val_fs, _esc(val_txt))
                )
                sid = "e%d_nv%d" % (ef.index, si)
                slots.append(SlotSpec(sid, card_w - 64, 180, v_html))
                val_slots.append(sid)
            ef_meta["slots"]["values"] = val_slots

        elif ef.effect_type == "paper-compare":
            if is_vertical:
                panel_w = min(sw, 840)
                panel_h = min(sh // 2 - 10, 180)
            else:
                panel_w = min(sw // 2 - 24, 600)
                panel_h = min(sh, 300)
            fs = 42 if is_vertical else 44
            if max(len(ef.left_text), len(ef.right_text)) > 20:
                fs = int(fs * 0.82)
            left_html = (
                '<div class="ms-slot ms-center">'
                '<div class="ms-cmp-card ms-cmp-old" style="width:%dpx;height:%dpx;transform:rotate(-1.2deg)">'
                '<div class="ms-cmp-tag">%s</div>'
                '<div class="ms-cmp-text" style="font-size:%dpx">%s</div>'
                '</div></div>' % (panel_w - 22, panel_h - 20, _esc(ef.left_label), fs, _esc(ef.left_text))
            )
            right_html = (
                '<div class="ms-slot ms-center">'
                '<div class="ms-cmp-card ms-cmp-new" style="width:%dpx;height:%dpx;transform:rotate(1.1deg)">'
                '<div class="ms-tape ms-tape-top-sm"></div>'
                '<div class="ms-cmp-tag ms-cmp-tag-new">%s</div>'
                '<div class="ms-cmp-text ms-cmp-text-new" style="font-size:%dpx">%s</div>'
                '</div></div>' % (panel_w - 22, panel_h - 20, _esc(ef.right_label), fs, _esc(ef.right_text))
            )
            arrow_html = '<div class="ms-slot ms-center">%s</div>' % doodle_curved_arrow(colors["ink"], colors["accent"], 90, 56)
            s_left = "e%d_cmp_left" % ef.index
            s_right = "e%d_cmp_right" % ef.index
            s_arrow = "e%d_cmp_arrow" % ef.index
            slots.append(SlotSpec(s_left, panel_w, panel_h, left_html))
            slots.append(SlotSpec(s_right, panel_w, panel_h, right_html))
            slots.append(SlotSpec(s_arrow, 108, 72, arrow_html))
            ef_meta["slots"]["left"] = s_left
            ef_meta["slots"]["right"] = s_right
            ef_meta["slots"]["arrow"] = s_arrow

        elif ef.effect_type == "behind-subject":
            if green_screen_active:
                bw = zbox.w
                bh = zbox.h
                fs = 210 if is_vertical else 236
                if len(ef.text) > 10:
                    fs = int(fs * 0.72)
                if len(ef.text) > 16:
                    fs = int(fs * 0.76)
                b_html = (
                    '<div class="ms-slot ms-center">'
                    '<div class="ms-behind-band">'
                    '<div class="ms-behind-giant" style="font-size:%dpx">%s</div>'
                    '</div></div>' % (fs, _esc(ef.text))
                )
                s_giant = "e%d_behind" % ef.index
                slots.append(SlotSpec(s_giant, bw, bh, b_html))
                ef_meta["slots"]["giant"] = s_giant
                ef_meta["mode"] = "behind-greenscreen"
            else:
                bw = min(sw, 860 if is_vertical else 1120)
                bh = min(sh, 248 if is_vertical else 232)
                fs = 88 if is_vertical else 98
                if len(ef.text) > 14:
                    fs = int(fs * 0.76)
                sub = '<div class="ms-behind-note">%s</div>' % _esc(ef.subtext) if ef.subtext else ""
                b_html = (
                    '<div class="ms-slot ms-center">'
                    '<div class="ms-behind-safe" style="width:%dpx;height:%dpx;transform:rotate(%.1fdeg)">'
                    '<div class="ms-tape ms-tape-tl"></div>'
                    '<div class="ms-tape ms-tape-tr"></div>'
                    '<div class="ms-behind-safe-text" style="font-size:%dpx">%s</div>%s'
                    '</div></div>' % (bw - 28, bh - 24, tilt * 0.5, fs, _esc(ef.text), sub)
                )
                s_safe = "e%d_behind_safe" % ef.index
                slots.append(SlotSpec(s_safe, bw, bh, b_html))
                ef_meta["slots"]["safe"] = s_safe
                ef_meta["mode"] = "foreground-safe-fallback"

        meta["effects"][ef.index] = ef_meta

    # Bottom captions: crisp warm-paper strip with charcoal marker ink & mint accent underline
    cap_box = cfg["caption_box"]
    cap_w = cap_box[2] - cap_box[0]
    cap_h = cap_box[3] - cap_box[1]
    cap_fs = int(cfg["caption_font_size"])
    limits = style_spec["line_limits"][lang]
    max_chars = int(limits["max_chars_9x16"] if is_vertical else limits["max_chars_16x9"])

    for cue in cues:
        wrapped = wrap_caption_lines(cue.text, lang, max_chars, int(cfg["caption_max_lines"]))
        inner = "<br/>".join(_esc(ln) for ln in wrapped)
        longest = max((len(ln) for ln in wrapped), default=0)
        adj_fs = cap_fs if (not is_vertical or longest <= 26) else max(32, int(cap_fs * 26 / longest))
        c_html = (
            '<div class="ms-slot ms-center">'
            '<div class="ms-cap-strip" style="font-size:%dpx">%s</div>'
            '</div>' % (adj_fs, inner)
        )
        sid = "cap_%d" % cue.index
        slots.append(SlotSpec(sid, cap_w, cap_h, c_html))
        meta["captions"].append({
            "index": cue.index,
            "slot": sid,
            "start": cue.start,
            "end": cue.end,
            "box": cap_box,
        })

    return slots, meta


def _build_css(theme: dict[str, Any], lang: str, font_plan: sk_fonts.FontPlan) -> str:
    colors = theme["colors"]
    stacks = font_family_stacks(lang)
    cjk_break = sk_layout.CJK_CSS
    return """
%s
%s
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { background: var(--matte, #000000); overflow: hidden; }
.ms-sheet { position: relative; background: var(--matte, #000000); }
.ms-cell { position: absolute; overflow: hidden; }
.ms-slot { width: 100%%; height: 100%%; display: flex; flex-direction: column; }
.ms-center { align-items: center; justify-content: center; text-align: center; }

.ms-tape {
  position: absolute; background: %s; opacity: 0.88;
  border: 2px solid rgba(28, 30, 33, 0.25);
}
.ms-tape-top { top: -14px; left: 50%%; width: 126px; height: 28px; transform: translateX(-50%%) rotate(-2deg); }
.ms-tape-top-sm { top: -12px; left: 50%%; width: 96px; height: 22px; transform: translateX(-50%%) rotate(2deg); }
.ms-tape-tl { top: 18px; left: -18px; width: 130px; height: 32px; transform: rotate(-28deg); }
.ms-tape-tr { top: 18px; right: -18px; width: 130px; height: 32px; transform: rotate(28deg); }

.ms-hook-card {
  position: relative; display: inline-flex; flex-direction: column; align-items: center; gap: 6px;
  background: %s; border: 4.5px solid %s; border-radius: 14px;
  padding: 24px 44px 18px 44px; max-width: 94%%;
  box-shadow: 8px 8px 0 %s;
}
.ms-hook-text {
  font-family: %s; font-weight: 700; color: %s; line-height: 1.08;
}

.ms-sheet-full {
  position: relative; width: 100%%; height: 100%%; overflow: hidden;
  background: %s;
  display: flex; align-items: center; justify-content: center; padding: 72px;
}
.ms-dot-grid {
  position: absolute; inset: 0; opacity: 0.34;
  background-image: radial-gradient(%s 2px, transparent 2px);
  background-size: 36px 36px;
}
.ms-sheet-frame {
  position: relative; z-index: 2; width: 90%%; min-height: 62%%;
  background: %s; border: 5px solid %s; border-radius: 18px;
  box-shadow: 12px 12px 0 %s;
  padding: 58px 68px; display: flex; flex-direction: column;
  align-items: center; justify-content: center; gap: 26px; text-align: center;
}
.ms-sheet-kicker {
  font-family: %s; font-weight: 700; font-size: 22px; letter-spacing: 0.16em;
  color: %s; background: %s; border: 3px solid %s;
  padding: 6px 22px; border-radius: 999px;
}
.ms-sheet-title-wrap { display: flex; flex-direction: column; align-items: center; gap: 10px; max-width: 92%%; }
.ms-sheet-title {
  font-family: %s; font-weight: 900; color: %s; line-height: 1.06;
}
.ms-sheet-sub {
  font-family: %s; font-weight: 700; font-size: 38px; color: %s;
  background: %s; border: 3px solid %s; border-radius: 12px;
  padding: 12px 30px; line-height: 1.2; box-shadow: 5px 5px 0 %s;
}
.ms-sheet-doodle { position: absolute; right: 26px; bottom: 20px; }

.ms-circle-pill {
  font-family: %s; font-weight: 700; color: %s; line-height: 1.08;
  background: %s; border: 4px solid %s; border-radius: 14px;
  padding: 12px 30px; box-shadow: 6px 6px 0 %s;
}
.ms-circle-kw {
  background: %s; color: %s; border: 4.5px solid %s;
  padding: 16px 42px; box-shadow: 7px 7px 0 %s;
}

.ms-sticky-card {
  position: relative; background: %s; border: 4.5px solid %s; border-radius: 8px 8px 28px 8px;
  padding: 24px 34px; display: flex; flex-direction: column; align-items: stretch;
  box-shadow: 9px 9px 0 %s;
}
.ms-sticky-head {
  display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px;
}
.ms-sticky-title {
  font-family: %s; font-weight: 900; font-size: 44px; color: %s; line-height: 1.1;
}
.ms-sticky-rule { width: 100%%; height: 4px; background: %s; border-radius: 99px; opacity: 0.85; }
.ms-cl-row {
  flex-direction: row; align-items: center; gap: 18px; padding: 6px 12px; text-align: left;
}
.ms-cl-box {
  width: 34px; height: 34px; flex: 0 0 34px; border: 4px solid %s; border-radius: 6px;
  background: %s;
}
.ms-cl-text {
  font-family: %s; font-weight: 700; color: %s; line-height: 1.18;
}

.ms-num-card {
  position: relative; background: %s; border: 4.5px solid %s; border-radius: 16px;
  padding: 22px 34px; display: flex; flex-direction: column; align-items: center; justify-content: flex-end; gap: 10px;
  box-shadow: 9px 9px 0 %s;
  background-image: repeating-linear-gradient(transparent, transparent 36px, rgba(28,30,33,0.08) 36px, rgba(28,30,33,0.08) 38px);
}
.ms-num-star { position: absolute; top: 16px; right: 20px; }
.ms-num-spacer { flex: 1; }
.ms-num-val {
  font-family: %s; font-weight: 900; color: %s; line-height: 1.0; letter-spacing: -0.02em;
}
.ms-num-unit {
  font-family: %s; font-weight: 700; font-size: 26px; letter-spacing: 0.12em;
  background: %s; color: %s; border: 3px solid %s; border-radius: 999px;
  padding: 6px 24px;
}
.ms-num-label {
  font-family: %s; font-weight: 700; font-size: 30px; color: %s;
}

.ms-cmp-card {
  position: relative; border-radius: 14px; padding: 20px 28px; display: flex; flex-direction: column;
  justify-content: center; align-items: flex-start; text-align: left; gap: 8px;
  border: 4px solid %s; box-shadow: 7px 7px 0 %s;
}
.ms-cmp-old { background: %s; }
.ms-cmp-new { background: %s; border-width: 4.5px; }
.ms-cmp-tag {
  font-family: %s; font-weight: 700; font-size: 20px; letter-spacing: 0.14em;
  color: %s; text-transform: uppercase;
}
.ms-cmp-tag-new { color: %s; }
.ms-cmp-text { font-family: %s; font-weight: 700; color: %s; line-height: 1.18; }
.ms-cmp-text-new { color: %s; }

.ms-behind-band {
  display: inline-flex; align-items: center; justify-content: center;
  padding: 14px 48px; background: %s; border: 5px solid %s;
  border-radius: 18px; box-shadow: 10px 10px 0 %s; transform: rotate(-1.5deg);
}
.ms-behind-giant {
  font-family: %s; font-weight: 900; color: %s; line-height: 0.98;
  letter-spacing: -0.01em; text-transform: uppercase;
}
.ms-behind-safe {
  position: relative; background: %s; border: 4.5px solid %s; border-radius: 16px;
  padding: 18px 36px; display: flex; flex-direction: column;
  align-items: center; justify-content: center; gap: 8px;
  box-shadow: 8px 8px 0 %s;
}
.ms-behind-safe-text {
  font-family: %s; font-weight: 900; color: %s; line-height: 1.04;
  background: linear-gradient(transparent 58%%, %s 58%%, %s 96%%, transparent 96%%);
  padding: 0 12px;
}
.ms-behind-note {
  font-family: %s; font-weight: 700; font-size: 28px; color: %s;
}

.ms-cap-strip {
  font-family: %s; font-weight: 700; color: %s; line-height: 1.28;
  background: %s; padding: 11px 26px; border-radius: 12px;
  border: 3.5px solid %s; border-bottom: 7px solid %s;
  box-shadow: 4px 4px 0 rgba(28, 30, 33, 0.35); max-width: 96%%;
}
""" % (
        font_plan.css(),
        cjk_break,
        colors["tape"],
        colors["paper"], colors["ink"], colors["ink"],
        stacks["display"], colors["ink"],
        colors["paper_alt"],
        colors["muted"],
        colors["paper"], colors["ink"], colors["ink"],
        stacks["body"], colors["ink"], colors["marker"], colors["ink"],
        stacks["display"], colors["ink"],
        stacks["hand"], colors["ink"], colors["sticky"], colors["ink"], colors["ink"],
        stacks["display"], colors["ink"], colors["paper"], colors["ink"], colors["ink"],
        colors["marker"], colors["ink"], colors["ink"], colors["ink"],
        colors["sticky"], colors["ink"], colors["ink"],
        stacks["display"], colors["ink"],
        colors["ink"],
        colors["ink"], colors["paper"],
        stacks["hand"], colors["ink"],
        colors["paper"], colors["ink"], colors["ink"],
        stacks["display"], colors["ink"],
        stacks["body"], colors["accent"], colors["accent_ink"], colors["ink"],
        stacks["hand"], colors["ink"],
        colors["ink"], colors["ink"],
        colors["compare_old"], colors["marker_soft"],
        stacks["body"], colors["compare_old_ink"], colors["accent"],
        stacks["hand"], colors["compare_old_ink"], colors["ink"],
        colors["marker"], colors["ink"], colors["ink"],
        stacks["display"], colors["ink"],
        colors["paper"], colors["ink"], colors["ink"],
        stacks["display"], colors["ink"], colors["marker"], colors["marker"],
        stacks["hand"], colors["accent"],
        stacks["caption"], colors["ink"], colors["paper"], colors["ink"], colors["marker"],
    )


def _extract_rgba_dual_matte(black_im: Image.Image, white_im: Image.Image) -> Image.Image:
    """Lossless alpha reconstruction from black (#000) and white (#FFF) matte renders."""
    b_rgb = black_im.convert("RGB")
    w_rgb = white_im.convert("RGB")
    bw, bh = b_rgb.size
    b_bytes = b_rgb.tobytes()
    w_bytes = w_rgb.tobytes()
    out = bytearray(bw * bh * 4)
    j = 0
    for i in range(0, len(b_bytes), 3):
        br, bg, bb = b_bytes[i], b_bytes[i + 1], b_bytes[i + 2]
        wr, wg, wb = w_bytes[i], w_bytes[i + 1], w_bytes[i + 2]
        a = 255 - ((wr - br) + (wg - bg) + (wb - bb)) // 3
        if a <= 1:
            out[j] = out[j + 1] = out[j + 2] = out[j + 3] = 0
        elif a >= 254:
            out[j] = br
            out[j + 1] = bg
            out[j + 2] = bb
            out[j + 3] = 255
        else:
            out[j] = min(255, (br * 255) // a)
            out[j + 1] = min(255, (bg * 255) // a)
            out[j + 2] = min(255, (bb * 255) // a)
            out[j + 3] = a
        j += 4
    return Image.frombytes("RGBA", (bw, bh), bytes(out))


def render_slots_to_rgba(
    slots: list[SlotSpec],
    browser: sk_browser.Browser,
    font_plan: sk_fonts.FontPlan,
    theme: dict[str, Any],
    lang: str,
    work_dir: Path,
    canvas_name: str,
) -> tuple[dict[str, Image.Image], list[str]]:
    """Pack slots onto sheets (<= 5400 px tall), render black+white matte, extract lossless RGBA."""
    if not slots:
        return {}, []
    work_dir.mkdir(parents=True, exist_ok=True)
    sheet_w = max(s.width for s in slots) + 16
    max_sheet_h = 5400
    pages: list[list[tuple[SlotSpec, int, int]]] = []
    cur_page: list[tuple[SlotSpec, int, int]] = []
    cur_y = 8
    for s in slots:
        if cur_page and cur_y + s.height + 12 > max_sheet_h:
            pages.append(cur_page)
            cur_page = []
            cur_y = 8
        cur_page.append((s, 8, cur_y))
        cur_y += s.height + 12
    if cur_page:
        pages.append(cur_page)

    css = _build_css(theme, lang, font_plan)
    font_specs = sk_browser.font_specs(font_plan)
    result: dict[str, Image.Image] = {}
    saved_htmls: list[str] = []

    for pi, page in enumerate(pages):
        sheet_h = max(y + s.height for s, _, y in page) + 12
        cells = []
        for s, x, y in page:
            cells.append(
                '<div class="ms-cell" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx">%s</div>'
                % (x, y, s.width, s.height, s.body_html)
            )
        body = '<div class="ms-sheet" style="width:%dpx;height:%dpx">%s</div>' % (
            sheet_w, sheet_h, "".join(cells)
        )

        html_b = sk_browser.page_html(
            body,
            css=css + "\n:root { --matte: #000000; }",
            lang=lang,
            fonts=font_specs,
            title="marker-%s-p%d-black" % (canvas_name, pi),
        )
        p_html_b = work_dir / ("sheet_%s_p%d_black.html" % (canvas_name, pi))
        p_png_b = work_dir / ("sheet_%s_p%d_black.png" % (canvas_name, pi))
        p_html_b.write_text(html_b, encoding="utf-8")
        browser.screenshot(p_html_b, p_png_b, sheet_w, sheet_h)
        saved_htmls.append(str(p_html_b))

        html_w = sk_browser.page_html(
            body,
            css=css + "\n:root { --matte: #FFFFFF; }",
            lang=lang,
            fonts=font_specs,
            title="marker-%s-p%d-white" % (canvas_name, pi),
        )
        p_html_w = work_dir / ("sheet_%s_p%d_white.html" % (canvas_name, pi))
        p_png_w = work_dir / ("sheet_%s_p%d_white.png" % (canvas_name, pi))
        p_html_w.write_text(html_w, encoding="utf-8")
        browser.screenshot(p_html_w, p_png_w, sheet_w, sheet_h)

        im_b = Image.open(p_png_b).convert("RGB")
        im_w = Image.open(p_png_w).convert("RGB")
        for s, x, y in page:
            crop_b = im_b.crop((x, y, x + s.width, y + s.height))
            crop_w = im_w.crop((x, y, x + s.width, y + s.height))
            result[s.slot_id] = _extract_rgba_dual_matte(crop_b, crop_w)
        im_b.close()
        im_w.close()

    return result, saved_htmls
