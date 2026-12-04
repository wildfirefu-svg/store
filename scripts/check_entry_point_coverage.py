"""交付入口点覆盖门：三个入口脚本都得有测试引用与文档入口（e470）。

存在理由：`desktop_app.py` 是 goal 要求的桌面交付形态，但到 e470 为止 `tests/`
与 `scripts/` 里**没有任何一处**引用它——窗口尺寸、9 秒健康检查循环、`--server-only`
分支、`start_server()` 的 host/port 全都无人证明。它不在快速启动流里，也不在任何门里，
所以改坏了也不会变红。

本门不评价测试写得好不好，只回答一个机械化问题：**每个交付入口是否至少有
①一处测试引用 ②一处文档入口**。缺任何一项就 FAIL——新增入口点想蒙混过关，得先
把这两件事补上（或者显式改本门的 `ENTRY_POINTS`，那是一次要具名说明的修改）。

判据：
1. `ENTRY_POINTS` 里每个文件必须存在；
2. 每个入口必须被 `tests/` 下至少一个文件引用：AST 取 `import X` / `from X import …`,
   以及形如 `"desktop_app.py"` 的字面量路径（子进程式测试常见），注释与文档字符串不算；
3. 每个入口必须有文档入口：在 `docs/user/*.md` 或 `README.md` 里被写成可执行命令/文件名；
4. 清单文件 `entry-point-coverage.md` 必须与当场重算一致（代码加了入口没进表 = FAIL）。

边界：本门只证「有人引用」，不证「引用它的测试真的在断言行为」——后者靠测试自身的
断言质量与 `check_quality_gate_citations.py` 的引用核验。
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
INVENTORY = "entry-point-coverage.md"
TEST_DIR = "tests"
DOC_DIRS = ("docs/user",)
DOC_FILES = ("README.md",)
# 本门自己的测试用夹具会写入口文件名，不能算「被测入口的测试引用」。
SELF_FILES = {"tests/test_check_entry_point_coverage.py"}

# 交付形态：REST 服务、MCP 服务、桌面端。新增入口点必须同时补测试与文档入口。
ENTRY_POINTS = ("api_server.py", "mcp_server.py", "desktop_app.py")
ROW_RE = re.compile(r"^\|\s*`([A-Za-z0-9_./]+\.py)`\s*\|\s*([a-z]+)\s*\|\s*([^|]*)\|")
STATUSES = {"covered", "partial", "bare"}
BASIS_NEEDLES = {"covered": "tests/", "partial": "tests/", "bare": "两处都没有"}


def _parse(path: Path) -> ast.AST:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        return ast.parse(path.read_text(encoding="utf-8"))


def _module_aliases(name: str) -> set[str]:
    return {name, name[:-3] if name.endswith(".py") else name}


def _docstring_ids(tree: ast.AST) -> set[int]:
    """模块/类/函数体首条字符串表达式是文档字符串，不算「引用」。"""
    ids: set[int] = set()
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        body = getattr(node, "body", None)
        if not body:
            continue
        first = body[0]
        if (
            isinstance(first, ast.Expr)
            and isinstance(first.value, ast.Constant)
            and isinstance(first.value.value, str)
        ):
            ids.add(id(first.value))
    return ids


def _mentions_entry(text: str, entry: str) -> bool:
    """字面量里出现**完整文件名**才算引用（`mydesktop_app.py` 不算 `desktop_app.py`）。

    允许命令行形态：`"python desktop_app.py --server-only"` 里的 token 基名等于入口文件名。
    """
    for token in re.split(r"[\s\"'`]+", text):
        token = token.replace("\\", "/").strip().rstrip(".,;:)")
        if token and token.rsplit("/", 1)[-1] == entry:
            return True
    return False


def referenced_by_tests(root: Path, entry: str) -> set[str]:
    """哪些测试文件引用了该入口（import 模块或**完整文件名**字面量）。

    e470 裁定要求：文档字符串里的提及、近名文件（`mydesktop_app.py`）都不算覆盖；
    门自身的夹具（本门的测试文件）不计入，否则它自己就能把三个入口刷成 covered。
    """
    aliases = _module_aliases(entry)
    hits: set[str] = set()
    for path in sorted((root / TEST_DIR).rglob("*.py")):
        rel = path.relative_to(root).as_posix()
        if rel in SELF_FILES:
            continue
        found = False
        tree = _parse(path)
        docstrings = _docstring_ids(tree)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                if any(alias.name in aliases for alias in node.names):
                    found = True
            elif isinstance(node, ast.ImportFrom):
                if (node.module or "") in aliases:
                    found = True
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                if id(node) in docstrings:
                    continue
                if _mentions_entry(node.value, entry):
                    found = True
        if found:
            hits.add(rel)
    return hits


def documented_in(root: Path, entry: str) -> set[str]:
    hits: set[str] = set()
    candidates: list[Path] = []
    for rel in DOC_DIRS:
        candidates += sorted((root / rel).glob("*.md"))
    for rel in DOC_FILES:
        if (root / rel).is_file():
            candidates.append(root / rel)
    for path in candidates:
        text = path.read_text(encoding="utf-8", errors="replace")
        if entry in text:
            hits.add(path.relative_to(root).as_posix())
    return hits


def classify(tests: set[str], docs: set[str]) -> str:
    if tests and docs:
        return "covered"
    if tests or docs:
        return "partial"
    return "bare"


def parse_inventory(path: Path) -> dict:
    rows: dict[str, str] = {}
    basis: dict[str, str] = {}
    dups: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        hit = ROW_RE.match(line)
        if not hit:
            continue
        entry = hit.group(1)
        if entry in rows:
            dups.append(entry)
        rows[entry] = hit.group(2)
        basis[entry] = hit.group(3).strip()
    return {"rows": rows, "basis": basis, "dups": dups}


def evaluate(root: Path = DEFAULT_ROOT, acc: Path | None = None) -> list[str]:
    acc = acc or (root / ACC_REL)
    path = acc / INVENTORY
    issues: list[str] = []
    actual: dict[str, str] = {}
    facts: dict[str, tuple[set[str], set[str]]] = {}
    for entry in ENTRY_POINTS:
        if not (root / entry).is_file():
            issues.append(f"入口点文件不存在：{entry}")
            continue
        tests = referenced_by_tests(root, entry)
        docs = documented_in(root, entry)
        facts[entry] = (tests, docs)
        actual[entry] = classify(tests, docs)
        if not tests:
            issues.append(f"{entry}: 没有任何测试引用（交付入口不能裸奔）")
        if not docs:
            issues.append(f"{entry}: 没有任何文档入口（docs/user 或 README 未提）")

    if not path.is_file():
        issues.append(f"缺少入口点覆盖清单：{path}")
        return issues
    parsed = parse_inventory(path)
    rows, basis, dups = parsed["rows"], parsed["basis"], parsed["dups"]
    issues += [f"清单里同一条目写了不止一行：{d}" for d in dups]

    for entry in ENTRY_POINTS:
        if entry not in rows:
            issues.append(f"清单缺 {entry} 一行")
            continue
        if entry not in actual:
            continue  # 文件都不存在，已在上面报过，别再叠一条 KeyError 式的假判定
        status = rows[entry]
        if status not in STATUSES:
            issues.append(f"{entry}: 状态 `{status}` 不在 {sorted(STATUSES)} 内")
            continue
        if status != actual[entry]:
            issues.append(f"{entry}: 清单写 `{status}`，当场重算为 `{actual[entry]}`")
        needle = BASIS_NEEDLES[actual[entry]]
        if needle not in basis.get(entry, ""):
            issues.append(f"{entry}: 状态是 `{actual[entry]}`，但「依据」列没写 `{needle}`")
    for extra in sorted(set(rows) - set(ENTRY_POINTS)):
        issues.append(f"清单里的 {extra} 不在 ENTRY_POINTS 里（要么删行，要么显式加入本门）")
    return issues


def summary(root: Path = DEFAULT_ROOT) -> list[str]:
    lines = []
    for entry in ENTRY_POINTS:
        tests = referenced_by_tests(root, entry)
        docs = documented_in(root, entry)
        lines.append(f"{entry}: {classify(tests, docs)} tests={len(tests)} docs={len(docs)}")
    return lines


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    ap.add_argument("--acc", type=Path, default=None)
    args = ap.parse_args()
    issues = evaluate(args.root, args.acc)
    for issue in issues:
        print(f"[FAIL] {issue}")
    for line in summary(args.root):
        print(line)
    print(f"entry_points={len(ENTRY_POINTS)}")
    verdict = "FAIL" if issues else "PASS"
    print(f"RESULT: {verdict} ({len(issues)} issue(s))")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
