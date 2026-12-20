---
name: short-video-motion-kinetic-type-event-teaser
description: "动态大字 · 活动预告片（Kinetic Type Event Teaser）：给活动信息，生成 Apple Keynote / Figma Config 风格动态大字活动预告视频（16:9 / 9:16 / 1:1 MP4）、五拍节奏字幕、活动事实核对表与离线交互预览。"
license: Apache-2.0
compatibility: "Python 3.9+ with Pillow 9.1+ (FreeType, PNG, WebP), headless Google Chrome or Microsoft Edge (offline), and FFmpeg (libx264, aac) for 16:9 (1920x1080), 9:16 (1080x1920), and 1:1 (1080x1080) MP4 export. Free SIL OFL fonts installed locally or passed via --fonts-dir. Works without Chrome or FFmpeg via --preview-only or --storyboard-only."
metadata:
  pack: short-video-motion
  version: "0.1.0"
  author: Skilland
---

# 动态大字 · 活动预告片（Kinetic Type Event Teaser）

> **无状态隐私披露 / Stateless privacy disclosure：** 组装期间，仅将您的纯文字活动简报与配置参数（活动名称、主题句、日期、时区、地点、议程亮点、报名链接、舞台氛围与画幅选项、品牌色值）经 HTTPS 加密发往 Skilland 在内存即时计算，不存储、不留存、不写日志、不用于 AI 训练。您的本机活动现场图（`--venue-photo`）、品牌 Logo（`--event-logo`）、报名二维码（`--qr-image`）、自有配乐（`--music`）、本地字体与全部成片视频始终留在本机，绝不上传。During assembly, only your text event brief and layout metadata (event title, hook lines, dates, timezone, venue, lineup, registration URL, stage mood/ratio options, and brand accent colors) is sent over HTTPS to Skilland for stateless in-memory calculation; it is not stored, never logged, and not used for AI training. Your local venue photos (`--venue-photo`), event logo (`--event-logo`), QR image (`--qr-image`), music (`--music`), fonts, and rendered videos remain strictly on your device.

给一份活动信息简报，一次生成 Apple Keynote / Stripe Sessions / Figma Config 动态排版美学的**活动预告片完整交付套件**（支持 `16:9` `1920×1080`、`9:16` `1080×1920`、`1:1` `1080×1080`，14–20 秒，30 fps H.264 BT.709 `yuv420p` `+faststart`，**默认静音无配乐**；纯文字动态大字即可成片，也支持可选本地现场图/Logo/二维码安全绑定）：

1. **五拍确定性 `seek(t)` 动态大字预告片（`event-teaser.mp4`）：**
   - **Beat 01 · 主题巨字开场：** 满幅动态大字逐行遮罩上滑并伴随弹性缩放定格，底部循环跑马灯滚动城市、日期与时区。
   - **Beat 02 · 核心亮点与规模数字：** 3 组高冲击数字卡片随节拍弹性弹出，下方快速滑入核心主题胶囊标签。
   - **Beat 03 · 议程与嘉宾抢先看：** 编号议程/嘉宾卡片左右交替切入，轨道标签与演讲主题层级分明、高对比易读。
   - **Beat 04 · 日期、时区与场地锁屏：** 超大建筑感日期数字强力落位，配「核对时区」徽章、场地坐标图钉与底部跑马灯。
   - **Beat 05 · 活动总锁屏与报名收口：** 活动主标题、可选本机 Logo、高对比报名按钮、官网地址与二维码槽位齐整定格，底栏复核日期与时区。
   - 各拍之间穿插利落的**分割线动态幕布转场**，节奏支持 `--bpm` / `--beat-hz` 自定义，严格受 `<= 2.5 Hz` 光敏安全门禁保护。
2. **活动事实 100% 账实核对表与四语字幕：** 同步输出 `event-fact-sheet.md`（逐项核对简报输入与成片屏幕上的活动名称、起止日期、时区、地点、亮点、议程与报名入口）、`lint-report.json/.md`、中/英/日/韩四语 `captions.srt` 与 `captions.ass`、`storyboard.md/.json` 及同比例高清封面 `cover.png`。
3. **零依赖离线交互预览（`preview.html`）与无环境降级：** 单文件离线 `preview.html` 支持拖拽时间轴、在线实时切换 3 套舞台氛围与 `16:9 / 9:16 / 1:1` 三画幅、查看活动事实核对表、分镜与安全框；未安装 Chrome 或 FFmpeg 时，可用 `--preview-only` 或 `--storyboard-only` 立即产出。

## 3 套动态大字舞台氛围 + `--brand-profile`

- **`config-obsidian-volt`（暗夜电光大字 · 默认）：** 深曜石舞台底 `#090B10` 配细网格与高冲击电光青黄 `#D2FF37`，适合科技峰会、开发者大会与设计系统发布会。
- **`keynote-ivory-ink`（极简白底黑字）：** 画廊暖白底 `#F6F5F0` 配锐利墨黑大字与深钴蓝强调色 `#1D4ED8`，适合品牌发布会、学术论坛与产品 Keynote。
- **`festival-vermilion-cream`（展演朱红米白）：** 温润米白底 `#FBF3E6` 配深咖墨字与展演朱红 `#C9331A`，适合市集、独立艺术展、咖啡节与城市文化活动。
- **品牌校准与本机素材绑定：** `--brand-profile <json>` 或 `--accent #RRGGBB` 自动将品牌强调色校准至 WCAG `>= 4.5:1`；可选 `--venue-photo`、`--event-logo`、`--qr-image` 严格通过 `data-asset-id`、`HTMLParser` 与工作区 `is_relative_to` 边界在本机安全回填。

## 5 项活动事实与合规硬门禁

1. **活动关键事实完整门禁（`EVENT_FACTS_INCOMPLETE` / `EVENT_DATE_INVALID` / `EVENT_DATE_INVERTED`）：** 缺少或填写占位词（`TBD`/`待定`）的活动名称、日期、时区或地点/形式，以及非法日期或结束早于开始，一律以退出码 `2` 硬拦截且零输出。
2. **人物肖像授权门禁（`PORTRAIT_RIGHTS_UNCONFIRMED`）：** 附带现场/嘉宾照片声明 `contains_portraits: true`（或传入 `--contains-portraits`）时，必须明确提供 `portrait_rights_confirmed: true`（或 `--portrait-rights-confirmed`），否则直接硬拦截；无照片的纯动态大字模式默认放行。
3. **光敏频闪安全上限（`PHOTOSENSITIVE_FLASH_LIMIT_EXCEEDED`）：** 视觉节拍频率硬上限 `<= 2.5 Hz`（超过 `2.5 Hz` 或未分频的超高 BPM 直接拦截）。
4. **默认静音与配乐版权门禁（`MUSIC_LICENSE_UNCONFIRMED`）：** 成片默认无配乐；传入 `--music` 必须同时显式确认 `--music-license-confirmed`。
5. **工作区路径边界与非空 `--out` 保护：** 所有本地文件均经 `Path.resolve().is_relative_to(...)` 校验；非空 `--out` 直接拒绝覆盖。

## 必须遵守的执行顺序

每次渲染任务需保持联网，向 <https://skilland.app> 核验个人使用权；若网络不可达或核验拒绝，则直接停止且不留半成品。

1. **离线环境检查（离线本地检查，不读简报或素材）：**
   ```text
   python -B scripts/render_teaser.py --check-env [--lang en|zh|ja|ko] [--ffmpeg <path>] [--browser <path>] [--fonts-dir <dir>]
   ```
2. **开启一次渲染任务（取得）：**
3. **无 Chrome / FFmpeg 快速预览或分镜事实核验（`--preview-only` / `--storyboard-only`）：**
   ```text
   python -B scripts/render_teaser.py --brief assets/brief.example.json --out out-preview --mood config-obsidian-volt --ratio 16:9 --lang en --preview-only
   ```
4. **正式活动预告片全套交付（MP4 + 封面 + 活动事实核对表 + 四语字幕 + 离线交互预览）：**
   ```text
   python -B scripts/render_teaser.py --brief assets/brief.example.json --out out-final --mood config-obsidian-volt --ratio 16:9 --lang en
   ```
5. **多画幅、品牌档案与可选本地现场图/Logo/二维码：**
   ```text
   python -B scripts/render_teaser.py --brief assets/brief.example.json --brand-profile assets/brand-profile.example.json --venue-photo hall.jpg --event-logo logo.svg --qr-image qr.png --out out-sq --mood keynote-ivory-ink --ratio 1:1 --lang ja
   ```

## 本款目录结构

- `SKILL.md` — 本使用说明、事实核对与肖像/光敏守门及命令行用法。
- `introduce.md` — 英/中/日/韩公开产品介绍与示例提问。
- `scripts/render_teaser.py` — 正式命令行入口（`--check-env` / `--check-env` / Stage 1–3 全套交付 / `--preview-only` / `--storyboard-only` / `--dump-core-io`）。
- `scripts/render_entry.py` — 轻量调用封装。
- `scripts/teaser_renderer.py` — 本机 `data-asset-id` 安全回填、确定性 `seek(t)` 五拍动态大字合成器（遮罩上滑、弹性缩放、跑马灯滚动、议程切入、分割线动态擦除）、封面渲染与单文件离线交互 `preview.html` 生成器。
- `scripts/_export_snapshots.py` — 确定性黄金快照导出脚本。
- 纯函数核心模块：`scripts/core/__init__.py`、`scripts/core/moods.py`（3 套舞台氛围与 WCAG 4.5:1 品牌校准）、`scripts/core/ratios.py`（`16:9` / `9:16` / `1:1` 版式与安全框）、`scripts/core/verify.py`（活动事实/日期/时区/肖像授权/光敏 `<= 2.5 Hz`/配乐版权守门与事实核对表）、`scripts/core/kinetic.py`（五拍动态大字静态 HTML/CSS/SVG 与关键帧时间线编译器）、`scripts/core/docs.py`（四语 SRT/ASS 字幕与分镜生成）、`scripts/core/assemble.py`（统一纯函数组装入口）。
- 运行时与本机脚手架：`scripts/_skill_environment.py`、`scripts/sk_assets.py`、`scripts/sk_browser.py`、`scripts/sk_env.py`、`scripts/sk_ffmpeg.py`、`scripts/sk_fonts.py`、`scripts/sk_motion.py`、`scripts/sk_workspace.py`。
- 参考文档：`references/style-spec.md`、`references/brief-format.md`、`references/compliance-rules.md`、`references/fonts.md`。
- 示例素材：`assets/brief.example.json`、`assets/brand-profile.example.json`。

## Input checks

Supply four voice_cues in seconds to align five sections, or set the BPM.

用四个以秒计的 voice_cues 对齐五段口播，也可提供 BPM。

4つの voice_cues を秒で指定して5場面を同期するか、BPM を使います。

초 단위 voice_cues 4개로 다섯 장면을 맞추거나 BPM을 지정하세요.

---

Open-source under **Apache-2.0** by [Skilland](https://skilland.app?utm_source=github&utm_medium=skill_md). Need more visual styles across presentations, launch videos, posters, and social graphics? Explore 670+ additional styles at [skilland.app](https://skilland.app?utm_source=github&utm_medium=skill_md).
