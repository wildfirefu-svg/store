"""`scripts/evidence_reconcile.py` 的回归：旧门判断与新合同分档的组合、缺文件即非零。"""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location("evidence_reconcile", ROOT / "scripts/evidence_reconcile.py")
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


def _file(tmp_path: Path, rel: str, data: bytes) -> dict:
    p = tmp_path / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return {"path": rel, "bytes": len(data), "sha256": _sha(data)}


def test_matching_bytes_pair_ok_pristine(tmp_path):
    mod = _load()
    art = _file(tmp_path, "evidence/e1-raw/a.txt", b"a\n")
    acc = _acc(tmp_path, [{"id": "e1", "artifacts": [art]}])
    report = mod.reconcile(tmp_path, acc)
    assert report["pairs"] == {"LEGACY_OK+PRISTINE": 1}
    assert report["legacy_broken"] == 0


def test_legacy_revised_requires_matching_new_value(tmp_path):
    mod = _load()
    art = _file(tmp_path, "evidence/e2-raw/a.txt", b"new\n")
    entry = {"id": "e2", "artifacts": [dict(art, sha256="0" * 64)],
             "sha256_revisions": {"artifacts": [{"path": "evidence/e2-raw/a.txt", "new": _sha(b"new\n")}]}}
    report = mod.reconcile(tmp_path, _acc(tmp_path, [entry]))
    assert report["pairs"] == {"LEGACY_REVISED+REVISED": 1}


def test_changed_bytes_without_revision_is_broken(tmp_path):
    mod = _load()
    art = _file(tmp_path, "evidence/e3-raw/a.txt", b"changed\n")
    entry = {"id": "e3", "artifacts": [dict(art, sha256="1" * 64)]}
    report = mod.reconcile(tmp_path, _acc(tmp_path, [entry]))
    assert report["legacy_broken"] == 1
    assert report["pairs"] == {"LEGACY_BROKEN+REVISED": 1}


def test_rolling_doc_is_legacy_ok_but_revised(tmp_path):
    mod = _load()
    art = _file(tmp_path, "docs/acceptance/decisions.md", b"x\n")
    acc = _acc(tmp_path, [{"id": "e4", "artifacts": [art]}])
    report = mod.reconcile(tmp_path, acc)
    assert report["pairs"] == {"LEGACY_OK+REVISED": 1}
    assert report["divergences"]["legacy_ok_but_revised"] == ["e4:docs/acceptance/decisions.md"]


def test_missing_file_exit_code_nonzero(tmp_path):
    mod = _load()
    acc = _acc(tmp_path, [{"id": "e5", "artifacts": [{"path": "gone.txt", "sha256": "0" * 64}]}])
    assert mod.main(["--repo-root", str(tmp_path), "--acc-root", str(acc), "--skip-legacy-run"]) == 1


def test_clean_reconcile_exit_code_zero(tmp_path):
    mod = _load()
    art = _file(tmp_path, "evidence/e6-raw/a.txt", b"a\n")
    acc = _acc(tmp_path, [{"id": "e6", "artifacts": [art]}])
    assert mod.main(["--repo-root", str(tmp_path), "--acc-root", str(acc), "--skip-legacy-run"]) == 0


def test_revision_dict_and_list_forms(tmp_path):
    mod = _load()
    assert mod._revision_new_values({"sha256_revisions": {"artifacts": [{"path": "a", "new": "n"}]}}, "a") == {"n"}
    assert mod._revision_new_values({"sha256_revisions": [{"path": "a", "new": "m"}]}, "a") == {"m"}
    assert mod._revision_new_values({}, "a") == set()
