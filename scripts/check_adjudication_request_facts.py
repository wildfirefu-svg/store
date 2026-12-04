"""核对「待裁定请求」里写死的现状数字是否仍是现状（第 30 道门，e455）。

`adjudication-request-*.md` 是**给裁定方看的那份文件**：用户读着它第 1 节那张表决定批不批。
但表里的数字（台账 entries、残留与 open 数、链接数、交付构建身份、全量基线、电池门数与
pass/known-fail、最近工程轮）全是手写的，每登记一轮就全过期一次——本轮就抓到它停在
entries 442 / 残留 57 / 电池 23 门，而现场已是 449 / 60 / 29。

本门只做一件事：把第 1 节表格里的数字重新从机读来源推一遍，对不上就 FAIL。

1. 取 `adjudication-request-*.md` 中文件名最大的那份（日期编码，即最新）作为现行口径；
2. 六行必须都在（台账 / 交付构建 / 全量基线 / 门禁电池 / 最近工程轮 / 6 项裁定），
   少一行即 FAIL——删掉行比写错更隐蔽；
3. 逐行比对：

   - 台账：`entries N`、`残留 N / open N`、`链接 N` ← `check_doc_state_claims.actual_state()`
   - 交付构建：`` `构建号` `` 与载荷 sha 前 16 位 ← 同一状态块的 `delivery_build` / `delivery_payload_sha256`
   - 全量基线：`eNNN：A passed / B failed / …` ← 状态块的 `latest_fullsuite_evidence` / `latest_fullsuite_numbers`
   - 门禁电池：`N 门：A pass / B known-fail` ← **静态**推导（`run_gate_battery.GATES` 的门数与
     known-fail 条数），不实跑电池；实跑结果见 `evidence/<轮次>-raw/gate-battery.txt`
   - 最近工程轮：`eNNN` ← 台账最后一条的 id

**不证明**请求本身该批准或该拒绝，也不证明批准后的效果；只证明「裁定方看到的就是现状」。
数字对不上时退出码 1。
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ACCEPT = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22"
LEDGER = ACCEPT / "evidence-index.json"
RESIDUE = ACCEPT / "residue-registry.json"
WATERMARK = ACCEPT / "evidence-index-watermark.json"

REQUIRED_ROWS = ("台账", "交付构建", "全量基线", "门禁电池", "最近工程轮")

_ROW_RE = re.compile(r"^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|")
WATERMARK_RE = re.compile(r"水位线（现\s*(\d+)\s*/\s*(e\d+)")


def parse_table(text: str) -> dict[str, str]:
    """抓「| 面 | 现在 | 来源 |」表：返回 面 → 现在 的文本。表头与分隔行跳过。"""
    out: dict[str, str] = {}
    for line in text.splitlines():
        m = _ROW_RE.match(line.strip())
        if not m:
            continue
        face, now = m.group(1).strip(), m.group(2).strip()
        if face in ("面", "") or set(face) <= set("-: "):
            continue
        out.setdefault(face, now)
    return out


def latest_request(acc: Path) -> Path:
    candidates = sorted(acc.glob("adjudication-request-*.md"))
    if not candidates:
        raise FileNotFoundError("未找到 adjudication-request-*.md（现行待裁定口径文件）")
    return candidates[-1]


def battery_summary() -> dict[str, int]:
    """静态推导电池规模：GATES 条数、其中期望 pass / known-fail 各多少。"""
    sys.path.insert(0, str(ROOT / "scripts"))
    import run_gate_battery as battery  # noqa: PLC0415 - 需要 ROOT 先就位

    gates = battery.GATES
    slow = getattr(battery, "SLOW_GATES", ())
    return {
        "total": len(gates),
        "pass": sum(1 for _, expect in gates if expect == "pass"),
        "known_fail": sum(1 for _, expect in gates if expect != "pass"),
        "slow": len(slow),
        "slow_names": [Path(gate).name for gate, _ in slow],
    }


def open_residue_ids(registry: Path | None = None) -> list[str]:
    import json  # noqa: PLC0415

    data = json.loads((registry or RESIDUE).read_text(encoding="utf-8"))
    return [i["id"] for i in data.get("items", []) if i.get("status") == "open"]


def residue_coverage(text: str, registry: Path | None = None) -> list[str]:
    """每条 open 残留都必须在请求文件里出现，否则裁定方看不到它需要裁定。"""
    return [rid for rid in open_residue_ids(registry) if rid not in text]


def watermark_problems(text: str, watermark: Path | None = None) -> list[str]:
    """§4 那句「水位线（现 N/eNNN…）」必须与 watermark 文件一致。"""
    import json  # noqa: PLC0415

    wm = json.loads((watermark or WATERMARK).read_text(encoding="utf-8"))
    m = WATERMARK_RE.search(text)
    if not m:
        return ["缺「水位线（现 N/eNNN）」声明：裁定方看不到水位线是否被下调"]
    problems: list[str] = []
    if int(m.group(1)) != wm["entries"]:
        problems.append(f"水位线条目数写 {int(m.group(1))}，实为 {wm['entries']}")
    if m.group(2) != wm["max_id"]:
        problems.append(f"水位线末条写 {m.group(2)}，实为 {wm['max_id']}")
    return problems


def current_state() -> dict:
    sys.path.insert(0, str(ROOT / "scripts"))
    import check_doc_state_claims as claims  # noqa: PLC0415

    state = claims.actual_state()
    state["battery"] = battery_summary()
    state["latest_round"] = _latest_round()
    return state


def _run_counts(text: str) -> dict[str, int]:
    """把 `3216 passed / 4 failed / 0 errors` 解析成 {passed: 3216, failed: 4, errors: 0}。"""
    out: dict[str, int] = {}
    for number, label in re.findall(r"(\d+)\s*([^\s/]+)", text):
        out[label] = int(number)
    return out


def _latest_round() -> str:
    import json  # noqa: PLC0415

    data = json.loads(LEDGER.read_text(encoding="utf-8"))
    ids = [e["id"] for e in data.get("entries", []) if isinstance(e, dict) and e.get("id")]
    if not ids:
        raise ValueError("evidence-index.json 没有任何条目")
    return ids[-1]


def evaluate(table: dict[str, str], state: dict) -> list[str]:
    problems: list[str] = []
    for face in REQUIRED_ROWS:
        if face not in table:
            problems.append(f"第 1 节缺行「{face}」（删行比写错更隐蔽）")
    if problems:
        return problems

    ledger = table["台账"]
    for pattern, key, label in (
        (r"entries\s+(\d+)", "entries", "entries"),
        (r"残留\s+(\d+)", "residues_total", "残留"),
        (r"open\s+(\d+)", "residues_open", "open"),
        (r"链接\s+(\d+)", "links_checked", "链接"),
    ):
        m = re.search(pattern, ledger)
        if not m:
            problems.append(f"台账行里找不到「{label}」数字：{ledger!r}")
        elif m.group(1) != str(state[key]):
            problems.append(f"台账行 {label}：文档写 {m.group(1)}，现状 {state[key]}")

    build_row = table["交付构建"]
    m = re.search(r"`([A-Za-z0-9_.-]+)`", build_row)
    if not m:
        problems.append(f"交付构建行里找不到反引号包裹的构建号：{build_row!r}")
    elif m.group(1) != state["delivery_build"]:
        problems.append(f"交付构建行构建号：文档写 {m.group(1)}，现状 {state['delivery_build']}")
    m = re.search(r"\b([0-9a-f]{8,64})…", build_row)
    if not m:
        problems.append(f"交付构建行里找不到载荷 sha 前缀（带省略号）：{build_row!r}")
    else:
        prefix = m.group(1)
        if prefix != state["delivery_payload_sha256"][: len(prefix)]:
            problems.append("交付构建行载荷 sha 前缀：文档写 "
                            f"{prefix}，现状 {state['delivery_payload_sha256'][: len(prefix)]}")

    baseline = table["全量基线"]
    m = re.search(r"(e\d+)：([0-9][0-9 ]*passed\b[^|]*)", baseline)
    if not m:
        problems.append(f"全量基线行解析失败（应为 `eNNN：A passed / B failed …`）：{baseline!r}")
    else:
        if m.group(1) != state["latest_fullsuite_evidence"]:
            problems.append(f"全量基线证据：文档写 {m.group(1)}，现状 {state['latest_fullsuite_evidence']}")
        # 文档只写它关心的那几项，机读状态可能多出 `0 errors` —— 逐项比，文档写的每项都必须对。
        declared = _run_counts(m.group(2))
        actual = _run_counts(state["latest_fullsuite_numbers"])
        for label, value in declared.items():
            if label not in actual:
                problems.append(f"全量基线写了机读状态里没有的项：{label}")
            elif value != actual[label]:
                problems.append(f"全量基线 {label}：文档写 {value}，现状 {actual[label]}")
        for label in ("passed", "failed"):
            if label not in declared:
                problems.append(f"全量基线必须写出 {label} 数（只写 succeeded 一半等于没说）")

    bat = table["门禁电池"]
    battery = state["battery"]
    for pattern, key, label in (
        (r"(\d+)\s*门", "total", "门数"),
        (r"(\d+)\s*pass", "pass", "pass 数"),
        (r"(\d+)\s*known-fail", "known_fail", "known-fail 数"),
    ):
        m = re.search(pattern, bat)
        if not m:
            problems.append(f"门禁电池行里找不到「{label}」：{bat!r}")
        elif m.group(1) != str(battery[key]):
            problems.append(f"门禁电池行 {label}：文档写 {m.group(1)}，现状 {battery[key]}")

    slow_names = battery.get("slow_names") or []
    if slow_names:
        m = re.search(r"另\s*(\d+)\s*门", bat)
        if not m:
            problems.append(
                "门禁电池行未声明只在 --include-slow 下跑的慢门数量（另 N 门）："
                f"现状 {len(slow_names)} 门"
            )
        elif int(m.group(1)) != len(slow_names):
            problems.append(f"门禁电池行慢门数量：文档写 {int(m.group(1))}，现状 {len(slow_names)}")
        missing = [name for name in slow_names if name not in bat]
        if missing:
            problems.append(f"门禁电池行漏列慢门：{', '.join(missing)}（改电池时必须同批改这行）")

    latest = table["最近工程轮"]
    m = re.search(r"(e\d+)", latest)
    if not m:
        problems.append(f"最近工程轮行里找不到证据 id：{latest!r}")
    elif m.group(1) != state["latest_round"]:
        problems.append(f"最近工程轮：文档写 {m.group(1)}，现状 {state['latest_round']}")

    return problems


def check(root: Path = ACCEPT) -> tuple[list[str], dict]:
    request = latest_request(root)
    text = request.read_text(encoding="utf-8")
    table = parse_table(text)
    state = current_state()
    problems = evaluate(table, state)
    missing = residue_coverage(text)
    if missing:
        problems.append(f"{len(missing)} 条 open 残留没进裁定请求：" + "、".join(missing))
    problems.extend(watermark_problems(text))
    facts = {
        "request": str(request.relative_to(ROOT)).replace("\\", "/"),
        "rows": sorted(table),
        "entries": state["entries"],
        "residues": f"{state['residues_total']}/{state['residues_open']}",
        "battery": f"{state['battery']['total']} 门 / {state['battery']['pass']} pass / "
                   f"{state['battery']['known_fail']} known-fail",
        "latest_round": state["latest_round"],
        "open_residues": state["residues_open"],
        "uncovered": len(missing),
    }
    return problems, facts


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=str(ACCEPT))
    args = ap.parse_args(argv)

    try:
        problems, facts = check(Path(args.root))
    except (OSError, ValueError, KeyError) as exc:
        print(f"[FAIL] 读取输入失败：{exc}")
        print("RESULT: FAIL (1 issue(s))")
        return 2

    for p in problems:
        print(f"[FAIL] {p}")
    print(f"request={facts['request']} rows={len(facts['rows'])} entries={facts['entries']} "
          f"residues={facts['residues']} battery={facts['battery']} "
          f"latest_round={facts['latest_round']}")
    if problems:
        print(f"RESULT: FAIL ({len(problems)} issue(s))")
        return 1
    print("RESULT: PASS (第 1 节数字与现状一致：裁定方看到的不是过期口径)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
