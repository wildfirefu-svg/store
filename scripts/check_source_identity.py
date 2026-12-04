"""交付源码身份门：`source-identity.json` 必须与当前产品源码逐字节一致。

存在理由（e463）：goal §11 判据 4 要求「证据绑定同一最终交付版本」。此前源码侧没有锚点——
`release-manifest.json` 只记 HEAD/分支/dirty/文件名单，工作树 dirty 时无法回答「这份证据对应哪份源码」。
`claude_api.py`、`bazi_calculator.py`、`data_store.py`、`archive_contract.py`、`report_to_pdf.py`、
`analysis_conditions.py` 在 453 条台账里更是从未登记过字节身份。

判据：
1. 记录里的文件集必须等于当前 git 跟踪的产品文件集（新增文件未录 = FAIL；记录里有、磁盘没有 = FAIL）。
2. 每个文件的 sha256 与字节数必须等于磁盘现状（源码一改就 FAIL，逼在同一轮重录并留证）。
3. `identity_sha256` 必须等于按记录重算的合并身份（防止手改单条记录后合并值不同步）。
4. `file_count` 必须等于实际条目数。

这是有意的「烦人」：产品源码一动，电池就红，直到有人显式重录身份并在台账里留下这一轮的条目。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from record_source_identity import (  # noqa: E402
    ACC_REL,
    RECORD,
    build_record,
    combined_identity,
    product_files,
)

ROOT = Path(__file__).resolve().parents[1]


def evaluate(root: Path, record_path: Path | None = None) -> list[str]:
    path = record_path or (root / ACC_REL / RECORD)
    if not path.is_file():
        return [f"缺少源码身份记录：{path}（先跑 scripts/record_source_identity.py --apply）"]
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"源码身份记录不是合法 JSON：{exc}"]

    recorded = record.get("files")
    if not isinstance(recorded, dict) or not recorded:
        return ["源码身份记录缺少 files 映射"]

    issues: list[str] = []
    current = build_record(root)
    tracked = set(product_files(root))

    for rel in sorted(tracked - set(recorded)):
        issues.append(f"产品源码新增但身份未录：{rel}")
    for rel in sorted(set(recorded) - tracked):
        issues.append(f"身份记录里的文件已不在跟踪集：{rel}")
    for rel in sorted(set(recorded) & tracked):
        meta = recorded[rel]
        if not isinstance(meta, dict) or "sha256" not in meta:
            issues.append(f"{rel}: 记录条目缺 sha256")
            continue
        if meta["sha256"] != current["files"][rel]["sha256"]:
            issues.append(
                f"{rel}: 源码已变（现 {current['files'][rel]['sha256'][:12]}…，录 {str(meta['sha256'])[:12]}…）"
            )
        elif meta.get("bytes") != current["files"][rel]["bytes"]:
            issues.append(f"{rel}: 字节数不符（现 {current['files'][rel]['bytes']}，录 {meta.get('bytes')}）")

    expected_identity = combined_identity(
        {rel: current["files"][rel] for rel in sorted(set(recorded) & tracked)}
    )
    if record.get("identity_sha256") != expected_identity:
        issues.append(
            f"identity_sha256 与记录重算不符（现 {expected_identity[:16]}…，"
            f"录 {str(record.get('identity_sha256'))[:16]}…）"
        )
    if record.get("file_count") != len(recorded):
        issues.append(f"file_count 声明 {record.get('file_count')}，实际 {len(recorded)} 条")

    return issues


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--record", type=Path, default=None)
    args = ap.parse_args()

    issues = evaluate(args.root, args.record)
    for issue in issues:
        print(f"[FAIL] {issue}")
    record_path = args.record or (args.root / ACC_REL / RECORD)
    if record_path.is_file():
        record = json.loads(record_path.read_text(encoding="utf-8"))
        print(f"files={record.get('file_count')} identity_sha256={str(record.get('identity_sha256'))[:16]}…")
    verdict = "FAIL" if issues else "PASS"
    print(f"RESULT: {verdict} ({len(issues)} issue(s))")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
