# -*- coding: utf-8 -*-
"""tests for scripts/p081_budget_gate.py（r77 §6.5 发送前门；r81 §5② 修正）。"""
from __future__ import annotations

import json
import math
import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p081_budget_gate import BudgetGate, BatchHttpSender, BatchSendAdapter, \
    http_transport, map_usage, usage_complete, \
    worst_case_cost  # noqa: E402


@pytest.fixture()
def gate(tmp_path):
    g = BudgetGate(tmp_path / "p081-ledger.jsonl", hard_cap_usd=50.0)
    yield g
    g.close()


def test_ledger_exclusive_create_and_fields(gate, tmp_path):
    p = tmp_path / "p081-ledger.jsonl"
    assert p.exists() is False or p.stat().st_size == 0
    gate.reserve("c1", 10000, 16384, 1.32, 3.96, provider="deepseek", phase="P1",
                 group_id="TC001", run_idx=1)
    assert p.exists()
    entry = json.loads(p.read_text(encoding="utf-8").splitlines()[0])
    for k in ("entry_id", "ts_utc", "kind", "call_id", "reserved_cost_usd"):
        assert k in entry
    assert entry["kind"] == "reserve"


def test_pre_send_gate_baseline_ok_and_abort(gate):
    # 单次最坏 = DS 顶格 0.07808064；留 6 次余量到 50 → 第 642 次才 abort
    worst = worst_case_cost(10000, 16384, 1.32, 3.96)
    ok, state, snap = gate.can_send(worst)
    assert (ok, state) == (True, "ok")
    gate.reserve("c0", 10000, 16384, 1.32, 3.96)
    gate.settle("c0", worst, {"has_usage": True, "in_tokens": 100, "out_tokens": 200})
    spent = gate.spent()
    # 推到超限：补一笔大额已付
    gate.reserve("big", 10000, 16384, 3.00, 15.00)
    gate.settle("big", 49.99, {"has_usage": True, "in_tokens": 1000, "out_tokens": 3000})
    ok, state, snap = gate.can_send(worst)
    assert (ok, state) == (False, "abort")
    assert snap["committed_plus_next_usd"] > 50.0


def test_pause_at_80_percent_blocks_send_and_records_evidence(gate):
    # 发送后合计将达 45（≥40）→ pause，且不允许发送
    gate.reserve("a", 10000, 16384, 3.00, 15.00)   # 0.27576 顶格 CL
    gate.settle("a", 44.9, {"has_usage": True, "in_tokens": 1000, "out_tokens": 2900})
    worst = worst_case_cost(10000, 16384, 1.32, 3.96)
    ok, state, snap = gate.can_send(worst)
    assert (ok, state) == (False, "pause")
    assert snap["warn_threshold_usd"] == 40.0
    assert 44.9 + worst >= 40.0


def test_confirm_at_pause_releases_until_abort(gate):
    gate.reserve("a", 10000, 16384, 3.00, 15.00)
    gate.settle("a", 44.9, {"has_usage": True, "in_tokens": 1000, "out_tokens": 2900})
    worst = worst_case_cost(10000, 16384, 1.32, 3.96)
    assert gate.can_send(worst)[1] == "pause"
    gate.confirm(note="operator confirmed")
    ok, state, _ = gate.can_send(worst)
    assert (ok, state) == (True, "ok")  # 44.9+0.078 < 50 → 放行
    # 越过 100% 线仍 ABORT
    gate.reserve("b", 10000, 16384, 3.00, 15.00)
    gate.settle("b", 49.99, {"has_usage": True, "in_tokens": 1000, "out_tokens": 3000})
    assert gate.can_send(worst) == (False, "abort", gate.can_send(worst)[2])


def test_reserved_counts_until_settled_and_cancel_releases(gate):
    gate.reserve("c1", 10000, 16384, 1.32, 3.96)
    assert abs(gate.reserved() - worst_case_cost(10000, 16384, 1.32, 3.96)) < 1e-9
    gate.cancel("c1", note="timeout")
    assert gate.reserved() == 0.0
    assert "c1" not in gate.reserved_ids()


def test_missing_usage_settles_at_worst_case_estimated(gate):
    gate.reserve("c2", 10000, 16384, 1.32, 3.96)
    worst = worst_case_cost(10000, 16384, 1.32, 3.96)
    e = gate.settle("c2", None, None)
    assert e["estimated"] is True
    assert abs(gate.spent() - worst) < 1e-9
    # 部分 usage 缺失同样保守
    gate.reserve("c3", 10000, 16384, 1.32, 3.96)
    e = gate.settle("c3", 0.01, {"has_usage": False})
    assert e["estimated"] is True
    assert abs(gate.spent() - 2 * worst) < 1e-9


def test_restart_recovery_counts_orphan_reservations_conservatively(tmp_path):
    p = tmp_path / "p081-ledger.jsonl"
    with BudgetGate(p, 50.0) as g1:
        g1.reserve("orphan", 10000, 16384, 3.00, 15.00)  # 0.27576，未 settle 即崩溃
    with BudgetGate(p, 50.0) as g2:  # 重启：孤儿预留仍顶格计入
        assert abs(g2.reserved() - worst_case_cost(10000, 16384, 3.00, 15.00)) < 1e-9
        ok, state, _ = g2.can_send(49.9)
        assert (ok, state) == (False, "abort")  # 0.276 + 49.9 > 50
        # 显式保守 resolve → 计入已付
        g2.resolve_orphans(policy="keep_reserved")
        assert g2.reserved() == 0.0
        assert abs(g2.spent() - worst_case_cost(10000, 16384, 3.00, 15.00)) < 1e-9


def test_second_instance_blocked_by_lock(gate, tmp_path):
    with pytest.raises(RuntimeError, match="budget gate busy"):
        BudgetGate(tmp_path / "p081-ledger.jsonl", hard_cap_usd=50.0)


def test_worst_case_cost_matches_r71_upper_bound():
    # r71 上界复算：DS 106×(10000/1M×1.32+16384/1M×3.96)=8.27654784
    ds = worst_case_cost(10000, 16384, 1.32, 3.96) * 106
    cl = worst_case_cost(10000, 16384, 3.00, 15.00) * 106
    assert round(ds, 8) == 8.27654784
    assert round(cl, 8) == 29.23056


# ---- r81 §5② 修正（TDD） ----

def test_cancel_not_sent_releases_but_sent_keeps_counting(gate):
    worst = worst_case_cost(10000, 16384, 1.32, 3.96)
    gate.reserve("c_not_sent", 10000, 16384, 1.32, 3.96)
    gate.cancel("c_not_sent", note="client cancel before send")
    assert gate.reserved() == 0.0
    assert gate.committed() == 0.0  # 未发送：费用未发生，可释放
    # 已发送但缺 usage 的取消：未知费用不得释放，按顶格预留计入
    gate.reserve("c_sent", 10000, 16384, 1.32, 3.96)
    gate.cancel("c_sent", note="timeout after request transmitted", sent=True)
    assert gate.reserved() == 0.0
    assert abs(gate.committed() - worst) < 1e-9  # 仍计为已付（estimated）
    entry = next(e for e in gate.entries
                 if e["kind"] == "settle" and e["call_id"] == "c_sent")
    assert entry["estimated"] is True
    assert "cancel after send" in (entry["note"] or "")


def test_try_reserve_atomic_under_threads(tmp_path):
    # r81 反例：can_send+reserve 两步在双线程下 30+30=60>50；try_reserve 必须原子
    g = BudgetGate(tmp_path / "l.jsonl", hard_cap_usd=50.0)
    results = []
    barrier = threading.Barrier(2)

    def worker():
        barrier.wait()
        results.append(g.try_reserve("t1", 10_000, 2_000_000, 3.00, 15.00))

    t1, t2 = threading.Thread(target=worker), threading.Thread(target=worker)
    t1.start(), t2.start()
    t1.join(), t2.join()
    g.close()
    ok_count = sum(1 for r in results if r[0])
    assert ok_count == 1  # 只允许一个 30 的预留进入
    assert abs(g.reserved() - worst_case_cost(10_000, 2_000_000, 3.00, 15.00)) < 1e-9


def test_can_send_rejects_nonfinite(gate):
    worst = worst_case_cost(10000, 16384, 1.32, 3.96)
    for bad in (float("nan"), float("inf"), float("-inf")):
        ok, state, snap = gate.can_send(bad)
        assert (ok, state) == (False, "invalid"), bad


def test_settle_requires_complete_usage_fields(gate):
    worst = worst_case_cost(10000, 16384, 1.32, 3.96)
    # cost=0 + has_usage=True 但缺 token 字段：不得信任，按顶格预留结算
    gate.reserve("c9", 10000, 16384, 1.32, 3.96)
    gate.settle("c9", 0.0, {"has_usage": True})
    assert abs(gate.spent() - worst) < 1e-9
    # 负数/非有限 token 或 cost 同样不信任
    gate.reserve("c10", 10000, 16384, 1.32, 3.96)
    gate.settle("c10", -1.0, {"has_usage": True, "in_tokens": 100, "out_tokens": 200})
    assert abs(gate.spent() - 2 * worst) < 1e-9
    # 完整 usage（非负整数 token + 有限非负 cost）→ 按实际结算
    gate.reserve("c11", 10000, 16384, 1.32, 3.96)
    gate.settle("c11", 0.05, {"has_usage": True, "in_tokens": 900, "out_tokens": 2000})
    assert abs(gate.spent() - (2 * worst + 0.05)) < 1e-9
    e = next(x for x in gate.entries if x["call_id"] == "c11" and x["kind"] == "settle")
    assert e["estimated"] is False


def test_stale_lock_recovery_requires_explicit_confirmation(tmp_path):
    p, lock = tmp_path / "l.jsonl", tmp_path / "l.lock"
    g = BudgetGate(p, 50.0, lock_path=lock)
    g.reserve("dangling", 10000, 16384, 1.32, 3.96)
    # 模拟异常退出：不 close，锁文件残留
    g._open_append.close()
    g._lock_acquired = False
    assert lock.exists()
    with pytest.raises(RuntimeError, match="budget gate busy"):
        BudgetGate(p, 50.0, lock_path=lock)
    # 未确认原执行者停止 → 拒绝恢复
    with pytest.raises(RuntimeError, match="not confirmed"):
        BudgetGate.recover_stale_lock(p, lock_path=lock, confirmed_stopped=False,
                                      note="attempt")
    assert lock.exists()
    # 显式确认后可恢复；账本（含未结算预留）完整保留
    info = BudgetGate.recover_stale_lock(p, lock_path=lock, confirmed_stopped=True,
                                         note="operator verified executor stopped")
    assert info["lock_removed"] is True
    assert not lock.exists()
    with BudgetGate(p, 50.0, lock_path=lock) as g2:
        assert abs(g2.reserved() - worst_case_cost(10000, 16384, 1.32, 3.96)) < 1e-9


# ---- BatchSendAdapter（本批专用排他串行发送 + 可注入无网 transport） ----

def _mk_adapter(gate, transport):
    return BatchSendAdapter(
        gate, provider="deepseek", model="deepseek-v4-pro",
        price_in=1.32, price_out=3.96, max_in_tokens=10000, max_out_tokens=16384,
        phase="P1", transport=transport, endpoint=_ENDPOINT,
    )


def test_adapter_serial_exclusive(tmp_path):
    calls = []

    def transport(req):
        calls.append(req)
        # 传输期间第二个 send 必须被拒绝（串行排他）
        with pytest.raises(RuntimeError, match="adapter busy"):
            adapter.send("r2", "G", 2, _req())
        return {"usage": {"has_usage": True, "in_tokens": 100, "out_tokens": 200},
                "content": "ok"}

    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    adapter = _mk_adapter(g, transport)
    adapter.send("r1", "G", 1, _req())
    g.close()
    assert len(calls) == 1


def test_adapter_refuses_config_change(tmp_path):
    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    adapter = _mk_adapter(g, lambda req: {"usage": {"has_usage": True, "in_tokens": 1,
                                                    "out_tokens": 1}})
    with pytest.raises(RuntimeError, match="batch identity mismatch"):
        adapter.send("r1", "G", 1, _req(),
                     expect={"provider": "anthropic", "model": "claude-sonnet-4-6",
                             "price_in": 3.00, "price_out": 15.00})
    # 一致身份 → 放行
    adapter.send("r2", "G", 1, _req(),
                 expect={"provider": "deepseek", "model": "deepseek-v4-pro",
                         "price_in": 1.32, "price_out": 3.96})
    g.close()


def test_adapter_timeout_cancels_as_sent_keeps_cost(tmp_path):
    def transport(req):
        raise TimeoutError("upstream timeout after transmission")

    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    adapter = _mk_adapter(g, transport)
    worst = worst_case_cost(10000, 16384, 1.32, 3.96)
    with pytest.raises(TimeoutError):
        adapter.send("r1", "G", 1, _req())
    assert g.reserved() == 0.0
    assert abs(g.committed() - worst) < 1e-9  # 已发送未知费用顶格计入
    g.close()


def test_adapter_missing_usage_settles_estimated(tmp_path):
    def transport(req):
        return {"content": "ok"}  # 无 usage

    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    adapter = _mk_adapter(g, transport)
    adapter.send("r1", "G", 1, _req())
    assert abs(g.spent() - worst_case_cost(10000, 16384, 1.32, 3.96)) < 1e-9
    g.close()


def test_adapter_complete_usage_settles_actual(tmp_path):
    def transport(req):
        return {"usage": {"has_usage": True, "in_tokens": 900, "out_tokens": 2000}}

    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    adapter = _mk_adapter(g, transport)
    adapter.send("r1", "G", 1, _req())
    actual = 900 / 1_000_000 * 1.32 + 2000 / 1_000_000 * 3.96
    assert abs(g.spent() - actual) < 1e-9
    e = next(x for x in g.entries if x["kind"] == "settle")
    assert e["estimated"] is False
    g.close()


def test_adapter_refuses_without_transport(tmp_path):
    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    adapter = _mk_adapter(g, None)
    with pytest.raises(RuntimeError, match="no transport"):
        adapter.send("r1", "G", 1, _req())
    assert g.reserved() == 0.0  # 未发送，预留释放


# ---- r85 §3：请求身份绑定 / 重复 call_id / 重试逐次过门 / 孤儿释放须证据 / 恢复持久留证 ----

# r54 §2③：endpoint 必须与 provider 冻结配对（api.deepseek.com；离线替身不触网）
_ENDPOINT = "https://api.deepseek.com/v1/chat/completions"


def _req(**over):
    base = {"model": "deepseek-v4-pro", "endpoint": _ENDPOINT,
            "max_in_tokens": 10000, "max_out_tokens": 16384,
            "payload": {"prompt": "x"}}
    base.update(over)
    return base


def _mk_adapter2(gate, transport):
    return BatchSendAdapter(
        gate, provider="deepseek", model="deepseek-v4-pro",
        price_in=1.32, price_out=3.96, max_in_tokens=10000, max_out_tokens=16384,
        phase="P1", transport=transport, endpoint=_ENDPOINT,
    )


def test_try_reserve_rejects_duplicate_call_id(tmp_path):
    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    ok1, _, snap1, _ = g.try_reserve("dup", 10000, 16384, 1.32, 3.96)
    assert ok1 is True
    # 同一 call_id 第二次预留必须拒绝（无论首笔是否已结算）
    g.settle("dup", 0.05, {"has_usage": True, "in_tokens": 100, "out_tokens": 100})
    ok2, state, _snap2, _e2 = g.try_reserve("dup", 10000, 16384, 1.32, 3.96)
    assert ok2 is False
    assert state == "duplicate_call_id"
    reserves = [x for x in g.entries if x["call_id"] == "dup" and x["kind"] == "reserve"]
    assert len(reserves) == 1  # 账本里不得出现第二笔 reserve
    g.close()


def test_send_requires_request_identity(tmp_path):
    seen = []

    def transport(req):
        seen.append(req)
        return {"usage": {"has_usage": True, "in_tokens": 1, "out_tokens": 1}}

    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    adapter = _mk_adapter2(g, transport)
    with pytest.raises(RuntimeError, match="request identity"):
        adapter.send("r1", "G", 1, {"prompt": "缺身份字段"})
    assert seen == []            # 拒绝发生在 transport 之前
    assert g.reserved() == 0.0   # 未产生任何预留
    assert len(g.entries) == 0
    g.close()


def test_send_refuses_identity_mismatch_before_reserve(tmp_path):
    seen = []

    def transport(req):
        seen.append(req)
        return {"usage": {"has_usage": True, "in_tokens": 1, "out_tokens": 1}}

    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    adapter = _mk_adapter2(g, transport)
    for bad in (
        _req(model="claude-sonnet-4-6"),
        _req(endpoint="https://other.example/v1"),
        _req(max_out_tokens=999999999),
        _req(max_in_tokens=20000),
    ):
        with pytest.raises(RuntimeError, match="request identity"):
            adapter.send("r1", "G", 1, bad)
    assert seen == []            # 全部在发送前拒绝
    assert len(g.entries) == 0   # 未产生 reserve/commit 记录
    g.close()


def test_expect_must_match_request_identity(tmp_path):
    def transport(req):
        return {"usage": {"has_usage": True, "in_tokens": 1, "out_tokens": 1}}

    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    adapter = _mk_adapter2(g, transport)
    # expect 与适配器一致、但与 request 身份不一致 → 拒绝
    with pytest.raises(RuntimeError, match="expect"):
        adapter.send("r1", "G", 1, _req(model="claude-sonnet-4-6"),
                     expect={"provider": "deepseek", "model": "deepseek-v4-pro",
                             "price_in": 1.32, "price_out": 3.96})
    g.close()


def test_retry_uses_new_call_id_and_records_attempt(tmp_path):
    seen = []

    def transport(req):
        seen.append(req)
        if req.get("payload", {}).get("attempt") == 1:
            raise TimeoutError("transmitted then timed out")
        return {"usage": {"has_usage": True, "in_tokens": 10, "out_tokens": 20}}

    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    adapter = _mk_adapter2(g, transport)
    worst = worst_case_cost(10000, 16384, 1.32, 3.96)
    # 第 1 次尝试：已发送超时 → 顶格结算
    with pytest.raises(TimeoutError):
        adapter.send("att-1", "G", 1, _req(payload={"attempt": 1}), attempt_no=1)
    assert abs(g.committed() - worst) < 1e-9
    # 重试是独立过门的新 send：新 call_id + attempt_no=2
    adapter.send("att-2", "G", 1, _req(payload={"attempt": 2}), attempt_no=2)
    attempts = sorted(x["attempt_no"] for x in g.entries
                      if x["kind"] == "reserve")
    assert attempts == [1, 2]
    # transport 收到的请求带禁隐式重试标记（真实执行层契约）
    assert all(req.get("_retry_forbidden") is True for req in seen)
    g.close()


def test_attempt_no_must_be_positive_and_monotonic_per_call(tmp_path):
    def transport(req):
        return {"usage": {"has_usage": True, "in_tokens": 1, "out_tokens": 1}}

    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    adapter = _mk_adapter2(g, transport)
    with pytest.raises(ValueError, match="attempt_no"):
        adapter.send("r1", "G", 1, _req(), attempt_no=0)
    g.close()


def test_orphan_release_requires_verifiable_evidence(tmp_path):
    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    g.reserve("orphan", 10000, 16384, 1.32, 3.96)
    g._open_append.close()
    g._lock_acquired = False
    # 无证据释放 → 拒绝（真实批次流程禁止不可核实释放）
    with pytest.raises(ValueError, match="release_evidence"):
        BudgetGate.resolve_orphans_file(tmp_path / "l.jsonl", policy="release",
                                        confirmed_stopped=True)
    # 证据路径不存在 → 拒绝（r96 §2：不可用凭空字符串释放）
    with pytest.raises(ValueError, match="existing"):
        BudgetGate.resolve_orphans_file(
            tmp_path / "l.jsonl", policy="release", confirmed_stopped=True,
            release_evidence=str(tmp_path / "does-not-exist.json"))
    # 证据不声明 unsent=true → 拒绝
    bad = tmp_path / "bad-evidence.json"
    bad.write_text(json.dumps({"unsent": False}), encoding="utf-8")
    with pytest.raises(ValueError, match="unsent"):
        BudgetGate.resolve_orphans_file(
            tmp_path / "l.jsonl", policy="release", confirmed_stopped=True,
            release_evidence=str(bad))
    # 证据不覆盖孤儿 call_id → 拒绝
    partial = tmp_path / "partial-evidence.json"
    partial.write_text(json.dumps({"unsent": True, "call_ids": ["other"]}),
                       encoding="utf-8")
    with pytest.raises(ValueError, match="call_ids"):
        BudgetGate.resolve_orphans_file(
            tmp_path / "l.jsonl", policy="release", confirmed_stopped=True,
            release_evidence=str(partial))
    # 带可核实证据（发送层发送前崩溃的探针记录文件，声明 unsent 并覆盖孤儿）→ 允许并留痕
    ev = tmp_path / "probe-not-sent.json"
    ev.write_text(json.dumps({"unsent": True, "call_ids": ["orphan"],
                              "evidence_kind": "pre-send-crash-probe"}),
                  encoding="utf-8")
    BudgetGate.resolve_orphans_file(
        tmp_path / "l.jsonl", policy="release", confirmed_stopped=True,
        release_evidence=str(ev))
    cancels = [json.loads(x) for x in
               (tmp_path / "l.jsonl").read_text(encoding="utf-8").splitlines() if x]
    cancels = [x for x in cancels
               if x["kind"] == "cancel" and x["call_id"] == "orphan"]
    assert len(cancels) == 1
    assert "probe-not-sent.json" in (cancels[0].get("note") or "")
    assert not (tmp_path / "l.lock").exists()


def test_recover_stale_lock_writes_durable_record(tmp_path):
    p, lock = tmp_path / "l.jsonl", tmp_path / "l.lock"
    g = BudgetGate(p, 50.0, lock_path=lock)
    g.reserve("dangling", 10000, 16384, 1.32, 3.96)
    g._open_append.close()
    g._lock_acquired = False
    BudgetGate.recover_stale_lock(p, lock_path=lock, confirmed_stopped=True,
                                  note="operator verified")
    rec = tmp_path / "l.recovery.jsonl"
    assert rec.exists()  # 恢复事件必须持久留证
    lines = [json.loads(x) for x in rec.read_text(encoding="utf-8").splitlines() if x]
    assert len(lines) == 1
    assert lines[0]["confirmed_stopped"] is True
    assert lines[0]["note"] == "operator verified"
    assert lines[0]["lock_removed"] is True
    assert "ts_utc" in lines[0]
    g.close()


# ---- r96 §2：空/无效 call_id 拒绝、恢复须确认停止+证据核验、本批专用 sender 载荷绑定 ----

def test_try_reserve_rejects_empty_or_invalid_call_id(tmp_path):
    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    for bad in ("", "   ", None, 123):
        ok, state, _snap, _e = g.try_reserve(bad, 10000, 16384, 1.32, 3.96)
        assert ok is False
        assert state == "invalid_call_id"
    assert g.entries == []  # 无效 ID 不得落任何账本行
    g.close()


def test_resolve_orphans_file_requires_stop_confirmation(tmp_path):
    ledger, lock = tmp_path / "l.jsonl", tmp_path / "l.lock"
    g = BudgetGate(ledger, 50.0, lock_path=lock)
    g.try_reserve("orph", 10000, 16384, 1.32, 3.96)
    n0 = len(g.entries)
    g._open_append.close()
    g._lock_acquired = False
    # 未确认停止 → 拒绝且锁必须原样保留（存活 gate 不得被旁路清除）
    with pytest.raises(RuntimeError, match="not confirmed"):
        BudgetGate.resolve_orphans_file(ledger, policy="keep_reserved",
                                        lock_path=lock, confirmed_stopped=False)
    assert lock.exists()
    # 账本未被追加（直接读文件，不重开门——存活锁仍在原 gate 手中）
    lines = [x for x in ledger.read_text(encoding="utf-8").splitlines() if x]
    assert len(lines) == n0


def _mk_sender(gate, transport):
    return BatchHttpSender(
        gate, provider="deepseek", model="deepseek-v4-pro",
        price_in=1.32, price_out=3.96, max_in_tokens=10000, max_out_tokens=16384,
        phase="P1", endpoint=_ENDPOINT, transport=transport,
        auth_headers={"Authorization": "Bearer OFFLINE-PLACEHOLDER"},  # r48 §2⑤
        worst_case_input_reserve_tokens=1048576,  # e132 §3：≥官方窗口才可接受
    )


def test_batch_sender_payload_identity_bound(tmp_path):
    seen = []

    def transport(req):
        seen.append(req)
        return {"usage": {"has_usage": True, "in_tokens": 10, "out_tokens": 10}}

    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    s = _mk_sender(g, transport)
    payload = s.build_payload([{"role": "user", "content": "你好"}])
    assert payload["model"] == "deepseek-v4-pro"
    assert payload["max_tokens"] == 16384
    # payload 级身份篡改 → 发送前拒绝，transport 不可达，账本零 reserve
    payload["model"] = "other-model"
    with pytest.raises(RuntimeError, match="payload"):
        s.send_payload("g1", 1, payload)
    assert seen == []
    assert [x for x in g.entries if x["kind"] == "reserve"] == []
    # max_tokens 篡改同样拒绝
    payload2 = s.build_payload([{"role": "user", "content": "你好"}])
    payload2["max_tokens"] = 999999999
    with pytest.raises(RuntimeError, match="payload"):
        s.send_payload("g1", 1, payload2)
    assert seen == []
    g.close()


def test_batch_sender_input_bound_enforced(tmp_path):
    seen = []

    def transport(req):
        seen.append(req)
        return {"usage": {"has_usage": True, "in_tokens": 10, "out_tokens": 10}}

    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    s = _mk_sender(g, transport)
    # 输入上界超 max_in_tokens → 预留前拒绝（本地载荷限制门：字节数 vs max_in）
    payload = s.build_payload([{"role": "user", "content": "字" * 10001}])
    with pytest.raises(RuntimeError, match="limit exceeded"):
        s.send_payload("g1", 1, payload)
    assert seen == []
    assert [x for x in g.entries if x["kind"] == "reserve"] == []
    g.close()


def test_batch_sender_generates_unique_ids_retries_gated(tmp_path):
    def transport(req):
        return {"usage": {"has_usage": True, "in_tokens": 10, "out_tokens": 10}}

    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    s = _mk_sender(g, transport)
    payload = s.build_payload([{"role": "user", "content": "你好"}])
    r1 = s.send_payload("g1", 1, payload, attempt_no=1)
    assert r1["sent"] is True and r1["call_id"]
    r2 = s.send_payload("g1", 1, payload, attempt_no=2)  # 手工重试：新 ID 独立过门
    assert r2["sent"] is True
    assert r1["call_id"] != r2["call_id"]
    ids = [x["call_id"] for x in g.entries if x["kind"] == "reserve"]
    assert len(ids) == len(set(ids)) == 2  # 每次实际尝试独立唯一 ID
    g.close()


def test_batch_sender_flags_transport_multi_attempt_violation(tmp_path):
    def transport(req):
        return {"attempts": 3, "usage": {"has_usage": True,
                                         "in_tokens": 10, "out_tokens": 10}}

    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    s = _mk_sender(g, transport)
    payload = s.build_payload([{"role": "user", "content": "你好"}])
    with pytest.raises(RuntimeError, match="attempt"):
        s.send_payload("g1", 1, payload)
    # 已发送且真实费用未知 → 顶格结算留痕
    last = g.entries[-1]
    assert last["kind"] == "settle" and last["estimated"] is True
    g.close()


def test_batch_sender_incomplete_usage_stops_batch_and_restart_refuses(tmp_path):
    """r120 §5.3：usage 不完整→顶格结算+持久停批；重建 sender 仍拒绝，须显式新批。"""

    def transport(req):
        return {"content": "ok", "usage": {"prompt_tokens": 10}}  # 无 completion

    ledger = tmp_path / "l.jsonl"
    g = BudgetGate(ledger, 50.0)
    s = _mk_sender(g, transport)
    payload = s.build_payload([{"role": "user", "content": "你好"}])
    with pytest.raises(RuntimeError, match="usage incomplete"):
        s.send_payload("g1", 1, payload)
    last = g.entries[-1]
    assert last["kind"] == "settle" and last["estimated"] is True  # 保守顶格，不释放
    assert s.batch_stopped and "usage incomplete" in s.batch_stopped
    g.close()

    g2 = BudgetGate(ledger, 50.0)
    s2 = _mk_sender(g2, transport)
    assert s2.batch_stopped and "usage incomplete" in s2.batch_stopped  # 重启仍停批
    with pytest.raises(RuntimeError, match="batch aborted"):
        s2.send_payload("g1", 1, payload)
    s2.start_new_batch("新批授权（测试）")
    g2.close()


def test_batch_sender_wire_carries_endpoint_and_retry_flag(tmp_path):
    seen = []

    def transport(req):
        seen.append(req)
        return {"usage": {"has_usage": True, "in_tokens": 10, "out_tokens": 10}}

    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    s = _mk_sender(g, transport)
    payload = s.build_payload([{"role": "user", "content": "你好"}])
    s.send_payload("g1", 1, payload)
    assert seen[0]["endpoint"] == _ENDPOINT
    assert seen[0]["_retry_forbidden"] is True
    assert seen[0]["payload"]["model"] == "deepseek-v4-pro"
    g.close()


# ---------- e124 §2：真实单次 HTTP / 全字段输入上界 / 批停止 ----------


def test_input_bound_counts_system_and_tools(tmp_path):
    """e131 §2：未覆盖形状门前拒绝（system 不在 covered_shapes）；tools 形状
    经 anthropic 文档化包装计入（见 test_billing_input_bound_per_model）。"""
    seen = []

    def transport(req):
        seen.append(req)
        return {"usage": {"prompt_tokens": 10, "completion_tokens": 10}}

    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    s = _mk_sender(g, transport)
    # system 键 → 形状未覆盖 → 预留前拒绝（e131 §2：未覆盖形状门前拒绝）
    payload = s.build_payload(
        [{"role": "user", "content": "字" * 1000}],
        system="系" * 6000,
    )
    with pytest.raises(RuntimeError, match="uncovered for shape"):
        s.send_payload("g1", 1, payload)
    assert seen == []
    assert [x for x in g.entries if x["kind"] == "reserve"] == []
    g.close()


def test_map_usage_provider_shapes():
    # deepseek 风格
    u = map_usage("deepseek", {"usage": {"prompt_tokens": 11,
                                         "completion_tokens": 22}})
    assert u == {"has_usage": True, "in_tokens": 11, "out_tokens": 22,
                 "provider_usage": {"prompt_tokens": 11, "completion_tokens": 22},
                 "unsupported_dimensions": [], "usage_inconsistencies": []}
    # anthropic 风格
    u2 = map_usage("anthropic", {"usage": {"input_tokens": 5, "output_tokens": 6}})
    assert u2["in_tokens"] == 5 and u2["out_tokens"] == 6
    assert u2["unsupported_dimensions"] == []
    # r48 §2③：未冻结维度（cache_creation 可能影响费用）→ 不得标准确结算
    u3 = map_usage("anthropic", {"usage": {"input_tokens": 1, "output_tokens": 1,
                                           "cache_creation_input_tokens": 10000}})
    assert u3["has_usage"] is False
    assert u3["unsupported_dimensions"] == ["cache_creation_input_tokens"]
    # 内部规范化形状（has_usage/in_tokens/out_tokens）按已知维度透传
    u4 = map_usage("x", {"usage": {"has_usage": True, "in_tokens": 10,
                                   "out_tokens": 10}})
    assert u4["has_usage"] is True and u4["in_tokens"] == 10
    # 形状不符/缺失/负数/非 int → has_usage False（顶格 estimated）
    assert map_usage("x", {})["has_usage"] is False
    assert map_usage("x", {"usage": {}})["has_usage"] is False
    assert map_usage("x", {"usage": {"prompt_tokens": -1,
                                     "completion_tokens": 1}})["has_usage"] is False
    assert map_usage("x", {"usage": {"prompt_tokens": "11",
                                     "completion_tokens": 1}})["has_usage"] is False
    assert map_usage("x", None)["has_usage"] is False


def test_http_transport_single_call_at_lowest_boundary():
    calls = []

    class FakeResp:
        def read(self):
            return json.dumps(
                {"usage": {"prompt_tokens": 7, "completion_tokens": 9}}
            ).encode("utf-8")

        def getcode(self):
            return 200

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake_urlopen(req, timeout=None):
        calls.append((req.full_url, req.data, req.headers, timeout))
        return FakeResp()

    t = http_transport(timeout_seconds=5.0, opener=fake_urlopen)
    resp = t({"endpoint": _ENDPOINT, "payload": {"model": "m", "a": 1},
              "_retry_forbidden": True})
    assert resp["usage"]["prompt_tokens"] == 7
    assert len(calls) == 1  # 恰好一次 urlopen
    url, body, headers, to = calls[0]
    assert url == _ENDPOINT
    assert json.loads(body.decode("utf-8")) == {"model": "m", "a": 1}
    assert headers.get("Content-type") == "application/json; charset=utf-8"
    assert to == 5.0
    # wire 无 _retry_forbidden → 拒绝（sender 只发契约 wire）
    with pytest.raises(RuntimeError, match="_retry_forbidden"):
        t({"endpoint": _ENDPOINT, "payload": {}})


def test_http_transport_end_to_end_actual_settlement(tmp_path):
    class FakeResp:
        def read(self):
            return json.dumps(
                {"usage": {"prompt_tokens": 1000, "completion_tokens": 2000}}
            ).encode("utf-8")

        def getcode(self):
            return 200

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake_urlopen(req, timeout=None):
        return FakeResp()

    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    s = _mk_sender(g, http_transport(5.0, opener=fake_urlopen))
    payload = s.build_payload([{"role": "user", "content": "你好"}])
    r = s.send_payload("g1", 1, payload)
    assert r["sent"] is True and r["estimated"] is False
    settle = [x for x in g.entries if x["kind"] == "settle"][-1]
    assert settle["estimated"] is False
    assert settle["in_tokens"] == 1000 and settle["out_tokens"] == 2000
    expected = 1000 / 1e6 * 1.32 + 2000 / 1e6 * 3.96
    assert settle["cost_usd"] == pytest.approx(expected)
    g.close()


def test_batch_stops_after_transport_exception(tmp_path):
    def transport(req):
        raise TimeoutError("net down")

    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    s = _mk_sender(g, transport)
    payload = s.build_payload([{"role": "user", "content": "你好"}])
    with pytest.raises(TimeoutError):
        s.send_payload("g1", 1, payload)
    assert s.batch_stopped and "net down" in s.batch_stopped
    n_before = len(g.entries)
    # 同批后续发送 → 拒绝（batch aborted），零新预留
    with pytest.raises(RuntimeError, match="batch aborted"):
        s.send_payload("g2", 2, payload)
    assert len(g.entries) == n_before
    # 显式开新批 → 放行（改注入正常 transport）
    s.transport = lambda req: {"usage": {"prompt_tokens": 1,
                                         "completion_tokens": 1}}
    s.start_new_batch("operator confirmed cost absorbed")
    r = s.send_payload("g2", 2, payload)
    assert r["sent"] is True
    g.close()


def test_batch_stops_after_multi_attempt_violation(tmp_path):
    def transport(req):
        return {"attempts": 2, "usage": {"prompt_tokens": 1,
                                         "completion_tokens": 1}}

    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    s = _mk_sender(g, transport)
    payload = s.build_payload([{"role": "user", "content": "你好"}])
    with pytest.raises(RuntimeError, match="attempt"):
        s.send_payload("g1", 1, payload)
    assert s.batch_stopped and "multi-attempt" in s.batch_stopped
    n_before = len(g.entries)
    with pytest.raises(RuntimeError, match="batch aborted"):
        s.send_payload("g2", 2, payload)
    assert len(g.entries) == n_before
    g.close()


# ---------- r48 §2：五项发送准入反例修复 ----------


def test_http_transport_rejects_redirects():
    """r48 §2①：3xx 一律失败并保持冻结 endpoint（301/302/307/308 离线覆盖）。"""
    class RedirectResp:
        def __init__(self, code):
            self._code = code

        def read(self):
            return b"{}"

        def getcode(self):
            return self._code

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    t = http_transport(5.0, opener=lambda req, timeout=None: RedirectResp(302))
    for code in (301, 302, 307, 308):
        t2 = http_transport(5.0, opener=lambda req, timeout=None, c=code: RedirectResp(c))
        with pytest.raises(RuntimeError, match="redirect forbidden"):
            t2({"endpoint": _ENDPOINT, "payload": {"model": "m"},
                "_retry_forbidden": True, "headers": {}})


def test_input_bound_counts_dict_keys(tmp_path):
    """r48 §2②：字典键计入——100000 字符属性名在 max_in=100 下门前拒绝
    （e131 §2：字节作本地载荷限制 + worst_case_reserve 作费用界，双门核验）。"""
    seen = []

    def transport(req):
        seen.append(req)
        return {"usage": {"prompt_tokens": 1, "completion_tokens": 1}}

    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    s = _mk_sender(g, transport)
    payload = s.build_payload(
        [{"role": "user", "content": "hi"}],
        tools=[{"k" * 100000: "v"}],
    )
    with pytest.raises(RuntimeError, match="uncovered for shape"):
        s.send_payload("g1", 1, payload)
    assert seen == []
    assert [x for x in g.entries if x["kind"] == "reserve"] == []
    g.close()


def test_payload_shape_rejects_unknown_top_level_keys(tmp_path):
    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    s = _mk_sender(g, lambda req: {"usage": {"prompt_tokens": 1,
                                             "completion_tokens": 1}})
    payload = s.build_payload([{"role": "user", "content": "hi"}])
    payload["bogus_field"] = 1
    with pytest.raises(RuntimeError, match="payload shape violation"):
        s.send_payload("g1", 1, payload)
    g.close()


def test_unsupported_usage_dimension_stops_batch_and_estimates(tmp_path):
    """r48 §2③：cache_creation=10000 → 顶格 estimated + 停止待核，不标准确结算。"""
    def transport(req):
        return {"usage": {"input_tokens": 1, "output_tokens": 1,
                          "cache_creation_input_tokens": 10000}}

    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    s = _mk_sender(g, transport)
    payload = s.build_payload([{"role": "user", "content": "hi"}])
    with pytest.raises(RuntimeError, match="unsupported usage dimensions"):
        s.send_payload("g1", 1, payload)
    last = g.entries[-1]
    assert last["kind"] == "settle" and last["estimated"] is True
    assert last["in_tokens"] is None  # 未解释维度不得计入精确结算
    assert s.batch_stopped and "pending review" in s.batch_stopped
    # 停止持久化：重建 sender 同账本仍拒绝
    s2 = _mk_sender(g, transport)
    with pytest.raises(RuntimeError, match="batch aborted"):
        s2.send_payload("g2", 2, payload)
    s2.start_new_batch("reviewed: provider confirmed cache billing excluded")
    g.close()


def test_batch_stop_persists_across_objects(tmp_path):
    """r48 §2④：批停止跨对象重建保持；start_new_batch(note) 留痕解除。"""
    def transport(req):
        return {"attempts": 2, "usage": {"prompt_tokens": 1,
                                         "completion_tokens": 1}}

    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    s = _mk_sender(g, transport)
    payload = s.build_payload([{"role": "user", "content": "hi"}])
    with pytest.raises(RuntimeError, match="attempt"):
        s.send_payload("g1", 1, payload)
    stop_log = tmp_path / "l.batch_stop.log"
    events = [json.loads(x) for x in stop_log.read_text(encoding="utf-8").splitlines() if x]
    assert events[-1]["event"] == "stop" and "multi-attempt" in events[-1]["reason"]
    s2 = _mk_sender(g, transport)
    assert s2.batch_stopped and "multi-attempt" in s2.batch_stopped
    with pytest.raises(RuntimeError, match="batch aborted"):
        s2.send_payload("g2", 2, payload)
    with pytest.raises(ValueError, match="note"):
        s2.start_new_batch("")
    s2.start_new_batch("operator confirmed")
    events = [json.loads(x) for x in stop_log.read_text(encoding="utf-8").splitlines() if x]
    assert events[-1]["event"] == "resume" and events[-1]["note"] == "operator confirmed"
    # 恢复后换正常 transport 再发（transport 违约本身不因 resume 而消失）
    s2.transport = lambda req: {"usage": {"prompt_tokens": 1,
                                          "completion_tokens": 1}}
    r = s2.send_payload("g2", 2, payload)
    assert r["sent"] is True
    g.close()


def test_auth_headers_required_pairing(tmp_path):
    """r48 §2⑤：provider/endpoint/所需头配对核验；占位值离线验证；值不入账本。"""
    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    with pytest.raises(ValueError, match="Authorization"):
        BatchHttpSender(g, provider="deepseek", model="m", price_in=1, price_out=1,
                        max_in_tokens=100, max_out_tokens=100, endpoint=_ENDPOINT,
                        transport=None)
    with pytest.raises(ValueError, match="anthropic-version"):
        BatchHttpSender(g, provider="anthropic", model="m", price_in=1, price_out=1,
                        max_in_tokens=100, max_out_tokens=100,
                        endpoint="https://api.anthropic.com/v1/messages",
                        transport=None,
                        auth_headers={"x-api-key": "PLACEHOLDER"})
    seen = []
    s = _mk_sender(g, lambda req: (seen.append(req),
                                   {"usage": {"prompt_tokens": 1,
                                              "completion_tokens": 1}})[1])
    payload = s.build_payload([{"role": "user", "content": "hi"}])
    s.send_payload("g1", 1, payload)
    assert seen[0]["headers"]["Authorization"] == "Bearer OFFLINE-PLACEHOLDER"
    blob = json.dumps(g.entries)
    assert "OFFLINE-PLACEHOLDER" not in blob  # 秘密不入账本/证据
    g.close()


# ---- r54 §2：可核验输入上界 / 原始 usage 持久审计 / provider-endpoint 冻结配对 ----

def test_billing_input_bound_per_model(tmp_path):
    """e132 §3：计费输入界=官方完整窗口预留（来源绑定）——两模型统一
    1048576；JSON 字节仅本地载荷限载；0/497 局部常数废弃。"""
    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    s = BatchHttpSender(
        g, provider="anthropic", model="claude-sonnet-4-6",
        price_in=3.00, price_out=15.00, max_in_tokens=10_000_000,
        max_out_tokens=16384, phase="P1",
        endpoint="https://api.anthropic.com/v1/messages", transport=None,
        auth_headers={"x-api-key": "PLACEHOLDER",
                      "anthropic-version": "2023-06-01"})
    # messages-only：bound = 官方完整窗口（与 payload 大小无关）
    p1 = s.build_payload([{"role": "user", "content": "字" * 500}])
    b1 = s._billing_input_bound(p1)
    assert b1["mode"] == "official_full_window_reserve"
    assert b1["bound_tokens"] == 1048576
    assert b1["basis"]["official_window_tokens"] == 1048576
    assert b1["basis"]["source"].startswith(
        "https://platform.claude.com/docs/en/build-with-claude")
    assert b1["basis"]["checked"] == "2026-10-29"
    # deepseek：同窗口、官方 agent-integrations 来源
    g2 = BudgetGate(tmp_path / "l2.jsonl", 50.0)
    s2 = BatchHttpSender(
        g2, provider="deepseek", model="deepseek-v4-pro",
        price_in=1.32, price_out=3.96, max_in_tokens=10_000_000,
        max_out_tokens=16384, phase="P1", endpoint=_ENDPOINT, transport=None,
        auth_headers={"Authorization": "Bearer X"})
    p3 = s2.build_payload([{"role": "user", "content": "hi"}])
    b3 = s2._billing_input_bound(p3)
    assert b3["bound_tokens"] == 1048576
    assert "agent_integrations" in b3["basis"]["source"]
    # e132 budget review 反例：reserve=1（低于窗口）→ 构造期拒绝，任意正整数
    # 不能覆盖来源绑定规则
    with pytest.raises(ValueError,
                       match="must be an integer >= OFFICIAL_INPUT_WINDOW"):
        BatchHttpSender(
            g2, provider="deepseek", model="deepseek-v4-pro",
            price_in=1.32, price_out=3.96, max_in_tokens=10_000_000,
            max_out_tokens=16384, phase="P1", endpoint=_ENDPOINT,
            transport=None, auth_headers={"Authorization": "Bearer X"},
            worst_case_input_reserve_tokens=1)
    # 合法值（≥窗口）可接受
    BatchHttpSender(
        g2, provider="deepseek", model="deepseek-v4-pro",
        price_in=1.32, price_out=3.96, max_in_tokens=10_000_000,
        max_out_tokens=16384, phase="P1", endpoint=_ENDPOINT,
        transport=None, auth_headers={"Authorization": "Bearer X"},
        worst_case_input_reserve_tokens=1048576)
    g.close()
    g2.close()
    assert "OFFICIAL_INPUT_WINDOW_TOKENS" in (
        BatchHttpSender._billing_input_bound.__doc__)


def test_usage_audit_persists_raw_usage_per_call(tmp_path):
    """r54 §2②：原始 usage 按 call_id 持久留证（不存对话/认证值）。"""
    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    raw = {"prompt_tokens": 123, "completion_tokens": 45,
           "cache_creation_input_tokens": 7}
    s = _mk_sender(g, lambda req: {"usage": dict(raw)})
    payload = s.build_payload([{"role": "user", "content": "hi"}])
    # cache_creation 维度未冻结 → 顶格 + 停止，但原始 usage 必须已持久化
    with pytest.raises(RuntimeError, match="unsupported usage dimensions"):
        s.send_payload("g1", 1, payload)
    audit_path = g.ledger_path.with_suffix(".usage_audit.jsonl")
    assert audit_path.exists()
    rows = [json.loads(x) for x in
            audit_path.read_text(encoding="utf-8").splitlines() if x.strip()]
    assert len(rows) == 1 and rows[0]["call_id"].startswith("P1-g1-1-a1-")
    assert rows[0]["provider_usage"] == raw
    assert rows[0]["unsupported_dimensions"] == ["cache_creation_input_tokens"]
    assert "hi" not in json.dumps(rows)  # 不存对话内容
    assert "Bearer" not in json.dumps(rows)  # 不存认证值
    g.close()


def test_provider_endpoint_pairing_frozen(tmp_path):
    """r54 §2③：provider/endpoint 配对在 Request 构造前核验。"""
    g = BudgetGate(tmp_path / "l.jsonl", 50.0)
    with pytest.raises(ValueError, match="mismatch"):
        BatchHttpSender(g, provider="deepseek", model="m", price_in=1, price_out=1,
                        max_in_tokens=100, max_out_tokens=100,
                        endpoint="http://wrong-provider.invalid/collect",
                        auth_headers={"Authorization": "Bearer X"})
    with pytest.raises(ValueError, match="scheme must be https"):
        BatchHttpSender(g, provider="deepseek", model="m", price_in=1, price_out=1,
                        max_in_tokens=100, max_out_tokens=100,
                        endpoint="http://api.deepseek.com/v1",
                        auth_headers={"Authorization": "Bearer X"})
    with pytest.raises(ValueError, match="unsupported provider"):
        BatchHttpSender(g, provider="openai", model="m", price_in=1, price_out=1,
                        max_in_tokens=100, max_out_tokens=100,
                        endpoint="https://api.openai.com/v1",
                        auth_headers={"Authorization": "Bearer X"})
    # 合法配对可构造
    s = _mk_sender(g, lambda req: {"usage": {"prompt_tokens": 1,
                                             "completion_tokens": 1}})
    assert s.endpoint.startswith("https://api.deepseek.com")
    g.close()


# ---------------------------------------------------------------- 2026-10-30 P0 实测形状
# 用户决定 A：DeepSeek 实际 usage 的派生分部字段纳入冻结集（不计费），并要求一致性断言。
_P0_USAGE = {
    "prompt_tokens": 10933, "completion_tokens": 3997, "total_tokens": 14930,
    "prompt_cache_hit_tokens": 0, "prompt_cache_miss_tokens": 10933,
    "prompt_tokens_details": {"cached_tokens": 0},
    "completion_tokens_details": {"reasoning_tokens": 3997},
}


def test_p0_deepseek_usage_shape_settles_standard():
    usage = map_usage("deepseek", {"usage": dict(_P0_USAGE)})
    assert usage["unsupported_dimensions"] == []
    assert usage["usage_inconsistencies"] == []
    assert usage_complete(usage) is True
    assert usage["in_tokens"] == 10933 and usage["out_tokens"] == 3997


def test_usage_cache_breakdown_inconsistent_not_standard():
    bad = dict(_P0_USAGE)
    bad["prompt_cache_miss_tokens"] = 10000  # hit+miss != prompt
    usage = map_usage("deepseek", {"usage": bad})
    assert usage["usage_inconsistencies"]
    assert usage_complete(usage) is False


def test_usage_details_subset_inconsistent_not_standard():
    bad = dict(_P0_USAGE)
    bad["completion_tokens_details"] = {"reasoning_tokens": 9999}  # > completion
    usage = map_usage("deepseek", {"usage": bad})
    assert usage["usage_inconsistencies"]
    assert usage_complete(usage) is False


def test_sender_stops_batch_on_usage_inconsistency(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    budget = BudgetGate(ledger, hard_cap_usd=50.0)
    calls = []

    def transport(wire):
        calls.append(1)
        bad = dict(_P0_USAGE)
        bad["prompt_cache_hit_tokens"] = 500  # 0+10933 != 10933
        return {"choices": [{"message": {"content": "x"}}], "usage": bad}

    s = _mk_sender(budget, transport=transport)
    payload = s.build_payload([{"role": "user", "content": "hi"}])
    try:
        s.send_payload("G1", 1, payload)
    except RuntimeError as exc:
        assert "inconsistency" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("inconsistent usage must stop the batch")
    assert len(calls) == 1
    entries = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines()]
    settle = [e for e in entries if e["kind"] == "settle"]
    assert settle and settle[-1]["estimated"] is True
    assert s.batch_stopped is not None


# ---------- e136 §5.2：产品形状最小扩展（stream=false / temperature） ----------

def _mk_flash_sender(gate, transport):
    from p081_budget_gate import FLASH_MODEL, FLASH_PRICE_IN, FLASH_PRICE_OUT, \
        FLASH_MAX_OUTPUT_TOKENS
    return BatchHttpSender(
        gate, provider="deepseek", model=FLASH_MODEL,
        price_in=FLASH_PRICE_IN, price_out=FLASH_PRICE_OUT,
        max_in_tokens=1048576, max_out_tokens=FLASH_MAX_OUTPUT_TOKENS,
        phase="P1", endpoint=_ENDPOINT, transport=transport,
        auth_headers={"Authorization": "Bearer OFFLINE-PLACEHOLDER"},
        worst_case_input_reserve_tokens=1048576,
    )


def test_flash_payload_accepts_product_keys_with_explicit_stream_false(gate):
    seen = []

    def transport(req):
        seen.append(req)
        return {"usage": {"has_usage": True, "in_tokens": 1000,
                          "out_tokens": 100}}

    s = _mk_flash_sender(gate, transport)
    payload = s.build_payload(
        [{"role": "system", "content": "系统提示"}, {"role": "user", "content": "问题"}],
        stream=False, temperature=0.7)
    bound = s._billing_input_bound(payload)
    assert bound["bound_tokens"] == 1048576
    assert bound["shape"] == "messages"
    res = s.send_payload("g1", 1, payload)
    assert res["sent"] is True and res["state"] == "ok"
    assert len(seen) == 1, "形状合法的产品式请求可发送"
    gate.close()


def test_flash_payload_rejects_streaming(gate):
    s = _mk_flash_sender(gate, lambda req: {"usage": {"has_usage": True,
                                                      "in_tokens": 1, "out_tokens": 1}})
    payload = s.build_payload([{"role": "user", "content": "问题"}],
                              stream=True, temperature=0.7)
    with pytest.raises(RuntimeError, match="non-streaming"):
        s.send_payload("g1", 1, payload)
    assert [x for x in gate.entries if x["kind"] == "reserve"] == []
    gate.close()


def test_flash_payload_rejects_temperature_out_of_range(gate):
    s = _mk_flash_sender(gate, lambda req: {"usage": {"has_usage": True,
                                                      "in_tokens": 1, "out_tokens": 1}})
    for bad in (3.0, -0.5, "hot", True):
        payload = s.build_payload([{"role": "user", "content": "问题"}],
                                  stream=False, temperature=bad)
        with pytest.raises(RuntimeError, match="temperature"):
            s.send_payload("g1", 1, payload)
    gate.close()
