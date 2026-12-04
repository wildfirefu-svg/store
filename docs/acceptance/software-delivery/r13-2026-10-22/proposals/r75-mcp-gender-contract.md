# R-75 草案：MCP 性别契约与 REST 对齐（未应用，待 E 类裁定）

## 问题

`mcp_server.py` 的 `_calc_chart` 把 `gender` 原样交给 `bazi_calculator.compute_chart`；引擎用字符串相等判断
（`bazi_calculator.py:881`、`:1245`：`(is_yang and gender == 'male') or (not is_yang and gender == 'female')`）。
于是任何既不是 `'male'` 也不是 `'female'` 的取值都落到「非阳男」分支，**静默按女命计算**：

| 输入 | 现行结果 |
|---|---|
| `male` | 顺排，起运 8.3 |
| `female` | 逆排，起运 2.1 |
| `男` | **逆排，起运 2.1（错）** |
| `M` | **逆排，起运 2.1（错）** |
| `x` | **逆排，起运 2.1（错，且无任何提示）** |

REST 侧是 FastAPI 的 `pattern="^(male|female)$"`（`api_server.py:432/467/698/711`），非法值直接 422。

## 补丁（`evidence/e661-raw/r75.patch`，1,685 B，仅 mcp_server.py）

1. 新增 `_GENDER_ALIASES`（male/male、m、男、男性 → male；female/f/female、女、女性 → female）；
2. 新增 `_norm_gender()`：未知取值 `raise ValueError`，错误信息说明允许的写法；
3. `_calc_chart` 调用 `compute_chart` 时改用 `_norm_gender(gender)`。

## 隔离验证（e661）

- 补丁版：`男`/`M` → 顺排 8.3（与 `male` 一致）；`x` → `ValueError: gender 只能是 male 或 female（也接受 男/女），收到 'x'`。
- 未补丁版：`男`/`M`/`x` 全部逆排 2.1（静默女命）。
- 现有 `tests/test_entry_consistency.py`（10 例）在两版都通过——它只用合法性别，抓不到本缺陷；
  因此草案附一份新测试 `test_mcp_gender_contract.py`（12 例：4 男别名 / 4 女别名 / 4 非法值）：
  补丁版 12 passed；未补丁版 10 failed / 2 passed。
- 合并后两文件合计：补丁版 22 passed；未补丁版 10 failed / 12 passed。

## 代价与边界

- 改动面仅 MCP 入口 6 行 + 新测试；`compute_chart` 行为不变。
- 行为变化：以前「随便填个值」能出盘（错盘），现在会明确报错——这是修正，但对既有调用方是破坏性变更，
  需要在 MCP 工具文档里写明只接受 male/female（及 男/女）。
- 若某工具依赖 `gender` 做命名（`bazi_name_eval`/`bazi_name_generate`），归一化后传入引擎的仍是 male/female，
  语义与 REST 一致。
