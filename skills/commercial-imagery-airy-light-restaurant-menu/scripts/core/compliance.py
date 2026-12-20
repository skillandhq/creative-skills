"""4-language (ZH/EN/JA/KO) prohibited food health/medicinal claim & ambiguous-price scanner (pure Python)."""

from __future__ import annotations

import re

AMBIGUOUS_PRICE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bmarket\s*price\b", re.IGNORECASE),
    re.compile(r"(?:^|\s)MP(?:$|\s)", re.IGNORECASE),
    re.compile(r"时价|時價|時価|面议|随行就市|싯가|변동가"),
    re.compile(r"\b(?:TBD|TBC)\b", re.IGNORECASE),
)

HEALTH_CLAIM_RULES: tuple[dict[str, str], ...] = (
    {
        "code": "FOOD_CLAIM_CANCER_ZH",
        "pattern": r"抗癌|防癌|抗肿瘤",
        "reason_en": "Anti-cancer medical claims are strictly prohibited on restaurant menus.",
        "reason_zh": "餐饮菜单严禁宣称「抗癌 / 防癌 / 抗肿瘤」等疾病预防或治疗功效。",
        "rewrite_en": "Describe authentic ingredients, origin, and preparation method.",
        "rewrite_zh": "请改写为食材产地、烹调工艺与风味层次（如「京都宇治现点抹茶」）。",
    },
    {
        "code": "FOOD_CLAIM_BP_ZH",
        "pattern": r"降血压|降血糖|降血脂|降三高|稳血糖",
        "reason_en": "Blood-pressure, blood-sugar, or lipid-lowering medical claims are prohibited for regular food.",
        "reason_zh": "普通餐饮菜品严禁宣称「降血压 / 降血糖 / 降血脂 / 降三高」等医疗功能。",
        "rewrite_en": "Highlight fresh seasonal produce and gentle seasoning.",
        "rewrite_zh": "请改为客观描述时令鲜蔬与清淡调味（如「昆布清汤轻炖时蔬」）。",
    },
    {
        "code": "FOOD_CLAIM_MEDICAL_ZH",
        "pattern": r"治失眠|治疗失眠|治愈|包治|治病|治疗|药效|疗效|保健功效|延年益寿|延寿|长生",
        "reason_en": "Disease-treatment, medicinal, or longevity claims are prohibited in restaurant copy.",
        "reason_zh": "菜单禁止使用「治失眠 / 治愈 / 治疗 / 药效 / 保健功效 / 延年益寿」等涉医涉药宣称。",
        "rewrite_en": "Replace with aroma, roasting method, or broth simmering hours.",
        "rewrite_zh": "请替换为烘焙工艺、慢熬时长或温润香气等感官描述。",
    },
    {
        "code": "FOOD_CLAIM_DETOX_ZH",
        "pattern": r"排毒养颜|排毒|增强免疫力|提高免疫力|抗衰老|减肥|瘦身|燃脂",
        "reason_en": "Unverified detox, immunity-boosting, anti-aging, or fat-burning food claims violate food ad rules.",
        "reason_zh": "菜单禁止使用「排毒养颜 / 排毒 / 增强免疫力 / 抗衰老 / 减肥燃脂」等未经许可的功效宣称。",
        "rewrite_en": "Highlight crisp texture, citrus aroma, or light dashi clarity.",
        "rewrite_zh": "请改用清澈出汁、柑橘幽香或爽脆口感等客观感官描述。",
    },
    {
        "code": "FOOD_CLAIM_MEDICAL_EN",
        "pattern": r"\banti[-\s]?cancer\b|\bcures?\b|\bheals?\b|\btreats?\s+(?:insomnia|disease|illness|diabetes|hypertension)\b",
        "reason_en": "Medical cure, heal, or disease-treatment claims are strictly prohibited on restaurant menus.",
        "reason_zh": "英文菜单严禁使用 cures / heals / anti-cancer / treats disease 等医疗宣称。",
        "rewrite_en": "Describe concrete ingredients, cooking technique, and tasting notes.",
        "rewrite_zh": "请改为客观描述食材搭配、料理技法与口感风味。",
    },
    {
        "code": "FOOD_CLAIM_HEALTH_EN",
        "pattern": (
            r"\blowers?\s+(?:blood\s+pressure|cholesterol|blood\s+sugar)\b"
            r"|\bboosts?\s+immunity\b|\banti[-\s]?aging\b"
            r"|\bdetox(?:es|ify|ifying)?(?:\s+organs)?\b"
            r"|\bburns?\s+fat\b|\bmedicinal\s+(?:effect|benefit|benefits)\b"
        ),
        "reason_en": "Physiological health, organ-detox, immunity, or fat-burning claims are prohibited for regular food.",
        "reason_zh": "普通食品菜单禁止使用 lowers blood pressure / detoxes organs / boosts immunity / anti-aging 等功效宣称。",
        "rewrite_en": "Use factual culinary tasting notes (e.g., bright yuzu zest, clear kombu dashi, stone-milled matcha).",
        "rewrite_zh": "请改为清雅柚香、清澄昆布高汤或石磨抹茶等客观感官表达。",
    },
    {
        "code": "FOOD_CLAIM_JA",
        "pattern": r"抗がん|がん予防|血圧を下げ|血糖値を下げ|不眠を治|治癒|薬効|デトックス|免疫力アップ|アンチエイジング|脂肪燃焼",
        "reason_en": "Medical or physiological efficacy claims are prohibited on Japanese food menus (Health Promotion / Pharmaceuticals Act).",
        "reason_zh": "日文菜单禁止使用「抗がん / 血圧を下げる / 不眠を治す / デトックス / 薬効」等涉医或功效宣称。",
        "rewrite_en": "Describe seasonal ingredients, dashi clarity, and subtle flavor notes.",
        "rewrite_zh": "请改为旬味食材、出汁风味与料理技法的客观描述。",
    },
    {
        "code": "FOOD_CLAIM_KO",
        "pattern": r"항암|혈압을\s*낮|혈당을\s*낮|불면증\s*치료|치료\s*효과|약효|디톡스|면역력\s*강화|노화\s*방지|체지방\s*분해",
        "reason_en": "Medical or physiological efficacy claims are prohibited on Korean food menus (Food Labeling and Advertising Act).",
        "reason_zh": "韩文菜单禁止使用「항암 / 혈압을 낮추는 / 불면증 치료 / 디톡스 / 약효」等涉医或功效宣称。",
        "rewrite_en": "Describe fresh ingredients, gentle seasoning, and culinary craftsmanship.",
        "rewrite_zh": "请改为时令食材、调味层次与料理工艺的客观表达。",
    },
)


def scan_health_claims(text_fields: list[tuple[str, str]]) -> list[dict[str, str]]:
    hits: list[dict[str, str]] = []
    for field, text in text_fields:
        if not text:
            continue
        for rule in HEALTH_CLAIM_RULES:
            m = re.search(rule["pattern"], text, re.IGNORECASE)
            if m:
                hits.append({
                    "code": rule["code"],
                    "field": field,
                    "matched": m.group(0),
                    "reason_en": rule["reason_en"],
                    "reason_zh": rule["reason_zh"],
                    "rewrite_en": rule["rewrite_en"],
                    "rewrite_zh": rule["rewrite_zh"],
                })
    return hits
