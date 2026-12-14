# 2026-12-14 — S1 供给身份对齐重算（topic_kw_map 8→10 项）

日期：2026-12-14（Asia/Shanghai）。事项：`SUPPLY_ID` 由已签字的 `51ae7363…`（1,275 B）对齐重算为 **`ecf621d33cbbefc0af6cdda5d21c78bc38a96a2904b48cd97009ca655c3662db`（1,276 B）**。

性质：**工程对齐重算记录**（供给身份换代），不是新的用户定值签字，也不是产品最终人工验收。授权依据：用户 m09175「按默认推进」批准的 v1.1 九项升级批次 C 项 5，方案中明示「供给身份升级已获批准（topic_kw_map 旧 8 项 `51ae7363…` → 当前 10 项 `ecf621d3…`，用 `scripts/build_classic_supply_manifest.py --write`）」。

## 1. 为什么必须重算

12-10 签字（ADJ-2026-12-10-001，见 [2026-12-10-classic-supply-id-signoff.md](2026-12-10-classic-supply-id-signoff.md)）钉住的是当时 `api_server.py` 里 **8 项** `topic_kw_map`。其后 v1.1 之前的修复包为合婚与深度报告补齐了检索词，线上表扩为 **10 项**（新增 `hehun`、`deep_report` 两键），而模块常量未随之更新：

```
python scripts/build_classic_supply_manifest.py
FAIL 1276 B / ecf621d3…
  - SUPPLY_MANIFEST_JSON 字节不一致
  - SUPPLY_MANIFEST_BYTES 期望 1276，模块写 1275
  - SUPPLY_ID 期望 ecf621d3…，模块写 51ae7363…
```

契约 §1 要求清单绑定「实际用于选择的同一份输入」。签字值与线上表脱钩期间，`51ae7363…` 已不能再作为现行供给身份引用。

## 2. 本次落定

| 项 | 值 |
|---|---|
| 旧身份（12-10 签字） | 1,275 B / `51ae73630a23c449101131819f58e4ffee81820e995b244633ff5b09322068cd`（topic_kw_map 8 项 / 296 B / `a97da766…`） |
| 现行身份（本记录） | 1,276 B / `ecf621d33cbbefc0af6cdda5d21c78bc38a96a2904b48cd97009ca655c3662db`（topic_kw_map 10 项） |
| 唯一变化成员 | `topic_kw_map`：新增 `hehun`、`deep_report`（与 `api_server.py` 线上字面量逐字节一致，AST 提取） |
| 其余 6 成员 | 逐字节不变（rules×2 / chapter×2 / excluded_rule_ids 40 / chapter_corrections 7） |

写入路径：`scripts/build_classic_supply_manifest.py --write` → `WROTE 1276 B / ecf621d3…（7 成员）`，写回后 `verify_manifest()` 复核 True；随后默认 `--check` → `OK 1276 B / ecf621d3…（7 成员）`。

## 3. 与 D1–D4 签字项的关系

D1 排除集 40、D2 语料快照 2312、D3 算法半身随签（`ALGO_PARAMS_SHA=87170ea5…`，309 B）、D4 raw 确认不绑——**四项口径均不受本重算影响**，继续沿用 12-10 签字。本记录只换代 `SUPPLY_ID` 一项：自本日起开态记录可引用的现行供给身份为 `ecf621d3…`；`51ae7363…` 转为历史签字值（原件 2026-12-10-classic-supply-id-signoff.md 保留不动，作为该次签字的历史记录）。

## 4. 测试与执行面

- 同步字面量：`tests/test_classic_supply_identity.py`（SUPPLY_ID 断言 ×3、BYTES 1275→1276）、`tests/test_classic_supply_wiring.py`（token 前缀断言 ×1）。
- 实测：`tests/test_classic_supply_identity.py + test_classic_supply_wiring.py + test_kb_query_semantics.py` → **52 passed**。
- 未执行：未改 `api_server.py` 检索逻辑与数据文件（10 项表本来就是线上现状，本重算只是让身份承认它）；未改 excluded/chapter 成员；未启用开关（`BAZI_CLASSIC_SUPPLY` 仍默认关闭）；开关/决策链的产品接线变化属 v1.1 批次 C 其余子项，另行落地。
- 遗留声明不变：冻结 2373 仍不在本工作树、`chapter_corrections` 条数不可独立复算、子平无 provenance.json——12-10 §5 的缺口清单继续有效。

## 5. 复现

```bash
PYTHONUTF8=1 G:/project/agent/.venv/Scripts/python.exe scripts/build_classic_supply_manifest.py          # OK 1276 B / ecf621d3…
PYTHONUTF8=1 G:/project/agent/.venv/Scripts/python.exe -m pytest tests/test_classic_supply_identity.py tests/test_classic_supply_wiring.py tests/test_kb_query_semantics.py -q   # 52 passed
```
