"""指定测试文件是否真的被收集、执行并通过（R-33 的机器证据工具）。

R-33 的收口条件要求「连续三次全量 0 失败」，而裁定同时点名：必须能证明
`tests/test_fetch_sanming_chapters.py` **自身**被收集、被执行、且全通过。
历史证据里只有 traceback、FAILED 行号或空跑记录——那证明不了这件事。

本工具读 pytest 的 `--junitxml` 输出（机器可读，逐 nodeid），回答：
某个测试文件在这一次运行里被收集了多少条、执行了多少条、通过/失败/跳过了多少条。

判据（任一不满足即 FAIL）：
1. 要求的文件至少被收集到 1 条；
2. 被执行条数（总数 - 跳过）大于 0；
3. 没有 failed / error。

它只判「这次运行里这个文件跑过且全绿」，不判用例写得对不对，也不代表全量通过。
"""
from __future__ import annotations

import argparse
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class FileStats:
    """单个测试文件的收集与执行统计。"""

    total: int = 0
    passed: int = 0
    failed: int = 0
    error: int = 0
    skipped: int = 0

    @property
    def executed(self) -> int:
        return self.total - self.skipped


def _nodeid_file(case: ET.Element) -> str:
    """junit testcase 的 classname/name 拼回测试文件路径（点分转斜杠）。"""
    classname = case.get("classname") or ""
    module = classname.split(".")[-1] if classname else ""
    if module:
        return f"tests/{module}.py"
    name = (case.get("name") or "").split("::")[0]
    return name


def summarize(root: ET.Element) -> dict[str, FileStats]:
    """把 junitxml 汇总成 {测试文件: FileStats}。"""
    stats: dict[str, FileStats] = {}
    for case in root.iter("testcase"):
        path = _nodeid_file(case)
        item = stats.setdefault(path, FileStats())
        item.total += 1
        outcome = next(
            (child.tag for child in case if child.tag in ("failure", "error", "skipped")),
            None,
        )
        if outcome == "failure":
            item.failed += 1
        elif outcome == "error":
            item.error += 1
        elif outcome == "skipped":
            item.skipped += 1
        else:
            item.passed += 1
    return stats


def check_requirements(
    stats: dict[str, FileStats], required: list[str]
) -> tuple[list[str], list[str]]:
    """返回 (problems, lines)。required 里每个文件都必须收集、执行且全绿。"""
    problems: list[str] = []
    lines: list[str] = []
    for raw in required:
        path = raw.replace("\\", "/")
        item = stats.get(path)
        if item is None:
            problems.append(f"{path}: 本次运行里没有被收集")
            lines.append(f"{path}: 未收集")
            continue
        lines.append(
            f"{path}: 收集 {item.total} / 执行 {item.executed} / "
            f"通过 {item.passed} / 失败 {item.failed} / 错误 {item.error} / 跳过 {item.skipped}"
        )
        if item.total == 0:
            problems.append(f"{path}: 收集到 0 条")
        if item.executed == 0:
            problems.append(f"{path}: 全部被跳过，没有真正执行")
        if item.failed:
            problems.append(f"{path}: {item.failed} 条失败")
        if item.error:
            problems.append(f"{path}: {item.error} 条错误")
    return problems, lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="校验 junitxml 里指定测试文件的收集与执行情况")
    parser.add_argument("--junit", required=True, help="pytest --junitxml 生成的 XML 路径")
    parser.add_argument(
        "--require",
        action="append",
        default=[],
        metavar="测试文件",
        help="要求被收集、执行且全绿的测试文件（可重复）",
    )
    args = parser.parse_args(argv)

    junit = Path(args.junit)
    if not junit.is_file():
        print(f"RESULT: FAIL: 找不到 junit 文件 {junit}")
        return 1
    required = args.require or []
    if not required:
        print("RESULT: FAIL: 至少要给一个 --require")
        return 1

    try:
        root = ET.parse(junit).getroot()
    except ET.ParseError as exc:
        print(f"RESULT: FAIL: junit 解析失败: {exc}")
        return 1

    stats = summarize(root)
    problems, lines = check_requirements(stats, required)
    print(f"junit={junit} files={len(stats)} required={len(required)}")
    for line in lines:
        print(f"  {line}")
    if problems:
        print(f"RESULT: FAIL: {len(problems)} 处不满足 —— " + "；".join(problems))
        return 1
    print(f"RESULT: PASS（{len(required)} 个测试文件均已收集、执行且全绿）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
