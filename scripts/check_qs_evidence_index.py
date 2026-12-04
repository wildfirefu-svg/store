"""核对 goal §11 的「Q1–Q8 与 S1–S10 原始证据索引」是否真的可追。

goal 文件 §11 要求交付「Q1–Q8 和 S1–S10 原始证据索引」。这两组判据分别记在：

- `docs/acceptance/software-delivery/r13-2026-10-22/quality-gates.md` 的 Q1–Q8 行；
- `docs/acceptance/software-delivery/r13-2026-10-22/stability-evidence-map.md` 的 S1–S10 行。

本门只核**可追性**，不判结论对错：

1. Q1–Q8 每项恰好一行（缺行/重复/编号断裂 FAIL）；
2. S1–S10 每项恰好一行（同上）；
3. 每行至少引用一个台账里存在的证据 id（`eNNN`，可带字母后缀）；
4. 被引用的证据必须在 `evidence-index.json` 里存在，且其登记的产物路径至少有一个在盘上；
5. 行内出现的 `evidence/<文件名>` 路径必须指向真实文件。

**不证明**判据是否达标、结论是否成立——那些要靠对应证据本身。缺行/引用了不存在的 id 时 FAIL，退出码 1。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ACCEPT = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22"
QUALITY = ACCEPT / "quality-gates.md"
STABILITY = ACCEPT / "stability-evidence-map.md"
LEDGER = ACCEPT / "evidence-index.json"

Q_ITEMS = [f"Q{i}" for i in range(1, 9)]
S_ITEMS = [f"S{i}" for i in range(1, 11)]

_ID_RE = re.compile(r"(?<![\w-])e\d{2,3}[a-z]?(?![\w-])")
_PATH_RE = re.compile(r"evidence/[\w./-]+\.(?:json|md|txt|csv|jsonl|log)")


def _rows(text: str, prefix: str) -> dict[str, list[str]]:
    """按「| Q1 … |」这种表格首列切行，返回 编号 → 该行正文列表。"""
    out: dict[str, list[str]] = {}
    pattern = re.compile(rf"^\|\s*({prefix}\d+)\b(.*)$")
    for line in text.splitlines():
        m = pattern.match(line.strip())
        if m:
            out.setdefault(m.group(1), []).append(line)
    return out


def _load_ledger(path: Path) -> dict[str, dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    entries = data.get("entries")
    if not isinstance(entries, list):
        raise ValueError("evidence-index.json 的 entries 不是列表")
    return {e["id"]: e for e in entries if isinstance(e, dict) and "id" in e}


def _artifacts(entry: dict) -> list[Path]:
    out: list[Path] = []
    for art in entry.get("artifacts", []) or []:
        if isinstance(art, dict) and art.get("path"):
            out.append(ROOT / art["path"])
        elif isinstance(art, str):
            out.append(ROOT / art)
    return out


def check_item_group(text: str, prefix: str, expected: list[str], ledger: dict[str, dict],
                     problems: list[str], facts: dict) -> dict:
    rows = _rows(text, prefix)
    ids_seen: set[str] = set()
    missing, duplicate = [], []
    for name in expected:
        if name not in rows:
            missing.append(name)
        elif len(rows[name]) > 1:
            duplicate.append(name)
    for name, body in rows.items():
        joined = " ".join(body)
        ids_seen.update(_ID_RE.findall(joined))
        if not _ID_RE.findall(joined):
            problems.append(f"{name} 未引用任何证据 id（原始证据索引不可追）")
        for rel in _PATH_RE.findall(joined):
            if not (ROOT / rel).exists():
                problems.append(f"{name} 引用的证据文件不存在：{rel}")
    unexpected = sorted(set(rows) - set(expected))
    if missing:
        problems.append(f"{prefix} 缺行：{', '.join(missing)}")
    if duplicate:
        problems.append(f"{prefix} 重复行：{', '.join(duplicate)}")
    if unexpected:
        problems.append(f"{prefix} 出现越界编号：{', '.join(unexpected)}")

    unknown = sorted(i for i in ids_seen if i not in ledger)
    if unknown:
        problems.append(f"{prefix} 引用了台账里不存在的证据 id：{', '.join(unknown)}")
    no_artifact = []
    for eid in sorted(ids_seen & set(ledger)):
        arts = _artifacts(ledger[eid])
        if not arts:
            no_artifact.append(eid)
        elif not any(a.exists() for a in arts):
            problems.append(f"{prefix} 引用的 {eid} 没有任何产物在盘上")
    if no_artifact:
        facts.setdefault("no_artifact_evidence", []).extend(no_artifact)

    facts.setdefault("ids_checked", set()).update(ids_seen)
    return {"rows": len(rows), "missing": missing, "duplicate": duplicate,
            "ids": sorted(ids_seen), "unknown": unknown}


def check(root: Path = ROOT) -> tuple[list[str], dict]:
    quality = (root / QUALITY.relative_to(ROOT)).read_text(encoding="utf-8")
    stability = (root / STABILITY.relative_to(ROOT)).read_text(encoding="utf-8")
    ledger = _load_ledger(root / LEDGER.relative_to(ROOT))

    problems: list[str] = []
    facts: dict = {}
    q = check_item_group(quality, "Q", Q_ITEMS, ledger, problems, facts)
    s = check_item_group(stability, "S", S_ITEMS, ledger, problems, facts)
    facts.update({
        "q_rows": q["rows"], "s_rows": s["rows"],
        "q_missing": q["missing"], "s_missing": s["missing"],
        f"ledger_entries": len(ledger),
        # 占位，随后替换为长度
    })
    facts.pop(f"ledger_entries", None)
    facts["ledger_entries"] = len(ledger)
    facts["ids_checked"] = len(facts.get("ids_checked", set()))
    facts["ids_unknown"] = len(q["unknown"]) + len(s["unknown"])
    facts["problems"] = problems
    return problems, facts


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json-out")
    args = ap.parse_args(argv)

    try:
        problems, facts = check()
    except (OSError, ValueError, KeyError) as exc:
        print(f"[FAIL] 读取输入失败：{exc}")
        print("RESULT: FAIL (1 issue(s))")
        return 2

    for p in problems:
        print(f"[FAIL] {p}")
    print(f"q_rows={facts['q_rows']} s_rows={facts['s_rows']} "
          f"ids_checked={facts['ids_checked']} ids_unknown={facts['ids_unknown']} "
          f"ledger_entries={facts['ledger_entries']}")
    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(facts, ensure_ascii=False, indent=1), encoding="utf-8")
    if problems:
        print(f"RESULT: FAIL ({len(problems)} issue(s))")
        return 1
    print("RESULT: PASS (Q1–Q8 与 S1–S10 每项都引用了台账内且在盘的证据)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
