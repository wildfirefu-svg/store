#!/usr/bin/env python
"""F1–F11 矩阵「已有」行的现场重跑门（e677）。

表的其余部分由 `check_f_completion_matrix.py` 做结构核对（行数/状态词/证据可解析），
但 `已有` 的含义是「验收判据在自动化层面成立」——结构门不跑用例，状态就会随代码漂移。

本门只做一件事：把 `已有` 行引用的 `tests/*.py` 取出来合起来跑一遍，要求全绿。
`部分` / `缺失` 行不参与（它们的缺口是人工判定或未实现，跑分不等于转正）。

判据：
1. 矩阵里必须存在至少一行 `已有`（否则无事可跑，判 FAIL，防止空转）；
2. 每行 `已有` 至少要解析到一个 `tests/` 下的文件；
3. 解析出的文件合起来跑 pytest 必须 rc=0 且 collected > 0。

边界：只证明这些用例当前通过，不判断用例是否足以支撑该行的验收判据（那是独立审核的活）。
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MATRIX = "docs/acceptance/software-delivery/r13-2026-10-22/f1-f11-completion-matrix.md"
STATUS_DONE = "已有"
ROW = re.compile(r"^\|\s*(F\d+)\s*\|([^|]*)\|([^|]*)\|([^|]*)\|", re.MULTILINE)
TEST_PATH = re.compile(r"`(tests/[A-Za-z0-9_./-]+\.py)")


def rows(text: str) -> list[dict]:
    out: list[dict] = []
    for m in ROW.finditer(text):
        out.append({"id": m.group(1), "name": m.group(2).strip(), "status": m.group(3).strip(),
                    "tests": TEST_PATH.findall(m.group(4))})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--matrix", default=MATRIX)
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--json-out")
    args = ap.parse_args()

    issues: list[str] = []
    path = REPO / args.matrix
    if not path.is_file():
        print(f"RESULT: FAIL (矩阵不存在: {args.matrix})")
        return 1
    parsed = rows(path.read_text(encoding="utf-8"))
    if len(parsed) != 11:
        issues.append(f"矩阵应解析出 11 行，实得 {len(parsed)}")
    done = [r for r in parsed if r["status"] == STATUS_DONE]
    if not done:
        issues.append("没有任何『已有』行可跑——门会空转，判 FAIL")
    files: list[str] = []
    for r in done:
        if not r["tests"]:
            issues.append(f"{r['id']} 为『已有』但未引用任何 tests/*.py")
        for t in r["tests"]:
            if not (REPO / t).is_file():
                issues.append(f"{r['id']} 引用不存在的用例文件: {t}")
            elif t not in files:
                files.append(t)

    result = {"rows": len(parsed), "done_rows": [r["id"] for r in done], "test_files": files,
              "issues": list(issues), "pytest": None}
    if not issues:
        cmd = [args.python, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--no-header", *files]
        proc = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=1800)
        tail = [ln for ln in proc.stdout.splitlines() if ln.strip()][-1:] or [""]
        result["pytest"] = {"rc": proc.returncode, "tail": tail[0]}
        if proc.returncode != 0:
            issues.append(f"{len(files)} 个用例文件未全绿（rc={proc.returncode}）：{tail[0]}")

    result["issues"] = issues
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                                       encoding="utf-8", newline="\n")
    if issues:
        for i in issues:
            print(f"[FAIL] {i}")
        print(f"RESULT: FAIL ({len(issues)} issue(s); done_rows={','.join(r['id'] for r in done) or '-'} files={len(files)})")
        return 1
    print(f"RESULT: PASS (『已有』{len(done)} 行 / {len(files)} 个用例文件全绿：{result['pytest']['tail']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
