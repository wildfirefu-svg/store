"""Bind the numbers quoted in `quality-gates.md` to their machine sources.

`quality-gates.md` is a living hand-maintained document: the readiness state block is
re-derived from evidence by `check_doc_state_claims.py`, but the Q-row numbers are not.
This checker re-reads `release-manifest.json`, `fullsuite-baseline.json` and the pinned
pinning receipt, then asserts the quoted values still match. Retracted conclusions are
listed in `RETRACTED_PHRASES` so that they cannot quietly return.

Exit codes: 0 = all bindings hold, 1 = at least one mismatch.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ACC_DEFAULT = Path("docs/acceptance/software-delivery/r13-2026-10-22")
QG_DEFAULT = ACC_DEFAULT / "quality-gates.md"

# Sentences whose conclusion was retracted by adjudication; they must not reappear as facts.
RETRACTED_PHRASES = (
    "四个失败是同一漂移的四个症状",
    "KB 在冻结后已变",
)


def _row(text: str, key: str) -> str:
    """Return the table row that starts with `| <key>`, or '' when absent."""
    for line in text.splitlines():
        if line.startswith(f"| {key}"):
            return line
    return ""


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _receipt_path(acc_dir: Path, baseline: dict) -> Path:
    """Locate the pinned receipt: repo-relative first, else inside the given acc dir."""
    raw = baseline["receipt"]["path"]
    direct = Path(raw)
    if direct.is_file():
        return direct
    fallback = acc_dir / "evidence" / direct.name
    if fallback.is_file():
        return fallback
    raise FileNotFoundError(f"pinned receipt 不存在: {raw}")


def check(acc_dir: Path, qg_path: Path) -> list[str]:
    problems: list[str] = []
    manifest = _load(acc_dir / "release-manifest.json")
    baseline = _load(acc_dir / "fullsuite-baseline.json")
    receipt = _load(_receipt_path(acc_dir, baseline))

    text = qg_path.read_text(encoding="utf-8")
    q7 = _row(text, "Q7")
    q8 = _row(text, "Q8")
    if not q7:
        problems.append("quality-gates: 找不到 Q7 行")
    if not q8:
        problems.append("quality-gates: 找不到 Q8 行")

    # --- Q7: pinned baseline identity and its counts ---
    if q7:
        pinned = baseline["evidence_id"]
        if pinned not in q7:
            problems.append(f"Q7: 未引用 pinned baseline 证据 id {pinned}")
        result = receipt.get("result", {})
        counts = f"{result.get('passed')} passed / {result.get('failed')} failed"
        if counts not in q7:
            problems.append(f"Q7: 计数与 {pinned} 不符（期望 {counts}）")

    # --- Q8: current delivery identity ---
    if q8:
        bundle = manifest["bundle"]
        inst = manifest["installer"]
        # QG 用省略号缩写长哈希（如 491734fa…），故只绑定前 8 位；字节数与 build id 精确绑定。
        pairs = [
            ("载荷 sha256 前缀", bundle["exe_sha256"][:8] + "…"),
            ("载荷字节数", f"{bundle['exe_bytes']:,} B"),
            ("default 安装器 sha256 前缀", inst["sha256"][:8] + "…"),
            ("noreg 安装器 sha256 前缀", inst["test_variant_sha256"][:8] + "…"),
            ("build id 短号", "r" + inst["build_id"].split("r")[-1]),
        ]
        for label, needle in pairs:
            if needle not in q8:
                problems.append(f"Q8: 未出现{label}（{needle}）")

    # --- retracted conclusions must not reappear in the gate rows ---
    for phrase in RETRACTED_PHRASES:
        if phrase in q7:
            problems.append(f"Q7: 出现已撤回的结论「{phrase}」")
    return problems


def _ints(node) -> set[int]:
    """Collect every integer anywhere inside a nested JSON structure."""
    found: set[int] = set()
    stack = [node]
    while stack:
        cur = stack.pop()
        if isinstance(cur, bool):
            continue
        if isinstance(cur, int):
            found.add(cur)
        elif isinstance(cur, dict):
            stack.extend(cur.values())
        elif isinstance(cur, list):
            stack.extend(cur)
    return found


def check_q_rows(acc_dir: Path, text: str) -> list[str]:
    """Bind Q2–Q5 numbers to evidence JSON / the stability map. Rows that do not exist are skipped."""
    problems: list[str] = []
    entries = _load(acc_dir / "evidence-index.json")["entries"]
    by_id = {e["id"]: e for e in entries}

    q2 = _row(text, "Q2")
    if q2:
        src = acc_dir / "evidence" / "e310-q2-identity-supply.json"
        if not src.is_file():
            problems.append("Q2: 缺机读来源 evidence/e310-q2-identity-supply.json")
        else:
            have = _ints(_load(src))
            for value in (4326, 4215):
                if value not in have:
                    problems.append(f"Q2: e310 盘点里没有 {value}")
                elif f"{value:,}" not in q2:
                    problems.append(f"Q2: 未出现 {value:,}（与 e310 盘点不一致）")

    q3 = _row(text, "Q3")
    if q3:
        levels = (by_id.get("e354") or {}).get("result", {}).get("levels")
        if not isinstance(levels, dict):
            problems.append("Q3: e354 没有 result.levels")
        else:
            pairs = [
                ("章级 literal", f"{levels['literal']:,}"),
                ("unresolved", str(levels["unresolved"])),
                ("总数恒等", f"{levels['total']:,}/{levels['total']:,}"),
            ]
            for label, needle in pairs:
                if needle not in q3:
                    problems.append(f"Q3: 未出现{label}（{needle}）")

    q4 = _row(text, "Q4")
    if q4:
        values = (by_id.get("e355") or {}).get("result", {}).get("reproduced_values")
        if not isinstance(values, dict):
            problems.append("Q4: e355 没有 result.reproduced_values")
        else:
            for label, needle in (
                ("非空阻断数", str(values["rejected_nonempty"])),
                ("代理误拒率", f"{values['false_reject_proxy_rate']:.4f}"),
            ):
                if needle not in q4:
                    problems.append(f"Q4: 未出现{label}（{needle}）")

    q5 = _row(text, "Q5")
    if q5:
        csm = _load_sibling("check_stability_map")
        rows, _summary, _problems = csm.parse(acc_dir / "stability-obligation-assertion-map.md")
        expected = f"{len(rows)} 个子句"
        if expected not in q5:
            problems.append(f"Q5: 未出现「{expected}」（映射表实际子句数）")
    return problems


def _load_sibling(name: str):
    """Load another scripts/ module by path (tests import this file without scripts/ on sys.path)."""
    import importlib.util

    path = Path(__file__).resolve().parent / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_matrix(acc_dir: Path, matrix_path: Path) -> list[str]:
    """Bind the current-status block of goal-11-deliverable-matrix.md to machine sources."""
    reg = _load(acc_dir / "residue-registry.json")
    baseline = _load(acc_dir / "fullsuite-baseline.json")
    manifest = _load(acc_dir / "release-manifest.json")
    receipt = _load(_receipt_path(acc_dir, baseline))

    opened = sum(1 for item in reg["items"] if item.get("status") != "resolved")
    res = receipt["result"]
    bundle = manifest["bundle"]
    inst = manifest["installer"]

    text = matrix_path.read_text(encoding="utf-8")
    expected = [
        ("残余总数", f"- residues_total: {len(reg['items'])}"),
        ("未关闭残余数", f"- residues_open: {opened}"),
        ("pinned 全量", f"- latest_fullsuite: {baseline['evidence_id']} = {res.get('passed')} passed / {res.get('failed')} failed"),
        ("交付构建号", f"- delivery_build: {inst['build_id']}"),
        ("载荷 SHA 前缀", f"- delivery_payload: {bundle['exe_sha256'][:8]}…"),
    ]
    problems = [f"matrix: 未出现{label}（{needle}）" for label, needle in expected if needle not in text]
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--acc-dir", type=Path, default=ACC_DEFAULT)
    ap.add_argument("--quality-gates", type=Path, default=QG_DEFAULT)
    ap.add_argument("--matrix", type=Path, default=ACC_DEFAULT / "goal-11-deliverable-matrix.md")
    args = ap.parse_args(argv)

    try:
        problems = check(args.acc_dir, args.quality_gates)
        problems += check_q_rows(args.acc_dir, args.quality_gates.read_text(encoding="utf-8"))
        problems += check_matrix(args.acc_dir, args.matrix)
    except (OSError, KeyError, json.JSONDecodeError) as exc:  # 缺文件/坏 JSON 也是失败
        print(f"RESULT: FAIL (无源可核: {type(exc).__name__}: {exc})")
        return 1

    for problem in problems:
        print(f"[FAIL] {problem}")
    if problems:
        print(f"RESULT: FAIL ({len(problems)} 项)")
        return 1
    print("RESULT: PASS (Q2–Q5 数字、Q7/Q8 与 goal-11 现行口径块均绑定到机读来源)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
