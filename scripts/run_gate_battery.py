"""一键跑门禁电池（e422）。

每轮收尾要跑十余个只读门，此前靠手写 shell 循环：漏一个、名字打错、或者用了系统
`python`（缺依赖）都只表现为「输出少一行」，没有人会注意——这正是 §28 那类缺陷的上移版。

本脚本把电池固化为 `GATES`：逐个跑、解析 `RESULT:` 行、按预期归类（`pass` 或
`known-fail:<残留号>`），任一门与预期不符即整体 FAIL。用系统 `python` 直接拒绝运行
（`check_stability_map.py` 的 `--collect-only` 会全错，产出整片假 FAIL）。

`scripts/check_*.py` 只要存在，就必须出现在 `GATES`（每轮跑）或 `SLOW_GATES`（分钟级，
`--include-slow` 才跑）里；两边都没有即 FAIL——否则「门存在但没人跑」与「电池 PASS」
无法区分，这是 e450 发现的漏洞（`check_citation_integrity.py` 与两个密钥扫描当时都没接）。
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

GATES: tuple[tuple[str, str], ...] = (
    ("scripts/check_ledger_consistency.py", "pass"),
    ("scripts/check_doc_state_claims.py", "pass"),
    ("scripts/check_user_docs_contract.py", "pass"),
    ("scripts/check_quality_gates_numbers.py", "pass"),
    ("scripts/check_doc_citations.py", "pass"),
    ("scripts/check_stability_map.py", "pass"),
    ("scripts/check_task_matrix.py", "pass"),
    ("scripts/check_residues.py", "pass"),
    ("scripts/check_residue_accountability.py", "pass"),
    ("scripts/check_env_docs.py", "pass"),
    ("scripts/check_doc_identity.py", "pass"),
    ("scripts/check_rebuild_readiness.py", "pass"),
    ("scripts/check_runbook_regression_list.py", "pass"),
    ("scripts/check_round_ledger_coverage.py", "pass"),
    ("scripts/check_goal11_matrix.py", "pass"),
    ("scripts/check_packaging_inputs.py", "pass"),
    ("scripts/check_payload_modules.py", "pass"),
    ("scripts/check_delivery_checklist.py", "pass"),
    ("scripts/check_goal11_requirements.py", "pass"),
    ("scripts/check_goal11_status_consistency.py", "pass"),
    ("scripts/check_adjudication_request_facts.py", "pass"),
    ("scripts/check_state_write_receipts.py", "pass"),
    ("scripts/check_evidence_citations.py", "pass"),
    ("scripts/check_user_doc_references.py", "pass"),
    ("scripts/check_qs_evidence_index.py", "pass"),
    ("scripts/check_f_completion_matrix.py", "pass"),
    ("scripts/check_f_matrix_evidence.py", "pass"),
    ("scripts/check_identity_manifest.py", "pass"),
    ("scripts/check_citation_integrity.py", "pass"),
    ("scripts/check_secret_history.py", "pass"),
    ("scripts/check_qs_scenarios.py", "pass"),
    ("scripts/check_quality_gate_citations.py", "pass"),
    ("scripts/check_sse_evidence_binding.py", "pass"),
    ("scripts/check_gate_claim_consistency.py", "pass"),
    ("scripts/check_python_lint.py", "pass"),
    ("scripts/check_ci_lint_scope.py", "pass"),
    ("scripts/check_ci_steps.py", "pass"),
    ("scripts/check_affected_tests_map.py", "pass"),
    ("scripts/check_test_file_collection.py", "pass"),
    ("scripts/check_protected_data.py", "pass"),
    ("scripts/check_limitation_disclosure.py", "pass"),
    ("scripts/check_user_doc_citations.py", "pass"),
    ("scripts/check_env_defaults.py", "pass"),
    ("scripts/check_env_contract.py", "pass"),
    ("scripts/check_requirements_contract.py", "pass"),
    ("scripts/check_dependency_lock.py", "pass"),
    ("scripts/check_skip_inventory.py", "pass"),
    ("scripts/check_phase_matrix.py", "pass"),
    ("scripts/check_api_route_inventory.py", "pass"),
    ("scripts/check_mcp_tool_inventory.py", "pass"),
    ("scripts/check_entry_point_coverage.py", "pass"),
    ("scripts/check_ui_contract.py", "pass"),
    ("scripts/check_source_identity.py", "pass"),
    ("scripts/check_p081_cost_ledger.py", "pass"),
    ("scripts/check_verify_script_inventory.py", "pass"),
    ("scripts/verify_spec_closure.py", "pass"),
    ("scripts/check_installer_identity.py", "pass"),
    ("scripts/check_chart_correctness.py", "pass"),
    ("scripts/verify_release_manifest.py", "pass"),
    ("scripts/check_build_preflight.py", "known-fail:输出目录有载荷，开工前须具名授权"),
    ("scripts/check_batch_number_uniqueness.py", "pass"),
    ("scripts/check_gate_state_requirements.py", "pass"),
    ("scripts/check_revision_chains.py", "known-fail:R-30"),
)

#: 已知、已声明但本电池默认不跑的只读门（跑一轮分钟级，不适合每轮收尾）。
#: 用 `--include-slow` 一并跑；声明在此是为了让「未接入」与「故意不接入」不再无法区分。
SLOW_GATES: tuple[tuple[str, str], ...] = (
    ("scripts/check_secret_leaks.py", "pass"),
    ("scripts/check_preserved_payloads.py", "pass"),
    # R-81（e656/e657）：载荷新鲜度按派生集合重算。r135 载荷（20:54:52）晚于全部派生源码，
    # e694 起转 pass；R-81 随之关闭（构建顺序见 release-manifest 的 revision_history）。
    ("scripts/check_payload_freshness.py", "pass"),
)
SLOW_REASONS: dict[str, str] = {
    "scripts/check_payload_freshness.py": "扫 85 个派生运行时源码并比 mtime，秒级；r135 起 PASS（R-81 关闭）",
    "scripts/check_secret_leaks.py": "整树泄漏扫描约 170s（4787 个文件）",
    "scripts/check_preserved_payloads.py": "复算 dist/preserved 已保全载荷 875MB/5.7k 文件逐份 sha256，约 10s",
}


def _venv_python(root: Path) -> Path:
    return (root / ".venv/Scripts/python.exe").resolve()


def declared_scripts(gates: tuple[tuple[str, str], ...]) -> set[str]:
    return {rel for rel, _ in gates} | {rel for rel, _ in SLOW_GATES}


def undeclared_gates(root: Path, gates: tuple[tuple[str, str], ...]) -> list[str]:
    """`scripts/check_*.py` 里既不在 GATES 也不在 SLOW_GATES 的门 → 静默漏跑。"""
    root = Path(root)
    found = {f"scripts/{p.name}" for p in (root / "scripts").glob("check_*.py")} if (root / "scripts").is_dir() else set()
    return sorted(found - declared_scripts(gates))


#: 每个 known-fail 门必须能说出「失败的就是当年裁定的那件事」。声明症状一条都没出现，
#: 说明该门现在的失败原因已经换了一件（可能是真回归，也可能是条件变了），按设计 FAIL
#: 就不再自动通过——否则 known-fail 等于「怎么坏都算合格」（e453）。
KNOWN_FAIL_SYMPTOMS: dict[str, tuple[str, ...]] = {
    "scripts/check_revision_chains.py": ("不连续",),
    "scripts/check_build_preflight.py": ("需 --authorization-ref", "自查通过的完整保全副本"),
}


def _result_line(stdout: str) -> str | None:
    hits = [ln.strip() for ln in stdout.splitlines() if ln.strip().startswith("RESULT:")]
    return hits[-1] if hits else None


def classify(
    expect: str,
    rc: int,
    line: str | None,
    stdout: str = "",
    symptoms: tuple[str, ...] | None = None,
) -> tuple[str, str]:
    """→ (status, detail)，status ∈ {'pass','fail'}。"""
    if line is None:
        return "fail", f"没有 RESULT 行（rc={rc}）—— 无法判断，不能算通过"
    ok_line = line.startswith("RESULT: PASS")
    if expect == "pass":
        return ("pass", "PASS") if ok_line and rc == 0 else ("fail", f"预期 PASS，实得 {line}（rc={rc}）")
    if expect.startswith("known-fail:"):
        residue = expect.split(":", 1)[1].strip()
        if not residue:
            return "fail", "known-fail 没有写明是哪条已知失败（残留号或一句话原因）—— 归不了因就不能算合格"
        if not (rc != 0 and line.startswith("RESULT: FAIL")):
            return "fail", f"预期 {residue} 的已知 FAIL，实得 {line}（rc={rc}）—— 不许静默变绿"
        if not symptoms:
            return "fail", (f"已知失败 {residue} 没有声明症状（KNOWN_FAIL_SYMPTOMS 缺该门）—— "
                            "无法区分「按设计的已知失败」与「换了个原因失败」")
        hits = [s for s in symptoms if s and s in stdout]
        if not hits:
            return "fail", (f"已知失败 {residue} 的声明症状一条都没出现（期望其一："
                            f"{'、'.join(symptoms)}）—— 该门的失败原因已不是当初裁定的那件，须重新裁定")
        return "pass", f"按设计 FAIL（{residue}；命中症状「{hits[0]}」）"
    return "fail", f"未知预期 {expect!r}"


def open_residues(root: Path) -> set[str]:
    """残留注册表里仍处于 open 的条目 id；文件缺失时返回空集。"""
    registry = Path(root) / "docs/acceptance/software-delivery/r13-2026-10-22/residue-registry.json"
    if not registry.is_file():
        return set()
    try:
        data = json.loads(registry.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return set()
    items = data.get("items") if isinstance(data, dict) else None
    if not isinstance(items, list):
        return set()
    return {str(i.get("id")) for i in items if isinstance(i, dict) and str(i.get("status", "")).lower() == "open"}


def check(root: Path = ROOT, gates: tuple[tuple[str, str], ...] = GATES, timeout: int = 600) -> tuple[list[str], dict]:
    root = Path(root)
    problems: list[str] = []
    facts: dict = {"python": None, "gates": [], "passed": 0, "known_fail": 0, "undeclared": []}

    want = _venv_python(root)
    if not want.is_file():
        problems.append(f"找不到项目虚拟环境解释器：{want}")
        return problems, facts
    if Path(sys.executable).resolve() != want:
        problems.append(f"必须用 {want} 运行（系统 python 缺依赖会造出整片假 FAIL），当前是 {sys.executable}")
        return problems, facts
    facts["python"] = str(want)
    opens = open_residues(root)
    facts["open_residues"] = len(opens)
    undeclared = undeclared_gates(root, gates)
    facts["undeclared"] = undeclared
    for rel in undeclared:
        problems.append(f"{rel}: 存在但既未接入 GATES 也未在 SLOW_GATES 声明——电池 PASS 不代表它跑过")

    for rel, expect in gates:
        script = root / rel
        if not script.is_file():
            problems.append(f"门禁脚本不存在：{rel}")
            facts["gates"].append({"script": rel, "status": "fail", "detail": "missing"})
            continue
        try:
            proc = subprocess.run(
                [sys.executable, "-X", "utf8", str(script)],
                cwd=str(root), capture_output=True, text=True, encoding="utf-8", timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            problems.append(f"{rel}: 超时（>{timeout}s）")
            facts["gates"].append({"script": rel, "status": "fail", "detail": "timeout"})
            continue
        line = _result_line(proc.stdout)
        status, detail = classify(expect, proc.returncode, line, stdout=proc.stdout,
                                  symptoms=KNOWN_FAIL_SYMPTOMS.get(rel))
        if status == "pass" and expect.startswith("known-fail:R-"):
            residue = expect.split(":", 1)[1].strip()
            if residue not in opens:
                status, detail = "fail", (f"已知失败 {residue} 已不在残留注册表的 open 清单里"
                                          "（或注册表缺该条）—— known-fail 不能指向一条已关闭/不存在的残留")
        facts["gates"].append({"script": rel, "expect": expect, "rc": proc.returncode,
                               "result": line, "status": status, "detail": detail})
        if status == "pass":
            facts["known_fail" if expect.startswith("known-fail:") else "passed"] += 1
        else:
            problems.append(f"{rel}: {detail}")
    return problems, facts


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--json-out", default=None)
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--include-slow", action="store_true",
                    help="一并跑 SLOW_GATES（分钟级只读扫描），默认跳过并在输出里声明")
    args = ap.parse_args(argv)

    gates = GATES + SLOW_GATES if args.include_slow else GATES
    problems, facts = check(Path(args.root), gates, args.timeout)
    for g in facts["gates"]:
        flag = "ok  " if g["status"] == "pass" else "FAIL"
        print(f"[{flag}] {g['script']:<44} {g['detail']}")
    print(f"gate battery: {facts['passed']} pass / {facts['known_fail']} known-fail / {len(gates)} total")
    if not args.include_slow:
        skipped = "；".join(f"{rel}（{SLOW_REASONS.get(rel, '慢')}）" for rel, _ in SLOW_GATES)
        print(f"未纳入本轮（已声明，--include-slow 可跑）：{skipped}")
    print(f"check_* 覆盖：{len(declared_scripts(gates))} 门已声明 / 未声明 {len(facts.get('undeclared') or [])} 个")
    if problems:
        for p in problems:
            print(f"[FAIL] {p}")
        print(f"RESULT: FAIL ({len(problems)} issue(s))")
    else:
        print("RESULT: PASS (全部门禁与预期一致)")
    if args.json_out:
        Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json_out).write_text(
            json.dumps({"ok": not problems, "problems": problems, "facts": facts}, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8",
        )
    return 0 if not problems else 2


if __name__ == "__main__":
    raise SystemExit(main())
