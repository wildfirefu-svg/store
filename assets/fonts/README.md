# assets/fonts —— 随包字体目录（已放入 OFL 字体）

`report_to_pdf.py` 生成 PDF 时按以下顺序取字体：

1. **随包字体（本目录）**：`xuanjizi-header.ttf`（标题）/ `xuanjizi-header.otf`、
   `xuanjizi-body.ttf`（正文）/ `xuanjizi-body.otf`，源码态读仓库根 `assets/fonts/`，
   PyInstaller 打包后读 `sys._MEIPASS/assets/fonts/`（`app.spec` datas 已登记）。
2. 系统字体回退：Windows `simhei/simkai/simfang`，Linux Noto CJK。

## 当前字体

- `xuanjizi-header.ttf` / `xuanjizi-body.ttf`：Noto Sans SC 可变字体实例化后的
  `wght=700`（标题）与 `wght=400`（正文）静态字重，改名为 "XuanJiZi Sans"
  （PostScript 名 `XuanJiZiSans-Bold` / `XuanJiZiSans-Regular`）。许可证见
  `LICENSE-NotoSansSC.txt`（SIL Open Font License 1.1）。
- 仅包含 `.ttf` 单字重文件（fpdf2 不支持 `.ttc` 集合字体）；只放允许随包分发的
  OFL 等开源字体，文件名须用上列约定名，并同时保留 `LICENSE-*` 文本。

当前状态：随包字体已就位，PDF 生成优先使用本目录字体；系统字体路径仅作回退。
