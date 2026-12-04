"""残留条目可问责门的离线用例：并集词表是否被正确认、缺项是否真的判红。"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_residue_accountability.py"


def _load():
    spec = importlib.util.spec_from_file_location("check_residue_accountability", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def mod():
    return _load()


def _acc(tmp_path: Path, items, entries=None) -> Path:
    acc = tmp_path / "acc"
    acc.mkdir(parents=True, exist_ok=True)
    (acc / "residue-registry.json").write_text(
        json.dumps({"items": items}, ensure_ascii=False), encoding="utf-8"
    )
    (acc / "evidence-index.json").write_text(
        json.dumps({"entries": entries if entries is not None else [{"id": "e1"}]}, ensure_ascii=False),
        encoding="utf-8",
    )
    return acc


def _open(**kw):
    item = {
        "id": "R-X",
        "status": "open",
        "subject": "问题",
        "owner": "P05",
        "eliminate": "修法",
        "evidence": ["evidence/x.json"],
    }
    item.update(kw)
    return item


def test_all_good_passes(mod, tmp_path):
    acc = _acc(
        tmp_path,
        [
            _open(),
            {"id": "R-Y", "status": "resolved", "title": "已解决", "resolved_by": "e1"},
        ],
    )
    assert mod.check(acc) == []


def test_statement_alias_title_accepted(mod, tmp_path):
    assert mod.check(_acc(tmp_path, [_open(subject=None, title="别名陈述")])) == []


def test_clear_when_counts_as_exit(mod, tmp_path):
    assert mod.check(_acc(tmp_path, [_open(eliminate=None, clear_when="何时可关")])) == []


def test_progress_evidence_counts_as_anchor(mod, tmp_path):
    item = _open(evidence=None, progress=[{"round": "1", "evidence": "e1"}])
    assert mod.check(_acc(tmp_path, [item])) == []


def test_missing_owner_fails(mod, tmp_path):
    failures = mod.check(_acc(tmp_path, [_open(owner=None)]))
    assert any("R-X: open 但没有负责人" in f for f in failures)


def test_missing_exit_does_not_accept_progress(mod, tmp_path):
    """progress 只是历史叙述，不能被当成出口条件。"""
    item = _open(eliminate=None, progress=[{"round": "1", "note": "做了一些事"}])
    failures = mod.check(_acc(tmp_path, [item]))
    assert any("R-X: open 但没有出口" in f for f in failures)


def test_missing_evidence_fails(mod, tmp_path):
    failures = mod.check(_acc(tmp_path, [_open(evidence=None)]))
    assert any("R-X: open 但没有证据锚" in f for f in failures)


def test_evidence_note_counts(mod, tmp_path):
    assert mod.check(_acc(tmp_path, [_open(evidence=None, evidence_note="见 e1")])) == []


def test_unknown_evidence_id_fails(mod, tmp_path):
    failures = mod.check(_acc(tmp_path, [_open(evidence=None, evidence_ids=["e99"])]))
    assert any("evidence_ids 引用了台账里不存在的证据 e99" in f for f in failures)


def test_evidence_ids_must_be_string_list(mod, tmp_path):
    failures = mod.check(_acc(tmp_path, [_open(evidence=None, evidence_ids="e1")]))
    assert any("evidence_ids 必须是字符串数组" in f for f in failures)
    failures = mod.check(_acc(tmp_path, [_open(evidence=None, evidence_ids=[1])]))
    assert any("evidence_ids 必须是字符串数组" in f for f in failures)


def test_evidence_ids_shape_checked(mod, tmp_path):
    failures = mod.check(_acc(tmp_path, [_open(evidence=None, evidence_ids=["e-1"])]))
    assert any("evidence_ids 里有非法编号" in f for f in failures)


def test_resolved_still_needs_statement(mod, tmp_path):
    failures = mod.check(_acc(tmp_path, [{"id": "R-Z", "status": "resolved"}]))
    assert any("R-Z: 没有问题陈述" in f for f in failures)


def test_non_object_item_flagged(mod, tmp_path):
    assert mod.check(_acc(tmp_path, ["不是对象"])) == ["存在非对象条目"]


def test_missing_id_flagged(mod, tmp_path):
    failures = mod.check(_acc(tmp_path, [{"status": "open"}]))
    assert any("条目缺非空 id" in f for f in failures)


def test_items_must_be_list(mod, tmp_path):
    acc = _acc(tmp_path, [])
    (acc / "residue-registry.json").write_text(json.dumps({"items": {}}), encoding="utf-8")
    assert mod.check(acc) == ["residue-registry.json: items 必须是数组"]


def test_missing_input_reported(mod, tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    failures = mod.check(empty)
    assert len(failures) == 1 and failures[0].startswith("输入读不出：")


def test_main_exit_codes(mod, tmp_path, capsys):
    good = _acc(tmp_path / "good", [_open()])
    assert mod.main(["--acc", str(good)]) == 0
    out = capsys.readouterr().out
    assert "flagged=0" in out and "RESULT: PASS" in out

    bad = _acc(tmp_path / "bad", [_open(owner=None)])
    assert mod.main(["--acc", str(bad)]) == 1
    out = capsys.readouterr().out
    assert "flagged=1" in out and "RESULT: FAIL (1 issue(s))" in out
