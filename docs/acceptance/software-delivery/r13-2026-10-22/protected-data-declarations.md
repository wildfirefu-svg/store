# 受保护数据产物的改动声明（e483）

`AGENTS.md` §4 写明「不要修改」被跟踪的数据产物；金标准快照 `tests/fixtures/**/*.json` 与
`tests/test_charts.json` 同属此列。本表是 `scripts/check_protected_data.py`（第 48 道门）的唯一声明面：
凡受保护路径与 `HEAD` 字节不同，必须在此具名，写清变化类型、依据与指向的仍 open 的残留。

**本表不构成批准。** 下面的 11 条（节气表 1 份 + 命盘金标准集 1 份 + 9 份排盘快照）全是「已发生、未裁定」的事实记录，统一挂在 **R-44**（受保护数据与金标准
被改动且无具名裁定）下；处置（恢复原字节，或按裁定重生成并留证）属 C 类待裁定项。

## 声明表

| 路径 | 变化 | 依据 | 残留 |
|---|---|---|---|
| knowledge-base/solar_terms.json | content | 136,751 B → 181,064 B（节气表延伸到 2101 年），属被跟踪知识数据修改，未裁定 | R-44 |
| tests/test_charts.json | content | 36,583 B → 40,676 B，命盘金标准集被改写/扩充，未裁定 | R-44 |
| tests/fixtures/bazi_calculator_snapshots/e2e_female_1988.json | content | 15,169 B → 16,116 B（+947 B），快照重生成 | R-44 |
| tests/fixtures/bazi_calculator_snapshots/e2e_female_2000.json | content | 14,930 B → 15,868 B（+938 B），快照重生成 | R-44 |
| tests/fixtures/bazi_calculator_snapshots/e2e_male_1993.json | content | 15,155 B → 16,099 B（+944 B），快照重生成 | R-44 |
| tests/fixtures/bazi_calculator_snapshots/e2e_solar_my.json | content | 14,350 B → 15,303 B（+953 B），快照重生成 | R-44 |
| tests/fixtures/bazi_calculator_snapshots/e2e_zi_hour.json | content | 15,008 B → 15,838 B（+830 B），快照重生成 | R-44 |
| tests/fixtures/bazi_calculator_snapshots/shensha_female_1988.json | content | 1,433 B → 1,518 B（+85 B），快照重生成 | R-44 |
| tests/fixtures/bazi_calculator_snapshots/shensha_male_1993.json | content | 1,885 B → 1,990 B（+105 B），快照重生成 | R-44 |
| tests/fixtures/bazi_calculator_snapshots/shensha_solar_my.json | content | 1,188 B → 1,258 B（+70 B），快照重生成 | R-44 |
| tests/fixtures/bazi_calculator_snapshots/ziwei_male_1993.json | content | 5,586 B → 5,869 B（+283 B），快照重生成 | R-44 |

## 为什么不只是「行尾差异」

逐文件用 `git show HEAD:<path>` 与工作树字节比对，`\r\n` 归一后仍不相等——11 个受保护路径都是**内容变化**，
不是编辑器换行符造成的假脏（11 个受保护路径全部是内容变化）。`git` 的 CRLF 警告只是附带现象。

## 同批变动但不在本门范围的两个代码文件

- `knowledge-base/bazi_kb.py`（14,504 B → 16,331 B，+1,827 B）：知识库读取/导出逻辑，属代码，走常规测试与代码评审面。
- `tests/fixtures/bazi_calculator_snapshots/regenerate.py`（1,341 B → 1,694 B，+353 B）：快照重生成脚本；
  **它和 10 份快照同时变化**，这正是「金标准跟着产品输出一起动」的形态——R-44 的处置必须先判断快照是否仍然独立。

## 门怎么用

```
python scripts/check_protected_data.py
protected=13 declared=13 content=13 eol=0
RESULT: PASS
```

改动了受保护路径却没有在这张表里具名 → FAIL；声明了但工作树已与 HEAD 一致（陈旧声明）→ FAIL；
变化类型写错、依据过短、残留已结案 → 各自 FAIL。
