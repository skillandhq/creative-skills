"""Localized UI strings, Paper Layout headers, Chinese academic/degree labels,
figure/table prefixes, and speaking rates for PPT-110 across en, zh, ja, ko.
"""

from __future__ import annotations

LANGS = ("en", "zh", "ja", "ko")
CITATION_STYLES = ("apa", "gbt7714")

# Academic seminar / paper presentation speaking rates
SPEAKING_RATE = {
    "en": 135,  # words per minute
    "zh": 240,  # chars per minute
    "ja": 280,  # chars per minute
    "ko": 260,  # chars per minute
}

STRINGS = {
    "paper_kicker": {
        "en": "ACADEMIC PAPER REPORT",
        "zh": "学术论文汇报",
        "ja": "学術研究報告",
        "ko": "학술 논문 발표",
    },
    "abstract_label": {
        "en": "ABSTRACT",
        "zh": "摘要",
        "ja": "要旨",
        "ko": "초록",
    },
    "keywords_label": {
        "en": "Keywords",
        "zh": "关键词",
        "ja": "キーワード",
        "ko": "핵심어",
    },
    "outline": {
        "en": "Paper Structure & Agenda",
        "zh": "论文结构与汇报提纲",
        "ja": "論文構成と発表アジェンダ",
        "ko": "논문 구성 및 발표 순서",
    },
    "outline_kicker": {
        "en": "CONTENTS",
        "zh": "目录概览",
        "ja": "目次",
        "ko": "목차",
    },
    "introduction": {
        "en": "Introduction & Research Questions",
        "zh": "引言与核心研究问题",
        "ja": "序論と研究課題",
        "ko": "서론 및 연구 질문",
    },
    "introduction_kicker": {
        "en": "§1 · INTRODUCTION",
        "zh": "§1 · 引言与背景",
        "ja": "§1 · 序論",
        "ko": "§1 · 서론",
    },
    "motivation_heading": {
        "en": "1.1 Problem Context & Gap",
        "zh": "1.1 研究背景与文献空白",
        "ja": "1.1 背景と既存研究の課題",
        "ko": "1.1 연구 배경 및 선행연구 공백",
    },
    "questions_heading": {
        "en": "1.2 Research Questions",
        "zh": "1.2 核心研究问题",
        "ja": "1.2 研究課題（RQ）",
        "ko": "1.2 핵심 연구 질문",
    },
    "margin_note_label": {
        "en": "MARGIN NOTE & SOURCE",
        "zh": "边注与出处",
        "ja": "欄外注・出典",
        "ko": "여백 주석 및 출처",
    },
    "methodology": {
        "en": "Methodology & Protocol",
        "zh": "研究方法与实验设计",
        "ja": "研究手法と実験プロトコル",
        "ko": "연구 방법론 및 실험 설계",
    },
    "methodology_kicker": {
        "en": "§2 · METHODOLOGY",
        "zh": "§2 · 研究方法",
        "ja": "§2 · 研究手法",
        "ko": "§2 · 연구 방법",
    },
    "setup_heading": {
        "en": "Experimental Setup & Evaluation Protocol",
        "zh": "实验环境与评测设置",
        "ja": "実験環境と評価設定",
        "ko": "실험 환경 및 평가 설정",
    },
    "results_headline": {
        "en": "Key Quantitative Findings",
        "zh": "核心定量实验结果",
        "ja": "主要な定量結果",
        "ko": "핵심 정량 연구 결과",
    },
    "results_kicker": {
        "en": "§3 · EMPIRICAL RESULTS",
        "zh": "§3 · 实验结果",
        "ja": "§3 · 実験結果",
        "ko": "§3 · 실험 결과",
    },
    "evidence_table_kicker": {
        "en": "§3 · TABULAR EVIDENCE",
        "zh": "§3 · 论文数据表",
        "ja": "§3 · 定量データ表",
        "ko": "§3 · 정량 데이터 표",
    },
    "evidence_figure_kicker": {
        "en": "§3 · FIGURE ANALYSIS",
        "zh": "§3 · 论文图表分析",
        "ja": "§3 · 図表分析",
        "ko": "§3 · 도표 분석",
    },
    "reading_notes_label": {
        "en": "READING NOTES",
        "zh": "图注要点",
        "ja": "図の読み解き",
        "ko": "도표 핵심 해설",
    },
    "findings": {
        "en": "Key Findings & Evidence Traceability",
        "zh": "核心结论与证据溯源",
        "ja": "主な結論とエビデンス対応",
        "ko": "핵심 결론 및 근거 추적",
    },
    "findings_kicker": {
        "en": "§4 · CONCLUSIONS & TRACEABILITY",
        "zh": "§4 · 结论与证据对应",
        "ja": "§4 · 結論と根拠対応",
        "ko": "§4 · 결론 및 근거 대응",
    },
    "discussion": {
        "en": "Limitations & Future Work",
        "zh": "研究局限与未来方向",
        "ja": "研究の限界と今後の課題",
        "ko": "연구의 한계 및 향후 연구",
    },
    "discussion_kicker": {
        "en": "§5 · DISCUSSION",
        "zh": "§5 · 讨论与局限",
        "ja": "§5 · 考察と限界",
        "ko": "§5 · 고찰 및 한계",
    },
    "limitations_heading": {
        "en": "5.1 Limitations & Threats to Validity",
        "zh": "5.1 当前局限与效度边界",
        "ja": "5.1 限界と妥当性の制約",
        "ko": "5.1 연구의 한계 및 타당성 제약",
    },
    "future_heading": {
        "en": "5.2 Implications & Future Work",
        "zh": "5.2 延伸意义与后续工作",
        "ja": "5.2 示唆と今後の展開",
        "ko": "5.2 시사점 및 향후 과제",
    },
    "references": {
        "en": "References",
        "zh": "参考文献",
        "ja": "参考文献",
        "ko": "참고문헌",
    },
    "references_kicker": {
        "en": "BIBLIOGRAPHY",
        "zh": "参考文献列表",
        "ja": "文献一覧",
        "ko": "참고문헌 목록",
    },
    "closing_title": {
        "en": "Thank You — Questions & Discussion",
        "zh": "感谢聆听 · 敬请指正",
        "ja": "ご清聴ありがとうございました",
        "ko": "경청해 주셔서 감사합니다",
    },
    "closing_subtitle": {
        "en": "Correspondence & Supplementary Material",
        "zh": "通讯信息与补充材料索引",
        "ja": "連絡先および補足資料",
        "ko": "교신 정보 및 보충 자료",
    },
    "backup_divider_kicker": {
        "en": "SUPPLEMENTARY MATERIAL · BACKUP SLIDES",
        "zh": "补充材料 · 问答备用页",
        "ja": "補足資料 · 質疑応答スライド",
        "ko": "보충 자료 · 질의응답 슬라이드",
    },
    "backup_divider_title": {
        "en": "Supplementary & Backup Slides",
        "zh": "补充图表与备用问答页",
        "ja": "補足図表・質疑応答スライド",
        "ko": "보충 도표 및 질의응답 슬라이드",
    },
    "backup_qa_kicker": {
        "en": "SUPPLEMENTARY Q&A",
        "zh": "备用问答",
        "ja": "想定質問",
        "ko": "예상 질의",
    },
    "backup_supp_kicker": {
        "en": "SUPPLEMENTARY MATERIAL",
        "zh": "补充证据",
        "ja": "補足エビデンス",
        "ko": "보충 근거",
    },
    "question_label": {
        "en": "Anticipated Question",
        "zh": "预期讨论问题",
        "ja": "想定される質問",
        "ko": "예상 질문",
    },
    "answer_label": {
        "en": "Evidence-Backed Response",
        "zh": "基于论文材料的回应",
        "ja": "論文の根拠に基づく回答",
        "ko": "논문 근거 기반 답변",
    },
    "evidence_label": {
        "en": "Source Anchor",
        "zh": "出处锚点",
        "ja": "出典アンカー",
        "ko": "근거 출처",
    },
    "baseline_label": {
        "en": "Baseline",
        "zh": "基线",
        "ja": "ベースライン",
        "ko": "기준선",
    },
    "verified_badge": {
        "en": "VERIFIED",
        "zh": "已核对",
        "ja": "検証済",
        "ko": "검증됨",
    },
    "col_conclusion_id": {
        "en": "ID",
        "zh": "编号",
        "ja": "ID",
        "ko": "ID",
    },
    "col_conclusion_claim": {
        "en": "Finding / Paper Contribution",
        "zh": "核心发现与论文贡献",
        "ja": "主な知見・貢献",
        "ko": "핵심 발견 및 기여",
    },
    "col_conclusion_evidence": {
        "en": "Grounded Evidence",
        "zh": "对应图表/文献/章节",
        "ja": "対応エビデンス",
        "ko": "대응 논문 근거",
    },
    "col_conclusion_status": {
        "en": "Audit",
        "zh": "核验",
        "ja": "確認",
        "ko": "검증",
    },
    "col_setup_item": {
        "en": "Protocol Dimension",
        "zh": "实验维度",
        "ja": "評価項目",
        "ko": "평가 항목",
    },
    "col_setup_detail": {
        "en": "Specification in Paper",
        "zh": "论文实验配置",
        "ja": "論文内の仕様",
        "ko": "논문 내 설정",
    },
    "chart_note": {
        "en": "Vector chart from brief data; update brief and re-run to redraw.",
        "zh": "矢量图表由简报数值绘制；改数后请更新简报重跑以重绘。",
        "ja": "ベクター図形グラフ：数値更新時はブリーフ修正後に再実行してください。",
        "ko": "벡터 도형 차트: 수치 변경 시 브리프를 수정해 재실행하세요.",
    },
    "min_unit": {
        "en": "min",
        "zh": "分钟",
        "ja": "分",
        "ko": "분",
    },
    "backup_pointer": {
        "en": "{n} supplementary backup slide(s) follow for Q&A and detailed evidence.",
        "zh": "后续附 {n} 页补充材料与备用问答页，供交流讨论快速跳转。",
        "ja": "この後に補足図表・質疑応答用スライドが {n} 枚続きます。",
        "ko": "뒤이어 보충 도표 및 질의응답 슬라이드 {n}장이 준비되어 있습니다.",
    },
    "continued": {
        "en": "(cont.)",
        "zh": "（续）",
        "ja": "（続）",
        "ko": "(계속)",
    },
    "notes_heading": {
        "en": "Academic Paper Presentation Speaker Notes",
        "zh": "论文版式学术汇报讲稿",
        "ja": "学術報告 スピーカー原稿",
        "ko": "학술 논문 발표 원고",
    },
    "part_main": {
        "en": "main",
        "zh": "正片",
        "ja": "本編",
        "ko": "본편",
    },
    "part_backup": {
        "en": "backup",
        "zh": "备用页",
        "ja": "補足",
        "ko": "보충",
    },
    "delta_pp": {
        "en": "pp",
        "zh": "个百分点",
        "ja": "ポイント",
        "ko": "%p",
    },
}

# Cover metadata labels (supporting both international journal articles & Chinese degree/academic reports)
COVER_LABELS = {
    "degree": {"en": "Venue / Track", "zh": "汇报类别", "ja": "発表区分", "ko": "발표 구분"},
    "author": {"en": "Author(s)", "zh": "汇报人 / 作者", "ja": "発表者・著者", "ko": "발표자 / 저자"},
    "student_id": {"en": "Student ID", "zh": "学号", "ja": "学籍番号", "ko": "학번"},
    "advisor": {"en": "Advisor / PI", "zh": "指导教师", "ja": "指導教員", "ko": "지도교수"},
    "department": {"en": "Department / Major", "zh": "学院 / 专业", "ja": "所属・専攻", "ko": "학과 / 전공"},
    "institution": {"en": "Affiliation", "zh": "培养单位 / 机构", "ja": "所属機関", "ko": "소속 기관"},
    "date": {"en": "Date", "zh": "汇报日期", "ja": "発表日", "ko": "발표일"},
    "venue": {"en": "Venue / Journal", "zh": "期刊 / 会议", "ja": "会議・論文誌", "ko": "학술지 / 학회"},
    "committee": {"en": "Panel / Committee", "zh": "评审组", "ja": "審査委員", "ko": "심사위원"},
}

TBC_FIELDS = {
    "author": {"en": "[TBC: Author]", "zh": "【待确认：汇报人】", "ja": "【要確認：発表者】", "ko": "[확인 필요: 발표자]"},
    "advisor": {"en": "[TBC: Advisor]", "zh": "【待确认：指导教师】", "ja": "【要確認：指導教員】", "ko": "[확인 필요: 지도교수]"},
    "department": {"en": "[TBC: Department]", "zh": "【待确认：学院与专业】", "ja": "【要確認：所属・専攻】", "ko": "[확인 필요: 학과/전공]"},
    "institution": {"en": "[TBC: Institution]", "zh": "【待确认：机构】", "ja": "【要確認：所属機関】", "ko": "[확인 필요: 소속 기관]"},
    "date": {"en": "[TBC: Date]", "zh": "【待确认：日期】", "ja": "【要確認：日付】", "ko": "[확인 필요: 날짜]"},
    "limitations": {"en": "[TBC: Supply limitations from paper]", "zh": "【待确认：请补充论文中的研究局限】", "ja": "【要確認：論文内の限界を記載】", "ko": "[확인 필요: 논문의 한계 보완 필요]"},
    "future_work": {"en": "[TBC: Supply future directions]", "zh": "【待确认：请补充后续研究方向】", "ja": "【要確認：今後の課題を記載】", "ko": "[확인 필요: 향후 과제 보완 필요]"},
}


def t(key: str, lang: str) -> str:
    row = STRINGS[key]
    return row.get(lang, row["en"])


def cover_label(key: str, lang: str) -> str:
    row = COVER_LABELS[key]
    return row.get(lang, row["en"])


def tbc(lang: str, key: str) -> str:
    row = TBC_FIELDS[key]
    return row.get(lang, row["en"])


def fig_prefix(number: int, lang: str, *, supplementary: bool = False) -> str:
    if supplementary:
        return {
            "en": f"Fig. S{number}",
            "zh": f"附图 {number}",
            "ja": f"補足図 {number}",
            "ko": f"보충 그림 {number}",
        }[lang]
    return {
        "en": f"Fig. {number}",
        "zh": f"图 {number}",
        "ja": f"図 {number}",
        "ko": f"그림 {number}",
    }[lang]


def table_prefix(number: int, lang: str, *, supplementary: bool = False) -> str:
    if supplementary:
        return {
            "en": f"Table S{number}",
            "zh": f"附表 {number}",
            "ja": f"補足表 {number}",
            "ko": f"보충 표 {number}",
        }[lang]
    return {
        "en": f"Table {number}",
        "zh": f"表 {number}",
        "ja": f"表 {number}",
        "ko": f"표 {number}",
    }[lang]
