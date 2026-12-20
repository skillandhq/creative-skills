"""Pure-function compliance audit, manual-posting copy draft, and provenance report for SOC-230.

Zero filesystem I/O, zero network, zero third-party imports.
Note: Avoid raw URL scheme literals inside assembled output strings to keep markup clean.
"""

from __future__ import annotations

from typing import Any


def build_compliance_report(normalized: dict[str, Any], contrast: dict[str, Any]) -> dict[str, Any]:
    """Produce structured privacy, provenance, anti-spam, and manual-posting compliance summary."""
    pii_flags = normalized["pii_flags"]
    spam_flags = normalized["spam_flags"]
    length_warnings = normalized["length_warnings"]

    if not pii_flags:
        privacy_status = "PASS"
    elif normalized["pii_approved"]:
        privacy_status = "APPROVED_BY_HOST"
    else:
        privacy_status = "WARN_REDACT_BEFORE_POST"

    advisories: list[str] = []
    if pii_flags and not normalized["pii_approved"]:
        advisories.append(
            f"Detected {len(pii_flags)} possible unredacted personal contact/PII item(s); "
            "mask them with nicknames or rerun with --strict-privacy after cleaning."
        )
    if spam_flags:
        advisories.append(
            f"Detected {len(spam_flags)} bulk-messaging or engagement-bait wording item(s); "
            "rewrite into calm manual-posting community copy."
        )
    advisories.extend(length_warnings)
    if normalized["lang"] in ("ja", "ko"):
        advisories.append(
            f"Delivery language is {normalized['lang']}: have a native speaker review tone and honorifics before posting."
        )

    return {
        "privacy_status": privacy_status,
        "strict_privacy": normalized["strict_privacy"],
        "pii_approved": normalized["pii_approved"],
        "pii_flag_count": len(pii_flags),
        "pii_flags": pii_flags,
        "spam_flag_count": len(spam_flags),
        "spam_flags": spam_flags,
        "attribution_clearance": normalized["attribution_clearance"],
        "metrics_sourced_count": len(normalized["metrics"]),
        "all_metrics_sourced": all(bool(m["source"]) for m in normalized["metrics"]),
        "contrast_pass": bool(contrast["all_pass"]),
        "contrast_min_ratio": contrast["min_measured"],
        "manual_publish_only": True,
        "advisories": advisories,
    }


def build_copy_markdown(normalized: dict[str, Any]) -> str:
    """Build ready-to-paste manual community announcement and share card captions (4 languages)."""
    lang = normalized["lang"]
    comm = normalized["community"]
    issue = normalized["issue"]
    quote = normalized["quote"]
    action = normalized["next_action"]
    formats_label = ", ".join(normalized["card_formats"]) if not normalized["only_long"] else "long-only"
    tags = " ".join(normalized["copy_notes"]["share_hashtags"])
    intro = normalized["copy_notes"]["group_intro"] or normalized["subtitle"]

    hl_lines = "\n".join(
        f"- [{h['channel']}] {h['title']} ({h['author']})"
        for h in normalized["highlights"]
    )
    res_lines = "\n".join(
        f"- [{r['kind']}] {r['title']} — {r['note']} ({r['shared_by']})"
        for r in normalized["resources"]
    )
    ev_lines = "\n".join(
        f"- {e['date']} {e['time']} ({issue['timezone']}) · {e['title']} · {e['host']}"
        for e in normalized["upcoming_events"]
    )
    kpi_lines = (
        "\n".join(f"- {m['label']}: {m['value']} ({m['source']})" for m in normalized["metrics"])
        if normalized["metrics"]
        else "- (No weekly KPI metrics supplied; omitted cleanly.)"
    )

    if lang == "zh":
        lines = [
            f"# 社群周报配套文案草稿（{comm['name']} · {issue['week']} / {issue['number']}）",
            "",
            "> 仅交付本地文案草稿，请由群主或管理员核对成员昵称隐私与下周日程后手动发送；严禁使用自动化群发、批量拉群或骚扰脚本。",
            "",
            "## 1. 社群主公告（微信群 / Slack / Discord / LINE / KakaoTalk）",
            "",
            f"【{comm['name']} · {issue['week']} / {issue['number']}（{issue['date_range']}）】{normalized['headline']}",
            "",
            intro,
            "",
            "本周关键数据（均有出处）：",
            kpi_lines,
            "",
            "本周精选讨论：",
            hl_lines,
            "",
            "本周成员金句：",
            f"「{quote['text']}」—— {quote['author']}" + (f"（{quote['context']}）" if quote["context"] else ""),
            "",
            f"下周活动预告（时区：{issue['timezone']}）：",
            ev_lines,
            "",
            f"下周行动：{action['title']} — {action['detail']}",
            "",
            "请手动附上完整便当格长图 `digest-long.png` 后发送。",
            "",
            f"## 2. 独立分享卡配文（已生成比例：{formats_label}）",
            "",
            "### 分享卡 01（本周金句与亮点）",
            f"「{quote['text']}」—— {quote['author']}。摘自 {comm['name']} {issue['week']} 周报精选。{tags}".strip(),
            "",
            "### 分享卡 02（核对数据与资源清单）",
            f"{comm['name']} {issue['week']} 社群精选资源整理：",
            res_lines,
            tags,
            "",
            "### 分享卡 03（下周活动与行动号召）",
            f"{comm['name']} 下周活动预告（{issue['timezone']}）：",
            ev_lines,
            f"参与方式：{action['title']}",
            tags,
            "",
            "## 3. 逐图替代文字（Alt Text）",
            "",
            f"- `digest-long.png`：{comm['name']} {issue['week']}/{issue['number']} 便当格卡片社群周报长图，包含 {len(normalized['metrics'])} 项有出处周报指标、{len(normalized['highlights'])} 条核心讨论、成员金句、{len(normalized['resources'])} 份精选资源与 {len(normalized['upcoming_events'])} 场下周活动。",
            f"- `card-01-highlight-*.png`：分享卡 01，聚焦 {quote['author']} 本周金句与精选讨论卡片。",
            f"- `card-02-resources-*.png`：分享卡 02，展示已核对周报指标与 {len(normalized['resources'])} 份社群精选资源。",
            f"- `card-03-upcoming-*.png`：分享卡 03，展示下周 {len(normalized['upcoming_events'])} 场活动排期与行动号召。",
            "",
            "## 4. 手动发送与隐私核对清单",
            "",
            "- [ ] 已确认成员昵称均已获得授权或脱敏，图片与文案中无原始手机号、邮箱或私人微信号。",
            f"- [ ] 已核对活动日期、时间与时区（{issue['timezone']}）与社群日历一致。",
            "- [ ] 由人工复核后在官方社群频道手动发布，不使用任何自动群发或批量拉人工具。",
        ]
    elif lang == "ja":
        lines = [
            f"# コミュニティ週報テキスト下書き（{comm['name']} · {issue['week']} / {issue['number']}）",
            "",
            "> 本ファイルは手動投稿用の下書きです。個人情報と日程を確認のうえ、運営者が手動で投稿してください（自動一斉送信・自動追加は厳禁）。",
            "",
            "## 1. コミュニティ全体アナウンス（LINE / Slack / Discord / WeChat / Kakao）",
            "",
            f"【{comm['name']} · {issue['week']} / {issue['number']}（{issue['date_range']}）】{normalized['headline']}",
            "",
            intro,
            "",
            "今週のトピック：",
            hl_lines,
            "",
            "今週のピックアップ発言：",
            f"「{quote['text']}」— {quote['author']}" + (f"（{quote['context']}）" if quote["context"] else ""),
            "",
            f"来週のイベント予定（タイムゾーン：{issue['timezone']}）：",
            ev_lines,
            "",
            f"来週のアクション：{action['title']} — {action['detail']}",
            "",
            "ロング画像 `digest-long.png` を手動で添付して投稿してください。",
            "",
            f"## 2. シェアカード投稿文案（サイズ：{formats_label}）",
            "",
            "### Card 01（今週の名言とハイライト）",
            f"「{quote['text']}」— {quote['author']}（{comm['name']} {issue['week']}）{tags}".strip(),
            "",
            "### Card 02（指標と厳選リソース）",
            res_lines,
            tags,
            "",
            "### Card 03（来週のイベント予告）",
            ev_lines,
            f"アクション：{action['title']} {tags}".strip(),
            "",
            "## 3. 手動投稿・プライバシー確認チェック",
            "",
            "- [ ] メンバー表記が許可済みニックネームであり、電話番号・メールアドレス等の個人情報が含まれていないこと。",
            f"- [ ] 日時およびタイムゾーン（{issue['timezone']}）が公式カレンダーと一致していること。",
            "- [ ] 日本語表現の自然さを確認したうえで手動投稿すること。",
        ]
    elif lang == "ko":
        lines = [
            f"# 커뮤니티 주간 다이제스트 배포 초안 ({comm['name']} · {issue['week']} / {issue['number']})",
            "",
            "> 수동 게시 전용 초안입니다. 회원 닉네임·개인정보·일정을 직접 확인한 뒤 공식 채널에 수동으로 올려 주세요(대량 자동 발송 및 무단 초대 금지).",
            "",
            "## 1. 채널 메인 공지 (카카오톡 / LINE / Slack / Discord)",
            "",
            f"[{comm['name']} · {issue['week']} / {issue['number']} ({issue['date_range']})] {normalized['headline']}",
            "",
            intro,
            "",
            "이번 주 핵심 토론:",
            hl_lines,
            "",
            "이주의 한마디:",
            f"\"{quote['text']}\" — {quote['author']}" + (f" ({quote['context']})" if quote["context"] else ""),
            "",
            f"다음 주 일정 ({issue['timezone']}):",
            ev_lines,
            "",
            f"다음 주 액션: {action['title']} — {action['detail']}",
            "",
            "`digest-long.png` 이미지를 수동으로 첨부해 게시하세요.",
            "",
            f"## 2. 단독 공유 카드 문구 (포맷: {formats_label})",
            "",
            "### 카드 01 (이주의 한마디 & 하이라이트)",
            f"\"{quote['text']}\" — {quote['author']} | {comm['name']} {issue['week']} {tags}".strip(),
            "",
            "### 카드 02 (검증 지표 & 추천 자료)",
            res_lines,
            tags,
            "",
            "### 카드 03 (다음 주 일정 & 참여 안내)",
            ev_lines,
            f"참여 안내: {action['title']} {tags}".strip(),
            "",
            "## 3. 수동 게시 및 개인정보 점검",
            "",
            "- [ ] 모든 회원 표기가 승인된 닉네임이며 전화번호·이메일 등 개인정보가 노출되지 않았는지 확인했습니다.",
            f"- [ ] 행사 날짜·시간·시간대({issue['timezone']})가 커뮤니티 캘린더와 일치하는지 확인했습니다.",
            "- [ ] 자동 일괄 발송 도구 없이 관리자가 직접 수동 게시합니다.",
        ]
    else:
        lines = [
            f"# Community Weekly Digest Copy Draft ({comm['name']} · {issue['week']} / {issue['number']})",
            "",
            "> Manual-posting draft only. Verify member nicknames, privacy redaction, and event times before posting manually. Never use automated group-blast, bulk-add, or spam scripts.",
            "",
            "## 1. Community Announcement (Slack / Discord / WeChat / LINE / KakaoTalk)",
            "",
            f"**{comm['name']} — {issue['week']} / {issue['number']} ({issue['date_range']})**",
            f"**{normalized['headline']}**",
            "",
            intro,
            "",
            "**Sourced Weekly Metrics:**",
            kpi_lines,
            "",
            "**Top Discussions:**",
            hl_lines,
            "",
            "**Quote of the Week:**",
            f"> \"{quote['text']}\" — {quote['author']}" + (f" ({quote['context']})" if quote["context"] else ""),
            "",
            f"**Next Week Schedule ({issue['timezone']}):**",
            ev_lines,
            "",
            f"**Next-Week Action:** {action['title']} — {action['detail']}",
            "",
            "Attach `digest-long.png` manually when publishing.",
            "",
            f"## 2. Standalone Share Card Captions (Formats: {formats_label})",
            "",
            "### Share Card 01 — Quote & Top Highlights",
            f"\"{quote['text']}\" — {quote['author']}. From {comm['name']} {issue['week']} ({issue['date_range']}). {tags}".strip(),
            "",
            "### Share Card 02 — Sourced Metrics & Curated Resources",
            f"{comm['name']} {issue['week']} curated community resources:",
            res_lines,
            tags,
            "",
            "### Share Card 03 — Next Week Events & Action",
            f"Coming up next week at {comm['name']} ({issue['timezone']}):",
            ev_lines,
            f"Action: {action['title']}",
            tags,
            "",
            "## 3. Per-Image Alt Text",
            "",
            f"- `digest-long.png`: Bento Cards weekly community digest long image for {comm['name']} ({issue['week']} / {issue['number']}, {issue['date_range']}), with {len(normalized['metrics'])} sourced metrics, {len(normalized['highlights'])} discussion tiles, quote by {quote['author']}, {len(normalized['resources'])} resources, and {len(normalized['upcoming_events'])} upcoming events.",
            f"- `card-01-highlight-*.png`: Share card 01 spotlighting the quote by {quote['author']} and top discussion tiles.",
            f"- `card-02-resources-*.png`: Share card 02 presenting sourced weekly KPI tiles and {len(normalized['resources'])} curated resources.",
            f"- `card-03-upcoming-*.png`: Share card 03 listing {len(normalized['upcoming_events'])} confirmed sessions ({issue['timezone']}) and next-week action tile.",
            "",
            "## 4. Manual Publishing & Privacy Reminder",
            "",
            "- [ ] Confirm every member name is an authorized or anonymized nickname (no raw phone numbers, emails, or private IDs).",
            f"- [ ] Confirm all session dates, times, and timezone ({issue['timezone']}) match the official community calendar.",
            "- [ ] Publish manually inside your community channels; never run automated group blasts or bulk-adding scripts.",
        ]

    return "\n".join(line for line in lines if line is not None).strip() + "\n"
