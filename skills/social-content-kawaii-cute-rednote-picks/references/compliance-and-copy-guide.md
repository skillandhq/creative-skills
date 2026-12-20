# Compliance, Advertising Law & Copy Guide

All rendered slides and copy drafts produced by this Skill are local drafts for **manual review and manual posting** in the RedNote (Xiaohongshu) app. No account login, automated posting, or fake engagement is ever performed.

## 1. Advertising Law Compliance Gate (`--ad-mode strict|warn`)

Before rendering, the core engine scans cover titles, subtitles, custom post titles, product names, reasons, suitable-for notes, and honest tips across four risk categories:

1. **Absolute Superlatives (`absolute_superlative`)**: e.g., `第一`, `全网第一`, `全网最低`, `顶级`, `极致`, `国家级`, `最高级`, `独一无二`, `平替天花板`, `天花板`, `#1 guaranteed`, `best in the world`.
2. **Unsubstantiated Efficacy / Medical Claims (`efficacy_claim`)**: e.g., `100%有效`, `根治`, `药效`, `立竿见影`, `秒杀一切`, `永久祛除`, `100% effective`, `cures`.
3. **Price Bait (`price_bait`)**: e.g., `全网最低价`, `亏本清仓`, `错过再无`, `lowest price anywhere`.
4. **Engagement Bait (`engagement_bait`)**: e.g., `不赞不是`, `强制点赞`, `刷单`, `私信领钱`.

- In `--ad-mode strict` (default), any match **hard-blocks** output and prints the exact field, matched phrase, and rewrite advice.
- In `--ad-mode warn`, slides and drafts still render while every finding and rewrite suggestion is logged in `audit-report.json` and `post-copy.md` for human revision before posting.

## 2. AI Content & Commercial Disclosures

- **AI Disclosure (`ai_generated_content: true` or `--ai-generated`)**: Adds a legible AI-assisted content badge on the cover and summary footer plus a disclosure notice at the top of `post-copy.md`. Remember to also toggle the platform's native AI content declaration when uploading.
- **Commercial Disclosure (`disclosure_type`)**: Set `gifted`, `sponsored`, `affiliate`, or `mixed` whenever any product was gifted, sponsored, or linked via commission. The badge appears on the cover, summary footer, and body header.

## 3. RedNote Title & Slide Limits

- **Title Length**: Xiaohongshu titles allow up to 20 CJK-equivalent characters (1 unit per CJK character, 0.5 per ASCII character). `post-copy.md` auto-generates 3 options verified `<= 20` units and flags custom titles that exceed 20.
- **Carousel Slide Limit**: RedNote accepts `1–18` images (`1080×1440`, 3:4). Requesting `--max-slides > 18` or exceeding 18 planned slides hard-blocks cleanly.
- **Price Integrity**: Totals, averages, ranges, and cost-per-use figures are computed strictly with Python `Decimal` from user-supplied prices. Never fabricate discounts or unverified original prices.
