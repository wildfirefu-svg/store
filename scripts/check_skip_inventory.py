#!/usr/bin/env python
"""跳过点清单门：`tests/` 里每个 pytest.skip/importorskip 都必须在清单里交代清楚。

为什么需要这道门（e481）：`pytest.skip` 的特性是**跳过不报错**——测试从「没通过」变成「没测」，
报告里的 skips 数字谁也不看。e480 那四条 PDF 断言就是这么消失的：条件写着「本机有 pdftotext 才跑」，
机器一直没有，于是「PDF 正文与档案一致」这条义务在仓库自己的验证里从未执行，而套件全绿。
清掉那四条之后 `tests/` 还有 25 处跳过点，照样没有任何门看着它们。

判据（结构，不判「跳过是否正当」——那是裁定方的事）：
1. 每个跳过点（`文件::所在函数`，同一函数多个点加 `#2`）在清单里必须有一行，反之亦然（双向一致）；
2. 「跳过条件」「被跳过的义务」两列必须写实（≥4 个字符），空着或写「无」当义务不算；
3. 「替代覆盖」只能是四种：`无`（没有别处覆盖）、`tests/…` 或 `evidence/…` 路径、`eNNN`（必须在台账里）、
   `N/A：<理由>`（该前提在本机恒不成立，例如 Windows-only 或依赖已装——必须写清理由，且不需要残留号）；
4. `替代覆盖` 写 `无` 的行，必须在「残留」列点名一个**存在且仍 open** 的残留号——即「没有替代覆盖」
   这件事本身就是一条待办，不能只是行文；`替代覆盖` 非 `无` 的行写 `-`；
5. 重复行报错。

它不做什么：不判断某个跳过是否合理（环境无权限、数据未生成、功能未接线都可能正当），也不阻止新增跳过点——
新增时清单少一行就会 FAIL，逼人当场写清「跳过的是什么、还有谁覆盖」。清单里 `替代覆盖` 为 `无` 的行
可以用 `grep '| 无 |'` 一眼捞出来，那是这份文件的真实用途。
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path

SKIP_ATTRS = ("skip", "importorskip")
ROW_RE = re.compile(r"^\|\s*(?P<pos>[^|]+?)\s*\|\s*(?P<cond>[^|]+?)\s*\|\s*(?P<duty>[^|]+?)\s*\|\s*(?P<alt>[^|]+?)\s*\|\s*(?P<res>[^|]+?)\s*\|\s*$")
EVIDENCE_RE = re.compile(r"\be\d{3}\b")
PATH_RE = re.compile(r"^(tests|evidence)/")
RESIDUE_RE = re.compile(r"^R(?:-[A-Z0-9]+)+$")


def test_files(root: Path) -> list[Path]:
    return sorted((root / "tests").rglob("test_*.py"))


def skip_sites(root: Path) -> dict[str, str]:
    """{位置键: 跳过条件原文}，位置键 = `文件::函数`（同函数多点加 #2、#3）。"""
    sites: dict[str, str] = {}
    counts: dict[str, int] = {}
    for path in test_files(root):
        rel = path.relative_to(root).as_posix()
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError as exc:  # pragma: no cover - 语法错由 pytest 抓
            raise SystemExit(f"无法解析 {rel}: {exc}")
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for sub in ast.walk(node):
                if not (isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute)):
                    continue
                if sub.func.attr not in SKIP_ATTRS:
                    continue
                base = f"{rel}::{node.name}"
                counts[base] = counts.get(base, 0) + 1
                key = base if counts[base] == 1 else f"{base}#{counts[base]}"
                cond = ast.unparse(sub.args[0]) if sub.args else "<无条件>"
                sites[key] = " ".join(cond.split())[:200]
    return sites


def parse_inventory(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    if not path.exists():
        raise FileNotFoundError(f"清单不存在：{path}")
    rows: list[dict[str, str]] = []
    problems: list[str] = []
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.startswith("|"):
            continue
        m = ROW_RE.match(line)
        if not m:
            problems.append(f"{path.name}:{lineno} 列数不足（应为 5 列：位置/跳过条件/被跳过的义务/替代覆盖/残留）")
            continue
        row = {k: v.strip().strip("`") for k, v in m.groupdict().items()}
        if row["pos"] in ("位置", ":---") or row["pos"].startswith("---") or row["pos"].startswith(":--"):
            continue
        rows.append(row)
    return rows, problems


def evaluate(root: Path, inventory: Path, index_path: Path, registry_path: Path) -> tuple[list[str], dict[str, int]]:
    problems: list[str] = []
    sites = skip_sites(root)
    rows, parse_problems = parse_inventory(inventory)
    problems.extend(parse_problems)

    index_ids = set()
    if index_path.exists():
        data = json.loads(index_path.read_text(encoding="utf-8"))
        index_ids = {str(entry.get("id")) for entry in data.get("entries", [])}

    residues: dict[str, str] = {}
    if registry_path.exists():
        data = json.loads(registry_path.read_text(encoding="utf-8"))
        for item in data.get("items", []):
            if isinstance(item, dict) and item.get("id"):
                residues[str(item["id"])] = str(item.get("status", ""))

    seen: dict[str, int] = {}
    no_alternative = 0
    not_applicable = 0
    for row in rows:
        pos = row["pos"]
        seen[pos] = seen.get(pos, 0) + 1
        if seen[pos] > 1:
            problems.append(f"清单重复行：{pos}")
        if pos not in sites:
            problems.append(f"{pos}: 清单里有这一行，但 tests/ 里没有对应的跳过点（陈旧行或函数改名）")
        for column, minimum in (("cond", 4), ("duty", 4)):
            value = row[column]
            if len(value) < minimum or value in ("-", "无", "待补"):
                problems.append(f"{pos}: 「{'跳过条件' if column == 'cond' else '被跳过的义务'}」没写清（{value!r}）")

        alt, res = row["alt"], row["res"]
        if alt.startswith("N/A：") or alt.startswith("N/A:"):
            not_applicable += 1
            if len(alt) < 12:
                problems.append(f"{pos}: 写了 N/A 但没说明为什么（{alt!r}），至少要写清哪个前提在本机不成立")
            if res != "-":
                problems.append(f"{pos}: N/A 行不需要残留号，残留列应为「-」，实得 {res!r}")
        elif alt == "无":
            no_alternative += 1
            if res in ("-", ""):
                problems.append(f"{pos}: 替代覆盖写「无」，但「残留」列没点名残留号——没有替代覆盖本身就是待办")
            elif not RESIDUE_RE.match(res):
                problems.append(f"{pos}: 残留号格式不对（{res}），应形如 R-39 或 R-P11-1")
            elif res not in residues:
                problems.append(f"{pos}: 残留号 {res} 不在 residue-registry.json 里")
            elif residues[res] == "resolved":
                problems.append(f"{pos}: 残留号 {res} 已结案，但这一行仍声称没有替代覆盖——要么补覆盖，要么改回 open")
        else:
            if PATH_RE.match(alt):
                if not (root / alt.split("::")[0]).exists():
                    problems.append(f"{pos}: 替代覆盖路径不存在：{alt}")
            elif EVIDENCE_RE.fullmatch(alt.strip()):
                if alt.strip() not in index_ids:
                    problems.append(f"{pos}: 替代覆盖引用的 {alt.strip()} 不在证据台账里")
            else:
                problems.append(f"{pos}: 替代覆盖只能是「无」「tests/…」或「evidence/…」路径、或台账里的 eNNN，实得 {alt!r}")
            if res != "-":
                problems.append(f"{pos}: 替代覆盖已写明，残留列应为「-」，实得 {res!r}")

    for pos in sorted(set(sites) - set(seen)):
        problems.append(f"{pos}: 有跳过点但清单里没有这一行（新加的跳过点必须当场交代）")

    stats = {
        "sites": len(sites),
        "rows": len(rows),
        "no_alternative": no_alternative,
        "not_applicable": not_applicable,
    }
    return problems, stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="tests/ 跳过点清单门")
    parser.add_argument("--root", default=".")
    parser.add_argument("--inventory", default=None)
    parser.add_argument("--index", default=None)
    parser.add_argument("--registry", default=None)
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    acc = root / "docs/acceptance/software-delivery/r13-2026-10-22"
    inventory = Path(args.inventory) if args.inventory else acc / "tests-skip-inventory.md"
    index_path = Path(args.index) if args.index else acc / "evidence-index.json"
    registry_path = Path(args.registry) if args.registry else acc / "residue-registry.json"

    try:
        problems, stats = evaluate(root, inventory, index_path, registry_path)
    except FileNotFoundError as exc:
        print(f"[FAIL] {exc}")
        print("RESULT: FAIL (1 issue(s))")
        return 1

    print(
        f"sites={stats['sites']} rows={stats['rows']} "
        f"no_alternative={stats['no_alternative']} not_applicable={stats['not_applicable']}"
    )
    for problem in problems:
        print(f"[FAIL] {problem}")
    if problems:
        print(f"RESULT: FAIL ({len(problems)} issue(s))")
        return 1
    print("RESULT: PASS (每个跳过点都交代了跳过条件与被跳过的义务)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
