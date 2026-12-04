"""现行交付文档里的路径引用必须真实存在。

为什么单独一道门：`checks_*` 已经覆盖台账自洽、状态块、用户文档契约、QG 数字、S 映射引用，
但「文档里点名的 `tests/…py`、`scripts/…py`、`docs/…md`、`knowledge-base/…` 是否存在」没人管——
文件改名后，文档会继续指着不存在的路径，读的人无从发现。

口径：
- 只扫**现行**文档（默认 4 份），不扫 `decisions.md`/`status.md` 这类历史流水；
- 只认带目录前缀且带扩展名的 token（`tests/...`、`scripts/...`、`installer/...`、`static/...`、
  `docs/...`、`benchmark/...`、`knowledge-base/...`、`data/...`），避免把 `app.js` 这类裸文件名误判；
- 含 `*`/`?`/`<>`/`...`/`…` 的 token 一律跳过（那些是缩写或通配，无法机械核验）；
- 扩展名按最长优先匹配（否则 `solar_terms.json` 会被切成 `.js`）。

用法：`python scripts/check_doc_citations.py [--paths a.md b.md] [--root DIR]`
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACC_REL = Path("docs/acceptance/software-delivery/r13-2026-10-22")

DEFAULT_DOCS = [
    ACC_REL / "quality-gates.md",
    ACC_REL / "acceptance-verification-runbook.md",
    ACC_REL / "goal-11-deliverable-matrix.md",
    ACC_REL / "final-acceptance-readiness.md",
    ACC_REL / "delivery-package-checklist.md",
    ACC_REL / "r27-auth-compliance-matrix.md",
    ACC_REL / "r27-rebuild-playbook.md",
]

PREFIXES = ("tests", "scripts", "installer", "static", "docs", "benchmark", "knowledge-base", "data")
EXTS = ("jsonl", "json", "spec", "py", "js", "md", "txt", "yml", "yaml", "db")
TOKEN_RE = re.compile(
    r"(?<![\w/])((?:%s)/[\w\-./]+\.(?:%s))" % ("|".join(PREFIXES), "|".join(EXTS))
)
SKIP_CHARS = ("*", "?", "<", ">")
SKIP_MARKS = ("...", "…")
SECTION_RE = re.compile(r"^##\s+(\d+)\.(?!\d)", re.M)


def check_section_numbers(name: str, text: str) -> list[str]:
    """带 `## N.` 编号的文档：编号必须唯一且从 0 连续（漏号/重号都会让读者找不到章节）。"""
    nums = [int(m.group(1)) for m in SECTION_RE.finditer(text)]
    if not nums:
        return []
    problems: list[str] = []
    seen: set[int] = set()
    for n in nums:
        if n in seen:
            problems.append(f"{name}: 章节编号重复：## {n}.")
        seen.add(n)
    if sorted(nums) != list(range(min(nums), min(nums) + len(nums))):
        problems.append(f"{name}: 章节编号不连续（实得 {sorted(nums)}）")
    return problems


def extract_tokens(text: str) -> set[str]:
    out: set[str] = set()
    for m in TOKEN_RE.finditer(text):
        tok = m.group(1)
        if any(c in tok for c in SKIP_CHARS) or any(s in tok for s in SKIP_MARKS):
            continue
        out.add(tok)
    return out


def check(root: Path, docs: list[Path]) -> tuple[list[str], dict[str, int]]:
    problems: list[str] = []
    stats = {"docs": 0, "references": 0}
    for rel in docs:
        p = rel if rel.is_absolute() else root / rel
        if not p.exists():
            problems.append(f"文档不存在：{rel}")
            continue
        stats["docs"] += 1
        text = p.read_text(encoding="utf-8")
        tokens = extract_tokens(text)
        stats["references"] += len(tokens)
        for tok in sorted(tokens):
            if not (root / tok).exists():
                problems.append(f"{rel}: 引用的路径不存在 {tok}")
        problems.extend(check_section_numbers(str(rel), text))
    return problems, stats


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="现行文档的路径引用必须存在")
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--paths", nargs="*", type=Path, help="替换默认文档列表（相对 root 或绝对）")
    args = ap.parse_args(argv)
    docs = args.paths if args.paths else DEFAULT_DOCS
    problems, stats = check(args.root, docs)
    if problems:
        for p in problems:
            print(f"[FAIL] {p}")
        print(f"RESULT: FAIL ({len(problems)} issue(s))")
        return 1
    print(f"RESULT: PASS ({stats['docs']} 份现行文档，{stats['references']} 个路径引用全部存在)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
