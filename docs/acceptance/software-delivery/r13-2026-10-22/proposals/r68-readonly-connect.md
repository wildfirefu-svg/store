# R-68 选项 (a) 方案与实施回执（e563 拟案 → 2026-11-27 裁定批准 → e565 实施）

**状态：已实施（源码）。** 安装版（r130 载荷）仍是旧行为，等新构建后按 e565 口径复验。裁定未采纳本页原 `if os.path.exists(...)` 的写法——文件缺失时退回普通连接会静默建空库，改为「缺库直接抛 `KnowledgeBaseUnavailableError`」，见下节「按裁定调整」。

对应残留：R-68（`knowledge-base/bazi_kb.py:63` `_connect()` 一律读写连接）
裁定请求：`adjudication-request-20261119-r156.md` §2O

## 拟改（仅查询路径，`build()` 保留读写连接）

```diff
--- a/knowledge-base/bazi_kb.py
+++ b/knowledge-base/bazi_kb.py
@@ def _connect(self):
     def _connect(self):
-        conn = sqlite3.connect(self.db_path)
+        # R-68: 只读打开已存在的库，避免查询路径改写被跟踪的产物
+        if self._readonly and os.path.exists(self.db_path):
+            uri = f"file:{Path(self.db_path).as_posix()}?mode=ro"
+            conn = sqlite3.connect(uri, uri=True)
+        else:
+            conn = sqlite3.connect(self.db_path)
         conn.row_factory = sqlite3.Row
         return conn
```

配套：`__init__` 增加 `readonly: bool = True` 形参存为 `self._readonly`；`build()` 前把
`self._readonly` 置 False（或 build 内直接用专用写连接）。

## 为何这么改而不是「记得先复制」

- 复制依赖人的记性；连接形态是代码事实，改完写不进去就是写不进去。
- 只读 URI 在文件不存在时不会建空库，顺手消除「路径写错 → 悄悄建空库 → 查询为空」这条老坑
  （e533/e535 都踩过）。

## 已验证（不含源码改动，`.tmp/e563` 实验）

| 检查 | 结果 |
|---|---|
| 读写连接对副本 INSERT | 成功，文件哈希改变（危险基线成立） |
| `file:...?mode=ro&uri=True` 读取 | 976 行正常读出 |
| 同一连接尝试建表 | `sqlite3.OperationalError: attempt to write a readonly database` |
| 只读连接前后哈希 | 不变 |

证据：`evidence/e563-raw/ro-poc.txt`、`ro-poc.json`、`readonly-poc.py`。

## 应用后需一并做的事

1. 新增断言测试：打开默认库只做 `search_*`，跑前跑后 `knowledge-base/bazi_kb.db` 的 sha256 不变。
2. 7 处以默认库实例化 `BaziKnowledgeBase()` 的调用点复跑：`api_server.py:543`、`mcp_server.py:144`、
   `knowledge-base/search.py:206`、`scripts/p081_exec_runner.py:78`、`tests/test_bazi_kb_paths.py:44/63`、
   `tests/test_kb_query_semantics.py:33`。
3. 回归：kb/API 相关测试 + 电池 56 门。

## 边界

- 本方案不改 `build()` 的写路径，不改数据库结构，不动受保护数据。
- 未应用、未提交；应用前需 E 类授权与「源码修复/安装版验收分开登记」的既有口径。

## 按裁定调整（2026-11-27-codex-e563-adjudication.md）

1. 查询始终只读 URI；缺库抛 `KnowledgeBaseUnavailableError`（类属性 `knowledge_base_unavailable=True`），
   调用方能区分「打开失败」与「查询零命中」；`/api/kb/search`、`/api/kb/stats` 对该异常返回 503
   `{'error': 'knowledge_base_unavailable'}`。
2. `build()` 用 `_write_connect()` 专用写连接，`try/finally` 释放；构建前先关只读连接，
   「查询 → 构建 → 查询」后最后一次查询仍只读。
3. 全部验证在副本上完成，`knowledge-base/bazi_kb.db` 前后 sha256 均为
   `3bed354c0bf9b67c9ddf7a1d8b0a1d8037a6cb2a97f10f3a4f8b3feb24d968d6`。

实施回执：`evidence/e565-raw/ro-impl.txt`（URI、写入被拒、缺库抛错、build 释放写连接）、
`tests.txt`（134 passed）、`ruff-mypy.txt`、`offline-entry.txt`。

