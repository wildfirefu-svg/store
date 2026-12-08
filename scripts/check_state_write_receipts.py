"""状态写入收据链的自检（e456，按 e458 裁定加固）。

`scripts/check_doc_state_claims.py --write` 每次改写 `final-acceptance-readiness.md` 的机器状态块，
都会在 `state-write-receipts/<uuid>/` 下留 `prepared.json`、`written.json` 与 `before.bin`，
状态写着 `WRITTEN_PENDING_SHA_REGISTRATION_AND_VERIFICATION`——「已写，待登记与核验」。

第一版（e456）只把这些收据读了一遍，独立复核（e458）指出它证明不了闭环：

| 漏洞 | 本条门的处理 |
| --- | --- |
| 历史缺项按序号放行：删掉 `release-manifest.json` 也 PASS | 历史例外只能凭**具名 UUID** 授予，且只允许缺 `evidence-index-watermark.json`；其余五个输入始终必需 |
| 只比对 `written`：改写 `prepared.sources`、把 `prepared.final_acceptance` 置 true 仍 PASS | 两份都必须是对象，`final_acceptance` 两份都严格 `false`，`sources` 与 `before/after` 两阶段互相一致 |
| 不读归档原像：`before.bin` 与声明哈希不符仍 PASS | 真读 `before.bin` 字节核对 `before_sha256`；`candidate.bin` 已被写入器原子移走，缺失属正常流程，存在则核对 |
| 后继佐证取全体 `before` 的并集：自身、更早、无关空写都能当旁证 | 只有**另一份结构有效的收据**且其 `before` 恰等于本条 `after`（衔接）才算后继佐证 |
| 台账读全局 ACC：`--root` 夹具里明明登记了仍判孤儿 | 台账必须读**同一个 root** 的 `evidence-index.json`；旧式 `sha256` 映射只在独占单键时把修订归属该路径 |
| 空目录/合法 JSON 错类型会抛异常或取缺失字段 | 统一结构化 FAIL，不抛栈 |

判定分五个桶，分别报告：**台账已登记** / **后继原像佐证** / **现盘匹配** / **已被覆盖（具名例外）** / **无法落地**（FAIL）。
e694 起「已被覆盖」只按具名 UUID 授予：该次写入确实发生过、字节确实被后续改写取代，收据原样保留，
不补写、不改写；白名单常量 `SUPERSEDED_WRITES` 逐条写明原因。
`prepared` 已写而缺 `written` 的中断现场单列 `interrupted` 待核，不得补写成功收据，也不算通过。

边界：本门核「写了什么、有没有被看见」，不判断写进去的数字对不对（那是
`check_doc_state_claims.py`），也不判断交付是否可接受。
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACC_REL = "docs/acceptance/software-delivery/r13-2026-10-22"
READINESS_REL = f"{ACC_REL}/final-acceptance-readiness.md"

REQUIRED_SOURCES = (
    "evidence-index.json",
    "evidence-index-watermark.json",
    "residue-registry.json",
    "release-manifest.json",
    "adjudication-index.md",
    "fullsuite-baseline.json",
)
# 历史事实：watermark 成为输入之前的那 25 份收据没有它。例外只按具名 UUID 授予——
# 目录序号或 mtime 都不能算凭据，否则删掉任一输入再排到前面就成了「历史」。
LEGACY_MISSING_WATERMARK = frozenset({
    "0a38c14e9f544452b7b4e35f06c242a7",
    "754baa130561400b918abe30c066ca15",
    "4d801736528544118064f01eeae2c102",
    "bbf1842afbb649eeaf5af702178671be",
    "a11b34727cc24b1c82c446a1efae0687",
    "00635e089f3643d7a2b39753d2dc2460",
    "f093d3e00c9d4654b4119d8fae896809",
    "6d7eae47ff8f431e90cf0cbebbfd6fc6",
    "ad54e233be1f4ee0a1ca12d2ced192c7",
    "2988ab1f2fa14b5599baa78ba0d0458d",
    "c7dbb1b23e584936908f8e1516c5fca5",
    "088b777683f8498f8c5df7a7b31cc108",
    "bec8f136e7f847e18317c62808c3237c",
    "a598c36e17f742bda304ad67a957b76a",
    "fc2b9d6a57394a619255a7ff29d57117",
    "9dc04cc35f3a4b2ab157e2ffcbae1579",
    "5015092ca5d2443fbebb8269854b69fa",
    "7e1f82dc408445be94e7df7500334b6e",
    "219647b880a341d48f732694a0d464da",
    "66d80148a6664ec7978499fdce271c95",
    "da65fbf0ff014d508ddd15a0298cae3a",
    "3a491fe428da4600839cf9ab4df4a282",
    "0bf3e7ca493f48ffbead40a4bbd71868",
    "7ad889fbd3684931acae2ca5e344c89f",
    "94074ac4aa0a42c2aabd23c878b3b3dd",
})
# e694：19:56 的 e693 状态块写入（r134 口径）留下 after=fbe64735…/38692 B，随后 e694
# 收口时按现盘把同一文件切到 r135 口径（21:0x 手工改、21:1x 由 --write 重写），
# 中间态字节被覆盖且从未登记进台账，任何后继收据都无法衔接它。收据原样保留、不补写；
# 这里按具名 UUID 记为「已被后续改写覆盖」，与上面的历史缺口例外同一模式。
SUPERSEDED_WRITES = {
    "1d33424ca9ec44ea94649b011f9f2317": "e693 --write 的中间态（after=fbe64735…）被 e694 的 r135 切换覆盖，字节不可复得",
}

PREPARED_STATUS = "PREPARED"
WRITTEN_STATUS = "WRITTEN_PENDING_SHA_REGISTRATION_AND_VERIFICATION"
SHA_RE = re.compile(r"[0-9a-f]{64}")


def _normalize(path: object) -> str:
    return str(path).replace("\\", "/")


def _load_object(path: Path) -> dict:
    """读成对象；缺失、非法 JSON、顶层非对象都变成可读的 ValueError。"""
    if not path.exists():
        raise ValueError(f"缺少 {path.name}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path.name} 不是合法 JSON（{exc}）") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{path.name} 顶层不是对象（实为 {type(data).__name__}）")
    return data


def _index(root: Path) -> dict:
    return _load_object(root / ACC_REL / "evidence-index.json")


def registered_hashes(root: Path, entry_path: str) -> set[str]:
    """台账里某路径登记过的所有哈希（当前值 + 该路径的修订 + 独占映射的修订）。

    关键约束（e458）：台账必须来自**同一个 root**；旧式 `sha256` 映射只有在
    「映射里恰好只有这一个路径」时，其修订才能归属该路径——否则别的文件的
    历史 SHA 会顺带承接 readiness。
    """
    found: set[str] = set()
    for entry in _index(root).get("entries") or []:
        if not isinstance(entry, dict):
            continue
        for artifact in entry.get("artifacts") or []:
            if not isinstance(artifact, dict):
                continue
            if _normalize(artifact.get("path")) != entry_path:
                continue
            found.add(artifact.get("sha256"))
            for revision in artifact.get("revisions") or []:
                if isinstance(revision, dict):
                    found.add(revision.get("sha256_previous"))
                    found.add(revision.get("sha256_current"))
        mapping = entry.get("sha256")
        if isinstance(mapping, dict):
            keys = [key for key in mapping if _normalize(key) == entry_path]
            if len(keys) == 1:
                found.add(mapping[keys[0]])
                if len(mapping) == 1:
                    for revision in entry.get("sha256_revisions") or []:
                        if isinstance(revision, dict):
                            found.add(revision.get("sha256_previous"))
                            found.add(revision.get("sha256_current"))
    return {value for value in found if isinstance(value, str) and SHA_RE.fullmatch(value)}


def _sources_of(payload: dict, name: str, problems: list[str]) -> dict:
    sources = payload.get("sources")
    if not isinstance(sources, dict) or not sources:
        problems.append(f"{name}: 缺少 sources 输入快照（应为对象）")
        return {}
    for key, value in sources.items():
        if not isinstance(value, str) or not SHA_RE.fullmatch(value):
            problems.append(f"{name}: sources[{key}] 不是 64 位十六进制")
    return sources


def _read_receipt(folder: Path) -> tuple[dict | None, list[str], bool]:
    """读一份收据。返回 (记录 | None, 问题, 是否中断现场)。"""
    name = folder.name
    prepared_path, written_path = folder / "prepared.json", folder / "written.json"
    problems: list[str] = []
    if not prepared_path.exists() and not written_path.exists():
        return None, [f"{name}: 收据目录里既没有 prepared.json 也没有 written.json"], False
    if prepared_path.exists() and not written_path.exists():
        return None, [], True
    if written_path.exists() and not prepared_path.exists():
        return None, [f"{name}: 只有 written.json、没有 prepared.json（无法核对两阶段一致）"], False
    try:
        prepared = _load_object(prepared_path)
        written = _load_object(written_path)
    except ValueError as exc:
        return None, [f"{name}: {exc}"], False

    if prepared.get("status") != PREPARED_STATUS:
        problems.append(f"{name}: prepared 状态应为 {PREPARED_STATUS}，实为 {prepared.get('status')!r}")
    if written.get("status") != WRITTEN_STATUS:
        problems.append(f"{name}: written 状态应为 {WRITTEN_STATUS}，实为 {written.get('status')!r}")
    before, after = prepared.get("before_sha256"), prepared.get("after_sha256")
    for label, value in (("before_sha256", before), ("after_sha256", after)):
        if not isinstance(value, str) or not SHA_RE.fullmatch(value):
            problems.append(f"{name}: {label} 不是 64 位十六进制")
    if written.get("before_sha256") != before or written.get("after_sha256") != after:
        problems.append(f"{name}: written 与 prepared 记录的 before/after 不一致")
    for stage, payload in (("prepared", prepared), ("written", written)):
        if payload.get("final_acceptance") is not False:
            problems.append(f"{name}: {stage}.final_acceptance 必须严格为 false（收据不得自称最终验收）")

    prepared_sources = _sources_of(prepared, f"{name}/prepared", problems)
    written_sources = _sources_of(written, f"{name}/written", problems)
    if prepared_sources and written_sources and prepared_sources != written_sources:
        problems.append(f"{name}: prepared 与 written 的 sources 快照不一致（两阶段不是同一次写入）")
    sources = written_sources or prepared_sources
    if name in LEGACY_MISSING_WATERMARK:
        absent = [key for key in REQUIRED_SOURCES if key != "evidence-index-watermark.json" and key not in sources]
    else:
        absent = [key for key in REQUIRED_SOURCES if key not in sources]
    if absent:
        problems.append(f"{name}: 输入快照缺 {'、'.join(sorted(absent))}"
                        + ("（历史例外只允许具名 UUID 缺 evidence-index-watermark.json）"
                           if name not in LEGACY_MISSING_WATERMARK else ""))

    archive = folder / "before.bin"
    if not archive.exists():
        problems.append(f"{name}: 缺少归档原像 before.bin（无法核对写入前内容）")
    else:
        actual = hashlib.sha256(archive.read_bytes()).hexdigest()
        if isinstance(before, str) and actual != before:
            problems.append(f"{name}: before.bin 字节与声明 before_sha256 不符"
                            f"（实为 {actual[:12]}…）")
    candidate = folder / "candidate.bin"
    if candidate.exists():
        actual = hashlib.sha256(candidate.read_bytes()).hexdigest()
        if isinstance(after, str) and actual != after:
            problems.append(f"{name}: 遗留的 candidate.bin 与声明 after_sha256 不符")

    record = {"name": name, "before": before, "after": after,
              "noop": isinstance(before, str) and before == after}
    return record, problems, False


def check(root: Path) -> tuple[list[str], dict]:
    acc = root / ACC_REL
    readiness = root / READINESS_REL
    receipt_root = acc / "state-write-receipts"
    dirs = sorted((p for p in receipt_root.iterdir() if p.is_dir()),
                  key=lambda p: (p.stat().st_mtime, p.name)) if receipt_root.is_dir() else []
    if not dirs:
        return ["没有找到任何状态写入收据（state-write-receipts/ 为空或缺失）"], {"receipts": 0}, []

    problems: list[str] = []
    records: list[dict] = []
    interrupted: list[str] = []
    for folder in dirs:
        record, folder_problems, pending = _read_receipt(folder)
        problems.extend(folder_problems)
        if pending:
            interrupted.append(folder.name)
        if record is not None and not folder_problems:
            records.append(record)

    current = hashlib.sha256(readiness.read_bytes()).hexdigest() if readiness.exists() else ""
    registered: set[str] = set()
    if not readiness.exists():
        problems.append(f"缺少 {READINESS_REL}")
    else:
        try:
            registered = registered_hashes(root, READINESS_REL)
        except ValueError as exc:
            problems.append(f"台账不可读：{exc}")

    after_values = [record["after"] for record in records if isinstance(record["after"], str)]
    buckets = {"registered": 0, "successor": 0, "disk": 0, "superseded": 0, "unlanded": []}
    for record in records:
        after = record["after"]
        if not isinstance(after, str) or not SHA_RE.fullmatch(after):
            continue
        if after in registered:
            buckets["registered"] += 1
            continue
        if after == current:
            buckets["disk"] += 1
            continue
        # 后继佐证：只有另一份结构有效的收据，其 before 恰等于本条 after（衔接），才算。
        if any(other is not record and other["before"] == after for other in records):
            buckets["successor"] += 1
            continue
        if record["name"] in SUPERSEDED_WRITES:
            buckets["superseded"] += 1
            continue
        buckets["unlanded"].append(after)
    if buckets["unlanded"]:
        problems.append(
            f"{len(buckets['unlanded'])} 份收据写入的哈希无法落地（不在台账、不是现行文件、"
            f"也没有衔接的后继收据）：{', '.join(sorted(buckets['unlanded'])[:4])}")

    latest_matches_disk = bool(after_values and after_values[-1] == current)
    if after_values and not latest_matches_disk:
        problems.append("最后一份收据的 after_sha256 ≠ 磁盘上 final-acceptance-readiness.md 的当前哈希"
                        "（当前文件不是任何被记录过的写入产生的）")

    missing_watermark = sorted(record["name"] for record in records
                               if record["name"] in LEGACY_MISSING_WATERMARK) if records else []
    info = {
        "receipts": len(dirs),
        "noop": sum(1 for record in records if record["noop"]),
        "legacy_without_watermark": len(missing_watermark),
        "interrupted": len(interrupted),
        "registered": buckets["registered"],
        "successor": buckets["successor"],
        "disk": buckets["disk"],
        "superseded": buckets["superseded"],
        "unlanded": len(buckets["unlanded"]),
        "latest_matches_disk": latest_matches_disk,
    }
    return problems, info, interrupted


def main(argv: list[str]) -> int:
    root = Path(argv[argv.index("--root") + 1]) if "--root" in argv else ROOT
    problems, info, interrupted = check(root)
    print(f"receipts={info['receipts']} noop={info.get('noop', 0)} "
          f"legacy_without_watermark={info.get('legacy_without_watermark', 0)} "
          f"interrupted={info.get('interrupted', 0)}")
    print(f"landing: registered={info.get('registered', 0)} successor={info.get('successor', 0)} "
          f"disk={info.get('disk', 0)} superseded={info.get('superseded', 0)} "
          f"unlanded={info.get('unlanded', 0)} "
          f"latest_matches_disk={info.get('latest_matches_disk', False)}")
    for name in interrupted:
        print(f"[PENDING] {name}: prepared 已写而缺 written，待核（不得补写成功收据）")
    for problem in problems:
        print(f"[FAIL] {problem}")
    verdict = "PASS" if not problems else "FAIL"
    print(f"RESULT: {verdict} ({len(problems)} issue(s))")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
