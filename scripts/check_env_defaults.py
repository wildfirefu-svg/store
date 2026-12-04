"""环境变量「默认值」契约：代码里的字面默认值必须与 `.env.example` 一致。

为什么需要：`check_env_contract.py` 只核对「代码读的键」与「示例文件记录的键」在集合上一致，
不核对**默认值**。两者不同时用户看到的是一个值、跑起来是另一个值，而且这种差异在
「把示例文件复制成 .env」之后才生效——最典型的例子是限流：代码默认给 `/api/auth/login`
单独的紧预算，示例文件漏了这一项，照着示例配置就等于把登录端点的限流关掉。

判据（只对能静态确定的字面默认值下结论）：
  1. 在 `.env.example` 里记录的键，若代码给的字面默认值可解析且文档值非空 → 必须相等；
  2. 代码默认值为空串、文档值为非空占位（如 `sk-your-key-here`）→ 视为占位，不判不等；
  3. 代码默认值不是字面量（函数调用、拼接、环境派生）→ 计入 `unchecked`，不下结论；
  4. 键在代码里读、但示例文件没记录 → 由 `check_env_contract.py` 负责，这里只计入 `unchecked`；
  5. 缺 `.env.example` → FAIL（没有可核对的目标就不能声称一致）。

边界：只比字面量。`<key>`、`...` 之类占位形态与多值拼接不解析；也不判断示例值在生产上是否合适。
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = ".env.example"

# 这些包装函数在仓库里是「读环境变量 + 默认值」的统一入口。
WRAPPERS = ("_env_enabled", "_env_float", "_env_int", "_env_str", "_env_bool")
GETTERS = ("get", "getenv")

DOC_LINE_RE = re.compile(r"^\s*#?\s*([A-Z][A-Z0-9_]+)\s*=\s*(.*)$")
PLACEHOLDER_HINTS = ("your-", "your_", "<", "changeme", "replace-me", "xxx")


def product_modules(root: Path) -> list[Path]:
    files = sorted(root.glob("*.py")) + sorted((root / "knowledge-base").glob("*.py"))
    return [p for p in files if not p.name.startswith((".tmp", "tmp"))]


def _literal(node: ast.AST | None) -> tuple[bool, object]:
    if node is None:
        return False, None
    try:
        return True, ast.literal_eval(node)
    except (ValueError, SyntaxError):
        return False, None


def code_defaults(root: Path, *, modules: list[Path] | None = None) -> dict[str, list[tuple[str, object | None]]]:
    """key -> [(模块相对路径, 字面默认值或 None)]；非字面默认值以 None 记入（计入 unchecked）。"""
    out: dict[str, list[tuple[str, object | None]]] = {}
    for path in modules if modules is not None else product_modules(root):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError):
            continue
        rel = str(path.relative_to(root)).replace("\\", "/")
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not node.args:
                continue
            name = getattr(node.func, "attr", None) or getattr(node.func, "id", None)
            first = node.args[0]
            if not (isinstance(first, ast.Constant) and isinstance(first.value, str)):
                continue
            key = first.value
            if name in GETTERS:
                if not (key.isupper() and len(key) >= 3):
                    continue
            elif name not in WRAPPERS:
                continue
            ok, value = _literal(node.args[1] if len(node.args) > 1 else None)
            out.setdefault(key, []).append((rel, value if ok else None))
    return out


def documented(root: Path, path: str = ENV_FILE) -> dict[str, str]:
    text = (root / path).read_text(encoding="utf-8", errors="replace")
    out: dict[str, str] = {}
    for line in text.splitlines():
        match = DOC_LINE_RE.match(line)
        if match:
            out[match.group(1)] = match.group(2).strip()
    return out


def normalize(value: object) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value).strip().strip("\"'")


def _is_placeholder(doc_value: str) -> bool:
    low = doc_value.lower()
    return any(hint in low for hint in PLACEHOLDER_HINTS)


def compare(defaults: dict[str, list[tuple[str, object | None]]], docs: dict[str, str]) -> tuple[list[str], int]:
    problems: list[str] = []
    unchecked = 0
    for key, sites in sorted(defaults.items()):
        if key not in docs:
            unchecked += 1
            continue
        literals = [site for site in sites if site[1] is not None]
        if not literals:
            # 默认值不是字面量（函数调用/拼接/环境派生）→ 静态判不了，不算不一致。
            unchecked += 1
            continue
        wanted = normalize(literals[0][1])
        got = docs[key].strip().strip("\"'")
        if not got:
            unchecked += 1
            continue
        if wanted == "" and got:
            # 代码默认空、示例给占位（或示例本身就是说明性取值）——不是「默认值不一致」。
            continue
        if _is_placeholder(got):
            continue
        if normalize(got) != wanted:
            problems.append(
                f"{key}: 代码默认 {wanted!r}，{ENV_FILE} 写 {got!r}（{literals[0][0]}）"
            )
    return problems, unchecked


def evaluate(root: Path) -> tuple[list[str], str]:
    env_path = root / ENV_FILE
    if not env_path.is_file():
        return [f"缺少 {ENV_FILE}"], "keys=0 compared=0 unchecked=0"
    defaults = code_defaults(root)
    docs = documented(root)
    problems, unchecked = compare(defaults, docs)
    compared = sum(1 for k in defaults if k in docs and docs[k].strip())
    summary = f"keys={len(defaults)} compared={compared} unchecked={unchecked}"
    return problems, summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="核对代码字面默认值与 .env.example 是否一致")
    parser.add_argument("--root", default=str(ROOT))
    args = parser.parse_args(argv)
    problems, summary = evaluate(Path(args.root).resolve())
    for problem in problems:
        print(f"[FAIL] {problem}")
    print(summary)
    verdict = "PASS" if not problems else "FAIL"
    print(f"RESULT: {verdict} ({len(problems)} issue(s))")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
