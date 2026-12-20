"""Pure HTML/CSS templates for Japanese Airy Light Minimal Restaurant Menu across 5 formats (pure Python)."""

from __future__ import annotations

import html as html_lib
from typing import Any

from .menu_svg import crop_marks_svg, motif_svg
from .styles import CHAPTER_NUMERALS_CJK, FORMATS, UI_COPY


def _esc(text: Any) -> str:
    return html_lib.escape(str(text or ""), quote=True)


def _chapter_mark(idx: int, lang: str) -> str:
    if lang in ("zh", "ja"):
        return CHAPTER_NUMERALS_CJK[idx] if idx < len(CHAPTER_NUMERALS_CJK) else f"{idx + 1:02d}"
    return f"{idx + 1:02d}"


def _render_dish_row(item: dict[str, Any], *, compact: bool = False) -> str:
    cls = "al-dish al-dish-compact" if compact else "al-dish"
    alt_html = f'<span class="al-dish-alt" data-t="da">{_esc(item["name_alt"])}</span>' if item["name_alt"] else ""
    meta_bits: list[str] = []
    if item["portion"]:
        meta_bits.append(f'<span class="al-meta-item" data-t="dp">{_esc(item["portion"])}</span>')
    for lbl in item["tag_labels"][:2]:
        meta_bits.append(f'<span class="al-pill al-pill-acc" data-t="dt">{_esc(lbl)}</span>')
    if item["spice_label"]:
        meta_bits.append(f'<span class="al-pill al-pill-spice" data-t="ds">{_esc(item["spice_label"])}</span>')
    if item["allergen_badge"]:
        meta_bits.append(f'<span class="al-pill al-pill-al" data-t="dal">{_esc(item["allergen_badge"])}</span>')

    meta_html = f'<div class="al-dish-meta">{"".join(meta_bits)}</div>' if meta_bits else ""
    note_html = f'<p class="al-dish-note sk-text" data-t="dn">{_esc(item["note"])}</p>' if item["note"] else ""

    return (
        f'<div class="{cls}">'
        '<div class="al-dish-top">'
        f'<div class="al-dish-title"><span class="al-dish-name sk-text" data-t="dname">{_esc(item["name"])}</span>{alt_html}</div>'
        '<span class="al-leader" aria-hidden="true"></span>'
        f'<span class="al-price" data-price="{_esc(item["key"])}" data-t="price">{_esc(item["price_display"])}</span>'
        '</div>'
        f"{note_html}{meta_html}</div>"
    )


def _render_category(cat: dict[str, Any], idx: int, lang: str, *, compact: bool = False) -> str:
    mark = _chapter_mark(idx, lang)
    alt = f'<span class="al-cat-alt" data-t="ca">{_esc(cat["name_alt"])}</span>' if cat["name_alt"] else ""
    items_html = "".join(_render_dish_row(it, compact=compact) for it in cat["items"])
    return (
        '<section class="al-cat">'
        '<div class="al-cat-head">'
        f'<span class="al-cat-num">{_esc(mark)}</span>'
        f'<h2 class="al-cat-name sk-text" data-t="cn">{_esc(cat["name"])}</h2>'
        f"{alt}"
        '<span class="al-cat-rule" aria-hidden="true"></span>'
        '</div>'
        f'<div class="al-cat-list">{items_html}</div>'
        '</section>'
    )


def _render_combo_box(combos: list[dict[str, Any]], lang: str, *, compact: bool = False) -> str:
    if not combos:
        return ""
    ui = UI_COPY[lang]
    rows = []
    for c in combos[:2]:
        alt = f' <span class="al-combo-alt" data-t="ka">{_esc(c["name_alt"])}</span>' if c["name_alt"] else ""
        inc = " · ".join(c["includes"]) if c["includes"] else ""
        sub_bits = []
        if c["regular_display"]:
            sub_bits.append(f'{ui["regular_prefix"]} {c["regular_display"]}')
        if c["saving_display"]:
            sub_bits.append(f'{ui["save_prefix"]} {c["saving_display"]}')
        sub_line = " · ".join(sub_bits)
        rows.append(
            '<div class="al-combo-item">'
            '<div class="al-combo-top">'
            f'<div class="al-combo-title"><span class="al-combo-name sk-text" data-t="kn">{_esc(c["name"])}</span>{alt}</div>'
            f'<span class="al-price al-combo-price" data-price="{_esc(c["key"])}" data-t="price">{_esc(c["price_display"])}</span>'
            '</div>'
            + (f'<p class="al-combo-inc sk-text" data-t="ki">{_esc(inc)}</p>' if inc else "")
            + (f'<p class="al-combo-math sk-text" data-t="km">{_esc(sub_line)}</p>' if sub_line else "")
            + (f'<p class="al-combo-note sk-text" data-t="ko">{_esc(c["note"])}</p>' if c["note"] else "")
            + '</div>'
        )
    cls = "al-combo al-combo-compact" if compact else "al-combo"
    return (
        f'<aside class="{cls}">'
        f'<div class="al-combo-kicker"><span class="al-dot"></span><span data-t="kh">{_esc(ui["combo_heading"])}</span></div>'
        f'{"".join(rows)}</aside>'
    )


def _render_visual_slot(has_dish_photo: bool, motif: str, pal: dict[str, Any], alt_label: str, *, tall: bool = False) -> str:
    if has_dish_photo:
        cls = "al-photo-frame al-photo-tall" if tall else "al-photo-frame"
        return (
            f'<figure class="{cls}">'
            f'<img class="al-dish-img" data-asset-id="dish-photo" alt="{_esc(alt_label)}">'
            '</figure>'
        )
    return f'<div class="al-motif-wrap">{motif_svg(motif, pal)}</div>'


def _render_logo_slot(has_logo: bool, venue: str) -> str:
    if not has_logo:
        return ""
    return f'<div class="al-logo-wrap"><img class="al-logo-img" data-asset-id="logo" alt="{_esc(venue)}"></div>'


def _render_vertical_accent(menu: dict[str, Any]) -> str:
    """Restrained vertical CJK column accent for ZH/JA, refined vertical micro-caps for EN/KO."""
    lang = menu["lang"]
    tag = menu["vertical_accent"]
    if lang in ("zh", "ja"):
        return (
            '<div class="al-vrail" aria-hidden="true">'
            '<span class="al-vdot"></span>'
            f'<span class="al-vtext-cjk">{_esc(tag)}</span>'
            '<span class="al-vline"></span>'
            '</div>'
        )
    return (
        '<div class="al-vrail" aria-hidden="true">'
        '<span class="al-vdot"></span>'
        f'<span class="al-vtext-lat">{_esc(tag)}</span>'
        '<span class="al-vline"></span>'
        '</div>'
    )


def _render_footer(menu: dict[str, Any]) -> str:
    meta_parts = [p for p in (menu["service_note"], menu["hours"], menu["address"]) if p]
    meta_line = "  ·  ".join(meta_parts)
    sample_html = f'<span class="al-sample-tag" data-t="sn">{_esc(menu["sample_note"])}</span>' if menu["sample_note"] else ""
    return (
        '<footer class="al-footer">'
        '<div class="al-footer-rule"></div>'
        f'<p class="al-allergen-legend sk-text" data-t="aleg">{_esc(menu["allergen_legend"])}</p>'
        + (f'<div class="al-footer-meta"><span class="sk-text" data-t="fmeta">{_esc(meta_line)}</span>{sample_html}</div>' if (meta_line or sample_html) else "")
        + '</footer>'
    )


def _select_highlights(menu: dict[str, Any], limit: int = 6) -> list[dict[str, Any]]:
    """Select signature & seasonal dishes for compact A5 tabletop stand without duplicating keys."""
    ranked: list[tuple[int, dict[str, Any]]] = []
    for cat in menu["categories"]:
        for it in cat["items"]:
            score = 0
            if "signature" in it["tags"]:
                score += 3
            if "seasonal" in it["tags"]:
                score += 2
            if "new" in it["tags"]:
                score += 1
            ranked.append((score, it))
    ranked.sort(key=lambda pair: -pair[0])
    chosen = [it for _, it in ranked[:limit]]
    return chosen


def common_css(pal: dict[str, Any], lang: str) -> str:
    if lang == "zh":
        disp = '"al-serif-zh", "al-serif-en", serif'
        body = '"al-sans-zh", "al-sans-en", sans-serif'
    elif lang == "ja":
        disp = '"al-serif-ja", "al-serif-en", serif'
        body = '"al-sans-ja", "al-sans-en", sans-serif'
    elif lang == "ko":
        disp = '"al-serif-ko", "al-serif-en", serif'
        body = '"al-sans-ko", "al-sans-en", sans-serif'
    else:
        disp = '"al-serif-en", "al-serif-ja", "al-serif-zh", serif'
        body = '"al-sans-en", "al-sans-ja", "al-sans-zh", sans-serif'

    ko_css = "\n.al-page, .al-page * { word-break: keep-all; }\n" if lang == "ko" else ""

    return f"""
:root {{
  --bg: {pal['bg_base']};
  --bg-soft: {pal['bg_soft']};
  --surface: {pal['surface']};
  --surface-alt: {pal['surface_alt']};
  --ink: {pal['ink']};
  --muted: {pal['ink_muted']};
  --dim: {pal['ink_dim']};
  --accent: {pal['accent']};
  --accent-soft: {pal['accent_soft']};
  --accent-border: {pal['accent_border']};
  --border: {pal['border']};
  --border-strong: {pal['border_strong']};
  --badge-bg: {pal['badge_bg']};
  --badge-fg: {pal['badge_fg']};
  --f-disp: {disp};
  --f-body: {body};
}}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{
  background: var(--bg);
  color: var(--ink);
  font-family: var(--f-body);
  -webkit-font-smoothing: antialiased;
  text-rendering: optimizeLegibility;
}}
{ko_css}
.al-page {{
  position: relative;
  overflow: hidden;
  background:
    radial-gradient(ellipse at 14% 8%, rgba(255,255,255,0.72), transparent 54%),
    radial-gradient(ellipse at 88% 92%, var(--accent-soft), transparent 50%),
    var(--bg);
  color: var(--ink);
}}
.al-crops {{
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 20;
}}
.al-trim {{
  position: relative;
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
}}
.al-frame-hairline {{
  position: absolute;
  inset: 22px;
  border: 0.85px solid var(--border);
  pointer-events: none;
  z-index: 2;
}}
.al-logo-wrap {{
  margin-bottom: 10px;
}}
.al-logo-img {{
  max-height: 40px;
  max-width: 168px;
  width: auto;
  height: auto;
  object-fit: contain;
  display: block;
}}
.al-kicker {{
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 11.5px;
  font-weight: 500;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: var(--accent);
}}
.al-dot {{
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--accent);
  display: inline-block;
  flex: none;
}}
.al-venue {{
  font-family: var(--f-disp);
  font-weight: 600;
  letter-spacing: 0.04em;
  line-height: 1.36;
  color: var(--ink);
}}
.al-venue-alt {{
  font-family: var(--f-body);
  font-weight: 400;
  color: var(--muted);
  letter-spacing: 0.08em;
}}
.al-menu-title {{
  font-family: var(--f-disp);
  font-weight: 400;
  color: var(--accent);
  letter-spacing: 0.05em;
}}
.al-subtitle {{
  font-size: 13px;
  line-height: 1.5;
  color: var(--muted);
}}
.al-vrail {{
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  flex: none;
  color: var(--accent);
}}
.al-vdot {{
  width: 4.5px;
  height: 4.5px;
  border-radius: 50%;
  background: var(--accent);
}}
.al-vtext-cjk {{
  writing-mode: vertical-rl;
  text-orientation: upright;
  white-space: nowrap;
  font-family: var(--f-disp);
  font-size: 13px;
  letter-spacing: 0.28em;
  color: var(--accent);
  line-height: 1.2;
}}
.al-vtext-lat {{
  writing-mode: vertical-rl;
  white-space: nowrap;
  font-family: var(--f-body);
  font-size: 10.5px;
  font-weight: 500;
  letter-spacing: 0.22em;
  text-transform: uppercase;
  color: var(--accent);
}}
.al-vline {{
  width: 0.85px;
  flex: 1 1 auto;
  min-height: 36px;
  background: var(--border-strong);
}}
.al-photo-frame {{
  border-radius: 14px;
  overflow: hidden;
  border: 0.85px solid var(--border);
  background: var(--surface);
  padding: 6px;
}}
.al-dish-img {{
  width: 100%;
  height: 100%;
  object-fit: cover;
  border-radius: 9px;
  display: block;
}}
.al-motif-wrap {{
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--surface);
  border: 0.85px solid var(--border);
  border-radius: 14px;
  padding: 10px 14px;
}}
.al-motif {{
  width: 100%;
  max-width: 248px;
  height: auto;
  display: block;
}}
.al-cat {{
  display: flex;
  flex-direction: column;
  gap: 11px;
}}
.al-cat-head {{
  display: flex;
  align-items: baseline;
  gap: 9px;
  padding-bottom: 6px;
  border-bottom: 0.85px solid var(--border);
}}
.al-cat-num {{
  font-family: var(--f-disp);
  font-size: 13px;
  color: var(--accent);
  letter-spacing: 0.08em;
  flex: none;
}}
.al-cat-name {{
  font-family: var(--f-disp);
  font-size: 18px;
  font-weight: 600;
  color: var(--ink);
  letter-spacing: 0.04em;
  flex: none;
}}
.al-cat-alt {{
  font-size: 12px;
  color: var(--muted);
  letter-spacing: 0.05em;
  flex: none;
}}
.al-cat-rule {{
  flex: 1 1 auto;
  height: 0.85px;
  background: transparent;
}}
.al-cat-list {{
  display: flex;
  flex-direction: column;
  gap: 12px;
}}
.al-dish {{
  display: flex;
  flex-direction: column;
  gap: 3px;
}}
.al-dish-compact {{
  gap: 2px;
}}
.al-dish-top {{
  display: flex;
  align-items: baseline;
  gap: 8px;
}}
.al-dish-title {{
  display: inline-flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 6px;
  min-width: 0;
}}
.al-dish-name {{
  font-family: var(--f-disp);
  font-size: 15.5px;
  font-weight: 600;
  color: var(--ink);
  line-height: 1.3;
}}
.al-dish-alt {{
  font-size: 12px;
  color: var(--muted);
  font-weight: 400;
}}
.al-leader {{
  flex: 1 1 18px;
  min-width: 14px;
  border-bottom: 1px dotted var(--border-strong);
  transform: translateY(-3px);
}}
.al-price {{
  font-family: var(--f-body);
  font-size: 15px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  color: var(--ink);
  white-space: nowrap;
  flex: none;
  letter-spacing: 0.02em;
}}
.al-dish-note {{
  font-size: 12.2px;
  line-height: 1.45;
  color: var(--muted);
}}
.al-dish-meta {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 5px;
  margin-top: 2px;
}}
.al-meta-item {{
  font-size: 11px;
  color: var(--dim);
  letter-spacing: 0.02em;
}}
.al-pill {{
  font-size: 10.5px;
  line-height: 1.25;
  padding: 1.5px 6.5px;
  border-radius: 999px;
  border: 0.75px solid var(--border);
  background: var(--surface);
  color: var(--muted);
  white-space: nowrap;
}}
.al-pill-acc {{
  border-color: var(--accent-border);
  background: var(--badge-bg);
  color: var(--badge-fg);
  font-weight: 500;
}}
.al-pill-spice {{
  border-color: var(--border-strong);
  color: var(--ink);
}}
.al-pill-al {{
  background: transparent;
  border-color: var(--border);
  color: var(--dim);
}}
.al-combo {{
  background: var(--surface);
  border: 0.85px solid var(--accent-border);
  border-radius: 12px;
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}}
.al-combo-compact {{
  padding: 11px 14px;
  gap: 6px;
}}
.al-combo-kicker {{
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--accent);
}}
.al-combo-item {{
  display: flex;
  flex-direction: column;
  gap: 3px;
}}
.al-combo-top {{
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 10px;
}}
.al-combo-name {{
  font-family: var(--f-disp);
  font-size: 15.5px;
  font-weight: 600;
  color: var(--ink);
}}
.al-combo-alt {{
  font-size: 12px;
  color: var(--muted);
}}
.al-combo-price {{
  font-size: 16.5px;
  color: var(--accent);
}}
.al-combo-inc {{
  font-size: 11.8px;
  color: var(--muted);
  line-height: 1.4;
}}
.al-combo-math {{
  font-size: 11.5px;
  font-weight: 500;
  color: var(--accent);
  font-variant-numeric: tabular-nums;
}}
.al-combo-note {{
  font-size: 11.2px;
  color: var(--dim);
}}
.al-footer {{
  margin-top: auto;
  padding-top: 12px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}}
.al-footer-rule {{
  height: 0.85px;
  background: var(--border);
}}
.al-allergen-legend {{
  font-size: 11.2px;
  line-height: 1.45;
  color: var(--muted);
}}
.al-footer-meta {{
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 14px;
  font-size: 11px;
  color: var(--dim);
}}
.al-sample-tag {{
  white-space: nowrap;
  opacity: 0.85;
}}
"""



def _edition(menu, pal, fmt, motif, has_photo, has_logo, bleed):
    spec=FORMATS[fmt]
    w,h=spec["width"],spec["height"]
    lang=menu["lang"]
    board,fold,mob,stand=(fmt==x for x in ("board-16x9","print-a3","mobile-3x4","stand-a5"))
    print_page=bool(spec.get("trim_mm"))
    pad={"print-a3":12,"stand-a5":21,"print-a4":17}.get(fmt,0) if bleed else 0
    marks=crop_marks_svg(w,h,pad,pal["crop_mark"],fold_center=fold) if pad else ""
    trim=spec.get("trim_mm")
    extra=spec["bleed_mm"]*2 if bleed and print_page else 0
    mm=[n+extra for n in trim] if print_page else None
    page_rule=f"@page{{size:{mm[0]}mm {mm[1]}mm;margin:0}}" if mm else ""
    plates=menu["categories"]
    count=sum(len(c["items"]) for c in plates)
    single=(mob and count<=11) or (not board and not fold and count<=5)
    if stand:
        plates=[dict(name=UI_COPY[lang]["highlights_heading"],name_alt="",items=_select_highlights(menu,limit=6))]
        single=True
    paired=not single and len(plates)>1
    combos=_render_combo_box(menu["combos"][:1] if stand else menu["combos"],lang,compact=mob)
    # Account for subtitle, translation and allergy lines, not just the number of prices.
    def measure(c):
        return 46+sum(38+16*bool(i["note"])+17*bool(i["tag_labels"] or i["portion"] or i["spice_label"] or i["allergen_badge"])+16*(len(i["name"])+len(i["name_alt"])>42) for i in c["items"])
    # Split only an oversized chapter. Retain price keys and section order.
    if not single and count>=7:
        half=(count-(1 if combos and not board else 0)+1)//2
        used=0
        chunks=[]
        for c in plates:
            n=half-used
            if 1<n<len(c["items"])-1:
                chunks.extend([dict(c,items=c["items"][:n]),dict(c,items=c["items"][n:],name=c["name"]+"  /  "+{"en":"cont.","zh":"续","ja":"続","ko":"계속"}[lang])])
            else:chunks.append(c)
            used+=len(c["items"])
        plates=chunks
    sizes=[measure(c) for c in plates]
    total=sum(sizes)
    combo_h=110*len(menu["combos"][:1] if stand else menu["combos"]) if combos else 0
    left_n=1
    score=float('inf')
    cum=0
    for n,value in enumerate(sizes[:-1],1):
        cum+=value
        loss=abs(abs(cum-total+cum)-(0 if board else combo_h))
        if loss<score:
            score=loss
            left_n=n
    if not paired:
        left_n=len(plates)
    left_h=sum(sizes[:left_n])
    right_h=total-left_h
    def column(lo,hi,tail):
        parts="".join(_render_category(plates[j],j,lang) for j in range(lo,hi))
        return f'<div class="flights">{parts}{tail}</div>'
    to_left=not paired or left_h<=right_h
    left=column(0,left_n,combos if to_left and not board else "")
    right=column(left_n,len(plates),combos if not to_left and not board else "")
    charge=max(left_h+(combo_h if to_left and not board else 0),right_h+(combo_h if not to_left and not board else 0))
    dense=charge>690
    head_h=(300 if mob else 340) if dense else (400 if not stand else 438)
    if single and count<5 and not stand:head_h=570
    usable=(785 if board else 720 if fold else h-head_h-306)
    fs=max(15,min(30,round(18*usable/max(charge,1))))
    if paired:
        load=max(sum(len(c["items"]) for c in col) for col in [plates[:left_n],plates[left_n:]])
        fs=min(fs,(23 if board else 21) if load<=5 else 17 if load<=7 else 15)
        if fold:fs=min(fs,17 if load<=5 else 15)
    if mob and single:fs=min(fs,21)
    if stand:fs=25
    art=_render_visual_slot(has_photo,motif,pal,menu["restaurant_name"])
    copy=_render_logo_slot(has_logo,menu["restaurant_name"])
    for tag,attr,field in [("div","kicker","season_tag"),("h1","venue","restaurant_name"),("div","venue-alt","restaurant_name_alt"),("div","menu-title","menu_title"),("p","subtitle","subtitle")]:
        if menu[field]:
            copy+=f'<{tag} class="al-{attr}" data-t="{attr}" data-fit data-min="14" data-lines="2">{_esc(menu[field])}</{tag}>'
    head=f'<header>{_render_vertical_accent(menu)}<div class="house">{copy}</div></header>'
    art=f'<figure class="plate">{art}</figure>'
    if board:
        content=f'<main><aside>{head}{art}{combos}</aside>{left}{right if paired else ""}</main>'
    elif fold:
        content=f'<main><section class="leaf">{head}{left}</section><section class="leaf">{art}{right}</section></main>'
    else:
        content=f'<aside>{head}{art}</aside><main>{left}{right if paired else ""}</main>'
    body=(f'<div class="al-page edition" data-canvas data-safe="{spec["safe"]}">{marks}'
          f'<div class="inset">{content}{_render_footer(menu)}</div></div>')
    cols=("30% 1fr 1fr" if paired else "42% 1fr") if board else "1fr 1fr" if paired or fold else "1fr"
    css=page_rule+f"""
.edition{{width:{w}px;height:{h}px;background:linear-gradient(117deg,var(--bg-soft),var(--bg) 49%,var(--surface) 100%);--dish:{fs}px}}
.inset{{position:absolute;inset:68px 76px;display:flex;flex-direction:column;gap:30px}}
header{{display:flex;gap:27px;align-items:center;min-width:0}}
.house{{min-width:0;flex:1}}
.al-kicker{{font-size:16px;letter-spacing:.13em}}
.al-venue{{font-size:{57 if not mob else 48}px;margin:10px 0;padding-bottom:6px;line-height:1.33;letter-spacing:.012em}}
.al-venue-alt{{font-size:17px}}
.al-menu-title{{font-size:23px;margin-top:20px}}
.al-subtitle{{font-size:16px;max-width:460px}}
.al-vrail{{padding-top:5px}}
.al-vdot{{width:13px;height:13px;background:#b7472d;border-radius:1px}}
.al-vtext-cjk,.al-vtext-lat{{font-size:17px;letter-spacing:.18em}}
.al-vline{{height:45px}}
aside:not(.al-combo){{height:{head_h}px;display:grid;grid-template-columns:1fr 51%;align-items:center}}
figure{{margin:0}}
.plate{{display:flex;align-items:center;justify-content:center;position:relative;height:100%;min-height:0;isolation:isolate}}
.al-photo-frame,.al-motif-wrap{{padding:0;border:none;background:none;width:100%;height:100%;max-height:none;display:grid;place-items:center}}
.al-photo-frame{{border-radius:50%;width:86%;height:90%;position:absolute}}
.al-dish-img{{max-height:100%;position:absolute;border-radius:0}}
.al-motif{{width:100%;height:100%;max-width:none;position:absolute;inset:0}}
main{{flex:1;display:grid;grid-template-columns:{cols};gap:{88 if fold else 49}px;min-height:0}}
.flights,.leaf{{min-width:0;display:flex;flex-direction:column;gap:23px;justify-content:space-evenly}}
.al-cat{{flex:auto;gap:9px;justify-content:flex-start}}
.al-cat-list{{display:flex;flex:1;justify-content:space-evenly;gap:7px}}
.al-cat-head{{border-bottom:none;border-top:1.5px solid var(--accent);padding:13px 0 0;gap:14px}}
.al-cat-name,.al-cat-num{{font-size:calc(var(--dish) * 1.19);color:var(--accent)}}
.al-cat-alt{{font-size:16px}}
.al-cat-rule{{display:none}}
.al-dish-name,.al-price{{font-size:var(--dish);line-height:1.32}}
.al-dish-alt,.al-dish-note{{font-size:calc(var(--dish)*.71);line-height:1.35}}
.al-price{{font-weight:500;letter-spacing:.03em;font-family:var(--f-disp);font-variant-numeric:tabular-nums}}
.al-leader{{border:0}}
.al-dish-meta{{margin-top:3px;gap:9px}}
.al-meta-item,.al-pill{{font-size:clamp(11px,calc(var(--dish)*.57),15px);border:none;background:none;padding:0}}
.al-combo{{border:0;border-radius:0;padding:18px 21px;background:var(--accent-soft);flex:0 0 auto}}
.al-footer{{padding-top:4px}}
.al-combo-name{{font-size:19px}}.al-combo-inc,.al-combo-note{{font-size:14px}}
"""
    css+=".al-combo{height:auto;align-items:stretch}.al-combo-top{display:flex;justify-content:space-between}.al-subtitle,.al-menu-title,.al-venue-alt,.al-kicker{padding-bottom:4px}"
    if single:
        css+=""".al-dish{position:relative}.al-dish-meta{margin:1px 0}.al-dish{display:grid;grid-template-columns:1fr auto}.al-dish-top{grid-column:1/-1}.al-dish-meta{grid-column:2;grid-row:2}.al-dish-note{grid-column:1;grid-row:2}
.al-dish-note{max-width:98%}.al-dish{padding-bottom:5px}.al-cat-list{gap:12px}"""
    if board:
        css+="""aside:not(.al-combo){display:flex;flex-direction:column;height:auto;align-items:stretch;justify-content:space-evenly;gap:15px}
.plate{flex:1;height:auto;min-height:200px}.al-cat{flex:auto}"""
    if fold:
        css+="""header,.plate{height:213px;flex:none}.al-venue{font-size:45px}.al-menu-title{margin-top:9px}.flights{flex:1}.al-cat{flex:auto}
.leaf{justify-content:flex-start}.al-footer{width:47%;font-size:10px}.al-cat-list{gap:5px}.al-cat{gap:6px}.leaf,.flights{gap:17px}.al-subtitle{font-size:14px}"""
    return {"key":fmt,"title":f"{menu['restaurant_name']} — {fmt}","width":w,"height":h,"png":spec["png"],"pdf":spec.get("pdf"),"body":body,"page_css":css,**({"pdf_mm":mm} if mm else {})}


def render_pages(menu, pal, formats, *, motif, has_dish_photo, has_logo, bleed):
    return {fmt:_edition(menu,pal,fmt,motif,has_dish_photo,has_logo,bleed) for fmt in formats}
