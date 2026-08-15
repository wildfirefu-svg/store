"""Step 1: Recover deleted rules/MCQs from a frozen git baseline into quarantine.

Data conservation law: baseline_total = current_clean + current_quarantine.

This script identifies items present in a FROZEN baseline commit's
all_rules.json / all_mcq.jsonl but absent from the working-tree versions, using
multiset subtraction on immutable content fingerprints (P0-4), and appends them
to quarantine_rules.jsonl / quarantine_mcq.jsonl.

Baseline is pinned to a specific commit (--ref, default BASELINE_REF below), NOT
the drifting HEAD, so the recovery is reproducible (P1).

Usage:
    python scripts/recover_deleted_to_quarantine.py <book_dir> [--ref <commit>]

Example:
    python scripts/recover_deleted_to_quarantine.py qiongtongbaojian --ref 303d375
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.classic_artifacts import mcq_fp, rule_fp  # noqa: E402

KB_ROOT = ROOT / "knowledge_base" / "classic_texts"

# Frozen baseline commit BEFORE any remediation/recovery work. Do not change.
BASELINE_REF = "303d375"


def _git_show(ref: str, path: Path) -> str:
    rel = path.relative_to(Path.cwd()) if path.is_absolute() else path
    result = subprocess.run(
        ["git", "show", f"{ref}:{rel.as_posix()}"],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if result.returncode != 0:
        raise RuntimeError(f"git show failed for {ref}:{rel}: {result.stderr}")
    return result.stdout


def _load_rules(text: str) -> list[dict]:
    data = json.loads(text)
    return data if isinstance(data, list) else []


def _load_mcq(text: str) -> list[dict]:
    items = []
    for line in text.splitlines():
        line = line.strip()
        if line:
            items.append(json.loads(line))
    return items


def _load_quarantine(path: Path) -> list[dict]:
    if not path.exists():
        return []
    items = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            items.append(json.loads(line))
    return items


def _load_quarantine_from_git(ref: str, path: Path) -> list[dict]:
    try:
        text = _git_show(ref, path)
    except RuntimeError:
        return []
    return _load_mcq(text)


def _append_quarantine(path: Path, items: list[dict]) -> int:
    if not items:
        return 0
    with open(path, "a", encoding="utf-8") as f:
        for item in items:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    return len(items)


def _multiset_diff_items(
    baseline: list[dict], current: list[dict], existing_q: list[dict], fp_fn
) -> list[dict]:
    """Return baseline items whose content fingerprint exceeds current+quarantine count.

    Uses Counter multiset subtraction: for each fingerprint, if baseline has more
    copies than current_clean + existing_quarantine combined, the excess copies
    (taken from baseline) need to be recovered to quarantine.
    """
    baseline_fps = Counter(fp_fn(item) for item in baseline)
    current_fps = Counter(fp_fn(item) for item in current)
    q_fps = Counter(fp_fn(item) for item in existing_q)
    needed: Counter = baseline_fps - current_fps - q_fps

    result: list[dict] = []
    consumed: Counter = Counter()
    for item in baseline:
        fp = fp_fn(item)
        if consumed[fp] < needed.get(fp, 0):
            consumed[fp] += 1
            result.append(item)
    return result


def recover_book(dir_key: str, ref: str = BASELINE_REF) -> dict:
    book_dir = KB_ROOT / dir_key
    rules_path = book_dir / "all_rules.json"
    mcq_path = book_dir / "all_mcq.jsonl"
    q_rules_path = book_dir / "quarantine_rules.jsonl"
    q_mcq_path = book_dir / "quarantine_mcq.jsonl"

    baseline_rules_text = _git_show(ref, rules_path)
    baseline_mcq_text = _git_show(ref, mcq_path)

    baseline_rules = _load_rules(baseline_rules_text)
    current_rules = _load_rules(rules_path.read_text(encoding="utf-8"))
    baseline_mcqs = _load_mcq(baseline_mcq_text)
    current_mcqs = _load_mcq(mcq_path.read_text(encoding="utf-8"))

    baseline_q_rules = _load_quarantine_from_git(ref, q_rules_path)
    baseline_q_mcqs = _load_quarantine_from_git(ref, q_mcq_path)

    existing_q_rules = _load_quarantine(q_rules_path)
    existing_q_mcqs = _load_quarantine(q_mcq_path)

    deleted_rules = _multiset_diff_items(
        baseline_rules, current_rules, existing_q_rules, rule_fp
    )
    for r in deleted_rules:
        r["_quarantine_reason"] = "recovery: deleted without quarantine"
        r["_content_fingerprint"] = rule_fp(r)
        r["_recovered_from"] = f"git:{ref}"

    deleted_mcqs = _multiset_diff_items(
        baseline_mcqs, current_mcqs, existing_q_mcqs, mcq_fp
    )
    for m in deleted_mcqs:
        m["_quarantine_reason"] = "recovery: deleted without quarantine"
        m["_content_fingerprint"] = mcq_fp(m)
        m["_recovered_from"] = f"git:{ref}"

    n_rules = _append_quarantine(q_rules_path, deleted_rules)
    n_mcqs = _append_quarantine(q_mcq_path, deleted_mcqs)

    return {
        "book": dir_key,
        "baseline_ref": ref,
        "baseline_rules": len(baseline_rules),
        "current_rules": len(current_rules),
        "baseline_mcqs": len(baseline_mcqs),
        "current_mcqs": len(current_mcqs),
        "existing_quarantine_rules": len(existing_q_rules),
        "existing_quarantine_mcqs": len(existing_q_mcqs),
        "recovered_rules_to_quarantine": n_rules,
        "recovered_mcqs_to_quarantine": n_mcqs,
        "conservation_rules_before": len(baseline_rules) + len(baseline_q_rules),
        "conservation_rules_after": len(current_rules) + len(existing_q_rules) + n_rules,
        "conservation_mcqs_before": len(baseline_mcqs) + len(baseline_q_mcqs),
        "conservation_mcqs_after": len(current_mcqs) + len(existing_q_mcqs) + n_mcqs,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("book_dir")
    parser.add_argument("--ref", default=BASELINE_REF, help="Frozen baseline commit")
    args = parser.parse_args()

    result = recover_book(args.book_dir, args.ref)
    print(json.dumps(result, ensure_ascii=False, indent=2))

    ok = (
        result["conservation_rules_before"] == result["conservation_rules_after"]
        and result["conservation_mcqs_before"] == result["conservation_mcqs_after"]
    )
    if not ok:
        print("ERROR: conservation still violated after recovery!", file=sys.stderr)
        return 2
    print("OK: conservation verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
