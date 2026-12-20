"""HTML/CSS/SVG Bento Grid layouts for Bento Cards Tutorial Video Cover (16:9, 9:16, 3:4).

Each format composes crisp rounded modular cards (hero title tile, step/metric accent tile,
framed tutorial screenshot or modular step grid, outcome bar, and highlight/tool tiles)
strictly inside verified platform safe zones.
"""
from __future__ import annotations

import html
import re

import sk_layout

# Screenshot inner frame slot sizes (width, height) in logical pixels
SLOTS = {
    ("16x9", "A"): (864, 660),
    ("16x9", "B"): (896, 480),
    ("9x16", "A"): (716, 286),
    ("9x16", "B"): (716, 344),
    ("3x4", "A"): (884, 412),
    ("3x4", "B"): (884, 492),
}


def slot_size(fmt: str, variant: str) -> tuple[int, int]:
    return SLOTS[(fmt, variant)]


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def render_title_html(lines: list[str], accent: str, breaks: bool, lang: str) -> str:
    """Format headline lines with optional accent highlight and protected number runs."""
    def mark_accent(line: str) -> str:
        if not accent:
            return sk_layout.protect(line)
        pat = re.compile(re.escape(accent), re.IGNORECASE)
        parts = []
        pos = 0
        for m in pat.finditer(line):
            if m.start() > pos:
                parts.append(sk_layout.protect(line[pos : m.start()]))
            parts.append('<span class="hl">%s</span>' % sk_layout.protect(m.group(0)))
            pos = m.end()
        if pos < len(line):
            parts.append(sk_layout.protect(line[pos:]))
        return "".join(parts)

    if breaks and len(lines) > 1:
        return "<br>".join(mark_accent(ln) for ln in lines)
    sep = "" if lang in ("zh", "ja") else " "
    return mark_accent(sep.join(lines))


def keepout_divs(zones: list[dict]) -> str:
    """Invisible data-keepout boxes checked by sk_layout.AUDIT_JS."""
    out = []
    for z in zones:
        l, t, w, h = z["box"]
        out.append(
            '<div class="ko" data-keepout="%s" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx"></div>'
            % (esc(z["id"]), l, t, w, h)
        )
    return "".join(out)


def badge_tile_html(ctx: dict, compact: bool = False, tall: bool = False) -> str:
    """High-contrast accent tile showcasing step count or core metric."""
    badge = ctx.get("badge") or ctx.get("duration") or "GUIDE"
    sub = ""
    if tall and ctx.get("duration") and ctx.get("badge"):
        sub = '<div class="badge-sub">%s</div>' % esc(ctx["duration"])
    cls = "tile tile-accent"
    if compact:
        cls += " compact"
    if tall:
        cls += " tall"
    return (
        '<div class="%s">'
        '<div class="tile-kicker"><span class="k-dot"></span><span>TUTORIAL</span></div>'
        '<div class="badge-val sk-text" data-t="badge" data-fit data-min="%d" data-lines="2">%s</div>'
        '%s'
        '</div>'
        % (cls, max(24, round(ctx["badge_px"] * 0.65)), sk_layout.protect(badge), sub)
    )


def meta_tile_html(ctx: dict, compact: bool = False) -> str:
    """Channel identity, duration pill, and tool badge card."""
    logo = '<img class="ch-logo" src="%s" alt="">' % esc(ctx["logo"]) if ctx.get("logo") else ""
    ch_txt = ctx.get("channel") or "Tutorial"
    ch_html = '<div class="ch-row">%s<span class="ch-name" data-t="channel" data-group="meta">%s</span></div>' % (
        logo,
        esc(ch_txt),
    )

    pills = []
    if ctx.get("duration"):
        pills.append('<span class="m-pill m-dur" data-t="duration" data-group="meta">%s</span>' % esc(ctx["duration"]))
    for tool in (ctx.get("tools_badges") or [])[:2]:
        pills.append('<span class="m-pill">%s</span>' % esc(tool))
    if not pills and ctx.get("highlights"):
        for hi in ctx["highlights"][:2]:
            pills.append('<span class="m-pill">%s</span>' % esc(hi))

    pills_html = '<div class="meta-pills">%s</div>' % "".join(pills) if pills else ""
    return '<div class="tile tile-alt meta-tile %s">%s%s</div>' % (
        "compact" if compact else "",
        ch_html,
        pills_html,
    )


def hero_tile_html(ctx: dict, show_chips: bool = True, compact: bool = False) -> str:
    """Primary Bento card holding the auto-fitted headline and optional highlight chips."""
    title_inner = render_title_html(ctx["lines"], ctx["accent"], ctx.get("breaks", True), ctx["lang"])
    title_html = (
        '<div class="title-slot">'
        '<h1 class="sk-text sk-title main-title" data-t="main" data-fit data-min="%d" data-lines="%d">%s</h1>'
        '</div>'
        % (ctx["min_px"], ctx["max_lines"], title_inner)
    )
    chips_html = ""
    if show_chips:
        chips = (ctx.get("highlights") or [])[:3]
        if not chips and ctx.get("steps") and ctx.get("shot"):
            chips = ["%d. %s" % (i, s) for i, s in enumerate(ctx["steps"][:3], 1)]
        if chips:
            items = "".join('<span class="h-chip">%s</span>' % esc(c) for c in chips)
            chips_html = '<div class="hero-chips">%s</div>' % items
    return '<div class="tile tile-hero %s">%s%s</div>' % (
        "compact" if compact else "",
        title_html,
        chips_html,
    )


def outcome_tile_html(ctx: dict, compact: bool = False) -> str:
    """High-contrast dark Bento card highlighting the tutorial outcome at a glance."""
    text = ctx.get("outcome") or (
        " -> ".join(ctx["steps"][:2]) if ctx.get("steps") else ctx.get("badge") or ""
    )
    if not text:
        text = ctx.get("channel") or "Step-by-step workflow"
    return (
        '<div class="tile tile-dark outcome-tile %s">'
        '<div class="out-head"><span class="out-tag">RESULT</span><span class="out-arrow">&#8599;</span></div>'
        '<div class="out-val sk-text" data-t="outcome" data-fit data-min="%d" data-lines="2">%s</div>'
        '</div>'
        % ("compact" if compact else "", max(22, round(ctx["outcome_px"] * 0.68)), sk_layout.protect(text))
    )


def tool_tile_html(ctx: dict, compact: bool = False) -> str:
    """Secondary modular card for tools, duration or key highlights (avoids duplicating hero chips)."""
    tools = list(ctx.get("tools_badges") or [])
    highlights = list(ctx.get("highlights") or [])
    if tools:
        items = tools[:3]
        kicker = "TOOLS"
    else:
        items = highlights[:3]
        kicker = "HIGHLIGHTS"
    if not items and ctx.get("steps"):
        items = ["%02d %s" % (i, s) for i, s in enumerate(ctx["steps"][:2], 1)]
        kicker = "STEPS"
    if not items and ctx.get("duration"):
        items = [ctx["duration"]]
        kicker = "RUNTIME"
    chips = "".join('<span class="t-chip">%s</span>' % esc(it) for it in items)
    if not chips:
        chips = '<span class="t-chip">%s</span>' % esc(ctx.get("badge") or "Step-by-step")
    return (
        '<div class="tile tile-tint tool-tile %s">'
        '<div class="tool-kicker">%s</div>'
        '<div class="tool-chips">%s</div>'
        '</div>'
        % ("compact" if compact else "", kicker, chips)
    )


def steps_mini_tile_html(ctx: dict) -> str:
    """Compact numbered step list card used in 16:9 variant B."""
    steps = (ctx.get("steps") or [])[:3]
    if not steps:
        return tool_tile_html(ctx)
    rows = "".join(
        '<div class="sm-row"><span class="sm-idx">%02d</span><span class="sm-txt">%s</span></div>'
        % (i, esc(s))
        for i, s in enumerate(steps, 1)
    )
    return (
        '<div class="tile tile-card steps-mini-tile">'
        '<div class="tool-kicker">WORKFLOW</div>'
        '<div class="sm-list">%s</div>'
        '</div>'
        % rows
    )


def media_tile_html(ctx: dict, compact: bool = False) -> str:
    """Screenshot preview card (with optional window header & cutout) or modular step-grid tile."""
    shot = ctx.get("shot")
    if shot:
        chrome = ""
        if shot.get("window_chrome", True):
            cap = esc(shot.get("label") or ctx.get("channel") or "Preview")
            chrome = (
                '<div class="win-bar">'
                '<span class="win-dots"><i></i><i></i><i></i></span>'
                '<span class="win-cap">%s</span>'
                '</div>'
                % cap
            )
        fit_cls = "shot-img contain" if shot["fit"] == "contain" else "shot-img cover"
        cutout_html = '<img class="cutout" src="%s" alt="">' % esc(ctx["cutout"]) if ctx.get("cutout") else ""
        return (
            '<div class="tile tile-media %s" data-keepout="shot">'
            '%s'
            '<div class="shot-wrap"><img class="%s" src="%s" alt=""></div>'
            '%s'
            '</div>'
            % ("compact" if compact else "", chrome, fit_cls, esc(shot["uri"]), cutout_html)
        )

    steps = (ctx.get("steps") or [])[:4]
    cards = []
    for idx, label in enumerate(steps, 1):
        cards.append(
            '<div class="step-subcard">'
            '<div class="step-top"><span class="step-num">%02d</span><span class="step-ok">&#10003;</span></div>'
            '<div class="step-txt">%s</div>'
            '</div>'
            % (idx, esc(label))
        )
    grid_cls = "step-grid g2" if len(cards) >= 4 else "step-grid g1"
    header = esc(ctx.get("channel") or "Step Breakdown")
    return (
        '<div class="tile tile-media steps-tile %s">'
        '<div class="win-bar"><span class="win-dots"><i></i><i></i><i></i></span>'
        '<span class="win-cap">%s</span></div>'
        '<div class="%s">%s</div>'
        '</div>'
        % ("compact" if compact else "", header, grid_cls, "".join(cards))
    )


def quiet_tile_html() -> str:
    """Text-free decorative Bento tile that yields cleanly to the YouTube bottom-right duration badge."""
    return (
        '<div class="tile tile-quiet" aria-hidden="true">'
        '<svg viewBox="0 0 452 198" width="452" height="198" class="quiet-svg">'
        '<circle cx="76" cy="99" r="56" fill="none" stroke="currentColor" stroke-width="2" opacity="0.16"/>'
        '<circle cx="76" cy="99" r="30" fill="none" stroke="currentColor" stroke-width="2" opacity="0.24"/>'
        '<line x1="164" y1="68" x2="292" y2="68" stroke="currentColor" stroke-width="6" stroke-linecap="round" opacity="0.14"/>'
        '<line x1="164" y1="98" x2="250" y2="98" stroke="currentColor" stroke-width="6" stroke-linecap="round" opacity="0.10"/>'
        '<line x1="164" y1="128" x2="210" y2="128" stroke="currentColor" stroke-width="6" stroke-linecap="round" opacity="0.08"/>'
        '</svg>'
        '</div>'
    )


def vertical_frame_deco() -> str:
    """Subtle border-only decorative bento tiles in the 9:16 outer UI margins (no text)."""
    return (
        '<div class="v-deco-layer" aria-hidden="true">'
        '<div class="v-deco" style="left:128px;top:48px;width:440px;height:218px"></div>'
        '<div class="v-deco v-deco-tint" style="left:584px;top:48px;width:296px;height:218px"></div>'
        '<div class="v-deco" style="left:128px;top:1264px;width:360px;height:250px"></div>'
        '<div class="v-deco v-deco-tint" style="left:504px;top:1264px;width:376px;height:250px"></div>'
        '<div class="v-deco" style="left:128px;top:1530px;width:752px;height:220px"></div>'
        '</div>'
    )


def base_css(ctx: dict, w: int, h: int, radius: int) -> str:
    th = ctx["theme"]
    g = ctx["grid"]
    f = ctx["fonts"]
    return """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:%(w)dpx;height:%(h)dpx;overflow:hidden;font-family:"%(body_font)s",sans-serif;color:%(ink)s}
.sk-canvas{
  position:relative;width:%(w)dpx;height:%(h)dpx;overflow:hidden;
  background:%(stage)s;
  background-image:radial-gradient(%(stage_dot)s 2px, transparent 2px);
  background-size:28px 28px;
}
.ko{position:absolute;pointer-events:none}
.slot{position:absolute}

.tile{
  width:100%%;height:100%%;
  border-radius:%(rad)dpx;
  border:%(bpx)dpx solid %(border)s;
  box-shadow:%(shadow)s;
  overflow:hidden;
  position:relative;
  display:flex;flex-direction:column;
}
.tile-hero{
  background:%(card)s;
  padding:26px 34px;
  justify-content:space-between;
}
.tile-hero.compact{padding:12px 24px}
.tile-card{background:%(card)s;padding:24px 28px;justify-content:space-between}
.tile-alt{background:%(card_alt)s;border-color:%(border_strong)s;padding:22px 28px;justify-content:space-between}
.tile-alt.compact{padding:14px 20px}
.tile-tint{background:%(card_tint)s;border-color:%(border)s;padding:22px 26px;justify-content:space-between}
.tile-tint.compact{padding:16px 20px}
.tile-accent{
  background:%(accent)s;color:%(accent_ink)s;
  border-color:rgba(255,255,255,0.22);
  box-shadow:%(shadow_accent)s;
  padding:22px 28px;justify-content:space-between;
}
.tile-accent.compact{padding:14px 20px}
.tile-accent.tall{padding:26px 24px}
.tile-dark{
  background:%(dark_card)s;color:%(dark_card_ink)s;
  border-color:rgba(255,255,255,0.12);
  padding:24px 32px;justify-content:space-between;
}
.tile-dark.compact{padding:16px 22px}
.tile-quiet{
  background:%(card_muted)s;
  border:%(bpx)dpx dashed %(border_strong)s;
  box-shadow:none;color:%(ink_muted)s;
}
.quiet-svg{width:100%%;height:100%%;display:block}
.tile-stripe{
  background:linear-gradient(180deg, %(accent)s 0%%, %(accent_2)s 100%%);
  border-color:rgba(255,255,255,0.2);
}

.tile-kicker{
  display:inline-flex;align-items:center;gap:10px;
  font-family:"%(mono_font)s","%(body_font)s",sans-serif;
  font-size:18px;font-weight:700;letter-spacing:0.12em;opacity:0.86;line-height:1;
}
.tile-accent.compact .tile-kicker{font-size:14px;gap:8px}
.k-dot{width:9px;height:9px;border-radius:50%%;background:currentColor;display:inline-block}
.badge-val{
  font-family:"%(mono_font)s","%(title_font)s",sans-serif;
  font-size:%(badge_px)dpx;font-weight:700;line-height:1.38;letter-spacing:-0.01em;
  padding:4px 0;overflow:hidden;max-height:100%%;
}
.badge-sub{
  margin-top:8px;padding:6px 12px;border-radius:10px;align-self:flex-start;
  background:rgba(255,255,255,0.18);
  font-family:"%(mono_font)s","%(body_font)s",sans-serif;
  font-size:20px;font-weight:700;line-height:1.1;
}

.ch-row{display:flex;align-items:center;gap:12px;min-width:0}
.ch-logo{height:38px;width:auto;border-radius:8px;display:block;flex-shrink:0}
.tile-alt.compact .ch-logo{height:28px}
.ch-name{
  font-family:"%(title_font)s","%(body_font)s",sans-serif;
  font-size:%(channel_px)dpx;font-weight:700;color:%(ink)s;
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis;line-height:1.45;padding:4px 0;
}
.meta-pills{display:flex;flex-wrap:wrap;gap:10px;align-items:center}
.m-pill{
  display:inline-flex;align-items:center;padding:7px 14px;border-radius:999px;
  background:%(card)s;border:1.5px solid %(border)s;
  font-family:"%(mono_font)s","%(body_font)s",sans-serif;
  font-size:20px;font-weight:600;color:%(ink_muted)s;line-height:1.1;white-space:nowrap;
}
.m-pill.m-dur{background:%(accent_soft)s;border-color:transparent;color:%(accent_soft_ink)s;font-weight:700}
.tile-alt.compact .m-pill{padding:5px 10px;font-size:17px}

.title-slot{
  flex:1 1 auto;min-height:0;display:flex;align-items:center;
}
.main-title{
  display:block;width:100%%;max-height:100%%;overflow:hidden;
  padding:10px 6px;
  font-family:"%(title_font)s",sans-serif;
  font-size:%(start_px)dpx;font-weight:%(title_w)d;
  line-height:%(lh).2f;letter-spacing:-0.025em;color:%(ink)s;
}
.main-title .hl{color:%(accent)s}

.hero-chips{
  display:flex;flex-wrap:wrap;gap:10px;padding-top:16px;
  border-top:1.5px solid %(border)s;
}
.tile-hero.compact .hero-chips{padding-top:12px;gap:8px}
.h-chip{
  display:inline-flex;align-items:center;padding:8px 16px;border-radius:12px;
  background:%(accent_soft)s;color:%(accent_soft_ink)s;
  font-family:"%(body_font)s",sans-serif;
  font-size:%(chip_px)dpx;font-weight:600;line-height:1.15;white-space:nowrap;
}

.out-head{display:flex;justify-content:space-between;align-items:center}
.out-tag{
  font-family:"%(mono_font)s","%(body_font)s",sans-serif;
  font-size:17px;font-weight:700;letter-spacing:0.12em;color:%(dark_card_muted)s;
}
.tile-dark.compact .out-tag{font-size:14px}
.out-arrow{
  display:inline-flex;align-items:center;justify-content:center;
  width:38px;height:38px;border-radius:12px;
  background:%(accent)s;color:%(accent_ink)s;font-size:22px;font-weight:700;
}
.tile-dark.compact .out-arrow{width:30px;height:30px;font-size:18px;border-radius:9px}
.out-val{
  font-family:"%(body_font)s",sans-serif;
  font-size:%(outcome_px)dpx;font-weight:700;line-height:1.38;
  padding:4px 0;color:%(dark_card_ink)s;overflow:hidden;
}

.tool-kicker{
  font-family:"%(mono_font)s","%(body_font)s",sans-serif;
  font-size:17px;font-weight:700;letter-spacing:0.11em;color:%(ink_muted)s;
}
.tool-tile.compact .tool-kicker{font-size:14px}
.tool-chips{display:flex;flex-wrap:wrap;gap:10px;align-content:flex-end}
.t-chip{
  display:inline-flex;align-items:center;padding:8px 16px;border-radius:12px;
  background:%(card)s;border:1.5px solid %(border_strong)s;
  font-family:"%(body_font)s",sans-serif;font-size:22px;font-weight:600;color:%(ink)s;line-height:1.15;
}
.tool-tile.compact .t-chip{padding:6px 12px;font-size:18px}

.sm-list{display:flex;flex-direction:column;gap:12px;margin-top:10px}
.sm-row{
  display:flex;align-items:center;gap:12px;padding:12px 16px;border-radius:14px;
  background:%(card_tint)s;border:1.5px solid %(border)s;
}
.sm-idx{
  font-family:"%(mono_font)s",sans-serif;font-size:20px;font-weight:700;
  color:%(accent_ink)s;background:%(accent)s;padding:4px 10px;border-radius:8px;flex-shrink:0;
}
.sm-txt{
  font-size:22px;font-weight:600;color:%(ink)s;
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis;
}

.tile-media{background:%(card)s}
.win-bar{
  height:52px;padding:0 22px;flex-shrink:0;
  display:flex;align-items:center;gap:14px;
  background:%(chrome_bg)s;border-bottom:1.5px solid %(border)s;
}
.tile-media.compact .win-bar{height:40px;padding:0 16px}
.win-dots{display:inline-flex;gap:8px;align-items:center}
.win-dots i{width:11px;height:11px;border-radius:50%%;display:block;background:%(border_strong)s}
.win-dots i:first-child{background:%(accent)s}
.win-dots i:nth-child(2){background:%(accent_2)s}
.tile-media.compact .win-dots i{width:9px;height:9px}
.win-cap{
  font-family:"%(mono_font)s","%(body_font)s",sans-serif;
  font-size:19px;font-weight:600;color:%(ink_muted)s;
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis;
}
.tile-media.compact .win-cap{font-size:16px}
.shot-wrap{flex:1 1 auto;min-height:0;width:100%%;overflow:hidden;background:%(card)s;position:relative;display:flex;align-items:center;justify-content:center}
.shot-img{width:100%%;height:100%%;display:block}
.shot-img.cover{object-fit:cover}
.shot-img.contain{object-fit:contain;padding:8px}
.cutout{
  position:absolute;right:18px;bottom:0;max-height:84%%;max-width:44%%;
  object-fit:contain;filter:drop-shadow(0 16px 28px rgba(15,23,42,0.28));z-index:5;
}

.step-grid{
  flex:1 1 auto;min-height:0;padding:22px;
  display:grid;gap:14px;background:%(card_tint)s;
}
.tile-media.compact .step-grid{padding:14px;gap:10px}
.step-grid.g1{grid-template-columns:1fr;align-content:center}
.step-grid.g2{grid-template-columns:1fr 1fr;grid-template-rows:1fr 1fr}
.step-subcard{
  background:%(card)s;border:1.5px solid %(border)s;border-radius:18px;
  padding:18px 20px;display:flex;flex-direction:column;justify-content:space-between;gap:10px;
}
.tile-media.compact .step-subcard{padding:12px 14px;border-radius:14px;gap:6px}
.step-top{display:flex;justify-content:space-between;align-items:center}
.step-num{
  font-family:"%(mono_font)s",sans-serif;font-size:22px;font-weight:700;
  color:%(accent_ink)s;background:%(accent)s;padding:5px 12px;border-radius:10px;line-height:1;
}
.tile-media.compact .step-num{font-size:17px;padding:4px 9px}
.step-ok{
  display:inline-flex;align-items:center;justify-content:center;
  width:32px;height:32px;border-radius:50%%;
  background:%(accent_soft)s;color:%(accent_soft_ink)s;font-size:18px;font-weight:700;
}
.tile-media.compact .step-ok{width:26px;height:26px;font-size:15px}
.step-txt{
  font-family:"%(title_font)s","%(body_font)s",sans-serif;
  font-size:27px;font-weight:700;color:%(ink)s;line-height:1.25;
}
.tile-media.compact .step-txt{font-size:21px}

.v-deco-layer{position:absolute;inset:0;pointer-events:none}
.v-deco{
  position:absolute;border-radius:24px;
  border:2px dashed %(border)s;background:%(card_muted)s;opacity:0.55;
}
.v-deco-tint{background:%(card_alt)s;opacity:0.42}
""" % {
        "w": w,
        "h": h,
        "rad": radius,
        "bpx": g["border_px"],
        "stage": th["stage"],
        "stage_dot": th["stage_dot"],
        "card": th["card"],
        "card_alt": th["card_alt"],
        "card_tint": th["card_tint"],
        "card_muted": th["card_muted"],
        "dark_card": th["dark_card"],
        "dark_card_ink": th["dark_card_ink"],
        "dark_card_muted": th["dark_card_muted"],
        "accent": th["accent"],
        "accent_2": th["accent_2"],
        "accent_ink": th["accent_ink"],
        "accent_soft": th["accent_soft"],
        "accent_soft_ink": th["accent_soft_ink"],
        "ink": th["ink"],
        "ink_muted": th["ink_muted"],
        "border": th["border"],
        "border_strong": th["border_strong"],
        "chrome_bg": th["chrome_bg"],
        "shadow": th["shadow"],
        "shadow_accent": th["shadow_accent"],
        "title_font": f["title"],
        "title_w": f["title_weight"],
        "body_font": f["body"],
        "mono_font": f["mono"],
        "start_px": ctx["start_px"],
        "lh": ctx["line_height"],
        "badge_px": ctx["badge_px"],
        "outcome_px": ctx["outcome_px"],
        "channel_px": ctx["channel_px"],
        "chip_px": ctx["chip_px"],
    }


def _slot(left: int, top: int, width: int, height: int, inner: str) -> str:
    return '<div class="slot" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx">%s</div>' % (
        left,
        top,
        width,
        height,
        inner,
    )


def layout_16x9(ctx: dict, variant: str) -> tuple[str, str]:
    w, h = 1920, 1080
    css = base_css(ctx, w, h, ctx["grid"]["radius_16x9"])
    if variant == "A":
        slots = [
            _slot(52, 48, 394, 158, badge_tile_html(ctx)),
            _slot(466, 48, 474, 158, meta_tile_html(ctx)),
            _slot(52, 226, 888, 562, hero_tile_html(ctx, show_chips=True)),
            _slot(52, 808, 888, 218, outcome_tile_html(ctx)),
            _slot(960, 48, 908, 760, media_tile_html(ctx)),
            _slot(960, 828, 436, 198, tool_tile_html(ctx)),
            _slot(1416, 828, 452, 198, quiet_tile_html()),
        ]
    else:
        slots = [
            _slot(52, 48, 1208, 380, hero_tile_html(ctx, show_chips=False)),
            _slot(1280, 48, 448, 196, badge_tile_html(ctx)),
            _slot(1280, 264, 448, 164, meta_tile_html(ctx)),
            _slot(1748, 48, 120, 380, '<div class="tile tile-stripe" aria-hidden="true"></div>'),
            _slot(52, 448, 940, 578, media_tile_html(ctx)),
            _slot(1012, 448, 384, 340, outcome_tile_html(ctx)),
            _slot(1012, 808, 384, 218, tool_tile_html(ctx)),
            _slot(1416, 448, 452, 360, steps_mini_tile_html(ctx)),
            _slot(1416, 828, 452, 198, quiet_tile_html()),
        ]
    body = '<div class="sk-canvas" data-safe="%s">%s%s</div>' % (
        ctx["safe"],
        keepout_divs(ctx["zones"]),
        "".join(slots),
    )
    return body, css


def layout_9x16(ctx: dict, variant: str) -> tuple[str, str]:
    w, h = 1080, 1920
    css = base_css(ctx, w, h, ctx["grid"]["radius_9x16"])
    if variant == "A":
        slots = [
            _slot(128, 296, 336, 108, badge_tile_html(ctx, compact=True)),
            _slot(480, 296, 400, 108, meta_tile_html(ctx, compact=True)),
            _slot(128, 420, 752, 344, hero_tile_html(ctx, show_chips=False, compact=True)),
            _slot(128, 780, 752, 316, media_tile_html(ctx, compact=True)),
            _slot(128, 1112, 752, 128, outcome_tile_html(ctx, compact=True)),
        ]
    else:
        slots = [
            _slot(128, 296, 512, 356, hero_tile_html(ctx, show_chips=False, compact=True)),
            _slot(656, 296, 224, 198, badge_tile_html(ctx, compact=True, tall=True)),
            _slot(656, 510, 224, 142, meta_tile_html(ctx, compact=True)),
            _slot(128, 668, 752, 400, media_tile_html(ctx, compact=True)),
            _slot(128, 1084, 486, 156, outcome_tile_html(ctx, compact=True)),
            _slot(630, 1084, 250, 156, tool_tile_html(ctx, compact=True)),
        ]
    body = '<div class="sk-canvas" data-safe="%s">%s%s%s</div>' % (
        ctx["safe"],
        vertical_frame_deco(),
        keepout_divs(ctx["zones"]),
        "".join(slots),
    )
    return body, css


def layout_3x4(ctx: dict, variant: str) -> tuple[str, str]:
    w, h = 1080, 1440
    css = base_css(ctx, w, h, ctx["grid"]["radius_3x4"])
    if variant == "A":
        slots = [
            _slot(78, 78, 396, 132, badge_tile_html(ctx)),
            _slot(492, 78, 510, 132, meta_tile_html(ctx)),
            _slot(78, 228, 924, 424, hero_tile_html(ctx, show_chips=True)),
            _slot(78, 670, 924, 456, media_tile_html(ctx)),
            _slot(78, 1144, 620, 148, outcome_tile_html(ctx)),
            _slot(716, 1144, 286, 148, tool_tile_html(ctx, compact=True)),
        ]
    else:
        slots = [
            _slot(78, 78, 650, 396, hero_tile_html(ctx, show_chips=False, compact=True)),
            _slot(746, 78, 256, 224, badge_tile_html(ctx, tall=True)),
            _slot(746, 320, 256, 154, meta_tile_html(ctx, compact=True)),
            _slot(78, 492, 924, 574, media_tile_html(ctx)),
            _slot(78, 1084, 584, 208, outcome_tile_html(ctx)),
            _slot(680, 1084, 322, 208, tool_tile_html(ctx)),
        ]
    body = '<div class="sk-canvas" data-safe="%s">%s%s</div>' % (
        ctx["safe"],
        keepout_divs(ctx["zones"]),
        "".join(slots),
    )
    return body, css


LAYOUTS = {
    "16x9": layout_16x9,
    "9x16": layout_9x16,
    "3x4": layout_3x4,
}
