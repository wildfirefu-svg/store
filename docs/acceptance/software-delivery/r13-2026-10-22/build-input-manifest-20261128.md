# 具名构建输入清单（e589，只读生成）

生成：2026-11-28。r289 裁定把「具名构建输入清单」列为新候选构建的前置条件之一——此文件就是那份清单。

## 工具链

- Python **3.14.6**（`G:\project\agent\.venv\Scripts\python.exe`）
- PyInstaller **6.22.3**（用 `python -m PyInstaller`，PATH 无 `pyinstaller`）
- 平台 `win-amd64`

## 源码状态

- `git rev-parse HEAD` = `3226bc8bc41c0f0becff8595eb2982eccbd17c3d`
- 已跟踪修改 **71** / 未跟踪 **1562**（分组见 `submission-plan-20261128.md`）
- `app.spec` sha256 `d1d08c7fe567647b74b64414450b2710f2eca76f2ff7ca2b9fcb59d18f9c3e74`（**未提交**，+30/−5）

## datas（进包资源，逐项独立哈希）

| 源 | 目标 | 文件 | 字节 | sha256（前 16） |
|---|---|---|---|---|
| `templates` | `templates` | 4 | 26,528 | `f014d16eaba7f2b1` |
| `static` | `static` | 27 | 1,242,384 | `4d3df7120a3589bc` |
| `knowledge-base` | `knowledge-base` | 44 | 3,614,186 | `8720f63ecb51057c` |
| `prompts` | `prompts` | 7 | 18,443 | `9d58474220289ed8` |
| `report_to_pdf.py` | `.` | 1 | 21,726 | `54e74cb49e3abc76` |
| `config.py` | `.` | 1 | 5,239 | `9a84bc37102a034f` |
| `tests/benchmark_charts` | `tests/benchmark_charts` | 52 | 585,000 | `2d230b3b41d08891` |

合计 **136** 文件 / **5,513,506** B（约 5.3 MiB）。

## hiddenimports

29 项，可解析 **29**，不可解析 **0**。

其中 **7** 项落在 `knowledge-base/`（靠 spec 的 `pathex` 解析）：`zeri`、`liunian_calendar`、`name_analysis`、`name_wuxing_data`、`case_retrieval`、`bazi_kb`、`hehun`

## excludes（18 项）

`tests`、`docs`、`reports`、`quality`、`tools`、`scipy`、`pandas`、`playwright`、`pytest`、`pip`、`setuptools`、`tkinter`、`torch`、`transformers`、`sentence_transformers`、`chromadb`、`onnxruntime`、`sklearn`

## 边界

- 不含「用哪份源码」的结论——那由 A 项四组提交顺序决定；此表只列当前工作树的实际输入。
- 不含签名与时间戳（未授权）、不含构建产物哈希（构建后才产生）。
- 只读采集：未运行 PyInstaller、未改 spec、未提交。
