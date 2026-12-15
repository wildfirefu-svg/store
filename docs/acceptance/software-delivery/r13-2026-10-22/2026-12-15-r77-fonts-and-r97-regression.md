# R-97 行为级回归实跑与 R-77 随包 OFL 字体置入（2026-12-15，e718）

- 日期：2026-12-15（第 351 批，e718，round 420）
- 事项：R-97 行为级回归用例实跑结案；R-77 按开源方案在 `assets/fonts/` 置入 OFL 字体与许可
- 状态：R-97 置 `resolved`；R-77 追加 progress 保持 `open`（待下次具名构建核验）

## 1. R-97（行为级回归用例）

- 用例：`tests/test_r97_empty_four_pillars_e2e.py`（已随 v1.1 提交 42261a7c 入库）。
- 实跑：`PYTHONUTF8=1 .venv/Scripts/python.exe -m pytest tests/test_r97_empty_four_pillars_e2e.py -q` → **2 passed**（4.83 s，隔离 SQLite 临时库，空/缺字段 `four_pillars` 触发渲染并断言空态且零 pageerror）。证据：`evidence/e718-raw/r97-e2e.log`。
- 结论：满足 `clear_when`（行为级前端回归用例跑通），R-97 置 resolved。

## 2. R-77（随包 OFL 字体）

- 上游源：`C:\Windows\Fonts\NotoSansSC-VF.ttf`（17,773,244 B，SHA-256 `763146584cf0710223441356b4395e279021b0806c196614377a7a0174ae074a`，SIL OFL 1.1，可变字重 100–900）。
- 派生：fontTools `instantiateVariableFont` 分别实例化 wght=400（正文）与 wght=700（标题），删除可变字体表并改名为 **XuanJiZi Sans**（PostScript 名 `XuanJiZiSans-Regular` / `XuanJiZiSans-Bold`），避免使用保留字体名 "Source"。
  - `assets/fonts/xuanjizi-body.ttf`：10,596,520 B，SHA-256 `a02525641527fca6ef8817600783f860e4f115bcb64e8689b23e9f815d803a5f`
  - `assets/fonts/xuanjizi-header.ttf`：10,586,036 B，SHA-256 `705ef0f10f2cbab2e6d8a96d7cd3acf7555e3ea5bb419c59c51577b72443ded1`
- 许可：`assets/fonts/LICENSE-NotoSansSC.txt`（4,857 B，OFL 1.1 全文 + 上游版权声明 + 派生修改/改名声明），随 `app.spec` datas 一并打包。
- 回归：`tests/test_report_to_pdf_v11.py` 新增随包字体实际嵌入与许可保留 2 个用例，文件 **18 passed**；样例 PDF 2 页仅嵌入 `/MPDFAA+XuanJiZiSans` 与 `/MPDFAA+XuanJiZiSansBold`，中文可提取，无 SimHei/SimKai。证据：`evidence/e718-raw/r77-fonts.txt`、`evidence/e718-raw/pdf-sample.pdf`。
- 边界：r142 载荷（20261215r142）构建时授权明确暂不放 OFL 字体，当前 `dist/XuanJiZi` 尚未含本目录字体；R-77 保持 open，`clear_when` 的「重建载荷后核对字体资源」须在下次具名构建后补证。

## 3. 未做 / 未授权

- 未重建 r143 或任何载荷（需用户另行具名授权）；未提交、未推送（提交须用户明示）。
- 未修改真实用户库；测试均在临时目录/临时库完成。
