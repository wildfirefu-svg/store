"""`verify_*.py` 清单门：每个校核脚本必须被明确归类，不许无声地烂在目录里。

存在理由（e465）：`scripts/verify_release_manifest.py` 是 P11 要求「构建后必须跑」的
核对器，却从未进入门禁电池，于是载荷漂移、载荷早于源码都没人发现；同类风险还有
`verify_spec_closure.py`（PyInstaller hiddenimports 闭包）也从未被任何自动化跑过。
目录里共有 18 个 `verify_*.py`，其中 5 个（`verify_spec_closure` / `verify_solar_terms_independent`
/ `verify_report_quality_gate` / `verify_final_anchor` / `verify_baziqa_stage1_gate`）在
`AGENTS.md` 与 runbook 里一次都没被提到。

判据：
1. `verify-scripts-inventory.md` 必须覆盖每一个 `scripts/verify_*.py`，双向一致
   （磁盘有而清单无 = FAIL；清单有而磁盘无 = FAIL）。
2. 归类只能是 `battery` / `manual` / `on-demand`：
   - `battery`：必须真的出现在 `scripts/run_gate_battery.py` 的 `GATES` 里；
   - `manual`：脚本体必须在 `AGENTS.md` 或验收 runbook 里被点名（否则「手动步骤」不存在）；
   - `on-demand`：必须写明需要什么输入/凭据才会跑（空说明 = FAIL）。
3. 同一脚本不许写两行。
"""
from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path

DEFAULT_ROOT = Path(__file__).resolve().parents[1]
ACC_REL = Path("docs/acceptance/software-delivery/r13-2026-10-22")
INVENTORY = "verify-scripts-inventory.md"
BATTERY = "scripts/run_gate_battery.py"
DOC_NAMES = ("AGENTS.md", "docs/acceptance/software-delivery/r13-2026-10-22/acceptance-verification-runbook.md")

ROW_RE = re.compile(r"^\|\s*`?(scripts/verify_[A-Za-z0-9_]+\.py)`?\s*\|")
KINDS = {"battery", "manual", "on-demand"}


def scripts_on_disk(root: Path) -> set[str]:
    return {f"scripts/{p.name}" for p in sorted((root / "scripts").glob("verify_*.py"))}


def battery_gates(root: Path) -> set[str]:
    """只读模块级 `GATES` 的实际元组，不扫注释、也不把 `SLOW_GATES` 算成每轮跑（e466）。"""
    tree = ast.parse((root / BATTERY).read_text(encoding="utf-8"))
    for node in tree.body:
        targets = []
        value = None
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            targets, value = [node.target], node.value
        elif isinstance(node, ast.Assign):
            targets, value = node.targets, node.value
        if not any(isinstance(t, ast.Name) and t.id == "GATES" for t in targets):
            continue
        if isinstance(value, (ast.Tuple, ast.List)):
            return {
                elt.elts[0].value
                for elt in value.elts
                if isinstance(elt, ast.Tuple)
                and elt.elts
                and isinstance(elt.elts[0], ast.Constant)
                and isinstance(elt.elts[0].value, str)
            }
    raise ValueError(f"{BATTERY} 里没有模块级 GATES 元组，无法判定哪些门每轮跑")


def doc_text(root: Path) -> str:
    return "\n".join((root / name).read_text(encoding="utf-8") for name in DOC_NAMES if (root / name).is_file())


def parse_inventory(path: Path) -> tuple[dict[str, tuple[str, str]], list[str], list[str]]:
    """按脚本行先认行、再解析类别（e466）：类别拼写不合词表也要报出来，而不是当没这行。"""
    rows: dict[str, tuple[str, str]] = {}
    dups: list[str] = []
    bad_cells: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        m = ROW_RE.match(line)
        if not m:
            continue
        name = m.group(1)
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        kind = cells[1].strip("` ") if len(cells) > 1 else ""
        note = cells[2] if len(cells) > 2 else ""
        if len(cells) < 2:
            bad_cells.append(f"{name}: 这一行没有归类列")
            continue
        if name in rows:
            dups.append(name)
        rows[name] = (kind, note)
    return rows, dups, bad_cells


def evaluate(root: Path = DEFAULT_ROOT, acc: Path | None = None) -> list[str]:
    acc = acc or (root / ACC_REL)
    path = acc / INVENTORY
    if not path.is_file():
        return [f"缺少 verify 脚本清单：{path}"]
    rows, dups, bad_cells = parse_inventory(path)
    disk = scripts_on_disk(root)
    gates = battery_gates(root)
    docs = doc_text(root)
    issues = [f"清单里同一脚本写了不止一行：{d}" for d in dups]
    issues += bad_cells

    for name in sorted(disk - set(rows)):
        issues.append(f"磁盘有 verify 脚本但清单没归类：{name}")
    for name in sorted(set(rows) - disk):
        issues.append(f"清单里的 verify 脚本已不存在：{name}")

    for name in sorted(disk & set(rows)):
        kind, note = rows[name]
        if kind not in KINDS:
            issues.append(f"{name}: 归类 `{kind}` 不在 {sorted(KINDS)} 内")
            continue
        if kind == "battery" and name not in gates:
            issues.append(f"{name}: 标为 battery 但不在 run_gate_battery.GATES 里")
        elif kind == "manual" and Path(name).name not in docs:
            issues.append(f"{name}: 标为 manual，但 AGENTS.md 与 runbook 都没点名这个脚本")
        elif kind == "on-demand":
            if not note or note in {"-", "—"}:
                issues.append(f"{name}: 标为 on-demand 必须写明需要什么输入/凭据")
            if len(note) < 8:
                issues.append(f"{name}: on-demand 的说明过短（{note!r}），读的人不知道要准备什么")
    for name in sorted(n for n in gates if Path(n).name.startswith("verify_")):
        kind = rows.get(name, ("", ""))[0]
        if kind and kind != "battery":
            issues.append(f"{name}: 已在 run_gate_battery.GATES 每轮跑，清单却归类 `{kind}`（反向不一致）")
    return issues


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    ap.add_argument("--acc", type=Path, default=None)
    args = ap.parse_args()

    acc = args.acc or (args.root / ACC_REL)
    issues = evaluate(args.root, acc)
    for issue in issues:
        print(f"[FAIL] {issue}")
    rows, _, _ = parse_inventory(acc / INVENTORY) if (acc / INVENTORY).is_file() else ({}, [], [])
    kinds = {"battery": 0, "manual": 0, "on-demand": 0}
    for kind, _ in rows.values():
        if kind in kinds:
            kinds[kind] += 1
    print(
        f"verify_scripts={len(scripts_on_disk(args.root))} battery={kinds['battery']} "
        f"manual={kinds['manual']} on-demand={kinds['on-demand']}"
    )
    verdict = "FAIL" if issues else "PASS"
    print(f"RESULT: {verdict} ({len(issues)} issue(s))")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
