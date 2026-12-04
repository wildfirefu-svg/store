"""MCP 工具清单门：`mcp_server.py` 暴露了哪些工具、各自被测试/用户文档覆盖到什么程度。

存在理由（e468）：产品同时提供 REST 与 MCP 两种入口，但此前只有 REST 面有清单门
（`check_api_route_inventory.py`）。MCP 面 10 个 `@mcp.tool()` 既没有一份可读清单，
也没有任何门比较「代码里注册了什么」与「测试/文档覆盖了什么」——新增工具可以
没有测试、没有文档，而所有门照旧全绿。F1–F11 矩阵与 goal §11 都要求 MCP 服务可用，
所以这条覆盖面必须是可核对的事实，而不是「测试里调过」的印象。

判据：
1. `mcp-tool-inventory.md` 的表格必须与 `mcp_server.py` 的 `@mcp.tool()` **双向**一致
   （代码新增工具未入表 = FAIL；表里留着代码已删除的工具 = FAIL）。
2. 每行状态必须等于当场重算结果：
   - `documented`：`docs/user/*.md` 里点名该工具；
   - `tested`：`tests/` 里有对该工具的调用（AST 取属性/名字调用，不匹配注释与字符串）；
   - `gap`：两者皆无（需要裁定的桶，不是「已接受」）。
3. 「依据」列必须与状态同源：documented 写 `docs/user`，tested 写 `tests/`，gap 写「两处都没有」。
4. `- documented: N` / `- tested: N` / `- gap: N` 与 `**规模**：N 个工具 → …` 都要等于当场重算值。
5. 「未登记归属（gap）工具」明细必须与 gap 集合逐一相等（漏写、多写、重复都 FAIL）。
6. 同一工具不许写两行。

边界：`tested` 只证明「有测试调用它并把返回的 JSON 解析成功」，不证明参数 schema、
描述文本或错误分支被覆盖；本门不判断工具是否「有用」。
"""
from __future__ import annotations

import argparse
import ast
import re
import sys
import warnings
from pathlib import Path

DEFAULT_ROOT = Path(__file__).resolve().parents[1]
ACC_REL = Path("docs/acceptance/software-delivery/r13-2026-10-22")
INVENTORY = "mcp-tool-inventory.md"
SERVER = "mcp_server.py"
TEST_DIR = "tests"
DOC_DIR = "docs/user"

ROW_RE = re.compile(r"^\|\s*([a-z0-9_]+)\s*\|\s*([a-z]+)\s*\|\s*([^|]*)\|")
SCALE_RE = re.compile(
    r"\*\*规模\*\*：(\d+) 个工具 → documented (\d+) / tested (\d+) / gap (\d+)"
)
STATUSES = {"documented", "tested", "gap"}
SUMMARY_RES = {s: re.compile(rf"^-\s*{s}:\s*(\d+)\s*$", re.M) for s in STATUSES}
BASIS_NEEDLES = {"documented": "docs/user", "tested": "tests/", "gap": "两处都没有"}
DETAIL_RE = re.compile(r"^-\s*`([a-z0-9_]+)`\s*$")
DETAIL_SECTION = "未登记归属（gap）工具"


def server_tools(root: Path) -> set[str]:
    """取 `@mcp.tool()` 装饰的函数名。"""
    tree = ast.parse((root / SERVER).read_text(encoding="utf-8"))
    out: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            continue
        for dec in node.decorator_list:
            if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute):
                if dec.func.attr == "tool":
                    out.add(node.name)
    return out


def _called_names(tree: ast.AST) -> set[str]:
    """AST 里被调用的属性名/函数名，避免注释与字符串里的同名字符造成假覆盖。"""
    names: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Attribute):
            names.add(func.attr)
        elif isinstance(func, ast.Name):
            names.add(func.id)
    return names


def _parse(path: Path) -> ast.AST:
    """解析源码；测试里有些非 raw 正则字面量会触发 SyntaxWarning，与判据无关，静音。"""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        return ast.parse(path.read_text(encoding="utf-8"))


def tested(root: Path) -> set[str]:
    out: set[str] = set()
    for path in sorted((root / TEST_DIR).rglob("*.py")):
        out |= _called_names(_parse(path))
    return out


def documented(root: Path) -> set[str]:
    out: set[str] = set()
    for doc in sorted((root / DOC_DIR).glob("*.md")):
        text = doc.read_text(encoding="utf-8")
        for name in re.findall(r"\b(bazi_[a-z0-9_]+)\b", text):
            out.add(name)
    return out


def classify(tools: set[str], docs: set[str], tests: set[str]) -> dict[str, str]:
    return {
        name: ("documented" if name in docs else "tested" if name in tests else "gap")
        for name in tools
    }


def _detail_rows(text: str) -> list[str]:
    out: list[str] = []
    in_section = False
    for line in text.splitlines():
        if line.startswith("#"):
            in_section = DETAIL_SECTION in line
            continue
        if not in_section:
            continue
        hit = DETAIL_RE.match(line)
        if hit:
            out.append(hit.group(1))
    return out


def parse_inventory(path: Path) -> dict:
    rows: dict[str, str] = {}
    basis: dict[str, str] = {}
    dups: list[str] = []
    text = path.read_text(encoding="utf-8")
    for line in text.splitlines():
        hit = ROW_RE.match(line)
        if not hit:
            continue
        name = hit.group(1)
        if name in rows:
            dups.append(name)
        rows[name] = hit.group(2)
        basis[name] = hit.group(3).strip()
    summaries: dict[str, int | None] = {}
    for status, regex in SUMMARY_RES.items():
        found = regex.search(text)
        if found:
            summaries[status] = int(found.group(1))
    scale = SCALE_RE.search(text)
    return {
        "rows": rows,
        "basis": basis,
        "dups": dups,
        "summaries": summaries,
        "detail": _detail_rows(text),
        "scale": tuple(int(g) for g in scale.groups()) if scale else None,
    }


def evaluate(root: Path = DEFAULT_ROOT, acc: Path | None = None) -> list[str]:
    acc = acc or (root / ACC_REL)
    path = acc / INVENTORY
    if not path.is_file():
        return [f"缺少 MCP 工具清单：{path}"]
    tools = server_tools(root)
    expected = classify(tools, documented(root), tested(root))
    parsed = parse_inventory(path)
    rows, basis, dups = parsed["rows"], parsed["basis"], parsed["dups"]
    summaries, detail, scale = parsed["summaries"], parsed["detail"], parsed["scale"]
    issues: list[str] = [f"清单里同一工具写了不止一行：{d}" for d in dups]

    for name in sorted(tools - set(rows)):
        issues.append(f"代码注册了工具但清单没写：{name}")
    for name in sorted(set(rows) - tools):
        issues.append(f"清单里的工具代码里已不存在：{name}")
    for name in sorted(set(rows) & tools):
        status = rows[name]
        if status not in STATUSES:
            issues.append(f"{name}: 状态 `{status}` 不在 {sorted(STATUSES)} 内")
            continue
        if status != expected[name]:
            issues.append(f"{name}: 清单写 `{status}`，当场重算为 `{expected[name]}`")
        needle = BASIS_NEEDLES[expected[name]]
        if needle not in basis.get(name, ""):
            issues.append(
                f"{name}: 状态是 `{expected[name]}`，但「依据」列没写 `{needle}`"
                f"（现值 `{basis.get(name, '')}`）"
            )

    counts = {s: sum(1 for v in expected.values() if v == s) for s in STATUSES}
    for status in ("documented", "tested", "gap"):
        value = summaries.get(status)
        if value is None:
            issues.append(f"清单缺少 `- {status}: N` 汇总行")
        elif value != counts[status]:
            issues.append(f"清单写 {status}: {value}，实际 {counts[status]} 个")
    if scale is None:
        issues.append("清单缺少 `**规模**：N 个工具 → documented N / tested N / gap N` 一行")
    else:
        want = (len(tools), counts["documented"], counts["tested"], counts["gap"])
        if scale != want:
            issues.append(f"清单「规模」写 {scale}，实际 {want}")

    gap_tools = {n for n, s in expected.items() if s == "gap"}
    seen: dict[str, int] = {}
    for name in detail:
        seen[name] = seen.get(name, 0) + 1
    for name, times in sorted(seen.items()):
        if times > 1:
            issues.append(f"未登记归属清单里 {name} 写了 {times} 次")
    for name in sorted(gap_tools - set(detail)):
        issues.append(f"未登记归属清单漏写 gap 工具：{name}")
    for name in sorted(set(detail) - gap_tools):
        issues.append(f"未登记归属清单里的 {name} 已经不是 gap（明细过期）")

    return issues


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    ap.add_argument("--acc", type=Path, default=None)
    args = ap.parse_args()

    acc = args.acc or (args.root / ACC_REL)
    tools = server_tools(args.root)
    expected = classify(tools, documented(args.root), tested(args.root))
    counts = {s: sum(1 for v in expected.values() if v == s) for s in STATUSES}
    issues = evaluate(args.root, acc)
    for issue in issues:
        print(f"[FAIL] {issue}")
    print(
        f"tools={len(tools)} documented={counts['documented']} "
        f"tested={counts['tested']} gap={counts['gap']}"
    )
    verdict = "FAIL" if issues else "PASS"
    print(f"RESULT: {verdict} ({len(issues)} issue(s))")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
