# MCP 工具清单（e468）

`mcp_server.py` 用 `@mcp.tool()` 注册的工具面。本清单是 `scripts/check_mcp_tool_inventory.py` 的核对对象：
代码新增/删除工具、状态写错、依据与状态不同源、汇总数字与明细不一致，都会使该门 FAIL。

状态口径：

- `documented`：`docs/user/*.md` 点名了该工具；
- `tested`：`tests/` 里有对该工具的调用（AST 取调用名，注释与字符串不算）；
- `gap`：两者皆无。

| 工具 | 状态 | 依据 |
| --- | --- | --- |
| bazi_paipan | tested | `tests/test_mcp.py` 调用并解析返回 JSON |
| bazi_true_solar_time | tested | `tests/test_mcp.py` 调用并解析返回 JSON |
| bazi_zeri | tested | `tests/test_mcp.py` 调用并解析返回 JSON |
| bazi_liunian | tested | `tests/test_mcp.py` 调用并解析返回 JSON |
| bazi_name_eval | tested | `tests/test_mcp.py` 调用并解析返回 JSON |
| bazi_name_gen | tested | `tests/test_mcp.py` 调用并解析返回 JSON |
| bazi_case_search | tested | `tests/test_mcp.py` 调用并解析返回 JSON |
| bazi_kb_search | tested | `tests/test_mcp.py` 调用并解析返回 JSON |
| bazi_kb_stats | tested | `tests/test_mcp.py` 调用并解析返回 JSON |
| bazi_compare | tested | `tests/test_mcp.py` 调用并解析返回 JSON |

**规模**：10 个工具 → documented 0 / tested 10 / gap 0

- documented: 0
- tested: 10
- gap: 0

## 未登记归属（gap）工具

（当前 0 个：10 个工具都有测试调用。）

## 边界（本清单能证明什么、不能证明什么）

1. `tested` 只证明「`tests/test_mcp.py` 调用了该工具，并把返回的 JSON 解析成功」——
   不证明参数 schema、描述文本、错误分支或检索质量被覆盖。
2. **用户文档覆盖为 0**：`docs/user/`（quickstart / data-and-privacy / known-limitations /
   p11-packaging-checklist）没有任何一篇写出工具名或连接方式，MCP 面目前只靠
   `docs/SYSTEM_ARCHITECTURE.md` 与测试存在。这是事实记录，不是本门判 FAIL 的对象；
   是否把 MCP 使用说明纳入首版，等 G 类裁定（与 58 条 gap 路由的处置同批）。
3. 本门不判断工具是否有用、是否该出现在首版承诺里，只保证「注册集合」与「清单」不许悄悄漂移。
