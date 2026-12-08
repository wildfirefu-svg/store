"""Check that user-facing docs only cite evidence ids, residues and paths that exist.

Why this exists (e671, 2026-12-02): ``docs/user/*.md`` and ``README.md`` are the only
documents a user ever reads, and they cite acceptance evidence by id ("e646", "e652"),
residues by code ("R-83") and repository paths by backtick. Before this gate, nothing
checked those references: a doc could cite an id that was never registered, or a path
that moved, and every gate stayed green. The sweep in e667/e668/e669 found stale claims
three rounds running, which is what motivated turning the check into a gate.

Rules:

1. Sources: ``docs/user/*.md`` plus ``README.md`` (the user-facing surface, not the
   acceptance ledger, which has its own citation gate).
2. An evidence id is ``e`` followed by 3+ digits; it must exist in ``evidence-index.json``.
3. A residue id is ``R-<digits>`` or ``R-P<digits>-<digits>``; it must exist in
   ``residue-registry.json`` (open or closed — the point is that it was real).
4. A backticked path is checked only when it starts with a known top-level directory
   (``scripts/``, ``installer/``, ``docs/``, ``knowledge-base/``, ``static/``,
   ``tests/``, ``benchmark/``, ``templates/``) and ends with a file extension; those
   are claims the file is there. Prose ellipses (``docs/acceptance/.../x.md``) and
   globs are skipped: they abbreviate, they do not claim.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACC = ROOT / "docs" / "acceptance" / "software-delivery" / "r13-2026-10-22"
INDEX = ACC / "evidence-index.json"
REGISTRY = ACC / "residue-registry.json"

USER_DOCS = ("docs/user/known-limitations.md", "docs/user/quickstart.md",
             "docs/user/p11-packaging-checklist.md", "README.md")
EVIDENCE_RE = re.compile(r"\be\d{3,5}\b")
RESIDUE_RE = re.compile(r"\bR-(?:P\d+-\d+|\d+)\b")
PATH_RE = re.compile(r"`((?:scripts|installer|docs|knowledge-base|static|tests|benchmark|templates)/[^`\s]+\.(?:py|md|json|db|js|ne|spec|yml|yaml))`")
TOP_LEVELS = ("scripts/", "installer/", "docs/", "knowledge-base/", "static/", "tests/", "benchmark/", "templates/")


def load_ids(index: Path = INDEX, registry: Path = REGISTRY) -> tuple[set[str], set[str]]:
    data = json.loads(index.read_text(encoding="utf-8"))
    ids = {entry["id"] for entry in data.get("entries", []) if entry.get("id")}
    reg = json.loads(registry.read_text(encoding="utf-8"))
    residues = {item["id"] for item in reg.get("items", []) if item.get("id")}
    return ids, residues


def scan(text: str) -> tuple[set[str], set[str], set[str]]:
    return set(EVIDENCE_RE.findall(text)), set(RESIDUE_RE.findall(text)), set(PATH_RE.findall(text))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json-out")
    ap.add_argument("--root", default=str(ROOT))
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    ids, residues = load_ids()
    missing_e: list[tuple[str, str]] = []
    missing_r: list[tuple[str, str]] = []
    missing_p: list[tuple[str, str]] = []
    checked = 0
    for rel in USER_DOCS:
        path = root / rel
        if not path.is_file():
            print(f"[WARN] 文档不存在：{rel}")
            continue
        e_hits, r_hits, p_hits = scan(path.read_text(encoding="utf-8"))
        checked += 1
        for hit in sorted(e_hits):
            if hit not in ids:
                missing_e.append((rel, hit))
        for hit in sorted(r_hits):
            if hit not in residues:
                missing_r.append((rel, hit))
        for hit in sorted(p_hits):
            if "..." in hit:          # 正文里的省略写法（docs/acceptance/.../x.md），不是路径声明
                continue
            if hit.startswith(TOP_LEVELS) and not (root / hit).exists():
                missing_p.append((rel, hit))
    issues = len(missing_e) + len(missing_r) + len(missing_p)
    detail = {"checked_docs": checked, "missing_evidence": missing_e,
              "missing_residues": missing_r, "missing_paths": missing_p}
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(detail, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    for rel, hit in missing_e:
        print(f"[FAIL] {rel}: 引用了不存在的证据 {hit}")
    for rel, hit in missing_r:
        print(f"[FAIL] {rel}: 引用了不存在的残留 {hit}")
    for rel, hit in missing_p:
        print(f"[FAIL] {rel}: 引用的路径不存在 {hit}")
    if issues:
        print(f"RESULT: FAIL ({issues} issue(s); docs={checked})")
        return 1
    print(f"RESULT: PASS (docs={checked}；引用的证据 id、残留 id 与仓库路径均存在)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
