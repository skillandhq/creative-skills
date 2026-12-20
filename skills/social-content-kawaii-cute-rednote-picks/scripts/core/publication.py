"""Publication checks on the original brief. Only validated facts reach the renderer."""
from __future__ import annotations

import json
import re
import unicodedata


def walk_fields(node, root=""):
    if isinstance(node, dict):
        for key, value in node.items():
            yield from walk_fields(value, f"{root}.{key}" if root else key)
    elif isinstance(node, list):
        for n, value in enumerate(node):
            yield from walk_fields(value, f"{root}[{n}]")
    else:
        yield root, node


def reject(code, field, reason):
    error = {"code": code, "field": field, "path": field, "message": reason,
             "severity": "error", "remediation": reason}
    return {"ok": False, "blocked": True, "errors": [error], "warnings": [],
            "audit": {"status": "BLOCKED"}, "audit_report": {"status": "BLOCKED"}}


def encoded_size(data):
    return len(json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8"))


def preflight(payload):
    if not isinstance(payload, dict):
        return reject("REQUEST_TYPE", "brief", "Expected a JSON object.")
    try:
        if encoded_size(payload) > 131072:
            return reject("REQUEST_LIMIT", "brief", "Shorten the brief to 128 KiB.")
    except (ValueError, TypeError):
        return reject("JSON_FIELDS", "brief", "Use finite JSON values.")
    brief = payload.get("brief", payload)
    if not isinstance(brief, dict):
        return reject("BRIEF_TYPE", "brief", "Expected a brief object.")
    if payload.get("auto_publish") or brief.get("auto_publish") or payload.get("manual_publish_only") is False:
        return reject("MANUAL_ONLY", "auto_publish", "Only manual posting is supported.")
    strings = []
    for path, value in walk_fields(payload):
        key = path.rsplit(".", 1)[-1]
        if (key.endswith(("_authorized", "_confirmed", "_verified")) or key in {
                "minor_involved", "beneficiary_anonymized", "is_reprint",
                "ai_generated_content", "ai_generated_photorealistic", "normalize_trademark",
                "contains_portraits", "manual_publish_only", "ends_next_day", "stackable", "strict_delta", "strict_x_limit",
                "paid_partnership", "auto_publish", "is_sponsored", "strict_facts"
        }) and type(value) is not bool:
            return reject("BOOLEAN_REQUIRED", path, "Use an explicit true or false JSON value.")
        if not isinstance(value, str):
            continue
        text = unicodedata.normalize("NFKC", value)
        strings.append((path, text))
        if re.search(r"(?:批量|群发|一键|自动|全员).{0,8}(?:私信|私聊|推送|拉群|发帖)|(?:私信|消息).{0,6}群发|(?:mass|bulk|auto)[ -]?(?:dm|messag|post)|一斉(?:送信|DM)|대량\s*(?:발송|DM)", text, re.I):
            if not re.search(r"不(?:会|要|可)?(?:自动|批量|群发)|严禁|禁止|不得|never |do not |no bulk", text, re.I):
                return reject("MANUAL_ONLY", path, "Remove automated or unsolicited bulk messaging.")
        if key in {"prior_price_basis", "prior_price_evidence"} and value and not re.search(r"\w{2,}", text):
            return reject("PRICE_EVIDENCE", path, "Identify the dated prior price record.")

    items = brief.get("items") or []
    if not 4 <= len(items) <= 8 or (len(items) == 4 and brief.get("include_summary") is False):
        return reject("PICK_MATERIALS", "items", "Provide 4–8 picks. Four picks need a comparison page for five interiors.")
    if any(isinstance(t, dict) and t.get("currency", brief.get("currency")) != brief.get("currency") for t in items):
        return reject("CURRENCY_MISMATCH", "items", "Use one verified currency throughout.")
    if any((payload.get("assets") or {}).get("item_photos", {}).values()) and brief.get("media_rights_confirmed") is not True:
        return reject("PHOTO_RIGHTS", "media_rights_confirmed", "Confirm your right to use each supplied photo.")
    if (brief.get("paid_partnership") or brief.get("is_sponsored")) and brief.get("disclosure_type") in (None, "", "none"):
        return reject("DISCLOSURE_REQUIRED", "disclosure_type", "Declare the commercial relationship.")
    for path, text in strings:
        if re.search(r"治愈|治好|根治|疗效|药效|治疗|疗程|永久有效|(?:效果|效率|功效).{0,12}[0-9]+%|比.{1,16}(?:都|更|强|好|优)|cures?|treats? insomnia|clinically proven|more effective|better than|(?:効果|効率).{0,8}\d+%|治る|完治|효능|치료|완치|효율.{0,8}\d+%", text, re.I):
            return reject("UNSUPPORTED_CLAIM", path, "Use observable product features without medical or comparative claims.")
        if re.search(r"皮卡丘|哆啦A梦|米老鼠|米妮|玉桂狗|库洛米|凯蒂猫|史迪奇|史努比|小熊维尼|三丽鸥|宝可梦|星之卡比|迪士尼|ドラえもん|ピカチュウ|ハローキティ|피카츄|헬로키티|hello\s*kitty|pokemon|pikachu|kuromi|sanrio|mickey\s*mouse|doraemon|snoopy|disney", text, re.I):
            return reject("ORIGINAL_ART_ONLY", path, "Replace third-party characters with original artwork.")

    return None


def finish(payload, result):
    if not result.get("ok"):
        return result

    if not 5 <= len(result["pages"])-1 <= 8:
        return reject("PICK_LENGTH", "items", "Use 4 to 8 picks and allow 5–8 interiors including the summary.")

    result["common_css"] += '\n.ph-wrap{background:radial-gradient(ellipse at center,#fff8 0 43%,transparent 43.2%),radial-gradient(#90536524 2px,transparent 2.5px);background-size:auto,24px 24px}.ph-wrap svg{transform:scale(2.55) rotate(-7deg);filter:drop-shadow(2px 4px #5c25311a)}.hero-polaroid .ph-wrap svg{transform:scale(1.9) rotate(-6deg)}.mini-photo .ph-wrap svg{transform:scale(1.26) rotate(7deg)}.mini-foot{flex-wrap:wrap}.mini-name,.hero-cap-name{white-space:normal;overflow-wrap:anywhere;text-wrap:balance;line-height:1.13}.mini-name{font-size:16px}.mini-card{box-shadow:4px 7px 0 #542b3922}.note-card,.notebook-card{box-shadow:0 7px 0 #56342320}.t-item{font-weight:650}.mascot-art{transform-origin:center bottom;transform:rotate(-8deg)}.split-side .mascot-art{transform:rotate(10deg)}.cover-h1{text-wrap:balance}'

    if encoded_size(result) > 258048:
        return reject("LAYOUT_LIMIT", "brief", "Shorten annotations or request fewer formats at once.")
    return result
