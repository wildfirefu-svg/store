"""CI 的 `ruff check .` 在当前交付树上能不能过（R-46 的机械化记账）。

为什么需要：`ruff.toml` 的 `extend-exclude` 只排除 `.tmp`、`.cache`、`benchmark/outputs` 等运行产物，
**没有排除 `docs/acceptance/**/codex-review-*/…` 这些评审副本**。那些目录里躺着被刻意保留的坏代码
（`invalid-syntax`、未定义名），是证据而不是产品；但它们落在 `ruff check .` 的扫描面里，
于是 `.github/workflows/ci.yml` 的 `Lint (ruff)` 步骤一旦面对这份工作树就会红。

本脚本把这件事变成可跑的判断，而不是靠人记得：

  1. 真跑一次 `ruff check .`（仓库根，使用仓库自己的 `ruff.toml`）；
  2. 把错误按路径归类——落在 `docs/acceptance/` 下且路径含 `codex-review-` 段的算「评审副本」，
     `.tmp/` 开头也算噪声（正常情况下已被 ruff 排除）；其余算「产品源码」；
  3. 有产品源码错误 → FAIL，并逐条列出（这是真缺陷）；
  4. 只有评审副本错误 → 同样 FAIL，但信息明确指向 R-46：提交前必须裁定「排除评审副本」还是「清理它们」，
     否则 CI 的 lint 步骤会在提交那一刻变红；
  5. 0 错误 → PASS。

边界：只跑 lint 这一步，不代表 CI 其它步骤；也不修改 `ruff.toml`（排除规则属裁定范围）。
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE_PREFIX = "docs/acceptance/"
REVIEW_MARKER = "codex-review-"
ERROR_RE = re.compile(r"^(?P<path>[^:]+?\.py):\d+:\d+:\s*(?P<rest>.+)$")
FOUND_RE = re.compile(r"^Found (?P<count>\d+) error", re.M)


NOISE_ROOTS = (".tmp/", ".tmp_rt/", "build/", "dist/", "_MEI")


def classify_path(path: str) -> str:
    """'review'（评审副本/运行产物，噪声）/ 'product'（产品源码，真缺陷）。

    运行产物根（`.tmp_rt/`、`build/`、`dist/`）与 PyInstaller 解包目录（`_MEI*`）不是产品源码：
    它们曾被 `icacls /deny` 探针留下拒绝访问属性，`ruff check .` 会在那里报 E902，
    那是环境噪声，不是待修代码（e557 起显式排除）。
    """
    norm = path.replace("\\", "/")
    if norm.startswith(EVIDENCE_PREFIX) and REVIEW_MARKER in norm:
        return "review"
    if norm.startswith("docs/") or norm.startswith(NOISE_ROOTS):
        return "review"
    if any(part.startswith("_MEI") for part in norm.split("/")):
        return "review"
    return "product"


def split_rest(rest: str) -> tuple[str, str]:
    """`E9 invalid-syntax: msg` / `invalid-syntax: msg` / `F821 Undefined name ...` → (code, message)。"""
    head, _, tail = rest.partition(": ")
    code = head.split(" ", 1)[0].rstrip(":")
    message = (head.split(" ", 1)[1] if " " in head else tail).strip() or tail.strip()
    return code or "unknown", message


def parse_output(stdout: str) -> list[dict[str, str]]:
    """把 ruff 的 concise 输出解析成 [{path, code, message}]。

    语法错误的行形如 `path:2:1: invalid-syntax: unexpected EOF`，普通错误形如
    ``path:10:5: F821 Undefined name x``，两种都要吃（早先只认后者，漏掉 18 条语法错误）。
    """
    out: list[dict[str, str]] = []
    for line in stdout.splitlines():
        line = line.strip()
        if not line or line.startswith("Found "):
            continue
        match = ERROR_RE.match(line)
        if match is None:
            continue
        code, message = split_rest(match.group("rest").strip())
        out.append(
            {
                "path": match.group("path").replace("\\", "/"),
                "code": code,
                "message": message,
            }
        )
    return out


def claimed_count(stdout: str) -> int | None:
    match = FOUND_RE.search(stdout)
    return int(match.group("count")) if match else None


def run_ruff(root: Path) -> tuple[int, str]:
    """在仓库根跑 `ruff check .`，返回 (rc, 合并输出)。"""
    proc = subprocess.run(
        [sys.executable, "-m", "ruff", "check", ".", "--output-format=concise"],
        cwd=str(root),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc.returncode, f"{proc.stdout or ''}{proc.stderr or ''}"


def evaluate(rc: int, stdout: str) -> tuple[list[str], dict[str, int]]:
    errors = parse_output(stdout)
    review = [item for item in errors if classify_path(item["path"]) == "review"]
    product = [item for item in errors if classify_path(item["path"]) == "product"]
    facts = {
        "rc": rc,
        "errors": len(errors),
        "review": len(review),
        "product": len(product),
        "claimed": claimed_count(stdout) or 0,
    }

    problems: list[str] = []
    if rc not in (0, 1):
        problems.append(f"ruff 执行异常（rc={rc}）：「{stdout.strip()[-300:]}」")
        return problems, facts
    if errors and facts["claimed"] and facts["claimed"] != len(errors):
        problems.append(
            f"解析出的错误数 {len(errors)} 与 ruff 自报的 {facts['claimed']} 不一致（输出格式变了？）"
        )
    for item in product:
        problems.append(f"产品源码 {item['path']}: {item['code']} {item['message']}")
    if review and not product:
        problems.append(
            f"CI 的 ruff check . 会红：{len(review)} 条错误全部落在评审副本/证据目录里"
            "（提交前须裁定：在 ruff.toml 排除这些目录，或清理它们；见 R-46）"
        )
        problems.append(f"样例：{review[0]['path']}: {review[0]['code']} {review[0]['message']}")
    return problems, facts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--no-run", action="store_true", help="不真跑 ruff（仅解析给定输出，供测试用）")
    parser.add_argument("--output", help="与 --no-run 搭配：从该文件读取 ruff 输出")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    if args.no_run:
        text = Path(args.output).read_text(encoding="utf-8") if args.output else ""
        rc = 1 if parse_output(text) else 0
    else:
        rc, text = run_ruff(root)

    problems, facts = evaluate(rc, text)
    print(
        f"ruff_rc={facts['rc']} errors={facts['errors']} review={facts['review']} "
        f"product={facts['product']} claimed={facts['claimed']}"
    )
    for problem in problems:
        print(f"[FAIL] {problem}")
    if problems:
        print(f"RESULT: FAIL ({len(problems)} issue(s))")
        return 1
    print("RESULT: PASS (0 error(s) in the whole delivery tree)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
