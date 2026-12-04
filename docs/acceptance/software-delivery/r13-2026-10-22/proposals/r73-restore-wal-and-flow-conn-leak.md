# R-73 修法提案：恢复流程的 `-wal` 清理 + 快速启动流辅助函数的连接泄漏（E 类，**未应用**）

**状态**：草案，未改任何源码。应用属 E 类最小源码修改，须具名授权（AGENTS §14 与既有裁定一致）。
**来源**：e608（round 312）审计 `tests/test_verify_quickstart_flow.py` 时实测到现场红，见
`evidence/e608-raw/r32-mutation-audit.md` §4、`evidence/e608-raw/wal-lock-repro.txt`。

## 1. 现象

```
.venv\Scripts\python.exe -m pytest tests\test_verify_quickstart_flow.py -q    # rc=1
E  PermissionError: [WinError 32] 另一个程序正在使用此文件，进程无法访问。: ...\bazi_data.db-wal
   data_store.py:2221
1 failed, 24 passed
```

同一文件在 e607 全量套件里是绿的 —— 差的只是 GC 时机，所以它是**偶发**，不是每次都红。

## 2. 机制（已最小复现）

- `with sqlite3.connect(p) as conn:` **只提交/回滚，不关闭连接**。`scripts/verify_quickstart_flow.py:102`
  （`_db_snapshot`）与 `:115`（`_seed_fixture`）都这么写，句柄留到 GC 才释放（复现 A1–A3：`gc.collect()` 后才可 unlink）。
- 连接被外部引用保活时 `gc.collect()` 也不释放（B1–B2），只有显式 `close()` 才释放（B3）。
- `data_store.py:2216-2223`（R-39 的原子换入段）在 `os.replace` 前删 `-wal`/`-shm`，只吞 `FileNotFoundError`。
  只要进程内还有任何活动库连接，这个 unlink 必抛 `PermissionError`（C1），恢复在换入前中断、`staging` 文件残留
  （旧库本身完整，不是数据损坏，但恢复失败且证据文件堆积）。
- 对照：只把两处 `with` 换成显式 `close()`（副本），同一冷启动跑 **25 passed**（`fix-leak-check.txt`）。

## 3. 建议的最小改动（三处，互相独立）

### 补丁 A：`scripts/verify_quickstart_flow.py` 两处连接改为显式关闭（修泄漏本身）

```diff
--- a/scripts/verify_quickstart_flow.py
+++ b/scripts/verify_quickstart_flow.py
@@ -99,7 +99,8 @@
 def _db_snapshot(path, chart_id):
-    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as conn:
+    conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
+    try:
         conn.row_factory = sqlite3.Row
@@ -112,7 +110,13 @@
         return result
+    finally:
+        conn.close()
 
 
 def _seed_fixture(db, chart_id):
-    with sqlite3.connect(db) as conn:
+    conn = sqlite3.connect(db)
+    try:
         conn.execute("PRAGMA foreign_keys=ON")
@@ -121,6 +125,9 @@
                          [(f"fixture-{i}",) for i in range(205)])
+        conn.commit()
+    finally:
+        conn.close()
```

（`commit()` 必须补：`with` 块原本负责提交，换成 try/finally 后不提交就 close = 数据丢失。）

- 影响面：`_db_snapshot` 被 `_check_backup`/`exercise_flow` 多处调用；`_seed_fixture` 只在 `exercise_flow` 里用一次。
  两处都只在测试/验证路径上，不改产品行为。
- 复跑：`pytest tests/test_verify_quickstart_flow.py -q` 应为 25 passed（已用副本验证）。

### 补丁 B：`data_store.py` 的 `-wal/-shm` 清理容忍瞬时占用（修恢复流程的脆弱点，R-73 本体）

```diff
--- a/data_store.py
+++ b/data_store.py
@@ -2213,10 +2213,19 @@
     # 活动库是 WAL 模式：换入新文件后，旧库的 -wal/-shm 与本文件不再配对，
     # 留着会让 SQLite 读到上一个库的日志，必须一并清掉。
     for suffix in ("-wal", "-shm"):
         stale = f"{DB_PATH}{suffix}"
-        try:
-            os.unlink(stale)
-        except FileNotFoundError:
-            pass
+        for attempt in range(20):
+            try:
+                os.unlink(stale)
+                break
+            except FileNotFoundError:
+                break
+            except PermissionError:
+                # 同进程里还有别的连接（桌面端/聊天线程/测试辅助）握着句柄：
+                # 先催一把 GC，再退避重试；20×50ms 仍不释放才让恢复失败。
+                gc.collect()
+                time.sleep(0.05)
+        else:
+            raise
```

- 需要 `import gc`（data_store.py 当前未导入）。
- 取舍：**不**改成"吞掉 PermissionError 继续换入"——旧 `-wal` 与新文件不配对，SQLite 会拿旧日志恢复新库，
  这是数据风险，比"恢复失败并报错"更糟。宁可重试后失败。
- 替代方案（更保守，零行为改动）：保持现状，只在用户文档与已知限制里写明"恢复前请关闭其他打开该库的窗口"。
  若审核方偏好这个，本条按"记录为已知限制"关闭。

### 补丁 C（可选，R-32 相关）：文档端点集合的下界断言

`tests/test_verify_quickstart_flow.py` 当前没有"文档解析出 0 条端点"的护栏（e608 §3：把
`documented_endpoints()` 变成空集后 #5/#6 全绿）。补一条：

```python
def test_documented_endpoint_set_is_not_empty():
    flow = _contract_module()
    documented = flow.documented_endpoints()
    assert len(documented) >= 12, f'docs/user 只解析出 {len(documented)} 个端点，正则或文档被改坏？'
    assert ('GET', '/api/health') in documented or ('POST', '/api/chart') in documented
```

（下界取当前实测值的下限；`N` 用实测数写入，不拍脑袋。）这条只在补丁 A 之后有意义——否则红的是泄漏。

## 4. 应用后的验证清单

1. `pytest tests/test_verify_quickstart_flow.py -q` → 25 passed（补丁 C 后 26）。
2. `pytest -m "not e2e" -q` 全量非 E2E 复跑，确认没有别的用例依赖旧的 `with` 语义（预计只影响本文件）。
3. `scripts/verify_smoke.py`、`scripts/verify_runtime.py` 复跑（恢复路径在运行时用例里被覆盖）。
4. `python scripts/run_gate_battery.py`。
5. 若要实证 R-73：在 `.tmp` 临时库上开一个连接再调 `restore_from`，确认重试窗口内成功、超时后报
   `PermissionError` 且 `staging` 文件被清理（当前实现超时后 `staging` 残留）。

## 5. 未做的事

- 未改 `data_store.py`、未改 `scripts/verify_quickstart_flow.py`、未改测试文件（三者都在哈希登记范围内，
  应用时必须同步 `revise_artifact_hashes.py` + `refresh_rolling_hashes.py`）。
- 未把补丁 B 的 `staging` 残留清理写进补丁（属同一处，但会让 diff 变大；授权时一并决定要不要做）。
