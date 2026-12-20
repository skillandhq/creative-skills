# Platform & Private-Domain Format Notes

All assets are rendered offline as crisp PNGs and delivered as local drafts for **manual host publishing only** (no automated group blasts, bulk-adding, or mass-DM tools).

| Output | Dimensions | Best Platforms | Layout Adaptation |
|---|---|---|---|
| `digest-long.png` | `1080 × auto` px | WeChat Groups, Slack, Discord, Telegram, Notion | Full 5-row asymmetric Bento digest; height measured live from rendered DOM |
| `card-01..03-3x4.png` | `1080 × 1440` px | WeChat Moments, RedNote, Instagram portrait | Full vertical Bento rhythm with generous breathing room |
| `card-01..03-1x1.png` | `1080 × 1080` px | WeChat Feed, Instagram Square, LinkedIn | Compact square Bento composition |
| `card-01..03-line-square.png` | `1040 × 1040` px | LINE Official Account Rich Message (`--channel-sizes line-square`) | Exact LINE 1040×1040 square canvas |
| `card-01..03-kakao-wide.png` | `800 × 600` px | KakaoTalk Channel Wide Card (`--channel-sizes kakao-wide`) | Landscape 2-column Bento layout with compact type scale |
| `card-01..03-kakao-hero.png` | `800 × 400` px | KakaoTalk List Hero Banner (`--channel-sizes kakao-hero`) | Sleek horizontal asymmetric 2-tile Bento split |
| `digest-overview-16x9.png` | `1600 × 900` px | Pinned channel announcement / host review sheet | Combines `digest-long.png` + 3 primary share cards with WCAG badge |

## Multilingual Notes

- **`zh` (Simplified Chinese):** Balanced line lengths and full-width punctuation spacing.
- **`en` (English):** Geometric Manrope + JetBrains Mono tabular numerals.
- **`ja` (Japanese):** `line-break: strict` Japanese kinsoku rules; have a native speaker review keigo/tone before posting.
- **`ko` (Korean):** `word-break: keep-all` prevents mid-word breaks across Kakao `800×600` / `800×400` and `1080` cards; have a native speaker review before posting.
