"""质量门清单里对门禁脚本的「结论宣称」必须与机器现状一致（e482）。

背景：`quality-gates.md` 的 Q/S 行会写「`scripts/verify_release_manifest.py` **ALL PASS 0 warning**」这种结论。
但同一个脚本在 `scripts/run_gate_battery.py` 里可能已经是 known-fail（当前是 R-36：磁盘载荷与
`release-manifest.json` 不符、且载荷早于当前运行时源码）。于是文档说「全过」、电池说「按设计 FAIL」，
两边各有一道自己的门，却没有一道门把它们对起来——e464 起这个矛盾一直存在。

判据：
1. Q/S 行点名的 `scripts/*.py` 必须存在。
2. 门禁类脚本（`scripts/check_*.py`、`scripts/verify_*.py`）必须有一条被登记的运行方式：要么在电池里
   （`GATES` / `SLOW_GATES`），要么在 `verify-scripts-inventory.md` 里被归为 `manual`（那意味着它是
   `AGENTS.md` §9 或 runbook 点名的命令入口）。两边都没有即 FAIL——「引用它当证据」等于引用一个没人跑的东西。
   测量/分析类脚本（`q2_*`、`locator_report.py`、`eval_validator_heuristics.py`、`snapshot_identity.py` 等）
   不在此列——它们是被引用的度量工具，不是门。
3. 行内出现结论宣称（`ALL PASS` / `全部通过` / `0 warning` / `0 failure`）时，该脚本在电池里的预期必须是
   `pass`；预期是 known-fail 就 FAIL。**除非**行内同时写明了这条失败：出现「按设计 FAIL」，或出现该门
   在电池里绑定的那个残留号（如 `known-fail:R-36` 要求行内出现 `R-36`）——顺带提到别的、
   早已结案的残留号（例如已关闭的 R-16）不算交代当前失败。

边界：只核「宣称 vs 电池预期」这一层；数字本身由 `check_quality_gates_numbers.py` /
`check_doc_state_claims.py` 负责，known-fail 该不该被接受也不由本门判断。
"""
from __future__ import annotations

import argparse
import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ACC = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22"

ROW_RE = re.compile(r"^\|\s*(Q\d|S\d+)(?=\s|\|)", re.M)
SCRIPT_RE = re.compile(r"scripts/[A-Za-z0-9_]+\.py")
GATEISH_RE = re.compile(r"^scripts/(check_|verify_)")
CLAIM_RE = re.compile(r"(ALL\s*PASS|全部通过|0\s*warning|0\s*failure|PASS\s*0\s*warning)", re.I)


def battery_expectations(root: Path) -> dict[str, tuple[str, str]]:
    """读电池的 GATES / SLOW_GATES → {脚本路径: (预期, 绑定的残留号或空串)}。"""
    spec = importlib.util.spec_from_file_location("_battery", root / "scripts/run_gate_battery.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    expectations: dict[str, tuple[str, str]] = {}
    for path, expect in getattr(module, "GATES", ()):
        if expect.startswith("known-fail"):
            residue = expect.split(":", 1)[1] if ":" in expect else ""
            expectations[path] = ("known-fail", residue)
        else:
            expectations[path] = ("pass", "")
    for path, expect in getattr(module, "SLOW_GATES", ()):
        expectations.setdefault(path, ("slow", expect.split(":", 1)[1] if ":" in expect else ""))
    return expectations


def manual_scripts(acc: Path) -> set[str]:
    """从 verify-scripts-inventory.md 取被归为 manual 的脚本。"""
    inventory = acc / "verify-scripts-inventory.md"
    if not inventory.exists():
        return set()
    found: set[str] = set()
    for line in inventory.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and re.fullmatch(r"scripts/[A-Za-z0-9_]+\.py", cells[0]) and cells[1] == "manual":
            found.add(cells[0])
    return found


def rows(text: str):
    """按 Q/S 行切块，返回 (行首编号, 该行文本)。"""
    matches = list(ROW_RE.finditer(text))
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        yield m.group(1), text[m.start():end]


def evaluate(acc: Path = DEFAULT_ACC, root: Path = ROOT) -> tuple[list[str], dict[str, int]]:
    gates_doc = acc / "quality-gates.md"
    problems: list[str] = []
    facts = {"rows": 0, "script_refs": 0, "gate_refs": 0, "claims": 0}
    if not gates_doc.exists():
        return [f"缺少 {gates_doc}"], facts

    expectations = battery_expectations(root)
    manual = manual_scripts(acc)
    text = gates_doc.read_text(encoding="utf-8")

    for label, row in rows(text):
        facts["rows"] += 1
        claimed = sorted({m.group(0) for m in CLAIM_RE.finditer(row)}) if CLAIM_RE.search(row) else []
        for script in sorted(set(SCRIPT_RE.findall(row))):
            facts["script_refs"] += 1
            if not (root / script).exists():
                problems.append(f"{label}: 引用的脚本不存在：{script}")
                continue

            declared = expectations.get(script)
            is_gate = bool(GATEISH_RE.match(script))
            if is_gate:
                facts["gate_refs"] += 1
                if declared is None and script not in manual:
                    problems.append(
                        f"{label}: 引用的 {script} 既不在电池（GATES / SLOW_GATES）也没在 "
                        "verify-scripts-inventory.md 里归为 manual——引用一个没人跑、也没被点名的脚本等于没有证据"
                    )
                    continue
            if not claimed:
                continue
            if declared is None:
                # 门禁类已在上面报过；剩下的只有测量/分析类脚本，其「通过」措辞不属本门管辖
                continue

            facts["claims"] += 1
            expect, residue = declared
            if expect == "pass":
                continue
            acknowledged = "按设计 FAIL" in row or (residue and residue in row)
            if acknowledged:
                continue
            detail = f"电池里它的预期是 {expect}" + (f"（{residue}）" if residue else "")
            problems.append(
                f"{label}: 对 {script} 宣称通过（{' / '.join(claimed)}），但{detail}；"
                "要么改成写明失败，要么修到真通过"
            )
    return problems, facts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--acc", type=Path, default=DEFAULT_ACC)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)

    problems, facts = evaluate(args.acc, args.root)
    print(
        f"rows={facts['rows']} script_refs={facts['script_refs']} gate_refs={facts['gate_refs']} "
        f"claims={facts['claims']} problem={len(problems)}"
    )
    for problem in problems:
        print(f"[FAIL] {problem}")
    verdict = "PASS" if not problems else "FAIL"
    print(f"RESULT: {verdict} ({len(problems)} issue(s))")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
