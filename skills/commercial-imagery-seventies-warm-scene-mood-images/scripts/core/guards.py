"""Brief validation and hard guards: product fidelity, AI scene placement, people, comparisons, wording."""

from __future__ import annotations

import re
import unicodedata

from .layout import text_em

UNSAFE_TEXT = re.compile(
    r"[<>\\]|javascript\s*:|data\s*:|\burl\s*\(|\b(?:src|href|xmlns|srcset|action|poster)\s*=|\bon[a-z]+\s*=|@import|"
    r"https?:|image-set", re.I)
ABSOLUTE_TERMS = re.compile(
    r"最(?:佳|好|优|強|强|低|高|先进|便宜|大|新|安)|第一|首选|顶级|极致|国家级|世界级|唯一|永久|万能|史上|"
    r"\b(?:best|no\.?\s?1|number one|world'?s first|cheapest|unbeatable|miracle|guaranteed|perfect)\b|#1|100\s?%|"
    r"ナンバーワン|日本一|世界一|業界初|完璧|絶対|"
    r"최고|최상|1위|유일|완벽|최저가|세계\s?최초", re.I)
COMPARISON = re.compile(
    r"before\s*(?:and|&|/|vs\.?|-)\s*after|\bvs\.?\s|compared (?:to|with)|better than|"
    r"使用前|使用后|前后对比|效果对比|对比图|对比竞品|"
    r"比(?:同类|同款|同行|同价位|竞品|对手|友商|别家|别人家|别的|其他|其它|市面|市场上|传统|普通|一般)[^，。！？；,.!?;\n]{0,8}更|"
    r"比[^，。！？；,.!?;\n]{1,10}(?:品牌|牌子|竞品|同行)(?:的)?[^，。！？；,.!?;\n]{0,6}更|"
    r"ビフォー\s*アフター|使用前後|他社比|比較画像|"
    r"전후\s*비교|비포\s*애프터|사용\s*전후|타사\s*대비", re.I)
PEOPLE = re.compile(
    r"\b(?:human model|real person|model'?s face|portrait of|celebrity|influencer|"
    r"(?:a|the)\s+(?:woman|man|girl|boy|person|model)\s+(?:holding|wearing|using|drinking|smiling))\b|"
    r"真人|模特|人脸|人像|明星|网红|"
    r"モデルの顔|人物モデル|実在の人物|有名人|芸能人|"
    r"모델\s*얼굴|실제\s*인물|인물\s*모델|연예인|유명인", re.I)
ALTERATION = re.compile(
    r"\b(?:recolou?r|change (?:the |its )?colou?r|stretch|slim(?:mer| down)|make it (?:look )?(?:bigger|taller|slimmer)|"
    r"whiten|retouch the product)\b|改色|换色|调色|拉伸|拉长|变形|瘦身|美白|"
    r"色を変|色変更|引き伸ば|색상\s*변경|색을\s*바꿔|늘려", re.I)
PSEUDO_TEXT = re.compile(
    r"lorem ipsum|dolor sit|\b(?:tbd|todo|placeholder)\b|x{3,}|占位|待定|示例文字|ダミー|仮テキスト|더미|임시\s*텍스트|\ufffd", re.I)

TEXT_LIMITS_EM = {"brand": 14.0, "headline": 30.0, "tagline": 46.0, "badge": 15.0, "footnote": 40.0}
BOOL_KEYS = ("matches_real_item_confirmed", "ai_generated", "contains_real_person", "rights_confirmed")
ALTER_KEYS = ("recolor", "recolour", "color_shift", "stretch", "reshape", "retouch", "whiten")


def _err(code: str, field: str, message: str) -> dict:
    return {"code": code, "field": field, "message": message}


def _clean(value) -> str:
    if value is None:
        return ""
    text = unicodedata.normalize("NFC", str(value)).replace("\r", "")
    return "\n".join(part.strip() for part in text.split("\n")).strip()


def _walk(node, root=""):
    if isinstance(node, dict):
        for key, value in node.items():
            yield from _walk(value, (root + "." + str(key)) if root else str(key))
    elif isinstance(node, list):
        for n, value in enumerate(node):
            yield from _walk(value, "%s[%d]" % (root, n))
    else:
        yield root, node


def validate(brief: dict, slots: dict, opts: dict) -> dict:
    errors: list[dict] = []
    warnings: list[dict] = []
    strict = opts["compliance_mode"] == "strict"

    for path, value in _walk(brief):
        key = path.rsplit(".", 1)[-1]
        if key in BOOL_KEYS and type(value) is not bool:
            errors.append(_err("BOOLEAN_REQUIRED", path, "Use an explicit true or false JSON value."))
        if isinstance(value, str):
            probe = unicodedata.normalize("NFKC", value)
            if UNSAFE_TEXT.search(probe):
                errors.append(_err("UNSAFE_TEXT", path, "Remove markup, links and code-like fragments; plain text only."))
            if any(unicodedata.category(c) in ("Cc", "Cf") and c not in "\n\t" for c in value):
                errors.append(_err("UNSAFE_TEXT", path, "Remove control or zero-width characters."))
    if errors:
        return {"ok": False, "errors": errors, "warnings": warnings, "data": None}

    brand = brief.get("brand") if isinstance(brief.get("brand"), dict) else {}
    product = brief.get("product") if isinstance(brief.get("product"), dict) else {}
    copy = brief.get("copy") if isinstance(brief.get("copy"), dict) else {}
    backdrop = brief.get("backdrop") if isinstance(brief.get("backdrop"), dict) else {}

    brand_name = _clean(brand.get("name"))
    product_name = _clean(product.get("name"))
    if not brand_name:
        errors.append(_err("MISSING_FIELD", "brand.name", "Give the brand name exactly as it should be printed."))
    if not product_name:
        errors.append(_err("MISSING_FIELD", "product.name", "Give the product name."))

    # Product fidelity: a real photo of the real item, used untouched.
    pslot = slots.get("product") if isinstance(slots.get("product"), dict) else None
    if not pslot or not pslot.get("present"):
        errors.append(_err("PRODUCT_IMAGE_REQUIRED", "product.image", "Provide a photo of the actual product."))
    else:
        pw, ph = pslot.get("w"), pslot.get("h")
        if type(pw) is not int or type(ph) is not int or pw < 1 or ph < 1 or pw > 12000 or ph > 12000:
            errors.append(_err("PRODUCT_IMAGE_REQUIRED", "product.image", "The product photo size could not be read."))
        elif min(pw, ph) < 500:
            errors.append(_err("PRODUCT_RESOLUTION_LOW", "product.image",
                               "The product photo is %dx%d px. Use one with a short side of 500 px or more; "
                               "it is never upscaled." % (pw, ph)))
    if product.get("matches_real_item_confirmed") is not True:
        errors.append(_err("PRODUCT_MATCH_UNCONFIRMED", "product.matches_real_item_confirmed",
                           "Confirm that the photo shows the item as sold: shape, colour and trademark unchanged."))
    for key in ALTER_KEYS:
        if product.get(key):
            errors.append(_err("PRODUCT_ALTERATION_FORBIDDEN", "product." + key,
                               "The product photo is placed as supplied. Colour and proportion edits are refused."))

    lines = []
    raw_lines = copy.get("lines")
    if isinstance(raw_lines, list):
        for n, item in enumerate(raw_lines[:8]):
            if isinstance(item, dict):
                lines.append((n, _clean(item.get("headline")), _clean(item.get("tagline"))))
    if not lines and (copy.get("headline") or copy.get("tagline")):
        lines.append((-1, _clean(copy.get("headline")), _clean(copy.get("tagline"))))
    badge = _clean(copy.get("badge")).replace("\n", " ")
    footnote = _clean(brief.get("footnote")).replace("\n", " ")
    audience = _clean(brief.get("audience")).replace("\n", " ")
    notes = _clean(brief.get("scene_notes")).replace("\n", " ")
    if opts["copy"] == "on" and not any(h for _, h, _ in lines):
        errors.append(_err("MISSING_FIELD", "copy.headline",
                           "Give a headline, or turn the copy option off for text-free scenes."))

    checked = [("brand.name", brand_name, "brand"), ("product.name", product_name, None),
               ("copy.badge", badge, "badge"), ("footnote", footnote, "footnote"),
               ("audience", audience, None), ("scene_notes", notes, None)]
    for n, head, tag in lines:
        prefix = "copy" if n < 0 else "copy.lines[%d]" % n
        checked.append((prefix + ".headline", head, "headline"))
        checked.append((prefix + ".tagline", tag.replace("\n", " "), "tagline"))
    for field, text, kind in checked:
        if not text:
            continue
        probe = unicodedata.normalize("NFKC", text)
        if kind and text_em(text.replace("\n", "")) > TEXT_LIMITS_EM[kind]:
            errors.append(_err("COPY_TOO_LONG", field, "Shorten this text; it cannot stay legible at the smallest canvas."))
        if PSEUDO_TEXT.search(probe):
            errors.append(_err("PSEUDO_TEXT", field, "Replace placeholder or garbled text with the real wording."))
        if field != "audience" and PEOPLE.search(probe):
            errors.append(_err("NO_REAL_PEOPLE", field, "Scenes contain no people or faces. Remove this request."))
        if COMPARISON.search(probe):
            errors.append(_err("NO_COMPARISON", field, "Before/after and versus claims are not produced. Remove them."))
        if field in ("scene_notes", "product.name") and ALTERATION.search(probe):
            errors.append(_err("PRODUCT_ALTERATION_FORBIDDEN", field,
                               "The product photo is placed as supplied. Colour and proportion edits are refused."))
        if kind in ("headline", "tagline", "badge") or field == "product.name":
            hit = ABSOLUTE_TERMS.search(probe)
            if hit:
                item = _err("ABSOLUTE_CLAIM", field, "Absolute wording found: \"%s\". Rephrase or support it." % hit.group(0))
                (errors if strict else warnings).append(item)

    # Optional backdrop photo for the scene window (may come from an image model).
    bslot = slots.get("backdrop") if isinstance(slots.get("backdrop"), dict) else None
    has_backdrop = bool(bslot and bslot.get("present"))
    ai_scene = False
    usage = opts["usage"]
    if has_backdrop:
        if type(backdrop.get("ai_generated")) is not bool:
            errors.append(_err("AI_FLAG_REQUIRED", "backdrop.ai_generated", "State true or false: was this backdrop made by an image model?"))
        if type(backdrop.get("contains_real_person")) is not bool:
            errors.append(_err("PEOPLE_FLAG_REQUIRED", "backdrop.contains_real_person", "State true or false: does the backdrop show a person?"))
        elif backdrop.get("contains_real_person"):
            errors.append(_err("NO_REAL_PEOPLE", "backdrop.contains_real_person", "Backdrops showing people or faces are refused."))
        if backdrop.get("rights_confirmed") is not True:
            errors.append(_err("BACKDROP_RIGHTS_UNCONFIRMED", "backdrop.rights_confirmed", "Confirm you may use this backdrop commercially."))
        ai_scene = backdrop.get("ai_generated") is True
        if ai_scene and usage == "main":
            errors.append(_err("AI_SCENE_MAIN_IMAGE", "usage",
                               "AI-generated scenes are for secondary images only. Set usage to secondary."))
        if ai_scene:
            warnings.append(_err("AI_LABEL_REQUIRED", "backdrop.ai_generated",
                                 "An AI label is printed on every image. Also apply the platform's own AI-content tag when you upload."))
    if usage == "main":
        warnings.append(_err("MAIN_IMAGE_RULES", "usage",
                             "Many marketplaces require a plain background for the first image. Check the rule before using a scene there."))
    if pslot and pslot.get("present") and not pslot.get("alpha"):
        warnings.append(_err("PRODUCT_NOT_CUTOUT", "product.image",
                             "The photo has no transparent background, so it is shown as a framed print. Supply a cut-out PNG to stand it in the scene."))

    if errors:
        return {"ok": False, "errors": errors, "warnings": warnings, "data": None}
    data = {
        "brand": brand_name, "product_name": product_name, "audience": audience,
        "lines": [{"headline": h, "tagline": t} for _, h, t in lines],
        "badge": badge, "footnote": footnote, "has_backdrop": has_backdrop, "ai_scene": ai_scene,
        "product": {"w": pslot["w"], "h": pslot["h"], "alpha": bool(pslot.get("alpha"))},
    }
    return {"ok": True, "errors": [], "warnings": warnings, "data": data}
