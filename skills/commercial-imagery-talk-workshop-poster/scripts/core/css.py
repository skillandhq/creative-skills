"""Stylesheet for the selected style and language. Lengths are written in card units (`u`)."""

from __future__ import annotations

import re

_UNIT = re.compile(r"(?<![\w#.-])(-?\d*\.?\d+)u\b")

FONT_STACKS = {
    "marquee": ('"tw-body","tw-cjk",sans-serif', '"tw-body","tw-cjk",sans-serif'),
    "lecture-hall": ('"tw-disp","tw-cjkd","tw-cjk",serif', '"tw-disp","tw-cjkd","tw-cjk",serif'),
    "night-signal": ('"tw-disp","tw-cjk",sans-serif', '"tw-disp","tw-cjk",sans-serif'),
}

BASE = [
    ".card{position:relative;overflow:hidden;display:flex;flex-direction:column;background:var(--bg);color:var(--fg);font-family:var(--fb);font-weight:400;line-height:1.3;font-kerning:normal;-webkit-font-smoothing:antialiased;text-rendering:geometricPrecision}",
    ".card,.card *{box-sizing:border-box;margin:0;padding:0}",
    ".card i,.card b{font-style:normal}",
    ".artw{position:absolute;left:0;top:0;right:0;bottom:0;overflow:hidden;z-index:0}",
    ".art{position:absolute;pointer-events:none}",
    ".pad{position:relative;z-index:1;flex:1 1 auto;min-height:0;display:flex;flex-direction:column;padding:6.2u 7u 0}",
    ".top{display:flex;align-items:center;justify-content:space-between;gap:3u;flex:none}",
    ".org{display:flex;align-items:center;gap:1.6u;min-width:0}",
    ".logo{width:6u;height:6u;border-radius:1.4u;background:#fff;padding:.7u;object-fit:contain;flex:none;display:block}",
    ".orgn{font:700 2.5u/1.15 var(--fb);letter-spacing:.005em}",
    ".ed{font:500 1.9u/1 var(--fm);color:var(--mut);letter-spacing:.08em;padding-left:1.6u;border-left:.2u solid var(--line);white-space:nowrap}",
    ".tag{flex:none;font:600 1.85u/1 var(--fm);letter-spacing:.14em;text-transform:uppercase;padding:1.15u 2u;border-radius:99u;background:var(--chip);color:var(--on-chip);white-space:nowrap}",
    ".hero{flex:1 1 auto;min-height:30u;display:flex;align-items:flex-end;padding:3u 0 3.4u}",
    ".dt{display:flex;align-items:flex-end;gap:2.2u;flex:none}",
    ".dd{font-family:var(--fn);font-weight:var(--nw);font-size:28u;line-height:.76;letter-spacing:-.045em;color:var(--num);font-variant-numeric:lining-nums tabular-nums;margin-left:-.04em}",
    ".dm{display:flex;flex-direction:column;gap:1u;padding-bottom:.2u}",
    ".dm b{font-family:var(--fn);font-weight:var(--nw);font-size:5.2u;line-height:1;letter-spacing:-.01em;color:var(--num)}",
    ".dm i{font:500 2u/1 var(--fm);letter-spacing:.16em;color:var(--fg);white-space:nowrap}",
    ".kick{flex:none;font:600 2u/1.25 var(--fm);letter-spacing:.14em;text-transform:uppercase;color:var(--acc)}",
    ".ttl{flex:none;font-family:var(--fd);font-weight:var(--tw);letter-spacing:var(--tls);line-height:var(--tlh);text-wrap:balance;overflow-wrap:break-word;margin-top:1.6u}",
    ".nb{white-space:nowrap}",
    ".sub{flex:none;font:400 2.75u/1.38 var(--fb);text-wrap:pretty;max-width:88u;margin-top:2.2u}",
    ".spk{flex:none;display:flex;gap:2.4u 3.2u;margin-top:3.4u;padding-bottom:4.4u}",
    ".spk.g2{display:grid;grid-template-columns:1fr 1fr}",
    ".sp{display:flex;align-items:center;gap:1.7u;min-width:0}",
    ".av,.ph{width:8.2u;height:8.2u;border-radius:50%;flex:none;display:block;object-fit:cover}",
    ".spn{font:700 2.55u/1.15 var(--fb)}",
    ".spr{font:400 1.95u/1.28 var(--fb);color:var(--mut);margin-top:.45u}",
    ".band{position:relative;z-index:1;flex:none;background:var(--band);color:var(--on-band);padding:3.8u 7u 3.2u}",
    ".cols{display:grid;grid-template-columns:repeat(var(--n,3),minmax(0,1fr));gap:3.4u}",
    ".col{min-width:0;border-top:.3u solid var(--band-acc);padding-top:1.5u}",
    ".lab{font:600 1.75u/1.1 var(--fm);letter-spacing:.16em;text-transform:uppercase;color:var(--band-acc)}",
    ".v1{font:700 2.6u/1.2 var(--fb);margin-top:1u;overflow-wrap:anywhere;text-wrap:balance}",
    ".v2{font:500 2.05u/1.3 var(--fm);margin-top:.6u;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}",
    ".v3{font:400 1.95u/1.32 var(--fb);color:var(--band-mut);margin-top:.5u;overflow-wrap:anywhere}",
    ".cond{margin-top:2.6u;display:grid;grid-template-columns:19u minmax(0,1fr);gap:2.4u;align-items:start}",
    ".cond .lab{padding-top:.5u;line-height:1.35}",
    ".cl{list-style:none;display:grid;grid-template-columns:1fr 1fr;gap:.7u 3u}",
    ".cl.one{grid-template-columns:1fr}",
    ".cl li{font:400 1.95u/1.32 var(--fb);padding-left:1.9u;position:relative}",
    ".cl li::before{content:\"\";position:absolute;left:0;top:.72u;width:.8u;height:.8u;background:var(--band-acc);border-radius:50%}",
    ".foot{margin-top:2.4u;padding-top:1.5u;border-top:.15u solid var(--band-line);display:flex;justify-content:space-between;gap:3u;font:400 1.7u/1.35 var(--fm);color:var(--band-mut);text-wrap:balance}",
    ".foot span:last-child{text-align:right}",
    ".cta{display:inline-block;font:700 2.5u/1 var(--fb);padding:1.75u 3.2u;border-radius:99u;background:var(--band-acc);color:var(--band);white-space:nowrap}",
]

SOCIAL = [
    ".k-speaker .mid,.k-deadline .mid,.k-agenda .mid{flex:1 1 auto;min-height:0;display:flex;flex-direction:column;justify-content:center;padding:3u 0 4u}",
    ".sph{display:flex;align-items:center;gap:4.4u}",
    ".avl{width:34u;height:34u;border-radius:50%;flex:none;display:block;object-fit:cover}",
    ".sph .ttl{margin-top:1.4u}",
    ".rol{font:500 2.9u/1.3 var(--fb);color:var(--fg);margin-top:1.6u}",
    ".bio{font:400 3.05u/1.5 var(--fb);margin-top:5.4u;text-wrap:pretty}",
    ".ses{margin-top:5u;padding:.6u 0 .6u 3u;border-left:.5u solid var(--acc)}",
    ".slab{display:block;font:600 1.8u/1.1 var(--fm);letter-spacing:.16em;text-transform:uppercase;color:var(--acc)}",
    ".stx{font:600 3.5u/1.3 var(--fb);margin-top:1.3u;text-wrap:pretty}",
    ".k-agenda .mid{justify-content:flex-start}",
    ".ag{list-style:none;flex:1 1 auto;display:flex;flex-direction:column;margin-top:3.4u;border-bottom:.2u solid var(--line)}",
    ".ag li{flex:1 1 0;display:grid;grid-template-columns:27u minmax(0,1fr);gap:2u;align-items:center;border-top:.2u solid var(--line);padding:1u 0}",
    ".agt{font:500 2.7u/1.2 var(--fm);font-variant-numeric:tabular-nums;color:var(--acc);white-space:nowrap}",
    ".agn{font:600 3.2u/1.22 var(--fb);text-wrap:balance}",
    ".ags{font:400 2.3u/1.25 var(--fb);color:var(--mut);margin-top:.6u}",
    ".dl2{font:500 3u/1.3 var(--fm);margin-top:2.2u;font-variant-numeric:tabular-nums}",
    ".k-deadline .ttl{margin-top:3.6u}",
    ".k-deadline .cond{margin-top:3.6u;grid-template-columns:1fr;gap:1.4u}",
    ".k-deadline .cond .lab{color:var(--acc)}",
    ".k-deadline .cl{grid-template-columns:1fr;gap:1u}",
    ".k-deadline .cl li{font-size:2.9u;padding-left:2.6u}",
    ".k-deadline .cl li::before{top:1.2u;background:var(--acc)}",
    ".fx{display:flex;flex-wrap:wrap;gap:1u 4u;margin-top:3.6u;font:500 2.7u/1.3 var(--fm)}",
    ".fx b{font-weight:600;color:var(--acc);letter-spacing:.12em;text-transform:uppercase;font-size:.8em;margin-right:1u}",
    ".brow{display:flex;align-items:center;justify-content:space-between;gap:3u}",
    ".brow .v1{margin-top:.9u}",
    ".k-story .pad{padding:24u 7u 0}", ".sfz{flex:none;height:30u}",
    ".k-story .v1{font-size:3.1u}.k-story .v2{font-size:2.4u}.k-story .v3{font-size:2.3u}.k-story .sub{font-size:3u}",
    ".k-story .ir li{padding:2.2u 0}.k-story .wth{font-size:2.6u}",
    ".k-story .hero{min-height:30u}",
    ".ir{list-style:none;margin-top:3.6u;border-bottom:.2u solid var(--line)}",
    ".ir li{display:grid;grid-template-columns:20u minmax(0,1fr);gap:2u;border-top:.2u solid var(--line);padding:1.7u 0;align-items:baseline}",
    ".ir .lab{color:var(--acc);line-height:1.5}",
    ".ir .v1{margin-top:0}.ir .v2{margin-top:.4u}",
    ".ir .v3{color:var(--mut)}",
    ".k-story .cta,.k-banner .cta2{background:var(--chip);color:var(--on-chip)}",
    ".k-story .cw{margin-top:3.6u;display:flex;align-items:center;gap:2.4u;flex:none}",
    ".cw .v2{margin-top:0}",
    ".k-square .hero{min-height:20u;padding-bottom:2.4u}",
    ".k-square .dd{font-size:17u}.k-square .dm b{font-size:3.8u}",
    ".k-square .pad{padding-bottom:3.4u}",
    ".k-banner .pad{flex-direction:row;gap:5u;padding:5.6u 7u 0}",
    ".k-banner .lft{flex:1 1 auto;min-width:0;display:flex;flex-direction:column}",
    ".k-banner .rgt{flex:none;width:64u;display:flex;align-items:flex-end;justify-content:flex-end;padding-bottom:10u}",
    ".k-banner .bm{flex:1 1 auto;display:flex;flex-direction:column;justify-content:center;padding:2u 0 4u}",
    ".k-banner .dd{font-size:29u}",
    ".wth{font:500 2.3u/1.35 var(--fb);margin-top:2.6u}",
    ".wth b{font:600 1.8u/1 var(--fm);letter-spacing:.16em;text-transform:uppercase;color:var(--acc);margin-right:1.2u}",
]

LANG = {
    "en": [".card{hyphens:manual}"],
    "zh": [".card{line-break:strict;overflow-wrap:anywhere}", ".ttl{word-break:auto-phrase;letter-spacing:-.01em;line-height:1.14}",
           ".kick,.lab,.slab,.tag,.dm i{letter-spacing:.1em}"],
    "ja": [".card{line-break:strict;overflow-wrap:anywhere}", ".ttl{word-break:auto-phrase;letter-spacing:-.01em;line-height:1.16}",
           ".sub,.bio,.stx,.agn{word-break:auto-phrase}", ".kick,.lab,.slab,.tag,.dm i{letter-spacing:.08em}"],
    "ko": [".card{word-break:keep-all;overflow-wrap:break-word;line-break:strict}", ".ttl{letter-spacing:-.02em;line-height:1.14}",
           ".kick,.lab,.slab,.tag,.dm i{letter-spacing:.06em}"],
}

SKIN = {
    "marquee": [".dd{text-shadow:none}", ".tag{background:var(--acc);color:var(--band)}"],
    "lecture-hall": [
        ".top{padding-bottom:2u;border-bottom:.2u solid var(--fg)}", ".orgn{font-family:var(--fd);font-weight:600;font-size:2.8u}",
        ".tag{background:transparent;color:var(--fg);border:.2u solid var(--fg);border-radius:0}",
        ".dd{letter-spacing:-.03em}", ".sub{font-family:var(--fd);font-weight:400;font-size:3u;line-height:1.34}",
        ".v1,.agn,.stx,.spn{font-family:var(--fd);font-weight:600}", ".v1{font-size:2.8u}", ".cta{border-radius:0}",
        ".col{border-top-width:.15u}",
    ],
    "night-signal": [
        ".tag{background:var(--bg);color:var(--acc);border:.2u solid var(--acc)}",
        ".dd{letter-spacing:-.05em}", ".ttl{text-transform:none}", ".col{border-top-color:var(--on-band)}",
        ".cta{border-radius:1u}",
    ],
}


def convert_units(css: str) -> str:
    return _UNIT.sub(lambda m: "calc(var(--u)*%s)" % m.group(1), css)


def unit(value: float) -> str:
    text = ("%.2f" % value).rstrip("0").rstrip(".")
    return "calc(var(--u)*%s)" % text


def build_css(theme: dict, lang: str, kinds: set) -> str:
    """Only the selected style, language and the card kinds of this run are emitted."""
    p, t = theme["palette"], theme["type"]
    display, numeral = FONT_STACKS[theme["id"]]
    weight = t["cjk_tw"] if lang in ("zh", "ja", "ko") else t["tw"]
    tokens = [("bg", p["bg"]), ("fg", p["fg"]), ("mut", p["mut"]), ("acc", p["acc"]), ("num", p["num"]),
              ("band", p["band"]), ("on-band", p["on_band"]), ("band-mut", p["band_mut"]),
              ("band-acc", p["band_acc"]), ("band-line", p["band_line"]), ("line", p["line"]),
              ("chip", p["chip"]), ("on-chip", p["on_chip"]),
              ("fd", display), ("fn", numeral), ("fb", '"tw-body","tw-cjk",sans-serif'),
              ("fm", '"tw-mono","tw-cjk",monospace'), ("tw", weight), ("nw", t["num_w"]),
              ("tls", t["tls"]), ("tlh", t["tlh"])]
    rules = ["html,body{margin:0;padding:0;background:%s}" % p["bg"],
             ".card{%s}" % ";".join("--%s:%s" % pair for pair in tokens)]
    rules += BASE
    if kinds - {"poster"}:
        rules += SOCIAL
    rules += SKIN[theme["id"]] + LANG[lang]
    return convert_units("\n".join(rules))


def print_css(page_mm: tuple, card_px: tuple) -> str:
    """Print sheet: one page of the exact paper size, the poster scaled to fill it."""
    scale = (page_mm[0] / 25.4 * 96.0) / card_px[0]
    return ("@page{size:%dmm %dmm;margin:0}html,body{width:%dmm;height:%dmm;overflow:hidden}"
            ".sheet{width:%dmm;height:%.2fmm;overflow:hidden;break-inside:avoid}"
            ".sheet>.card{transform:scale(%.6f);transform-origin:0 0}"
            "*{-webkit-print-color-adjust:exact;print-color-adjust:exact}"
            % (page_mm[0], page_mm[1], page_mm[0], page_mm[1], page_mm[0], page_mm[1] - 0.2, scale))
