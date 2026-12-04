# R-78 草案：库文件不可读时给可读提示并保住原文件（未应用，待 E 类裁定）

## 问题

`data_store.py` 在模块导入时直接 `init_db()`；库文件损坏时 `PRAGMA journal_mode=WAL` 抛
`sqlite3.DatabaseError: file is not a database`（e642），指针指向 `data_store.py:2249`，
进程带着 traceback 退出，桌面端表现为「窗口根本起不来」，用户看不到任何可操作信息，
也拿不到「原文件还在、可以找回数据」的提示。

## 补丁（`evidence/e662-raw/r78.patch`，2,177 B，仅 data_store.py）

1. 新增 `_init_db_guarded()`：调 `init_db()`，捕获 `sqlite3.DatabaseError`；
2. 把原库文件改名保留为 `<db>.corrupt-<YYYYmmdd-HHMMSS>`——Windows 上文件可能仍被 sqlite 句柄占用，
   所以先重试 20 次（`gc.collect()` + 50 ms），仍不行就退回「把字节拷到备份文件、再把原文件清空」，
   保证数据不丢、库文件重新变成合法空库；
3. 打印一条可操作的提示（原文件在哪、怎么用 `.pre-restore-*` 快照恢复），然后重建空库继续启动；
4. 若连「保住原文件」都做不到（例如路径是目录），抛 `RuntimeError`，信息里带路径与恢复线索；
5. 模块导入处 `init_db()` → `_init_db_guarded()`。

## 隔离验证（e662）

同一套 `api_server.py` + `data_store.py` 复制两份，只改补丁版的 `data_store.py`：

| 场景 | 未补丁 | 补丁 |
|---|---|---|
| 库文件是 100 行文本 | 启动失败、`/api/health` 不通、无备份 | **启动成功、health 200、原文件保留为 `bazi.db.corrupt-20261202-101441`** |
| 库不存在 | 正常建库 | 正常建库 |
| 零字节库 | 正常初始化 | 正常初始化 |

`tests/test_data_store.py` 33 passed（补丁版）。

## 代价与边界

- 行为变化：以前损坏即崩，现在「保住原文件 + 起一个空库」。对有备份的用户是救命的，
  但**不能替代恢复**——空库里没有旧数据，提示里写明了去哪找备份/快照。
- 只覆盖 `sqlite3.DatabaseError`；磁盘满、目录只读等 `OSError` 仍按原样抛出（信息里带路径）。
- 与 R-73（restore 期间删 -wal 失败）不冲突：那是恢复路径，这是启动路径。
