"""修订链连续性检查器的反例测试（纯离线，不读真实台账）。"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "check_revision_chains.py"

spec = importlib.util.spec_from_file_location("check_revision_chains", SCRIPT)
crc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(crc)


def _a(n: int) -> str:
    return f"{n:064x}"


def _index(tmp_path: Path, entries: list[dict]) -> Path:
    path = tmp_path / "evidence-index.json"
    path.write_text(json.dumps({"entries": entries}, ensure_ascii=False), encoding="utf-8")
    return path


def _rec(path: str, prev: str, cur: str, **extra: object) -> dict:
    return {"path": path, "sha256_previous": prev, "sha256_current": cur, **extra}


def test_continuous_chain_passes(tmp_path: Path) -> None:
    index = _index(tmp_path, [
        {"id": "e1", "sha256_revisions": [_rec("README.md", _a(1), _a(2))]},
        {"id": "e2", "sha256_revisions": [_rec("README.md", _a(2), _a(3))]},
        {"id": "e3", "sha256_revisions": [_rec("README.md", _a(3), _a(4))]},
    ])
    report = crc.analyze(index)
    assert report["totals"]["discontinuous"] == 0
    assert report["paths"]["README.md"]["heads"] == 1


def test_two_heads_is_reported_as_gap(tmp_path: Path) -> None:
    index = _index(tmp_path, [
        {"id": "e1", "sha256_revisions": [_rec("README.md", _a(1), _a(2))]},
        {"id": "e2", "sha256_revisions": [_rec("README.md", _a(7), _a(8))]},
    ])
    report = crc.analyze(index)
    block = report["paths"]["README.md"]
    assert report["totals"]["discontinuous"] == 1
    assert block["heads"] == 2
    assert block["head_states"] == sorted([_a(2)[:8], _a(8)[:8]])
    assert block["dangling_prevs"] == sorted([_a(1)[:8], _a(7)[:8]])


def test_duplicate_edges_counted(tmp_path: Path) -> None:
    index = _index(tmp_path, [
        {"id": "e1", "sha256_revisions": [_rec("README.md", _a(1), _a(2))]},
        {"id": "e2", "sha256_revisions": [_rec("README.md", _a(1), _a(2))]},
        {"id": "e3", "sha256_revisions": [_rec("README.md", _a(1), _a(2))]},
    ])
    block = crc.analyze(index)["paths"]["README.md"]
    assert block["duplicate_edges"] == 2
    assert block["continuous"] is True


def test_self_loop_counted_and_still_flagged(tmp_path: Path) -> None:
    index = _index(tmp_path, [{"id": "e1", "sha256_revisions": [_rec("a.md", _a(5), _a(5))]}])
    block = crc.analyze(index)["paths"]["a.md"]
    assert block["self_loops"] == 1
    assert block["heads"] == 0
    assert block["continuous"] is False


def test_incomplete_record_counted_not_edged(tmp_path: Path) -> None:
    index = _index(tmp_path, [{"id": "e1", "sha256_revisions": [
        {"path": "a.md", "sha256_previous": _a(1)},
        _rec("a.md", _a(1), _a(2)),
    ]}])
    report = crc.analyze(index)
    assert report["schema_counts"]["incomplete"] == 1
    assert report["schema_counts"]["ok"] == 1
    assert report["paths"]["a.md"]["edges"] == 1


def test_pathless_record_is_unparsed(tmp_path: Path) -> None:
    index = _index(tmp_path, [{"id": "e73", "sha256_revisions": [
        {"sha256_previous": _a(1), "sha256_current": _a(2)},
    ]}])
    report = crc.analyze(index)
    assert len(report["unparsed"]) == 1
    assert report["unparsed"][0]["entry"] == "e73"


def test_nested_previous_dict_is_flattened(tmp_path: Path) -> None:
    index = _index(tmp_path, [{"id": "e140", "sha256_revisions": [{
        "sha256_previous": {"a.md": _a(1), "b.md": _a(3)},
        "sha256_current": {"a.md": _a(2), "b.md": _a(4)},
    }]}])
    report = crc.analyze(index)
    assert report["paths"]["a.md"]["edges"] == 1
    assert report["paths"]["b.md"]["edges"] == 1
    assert report["totals"]["discontinuous"] == 0


def test_artifact_alias_and_backslash_paths_grouped(tmp_path: Path) -> None:
    index = _index(tmp_path, [
        {"id": "e1", "sha256_revisions": [{"artifact": "docs\\user\\x.md",
                                           "sha256_previous": _a(1), "sha256_current": _a(2)}]},
        {"id": "e2", "sha256_revisions": [_rec("docs/user/x.md", _a(2), _a(3))]},
    ])
    report = crc.analyze(index)
    assert list(report["paths"]) == ["docs/user/x.md"]
    assert report["paths"]["docs/user/x.md"]["edges"] == 2


def test_report_only_returns_zero_on_gap(tmp_path: Path) -> None:
    index = _index(tmp_path, [
        {"id": "e1", "sha256_revisions": [_rec("README.md", _a(1), _a(2))]},
        {"id": "e2", "sha256_revisions": [_rec("README.md", _a(7), _a(8))]},
    ])
    assert crc.main(["--index", str(index), "--report-only"]) == 0


def test_default_exit_code_is_nonzero_on_gap(tmp_path: Path) -> None:
    index = _index(tmp_path, [
        {"id": "e1", "sha256_revisions": [_rec("README.md", _a(1), _a(2))]},
        {"id": "e2", "sha256_revisions": [_rec("README.md", _a(7), _a(8))]},
    ])
    assert crc.main(["--index", str(index)]) == 1
