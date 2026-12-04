"""测试文件收集清单检查（只读，跑一次 `--collect-only`）。

为什么需要：`tests/` 下一个文件算不算测试，只取决于两件事——名字是否匹配 pytest
的 `python_files`，里面是否有能收集到的 `test_*` 节点。只满足第一条的文件会
静默消失：它在目录里、名字叫 `test_` 开头、CI 从不报错，而它声称的门槛
（"一致性 ≥90%"这类里程碑）从来没在任何一次运行里被执行过。

现有两道门都盖不住这一类：

  - `scripts/check_skip_inventory.py` 只查文件里的 skip 站点，查不到「一个节点都没收集到」；
  - `scripts/check_affected_tests_map.py` 只查映射里点到名的文件（e488 正是这样漏掉两项）。

本脚本把「全量 `test_*.py`」与「实际收集节点数」对照一次，要求：

  1. 每个 `tests/**/test_*.py` 要么收集到 ≥1 节点，要么出现在 `ZERO_NODE_DECLARED`
     声明表里（写明为什么不能是 pytest 测试，并指向一条 open 残留）；
  2. 声明表里的文件必须真实存在，且现在确实还是 0 节点（否则声明过期，应删除）；
  3. 声明指向的残留必须在 `residue-registry.json` 里存在且仍是 open
     ——残留关掉了还留着声明，等于悄悄容忍永久不跑；
  4. `scripts/affected_tests.py` 的 `NON_PYTEST_SCRIPTS` 里列出的 `tests/` 文件
     必须也出现在声明表里（两处口径不能各说各话）。

边界：只证明「文件是否被收集到」，不证明收集到的测试是否有效，也不判断声明里
「该改成 pytest 断言」的处置是否被批准——那是残留的裁定事项。
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTS_DIR = "tests"
MAP_REL = "scripts/affected_tests.py"
REGISTRY_REL = "docs/acceptance/software-delivery/r13-2026-10-22/residue-registry.json"

#: pytest 默认 `python_files` 的两种写法。目录扫描必须与 pytest 同口径，
#: 否则 `xxx_test.py` 这种文件会是本门自身看不见的盲区。
PYTEST_FILE_GLOBS = ("test_*.py", "*_test.py")

#: 收集不到节点的测试文件 → 为什么、挂在哪条残留上。
#: 只允许「已裁定为报告脚本」的文件进来；除此之外每个 `tests/**/test_*.py`
#: 都必须真的能被 pytest 收集到，不能靠加表项让缺口消失。
ZERO_NODE_DECLARED: dict[str, dict[str, str]] = {}
# R-45/R-47 已于 e494 转成 pytest 断言（tests/test_consistency.py、# tests/test_bingyao.py、tests/test_gejue_search.py），声明表清空；
# 留空表本身就是断言：再出现零节点文件就必须显式登记或立刻修掉。


def discover_test_files(root: Path) -> list[str]:
    """pytest 口径下的测试文件（含子目录），返回仓库相对 posix 路径。"""
    base = root / TESTS_DIR
    if not base.is_dir():
        return []
    found: set[str] = set()
    for pattern in PYTEST_FILE_GLOBS:
        for path in base.rglob(pattern):
            if "__pycache__" in path.parts or not path.is_file():
                continue
            found.add(path.relative_to(root).as_posix())
    return sorted(found)


def collect_counts(
    root: Path,
    python: str | None = None,
    *,
    target: str | None = None,
    files: list[str] | None = None,
) -> tuple[dict[str, int], list[str]]:
    """对测试目录跑一次 `--collect-only -q`，返回 (每文件节点数, 收集问题)。

    返回码是判据的一部分：pytest 用 2/3/4 表示收集/导入/内部错误。如果只看
    `::` 计数，一个导入失败的文件会表现得和「本来就没有测试」一模一样，
    于是本门会把真错误当成「已声明」放过去。

    节点 id 是相对 pytest 的 rootdir 打印的，而 rootdir 不一定等于 `root`
    （上层目录里的 `pytest.ini` 会把它拉走），所以这里不用字符串相等，
    而是按「以该相对路径结尾」匹配。
    """
    rel = target or TESTS_DIR
    cmd = [
        python or sys.executable,
        "-m",
        "pytest",
        "--collect-only",
        "-q",
        "--rootdir",
        str(root),
        rel,
    ]
    proc = subprocess.run(
        cmd,
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    problems: list[str] = []
    if proc.returncode != 0:
        diagnostics = (proc.stdout or proc.stderr or "").strip().splitlines()
        detail = " / ".join(line.strip() for line in diagnostics[-3:]) or "（无输出）"
        problems.append(f"pytest 收集失败（rc={proc.returncode}）：{detail}")

    counts: dict[str, int] = {name: 0 for name in (files if files is not None else discover_test_files(root))}
    for line in (proc.stdout or "").splitlines():
        node = line.strip()
        if "::" not in node:
            continue
        head = node.split("::", 1)[0].replace("\\", "/").lstrip("./")
        for name in counts:
            if head == name or head.endswith("/" + name.lstrip("./")):
                counts[name] += 1
                break
    return counts, problems


def load_non_pytest_scripts(root: Path, map_path: Path) -> set[str]:
    """`affected_tests.py::NON_PYTEST_SCRIPTS` 里所有 `tests/` 前缀的文件。"""
    if not map_path.exists():
        raise FileNotFoundError(str(map_path))
    spec = importlib.util.spec_from_file_location("_affected_tests_under_test", map_path)
    if spec is None or spec.loader is None:  # pragma: no cover - 解释器保证
        raise RuntimeError(f"无法加载 {map_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    table = dict(getattr(module, "NON_PYTEST_SCRIPTS", {}))
    files = {item for items in table.values() for item in items}
    return {item for item in files if item.startswith(f"{TESTS_DIR}/")}


def load_residues(root: Path, registry_path: Path) -> dict[str, str]:
    """残留号 → 状态（缺失文件返回空表，由调用方决定如何报）。"""
    if not registry_path.exists():
        return {}
    data = json.loads(registry_path.read_text(encoding="utf-8"))
    items = data.get("items", data if isinstance(data, list) else [])
    return {item["id"]: str(item.get("status", "")) for item in items if "id" in item}


def evaluate(
    root: Path,
    counts: dict[str, int],
    *,
    declared: dict[str, dict[str, str]] | None = None,
    residues: dict[str, str] | None = None,
    non_pytest: set[str] | None = None,
    collect_problems: list[str] | None = None,
) -> list[str]:
    declared = ZERO_NODE_DECLARED if declared is None else declared
    problems: list[str] = list(collect_problems or [])
    discovered = discover_test_files(root)

    if not discovered:
        problems.append(f"{TESTS_DIR}/ 下没有发现任何测试文件：检查 --root 或目录是否指错")

    for name in discovered:
        if counts.get(name, 0) == 0 and name not in declared:
            problems.append(
                f"{name} 收集到 0 个测试节点且未在 ZERO_NODE_DECLARED 声明："
                "文件在 tests/ 里但从未被执行，其中的断言与门槛等于不存在"
            )

    for name, entry in sorted(declared.items()):
        if not (root / name).exists():
            problems.append(f"声明表里的 {name} 不存在：删掉这条声明")
            continue
        if counts.get(name, 0) > 0:
            problems.append(
                f"声明过期：{name} 现在能收集到 {counts[name]} 个节点，应从 ZERO_NODE_DECLARED 删除"
            )
        reason = str(entry.get("reason", "")).strip()
        residue = str(entry.get("residue", "")).strip()
        if not reason:
            problems.append(f"声明 {name} 缺少 reason：说不出为什么它不能是 pytest 测试")
        if not residue:
            problems.append(f"声明 {name} 缺少 residue：零节点文件必须挂在一条残留上")
            continue
        if residues is not None and residue not in residues:
            problems.append(f"声明 {name} 指向的残留 {residue} 不在残留登记表里")
        elif residues is not None and residues.get(residue) != "open":
            problems.append(
                f"声明 {name} 指向的残留 {residue} 状态是 {residues.get(residue)!r}："
                "残留已关闭却仍以声明方式容忍，应删除声明或重新登记"
            )

    for name in sorted(non_pytest or set()):
        if name not in declared:
            problems.append(
                f"scripts/affected_tests.py 的 NON_PYTEST_SCRIPTS 列了 {name}，"
                "但 ZERO_NODE_DECLARED 没有它：两处对「哪些文件不是 pytest 测试」口径不一致"
            )
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="测试文件收集清单检查（只读）")
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--map", default=MAP_REL)
    parser.add_argument("--registry", default=REGISTRY_REL)
    parser.add_argument("--no-collect", action="store_true", help="只做静态检查，不跑 --collect-only")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    map_path = Path(args.map) if Path(args.map).is_absolute() else root / args.map
    registry_path = (
        Path(args.registry) if Path(args.registry).is_absolute() else root / args.registry
    )

    discovered = discover_test_files(root)
    residues = load_residues(root, registry_path)
    try:
        non_pytest = load_non_pytest_scripts(root, map_path)
    except (OSError, RuntimeError, SyntaxError, AttributeError) as exc:
        print(f"无法读取测试映射 {map_path}: {exc}")
        print("RESULT: FAIL (1 issue(s))")
        return 1
    if not residues:
        print(f"[FAIL] 读不到残留登记表 {registry_path}：无法核实声明挂靠的残留")
        print("RESULT: FAIL (1 issue(s))")
        return 1

    if args.no_collect:
        counts, collect_problems = {}, []
        problems = [] if discovered else [f"{TESTS_DIR}/ 下没有发现任何测试文件"]
        for name, entry in sorted(ZERO_NODE_DECLARED.items()):
            if not (root / name).exists():
                problems.append(f"声明表里的 {name} 不存在：删掉这条声明")
    else:
        counts, collect_problems = collect_counts(root, target=TESTS_DIR)
        problems = evaluate(
            root,
            counts,
            residues=residues,
            non_pytest=non_pytest,
            collect_problems=collect_problems,
        )

    total_nodes = sum(counts.values())
    silent = [name for name in discovered if counts.get(name, 0) == 0]
    print(
        f"files={len(discovered)} nodes={total_nodes} "
        f"zero_node={len(silent)} declared={len(ZERO_NODE_DECLARED)} "
        f"non_pytest={len(non_pytest)} residues={len(residues)}"
    )
    for problem in problems:
        print(f"[FAIL] {problem}")
    if problems:
        print(f"RESULT: FAIL ({len(problems)} issue(s))")
        return 1
    print("RESULT: PASS（tests/ 下每个 test 文件要么被收集，要么有具名残留的 0 节点声明）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
