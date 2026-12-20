---
name: commercial-imagery-tech-dark-main-images
description: "深色科技电商主图版式：给商品实拍和卖点，出 5 张 1:1 深色等宽字主图、750 宽详情长图与切片、手机缩略预检和广告用语检查。Tech Dark main images: 5 square listing images, detail page and mobile pre-check."
license: Apache-2.0
compatibility: "Python 3.9+ with Pillow 9.1+; Google Chrome, Microsoft Edge or Chromium for local headless rendering; free OFL fonts JetBrains Mono (or IBM Plex Mono) and Noto Sans SC/JP/KR listed in references/fonts.md. Verified on Windows 11 with Python 3.14, Pillow 13 and Chrome."
metadata:
  pack: commercial-imagery
  version: "0.9.0"
  author: Skilland
---

# 深色科技电商主图版式（Tech Dark Main Image Layout）

给商品实拍照片和卖点简报，生成一套深色科技风格的电商图：近黑底、等宽字、1 px 亮色强调线和带引线的参数标注。适合数码、外设、小家电、工具这类「参数就是卖点」的商品。

一次运行交付：

- 5 张 1:1 主图（PNG 和 JPG，默认 1600 px，可选 800 / 1200 / 2000）：① 实拍首图 ② 结构标注 ③ 核心卖点大数字 ④ 规格参数与尺寸 ⑤ 包装清单、售后与到手价
- 详情页长图（750 或 790 px 宽）和按模块边界切好的切片
- `mobile-preview.png`：按 360 px 手机视口实际大小绘制的缩略预检图
- `listing-copy.md`：标题建议、卖点和逐图文字，方便校对和填写商品信息
- `audit-report.json` 与 `audit-report.md`：守卫结果、对比度、字号和切片位置

## 什么时候用

- 用：上新、换季、改价时要重做一套主图和详情页；店铺长期沿用同一套深色科技视觉；需要先看缩略图下卖点是否还读得清。
- 不用：需要抠图、修图或生成商品图片（本款只排版，照片由你提供）；要自动上传到店铺（上传由你手动完成）。

## 第一步：检查本机工具（离线，不计用量）

```text
python -B scripts/render.py --check-env --lang zh
```

## 第二步：开始任务

## 第三步：正式生成

```text
python -B scripts/render.py --brief brief.json --out out
```

| 参数 | 说明 |
|---|---|
| `--mood cyan-trace\|phosphor-green\|signal-orange` | 三套强调色：青线示波（默认）、荧光终端、信号橙 |
| `--lang zh\|en\|ja\|ko` | 固定标签和报告的语言；你写的文案原样使用 |
| `--market cn\|amazon\|rakuten\|coupang` | 首图规则：`cn` 实拍加少量文字；`amazon` 和 `coupang` 白底无字；`rakuten` 只放实拍不加框和字 |
| `--size 800\|1200\|1600\|2000` | 主图边长；`amazon` 和 `coupang` 需要 1600 以上 |
| `--detail-width 750\|790` | 详情长图宽度 |
| `--parts all\|main\|detail` | 只出主图或只出详情页 |
| `--accent #RRGGBB` | 自定义强调色，自动提亮到与底色对比度不低于 4.5:1 |
| `--compliance-mode strict\|warn` | 广告用语问题是拦截（默认）还是只提示 |
| `--preflight` | 只跑守卫并写报告，不出图 |
| `--dump-core-io <目录>` | 另存本次排版核心的输入和输出 JSON，便于排查 |

## 简报

字段说明见 `references/brief-format.md`，可直接改写的示例见 `assets/brief.example.json`（示例里的照片文件名请换成你自己的照片）。必填：品牌名、商品名、首图实拍及两项确认、素材与商标授权确认、2 到 6 条结构标注、一个核心卖点、3 到 10 行规格、2 到 8 项包装清单。价格、尺寸、售后、数据来源为选填。

照片最多三张：`hero`（首图，短边不少于 800 px）、`top`（正面或俯拍，用于标注和尺寸线）、`detail`（细节）。照片必须放在工作区或简报所在目录内。

## 守卫（生成前自动执行）

规则与处理办法见 `references/compliance.md`。

- 首图实拍：首图必须是你确认过的商品实拍，标为 AI 生成的图片不能做首图；其他位置的 AI 图片会加「AI 生成示意图」标签。
- 广告用语：扫描中英日韩的绝对化用语；对比和功效说法必须在 `evidence` 里写明出处，出处会印在图上。
- 价格：到手价 = 日常价 − 优惠，用 `Decimal` 逐分核对；划线价必须写依据；有效期的日期和先后顺序要正确。
- 数字一致：图上的文字和数字原样取自简报；图上出现但规格表里没有的数字会在报告里提示。
- 授权：需要确认照片、标志和商标可用；第三方商标只用于说明兼容性。
- 可读性：每张图按三级字号下限检查，渲染后在浏览器里逐个核对有没有溢出、重叠、出框和字号过小。
- 只生成文件：不提供自动上架，上传由你完成。

## 隐私与无状态处理

## 交付目录

```text
out/
  main-01-hero.png ... main-05-package.png   5 张主图
  jpg/main-01-hero.jpg ...                   同名 JPG
  mobile-preview.png                         手机缩略预检
  detail/detail-long.png                     详情长图
  detail/slices/detail-01-cover.png ...      按模块切片
  listing-copy.md                            卖点文案与逐图文字
  audit-report.md / audit-report.json        审计报告
```

交付前请打开 `mobile-preview.png` 和 `audit-report.md` 看一遍，再按各平台最新规则手动上传。风格规范见 `references/style-spec.md`。

## 包内文件

- `scripts/render.py`：正式入口（环境检查、任务核对、照片边界校验、渲染、版面核对、原子写出）。
- `scripts/core/__init__.py`、`scripts/core/assemble.py`：排版核心入口，JSON 进、JSON 出。
- `scripts/core/tokens.py`：配色、对比度校准、字号分级和四语标签。
- `scripts/core/guards.py`：简报校验与全部守卫。
- `scripts/core/geometry.py`：照片适配、不交叉的引线走线、尺寸线和切片规划。
- `scripts/core/blocks.py`：样式表与标注图、规格表、价格面板等版面模块。
- `scripts/core/cards.py`：5 张主图。`scripts/core/detail.py`：详情长图。`scripts/core/reports.py`：手机预检图、文案和审计报告。
- `scripts/_export_snapshots.py`：导出确定性的核心用例快照（`--export-snapshots <文件>`）。
- `scripts/_skill_environment.py`：环境检查组件。
- `scripts/sk_env.py`、`scripts/sk_browser.py`、`scripts/sk_fonts.py`、`scripts/sk_assets.py`、`scripts/sk_workspace.py`：浏览器探测、无界面渲染、字体查找、照片槽位安全绑定和输出目录管理。
- `assets/brief.example.json`：示例简报（虚构品牌，演示数据）。
- `references/brief-format.md`、`references/compliance.md`、`references/style-spec.md`、`references/fonts.md`：简报字段、守卫说明、风格规范和字体下载地址。

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
