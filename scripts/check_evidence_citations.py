"""Check that evidence files cited by the live acceptance documents are registered.

Why this exists (e457, 2026-11-19): the rolling documents cite evidence by path
(``evidence/e12-chat-archive-suite.txt`` and friends). The ledger only checks the
paths *it* lists; nothing checked that a *cited* path is registered. An
unregistered file can be edited, truncated or replaced and every gate stays green,
because no recorded hash exists to compare against. The document then points at a
file whose content nobody can vouch for.

Rules:

1. Sources are the live (rolling) documents only. Historical review logs may cite
   paths that were never produced (command examples, globs); those are frozen
   text, not the current delivery story.
2. A citation is any ``evidence/...`` path with a known file extension.
3. If the cited path exists as a file, it must appear as a registered artifact
   path in ``evidence-index.json``.
4. Citations that do not resolve to a file are counted and listed as
   ``unresolved`` but do not fail the gate: a command example such as
   ``--json-out evidence/e435-raw/x.json`` and a ``*`` glob are not claims that
   the file exists today. They are printed so drift is visible.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACC = ROOT / "docs" / "acceptance" / "software-delivery" / "r13-2026-10-22"
INDEX = ACC / "evidence-index.json"

LIVE_DOCS = (
    "acceptance-verification-runbook.md",
    "adjudication-index.md",
    "decisions.md",
    "status.md",
    "quality-gates.md",
    "final-acceptance-readiness.md",
    "goal-11-deliverable-matrix.md",
    "delivery-package-checklist.md",
    "f1-f11-completion-matrix.md",
    "r27-rebuild-playbook.md",
    "q2-eval-contract.md",
    "adjudication-request-20261119-r156.md",
    "goal11-status-divergences.md",
)

EXT = r"(?:txt|json|jsonl|log|png|md|csv|html|xlsx|pdf|xml|ya?ml|sha256|py)"
CITATION_RE = re.compile(rf"evidence/[A-Za-z0-9_.\-/]+\.{EXT}")


def registered_paths(index: Path = INDEX) -> set[str]:
    data = json.loads(index.read_text(encoding="utf-8"))
    out: set[str] = set()
    for entry in data.get("entries", []):
        for artifact in entry.get("artifacts", []):
            path = artifact.get("path")
            if path:
                out.add(path)
    return out


def citations(text: str) -> set[str]:
    return set(CITATION_RE.findall(text))


def canonical(rel: str, acc: Path = ACC, root: Path = ROOT) -> str:
    """Return the repository-relative path for a citation written under ACC."""
    if rel.startswith("docs/"):
        return rel
    return f"{acc.relative_to(root).as_posix()}/{rel}"


def evaluate(acc: Path = ACC, index: Path = INDEX, root: Path = ROOT) -> tuple[list[str], dict[str, int]]:
    registered = registered_paths(index)
    problems: list[str] = []
    unregistered: list[str] = []
    unresolved: list[str] = []
    seen = 0
    docs = 0
    for name in LIVE_DOCS:
        doc = acc / name
        if not doc.is_file():
            problems.append(f"{name}: 现存文档缺失，无法核对引用")
            continue
        docs += 1
        for rel in sorted(citations(doc.read_text(encoding="utf-8", errors="replace"))):
            seen += 1
            target = root / canonical(rel, acc, root)
            if not target.is_file():
                unresolved.append(f"{name}: {rel}")
                continue
            if canonical(rel, acc, root) not in registered:
                unregistered.append(f"{name}: {rel}")
    for line in unregistered:
        problems.append(f"{line}（文件存在但台账没有登记它的哈希）")
    return problems, {
        "docs": docs,
        "citations": seen,
        "unregistered": len(unregistered),
        "unresolved": len(unresolved),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evidence citations must be registered artifacts")
    parser.add_argument("--acc", type=Path, default=ACC)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)

    problems, facts = evaluate(acc=args.acc, index=args.acc / "evidence-index.json", root=args.root)
    print(
        f"live_docs={facts['docs']} citations={facts['citations']} "
        f"unregistered={facts['unregistered']} unresolved={facts['unresolved']}"
    )
    for problem in problems:
        print(f"[FAIL] {problem}")
    verdict = "PASS" if not problems else f"FAIL ({len(problems)} issue(s))"
    print(f"RESULT: {verdict}")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
