# 待裁定补丁（可直接 `git apply`）

这五份补丁对应 E 项与 §2Q 的裁定点，均**只做一件事**、都在隔离副本里实测过（见各自提案文档）。
本目录的补丁是**按现行工作树重新生成并校验过适用性的版本**——早期留在 `evidence/e6xx-raw/` 里的 diff 是对 `.tmp/…/iso`
路径生成的，不能直接打到仓库（`git apply` 会报 corrupt patch），已明确标注为历史。

## 适用性（2026-12-02，现行工作树）

```
$ for f in proposals/patches/*.patch; do git apply --check "$f"; done
r73-b-data-store-wal-restore.patch            OK
r75-mcp-gender-contract.patch                 OK
r76-offline-dense-embedding.patch             OK
r78-corrupt-db-startup-guard.patch            OK
r82-test-subprocess-encoding.patch            OK
```

## 逐条

| 文件 | 目标 | 语义 | 实测（隔离副本） | 应用后必跑 |
|---|---|---|---|---|
| `r73-b-data-store-wal-restore.patch` | `data_store.py` | restore 删 `-wal/-shm` 遇 `PermissionError` 有界重试（20×50 ms + `gc.collect()`），超时清理 staging 后 `raise` | e630：真活动连接两版都失败但补丁版不留残骸；引用环场景 0.1 s 恢复成功；51 条测试全绿 | `pytest tests/test_data_store.py tests/test_backup_restore.py` |
| `r75-mcp-gender-contract.patch` | `mcp_server.py` | `_GENDER_ALIASES` + `_norm_gender()`：接受 `male/female/m/f/男/女/男性/女性`，非法值 `ValueError` | e661：`男`/`M` 从静默按女命改为顺排；非法值明确报错 | `pytest tests/test_entry_consistency.py` + 新增 12 例草案 |
| `r76-offline-dense-embedding.patch` | `knowledge-base/case_retrieval.py` | 稠密嵌入前先探本地 HF 缓存，未命中即抛错让调用方退回简单匹配；命中则 `HF_HUB_OFFLINE=1` 构造 | e663：冷缓存从 >60 s 重试变为 0.84 s 明确报错；热缓存 7.63 s 正常；端到端 0.93 s 返回 3 条 | `pytest tests/test_case_retrieval*.py` + 冷缓存手测 |
| `r78-corrupt-db-startup-guard.patch` | `data_store.py` | `init_db` 外层 `_init_db_guarded()`：损坏库改名保留 `<db>.corrupt-<ts>`、打印恢复指引、重建空库继续启动 | e662：损坏库从硬崩（health 不通）变为 health 200 且原文件留存；33 条测试通过 | `pytest tests/test_data_store.py` |
| `r82-test-subprocess-encoding.patch` | `tests/test_classic_supply_wiring.py` | 子进程 env 补 `PYTHONIOENCODING=utf-8`、`PYTHONUTF8=1` | e665：仓库内 2 failed → 23 passed；不改产品代码 | 该文件直接跑；再跑全量确认回到 4 条冻结链 |

## 组合注意事项

`r73-b` 与 `r78` 都改 `data_store.py` 顶部，两者各自新增一行 `import gc`。按顺序 `git apply` 两份后会出现两行
`import gc`（ruff 仍 PASS，但建议删掉后加的那一行）。实测：`.tmp/e666/combo/` 依序打两份补丁后 hunk 全部落地
（第二份 Hunk #2 偏移 28 行仍成功）。

## 边界

- 这些补丁只覆盖各自残留的 clear_when 所述范围；不替代全量套件、不替代实机验收。
- 应用前请确认工作树没有新的漂移（`scripts/check_source_identity.py`），应用后重跑 `scripts/record_source_identity.py --apply`。
