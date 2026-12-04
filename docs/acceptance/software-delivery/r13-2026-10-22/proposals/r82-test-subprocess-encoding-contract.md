# 提案：R-82 测试子进程编码契约（未应用）

- 目标：让 `tests/test_classic_supply_wiring.py` 在仓库惯例调用下（不依赖外层环境变量）全绿。
- 改动范围：仅测试文件，一处；不动产品代码。
- 依据：e665（`evidence/e665-raw/codec-pairing.txt`、`summary.json`）。
  - 仓库内常规调用 2 failed / 21 passed；
  - 仓库内外层设 `PYTHONIOENCODING=utf-8` → 23 passed；
  - 隔离副本（`.tmp/e665/iso`）打上本补丁 → 22 passed / 1 failed，剩余那条在补丁前的同一副本也失败（副本缺件），仓库内通过。

## 补丁

```diff
--- a/tests/test_classic_supply_wiring.py
+++ b/tests/test_classic_supply_wiring.py
@@ -290,6 +290,8 @@
 
     env = dict(os.environ)
     env.pop("BAZI_CLASSIC_SUPPLY", None)
+    env["PYTHONIOENCODING"] = "utf-8"
+    env["PYTHONUTF8"] = "1"
     proc = subprocess.run(
         [sys.executable, "-B", "-c", PROBE.format(root=str(ROOT))],
         cwd=str(ROOT), env=env, capture_output=True, text=True,
```

## 应用后应做

1. 仓库内直接跑该文件 → 期望 23 passed（不设任何外层环境变量）；
2. 跑全量非 E2E → 期望回到 4 条冻结链（R-04 / R-05 / R-66×2）；
3. 登记新证据并把 R-82 置 resolved（clear_when 见 residue-registry）。
