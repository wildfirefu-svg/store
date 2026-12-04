#!/usr/bin/env python3
"""P081 模型执行器（Flash max 配置；新参数真实批次须另有授权）。

单次「旁路生成」= 产品聊天生成路径的同一构造：
  compute_chart → auto_analyze（预分析结论）→ PromptEngine.assemble
  →（可选）KB 歌诀追加，然后经 BatchHttpSender 发一次真实请求。

BatchHttpSender 提供：唯一 call_id、官方完整输入窗口预留、单次 HTTP（绝不重试）、
形状/身份冻结、原始 usage 审计（<ledger>.usage_audit.jsonl）、批停止持久化。
凭证只从环境变量读取（DEEPSEEK_API_KEY），绝不写入账本/证据/日志。

用法（P0 校准）：
  python scripts/p081_exec_runner.py --phase P0 --groups TC001 --runs 1 \
      --ledger evidence/p081-ledger.jsonl --out-dir evidence/p081-runs
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "scripts"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import config as product_config  # noqa: E402
from p081_budget_gate import BudgetGate, BatchHttpSender, http_transport  # noqa: E402
from deepseek_profile import (  # noqa: E402
    FLASH_MODEL, FLASH_CONTEXT_TOKENS, FLASH_MAX_OUTPUT_TOKENS,
    FLASH_PRICE_IN, FLASH_PRICE_OUT,
)

ENDPOINT = "https://api.deepseek.com/v1/chat/completions"
FIXTURES = ROOT / "tests" / "test_charts.json"
EVIDENCE_ROOT = ROOT / "docs" / "acceptance" / "software-delivery" / "r13-2026-10-22" / "evidence"
FROZEN_GROUPS = [
    "TC001", "TC002", "TC004", "TC005", "TC006", "TC007", "TC008", "TC009",
    "TC013", "TC014", "TC015", "TC016", "TC020", "TC021", "TC024", "TC025",
    "TC049", "TC050", "TC086", "TC087",
]
QUESTION = (
    "请为这份命盘生成一份完整的命理分析报告：先总述格局与用神，"
    "再分述事业、财运、婚姻、健康四方面，最后给出大运与流年要点。"
    "要求结论有命理依据（引原文或规则），不做无依据的吉凶断言。"
)
KB_QUERY = "格局 用神 旺衰 命运"  # 与 api_server sihechu 映射一致


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _product_temperature() -> float:
    """产品同一取值：claude_api.py 用 DEEPSEEK_TEMPERATURE，缺省 DEFAULT_TEMPERATURE。"""
    raw = os.environ.get("DEEPSEEK_TEMPERATURE")
    if raw is None:
        return float(product_config.DEFAULT_TEMPERATURE)
    return float(raw)


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _load_kb():
    import importlib.util

    path = ROOT / "knowledge-base" / "bazi_kb.py"
    spec = importlib.util.spec_from_file_location("bazi_kb_for_runner", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.BaziKnowledgeBase()


def _kb_gejue(kb) -> list[str]:
    try:
        results = kb.fulltext_search(KB_QUERY, 5)
    except Exception as exc:  # 检索失败须留痕，不能当「无反证」
        return [f"[KB 检索失败: {type(exc).__name__}: {exc}"[:200] + "]"]
    return [str(r.get("text", ""))[:200] for r in results if r.get("text")]


def build_prompt(fixture: dict, kb) -> tuple[str, str, dict]:
    """返回 (system_prompt, user_message, chart_meta)。构造与 api_server 聊天路径一致。"""
    from bazi_calculator import compute_chart
    from auto_analyzer import auto_analyze
    from prompt_engine import PromptEngine

    chart = compute_chart(
        int(fixture["year"]), int(fixture["month"]), int(fixture["day"]),
        int(fixture["hour"]), int(fixture.get("minute", 0) or 0),
        str(fixture.get("gender", "male")), str(fixture.get("location", "Beijing")),
    )
    conclusions = auto_analyze(chart) or {}
    enriched = dict(chart)
    enriched["_analysis"] = conclusions
    engine = PromptEngine(reasoning_mode="normal", conversation_summary=None)
    system_prompt, message = engine.assemble(
        chart=enriched, pre_analysis=conclusions, topic="sihechu", question=QUESTION,
    )
    gejue = _kb_gejue(kb)
    if gejue:
        message += "\n\n## 相关经典歌诀（参考）\n" + "\n".join(f"- {g}" for g in gejue[:3])
    meta = {
        "fixture_id": fixture.get("id"),
        "four_pillars": {
            k: f"{v.get('gan', '')}{v.get('zhi', '')}"
            for k, v in (chart.get("four_pillars") or {}).items()
        },
        "calc_version": chart.get("calc_version"),
        "prompt_version": engine.prompt_version,
        "reasoning_protocol": engine.reasoning_protocol,
        "kb_gejue_count": len(gejue),
        "system_prompt_sha256": _sha256_text(system_prompt),
        "user_message_sha256": _sha256_text(message),
        "system_prompt_chars": len(system_prompt),
        "user_message_chars": len(message),
    }
    return system_prompt, message, meta


def _load_batch_auth(path_str: str) -> dict:
    """读取外部批授权文件（存在持久批停止时才要求）。"""
    if not path_str:
        return {"error": "缺少 --batch-auth-file（需外部授权文件才可续发）"}
    path = Path(path_str)
    if not path.is_file():
        return {"error": f"授权文件不存在: {path}"}
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"error": f"授权文件不可读: {exc}"}
    missing = [k for k in ("authorized_by", "batch_id") if not doc.get(k)]
    if missing:
        return {"error": f"授权文件缺必填字段: {missing}"}
    return {"authorized_by": str(doc["authorized_by"]),
            "batch_id": str(doc["batch_id"]), "error": None}


def _ledger_totals(path: Path, *, strict: bool = False) -> dict:
    """只读汇总账本：已付（settle.cost_usd）与未结算预留（reserve - settle/cancel/orphan）。

    strict=True 时（父账本身份核验，r181 §6.1）：账本缺失或存在坏行一律报错，
    不得当成 0 通过——否则父账本损坏会被静默忽略。
    """
    paid = 0.0
    settled_ids: dict[str, float] = {}
    reserve_ids: dict[str, float] = {}
    if not path.exists():
        if strict:
            raise ValueError(f"父账本不存在：{path}")
        return {"paid": 0.0, "unsettled": 0.0, "entries": 0, "bad_lines": 0}
    bad_lines = 0
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            bad_lines += 1
            if strict:
                raise ValueError(f"父账本第 {lineno} 行不是合法 JSON：{path}")
            continue
        if not isinstance(e, dict):
            bad_lines += 1
            if strict:
                raise ValueError(f"父账本第 {lineno} 行不是对象：{path}")
            continue
        kind = e.get("kind")
        cid = e.get("call_id")
        if kind == "reserve" and cid:
            reserve_ids[cid] = float(e.get("reserved_cost_usd") or 0.0)
        elif kind in ("settle", "cancel", "orphan_resolve") and cid:
            settled_ids[cid] = float(e.get("cost_usd") or 0.0)
            paid += settled_ids[cid]
    unsettled = sum(v for k, v in reserve_ids.items() if k not in settled_ids)
    return {"paid": round(paid, 10), "unsettled": round(unsettled, 10),
            "entries": len(settled_ids) + len(reserve_ids), "bad_lines": bad_lines}


def _per_call_worst(price_in: float, price_out: float, max_out: int) -> float:
    return (FLASH_CONTEXT_TOKENS * price_in + max_out * price_out) / 1_000_000


def _dual_cap_check(args, groups: list[str], ledger: Path, out_dir: Path) -> dict:
    """r120 §5.1：本批专用账本/输出目录 + 父账本身份与双限额核验（发送前）。"""
    errs: list[str] = []
    parent = Path(args.parent_ledger) if args.parent_ledger else None
    if parent is not None:
        if parent.resolve() == ledger.resolve():
            errs.append("--ledger 不得等于 --parent-ledger（本批必须用全新专用账本）")
        try:
            totals = _ledger_totals(parent, strict=True)
        except ValueError as exc:
            errs.append(f"父账本核验失败：{exc}")
            totals = {"paid": 0.0, "unsettled": 0.0, "entries": 0}
        worst_batch = len(groups) * args.runs * _per_call_worst(
            args.price_in, args.price_out, args.max_out_tokens)
        projected = totals["paid"] + totals["unsettled"] + worst_batch
        if projected > args.parent_cap + 1e-9:
            errs.append(
                f"双限额不足：父已付 {totals['paid']:.6f} + 父未结算 {totals['unsettled']:.6f} "
                f"+ 本批最坏 {worst_batch:.6f} = {projected:.6f} > 父上限 {args.parent_cap:.2f}")
        batch_worst = worst_batch
    else:
        totals = {"paid": 0.0, "unsettled": 0.0, "entries": 0}
        batch_worst = len(groups) * args.runs * _per_call_worst(
            args.price_in, args.price_out, args.max_out_tokens)
    if ledger.exists() and not args.append_ledger:
        errs.append(f"本批账本已存在且未声明 --append-ledger：{ledger}")
    if args.hard_cap + 1e-9 < batch_worst:
        errs.append(f"--hard-cap {args.hard_cap:.2f} 小于本批最坏预留 {batch_worst:.6f}")
    return {"error": "; ".join(errs) if errs else None,
            "parent": {"path": str(parent) if parent else None, **totals},
            "batch_worst_usd": round(batch_worst, 10),
            "projected_total_usd": round(totals["paid"] + totals["unsettled"] + batch_worst, 10),
            "parent_cap_usd": args.parent_cap,
            "ledger": str(ledger), "out_dir": str(out_dir)}


def _axis_summary(results: list[dict]) -> dict:
    """r120 §5.4：正文轴 × 终止轴 交集与身份状态计数（缺失一律 unknown，不记成功）。"""
    axes: dict[str, dict[str, int]] = {}
    identity: dict[str, int] = {}
    for r in results:
        ca = r.get("content_axis", "unknown")
        ta = r.get("termination_axis", "unknown")
        axes.setdefault(ca, {})[ta] = axes.setdefault(ca, {}).get(ta, 0) + 1
        st = r.get("identity_status", "identity_unknown")
        identity[st] = identity.get(st, 0) + 1
    return {"content_by_termination": axes, "identity_status": identity}


def _response_protocol_errors(resp) -> list[str]:
    """r181 §6.1：缺 model / 缺 finish_reason 属协议不完整，不得判 ok 继续发送。"""
    errs: list[str] = []
    if not isinstance(resp, dict):
        return ["响应不是对象"]
    if not resp.get("model"):
        errs.append("响应缺少 model（服务端身份不可核验）")
    choices = resp.get("choices") or []
    if not choices or not isinstance(choices[0], dict):
        errs.append("响应缺少 choices[0]")
    elif choices[0].get("finish_reason") is None:
        errs.append("响应缺少 finish_reason（终止原因不可判）")
    return errs


def _content_of(resp: dict) -> str:
    try:
        return str(resp["choices"][0]["message"].get("content") or "")
    except Exception:
        return ""


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", default="P0", choices=["P0", "P1", "P2"])
    parser.add_argument("--groups", default=",".join(FROZEN_GROUPS))
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--provider", default="deepseek")
    parser.add_argument("--model", default=FLASH_MODEL)
    parser.add_argument("--price-in", type=float, default=FLASH_PRICE_IN)
    parser.add_argument("--price-out", type=float, default=FLASH_PRICE_OUT)
    parser.add_argument("--max-out-tokens", type=int, default=FLASH_MAX_OUTPUT_TOKENS)
    parser.add_argument("--hard-cap", type=float, default=50.0)
    parser.add_argument("--parent-ledger", default="",
                        help="父账本（历史累计）。给定则发送前核验：父已付+父未结算+本批最坏 ≤ --parent-cap")
    parser.add_argument("--parent-cap", type=float, default=50.0,
                        help="父账本口径的美元上限（默认 50；不得为了本批把历史 cap 改小）")
    parser.add_argument("--timeout", type=float, default=180.0)
    parser.add_argument("--ledger", default=str(EVIDENCE_ROOT / "p081-flash-max-ledger.jsonl"))
    parser.add_argument("--out-dir", default=str(EVIDENCE_ROOT / "p081-flash-max-runs"))
    parser.add_argument("--append-ledger", action="store_true",
                        help="续用已存在账本（须同时给 --new-batch-note 说明新批理由）")
    parser.add_argument("--new-batch-note", default="")
    parser.add_argument("--batch-auth-file", default="",
                        help="存在持久批停止时的继续授权文件（JSON：authorized_by/batch_id 必填）；"
                             "缺失则拒绝续发（r120 §5.3）")
    args = parser.parse_args(argv)
    if args.model == FLASH_MODEL and (
            args.provider != "deepseek" or args.max_out_tokens != FLASH_MAX_OUTPUT_TOKENS
            or args.price_in != FLASH_PRICE_IN or args.price_out != FLASH_PRICE_OUT):
        parser.error("Flash max profile requires deepseek, max output 393216 "
                     "and conservative peak prices 0.3/1.2")

    key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if not key:
        print("CONFIG ERROR: DEEPSEEK_API_KEY 未在环境变量中提供（仅本地凭据）")
        return 2

    ledger = Path(args.ledger)
    out_dir = Path(args.out_dir)
    groups = [g.strip() for g in args.groups.split(",") if g.strip()]
    if ledger.exists() and not args.append_ledger:
        print(f"CONFIG ERROR: 账本已存在，须 --append-ledger 续用或换新账本: {ledger}")
        return 2
    if ledger.exists() and not args.new_batch_note.strip():
        print("CONFIG ERROR: 续用账本须给 --new-batch-note（新批理由入账）")
        return 2
    ledger.parent.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    data = json.loads(FIXTURES.read_text(encoding="utf-8"))
    by_id = {c["id"]: c for c in data["test_cases"]}
    missing = [g for g in groups if g not in by_id]
    if missing:
        print(f"CONFIG ERROR: fixtures 缺组: {missing}")
        return 2

    dual_cap = _dual_cap_check(args, groups, ledger, out_dir)
    if dual_cap["error"]:
        print(f"CONFIG ERROR: {dual_cap['error']}")
        return 2

    config = {
        "created_at": _now(),
        "phase": args.phase,
        "provider": args.provider,
        "model": args.model,
        "endpoint": ENDPOINT,
        "price_in": args.price_in,
        "price_out": args.price_out,
        "max_out_tokens": args.max_out_tokens,
        "context_window_tokens": FLASH_CONTEXT_TOKENS,
        "thinking_mode": "enabled" if args.model == FLASH_MODEL else "provider_default",
        "hard_cap_usd": args.hard_cap,
        "groups": groups,
        "runs": args.runs,
        "question": QUESTION,
        "kb_query": KB_QUERY,
        "fixtures_sha256": hashlib.sha256(FIXTURES.read_bytes()).hexdigest(),
        "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        # e136 §5.2：验收请求绑定产品关键参数（与产品默认的差异必须显式登记）
        "product_binding": {
            "product_default_max_tokens": product_config.MAX_TOKENS,
            "product_thinking_default": product_config.DEEPSEEK_THINKING,
            "experiment_max_tokens": args.max_out_tokens,
            "experiment_thinking": "enabled" if args.model == FLASH_MODEL else "provider_default",
            "max_tokens_differs_from_product_default":
                args.max_out_tokens != product_config.MAX_TOKENS,
            "basis": "flash-max 裁定 2026-10-31：模型最大上下文/输出 + enabled thinking；"
                     "与产品默认差异须在此登记，不得静默漂移",
            "identity_drift_rule": "response.model 必须以前缀形式匹配 requested model，"
                                   "否则本批立即停止（exit 5）并保留该次响应",
            "product_stream": True,
            "experiment_stream": False,
            "stream_differs_from_product": True,
            "stream_note": "产品 claude_api 走 stream=true（SSE）；验收路径单次响应、不解析 SSE，"
                           "故请求 stream=false——此差异必须显式登记，不得声称与产品完全一致",
            "temperature": _product_temperature(),
            "temperature_note": "与产品同源（DEEPSEEK_TEMPERATURE，缺省 DEFAULT_TEMPERATURE）",
        },
        "dual_cap": dual_cap,
        "resume_authorization": {
            "batch_auth_file": args.batch_auth_file or None,
            "rule": "存在持久批停时必须提供外部授权文件（authorized_by/batch_id），"
                    "仅 --new-batch-note 不构成续发授权",
        },
        # r120 §5.5：记录实际生效的 Flash 参数，不用通用 MAX_TOKENS 冒充 Flash 上限
        "flash_params_effective": {
            "max_tokens": args.max_out_tokens,
            "thinking": "enabled" if args.model == FLASH_MODEL else "provider_default",
            "source": "deepseek_profile.flash_generation_settings()",
            "note": "产品 Flash 上限来自 deepseek_profile.FLASH_MAX_OUTPUT_TOKENS（393216），"
                    "config.MAX_TOKENS（16384）只是非 Flash 默认值，不得当作 Flash 实际上限",
        },
        "bypass_equivalence": {
            "level": "bypass_partial",
            "differences": ["system_prompt 为旁路 builder 产出（产品会追加 chart_block 等段落）",
                            "stream=false（产品走 SSE 流式，本路径单次响应）",
                            "未带 conclusions/evidence 全量（仅 chart 日干）"],
            "note": "可作旁路诊断，不得声称与产品完全等价",
        },
        "authorization": "must be supplied by the separately authorized batch record; "
                         "model configuration is not paid-execution authorization",
    }
    cfg_path = out_dir / "p081-run-config.json"
    with open(cfg_path, "x", encoding="utf-8") as fh:
        json.dump(config, fh, ensure_ascii=False, indent=2)

    gate = BudgetGate(ledger, hard_cap_usd=args.hard_cap)
    real_transport = http_transport(timeout_seconds=args.timeout)
    captured: dict = {}

    def transport(wire: dict) -> dict:
        resp = real_transport(wire)
        captured["resp"] = resp
        captured["at"] = _now()
        return resp

    sender = BatchHttpSender(
        gate, provider=args.provider, model=args.model,
        price_in=args.price_in, price_out=args.price_out,
        max_in_tokens=FLASH_CONTEXT_TOKENS, max_out_tokens=args.max_out_tokens,
        phase=args.phase, endpoint=ENDPOINT, transport=transport,
        auth_headers={"Authorization": f"Bearer {key}"},
        worst_case_input_reserve_tokens=FLASH_CONTEXT_TOKENS,
    )
    if sender.batch_stopped is not None:
        # 账本中上一次批停止仍在生效：仅当提供外部授权文件时才允许开新批；
        # 光给 --new-batch-note 不算授权（r120 §5.3「重启不得无授权续发」）。
        auth = _load_batch_auth(args.batch_auth_file)
        if auth["error"]:
            print(f"STOP: 批停止仍在生效（{sender.batch_stopped}）；"
                  f"{auth['error']}——拒绝续发")
            return 3
        sender.start_new_batch(
            f"{args.new_batch_note.strip()}; authorized_by={auth['authorized_by']}; "
            f"batch_id={auth['batch_id']}; phase={args.phase}; "
            f"groups={','.join(groups)}; runs={args.runs}; "
            f"max_out_tokens={args.max_out_tokens}")

    kb = _load_kb()
    results = []
    try:
        for gid in groups:
            fixture = by_id[gid]
            system_prompt, message, meta = build_prompt(fixture, kb)
            for run_idx in range(1, args.runs + 1):
                payload = sender.build_payload([
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": message},
                ], stream=False, temperature=_product_temperature())
                try:
                    outcome = sender.send_payload(gid, run_idx, payload)
                except RuntimeError as exc:
                    # 已花费的调用：即使门按未勘定维度停止，也须保全响应内容
                    resp_dump = captured.get("resp")
                    if isinstance(resp_dump, dict):
                        gdir = out_dir / gid
                        gdir.mkdir(parents=True, exist_ok=True)
                        with open(gdir / f"run{run_idx}-gated-stop.json", "x",
                                  encoding="utf-8") as fh:
                            json.dump({"group": gid, "run": run_idx, "ts": _now(),
                                       "stop": str(exc), "response": resp_dump,
                                       **meta}, fh, ensure_ascii=False, indent=2)
                    print(f"STOP: {gid} run{run_idx}: {exc}")
                    results.append({"group": gid, "run": run_idx, "error": str(exc)})
                    raise SystemExit(3)
                if not outcome.get("sent"):
                    state = outcome.get("state")
                    print(f"PAUSE/REFUSED: {gid} run{run_idx} state={state} "
                          f"snapshot={outcome.get('snapshot')}")
                    results.append({"group": gid, "run": run_idx, "state": state,
                                    "call_id": outcome.get("call_id")})
                    raise SystemExit(4)
                resp = captured.get("resp") or {}
                protocol_errors = _response_protocol_errors(resp)
                content = _content_of(resp)
                finish_reason = ((resp.get("choices") or [{}])[0]).get("finish_reason")
                served_model = resp.get("model") if isinstance(resp, dict) else None
                # e136 §5.2：响应身份不得漂移（前缀匹配，允许日期/版本后缀）
                identity_drift = bool(served_model) and not str(served_model).startswith(args.model)
                # r120 §5.4：正文状态与终止原因按两轴记录，交集单独报（e146 的 TC002 run2
                # 是「空正文 + length」，不能因为被归为 length_truncated 就从判空中漏掉）
                if not content:
                    content_axis = "empty"
                elif not content.strip():
                    content_axis = "whitespace"
                else:
                    content_axis = "nonempty"
                if finish_reason == "stop":
                    termination_axis = "stop"
                elif finish_reason == "length":
                    termination_axis = "length"
                elif finish_reason is None:
                    termination_axis = "unknown"
                else:
                    termination_axis = "other"
                content_class = "ok" if (content_axis == "nonempty" and termination_axis == "stop") else (
                    f"{content_axis}+{termination_axis}")
                identity_status = ("identity_ok" if (served_model and not identity_drift) else
                                   ("identity_drift" if identity_drift else "identity_unknown"))
                gdir = out_dir / gid
                gdir.mkdir(parents=True, exist_ok=True)
                run_doc = {
                    "protocol_errors": protocol_errors,
                    "group": gid, "run": run_idx, "ts": _now(),
                    "call_id": outcome.get("call_id"),
                    "estimated": outcome.get("estimated"),
                    "content": content,
                    "content_class": content_class,
                    "content_axis": content_axis,
                    "termination_axis": termination_axis,
                    "identity_status": ("protocol_incomplete" if protocol_errors else identity_status),
                    "usage": resp.get("usage") if isinstance(resp, dict) else None,
                    "response_id": resp.get("id") if isinstance(resp, dict) else None,
                    "requested_model": args.model,
                    "response_model": served_model,
                    "identity_drift": identity_drift,
                    "thinking_mode": config["thinking_mode"],
                    "max_out_tokens": args.max_out_tokens,
                    "finish_reason": finish_reason,
                    # e136 §5.3：检索状态与证据快照身份（旁路生成无检索快照，如实置空）
                    "retrieval_status": {"kb_gejue_count": meta.get("kb_gejue_count"),
                                         "evidence_snapshot": None,
                                         "note": "bypass generation; no retrieval evidence snapshot"},
                    "candidate_validation": "not_applicable_bypass",
                    "publish_status": "not_published",
                    **meta,
                }
                with open(gdir / f"run{run_idx}.json", "x", encoding="utf-8") as fh:
                    json.dump(run_doc, fh, ensure_ascii=False, indent=2)
                results.append({"group": gid, "run": run_idx, "ok": not protocol_errors,
                                "call_id": outcome.get("call_id"),
                                "estimated": outcome.get("estimated"),
                                "content_axis": content_axis,
                                "termination_axis": termination_axis,
                                "identity_status": ("protocol_incomplete" if protocol_errors else identity_status),
                                "chars": len(content)})
                print(f"[{_now()}] {gid} run{run_idx} ok chars={len(content)} "
                      f"spent={gate.spent():.6f} committed={gate.committed():.6f}")
                if protocol_errors:
                    # r181 §6.1：缺 model / 缺 finish_reason 不得判 ok 继续
                    print(f"STOP: {gid} run{run_idx} 响应协议不完整：" + "; ".join(protocol_errors))
                    raise SystemExit(6)
                if identity_drift:
                    # e136 §5.2：身份漂移立即停止本批，响应与记录已保全
                    print(f"STOP: {gid} run{run_idx} 响应模型漂移 "
                          f"requested={args.model} served={served_model}")
                    raise SystemExit(5)
    finally:
        summary = {
            "finished_at": _now(),
            "phase": args.phase,
            "calls": sum(1 for r in results if r.get("ok")),
            "failures": [r for r in results if not r.get("ok")],
            "spent_usd": round(gate.spent(), 8),
            "reserved_usd": round(gate.reserved(), 8),
            "committed_usd": round(gate.committed(), 8),
            "hard_cap_usd": args.hard_cap,
            "dual_cap": dual_cap,
            "axes": _axis_summary(results),
            "results": results,
        }
        with open(out_dir / f"p081-summary-{args.phase}.json", "x", encoding="utf-8") as fh:
            json.dump(summary, fh, ensure_ascii=False, indent=2)
        print(json.dumps({k: summary[k] for k in
                          ("calls", "spent_usd", "reserved_usd", "committed_usd")},
                         ensure_ascii=False))
        gate.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
