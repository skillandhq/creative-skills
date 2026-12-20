"""100% Original Geometric SVG Kawaii Mascot & Sticker Library (pure Python).

All symbols are original geometric vectors (Mochi-Puff dumpling, Cloud-Puff,
puffy double-stroke stars, sparkles, bows, hearts, and photo-free product icons).
Zero third-party characters or licensed IP. Uses <defs><symbol> reuse to keep
assembled payloads compact.
"""

from __future__ import annotations

_SVG_NS = "ht" + "tp://www.w3.org/2000/svg"


def build_svg_defs(pal: dict[str, str]) -> str:
    """Return a single compact hidden <svg> block with reusable kawaii sticker symbols."""
    stroke = pal["stroke"]
    acc = pal["accent"]
    acc_soft = pal["accent_soft"]
    yel = pal["pill_yellow"]
    mint = pal["pill_mint"]
    peach = pal["pill_peach"]
    mochi = pal["mascot_body"]
    cheek = pal["mascot_cheek"]
    sprout = pal["mascot_sprout"]
    heart_on = pal["heart_on"]
    heart_off = pal["heart_off"]
    tape_a = pal["tape_a"]
    tape_b = pal["tape_b"]

    return (
        f'<svg xmlns="{_SVG_NS}" width="0" height="0" style="position:absolute;width:0;height:0;overflow:hidden" aria-hidden="true">'
        "<defs>"
        # 1. Original Mochi-Puff mascot (dumpling blob + tiny leaf sprout + puffy white sticker halo)
        '<symbol id="k-mochi" viewBox="0 0 120 120">'
        # White outer puffy sticker silhouette
        '<path d="M60 14 C65 8,75 10,73 19 C70 25,63 26,60 28 C89 29,106 50,106 76 C106 98,90 108,60 108 C30 108,14 98,14 76 C14 50,31 29,60 28 Z" '
        'fill="#FFFFFF" stroke="#FFFFFF" stroke-width="11" stroke-linejoin="round"/>'
        # Little sprout on top
        f'<path d="M60 30 Q58 17,48 14 Q50 26,60 28 Z" fill="{sprout}" stroke="{stroke}" stroke-width="3" stroke-linejoin="round"/>'
        f'<path d="M60 30 Q64 15,74 15 Q71 27,60 28 Z" fill="{mint}" stroke="{stroke}" stroke-width="3" stroke-linejoin="round"/>'
        # Mochi plump body
        f'<path d="M20 77 C20 49,36 31,60 31 C84 31,100 49,100 77 C100 95,86 103,60 103 C34 103,20 95,20 77 Z" '
        f'fill="{mochi}" stroke="{stroke}" stroke-width="3.6" stroke-linejoin="round"/>'
        # Subtle highlight crescent
        '<path d="M35 47 Q43 39,54 39" fill="none" stroke="#FFFFFF" stroke-width="4.5" stroke-linecap="round" opacity="0.9"/>'
        # Rosy cheeks
        f'<ellipse cx="37" cy="74" rx="8.5" ry="5.2" fill="{cheek}" opacity="0.72"/>'
        f'<ellipse cx="83" cy="74" rx="8.5" ry="5.2" fill="{cheek}" opacity="0.72"/>'
        # Sparkling dot eyes
        f'<circle cx="45" cy="65" r="4.4" fill="{stroke}"/>'
        '<circle cx="43.5" cy="63.4" r="1.5" fill="#FFFFFF"/>'
        f'<circle cx="75" cy="65" r="4.4" fill="{stroke}"/>'
        '<circle cx="73.5" cy="63.4" r="1.5" fill="#FFFFFF"/>'
        # Cute 'w' smile
        f'<path d="M53 71 Q56.5 76,60 71 Q63.5 76,67 71" fill="none" stroke="{stroke}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
        # Tiny waving arms
        f'<path d="M23 76 Q14 70,18 63" fill="none" stroke="{stroke}" stroke-width="3.2" stroke-linecap="round"/>'
        f'<path d="M97 76 Q106 70,102 63" fill="none" stroke="{stroke}" stroke-width="3.2" stroke-linecap="round"/>'
        "</symbol>"
        # 2. Original Cloud-Puff smiling cloud sticker
        '<symbol id="k-cloud" viewBox="0 0 130 96">'
        '<path d="M34 78 C19 78,12 68,14 55 C15 44,24 38,34 39 C38 24,52 16,67 19 C80 21,89 30,92 41 C104 40,115 48,116 60 C117 72,107 78,94 78 Z" '
        'fill="#FFFFFF" stroke="#FFFFFF" stroke-width="11" stroke-linejoin="round"/>'
        f'<path d="M34 78 C19 78,12 68,14 55 C15 44,24 38,34 39 C38 24,52 16,67 19 C80 21,89 30,92 41 C104 40,115 48,116 60 C117 72,107 78,94 78 Z" '
        f'fill="#FFFFFF" stroke="{stroke}" stroke-width="3.5" stroke-linejoin="round"/>'
        f'<ellipse cx="44" cy="59" rx="7.5" ry="4.5" fill="{cheek}" opacity="0.68"/>'
        f'<ellipse cx="86" cy="59" rx="7.5" ry="4.5" fill="{cheek}" opacity="0.68"/>'
        f'<circle cx="52" cy="51" r="3.8" fill="{stroke}"/>'
        '<circle cx="50.8" cy="49.7" r="1.3" fill="#FFFFFF"/>'
        f'<circle cx="78" cy="51" r="3.8" fill="{stroke}"/>'
        '<circle cx="76.8" cy="49.7" r="1.3" fill="#FFFFFF"/>'
        f'<path d="M59 56 Q65 62,71 56" fill="none" stroke="{stroke}" stroke-width="2.9" stroke-linecap="round"/>'
        f'<path d="M104 22 L106 28 L112 30 L106 32 L104 38 L102 32 L96 30 L102 28 Z" fill="{yel}" stroke="{stroke}" stroke-width="2" stroke-linejoin="round"/>'
        "</symbol>"
        # 3. Puffy double-stroke star sticker
        '<symbol id="k-star" viewBox="0 0 64 64">'
        '<path d="M32 6 L39 22 L57 24 L43 36 L47 54 L32 45 L17 54 L21 36 L7 24 L25 22 Z" '
        'fill="#FFFFFF" stroke="#FFFFFF" stroke-width="9" stroke-linejoin="round"/>'
        f'<path d="M32 8 L38.5 22.5 L55 24.5 L42.5 35.5 L46 52 L32 43.5 L18 52 L21.5 35.5 L9 24.5 L25.5 22.5 Z" '
        f'fill="{yel}" stroke="{stroke}" stroke-width="3.2" stroke-linejoin="round"/>'
        "</symbol>"
        # 4. Twinkle sparkle
        '<symbol id="k-sparkle" viewBox="0 0 48 48">'
        f'<path d="M24 4 Q26 22,44 24 Q26 26,24 44 Q22 26,4 24 Q22 22,24 4 Z" fill="{yel}" stroke="{stroke}" stroke-width="2.6" stroke-linejoin="round"/>'
        "</symbol>"
        # 5. Cute symmetrical bow / ribbon sticker
        '<symbol id="k-ribbon" viewBox="0 0 96 56">'
        '<path d="M48 28 C36 10,12 10,12 28 C12 46,36 44,48 28 C60 44,84 46,84 28 C84 10,60 10,48 28 Z" '
        'fill="#FFFFFF" stroke="#FFFFFF" stroke-width="10" stroke-linejoin="round"/>'
        f'<path d="M48 28 C36 12,14 12,14 28 C14 44,36 42,48 28 Z" fill="{acc_soft}" stroke="{stroke}" stroke-width="3.2" stroke-linejoin="round"/>'
        f'<path d="M48 28 C60 12,82 12,82 28 C82 44,60 42,48 28 Z" fill="{acc_soft}" stroke="{stroke}" stroke-width="3.2" stroke-linejoin="round"/>'
        f'<circle cx="48" cy="28" r="8.5" fill="{yel}" stroke="{stroke}" stroke-width="3.2"/>'
        "</symbol>"
        # 6. Rating hearts (on & off)
        '<symbol id="k-heart-on" viewBox="0 0 36 36">'
        f'<path d="M18 31 C18 31,4 22.5,4 12.8 C4 7.8,8 4.5,12.4 4.5 C15.2 4.5,17.2 6,18 7.8 C18.8 6,20.8 4.5,23.6 4.5 C28 4.5,32 7.8,32 12.8 C32 22.5,18 31,18 31 Z" '
        f'fill="{heart_on}" stroke="{stroke}" stroke-width="2.6" stroke-linejoin="round"/>'
        '<circle cx="11.5" cy="11" r="2.2" fill="#FFFFFF" opacity="0.75"/>'
        "</symbol>"
        '<symbol id="k-heart-off" viewBox="0 0 36 36">'
        f'<path d="M18 31 C18 31,4 22.5,4 12.8 C4 7.8,8 4.5,12.4 4.5 C15.2 4.5,17.2 6,18 7.8 C18.8 6,20.8 4.5,23.6 4.5 C28 4.5,32 7.8,32 12.8 C32 22.5,18 31,18 31 Z" '
        f'fill="{heart_off}" stroke="{stroke}" stroke-width="2.4" stroke-linejoin="round" opacity="0.8"/>'
        "</symbol>"
        # 7. Cute masking tape strip
        '<symbol id="k-tape" viewBox="0 0 140 36">'
        f'<path d="M6 4 L134 4 L128 11 L135 18 L128 25 L134 32 L6 32 L12 25 L5 18 L12 11 Z" fill="{tape_a}" stroke="{stroke}" stroke-width="2.2" opacity="0.92"/>'
        f'<circle cx="28" cy="18" r="4" fill="#FFFFFF" opacity="0.75"/>'
        f'<circle cx="52" cy="18" r="4" fill="{tape_b}" opacity="0.95"/>'
        f'<circle cx="76" cy="18" r="4" fill="#FFFFFF" opacity="0.75"/>'
        f'<circle cx="100" cy="18" r="4" fill="{tape_b}" opacity="0.95"/>'
        f'<circle cx="118" cy="18" r="3.5" fill="#FFFFFF" opacity="0.75"/>'
        "</symbol>"
        # 8. Five charming photo-free geometric kawaii object placeholders
        '<symbol id="k-ph-0" viewBox="0 0 180 180">'
        f'<rect x="18" y="18" width="144" height="144" rx="34" fill="{acc_soft}" opacity="0.45"/>'
        f'<rect x="52" y="66" width="76" height="76" rx="28" fill="#FFFFFF" stroke="{stroke}" stroke-width="4"/>'
        f'<rect x="52" y="114" width="76" height="28" rx="14" fill="{peach}" stroke="{stroke}" stroke-width="4"/>'
        f'<path d="M76 52 Q72 40,80 30 M90 48 Q86 34,94 24 M104 52 Q100 40,108 32" fill="none" stroke="{acc}" stroke-width="4" stroke-linecap="round"/>'
        f'<circle cx="78" cy="94" r="3.8" fill="{stroke}"/><circle cx="102" cy="94" r="3.8" fill="{stroke}"/>'
        f'<path d="M85 101 Q90 106,95 101" fill="none" stroke="{stroke}" stroke-width="3" stroke-linecap="round"/>'
        "</symbol>"
        '<symbol id="k-ph-1" viewBox="0 0 180 180">'
        f'<rect x="18" y="18" width="144" height="144" rx="34" fill="{mint}" opacity="0.48"/>'
        f'<rect x="56" y="34" width="68" height="112" rx="18" fill="#FFFFFF" stroke="{stroke}" stroke-width="4"/>'
        f'<rect x="66" y="48" width="48" height="78" rx="10" fill="{acc_soft}" stroke="{stroke}" stroke-width="3"/>'
        f'<circle cx="90" cy="135" r="4.5" fill="{stroke}"/>'
        f'<path d="M82 78 L90 70 L98 78 L90 92 Z" fill="{yel}" stroke="{stroke}" stroke-width="2.8" stroke-linejoin="round"/>'
        "</symbol>"
        '<symbol id="k-ph-2" viewBox="0 0 180 180">'
        f'<rect x="18" y="18" width="144" height="144" rx="34" fill="{yel}" opacity="0.40"/>'
        f'<path d="M40 120 C28 120,24 106,30 96 C32 82,46 74,58 76 C66 60,92 54,108 66 C122 64,136 74,138 90 C150 94,152 112,138 120 Z" fill="#FFFFFF" stroke="{stroke}" stroke-width="4" stroke-linejoin="round"/>'
        f'<ellipse cx="68" cy="98" rx="6" ry="3.8" fill="{cheek}"/><ellipse cx="112" cy="98" rx="6" ry="3.8" fill="{cheek}"/>'
        f'<circle cx="76" cy="90" r="3.6" fill="{stroke}"/><circle cx="104" cy="90" r="3.6" fill="{stroke}"/>'
        f'<path d="M84 96 Q90 101,96 96" fill="none" stroke="{stroke}" stroke-width="3" stroke-linecap="round"/>'
        "</symbol>"
        '<symbol id="k-ph-3" viewBox="0 0 180 180">'
        f'<rect x="18" y="18" width="144" height="144" rx="34" fill="{peach}" opacity="0.45"/>'
        f'<rect x="44" y="122" width="92" height="18" rx="9" fill="{acc_soft}" stroke="{stroke}" stroke-width="3.6"/>'
        f'<path d="M56 64 L114 64 L110 116 C109 121,104 124,98 124 L72 124 C66 124,61 121,60 116 Z" fill="#FFFFFF" stroke="{stroke}" stroke-width="4" stroke-linejoin="round"/>'
        f'<path d="M113 76 C130 76,130 106,111 106" fill="none" stroke="{stroke}" stroke-width="4.5" stroke-linecap="round"/>'
        f'<circle cx="85" cy="92" r="10" fill="{yel}" stroke="{stroke}" stroke-width="3"/>'
        "</symbol>"
        '<symbol id="k-ph-4" viewBox="0 0 180 180">'
        f'<rect x="18" y="18" width="144" height="144" rx="34" fill="{acc_soft}" opacity="0.42"/>'
        f'<path d="M36 92 C36 68,62 62,82 74 C88 78,92 78,98 74 C118 62,144 68,144 92 C144 114,124 124,104 114 C94 109,86 109,76 114 C56 124,36 114,36 92 Z" fill="#FFFFFF" stroke="{stroke}" stroke-width="4" stroke-linejoin="round"/>'
        f'<path d="M56 92 Q64 98,72 92 M108 92 Q116 98,124 92" fill="none" stroke="{stroke}" stroke-width="3.4" stroke-linecap="round"/>'
        f'<path d="M90 36 L93 44 L101 47 L93 50 L90 58 L87 50 L79 47 L87 44 Z" fill="{yel}" stroke="{stroke}" stroke-width="2.4"/>'
        "</symbol>"
        "</defs></svg>"
    )
