# -*- coding: utf-8 -*-
"""P08-1 预算执行器发送前门（r77 §6.5；r81 §5② 修正）。

门控口径（r77 修正，替代「账本累计为唯一依据」）：
    已付(账本累计) + 未结算预留(在途按顶格) + 下一次最坏费用 ≤ 硬上限  →  允许发送
    合计 ≥ 80% 硬上限  →  PAUSE（暂停待确认，留证据）
    合计 >  硬上限     →  ABORT

生命周期：reserve(call) → 发送 → settle(actual, usage) / cancel(timeout)；
missing usage / usage 字段不完整 一律按顶格预留结算并标 estimated=true（保守）。
r81 §5②：cancel 区分 sent——未发送可释放预留；已发送而费用未知的取消按顶格
预留计入已付（不得释放）。

原子性：can_send+reserve 经 try_reserve 在同一锁内完成（r81 双线程反例）。
非有限费用（nan/inf）一律拒绝（state=invalid）。

进程崩溃恢复：重启后未结算预留按「孤儿预留」继续顶格计入（保守），直到显式
resolve（确认实际结果）或 cancel。陈旧锁恢复必须显式确认原执行者已停止
（recover_stale_lock；未确认即拒绝），账本与未知预留完整保留。

排他单进程：锁文件排他创建 + pid 记录；第二实例直接失败。

e124 §2：BatchHttpSender 为本批唯一发送准入路径——
  ① 真实单次 HTTP：`http_transport()` 用项目现有栈（stdlib urllib）实现单次 urlopen
    （opener 参数即最低请求边界，离线测试注入替身，绝不重试）；
  ② 输入上界核算 payload 全部字符串叶子（system/tools/messages 等一律计入，
    中文 1 字符 ≥ 1 token 保守上界）；
  ③ 批停止语义：transport 异常或多尝试违约（费用未知）后，本批后续发送一律拒绝
    （batch aborted），须显式 start_new_batch() 方可继续。
测试与电池永不构造真实网络调用。
"""
from __future__ import annotations

import json
import math
import os
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from deepseek_profile import (  # noqa: E402
    FLASH_MODEL, FLASH_CONTEXT_TOKENS, FLASH_MAX_OUTPUT_TOKENS,
    FLASH_PRICE_IN, FLASH_PRICE_OUT, flash_generation_settings,
)

LEDGER_FIELDS = [
    "entry_id", "ts_utc", "kind", "call_id", "provider", "model", "phase",
    "group_id", "run_idx", "in_tokens", "out_tokens", "reserved_cost_usd",
    "cost_usd", "estimated", "note", "attempt_no", "endpoint",
]
# kind: reserve | settle | cancel | orphan_resolve | confirm


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _finite_nonneg(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) \
        and math.isfinite(float(x)) and float(x) >= 0.0


def usage_complete(usage: dict | None) -> bool:
    """r81 §5②：usage 必须字段完整才可按实际结算（r81 反例：cost=0+has_usage 不可信任）。"""
    if not isinstance(usage, dict) or usage.get("has_usage") is not True:
        return False
    it, ot = usage.get("in_tokens"), usage.get("out_tokens")
    return isinstance(it, int) and not isinstance(it, bool) and it >= 0 \
        and isinstance(ot, int) and not isinstance(ot, bool) and ot >= 0


KNOWN_USAGE_DIMENSIONS = {
    "prompt_tokens", "completion_tokens", "input_tokens", "output_tokens",
    "total_tokens", "has_usage", "in_tokens", "out_tokens",
    # 2026-10-30 P0 实测（DeepSeek 官方 usage）：分部/派生字段，不额外计费。
    # 用户决定 A 批准纳入冻结集，并要求一致性断言（hit+miss==prompt、details 为
    # prompt/completion 的子集；不符即视为不可标准确结算 → 顶格 + 停批）。
    "prompt_cache_hit_tokens", "prompt_cache_miss_tokens",
    "prompt_tokens_details", "completion_tokens_details",
}

# 派生分部字段的一致性规则：字段名 → (被分解字段, 求和方式)
_USAGE_BREAKDOWN_RULES = {
    "prompt_cache_hit_tokens": ("prompt_tokens", "sum_with", "prompt_cache_miss_tokens"),
    "prompt_tokens_details": ("prompt_tokens", "details_subset", "cached_tokens"),
    "completion_tokens_details": ("completion_tokens", "details_subset", "reasoning_tokens"),
}


def _usage_inconsistencies(u: dict) -> list[str]:
    """校验派生分部字段与主计费字段一致（2026-10-30 用户决定 A）。"""
    errs: list[str] = []
    hit, miss, prompt = (u.get("prompt_cache_hit_tokens"), u.get("prompt_cache_miss_tokens"),
                         u.get("prompt_tokens"))
    if isinstance(hit, int) and isinstance(miss, int) and isinstance(prompt, int) \
            and not isinstance(hit, bool) and not isinstance(miss, bool) \
            and not isinstance(prompt, bool):
        if hit + miss != prompt:
            errs.append(f"prompt_cache_hit_tokens({hit}) + prompt_cache_miss_tokens({miss}) "
                        f"!= prompt_tokens({prompt})")
    for field, (_parent, mode, sub) in _USAGE_BREAKDOWN_RULES.items():
        details = u.get(field)
        if mode != "details_subset" or not isinstance(details, dict):
            continue
        parent = u.get(_parent)
        val = details.get(sub)
        if isinstance(val, int) and isinstance(parent, int) \
                and not isinstance(val, bool) and not isinstance(parent, bool) \
                and val > parent:
            errs.append(f"{field}.{sub}({val}) > {_parent}({parent})")
    return errs


def map_usage(provider: str, resp: Any) -> dict:
    """provider usage 映射（r48 §2③ 冻结口径）。

    返回统一 dict：
      has_usage=True  → in/out_tokens 按映射字段计费（known 维度；total_tokens
        为派生值不计费、不重复相加）；provider_usage 原样保留供审计。
      has_usage=False → None 形状（无法计费）；或 unsupported_dimensions 非空
        （usage 含本批未冻结维度，可能影响费用——调用方须按顶格 estimated 结算
        并停止待核，不得标准确结算）。"""
    del provider  # 当前两家（deepseek/anthropic 风格）字段统一于此映射
    out: dict[str, Any] = {"has_usage": False, "in_tokens": None,
                           "out_tokens": None, "provider_usage": None,
                           "unsupported_dimensions": [],
                           "usage_inconsistencies": []}
    if not isinstance(resp, dict):
        return out
    u = resp.get("usage")
    if not isinstance(u, dict):
        return out
    out["provider_usage"] = u
    unknown = sorted(set(u) - KNOWN_USAGE_DIMENSIONS)
    out["unsupported_dimensions"] = unknown
    out["usage_inconsistencies"] = _usage_inconsistencies(u)

    def _tok(*names: str) -> int | None:
        for n in names:
            v = u.get(n)
            if isinstance(v, int) and not isinstance(v, bool) and v >= 0:
                return v
        return None

    it = _tok("prompt_tokens", "input_tokens", "in_tokens")
    ot = _tok("completion_tokens", "output_tokens", "out_tokens")
    if it is None or ot is None or unknown \
            or out["usage_inconsistencies"]:
        return out
    out.update({"has_usage": True, "in_tokens": it, "out_tokens": ot})
    return out


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """r48 §2①：本批禁止重定向——非预期 3xx 一律失败并保持冻结 endpoint。"""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


REDIRECT_FORBIDDEN_CODES = {300, 301, 302, 303, 307, 308}


def http_transport(timeout_seconds: float = 120.0,
                   opener: Callable[..., Any] | None = None
                   ) -> Callable[[dict], dict]:
    """r124 §2①/r48 §2①：真实单次 HTTP 发送（项目现有栈：stdlib urllib）。

    最低请求边界 = `opener`（缺省经 `_NoRedirect` 构建的真实 urlopen）；离线测试
    在此注入替身（替身须表现 HTTP 层行为，含状态码——上层一次调用数不代表底层
    请求数）。契约：单次 urlopen、绝不重试、**禁止重定向**（默认链 3xx 经
    HTTPError 拒绝；注入链按响应状态码核对）、异常原样上抛（由 sender 按已发送
    未知费用顶格结算并触发批停止）。wire.headers 由调用方注入认证头（本函数只
    合并，不记录）。返回解析后的 JSON dict。"""
    real_open = opener if opener is not None \
        else urllib.request.build_opener(_NoRedirect()).open

    def _send(wire: dict) -> dict:
        if wire.get("_retry_forbidden") is not True:
            raise RuntimeError("wire contract violation: _retry_forbidden must be "
                               "True (sender refuses non-gated transport)")
        body = json.dumps(wire["payload"], ensure_ascii=False).encode("utf-8")
        headers = {"Content-Type": "application/json; charset=utf-8"}
        headers.update(wire.get("headers") or {})
        req = urllib.request.Request(wire["endpoint"], data=body, method="POST",
                                     headers=headers)
        try:
            with real_open(req, timeout=timeout_seconds) as r:
                code = getattr(r, "getcode", lambda: None)()
                if code is not None and code in REDIRECT_FORBIDDEN_CODES:
                    raise RuntimeError(
                        f"redirect forbidden: HTTP {code} from {wire['endpoint']} "
                        f"(this batch does not follow redirects; endpoint stays "
                        f"frozen)")
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code in REDIRECT_FORBIDDEN_CODES:
                raise RuntimeError(
                    f"redirect forbidden: HTTP {exc.code} from {wire['endpoint']} "
                    f"(this batch does not follow redirects; endpoint stays "
                    f"frozen)") from exc
            raise

    return _send


def worst_case_cost(in_tokens: int, out_tokens: int, price_in: float, price_out: float) -> float:
    """最坏费用：in/out 按调用上限顶格计；非有限/负数拒绝。"""
    if not (_finite_nonneg(in_tokens) and _finite_nonneg(out_tokens)
            and _finite_nonneg(price_in) and _finite_nonneg(price_out)):
        raise ValueError(f"non-finite or negative cost input: {in_tokens!r}/{out_tokens!r}/"
                         f"{price_in!r}/{price_out!r}")
    return in_tokens / 1_000_000 * price_in + out_tokens / 1_000_000 * price_out


class BudgetGate:
    """发送前门 + 单一账本（排他创建 JSONL）。线程安全（内部 RLock）。"""

    def __init__(self, ledger_path: Path, hard_cap_usd: float, warn_ratio: float = 0.8,
                 lock_path: Path | None = None):
        if not _finite_nonneg(hard_cap_usd):
            raise ValueError(f"hard_cap_usd must be finite non-negative: {hard_cap_usd!r}")
        self.ledger_path = Path(ledger_path)
        self.hard_cap_usd = float(hard_cap_usd)
        self.warn_ratio = float(warn_ratio)
        self.lock_path = Path(lock_path) if lock_path else self.ledger_path.with_suffix(".lock")
        self._lock = threading.RLock()
        self._acquire_lock()
        # 恢复：已存在账本则重放（排他创建只对全新文件；恢复走只读重放+追加）
        self.entries: list[dict[str, Any]] = []
        if self.ledger_path.exists():
            for line in self.ledger_path.open(encoding="utf-8"):
                line = line.strip()
                if line:
                    self.entries.append(json.loads(line))
        self._open_append = open(self.ledger_path, "a", encoding="utf-8") \
            if self.ledger_path.exists() else None
        self._confirmed = any(e["kind"] == "confirm" for e in self.entries)

    @classmethod
    def recover_stale_lock(cls, ledger_path: Path, lock_path: Path, *,
                           confirmed_stopped: bool, note: str) -> dict[str, Any]:
        """r81 §5②：异常退出残留锁的可审计恢复。未显式确认原执行者停止即拒绝；
        只移除锁文件，账本与未结算预留（按顶格继续计入）不动。"""
        if not confirmed_stopped:
            raise RuntimeError("stale lock recovery refused: original executor stop "
                               "not confirmed (confirm externally, keep ledger intact)")
        if not str(note or "").strip():
            raise RuntimeError("recovery note required for audit trail")
        lock_path = Path(lock_path)
        removed = False
        if lock_path.exists():
            lock_path.unlink()
            removed = True
        info = {"lock_removed": removed, "lock_path": str(lock_path),
                "ledger_path": str(Path(ledger_path)), "note": note,
                "confirmed_stopped": bool(confirmed_stopped)}
        # r85 §3：恢复事件必须持久留证（<ledger>.recovery.jsonl，追加写）
        ledger_path = Path(ledger_path)
        rec_path = ledger_path.parent / f"{ledger_path.stem}.recovery.jsonl"
        record = {"ts_utc": _now(), **info}
        with rec_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        info["recovery_record"] = str(rec_path)
        return info

    # ---- 锁 ----
    def _acquire_lock(self) -> None:
        try:
            fd = os.open(self.lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError as exc:
            raise RuntimeError(f"budget gate busy: lock exists {self.lock_path}") from exc
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        self._lock_acquired = True

    def close(self) -> None:
        if self._open_append:
            self._open_append.close()
            self._open_append = None
        if getattr(self, "_lock_acquired", False) and self.lock_path.exists():
            self.lock_path.unlink()
            self._lock_acquired = False

    def __enter__(self) -> "BudgetGate":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    # ---- 账本 ----
    def _append(self, kind: str, **kw: Any) -> dict[str, Any]:
        with self._lock:
            entry = {k: None for k in LEDGER_FIELDS}
            entry.update({"entry_id": uuid.uuid4().hex[:12], "ts_utc": _now(), "kind": kind})
            entry.update({k: v for k, v in kw.items() if k in entry})
            line = json.dumps(entry, ensure_ascii=False)
            if self._open_append is None:
                # 排他创建（全新文件）
                self._open_append = open(self.ledger_path, "x", encoding="utf-8")
            self._open_append.write(line + "\n")
            self._open_append.flush()
            os.fsync(self._open_append.fileno())
            self.entries.append(entry)
            return entry

    # ---- 状态 ----
    def spent(self) -> float:
        with self._lock:
            return sum(e["cost_usd"] or 0.0 for e in self.entries if e["kind"] == "settle")

    def reserved_ids(self) -> set[str]:
        with self._lock:
            settled = {e["call_id"] for e in self.entries if e["kind"] in ("settle", "cancel")}
            orphan_resolved = {e["call_id"] for e in self.entries if e["kind"] == "orphan_resolve"}
            return {e["call_id"] for e in self.entries if e["kind"] == "reserve"} \
                - settled - orphan_resolved

    def reserved(self) -> float:
        """未结算预留合计（含重启孤儿预留，保守顶格）。"""
        with self._lock:
            by_call: dict[str, float] = {}
            for e in self.entries:
                if e["kind"] == "reserve" and e["call_id"] not in by_call:
                    by_call[e["call_id"]] = e["reserved_cost_usd"] or 0.0
            live = self.reserved_ids()
            return sum(v for k, v in by_call.items() if k in live)

    def committed(self) -> float:
        """已付 + 未结算预留。"""
        with self._lock:
            return self.spent() + self.reserved()

    # ---- 发送前门 ----
    def can_send(self, next_worst_cost: float) -> tuple[bool, str, dict[str, float]]:
        """返回 (allowed, state, snapshot)。state: ok|pause|abort|invalid。"""
        with self._lock:
            snap = {
                "spent_usd": round(self.spent(), 8),
                "reserved_usd": round(self.reserved(), 8),
                "next_worst_usd": round(float(next_worst_cost), 8),
                "committed_plus_next_usd": round(self.committed() + float(next_worst_cost), 8),
                "hard_cap_usd": self.hard_cap_usd,
                "warn_threshold_usd": round(self.hard_cap_usd * self.warn_ratio, 8),
            }
            if not _finite_nonneg(next_worst_cost):
                return False, "invalid", snap
            total = self.committed() + float(next_worst_cost)
            if total > self.hard_cap_usd:
                return False, "abort", snap
            if total >= self.hard_cap_usd * self.warn_ratio and not self._confirmed:
                # 80% 线按「发送后合计」触线 → 先 PAUSE，不允许直接发送；
                # confirm() 留痕后放行，直到 100% ABORT。
                return False, "pause", snap
            return True, "ok", snap

    def try_reserve(self, call_id: str, in_tokens: int, out_tokens: int,
                    price_in: float, price_out: float,
                    **meta: Any) -> tuple[bool, str, dict[str, float], float | None]:
        """r81 §5②：can_send+reserve 原子组合（同一锁内），消除双线程 30+30>50 反例。
        r85 §3：同一 call_id 重复预留一律拒绝（state=duplicate_call_id）——每笔实际
        HTTP 请求及重试各绑定唯一 call_id，禁止复用。"""
        with self._lock:
            cost = worst_case_cost(in_tokens, out_tokens, price_in, price_out)
            # r96 §2：空/无效 call_id 在入口拒绝——不落任何账本行、不进入 used 集
            if not isinstance(call_id, str) or not call_id.strip():
                return False, "invalid_call_id", {}, None
            used = {e["call_id"] for e in self.entries
                    if e.get("call_id")
                    and e["kind"] in ("reserve", "settle", "cancel", "orphan_resolve")}
            if call_id in used:
                _ok, _state, snap = self.can_send(cost)
                return False, "duplicate_call_id", snap, None
            ok, state, snap = self.can_send(cost)
            if not ok:
                return False, state, snap, None
            self.reserve(call_id, in_tokens, out_tokens, price_in, price_out, **meta)
            return True, state, snap, cost

    def confirm(self, note: str = "operator confirmed at pause") -> dict[str, Any]:
        """80% 暂停后的确认留痕（确认后放行至 100% ABORT）。"""
        self._confirmed = True
        return self._append("confirm", note=note)

    # ---- 生命周期 ----
    def reserve(self, call_id: str, in_tokens: int, out_tokens: int,
                price_in: float, price_out: float, **meta: Any) -> float:
        cost = worst_case_cost(in_tokens, out_tokens, price_in, price_out)
        self._append("reserve", call_id=call_id, in_tokens=in_tokens,
                     out_tokens=out_tokens, reserved_cost_usd=cost, **meta)
        return cost

    def settle(self, call_id: str, cost_usd: float | None, usage: dict | None,
               **meta: Any) -> dict[str, Any]:
        """usage 字段不完整 / cost 非有限非负 → 按顶格预留结算，estimated=true。"""
        reserved = next((e["reserved_cost_usd"] for e in reversed(self.entries)
                         if e["kind"] == "reserve" and e["call_id"] == call_id), None)
        trusted = _finite_nonneg(cost_usd) and usage_complete(usage)
        if not trusted:
            actual = reserved if reserved is not None else 0.0
            estimated = True
        else:
            actual = float(cost_usd)
            estimated = False
        return self._append("settle", call_id=call_id, cost_usd=actual,
                            estimated=estimated, **meta)

    def cancel(self, call_id: str, note: str = "timeout/cancel",
               sent: bool = False) -> dict[str, Any]:
        """取消预留。sent=False（未发送）→ 释放；sent=True（已发出而费用未知）→
        r81 §5②：不得释放，按顶格预留计入已付（settle estimated）。"""
        if not sent:
            return self._append("cancel", call_id=call_id, note=note)
        reserved = next((e["reserved_cost_usd"] for e in reversed(self.entries)
                         if e["kind"] == "reserve" and e["call_id"] == call_id), None)
        return self._append("settle", call_id=call_id,
                            cost_usd=reserved if reserved is not None else 0.0,
                            estimated=True,
                            note=f"cancel after send: unknown cost counted at reserved "
                                 f"worst-case ({note})")

    @staticmethod
    def _verify_release_evidence(release_evidence: str | None,
                                 orphan_ids: list[str]) -> None:
        """r96 §2：释放证据必须是存在、可解析、声明 unsent=true 且覆盖全部孤儿 id
        的 JSON 文件。不可核验的释放一律拒绝（未知孤儿保守顶格保留）。"""
        raw = str(release_evidence or "").strip()
        if not raw:
            raise ValueError("release_evidence required for orphan release (verifiable "
                             "not-sent proof); release without evidence is forbidden "
                             "in the real batch flow")
        p = Path(raw)
        if not p.is_file():
            raise ValueError(f"release_evidence must be an existing verifiable file, "
                             f"got non-existing path: {raw}")
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception as exc:
            raise ValueError(f"release_evidence is not valid JSON: {raw} ({exc})") from exc
        if not isinstance(data, dict) or data.get("unsent") is not True:
            raise ValueError(f"release_evidence must declare unsent=true: {raw}")
        covered = data.get("call_ids")
        if not isinstance(covered, list) \
                or not set(orphan_ids) <= {str(x) for x in covered}:
            raise ValueError(f"release_evidence call_ids must cover all orphan ids "
                             f"{sorted(orphan_ids)}: {raw}")

    def resolve_orphans(self, policy: str = "keep_reserved",
                        release_evidence: str | None = None) -> list[dict[str, Any]]:
        """重启恢复：孤儿预留显式处理。policy=keep_reserved（保守顶格计入已付）或 release。
        r85 §3/r96 §2：release 必须附可核实的未发送证据（存在且可解析的 JSON 文件，
        声明 unsent=true 并覆盖全部孤儿 id）——凭空字符串或缺失文件一律拒绝。"""
        orphan_ids = sorted(self.reserved_ids())
        if policy == "release":
            self._verify_release_evidence(release_evidence, orphan_ids)
        out = []
        for cid in orphan_ids:
            if policy == "release":
                self._append("cancel", call_id=cid,
                             note=f"orphan release on recovery with evidence: "
                                  f"{release_evidence}")
            else:
                cost = next(e["reserved_cost_usd"] for e in reversed(self.entries)
                            if e["kind"] == "reserve" and e["call_id"] == cid)
                self._append("settle", call_id=cid, cost_usd=cost, estimated=True,
                             note="orphan resolved at reserved worst-case on restart")
            out.append({"call_id": cid, "policy": policy})
        return out

    @classmethod
    def resolve_orphans_file(cls, ledger_path: Path, policy: str = "keep_reserved",
                             *, confirmed_stopped: bool,
                             release_evidence: str | None = None,
                             lock_path: Path | None = None) -> list[dict[str, Any]]:
        """r85 §3/r96 §2：崩溃后文件级孤儿处理——仅限确认原执行者已停止的恢复场景
        （confirmed_stopped 必填；未确认一律拒绝且绝不触碰存活 gate 的锁）。
        release 语义与实例版一致：必须附存在、可解析、声明 unsent=true 并覆盖全部
        孤儿 id 的证据文件。处理完成后移除陈旧锁。"""
        ledger_path = Path(ledger_path)
        if not confirmed_stopped:
            raise RuntimeError("not confirmed: the original executor must be verifiably "
                               "stopped before file-level recovery (r96 §2); a live "
                               "gate lock must never be bypassed or removed")
        entries: list[dict[str, Any]] = []
        if ledger_path.exists():
            for line in ledger_path.open(encoding="utf-8"):
                line = line.strip()
                if line:
                    entries.append(json.loads(line))
        settled = {e["call_id"] for e in entries
                   if e.get("call_id")
                   and e["kind"] in ("settle", "cancel", "orphan_resolve")}
        first_reserve: dict[str, dict[str, Any]] = {}
        for e in entries:
            if e["kind"] == "reserve" and e.get("call_id") \
                    and e["call_id"] not in first_reserve:
                first_reserve[e["call_id"]] = e
        orphans = sorted(set(first_reserve) - settled)
        if policy == "release":
            cls._verify_release_evidence(release_evidence, orphans)
        out = []
        with ledger_path.open("a", encoding="utf-8") as fh:
            for cid in orphans:
                e0 = first_reserve[cid]
                entry = {k: None for k in LEDGER_FIELDS}
                if policy == "release":
                    entry.update({"kind": "cancel", "call_id": cid,
                                  "note": f"orphan release on restart with evidence: "
                                          f"{release_evidence}"})
                else:
                    entry.update({"kind": "settle", "call_id": cid,
                                  "cost_usd": e0.get("reserved_cost_usd") or 0.0,
                                  "estimated": True,
                                  "note": "orphan resolved at reserved worst-case on "
                                          "restart (file recovery)"})
                entry["entry_id"] = uuid.uuid4().hex[:12]
                entry["ts_utc"] = _now()
                fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
                fh.flush()
                os.fsync(fh.fileno())
                out.append({"call_id": cid, "policy": policy})
        lp = Path(lock_path) if lock_path else ledger_path.with_suffix(".lock")
        if lp.exists():
            lp.unlink()
        return out


class BatchSendAdapter:
    """r81 §5②：本批专用排他串行发送适配器（可注入无网 transport，本文件零 HTTP）。

    - transport 必须显式注入；缺省（None）拒绝发送（未发送预留释放）。
    - 串行排他：一次只允许一个在途 send（第二并发调用 RuntimeError 'adapter busy'）。
    - expect 身份核对：provider/model/price 任一不符 → 发送前拒绝（batch identity
      mismatch），杜绝价格/上限漂移后继续计费。
    - r85 §3 请求身份绑定：endpoint 在构造时冻结；request 必须携带 model/endpoint/
      max_in_tokens/max_out_tokens 且与冻结配置逐项一致，缺字段或不符 → 发送前拒绝；
      expect（如提供）还须与 request 身份一致。
    - r85 §3 重试逐次过门：attempt_no>=1 记入账本；每次实际 HTTP 尝试是独立的
      send()（新 call_id 独立预留）；传给 transport 的请求带 _retry_forbidden=True，
      禁止 transport 内部隐式重试。
    - 生命周期绑定门：try_reserve 原子预留 → transport → settle（usage 完整按实际，
      否则顶格 estimated）/ cancel(sent=True)（已发送未知费用顶格计入）。
    """

    def __init__(self, gate: BudgetGate, *, provider: str, model: str,
                 price_in: float, price_out: float,
                 max_in_tokens: int, max_out_tokens: int,
                 phase: str = "P1", transport: Callable[[dict], dict] | None = None,
                 endpoint: str = ""):
        if not str(endpoint or "").strip():
            raise ValueError("endpoint required (frozen at construction; r85 §3 "
                             "request identity binding)")
        self.gate = gate
        self.provider = provider
        self.model = model
        self.endpoint = str(endpoint)
        self.price_in = float(price_in)
        self.price_out = float(price_out)
        self.max_in_tokens = int(max_in_tokens)
        self.max_out_tokens = int(max_out_tokens)
        self.phase = phase
        self.transport = transport
        self._send_lock = threading.Lock()

    def worst(self) -> float:
        return worst_case_cost(self.max_in_tokens, self.max_out_tokens,
                               self.price_in, self.price_out)

    def _validate_request(self, request: Any) -> None:
        """r85 §3：请求身份绑定——缺字段或不符一律在预留/发送之前拒绝。"""
        keys = ("model", "endpoint", "max_in_tokens", "max_out_tokens")
        if not isinstance(request, dict):
            raise RuntimeError("request identity missing: request must be a dict "
                               "carrying model/endpoint/max_in_tokens/max_out_tokens")
        missing = [k for k in keys if k not in request]
        if missing:
            raise RuntimeError(f"request identity missing fields {missing}: request "
                               f"must carry model/endpoint/max_in_tokens/max_out_tokens")
        bound = {"model": self.model, "endpoint": self.endpoint,
                 "max_in_tokens": self.max_in_tokens,
                 "max_out_tokens": self.max_out_tokens}
        for k, want in bound.items():
            if request[k] != want:
                raise RuntimeError(f"request identity mismatch on {k}: request "
                                   f"{request[k]!r} vs bound {want!r}")

    def send(self, call_id: str, group_id: str, run_idx: int, request: dict,
             expect: dict | None = None, attempt_no: int = 1) -> dict[str, Any]:
        if not isinstance(attempt_no, int) or isinstance(attempt_no, bool) \
                or attempt_no < 1:
            raise ValueError("attempt_no must be a positive integer (each actual "
                             "HTTP attempt is its own gated send with a unique "
                             "call_id)")
        if not self._send_lock.acquire(blocking=False):
            raise RuntimeError("adapter busy: serial-exclusive send already in flight")
        try:
            if expect is not None:
                for k, bound in (("provider", self.provider), ("model", self.model),
                                 ("price_in", self.price_in), ("price_out", self.price_out)):
                    if k in expect and expect[k] != bound:
                        raise RuntimeError(
                            f"batch identity mismatch on {k}: expect {expect[k]!r} "
                            f"vs bound {bound!r}")
                # r85 §3：expect 还须与 request 身份一致
                for k in ("model", "endpoint", "max_in_tokens", "max_out_tokens"):
                    if k in expect and k in request and expect[k] != request[k]:
                        raise RuntimeError(
                            f"expect vs request identity mismatch on {k}: expect "
                            f"{expect[k]!r} vs request {request[k]!r}")
            self._validate_request(request)
            ok, state, snap, _ = self.gate.try_reserve(
                call_id, self.max_in_tokens, self.max_out_tokens,
                self.price_in, self.price_out, provider=self.provider, model=self.model,
                phase=self.phase, group_id=group_id, run_idx=run_idx,
                attempt_no=attempt_no, endpoint=self.endpoint)
            if not ok:
                return {"sent": False, "state": state, "snapshot": snap}
            if self.transport is None:
                self.gate.cancel(call_id, note="no transport configured")
                raise RuntimeError("no transport configured (inject a callable; "
                                   "this module performs no HTTP)")
            wire = dict(request)
            wire["_retry_forbidden"] = True  # r85 §3：禁 transport 内部隐式重试
            try:
                resp = self.transport(wire)
            except Exception as exc:  # 超时/取消/网络错误：已发出，费用未知 → 顶格计入
                self.gate.cancel(call_id, note=f"send failed: {exc}", sent=True)
                raise
            usage = resp.get("usage") if isinstance(resp, dict) else None
            if usage_complete(usage):
                actual = usage["in_tokens"] / 1_000_000 * self.price_in \
                    + usage["out_tokens"] / 1_000_000 * self.price_out
                entry = self.gate.settle(call_id, actual, usage, provider=self.provider,
                                         model=self.model, phase=self.phase,
                                         group_id=group_id, run_idx=run_idx,
                                         attempt_no=attempt_no, endpoint=self.endpoint)
            else:
                entry = self.gate.settle(call_id, None, usage, provider=self.provider,
                                         model=self.model, phase=self.phase,
                                         group_id=group_id, run_idx=run_idx,
                                         attempt_no=attempt_no, endpoint=self.endpoint)
            return {"sent": True, "entry_id": entry["entry_id"],
                    "estimated": entry["estimated"], "state": "ok"}
        finally:
            self._send_lock.release()


class BatchHttpSender:
    """r96 §2/r48 §2：本批专用串行 sender——从冻结配置构造并核验真正请求体。

    call_id 由本路径生成（唯一、非空、含尝试序号）；payload 形状冻结（顶层键
    白名单+类型），payload 级 model/max_tokens 与输入上界（含全部键名/包装，按
    完整 JSON 序列化字符数）在预留前核验；每次实际 HTTP 尝试独立预留；transport
    多次尝试/异常 → 顶格结算 + 批停止。批停止状态持久登记在 <ledger>.batch_stop.log
    （跨对象重建保持，显式 start_new_batch(note) 留痕解除）。认证头经 auth_headers
    注入（provider/endpoint 配对核验，值不入账本/证据）。"""

    #: r48 §2②：本批冻结的 payload 形状（顶层键 → 允许类型）
    PAYLOAD_SCHEMA: dict[str, tuple[type, ...]] = {
        "model": (str,),
        "max_tokens": (int,),
        "messages": (list,),
        "system": (str, list),
        "tools": (list,),
        "temperature": (int, float),
        "top_p": (int, float),
        "stop": (str, list),
        "thinking": (dict,),
        "stream": (bool,),
    }

    #: r48 §2⑤：provider → 必需认证头名（值由本地安全配置注入，禁止入账本/证据）
    REQUIRED_AUTH_HEADERS: dict[str, tuple[str, ...]] = {
        "deepseek": ("Authorization",),
        "anthropic": ("x-api-key", "anthropic-version"),
    }

    #: r54 §2③：provider → 允许 endpoint 主机（协议/目标与 provider 配对核验）
    PROVIDER_ENDPOINT_HOSTS: dict[str, tuple[str, ...]] = {
        "deepseek": ("api.deepseek.com",),
        "anthropic": ("api.anthropic.com",),
    }

    #: e132 主裁定 §3：输入费用界——完整窗口预留（替代 e131 局部包装常数路径）。
    #: 两模型官方均列 1M 上下文（Claude 官方 context windows；DeepSeek 官方
    #: agent-integrations/codex 元数据 1048576，来源核对记录
    #: codex-review-20261029-e132/official-input-basis.json）。计费输入界 = 官方
    #: 允许总输入上限（保守额度，不宣称每次用满）；JSON 字节数仅作本地载荷限制；
    #: 0/497 局部常数不再作为费用上界的充分依据。
    OFFICIAL_INPUT_WINDOW_TOKENS = 1048576
    MODEL_INPUT_WINDOW_SOURCES: dict[str, dict] = {
        FLASH_MODEL: {
            "url": "https://api-docs.deepseek.com/quick_start/agent_integrations/codex/",
            "value": FLASH_CONTEXT_TOKENS, "checked": "2026-10-31",
        },
        "claude-sonnet-4-6": {
            "url": ("https://platform.claude.com/docs/en/"
                    "build-with-claude/context-windows"),
            "value": 1048576, "checked": "2026-10-29",
        },
        "deepseek-v4-pro": {
            "url": ("https://api-docs.deepseek.com/quick_start/"
                    "agent_integrations/codex/"),
            "value": 1048576, "checked": "2026-10-29",
        },
    }

    #: 形状白名单（e131）：covered shapes 之外（system/metadata 等额外顶层键）
    #: 门前拒绝；tools 仅允许自定义工具形状（含 type 键=服务端工具→e132 §3 拒绝，
    #: 本预算不启用服务端工具、不扩建其收费支持）。
    MODEL_INPUT_BASIS: dict[str, dict] = {
        FLASH_MODEL: {"covered_shapes": ("messages",)},
        "claude-sonnet-4-6": {
            "covered_shapes": ("messages", "messages+tools"),
        },
        "deepseek-v4-pro": {
            "covered_shapes": ("messages",),
        },
    }

    def __init__(self, gate: "BudgetGate", *, provider: str, model: str,
                 price_in: float, price_out: float,
                 max_in_tokens: int, max_out_tokens: int,
                 phase: str = "P1", endpoint: str = "",
                 transport: Callable[[dict], dict] | None = None,
                 auth_headers: dict[str, str] | None = None,
                 worst_case_input_reserve_tokens: int | None = None):
        if not str(endpoint or "").strip():
            raise ValueError("endpoint required (frozen at construction)")
        # r54 §2③：provider/endpoint 配对核验（在带认证 Request 构造之前拒绝错配）
        host = urllib.parse.urlparse(str(endpoint)).hostname or ""
        allowed = self.PROVIDER_ENDPOINT_HOSTS.get(str(provider).lower())
        if allowed is None:
            raise ValueError(f"unsupported provider {provider!r} (frozen pairing "
                             f"table: {sorted(self.PROVIDER_ENDPOINT_HOSTS)})")
        if urllib.parse.urlparse(str(endpoint)).scheme != "https" \
                or host.lower() not in allowed:
            raise ValueError(f"provider/endpoint mismatch: provider {provider!r} "
                             f"refuses endpoint {endpoint!r} (allowed hosts: "
                             f"{allowed}; scheme must be https)")
        self.gate = gate
        self.provider = provider
        self.model = model
        self.endpoint = str(endpoint)
        self.price_in = float(price_in)
        self.price_out = float(price_out)
        self.max_in_tokens = int(max_in_tokens)
        self.max_out_tokens = int(max_out_tokens)
        if model == FLASH_MODEL and (
                provider != "deepseek" or max_in_tokens != FLASH_CONTEXT_TOKENS
                or max_out_tokens != FLASH_MAX_OUTPUT_TOKENS
                or self.price_in != FLASH_PRICE_IN or self.price_out != FLASH_PRICE_OUT):
            raise ValueError("Flash max profile requires deepseek, full context/output "
                             "limits and frozen conservative peak prices")
        self.phase = phase
        self.transport = transport
        self.auth_headers: dict[str, str] = {}
        if auth_headers is not None:
            if not isinstance(auth_headers, dict) or not all(
                    isinstance(k, str) and isinstance(v, str)
                    for k, v in auth_headers.items()):
                raise ValueError("auth_headers must be a dict[str, str]")
            self.auth_headers = dict(auth_headers)
        # r48 §2⑤：provider/endpoint/所需头配对核验（只看头名存在，不看值）
        required = self.REQUIRED_AUTH_HEADERS.get(str(provider).lower())
        if required:
            missing = [h for h in required
                       if h.lower() not in {k.lower() for k in self.auth_headers}]
            if missing:
                raise ValueError(
                    f"auth_headers missing required headers for provider "
                    f"{provider!r}: {missing} (inject from local secure config; "
                    f"offline placeholder values are allowed, secrets never enter "
                    f"ledger/evidence)")
        self._send_lock = threading.Lock()
        # e131 主裁定 §2：计费输入界——冻结模型基础 + 最坏输入预留（如需）
        basis = self.MODEL_INPUT_BASIS.get(str(model))
        if basis is None:
            raise ValueError(
                f"billing input basis uncovered for model {model!r} "
                f"(covered models: {sorted(self.MODEL_INPUT_BASIS)}); "
                f"uncovered models are rejected before send (e131 §2)")
        if worst_case_input_reserve_tokens is not None and (
                not isinstance(worst_case_input_reserve_tokens, int)
                or isinstance(worst_case_input_reserve_tokens, bool)
                or worst_case_input_reserve_tokens
                < self.OFFICIAL_INPUT_WINDOW_TOKENS):
            raise ValueError(
                "worst_case_input_reserve_tokens, when provided, must be an "
                f"integer >= OFFICIAL_INPUT_WINDOW_TOKENS "
                f"({self.OFFICIAL_INPUT_WINDOW_TOKENS}); lower values are "
                "rejected — the billing input bound is source-bound to the "
                "official full input window (e132 §3)")
        self._input_basis = basis
        self._worst_case_reserve = worst_case_input_reserve_tokens
        # r48 §2④：批停止持久化——启动时读取 <ledger>.batch_stop.log
        self._stop_log_path = gate.ledger_path.with_suffix(".batch_stop.log")
        self._batch_stopped: str | None = self._load_persisted_stop()
        # r54 §2②：原始 usage 审计持久化——<ledger>.usage_audit.jsonl（按 call_id）
        self._usage_audit_path = gate.ledger_path.with_suffix(".usage_audit.jsonl")

    # ---- r54 §2② 原始 usage 审计 ----
    def _persist_usage(self, call_id: str, usage: dict | None) -> None:
        """provider 原始 usage 按 call_id 持久登记（不存对话/认证值；provider_usage
        为 provider 响应原样，供独立审计与哈希引用）。"""
        if not isinstance(usage, dict) or usage.get("provider_usage") is None:
            return
        entry = {"ts": _now(), "call_id": call_id, "provider": self.provider,
                 "model": self.model, "endpoint": self.endpoint,
                 "provider_usage": usage["provider_usage"],
                 "unsupported_dimensions": usage.get("unsupported_dimensions", []),
                 "usage_inconsistencies": usage.get("usage_inconsistencies", [])}
        with open(self._usage_audit_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")

    # ---- r48 §2④ 批停止持久化 ----
    def _load_persisted_stop(self) -> str | None:
        if not self._stop_log_path.exists():
            return None
        last: dict | None = None
        for line in self._stop_log_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                last = json.loads(line)
        if last and last.get("event") == "stop":
            return f"{last.get('reason')} (pending review; resumed={last.get('resumed', False)})"
        return None

    def _persist_stop(self, reason: str, call_id: str | None) -> None:
        entry = {"event": "stop", "reason": reason, "call_id": call_id,
                 "ts": _now()}
        with open(self._stop_log_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")

    @property
    def batch_stopped(self) -> str | None:
        return self._batch_stopped

    def start_new_batch(self, note: str = "") -> None:
        """显式开新批（操作员动作）：note 必填并持久留痕；不清账本。"""
        if not str(note or "").strip():
            raise ValueError("start_new_batch requires a non-empty note (r48 §2④: "
                             "explicit operator confirmation with audit trail)")
        with open(self._stop_log_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"event": "resume", "note": str(note),
                                 "ts": _now()}, ensure_ascii=False) + "\n")
        self._batch_stopped = None

    def build_payload(self, messages: list[dict[str, str]],
                      **extra: Any) -> dict[str, Any]:
        """从冻结配置构造真正请求体：model/max_tokens 由本类注入，调用方不可指定。"""
        for forbidden in ("model", "max_tokens"):
            if forbidden in extra:
                raise ValueError(f"{forbidden} is frozen at construction and must not "
                                 f"be passed to build_payload")
        payload: dict[str, Any] = {"model": self.model,
                                   "max_tokens": self.max_out_tokens,
                                   "messages": list(messages)}
        if self.model == FLASH_MODEL:
            payload.update(flash_generation_settings())
        payload.update(extra)
        return payload

    def _billing_input_bound(self, payload: dict[str, Any]) -> dict[str, Any]:
        """e132 主裁定 §3：计费输入界 = 官方完整输入窗口（来源绑定）。

        - bound_tokens = OFFICIAL_INPUT_WINDOW_TOKENS（1048576），对两冻结模型
          统一；来源（官方 URL）、核对日期、值在 MODEL_INPUT_WINDOW_SOURCES 与
          try_reserve 的 in_tokens 绑定（每次预留即最坏窗口额度）。
        - 形状白名单保留：covered_shapes 之外（system/metadata 等额外键）门前
          拒绝；tools 含 type 键（服务端工具）→ 本预算不启用，门前拒绝。
        - JSON 字节数仅作本地载荷限载（send_payload 双门之一），0/497 局部常数
          不再作为费用上界的充分依据（e132 budget review 反例：reserve=1 任填）。"""
        basis = self._input_basis
        has_tools = bool(payload.get("tools"))
        shape = "messages+tools" if has_tools else "messages"
        covered_keys = {"model", "max_tokens", "messages", "tools"}
        if self.model == FLASH_MODEL:
            if payload.get("thinking") != {"type": "enabled"}:
                raise RuntimeError("Flash profile requires explicit enabled thinking")
            covered_keys.add("thinking")
            # e136 §5.2 最小扩展：产品链路带 stream/temperature，验收请求须能表达同样的
            # 受控形状；流式下发本路径不解析 SSE，故只接受 stream=false 并强制把
            # 「产品 stream=true vs 验收 stream=false」的差异写进 run-config。
            if "stream" in payload:
                if payload["stream"] is not False:
                    raise RuntimeError(
                        "payload shape violation on stream: acceptance send path is "
                        "non-streaming; product uses stream=true — record the "
                        "divergence in run-config instead of silently streaming")
                covered_keys.add("stream")
            if "temperature" in payload:
                temp = payload["temperature"]
                if isinstance(temp, bool) or not isinstance(temp, (int, float)) \
                        or not 0.0 <= float(temp) <= 2.0:
                    raise RuntimeError(
                        "payload shape violation on temperature: must be a number "
                        "in [0, 2]")
                covered_keys.add("temperature")
        extra_keys = sorted(set(payload) - covered_keys)
        if "messages" not in payload or extra_keys \
                or shape not in basis["covered_shapes"]:
            raise RuntimeError(
                f"billing input basis uncovered for shape {shape!r} "
                f"(model {self.model!r} covered shapes: "
                f"{list(basis['covered_shapes'])}; uncovered fields: "
                f"{extra_keys}); reject before send")
        raw_bytes = len(json.dumps(payload, ensure_ascii=False).encode("utf-8"))
        src = self.MODEL_INPUT_WINDOW_SOURCES[self.model]
        return {"bound_tokens": self.OFFICIAL_INPUT_WINDOW_TOKENS,
                "payload_utf8_bytes": raw_bytes, "shape": shape,
                "mode": "official_full_window_reserve",
                "basis": {"official_window_tokens":
                          self.OFFICIAL_INPUT_WINDOW_TOKENS,
                          "source": src["url"], "checked": src["checked"]}}

    @classmethod
    def _validate_shape(cls, payload: dict[str, Any]) -> None:
        """r48 §2②：payload 形状冻结——顶层键白名单+类型；不能处理的形状门前拒绝。"""
        unknown = sorted(set(payload) - set(cls.PAYLOAD_SCHEMA))
        if unknown:
            raise RuntimeError(f"payload shape violation: unexpected top-level keys "
                               f"{unknown} (frozen schema: "
                               f"{sorted(cls.PAYLOAD_SCHEMA)})")
        for key, want in cls.PAYLOAD_SCHEMA.items():
            if key not in payload:
                continue
            if not isinstance(payload[key], want) or isinstance(payload[key], bool) \
                    and want is int:
                raise RuntimeError(f"payload shape violation on {key}: type "
                                   f"{type(payload[key]).__name__} not in "
                                   f"{[t.__name__ for t in want]}")
        msgs = payload.get("messages")
        if isinstance(msgs, list):
            for i, m in enumerate(msgs):
                if not isinstance(m, dict) or not isinstance(m.get("role"), str) \
                        or not isinstance(m.get("content"), str):
                    raise RuntimeError(f"payload shape violation on messages[{i}]: "
                                       f"each message must be a dict with str "
                                       f"role/content")
        tools = payload.get("tools")
        if isinstance(tools, list):
            for i, t in enumerate(tools):
                if not isinstance(t, dict):
                    raise RuntimeError(f"payload shape violation on tools[{i}]: "
                                       f"each tool must be a dict")
                if "type" in t:
                    raise RuntimeError(
                        f"payload shape violation on tools[{i}]: server tools "
                        f"(type={t['type']!r}) are not enabled in this budget "
                        f"(e132 §3); only custom tools with name/description/"
                        f"input_schema are accepted")

    def send_payload(self, group_id: str, run_idx: int, payload: dict[str, Any],
                     *, attempt_no: int = 1,
                     expect: dict | None = None) -> dict[str, Any]:
        """一次 gated 发送：核验 → 预留 → 单次 transport 调用 → 结算/取消。"""
        if self._batch_stopped is not None:
            raise RuntimeError(f"batch aborted: {self._batch_stopped} (explicit "
                               f"start_new_batch() required to continue)")
        if not isinstance(attempt_no, int) or isinstance(attempt_no, bool) \
                or attempt_no < 1:
            raise ValueError("attempt_no must be a positive integer (each actual HTTP "
                             "attempt is its own gated send with a unique call_id)")
        if not isinstance(payload, dict):
            raise RuntimeError("payload identity missing: payload must be a dict")
        if payload.get("model") != self.model:
            raise RuntimeError(f"payload identity mismatch on model: payload "
                               f"{payload.get('model')!r} vs bound {self.model!r}")
        if payload.get("max_tokens") != self.max_out_tokens:
            raise RuntimeError(f"payload identity mismatch on max_tokens: payload "
                               f"{payload.get('max_tokens')!r} vs bound "
                               f"{self.max_out_tokens!r}")
        self._validate_shape(payload)
        bound = self._billing_input_bound(payload)
        bound_in = bound["bound_tokens"]
        # Flash uses the provider's token context limit, not a 1 MiB JSON cap.
        # Reserve the entire official window before sending; the provider checks
        # input + output tokens. Byte count is not a tokenizer or a token limit.
        if self.model != FLASH_MODEL and bound["payload_utf8_bytes"] > self.max_in_tokens:
            # e132 §3：JSON 字节数仅作本地载荷限制（计费界=官方完整窗口，
            # 由 try_reserve 的 in_tokens 绑定，不再与 max_in_tokens 比较）
            raise RuntimeError(f"payload load limit exceeded: payload "
                               f"{bound['payload_utf8_bytes']} bytes > "
                               f"max_in_tokens {self.max_in_tokens} (local "
                               f"payload limit)")
        if not self._send_lock.acquire(blocking=False):
            raise RuntimeError("sender busy: serial-exclusive send already in flight")
        try:
            if expect is not None:
                for k, bound in (("provider", self.provider), ("model", self.model),
                                 ("price_in", self.price_in),
                                 ("price_out", self.price_out)):
                    if k in expect and expect[k] != bound:
                        raise RuntimeError(f"batch identity mismatch on {k}: expect "
                                           f"{expect[k]!r} vs bound {bound!r}")
            call_id = f"{self.phase}-{group_id}-{run_idx}-a{attempt_no}-" \
                      f"{uuid.uuid4().hex[:8]}"
            # e132 §3：预留额度 = 官方完整输入窗口（来源绑定），与实际
            # try_reserve 绑定；结算按 provider 实际 usage 退差。
            ok, state, snap, _ = self.gate.try_reserve(
                call_id, bound_in, self.max_out_tokens,
                self.price_in, self.price_out, provider=self.provider,
                model=self.model, phase=self.phase, group_id=group_id,
                run_idx=run_idx, attempt_no=attempt_no, endpoint=self.endpoint)
            if not ok:
                return {"sent": False, "state": state, "snapshot": snap,
                        "call_id": call_id}
            if self.transport is None:
                self.gate.cancel(call_id, note="no transport configured")
                raise RuntimeError("no transport configured (inject a callable; "
                                   "this module performs no HTTP)")
            wire = {"endpoint": self.endpoint, "payload": payload,
                    "_retry_forbidden": True, "headers": dict(self.auth_headers)}
            try:
                resp = self.transport(wire)
            except Exception as exc:  # 已发出、费用未知 → 顶格计入 + 批停止（持久）
                self._batch_stopped = f"transport failure: {exc}"
                self._persist_stop(self._batch_stopped, call_id)
                self.gate.cancel(call_id, note=f"send failed: {exc}", sent=True)
                raise
            attempts = resp.get("attempts", 1) if isinstance(resp, dict) else 1
            if not isinstance(attempts, int) or isinstance(attempts, bool) \
                    or attempts < 1:
                self._batch_stopped = f"attempts contract violation: {attempts!r}"
                self._persist_stop(self._batch_stopped, call_id)
                self.gate.cancel(call_id,
                                 note=f"transport attempts contract violation: "
                                      f"{attempts!r}", sent=True)
                raise RuntimeError("transport attempts contract violation: transport "
                                   "must report a positive integer attempt count")
            if attempts > 1:
                self._batch_stopped = f"transport multi-attempt violation: {attempts}"
                self._persist_stop(self._batch_stopped, call_id)
                self.gate.cancel(call_id,
                                 note=f"transport multi-attempt violation: {attempts}",
                                 sent=True)
                raise RuntimeError(f"transport retry contract violation: {attempts} "
                                   f"attempts observed (implicit retry forbidden; "
                                   f"each attempt must be its own gated send)")
            # r124 §2①/r48 §2③：provider usage 映射；未冻结维度 → 顶格 + 停止待核
            usage = map_usage(self.provider, resp)
            self._persist_usage(call_id, usage)  # r54 §2②：原始 usage 落审计
            if usage["unsupported_dimensions"] or usage.get("usage_inconsistencies"):
                reason = (f"unsupported usage dimensions pending review: "
                          f"{usage['unsupported_dimensions']}") \
                    if usage["unsupported_dimensions"] else \
                    (f"usage breakdown inconsistency pending review: "
                     f"{usage.get('usage_inconsistencies')}")
                self._batch_stopped = reason
                self._persist_stop(reason, call_id)
                self.gate.settle(call_id, None, usage,
                                 provider=self.provider, model=self.model,
                                 phase=self.phase, group_id=group_id,
                                 run_idx=run_idx, attempt_no=attempt_no,
                                 endpoint=self.endpoint,
                                 note="unsupported usage dimensions; estimated "
                                      "top; batch stopped pending review")
                raise RuntimeError(f"{reason} (settled at worst-case top; NOT "
                                   f"accurate settlement; batch stopped)")
            if usage_complete(usage):
                actual = usage["in_tokens"] / 1_000_000 * self.price_in \
                    + usage["out_tokens"] / 1_000_000 * self.price_out
                entry = self.gate.settle(call_id, actual, usage,
                                         provider=self.provider, model=self.model,
                                         phase=self.phase, group_id=group_id,
                                         run_idx=run_idx, attempt_no=attempt_no,
                                         endpoint=self.endpoint,
                                         in_tokens=usage["in_tokens"],
                                         out_tokens=usage["out_tokens"])
            else:
                entry = self.gate.settle(call_id, None, usage,
                                         provider=self.provider, model=self.model,
                                         phase=self.phase, group_id=group_id,
                                         run_idx=run_idx, attempt_no=attempt_no,
                                         endpoint=self.endpoint)
                # r120 §5.3：usage 不完整时不得继续发送——顶格入账后持久停批，
                # 重启需显式 start_new_batch（等同新批授权）才可继续。
                reason = ("usage incomplete: cannot settle accurately; "
                          "batch stopped pending review (r120 §5.3)")
                self._batch_stopped = reason
                self._persist_stop(reason, call_id)
                raise RuntimeError(f"{reason} (settled at worst-case top, "
                                   f"estimated=True, not accurate)")
            return {"sent": True, "call_id": call_id,
                    "entry_id": entry["entry_id"], "estimated": entry["estimated"],
                    "state": "ok"}
        finally:
            self._send_lock.release()
