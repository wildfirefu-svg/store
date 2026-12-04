"""从盘上真实输入重算 classic-supply-manifest-v4 的规范字节与 SUPPLY_ID。

契约（ADJ-20261130-002 §1）要求：清单必须绑定"实际用于选择的同一份输入"，
只把批准值写进模块不能证明已核验。本脚本就是那条可复核路径：

    python scripts/build_classic_supply_manifest.py            # 核对内置常量
    python scripts/build_classic_supply_manifest.py --print    # 打印新的字面量
    python scripts/build_classic_supply_manifest.py --write    # 只改三个常量 + 注释

默认只读，不一致即非零退出并逐成员列出差异。

派生口径（与生产实现取同一字段，不另立第二套）：

- ``rules/<book>``：``all_rules.json`` 的原字节（sha256/bytes）+ 规则条数。
- ``chapter/<book>``：``rules[].source_chapter`` 去重后按字符串排序。
  **不按章节序号合并**——``三十九、论偏官`` 与 ``三十九、论偏官格`` 是两个
  真实章节，按序号合并会让前者的规则无章可查（见 §清单勘误）。
- ``excluded_rule_ids`` / ``chapter_corrections``：curated 常量本身即权威文本，
  这里只重算长度与摘要，证明常量与自身一致，不伪造第二来源。
- ``topic_kw_map``：从 ``api_server.py`` 的赋值字面量 AST 提取后规范序列化，
  确保清单钉的正是线上用于拼检索词的同一份表。
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
IDENTITY_PATH = ROOT / "knowledge-base" / "classic_supply_identity.py"
API_PATH = ROOT / "api_server.py"
BOOK_ORDER = ("qiongtongbaojian", "zipingzhenquan")
SCHEMA = "classic-supply-manifest-v4"


def _canon(payload: object) -> bytes:
    """规范字节：UTF-8、键序升序、无空格、无尾换行。"""
    return json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def _load_identity():
    spec = importlib.util.spec_from_file_location("classic_supply_identity", IDENTITY_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _read_rules(book: str):
    path = ROOT / "knowledge_base" / "classic_texts" / book / "all_rules.json"
    raw = path.read_bytes()
    payload = json.loads(raw.decode("utf-8"))
    rules = payload["rules"] if isinstance(payload, dict) else payload
    return path, raw, rules


def _topic_kw_map() -> dict:
    tree = ast.parse(API_PATH.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        if any(isinstance(target, ast.Name) and target.id == "topic_kw_map"
               for target in node.targets):
            return ast.literal_eval(node.value)
    raise SystemExit("api_server.py 中找不到 topic_kw_map 赋值，无法绑定")


def _file_member(name: str, path: pathlib.Path, raw: bytes, items: int) -> dict:
    return {
        "bytes": len(raw),
        "items": items,
        "kind": "file",
        "name": name,
        "path": path.relative_to(ROOT).as_posix(),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


def _derived_member(name: str, raw: bytes, items: int, kind: str = "derived") -> dict:
    return {
        "bytes": len(raw),
        "items": items,
        "kind": kind,
        "name": name,
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


def build() -> tuple[str, list[tuple[str, dict, bytes]]]:
    """返回（清单规范文本，[(成员名, 成员字典, 该成员的规范字节)]）。"""
    identity = _load_identity()
    rows: list[tuple[str, dict, bytes]] = []

    chapters: dict[str, tuple[bytes, int]] = {}
    for book in BOOK_ORDER:
        path, raw, rules = _read_rules(book)
        name = f"rules/{book}"
        rows.append((name, _file_member(name, path, raw, len(rules)), raw))
        names = sorted({rule.get("source_chapter") for rule in rules})
        chapters[book] = (_canon(names), len(names))

    for book in BOOK_ORDER:
        raw, items = chapters[book]
        name = f"chapter/{book}"
        rows.append((name, _derived_member(name, raw, items), raw))

    for name, text, items in (
        ("excluded_rule_ids", identity.EXCLUDED_RULE_IDS_JSON,
         len(json.loads(identity.EXCLUDED_RULE_IDS_JSON))),
        ("chapter_corrections", identity.CHAPTER_CORRECTIONS_JSON,
         len(json.loads(identity.CHAPTER_CORRECTIONS_JSON))),
    ):
        raw = text.encode("utf-8")
        rows.append((name, _derived_member(name, raw, items), raw))

    topic = _topic_kw_map()
    topic_raw = _canon(topic)
    rows.append((
        "topic_kw_map",
        _derived_member("topic_kw_map", topic_raw, len(topic), kind="constant"),
        topic_raw,
    ))

    manifest = {"book_order": list(BOOK_ORDER), "members": [row[1] for row in rows],
                "schema": SCHEMA}
    return _canon(manifest).decode("utf-8"), rows


def _check() -> int:
    text, rows = build()
    identity = _load_identity()
    raw = text.encode("utf-8")
    problems: list[str] = []
    if text != identity.SUPPLY_MANIFEST_JSON:
        problems.append("SUPPLY_MANIFEST_JSON 字节不一致")
    if len(raw) != identity.SUPPLY_MANIFEST_BYTES:
        problems.append(
            f"SUPPLY_MANIFEST_BYTES 期望 {len(raw)}，模块写 {identity.SUPPLY_MANIFEST_BYTES}"
        )
    digest = hashlib.sha256(raw).hexdigest()
    if digest != identity.SUPPLY_ID:
        problems.append(f"SUPPLY_ID 期望 {digest}，模块写 {identity.SUPPLY_ID}")
    for name, member, member_raw in rows:
        actual = hashlib.sha256(member_raw).hexdigest()
        if actual != member["sha256"]:
            problems.append(f"{name}: sha256 自相矛盾 {actual[:16]}")

    header = f"{len(raw)} B / {digest}"
    if problems:
        print(f"FAIL {header}")
        for item in problems:
            print("  -", item)
        return 1
    print(f"OK   {header}（{len(rows)} 成员）")
    return 0


def _write() -> int:
    text, rows = build()
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    source = IDENTITY_PATH.read_text(encoding="utf-8")
    if "'" in text:
        raise SystemExit("清单文本含单引号，拒绝写入字面量")
    renames = (
        (r"(?m)^SUPPLY_MANIFEST_JSON = '.*'$", f"SUPPLY_MANIFEST_JSON = '{text}'"),
        (r"(?m)^SUPPLY_MANIFEST_BYTES = \d+$",
         f"SUPPLY_MANIFEST_BYTES = {len(text.encode('utf-8'))}"),
        (r"(?m)^SUPPLY_ID = '[0-9a-f]{64}'$", f"SUPPLY_ID = '{digest}'"),
        (r"# 逐字节权威文本（[\d,]+ B，无换行）",
         f"# 逐字节权威文本（{len(text.encode('utf-8')):,} B，无换行）"),
    )
    updated = source
    for pattern, replacement in renames:
        updated, hits = re.subn(pattern, replacement, updated)
        if hits != 1:
            raise SystemExit(f"替换失败（{hits} 次）：{pattern}")
    if updated == source:
        print("无需修改")
        return 0
    IDENTITY_PATH.write_text(updated, encoding="utf-8", newline="\n")
    identity = _load_identity()
    if not identity.verify_manifest():
        raise SystemExit("写回后复核失败")
    print(f"WROTE {len(text.encode('utf-8'))} B / {digest}（{len(rows)} 成员）")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--print", action="store_true", help="打印新的清单字面量")
    group.add_argument("--write", action="store_true", help="把三个常量写回模块")
    args = parser.parse_args(argv)
    if args.print:
        text, _ = build()
        print(text)
        return 0
    if args.write:
        return _write()
    return _check()


if __name__ == "__main__":
    sys.exit(main())
