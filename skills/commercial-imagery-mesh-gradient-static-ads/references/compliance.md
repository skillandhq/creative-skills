# Ad-Law & Major Ad-Platform Policy Compliance

Every run writes `ad-policy-and-sizing-audit.md` covering wording rules across **Meta Ads, Google Ads, TikTok Ads and Ocean Engine (巨量引擎)** in English, Simplified Chinese, Japanese and Korean.

## 1. Blocked wording categories (halt rendering unless substantiated)

1. **Absolute superlatives & guarantees**: `best`, `#1`, `number one`, `guaranteed`, `100%`, `risk-free`, `world's first`, 「最佳」「第一」「唯一」「顶级」「零风险」「永久」「日本一」「絶対」「최고」「1위」.
2. **Exaggerated efficacy**: `miracle`, `instant cure`, `overnight results`, `zero side effects`, 「包治」「奇效」「立竿见影」「零副作用」「副作用ゼロ」「즉시 완치」.
3. **Disparaging or unverified comparisons**: `better than`, `cheaper than`, `vs.`, `beats any`, 「比……更好」「秒杀」「吊打」「碾压」「他社より」「타사보다」.
4. **False countdowns & artificial micro-urgency**: `only 5 minutes left`, `last 60 seconds`, `countdown ends in`, 「倒计时5分钟」「仅剩最后10分钟」「马上涨价」「あと5分」「5분 남음」.
5. **Misleading fake-editorial prefixes**: `Breaking:`, `News:`, 「快讯」「突发」「速報」「속보」.

To retain a genuinely substantiated claim, add an entry under `copy.<lang>.confirmed_claims`:

```json
"confirmed_claims": [
  { "term": "best", "source": "Independent Lab Report 2026-Q3, Table 2" }
]
```

## 2. Review reminders (`check` severity)

Phrases such as `free`, `limited-time`, `hurry`, 「免费」「限时」「限量」「無料」「무료」 are logged in `ad-policy-and-sizing-audit.md` so the advertiser verifies clear eligibility conditions, explicit end dates and timezones before upload.

## 3. Owned asset & portrait licensing

- `rights.product_image` must be explicitly `"owned"` or `"licensed"`.
- If `rights.has_portrait` is `true`, `rights.portrait_release` must be `"confirmed"`.
- Keep original source invoices, model releases and trademark authorizations on file. This audit is an automated pre-flight checklist and does not constitute legal advice.
