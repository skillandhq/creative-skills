---
name: social-content-weibo-nine-grid-long-image
description: "给话题和素材，生成微博九宫格 9 张 1:1 图、信息流 3×3 预检、1080px 宽长图、#双井号话题# 文案与合规核对。Weibo 9-grid, 1080px long image & copy."
license: Apache-2.0
compatibility: Python 3.9+ 与 Pillow 9.1+；Microsoft Edge 或 Google Chrome（本机无界面渲染）；Noto Sans SC、Noto Serif SC、IBM Plex Sans 与 Cascadia Mono（可选 SIL OFL 替代字体见 references/fonts.md）。首发面向 Windows 上的 Codex 和 Cursor，macOS、Linux 与 Windows 原生 Claude Code 待验证。
metadata:
  pack: social-content
  version: "0.9.0"
  author: Skilland
---

# 微博九宫格与长图

围绕一个话题、要点和可选的本机实拍照片，一次产出微博信息流最常用的两种黄金图文形态：**微博九宫格**（9 张精确 `1080×1080` 1:1 独立图 + 1 张 `1080×1440` 信息流 3×3 视觉预检图 `nine-grid-feed-preview.png`）与 **1080px 宽微博长图**（`weibo-long-image.png`，自动测算整图高度并校验正文 `>= 28px` 手机可读性），同步生成 `weibo-post.md`（采用微博原生 `#双井号话题#` 语法，含 140 字折叠线前速读版、展开详版、9 张图配图说明/替代文字与可选 X 4 图适配草稿）及 `weibo-audit.json`（严格 9 格数量校验、全部数字逐字一致核对与广告法/诱导转发话术自查）。成品均为本机草稿，请你核对后在微博 App 或网页端手动发布。

## 什么时候用

- **用：** 「把这 8 家老街独立书店和实拍图做成报刊杂志风的微博九宫格（C 位主图）和一张 1080 宽长图」「用清爽科技简报风排一组 9 格顺序桌面外设避坑图，套上我的品牌色和头像，顺便出双井号话题文案」「把这组英文深焦工作习惯做成暖调生活手账风微博九宫格 + 长图」「先用 `--strict-ad-check` 检查文案里有没有广告法绝对化词或违规抽奖话术」。
- **不用：** 专门做小红书 3:4 竖图种草轮播（改用 `social-content-rednote-carousel` 或 `social-content-flat-lay-grid-rednote-picks`）、纯 X 串帖（改用 `social-content-x-thread-studio`）或瑞士网格数据观点卡（改用 `social-content-swiss-grid-data-insight-cards`）；需要自动登录微博发帖、定时发布、买热搜、刷转评赞或编造不存在的数据与评测结果。

## 首次使用时检查工具

先在工作区运行只读离线环境检查（不打开用户简报、品牌档案或本地照片，不联网，不计任务用量）：

```text
python -B "<本款安装目录>/scripts/render.py" --check-env
```

## 工具齐全后核对许可证

   ```text
   python -B "<本款安装目录>/scripts/render.py" brief.json --out out
   ```

## 数据与隐私说明（无状态即时计算）

本款在排版组装阶段仅通过 HTTPS 加密传输必要的简报文字元数据（标题、要点、分节文本、话题标签、风格选项、品牌色与占位槽位 ID）至 Skilland，**仅在内存即时计算，不存储、不写日志、不用于训练 AI**。你的本机实拍照片、账号头像、Logo 原文件、本地字体、无界面渲染与全部成品**始终留在本机**，仅在本机经 `data-asset-id` 安全槽位与工作区路径边界校验后嵌入渲染，不上传服务端。

## 需要的信息

| 信息 | 必需 | 缺少时怎么办 |
|---|---|---|
| 话题主标题（`title`）与 8 条或 9 条内容（`tiles`） | 是 | 一次问清；C 位主图模式需要 8 条外围内容（自动居中生成第 5 格主图）或 9 条显式格子，顺序模式必须恰好 9 格 |
| 话题标签（`hashtags`）、导语（`lead`）与互动收尾（`closing_cta`） | 推荐 | 缺省时自动按标题生成 `#双井号话题#`，建议用户提供真实互动提问 |
| 本机实拍照片（`hero_photo` / `tiles[*].photo`）、头像与 Logo | 否 | 放在工作区内并用相对路径引用；无图时自动切换排版为主的杂志/简报/手账构图 |
| 品牌档案（`--brand-profile profile.json`） | 否 | 支持覆盖账号名、Handle、主辅品牌色（自动校对比度）、默认主题、本机头像与 Logo |
| 商业合作披露（`disclosure`：`none`/`sponsored`/`gifted`/`affiliate`/`commercial`） | 推荐 | 默认 `none`；有合作/送样/返佣时务必如实填写，会在长图底栏与文案中清晰标注 |

## 操作步骤

2. 按 `references/brief-format.md` 把用户提供的话题、文字与数据原样整理为 `brief.json`，本地照片/头像/Logo 一律放工作区内。
3. 先做结构与合规预检（不出图，提前拦截缺格/错格与违禁词）：

   ```text
   python -B "<本款安装目录>/scripts/render.py" brief.json --check-brief --strict-ad-check
   ```

4. 正式出图（默认 `--mode both` 同时输出九宫格 + 长图 + 16:9 总览）：

   ```text
   python -B "<本款安装目录>/scripts/render.py" brief.json --out out
   ```

   常用参数：
   - `--theme weibo-editorial|tech-brief|warm-lifestyle`（三套内置风格）
   - `--mode both|nine-grid|long-image`（双形态全出 / 仅九宫格 / 仅长图）
   - `--center-hero`（第 5 格正中 C 位主图布局）或 `--sequential`（`01–09` 顺序叙事布局）
   - `--brand-profile profile.json`（覆盖账号名、配色、本机头像与 Logo）
   - `--strict-ad-check`（硬阻断广告法绝对化词、医疗承诺与违规诱导转发抽奖话术）
   - `--language zh|en`、`--no-overview`
5. 检查 `--out` 目录中的 `nine-grid/01.png`–`09.png`、`nine-grid-feed-preview.png`、`weibo-long-image.png`、`checks/long-top-360.png`、`weibo-post.md`、`weibo-audit.json` 与 `review.html`，核对信息流小图清晰度、长图字号与全部数字一致后交付用户手动发布。

## 交付输出

```text
nine-grid/01.png … 09.png    9 张 1080×1080 微博九宫格 1:1 独立图（mode=nine-grid 或 both）
nine-grid-feed-preview.png   1080×1440 微博手机信息流 3×3 拼格预检图
weibo-long-image.png         精确 1080 px 宽微博高清长图（正文 ≥ 28px，mode=long-image 或 both）
checks/long-top-360.png      360 px 手机首屏阅读清晰度预检图
overview-16x9.png            1600×900 九宫格 + 长图双形态总览图（可用 --no-overview 跳过）
weibo-post.md                #双井号话题# 微博短评（≤ 140 字）+ 展开详版 + 9 图说明/Alt + 可选 X 4 图适配
weibo-audit.json             9 格完整性、数字逐字一致、对比度、长图字号与合规自查账本
review.html                  本机静态整套审阅页
```

## 参考资料与脚本说明

- `references/brief-format.md`：简报 JSON 与 `--brand-profile` 档案字段说明、9 格计数规则与 `--strict-ad-check` 拦截明细。
- `references/style-spec.md`：三套内置风格（`weibo-editorial` / `tech-brief` / `warm-lifestyle`）、C 位与顺序九宫格规范、长图字号与安全区。
- `references/fonts.md`：免费 SIL OFL 字体安装与 `./fonts/` 自动发现说明。
- `assets/styles/weibo-themes.json`：三套主题配色、圆角、画布尺寸与字体配置。
- `assets/ad-terms.txt`：广告法绝对化用语、医疗承诺与微博违规诱导转发抽奖参考词表。
- `assets/brief.example.json`：最小中文 8 条 + C 位主图双形态示例简报。
- `scripts/render.py`：本机主入口、路径边界校验、`data-asset-id` 安全回填、无界面渲染与 DOM/数字一致质检。
- `scripts/_core_assembly.py`：纯函数 HTML/CSS/SVG 模板组装、微博文案构建与合规扫描核心。
- `scripts/_export_snapshots.py`：导出 3 组确定性黄金快照供校验。
- `scripts/_skill_environment.py`、`scripts/sk_assets.py`、`scripts/sk_browser.py`、`scripts/sk_env.py`、`scripts/sk_fonts.py`、`scripts/sk_layout.py`、`scripts/sk_numbers.py`、`scripts/sk_workspace.py`：许可证校验、环境检查、字体、安全素材绑定与原子输出模块。

## 安全与边界

- 仅读写用户指定工作区与输出目录；所有本地实拍图、头像与 Logo 均经 `Path.resolve().is_relative_to(...)` 严格校验在工作区边界内，拦截目录穿越与越界符号链接。
- 不自动登录微博、不自动发帖、不刷互动；广告法与微博话术词表仅作发布前自查辅助，不替代法律意见。

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
