# assets/fonts —— 随包字体目录（机制先行，字体后补）

`report_to_pdf.py` 生成 PDF 时按以下顺序取字体：

1. **随包字体（本目录）**：`xuanjizi-header.ttf`（标题）/ `xuanjizi-header.otf`、
   `xuanjizi-body.ttf`（正文）/ `xuanjizi-body.otf`，源码态读仓库根 `assets/fonts/`，
   PyInstaller 打包后读 `sys._MEIPASS/assets/fonts/`（`app.spec` datas 已登记）。
2. 系统字体回退：Windows `simhei/simkai/simfang`，Linux Noto CJK。

## 放入字体时须遵守

- 只放 **OFL（SIL Open Font License）等允许随包分发的开源字体**，推荐
  Noto Sans SC / Noto Serif SC / 霞鹜文楷等；文件名必须用上列约定名。
- 同时放入该字体的 `LICENSE-*` 文件（OFL 要求保留许可文本），例如
  `LICENSE-NotoSansSC.txt`。许可文件会随 datas 一并打包，不影响字体加载。
- 放入后无需改代码：`report_to_pdf.py` 的
  `FONT_CANDIDATES_HEADER/FONT_CANDIDATES_BODY` 会在下次运行时自动优先命中；
- 只放 `.ttf`/`.otf`（fpdf2 不支持 `.ttc` 集合字体）。

当前状态：本目录暂无字体文件，PDF 生成走系统字体回退路径（机制已验证）。
