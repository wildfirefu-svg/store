"""`scripts/evidence_migration_plan.py` 的回归：三档分类、滚动文档、修订形态两种、缺失即非零。"""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location("evidence_migration_plan", ROOT / "scripts/evidence_migration_plan.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _acc(tmp_path: Path, entries: list[dict]) -> Path:
    acc = tmp_path / "acc"
    acc.mkdir()
    (acc / "evidence-index.json").write_text(json.dumps({"entries": entries}), encoding="utf-8")
    return acc


def _artifact(tmp_path: Path, rel: str, data: bytes) -> dict:
    p = tmp_path / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return {"path": rel, "bytes": len(data), "sha256": _sha(data)}


def test_matching_bytes_are_pristine(tmp_path):
    mod = _load()
    art = _artifact(tmp_path, "evidence/e1-raw/report.txt", b"ok\n")
    acc = _acc(tmp_path, [{"id": "e1", "artifacts": [art]}])
    plan = mod.build_plan(tmp_path, acc)
    assert plan["counts"] == {mod.PRISTINE: 1, mod.REVISED: 0, mod.MISSING: 0}


def test_missing_file_is_unrecovered(tmp_path):
    mod = _load()
    acc = _acc(tmp_path, [{"id": "e2", "artifacts": [{"path": "gone.txt", "sha256": "0" * 64}]}])
    plan = mod.build_plan(tmp_path, acc)
    assert plan["counts"][mod.MISSING] == 1
    assert plan["rows"][0]["note"].startswith("文件已不存在")


def test_changed_bytes_are_revised_not_pristine(tmp_path):
    mod = _load()
    art = _artifact(tmp_path, "evidence/e3-raw/report.txt", b"new\n")
    art["sha256"] = "1" * 64  # 登记时是旧字节
    acc = _acc(tmp_path, [{"id": "e3", "artifacts": [art]}])
    plan = mod.build_plan(tmp_path, acc)
    assert plan["counts"][mod.REVISED] == 1


def test_rolling_doc_is_revised_even_when_bytes_match(tmp_path):
    mod = _load()
    art = _artifact(tmp_path, "docs/acceptance/decisions.md", b"x\n")
    acc = _acc(tmp_path, [{"id": "e4", "artifacts": [art]}])
    plan = mod.build_plan(tmp_path, acc)
    assert plan["counts"][mod.REVISED] == 1
    assert "迁移时采集" in plan["rows"][0]["note"]


def test_sha256_revisions_accepts_dict_and_list_forms(tmp_path):
    mod = _load()
    assert mod.revised_paths({"sha256_revisions": {"artifacts": [{"path": "a.md"}]}}) == {"a.md"}
    assert mod.revised_paths({"sha256_revisions": [{"path": "b.md"}]}) == {"b.md"}
    assert mod.revised_paths({}) == set()


def test_entry_with_revision_is_revised(tmp_path):
    mod = _load()
    art = _artifact(tmp_path, "evidence/e5-raw/x.json", b"{}\n")
    acc = _acc(tmp_path, [{"id": "e5", "artifacts": [art],
                            "sha256_revisions": {"artifacts": [{"path": "evidence/e5-raw/x.json"}]}}])
    plan = mod.build_plan(tmp_path, acc)
    assert plan["counts"][mod.REVISED] == 1


def test_missing_artifact_exit_code_nonzero(tmp_path, capsys):
    mod = _load()
    acc = _acc(tmp_path, [{"id": "e6", "artifacts": [{"path": "nope.txt", "sha256": "0" * 64}]}])
    assert mod.main(["--repo-root", str(tmp_path), "--acc-root", str(acc)]) == 1
    assert "UNRECOVERED" in capsys.readouterr().out


def test_clean_plan_exit_code_zero(tmp_path):
    mod = _load()
    art = _artifact(tmp_path, "evidence/e7-raw/a.txt", b"a\n")
    acc = _acc(tmp_path, [{"id": "e7", "artifacts": [art]}])
    assert mod.main(["--repo-root", str(tmp_path), "--acc-root", str(acc)]) == 0
