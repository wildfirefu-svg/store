# r71-phase8-candidate 生成命令记录（Round 79 归档，r77 §6.4）

生成器：`tools/r73_build_candidate_chain.py`（原文副本，sha256 见 evidence-index e104 artifacts）

完整命令（Round 73 实际执行，cwd=仓库根）：

```bash
PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe .tmp/r73_build_candidate_chain.py
```

前置条件与边界（r71 phase8 复核许可）：
- 新目录 `r71-phase8-candidate/`，显式路径传参，禁默认 main；
- 冻结历史（docs/phase8/marriage-capability/ 冻结产物与 manifest）与生产 DB（knowledge-base/bazi_kb.db）零写入；
- 源库只读打开（mode=ro）；snapshot_db 要求 dst 不存在（存在则脚本退出，不 unlink 覆盖）；
- run_equivalence / run_probe 双跑输出至候选目录新文件（排他创建）。

依赖模块：docs/phase8/marriage-capability/p8_kb_snapshot.py（snapshot_db/run_equivalence/PROBE_QUERIES）、
docs/phase8/marriage-capability/p8_probe.py（run_probe）、p8_freeze.py 未调用（再冻结仪式未执行）。
