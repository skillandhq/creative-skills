# Brief Schema (`brief.json`) — Kawaii Cute RedNote Product Picks

Save your product picks list as UTF-8 JSON inside your workspace. Keep local product photos inside the same workspace or brief folder (relative paths such as `photos/01-humidifier.jpg`); paths escaping the workspace are blocked by `is_relative_to`.

## Top-Level Fields

| Field | Required | Description |
|---|---|---|
| `items` | Yes | Array of 1–16 product objects (total carousel = 1 cover + items + optional summary <= 18 slides). |
| `cover_title` | Recommended | Cover display headline (defaults to a localized Top-N title if omitted). |
| `cover_subtitle` | No | Pastel ribbon subheadline under the main cover title. |
| `issue_badge` | No | Short top-left sticker tag (e.g., `百元好物测评 · 2027`). |
| `mascot_bubble` | No | Short speech line beside the original Mochi-Puff mascot on the cover. |
| `price_date` | Recommended | Date prices were recorded (`YYYY-MM-DD`), shown in the cover/summary footnote. |
| `account_name` | No | Creator handle shown in the cover footer. |
| `currency` | No | Default currency (`CNY`, `USD`, `JPY`, `KRW`, `EUR`, `GBP`). |
| `disclosure_type` | No | Commercial disclosure: `none` (default), `gifted`, `sponsored`, `affiliate`, `mixed`. |
| `ai_generated_content` | No | Boolean (`false` default). When `true`, adds platform AI-disclosure badges on slides and `post-copy.md`. |
| `save_prompt` | No | Bookmark/comment callout text on the final summary card. |
| `post_titles` | No | Up to 3 custom RedNote titles (checked against the 20 CJK-unit limit). |
| `hashtags` | No | Custom hashtag list (without `#`). |
| `options.include_summary` | No | Boolean (default `true` when >= 2 items) controlling the final comparison recap slide. |
| `options.ad_mode` | No | `strict` (default, hard-blocks prohibited ad-law superlatives) or `warn` (flags with rewrite advice). |

## Each Item Object in `items[]`

| Field | Required | Description |
|---|---|---|
| `name` | Yes | Exact product name (recommended <= 24 chars for crisp slide headers). |
| `price` | Yes | Exact numeric purchase/reference price (parsed via `Decimal`, never estimated). |
| `reason` | Yes | Authentic recommendation reason (recommended 35–110 chars). |
| `rating` | No | Integer `1`–`5` rendered as chunky kawaii hearts (default `5`). |
| `tag` | No | Short category pill (e.g., `补湿静音`, `折叠便携`). |
| `specs` | No | Up to 3 concise spec tags shown on split-layout cards. |
| `suitable_for` | No | Who benefits most from this item (shown in mint pill & summary table). |
| `tip` | No | Honest caveat or care reminder (shown in peach pill). |
| `uses_count` | No | Positive integer to compute exact Decimal cost-per-use (e.g., `180`). |
| `photo` | No | Local workspace JPG/PNG/WebP product photo. Omit for automatic kawaii SVG icon fallback. |

## Optional `--brand-profile` JSON

```json
{
  "account_name": "团子桌面日记",
  "default_mood": "strawberry-cream",
  "colors": {
    "accent": "#C93D60",
    "ink": "#3A2622",
    "secondary": "#FFE082",
    "canvas": "#FFF7EF"
  }
}
```

Any custom color below WCAG 2.1 `4.5:1` contrast (`7.0:1` for primary body ink) is automatically calibrated and recorded in `audit-report.json`.
