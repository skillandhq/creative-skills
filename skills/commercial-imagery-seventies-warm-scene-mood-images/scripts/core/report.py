"""Human-readable audit report in the delivery language."""

from __future__ import annotations

from .tokens import MOODS, RATIO_USE, SCENE_NAMES

T = {
    "en": {
        "title": "Seventies Warm scene images: audit report", "set": "Image set", "file": "File", "scene": "Scene",
        "size": "Size", "product": "Product box", "scale": "Scale", "use": "Suggested placement",
        "fidelity": "Product fidelity",
        "fidelity_body": "The product photo is placed as supplied: same proportions, no upscaling, no filter, "
                         "no recolouring. Brand marks on the item are never redrawn.",
        "usage": "Where to use these", "usage_secondary": "These are secondary images. Keep a plain, real product photo "
                                                          "as the first listing image.",
        "usage_main": "You marked these for the main slot. Check the marketplace rule for first images before uploading.",
        "ai_yes": "The backdrop was declared AI-generated. An AI label is printed on each image; also apply the "
                  "platform's own AI-content tag when uploading. Rules differ by platform and country and change over time.",
        "ai_no": "Scenes are drawn with vector shapes on your device. No image model was used, so no AI label is printed.",
        "contrast": "Text contrast", "warnings": "Notes", "none": "None.", "mood": "Mood", "audience": "Audience",
        "mood_auto": "chosen from the audience line", "people": "No people or faces appear in any scene.",
        "manual": "Review every image before publishing. Nothing is uploaded or posted for you.",
    },
    "zh": {
        "title": "七十年代暖调场景图：审计报告", "set": "图组清单", "file": "文件", "scene": "场景", "size": "尺寸",
        "product": "商品位置", "scale": "缩放", "use": "建议用途", "fidelity": "商品保真",
        "fidelity_body": "商品图按原样放置：比例不变、不放大、不加滤镜、不调色，商品上的商标不重绘。",
        "usage": "用在哪里", "usage_secondary": "这组图用于副图。首图请保留真实、干净背景的商品实拍。",
        "usage_main": "你把这组图标为主图用途。上传前请核对平台对首图的规定。",
        "ai_yes": "已声明背景由 AI 生成：每张图已印上 AI 标识；上传时请同时使用平台自带的 AI 内容标注。各平台与地区规定不同且会调整。",
        "ai_no": "场景由矢量图形在本机绘制，未使用图像模型，因此不印 AI 标识。",
        "contrast": "文字对比度", "warnings": "提示", "none": "无。", "mood": "配色", "audience": "目标人群",
        "mood_auto": "按目标人群一栏选择", "people": "所有场景均不出现人物或面孔。",
        "manual": "发布前请逐张检查。本工具不代为上传或发布。",
    },
    "ja": {
        "title": "70年代ウォーム シーン画像：監査レポート", "set": "画像セット", "file": "ファイル", "scene": "シーン",
        "size": "サイズ", "product": "商品の位置", "scale": "倍率", "use": "おすすめの用途", "fidelity": "商品の再現性",
        "fidelity_body": "商品写真は提供されたまま配置します。縦横比はそのまま、拡大・フィルター・色変更は行わず、商品上のロゴも描き直しません。",
        "usage": "使いどころ", "usage_secondary": "サブ画像としてお使いください。1 枚目は無地背景の実物写真のままにしてください。",
        "usage_main": "メイン画像用途として指定されています。アップロード前に各モールの 1 枚目の規定をご確認ください。",
        "ai_yes": "背景は AI 生成と申告されています。各画像に AI 表示を入れました。アップロード時は各プラットフォームの AI コンテンツ表示も設定してください。規定は地域や時期で異なります。",
        "ai_no": "シーンは端末上でベクター図形として描画しています。画像生成モデルは使用していないため、AI 表示は入れていません。",
        "contrast": "文字コントラスト", "warnings": "注意", "none": "なし。", "mood": "配色", "audience": "ターゲット",
        "mood_auto": "ターゲット欄から選択", "people": "どのシーンにも人物や顔は登場しません。",
        "manual": "公開前に 1 枚ずつご確認ください。アップロードや投稿は行いません。",
    },
    "ko": {
        "title": "70년대 웜 장면 이미지: 점검 보고서", "set": "이미지 세트", "file": "파일", "scene": "장면",
        "size": "크기", "product": "제품 위치", "scale": "배율", "use": "권장 용도", "fidelity": "제품 재현",
        "fidelity_body": "제품 사진은 제공된 그대로 배치합니다. 비율을 유지하고 확대, 필터, 색 보정을 하지 않으며 제품의 상표도 다시 그리지 않습니다.",
        "usage": "사용 위치", "usage_secondary": "추가 이미지용입니다. 첫 번째 이미지는 단색 배경의 실제 제품 사진으로 유지해 주세요.",
        "usage_main": "대표 이미지 용도로 지정하셨습니다. 업로드 전에 마켓의 대표 이미지 규정을 확인해 주세요.",
        "ai_yes": "배경이 AI 생성으로 신고되었습니다. 모든 이미지에 AI 표시를 넣었으며, 업로드할 때 플랫폼의 AI 콘텐츠 표시도 함께 설정해 주세요. 규정은 지역과 시기에 따라 다릅니다.",
        "ai_no": "장면은 기기에서 벡터 도형으로 그립니다. 이미지 생성 모델을 쓰지 않으므로 AI 표시는 넣지 않습니다.",
        "contrast": "글자 대비", "warnings": "참고", "none": "없음.", "mood": "배색", "audience": "타깃",
        "mood_auto": "타깃 항목을 보고 선택", "people": "어떤 장면에도 인물이나 얼굴이 나오지 않습니다.",
        "manual": "게시 전에 한 장씩 확인해 주세요. 업로드나 게시는 하지 않습니다.",
    },
}


def build_audit_md(data: dict, meta: dict, audit: dict, warnings: list[dict], cards: list[dict], lang: str) -> str:
    t = T[lang]
    out = ["# " + t["title"], "", "%s \u00b7 %s" % (data["brand"], data["product_name"]), ""]
    moods = ", ".join(MOODS[m]["name"][lang] for m in meta["moods"])
    out.append("- %s: %s%s" % (t["mood"], moods, (" (%s)" % t["mood_auto"]) if meta.get("mood_auto") else ""))
    if data["audience"]:
        out.append("- %s: %s" % (t["audience"], data["audience"]))
    out += ["", "## " + t["set"], "",
            "| %s | %s | %s | %s | %s | %s |" % (t["file"], t["scene"], t["size"], t["product"], t["scale"], t["use"]),
            "|---|---|---|---|---|---|"]
    for c in cards:
        box = c["product_box"]
        out.append("| %s | %s | %d\u00d7%d | %d\u00d7%d @ (%d, %d) | %s%% | %s |" % (
            c["filename"], SCENE_NAMES[c["scene"]][lang], c["width"], c["height"], box["w"], box["h"], box["x"], box["y"],
            ("%.2f" % box["scale_pct"]).rstrip("0").rstrip("."), RATIO_USE[c["ratio"]][lang]))
    out += ["", "## " + t["fidelity"], "", t["fidelity_body"], "", t["people"], "", "## " + t["usage"], "",
            t["usage_main"] if meta["usage"] == "main" else t["usage_secondary"], "",
            t["ai_yes"] if data["ai_scene"] else t["ai_no"], "", t["manual"], "", "## " + t["contrast"], ""]
    for row in audit["contrast"]:
        out.append("- %s: %s %s:1, %s %s:1, %s %s:1" % (
            MOODS[row["mood"]]["name"][lang], "headline", row["headline"], "text", row["text"], "floor text", row["floor_text"]))
    out += ["", "## " + t["warnings"], ""]
    if warnings:
        out += ["- [%s] %s: %s" % (w["code"], w["field"], w["message"]) for w in warnings]
    else:
        out.append(t["none"])
    return "\n".join(out) + "\n"
