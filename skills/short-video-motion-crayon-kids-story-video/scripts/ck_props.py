"""Original code-drawn wax-crayon storybook characters, props, and crayon doodles.

Every illustration is built from simple friendly vector geometry with warm
colored-pencil fill strokes, soft cream crayon-sticker backing, and gentle
charcoal crayon outlines. Zero text or digits inside props, zero external
images, zero real child portraits, zero third-party copyrighted characters.
"""

from __future__ import annotations

import math


def _wobbly_blob_path(cx: float, cy: float, rx: float, ry: float, pts_n: int = 28, amp: float = 4.0, seed: int = 7) -> str:
    """Deterministic soft hand-drawn oval patch behind each crayon sticker."""
    pts = []
    for i in range(pts_n):
        ang = 2.0 * math.pi * i / pts_n
        wob = math.sin(i * 3.1 + seed * 1.7) * 0.55 + math.cos(i * 5.3 - seed * 2.1) * 0.45
        x = cx + (rx + wob * amp) * math.cos(ang)
        y = cy + (ry + wob * amp) * math.sin(ang)
        pts.append(f"{x:.1f},{y:.1f}")
    return "M" + " L".join(pts) + " Z"


def _pencil_hatch(x0: float, y0: float, x1: float, y1: float, color: str, step: float = 10.0, opacity: float = 0.22) -> str:
    """Gentle diagonal colored-pencil texture strokes inside a region."""
    lines = []
    y = y0
    idx = 0
    while y <= y1:
        ox = (idx % 3) * 2.0
        lines.append(
            f'<line x1="{x0 + ox:.1f}" y1="{y:.1f}" x2="{x1 - ox:.1f}" y2="{y - 8:.1f}" '
            f'stroke="{color}" stroke-width="3.6" stroke-linecap="round" opacity="{opacity:.2f}"/>'
        )
        y += step
        idx += 1
    return "".join(lines)


def _sticker_wrap(inner: str, c: dict, tint_key: str = "tint_yellow", ring_key: str = "crayon_yellow", seed: int = 5) -> str:
    """Place a crayon character or prop on a soft hand-drawn cream/pastel sticker patch."""
    tint = c.get(tint_key, c["cream"])
    ring = c.get(ring_key, c["crayon_yellow"])
    outer = _wobbly_blob_path(120, 120, 102, 98, pts_n=32, amp=3.8, seed=seed)
    dash = _wobbly_blob_path(120, 120, 96, 92, pts_n=32, amp=2.8, seed=seed + 4)
    return (
        '<svg viewBox="0 0 240 240" width="100%" height="100%" aria-hidden="true">'
        f'<path d="{outer}" fill="{c["card"]}" stroke="{ring}" stroke-width="5.5" '
        f'stroke-linejoin="round" stroke-linecap="round" opacity="0.95"/>'
        f'<path d="{dash}" fill="{tint}" stroke="{ring}" stroke-width="2.5" '
        f'stroke-dasharray="10 7" opacity="0.72"/>'
        f"<g>{inner}</g></svg>"
    )


# ---------------------------------------------------------------- Original Friendly Characters (8)

def _p_buddy_bear(c: dict) -> str:
    ink, red, yel, org = c["ink"], c["crayon_red_fill"], c["crayon_yellow"], c["crayon_orange_fill"]
    fur = "#D89A5B"
    muzzle = "#FDE8C8"
    return (
        f'<circle cx="72" cy="70" r="24" fill="{fur}" stroke="{ink}" stroke-width="5"/>'
        f'<circle cx="72" cy="70" r="11" fill="{muzzle}"/>'
        f'<circle cx="168" cy="70" r="24" fill="{fur}" stroke="{ink}" stroke-width="5"/>'
        f'<circle cx="168" cy="70" r="11" fill="{muzzle}"/>'
        f'<ellipse cx="120" cy="118" rx="64" ry="56" fill="{fur}" stroke="{ink}" stroke-width="5.5"/>'
        + _pencil_hatch(72, 100, 168, 152, org, step=14, opacity=0.16)
        + f'<ellipse cx="120" cy="134" rx="28" ry="20" fill="{muzzle}" stroke="{ink}" stroke-width="3.5"/>'
        f'<circle cx="96" cy="108" r="6.5" fill="{ink}"/><circle cx="144" cy="108" r="6.5" fill="{ink}"/>'
        f'<circle cx="94" cy="106" r="2.2" fill="#FFFFFF"/><circle cx="142" cy="106" r="2.2" fill="#FFFFFF"/>'
        f'<circle cx="80" cy="126" r="10" fill="{red}" opacity="0.26"/>'
        f'<circle cx="160" cy="126" r="10" fill="{red}" opacity="0.26"/>'
        f'<ellipse cx="120" cy="126" rx="9" ry="6.5" fill="{ink}"/>'
        f'<path d="M108 139 Q120 149 132 139" fill="none" stroke="{ink}" stroke-width="4" stroke-linecap="round"/>'
        f'<path d="M76 164 Q120 182 164 164 L158 188 Q120 200 82 188 Z" fill="{red}" stroke="{ink}" stroke-width="4.5" stroke-linejoin="round"/>'
        f'<rect x="134" y="168" width="18" height="34" rx="7" fill="{red}" stroke="{ink}" stroke-width="4"/>'
        f'<line x1="138" y1="184" x2="148" y2="184" stroke="{yel}" stroke-width="4" stroke-linecap="round"/>'
    )


def _p_buddy_fox(c: dict) -> str:
    ink, org, grn = c["ink"], c["crayon_orange_fill"], c["crayon_green_fill"]
    cream = "#FFF5E4"
    return (
        f'<path d="M62 110 L54 48 L102 78 Z" fill="{org}" stroke="{ink}" stroke-width="5" stroke-linejoin="round"/>'
        f'<path d="M178 110 L186 48 L138 78 Z" fill="{org}" stroke="{ink}" stroke-width="5" stroke-linejoin="round"/>'
        f'<path d="M68 96 L64 64 L90 82 Z" fill="{cream}"/>'
        f'<path d="M172 96 L176 64 L150 82 Z" fill="{cream}"/>'
        f'<path d="M56 122 Q58 76 120 76 Q182 76 184 122 Q180 166 120 176 Q60 166 56 122 Z" '
        f'fill="{org}" stroke="{ink}" stroke-width="5.5" stroke-linejoin="round"/>'
        f'<path d="M60 132 Q88 122 120 156 Q152 122 180 132 Q170 168 120 176 Q70 168 60 132 Z" fill="{cream}"/>'
        f'<circle cx="96" cy="116" r="6" fill="{ink}"/><circle cx="144" cy="116" r="6" fill="{ink}"/>'
        f'<circle cx="94" cy="114" r="2" fill="#FFFFFF"/><circle cx="142" cy="114" r="2" fill="#FFFFFF"/>'
        f'<ellipse cx="120" cy="146" rx="9" ry="6.5" fill="{ink}"/>'
        f'<path d="M108 158 Q120 166 132 158" fill="none" stroke="{ink}" stroke-width="3.8" stroke-linecap="round"/>'
        f'<path d="M84 176 Q120 192 156 176 Q152 200 120 202 Q88 200 84 176 Z" fill="{grn}" stroke="{ink}" stroke-width="4.5"/>'
    )


def _p_buddy_bunny(c: dict) -> str:
    ink, red, org, grn = c["ink"], c["crayon_red_fill"], c["crayon_orange_fill"], c["crayon_green_fill"]
    coat = "#FFF9EE"
    pink = "#F8B4B4"
    return (
        f'<ellipse cx="92" cy="66" rx="18" ry="44" transform="rotate(-10 92 66)" fill="{coat}" stroke="{ink}" stroke-width="5"/>'
        f'<ellipse cx="92" cy="68" rx="8" ry="28" transform="rotate(-10 92 68)" fill="{pink}"/>'
        f'<ellipse cx="148" cy="66" rx="18" ry="44" transform="rotate(10 148 66)" fill="{coat}" stroke="{ink}" stroke-width="5"/>'
        f'<ellipse cx="148" cy="68" rx="8" ry="28" transform="rotate(10 148 68)" fill="{pink}"/>'
        f'<ellipse cx="120" cy="134" rx="58" ry="50" fill="{coat}" stroke="{ink}" stroke-width="5.5"/>'
        f'<circle cx="98" cy="126" r="6" fill="{ink}"/><circle cx="142" cy="126" r="6" fill="{ink}"/>'
        f'<circle cx="96" cy="124" r="2" fill="#FFFFFF"/><circle cx="140" cy="124" r="2" fill="#FFFFFF"/>'
        f'<circle cx="82" cy="142" r="10" fill="{red}" opacity="0.24"/>'
        f'<circle cx="158" cy="142" r="10" fill="{red}" opacity="0.24"/>'
        f'<path d="M114 136 L126 136 L120 144 Z" fill="{pink}" stroke="{ink}" stroke-width="3" stroke-linejoin="round"/>'
        f'<path d="M108 152 Q120 162 132 152" fill="none" stroke="{ink}" stroke-width="3.8" stroke-linecap="round"/>'
        f'<path d="M150 170 L186 156 L170 194 Z" fill="{org}" stroke="{ink}" stroke-width="4" stroke-linejoin="round"/>'
        f'<path d="M174 150 Q186 140 192 152 M176 158 Q192 154 196 166" fill="none" stroke="{grn}" stroke-width="4.5" stroke-linecap="round"/>'
    )


def _p_buddy_owl(c: dict) -> str:
    ink, blu, yel, org = c["ink"], c["crayon_blue_fill"], c["crayon_yellow"], c["crayon_orange_fill"]
    return (
        f'<ellipse cx="120" cy="128" rx="60" ry="66" fill="{blu}" stroke="{ink}" stroke-width="5.5"/>'
        f'<path d="M72 76 L62 50 L94 64 Z" fill="{blu}" stroke="{ink}" stroke-width="4.5" stroke-linejoin="round"/>'
        f'<path d="M168 76 L178 50 L146 64 Z" fill="{blu}" stroke="{ink}" stroke-width="4.5" stroke-linejoin="round"/>'
        f'<ellipse cx="120" cy="154" rx="38" ry="34" fill="#FFF7DF" stroke="{ink}" stroke-width="4"/>'
        f'<path d="M100 146 Q108 154 116 146 M124 146 Q132 154 140 146 M110 162 Q120 170 130 162" '
        f'fill="none" stroke="{blu}" stroke-width="3.5" stroke-linecap="round"/>'
        f'<circle cx="96" cy="106" r="22" fill="#FFFFFF" stroke="{yel}" stroke-width="6"/>'
        f'<circle cx="144" cy="106" r="22" fill="#FFFFFF" stroke="{yel}" stroke-width="6"/>'
        f'<line x1="118" y1="106" x2="122" y2="106" stroke="{ink}" stroke-width="4"/>'
        f'<circle cx="96" cy="106" r="8" fill="{ink}"/><circle cx="144" cy="106" r="8" fill="{ink}"/>'
        f'<circle cx="93" cy="103" r="2.8" fill="#FFFFFF"/><circle cx="141" cy="103" r="2.8" fill="#FFFFFF"/>'
        f'<path d="M112 118 L128 118 L120 132 Z" fill="{org}" stroke="{ink}" stroke-width="3.5" stroke-linejoin="round"/>'
    )


def _p_buddy_turtle(c: dict) -> str:
    ink, grn, yel = c["ink"], c["crayon_green_fill"], c["crayon_yellow"]
    mint = "#7CC98B"
    return (
        f'<ellipse cx="176" cy="134" rx="24" ry="20" fill="{mint}" stroke="{ink}" stroke-width="5"/>'
        f'<circle cx="184" cy="128" r="4.5" fill="{ink}"/><circle cx="183" cy="127" r="1.5" fill="#FFFFFF"/>'
        f'<path d="M174 142 Q184 148 192 142" fill="none" stroke="{ink}" stroke-width="3.5" stroke-linecap="round"/>'
        f'<path d="M52 152 Q56 76 116 76 Q172 76 172 152 Z" fill="{grn}" stroke="{ink}" stroke-width="5.5" stroke-linejoin="round"/>'
        f'<polygon points="114,94 134,110 126,134 102,134 94,110" fill="{yel}" stroke="{ink}" stroke-width="3.5" opacity="0.88"/>'
        f'<rect x="68" y="152" width="24" height="24" rx="10" fill="{mint}" stroke="{ink}" stroke-width="4.5"/>'
        f'<rect x="134" y="152" width="24" height="24" rx="10" fill="{mint}" stroke="{ink}" stroke-width="4.5"/>'
        f'<path d="M50 152 L176 152" stroke="{ink}" stroke-width="5.5" stroke-linecap="round"/>'
    )


def _p_buddy_cat(c: dict) -> str:
    ink, yel, org, red = c["ink"], c["crayon_yellow"], c["crayon_orange_fill"], c["crayon_red_fill"]
    return (
        f'<path d="M72 96 L64 52 L104 76 Z" fill="{yel}" stroke="{ink}" stroke-width="5" stroke-linejoin="round"/>'
        f'<path d="M168 96 L176 52 L136 76 Z" fill="{yel}" stroke="{ink}" stroke-width="5" stroke-linejoin="round"/>'
        f'<ellipse cx="120" cy="126" rx="60" ry="52" fill="{yel}" stroke="{ink}" stroke-width="5.5"/>'
        f'<path d="M110 78 L110 92 M120 75 L120 94 M130 78 L130 92" stroke="{org}" stroke-width="5" stroke-linecap="round"/>'
        f'<circle cx="96" cy="120" r="6" fill="{ink}"/><circle cx="144" cy="120" r="6" fill="{ink}"/>'
        f'<circle cx="94" cy="118" r="2" fill="#FFFFFF"/><circle cx="142" cy="118" r="2" fill="#FFFFFF"/>'
        f'<path d="M114 130 L126 130 L120 137 Z" fill="{red}" stroke="{ink}" stroke-width="2.5"/>'
        f'<path d="M108 144 Q114 150 120 144 Q126 150 132 144" fill="none" stroke="{ink}" stroke-width="3.5" stroke-linecap="round"/>'
        f'<path d="M50 124 L74 128 M48 138 L74 136 M190 124 L166 128 M192 138 L166 136" '
        f'stroke="{ink}" stroke-width="3.5" stroke-linecap="round"/>'
    )


def _p_buddy_bird(c: dict) -> str:
    ink, blu, yel, org = c["ink"], c["crayon_blue_fill"], c["crayon_yellow"], c["crayon_orange_fill"]
    return (
        f'<path d="M46 118 L76 106 L74 134 Z" fill="{blu}" stroke="{ink}" stroke-width="4.5" stroke-linejoin="round"/>'
        f'<ellipse cx="122" cy="122" rx="54" ry="44" fill="{blu}" stroke="{ink}" stroke-width="5.5"/>'
        f'<path d="M88 122 Q112 96 140 124 Q112 146 88 122 Z" fill="{yel}" stroke="{ink}" stroke-width="4.5"/>'
        f'<circle cx="152" cy="108" r="6" fill="{ink}"/><circle cx="150" cy="106" r="2" fill="#FFFFFF"/>'
        f'<path d="M174 114 L198 122 L174 130 Z" fill="{org}" stroke="{ink}" stroke-width="4" stroke-linejoin="round"/>'
        f'<path d="M108 166 L108 188 M100 188 L116 188 M134 166 L134 188 M126 188 L142 188" '
        f'stroke="{org}" stroke-width="5" stroke-linecap="round"/>'
    )


def _p_buddy_robot(c: dict) -> str:
    ink, blu, yel, red, grn = c["ink"], c["crayon_blue_fill"], c["crayon_yellow"], c["crayon_red_fill"], c["crayon_green_fill"]
    return (
        f'<line x1="120" y1="54" x2="120" y2="76" stroke="{ink}" stroke-width="5" stroke-linecap="round"/>'
        f'<circle cx="120" cy="48" r="10" fill="{red}" stroke="{ink}" stroke-width="4"/>'
        f'<rect x="66" y="76" width="108" height="74" rx="22" fill="{blu}" stroke="{ink}" stroke-width="5.5"/>'
        f'<rect x="82" y="92" width="76" height="34" rx="12" fill="#FFFDF7" stroke="{ink}" stroke-width="4"/>'
        f'<circle cx="104" cy="109" r="7" fill="{ink}"/><circle cx="136" cy="109" r="7" fill="{ink}"/>'
        f'<circle cx="102" cy="107" r="2.2" fill="{yel}"/><circle cx="134" cy="107" r="2.2" fill="{yel}"/>'
        f'<path d="M104 136 Q120 144 136 136" fill="none" stroke="#FFFFFF" stroke-width="4" stroke-linecap="round"/>'
        f'<rect x="78" y="154" width="84" height="44" rx="14" fill="{yel}" stroke="{ink}" stroke-width="5"/>'
        f'<circle cx="104" cy="176" r="9" fill="{red}" stroke="{ink}" stroke-width="3.5"/>'
        f'<circle cx="136" cy="176" r="9" fill="{grn}" stroke="{ink}" stroke-width="3.5"/>'
    )


# ---------------------------------------------------------------- Original Storybook & Science Props (20)

def _p_sun_smile(c: dict) -> str:
    ink, yel, org, red = c["ink"], c["crayon_yellow"], c["crayon_orange_fill"], c["crayon_red_fill"]
    rays = []
    for i in range(10):
        ang = i * math.pi / 5
        x1, y1 = 120 + 62 * math.cos(ang), 120 + 62 * math.sin(ang)
        x2, y2 = 120 + 86 * math.cos(ang), 120 + 86 * math.sin(ang)
        rays.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{org}" stroke-width="7" stroke-linecap="round"/>')
    return (
        "".join(rays)
        + f'<circle cx="120" cy="120" r="48" fill="{yel}" stroke="{ink}" stroke-width="5.5"/>'
        f'<circle cx="104" cy="112" r="5.5" fill="{ink}"/><circle cx="136" cy="112" r="5.5" fill="{ink}"/>'
        f'<circle cx="92" cy="126" r="8" fill="{red}" opacity="0.28"/><circle cx="148" cy="126" r="8" fill="{red}" opacity="0.28"/>'
        f'<path d="M106 130 Q120 142 134 130" fill="none" stroke="{ink}" stroke-width="4.2" stroke-linecap="round"/>'
    )


def _p_cloud_fluffy(c: dict) -> str:
    ink, blu = c["ink"], c["crayon_blue_fill"]
    return (
        f'<path d="M62 152 Q42 152 44 128 Q44 106 68 104 Q76 74 110 74 Q142 74 152 98 '
        f'Q184 96 190 124 Q194 152 168 152 Z" fill="#FFFFFF" stroke="{blu}" stroke-width="6" stroke-linejoin="round"/>'
        + _pencil_hatch(64, 114, 172, 146, blu, step=12, opacity=0.14)
        + f'<circle cx="104" cy="122" r="4.5" fill="{ink}"/><circle cx="136" cy="122" r="4.5" fill="{ink}"/>'
        f'<path d="M112 134 Q120 140 128 134" fill="none" stroke="{ink}" stroke-width="3.5" stroke-linecap="round"/>'
    )


def _p_raindrop_pair(c: dict) -> str:
    ink, blu = c["ink"], c["crayon_blue_fill"]
    sky = "#7DB7F5"
    return (
        f'<path d="M88 54 C60 96 54 122 54 136 A34 34 0 0 0 122 136 C122 122 116 96 88 54 Z" '
        f'fill="{blu}" stroke="{ink}" stroke-width="5" stroke-linejoin="round"/>'
        f'<path d="M74 128 Q76 144 88 150" fill="none" stroke="#FFFFFF" stroke-width="4.5" stroke-linecap="round" opacity="0.78"/>'
        f'<path d="M156 84 C134 118 130 138 130 150 A26 26 0 0 0 182 150 C182 138 178 118 156 84 Z" '
        f'fill="{sky}" stroke="{ink}" stroke-width="4.5" stroke-linejoin="round"/>'
        f'<path d="M146 144 Q148 154 156 158" fill="none" stroke="#FFFFFF" stroke-width="4" stroke-linecap="round" opacity="0.82"/>'
    )


def _p_rainbow_arc(c: dict) -> str:
    red, yel, blu, grn = c["crayon_red_fill"], c["crayon_yellow"], c["crayon_blue_fill"], c["crayon_green_fill"]
    return (
        f'<path d="M46 162 A74 74 0 0 1 194 162" fill="none" stroke="{red}" stroke-width="14" stroke-linecap="round"/>'
        f'<path d="M60 162 A60 60 0 0 1 180 162" fill="none" stroke="{yel}" stroke-width="14" stroke-linecap="round"/>'
        f'<path d="M74 162 A46 46 0 0 1 166 162" fill="none" stroke="{grn}" stroke-width="14" stroke-linecap="round"/>'
        f'<path d="M88 162 A32 32 0 0 1 152 162" fill="none" stroke="{blu}" stroke-width="13" stroke-linecap="round"/>'
        f'<circle cx="54" cy="166" r="18" fill="#FFFFFF" stroke="{c["ink"]}" stroke-width="4"/>'
        f'<circle cx="186" cy="166" r="18" fill="#FFFFFF" stroke="{c["ink"]}" stroke-width="4"/>'
    )


def _p_seedling_pot(c: dict) -> str:
    ink, grn, org = c["ink"], c["crayon_green_fill"], c["crayon_orange_fill"]
    terra = "#D96B43"
    return (
        f'<path d="M120 134 Q120 96 120 82" fill="none" stroke="{grn}" stroke-width="7" stroke-linecap="round"/>'
        f'<path d="M120 98 Q82 64 68 92 Q86 116 120 98 Z" fill="{grn}" stroke="{ink}" stroke-width="4.5" stroke-linejoin="round"/>'
        f'<path d="M120 90 Q158 54 174 84 Q154 108 120 90 Z" fill="#4BAE66" stroke="{ink}" stroke-width="4.5" stroke-linejoin="round"/>'
        f'<rect x="74" y="132" width="92" height="18" rx="6" fill="{terra}" stroke="{ink}" stroke-width="4.5"/>'
        f'<path d="M84 150 L156 150 L146 196 L94 196 Z" fill="{org}" stroke="{ink}" stroke-width="5" stroke-linejoin="round"/>'
        f'<circle cx="108" cy="172" r="4" fill="{ink}"/><circle cx="132" cy="172" r="4" fill="{ink}"/>'
        f'<path d="M113 181 Q120 187 127 181" fill="none" stroke="{ink}" stroke-width="3.2" stroke-linecap="round"/>'
    )


def _p_flower_daisy(c: dict) -> str:
    ink, yel, red, grn = c["ink"], c["crayon_yellow"], c["crayon_red_fill"], c["crayon_green_fill"]
    petals = []
    for i in range(8):
        ang = i * math.pi / 4
        px, py = 120 + 38 * math.cos(ang), 102 + 38 * math.sin(ang)
        petals.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="20" fill="#FFFFFF" stroke="{red}" stroke-width="4.5"/>')
    return (
        f'<path d="M120 132 L120 198" stroke="{grn}" stroke-width="8" stroke-linecap="round"/>'
        f'<path d="M120 168 Q154 152 162 172 Q144 186 120 168 Z" fill="{grn}" stroke="{ink}" stroke-width="4"/>'
        + "".join(petals)
        + f'<circle cx="120" cy="102" r="24" fill="{yel}" stroke="{ink}" stroke-width="4.5"/>'
        f'<circle cx="112" cy="98" r="3.5" fill="{ink}"/><circle cx="128" cy="98" r="3.5" fill="{ink}"/>'
        f'<path d="M113 108 Q120 114 127 108" fill="none" stroke="{ink}" stroke-width="3" stroke-linecap="round"/>'
    )


def _p_tree_apple(c: dict) -> str:
    ink, grn, red = c["ink"], c["crayon_green_fill"], c["crayon_red_fill"]
    return (
        f'<rect x="104" y="136" width="32" height="60" rx="8" fill="#A66B3F" stroke="{ink}" stroke-width="5"/>'
        f'<circle cx="90" cy="112" r="38" fill="{grn}" stroke="{ink}" stroke-width="5"/>'
        f'<circle cx="150" cy="112" r="38" fill="{grn}" stroke="{ink}" stroke-width="5"/>'
        f'<circle cx="120" cy="84" r="42" fill="#2E8E52" stroke="{ink}" stroke-width="5"/>'
        f'<circle cx="94" cy="104" r="10" fill="{red}" stroke="{ink}" stroke-width="3.5"/>'
        f'<circle cx="144" cy="116" r="10" fill="{red}" stroke="{ink}" stroke-width="3.5"/>'
        f'<circle cx="122" cy="78" r="10" fill="{red}" stroke="{ink}" stroke-width="3.5"/>'
    )


def _p_butterfly_wing(c: dict) -> str:
    ink, org, yel, blu = c["ink"], c["crayon_orange_fill"], c["crayon_yellow"], c["crayon_blue_fill"]
    return (
        f'<ellipse cx="80" cy="102" rx="36" ry="30" transform="rotate(-18 80 102)" fill="{org}" stroke="{ink}" stroke-width="5"/>'
        f'<ellipse cx="160" cy="102" rx="36" ry="30" transform="rotate(18 160 102)" fill="{org}" stroke="{ink}" stroke-width="5"/>'
        f'<ellipse cx="88" cy="148" rx="26" ry="22" transform="rotate(14 88 148)" fill="{yel}" stroke="{ink}" stroke-width="4.5"/>'
        f'<ellipse cx="152" cy="148" rx="26" ry="22" transform="rotate(-14 152 148)" fill="{yel}" stroke="{ink}" stroke-width="4.5"/>'
        f'<circle cx="78" cy="100" r="10" fill="{blu}"/><circle cx="162" cy="100" r="10" fill="{blu}"/>'
        f'<rect x="112" y="84" width="16" height="84" rx="8" fill="{ink}"/>'
        f'<path d="M116 84 Q102 58 92 64 M124 84 Q138 58 148 64" fill="none" stroke="{ink}" stroke-width="4" stroke-linecap="round"/>'
    )


def _p_honeybee(c: dict) -> str:
    ink, yel, blu = c["ink"], c["crayon_yellow"], c["crayon_blue_fill"]
    return (
        f'<ellipse cx="102" cy="86" rx="24" ry="18" transform="rotate(-20 102 86)" fill="#EEF6FF" stroke="{blu}" stroke-width="4"/>'
        f'<ellipse cx="138" cy="86" rx="24" ry="18" transform="rotate(20 138 86)" fill="#EEF6FF" stroke="{blu}" stroke-width="4"/>'
        f'<ellipse cx="120" cy="132" rx="54" ry="38" fill="{yel}" stroke="{ink}" stroke-width="5.5"/>'
        f'<path d="M96 98 L96 166 M120 94 L120 170" stroke="{ink}" stroke-width="11"/>'
        f'<circle cx="150" cy="124" r="5" fill="{ink}"/>'
        f'<path d="M144 140 Q152 146 160 140" fill="none" stroke="{ink}" stroke-width="3.5" stroke-linecap="round"/>'
    )


def _p_earth_globe(c: dict) -> str:
    ink, blu, grn = c["ink"], c["crayon_blue_fill"], c["crayon_green_fill"]
    return (
        f'<circle cx="120" cy="120" r="68" fill="{blu}" stroke="{ink}" stroke-width="5.5"/>'
        f'<path d="M76 86 Q104 72 114 96 Q118 118 92 128 Q68 122 76 86 Z" fill="{grn}" stroke="{ink}" stroke-width="3.5"/>'
        f'<path d="M134 106 Q164 98 172 126 Q162 158 134 154 Q122 134 134 106 Z" fill="{grn}" stroke="{ink}" stroke-width="3.5"/>'
        f'<path d="M84 152 Q104 146 116 164 Q102 178 82 168 Z" fill="#4BAE66" stroke="{ink}" stroke-width="3"/>'
    )


def _p_rocket_crayon(c: dict) -> str:
    ink, red, blu, yel = c["ink"], c["crayon_red_fill"], c["crayon_blue_fill"], c["crayon_yellow"]
    return (
        f'<path d="M120 42 Q158 76 154 150 L86 150 Q82 76 120 42 Z" fill="#FFFDF7" stroke="{ink}" stroke-width="5.5" stroke-linejoin="round"/>'
        f'<path d="M120 42 Q142 62 148 86 L92 86 Q98 62 120 42 Z" fill="{red}" stroke="{ink}" stroke-width="4.5"/>'
        f'<circle cx="120" cy="114" r="18" fill="{blu}" stroke="{ink}" stroke-width="4.5"/>'
        f'<path d="M86 126 L56 156 L86 154 Z" fill="{red}" stroke="{ink}" stroke-width="4.5" stroke-linejoin="round"/>'
        f'<path d="M154 126 L184 156 L154 154 Z" fill="{red}" stroke="{ink}" stroke-width="4.5" stroke-linejoin="round"/>'
        f'<path d="M102 154 L120 198 L138 154 Z" fill="{yel}" stroke="{c["crayon_orange_fill"]}" stroke-width="4.5" stroke-linejoin="round"/>'
    )


def _p_star_cluster(c: dict) -> str:
    ink, yel, red, blu = c["ink"], c["crayon_yellow"], c["crayon_red_fill"], c["crayon_blue_fill"]
    return (
        f'<polygon points="116,46 132,92 180,92 142,120 156,166 116,138 76,166 90,120 52,92 100,92" '
        f'fill="{yel}" stroke="{ink}" stroke-width="5" stroke-linejoin="round"/>'
        f'<polygon points="174,142 181,158 198,158 184,168 189,184 174,174 159,184 164,168 150,158 167,158" '
        f'fill="{red}" stroke="{ink}" stroke-width="3.5" stroke-linejoin="round"/>'
        f'<circle cx="64" cy="166" r="10" fill="{blu}" stroke="{ink}" stroke-width="3.5"/>'
    )


def _p_moon_crescent(c: dict) -> str:
    ink, yel, blu = c["ink"], c["crayon_yellow"], c["crayon_blue_fill"]
    return (
        f'<path d="M148 58 A64 64 0 1 0 166 172 A48 48 0 1 1 148 58 Z" '
        f'fill="{yel}" stroke="{ink}" stroke-width="5.5" stroke-linejoin="round"/>'
        f'<polygon points="164,76 170,90 185,90 173,99 177,114 164,105 151,114 155,99 143,90 158,90" '
        f'fill="{blu}" stroke="{ink}" stroke-width="3.5" stroke-linejoin="round"/>'
    )


def _p_open_storybook(c: dict) -> str:
    ink, red, blu, yel = c["ink"], c["crayon_red_fill"], c["crayon_blue_fill"], c["crayon_yellow"]
    return (
        f'<path d="M44 74 Q82 60 120 76 Q158 60 196 74 L192 174 Q156 162 120 176 Q84 162 48 174 Z" '
        f'fill="#FFFDF7" stroke="{ink}" stroke-width="5.5" stroke-linejoin="round"/>'
        f'<path d="M120 76 L120 176" stroke="{ink}" stroke-width="4.5"/>'
        f'<rect x="62" y="92" width="42" height="32" rx="6" fill="{yel}" stroke="{ink}" stroke-width="3.5"/>'
        f'<path d="M62 140 L104 140 M62 154 L96 154" stroke="{blu}" stroke-width="5" stroke-linecap="round"/>'
        f'<path d="M136 96 L178 96 M136 114 L178 114 M136 132 L172 132 M136 150 L166 150" '
        f'stroke="{ink}" stroke-width="4.5" stroke-linecap="round" opacity="0.72"/>'
        f'<path d="M150 64 L150 100 L160 92 L170 100 L170 64 Z" fill="{red}" stroke="{ink}" stroke-width="3.5"/>'
    )


def _p_crayon_box(c: dict) -> str:
    ink, red, yel, blu, grn = c["ink"], c["crayon_red_fill"], c["crayon_yellow"], c["crayon_blue_fill"], c["crayon_green_fill"]
    cols = ((66, red), (94, yel), (122, blu), (150, grn))
    sticks = []
    for x, col in cols:
        sticks.append(
            f'<polygon points="{x+10},48 {x+20},74 {x},74" fill="{col}" stroke="{ink}" stroke-width="3.5" stroke-linejoin="round"/>'
            f'<rect x="{x}" y="74" width="20" height="58" fill="{col}" stroke="{ink}" stroke-width="3.5"/>'
        )
    return (
        "".join(sticks)
        + f'<rect x="52" y="114" width="136" height="76" rx="12" fill="{yel}" stroke="{ink}" stroke-width="5.5"/>'
        f'<path d="M68 144 Q120 162 172 144" fill="none" stroke="{red}" stroke-width="8" stroke-linecap="round"/>'
        f'<path d="M74 166 L166 166" stroke="{grn}" stroke-width="6" stroke-linecap="round"/>'
    )


def _p_magnifying_glass(c: dict) -> str:
    ink, blu, org = c["ink"], c["crayon_blue_fill"], c["crayon_orange_fill"]
    return (
        f'<line x1="146" y1="146" x2="188" y2="188" stroke="{org}" stroke-width="18" stroke-linecap="round"/>'
        f'<line x1="146" y1="146" x2="188" y2="188" stroke="{ink}" stroke-width="5" stroke-linecap="round"/>'
        f'<circle cx="106" cy="106" r="50" fill="#E9F4FF" stroke="{blu}" stroke-width="11"/>'
        f'<circle cx="106" cy="106" r="50" fill="none" stroke="{ink}" stroke-width="4.5"/>'
        f'<path d="M82 88 Q94 74 114 78" fill="none" stroke="#FFFFFF" stroke-width="6" stroke-linecap="round"/>'
    )


def _p_lightbulb_idea(c: dict) -> str:
    ink, yel, org, blu = c["ink"], c["crayon_yellow"], c["crayon_orange_fill"], c["crayon_blue_fill"]
    return (
        f'<path d="M120 44 L120 58 M62 72 L74 82 M178 72 L166 82 M52 120 L66 120 M188 120 L174 120" '
        f'stroke="{org}" stroke-width="6" stroke-linecap="round"/>'
        f'<path d="M82 114 A38 38 0 1 1 158 114 Q156 138 140 152 L100 152 Q84 138 82 114 Z" '
        f'fill="{yel}" stroke="{ink}" stroke-width="5.5" stroke-linejoin="round"/>'
        f'<rect x="98" y="152" width="44" height="28" rx="8" fill="{blu}" stroke="{ink}" stroke-width="4.5"/>'
        f'<line x1="104" y1="166" x2="136" y2="166" stroke="#FFFFFF" stroke-width="4" stroke-linecap="round"/>'
    )


def _p_paper_boat(c: dict) -> str:
    ink, blu, red, yel = c["ink"], c["crayon_blue_fill"], c["crayon_red_fill"], c["crayon_yellow"]
    return (
        f'<polygon points="120,56 76,134 164,134" fill="#FFFFFF" stroke="{ink}" stroke-width="5" stroke-linejoin="round"/>'
        f'<polygon points="120,56 120,134 158,134" fill="{yel}" stroke="{ink}" stroke-width="4" stroke-linejoin="round"/>'
        f'<polygon points="46,134 194,134 168,172 72,172" fill="{red}" stroke="{ink}" stroke-width="5" stroke-linejoin="round"/>'
        f'<path d="M44 186 Q64 176 84 186 Q104 196 124 186 Q144 176 164 186 Q184 196 198 186" '
        f'fill="none" stroke="{blu}" stroke-width="6" stroke-linecap="round"/>'
    )


def _p_lantern_house(c: dict) -> str:
    ink, red, yel, blu = c["ink"], c["crayon_red_fill"], c["crayon_yellow"], c["crayon_blue_fill"]
    return (
        f'<polygon points="120,52 54,114 186,114" fill="{red}" stroke="{ink}" stroke-width="5.5" stroke-linejoin="round"/>'
        f'<rect x="68" y="114" width="104" height="78" rx="8" fill="#FFF7DF" stroke="{ink}" stroke-width="5.5"/>'
        f'<rect x="104" y="140" width="32" height="52" rx="6" fill="{blu}" stroke="{ink}" stroke-width="4"/>'
        f'<rect x="80" y="128" width="20" height="20" rx="4" fill="{yel}" stroke="{ink}" stroke-width="3.5"/>'
        f'<rect x="140" y="128" width="20" height="20" rx="4" fill="{yel}" stroke="{ink}" stroke-width="3.5"/>'
    )


def _p_trophy_star(c: dict) -> str:
    ink, yel, org, red = c["ink"], c["crayon_yellow"], c["crayon_orange_fill"], c["crayon_red_fill"]
    return (
        f'<path d="M74 72 Q46 76 52 106 Q58 128 84 126" fill="none" stroke="{org}" stroke-width="8" stroke-linecap="round"/>'
        f'<path d="M166 72 Q194 76 188 106 Q182 128 156 126" fill="none" stroke="{org}" stroke-width="8" stroke-linecap="round"/>'
        f'<path d="M74 62 L166 62 L156 130 Q120 156 84 130 Z" fill="{yel}" stroke="{ink}" stroke-width="5.5" stroke-linejoin="round"/>'
        f'<rect x="108" y="142" width="24" height="26" fill="{org}" stroke="{ink}" stroke-width="4.5"/>'
        f'<rect x="82" y="168" width="76" height="20" rx="6" fill="{red}" stroke="{ink}" stroke-width="4.5"/>'
        f'<polygon points="120,76 126,92 143,92 129,102 134,118 120,108 106,118 111,102 97,92 114,92" fill="#FFFFFF" stroke="{ink}" stroke-width="2.5"/>'
    )


PROP_SPECS: dict[str, tuple] = {
    # Original friendly characters (8)
    "buddy_bear": (_p_buddy_bear, "tint_yellow", "crayon_orange", 11),
    "buddy_fox": (_p_buddy_fox, "tint_green", "crayon_orange", 13),
    "buddy_bunny": (_p_buddy_bunny, "tint_red", "crayon_red", 17),
    "buddy_owl": (_p_buddy_owl, "tint_blue", "crayon_blue", 19),
    "buddy_turtle": (_p_buddy_turtle, "tint_green", "crayon_green", 23),
    "buddy_cat": (_p_buddy_cat, "tint_yellow", "crayon_yellow", 29),
    "buddy_bird": (_p_buddy_bird, "tint_blue", "crayon_blue", 31),
    "buddy_robot": (_p_buddy_robot, "tint_blue", "crayon_red", 37),
    # Original storybook & science props (20)
    "sun_smile": (_p_sun_smile, "tint_yellow", "crayon_orange", 41),
    "cloud_fluffy": (_p_cloud_fluffy, "tint_blue", "crayon_blue", 43),
    "raindrop_pair": (_p_raindrop_pair, "tint_blue", "crayon_blue", 47),
    "rainbow_arc": (_p_rainbow_arc, "tint_yellow", "crayon_red", 53),
    "seedling_pot": (_p_seedling_pot, "tint_green", "crayon_green", 59),
    "flower_daisy": (_p_flower_daisy, "tint_red", "crayon_red", 61),
    "tree_apple": (_p_tree_apple, "tint_green", "crayon_green", 67),
    "butterfly_wing": (_p_butterfly_wing, "tint_yellow", "crayon_orange", 71),
    "honeybee": (_p_honeybee, "tint_yellow", "crayon_yellow", 73),
    "earth_globe": (_p_earth_globe, "tint_blue", "crayon_green", 79),
    "rocket_crayon": (_p_rocket_crayon, "tint_red", "crayon_red", 83),
    "star_cluster": (_p_star_cluster, "tint_yellow", "crayon_yellow", 89),
    "moon_crescent": (_p_moon_crescent, "tint_blue", "crayon_blue", 97),
    "open_storybook": (_p_open_storybook, "tint_yellow", "crayon_blue", 101),
    "crayon_box": (_p_crayon_box, "tint_red", "crayon_red", 103),
    "magnifying_glass": (_p_magnifying_glass, "tint_blue", "crayon_blue", 107),
    "lightbulb_idea": (_p_lightbulb_idea, "tint_yellow", "crayon_orange", 109),
    "paper_boat": (_p_paper_boat, "tint_blue", "crayon_red", 113),
    "lantern_house": (_p_lantern_house, "tint_red", "crayon_red", 127),
    "trophy_star": (_p_trophy_star, "tint_yellow", "crayon_orange", 131),
}


def prop_svg(name: str, pal: dict) -> str:
    """Return a complete crayon-sticker SVG for a built-in prop name."""
    fn, tint_key, ring_key, seed = PROP_SPECS.get(name, PROP_SPECS["open_storybook"])
    return _sticker_wrap(fn(pal), pal, tint_key=tint_key, ring_key=ring_key, seed=seed)


# ---------------------------------------------------------------- Crayon Doodles & Margin Ornaments

def crayon_star_svg(color: str, size: int = 28) -> str:
    return (
        f'<svg viewBox="0 0 36 36" width="{size}" height="{size}" aria-hidden="true">'
        f'<polygon points="18,3 22,13 33,13 24,20 27,31 18,24 9,31 12,20 3,13 14,13" '
        f'fill="{color}" stroke="#222A3A" stroke-width="2.2" stroke-linejoin="round"/></svg>'
    )


def crayon_arrow_svg(color: str) -> str:
    return (
        f'<svg viewBox="0 0 64 28" width="54" height="24" aria-hidden="true">'
        f'<path d="M4 16 Q28 7 54 14 M44 6 L56 14 L44 22" fill="none" stroke="{color}" '
        f'stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    )


def crayon_loop_svg(color: str, w: int = 300, h: int = 128) -> str:
    return (
        f'<svg viewBox="0 0 {w} {h}" width="100%" height="100%" preserveAspectRatio="none" aria-hidden="true">'
        f'<path d="M22 {h*0.58:.1f} C14 {h*0.12:.1f}, {w*0.86:.1f} {h*0.04:.1f}, {w-16} {h*0.48:.1f} '
        f'C{w-6} {h*0.92:.1f}, {w*0.16:.1f} {h*0.98:.1f}, 26 {h*0.64:.1f}" '
        f'fill="none" stroke="{color}" stroke-width="6.2" stroke-linecap="round" opacity="0.88"/>'
        f'<path d="M28 {h*0.52:.1f} C24 {h*0.16:.1f}, {w*0.82:.1f} {h*0.10:.1f}, {w-20} {h*0.52:.1f}" '
        f'fill="none" stroke="{color}" stroke-width="3.2" stroke-dasharray="12 8" stroke-linecap="round" opacity="0.52"/></svg>'
    )


def rainbow_ribbon_svg(pal: dict, width: int) -> str:
    """Four-color wavy wax-crayon top border ribbon matching the Crayon Kids family."""
    seg = width / 4.0
    cols = (pal["crayon_red_fill"], pal["crayon_yellow"], pal["crayon_blue_fill"], pal["crayon_green_fill"])
    paths = []
    for i, col in enumerate(cols):
        x0 = i * seg
        xm = x0 + seg * 0.5
        x1 = (i + 1) * seg + 12
        paths.append(
            f'<path d="M{x0:.1f},14 Q{xm:.1f},2 {x1:.1f},14" fill="none" stroke="{col}" '
            f'stroke-width="11" stroke-linecap="round" opacity="0.90"/>'
            f'<path d="M{x0+8:.1f},16 Q{xm:.1f},6 {x1-8:.1f},16" fill="none" stroke="{col}" '
            f'stroke-width="4" stroke-dasharray="14 9" stroke-linecap="round" opacity="0.50"/>'
        )
    return (
        f'<svg class="ck-ribbon" viewBox="0 0 {width} 26" width="{width}" height="26" '
        f'preserveAspectRatio="none" aria-hidden="true">{"".join(paths)}</svg>'
    )


def corner_crayons_svg(pal: dict) -> str:
    """Four small resting wax crayons tucked safely in the bottom-right margin."""
    ink = pal["ink"]
    cols = (pal["crayon_red_fill"], pal["crayon_yellow"], pal["crayon_blue_fill"], pal["crayon_green_fill"])
    items = []
    for i, col in enumerate(cols):
        y = 6 + i * 16
        x = 12 + (i % 2) * 14
        items.append(
            f'<g transform="translate({x},{y}) rotate({-3 + i * 2})">'
            f'<polygon points="0,6 16,1 16,11" fill="{col}" stroke="{ink}" stroke-width="2" stroke-linejoin="round"/>'
            f'<rect x="16" y="1" width="76" height="10" rx="2" fill="{col}" stroke="{ink}" stroke-width="2"/>'
            f'<rect x="30" y="1" width="12" height="10" fill="{ink}" opacity="0.22"/>'
            f'<rect x="66" y="1" width="10" height="10" fill="{ink}" opacity="0.22"/>'
            f"</g>"
        )
    return f'<svg viewBox="0 0 120 76" width="120" height="76" aria-hidden="true">{"".join(items)}</svg>'
