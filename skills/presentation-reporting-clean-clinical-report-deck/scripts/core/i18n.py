"""Four-language labels, guard messages, date formats and speaker-note phrasing (en, zh, ja, ko)."""

from __future__ import annotations

VALID_LANGS = ("en", "zh", "ja", "ko")

LABELS = {
    "en": {
        "kicker": "Business report", "presented_by": "Presented by", "report_date": "Report date",
        "audience": "Audience", "period": "Period",
        "sec_summary": "Executive summary", "sec_kpis": "KPI scorecard", "sec_trend": "Trend", "sec_compare": "Comparison",
        "sec_ledger": "Performance ledger", "sec_highlights": "Highlights", "sec_issues": "Issues and risks",
        "sec_plan": "Next steps", "sec_asks": "Decisions requested",
        "t_summary": "Where the period landed", "t_kpis": "Key results against target",
        "t_ledger": "Every KPI, figure by figure", "t_highlights": "What went well",
        "t_issues": "What needs attention", "t_plan": "What happens next", "t_asks": "What we need from you",
        "metric": "Metric", "actual": "Actual", "target": "Target", "variance": "Variance",
        "attainment": "Attainment", "previous": "Previous", "change": "Change",
        "of_target": "{v} of target", "vs_target": "{v} vs target", "vs_prev": "{v} vs {p}",
        "prev_default": "previous period", "pts": "pts", "forecast": "Forecast", "estimate": "Estimate",
        "no_target": "No target set",
        "readings": "Key readings", "total": "{s} total", "average": "{s} average", "peak": "Peak \u00b7 {c}",
        "lowest": "Lowest \u00b7 {c}", "gap_vs": "Gap vs {s}", "insights": "Reading the chart",
        "owner": "Owner", "action": "Action", "due": "Due",
        "sev_high": "High", "sev_medium": "Medium", "sev_low": "Low",
        "next_targets": "{p} targets", "next_default": "Next period", "vs_actual": "{v} vs current actual",
        "ledger_note": "Variance = actual \u2212 target. Attainment = actual \u00f7 target (target \u00f7 actual where lower is better). "
                       "All derived figures are computed from the brief.",
        "lower_better": "lower is better", "thanks": "Thank you", "next_review": "Next review", "contact": "Contact",
        "sep": " \u00b7 ",
    },
    "zh": {
        "kicker": "\u5de5\u4f5c\u6c47\u62a5", "presented_by": "\u6c47\u62a5\u4eba", "report_date": "\u6c47\u62a5\u65e5\u671f",
        "audience": "\u6c47\u62a5\u5bf9\u8c61", "period": "\u6c47\u62a5\u5468\u671f",
        "sec_summary": "\u6838\u5fc3\u7ed3\u8bba", "sec_kpis": "\u6307\u6807\u603b\u89c8", "sec_trend": "趋势", "sec_compare": "对比",
        "sec_ledger": "\u6307\u6807\u660e\u7ec6", "sec_highlights": "\u4eae\u70b9\u6210\u679c", "sec_issues": "\u95ee\u9898\u4e0e\u98ce\u9669",
        "sec_plan": "\u4e0b\u4e00\u6b65\u8ba1\u5212", "sec_asks": "\u9700\u8981\u7684\u51b3\u7b56",
        "t_summary": "\u672c\u671f\u6574\u4f53\u60c5\u51b5", "t_kpis": "\u5173\u952e\u6307\u6807\u5bf9\u6bd4\u76ee\u6807",
        "t_ledger": "\u5168\u90e8\u6307\u6807\u9010\u9879\u6838\u5bf9", "t_highlights": "\u672c\u671f\u505a\u5f97\u597d\u7684\u4e8b",
        "t_issues": "\u9700\u8981\u5173\u6ce8\u7684\u95ee\u9898", "t_plan": "\u63a5\u4e0b\u6765\u7684\u5b89\u6392", "t_asks": "\u8bf7\u60a8\u786e\u8ba4\u7684\u4e8b\u9879",
        "metric": "\u6307\u6807", "actual": "\u5b9e\u9645", "target": "\u76ee\u6807", "variance": "\u5dee\u989d",
        "attainment": "\u5b8c\u6210\u7387", "previous": "\u4e0a\u671f", "change": "\u73af\u6bd4",
        "of_target": "\u5b8c\u6210\u7387 {v}", "vs_target": "\u8f83\u76ee\u6807 {v}", "vs_prev": "\u8f83{p} {v}",
        "prev_default": "\u4e0a\u671f", "pts": "\u4e2a\u767e\u5206\u70b9", "forecast": "\u9884\u6d4b", "estimate": "\u4f30\u7b97",
        "no_target": "\u672a\u8bbe\u76ee\u6807",
        "readings": "\u5173\u952e\u8bfb\u6570", "total": "{s}\u5408\u8ba1", "average": "{s}\u5747\u503c", "peak": "\u6700\u9ad8 \u00b7 {c}",
        "lowest": "\u6700\u4f4e \u00b7 {c}", "gap_vs": "\u8f83{s}\u5dee\u989d", "insights": "\u56fe\u8868\u89e3\u8bfb",
        "owner": "\u8d1f\u8d23\u4eba", "action": "\u5e94\u5bf9\u63aa\u65bd", "due": "\u5b8c\u6210\u65f6\u9650",
        "sev_high": "\u9ad8", "sev_medium": "\u4e2d", "sev_low": "\u4f4e",
        "next_targets": "{p}\u76ee\u6807", "next_default": "\u4e0b\u671f", "vs_actual": "\u8f83\u672c\u671f\u5b9e\u9645 {v}",
        "ledger_note": "\u5dee\u989d = \u5b9e\u9645 \u2212 \u76ee\u6807\uff1b\u5b8c\u6210\u7387 = \u5b9e\u9645 \u00f7 \u76ee\u6807\uff08\u8d8a\u4f4e\u8d8a\u597d\u7684\u6307\u6807\u4e3a \u76ee\u6807 \u00f7 \u5b9e\u9645\uff09\u3002"
                       "\u6240\u6709\u6d3e\u751f\u6570\u5b57\u5747\u7531\u7b80\u62a5\u6570\u636e\u8ba1\u7b97\u5f97\u51fa\u3002",
        "lower_better": "\u8d8a\u4f4e\u8d8a\u597d", "thanks": "\u8c22\u8c22", "next_review": "\u4e0b\u6b21\u6c47\u62a5", "contact": "\u8054\u7cfb\u65b9\u5f0f",
        "sep": " \u00b7 ",
    },
    "ja": {
        "kicker": "\u696d\u52d9\u5831\u544a", "presented_by": "\u5831\u544a\u8005", "report_date": "\u5831\u544a\u65e5",
        "audience": "\u5831\u544a\u5148", "period": "\u5bfe\u8c61\u671f\u9593",
        "sec_summary": "\u30a8\u30b0\u30bc\u30af\u30c6\u30a3\u30d6\u30b5\u30de\u30ea\u30fc", "sec_kpis": "KPI \u30b9\u30b3\u30a2\u30ab\u30fc\u30c9", "sec_trend": "推移", "sec_compare": "比較",
        "sec_ledger": "\u6307\u6a19\u4e00\u89a7", "sec_highlights": "\u30cf\u30a4\u30e9\u30a4\u30c8", "sec_issues": "\u8ab2\u984c\u3068\u30ea\u30b9\u30af",
        "sec_plan": "\u6b21\u306e\u30b9\u30c6\u30c3\u30d7", "sec_asks": "\u3054\u5224\u65ad\u3044\u305f\u3060\u304d\u305f\u3044\u4e8b\u9805",
        "t_summary": "\u4eca\u671f\u306e\u7740\u5730\u70b9", "t_kpis": "\u4e3b\u8981\u6307\u6a19\u3068\u76ee\u6a19\u306e\u5bfe\u6bd4",
        "t_ledger": "\u5168\u6307\u6a19\u3092\u6570\u5b57\u3067\u78ba\u8a8d", "t_highlights": "\u3046\u307e\u304f\u3044\u3063\u305f\u3053\u3068",
        "t_issues": "\u5bfe\u5fdc\u304c\u5fc5\u8981\u306a\u3053\u3068", "t_plan": "\u4eca\u5f8c\u306e\u4e88\u5b9a", "t_asks": "\u627f\u8a8d\u3092\u304a\u9858\u3044\u3057\u305f\u3044\u3053\u3068",
        "metric": "\u6307\u6a19", "actual": "\u5b9f\u7e3e", "target": "\u76ee\u6a19", "variance": "\u5dee\u7570",
        "attainment": "\u9054\u6210\u7387", "previous": "\u524d\u671f", "change": "\u524d\u671f\u6bd4",
        "of_target": "\u9054\u6210\u7387 {v}", "vs_target": "\u76ee\u6a19\u6bd4 {v}", "vs_prev": "{p}\u6bd4 {v}",
        "prev_default": "\u524d\u671f", "pts": "pt", "forecast": "\u898b\u8fbc\u307f", "estimate": "\u63a8\u8a08",
        "no_target": "\u76ee\u6a19\u672a\u8a2d\u5b9a",
        "readings": "\u4e3b\u306a\u8aad\u307f\u53d6\u308a", "total": "{s} \u5408\u8a08", "average": "{s} \u5e73\u5747", "peak": "\u6700\u5927 \u00b7 {c}",
        "lowest": "\u6700\u5c0f \u00b7 {c}", "gap_vs": "{s}\u3068\u306e\u5dee", "insights": "\u30b0\u30e9\u30d5\u306e\u8aad\u307f\u65b9",
        "owner": "\u62c5\u5f53", "action": "\u5bfe\u5fdc\u7b56", "due": "\u671f\u9650",
        "sev_high": "\u9ad8", "sev_medium": "\u4e2d", "sev_low": "\u4f4e",
        "next_targets": "{p}\u306e\u76ee\u6a19", "next_default": "\u6765\u671f", "vs_actual": "\u4eca\u671f\u5b9f\u7e3e\u6bd4 {v}",
        "ledger_note": "\u5dee\u7570 = \u5b9f\u7e3e \u2212 \u76ee\u6a19\u3002\u9054\u6210\u7387 = \u5b9f\u7e3e \u00f7 \u76ee\u6a19\uff08\u4f4e\u3044\u307b\u3069\u826f\u3044\u6307\u6a19\u306f \u76ee\u6a19 \u00f7 \u5b9f\u7e3e\uff09\u3002"
                       "\u6d3e\u751f\u5024\u306f\u3059\u3079\u3066\u30d6\u30ea\u30fc\u30d5\u306e\u6570\u5024\u304b\u3089\u8a08\u7b97\u3057\u3066\u3044\u307e\u3059\u3002",
        "lower_better": "\u4f4e\u3044\u307b\u3069\u826f\u3044", "thanks": "\u3042\u308a\u304c\u3068\u3046\u3054\u3056\u3044\u307e\u3057\u305f", "next_review": "\u6b21\u56de\u5831\u544a", "contact": "\u9023\u7d61\u5148",
        "sep": " \u00b7 ",
    },
    "ko": {
        "kicker": "\uc5c5\ubb34 \ubcf4\uace0", "presented_by": "\ubcf4\uace0\uc790", "report_date": "\ubcf4\uace0\uc77c",
        "audience": "\ubcf4\uace0 \ub300\uc0c1", "period": "\ubcf4\uace0 \uae30\uac04",
        "sec_summary": "\ud575\uc2ec \uc694\uc57d", "sec_kpis": "KPI \uc2a4\ucf54\uc5b4\uce74\ub4dc", "sec_trend": "추이", "sec_compare": "비교",
        "sec_ledger": "\uc9c0\ud45c \uc0c1\uc138", "sec_highlights": "\uc8fc\uc694 \uc131\uacfc", "sec_issues": "\uc774\uc288\uc640 \ub9ac\uc2a4\ud06c",
        "sec_plan": "\ub2e4\uc74c \ub2e8\uacc4", "sec_asks": "\uc694\uccad \ub4dc\ub9ac\ub294 \uacb0\uc815",
        "t_summary": "\uc774\ubc88 \uae30\uac04 \uacb0\uacfc", "t_kpis": "\ubaa9\ud45c \ub300\ube44 \ud575\uc2ec \uc9c0\ud45c",
        "t_ledger": "\ubaa8\ub4e0 \uc9c0\ud45c\ub97c \uc22b\uc790\ub85c \ud655\uc778", "t_highlights": "\uc798\ub41c \uc810",
        "t_issues": "\uc8fc\uc758\uac00 \ud544\uc694\ud55c \uc810", "t_plan": "\uc55e\uc73c\ub85c\uc758 \uc77c\uc815", "t_asks": "\uc2b9\uc778\uc774 \ud544\uc694\ud55c \uc0ac\ud56d",
        "metric": "\uc9c0\ud45c", "actual": "\uc2e4\uc801", "target": "\ubaa9\ud45c", "variance": "\ucc28\uc774",
        "attainment": "\ub2ec\uc131\ub960", "previous": "\uc804\uae30", "change": "\uc804\uae30 \ub300\ube44",
        "of_target": "\ub2ec\uc131\ub960 {v}", "vs_target": "\ubaa9\ud45c \ub300\ube44 {v}", "vs_prev": "{p} \ub300\ube44 {v}",
        "prev_default": "\uc804\uae30", "pts": "%p", "forecast": "\uc804\ub9dd", "estimate": "\ucd94\uc815",
        "no_target": "\ubaa9\ud45c \ubbf8\uc124\uc815",
        "readings": "\ud575\uc2ec \uc218\uce58", "total": "{s} \ud569\uacc4", "average": "{s} \ud3c9\uade0", "peak": "\ucd5c\uace0 \u00b7 {c}",
        "lowest": "\ucd5c\uc800 \u00b7 {c}", "gap_vs": "{s} \ub300\ube44 \ucc28\uc774", "insights": "\ucc28\ud2b8 \ud574\uc11d",
        "owner": "\ub2f4\ub2f9", "action": "\ub300\uc751 \ubc29\uc548", "due": "\uae30\ud55c",
        "sev_high": "\ub192\uc74c", "sev_medium": "\ubcf4\ud1b5", "sev_low": "\ub0ae\uc74c",
        "next_targets": "{p} \ubaa9\ud45c", "next_default": "\ub2e4\uc74c \uae30\uac04", "vs_actual": "\uc774\ubc88 \uc2e4\uc801 \ub300\ube44 {v}",
        "ledger_note": "\ucc28\uc774 = \uc2e4\uc801 \u2212 \ubaa9\ud45c. \ub2ec\uc131\ub960 = \uc2e4\uc801 \u00f7 \ubaa9\ud45c(\ub0ae\uc744\uc218\ub85d \uc88b\uc740 \uc9c0\ud45c\ub294 \ubaa9\ud45c \u00f7 \uc2e4\uc801). "
                       "\ubaa8\ub4e0 \ud30c\uc0dd \uc218\uce58\ub294 \ube0c\ub9ac\ud504\uc758 \uc22b\uc790\ub85c \uacc4\uc0b0\ud588\uc2b5\ub2c8\ub2e4.",
        "lower_better": "\ub0ae\uc744\uc218\ub85d \uc88b\uc74c", "thanks": "\uac10\uc0ac\ud569\ub2c8\ub2e4", "next_review": "\ub2e4\uc74c \ubcf4\uace0", "contact": "\uc5f0\ub77d\ucc98",
        "sep": " \u00b7 ",
    },
}

ERRORS = {
    "BRIEF_NOT_OBJECT": {
        "en": "The brief must be a JSON object.",
        "zh": "\u7b80\u62a5\u5fc5\u987b\u662f\u4e00\u4e2a JSON \u5bf9\u8c61\u3002",
        "ja": "\u30d6\u30ea\u30fc\u30d5\u306f JSON \u30aa\u30d6\u30b8\u30a7\u30af\u30c8\u3067\u3042\u308b\u5fc5\u8981\u304c\u3042\u308a\u307e\u3059\u3002",
        "ko": "\ube0c\ub9ac\ud504\ub294 JSON \uac1d\uccb4\uc5ec\uc57c \ud569\ub2c8\ub2e4.",
    },
    "MISSING_FIELD": {
        "en": "{field} is required.",
        "zh": "\u7f3a\u5c11\u5fc5\u586b\u9879 {field}\u3002",
        "ja": "{field} \u306f\u5fc5\u9808\u3067\u3059\u3002",
        "ko": "{field} \ud56d\ubaa9\uc774 \ud544\uc694\ud569\ub2c8\ub2e4.",
    },
    "INVALID_OPTION": {
        "en": "{field} must be one of: {allowed}.",
        "zh": "{field} \u53ea\u80fd\u53d6\uff1a{allowed}\u3002",
        "ja": "{field} \u306f\u6b21\u306e\u3044\u305a\u308c\u304b\u306b\u3057\u3066\u304f\u3060\u3055\u3044\uff1a{allowed}\u3002",
        "ko": "{field} \uac12\uc740 \ub2e4\uc74c \uc911 \ud558\ub098\uc5ec\uc57c \ud569\ub2c8\ub2e4: {allowed}.",
    },
    "INVALID_NUMBER": {
        "en": "{field} must be a plain number such as 1234.5 (got \"{got}\").",
        "zh": "{field} \u5fc5\u987b\u662f\u7eaf\u6570\u5b57\uff0c\u4f8b\u5982 1234.5\uff08\u5f53\u524d\u4e3a\u201c{got}\u201d\uff09\u3002",
        "ja": "{field} \u306f 1234.5 \u306e\u3088\u3046\u306a\u6570\u5024\u3067\u5165\u529b\u3057\u3066\u304f\u3060\u3055\u3044\uff08\u73fe\u5728\u306e\u5024\uff1a\u300c{got}\u300d\uff09\u3002",
        "ko": "{field} \ud56d\ubaa9\uc740 1234.5 \uac19\uc740 \uc22b\uc790\uc5ec\uc57c \ud569\ub2c8\ub2e4(\ud604\uc7ac \uac12: \"{got}\").",
    },
    "ITEM_COUNT": {
        "en": "{field} needs {lo} to {hi} items (got {n}).",
        "zh": "{field} \u9700\u8981 {lo}\u2013{hi} \u9879\uff08\u5f53\u524d {n} \u9879\uff09\u3002",
        "ja": "{field} \u306f {lo}\u301c{hi} \u4ef6\u3067\u6307\u5b9a\u3057\u3066\u304f\u3060\u3055\u3044\uff08\u73fe\u5728 {n} \u4ef6\uff09\u3002",
        "ko": "{field} \ud56d\ubaa9\uc740 {lo}~{hi}\uac1c\uac00 \ud544\uc694\ud569\ub2c8\ub2e4(\ud604\uc7ac {n}\uac1c).",
    },
    "NUMBER_MISMATCH": {
        "en": "{field} states {stated}, but the figures in the brief give {computed}. Correct the brief; "
              "the deck does not show a figure that disagrees with its own data.",
        "zh": "{field} \u586b\u5199\u7684\u662f {stated}\uff0c\u4f46\u6309\u7b80\u62a5\u6570\u636e\u8ba1\u7b97\u5e94\u4e3a {computed}\u3002\u8bf7\u6539\u6b63\u7b80\u62a5\uff1b"
              "\u6c47\u62a5\u4e0d\u4f1a\u5c55\u793a\u4e0e\u81ea\u8eab\u6570\u636e\u77db\u76fe\u7684\u6570\u5b57\u3002",
        "ja": "{field} \u306f {stated} \u3068\u306a\u3063\u3066\u3044\u307e\u3059\u304c\u3001\u30d6\u30ea\u30fc\u30d5\u306e\u6570\u5024\u304b\u3089\u8a08\u7b97\u3059\u308b\u3068 {computed} \u3067\u3059\u3002"
              "\u30d6\u30ea\u30fc\u30d5\u3092\u4fee\u6b63\u3057\u3066\u304f\u3060\u3055\u3044\u3002\u30c7\u30fc\u30bf\u3068\u77db\u76fe\u3059\u308b\u6570\u5b57\u306f\u63b2\u8f09\u3057\u307e\u305b\u3093\u3002",
        "ko": "{field} \uac12\uc740 {stated}\uc774\uc9c0\ub9cc \ube0c\ub9ac\ud504 \uc218\uce58\ub85c \uacc4\uc0b0\ud558\uba74 {computed}\uc785\ub2c8\ub2e4. "
              "\ube0c\ub9ac\ud504\ub97c \uc218\uc815\ud574 \uc8fc\uc138\uc694. \ub370\uc774\ud130\uc640 \ub9de\uc9c0 \uc54a\ub294 \uc22b\uc790\ub294 \uc2e3\uc9c0 \uc54a\uc2b5\ub2c8\ub2e4.",
    },
    "SERIES_LENGTH": {
        "en": "{field} has {n} values for {m} categories.",
        "zh": "{field} \u6709 {n} \u4e2a\u6570\u503c\uff0c\u4f46\u7c7b\u522b\u6709 {m} \u4e2a\u3002",
        "ja": "{field} \u306e\u5024\u306f {n} \u500b\u3067\u3059\u304c\u3001\u30ab\u30c6\u30b4\u30ea\u306f {m} \u500b\u3067\u3059\u3002",
        "ko": "{field} \uac12\uc740 {n}\uac1c\uc778\ub370 \ubc94\uc8fc\ub294 {m}\uac1c\uc785\ub2c8\ub2e4.",
    },
    "UNSOURCED_NUMBER": {
        "en": "{field} cites {token}, which is not in the KPI or chart data and cannot be derived from it. "
              "Correct the figure, or declare it under facts with its source.",
        "zh": "{field} \u5f15\u7528\u4e86 {token}\uff0c\u4f46\u5b83\u4e0d\u5728\u6307\u6807\u6216\u56fe\u8868\u6570\u636e\u4e2d\uff0c\u4e5f\u65e0\u6cd5\u7531\u5176\u63a8\u7b97\u3002"
              "\u8bf7\u6539\u6b63\u8be5\u6570\u5b57\uff0c\u6216\u5728 facts \u4e2d\u767b\u8bb0\u5e76\u6ce8\u660e\u51fa\u5904\u3002",
        "ja": "{field} \u306b\u3042\u308b {token} \u306f KPI \u3084\u30b0\u30e9\u30d5\u306e\u30c7\u30fc\u30bf\u306b\u306a\u304f\u3001\u305d\u3053\u304b\u3089\u5c0e\u304f\u3053\u3068\u3082\u3067\u304d\u307e\u305b\u3093\u3002"
              "\u6570\u5b57\u3092\u4fee\u6b63\u3059\u308b\u304b\u3001facts \u306b\u51fa\u5178\u3068\u3068\u3082\u306b\u767b\u9332\u3057\u3066\u304f\u3060\u3055\u3044\u3002",
        "ko": "{field}\uc5d0 \uc778\uc6a9\ub41c {token}\uc740(\ub294) KPI\ub098 \ucc28\ud2b8 \ub370\uc774\ud130\uc5d0 \uc5c6\uace0 \uacc4\uc0b0\uc73c\ub85c\ub3c4 \ub098\uc624\uc9c0 \uc54a\uc2b5\ub2c8\ub2e4. "
              "\uc22b\uc790\ub97c \uace0\uce58\uac70\ub098 facts\uc5d0 \ucd9c\ucc98\uc640 \ud568\uaed8 \ub4f1\ub85d\ud574 \uc8fc\uc138\uc694.",
    },
    "FACT_NO_SOURCE": {
        "en": "{field} needs a source so the figure can be traced.",
        "zh": "{field} \u9700\u8981\u586b\u5199\u51fa\u5904\uff0c\u4ee5\u4fbf\u8ffd\u6eaf\u8be5\u6570\u5b57\u3002",
        "ja": "{field} \u306b\u306f\u51fa\u5178\u304c\u5fc5\u8981\u3067\u3059\u3002",
        "ko": "{field} \ud56d\ubaa9\uc5d0\ub294 \ucd9c\ucc98\uac00 \ud544\uc694\ud569\ub2c8\ub2e4.",
    },
    "DATE_INVALID": {
        "en": "{field} must be a real date written as YYYY-MM-DD (got \"{got}\").",
        "zh": "{field} \u5fc5\u987b\u662f\u771f\u5b9e\u65e5\u671f\uff0c\u683c\u5f0f YYYY-MM-DD\uff08\u5f53\u524d\u4e3a\u201c{got}\u201d\uff09\u3002",
        "ja": "{field} \u306f YYYY-MM-DD \u5f62\u5f0f\u306e\u5b9f\u5728\u3059\u308b\u65e5\u4ed8\u306b\u3057\u3066\u304f\u3060\u3055\u3044\uff08\u73fe\u5728\u306e\u5024\uff1a\u300c{got}\u300d\uff09\u3002",
        "ko": "{field} \ud56d\ubaa9\uc740 YYYY-MM-DD \ud615\uc2dd\uc758 \uc2e4\uc81c \ub0a0\uc9dc\uc5ec\uc57c \ud569\ub2c8\ub2e4(\ud604\uc7ac \uac12: \"{got}\").",
    },
    "DATE_ORDER": {
        "en": "{field}: {a} must not be later than {b}.",
        "zh": "{field}\uff1a{a} \u4e0d\u80fd\u665a\u4e8e {b}\u3002",
        "ja": "{field}\uff1a{a} \u306f {b} \u3088\u308a\u5f8c\u306b\u3067\u304d\u307e\u305b\u3093\u3002",
        "ko": "{field}: {a}\uc740(\ub294) {b}\ubcf4\ub2e4 \ub2a6\uc744 \uc218 \uc5c6\uc2b5\ub2c8\ub2e4.",
    },
    "REPORT_BEFORE_PERIOD_END": {
        "en": "report_date {a} is before period_end {b}, so the period is not finished. Mark the affected KPIs "
              "with basis \"forecast\" or correct the dates.",
        "zh": "\u6c47\u62a5\u65e5\u671f {a} \u65e9\u4e8e\u5468\u671f\u7ed3\u675f\u65e5 {b}\uff0c\u672c\u671f\u5c1a\u672a\u7ed3\u675f\u3002\u8bf7\u628a\u76f8\u5173\u6307\u6807\u7684 basis \u6807\u4e3a "
              "\"forecast\"\uff0c\u6216\u6539\u6b63\u65e5\u671f\u3002",
        "ja": "\u5831\u544a\u65e5 {a} \u304c\u671f\u9593\u7d42\u4e86\u65e5 {b} \u3088\u308a\u524d\u3067\u3059\u3002\u8a72\u5f53 KPI \u306e basis \u3092 \"forecast\" \u306b\u3059\u308b\u304b\u3001"
              "\u65e5\u4ed8\u3092\u4fee\u6b63\u3057\u3066\u304f\u3060\u3055\u3044\u3002",
        "ko": "\ubcf4\uace0\uc77c {a}\uc774(\uac00) \uae30\uac04 \uc885\ub8cc\uc77c {b}\ubcf4\ub2e4 \ube60\ub985\ub2c8\ub2e4. \ud574\ub2f9 KPI\uc758 basis\ub97c \"forecast\"\ub85c "
              "\ud45c\uc2dc\ud558\uac70\ub098 \ub0a0\uc9dc\ub97c \uc218\uc815\ud574 \uc8fc\uc138\uc694.",
    },
    "TEXT_TOO_LONG": {
        "en": "{field} is too long for its slide area (about {limit} characters fit). Shorten it.",
        "zh": "{field} \u8d85\u51fa\u7248\u9762\u53ef\u5bb9\u7eb3\u7684\u957f\u5ea6\uff08\u7ea6 {limit} \u5b57\uff09\u3002\u8bf7\u7cbe\u7b80\u3002",
        "ja": "{field} \u304c\u30b9\u30e9\u30a4\u30c9\u306e\u67a0\u306b\u53ce\u307e\u308a\u307e\u305b\u3093\uff08\u76ee\u5b89\uff1a\u7d04 {limit} \u6587\u5b57\uff09\u3002\u77ed\u304f\u3057\u3066\u304f\u3060\u3055\u3044\u3002",
        "ko": "{field} \ub0b4\uc6a9\uc774 \uc2ac\ub77c\uc774\ub4dc \uc601\uc5ed\ubcf4\ub2e4 \uae41\ub2c8\ub2e4(\uc57d {limit}\uc790 \uac00\ub2a5). \uc904\uc5ec \uc8fc\uc138\uc694.",
    },
    "UNSAFE_TEXT": {
        "en": "{field} contains markup or script-like text. Use plain text.",
        "zh": "{field} \u542b\u6709\u6807\u8bb0\u6216\u811a\u672c\u6837\u5f0f\u7684\u6587\u672c\uff0c\u8bf7\u6539\u7528\u7eaf\u6587\u672c\u3002",
        "ja": "{field} \u306b\u30de\u30fc\u30af\u30a2\u30c3\u30d7\u3084\u30b9\u30af\u30ea\u30d7\u30c8\u72b6\u306e\u6587\u5b57\u5217\u304c\u542b\u307e\u308c\u3066\u3044\u307e\u3059\u3002\u30d7\u30ec\u30fc\u30f3\u30c6\u30ad\u30b9\u30c8\u306b\u3057\u3066\u304f\u3060\u3055\u3044\u3002",
        "ko": "{field}\uc5d0 \ub9c8\ud06c\uc5c5 \ub610\ub294 \uc2a4\ud06c\ub9bd\ud2b8 \ud615\ud0dc\uc758 \ud14d\uc2a4\ud2b8\uac00 \uc788\uc2b5\ub2c8\ub2e4. \uc77c\ubc18 \ud14d\uc2a4\ud2b8\ub85c \ubc14\uafd4 \uc8fc\uc138\uc694.",
    },
}

BLOCK_HINT = {
    "en": "No deck was produced. Fix the brief and run again with the same task id.",
    "zh": "\u672a\u751f\u6210\u4efb\u4f55\u6587\u4ef6\u3002\u8bf7\u6539\u6b63\u7b80\u62a5\u540e\u7528\u540c\u4e00\u4efb\u52a1\u53f7\u91cd\u65b0\u8fd0\u884c\u3002",
    "ja": "\u30d5\u30a1\u30a4\u30eb\u306f\u751f\u6210\u3055\u308c\u3066\u3044\u307e\u305b\u3093\u3002\u30d6\u30ea\u30fc\u30d5\u3092\u4fee\u6b63\u3057\u3001\u540c\u3058\u30bf\u30b9\u30af ID \u3067\u518d\u5b9f\u884c\u3057\u3066\u304f\u3060\u3055\u3044\u3002",
    "ko": "\ud30c\uc77c\uc774 \uc0dd\uc131\ub418\uc9c0 \uc54a\uc558\uc2b5\ub2c8\ub2e4. \ube0c\ub9ac\ud504\ub97c \uc218\uc815\ud55c \ub4a4 \uac19\uc740 \uc791\uc5c5 ID\ub85c \ub2e4\uc2dc \uc2e4\ud589\ud574 \uc8fc\uc138\uc694.",
}

_MONTHS_EN = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def label(lang: str, key: str, **kw) -> str:
    text = LABELS[lang].get(key) or LABELS["en"][key]
    return text.format(**kw) if kw else text


def message(lang: str, code: str, **kw) -> str:
    table = ERRORS[code]
    return (table.get(lang) or table["en"]).format(**kw)


def fmt_date(lang: str, ymd: tuple) -> str:
    y, m, d = ymd
    if lang == "en":
        return f"{d} {_MONTHS_EN[m - 1]} {y}"
    if lang == "ko":
        return f"{y}\ub144 {m}\uc6d4 {d}\uc77c"
    return f"{y}\u5e74{m}\u6708{d}\u65e5"


def upper(lang: str, text: str) -> str:
    """Small-cap style labels: upper-case for Latin scripts, unchanged for CJK."""
    return text.upper() if lang == "en" else text


NOTES = {
    "en": {
        "cover": "Open with the scope: {title} for {org}, covering {period}.{who} State up front that every figure "
                 "comes from the reporting data and that variances and attainment are calculated, not estimated.",
        "who": " Presented by {p}.",
        "summary": "Lead with the one-line conclusion: {headline} Then walk through the takeaways in order: {points}",
        "kpis": "Go through the scorecard left to right. {lines}",
        "kpi_line": "{label}: {actual} against a target of {target}, {att} attainment{chg}.",
        "kpi_line_nt": "{label}: {actual}{chg}.",
        "kpi_chg": ", {v} versus {p}",
        "chart": "{title}. {stats} {insights}",
        "stat_total": "{s} totals {v}.", "stat_avg": "{s} averages {v}.", "stat_peak": "The peak is {c} at {v}.",
        "stat_gap": "That is {v} against {s}.",
        "ledger": "Use this page when someone asks for the exact figure. It lists all {n} KPIs with actual, target, "
                  "variance, attainment and change; {on} of {n} are on or ahead of target.",
        "highlights": "Three things worked this period. {points}",
        "issues": "Be direct about what is behind plan. {points}",
        "issue_line": "{title} ({sev}): owner {owner}, action {action}{due}.",
        "issue_due": ", due {d}",
        "plan": "Close the loop with dated commitments. {points}{targets}",
        "plan_targets": " Targets for {p}: {t}.",
        "asks": "Finish by asking for the decisions. {points}",
        "closing": "{msg}",
    },
    "zh": {
        "cover": "\u5f00\u573a\u5148\u8bf4\u660e\u8303\u56f4\uff1a{org}\u300a{title}\u300b\uff0c\u6c47\u62a5\u5468\u671f\u4e3a{period}\u3002{who}"
                 "\u5148\u4ea4\u4ee3\u6240\u6709\u6570\u5b57\u5747\u6765\u81ea\u6c47\u62a5\u6570\u636e\uff0c\u5dee\u989d\u548c\u5b8c\u6210\u7387\u7531\u8ba1\u7b97\u5f97\u51fa\uff0c\u6ca1\u6709\u4f30\u7b97\u3002",
        "who": "\u6c47\u62a5\u4eba\uff1a{p}\u3002",
        "summary": "\u5148\u8bb2\u4e00\u53e5\u8bdd\u7ed3\u8bba\uff1a{headline} \u968f\u540e\u6309\u987a\u5e8f\u8bb2\u8981\u70b9\uff1a{points}",
        "kpis": "\u4ece\u5de6\u5230\u53f3\u9010\u4e2a\u8bb2\u6307\u6807\u3002{lines}",
        "kpi_line": "{label}\uff1a\u5b9e\u9645 {actual}\uff0c\u76ee\u6807 {target}\uff0c\u5b8c\u6210\u7387 {att}{chg}\u3002",
        "kpi_line_nt": "{label}\uff1a\u5b9e\u9645 {actual}{chg}\u3002",
        "kpi_chg": "\uff0c\u8f83{p} {v}",
        "chart": "{title}\u3002{stats}{insights}",
        "stat_total": "{s}\u5408\u8ba1 {v}\u3002", "stat_avg": "{s}\u5747\u503c {v}\u3002", "stat_peak": "\u6700\u9ad8\u70b9\u5728{c}\uff0c\u4e3a {v}\u3002",
        "stat_gap": "\u8f83{s}\u5dee\u989d {v}\u3002",
        "ledger": "\u6709\u4eba\u95ee\u5230\u5177\u4f53\u6570\u5b57\u65f6\u7528\u8fd9\u4e00\u9875\u3002\u8fd9\u91cc\u5217\u51fa\u5168\u90e8 {n} \u9879\u6307\u6807\u7684\u5b9e\u9645\u3001\u76ee\u6807\u3001\u5dee\u989d\u3001\u5b8c\u6210\u7387\u548c\u73af\u6bd4\uff0c"
                  "\u5176\u4e2d {on} \u9879\u8fbe\u5230\u6216\u8d85\u8fc7\u76ee\u6807\u3002",
        "highlights": "\u672c\u671f\u6709\u51e0\u4ef6\u4e8b\u505a\u5f97\u4e0d\u9519\u3002{points}",
        "issues": "\u843d\u540e\u4e8e\u8ba1\u5212\u7684\u5730\u65b9\u8981\u76f4\u8bf4\u3002{points}",
        "issue_line": "{title}\uff08{sev}\uff09\uff1a\u8d1f\u8d23\u4eba {owner}\uff0c\u63aa\u65bd\uff1a{action}{due}\u3002",
        "issue_due": "\uff0c\u5b8c\u6210\u65f6\u9650 {d}",
        "plan": "\u7528\u5e26\u65e5\u671f\u7684\u627f\u8bfa\u6536\u5c3e\u3002{points}{targets}",
        "plan_targets": "{p}\u76ee\u6807\uff1a{t}\u3002",
        "asks": "\u6700\u540e\u8bf7\u5927\u5bb6\u786e\u8ba4\u51b3\u7b56\u4e8b\u9879\u3002{points}",
        "closing": "{msg}",
    },
    "ja": {
        "cover": "\u307e\u305a\u5bfe\u8c61\u7bc4\u56f2\u3092\u4f1d\u3048\u307e\u3059\u3002{org}\u306e\u300c{title}\u300d\u3001\u5bfe\u8c61\u671f\u9593\u306f{period}\u3067\u3059\u3002{who}"
                 "\u6570\u5b57\u306f\u3059\u3079\u3066\u5831\u544a\u30c7\u30fc\u30bf\u306b\u57fa\u3065\u304d\u3001\u5dee\u7570\u3068\u9054\u6210\u7387\u306f\u8a08\u7b97\u5024\u3067\u3042\u308b\u3053\u3068\u3092\u6700\u521d\u306b\u8ff0\u3079\u307e\u3059\u3002",
        "who": "\u5831\u544a\u8005\u306f{p}\u3067\u3059\u3002",
        "summary": "\u7d50\u8ad6\u3092\u4e00\u6587\u3067\u4f1d\u3048\u307e\u3059\u3002{headline} \u7d9a\u3051\u3066\u8981\u70b9\u3092\u9806\u306b\u8aac\u660e\u3057\u307e\u3059\u3002{points}",
        "kpis": "\u30b9\u30b3\u30a2\u30ab\u30fc\u30c9\u3092\u5de6\u304b\u3089\u9806\u306b\u8aac\u660e\u3057\u307e\u3059\u3002{lines}",
        "kpi_line": "{label}\uff1a\u5b9f\u7e3e {actual}\u3001\u76ee\u6a19 {target}\u3001\u9054\u6210\u7387 {att}{chg}\u3002",
        "kpi_line_nt": "{label}\uff1a\u5b9f\u7e3e {actual}{chg}\u3002",
        "kpi_chg": "\u3001{p}\u6bd4 {v}",
        "chart": "{title}\u3002{stats}{insights}",
        "stat_total": "{s}\u306e\u5408\u8a08\u306f {v} \u3067\u3059\u3002", "stat_avg": "{s}\u306e\u5e73\u5747\u306f {v} \u3067\u3059\u3002",
        "stat_peak": "\u6700\u5927\u306f{c}\u306e {v} \u3067\u3059\u3002", "stat_gap": "{s}\u3068\u306e\u5dee\u306f {v} \u3067\u3059\u3002",
        "ledger": "\u6b63\u78ba\u306a\u6570\u5b57\u3092\u554f\u308f\u308c\u305f\u3068\u304d\u306b\u4f7f\u3046\u30da\u30fc\u30b8\u3067\u3059\u3002\u5168 {n} \u6307\u6a19\u306e\u5b9f\u7e3e\u30fb\u76ee\u6a19\u30fb\u5dee\u7570\u30fb\u9054\u6210\u7387\u30fb\u524d\u671f\u6bd4\u3092\u63b2\u8f09\u3057\u3001"
                  "\u3046\u3061 {on} \u6307\u6a19\u304c\u76ee\u6a19\u3092\u9054\u6210\u3057\u3066\u3044\u307e\u3059\u3002",
        "highlights": "\u4eca\u671f\u3046\u307e\u304f\u3044\u3063\u305f\u70b9\u3067\u3059\u3002{points}",
        "issues": "\u8a08\u753b\u3092\u4e0b\u56de\u3063\u3066\u3044\u308b\u70b9\u306f\u7387\u76f4\u306b\u4f1d\u3048\u307e\u3059\u3002{points}",
        "issue_line": "{title}\uff08{sev}\uff09\uff1a\u62c5\u5f53 {owner}\u3001\u5bfe\u5fdc\u7b56 {action}{due}\u3002",
        "issue_due": "\u3001\u671f\u9650 {d}",
        "plan": "\u65e5\u4ed8\u306e\u5165\u3063\u305f\u7d04\u675f\u3067\u7de0\u3081\u304f\u304f\u308a\u307e\u3059\u3002{points}{targets}",
        "plan_targets": "{p}\u306e\u76ee\u6a19\uff1a{t}\u3002",
        "asks": "\u6700\u5f8c\u306b\u3054\u5224\u65ad\u3092\u304a\u9858\u3044\u3057\u307e\u3059\u3002{points}",
        "closing": "{msg}",
    },
    "ko": {
        "cover": "\uba3c\uc800 \ubc94\uc704\ub97c \ubc1d\ud799\ub2c8\ub2e4. {org}\uc758 \u300c{title}\u300d, \ubcf4\uace0 \uae30\uac04\uc740 {period}\uc785\ub2c8\ub2e4. {who}"
                 "\ubaa8\ub4e0 \uc22b\uc790\ub294 \ubcf4\uace0 \ub370\uc774\ud130\uc5d0\uc11c \ub098\uc654\uace0 \ucc28\uc774\uc640 \ub2ec\uc131\ub960\uc740 \uacc4\uc0b0\uac12\uc784\uc744 \uba3c\uc800 \uc54c\ub9bd\ub2c8\ub2e4.",
        "who": "\ubcf4\uace0\uc790\ub294 {p}\uc785\ub2c8\ub2e4. ",
        "summary": "\ud55c \ubb38\uc7a5 \uacb0\ub860\ubd80\ud130 \ub9d0\ud569\ub2c8\ub2e4. {headline} \uc774\uc5b4\uc11c \uc694\uc810\uc744 \uc21c\uc11c\ub300\ub85c \uc124\uba85\ud569\ub2c8\ub2e4. {points}",
        "kpis": "\uc2a4\ucf54\uc5b4\uce74\ub4dc\ub97c \uc67c\ucabd\ubd80\ud130 \uc124\uba85\ud569\ub2c8\ub2e4. {lines}",
        "kpi_line": "{label}: \uc2e4\uc801 {actual}, \ubaa9\ud45c {target}, \ub2ec\uc131\ub960 {att}{chg}.",
        "kpi_line_nt": "{label}: \uc2e4\uc801 {actual}{chg}.",
        "kpi_chg": ", {p} \ub300\ube44 {v}",
        "chart": "{title}. {stats}{insights}",
        "stat_total": "{s} \ud569\uacc4\ub294 {v}\uc785\ub2c8\ub2e4. ", "stat_avg": "{s} \ud3c9\uade0\uc740 {v}\uc785\ub2c8\ub2e4. ",
        "stat_peak": "\ucd5c\uace0\uce58\ub294 {c}\uc758 {v}\uc785\ub2c8\ub2e4. ", "stat_gap": "{s} \ub300\ube44 \ucc28\uc774\ub294 {v}\uc785\ub2c8\ub2e4. ",
        "ledger": "\uc815\ud655\ud55c \uc218\uce58\ub97c \ubb3b\ub294 \uc9c8\ubb38\uc5d0 \uc4f0\ub294 \ud398\uc774\uc9c0\uc785\ub2c8\ub2e4. \uc804\uccb4 {n}\uac1c \uc9c0\ud45c\uc758 \uc2e4\uc801, \ubaa9\ud45c, \ucc28\uc774, \ub2ec\uc131\ub960, \uc804\uae30 \ub300\ube44\ub97c \ub2f4\uc558\uace0 "
                  "\uadf8\uc911 {on}\uac1c\uac00 \ubaa9\ud45c\ub97c \ub2ec\uc131\ud588\uc2b5\ub2c8\ub2e4.",
        "highlights": "\uc774\ubc88 \uae30\uac04\uc5d0 \uc798\ub41c \uc810\uc785\ub2c8\ub2e4. {points}",
        "issues": "\uacc4\ud68d\uc5d0 \ubabb \ubbf8\uce5c \ubd80\ubd84\uc740 \uc194\uc9c1\ud558\uac8c \ub9d0\ud569\ub2c8\ub2e4. {points}",
        "issue_line": "{title}({sev}): \ub2f4\ub2f9 {owner}, \ub300\uc751 {action}{due}.",
        "issue_due": ", \uae30\ud55c {d}",
        "plan": "\ub0a0\uc9dc\uac00 \uc788\ub294 \uc57d\uc18d\uc73c\ub85c \ub9c8\ubb34\ub9ac\ud569\ub2c8\ub2e4. {points}{targets}",
        "plan_targets": " {p} \ubaa9\ud45c: {t}.",
        "asks": "\ub9c8\uc9c0\ub9c9\uc73c\ub85c \uacb0\uc815\uc744 \uc694\uccad\ud569\ub2c8\ub2e4. {points}",
        "closing": "{msg}",
    },
}


def note(lang: str, key: str, **kw) -> str:
    return NOTES[lang][key].format(**kw)
