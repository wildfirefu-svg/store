#!/usr/bin/env python
"""环境变量契约门：代码读的键与 `.env.example` 记的键必须双向一致。

为什么需要它（e475，2026-11-20）：`.env.example` 是用户发现「哪些东西可配」的唯一入口，
但没有任何门比较它和代码。实测产品模块读 49 个键、`.env.example` 只写 40 个，其中
`BAZI_API_HOST`、`BAZI_RAG_SEMANTIC`、`BAZI_RAG_SEMANTIC_WEIGHT`、`BAZI_RAG_STRUCTURED_WEIGHT`、
`BAZI_RAG_VECTOR_WEIGHT`、`BAZI_RERANKER_MODEL`、`DEEPSEEK_REASONING_EFFORT` 七个用户可调的键
只能靠读源码发现。反向（文档写了但代码不读）同样危险：用户改了它以为生效，实际是死配置。

判据：
1. 产品模块（仓库根 `*.py`，跳过 `.tmp*`/`tmp*` 与 `scripts/`、`tests/`）里读取的键，必须出现在
   `.env.example`；例外只允许操作系统自带键（`OS_KEYS`）。
2. `.env.example` 里出现的键，必须至少被一个产品模块读取。
3. `.env.example` 必须存在。

读取形式的识别：`os.environ.get("KEY", …)`、`os.getenv("KEY")`，以及本仓库的
`_env_enabled/_env_float/_env_int/_env_str/_env_bool("KEY", …)` 包装（`case_index.py` 就靠包装
读 `BAZI_RAG_VECTOR`，只扫 `environ.get` 会漏）。注释与字符串里的键不算「读取」，但
`.env.example` 里的注释行（`# KEY=…`）正是推荐写法，必须算「记录」。

退出码：0 = 双向一致；1 = 有未记录或死配置。
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# 操作系统自带的键，不是本产品的配置面。
OS_KEYS = frozenset(
    {
        "APPDATA",
        "HOME",
        "LOCALAPPDATA",
        "PATH",
        "PYTHONPATH",
        "TEMP",
        "TMP",
        "USERPROFILE",
        "XDG_DATA_HOME",
    }
)

KEY = r"([A-Z][A-Z0-9_]+)"
READ_RE = re.compile(
    r"(?:environ\.get|getenv|_env_enabled|_env_float|_env_int|_env_str|_env_bool)\(\s*[\"']"
    + KEY
    + r"[\"']"
)
ENV_LINE_RE = re.compile(r"^\s*#?\s*" + KEY + r"\s*=", re.M)


def product_modules(root: Path) -> list[Path]:
    """仓库根的产品模块；排除临时脚本、门禁脚本与测试。"""
    out = []
    for path in sorted(root.glob("*.py")):
        name = path.name
        if name.startswith(".") or name.startswith("tmp"):
            continue
        out.append(path)
    return out


def code_keys(root: Path) -> dict[str, list[str]]:
    keys: dict[str, list[str]] = {}
    for path in product_modules(root):
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for match in READ_RE.findall(text):
            keys.setdefault(match, [])
            if path.name not in keys[match]:
                keys[match].append(path.name)
    return keys


def documented_keys(root: Path) -> dict[str, int]:
    path = root / ".env.example"
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8")
    keys: dict[str, int] = {}
    for match in ENV_LINE_RE.finditer(text):
        key = match.group(1)
        keys[key] = keys.get(key, 0) + 1
    return keys


def evaluate(root: Path) -> tuple[list[str], dict[str, int]]:
    problems: list[str] = []
    read = code_keys(root)
    if not (root / ".env.example").exists():
        return [".env.example 不存在（用户没有可参照的配置样例）"], {
            "code_keys": len(read),
            "documented_keys": 0,
            "os_keys": len(set(read) & OS_KEYS),
        }
    documented = documented_keys(root)

    for key in sorted(set(read) - set(documented) - OS_KEYS):
        problems.append(f"{key}: 代码读取但 .env.example 未记录（用户无法从配置样例发现）{read[key]}")

    for key in sorted(set(documented) - set(read)):
        problems.append(f"{key}: .env.example 记录但没有任何产品模块读取（死配置）")

    counts = {
        "code_keys": len(read),
        "documented_keys": len(documented),
        "os_keys": len(set(read) & OS_KEYS),
    }
    return problems, counts


def main() -> int:
    problems, counts = evaluate(ROOT)
    print(
        f"code_keys={counts['code_keys']} documented_keys={counts['documented_keys']} "
        f"os_keys={counts['os_keys']}"
    )
    for problem in problems:
        print(f"[FAIL] {problem}")
    if problems:
        print(f"RESULT: FAIL ({len(problems)} issue(s))")
        return 1
    print("RESULT: PASS (代码读取的键与 .env.example 双向一致)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
