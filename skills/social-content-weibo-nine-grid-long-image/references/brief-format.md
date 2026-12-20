# 简报与品牌档案格式说明（Brief & Brand Profile Format）

## 1. 简报 JSON（`brief.json`）

顶层为 JSON 对象，常用字段：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `title` | string | 是 | 话题主标题（用于 C 位主图、长图头图与文案） |
| `subtitle` | string | 否 | 副标题或一句话补充 |
| `kicker` | string | 否 | 刊头眉标（如 `CITY WALK · ISSUE 09`） |
| `lang` | `"zh" \| "en"` | 否 | 默认 `"zh"`，支持中文与英文/双语 |
| `theme` | string | 否 | `"weibo-editorial"`（默认）、`"tech-brief"` 或 `"warm-lifestyle"` |
| `mode` | string | 否 | `"both"`（默认，双形态全出）、`"nine-grid"` 或 `"long-image"` |
| `grid_layout` | string | 否 | `"center-hero"`（默认，第 5 格居中主图）或 `"sequential"`（`01–09` 顺序） |
| `account_name` | string | 否 | 账号显示名（可被 `--brand-profile` 覆盖） |
| `account_handle` | string | 否 | 账号 Handle（如 `@梧桐巷慢读志`） |
| `lead` | string | 否 | 长图导语与详版文案开篇 |
| `hashtags` | string[] | 否 | 微博话题词列表（纯词即可，程序自动规范化为 `#双井号话题#`） |
| `takeaways` | string[] | 否 | 长图「核心导语」要点（最多 5 条） |
| `closing_quote` | string | 否 | 长图底部总结金句 |
| `closing_cta` | string | 否 | 评论区互动提问或转发引导 |
| `disclosure` | string | 否 | `"none"`（默认）、`"sponsored"`、`"gifted"`、`"affiliate"`、`"commercial"` |
| `hero_photo` | string | 否 | 工作区内的主图实拍相对路径（用于 C 位主图与长图头图） |
| `strict_ad_check` | boolean | 否 | 设为 `true`（或传 `--strict-ad-check`）时硬阻断违禁词与诱导抽奖话术 |
| `include_x_adaptation` | boolean | 否 | 默认 `true`，在 `weibo-post.md` 附带可选 X 4 图摘要适配草稿 |
| `tiles` | object[] | 是 | 九宫格条目数组，严格计数规则见第 2 节 |

### 每条 `tiles[i]` 字段

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `code` | string | 否 | 编号角标（默认 `"01"`..`"09"`） |
| `kind` | string | 否 | `"item"`（默认）、`"hero"` 或 `"summary"` |
| `tag` | string | 否 | 分类小胶囊（如 `旧厂房书屋` / `显示器`） |
| `title` | string | 是 | 单格标题（建议 6–18 个汉字，保证 3×3 小图清晰） |
| `summary` | string | 是 | 单格核心要点（1–2 句精炼说明） |
| `detail` | string | 否 | 长图展开细节与无图格补充注记 |
| `metric` | string | 否 | 核心数字标签（如 `¥28 手冲`、`≥ 90W`） |
| `sub_metric` | string | 否 | 辅助标签（如 `10:00–21:00`、`周二公休`） |
| `tip` | string | 否 | 长图分节底部的实操提醒条 |
| `photo` | string | 否 | 本机实拍照片路径（须位于工作区边界内，经 `sk_assets.py` 安全校验） |
| `alt` | string | 否 | 无障碍替代文字（缺省时由标题与摘要生成） |

## 2. 严格九宫格计数规则

- **`center-hero`（C 位主图布局）**：`tiles` 必须为 **8 条**（自动填入外围 `01–04` 与 `06–09`，正中 `05` 格自动由顶层 `title`/`subtitle`/`hero_photo` 组装），或 **9 条**显式格子（第 5 格为主图）。
- **`sequential`（顺序布局）**：`tiles` 必须恰好为 **9 条**（`01–09`）。
- 任何其他数量（如 6 条、7 条、10 条）都会在渲染前以错误码 `GRID_COUNT_INVALID`（退出码 `2`）硬阻断，杜绝缺格或错序。

## 3. 品牌/账号档案（`--brand-profile profile.json`）

```json
{
  "account_name": "桌面硬件实验室",
  "account_handle": "@桌面硬件实验室",
  "default_theme": "tech-brief",
  "accent_color": "#1D4ED8",
  "secondary_color": "#0F766E",
  "avatar": "./assets/avatar.png",
  "logo": "./assets/logo.png",
  "footer_note": "自费采购实测 · 参数可复核",
  "default_hashtags": ["桌面外设避坑", "数码实测清单"]
}
```

- 颜色字段须为标准 `#RRGGBB` 十六进制，程序自动计算前景色对比度。
- `avatar` 与 `logo` 路径须位于工作区或档案所在目录边界内，严禁目录穿越。
