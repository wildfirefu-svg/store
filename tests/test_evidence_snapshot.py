from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "evidence_snapshot.py"


def _load():
    spec = importlib.util.spec_from_file_location("evidence_snapshot", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MOD = _load()


def _repo(tmp_path: Path) -> tuple[Path, Path]:
    repo = tmp_path / "repo"
    acc = tmp_path / "acc"
    repo.mkdir()
    acc.mkdir()
    (repo / "README.md").write_text("v1\n", encoding="utf-8", newline="\n")
    (repo / "runner.py").write_text("print(1)\n", encoding="utf-8", newline="\n")
    return repo, acc


def _capture(acc: Path, repo: Path, rel: str, kind: str = "document") -> dict:
    rec = MOD.capture(acc, repo, rel, kind, producer="test")
    MOD.append_snapshot_record(acc, rec)
    return rec


def test_capture_is_content_addressed_and_dedupes(tmp_path):
    repo, acc = _repo(tmp_path)
    first = _capture(acc, repo, "README.md")
    second = _capture(acc, repo, "README.md")
    assert first["sha256"] == second["sha256"]
    index = json.loads((acc / "evidence-snapshots.json").read_text(encoding="utf-8"))
    assert len(index["snapshots"]) == 1
    assert (acc / first["snapshot"]).read_bytes() == b"v1\n"
    problems, stats = MOD.verify_snapshots(acc)
    assert problems == [] and stats["records"] == 1


def test_snapshot_stays_valid_when_live_file_changes(tmp_path):
    """改当前 README：旧快照仍正确，旧记录字节不变；但当前清单必须 FAIL。"""
    repo, acc = _repo(tmp_path)
    rec = _capture(acc, repo, "README.md")
    index_before = (acc / "evidence-snapshots.json").read_bytes()

    MOD.publish_manifest(acc / "current-artifacts.json",
                         [{"logical_path": "README.md", "kind": "document",
                           "sha256": rec["sha256"], "bytes": rec["bytes"]}],
                         reason="initial", authorized_by="test")
    problems, _ = MOD.verify_current(repo, acc, acc / "current-artifacts.json")
    assert problems == []

    (repo / "README.md").write_text("v2 (changed)\n", encoding="utf-8", newline="\n")
    problems, _ = MOD.verify_current(repo, acc, acc / "current-artifacts.json")
    assert any("未授权变化" in p for p in problems)
    assert problems

    snap_problems, _ = MOD.verify_snapshots(acc)
    assert snap_problems == []
    assert (acc / "evidence-snapshots.json").read_bytes() == index_before
    assert (acc / rec["snapshot"]).read_bytes() == b"v1\n"


def test_tampered_or_missing_snapshot_fails(tmp_path):
    repo, acc = _repo(tmp_path)
    rec = _capture(acc, repo, "README.md")
    (acc / rec["snapshot"]).write_bytes(b"tampered\n")
    problems, _ = MOD.verify_snapshots(acc)
    assert any("快照字节与记录不符" in p for p in problems), problems

    (acc / rec["snapshot"]).unlink()
    problems, _ = MOD.verify_snapshots(acc)
    assert any("快照文件缺失" in p for p in problems), problems


def test_snapshot_path_escaping_archive_fails(tmp_path):
    repo, acc = _repo(tmp_path)
    outside = tmp_path / "outside.bin"
    outside.write_bytes(b"x")
    payload = {"schema": 2, "snapshots": [{
        "logical_path": "README.md", "kind": "document", "snapshot": "../outside.bin",
        "sha256": MOD.sha256_bytes(b"x"), "bytes": 1, "captured_at": MOD.now_iso(),
        "producer": "t", "checker_sha256": MOD.checker_identity()}]}
    (acc / "evidence-snapshots.json").write_text(json.dumps(payload), encoding="utf-8")
    problems, _ = MOD.verify_snapshots(acc)
    assert any("越出归档范围" in p for p in problems), problems


def test_unknown_kind_and_corrupt_index_fail(tmp_path):
    repo, acc = _repo(tmp_path)
    _capture(acc, repo, "README.md")
    payload = json.loads((acc / "evidence-snapshots.json").read_text(encoding="utf-8"))
    payload["snapshots"][0]["kind"] = "mystery"
    (acc / "evidence-snapshots.json").write_text(json.dumps(payload), encoding="utf-8")
    problems, _ = MOD.verify_snapshots(acc)
    assert any("未知 kind" in p for p in problems), problems

    (acc / "evidence-snapshots.json").write_text("{not json", encoding="utf-8")
    problems, _ = MOD.verify_snapshots(acc)
    assert any("快照索引损坏" in p for p in problems), problems


def test_current_manifest_missing_file_and_corruption(tmp_path):
    repo, acc = _repo(tmp_path)
    rec = _capture(acc, repo, "README.md")
    entries = [{"logical_path": "README.md", "kind": "document",
                "sha256": rec["sha256"], "bytes": rec["bytes"]},
               {"logical_path": "runner.py", "kind": "checker",
                "sha256": MOD.sha256_bytes(b"print(1)\n"), "bytes": 8}]
    MOD.publish_manifest(acc / "current-artifacts.json", entries,
                         reason="initial", authorized_by="test")

    (repo / "runner.py").unlink()
    problems, _ = MOD.verify_current(repo, acc, acc / "current-artifacts.json")
    assert any("必需文件缺失 runner.py" in p for p in problems), problems

    (acc / "current-artifacts.json").write_text("[]", encoding="utf-8")
    problems, _ = MOD.verify_current(repo, acc, acc / "current-artifacts.json")
    assert any("结构非法" in p for p in problems), problems


def test_missing_manifest_is_not_a_pass(tmp_path):
    repo, acc = _repo(tmp_path)
    problems, stats = MOD.verify_current(repo, acc, acc / "current-artifacts.json")
    assert problems and "缺失" in problems[0]
    assert stats == {}


def test_publish_rejects_concurrent_change(tmp_path):
    repo, acc = _repo(tmp_path)
    manifest = acc / "current-artifacts.json"
    MOD.publish_manifest(manifest, [{"logical_path": "README.md", "kind": "document",
                                     "sha256": MOD.sha256_bytes(b"v1\n"), "bytes": 3}],
                         reason="initial", authorized_by="test")
    stale = MOD.sha256_bytes(manifest.read_bytes())
    manifest.write_text(manifest.read_text(encoding="utf-8") + " ", encoding="utf-8")
    before = manifest.read_text(encoding="utf-8")

    with pytest.raises(RuntimeError, match="并发/未授权"):
        MOD.publish_manifest(manifest, [], reason="second", authorized_by="test",
                             expected_old_sha=stale)
    assert manifest.read_text(encoding="utf-8") == before  # 无部分写入


def test_manifest_receipt_records_identity_and_version(tmp_path):
    repo, acc = _repo(tmp_path)
    out = tmp_path / "receipts"
    receipt = MOD.publish_manifest(acc / "current-artifacts.json", [],
                                   reason="initial", authorized_by="owner",
                                   receipt_dir=out)
    assert receipt["checker_sha256"] == MOD.checker_identity()
    assert receipt["manifest_sha256"] == MOD.sha256_bytes(
        (acc / "current-artifacts.json").read_bytes())
    lines = (out / "current-artifacts-receipts.jsonl").read_text(encoding="utf-8").splitlines()
    assert json.loads(lines[0])["reason"] == "initial"


def test_old_pass_does_not_survive_checker_change(tmp_path):
    receipt = {"checker_sha256": "0" * 64, "reason": "old"}
    applies, why = MOD.receipt_applies(receipt)
    assert applies is False and "检查器身份已变" in why
    applies, _ = MOD.receipt_applies({"checker_sha256": MOD.checker_identity()})
    assert applies is True


def test_dry_run_migration_classifies_recoverable_and_lost_bytes(tmp_path):
    repo, acc = _repo(tmp_path)
    keep = MOD.sha256_bytes((repo / "README.md").read_bytes())
    lost = "b" * 64
    index = {"entries": [
        {"id": "e1", "artifacts": [{"path": "README.md", "sha256": keep, "bytes": 3}]},
        {"id": "e2", "artifacts": [{"path": "README.md", "sha256": lost, "bytes": 3},
                                   {"path": "gone.md", "sha256": "c" * 64, "bytes": 1}]},
    ]}
    (acc / "evidence-index.json").write_text(json.dumps(index), encoding="utf-8")

    report = MOD.dry_run_migration(repo, acc)
    statuses = {(r["evidence_id"], r["logical_path"], r["status"]) for r in report["rows"]}
    assert ("e1", "README.md", "CURRENT_BYTES") in statuses
    assert ("e2", "README.md", "DRIFTED") in statuses
    assert ("e2", "gone.md", "UNRECOVERED") in statuses
    assert report["status_counts"] == {"CURRENT_BYTES": 1, "DRIFTED": 1, "UNRECOVERED": 1}
    # 只读：不产生快照索引、不产生当前清单
    assert not (acc / "evidence-snapshots.json").exists()
    assert not (acc / "current-artifacts.json").exists()


def test_dry_run_does_not_write_objects(tmp_path):
    repo, acc = _repo(tmp_path)
    rec = MOD.capture(acc, repo, "README.md", "document", producer="t", dry_run=True)
    assert rec["sha256"]
    assert not (acc / "evidence" / "snapshots").exists()
