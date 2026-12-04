"""残留登记表机械门的行为。"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import check_residues as cr  # noqa: E402


def _acc(tmp_path: Path, items: list[dict], ids: list[str] | None = None) -> Path:
    acc = tmp_path / "acc"
    acc.mkdir(parents=True)
    (acc / "evidence-index.json").write_text(
        json.dumps({"entries": [{"id": i} for i in (ids or ["e01", "e02"])]}), encoding="utf-8"
    )
    (acc / "residue-registry.json").write_text(json.dumps({"items": items}), encoding="utf-8")
    return acc


def test_clean_registry_passes(tmp_path):
    acc = _acc(tmp_path, [
        {"id": "R-1", "status": "open", "evidence": ["e01"], "clear_when": "复现脚本 10 次全绿"},
        {"id": "R-2", "status": "resolved", "resolved_by": ["e02"], "evidence_note": "见 e02"},
    ])
    failures, warnings = cr.check(acc)
    assert failures == [] and warnings == []


def test_duplicate_id_fails(tmp_path):
    acc = _acc(tmp_path, [{"id": "R-1", "status": "open"}, {"id": "R-1", "status": "open"}])
    failures, _ = cr.check(acc)
    assert any("重复 id" in f for f in failures)


def test_bad_status_fails(tmp_path):
    acc = _acc(tmp_path, [{"id": "R-1", "status": "closed"}])
    failures, _ = cr.check(acc)
    assert any("status='closed'" in f for f in failures)


def test_resolved_without_resolved_by_fails(tmp_path):
    acc = _acc(tmp_path, [{"id": "R-1", "status": "resolved", "evidence": ["e01"]}])
    failures, _ = cr.check(acc)
    assert any("没有 resolved_by" in f for f in failures)


def test_open_with_resolved_by_fails(tmp_path):
    acc = _acc(tmp_path, [{"id": "R-1", "status": "open", "resolved_by": ["e01"]}])
    failures, _ = cr.check(acc)
    assert any("open 却带 resolved_by" in f for f in failures)


def test_dangling_refs_fail(tmp_path):
    acc = _acc(tmp_path, [{
        "id": "R-1", "status": "resolved", "resolved_by": ["e99"],
        "evidence": ["e98"], "progress": [{"evidence": "e97"}],
    }])
    failures, _ = cr.check(acc)
    joined = " ".join(failures)
    assert "e99" in joined and "e98" in joined and "e97" in joined


def test_open_without_closure_condition_fails(tmp_path):
    acc = _acc(tmp_path, [{"id": "R-1", "status": "open"}])
    failures, _ = cr.check(acc)
    assert any("没有结案条件" in f for f in failures)


def test_eliminate_counts_as_closure_condition(tmp_path):
    acc = _acc(tmp_path, [{"id": "R-1", "status": "open", "eliminate": "按获准范围重建库"}])
    failures, _ = cr.check(acc)
    assert not any("没有结案条件" in f for f in failures)


def test_progress_must_be_list(tmp_path):
    acc = _acc(tmp_path, [{"id": "R-1", "status": "open", "progress": "久了"}])
    failures, _ = cr.check(acc)
    assert any("progress 不是数组" in f for f in failures)


def test_resolved_with_only_resolved_by_does_not_warn(tmp_path):
    """resolved_by 里的登记证据就是关闭指针，不该被当成「关闭无据」。"""
    acc = _acc(tmp_path, [{"id": "R-1", "status": "resolved", "resolved_by": ["e01"]}])
    failures, warnings = cr.check(acc)
    assert failures == []
    assert not any("关闭无据" in w for w in warnings)


def test_resolved_without_any_pointer_warns(tmp_path):
    acc = _acc(tmp_path, [{"id": "R-1", "status": "resolved", "resolved_by": ["e01"],
                           "evidence": [], "evidence_note": ""}])
    acc_items = json.loads((acc / "residue-registry.json").read_text(encoding="utf-8"))
    acc_items["items"][0]["resolved_by"] = []
    # resolved_by 为空会先触发「resolved 但没有 resolved_by」；这里只验证指针缺失的告警路径
    (acc / "residue-registry.json").write_text(json.dumps(acc_items), encoding="utf-8")
    failures, warnings = cr.check(acc)
    assert any("resolved 但没有 resolved_by" in f for f in failures)
    assert any("关闭无据" in w for w in warnings)


def test_resolved_by_missing_path_fails(tmp_path):
    """resolved_by 里写文件路径时，路径必须真实存在（原实现只校验 eNNN）。"""
    acc = _acc(tmp_path, [{
        "id": "R-1", "status": "resolved",
        "resolved_by": ["e01", "docs/acceptance/nowhere/missing.json"],
    }])
    failures, _ = cr.check(acc)
    assert any("路径不存在" in f for f in failures)


def test_resolved_by_existing_path_passes(tmp_path):
    acc = _acc(tmp_path, [{
        "id": "R-1", "status": "resolved",
        "resolved_by": ["e01", "CLAUDE.md"],
    }])
    failures, _ = cr.check(acc)
    assert failures == []


def test_items_must_be_array(tmp_path):
    acc = _acc(tmp_path, [])
    (acc / "residue-registry.json").write_text(json.dumps({"items": {}}), encoding="utf-8")
    failures, _ = cr.check(acc)
    assert failures == ["residue-registry.json: items 必须是数组"]


def test_broken_json(tmp_path):
    acc = _acc(tmp_path, [])
    (acc / "residue-registry.json").write_text("{oops", encoding="utf-8")
    failures, _ = cr.check(acc)
    assert len(failures) == 1 and "读不出" in failures[0]
