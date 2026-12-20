"""Mobile thumbnail pre-check sheet, listing copy and the human-readable audit report."""

from __future__ import annotations

from typing import Any

from .blocks import e
from .tokens import BASE, PHONE_W, TIER_MIN, label, rgba

SHEET_W, SHEET_H = 1600, 1000
GRID_CELL = (PHONE_W - 24 - 8) // 2


def sheet_css(theme: dict[str, Any]) -> str:
    acc, ink, mute, bg, line, line2, panel = (theme[k] for k in ("accent", "ink", "mute", "bg", "line", "line2", "panel"))
    return "\n".join([
        ".sh{width:%dpx;height:%dpx}" % (SHEET_W, SHEET_H),
        ".sh .hd{left:60px;top:50px;right:60px}",
        ".sh .hd .eb{font-size:17px;line-height:22px}.sh .hd h2{font-size:40px;margin-top:8px}",
        ".phn{width:%dpx;border:1px solid %s;border-radius:30px;background:#F3F4F6;overflow:hidden;color:#16181C;"
        "font-family:\"td-cjk\",\"td-mono\",sans-serif;word-spacing:0;box-shadow:0 0 0 7px %s,0 0 0 8px %s}" % (PHONE_W, line2, panel, line2),
        ".phn>*{position:absolute}",
        ".phn .sb{left:12px;right:12px;top:14px;height:34px;border-radius:17px;background:#FFFFFF;border:1px solid #E1E4E8}",
        ".phn .sb:before{content:\"\";position:absolute;left:14px;top:10px;width:12px;height:12px;border:1.5px solid #9AA1AA;"
        "border-radius:50%}.phn .sb:after{content:\"\";position:absolute;left:36px;top:14px;width:120px;height:6px;"
        "background:#E6E8EB;border-radius:3px}",
        ".cell{width:%dpx;background:#FFFFFF;border-radius:8px;overflow:hidden}" % GRID_CELL,
        ".cell img{width:%dpx;height:%dpx;object-fit:cover}" % (GRID_CELL, GRID_CELL),
        ".cell .gx{width:%dpx;height:%dpx;background:linear-gradient(135deg,#E4E6EA,#D5D8DD)}" % (GRID_CELL, GRID_CELL),
        ".cell p{font-size:12px;line-height:17px;padding:7px 8px 0;height:41px;overflow:hidden;font-weight:500}",
        ".cell .pc{font-size:15px;line-height:20px;padding:3px 8px 9px;color:#E0452C;font-weight:700;"
        "font-family:\"td-mono\",monospace}",
        ".cell .sk{margin:9px 8px 0;height:8px;border-radius:4px;background:#E6E8EB}.cell .sk.s{width:60%;margin-bottom:28px}",
        ".car{left:0;top:0;width:%dpx;height:%dpx}.car img{width:%dpx;height:%dpx}" % (PHONE_W, PHONE_W, PHONE_W, PHONE_W),
        ".pill{right:12px;font-size:11px;line-height:20px;padding:0 9px;border-radius:10px;background:rgba(0,0,0,.55);"
        "color:#FFFFFF;font-family:\"td-mono\",monospace}",
        ".pd{left:0;right:0;background:#FFFFFF;padding:12px 14px}",
        ".pd .pc{font-size:22px;line-height:28px;color:#E0452C;font-weight:700;font-family:\"td-mono\",monospace}",
        ".pd p{font-size:14px;line-height:21px;font-weight:600;margin-top:6px}",
        ".pd .sk{height:8px;border-radius:4px;background:#E6E8EB;margin-top:12px}",
        ".cap{font-size:15px;line-height:22px;letter-spacing:.04em;color:%s;white-space:nowrap}.cap b{color:%s;margin-right:10px}"
        % (mute, acc),
        ".lg{border-top:1px solid %s}" % line2,
        ".lr{display:flex;align-items:center;gap:12px;height:126px;border-bottom:1px solid %s}" % line,
        ".lr img{width:100px;height:100px;flex:none;border:1px solid %s}" % line2,
        ".lr .nm{width:104px;flex:none}.lr .nm b{display:block;font-size:20px;line-height:26px;color:%s;font-weight:700}"
        ".lr .nm span{display:block;font-size:16px;line-height:22px;color:%s}" % (ink, mute),
        ".lr .tv{flex:1;display:grid;grid-template-columns:repeat(3,1fr);gap:0 8px;font-size:14px;line-height:20px;color:%s}" % mute,
        ".lr .tv b{display:block;font-size:15px;line-height:26px;color:%s;font-weight:600;white-space:nowrap}" % ink,
        ".lr .ok{flex:none;font-size:16px;line-height:24px;padding:0 10px;border:1px solid %s;color:%s;font-weight:700;"
        "letter-spacing:.08em}" % (rgba(acc, 0.7), acc),
        ".sn{font-size:16px;line-height:25px;color:%s}" % mute,
    ])


def build_sheet(data: dict[str, Any], cards: list[dict[str, Any]], lang: str) -> dict[str, Any]:
    name = "%s %s" % (data["brand"]["name"], data["product"]["name"])
    offer = data["offer"]
    price = (offer["symbol"] + offer["final"]) if offer else ""
    cells = []
    for n in range(4):
        if n == 0:
            cells.append('<div class="cell" style="left:12px;top:60px"><img data-asset-id="shot-01" alt=""><p>%s</p>'
                         '<div class="pc">%s</div></div>' % (e(name), e(price) or "&#160;"))
        else:
            x = 12 + (n % 2) * (GRID_CELL + 8)
            y = 60 + (n // 2) * (GRID_CELL + 78)
            cells.append('<div class="cell" style="left:%dpx;top:%dpx"><div class="gx"></div><div class="sk"></div>'
                         '<div class="sk s"></div></div>' % (x, y))
    phone_a = ('<div class="phn" style="left:68px;top:216px;height:716px"><div class="sb"></div>%s</div>' % "".join(cells))
    phone_b = ('<div class="phn" style="left:488px;top:216px;height:716px"><div class="car"><img data-asset-id="shot-02" alt=""></div>'
               '<div class="pill" style="top:%dpx">2/5</div><div class="pd" style="top:%dpx">%s<p>%s</p>'
               '<div class="sk"></div><div class="sk" style="width:70%%"></div></div>'
               '<div class="pd" style="top:%dpx;height:240px"><div class="sk" style="width:40%%;margin-top:4px"></div>'
               '<div class="sk"></div><div class="sk"></div><div class="sk" style="width:55%%"></div></div></div>'
               % (PHONE_W - 32, PHONE_W, ('<div class="pc">%s</div>' % e(price)) if price else "", e(name), PHONE_W + 150))
    rows = []
    for c in cards:
        leg = c.get("legibility") or {}
        cols = []
        for tier in ("t1", "t2", "t3"):
            if tier in leg:
                v = leg[tier]
                cols.append('<div>%s \u00b7 %d px<b>%.1f / %.1f</b></div>'
                            % (tier.upper(), v["logical_px"], v["grid_px"], v["carousel_px"]))
            else:
                cols.append("<div></div>")
        if not leg:
            cols[0] = "<div>%s<b>0 %%</b></div>" % e(label("photo_only", lang))
        rows.append('<div class="lr"><img data-asset-id="shot-%s" alt=""><div class="nm"><b>%s</b><span>%s</span></div>'
                    '<div class="tv">%s</div><span class="ok">%s</span></div>'
                    % (c["id"][-2:], e(c["id"].upper()), e(c["role"]), "".join(cols), e(label("pass", lang))))
    head = ('<div class="hd"><div class="eb"><span>[QA]</span><u></u><span>%s</span><s>/ MOBILE PRE-CHECK</s></div>'
            '<h2>%s</h2></div>' % (e(label("sheet_title", lang)), e(name)))
    inner = (
        '<div class="bgd"></div><div class="glw"></div>' + head
        + '<div class="cap" style="left:60px;top:170px"><b>A</b>%s \u00b7 %d px</div>' % (e(label("sheet_search", lang)), GRID_CELL)
        + '<div class="cap" style="left:480px;top:170px"><b>B</b>%s \u00b7 %d px</div>' % (e(label("sheet_carousel", lang)), PHONE_W)
        + '<div class="cap" style="left:900px;top:170px"><b>C</b>%s \u00b7 %s / %s px</div>'
        % (e(label("sheet_table", lang)), e(label("sheet_grid", lang)), e(label("sheet_full", lang)))
        + phone_a + phone_b
        + '<div class="lg" style="left:900px;top:208px;width:640px">%s</div>' % "".join(rows)
        + '<div class="sn" style="left:900px;top:%dpx;width:640px">%s</div>' % (208 + 126 * len(cards) + 22, e(label("sheet_note", lang)))
    )
    html = '<section class="td sh" data-card="mobile-preview" data-w="%d" data-h="%d">%s</section>' % (SHEET_W, SHEET_H, inner)
    return {"id": "mobile-preview", "filename": "mobile-preview.png", "kind": "sheet", "width": SHEET_W, "height": SHEET_H,
            "body_html": html, "phone_viewport": PHONE_W, "grid_thumbnail": GRID_CELL}


COPY_HEADS = {
    "title": {"zh": "商品标题建议", "en": "Listing title", "ja": "商品タイトル案", "ko": "상품명 제안"},
    "bullets": {"zh": "五点卖点", "en": "Selling points", "ja": "セールスポイント", "ko": "셀링 포인트"},
    "images": {"zh": "逐图文字（校对用）", "en": "On-image text (for proofreading)", "ja": "画像内テキスト（校正用）",
               "ko": "이미지 내 문구 (교정용)"},
    "alt": {"zh": "图片替代文字", "en": "Alt text", "ja": "代替テキスト", "ko": "대체 텍스트"},
    "manual": {
        "zh": "以上文字全部取自你的简报，未改写任何数字。上传到店铺前请人工核对，并以平台最新规则为准。",
        "en": "All text comes from your brief and no number was rewritten. Check it by hand before uploading; the marketplace's latest rules prevail.",
        "ja": "文言はすべてブリーフのまま、数値は書き換えていません。アップロード前に目視で確認し、各モールの最新ルールを優先してください。",
        "ko": "모든 문구는 브리프 그대로이며 수치는 수정하지 않았습니다. 업로드 전에 직접 확인하고 마켓의 최신 규정을 따르세요.",
    },
}


def _h(key: str, lang: str) -> str:
    return COPY_HEADS[key].get(lang) or COPY_HEADS[key]["en"]


def build_copy_md(data: dict[str, Any], cards: list[dict[str, Any]], lang: str) -> str:
    p, f = data["product"], data["feature"]
    title_bits = [data["brand"]["name"], p["name"]] + [b for b in data["badges"]]
    lines = ["# %s %s" % (data["brand"]["name"], p["name"]), ""]
    if data["demo"]:
        lines += ["> %s" % label("demo", lang), ""]
    lines += ["## %s" % _h("title", lang), "", "- " + " ".join(title_bits)]
    if p["category"]:
        lines.append("- %s %s %s" % (data["brand"]["name"], p["model"] or p["name"], p["category"]))
    lines += ["", "## %s" % _h("bullets", lang), ""]
    bullets = ["%s%s \u2014 %s" % (f["figure"], (" " + f["unit"]) if f["unit"] else "", f["headline"])]
    bullets += [("%s: %s" % (c["label"], c["value"])) if c["value"] else c["label"] for c in data["callouts"]]
    for b in bullets[:5]:
        lines.append("- " + b)
    lines += ["", "## %s" % _h("images", lang), ""]
    per_image = {
        "main-01": [p["name"], p["tagline"]] + data["badges"],
        "main-02": [data["titles"]["structure"] or label("structure", lang)]
                   + ["%s %s" % (c["value"], c["label"]) for c in data["callouts"]],
        "main-03": ["%s %s" % (f["figure"], f["unit"]), f["headline"], f["lead"]]
                   + ["%s %s %s" % (m["value"], m["unit"], m["label"]) for m in f["metrics"]],
        "main-04": [data["titles"]["specs"] or label("specs", lang)] + ["%s: %s" % (s["k"], s["v"]) for s in data["specs"]],
        "main-05": [data["titles"]["package"] or label("package", lang)]
                   + ["%s \u00d7%s" % (i["name"], i["qty"]) for i in data["package"]]
                   + [("%s (%s)" % (s["title"], s["note"])) if s["note"] else s["title"] for s in data["service"]]
                   + ([data["offer"]["formula"] or (data["offer"]["symbol"] + data["offer"]["final"])] if data["offer"] else []),
    }
    for c in cards:
        if c["kind"] != "main":
            continue
        texts = [t.strip() for t in per_image.get(c["id"], []) if t and t.strip()]
        if c.get("policy") in ("white-background-no-text", "photo-only-no-frame"):
            texts = []
        lines.append("### %s" % c["filename"])
        lines += ["- " + t for t in texts] or ["- (%s)" % label("photo_only", lang)]
        lines.append("")
    lines += ["## %s" % _h("alt", lang), ""]
    alts = {
        "main-01": "%s %s" % (data["brand"]["name"], p["name"]),
        "main-02": "%s \u2014 %s" % (p["name"], data["titles"]["structure"] or label("structure", lang)),
        "main-03": "%s \u2014 %s" % (p["name"], f["headline"]),
        "main-04": "%s \u2014 %s" % (p["name"], data["titles"]["specs"] or label("specs", lang)),
        "main-05": "%s \u2014 %s" % (p["name"], data["titles"]["package"] or label("package", lang)),
    }
    for c in cards:
        if c["kind"] == "main":
            lines.append("- %s: %s" % (c["filename"], alts[c["id"]]))
    lines += ["", _h("manual", lang), ""]
    return "\n".join(lines)


def build_audit_md(data: dict[str, Any], audit: dict[str, Any], warnings: list[dict[str, str]],
                   cards: list[dict[str, Any]], meta: dict[str, Any]) -> str:
    lines = ["# Audit report \u2014 %s %s" % (data["brand"]["name"], data["product"]["name"]), "",
             "- Mood: %s \u00b7 language: %s \u00b7 marketplace profile: %s \u00b7 compliance mode: %s"
             % (meta["mood"], meta["lang"], meta["market"], audit["compliance_mode"]),
             "- Main images: %d px square \u00b7 detail width: %s px" % (meta["size"], meta["detail_width"] if meta["detail"] else "not requested"),
             "", "## Guards", "", "| Guard | Status | Detail |", "|---|---|---|"]
    for g in audit["guards"]:
        lines.append("| %s | %s | %s |" % (g["id"], g["status"], g["detail"].replace("|", "/")))
    pal = audit["palette"]
    lines += ["", "## Palette contrast (WCAG target %.1f:1)" % pal["wcag_target"], "",
              "- Accent %s on ground: %.2f:1" % (pal["accent_used"], pal["contrast_accent_on_bg"]),
              "- Body text on ground: %.2f:1 \u00b7 secondary text on ground: %.2f:1 \u00b7 secondary text on panel: %.2f:1"
              % (pal["contrast_ink_on_bg"], pal["contrast_mute_on_bg"], pal["contrast_mute_on_panel"]),
              "", "## Mobile legibility", "",
              "Smallest text per tier on the %d px canvas, and its size on a %d px phone (2-column grid / full-width carousel)."
              % (BASE, PHONE_W), "", "| Image | Tier | Canvas px | Grid px | Carousel px |", "|---|---|---|---|---|"]
    for c in cards:
        if c["kind"] != "main":
            continue
        if not c.get("legibility"):
            lines.append("| %s | photo only | - | - | - |" % c["filename"])
        for tier, v in sorted((c.get("legibility") or {}).items()):
            lines.append("| %s | %s | %d | %.1f | %.1f |" % (c["filename"], tier.upper(), v["logical_px"], v["grid_px"], v["carousel_px"]))
    hero = next((c for c in cards if c["id"] == "main-01"), None)
    if hero:
        lines += ["", "Image 1 policy: %s \u00b7 estimated text area: %.1f %% of the canvas."
                  % (hero["policy"], hero["text_area_ratio"] * 100)]
    lines += ["", "## Printed numbers", ""]
    if audit["number_trace"]:
        lines += ["| Field | Number | In spec table |", "|---|---|---|"]
        for t in audit["number_trace"]:
            lines.append("| %s | %s | %s |" % (t["field"], t["number"], "yes" if t["in_spec_table"] else "NO"))
    else:
        lines.append("No numbers are printed outside the specification table.")
    detail = next((c for c in cards if c["kind"] == "detail"), None)
    if detail:
        lines += ["", "## Detail page slices", "", "| Slice | Module | Top px | Height px |", "|---|---|---|---|"]
        for s in detail["slices"]:
            lines.append("| %s | %s | %d | %d |" % (s["filename"], s["role"], s["y"], s["height"]))
    lines += ["", "## Warnings", ""]
    lines += ["- [%s] %s: %s" % (w["code"], w["field"], w["message"]) for w in warnings] or ["None."]
    lines += ["", "## Before you upload", "",
              "- Image 1 must be a real photo of the item sold; this report records your confirmation, it does not inspect the photo.",
              "- Marketplace rules change. Check the current image rules of each store before uploading by hand.",
              "- This is a wording and layout self-check, not legal advice.", ""]
    return "\n".join(lines)
