"""受影响测试映射的静态与收集检查（只读，不跑测试）。

为什么需要：`scripts/affected_tests.py` 是 CI 的 `affected-tests` 阻塞式快速门禁——
`git diff` 路径 → 最小 pytest 文件列表。它的映射表是手写的：

  EXPLICIT_MODULE_TESTS   模块名 → 测试文件
  EXPLICIT_DIR_TESTS      目录前缀 → 测试文件（或标记 FULL_SUITE）
  FALLBACK_SMOKE          无映射时的兜底子集
  FULL_SUITE_TRIGGERS     改动即全量的文件

只要测试文件被改名而映射没跟上，那个模块的改动就会「选中零个测试」：
快速门禁按 0 个文件退出、CI 显示通过，而真正覆盖被悄悄丢掉。反过来，
映射指向不存在的文件时 pytest 会因为找不到文件而失败，这种是吵的；静的是
「文件还在、但里面已经没有可收集的测试节点」——文件被清空、用例被整体改名、
模块级 skip 都会这样。

本脚本检查四件事：
  1. 映射结构存在且非空；
  2. 每条映射指向的测试文件、模块源文件、目录前缀、触发文件都真实存在；
  3. 目录映射里除 `FULL_SUITE` 之外不得出现未知标记；
  4. 每条映射的测试文件用 `pytest --collect-only` 至少收集到 1 个节点
     （`--no-collect` 可跳过这一项，只做静态检查）。

边界：只证明「映射指向的文件存在且可收集」，不证明这些测试能发现对应模块的缺陷，
也不运行测试本体。
"""
from __future__ import annotations

import argparse
import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAP_REL = Path("scripts/affected_tests.py")
FULL_SUITE = "FULL_SUITE"


def load_map(path: Path) -> dict[str, object]:
    """把映射脚本当作模块加载，取出四张表。"""
    if not path.exists():
        raise FileNotFoundError(str(path))
    spec = importlib.util.spec_from_file_location("_affected_tests_under_test", path)
    if spec is None or spec.loader is None:  # pragma: no cover - 解释器保证
        raise RuntimeError(f"无法加载 {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return {
        "modules": dict(getattr(module, "EXPLICIT_MODULE_TESTS", {})),
        "dirs": dict(getattr(module, "EXPLICIT_DIR_TESTS", {})),
        "fallback": list(getattr(module, "FALLBACK_SMOKE", [])),
        "triggers": set(getattr(module, "FULL_SUITE_TRIGGERS", set())),
        "non_pytest": dict(getattr(module, "NON_PYTEST_SCRIPTS", {})),
    }


def mapped_tests(mapping: dict[str, object]) -> list[str]:
    """所有映射到的测试文件（去重、排序，排除 FULL_SUITE 标记）。"""
    seen: dict[str, None] = {}
    for tests in mapping["modules"].values():  # type: ignore[union-attr]
        for item in tests:
            seen.setdefault(item, None)
    for tests in mapping["dirs"].values():  # type: ignore[union-attr]
        for item in tests:
            if item != FULL_SUITE:
                seen.setdefault(item, None)
    for item in mapping["fallback"]:  # type: ignore[union-attr]
        seen.setdefault(item, None)
    return sorted(seen)


def check_static(root: Path, mapping: dict[str, object]) -> list[str]:
    """结构与存在性检查。"""
    problems: list[str] = []
    modules = mapping["modules"]  # type: ignore[assignment]
    dirs = mapping["dirs"]  # type: ignore[assignment]
    fallback = mapping["fallback"]  # type: ignore[assignment]
    triggers = mapping["triggers"]  # type: ignore[assignment]

    if not modules:
        problems.append("EXPLICIT_MODULE_TESTS 为空：模块级改动将全部落到兜底子集")
    if not dirs:
        problems.append("EXPLICIT_DIR_TESTS 为空：目录级改动将全部落到兜底子集")
    if not fallback:
        problems.append("FALLBACK_SMOKE 为空：无映射的改动将选出零个测试")
    if not triggers:
        problems.append("FULL_SUITE_TRIGGERS 为空：改测试/依赖时不会升级为全量")

    for name, tests in sorted(modules.items()):
        source = root / f"{name}.py"
        if not source.exists() and not (root / "knowledge-base" / f"{name}.py").exists():
            problems.append(f"模块 {name} 没有对应的源文件（{name}.py 或 knowledge-base/{name}.py）")
        if not tests:
            problems.append(f"模块 {name} 映射到空列表")
        for item in tests:
            if not (root / item).exists():
                problems.append(f"模块 {name} 映射到不存在的测试 {item}")

    for prefix, tests in sorted(dirs.items()):
        if not (root / prefix).exists():
            problems.append(f"目录映射 {prefix} 不存在")
        if not tests:
            problems.append(f"目录映射 {prefix} 是空列表：该目录下的改动将静默落到兜底子集")
        for item in tests:
            if item == FULL_SUITE:
                continue
            if "/" not in item and not item.endswith(".py"):
                problems.append(f"目录映射 {prefix} 出现未知标记 {item!r}（只允许 {FULL_SUITE}）")
                continue
            if not (root / item).exists():
                problems.append(f"目录映射 {prefix} 指向不存在的测试 {item}")

    for item in fallback:
        if not (root / item).exists():
            problems.append(f"FALLBACK_SMOKE 指向不存在的测试 {item}")

    for item in sorted(triggers):
        if not (root / item).exists():
            problems.append(f"FULL_SUITE_TRIGGERS 指向不存在的文件 {item}")

    non_pytest = mapping.get("non_pytest") or {}  # type: ignore[union-attr]
    for prefix, files in sorted(non_pytest.items()):
        if not (root / prefix).exists():
            problems.append(f"NON_PYTEST_SCRIPTS 的目录 {prefix} 不存在")
        for item in files:
            if not (root / item).exists():
                problems.append(f"NON_PYTEST_SCRIPTS 指向不存在的文件 {item}")
            if item in mapped_tests(mapping):
                problems.append(f"{item} 同时出现在测试映射与 NON_PYTEST_SCRIPTS 里：到底算不算测试")
    return problems


def collect_counts(
    root: Path, files: list[str], *, python: str | None = None
) -> tuple[dict[str, int], list[str]]:
    """对给定文件跑 `pytest --collect-only -q`，返回 (每文件节点数, 收集问题)。

    返回码是判据的一部分：pytest 用 5 表示「一个测试都没收集到」，用 2/3/4 表示收集/导入/内部错误。
    若只看 `::` 计数，一个导入失败的被排除模块会表现得和「本来就没有测试」一模一样。
    """
    if not files:
        return {}, []
    cmd = [python or sys.executable, "-m", "pytest", "--collect-only", "-q", *files]
    proc = subprocess.run(
        cmd,
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    problems: list[str] = []
    if proc.returncode not in (0, 5):
        diagnostics = (proc.stderr or proc.stdout or "").strip().splitlines()
        detail = " / ".join(line.strip() for line in diagnostics[-3:]) or "（无输出）"
        problems.append(f"pytest 收集失败（rc={proc.returncode}）：{detail}")
        for name in files:
            if name.replace("/", "\\") in (proc.stderr or "") or name in (proc.stderr or ""):
                problems.append(f"{name} 在收集阶段报错（rc={proc.returncode}），不能算作「本来就零节点」")

    counts = {name: 0 for name in files}
    for line in (proc.stdout or "").splitlines():
        node = line.strip()
        if "::" not in node:
            continue
        head = node.split("::", 1)[0].replace("\\", "/")
        for name in counts:
            if head == name.replace("\\", "/") or head.endswith("/" + name.lstrip("./")):
                counts[name] += 1
                break
    return counts, problems


def evaluate(
    root: Path, mapping: dict[str, object], counts: dict[str, int], *, collect_problems: list[str] | None = None
) -> list[str]:
    problems = list(collect_problems or []) + check_static(root, mapping)
    scripts = {item for files in (mapping.get("non_pytest") or {}).values() for item in files}  # type: ignore[union-attr]
    for name in mapped_tests(mapping):
        if counts.get(name, 0) == 0:
            problems.append(f"{name} 收集到 0 个测试节点：映射还在，覆盖已经没了")
    # NON_PYTEST_SCRIPTS 声明的就是「收集不到节点」的报告脚本；真收集到节点说明该挪回测试映射。
    for name in sorted(scripts):
        if counts.get(name, 0) > 0:
            problems.append(
                f"{name} 被声明为非 pytest 脚本，却收集到 {counts[name]} 个节点：应移回测试映射"
            )
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="受影响测试映射检查（只读）")
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--map", default=str(MAP_REL))
    parser.add_argument("--no-collect", action="store_true", help="只做静态检查，不跑 --collect-only")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    map_path = root / args.map if not Path(args.map).is_absolute() else Path(args.map)
    try:
        mapping = load_map(map_path)
    except (OSError, RuntimeError, SyntaxError) as exc:
        print(f"无法读取映射脚本 {map_path}: {exc}")
        print("RESULT: FAIL (1 issue(s))")
        return 1

    tests = mapped_tests(mapping)
    scripts = sorted({item for files in (mapping.get("non_pytest") or {}).values() for item in files})
    if args.no_collect:
        counts, collect_problems = {}, []
        problems = check_static(root, mapping)
    else:
        counts, collect_problems = collect_counts(root, tests + scripts)
        problems = evaluate(root, mapping, counts, collect_problems=collect_problems)

    total_nodes = sum(counts.get(name, 0) for name in tests)
    print(
        f"map={map_path.name} modules={len(mapping['modules'])} dirs={len(mapping['dirs'])} "  # type: ignore[arg-type]
        f"tests={len(tests)} triggers={len(mapping['triggers'])} nodes={total_nodes}"
    )
    for problem in problems:
        print(f"[FAIL] {problem}")
    if problems:
        print(f"RESULT: FAIL ({len(problems)} issue(s))")
        return 1
    print("RESULT: PASS（映射指向的文件都存在，且每个都还能收集到测试）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
