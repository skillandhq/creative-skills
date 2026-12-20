# 简报字段（brief.json）

简报是一个 JSON 对象。所有文字原样印在图上，不会被改写，所以请写成你想让买家看到的样子。长度按「宽度单位」限制：中日韩文字每字 1，英文字母、数字和空格每个 0.6。

## 必填

| 字段 | 说明 | 上限 |
|---|---|---|
| `brand.name` | 品牌名 | 14 |
| `product.name` | 商品名，首图大标题 | 24 |
| `photos.hero.file` | 首图实拍文件，短边不少于 800 px | |
| `photos.hero.real_photo` | 填 `true`：这是商品实拍 | |
| `photos.hero.matches_listing` | 填 `true`：与所售商品一致 | |
| `rights.photos_cleared` | 填 `true`：你有权使用全部照片 | |
| `rights.trademarks_cleared` | 填 `true`：图中标志和商标可用 | |
| `callouts[]` | 2 到 6 条结构标注：`label`（16）、`value`（9，可空）、`anchor` | |
| `feature` | 核心卖点：`figure` 大数字（3.6）、`unit`（4）、`headline`（26）、`lead`（48）、`metrics[]` 最多 3 项 | |
| `specs[]` | 3 到 10 行规格：`k`（8）、`v`（28；超过 6 行时每个值不超过 10.5） | |
| `package[]` | 2 到 8 项包装清单：`name`（12）、`qty` | |

`anchor` 是 `[x, y]`，取 0 到 1，表示标注点在被标注照片上的位置（左上角为 0,0）。有 `top` 照片时标注在 `top` 上，否则标注在 `hero` 上。

## 选填

| 字段 | 说明 |
|---|---|
| `brand.mark` | 页眉短标识（9.6），缺省用品牌名 |
| `product.model`、`product.category`、`product.tagline` | 型号（14）、品类（18）、副标题（30） |
| `product.badges[]` | 首图最多 3 个短标签，每个 7 |
| `photos.top`、`photos.detail` | 正面或俯拍、细节照片；各自需要 `matches_listing: true`，或标 `ai_generated: true` |
| `photos.hero.white_background` | `amazon` 和 `coupang` 首图需要白底图并填 `true` |
| `titles.structure`、`titles.specs`、`titles.package` | 第 2、4、5 张的标题（各 26） |
| `dimensions` | `width`、`depth`、`height`（纯数字）、`unit`、`weight`，以及 `bounds` |
| `service[]` | 最多 3 项：`kind`（warranty、return、shipping、support、check）、`title`（9）、`note`（14） |
| `offer` | 价格，见下 |
| `evidence[]` | 对比或功效说法的出处：`claim`（原文片段）、`source`（报告或记录名称和日期） |
| `third_party_marks[]` | 文案里出现的第三方商标，例如 `USB-C` |
| `notes[]` | 详情页购买须知，最多 3 条，各 46 |
| `demo_data` | 填 `true` 时每张图加「演示数据」角标 |

`dimensions.bounds` 是 `[左, 上, 右, 下]`，取 0 到 1，表示商品在 `top` 照片里的外框，尺寸线按它绘制。

## 价格 `offer`

| 字段 | 说明 |
|---|---|
| `currency` | `CNY`、`USD`、`JPY`、`KRW`、`EUR` |
| `final_price` | 到手价 |
| `list_price` | 日常价，会显示为划线价 |
| `coupon`、`discounts[]` | 优惠券金额和其他减免（`label`、`amount`） |
| `list_price_basis` | 划线价依据，例如何时何处按此价成交；有划线价时必填 |
| `valid_from`、`valid_to` | 优惠有效期，`YYYY-MM-DD`；有优惠时必填 |

只写 `currency` 和 `final_price` 时显示单一售价，不出现划线价。

## 照片

- 支持 PNG、JPEG、WebP；文件必须在工作区或简报所在目录内。
- 照片只在本机读取；发往排版核心的只有「有没有这张照片」和它的宽高。
- 本款不抠图。白底首图请先自行准备好白底照片。
