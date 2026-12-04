# 交付入口点覆盖（P11 打包 / 交付形态）

本表由 `scripts/check_entry_point_coverage.py`（第 41 道门）核对：某个交付入口
一旦没有任何测试引用或没有任何文档入口，本表与门就必须一起变红。它只回答
「有没有人引用」，不回答「引用它的测试断言得好不好」。

- entry_points: 3
- covered: 3
- partial: 0
- bare: 0

| 入口 | 状态 | 依据 |
| --- | --- | --- |
| `api_server.py` | covered | tests/ 多处引用 + `README.md:48` 启动命令 |
| `mcp_server.py` | covered | tests/test_mcp.py + `README.md:51` 启动命令 |
| `desktop_app.py` | covered | tests/test_desktop_app.py（e470 新增，此前零引用）+ `docs/user/quickstart.md:12` |

## 为什么加这张表（e470）

`desktop_app.py` 是 goal 要的桌面交付形态，负责「双击即用」：起本地服务、等 9 秒健康检查、
建 1400×900 窗口。但到 e470 为止，`tests/` 与 `scripts/` 里**一次都没有**出现
`desktop_app` —— 它不在快速启动流里（那是 REST 的 flow），也不在任何门里。
也就是说：把健康检查从 30 次改到 1 次、把端口写死 8000、把 `--server-only` 分支删掉，
全量套件与 40 道门都会保持绿色。

处置：补 `tests/test_desktop_app.py`（6 条：基础路径、`start_server()` 参数、`--server-only`
不建窗口、健康检查 30 次失败仍建窗口且参数正确、一次成功即停、端口来自 `config.API_PORT`），
再加本门把「入口点裸奔」变成可检出的失败。

## 边界

- 「tests/ 引用」用 AST 取 `import` / `from ... import` 与以该文件名结尾的字符串字面量；
  注释与 docstring 里提到不算。
- 「文档入口」只认 `docs/user/*.md` 与 `README.md` 里出现的文件名；写进 runbook 或
  acceptance 文档不算用户可见入口。
- 本门不判断入口本身是否正确，也不覆盖 `auto_analyzer.py`、`api_save_feedback` 这类
  内部模块——它们不是交付形态。
