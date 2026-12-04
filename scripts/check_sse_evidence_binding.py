#!/usr/bin/env python3
"""SSE 离线收据的候选绑定必须与当前源码一致，否则该证据作废。

背景（e461）：`scripts/verify_sse_stream.py` 把结论绑定在 `api_server.py` +
`claude_api.py` 的 sha256 上。收据一旦登记就不可变，所以「源码改了、收据还在」
时，账面上会留下一个替旧代码背书的 SSE 通过结论。本门把这个绑定变成可执行判据：
收据里的 `candidate_sha256` 必须等于按当前磁盘字节重算的值。

约定：`evidence/*/sse-stream*.json`，默认取**最新**一份（新批次写新收据，旧收据是不可变历史）；没有收据时按「尚未核验」报 FAIL，避免
「文件不在所以不检查」的静默通过。
"""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACC_DIR = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22"
DEFAULT_RECEIPT = ACC_DIR / "evidence/e461-raw/sse-stream.json"


def latest_receipt(acc_dir: Path = ACC_DIR) -> Path | None:
    """返回最近一次登记在证据目录里的 SSE 收据（按修改时间取最新）。

    源码每变一次都要重跑 `scripts/verify_sse_stream.py` 并把收据写进**新**批次目录
    （旧收据是不可变历史，不覆盖）。所以默认不再钉死 e461 那一份，而是取最新一份：
    只要最新收据与当前源码对得上，门就过；对不上，门就红并指出该重跑。
    """
    paths = sorted(
        (acc_dir / "evidence").glob("*/sse-stream*.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return paths[0] if paths else None


def _verifier_module():
    spec = importlib.util.spec_from_file_location(
        "verify_sse_stream", str(ROOT / "scripts" / "verify_sse_stream.py")
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def evaluate(receipt_path: Path, root: Path = ROOT) -> list[str]:
    problems: list[str] = []
    if not receipt_path.is_file():
        return [f"缺少 SSE 核验收据：{receipt_path}（未核验不能算通过）"]

    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    recorded = (receipt.get("candidate") or {}).get("candidate_sha256") or ""
    current = _verifier_module().candidate_sha256(root)["candidate_sha256"]

    if not recorded:
        problems.append("收据里没有 candidate_sha256，无法判断它核验的是哪份代码")
    elif recorded != current:
        sources = (receipt.get("candidate") or {}).get("sources") or {}
        changed = []
        for rel in ("api_server.py", "claude_api.py"):
            path = root / rel
            if not path.is_file():
                changed.append(f"{rel}(缺少)")
                continue
            import hashlib

            disk = hashlib.sha256(path.read_bytes()).hexdigest()
            if sources.get(rel) != disk:
                changed.append(rel)
        problems.append(
            f"SSE 收据已过期：记录 {recorded[:12]}… ≠ 当前 {current[:12]}…（变化源：{', '.join(changed) or '组合'}）"
            "——请重跑 scripts/verify_sse_stream.py 并登记新收据，不得沿用旧结论"
        )

    if receipt.get("ok") is not True:
        problems.append("收据本身是 FAIL 结论，不能当作通过证据")
    if receipt.get("outbound_network_calls") != 0:
        problems.append("离线核验收据必须声明 outbound_network_calls = 0")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", default=None, help="默认取 evidence/*/sse-stream*.json 里最新的一份")
    parser.add_argument("--root", default=str(ROOT))
    args = parser.parse_args(argv)

    root = Path(args.root)
    if args.receipt:
        receipt = Path(args.receipt)
    else:
        found = latest_receipt(root / "docs/acceptance/software-delivery/r13-2026-10-22")
        if found is None:
            print("[FAIL] 缺少 SSE 核验收据：evidence/*/sse-stream*.json 一份都没有（未核验不能算通过）")
            print("RESULT: FAIL (1 个问题)")
            return 1
        receipt = found
    problems = evaluate(receipt, root)
    if problems:
        for p in problems:
            print(f"[FAIL] {p}")
        print(f"RESULT: FAIL ({len(problems)} 个问题)")
        return 1
    print(f"receipt={receipt.name} candidate_sha256={json.loads(receipt.read_text(encoding='utf-8'))['candidate']['candidate_sha256'][:12]}…")
    print("RESULT: PASS (SSE 收据与当前源码一致)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
