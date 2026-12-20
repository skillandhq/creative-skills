"""Print-safe A4 ink-saving Storybook student handout & teacher answer key (HTML/PDF),
Markdown exercises-and-key sheet, scientific fact-check checklist (fact-check.md),
back-row contact sheet, and 4-way question/answer agreement verification.
"""

from __future__ import annotations

import base64
import html
import math
import re
from html.parser import HTMLParser
from pathlib import Path

from skilland_pptx.i18n import normalize
from skilland_pptx.masters import cjk_font_for
from skilland_pptx.preview import FontPlan

import storybook_art as SA
from storybook_plan import letter
from storybook_slides import KEY, choice_items, correct_index, match_rows, plain
from storybook_text import activity_tab, label

esc = html.escape


def rich(text: str) -> str:
    out, pos = [], 0
    for m in KEY.finditer(text):
        out.append(esc(text[pos:m.start()]))
        out.append(f"<b>{esc(m.group(1))}</b>")
        pos = m.end()
    out.append(esc(text[pos:]))
    return "".join(out)


LEAF_SVG = (
    '<svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true">'
    '<path d="M5 19C6 10 12 4 20 4C20 12 14 18 5 19Z" '
    'fill="#FEF7E2" stroke="#__HEADING__" stroke-width="1.7" stroke-linejoin="round"/>'
    '<path d="M5 19L15 9" stroke="#__HEADING__" stroke-width="1.4" stroke-linecap="round"/></svg>'
)

CSS = """
@page{size:A4;margin:16mm 16mm 16mm 16mm;
 @bottom-center{content:counter(page) " / " counter(pages);font-family:__BODY__;font-size:9pt;color:#615044;}}
html{background:#FFFFFF;}
body{margin:0 auto;max-width:178mm;font-family:__BODY__;font-size:__PT__pt;line-height:1.58;color:#35271E;
 font-kerning:none;font-variant-ligatures:none;-webkit-print-color-adjust:exact;print-color-adjust:exact;}
.banner{display:flex;align-items:center;justify-content:space-between;gap:4mm;border:1.8pt solid #__RULE__;
 border-left:5pt solid #__HEADING__;border-radius:4.5mm;padding:3.4mm 4.6mm;margin:0 0 3.8mm;background:#FFFFFF;}
.banner-main{flex:1;}
.banner-art{flex:0 0 22mm;width:22mm;height:22mm;object-fit:contain;display:block;}
.banner h1{font-family:__HEAD__;font-size:19pt;line-height:1.24;margin:0 0 1.4mm;color:#__HEADING__;font-weight:700;}
.badge{display:inline-block;font-size:8.5pt;font-weight:700;color:#__HEADING__;background:#FEF7E2;
 border:1pt solid #__RULE__;border-radius:3.5mm;padding:0.5mm 2.8mm;margin-bottom:1.5mm;letter-spacing:0.02em;}
h2{font-family:__HEAD__;font-size:__H2__pt;line-height:1.30;margin:4.8mm 0 2mm;color:#__HEADING__;font-weight:700;
 border-bottom:1.6pt dashed #__RULE__;padding-bottom:1mm;break-after:avoid;}
h3{font-family:__HEAD__;font-size:__H3__pt;margin:2.8mm 0 1mm;font-weight:700;color:#__HEADING__;break-after:avoid;}
p{margin:0 0 2mm;}
ul,ol{margin:0 0 2.8mm;padding-left:6.5mm;}
li{margin:0 0 1.1mm;}
b{font-weight:700;}
.meta{font-size:9.6pt;color:#615044;margin:0;}
.who{display:flex;gap:6mm;margin:0 0 3.6mm;font-size:10.4pt;}
.who span{flex:1;border-bottom:1.1pt dotted #5A4234;padding-bottom:1mm;}
.leaves-bar{display:flex;align-items:center;justify-content:space-between;border:1.2pt dashed #__RULE__;
 border-radius:4mm;padding:1.8mm 3.6mm;margin:0 0 3.8mm;font-size:9.6pt;color:#35271E;background:#FFFDF8;break-inside:avoid;}
.leaves-row{display:flex;gap:2.4mm;align-items:center;}
.takeaway{border:1.3pt dashed #__ANSWER__;border-radius:3.5mm;padding:2mm 3.5mm;margin:1.6mm 0 3mm;background:#FFFFFF;break-inside:avoid;}
.takeaway b{color:#__ANSWER__;}
.scene-box{border:1.2pt solid #__RULE__;border-left:3.5pt solid #__ACCENT__;border-radius:3.5mm;padding:2mm 3.5mm;margin:1.6mm 0 3mm;background:#FFFDF8;break-inside:avoid;}
.scene-box b{color:#__ACCENT__;}
.family-box{border:1.4pt dashed #__ACCENT__;border-radius:4mm;padding:2.4mm 4mm;margin:3mm 0 3.4mm;background:#FFFFFF;break-inside:avoid;}
.family-box b{color:#__ACCENT__;}
.notes-grid{display:flex;gap:4mm;border:1.3pt dashed #__RULE__;border-radius:4mm;padding:2.8mm 4mm 3.2mm;margin:2.8mm 0 3.8mm;break-inside:avoid;}
.sketch-pad{flex:0 0 60mm;border:0.9pt dotted #B59F8E;border-radius:3mm;min-height:36mm;padding:1.6mm 2.2mm;font-size:8.6pt;color:#615044;}
.note-lines{flex:1;}
.note-lines .nline{border-bottom:0.7pt solid #C9B9A8;height:__LINE__mm;}
.summary-box{border:1.4pt solid #__ANSWER__;border-radius:4mm;background:#FFFFFF;padding:2.4mm 4mm;margin:2mm 0 3.4mm;break-inside:avoid;}
.age-note{font-size:9.2pt;color:#615044;border-left:2.5pt solid #__RULE__;padding:1mm 3mm;margin:0 0 3mm;}
.tbl{border-collapse:collapse;width:100%;margin:2mm 0 3.4mm;font-size:10pt;}
.tbl th{background:#F3F7FB;color:#__ACCENT__;text-align:left;font-weight:700;border:0.9pt solid #__RULE__;padding:1.6mm 2.4mm;}
.tbl td{border:0.6pt solid #C9B9A8;padding:1.5mm 2.4mm;vertical-align:top;}
.q{margin:0 0 4mm;break-inside:avoid;}
.q .num{font-weight:700;margin-right:2mm;color:#__HEADING__;}
.q .ch{display:block;margin:1.2mm 0 0 7mm;}
.q .ch i{font-style:normal;display:inline-block;min-width:6.2mm;font-weight:700;color:#__ACCENT__;}
.q .box{display:inline-block;width:3.8mm;height:3.8mm;border:1pt solid #5A4234;border-radius:1.2mm;margin-right:2mm;vertical-align:-0.5mm;}
.q .line{border-bottom:0.7pt solid #A89684;height:__LINE__mm;margin-left:7mm;}
.q table{border-collapse:collapse;margin:1mm 0 0 7mm;width:calc(100% - 7mm);}
.q td{padding:1mm 2mm;vertical-align:top;width:50%;}
.ans{display:block;margin:1mm 0 0 7mm;color:#__ANSWER__;font-weight:700;}
.why{display:block;margin:0.6mm 0 0 7mm;color:#465448;}
.hint{display:block;margin:0.6mm 0 0 7mm;font-size:9.2pt;color:#615044;}
.draft{display:inline-block;font-size:8.5pt;border:0.8pt solid #5A4234;border-radius:2mm;padding:0 1.6mm;margin-left:2mm;}
.fig{margin:2mm 0 3mm;break-inside:avoid;}
.fig img{max-width:78mm;max-height:58mm;display:block;border-radius:2.5mm;}
.fig .credit{font-size:8.8pt;color:#615044;}
.mf{margin:0 0 1.8mm 0;}
@media screen{body{padding:16mm 16mm;max-width:178mm;}}
"""


class Fonts:
    """Allowlisted font loader for A4 storybook handouts & answer keys.

    Prefers handwritten/friendly SIL OFL Latin faces (Patrick Hand or Kalam headings,
    Nunito or Quicksand body) when found locally or via --fonts-dir, falling back cleanly
    to allowlisted Noto Sans + CJK Noto Sans.
    """

    def __init__(self, lang: str, font_dirs) -> None:
        self.plan = FontPlan(None, font_dirs)
        self.handwritten_used: list[str] = []
        body: list[str] = []
        head: list[str] = []

        for cand in ("Patrick Hand", "Kalam"):
            if self.plan.library.find(cand, True, render=True) or self.plan.library.find(cand, False, render=True):
                head.append(self.plan.need(cand, False))
                self.handwritten_used.append(cand)
                break
        for cand in ("Nunito", "Quicksand"):
            if self.plan.library.find(cand, False, render=True):
                body.append(self.plan.need(cand, False))
                self.plan.need(cand, True)
                self.handwritten_used.append(cand)
                break

        body.append(self.plan.need("Noto Sans", False))
        head.append(self.plan.need("Noto Sans", True))
        self.plan.need("Noto Sans", True)

        cjk = cjk_font_for(normalize(lang))
        if cjk:
            body.append(self.plan.need(cjk, False))
            head.append(self.plan.need(cjk, True))

        self.body = ",".join(f"'{f}'" for f in body)
        self.head = ",".join(f"'{f}'" for f in head)

    @property
    def missing(self):
        return list(self.plan.missing)


def _css(plan: dict, palette: dict, fonts: Fonts) -> str:
    pt = plan["rules"]["doc_pt"]
    return (
        CSS.replace("__BODY__", fonts.body)
        .replace("__HEAD__", fonts.head)
        .replace("__PT__", f"{pt:g}")
        .replace("__H2__", f"{max(pt + 3, 14.5):g}")
        .replace("__H3__", f"{max(pt + 1, 12.5):g}")
        .replace("__LINE__", f"{plan['rules']['line_mm']:g}")
        .replace("__HEADING__", palette["doc_heading"])
        .replace("__RULE__", palette["doc_rule"])
        .replace("__ANSWER__", palette["doc_answer"])
        .replace("__ACCENT__", palette["doc_accent"])
    )


def _art_data_uri(name: str, palette: dict, seed: int) -> str:
    img = SA.storybook_art(name, palette, seed)
    return "data:image/png;base64," + base64.b64encode(img.data).decode("ascii")


def _img(image) -> str:
    data = image["path"].read_bytes()
    kind = "png" if data[:8] == b"\x89PNG\r\n\x1a\n" else "jpeg"
    src = f"data:image/{kind};base64," + base64.b64encode(data).decode("ascii")
    credit = image["credit"] + (" · " + image["license"] if image["license"] else "")
    return f'<div class="fig"><img src="{src}" alt="{esc(image["alt"])}"><div class="credit">{esc(credit)}</div></div>'


def _exercise_html(ex: dict, lang: str, *, answers: bool) -> str:
    n = ex["n"]
    draft = f'<span class="draft">{esc(label("draft", lang))}</span>' if ex["generated"] else ""
    parts = [f'<div class="q" data-n="{n}"><span class="num">{n}.</span><span class="qt">{rich(ex["question"])}</span>{draft}']
    items = choice_items(ex, lang)
    for i, (lt, text) in enumerate(items):
        mark = f"<i>{esc(lt)}.</i>" if lt else '<span class="box"></span>'
        parts.append(f'<span class="ch" data-l="{letter(i)}">{mark}<span class="ct">{rich(text)}</span></span>')
    if ex["type"] == "match":
        rows = "".join(
            f'<tr><td class="ml" data-r="{r + 1}">{rich(left)}</td><td class="mr" data-r="{r + 1}">{rich(right)}</td></tr>'
            for r, (left, right) in enumerate(match_rows(ex))
        )
        parts.append(f"<table>{rows}</table>")
    if ex.get("hint") and not answers:
        parts.append(f'<span class="hint">{rich(ex["hint"])}</span>')
    if answers:
        parts.append(f'<span class="ans" data-n="{n}">{rich(ex["answer"])}</span>')
        if ex["explanation"]:
            parts.append(f'<span class="why">{rich(label("why", lang, x=ex["explanation"]))}</span>')
    elif not items and ex["type"] != "match":
        parts.append('<div class="line"></div>' * max(1, ex["lines"]))
    parts.append("</div>")
    return "".join(parts)


def _head(plan: dict, title: str, css: str, fonts: Fonts) -> str:
    return (
        f'<!doctype html><html lang="{esc(normalize(plan["lang"]))}"><head><meta charset="utf-8">'
        f"<title>{esc(title)}</title><style>{fonts.plan.css()}\n{css}</style></head><body>"
    )


def handout_html(plan: dict, palette: dict, fonts: Fonts) -> str:
    lang = plan["lang"]
    css = _css(plan, palette, fonts)
    title = plain(plan["title"])
    meta = " · ".join(v for v in (plan["subject"], plan["grade"], plan["teacher"], plan["school"], plan["date"]) if v)
    leaves = LEAF_SVG.replace("__HEADING__", palette["doc_heading"]) * 5
    char_uri = _art_data_uri(plan.get("character") or "little-fox", palette, plan["seed"])
    out = [
        _head(plan, title, css, fonts),
        f'<div class="banner"><div class="banner-main"><div class="badge">{esc(label("handout", lang))}</div>'
        f"<h1>{esc(title)}</h1>"
        + (f'<p class="meta">{esc(meta)}</p>' if meta else "")
        + f'</div><img class="banner-art" src="{char_uri}" alt="Original storybook character"></div>',
        '<div class="who">' + "".join(f"<span>{esc(label(k, lang))}:</span>" for k in ("name", "class", "date")) + "</div>",
        f'<div class="leaves-bar"><span>{esc(label("stars_box", lang))}</span><span class="leaves-row">{leaves}</span></div>',
    ]
    if plan["objectives"]:
        out.append(f"<h2>{esc(label('objectives', lang))}</h2><ul>" + "".join(f"<li>{rich(o)}</li>" for o in plan["objectives"]) + "</ul>")
    if plan["warmup"]:
        out.append(f"<h2>{esc(label('warmup', lang))}</h2><p>{rich(plan['warmup'])}</p>")
    if plan["concepts"]:
        out.append(f"<h2>{esc(label('key_points', lang))}</h2>")
        for c in plan["concepts"]:
            out.append(f"<h3>{rich(c['title'])}</h3>")
            if c["points"]:
                out.append("<ul>" + "".join(f"<li>{rich(pt)}</li>" for pt in c["points"]) + "</ul>")
            if c.get("story_scene"):
                out.append(f'<div class="scene-box"><b>{esc(label("scene", lang))}:</b> {rich(c["story_scene"])}</div>')
            if c.get("takeaway"):
                out.append(f'<div class="takeaway"><b>{esc(label("takeaway", lang))}:</b> {rich(c["takeaway"])}</div>')
            if c["table"]:
                th = "".join(f"<th>{rich(col)}</th>" for col in c["table"]["columns"])
                tr_rows = "".join("<tr>" + "".join(f"<td>{rich(cell)}</td>" for cell in row) + "</tr>" for row in c["table"]["rows"])
                out.append(f'<table class="tbl"><thead><tr>{th}</tr></thead><tbody>{tr_rows}</tbody></table>')
            if c["steps"]:
                step_items = [re.sub(r"^\s*\d+[.)、]\s*", "", s["label"]) for s in c["steps"]]
                out.append("<ol>" + "".join(f"<li>{rich(lbl)}</li>" for lbl in step_items) + "</ol>")
            if c["myth"]:
                out.append(
                    f'<p class="mf"><b>{esc(label("myth", lang))}:</b> {rich(c["myth"])}</p>'
                    f'<p class="mf"><b>{esc(label("fact", lang))}:</b> {rich(c["fact"])}</p>'
                )
            if c["image"]:
                out.append(_img(c["image"]))
    if plan["summary"]:
        out.append(f'<div class="summary-box"><h2>{esc(label("summary", lang))}</h2><ul>'
                   + "".join(f"<li>{rich(s)}</li>" for s in plan["summary"]) + "</ul></div>")
    out.append(
        f'<div class="notes-grid">'
        f'<div class="sketch-pad">{esc(label("notes_box", lang))}</div>'
        f'<div class="note-lines">' + '<div class="nline"></div>' * 4 + "</div></div>"
    )
    if plan["activities"]:
        out.append(f"<h2>{esc(label('activities', lang))}</h2>")
        for a in plan["activities"]:
            out.append(f"<h3>{rich(a['name'])} <span class='meta'>({esc(activity_tab(a['type'], a['minutes'], lang))})</span></h3>")
            if a["steps"]:
                out.append("<ol>" + "".join(f"<li>{rich(s)}</li>" for s in a["steps"]) + "</ol>")
            if a["materials"]:
                out.append(f"<p>{esc(label('materials', lang, x=', '.join(a['materials'])))}</p>")
    for i, e in enumerate(plan["examples"], 1):
        out.append(f"<h2>{esc(label('example', lang, n=i))}</h2><p>{rich(e['question'])}</p>")
        if e["steps"]:
            out.append("<ol>" + "".join(f"<li>{rich(s)}</li>" for s in e["steps"]) + "</ol>")
        out.append(f"<p><b>{esc(label('answer_is', lang, a=plain(e['answer'])))}</b></p>")
    if plan["exercises"]:
        out.append(f"<h2>{esc(label('exercises', lang))}</h2>")
        out += [_exercise_html(ex, lang, answers=False) for ex in plan["exercises"]]
    if plan["homework"] or plan.get("family_tip"):
        out.append(f"<h2>{esc(label('homework', lang))}</h2>")
        if plan["homework"]:
            out.append("<ul>" + "".join(f"<li>{rich(h)}</li>" for h in plan["homework"]) + "</ul>")
        if plan.get("family_tip"):
            out.append(f'<div class="family-box"><b>{esc(label("family_tip", lang))}:</b> {rich(plan["family_tip"])}</div>')
    out.append("</body></html>")
    return "".join(out)


def answers_html(plan: dict, palette: dict, fonts: Fonts) -> str:
    lang = plan["lang"]
    css = _css(plan, palette, fonts)
    title = plain(plan["title"])
    head = f"{label('answer_key', lang)} · {title}"
    meta = " · ".join(v for v in (plan["subject"], plan["grade"], plan["teacher"]) if v)
    owl_uri = _art_data_uri("acorn-owl", palette, plan["seed"])
    out = [
        _head(plan, head, css, fonts),
        f'<div class="banner"><div class="banner-main"><div class="badge">{esc(label("answer_key", lang))}</div>'
        f"<h1>{esc(head)}</h1>"
        + (f'<p class="meta">{esc(meta)}</p>' if meta else "")
        + f'</div><img class="banner-art" src="{owl_uri}" alt="Original acorn owl character"></div>',
        f'<p class="age-note">{esc(label("age_hint", lang, band=plan["grade"] or plan["band"]))}</p>',
        f"<h2>{esc(label('exercises', lang))}</h2>",
    ]
    out += [_exercise_html(ex, lang, answers=True) for ex in plan["exercises"]]
    if plan["examples"]:
        out.append(f"<h2>{esc(label('examples_heading', lang))}</h2><ul>")
        for i, e in enumerate(plan["examples"], 1):
            out.append(f"<li>{esc(label('example', lang, n=i))}: <b>{rich(e['answer'])}</b></li>")
        out.append("</ul>")
    if plan.get("family_tip"):
        out.append(f'<div class="family-box"><b>{esc(label("family_tip", lang))}:</b> {rich(plan["family_tip"])}</div>')
    out.append("</body></html>")
    return "".join(out)


def exercises_and_key_md(plan: dict) -> str:
    """Clean Markdown sheet containing every practice exercise and its verified reference answer."""
    lang = plan["lang"]
    lines = [
        f"# {plain(plan['title'])} — {label('answer_key', lang)}",
        "",
    ]
    meta = " · ".join(v for v in (plan["subject"], plan["grade"], plan["teacher"], plan["school"]) if v)
    if meta:
        lines += [meta, ""]
    lines += [f"> {label('age_hint', lang, band=plan['grade'] or plan['band'])}", ""]
    lines += [f"## {label('exercises', lang)}", ""]
    if not plan["exercises"]:
        lines.append("- None")
    for ex in plan["exercises"]:
        tag = f" ({label('draft_short', lang)})" if ex["generated"] else ""
        lines.append(f"### {ex['n']}. {plain(ex['question'])}{tag}")
        lines.append("")
        items = choice_items(ex, lang)
        for _i, (lt, text) in enumerate(items):
            prefix = f"{lt}." if lt else "-"
            lines.append(f"- {prefix} {plain(text)}")
        if ex["type"] == "match":
            for left, right in match_rows(ex):
                lines.append(f"- {plain(left)}  |  {plain(right)}")
        if items or ex["type"] == "match":
            lines.append("")
        lines.append(f"- **{label('answer', lang)}:** {plain(ex['answer'])}")
        if ex["explanation"]:
            lines.append(f"- **{label('why', lang, x=plain(ex['explanation']))}**")
        if ex["computed"]:
            lines.append(f"- Verified calculation (`sk_numbers`): `{ex['computed']['expr']} = {ex['computed']['value']}`")
        lines.append("")
    if plan["examples"]:
        lines += [f"## {label('examples_heading', lang)}", ""]
        for i, e in enumerate(plan["examples"], 1):
            lines.append(f"- {label('example', lang, n=i)}: {plain(e['question'])} → **{plain(e['answer'])}**")
        lines.append("")
    if plan.get("family_tip"):
        lines += [f"## {label('family_tip', lang)}", "", f"- {plain(plan['family_tip'])}", ""]
    if plan["sources"]:
        lines += [f"## {label('sources_label', lang)}", ""]
        for src in plan["sources"]:
            lines.append(f"- {src}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def fact_check_md(plan: dict, art_used: list) -> str:
    """Structured science/curriculum fact-check & copyright provenance sheet (fact-check.md)."""
    grade_disp = plan["grade"] or ("Assumed " + plan["band"])
    lines = [
        f"# Fact-Check & Source Checklist — {plain(plan['title'])}",
        "",
        f"- **Subject / Grade:** {plan['subject'] or 'Not specified'} / {grade_disp}",
        f"- **Language / Palette:** `{plan['lang']}` / `{plan['palette']}`",
        "",
        "## 1. Declared Curriculum & Science Sources",
        "",
    ]
    if plan["sources"]:
        for idx, src in enumerate(plan["sources"], 1):
            lines.append(f"{idx}. {src}")
    else:
        lines.append("- **[ACTION REQUIRED]** No source listed in brief. Verify every scientific claim, date, number and definition against your official curriculum before teaching.")

    lines += ["", "## 2. Lesson Facts & Story Claims to Verify Against Sources", ""]
    claim_n = 0
    for c in plan["concepts"]:
        for pt in c["points"]:
            claim_n += 1
            lines.append(f"- [ ] **F{claim_n}** ({plain(c['title'])}): {plain(pt)}")
        if c.get("takeaway"):
            claim_n += 1
            lines.append(f"- [ ] **F{claim_n}** ({plain(c['title'])} — Storybook Note): {plain(c['takeaway'])}")
        if c.get("story_scene"):
            claim_n += 1
            lines.append(f"- [ ] **F{claim_n}** ({plain(c['title'])} — Story Scene): {plain(c['story_scene'])}")
        if c.get("myth") and c.get("fact"):
            claim_n += 1
            lines.append(f"- [ ] **F{claim_n}** (Mix-Up → Discovery): \"{plain(c['myth'])}\" → \"{plain(c['fact'])}\"")
    if claim_n == 0:
        lines.append("- No concept claims recorded.")

    lines += ["", "## 3. Recomputed Calculations (`sk_numbers`)", ""]
    if plan["ledger"].entries:
        for entry in plan["ledger"].entries:
            lines.append(f"- **{entry['subject']}:** `{entry['formula']}` → verified `{entry['display']}`")
    else:
        lines.append("- No arithmetic `check.expr` items in this lesson.")

    lines += ["", "## 4. Pending [TBC] Marks & Guardrail Alerts", ""]
    pending = list(plan["tbc"]) + [f"Brief text contains {m}" for m in plan["tbc_marks"]] + list(plan["child_flags"]) + list(plan["ip_flags"])
    if pending:
        for item in pending:
            lines.append(f"- {item}")
    else:
        lines.append("- None pending; child age-appropriateness and original storybook character IP guardrails passed cleanly.")

    lines += ["", "## 5. Visual Originality & Image Rights Audit", ""]
    unique_art = sorted(set(art_used))
    lines.append(f"- **Original procedural characters/props used:** {', '.join(unique_art) if unique_art else 'none'} (100% procedural, zero text, no third-party copyrighted characters).")
    if plan["images"]:
        for im in plan["images"]:
            state = "embedded" if im.get("used") else im.get("reason", "omitted")
            lines.append(f"- External image `{im['file']}` ({im['where']}): {state}; credit: {im.get('credit') or '-'}; license: {im.get('license') or '-'}")
    else:
        lines.append("- No external textbook scans or third-party illustrations embedded.")
    lines.append("")
    return "\n".join(lines)


def back_row_html(slide_pngs: list, px_height: int, columns: int = 4) -> tuple:
    w = math.ceil(px_height * 16 / 9)
    gap = 16
    rows = math.ceil(len(slide_pngs) / columns)
    width = columns * w + (columns + 1) * gap
    height = rows * px_height + (rows + 1) * gap
    cells = "".join(f'<img src="{esc(Path(p).name)}" width="{w}" height="{px_height}" alt="slide {i}">'
                    for i, p in enumerate(slide_pngs, 1))
    doc = (
        '<!doctype html><html><head><meta charset="utf-8"><style>'
        f"html,body{{margin:0;background:#9AA0A6;}}body{{display:grid;grid-template-columns:repeat({columns},{w}px);gap:{gap}px;"
        f"padding:{gap}px;width:{width - 2 * gap}px;}}img{{display:block;image-rendering:auto;}}"
        f"</style></head><body>{cells}</body></html>"
    )
    return doc, width, height


# --------------------------------------------------------------------------- 4-way agreement check


def _norm(text: str) -> str:
    return re.sub(r"\s+", "", plain(text).replace("\u00a0", " "))


class _Collect(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.items: dict = {}
        self.stack: list = []
        self.q = None
        self._choice = ""

    def handle_starttag(self, tag, attrs):
        if tag in ("img", "br", "hr", "meta", "link", "input", "svg", "path", "polygon"):
            return
        a = dict(attrs)
        cls = a.get("class", "")
        key = None
        if cls == "q":
            self.q = a.get("data-n")
        elif self.q and cls == "qt":
            key = f"Q{self.q}"
        elif self.q and cls == "ch":
            self._choice = a.get("data-l", "")
        elif self.q and cls == "ct":
            key = f"C{self.q}{self._choice}"
        elif self.q and cls == "ans":
            key = f"A{self.q}"
        elif self.q and cls in ("ml", "mr"):
            key = f"M{self.q}{'L' if cls == 'ml' else 'R'}{a.get('data-r')}"
        self.stack.append(key)

    def handle_endtag(self, tag):
        if tag in ("img", "br", "hr", "meta", "link", "input", "svg", "path", "polygon"):
            return
        if self.stack:
            self.stack.pop()

    def handle_data(self, data):
        for key in self.stack:
            if key:
                self.items[key] = self.items.get(key, "") + data


def doc_items(html_text: str) -> dict:
    c = _Collect()
    c.feed(html_text)
    return {k: _norm(v) for k, v in c.items.items()}


def deck_items(layout: dict) -> dict:
    out = {}
    pat = re.compile(r"^(Question|Choice|Answer|Match) (\d+)([A-Z]?)(?:([LR])(\d+))?$")
    for s in layout["slides"]:
        for e in s["elements"]:
            m = pat.match(e["name"] or "")
            if not m:
                continue
            kind, n, ltr, side, row = m.groups()
            text = "".join(ln["text"] for ln in e["lines"])
            if kind == "Question":
                key = f"Q{n}"
            elif kind == "Choice":
                key = f"C{n}{ltr}"
            elif kind == "Answer":
                key = f"A{n}"
            else:
                key = f"M{n}{side}{row}"
            if s["component"] == "answers" and kind != "Answer":
                key = "answers:" + key
            out[key] = _norm(text)
    return out


def compare(plan: dict, layout: dict, handout: str, answers: str, md_text: str) -> dict:
    """Verify 1-to-1 agreement across deck, handout.pdf, answers.pdf and exercises-and-key.md."""
    expected = {}
    on_slide = {}
    skip = set()
    for ex in plan["exercises"]:
        n = ex["n"]
        expected[f"Q{n}"] = _norm(ex["question"])
        correct = correct_index(ex)
        for i, (_lt, text) in enumerate(choice_items(ex, plan["lang"])):
            expected[f"C{n}{letter(i)}"] = _norm(text)
            if i == correct:
                on_slide[f"A{n}"] = _norm(text)
                skip.add(f"C{n}{letter(i)}")
        if ex["type"] == "match":
            for r, (left, right) in enumerate(match_rows(ex), 1):
                expected[f"M{n}L{r}"] = _norm(left)
                expected[f"M{n}R{r}"] = _norm(right)
        expected[f"A{n}"] = _norm(ex["answer"])

    deck = deck_items(layout)
    hand = doc_items(handout)
    key = doc_items(answers)
    md_norm = _norm(md_text)
    diffs = []
    for k, v in expected.items():
        if k.startswith("A"):
            if key.get(k) != v:
                diffs.append({"item": k, "where": "answers.pdf", "expected": v, "found": key.get(k)})
            want = on_slide.get(k, v)
            if plan["answers_in_deck"] and deck.get(k) != want:
                diffs.append({"item": k, "where": "deck answer slide", "expected": want, "found": deck.get(k)})
            if v not in md_norm:
                diffs.append({"item": k, "where": "exercises-and-key.md", "expected": v, "found": None})
            continue
        if deck.get(k) != v:
            diffs.append({"item": k, "where": "deck practice slide", "expected": v, "found": deck.get(k)})
        if plan["answers_in_deck"] and k not in skip and deck.get("answers:" + k) != v:
            diffs.append({"item": k, "where": "deck answer slide", "expected": v, "found": deck.get("answers:" + k)})
        if hand.get(k) != v:
            diffs.append({"item": k, "where": "handout.pdf", "expected": v, "found": hand.get(k)})
        if key.get(k) != v:
            diffs.append({"item": k, "where": "answers.pdf", "expected": v, "found": key.get(k)})
        if v not in md_norm:
            diffs.append({"item": k, "where": "exercises-and-key.md", "expected": v, "found": None})
    return {"items": len(expected), "differences": diffs}
