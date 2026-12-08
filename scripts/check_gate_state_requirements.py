#!/usr/bin/env python3
"""把「干净克隆里哪些门能跑」固化成可核验表（e702）。

R-74 的干净克隆复验（e701）给出两个结论：验证体系确实在库里、克隆里能跑；但 62 门
电池在克隆里是 **30 pass / 32 fail**，32 条失败的真实原因是「输入是刻意不入库的台账
本体、证据目录与 dist/ 产物」，不是代码缺陷。那份结论此前只存在于 findings 文档的
散文里——门集一变、或某条失败换了个原因，没有任何门会发现文档已经开始撒谎。

本门把逐门分类固化成 `gate-state-requirements.json`，并核验：

1. 表的门集必须**严格等于**电池 `GATES`（不多不少；`GATES` 增删必须同步改表）；
2. `clone_ready=true` ⟺ `clone_status=pass`；`false` 的门必须写 `reason_kind` 与
   `reason`，且 `reason_kind` 必须是表内 `reason_kinds` 已声明的类目；
3. `declared_totals` 必须等于逐门计数（30/32 这类数字不能手写之后与表脱钩）；
4. `SLOW_GATES` 必须逐门出现在 `slow_gates` 里并写明能否在克隆里跑；
5. 给了 `--clone-report`（电池 `--json-out` 的副本）时，逐门实测状态必须与表一致——
   这一步把「分类」变成可证伪的断言，而不是一次性的叙述。

退出码：0 全部通过；1 有 FAIL 项；2 配置/读取错误。
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACC = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22"
DEFAULT_MANIFEST = ACC / "gate-state-requirements.json"
STATUSES = {"pass", "fail"}


def _battery(root: Path):
    spec = importlib.util.spec_from_file_location("_battery_for_state", root / "scripts/run_gate_battery.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _as_list(value, name: str, problems: list[str]) -> list[dict]:
    if not isinstance(value, list):
        problems.append(f"{name} 必须是列表，实际 {type(value).__name__}")
        return []
    rows = []
    for index, item in enumerate(value):
        if not isinstance(item, dict):
            problems.append(f"{name}[{index}] 必须是对象，实际 {type(item).__name__}")
            continue
        rows.append(item)
    return rows


def check(
    manifest_path: Path = DEFAULT_MANIFEST,
    gates: tuple[tuple[str, str], ...] | None = None,
    slow_gates: tuple[tuple[str, str], ...] | None = None,
    clone_report: Path | None = None,
) -> tuple[list[str], dict]:
    """→ (failures, info)。gates/slow_gates 省略时从 run_gate_battery 读。"""
    problems: list[str] = []
    info: dict = {}
    if gates is None or slow_gates is None:
        battery = _battery(ROOT)
        gates = gates if gates is not None else getattr(battery, "GATES", ())
        slow_gates = slow_gates if slow_gates is not None else getattr(battery, "SLOW_GATES", ())
    try:
        data = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"分类表读不出来：{exc}"], info
    if not isinstance(data, dict):
        return [f"分类表顶层必须是对象，实际 {type(data).__name__}"], info

    kinds = data.get("reason_kinds")
    if not isinstance(kinds, dict) or not kinds:
        problems.append("reason_kinds 必须是非空对象（否则 reason_kind 是自由文本，无法核）")
        kinds = {}

    rows = _as_list(data.get("battery_gates"), "battery_gates", problems)
    by_script: dict[str, dict] = {}
    for row in rows:
        script = row.get("script")
        if not isinstance(script, str) or not script.strip():
            problems.append("battery_gates 有一条缺 script")
            continue
        if script in by_script:
            problems.append(f"{script}: 在分类表里重复登记")
            continue
        by_script[script] = row

    declared = [rel for rel, _ in gates]
    missing = sorted(set(declared) - set(by_script))
    extra = sorted(set(by_script) - set(declared))
    for rel in missing:
        problems.append(f"{rel}: 在电池 GATES 里但分类表未登记——门集变了，分类表必须同步")
    for rel in extra:
        problems.append(f"{rel}: 分类表里有但电池 GATES 没有——陈旧条目会把「已删的门」算进总数")

    for rel, row in by_script.items():
        status = row.get("clone_status")
        ready = row.get("clone_ready")
        if status not in STATUSES:
            problems.append(f"{rel}: clone_status 只能是 pass/fail，实际 {status!r}")
            continue
        if not isinstance(ready, bool):
            problems.append(f"{rel}: clone_ready 必须是布尔值，实际 {type(ready).__name__}")
            continue
        if ready != (status == "pass"):
            problems.append(f"{rel}: clone_ready={ready} 与 clone_status={status} 矛盾（可跑却不通过 / 不可跑却通过）")
        if not ready:
            kind = row.get("reason_kind")
            reason = row.get("reason")
            if kind not in kinds:
                problems.append(f"{rel}: reason_kind={kind!r} 不在 reason_kinds 已声明的类目里")
            if not isinstance(reason, str) or not reason.strip():
                problems.append(f"{rel}: 不可克隆跑的门必须写 reason（否则「需本地状态」只是标签）")
        elif row.get("reason_kind") or row.get("reason"):
            problems.append(f"{rel}: 已标为克隆可跑，却仍写 reason/reason_kind——表述自相矛盾")

    ready_n = sum(1 for row in by_script.values() if row.get("clone_ready") is True)
    local_n = sum(1 for row in by_script.values() if row.get("clone_ready") is False)
    info.update(gates=len(by_script), clone_ready=ready_n, needs_local_state=local_n)

    totals = data.get("declared_totals")
    if not isinstance(totals, dict):
        problems.append("declared_totals 必须是对象（表头数字不能缺）")
    else:
        expect = {"battery_gates": len(by_script), "clone_ready": ready_n, "needs_local_state": local_n}
        for key, want in expect.items():
            got = totals.get(key)
            if got != want:
                problems.append(f"declared_totals.{key}={got!r}，逐门计数是 {want}——文档里的 30/32 已与表脱钩")

    slow_rows = _as_list(data.get("slow_gates"), "slow_gates", problems)
    slow_by_script = {row.get("script"): row for row in slow_rows if isinstance(row.get("script"), str)}
    for rel, _expect in slow_gates:
        row = slow_by_script.get(rel)
        if row is None:
            problems.append(f"{rel}: 在电池 SLOW_GATES 里但 slow_gates 未登记")
            continue
        if row.get("clone_status") not in STATUSES:
            problems.append(f"{rel}: slow_gates 的 clone_status 只能是 pass/fail，实际 {row.get('clone_status')!r}")
        if not isinstance(row.get("clone_ready"), bool):
            problems.append(f"{rel}: slow_gates 的 clone_ready 必须是布尔值")
    for rel in sorted(set(slow_by_script) - {path for path, _ in slow_gates}):
        problems.append(f"{rel}: slow_gates 里有但电池 SLOW_GATES 没有——陈旧条目")

    if clone_report is not None:
        try:
            report = json.loads(Path(clone_report).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            problems.append(f"克隆实测报告读不出来：{exc}")
            report = None
        if isinstance(report, dict):
            observed = {}
            for gate in (report.get("facts") or {}).get("gates") or []:
                if isinstance(gate, dict) and isinstance(gate.get("script"), str):
                    observed[gate["script"]] = gate.get("status")
            info["observed"] = len(observed)
            for rel, row in sorted(by_script.items()):
                got = observed.get(rel)
                if got is None:
                    problems.append(f"{rel}: 克隆实测报告里没有这门的结果（报告不完整，不能当证据）")
                elif got != row.get("clone_status"):
                    problems.append(f"{rel}: 实测 {got} 与分类表 {row.get('clone_status')} 不符——分类已被实测推翻")
    return problems, info


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    ap.add_argument("--clone-report", default=None, help="电池 --json-out 的副本，用于逐门比对")
    args = ap.parse_args(argv)
    try:
        problems, info = check(Path(args.manifest),
                               clone_report=Path(args.clone_report) if args.clone_report else None)
    except Exception as exc:  # noqa: BLE001 - 配置错按退出码 2 报
        print(f"CONFIG ERROR: {exc}")
        return 2
    if "gates" in info:
        print(f"门集：{info['gates']} 门（电池 GATES）；克隆可跑 {info['clone_ready']} / 需本地状态 {info['needs_local_state']}")
    if "observed" in info:
        print(f"克隆实测报告逐门比对：{info['observed']} 门")
    if problems:
        for problem in problems:
            print(f"[FAIL] {problem}")
        print(f"RESULT: FAIL ({len(problems)} issue(s))")
        return 1
    print("RESULT: PASS (分类表与电池门集、逐门计数、克隆实测一致)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
