# 字体说明（Fonts）

本款优先使用以下免费开源（SIL OFL）字体，离线检查 `--check-env` 会自动扫描系统字体目录、用户字体目录以及当前工作区 `./fonts/`（也可用 `--fonts-dir <目录>` 追加路径）：

1. **Noto Sans SC**（常规 400、粗体 700）：简体中文正文、分节要点与微博界面文字；备选 `Source Han Sans SC`。
2. **Noto Serif SC**（半粗 600、粗体 700）：报刊杂志风与暖调生活手账风大标题；备选 `Source Han Serif SC` 或 `Noto Sans SC`。
3. **IBM Plex Sans**（400、600、700）：英文/双语标题与标签；备选 `Inter`、`Noto Sans`、`DejaVu Sans`。
4. **Cascadia Mono**（400、700）：九宫格编号（`01–09`）、数字指标与技术参数标签；备选 `IBM Plex Mono`、`JetBrains Mono`、`DejaVu Sans Mono`。

如果运行 `--check-env` 提示缺少某个字重，只需把对应 `.ttf` / `.otf` 文件放进当前工作区的 `./fonts/` 目录即可自动识别，无需管理员安装。
