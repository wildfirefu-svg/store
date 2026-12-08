"""核 P01–P12 阶段完成矩阵与 `task-matrix.json` / 残留台账的一致性（e466）。

goal §11 明文要求「F1–F11 **与 P01–P12** 完成矩阵」。F1–F11 那张表在（`f1-f11-completion-matrix.md`），
P01–P12 只有 `task-matrix.json` 这份机器文件——审核方看不到、也没法一眼核对。本门给矩阵出机械判据：

1. 13 行齐全（P00–P12 各一行，不许重复、不许缺、不许写别的阶段号）；
2. 每行「实现状态」必须等于 `task-matrix.json` 里该阶段的状态（文档抄错就 FAIL）；
3. 每行「名称」必须等于 `task-matrix.json` 里的阶段名（防止矩阵与台账各说各话）；
4. 每行点名的证据锚（`` `eNNN` `` 或 `evidence/eNNN…`）必须真在 `evidence-index.json` 里；
5. 每行「关联未验收残留」必须等于 `residue-registry.json` 里 `status != resolved` 且 `phase == 该阶段` 的集合
   （多写、少写、写已结案的都 FAIL）；
6. 「未归阶段的未验收残留」小节必须列出**恰好**那些没有 `phase` 字段的 open 残留，且每条要有原因。

第 5、6 条合起来的意思是：任何 open 残留，要么在某个阶段行里被点名，要么在未归小节里带原因出现——
不许有既不在阶段、也不在未归小节里的 open 残留。门不判断归属对不对，只保证「归属缺失会被看见」。

e467 §3 收紧三处（隔离反例当时都能放行）：
1. 矩阵多出 P13 之类额外阶段行：行号集合必须恰好等于 P00–P12，行数也必须等于 13；
2. 证据锚只查台账存在性不够：必须是该阶段 `task-matrix.json` 已有证据的子集（矩阵只列主要证据）；
3. 「没有 phase 字段」与「写了非法 phase 值」不是一件事：后者要报来源错误，
   不许借「暂未归类」的说明把配置错误混进未归小节。
e469 加一列「交付阻断残留」：
矩阵此前只写「关联未验收残留」，读者看不出其中哪几条**阻断交付**（`blocks_delivery: true`）。
P11 同时挂着 R-36（载荷与清单不符、载荷早于源码）与 R-P11-6（默认目录装不上），
却和 P03 的「未来预测不确定性」长在同一个列里——矩阵因此无法回答「M2 到底能不能交」。
本门现在按 `blocks_delivery` 字段独立重算这一列，写漏、写多、把非阻断条目写进来都 FAIL。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22"
MATRIX = BASE / "p01-p12-completion-matrix.md"
TASKS = BASE / "task-matrix.json"
LEDGER = BASE / "evidence-index.json"
REGISTRY = BASE / "residue-registry.json"

PHASES = [f"P{n:02d}" for n in range(13)]
ROW_RE = re.compile(r"^\|\s*(P\d{2})\s*\|")
UNATTRIBUTED_RE = re.compile(r"^\s*-\s*(R-[A-Za-z0-9\-]+)\s*[：:]\s*(.+?)\s*$")
EVIDENCE_RE = re.compile(r"e(\d{2,3}[a-z]?)")
RESIDUE_RE = re.compile(r"R-[A-Za-z0-9\-]+")


def _cells(line: str) -> list[str]:
    parts = [c.strip() for c in line.split("|")]
    if parts and parts[0] == "":
        parts = parts[1:]
    if parts and parts[-1] == "":
        parts = parts[:-1]
    return parts


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def unattributed_section(text: str) -> list[tuple[str, str]]:
    """取「未归阶段的未验收残留」小节下的条目。"""
    out: list[tuple[str, str]] = []
    in_section = False
    for line in text.splitlines():
        if line.startswith("#"):
            in_section = "未归阶段" in line
            continue
        if not in_section:
            continue
        m = UNATTRIBUTED_RE.match(line)
        if m:
            out.append((m.group(1), m.group(2)))
    return out


def evaluate(root: Path = ROOT) -> list[str]:
    base = root / BASE.relative_to(ROOT)
    matrix_path = base / MATRIX.name
    issues: list[str] = []
    if not matrix_path.is_file():
        return [f"缺少阶段矩阵：{matrix_path}"]

    tasks = {t["id"]: t for t in (load_json(base / TASKS.name).get("tasks") or [])}
    ledger_ids = {e.get("id") for e in (load_json(base / LEDGER.name).get("entries") or [])}
    open_residues = [r for r in (load_json(base / REGISTRY.name).get("items") or []) if r.get("status") != "resolved"]
    by_phase: dict[str, set[str]] = {}
    by_phase_blocking: dict[str, set[str]] = {}
    unattributed_open: set[str] = set()
    for r in open_residues:
        if "phase" not in r or r.get("phase") in (None, ""):
            unattributed_open.add(r["id"])
            continue
        phase = r["phase"]
        if phase in PHASES:
            by_phase.setdefault(phase, set()).add(r["id"])
            if r.get("blocks_delivery") is True:
                by_phase_blocking.setdefault(phase, set()).add(r["id"])
        else:
            issues.append(
                f"{r['id']}: residue-registry.json 里 phase={phase!r} 不是 P00–P12 "
                f"（既不属于任何阶段，也不是「没有 phase 字段」——先把配置改对）"
            )

    text = matrix_path.read_text(encoding="utf-8")
    rows: dict[str, list[str]] = {}
    for line in text.splitlines():
        m = ROW_RE.match(line)
        if not m:
            continue
        phase = m.group(1)
        if phase in rows:
            issues.append(f"{phase}: 矩阵里出现了不止一行")
        rows[phase] = _cells(line)

    for extra_phase in sorted(set(rows) - set(PHASES)):
        issues.append(f"{extra_phase}: 矩阵里出现了 P00–P12 之外的阶段行")
    row_lines = sum(1 for line in text.splitlines() if ROW_RE.match(line))
    if row_lines != len(PHASES):
        issues.append(f"矩阵阶段行数 {row_lines}，应恰好 {len(PHASES)} 行（P00–P12）")

    for phase in PHASES:
        if phase not in rows:
            issues.append(f"{phase}: 矩阵缺这一行")
            continue
        cells = rows[phase]
        if len(cells) < 6:
            issues.append(f"{phase}: 列数不足（要有 名称/实现状态/证据锚/关联未验收残留/交付阻断残留）")
            continue
        name, impl, evidence, residues, blockers = cells[1], cells[2], cells[3], cells[4], cells[5]
        task = tasks.get(phase)
        if task is None:
            issues.append(f"{phase}: task-matrix.json 里没有这个阶段")
        else:
            if impl != task.get("status"):
                issues.append(f"{phase}: 矩阵写 `{impl}`，task-matrix 是 `{task.get('status')}`")
            if name != task.get("name"):
                issues.append(f"{phase}: 名称与 task-matrix 不一致")
        allowed_evidence = {
            item for item in ((task or {}).get("evidence") or [])
            if isinstance(item, str) and item.startswith("e")
        }
        for eid in EVIDENCE_RE.findall(evidence):
            anchor = f"e{eid}"
            if anchor not in ledger_ids:
                issues.append(f"{phase}: 证据锚 {anchor} 不在台账里")
            elif anchor not in allowed_evidence:
                issues.append(
                    f"{phase}: 证据锚 {anchor} 虽然存在于台账，但不是 task-matrix.json 里本阶段的证据"
                    f"（矩阵只列该阶段已有证据的子集）"
                )
        declared = set(RESIDUE_RE.findall(residues))
        actual = by_phase.get(phase, set())
        for missing in sorted(actual - declared):
            issues.append(f"{phase}: 漏写 open 残留 {missing}")
        for extra in sorted(declared - actual):
            issues.append(f"{phase}: 写了不属于本阶段（或已结案）的残留 {extra}")
        declared_blockers = set(RESIDUE_RE.findall(blockers))
        actual_blockers = by_phase_blocking.get(phase, set())
        for missing in sorted(actual_blockers - declared_blockers):
            issues.append(f"{phase}: 「交付阻断残留」漏写 {missing}（registry 里 blocks_delivery: true）")
        for extra in sorted(declared_blockers - actual_blockers):
            issues.append(f"{phase}: 「交付阻断残留」写了 {extra}，但它在 registry 里不是交付阻断项")

    declared_unattributed = {rid for rid, _ in unattributed_section(text)}
    for missing in sorted(unattributed_open - declared_unattributed):
        issues.append(f"未归小节漏写 open 残留 {missing}（没有 phase 字段的 open 残留必须在此出现并给原因）")
    for extra in sorted(declared_unattributed - unattributed_open):
        issues.append(f"未归小节里的 {extra} 不是「无 phase 的 open 残留」")
    for rid, reason in unattributed_section(text):
        if len(reason) < 6:
            issues.append(f"未归小节 {rid} 的原因太短（要看得出为什么归不了阶段）")

    return issues


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=ROOT)
    args = ap.parse_args()
    issues = evaluate(args.root)
    for issue in issues:
        print(f"[FAIL] {issue}")
    print(f"phases={len(PHASES)} issues={len(issues)}")
    verdict = "FAIL" if issues else "PASS"
    print(f"RESULT: {verdict} ({len(issues)} issue(s))")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
