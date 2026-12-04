# R1 内置农历后端退役 — 授权批次材料（只读准备，未执行）

生成：2026-10-23T13:40+08:00 · 运行目录 r13-2026-10-22 · 依据 D01/R1（2026-10-22-mvp-decisions.md §6，用户已采纳）与 goal §4/§5

## 1. 现状证据（本批新取）

| 维度 | 结果 | 证据 |
| --- | --- | --- |
| D1 内置后端 vs L2 全量 | **2315 fail**（3381 检查/2315 案例），长期红 | e50（exit 1） |
| D2 生产后端 iztro vs L2 边缘抽样 | 444 案例 0 fail | e50 |
| **D2 生产后端 iztro vs L2 全量** | **2315 案例 / 4630 检查 / 0 fail** | e51（D1 仍 FAIL，D2 full PASS） |
| D0/D3/D4 | 全 PASS（13 锚点 / 节气 1080+2160 / 纪日 4319） | e50/e51 |
| 生产路径无回退 | `lunar_calendar.py:22 _ALLOW_BUILTIN_FALLBACK = False` | 静态核对 |

**结论：2315 个参考案例已可由生产后端全量承接（0 fail），退役的技术前提成立；剩余动作是删除死代码与迁移测试/快照/门禁，属机械变更。**

## 2. 引用面清单（拟修改的全部 tracked 文件）

1. `lunar_calendar.py` — 删 `_ALLOW_BUILTIN_FALLBACK`（:22）、:82-94 回退分支、`_builtin_solar_to_lunar`（:161-213）、`_builtin_lunar_to_solar`（:215-260）及专用内部表；`solar_to_lunar`/`lunar_to_solar` 直连 `_call_iztro`，iztro 失败显式抛错（D01：无跨解释器探测、无静默回退）。
2. `scripts/verify_chart_acceptance.py` — 删 `_builtin_only`（:48-57）与 D1 builtin 跑法（:101-102,210-211）；D1 改为固定登记行「RETIRED：历史 2315 例 FAIL 保留分母，已转 D2 全量」（不删历史报告、不冒充 PASS）；D2 默认 `full`（2315 全量）并保留失败分类。
3. `tests/bazi_snapshot_helper.py` — `freeze_lunar_backend`（:24-27）改为钉定 iztro（`_IZTRO_PYTHON` 不再置 None）；`save_snapshot` `_meta.lunar_backend` 改 `'iztro_py==0.3.5'`。
4. `tests/fixtures/bazi_calculator_snapshots/regenerate.py`（:13 同步）+ 重生成 5 个快照 json（e2e×5）；diff 预期为空或极小，逐字段 review 后提交。
5. `tests/test_lunar_calendar_backend.py` — 改断言：无 builtin 符号、默认且唯一后端为 iztro、失败显式报错。
6. `scripts/gate_conftest_plugin.py` — wrap spec（:99）`("_builtin_solar_to_lunar","_builtin_lunar_to_solar")` 精简为仅 `_call_iztro`（现有 `not callable` 容错使删除不致崩，但应同步清理）。
7. `tests/test_clean_workspace_gate.py` — 内部 fake builtin 桩为测试自造、不依赖真实模块符号，仅核对引用真实 `lunar_calendar` 符号的用例后按需微调。

不触碰：`knowledge-base/*.json`、`tests/case_db.json`、`data/*.json`、`benchmark/**`、其他 worktree。

## 3. 拟执行命令序列（授权后）

```powershell
$TaskPython = 'G:\project\agent\.venv\Scripts\python.exe'
git status --porcelain   # 先留工作树身份（已有大量未提交改动，不 stash/reset）
# 按 §2 逐文件最小修改…
& $TaskPython -m pytest tests/test_lunar_calendar_backend.py tests/test_bazi_snapshots.py -q
& $TaskPython scripts/verify_chart_acceptance.py --iztro-mode full   # 预期：D1=RETIRED 登记、D2 full 2315 PASS、exit 0
& $TaskPython scripts/verify_smoke.py
& $TaskPython -m ruff check .
& $TaskPython scripts/affected_tests.py
```

证据全部落 r13 evidence/（e52 起），台账同步更新。

## 4. 风险与回滚

- 全部改动在工作树内、未提交；`git diff -- <file>` 可逐文件回退，不使用 reset/stash。
- 快照重生成若出现非预期 diff：停止提交，逐字段定性（数据错/引擎错/参考错）后另批裁定，不改参考答案。
- e51 已证 iztro 全量 0 fail，故预期无功能回归；唯一语义变化是「iztro 异常不再有内置兜底」——这正是 D01 要求的 fail-closed。

## 5. 请求裁定项

1. 批准 §2 清单内 tracked 文件修改（含 5 个快照 json 重生成）。
2. 确认 D1 处置口径：RETIRED 登记（保留 2315 fail 历史分母与 e50 证据），不删除、不改判 PASS。
