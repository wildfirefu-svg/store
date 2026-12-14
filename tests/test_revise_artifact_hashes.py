"""`revise_artifact_hashes.py` 的离线用例：重点是「plan 之后 apply 真的写进去了」。

第一版 bug 就在这条路径上：`plan()` 解析出来的 artifact 字典塞进 change，`apply()` 又自己解析了一遍台账，
于是改的是另一份对象，落盘后 sha256 一个字没变，而 dry-run 输出看起来完全正常。
"""
from __future__ import annotations

import importlib.util
import json
import hashlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "revise_artifact_hashes.py"


def _load():
    spec = importlib.util.spec_from_file_location("revise_artifact_hashes", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def mod():
    return _load()


META = {
    "registered_by": "e999",
    "round": "999",
    "reason": "用例",
    "at": "2026-11-19T12:00:00+08:00",
}


def _workspace(tmp_path: Path, recorded_sha: str = "0" * 64) -> tuple[Path, Path]:
    """建一个 root + 台账：root 下有一个真实文件，台账把它登记成 recorded_sha。"""
    root = tmp_path / "root"
    (root / "scripts").mkdir(parents=True)
    target = root / "scripts" / "tool.py"
    target.write_text("print('v2')\n", encoding="utf-8")
    index = root / "evidence-index.json"
    index.write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "id": "e1",
                        "artifacts": [
                            {"path": "scripts/tool.py", "sha256": recorded_sha, "bytes": 999}
                        ],
                    },
                    {
                        "id": "e2",
                        "artifacts": [{"path": "scripts/tool.py", "sha256": recorded_sha, "bytes": 999}],
                    },
                ]
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return root, index


def _actual(path: Path) -> tuple[str, int]:
    data = path.read_bytes()
    return hashlib.sha256(data).hexdigest(), len(data)


def test_plan_reports_every_registering_entry(mod, tmp_path):
    root, index = _workspace(tmp_path)
    result = mod.plan(index, ["scripts/tool.py"], META, root=root)
    assert [c["entry"] for c in result["changes"]] == ["e1", "e2"]
    sha, size = _actual(root / "scripts" / "tool.py")
    assert result["changes"][0]["sha256_current"] == sha
    assert result["changes"][0]["bytes_current"] == size
    assert result["skipped"] == [] and result["refused"] == []


def test_apply_actually_lands(mod, tmp_path):
    """这条用例钉住第一版的 bug：apply 必须写到刚解析出来的台账上。"""
    root, index = _workspace(tmp_path)
    result = mod.plan(index, ["scripts/tool.py"], META, root=root)
    mod.apply(index, result)
    sha, size = _actual(root / "scripts" / "tool.py")
    data = json.loads(index.read_text(encoding="utf-8"))
    for entry in data["entries"]:
        artifact = entry["artifacts"][0]
        assert artifact["sha256"] == sha
        assert artifact["bytes"] == size
        revisions = artifact["revisions"]
        assert len(revisions) == 1
        assert revisions[0]["sha256_previous"] == "0" * 64
        assert revisions[0]["sha256_current"] == sha
        assert revisions[0]["registered_by"] == "e999"
        assert revisions[0]["reason"] == "用例"


def test_idempotent_when_already_current(mod, tmp_path):
    root, index = _workspace(tmp_path)
    mod.apply(index, mod.plan(index, ["scripts/tool.py"], META, root=root))
    again = mod.plan(index, ["scripts/tool.py"], META, root=root)
    assert again["changes"] == []
    assert len(again["skipped"]) == 2


def test_chain_prev_equals_last_current(mod, tmp_path):
    """第二次修订的 prev 必须等于第一次的 cur，否则修订链断。"""
    root, index = _workspace(tmp_path)
    mod.apply(index, mod.plan(index, ["scripts/tool.py"], META, root=root))
    (root / "scripts" / "tool.py").write_text("print('v3')\n", encoding="utf-8")
    mod.apply(index, mod.plan(index, ["scripts/tool.py"], META, root=root))
    artifact = json.loads(index.read_text(encoding="utf-8"))["entries"][0]["artifacts"][0]
    first, second = artifact["revisions"]
    assert second["sha256_previous"] == first["sha256_current"]
    assert artifact["sha256"] == second["sha256_current"]


def test_unregistered_path_refused(mod, tmp_path):
    root, index = _workspace(tmp_path)
    (root / "scripts" / "new.py").write_text("x\n", encoding="utf-8")
    result = mod.plan(index, ["scripts/new.py"], META, root=root)
    assert result["changes"] == []
    assert any("没有任何条目登记过它" in line for line in result["refused"])


def test_missing_file_refused(mod, tmp_path):
    root, index = _workspace(tmp_path)
    result = mod.plan(index, ["scripts/gone.py"], META, root=root)
    assert any("磁盘上不存在" in line for line in result["refused"])


def test_malformed_recorded_sha_refused(mod, tmp_path):
    root, index = _workspace(tmp_path, recorded_sha="deadbeef")
    result = mod.plan(index, ["scripts/tool.py"], META, root=root)
    assert result["changes"] == []
    assert any("形态异常" in line for line in result["refused"])


def test_main_refuses_and_does_not_write(mod, tmp_path, capsys):
    root, index = _workspace(tmp_path)
    before = index.read_bytes()
    rc = mod.main(
        ["--path", "scripts/new.py", "--registered-by", "e1", "--round", "1", "--reason", "x",
         "--index", str(index), "--root", str(root)]
    )
    assert rc == 1
    assert index.read_bytes() == before
    assert "RESULT: FAIL" in capsys.readouterr().out


def test_main_receipt_written(mod, tmp_path, capsys):
    root, index = _workspace(tmp_path)
    receipt = tmp_path / "out" / "receipt.json"
    rc = mod.main(
        ["--path", "scripts/tool.py", "--registered-by", "e1", "--round", "1", "--reason", "x",
         "--index", str(index), "--root", str(root), "--apply", "--receipt", str(receipt)]
    )
    assert rc == 0
    payload = json.loads(receipt.read_text(encoding="utf-8"))
    assert payload["registered_by"] == "e1"
    assert len(payload["changes"]) == 2
    assert "已写入" in capsys.readouterr().out


def test_legacy_sha256_mapping_entry_is_revised_too(mod, tmp_path):
    """e320 那种形态：只登记在 entry['sha256'] 映射里，没有 artifacts 记录。"""
    root = tmp_path / "root"
    (root / "scripts").mkdir(parents=True)
    target = root / "scripts" / "tool.py"
    target.write_text("print('v3')\n", encoding="utf-8")
    index = root / "evidence-index.json"
    index.write_text(json.dumps({"entries": [{"id": "e320", "sha256": {"scripts/tool.py": "0" * 64}}]},
                                ensure_ascii=False, indent=2), encoding="utf-8")
    result = mod.plan(index, ["scripts/tool.py"], META, root=root)
    assert [(c["entry"], c["kind"]) for c in result["changes"]] == [("e320", "map")]
    mod.apply(index, result)
    data = json.loads(index.read_text(encoding="utf-8"))
    entry = data["entries"][0]
    assert entry["sha256"]["scripts/tool.py"] == _actual(target)[0]
    assert entry["sha256_revisions"][-1]["registered_by"] == "e999"
    assert entry["sha256_revisions"][-1]["sha256_previous"] == "0" * 64


def test_legacy_single_artifact_entry_is_revised(mod, tmp_path):
    """e330 形态：旧式单体 entry['artifact']，工具此前不覆盖（v1.1 批次 A 项 8）。"""
    root = tmp_path / "root"
    (root / "scripts").mkdir(parents=True)
    target = root / "scripts" / "tool.py"
    target.write_text("print('v3')\n", encoding="utf-8")
    index = root / "evidence-index.json"
    index.write_text(
        json.dumps(
            {"entries": [
                {"id": "e330", "artifact": {"path": "scripts/tool.py", "sha256": "0" * 64, "bytes": 999}}
            ]},
            ensure_ascii=False, indent=2),
        encoding="utf-8")
    result = mod.plan(index, ["scripts/tool.py"], META, root=root)
    assert [(c["entry"], c["kind"]) for c in result["changes"]] == [("e330", "single")]
    mod.apply(index, result)
    sha, size = _actual(target)
    artifact = json.loads(index.read_text(encoding="utf-8"))["entries"][0]["artifact"]
    assert artifact["sha256"] == sha
    assert artifact["bytes"] == size
    revisions = artifact["revisions"]
    assert revisions[-1]["sha256_previous"] == "0" * 64
    assert revisions[-1]["sha256_current"] == sha
    assert revisions[-1]["registered_by"] == "e999"
    assert "_raw_path" not in revisions[-1]


def test_apply_updates_every_dual_form_registration(mod, tmp_path):
    """e543/e557 形态：同一条目按正/反斜杠双形态登记，apply 必须两条都刷新（旧实现命中第一条即 break）。"""
    root = tmp_path / "root"
    (root / "scripts").mkdir(parents=True)
    target = root / "scripts" / "tool.py"
    target.write_text("print('v2')\n", encoding="utf-8")
    index = root / "evidence-index.json"
    index.write_text(
        json.dumps(
            {"entries": [
                {"id": "e543", "artifacts": [
                    {"path": "scripts/tool.py", "sha256": "0" * 64, "bytes": 999},
                    {"path": "scripts\\tool.py", "sha256": "0" * 64, "bytes": 999},
                ]}
            ]},
            ensure_ascii=False, indent=2),
        encoding="utf-8")
    result = mod.plan(index, ["scripts/tool.py"], META, root=root)
    assert len(result["changes"]) == 2
    mod.apply(index, result)
    sha, size = _actual(target)
    arts = json.loads(index.read_text(encoding="utf-8"))["entries"][0]["artifacts"]
    assert [a["sha256"] for a in arts] == [sha, sha]
    assert [a["bytes"] for a in arts] == [size, size]
    assert [len(a["revisions"]) for a in arts] == [1, 1]


def test_apply_updates_duplicate_registrations_same_raw_path(mod, tmp_path):
    """e118 形态：同一路径原样重复登记两次，两条都必须各刷一次、各追加一条修订。"""
    root = tmp_path / "root"
    (root / "scripts").mkdir(parents=True)
    target = root / "scripts" / "tool.py"
    target.write_text("print('v2')\n", encoding="utf-8")
    index = root / "evidence-index.json"
    index.write_text(
        json.dumps(
            {"entries": [
                {"id": "e118", "artifacts": [
                    {"path": "scripts/tool.py", "sha256": "0" * 64, "bytes": 999},
                    {"path": "scripts/tool.py", "sha256": "0" * 64, "bytes": 999},
                ]}
            ]},
            ensure_ascii=False, indent=2),
        encoding="utf-8")
    result = mod.plan(index, ["scripts/tool.py"], META, root=root)
    assert len(result["changes"]) == 2
    mod.apply(index, result)
    sha, size = _actual(target)
    arts = json.loads(index.read_text(encoding="utf-8"))["entries"][0]["artifacts"]
    assert [a["sha256"] for a in arts] == [sha, sha]
    assert [len(a["revisions"]) for a in arts] == [1, 1]
