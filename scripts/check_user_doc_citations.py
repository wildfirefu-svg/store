#!/usr/bin/env python3
"""用户可见文档里的仓库路径引用是否真的存在（不改文件）。

为什么需要：`docs/user/*.md` 与 `README.md` 是用户/运维按着做事的地方，里面成串引用
`evidence/...json`、`scripts/...py`、`installer/...py`。台账门只看本目录 11 份滚动文档，
`check_doc_citations.py` 只看那 7 份现行文档——**用户文档里的死引用没有任何门看着**。
实例（e485）：`docs/user/p11-packaging-checklist.md` 第 7 行把 e336 的证据写成
`evidence/e336-r126-install-execution-crossref.json`，而该文件从未存在（e336 的真实产物是
`r126-install-execution-errata-20261105.md` + `evidence/e336-raw/`），运维按清单找不到这份凭据。

判据（只认带仓库前缀的显式路径，避免与「产物名」混淆）：

1. 反引号里的 token 若以 `evidence/` 开头 → 相对验收目录解析，必须存在；
2. 若以 `scripts/`、`tests/`、`installer/`、`docs/`、`static/`、`knowledge-base/` 开头 → 相对仓库根解析，必须存在；
3. 含 `...`（省略）、`*`（通配）、`{`（模板）、以 `/` 或 `http` 开头的 token 一律不检（它们不是具体文件）；
4. 其余 token（裸文件名如 `app.js`、`release-manifest.json`）不检——裸名在不同目录下重名，判不准会制造假报。

输出 `docs= tokens= evidence= repo= unresolved=` 与 `RESULT: PASS|FAIL (N issue(s))`。
边界：只证明路径存在，不证明该文件内容支撑文档里那句结论（那是审阅的事）。
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ACC_REL = Path("docs/acceptance/software-delivery/r13-2026-10-22")
DOC_GLOBS = ("docs/user/*.md", "README.md")
EVIDENCE_PREFIX = "evidence/"
REPO_PREFIXES = ("scripts/", "tests/", "installer/", "docs/", "static/", "knowledge-base/")
TOKEN_RE = re.compile(r"`([^`\n]+)`")


def documents(root: Path) -> list[Path]:
    found: list[Path] = []
    for pattern in DOC_GLOBS:
        found.extend(sorted(root.glob(pattern)))
    return found


def path_part(token: str) -> str:
    """取引用里的文件路径部分：`x.py::symbol`、`x.py --flag` 只核文件本身。"""
    return re.split(r"::|\s+", token.strip(), maxsplit=1)[0]


def classify(token: str) -> str | None:
    text = path_part(token).replace("\\", "/").lstrip("./")
    if not text or text.startswith("/") or text.startswith("http"):
        return None
    if "..." in text or "*" in text or "{" in text:
        return None
    if text.startswith(EVIDENCE_PREFIX):
        return "evidence"
    if text.startswith(REPO_PREFIXES):
        return "repo"
    return None


def resolve(token: str, kind: str, root: Path, acc: Path) -> Path:
    text = path_part(token).replace("\\", "/").lstrip("./")
    return (acc / text) if kind == "evidence" else (root / text)


def evaluate(root: Path, acc: Path) -> tuple[list[str], dict[str, int]]:
    problems: list[str] = []
    stats = {"docs": 0, "tokens": 0, "evidence": 0, "repo": 0}
    docs = documents(root)
    if not docs:
        return ["未找到用户可见文档（docs/user/*.md / README.md）"], stats
    stats["docs"] = len(docs)
    for doc in docs:
        rel = doc.relative_to(root).as_posix()
        text = doc.read_text(encoding="utf-8")
        for lineno, line in enumerate(text.splitlines(), start=1):
            for match in TOKEN_RE.finditer(line):
                token = match.group(1).strip()
                kind = classify(token)
                if kind is None:
                    continue
                stats["tokens"] += 1
                stats["evidence" if kind == "evidence" else "repo"] += 1
                target = resolve(token, kind, root, acc)
                if not target.exists():
                    problems.append(f"{rel}:{lineno}: 引用不存在 -> {token}")
    return problems, stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="用户可见文档的仓库路径引用核对")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--acc", type=Path, default=None)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    acc = (args.acc or (root / ACC_REL)).resolve()
    problems, stats = evaluate(root, acc)
    print(
        f"docs={stats['docs']} tokens={stats['tokens']} "
        f"evidence={stats['evidence']} repo={stats['repo']} unresolved={len(problems)}"
    )
    for problem in problems:
        print(f"[FAIL] {problem}")
    verdict = "PASS" if not problems else f"FAIL ({len(problems)} issue(s))"
    print(f"RESULT: {verdict}")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
