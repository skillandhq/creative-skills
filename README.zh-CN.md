<div align="center">

# Skilland Creative Skills（36 款开源视觉与办公 Agent Skill）

**36 款可直接落地的开源 AI Agent Skill（`SKILL.md`），让 Claude Code、Codex、Cursor / Grok Build、Gemini CLI、TRAE、Antigravity 等 14+ 主流 Agent 变身本地设计、PPT 与短视频动效工作室。**

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Skills: 36](https://img.shields.io/badge/开源%20Skills-36%20款-0f766e.svg)](#全部-36-款开源-skill-目录)
[![100% 本地离线](https://img.shields.io/badge/运行方式-100%25%20本地离线-16a34a.svg)](#快速开始)
[![更多风格](https://img.shields.io/badge/700%2B%20完整风格库-skilland.app-111827.svg)](https://skilland.app/zh?utm_source=github&utm_medium=readme_zh&utm_campaign=creative_skills)

[English](README.md) · **简体中文**

</div>

---

## 装上之后，你的 Agent 真正能交付什么？

市面上的 Agent Skill 多数停留在写代码或泛泛的提示词包装。本仓库的 36 款 Skill 均内置**确定性本地渲染脚本、文字防溢出校验与数值一致性检查**，直接在本机产出可交付成品：

- **真正可编辑的 `.pptx` 演示文稿**：含原生 OOXML 图表、演讲者备注与排版自检，直接用 PowerPoint / Keynote 打开改字改数
- **1080p 产品发布片与短视频动效**：横竖双版 `.mp4`、透明背景 `.webm/.mov` 叠加素材、以及浏览器可拖拽时间轴预览
- **商业海报、App Store 截图与电商视觉**：自带安全区、清晰度与多尺寸适配检查
- **社媒图文与知识卡片**：覆盖小红书、微博九宫格、LinkedIn、Instagram、教程封面与长文头图

<table>
  <tr>
    <td align="center" width="50%">
      <a href="skills/short-video-motion-full-page-screenshot-camera-tour/SKILL.md"><img src="previews/short-video-motion-full-page-screenshot-camera-tour.webp" alt="网页长图运镜巡览片" width="420" /></a><br />
      <b>网页长图运镜巡览片</b><br /><sub>16:9 与 9:16 网页长图平滑运镜巡览视频</sub>
    </td>
    <td align="center" width="50%">
      <a href="skills/presentation-reporting-frosted-glass-proposal-deck/SKILL.md"><img src="previews/presentation-reporting-frosted-glass-proposal-deck.webp" alt="磨砂玻璃·提案 PPT" width="420" /></a><br />
      <b>磨砂玻璃·提案 PPT</b><br /><sub>原生可编辑 .pptx 商业提案 + 报价表</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <a href="skills/commercial-imagery-tech-dark-main-images/SKILL.md"><img src="previews/commercial-imagery-tech-dark-main-images.webp" alt="深色科技电商主图版式" width="420" /></a><br />
      <b>深色科技电商主图版式</b><br /><sub>5 张 1:1 深色科技感电商主图 + 缩略图预检</sub>
    </td>
    <td align="center" width="50%">
      <a href="skills/social-content-christmas-social-set/SKILL.md"><img src="previews/social-content-christmas-social-set.webp" alt="圣诞节社媒套图" width="420" /></a><br />
      <b>圣诞节社媒套图</b><br /><sub>多平台圣诞节社媒宣传套图 + 合规自检</sub>
    </td>
  </tr>
</table>

---

## 为什么值得 Star？

- **100% 本地离线运行**：无需 API Key、无需注册登录、零云端上传，你的产品截图、经营数据和稿件全程留在自己电脑上。
- **确定性成品质量**：用本地脚本 + 浏览器/OOXML 引擎精确排版，自动检测文字遮挡、安全区越界和数字漏写。
- **全生态开箱即用**：严格遵循开放 `SKILL.md` 规范，同时支持 `npx skills add` 一键安装，覆盖国内外 14+ 主流 AI Agent。

---

## 快速开始

### 方式一：一行命令安装（支持 Claude Code / Codex / Cursor / Gemini CLI 等）

```bash
# 安装单款（示例：磨砂玻璃 · 产品发布宣传片）
npx skills add skillandhq/creative-skills --skill short-video-motion-frosted-glass-launch-film

# 或交互式浏览并批量挑选安装
npx skills add skillandhq/creative-skills
```

### 方式二：克隆后直接复制所需 Skill 文件夹

```bash
git clone https://github.com/skillandhq/creative-skills.git
# 将任意一款复制到你的 Agent skills 目录（例如 ~/.claude/skills/ 或 ~/.agents/skills/）
cp -r creative-skills/skills/presentation-reporting-dashboard-panels-data-report-deck ~/.claude/skills/
```

### 本地环境依赖

每款 Skill 都内置了离线 `--check-env` 检查脚本，缺什么会自动列出具体安装方法：
- **Python 3.9+**（图片处理需 `Pillow`）
- **Google Chrome 或 Microsoft Edge**（用于无头页面排版与高清截图）
- **FFmpeg**（仅短视频类 Skill 需要）
- **LibreOffice**（可选，仅用于给 `.pptx` 生成预览图；生成可编辑 `.pptx` 本身不需要装 Office）
- **免费可商用 SIL OFL 字体**（缺失时脚本会自动打印官方下载链接）

---

## 全部 36 款开源 Skill 目录

快速跳转：[短视频与动效（10 款）](#短视频与动效10-款) · [PPT 与商业汇报（7 款）](#ppt-与商业汇报真正可编辑-pptx7-款) · [商业视觉与海报（10 款）](#商业视觉电商与海报10-款) · [社媒图文与封面（9 款）](#社媒图文轮播与封面9-款)


### 短视频与动效（10 款）

1080p 产品发布宣传片、录屏放大标注、动态大字、Logo 揭示动画与透明背景叠加视频。

| 样片预览 | Skill 名称与交付说明 | 一键安装命令 |
| :---: | :--- | :--- |
| <a href="skills/short-video-motion-crayon-kids-story-video/SKILL.md"><img src="previews/short-video-motion-crayon-kids-story-video.webp" alt="蜡笔童趣 · 故事短片" width="180" /></a> | [**蜡笔童趣 · 故事短片**](skills/short-video-motion-crayon-kids-story-video/SKILL.md)<br />给一个故事或讯息，生成 30–90 秒 16:9 与 9:16 蜡笔童趣动画短片，附分镜表、四语字幕、出处清单、封面与离线预览。 | `npx skills add skillandhq/creative-skills --skill short-video-motion-crayon-kids-story-video` |
| <a href="skills/short-video-motion-full-page-screenshot-camera-tour/SKILL.md"><img src="previews/short-video-motion-full-page-screenshot-camera-tour.webp" alt="网页长图运镜巡览片" width="180" /></a> | [**网页长图运镜巡览片**](skills/short-video-motion-full-page-screenshot-camera-tour/SKILL.md)<br />给 1–4 张网页整页长截图和 3–4 个要点，得到 15–40 秒横竖两版运镜巡览片，附拆开的镜头、SRT 字幕和 3 张展示图。 | `npx skills add skillandhq/creative-skills --skill short-video-motion-full-page-screenshot-camera-tour` |
| <a href="skills/short-video-motion-kinetic-type-event-teaser/SKILL.md"><img src="previews/short-video-motion-kinetic-type-event-teaser.webp" alt="动态大字 · 活动预告片" width="180" /></a> | [**动态大字 · 活动预告片**](skills/short-video-motion-kinetic-type-event-teaser/SKILL.md)<br />给活动信息，生成 Apple Keynote/Config 风格动态大字活动预告片（16:9/9:16/1:1）、事实核对表与离线预览。 | `npx skills add skillandhq/creative-skills --skill short-video-motion-kinetic-type-event-teaser` |
| <a href="skills/short-video-motion-liquid-morph-logo-reveal/SKILL.md"><img src="previews/short-video-motion-liquid-morph-logo-reveal.webp" alt="流体形变标志揭示动画" width="180" /></a> | [**流体形变标志揭示动画**](skills/short-video-motion-liquid-morph-logo-reveal/SKILL.md)<br />给标志和品牌色，得到流体形变风格的 3–6 秒标志揭示动画（16:9/1:1/9:16 深浅两版与透明背景），含不变形与对比度核验。 | `npx skills add skillandhq/creative-skills --skill short-video-motion-liquid-morph-logo-reveal` |
| <a href="skills/short-video-motion-kinetic-type-carousel-video/SKILL.md"><img src="previews/short-video-motion-kinetic-type-carousel-video.webp" alt="动态大字·图文视频" width="180" /></a> | [**动态大字·图文视频**](skills/short-video-motion-kinetic-type-carousel-video/SKILL.md)<br />给图文轮播的标题、要点和图片，得到满屏粗体大字视频：9:16、4:5、1:1 三画幅，缩放位移跟着语音或节拍，附 SRT 字幕。 | `npx skills add skillandhq/creative-skills --skill short-video-motion-kinetic-type-carousel-video` |
| <a href="skills/short-video-motion-frosted-glass-launch-film/SKILL.md"><img src="previews/short-video-motion-frosted-glass-launch-film.webp" alt="磨砂玻璃 · 产品发布宣传片" width="180" /></a> | [**磨砂玻璃 · 产品发布宣传片**](skills/short-video-motion-frosted-glass-launch-film/SKILL.md)<br />给产品名、卖点和界面截图，得到磨砂玻璃风格的 30–60 秒发布宣传片（三种画幅）、字幕和封面帧。 | `npx skills add skillandhq/creative-skills --skill short-video-motion-frosted-glass-launch-film` |
| <a href="skills/short-video-motion-kinetic-type-product-showcase/SKILL.md"><img src="previews/short-video-motion-kinetic-type-product-showcase.webp" alt="动态大字·商品展示动效" width="180" /></a> | [**动态大字·商品展示动效**](skills/short-video-motion-kinetic-type-product-showcase/SKILL.md)<br />给商品实拍和卖点，得到 15–30 秒动态大字卡点短视频（9:16、1:1、3:4、16:9），附分镜表、字幕和广告用语与价格核对报告。 | `npx skills add skillandhq/creative-skills --skill short-video-motion-kinetic-type-product-showcase` |
| <a href="skills/short-video-motion-screen-recording-callouts/SKILL.md"><img src="previews/short-video-motion-screen-recording-callouts.webp" alt="录屏重点放大与标注" width="180" /></a> | [**录屏重点放大与标注**](skills/short-video-motion-screen-recording-callouts/SKILL.md)<br />把软件或网站的操作录屏做成带放大、聚光、步骤编号和字幕的教程视频；先找出邮箱、密钥等隐私并按你的确认遮挡，交付横竖两版和步骤卡。 | `npx skills add skillandhq/creative-skills --skill short-video-motion-screen-recording-callouts` |
| <a href="skills/short-video-motion-show-intro-outro-kit/SKILL.md"><img src="previews/short-video-motion-show-intro-outro-kit.webp" alt="节目片头片尾套件" width="180" /></a> | [**节目片头片尾套件**](skills/short-video-motion-show-intro-outro-kit/SKILL.md)<br />给出节目名和主持人，生成 5 秒片头、片尾、人物条和章节卡，16:9 和 9:16 两种画幅，叠加层带透明通道，三种风格可整季沿用。 | `npx skills add skillandhq/creative-skills --skill short-video-motion-show-intro-outro-kit` |
| <a href="skills/short-video-motion-marker-emphasis-pack/SKILL.md"><img src="previews/short-video-motion-marker-emphasis-pack.webp" alt="马克笔口播强调动效包" width="180" /></a> | [**马克笔口播强调动效包**](skills/short-video-motion-marker-emphasis-pack/SKILL.md)<br />把口播里的关键词圈出来，让数字和清单跟着字幕出现。一次交付横竖屏成片、透明动效和 ASS 字幕。 | `npx skills add skillandhq/creative-skills --skill short-video-motion-marker-emphasis-pack` |

### PPT 与商业汇报（真正可编辑 .pptx）（7 款）

原生可编辑 `.pptx` 文件（含原生图表、防溢出排版校验与演讲者备注），不是无法修改的死图。

| 样片预览 | Skill 名称与交付说明 | 一键安装命令 |
| :---: | :--- | :--- |
| <a href="skills/presentation-reporting-paper-layout-academic-deck/SKILL.md"><img src="previews/presentation-reporting-paper-layout-academic-deck.webp" alt="论文版式·学术汇报PPT" width="180" /></a> | [**论文版式·学术汇报PPT**](skills/presentation-reporting-paper-layout-academic-deck/SKILL.md)<br />把研究材料整理成论文版式学术汇报 PPT：衬线标题、双栏边注、三线表与图注、参考文献页及备用页，含数据核对，支持 16:9 与 4:3。 | `npx skills add skillandhq/creative-skills --skill presentation-reporting-paper-layout-academic-deck` |
| <a href="skills/presentation-reporting-dashboard-panels-data-report-deck/SKILL.md"><img src="previews/presentation-reporting-dashboard-panels-data-report-deck.webp" alt="数据看板 · 数据报告 PPT" width="180" /></a> | [**数据看板 · 数据报告 PPT**](skills/presentation-reporting-dashboard-panels-data-report-deck/SKILL.md)<br />给数据和结论，生成 10 页数据看板风可编辑数据报告 PPT，含指标卡、迷你折线图、原生可编辑图表、漏斗留存与 CSV/MD 核数表。 | `npx skills add skillandhq/creative-skills --skill presentation-reporting-dashboard-panels-data-report-deck` |
| <a href="skills/presentation-reporting-warm-earth-portfolio/SKILL.md"><img src="previews/presentation-reporting-warm-earth-portfolio.webp" alt="暖调大地色·作品集" width="180" /></a> | [**暖调大地色·作品集**](skills/presentation-reporting-warm-earth-portfolio/SKILL.md)<br />给作品图和说明，生成米色纸纹、陶土色点缀、衬线标题的可编辑作品集 PPT 与同稿 PDF，并核对作品授权、保密协议和内容真实。 | `npx skills add skillandhq/creative-skills --skill presentation-reporting-warm-earth-portfolio` |
| <a href="skills/presentation-reporting-frosted-glass-proposal-deck/SKILL.md"><img src="previews/presentation-reporting-frosted-glass-proposal-deck.webp" alt="磨砂玻璃·提案 PPT" width="180" /></a> | [**磨砂玻璃·提案 PPT**](skills/presentation-reporting-frosted-glass-proposal-deck/SKILL.md)<br />给提案内容和报价，得到磨砂玻璃风格的可编辑提案 PPT：半透明卡片与柔边光斑均为原生形状，金额逐项核对，附逐页 PNG 和报价表。 | `npx skills add skillandhq/creative-skills --skill presentation-reporting-frosted-glass-proposal-deck` |
| <a href="skills/presentation-reporting-swiss-grid-talk-deck/SKILL.md"><img src="previews/presentation-reporting-swiss-grid-talk-deck.webp" alt="瑞士网格·演讲PPT" width="180" /></a> | [**瑞士网格·演讲PPT**](skills/presentation-reporting-swiss-grid-talk-deck/SKILL.md)<br />把演讲内容做成瑞士网格风演讲 PPT：12 栏不对称栅格、超大无衬线粗体标题、醒目章节编号与单高饱和强调色，支持舞台安全区与逐页 PNG。 | `npx skills add skillandhq/creative-skills --skill presentation-reporting-swiss-grid-talk-deck` |
| <a href="skills/presentation-reporting-storybook-lesson-deck/SKILL.md"><img src="previews/presentation-reporting-storybook-lesson-deck.webp" alt="绘本童趣 · 课件" width="180" /></a> | [**绘本童趣 · 课件**](skills/presentation-reporting-storybook-lesson-deck/SKILL.md)<br />让小狐狸带孩子追一粒种子。把教案变成能边看边问的绘本课件，配可编辑 PPTX、A4 学生讲义和独立答案。 | `npx skills add skillandhq/creative-skills --skill presentation-reporting-storybook-lesson-deck` |
| <a href="skills/presentation-reporting-clean-clinical-report-deck/SKILL.md"><img src="previews/presentation-reporting-clean-clinical-report-deck.webp" alt="清透洁净·汇报 PPT" width="180" /></a> | [**清透洁净·汇报 PPT**](skills/presentation-reporting-clean-clinical-report-deck/SKILL.md)<br />给汇报内容和指标数据，得到清透洁净风格的可编辑汇报 PPT：原生图表可改数，差额与完成率自动核算，附逐页 PNG、讲稿和审计报告。 | `npx skills add skillandhq/creative-skills --skill presentation-reporting-clean-clinical-report-deck` |

### 商业视觉、电商与海报（10 款）

App Store 截图套件、多尺寸广告图、电商主图、活动海报、菜单与手绘贺卡。

| 样片预览 | Skill 名称与交付说明 | 一键安装命令 |
| :---: | :--- | :--- |
| <a href="skills/commercial-imagery-talk-workshop-poster/SKILL.md"><img src="previews/commercial-imagery-talk-workshop-poster.webp" alt="讲座与工作坊海报" width="180" /></a> | [**讲座与工作坊海报**](skills/commercial-imagery-talk-workshop-poster/SKILL.md)<br />给讲者、题目、时间地点和报名条件，一次出 A3 海报 PNG 与 PDF、讲者卡、日程卡、截止提醒和社媒尺寸，核对星期与授权。 | `npx skills add skillandhq/creative-skills --skill commercial-imagery-talk-workshop-poster` |
| <a href="skills/commercial-imagery-editorial-magazine-event-poster/SKILL.md"><img src="previews/commercial-imagery-editorial-magazine-event-poster.webp" alt="杂志编辑·文化活动海报" width="180" /></a> | [**杂志编辑·文化活动海报**](skills/commercial-imagery-editorial-magazine-event-poster/SKILL.md)<br />给活动信息，出杂志编辑风的 A3 海报 PDF、3:4/9:16/1:1/16:9 图、讲者卡、日程卡和报名截止提醒，时间地点逐字核对。 | `npx skills add skillandhq/creative-skills --skill commercial-imagery-editorial-magazine-event-poster` |
| <a href="skills/commercial-imagery-tech-dark-main-images/SKILL.md"><img src="previews/commercial-imagery-tech-dark-main-images.webp" alt="深色科技电商主图版式" width="180" /></a> | [**深色科技电商主图版式**](skills/commercial-imagery-tech-dark-main-images/SKILL.md)<br />给商品实拍和卖点，得到深色科技风格的 5 张 1:1 主图、详情长图与切片、手机缩略预检，并核对广告用语和价格。 | `npx skills add skillandhq/creative-skills --skill commercial-imagery-tech-dark-main-images` |
| <a href="skills/commercial-imagery-app-store-screenshot-kit/SKILL.md"><img src="previews/commercial-imagery-app-store-screenshot-kit.webp" alt="应用商店截图套件" width="180" /></a> | [**应用商店截图套件**](skills/commercial-imagery-app-store-screenshot-kit/SKILL.md)<br />给 App 截图和卖点，得到两大应用商店需要的截图组（按最新尺寸），文字四语可换。 | `npx skills add skillandhq/creative-skills --skill commercial-imagery-app-store-screenshot-kit` |
| <a href="skills/commercial-imagery-watercolor-birthday-anniversary-card/SKILL.md"><img src="previews/commercial-imagery-watercolor-birthday-anniversary-card.webp" alt="水彩手绘·生日纪念日贺卡" width="180" /></a> | [**水彩手绘·生日纪念日贺卡**](skills/commercial-imagery-watercolor-birthday-anniversary-card/SKILL.md)<br />给对象和场合，生成水彩手绘生日或纪念日贺卡：148×100 mm 含出血和裁切标记的打印 PDF，以及 1:1、9:16 电子卡。 | `npx skills add skillandhq/creative-skills --skill commercial-imagery-watercolor-birthday-anniversary-card` |
| <a href="skills/commercial-imagery-year-in-data-poster/SKILL.md"><img src="previews/commercial-imagery-year-in-data-poster.webp" alt="年度数据回顾海报" width="180" /></a> | [**年度数据回顾海报**](skills/commercial-imagery-year-in-data-poster/SKILL.md)<br />给一年的数据，得到金色深蓝的年度数据海报：A3 PNG 与 PDF、3:4、长图、16:9，附逐项复算合计、占比、同比的数据核对表。 | `npx skills add skillandhq/creative-skills --skill commercial-imagery-year-in-data-poster` |
| <a href="skills/commercial-imagery-mesh-gradient-static-ads/SKILL.md"><img src="previews/commercial-imagery-mesh-gradient-static-ads.webp" alt="弥散渐变广告静态图" width="180" /></a> | [**弥散渐变广告静态图**](skills/commercial-imagery-mesh-gradient-static-ads/SKILL.md)<br />给产品图和一句卖点，一次生成弥散渐变风格的 7 尺寸广告静态图与高对比胶囊按钮，支持中英日韩四语并自动核对安全区、文字占比和广告用语。 | `npx skills add skillandhq/creative-skills --skill commercial-imagery-mesh-gradient-static-ads` |
| <a href="skills/commercial-imagery-seventies-warm-scene-mood-images/SKILL.md"><img src="previews/commercial-imagery-seventies-warm-scene-mood-images.webp" alt="七十年代暖调·场景氛围图" width="180" /></a> | [**七十年代暖调·场景氛围图**](skills/commercial-imagery-seventies-warm-scene-mood-images/SKILL.md)<br />给商品实拍和几句文案，输出七十年代暖调的彩虹弧带、日晕、波浪条纹等场景图组，四种比例 PNG/JPG，商品比例与颜色保持原样。 | `npx skills add skillandhq/creative-skills --skill commercial-imagery-seventies-warm-scene-mood-images` |
| <a href="skills/commercial-imagery-pop-color-sale-visual/SKILL.md"><img src="previews/commercial-imagery-pop-color-sale-visual.webp" alt="撞色快闪促销主视觉" width="180" /></a> | [**撞色快闪促销主视觉**](skills/commercial-imagery-pop-color-sale-visual/SKILL.md)<br />用爆炸贴和撞色价签突出限时优惠，核对价格与券码，生成横幅、三种社媒海报、A4/A3 打印 PDF 和活动规则。 | `npx skills add skillandhq/creative-skills --skill commercial-imagery-pop-color-sale-visual` |
| <a href="skills/commercial-imagery-airy-light-restaurant-menu/SKILL.md"><img src="previews/commercial-imagery-airy-light-restaurant-menu.webp" alt="日式清透 · 餐饮菜单" width="180" /></a> | [**日式清透 · 餐饮菜单**](skills/commercial-imagery-airy-light-restaurant-menu/SKILL.md)<br />由单份菜品简报生成日式清透 16:9 电子水牌、A4/A5/A3 出血打印 PDF 与 3:4 手机点单卡，核对价格过敏原并拦截功效宣称。 | `npx skills add skillandhq/creative-skills --skill commercial-imagery-airy-light-restaurant-menu` |

### 社媒图文、轮播与封面（9 款）

LinkedIn / Instagram 轮播、小红书种草图文、微博九宫格与长图、教程封面与长文头图。

| 样片预览 | Skill 名称与交付说明 | 一键安装命令 |
| :---: | :--- | :--- |
| <a href="skills/social-content-bento-cards-community-digest/SKILL.md"><img src="previews/social-content-bento-cards-community-digest.webp" alt="便当格卡片·社群周报长图" width="180" /></a> | [**便当格卡片·社群周报长图**](skills/social-content-bento-cards-community-digest/SKILL.md)<br />把本周社群精华做成便当格卡片周报长图与 3 张 3:4/1:1/LINE/Kakao 分享卡，配群公告文案、数据溯源与隐私核对。 | `npx skills add skillandhq/creative-skills --skill social-content-bento-cards-community-digest` |
| <a href="skills/social-content-marker-sketch-ig-carousel/SKILL.md"><img src="previews/social-content-marker-sketch-ig-carousel.webp" alt="马克笔手绘 · Instagram 知识轮播" width="180" /></a> | [**马克笔手绘 · Instagram 知识轮播**](skills/social-content-marker-sketch-ig-carousel/SKILL.md)<br />给一个知识点和 3–7 个要点，出马克笔手绘风 Instagram 轮播：3:4 与 4:5 PNG、便签标注、配文与可读性检查。 | `npx skills add skillandhq/creative-skills --skill social-content-marker-sketch-ig-carousel` |
| <a href="skills/social-content-chalkboard-mechanism-cards/SKILL.md"><img src="previews/social-content-chalkboard-mechanism-cards.webp" alt="黑板粉笔 · 原理图解卡" width="180" /></a> | [**黑板粉笔 · 原理图解卡**](skills/social-content-chalkboard-mechanism-cards/SKILL.md)<br />把原理说明做成黑板粉笔手绘风原理图解卡：核对部件名与因果方向、拦截悬空节点与自指，一次出 16:9、3:4、4:5、1:1 PNG 与出处清单。 | `npx skills add skillandhq/creative-skills --skill social-content-chalkboard-mechanism-cards` |
| <a href="skills/social-content-corporate-navy-linkedin-carousel/SKILL.md"><img src="previews/social-content-corporate-navy-linkedin-carousel.webp" alt="商务稳重 · LinkedIn 行业洞察轮播" width="180" /></a> | [**商务稳重 · LinkedIn 行业洞察轮播**](skills/social-content-corporate-navy-linkedin-carousel/SKILL.md)<br />给行业数据与出处，出 6–10 页商务稳重深海蓝 LinkedIn PDF 轮播、PNG、16:9 总览图与文案，强制标注来源，由你手动发布。 | `npx skills add skillandhq/creative-skills --skill social-content-corporate-navy-linkedin-carousel` |
| <a href="skills/social-content-mid-century-feature-header/SKILL.md"><img src="previews/social-content-mid-century-feature-header.webp" alt="世纪中期海报 · 深度文章头图" width="180" /></a> | [**世纪中期海报 · 深度文章头图**](skills/social-content-mid-century-feature-header/SKILL.md)<br />给文章标题和核心观点，一次出世纪中期海报风的公众号 2.35:1 与 1:1、note、Naver 头图、引语卡和可粘贴 HTML。 | `npx skills add skillandhq/creative-skills --skill social-content-mid-century-feature-header` |
| <a href="skills/social-content-christmas-social-set/SKILL.md"><img src="previews/social-content-christmas-social-set.webp" alt="圣诞节社媒套图" width="180" /></a> | [**圣诞节社媒套图**](skills/social-content-christmas-social-set/SKILL.md)<br />给活动或祝福简报，按市场生成小红书、Instagram、X、LINE、Kakao 各尺寸的红绿雪白套图和手动发布文案，日期与价格逐项核对。 | `npx skills add skillandhq/creative-skills --skill social-content-christmas-social-set` |
| <a href="skills/social-content-kawaii-cute-rednote-picks/SKILL.md"><img src="previews/social-content-kawaii-cute-rednote-picks.webp" alt="可爱萌系小红书种草图文" width="180" /></a> | [**可爱萌系小红书种草图文**](skills/social-content-kawaii-cute-rednote-picks/SKILL.md)<br />给好物清单和商品照片，生成可爱萌系小红书 3:4 封面、5–8 张交替版式种草内页、预算速览卡与广告法自检四语文案。 | `npx skills add skillandhq/creative-skills --skill social-content-kawaii-cute-rednote-picks` |
| <a href="skills/social-content-bento-cards-tutorial-cover/SKILL.md"><img src="previews/social-content-bento-cards-tutorial-cover.webp" alt="便当格教程视频封面" width="180" /></a> | [**便当格教程视频封面**](skills/social-content-bento-cards-tutorial-cover/SKILL.md)<br />给教程标题和关键截图，一次生成 16:9、9:16、3:4 三画幅便当格卡片封面，步骤数与结果一眼可见，附手机小图可读性报告。 | `npx skills add skillandhq/creative-skills --skill social-content-bento-cards-tutorial-cover` |
| <a href="skills/social-content-weibo-nine-grid-long-image/SKILL.md"><img src="previews/social-content-weibo-nine-grid-long-image.webp" alt="微博九宫格与长图" width="180" /></a> | [**微博九宫格与长图**](skills/social-content-weibo-nine-grid-long-image/SKILL.md)<br />给一个话题和素材，得到微博九宫格 9 张 1:1 图或一张长图，以及话题文案。 | `npx skills add skillandhq/creative-skills --skill social-content-weibo-nine-grid-long-image` |

---

## 想要更多设计风格与行业模板？

本仓库的 36 款 Skill 永久按 **Apache-2.0** 协议开源免费，可自由用于个人与商业交付物制作。

如果你希望在这 4 大场景下解锁更多设计风格（包含磨砂玻璃、瑞士网格、新中式、手账拼贴、日系清透、黑金质感等 **700+ 款持续更新风格**），欢迎访问 **[skilland.app](https://skilland.app/zh?utm_source=github&utm_medium=readme_zh&utm_campaign=creative_skills)**（全站精选支持 **5 次免费试用**，无需绑卡）。

---

## 参与贡献与开源协议

- 欢迎提交 Issue、平台/字体兼容改进或新风格建议，详见 [CONTRIBUTING.md](CONTRIBUTING.md)。
- 本仓库采用 [Apache License 2.0](LICENSE) 开源协议。
