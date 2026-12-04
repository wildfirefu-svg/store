# R-72 拟改方案（未应用）

生成：2026-11-27，e582（Round 286）。状态：**未应用**，等 §2S 裁定。
依据：e578 根因（`desktop_app.py:49` `os.chdir(BASE_PATH)` + `simple_match` 按 CWD 拼路径）、
e579 类边界（整个交付面仅此一处 CWD 依赖）、e580 代价（基准盘 52 文件 / 585,000 B / 零新依赖）。

## 1. 源码改动（2 处）

### 1.1 `knowledge-base/case_retrieval.py:558`

```diff
     for bm in BENCHMARK_CASES:
-        chart_path = f'tests/benchmark_charts/{bm["id"]}_{bm["name"]}.json'
+        chart_path = os.path.join(BENCHMARK_DIR, f'{bm["id"]}_{bm["name"]}.json')
         if not os.path.exists(chart_path):
             continue
```

### 1.2 同文件顶部新增一个常量（与 `build_index()` 现有写法一致）

```diff
 BIN = ...
+
+# R-72：基准盘按模块位置解析，不依赖进程 CWD（冻结版会 chdir 到 BASE_PATH）
+BENCHMARK_DIR = os.path.join(
+    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
+    'tests', 'benchmark_charts')
```

`build_index()` 在 `case_retrieval.py:668-671` 已有等价写法，本方案只是把它提成常量给两处共用。

## 2. 打包改动（1 行，`app.spec`）

```diff
     datas=[
+        ('tests/benchmark_charts', 'tests/benchmark_charts'),
```

不加这一行，改完路径仍然返回空——`_internal/tests/benchmark_charts` 不存在（e580 已核）。

## 3. 影响面（e582 只读核查）

| 入口 | 是否受影响 | 说明 |
|---|---|---|
| REST `/api/tools/case/search` | 是 | `api_server.py:1561-1566` → `CaseRetriever.retrieve` → 回退 `simple_match` |
| MCP | 否 | `mcp_server.py` 无 case 检索工具（0 命中） |
| CLI `python knowledge-base/case_retrieval.py` | 否（在仓库根运行） | 仓库根下 CWD 相对路径本就成立 |

即：冻结版里受影响的面是**一个端点**，不是一组功能。

## 4. 应用后怎么验（按此顺序，全部可离线）

1. `tests/` 相关单测：`python -m pytest tests/test_kb_case_retrieval*.py -q`（若有）；
2. 源码侧同输入对照：`CaseRetriever().retrieve(<chart_json>, 3)` 在**非仓库目录**下启动仍返回 ≥1；
3. 新构建后：`/api/tools/case/search` 返回非空，且 `_internal/tests/benchmark_charts` 存在（52 文件）；
4. 回归：`/api/tools/{zeri,liunian,name/gen,name/eval,hehun}` 仍 200（e577 基线）。

## 5. 边界

- 只解决「基准盘找不到」；chroma 语义检索仍不可用（依赖被 `excludes`），回退路径是简单匹配——这一点必须在用户文档里说清，
  否则用户以为「案例检索」是语义级，实际是「日主五行 + 月支 + 强弱」加权。
- 不改 `retrieve()` 的 `mode` 语义，不改 `BENCHMARK_CASES` 数据。
