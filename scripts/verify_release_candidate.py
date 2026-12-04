"""发布候选载荷的一键核验链（重建后跑这一条，全部绿才算载荷合格）。

四个步骤都是既有只读检查，这里只负责按顺序跑、汇总、给出非零退出码：

  1. `verify_release_manifest.py`   —— 载荷是否早于运行时源码 / 清单是否对得上
  2. `verify_payload_auth_fix.py`   —— 载荷是否真的包含会话鉴权修复（C8）
  3. `check_secret_leaks.py --payload-only` —— 载荷内是否泄漏凭据
  4. 载荷身份清单                    —— 顶层 exe 的 bytes/sha256 + 文件数与总字节

用法：
  .venv/Scripts/python.exe -X utf8 scripts/verify_release_candidate.py
  ... --payload dist/XuanJiZi --json-out .tmp/rc.json

退出码 0 = 四步全绿；1 = 有步骤失败（逐个打印）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable


def run_step(name: str, args: list[str]) -> dict:
    proc = subprocess.run([PY, "-X", "utf8", *args], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    tail = [ln for ln in (proc.stdout or "").splitlines() if ln.strip()][-3:]
    return {"name": name, "argv": args, "exit": proc.returncode, "tail": tail,
            "stderr": (proc.stderr or "").strip()[:400]}


def payload_identity(payload: Path) -> dict:
    exe = payload / (payload.name + ".exe")
    files = [p for p in payload.rglob("*") if p.is_file()]
    total = sum(p.stat().st_size for p in files)
    ident = {"files": len(files), "bytes": total}
    if exe.is_file():
        data = exe.read_bytes()
        ident["exe"] = exe.name
        ident["exe_bytes"] = len(data)
        ident["exe_sha256"] = hashlib.sha256(data).hexdigest()
    return ident


def summarize(steps: list[dict], ident: dict) -> dict:
    failed = [s["name"] for s in steps if s["exit"] != 0]
    return {
        "payload": ident,
        "steps": steps,
        "failed": failed,
        "result": "PASS" if not failed else "FAIL",
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--payload", default=str(ROOT / "dist" / "XuanJiZi"))
    ap.add_argument("--json-out", default="")
    args = ap.parse_args(argv)
    payload = Path(args.payload).resolve()

    steps = [
        run_step("release_manifest", ["scripts/verify_release_manifest.py"]),
        run_step("payload_auth_fix", ["scripts/verify_payload_auth_fix.py", "--payload", str(payload)]),
        run_step("payload_secret_scan", ["scripts/check_secret_leaks.py", "--payload-only",
                                         "--payload", str(payload)]),
    ]
    ident = payload_identity(payload)
    report = summarize(steps, ident)

    for step in steps:
        mark = "PASS" if step["exit"] == 0 else "FAIL"
        print(f"[{mark}] {step['name']} (exit={step['exit']})")
        for line in step["tail"]:
            print(f"       {line}")
    print(f"payload files={ident['files']} bytes={ident['bytes']} "
          f"exe_sha256={ident.get('exe_sha256', '-')}")
    print(f"RESULT: {report['result']}"
          + (f" (failed: {', '.join(report['failed'])})" if report["failed"] else ""))

    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"json={out}")
    return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
