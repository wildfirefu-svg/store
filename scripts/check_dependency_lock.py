"""校验依赖锁与当前解释器环境一致（只读）。

背景：交付包第 2 项要求「依赖身份清单」。仓库根有 `requirements-lock.txt`
（154 条 pin），但此前没有任何地方引用它——锁文件存在却不约束任何东西，
构建时的环境漂移无从发现。本门把「锁 == 当前 .venv」变成判据。

判据：
- 锁文件必须存在且至少 50 条 pin（防空文件假绿）；
- 锁里每条 pin 都必须在当前环境里以同版本安装；
- 当前环境里不允许出现锁外的包（新增依赖必须同步刷新锁）。

用法：
    .venv\\Scripts\\python.exe scripts/check_dependency_lock.py
    .venv\\Scripts\\python.exe scripts/check_dependency_lock.py --lock <path> --json-out <path>
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_LOCK = REPO_ROOT / "requirements-lock.txt"
MIN_LOCKS = 50

_PIN = re.compile(r"^([A-Za-z0-9_.\-]+)==([^\s;]+)")


def normalise(name: str) -> str:
    return name.lower().replace("_", "-")


def parse_pins(lines: list[str]) -> dict[str, str]:
    pins: dict[str, str] = {}
    for line in lines:
        match = _PIN.match(line.strip())
        if match:
            pins[normalise(match.group(1))] = match.group(2)
    return pins


def installed_pins(python: str) -> dict[str, str]:
    proc = subprocess.run(
        [python, "-m", "pip", "freeze"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"pip freeze 失败：{proc.stderr.strip()[:200]}")
    return parse_pins(proc.stdout.splitlines())


def compare(lock: dict[str, str], env: dict[str, str]) -> dict[str, list]:
    missing = sorted(set(lock) - set(env))
    extra = sorted(set(env) - set(lock))
    drift = sorted(name for name in set(lock) & set(env) if lock[name] != env[name])
    return {
        "missing": [(name, lock[name]) for name in missing],
        "extra": [(name, env[name]) for name in extra],
        "drift": [(name, lock[name], env[name]) for name in drift],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="校验 requirements-lock.txt 与当前环境一致")
    parser.add_argument("--lock", default=str(DEFAULT_LOCK), help="锁文件路径")
    parser.add_argument("--python", default=sys.executable, help="用于 pip freeze 的解释器")
    parser.add_argument("--json-out", default=None, help="把明细写到该 JSON 路径")
    args = parser.parse_args(argv)

    lock_path = Path(args.lock)
    problems: list[str] = []
    if not lock_path.is_file():
        print(f"RESULT: FAIL (锁文件不存在：{lock_path})")
        return 1
    lock = parse_pins(lock_path.read_text(encoding="utf-8", errors="replace").splitlines())
    if len(lock) < MIN_LOCKS:
        problems.append(f"锁文件只有 {len(lock)} 条 pin，低于下限 {MIN_LOCKS}")

    try:
        env = installed_pins(args.python)
    except RuntimeError as exc:
        print(f"RESULT: FAIL ({exc})")
        return 1

    diff = compare(lock, env)
    for name, version in diff["missing"]:
        problems.append(f"锁里有但环境未安装：{name}=={version}")
    for name, version in diff["extra"]:
        problems.append(f"环境里有但锁里没有：{name}=={version}")
    for name, locked, actual in diff["drift"]:
        problems.append(f"版本漂移：{name} 锁 {locked} / 环境 {actual}")

    report = {
        "lock": str(lock_path),
        "lock_pins": len(lock),
        "env_pins": len(env),
        "python": args.python,
        "problems": problems,
        "summary": {
            "missing": len(diff["missing"]),
            "extra": len(diff["extra"]),
            "drift": len(diff["drift"]),
        },
    }
    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
        )

    if problems:
        print(f"RESULT: FAIL ({len(problems)} issue(s): " + "；".join(problems[:5]) + ")")
        return 1
    print(
        f"RESULT: PASS (锁 {len(lock)} 条 pin 与当前环境逐条一致："
        f"missing=0 / extra=0 / drift=0)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
