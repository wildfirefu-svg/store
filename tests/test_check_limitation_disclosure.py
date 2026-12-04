"""`scripts/check_limitation_disclosure.py` 的隔离测试（e484）。"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _load():
    spec = importlib.util.spec_from_file_location(
        "check_limitation_disclosure", ROOT / "scripts" / "check_limitation_disclosure.py"
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


gate = _load()

DOC = """# 已知限制

## 3. 安装形态

- 默认目录装不上（error 5），登记为 R-P11-6，仍未关闭。

### 3.1 当前载荷与清单不一致（R-36）

- 含义：当前磁盘上的安装包不能作为发布件。

## 4. 其他

- 与 R-36 无关的一句话：不能作为发布件。
"""

MAP = """# 映射

| 残留 | 章节锚点 | 必现文字 |
|---|---|---|
| R-P11-6 | ## 3. | R-P11-6 |
| R-36 | ### 3.1 | 不能作为发布件 |
"""

REGISTRY = {
    "items": [
        {"id": "R-P11-6", "status": "open", "blocks_delivery": True},
        {"id": "R-36", "status": "open", "blocks_delivery": True},
        {"id": "R-44", "status": "open", "blocks_delivery": False},
        {"id": "R-27", "status": "resolved", "blocks_delivery": True},
    ]
}


def ev(doc=DOC, mapping=MAP, registry=REGISTRY):
    return gate.evaluate(doc_text=doc, map_text=mapping, registry=registry)


def test_all_blocking_residues_declared_passes():
    assert ev() == []


def test_non_blocking_and_resolved_need_no_row():
    registry = {"items": [{"id": "R-44", "status": "open", "blocks_delivery": False}]}
    assert ev(mapping="", registry=registry) == []


def test_blocking_residue_without_row_fails():
    mapping = MAP.replace("| R-36 | ### 3.1 | 不能作为发布件 |\n", "")
    problems = ev(mapping=mapping)
    assert any("R-36" in p and "没有被用户可见" in p for p in problems)


def test_missing_anchor_fails():
    mapping = MAP.replace("### 3.1", "### 9.9")
    problems = ev(mapping=mapping)
    assert any("章节锚点" in p for p in problems)


def test_phrase_must_appear_in_that_section_only():
    # 这句话确实在文档里，但只出现在「## 4.」节，不在「### 3.1」
    doc = DOC.replace("- 含义：当前磁盘上的安装包不能作为发布件。", "- 含义：当前磁盘上的安装包先别发布。")
    problems = ev(doc=doc)
    assert any("该节正文里没有出现" in p for p in problems)


def test_row_for_unknown_residue_fails():
    mapping = MAP + "| R-999 | ## 3. | 错误代码 5 |\n"
    problems = ev(mapping=mapping)
    assert any("残留台账里没有" in p for p in problems)


def test_row_for_resolved_residue_is_stale():
    mapping = MAP + "| R-27 | ## 3. | 错误代码 5 |\n"
    problems = ev(mapping=mapping)
    assert any("已结案却仍在映射表里" in p for p in problems)


def test_duplicate_rows_fail():
    mapping = MAP + "| R-36 | ## 3. | 错误代码 5 |\n"
    problems = ev(mapping=mapping)
    assert any("映射表出现 2 行" in p for p in problems)


def test_short_phrase_fails():
    mapping = MAP.replace("| R-36 | ### 3.1 | 不能作为发布件 |", "| R-36 | ### 3.1 | 不行 |")
    problems = ev(mapping=mapping)
    assert any("过短" in p for p in problems)


def test_anchor_must_be_unique():
    doc = DOC + "\n## 3. 重复的锚点\n\n- 另一个同名标题\n"
    assert gate.section_body(doc, "## 3.") is None


def _write(tmp: Path, doc=DOC, mapping=MAP, registry=REGISTRY) -> Path:
    root = tmp
    (root / "docs" / "user").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "user" / "known-limitations.md").write_bytes(doc.encode("utf-8"))
    acc = root / gate.ACC
    acc.mkdir(parents=True, exist_ok=True)
    (acc / "limitation-disclosure-map.md").write_bytes(mapping.encode("utf-8"))
    (acc / "residue-registry.json").write_bytes(json.dumps(registry, ensure_ascii=False).encode("utf-8"))
    return root


def test_main_missing_files(tmp_path):
    assert gate.main(["--root", str(tmp_path)]) == 1


def test_main_pass_and_fail(tmp_path):
    root = _write(tmp_path)
    assert gate.main(["--root", str(root)]) == 0
    (root / "docs" / "user" / "known-limitations.md").write_bytes(b"# empty\n")
    assert gate.main(["--root", str(root)]) == 1


def test_real_repo_passes():
    assert gate.main([]) == 0


@pytest.mark.parametrize("key", ["doc_text", "map_text", "registry"])
def test_evaluate_signature_requires_all_inputs(key):
    kwargs = {"doc_text": DOC, "map_text": MAP, "registry": REGISTRY}
    kwargs.pop(key)
    with pytest.raises(TypeError):
        gate.evaluate(**kwargs)
