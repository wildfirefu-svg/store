#!/usr/bin/env python
"""把两条核心正确性检查接进每轮门禁电池。

`scripts/verify_chart_acceptance.py`（D0–D4：官方锚点、iztro 全量、节气、纪日干支）与
`scripts/generate_solar_terms.py --check`（节气表与官方源对表）都只打印 `[PASS]` 段落和
`SUMMARY: ALL PASS`，没有电池要求的 `RESULT:` 行，所以此前只能靠人记得手动跑。引擎或节气表
一旦回归，其余门可以全绿而这两件已经错了。本门只做两件事：跑它们、按 rc 与关键标记给结论。

用法（在仓库根）：
    .venv\\Scripts\\python.exe -X utf8 scripts/check_chart_correctness.py
末行为 `RESULT: PASS/FAIL …`，供 `scripts/run_gate_battery.py` 解析。

边界：本门只证明这两个脚本当前 rc=0 且打印了各自的通过标记；不重算锚点，也不替代
`tests/` 里针对排盘函数的用例。
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKS = (
    # 报告默认写 docs/acceptance/chart-core-<date>.md，于是每跑一次电池就把一份被跟踪文档改成
    # 脏的（并把当时 HEAD 写进去），工作树永远静不下来；这里改写到 .tmp/，门只读、不改仓库。
    ("scripts/verify_chart_acceptance.py", ("--report", ".tmp/chart-acceptance-report.md"),
     "SUMMARY: ALL PASS"),
    ("scripts/generate_solar_terms.py", ("--check",), "现有文件校验： PASS"),
)


def main() -> int:
    failures: list[str] = []
    for script, args, marker in CHECKS:
        path = ROOT / script
        if not path.is_file():
            failures.append(f"{script}: 不存在")
            continue
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", str(path), *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=600,
        )
        out = (proc.stdout or "") + (proc.stderr or "")
        marker_hit = any(marker in line for line in out.splitlines())
        if proc.returncode != 0:
            failures.append(f"{script}: rc={proc.returncode}")
        elif not marker_hit:
            failures.append(f"{script}: 未打印通过标记「{marker}」")
    if failures:
        print("RESULT: FAIL (" + "; ".join(failures) + ")")
        return 1
    print(f"RESULT: PASS ({len(CHECKS)} 项核心正确性检查 rc=0 且打印通过标记)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
