# R-32 重建用例逐项复核表（e460 / round 167）

**为什么有这张表**：e451 轮编辑 `tests/test_verify_quickstart_flow.py` 时用 `t[:t.index(标记)]` 截断，把记在同一文件尾部的 8 个既有用例连同追加片段一起删掉；该文件当时**未被 git 跟踪**、`.pyc` 已被同次 pytest 覆盖、`git fsck` 无悬挂对象，原件无法恢复。重建依据是 `.pytest_cache/v/cache/nodeids` 里的 25 个用例名与对被测脚本 `scripts/verify_quickstart_flow.py` 的重新阅读，因此**重建版不是原字节**，R-32 在独立审核逐条确认前保持 open。

**这张表能证明什么、不能证明什么**

- 能证明：8 个原节点名现在都有同名或等价节点；每个节点提出的约束都能追到被测脚本里的真实代码位置；正例与负例两侧都跑得动（不是只靠「跑过」）。
- **不能证明**：重建版的断言强度与原版逐字相同。原版的注释、变量名、断言顺序、以及是否有被删掉的第七条断言，都无法从 nodeids 恢复。审核方若要求「与原版等价」，只能接受现状或要求重跑历史产物。

**复核命令**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_verify_quickstart_flow.py -q          # 24 passed
.venv\Scripts\python.exe -m pytest tests/test_verify_quickstart_flow.py -q --collect-only   # 24 nodes
```

## 逐项对表

| # | 原节点名（删除前） | 现节点名与参数化 | 对应真实义务（代码位置） | 正例 | 负例 |
|---|---|---|---|---|---|
| 1 | `test_as_list_normalizes_shapes` | `test_as_list_normalizes_shapes` | `scripts/verify_quickstart_flow.py:88-95` `_as_list()` 只接受 `list[dict]` 且每项有非空唯一 `chart_id`；`GET /api/charts` 的空/畸形响应不得被当成「成功且为空」 | 合法列表原样返回（`is` 同一对象） | 由 #7 的 6 个参数承担 |
| 2 | `test_invalid_chart_list_is_never_empty_success` | `test_invalid_chart_list_is_never_empty_success[None]`、`[bad1]`…`[bad5]`（共 6 节点） | 同上：`None`、缺 `chart_id`、空 `chart_id`、重复 id、非字符串 id 都必须 `ValueError`，而不是静默返回空列表 | 无（此条只做否决） | 6 个参数即 6 个负例；参数 id 是 pytest 的索引名 `bad1…bad5`，**不是**语义名，读参数表才知道具体形态 |
| 3 | `test_endpoint_regex_extracts_method_and_path` | 同名 | `DOC_ENDPOINT_RE`（`scripts/verify_quickstart_flow.py`）决定「文档里写了哪些端点」；正则漏抽一个就整份文档契约失效 | 一行里两个反引号端点都抽出方法+路径 | 未抽到的形态没有单独负例——这是重建版的已知弱点 |
| 4 | `test_gap_detection_reports_missing_endpoint` | 同名 | `doc_script_gaps(documented)`：文档提到但 `EXERCISED` 没有 → 必须进缺口清单 | 文档两项、脚本一项 → 只报差的那项 | 用 monkeypatch 改 `documented_endpoints()` 制造缺口 |
| 5 | `test_documented_endpoints_are_all_exercised` | 同名 | `documented_endpoints() ⊆ EXERCISED`（e451 前失败的那条即此契约） | 现场 `gaps == []` | 契约一旦被文档领先就失败（这正是 e451 发现 auth 三端点的那条） |
| 6 | `test_current_documented_endpoints_have_planned_actions` | 同名 | 同上但用集合差断言，报错信息更具体 | 相同 | 相同 |
| 7 | `test_script_covers_core_documented_flows` | 同名 | 用户文档的 10 条核心流程（建盘/列表/取数/导出/备份/恢复/审计/登录三件）必须都在 `EXERCISED` 里 | 现场 10 条全在 | `core - EXERCISED` 非空即失败 |
| 8 | `test_endpoint_obligation_uses_observed_successful_requests` | 同名 | 「声明被跑到」必须由**真实观测**支撑：`REQUEST_TRACE` 的模板集合 ⊆ `EXERCISED`，且没有 5xx | 走完整流程后模板全在声明内、无 5xx | 任一请求 5xx 或出现未声明模板即失败 |

## 与其它残留的关系

- R-32 由本表**收窄**（从「8 个用例没了」变成「重建版断言强度是否等于原版，待独立审核逐条确认」），不因本表关闭。
- 同轮 R-33（`os.replace` 目录改名瞬态 WinError 5）已按 e458 §3 边界修：有界重试、失败保留现场、不回退 `shutil.move`，离线复现 3 passed。
