"""核验最终交付包清单（goal §11 对表）的结构与断言可解析性。

只做机械检查：11 行提交物 + 5 行完成判据齐全、状态词合法、`已有` 必带存在的路径、
`部分`/`缺失` 必写缺口、正文点名的仓库路径真实存在、`evidence/eNNN` 确在台账内，
并要求身份行同时给出已发布与候选两个完整 SHA-256（候选 = 当前 `dist/XuanJiZi` 载荷）。

用法：
    .venv/Scripts/python.exe -X utf8 scripts/check_delivery_checklist.py [--json-out F]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22/delivery-package-checklist.md"
LEDGER = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22/evidence-index.json"
REGISTRY = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22/residue-registry.json"
MANIFEST = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22/release-manifest.json"
CANDIDATE_EXE = ROOT / "dist/XuanJiZi/XuanJiZi.exe"
PACK = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22/r-p11-clean-windows-operation-pack-20261027.md"

STATUSES = {"已有", "部分", "缺失"}
SHA_RE = re.compile(r"\b[0-9a-f]{64}\b")
EVID_RE = re.compile(r"evidence/(e\d+[a-z]?)")
#: 清单里手写的台账现状（条目数 / 最近条目 / 残留总数与 open 数 / 对表轮次）。
STATE_EVID_RE = re.compile(r"`evidence-index\.json`（(\d+) 条，e(\d+)）")
STATE_RESIDUE_RE = re.compile(r"`residue-registry\.json`（(\d+) 条 / open (\d+)")
STATE_ROUND_RE = re.compile(r"最近对表 \d{4}-\d{2}-\d{2}（Round \d+，e(\d+)）")
PATH_RE = re.compile(r"`([^`\n]+)`")
#: 干净 Windows 操作包「传输物」表里的一行：安装器路径 + 该行声明的 SHA-256。
PACK_ROW_RE = re.compile(r"`(dist/installer/[^`\s]+\.exe)`\s*\|([^\n]*?)\b([0-9a-f]{64})\b")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_state(ledger: Path, registry: Path) -> tuple[dict, list[str]]:
    """读出清单会被比对的三组现状：条目数、最近条目、残留总数与 open 数。"""
    problems: list[str] = []
    state: dict = {}
    try:
        data = json.loads(ledger.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return state, [f"台账读不出来：{exc}"]
    entries = data.get("entries")
    if not isinstance(entries, list) or not entries:
        return state, ["台账 entries 不是非空列表"]
    ids = [row["id"] for row in entries if isinstance(row, dict) and isinstance(row.get("id"), str)]
    if not ids:
        return state, ["台账里没有可用条目 id"]
    state["entries_count"] = len(entries)
    state["latest_entry"] = max(ids, key=lambda i: int(re.sub(r"\D", "", i) or 0))
    try:
        reg = json.loads(registry.read_text(encoding="utf-8"))
        items = reg.get("items")
    except (OSError, json.JSONDecodeError) as exc:
        return state, problems + [f"残留登记读不出来：{exc}"]
    if not isinstance(items, list):
        return state, problems + ["残留登记 items 不是列表"]
    state["residues_total"] = len(items)
    state["residues_open"] = sum(1 for i in items if isinstance(i, dict) and i.get("status") == "open")
    return state, problems


def _load_ids(ledger: Path) -> tuple[set[str], list[str]]:
    problems: list[str] = []
    try:
        data = json.loads(ledger.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return set(), [f"台账读不出来：{exc}"]
    entries = data.get("entries")
    if not isinstance(entries, list) or not entries:
        return set(), ["台账 entries 不是非空列表"]
    ids: set[str] = set()
    for row in entries:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            problems.append("台账里有缺 id 的行")
            continue
        ids.add(row["id"])
    return ids, problems


def _pack_problems(root: Path, pack: Path) -> tuple[list[str], dict]:
    """核对干净 Windows 操作包声明的安装器：文件存在、哈希与声明一致、与随附 manifest 一致。"""
    problems: list[str] = []
    facts: dict = {}
    try:
        text = pack.read_text(encoding="utf-8")
    except OSError as exc:
        return [f"干净 Windows 操作包读不出来：{exc}"], facts
    marker = "## 9. 修订 v4"
    start = text.find(marker)
    if start == -1:
        return [f"操作包缺少当前有效的传输物表小节（应含 `{marker}`）"], facts
    rows = PACK_ROW_RE.findall(text[start:])
    facts["pack_installers"] = len(rows)
    if len(rows) < 2:
        problems.append(f"操作包只声明了 {len(rows)} 个安装器，至少要有标准与免注册两个")
        return problems, facts
    seen: dict[str, str] = {}
    for rel, _cells, declared in rows:
        seen[rel] = declared
    for rel, declared in seen.items():
        target = root / rel
        if not target.is_file():
            problems.append(f"操作包点名的安装器不存在：{rel}")
            continue
        actual = _sha256(target)
        if actual != declared:
            problems.append(f"操作包写的安装器 SHA-256 与实际不符：{rel}")
        sidecars = sorted((root / "dist/installer").glob("manifest-*.json"))
        matched = False
        for sidecar in sidecars:
            try:
                man = json.loads(sidecar.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if man.get("setup") != rel:
                continue
            matched = True
            if man.get("setup_sha256") != declared:
                problems.append(f"{sidecar.name} 的 setup_sha256 与操作包声明不一致：{rel}")
            if man.get("setup_bytes") != target.stat().st_size:
                problems.append(f"{sidecar.name} 的 setup_bytes 与磁盘不符：{rel}")
        if not matched:
            problems.append(f"找不到与安装器对应的 manifest-*.json：{rel}")
    return problems, facts


def _table_rows(text: str, heading: str) -> list[list[str]]:
    """取某个 `## ` 小节下的表格数据行（跳过表头与分隔行）。"""
    start = text.find(heading)
    if start == -1:
        return []
    nxt = text.find("\n## ", start + len(heading))
    block = text[start:] if nxt == -1 else text[start:nxt]
    rows: list[list[str]] = []
    for line in block.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        cells = [c.replace("**", "").strip() for c in cells]
        if not cells or set("".join(cells)) <= set("-: "):
            continue
        if cells[0] in {"#", ""}:
            continue
        rows.append(cells)
    return rows


def _looks_like_path(token: str) -> bool:
    return "/" in token or token.endswith((".md", ".json", ".py", ".exe", ".txt", ".iss", ".spec"))


def check(root: Path = ROOT, doc: Path | None = None, ledger: Path | None = None,
          manifest: Path | None = None, candidate_exe: Path | None = None,
          registry: Path | None = None, pack: Path | None = None) -> tuple[list[str], dict]:
    doc = doc or (root / DOC.relative_to(ROOT))
    ledger = ledger or (root / LEDGER.relative_to(ROOT))
    manifest = manifest or (root / MANIFEST.relative_to(ROOT))
    candidate_exe = candidate_exe or (root / CANDIDATE_EXE.relative_to(ROOT))
    registry = registry or (root / REGISTRY.relative_to(ROOT))
    pack = pack or (root / PACK.relative_to(ROOT))

    problems: list[str] = []
    facts: dict = {}
    try:
        text = doc.read_text(encoding="utf-8")
    except OSError as exc:
        return [f"清单读不出来：{exc}"], facts

    ids, id_problems = _load_ids(ledger)
    problems.extend(id_problems)

    state, state_problems = _load_state(ledger, registry)
    problems.extend(state_problems)
    facts.update(state)
    m = STATE_EVID_RE.search(text)
    if not m:
        problems.append("清单没写台账现状（应为 `evidence-index.json`（N 条，eX））")
    else:
        if int(m.group(1)) != state.get("entries_count"):
            problems.append(f"清单说台账 {m.group(1)} 条，实际 {state.get('entries_count')} 条")
        if f"e{m.group(2)}" != state.get("latest_entry"):
            problems.append(f"清单说最近条目 e{m.group(2)}，实际 {state.get('latest_entry')}")
    m = STATE_RESIDUE_RE.search(text)
    if not m:
        problems.append("清单没写残留现状（应为 `residue-registry.json`（N 条 / open M））")
    else:
        if int(m.group(1)) != state.get("residues_total"):
            problems.append(f"清单说残留 {m.group(1)} 条，实际 {state.get('residues_total')} 条")
        if int(m.group(2)) != state.get("residues_open"):
            problems.append(f"清单说 open {m.group(2)} 条，实际 open {state.get('residues_open')} 条")
    m = STATE_ROUND_RE.search(text)
    if not m:
        problems.append("清单没写最近对表轮次（应为「最近对表 YYYY-MM-DD（Round N，eX）」）")
    elif f"e{m.group(1)}" != state.get("latest_entry"):
        problems.append(f"清单对表停在 e{m.group(1)}，台账最近条目是 {state.get('latest_entry')}")

    items = _table_rows(text, "## 1. 11 项提交物")
    crit = _table_rows(text, "## 2. 5 条完成判据")
    facts["items"] = len(items)
    facts["criteria"] = len(crit)
    if len(items) != 11:
        problems.append(f"提交物行数={len(items)}，应为 11")
    if len(crit) != 5:
        problems.append(f"完成判据行数={len(crit)}，应为 5")

    numbers = [int(r[0]) for r in items if r[0].isdigit()]
    if numbers != list(range(1, len(items) + 1)):
        problems.append(f"提交物编号不连续或重复：{numbers}")

    status_counts: dict[str, int] = {}
    for row in items:
        if len(row) < 5:
            problems.append(f"行 {row[0]} 列数={len(row)}，应为 5")
            continue
        num, status, produce, gap = row[0], row[2], row[3], row[4]
        if status not in STATUSES:
            problems.append(f"行 {num} 状态={status!r} 不在 {sorted(STATUSES)}")
            continue
        status_counts[status] = status_counts.get(status, 0) + 1
        if status == "已有" and not re.search(r"`[^`]+`", produce):
            problems.append(f"行 {num} 标「已有」但产物列没有可核路径")
        if status in {"部分", "缺失"} and len(gap) < 4:
            problems.append(f"行 {num} 标「{status}」但没写缺口")
    facts["status_counts"] = status_counts
    if sum(status_counts.values()) != len(items):
        problems.append(f"状态分类合计 {sum(status_counts.values())} != 行数 {len(items)}")

    checked = missing = 0
    fallbacks = [root, doc.parent, root / "scripts", root / "docs/user"]
    for token in PATH_RE.findall(text):
        token = token.replace("**", "").strip()
        if not _looks_like_path(token) or token.startswith(("http", "{", "…")):
            continue
        candidate = token.rstrip("/")
        if any(ch in candidate for ch in "*?<>") or candidate.endswith("…"):
            continue
        if EVID_RE.fullmatch(candidate):
            continue  # 纯证据 id，由下面的台账核对负责
        checked += 1
        if any((base / candidate).exists() for base in fallbacks):
            continue
        missing += 1
        problems.append(f"点名的路径不存在：{candidate}")
    facts["paths_checked"] = checked
    facts["paths_missing"] = missing

    ev_seen = ev_bad = 0
    for eid in EVID_RE.findall(text):
        ev_seen += 1
        if ids and eid not in ids:
            ev_bad += 1
            problems.append(f"引用证据 {eid} 不在台账")
    facts["evidence_refs"] = ev_seen
    facts["evidence_unknown"] = ev_bad

    published = None
    try:
        man = json.loads(manifest.read_text(encoding="utf-8"))
        published = (man.get("bundle") or {}).get("exe_sha256")
    except (OSError, json.JSONDecodeError) as exc:
        problems.append(f"release-manifest 读不出来：{exc}")
    candidate = None
    if candidate_exe.exists():
        candidate = _sha256(candidate_exe)
    else:
        problems.append(f"候选载荷不存在：{candidate_exe}")

    pack_problems, pack_facts = _pack_problems(root, pack)
    problems.extend(pack_problems)
    facts.update(pack_facts)

    shas = set(SHA_RE.findall(text))
    facts["published_sha"] = published
    facts["candidate_sha"] = candidate
    if published and published not in shas:
        problems.append("清单没有写出已发布载荷的完整 SHA-256")
    if candidate and candidate not in shas:
        problems.append("清单没有写出当前候选载荷的完整 SHA-256")

    return problems, facts


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="核验最终交付包清单结构与断言")
    ap.add_argument("--json-out", type=Path)
    ap.add_argument("--root", type=Path, default=ROOT)
    args = ap.parse_args(argv)

    problems, facts = check(root=args.root)
    for key in ("items", "criteria", "paths_checked", "paths_missing", "evidence_refs",
                "evidence_unknown", "pack_installers"):
        print(f"{key}={facts.get(key)}")
    print(f"status_counts={facts.get('status_counts')}")
    for p in problems:
        print(f"[FAIL] {p}")
    verdict = "PASS" if not problems else f"FAIL ({len(problems)} issue(s))"
    print(f"RESULT: {verdict}")
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(
            json.dumps({"ok": not problems, "problems": problems, "facts": facts},
                       ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
