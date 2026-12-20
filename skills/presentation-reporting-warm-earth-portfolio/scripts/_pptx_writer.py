"""Local writer: turns the Slide IR into an editable PPTX with native text, shapes and pictures.

Shapes, text boxes and pictures go through skilland_pptx. Three things that the writer library
does not offer are added to the package before it is saved, all from numbers in the Slide IR:
the paper grain (one small tile image as the master background), serif East Asian faces for
serif headings, and letter spacing for the small capital labels.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
import re

from _paper import grain_tile_png
from skilland_pptx import Deck, Fill, Insets, Paragraph, Run, Shape, Stroke, TypeSpec, check
from skilland_pptx.images import load_image
from skilland_pptx.opc import Part
from skilland_pptx.richtext import TextFrame
from skilland_pptx.slide import NO_LINE
from skilland_pptx.styles import Palette, Style, _roles
from skilland_pptx.xmlw import attr

REL_IMAGE = "http" + "://schemas.openxmlformats.org/officeDocument/2006/relationships/image"

FIT_MESSAGES = {
    "en": "Text does not fit its area on slide {n} ({name}). Shorten that text in the brief and run again.",
    "zh": "第 {n} 页的文字放不下（{name}）。请在简报中精简该段文字后重新运行。",
    "ja": "スライド {n} の文字が枠に収まりません（{name}）。ブリーフの該当文を短くして再実行してください。",
    "ko": "{n}번 슬라이드의 글이 영역에 들어가지 않습니다({name}). 브리프에서 해당 문장을 줄인 뒤 다시 실행해 주세요.",
}


class DeckBuildError(RuntimeError):
    """The deck cannot be written as specified (for example text that cannot fit)."""


def _style(ir: dict) -> Style:
    p, meta = ir["palette"], ir["meta"]
    pal = Palette(
        background=p["paper"], surface=p["deep"], surface_alt=p["slab"], text=p["ink"], muted=p["muted"],
        line=p["line"], accent=p["accent"], accent2=p["second"], accent3=p["slab"], accent4=p["muted"],
        positive=p["second"], negative=p["accent"], warning=p["accent"], on_accent=p["onAccent"], title=p["ink"],
        dark=bool(p["dark"]),
    )
    return Style(key=meta["mood"], label=meta["moodLabel"], palette=pal, heading_family=meta["serif"],
                 body_family=meta["sans"], roles=_roles(pal, meta["serif"], meta["sans"], "present"))


def _fill(el: dict) -> Fill:
    return Fill(el["fill"], float(el.get("alpha", 1.0))) if el.get("fill") else Fill(None)


def _stroke(el: dict) -> Stroke:
    return Stroke(el["stroke"], float(el.get("sw", 0.75))) if el.get("stroke") else NO_LINE


def _text_shape(deck: Deck, el: dict, meta: dict, number: int, problems: list) -> Shape:
    family = meta["serif"] if el.get("font") == "serif" else meta["sans"]
    spec = TypeSpec(
        size=float(el["size"]), min_size=float(el.get("minSize", el["size"])), bold=bool(el.get("bold")),
        color=el["color"], family=family, align=el.get("align", "l"), line_factor=float(el.get("lf", 1.3)),
        step=0.5, max_lines=1 if el.get("nowrap") else None,
    )
    italic = bool(el.get("italic"))
    paras = [Paragraph([Run(line, italic=italic)], align=spec.align) for line in str(el["text"]).split("\n")]
    frame = TextFrame(paras, spec, insets=Insets(0.0, 0.0, 0.0, 0.0), anchor=el.get("valign", "t"), name=el["name"])
    if not frame.fit(el["w"], el["h"], deck.ctx).fits:
        problems.append((number, el["name"]))
    ph = el.get("ph")
    return Shape(el["x"], el["y"], el["w"], el["h"], name=el["name"], geom="rect", fill=Fill(None), stroke=NO_LINE,
                 text=frame, placeholder=(ph, None) if ph else None, role="title" if ph else "")


def _patch_shape_runs(xml: str, name: str, change) -> str:
    """Applies change() to the run properties of the one shape with this name."""
    marker = 'name="%s"' % attr(name)
    at = xml.find(marker)
    if at < 0 or xml.find(marker, at + 1) >= 0:
        raise DeckBuildError("Shape %r was not found exactly once." % name)
    start = xml.rfind("<p:sp>", 0, at)
    end = xml.find("</p:sp>", at)
    if start < 0 or end < 0:
        raise DeckBuildError("Shape %r has an unexpected structure." % name)
    return xml[:start] + change(xml[start:end]) + xml[end:]


def _apply_type_details(pkg, ir: dict) -> dict:
    """Serif East Asian faces on serif runs and letter spacing on tracked labels."""
    meta = ir["meta"]
    by_name = {p.name: p for p in pkg.parts}
    serif_latin = '<a:latin typeface="%s"/><a:ea typeface="%s"/>' % (attr(meta["serif"]), attr(meta["eaSans"]))
    serif_fixed = '<a:latin typeface="%s"/><a:ea typeface="%s"/>' % (attr(meta["serif"]), attr(meta["eaSerif"]))
    tracked = serif_runs = 0
    for number, s in enumerate(ir["slides"], start=1):
        part = by_name["ppt/slides/slide%d.xml" % number]
        xml = part.data.decode("utf-8")
        serif_runs += xml.count(serif_latin)
        xml = xml.replace(serif_latin, serif_fixed)
        for el in s["elements"]:
            if el["t"] == "text" and el.get("track"):
                spc = ' spc="%d" kern="0"' % int(el["track"])
                xml = _patch_shape_runs(xml, el["name"], lambda chunk, spc=spc: re.sub(r' kern="0"', spc, chunk))
                tracked += 1
        part.data = xml.encode("utf-8")
    return {"serifEastAsianRuns": serif_runs, "trackedLabels": tracked}


def _apply_paper(pkg, ir: dict) -> dict:
    paper = ir["paper"]
    if paper["mode"] != "grain":
        return {"mode": paper["mode"]}
    png = grain_tile_png(paper["base"], int(paper["tile"]), int(paper["amp"]), int(paper["fibre"]), int(paper["seed"]))
    pkg.defaults.setdefault("png", "image/png")
    pkg.add(Part("ppt/media/paper-grain.png", None, png))
    master = {p.name: p for p in pkg.parts}["ppt/slideMasters/slideMaster1.xml"]
    rid = master.add_rel(REL_IMAGE, "../media/paper-grain.png")
    xml = master.data.decode("utf-8")
    found = re.findall(r"<p:bg><p:bgPr><a:solidFill>.*?</a:solidFill>", xml)
    if len(found) != 1:
        raise DeckBuildError("The slide master background has an unexpected structure.")
    fill = ('<p:bg><p:bgPr><a:blipFill dpi="0" rotWithShape="1"><a:blip r:embed="%s"/><a:srcRect/>'
            '<a:tile tx="0" ty="0" sx="100000" sy="100000" flip="none" algn="tl"/></a:blipFill>' % rid)
    master.data = xml.replace(found[0], fill).encode("utf-8")
    return {"mode": "grain", "tilePx": int(paper["tile"]), "tileBytes": len(png),
            "tileSha256": hashlib.sha256(png).hexdigest()}


def build_deck(ir: dict, out_dir: Path, pictures: dict, file_stem: str = "portfolio") -> dict:
    """pictures: {slot id: JPEG or PNG bytes}. Returns facts about the saved file."""
    meta = ir["meta"]
    lang = meta["lang"]
    deck = Deck(size="16:9", style=_style(ir), lang=meta["langTag"], title=meta["title"], author=meta["author"],
                footer="", slide_numbers=False)
    loaded = {slot: load_image(data, name=slot) for slot, data in pictures.items()}
    problems: list = []
    placed = 0
    for number, s in enumerate(ir["slides"], start=1):
        slide = deck.new_slide(s.get("layout", "title_only"), Fill(s["bg"]) if s.get("bg") else None)
        slide.title = s.get("title", "")
        slide.info = {"component": "warm-earth-portfolio", "no_footer": True}
        for el in s["elements"]:
            kind = el["t"]
            box = (el.get("x"), el.get("y"), el.get("w"), el.get("h"))
            if kind in ("rect", "ellipse"):
                deck.add_shape(slide, box, geom=kind, fill=_fill(el), stroke=_stroke(el), name=el["name"])
            elif kind == "line":
                deck.add_line(slide, el["x1"], el["y1"], el["x2"], el["y2"],
                              stroke=Stroke(el["color"], float(el.get("sw", 0.75))), name=el["name"])
            elif kind == "text":
                slide.add(_text_shape(deck, el, meta, number, problems))
            elif kind == "pic":
                if el["asset"] not in loaded:
                    raise DeckBuildError("Picture slot %s has no local file." % el["asset"])
                deck.add_picture(slide, box, loaded[el["asset"]], descr=el["alt"], focus=tuple(el.get("focus", (0.5, 0.5))),
                                 fit="cover", name=el["name"])
                placed += 1
            else:
                raise DeckBuildError("Unknown Slide IR element: %s" % kind)
        if s.get("notes"):
            deck.set_notes(slide, s["notes"])
    if problems:
        n, name = problems[0]
        raise DeckBuildError((FIT_MESSAGES.get(lang) or FIT_MESSAGES["en"]).format(n=n, name=name))

    pkg = deck.build_package()
    type_details = _apply_type_details(pkg, ir)
    paper = _apply_paper(pkg, ir)
    path = out_dir / (file_stem + ".pptx")
    data = pkg.save(path)
    report = check.check_file(path, min_size=9.0, require_notes=True,
                              allowed_fonts=(meta["eaSerif"], meta["eaSans"], meta["serif"], meta["sans"]))

    lines = ["# %s" % meta["title"], ""]
    for number, (s, note) in enumerate(zip(ir["slides"], ir["speakerNotes"]), start=1):
        lines += ["## %02d \u00b7 %s" % (number, s.get("title") or ""), "", note, ""]
    notes_path = out_dir / "speaker-notes.md"
    notes_path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return {
        "pptx": path.name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
        "slideCount": len(ir["slides"]), "picturesPlaced": placed, "speakerNotes": notes_path.name,
        "notesSynchronized": len(ir["speakerNotes"]) == len(ir["slides"]),
        "structureCheck": {"passed": bool(report.passed), "errors": report.errors, "warnings": report.warnings},
        "ooxmlAdditions": dict(type_details, paper=paper), "_report": report,
    }
