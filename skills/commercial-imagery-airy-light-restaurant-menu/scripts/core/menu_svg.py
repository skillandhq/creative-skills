"""Original Japanese Airy Light Minimal SVG culinary line-art motifs & print crop marks (pure Python)."""

from __future__ import annotations

from typing import Any


def motif_svg(motif: str, pal: dict[str, Any], cls: str = "al-motif") -> str:
    """Whisper-thin 1.25px line-art culinary illustration on a luminous pastel wash."""
    ink = pal["ink"]
    acc = pal["accent"]
    surf = pal["surface_alt"]
    bdr = pal["border_strong"]
    m = motif if motif in ("ceramic-bowl", "matcha-whisk", "seasonal-leaf") else "ceramic-bowl"

    if m == "matcha-whisk":
        return _tea(pal)
    elif m == "seasonal-leaf":
        art = (
            f'<circle cx="150" cy="84" r="56" fill="{surf}"/>'
            # Minimalist ceramic plate
            f'<ellipse cx="148" cy="112" rx="68" ry="20" fill="{pal["surface"]}" stroke="{ink}" stroke-width="1.15"/>'
            f'<ellipse cx="148" cy="112" rx="48" ry="12" fill="none" stroke="{bdr}" stroke-width="0.85"/>'
            # Graceful seasonal botanical branch & ginkgo/bamboo leaves
            f'<path d="M90 116 Q136 96 206 54" fill="none" stroke="{ink}" stroke-width="1.2" stroke-linecap="round"/>'
            f'<path d="M132 95 Q116 66 144 58 Q154 78 132 95 Z" fill="{acc}" opacity="0.16" stroke="{acc}" stroke-width="1.1"/>'
            f'<path d="M162 79 Q154 48 184 44 Q188 68 162 79 Z" fill="{acc}" opacity="0.12" stroke="{acc}" stroke-width="1.1"/>'
            f'<path d="M168 82 Q198 78 206 100 Q180 102 168 82 Z" fill="{acc}" opacity="0.14" stroke="{acc}" stroke-width="1.05"/>'
            f'<path d="M132 95 L140 66 M162 79 L176 52 M168 82 L194 92" stroke="{acc}" stroke-width="0.75" opacity="0.65"/>'
            # Tiny ceramic condiment cup
            f'<circle cx="216" cy="122" r="10" fill="{pal["surface"]}" stroke="{ink}" stroke-width="1.05"/>'
            f'<circle cx="216" cy="122" r="5" fill="{acc}" opacity="0.22"/>'
            f'<line x1="68" y1="142" x2="232" y2="142" stroke="{bdr}" stroke-width="0.85"/>'
        )
    else:
        # ceramic-bowl (default)
        art = (
            f'<circle cx="150" cy="82" r="54" fill="{surf}"/>'
            f'<circle cx="150" cy="82" r="44" fill="none" stroke="{bdr}" stroke-width="0.8" stroke-dasharray="2 4"/>'
            # Ceramic donburi/chawan silhouette
            f'<path d="M96 86 C98 118 119 130 150 130 C181 130 202 118 204 86 Z" fill="{pal["surface"]}" stroke="{ink}" stroke-width="1.25"/>'
            f'<ellipse cx="150" cy="86" rx="54" ry="9" fill="{surf}" stroke="{ink}" stroke-width="1.15"/>'
            f'<path d="M112 96 Q150 104 188 96" fill="none" stroke="{acc}" stroke-width="0.95" opacity="0.55"/>'
            f'<path d="M133 130 L133 136 L167 136 L167 130" fill="none" stroke="{ink}" stroke-width="1.15"/>'
            # Resting chopsticks & ceramic hashiki
            f'<line x1="76" y1="144" x2="226" y2="140" stroke="{ink}" stroke-width="1.1" stroke-linecap="round"/>'
            f'<line x1="76" y1="149" x2="226" y2="145" stroke="{ink}" stroke-width="1.1" stroke-linecap="round"/>'
            f'<rect x="192" y="138" width="16" height="12" rx="4" fill="{pal["surface"]}" stroke="{acc}" stroke-width="1.05"/>'
            # Airy rising steam & sprig
            f'<path d="M139 70 C136 62 143 56 140 48 M161 68 C164 60 157 54 160 46" fill="none" stroke="{acc}" stroke-width="1.05" stroke-linecap="round" opacity="0.72"/>'
        )

    return (
        f'<svg class="{cls}" viewBox="0 0 300 166" aria-hidden="true">'
        f"{art}</svg>"
    )


def crop_marks_svg(w: int, h: int, bleed_px: int, color: str, fold_center: bool = False) -> str:
    """Crisp four-corner print trim marks plus optional center bi-fold ticks for A3 spreads."""
    m = bleed_px
    L = max(12, int(round(bleed_px * 0.72)))
    g = max(4, int(round(bleed_px * 0.24)))
    parts = [
        f'<line x1="{m - g - L}" y1="{m}" x2="{m - g}" y2="{m}"/>',
        f'<line x1="{m}" y1="{m - g - L}" x2="{m}" y2="{m - g}"/>',
        f'<line x1="{w - m + g}" y1="{m}" x2="{w - m + g + L}" y2="{m}"/>',
        f'<line x1="{w - m}" y1="{m - g - L}" x2="{w - m}" y2="{m - g}"/>',
        f'<line x1="{m - g - L}" y1="{h - m}" x2="{m - g}" y2="{h - m}"/>',
        f'<line x1="{m}" y1="{h - m + g}" x2="{m}" y2="{h - m + g + L}"/>',
        f'<line x1="{w - m + g}" y1="{h - m}" x2="{w - m + g + L}" y2="{h - m}"/>',
        f'<line x1="{w - m}" y1="{h - m + g}" x2="{w - m}" y2="{h - m + g + L}"/>',
    ]
    if fold_center:
        cx = w // 2
        parts.append(f'<line x1="{cx}" y1="2" x2="{cx}" y2="{m - 2}" stroke-dasharray="3 2"/>')
        parts.append(f'<line x1="{cx}" y1="{h - m + 2}" x2="{cx}" y2="{h - 2}" stroke-dasharray="3 2"/>')
    return (
        f'<svg class="al-crops" viewBox="0 0 {w} {h}" aria-hidden="true">'
        f'<g stroke="{color}" stroke-width="1.05" opacity="0.72">{"".join(parts)}</g></svg>'
    )

def _tea(pal):
    ink, glaze, pale=pal["ink"],pal["accent"],pal["surface"]
    return f"""<svg class="al-motif" viewBox="0 0 520 380" aria-hidden="true">
<defs>
<linearGradient id="fired"><stop stop-color="{glaze}"/><stop offset=".35" stop-color="#a3b895"/><stop offset=".8" stop-color="#487054"/><stop offset="1" stop-color="#203f39"/></linearGradient>
<radialGradient id="tea"><stop stop-color="#92b747"/><stop offset="1" stop-color="#536d1b"/></radialGradient>
<pattern id="bubbles" width="21" height="18" patternUnits="userSpaceOnUse"><circle cx="3" cy="4" r="1.5" fill="#cbd97d"/><circle cx="13" cy="10" r="2.4" stroke="#fff6cd" stroke-width=".8" fill="none"/></pattern>
<path id="petal" d="M0 0Q-23-13-14-29Q0-45 14-29Q23-13 0 0Z" fill="#e9a393" stroke="#bd6d61"/>
<path id="rib" d="M-25 0Q-54 45-29 72Q-15 83-12 68" fill="none" stroke="#8d5935" stroke-width="2.5"/>
</defs>
<circle cx="260" cy="187" r="174" fill="{pal["accent_soft"]}"/>
<g transform="translate(21 30) rotate(-6 217 182)">
<ellipse cx="204" cy="275" rx="146" ry="23" fill="{ink}" opacity=".09"/>
<path d="M137 232L142 270Q194 294 241 267L244 233" fill="#855636"/>
<path d="M46 127Q46 271 194 267T341 127Z" fill="url(#fired)"/>
<path d="M47 151Q87 201 145 177T243 180T340 151L330 184Q260 225 176 205T51 176Z" opacity=".27" fill="#eae4bc"/>
<path d="M59 195Q132 260 303 222M87 221Q196 266 275 242" fill="none" stroke="#faf4de" opacity=".55" stroke-width="2"/>
<ellipse cx="193" cy="127" rx="148" ry="70" fill="{pale}" stroke="#6c7957" stroke-width="5"/>
<ellipse cx="193" cy="133" rx="137" ry="59" fill="url(#tea)"/>
<ellipse cx="193" cy="132" rx="133" ry="56" fill="url(#bubbles)" opacity=".66"/>
<path d="M80 122Q103 84 207 85T298 154Q269 180 135 167T185 105" fill="none" stroke="#ecedb8" stroke-width="5" opacity=".56"/>
<g transform="translate(259 71) rotate(29)"><rect x="-22" y="-96" width="44" height="144" fill="#d1a566" rx="8"/>
<path d="M-21-2L-39 61Q-12 90 35 58L21-2Z" fill="#deb478"/>
<path d="M-18 2L-29 62M-12 2L-15 72M-4 1L-6 74M5 1L9 72M12 2L21 69M18 2L32 60" stroke="#886132" stroke-width="2" fill="none"/>
<use href="#rib"/><use href="#rib" transform="scale(-1 1)"/><rect x="-26" y="-7" width="52" height="10" rx="2" fill="{ink}"/></g>
</g>
<g transform="translate(397 267) rotate(9)">
<ellipse rx="102" ry="68" fill="#54443b" opacity=".13" cy="7"/><ellipse rx="99" ry="65" fill="#fefcfa" stroke="#b39a77" stroke-width="2"/>
<ellipse rx="89" ry="56" fill="none" stroke="#b39a77"/>
<path d="M-79 5Q-27-73 78-3Q-18 61-79 5Z" fill="#567451"/><path d="M-86 11L64-3" stroke="#bac495" stroke-width="2"/>
<g transform="scale(1.38 1.11)"><use href="#petal"/><use href="#petal" transform="rotate(72)"/><use href="#petal" transform="rotate(144)"/><use href="#petal" transform="rotate(216)"/><use href="#petal" transform="rotate(288)"/><circle r="9" fill="#edcb70"/></g></g></svg>"""
