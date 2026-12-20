---
name: social-content-christmas-social-set
description: "圣诞节社媒套图：给活动或祝福简报，按市场一次出小红书、Instagram、X、LINE、Kakao 各尺寸的红绿雪白套图和手动发布文案，并核对日期与价格。Christmas Social Set: campaign and greeting images in every platform size."
license: Apache-2.0
compatibility: "Python 3.9+ with Pillow 9.1+; Google Chrome, Microsoft Edge or Chromium for local headless rendering; free SIL OFL fonts listed in references/fonts.md. Verified on Windows 11 with Python 3.14, Pillow 13 and Chrome."
metadata:
  pack: social-content
  version: "0.9.0"
  author: Skilland
---

# Christmas Social Set（圣诞节社媒套图）

Give one brief for a seasonal campaign (pre-order, holiday opening hours or an offer) and a seasonal greeting. Get the whole set of social images in the sizes each market uses, a caption deck for manual posting, and an audit of every date and price.

中文概要：给一份活动（预订、营业时间或优惠）和祝福的简报，按市场一次生成小红书 3:4、Instagram 4:5 与 1:1、X 16:9、LINE 1040、KakaoTalk 800 与 800×400 的成套图片，附手动发布文案和日期价格审计。图形是红绿加雪白的「包装礼盒」剪纸风：包装纸底纹、十字丝带、蝴蝶结和六向对称的原创雪花。

## The look

Every campaign image is drawn as a wrapped parcel seen from above: flat paper with a tone-on-tone repeat, two wide ribbons crossing under a folded bow, the key date printed on the ribbon, and a pinked label card that carries the list. Every greeting image centres one large cut-paper snowflake on a paper disc above a row of small parcels. Colour is flat red, green and snow white with hard offset shadows; there are no gradients and no photographs.

- **Original snowflakes.** Three snowflakes per set are generated from one arm repeated at 60 degree steps, so six-fold symmetry holds by construction. Their proportions come from the brand name and year, which keeps one account consistent and makes each account and each year different. `--seed` rerolls them.
- **Three paper palettes.** `holly-red` (red paper, green ribbon), `pine-green` (green paper, red ribbon) and `snow-paper` (snow paper, red ribbon, green label card). Next year, change the mood or the seed and keep the brief structure.
- **Two kinds of post.** `campaign` (types `preorder`, `hours`, `offer`) and `greeting`. The default renders both.

## When to use it

- Use: "Make our bakery's Christmas pre-order posts for Instagram and X, order by Dec 19, four items with prices." "做一套小红书和微博的圣诞预订图和祝福图。" "年末年始の営業時間を LINE と Instagram 用に。" "카카오톡 채널용 홀리데이 할인 안내와 인사 이미지."
- Not for: posting or sending on your behalf, third-party characters or brand marks, national flags or emblems, photo retouching.

## Step 1: check local tools (offline, not counted)

```text
python -B scripts/render.py --check-env --lang en
```

## Step 2: start the task

It prints a task ID. Reuse that ID for every rerun of the same job (another market, mood or language for the same brief).

## Step 3: render

```text
python -B scripts/render.py --brief brief.json --out out --market global --lang en
```

| Option | Values | Default |
|---|---|---|
| `--market` | `global`, `cn`, `jp`, `kr`, `all` | `global` |
| `--formats` | comma-separated format ids, replaces the market bundle | none |
| `--kind` | `both`, `campaign`, `greeting` | `both` |
| `--mood` | `holly-red`, `pine-green`, `snow-paper` | `holly-red` |
| `--lang` | `en`, `zh`, `ja`, `ko` | `en` |
| `--greeting-style` | `christmas`, `neutral` | from the brief, else `christmas` |
| `--claims` | `strict`, `warn` | `strict` |
| `--seed` | any text; changes the snowflakes | brand name and year |
| `--logo` | image inside the workspace | none |
| `--preflight` | guards, captions and audit only, no images | off |
| `--dump-core-io` | folder for the assembly input and output JSON | off |

Market bundles:

| Market | Images per kind |
|---|---|
| `global` | Instagram 4:5 `1080x1350`, Instagram 1:1 `1080x1080`, X 16:9 `1600x900` |
| `cn` | Xiaohongshu 3:4 `1080x1440`, Weibo 1:1 `1080x1080`, Weibo 16:9 `1600x900` |
| `jp` | LINE `1040x1040`, Instagram 4:5 `1080x1350`, X 16:9 `1600x900` |
| `kr` | KakaoTalk `800x800`, KakaoTalk `800x400`, Instagram 4:5 `1080x1350` |
| `all` | all seven distinct sizes above |

Format ids for `--formats`: `xiaohongshu-3x4`, `instagram-4x5`, `instagram-1x1`, `weibo-1x1`, `x-16x9`, `weibo-16x9`, `line-1040`, `kakao-800`, `kakao-800x400`.

## The brief

See `references/brief-format.md` for every field and `assets/brief.example.json` for a complete example (the fictional Juniper Bakehouse). The essentials:

- `brand.name`, `year` (four digits; the skill never assumes the year) and `confirm.facts_checked: true` once the user has checked dates, times and prices against their own records.
- `campaign.type` with `headline`; `preorder` needs `items` and `dates.order_by`, `hours` needs `hours`, `offer` needs `offer` and `dates.valid_to`.
- `greeting` is optional; without it the greeting uses the standard line for the language and style.

Write the brief in the language you pass to `--lang`. The skill localizes its own labels, dates, weekdays and guard messages; it does not translate your text.

## What you get

```text
out/
  campaign-<format>.png   one per format in the bundle
  greeting-<format>.png   one per format in the bundle
  captions.md             captions per platform, alt text, greeting lines in four languages
  audit-report.md         files, checked dates and prices, contrast, notices, what is left for you
  audit-report.json       the same audit as data, plus the layout check per image
```

Small canvases show fewer list rows (the 800x400 banner shows the headline, the key date and one fact). The run names every image that shows a shortened list, and `captions.md` always carries the full list.

## Guards

A blocked run writes nothing and explains the problem in the `--lang` language (English, Chinese, Japanese or Korean).

- **Dates.** Real calendar dates inside the season of the stated `year` (November of that year to January of the next), in order (opening, deadline, pickup; offer start and end; opening before closing time). Weekdays are computed from the date, and a weekday you state is checked against it.
- **Prices.** Exact `Decimal` arithmetic. An earlier price must be higher than the current price, and a stated percentage must reproduce the current price to the cent.
- **Rights.** Third-party characters, titles and brands are blocked unless listed in `rights.licensed_terms`. National flags, emblems and anthems, including flag emoji, are blocked.
- **Neutral greeting.** With `neutral`, built-in wording avoids the holiday name, devotional wording in your text is blocked, and your own use of the holiday name raises a notice.
- **Claims.** Absolute advertising claims are blocked in `strict` and reported in `warn`.
- **Manual posting only.** Requests to auto-post or bulk-message are blocked. You post every image and caption yourself.
- **Layout.** After assembly the local browser measures every text block. Text outside its area, overlapping text, text below the size floor or a wrong pixel size stops the run and names the field to shorten.

Greeting lines are common standard expressions. Ask the user to review them against local custom before publishing; see `references/greetings-and-guards.md`.

## Privacy

## Files in this skill

- `scripts/render.py`: the entry point (tool check,  brief reading, logo slot binding, layout check, PNG rendering, atomic output).
- `scripts/core/__init__.py`, `scripts/core/assemble.py`: assembly entry, option handling, size limits.
- `scripts/core/tokens.py`: palettes, canvases, market bundles, text limits.
- `scripts/core/art.py`: snowflake, ribbon, bow, parcel and repeat-pattern generation.
- `scripts/core/layout.py`: canvas geometry and the HTML, CSS and SVG templates.
- `scripts/core/guards.py`: date, price, wording and rights checks.
- `scripts/core/lexicon.py`: four-language labels, greeting lines and guard messages.
- `scripts/core/copydeck.py`: `captions.md` and `audit-report.md` text.
- `scripts/_export_snapshots.py`: deterministic golden snapshot export (`--export-snapshots <file>`).
- `scripts/_skill_environment.py`: the audited environment check.
- `scripts/sk_env.py`, `scripts/sk_browser.py`, `scripts/sk_fonts.py`, `scripts/sk_assets.py`, `scripts/sk_workspace.py`: browser discovery, headless rendering, font lookup, safe logo slot binding and atomic output.
- `assets/brief.example.json`: the example brief used for the public samples.
- `references/brief-format.md`, `references/fonts.md`, `references/greetings-and-guards.md`: brief fields, font list, greeting wording and guard details.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
