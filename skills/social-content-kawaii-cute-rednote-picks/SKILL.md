---
name: social-content-kawaii-cute-rednote-picks
description: "可爱萌系·小红书种草图文：给好物清单和商品照片，出温暖奶霜萌系 3:4 封面、5–8 张交替版式种草内页（含速览页）、预算速览尾页、四语文案与广告法/AI 标识自检（手动发布）。Kawaii Cute RedNote Product Picks."
license: Apache-2.0
compatibility: "Python 3.9+ with Pillow 9.1+ (JPEG/PNG/WebP); Google Chrome, Microsoft Edge, or Chromium for local headless PNG rendering; free SIL OFL fonts listed in references/fonts.md. Verified on Windows 11 with Python 3.14, Pillow 13, and Chrome."
metadata:
  pack: social-content
  version: "0.9.0"
  author: Skilland
---

# 可爱萌系 · 小红书种草图文 (`Kawaii Cute RedNote Product Picks`)

把用户的好物清单（名称、价格、推荐理由、评分与小提醒）和本机商品照片，排成一套温暖高辨识度的**可爱萌系**小红书 3:4 竖图组图（`1080×1440` PNG，6–9 张弹性支持，默认 1 张封面 + 5–7 张交替版式种草内页 + 1 张预算对比速览卡），并同步产出可直接复制的 `post-copy.md`（3 套 `<= 20` 字标题备选、种草正文、话题标签、逐页 Alt-Text，支持 `zh/en/ja/ko` 四语）与 `audit-report.json`。

- **100% 原创可爱萌系视觉系统：** 暖奶霜底色配格纹顶条、波点纸纹、双层描边立体贴纸卡片、深可可高可读文字（`#3A2622`，WCAG `>= 4.5:1`）、100% 原创几何矢量萌物（团子萌宠 Mochi-Puff、微笑云朵 Cloud-Puff、立体星星、蝴蝶结、胶带与无图模式专属可爱图标），绝不使用任何第三方角色 IP。
- **三套萌系情绪色板 + 品牌色对比度守护：** 内置 `strawberry-cream`（默认草莓奶霜）、`matcha-pudding`（抹茶布丁）、`sky-soda`（苏打晴空），并支持 `--brand-profile` 自定义品牌色且自动校准至 WCAG `>= 4.5:1`。
- **交替版式告别单调：**
  - `01-cover.png`：缩略图高点击封面（超大立体贴纸标题 + 价格区间胶囊 + 多图拍立得拼贴 + 团子互动气泡）。
  - `02..NN-pick-XX.png`：单品内页在「拍立得大图 + 对话气泡」「左图右参数分栏 + 笔记本卡片」「蝴蝶结拱窗相框」三种版式间自然交替，每张标明参考价、爱心推荐度、为什么值得买、适合谁与真实小提醒；缺图时自动切入原创萌系 SVG 图标，绝不留空白破损框。
  - `NN-summary-table.png`：「一图速览 · 按预算怎么选」汇总对比表，自动用 `Decimal` 精确核对总计、均价与区间，附收藏互动提示。
- **广告法自查、AI 标识与手动发布边界：**
  - 扫描标题、商品名与理由中的绝对化用语、未核实功效、价格夸大与违规导流词（默认 `--ad-mode strict` 拦截，或 `--ad-mode warn` 标记并给改写建议）。
  - 启用 `ai_generated_content: true` 或 `--ai-generated` 时，自动在封面/尾页与正文顶部加注 AI 辅助内容提示；支持 `gifted/sponsored/affiliate/mixed` 商业披露标。
  - 所有产物均为本地草稿，仅由用户复核后在小红书 App **手动发布**，不登录账号、不自动发帖、不刷量。

## 什么时候用

- **用：** 「把这 5 件百元内桌面好物和照片排成可爱萌系草莓奶霜风小红书 3:4 组图和标题正文」「用抹茶布丁色板出日文版 3 件小物清单，暂时没有照片，并加上 AI 生成内容标注」「用苏打晴空色板套用我们的品牌色，先跑一次 `--preflight` 核对广告法词和 20 字标题」。
- **不用：** 自动登录小红书发帖、定时发布、批量养号或刷赞刷藏；生成或冒用第三方卡通 IP 形象；捏造未实测功效或虚构原价折扣。

## 首次使用：本机工具检查（离线，0 用量）

先运行只读环境检查。它不读取简报或照片，不联网：

```text
python "<本款安装目录>/scripts/render.py" --check-env --lang zh
```

- Pillow：`python -m pip install --user "Pillow>=9.1"`
- 浏览器：安装 Google Chrome 或 Microsoft Edge，或通过 `--browser` 指定路径
- 字体：按 `references/fonts.md` 下载免费 SIL OFL 字体

补齐后在原工作区重跑 `--check-env` 至退出码 `0`，再核对许可证。

## 工具齐全后核对许可证

```text
python "<本款安装目录>/scripts/render.py" --brief brief.json --out out --mood strawberry-cream --lang zh
```

## 需要的信息

详见 `references/brief-format.md`、`references/compliance-and-copy-guide.md` 与 `assets/brief.example.json`：
- `items[]`（4–8 件）：每件必填 `name`（名称）、`price`（真实数字参考价）、`reason`（真实推荐理由）；可选 `rating`（1–5）、`tag`、`specs`、`suitable_for`、`tip`、`uses_count` 与本机工作区内 `photo` 路径。
- 可选顶层字段：`cover_title`、`cover_subtitle`、`issue_badge`、`mascot_bubble`、`price_date`、`account_name`、`currency`、`disclosure_type`（`none|gifted|sponsored|affiliate|mixed`）、`ai_generated_content`、`save_prompt`、`post_titles`、`hashtags`。

## 操作步骤

1. 运行 `scripts/render.py --check-env --lang <zh|en|ja|ko>` 确认工具与字体齐全。
2. 在买家工作区运行 `scripts/render.py --check-env` 获取。
3. 准备 `brief.json`（照片放在工作区或简报目录内），可先加 `--preflight` 预检广告法、价格汇总、20 字标题与幻灯片张数（6–9）。
4. 正式出图：支持 `--mood strawberry-cream|matcha-pudding|sky-soda`、`--lang zh|en|ja|ko`、`--ad-mode strict|warn`、`--max-slides 1..18`、`--ai-generated`、`--brand-profile <file.json>` 与 `--dump-core-io <dir>`。
5. 逐张检查输出的 `1080×1440` PNG 与 `post-copy.md`、`audit-report.json`，确认无误后在小红书 App 手动发布并按平台规则勾选合作/AI 标识。

## 包内文件清单

- `scripts/render.py`：正式 CLI 入口（离线 `--check-env`、`--check-env`、工作区照片路径边界校验、无界面 Chrome 渲染、`--dump-core-io`）。
- `scripts/core/`：纯函数组装核心（`__init__.py`、`assemble.py`、`styles.py`、`svg_art.py`、`compliance.py`、`templates.py`, `publication.py`），严格 JSON 进出，零文件读写、零网络、零浏览器依赖。
- `scripts/_export_snapshots.py`：确定性黄金快照导出脚本（`--export-snapshots <file>`）。
- `scripts/sk_env.py`、`scripts/sk_browser.py`、`scripts/sk_fonts.py`、`scripts/sk_workspace.py`、`scripts/sk_assets.py`：离线浏览器探测、无界面渲染、SIL OFL 字体解析、原子暂存与基于 `HTMLParser` + `is_relative_to` 的安全素材回填脚手架。
- `assets/styles/kawaii-moods.json` 与 `assets/brief.example.json`：三套萌系情绪色板目录与「打工人桌面幸福感好物 Top 5」示例简报。
- `references/brief-format.md`、`references/fonts.md`、`references/compliance-and-copy-guide.md`：简报格式、免费字体与合规文案指南。

## 交付输出

```text
<out>/
  01-cover.png              1080x1440 (3:4) 可爱萌系封面（立体贴纸主标 + 拍立得拼贴 + 团子互动栏）
  02-pick-01.png ...        1080x1440 (3:4) 交替版式单品推荐内页（拍立得 / 分栏参数 / 蝴蝶结拱窗）
  NN-summary-table.png      1080x1440 (3:4) 一图速览预算对比与收藏尾页
  post-copy.md              四语标题备选（<=20字）、正文草稿、话题标签、逐页 Alt-Text 与合规提示
  audit-report.json         Decimal 价格汇总、广告法扫描结果、AI/合作标注、WCAG 对比度校准与文件清单
```

## Input checks

Supply media_rights_confirmed=true only after checking every supplied photo. With eight picks, omit the optional summary.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
