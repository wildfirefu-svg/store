"""核 runbook §28「门禁自身的有界回归」清单与预期用例数（e421）。

§28 是执行方每轮收尾要跑的命令。它原本列 15 个测试文件，此后又加了
`test_ledger_consistency`、`test_doc_state_claims`、`test_user_docs_contract`、
`test_doc_identity_check`、`test_revision_chains`、`test_rebuild_readiness` 六个，
文档仍停在旧清单与旧数字（166 passed）——照它跑就漏掉新增门禁的回归。

本检查把清单固化为 `CANONICAL`：文档里多列、少列、列了不存在的文件都 FAIL；
`--check-count` 再跑一次 `--collect-only` 核对文档写的用例数（默认只核结构，
因为收集要几秒）。
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22/acceptance-verification-runbook.md"
SECTION = "## 28."
COUNT_RE = re.compile(r"预期\s*`?(\d+)\s*passed`?")

# 门禁与鉴权相关的有界回归：每个检查器/验证脚本对应的测试文件，加鉴权流。
CANONICAL: tuple[str, ...] = (
    "tests/test_f4_condition_factors.py",
    "tests/test_f11_feedback_archive_scope.py",
    "tests/test_ledger_consistency.py",
    "tests/test_doc_state_claims.py",
    "tests/test_user_docs_contract.py",
    "tests/test_quality_gates_numbers.py",
    "tests/test_doc_citations.py",
    "tests/test_stability_map_check.py",
    "tests/test_task_matrix_check.py",
    "tests/test_residue_registry_check.py",
    "tests/test_env_docs_check.py",
    "tests/test_doc_identity_check.py",
    "tests/test_revision_chains.py",
    "tests/test_rebuild_readiness.py",
    "tests/test_secret_leaks.py",
    "tests/test_secret_history.py",
    "tests/test_snapshot_identity.py",
    "tests/test_evidence_snapshot.py",
    "tests/test_evidence_migration_plan.py",
    "tests/test_evidence_reconcile.py",
    "tests/test_verify_payload_auth_fix.py",
    "tests/test_verify_release_candidate.py",
    "tests/test_auth_session_flow.py",
    "tests/test_round_ledger_coverage.py",
    "tests/test_qs_evidence_index.py",
    "tests/test_goal11_matrix.py",
    "tests/test_runbook_regression_list.py",
    "tests/test_gate_battery.py",
    "tests/test_mcp_host_binding.py",
    "tests/test_build_preflight.py",
    "tests/test_packaging_inputs.py",
    "tests/test_payload_modules.py",
    "tests/test_verify_candidate_runtime.py",
    "tests/test_build_installer_single_shot.py",
    "tests/test_delivery_checklist.py",
    "tests/test_f_completion_matrix.py",
    "tests/test_identity_manifest.py",
    "tests/test_f5_archive_followup.py",
    "tests/test_verify_upgrade_r126_r128.py",
    "tests/test_check_goal11_requirements.py",
    "tests/test_installer_identity.py",
    "tests/test_verify_quickstart_flow.py",
    "tests/test_quickstart_contract_floor.py",
    "tests/test_stability_s4_multiprocess.py",
    "tests/test_entry_tools_parity.py",
)


def _section(text: str) -> str | None:
    start = text.find(SECTION)
    if start < 0:
        return None
    nxt = text.find("\n## ", start + len(SECTION))
    return text[start : nxt if nxt > 0 else len(text)]


def check(root: Path = ROOT, doc: Path | None = None, check_count: bool = False) -> tuple[list[str], dict]:
    root = Path(root)
    doc = Path(doc) if doc is not None else root / DOC.relative_to(ROOT)
    problems: list[str] = []
    facts: dict = {"files": [], "claimed_count": None, "collected": None}

    text = doc.read_text(encoding="utf-8")
    block = _section(text)
    if block is None:
        problems.append(f"{doc.name}: 找不到「{SECTION}」小节")
        return problems, facts

    code = block[block.find("```") :] if "```" in block else block
    files = re.findall(r"tests/test_[A-Za-z0-9_]+\.py", code)
    facts["files"] = files
    if not files:
        problems.append("§28 代码块里解析不到任何 tests/test_*.py —— 清单为空不能算通过")
    dupes = {f for f in files if files.count(f) > 1}
    if dupes:
        problems.append(f"§28 重复列出：{', '.join(sorted(dupes))}")
    missing = [f for f in CANONICAL if f not in files]
    extra = [f for f in files if f not in CANONICAL]
    if missing:
        problems.append(f"§28 少列：{', '.join(missing)}")
    if extra:
        problems.append(f"§28 多列（不在门禁集合内）：{', '.join(extra)}")
    for rel in files:
        if not (root / rel).is_file():
            problems.append(f"§28 列了不存在的文件：{rel}")

    m = COUNT_RE.search(code)
    if m:
        facts["claimed_count"] = int(m.group(1))

    if check_count:
        if facts["claimed_count"] is None:
            problems.append("§28 未写预期用例数（`预期 N passed`）")
        else:
            proc = subprocess.run(
                [sys.executable, "-m", "pytest", *files, "-q", "--collect-only"],
                cwd=str(root), capture_output=True, text=True, encoding="utf-8", timeout=180,
            )
            hit = re.search(r"(\d+)\s+tests? collected", proc.stdout)
            if not hit:
                problems.append("§28 用例数核对失败：--collect-only 未给出收集数")
            else:
                facts["collected"] = int(hit.group(1))
                if facts["collected"] != facts["claimed_count"]:
                    problems.append(
                        f"§28 预期 {facts['claimed_count']} passed，实际收集 {facts['collected']} 条"
                    )
    return problems, facts


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--doc", default=None)
    ap.add_argument("--check-count", action="store_true", help="跑 --collect-only 核对预期用例数")
    ap.add_argument("--json-out", default=None)
    args = ap.parse_args(argv)

    problems, facts = check(Path(args.root), Path(args.doc) if args.doc else None, args.check_count)
    print(f"files={len(facts['files'])} canonical={len(CANONICAL)} claimed={facts['claimed_count']} collected={facts['collected']}")
    if problems:
        for p in problems:
            print(f"[FAIL] {p}")
        print(f"RESULT: FAIL ({len(problems)} issue(s))")
    else:
        print("RESULT: PASS (§28 清单与门禁集合一致)")
    if args.json_out:
        import json

        Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json_out).write_text(
            json.dumps({"ok": not problems, "problems": problems, "facts": facts}, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8",
        )
    return 0 if not problems else 2


if __name__ == "__main__":
    raise SystemExit(main())
