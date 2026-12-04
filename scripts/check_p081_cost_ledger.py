"""门：p081 真实模型调用与费用小结必须能由原始台账逐笔复算（只读，e610）。

存在理由：goal §11 第 6 项要求「真实模型调用与费用汇总」，而交付文档里到处引用
「112 次 / 6.4916082 USD」，此前没有任何机器判据——数字只能靠人读一遍台账。
台账（`p081-ledger.jsonl`）、逐次 usage 审计（`p081-ledger.usage_audit.jsonl`）与
小结（`p081-summary-final.json`）三份证据同为冻结产物，谁被改动、谁与另两份分叉，
都应当在这里红出来。

判据（任一不成立即 FAIL）：
1. 台账 224 行 = 112 reserve + 112 settle；两个 call_id 集合一致；usage 审计 112 条且键集合相同；
2. 小结 `calls.total/per_phase/reserves/settles` 与台账实测一致；
3. 逐笔 `cost_usd` 之和与小结 `cost.spent_usd_ledger` 相等（1e-9 内）；
4. 恰好 1 条 `estimated=true` 的 settle（P0 首调，用量维度未知按顶格预留），记 1.39996032；
5. 其余 111 条可由 usage 与小结 `price_basis`（1.32 / 3.96 每百万）复算，误差 1e-6 内；
6. 合计不超过 `hard_cap_usd`，且实际执行 provider 只有 `deepseek`。

边界：只证明「钱与调用次数能从原始台账复算出来、三份证据互不矛盾」，不证明模型输出质量，
也不替代 Q6 的跨 provider 覆盖（anthropic 未执行）。
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

DEFAULT_ROOT = Path(__file__).resolve().parents[1]
ACC_REL = Path("docs/acceptance/software-delivery/r13-2026-10-22")
EV_REL = ACC_REL / "evidence"

ESTIMATED_CALL = "P0-TC001-1-a1-7c0c2eb2"
ESTIMATED_COST = 1.39996032


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def main() -> int:
    root = DEFAULT_ROOT
    ev = root / EV_REL
    issues: list[str] = []

    rows = _jsonl(ev / "p081-ledger.jsonl")
    audit = {r["call_id"]: r for r in _jsonl(ev / "p081-ledger.usage_audit.jsonl")}
    summary = json.loads((ev / "p081-summary-final.json").read_text(encoding="utf-8"))

    settles = [r for r in rows if r.get("kind") == "settle"]
    reserves = [r for r in rows if r.get("kind") == "reserve"]
    other = [r for r in rows if r.get("kind") not in {"settle", "reserve"}]

    print(f"ledger rows={len(rows)} reserve={len(reserves)} settle={len(settles)} other={len(other)}")
    if other:
        issues.append(f"台账出现未知 kind {len(other)} 行")
    if (len(settles), len(reserves)) != (112, 112):
        issues.append(f"台账行数不符：settle={len(settles)} reserve={len(reserves)}，应为 112/112")
    settle_ids = {r["call_id"] for r in settles}
    if len(settle_ids) != len(settles):
        issues.append("同一个 call_id 出现多条 settle")
    if settle_ids != {r["call_id"] for r in reserves}:
        issues.append("reserve 与 settle 的 call_id 集合不一致")
    if settle_ids != set(audit):
        issues.append(f"usage 审计键与 settle 不一致：audit={len(audit)} settle={len(settle_ids)}")

    calls = summary.get("calls", {})
    per_phase: dict[str, int] = defaultdict(int)
    spent: dict[str, float] = defaultdict(float)
    for r in settles:
        per_phase[r["phase"]] += 1
        spent[r["phase"]] += r.get("cost_usd") or 0.0
    total = sum(r.get("cost_usd") or 0.0 for r in settles)

    if calls.get("total") != len(settles):
        issues.append(f"小结 calls.total={calls.get('total')}，台账 {len(settles)}")
    if calls.get("reserves") != len(reserves):
        issues.append(f"小结 calls.reserves={calls.get('reserves')}，台账 {len(reserves)}")
    if calls.get("settles") != len(settles):
        issues.append(f"小结 calls.settles={calls.get('settles')}，台账 {len(settles)}")
    if dict(per_phase) != calls.get("per_phase"):
        issues.append(f"小结 per_phase={calls.get('per_phase')}，台账 {dict(per_phase)}")

    cost = summary.get("cost", {})
    claimed = cost.get("spent_usd_ledger")
    if not isinstance(claimed, (int, float)) or abs(total - claimed) > 1e-9:
        issues.append(f"逐笔合计 {total:.10f} 与小结 {claimed} 不等")

    est = [r for r in settles if r.get("estimated")]
    if len(est) != 1:
        issues.append(f"estimated 行应为 1 条，实得 {len(est)}")
    else:
        if est[0]["call_id"] != ESTIMATED_CALL:
            issues.append(f"estimated 行不是 P0 首调：{est[0]['call_id']}")
        if abs((est[0].get("cost_usd") or 0) - ESTIMATED_COST) > 1e-9:
            issues.append(f"estimated 行金额 {est[0].get('cost_usd')} != {ESTIMATED_COST}")
        if not est[0].get("note"):
            issues.append("estimated 行缺少理由 note")

    basis = cost.get("price_basis", {})
    pin = float(basis.get("in_per_million", 0)) / 1e6
    pout = float(basis.get("out_per_million", 0)) / 1e6
    if (pin, pout) != (1.32e-6, 3.96e-6):
        issues.append(f"price_basis 非 1.32/3.96：{basis}")
    bad_price = []
    for r in settles:
        if r.get("estimated"):
            continue
        a = audit.get(r["call_id"])
        if a is None:
            bad_price.append((r["call_id"], "无 usage"))
            continue
        u = a.get("provider_usage", {})
        expect = u.get("prompt_tokens", 0) * pin + u.get("completion_tokens", 0) * pout
        if abs(expect - (r.get("cost_usd") or 0)) > 1e-6:
            bad_price.append((r["call_id"], round(expect, 8), r.get("cost_usd")))
    if bad_price:
        issues.append(f"{len(bad_price)} 条 settle 无法按 price_basis 复算，例：{bad_price[:3]}")

    cap = summary.get("authorization", {}).get("hard_cap_usd")
    if cap is None or total > cap:
        issues.append(f"合计 {total:.7f} 超出 hard_cap {cap}")
    if not cost.get("hard_cap_respected"):
        issues.append("小结未标记 hard_cap_respected")
    providers = {r.get("provider") for r in settles}
    if providers != {"deepseek"}:
        issues.append(f"settle 出现非 deepseek provider：{providers}")

    print(f"calls={len(settles)} total_usd={total:.7f} cap={cap} providers={sorted(providers)}")
    print("per_phase=" + ", ".join(f"{k}:{per_phase[k]}/{spent[k]:.7f}" for k in sorted(per_phase)))
    print(f"estimated_rows={len(est)} price_basis={basis.get('in_per_million')}/{basis.get('out_per_million')}")

    if issues:
        for msg in issues:
            print(f"  [FAIL] {msg}")
        print(f"RESULT: FAIL ({len(issues)} issue(s))")
        return 1
    print("RESULT: PASS (112 次调用 / 6.4916082 USD 可由台账逐笔复算，三份证据一致)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
