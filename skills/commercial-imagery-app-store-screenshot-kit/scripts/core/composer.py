"""Pure HTML+CSS+SVG layout composer for App Store Screenshot Kit (IMG-224, M4-HTML-SVG).

Produces zero <script>, zero inline event handlers, zero external URLs, and zero src= attributes.
All user screenshots and app icons use `data-asset-id="<id>"` placeholders bound locally by sk_assets.py.
"""

from __future__ import annotations

import html as _html

from .specs import FORMAT_SPECS
from .styles import UI_STRINGS


def _e(text: object) -> str:
    return _html.escape("" if text is None else str(text), quote=True)


def _font_stacks(tok: dict, lang: str) -> tuple[str, str, str]:
    cjk_disp_sans = {
        "zh": "'zh-bold', 'zh-sans', 'Noto Sans SC'",
        "ja": "'ja-sans', 'Noto Sans JP'",
        "ko": "'ko-sans', 'Noto Sans KR'",
    }.get(lang, "")
    cjk_sans = {
        "zh": "'zh-sans', 'Noto Sans SC'",
        "ja": "'ja-sans', 'Noto Sans JP'",
        "ko": "'ko-sans', 'Noto Sans KR'",
    }.get(lang, "")
    cjk_serif = {
        "zh": "'zh-serif', 'zh-bold', 'Noto Serif SC', 'Noto Sans SC'",
        "ja": "'ja-serif', 'ja-sans', 'Noto Serif JP', 'Noto Sans JP'",
        "ko": "'ko-serif', 'ko-sans', 'Noto Serif KR', 'Noto Sans KR'",
    }.get(lang, "")

    if tok["display_font"] == "disp-serif":
        disp = f"'disp-serif', {cjk_serif}, 'DM Serif Display', 'sans', serif" if cjk_serif else "'disp-serif', 'DM Serif Display', 'sans', serif"
    else:
        disp = f"'disp-bold', {cjk_disp_sans}, 'Barlow', 'sans', sans-serif" if cjk_disp_sans else "'disp-bold', 'Barlow', 'sans', sans-serif"

    body = f"'sans', {cjk_sans}, 'IBM Plex Sans', sans-serif" if cjk_sans else "'sans', 'IBM Plex Sans', sans-serif"
    mono = f"'mono', {cjk_sans}, 'IBM Plex Mono', monospace" if cjk_sans else "'mono', 'IBM Plex Mono', monospace"
    return disp, body, mono


def build_common_css(tok: dict, lang: str) -> str:
    """Build shared stylesheet once per kit response to keep assembled payloads compact."""
    disp_f, body_f, mono_f = _font_stacks(tok, lang)
    is_dark = tok["mode"] == "dark"
    shadow_card = "0 18px 44px rgba(2,6,23,.48)" if is_dark else "0 14px 36px rgba(15,23,42,.10)"
    device_shadow = f"0 44px 104px {tok['bezel_shadow']}, 0 10px 26px rgba(0,0,0,.18)"
    device_shadow_sm = f"0 24px 60px {tok['bezel_shadow']}, 0 6px 18px rgba(0,0,0,.16)"
    cjk_rule = "word-break:keep-all;line-break:strict;" if lang == "ko" else ("line-break:strict;" if lang in ("zh", "ja") else "")

    hl_weight = 700 if (tok["display_font"] == "disp-serif" and lang in ("zh", "ja", "ko")) else tok["headline_weight"]
    return f""":root {{
  --bg:{tok['bg']};--bg2:{tok['bg_end']};--surf:{tok['surface']};--surf2:{tok['surface_alt']};
  --ink:{tok['ink']};--muted:{tok['muted']};--bd:{tok['border']};
  --acc:{tok['accent']};--acc-t:{tok['accent_text']};--on-acc:{tok['on_accent']};
  --sec:{tok['secondary']};--sec-t:{tok['secondary_text']};--on-sec:{tok['on_secondary']};
  --glow-a:{tok['glow_a']};--glow-b:{tok['glow_b']};--grid:{tok['grid_line']};
  --bz-out:{tok['bezel_outer']};--bz-in:{tok['bezel_inner']};--bz-rim:{tok['bezel_rim']};
  --chip-bg:{tok['chip_bg']};--chip-bd:{tok['chip_border']};--pill-bg:{tok['pill_bg']};
  --f-disp:{disp_f};--f-body:{body_f};--f-mono:{mono_f};
  --hl-w:{hl_weight};--hl-tr:{tok['headline_tracking']};--rad:{tok['card_radius']}px;
  --sh-card:{shadow_card};--sh-dev:{device_shadow};--sh-dev-sm:{device_shadow_sm};
}}
*{{box-sizing:border-box;margin:0;padding:0;}}
html,body{{margin:0;padding:0;background:var(--bg);color:var(--ink);font-family:var(--f-body);-webkit-font-smoothing:antialiased;}}
.sheet{{
  position:relative;overflow:hidden;
  background:linear-gradient(162deg,var(--bg) 0%,var(--bg2) 100%);
  color:var(--ink);display:flex;flex-direction:column;
  {cjk_rule}
}}
.bg-layer{{position:absolute;inset:0;overflow:hidden;pointer-events:none;z-index:0;}}
.bg-grid{{
  background-image:linear-gradient(var(--grid) 1px,transparent 1px),linear-gradient(90deg,var(--grid) 1px,transparent 1px);
  background-size:64px 64px;
}}
.bg-glow-1{{
  position:absolute;width:96%;height:56%;left:2%;bottom:-8%;border-radius:50%;
  background:radial-gradient(ellipse at center,var(--glow-a) 0%,transparent 68%);
}}
.bg-glow-2{{
  position:absolute;width:72%;height:42%;right:-14%;top:-10%;border-radius:50%;
  background:radial-gradient(ellipse at center,var(--glow-b) 0%,transparent 70%);
}}
.bg-arc{{
  position:absolute;inset:0;width:100%;height:100%;
}}
.z1{{position:relative;z-index:1;}}

/* Format-specific geometry tokens */
.fmt-ios-iphone-69{{
  width:1320px;height:2868px;--px:88px;--pt:118px;--h1:108px;--sub:42px;--ey:28px;
  --pw:1024px;--ph:2216px;--bz:24px;--srad:80px;--orad:104px;--gap:34px;
}}
.fmt-ios-iphone-65{{
  width:1284px;height:2778px;--px:84px;--pt:112px;--h1:104px;--sub:40px;--ey:27px;
  --pw:994px;--ph:2148px;--bz:23px;--srad:78px;--orad:101px;--gap:32px;
}}
.fmt-play-phone{{
  width:1080px;height:1920px;--px:72px;--pt:78px;--h1:76px;--sub:31px;--ey:22px;
  --pw:718px;--ph:1436px;--bz:18px;--srad:54px;--orad:72px;--gap:24px;
}}
.fmt-ios-ipad-13{{
  width:2064px;height:2752px;--px:120px;--pt:112px;--h1:114px;--sub:45px;--ey:30px;
  --pw:1640px;--ph:2172px;--bz:28px;--srad:46px;--orad:74px;--gap:34px;
}}
.fmt-play-feature{{width:1024px;height:500px;}}
.fmt-share-og{{width:1200px;height:630px;}}

/* Header typography */
.hdr{{padding:var(--pt) var(--px) 0;display:flex;flex-direction:column;gap:calc(var(--gap) * 0.65);}}
.hdr.center{{align-items:center;text-align:center;}}
.hdr.left{{align-items:flex-start;text-align:left;}}
.brand-row{{display:flex;align-items:center;gap:18px;}}
.app-icon-box{{
  width:calc(var(--ey) * 2.15);height:calc(var(--ey) * 2.15);border-radius:24%;
  overflow:hidden;flex:none;background:var(--acc);color:var(--on-acc);
  display:flex;align-items:center;justify-content:center;
  font-family:var(--f-disp);font-weight:800;font-size:calc(var(--ey) * 1.05);
  box-shadow:0 8px 22px rgba(0,0,0,.18);border:1.5px solid var(--chip-bd);
}}
.app-icon-box img{{width:100%;height:100%;object-fit:cover;display:block;}}
.eyebrow{{
  display:inline-flex;align-items:center;gap:10px;
  padding:10px 24px;border-radius:999px;background:var(--pill-bg);
  border:1.5px solid var(--chip-bd);color:var(--acc-t);
  font-family:var(--f-mono);font-size:var(--ey);font-weight:600;letter-spacing:0.04em;
  text-transform:uppercase;line-height:1.15;max-width:100%;
}}
.eyebrow .dot{{width:10px;height:10px;border-radius:50%;background:var(--acc);flex:none;}}
.h1{{
  font-family:var(--f-disp);font-weight:var(--hl-w);font-size:var(--h1);
  line-height:1.07;letter-spacing:var(--hl-tr);color:var(--ink);
  max-width:100%;overflow-wrap:break-word;text-wrap:balance;
}}
.sub{{
  font-family:var(--f-body);font-weight:500;font-size:var(--sub);
  line-height:1.36;color:var(--muted);max-width:94%;overflow-wrap:break-word;text-wrap:balance;
}}
.trust-pill{{
  display:inline-flex;align-items:center;gap:12px;margin-top:6px;
  padding:12px 26px;border-radius:999px;background:var(--chip-bg);
  border:1.5px solid var(--chip-bd);box-shadow:var(--sh-card);
  font-size:calc(var(--ey) * 0.96);font-weight:600;color:var(--ink);
}}
.trust-pill .star{{color:var(--acc);font-weight:800;}}

/* Device frame geometry */
.stage{{
  flex:1;position:relative;display:flex;align-items:flex-end;justify-content:center;
  padding:calc(var(--gap) * 1.1) var(--px) 0;
}}
.device-frame{{
  position:relative;width:var(--pw);height:var(--ph);flex:none;
  border-radius:var(--orad);padding:var(--bz);
  background:linear-gradient(145deg,var(--bz-rim) 0%,var(--bz-out) 14%,var(--bz-in) 100%);
  box-shadow:var(--sh-dev);
}}
.device-frame.rise{{margin-bottom:calc(var(--ph) * -0.09);}}
.device-frame.tilt-right{{transform:rotate(2.4deg) translateX(48px);margin-bottom:calc(var(--ph) * -0.09);}}
.device-frame.tilt-left{{transform:rotate(-2.4deg) translateX(-48px);margin-bottom:calc(var(--ph) * -0.09);}}
.device-inner{{
  position:relative;width:100%;height:100%;border-radius:var(--srad);
  overflow:hidden;background:var(--surf);
  border:2px solid rgba(255,255,255,.08);
}}
.screen-img{{width:100%;height:100%;display:block;}}
.fit-cover{{object-fit:cover;object-position:top center;}}
.fit-contain{{object-fit:contain;object-position:center;background:var(--surf2);}}
.di-pill{{
  position:absolute;top:2.1%;left:50%;transform:translateX(-50%);
  width:27%;height:2.4%;border-radius:999px;background:#05070B;z-index:4;
  box-shadow:inset 0 0 0 1px rgba(255,255,255,.08);
}}
.punch-dot{{
  position:absolute;top:1.7%;left:50%;transform:translateX(-50%);
  width:3.6%;aspect-ratio:1;border-radius:50%;background:#05070B;z-index:4;
  box-shadow:inset 0 0 0 1.5px rgba(255,255,255,.12);
}}
.ipad-cam{{
  position:absolute;top:10px;left:50%;transform:translateX(-50%);
  width:12px;height:12px;border-radius:50%;background:#1E293B;
  border:1.5px solid rgba(255,255,255,.18);z-index:4;
}}
.home-bar{{
  position:absolute;bottom:1.3%;left:50%;transform:translateX(-50%);
  width:34%;height:0.55%;border-radius:999px;background:rgba(148,163,184,.55);z-index:4;
}}

/* Placeholder UI when user has not bound a local screenshot yet */
.screen-ph{{
  width:100%;height:100%;padding:12% 8% 8%;display:flex;flex-direction:column;gap:5%;
  background:linear-gradient(180deg,var(--surf) 0%,var(--surf2) 100%);
}}
.ph-bar{{height:4%;width:48%;border-radius:999px;background:var(--bd);opacity:.65;}}
.ph-hero{{height:28%;border-radius:24px;background:var(--pill-bg);border:2px dashed var(--acc);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;padding:24px;text-align:center;}}
.ph-tag{{font-family:var(--f-mono);font-size:24px;font-weight:700;color:var(--acc-t);}}
.ph-hint{{font-size:20px;color:var(--muted);}}
.ph-row{{display:flex;gap:4%;height:18%;}}
.ph-card{{flex:1;border-radius:20px;background:var(--surf);border:1.5px solid var(--bd);}}
.ph-list{{flex:1;border-radius:22px;background:var(--surf);border:1.5px solid var(--bd);}}

/* Callout floating chips layout */
.stage.callout-stage .device-frame{{
  width:calc(var(--pw) * 0.88);height:calc(var(--ph) * 0.88);
  margin-bottom:calc(var(--ph) * -0.06);
}}
.callout-chip{{
  position:absolute;z-index:6;max-width:46%;
  padding:22px 28px;border-radius:var(--rad);
  background:var(--chip-bg);border:1.8px solid var(--chip-bd);
  box-shadow:var(--sh-card);display:flex;align-items:flex-start;gap:16px;
}}
.callout-chip.side-left{{left:calc(var(--px) * 0.44);}}
.callout-chip.side-right{{right:calc(var(--px) * 0.44);}}
.callout-chip.pos-0{{top:22%;}}
.callout-chip.pos-1{{top:46%;}}
.callout-chip.pos-2{{top:70%;}}
.chip-dot{{
  width:18px;height:18px;border-radius:50%;margin-top:6px;flex:none;
  background:var(--acc);box-shadow:0 0 0 6px var(--pill-bg);
}}
.chip-lbl{{font-size:calc(var(--ey) * 1.08);font-weight:700;color:var(--ink);line-height:1.2;}}
.chip-sub{{font-size:calc(var(--ey) * 0.84);color:var(--muted);margin-top:4px;line-height:1.28;}}

/* Split bullets layout */
.bullets{{display:flex;flex-direction:column;gap:14px;margin-top:8px;width:100%;}}
.bullet-item{{
  display:flex;align-items:center;gap:16px;font-size:calc(var(--sub) * 0.88);
  font-weight:600;color:var(--ink);line-height:1.3;
}}
.bullet-check{{
  width:calc(var(--ey) * 1.25);height:calc(var(--ey) * 1.25);border-radius:50%;
  background:var(--acc);color:var(--on-acc);flex:none;
  display:flex;align-items:center;justify-content:center;font-weight:800;font-size:calc(var(--ey) * 0.72);
}}

/* Dual-device cascade layout */
.stage.dual-stage{{align-items:flex-end;justify-content:center;}}
.dual-wrap{{position:relative;width:100%;height:100%;display:flex;align-items:flex-end;justify-content:center;}}
.dual-back{{
  position:absolute;left:2%;bottom:-7%;
  width:calc(var(--pw) * 0.78);height:calc(var(--ph) * 0.78);
  transform:rotate(-5.5deg);opacity:0.94;z-index:2;
  --bz:18px;--srad:60px;--orad:78px;
}}
.dual-front{{
  position:relative;margin-left:20%;margin-bottom:-8%;
  width:calc(var(--pw) * 0.84);height:calc(var(--ph) * 0.84);
  transform:rotate(2deg);z-index:4;
  --bz:20px;--srad:66px;--orad:86px;
}}

/* Metric stat tiles layout */
.metrics-row{{
  display:grid;grid-template-columns:repeat(3,1fr);gap:20px;
  padding:calc(var(--gap) * 0.9) var(--px) 0;width:100%;
}}
.metrics-row.cols-2{{grid-template-columns:repeat(2,1fr);}}
.metric-tile{{
  background:var(--chip-bg);border:1.5px solid var(--chip-bd);border-radius:var(--rad);
  padding:24px 20px;text-align:center;box-shadow:var(--sh-card);
  display:flex;flex-direction:column;gap:8px;justify-content:center;
}}
.metric-val{{
  font-family:var(--f-mono);font-size:calc(var(--h1) * 0.56);font-weight:700;
  color:var(--acc-t);line-height:1.05;
}}
.metric-lbl{{font-size:calc(var(--ey) * 0.88);font-weight:600;color:var(--muted);line-height:1.25;}}

/* Tablet chips strip */
.chip-strip{{display:flex;flex-wrap:wrap;justify-content:center;gap:18px;margin-top:8px;}}
.pill-tag{{
  padding:14px 28px;border-radius:999px;background:var(--chip-bg);
  border:1.5px solid var(--chip-bd);font-size:28px;font-weight:600;color:var(--ink);
  box-shadow:var(--sh-card);
}}

/* Play Feature Graphic (1024x500) & Share OG (1200x630) */
.banner-grid{{
  position:relative;z-index:1;width:100%;height:100%;
  display:flex;align-items:center;justify-content:space-between;
}}
.fmt-play-feature .banner-grid{{padding:48px 58px;gap:28px;}}
.fmt-share-og .banner-grid{{padding:54px 68px;gap:36px;}}
.banner-copy{{flex:0 0 55%;display:flex;flex-direction:column;gap:14px;align-items:flex-start;}}
.banner-brand{{display:flex;align-items:center;gap:14px;}}
.banner-icon{{
  width:52px;height:52px;border-radius:14px;overflow:hidden;flex:none;
  background:var(--acc);color:var(--on-acc);display:flex;align-items:center;justify-content:center;
  font-family:var(--f-disp);font-weight:800;font-size:26px;border:1.5px solid var(--chip-bd);
}}
.fmt-share-og .banner-icon{{width:62px;height:62px;border-radius:16px;font-size:30px;}}
.banner-icon img{{width:100%;height:100%;object-fit:cover;display:block;}}
.banner-app{{font-family:var(--f-body);font-size:20px;font-weight:700;color:var(--ink);}}
.banner-cat{{
  font-family:var(--f-mono);font-size:14px;font-weight:600;color:var(--acc-t);
  padding:5px 12px;border-radius:999px;background:var(--pill-bg);border:1px solid var(--chip-bd);
}}
.banner-h1{{
  font-family:var(--f-disp);font-weight:var(--hl-w);letter-spacing:var(--hl-tr);
  color:var(--ink);line-height:1.08;text-wrap:balance;
}}
.fmt-play-feature .banner-h1{{font-size:44px;}}
.fmt-share-og .banner-h1{{font-size:52px;}}
.banner-sub{{font-size:19px;line-height:1.38;color:var(--muted);font-weight:500;}}
.fmt-share-og .banner-sub{{font-size:22px;}}
.banner-pills{{display:flex;flex-wrap:wrap;gap:10px;margin-top:6px;}}
.banner-pill{{
  padding:8px 16px;border-radius:999px;background:var(--chip-bg);
  border:1.5px solid var(--chip-bd);font-family:var(--f-mono);
  font-size:14px;font-weight:600;color:var(--ink);
}}
.banner-pill.primary{{background:var(--acc);color:var(--on-acc);border-color:transparent;}}

.banner-visual{{flex:1;height:100%;position:relative;display:flex;align-items:flex-end;justify-content:center;}}
.banner-phone{{
  width:258px;height:520px;border-radius:40px;padding:10px;
  background:linear-gradient(145deg,var(--bz-rim) 0%,var(--bz-out) 16%,var(--bz-in) 100%);
  box-shadow:var(--sh-dev-sm);position:relative;
}}
.fmt-play-feature .banner-phone{{transform:rotate(-5deg) translateY(108px);}}
.fmt-share-og .banner-phone.main{{width:252px;height:520px;transform:rotate(2deg) translate(22px,86px);z-index:3;}}
.fmt-share-og .banner-phone.back{{
  position:absolute;left:10px;width:228px;height:470px;
  transform:rotate(-7deg) translateY(108px);z-index:1;opacity:0.94;
}}
.banner-phone .device-inner{{border-radius:30px;}}
"""


def _render_backdrop(tok: dict, width: int, height: int) -> str:
    decor = tok.get("decor", "editorial-grid")
    if decor == "warm-arcs":
        return (
            '<div class="bg-layer">'
            '<div class="bg-glow-1"></div>'
            f'<svg class="bg-arc" viewBox="0 0 {width} {height}" preserveAspectRatio="none" aria-hidden="true">'
            f'<circle cx="{int(width * 0.92)}" cy="{int(height * 0.14)}" r="{int(min(width, height) * 0.34)}" '
            f'fill="none" stroke="{tok["border"]}" stroke-width="2" opacity="0.55"/>'
            f'<circle cx="{int(width * 0.08)}" cy="{int(height * 0.86)}" r="{int(min(width, height) * 0.42)}" '
            f'fill="{tok["glow_b"]}" opacity="0.7"/>'
            "</svg></div>"
        )
    if decor == "dark-glow":
        return (
            '<div class="bg-layer bg-grid">'
            '<div class="bg-glow-1"></div>'
            '<div class="bg-glow-2"></div>'
            "</div>"
        )
    return (
        '<div class="bg-layer bg-grid">'
        '<div class="bg-glow-1"></div>'
        '<div class="bg-glow-2"></div>'
        "</div>"
    )


def _render_app_icon(brief: dict, has_assets: dict[str, bool], css_class: str = "app-icon-box") -> str:
    app_name = brief.get("app_name") or "App"
    initial = _e(app_name[0].upper())
    if has_assets.get("app_icon"):
        return f'<div class="{css_class}"><img data-asset-id="app_icon" alt="{_e(app_name)} icon"></div>'
    if has_assets.get("logo"):
        return f'<div class="{css_class}"><img data-asset-id="logo" alt="{_e(app_name)} logo"></div>'
    return f'<div class="{css_class}">{initial}</div>'


def _render_screen_inner(
    slot_id: str,
    fit: str,
    has_assets: dict[str, bool],
    device_kind: str,
    device_frame: str,
    ui: dict[str, str],
    alt_text: str,
) -> str:
    if has_assets.get(slot_id):
        content = f'<img data-asset-id="{_e(slot_id)}" class="screen-img fit-{_e(fit)}" alt="{_e(alt_text)}">'
    else:
        content = (
            '<div class="screen-ph">'
            '<div class="ph-bar"></div>'
            '<div class="ph-hero">'
            f'<div class="ph-tag">{_e(ui["placeholder_label"])}: {_e(slot_id)}</div>'
            f'<div class="ph-hint">{_e(ui["placeholder_hint"])}</div>'
            "</div>"
            '<div class="ph-row"><div class="ph-card"></div><div class="ph-card"></div></div>'
            '<div class="ph-list"></div>'
            "</div>"
        )

    overlay = ""
    if device_kind == "iphone":
        if device_frame != "clean-bezel":
            overlay += '<div class="di-pill"></div>'
        overlay += '<div class="home-bar"></div>'
    elif device_kind == "android":
        if device_frame != "clean-bezel":
            overlay += '<div class="punch-dot"></div>'
        overlay += '<div class="home-bar"></div>'
    elif device_kind == "ipad":
        overlay += '<div class="home-bar"></div>'

    return f'<div class="device-inner">{content}{overlay}</div>'


def _render_phone_slide(
    fmt: str,
    slide: dict,
    brief: dict,
    tok: dict,
    has_assets: dict[str, bool],
    ui: dict[str, str],
) -> dict:
    spec = FORMAT_SPECS[fmt]
    w, h = spec["width"], spec["height"]
    device_kind = spec["device_kind"]
    layout = slide["layout"]
    sid = slide["id"]
    is_hero = layout == "hero"
    is_split = layout == "split"
    is_callout = layout == "callout"
    is_dual = layout == "dual"
    is_metric = layout == "metric"

    align_cls = "left" if is_split else "center"
    parts: list[str] = [f'<div class="sheet fmt-{fmt}" data-format="{fmt}" data-layout="{layout}">']
    parts.append(_render_backdrop(tok, w, h))

    # Header block
    parts.append(f'<div class="hdr {align_cls} z1" data-text-block="1">')
    if is_hero:
        parts.append('<div class="brand-row">')
        parts.append(_render_app_icon(brief, has_assets, "app-icon-box"))
        ew_txt = slide["eyebrow"] or brief["app_name"]
        fact_attr = ' data-fact="app_name"' if ew_txt == brief["app_name"] else ""
        parts.append(f'<span class="eyebrow" data-t="1"{fact_attr}><span class="dot"></span>{_e(ew_txt)}</span>')
        parts.append("</div>")
    elif slide["eyebrow"]:
        parts.append(f'<span class="eyebrow" data-t="1"><span class="dot"></span>{_e(slide["eyebrow"])}</span>')

    parts.append(
        f'<h1 class="h1" data-t="1" data-fact="slide_{_e(sid)}_headline">{_e(slide["headline"])}</h1>'
    )
    if slide["subheadline"]:
        parts.append(f'<p class="sub" data-t="1">{_e(slide["subheadline"])}</p>')

    if is_hero and (slide["badge"] or brief["trust_badge"]):
        badge_txt = slide["badge"] or brief["trust_badge"]
        parts.append(f'<div class="trust-pill" data-t="1"><span class="star">&#9733;</span><span>{_e(badge_txt)}</span></div>')

    if is_split and slide["bullets"]:
        parts.append('<div class="bullets">')
        for b in slide["bullets"][:2]:
            parts.append(f'<div class="bullet-item" data-t="1"><span class="bullet-check">&#10003;</span><span>{_e(b)}</span></div>')
        parts.append("</div>")
    parts.append("</div>")  # end hdr

    # Metric tiles row
    if is_metric and slide["metrics"]:
        cols_cls = "cols-2" if len(slide["metrics"]) == 2 else ""
        parts.append(f'<div class="metrics-row {cols_cls} z1" data-text-block="1">')
        for m_idx, m in enumerate(slide["metrics"][:3]):
            parts.append(
                '<div class="metric-tile">'
                f'<div class="metric-val" data-t="1" data-fact="slide_{_e(sid)}_m{m_idx}">{_e(m["value"])}</div>'
                f'<div class="metric-lbl" data-t="1">{_e(m["label"])}</div>'
                "</div>"
            )
        parts.append("</div>")

    # Device stage
    if is_dual:
        sec_slot = slide["secondary_screenshot_slot"] or slide["screenshot_slot"]
        parts.append('<div class="stage dual-stage z1"><div class="dual-wrap">')
        parts.append('<div class="device-frame dual-back">')
        parts.append(_render_screen_inner(sec_slot, slide["fit"], has_assets, device_kind, slide["device_frame"], ui, f"{brief['app_name']} secondary screen"))
        parts.append("</div>")
        parts.append('<div class="device-frame dual-front">')
        parts.append(_render_screen_inner(slide["screenshot_slot"], slide["fit"], has_assets, device_kind, slide["device_frame"], ui, slide["headline"]))
        parts.append("</div>")
        parts.append("</div></div>")
    elif is_callout:
        parts.append('<div class="stage callout-stage z1">')
        parts.append('<div class="device-frame">')
        parts.append(_render_screen_inner(slide["screenshot_slot"], slide["fit"], has_assets, device_kind, slide["device_frame"], ui, slide["headline"]))
        parts.append("</div>")
        for c_idx, c in enumerate(slide["callouts"][:3]):
            side_cls = "side-left" if c["side"] == "left" else "side-right"
            sub_html = f'<div class="chip-sub" data-t="1">{_e(c["detail"])}</div>' if c["detail"] else ""
            parts.append(
                f'<div class="callout-chip {side_cls} pos-{c_idx}" data-text-block="1">'
                '<span class="chip-dot"></span>'
                f'<div><div class="chip-lbl" data-t="1">{_e(c["label"])}</div>{sub_html}</div>'
                "</div>"
            )
        parts.append("</div>")
    else:
        tilt_cls = "rise"
        if is_split or slide["tilt"] == "right":
            tilt_cls = "tilt-right"
        elif slide["tilt"] == "left":
            tilt_cls = "tilt-left"
        parts.append('<div class="stage z1">')
        parts.append(f'<div class="device-frame {tilt_cls}">')
        parts.append(_render_screen_inner(slide["screenshot_slot"], slide["fit"], has_assets, device_kind, slide["device_frame"], ui, slide["headline"]))
        parts.append("</div></div>")

    parts.append("</div>")
    return {
        "key": f"{fmt}-{sid}",
        "format": fmt,
        "folder": spec["folder"],
        "filename": f"{sid}-{layout}.png",
        "title": f"{brief['app_name']} — {fmt} #{sid}",
        "width": w,
        "height": h,
        "aspect": spec["aspect"],
        "text_coverage_limit": spec["text_coverage_limit"],
        "body": "".join(parts),
    }


def _render_tablet_slide(
    tslide: dict,
    brief: dict,
    tok: dict,
    has_assets: dict[str, bool],
    ui: dict[str, str],
) -> dict:
    fmt = "ios-ipad-13"
    spec = FORMAT_SPECS[fmt]
    w, h = spec["width"], spec["height"]
    tid = tslide["id"]
    ew_txt = tslide["eyebrow"] or ui["tablet_tag"]

    parts: list[str] = [f'<div class="sheet fmt-{fmt}" data-format="{fmt}" data-layout="tablet">']
    parts.append(_render_backdrop(tok, w, h))
    parts.append('<div class="hdr center z1" data-text-block="1">')
    parts.append(f'<span class="eyebrow" data-t="1"><span class="dot"></span>{_e(ew_txt)}</span>')
    parts.append(f'<h1 class="h1" data-t="1">{_e(tslide["headline"])}</h1>')
    if tslide["subheadline"]:
        parts.append(f'<p class="sub" data-t="1">{_e(tslide["subheadline"])}</p>')
    if tslide["chips"]:
        parts.append('<div class="chip-strip">')
        for ch in tslide["chips"][:3]:
            parts.append(f'<span class="pill-tag" data-t="1">{_e(ch)}</span>')
        parts.append("</div>")
    parts.append("</div>")

    parts.append('<div class="stage z1"><div class="device-frame rise"><div class="ipad-cam"></div>')
    parts.append(_render_screen_inner(tslide["screenshot_slot"], tslide["fit"], has_assets, "ipad", "clean-bezel", ui, tslide["headline"]))
    parts.append("</div></div></div>")

    return {
        "key": f"{fmt}-{tid}",
        "format": fmt,
        "folder": spec["folder"],
        "filename": f"{tid}-ipad-13.png",
        "title": f"{brief['app_name']} — iPad Pro 13 {tid}",
        "width": w,
        "height": h,
        "aspect": spec["aspect"],
        "text_coverage_limit": spec["text_coverage_limit"],
        "body": "".join(parts),
    }


def _render_feature_graphic(
    brief: dict,
    tok: dict,
    has_assets: dict[str, bool],
    ui: dict[str, str],
) -> dict:
    fmt = "play-feature"
    spec = FORMAT_SPECS[fmt]
    w, h = spec["width"], spec["height"]
    cat_txt = brief["category"] or ui["feature_tag"]
    slot_id = brief["feature_screenshot_slot"]

    parts: list[str] = [f'<div class="sheet fmt-{fmt}" data-format="{fmt}" data-layout="feature-banner">']
    parts.append(_render_backdrop(tok, w, h))
    parts.append('<div class="banner-grid">')
    parts.append('<div class="banner-copy" data-text-block="1">')
    parts.append('<div class="banner-brand">')
    parts.append(_render_app_icon(brief, has_assets, "banner-icon"))
    parts.append(f'<span class="banner-app" data-t="1" data-fact="app_name">{_e(brief["app_name"])}</span>')
    parts.append(f'<span class="banner-cat" data-t="1">{_e(cat_txt)}</span>')
    parts.append("</div>")
    parts.append(f'<h1 class="banner-h1" data-t="1">{_e(brief["feature_headline"])}</h1>')
    if brief["feature_subheadline"]:
        parts.append(f'<p class="banner-sub" data-t="1">{_e(brief["feature_subheadline"])}</p>')
    if brief["trust_badge"]:
        parts.append(f'<div class="banner-pills"><span class="banner-pill primary" data-t="1">{_e(brief["trust_badge"])}</span></div>')
    parts.append("</div>")

    parts.append('<div class="banner-visual"><div class="banner-phone">')
    parts.append(_render_screen_inner(slot_id, "cover", has_assets, "android", "android-punch", ui, brief["app_name"]))
    parts.append("</div></div></div></div>")

    return {
        "key": fmt,
        "format": fmt,
        "folder": spec["folder"],
        "filename": "feature-graphic-1024x500.png",
        "title": f"{brief['app_name']} — Google Play Feature Graphic",
        "width": w,
        "height": h,
        "aspect": spec["aspect"],
        "text_coverage_limit": spec["text_coverage_limit"],
        "body": "".join(parts),
    }


def _render_share_og(
    brief: dict,
    tok: dict,
    has_assets: dict[str, bool],
    ui: dict[str, str],
) -> dict:
    fmt = "share-og"
    spec = FORMAT_SPECS[fmt]
    w, h = spec["width"], spec["height"]
    avail = brief["availability"] or ui["default_availability"]
    main_slot = brief["feature_screenshot_slot"]
    back_slot = brief["share_secondary_slot"] or main_slot

    parts: list[str] = [f'<div class="sheet fmt-{fmt}" data-format="{fmt}" data-layout="share-og">']
    parts.append(_render_backdrop(tok, w, h))
    parts.append('<div class="banner-grid">')
    parts.append('<div class="banner-copy" data-text-block="1">')
    parts.append('<div class="banner-brand">')
    parts.append(_render_app_icon(brief, has_assets, "banner-icon"))
    parts.append(f'<span class="banner-app" data-t="1" data-fact="app_name">{_e(brief["app_name"])}</span>')
    if brief["category"]:
        parts.append(f'<span class="banner-cat" data-t="1">{_e(brief["category"])}</span>')
    parts.append("</div>")
    parts.append(f'<h1 class="banner-h1" data-t="1">{_e(brief["share_headline"])}</h1>')
    if brief["share_subheadline"]:
        parts.append(f'<p class="banner-sub" data-t="1">{_e(brief["share_subheadline"])}</p>')
    parts.append('<div class="banner-pills">')
    parts.append(f'<span class="banner-pill primary" data-t="1">{_e(avail)}</span>')
    if brief["developer"]:
        parts.append(f'<span class="banner-pill" data-t="1">{_e(brief["developer"])}</span>')
    parts.append("</div></div>")

    parts.append('<div class="banner-visual">')
    parts.append('<div class="banner-phone back">')
    parts.append(_render_screen_inner(back_slot, "cover", has_assets, "iphone", "clean-bezel", ui, f"{brief['app_name']} preview"))
    parts.append("</div>")
    parts.append('<div class="banner-phone main">')
    parts.append(_render_screen_inner(main_slot, "cover", has_assets, "iphone", brief["device_frame"], ui, brief["app_name"]))
    parts.append("</div></div></div></div>")

    return {
        "key": fmt,
        "format": fmt,
        "folder": spec["folder"],
        "filename": "share-og-1200x630.png",
        "title": f"{brief['app_name']} — Launch Share OG Card",
        "width": w,
        "height": h,
        "aspect": spec["aspect"],
        "text_coverage_limit": spec["text_coverage_limit"],
        "body": "".join(parts),
    }


def compose_pages(
    brief: dict,
    formats: list[str],
    tok: dict,
    has_assets: dict[str, bool],
) -> tuple[str, list[str], dict[str, dict], dict[str, str]]:
    """Compose shared CSS and requested pages for one locale."""
    lang = brief.get("lang", "en")
    ui = UI_STRINGS.get(lang, UI_STRINGS["en"])
    common_css = build_common_css(tok, lang)
    page_order: list[str] = []
    pages: dict[str, dict] = {}
    expected_facts: dict[str, str] = {"app_name": brief["app_name"]}

    for s in brief["slides"]:
        expected_facts[f"slide_{s['id']}_headline"] = s["headline"]
        for m_idx, m in enumerate(s.get("metrics") or []):
            if m.get("value"):
                expected_facts[f"slide_{s['id']}_m{m_idx}"] = m["value"]

    for fmt in formats:
        if fmt in ("ios-iphone-69", "ios-iphone-65", "play-phone"):
            for s in brief["slides"]:
                p = _render_phone_slide(fmt, s, brief, tok, has_assets, ui)
                page_order.append(p["key"])
                pages[p["key"]] = p
        elif fmt == "ios-ipad-13":
            for ts in brief["tablet_slides"]:
                p = _render_tablet_slide(ts, brief, tok, has_assets, ui)
                page_order.append(p["key"])
                pages[p["key"]] = p
        elif fmt == "play-feature":
            p = _render_feature_graphic(brief, tok, has_assets, ui)
            page_order.append(p["key"])
            pages[p["key"]] = p
        elif fmt == "share-og":
            p = _render_share_og(brief, tok, has_assets, ui)
            page_order.append(p["key"])
            pages[p["key"]] = p

    return common_css, page_order, pages, expected_facts
