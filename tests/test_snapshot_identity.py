"""工作树身份快照的机械行为：逐文件哈希、总摘要、比对差异。"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import snapshot_identity as si  # noqa: E402


def _tree(root: Path, files: dict[str, str]) -> Path:
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))
    return root


def _snap(root: Path) -> dict:
    return si.build(root, use_git=False)


def _write(root: Path, out: Path) -> dict:
    assert si.main(["--root", str(root), "--no-git", "--out", str(out)]) == 0
    return json.loads(out.read_text(encoding="utf-8"))


def test_snapshot_records_bytes_and_sha(tmp_path):
    tree = _tree(tmp_path / "tree", {"a.py": "print(1)\n", "sub/b.txt": "x"})
    snap = _snap(tree)
    paths = [e["path"] for e in snap["entries"]]
    assert paths == sorted(paths) == ["a.py", "sub/b.txt"]
    assert snap["schema"] == "worktree-identity@1"
    assert snap["meta"]["file_count"] == 2
    assert snap["meta"]["total_bytes"] == len("print(1)\n") + 1
    assert len(snap["meta"]["tree_sha256"]) == 64


def test_tree_digest_changes_when_content_changes(tmp_path):
    tree = _tree(tmp_path / "tree", {"a.py": "one\n"})
    first = _snap(tree)["meta"]["tree_sha256"]
    (tree / "a.py").write_bytes(b"two\n")
    assert first != _snap(tree)["meta"]["tree_sha256"]


def test_check_passes_on_identical_tree(tmp_path):
    tree = _tree(tmp_path / "tree", {"a.py": "one\n"})
    base = tmp_path / "base.json"
    _write(tree, base)
    assert si.main(["--root", str(tree), "--no-git", "--check", str(base)]) == 0


def test_check_reports_modified_file(tmp_path, capsys):
    tree = _tree(tmp_path / "tree", {"a.py": "one\n"})
    base = tmp_path / "base.json"
    _write(tree, base)
    (tree / "a.py").write_bytes(b"two\n")
    assert si.main(["--root", str(tree), "--no-git", "--check", str(base)]) == 1
    out = capsys.readouterr().out
    assert "改动 1 个文件" in out and "a.py" in out and "RESULT: FAIL" in out


def test_check_reports_added_and_removed(tmp_path, capsys):
    tree = _tree(tmp_path / "tree", {"a.py": "one\n", "b.py": "two\n"})
    base = tmp_path / "base.json"
    _write(tree, base)
    (tree / "b.py").unlink()
    (tree / "c.py").write_bytes(b"three\n")
    assert si.main(["--root", str(tree), "--no-git", "--check", str(base)]) == 1
    out = capsys.readouterr().out
    assert "新增 1 个文件" in out and "c.py" in out
    assert "删除 1 个文件" in out and "b.py" in out


def test_check_rejects_schema_mismatch(tmp_path):
    tree = _tree(tmp_path / "tree", {"a.py": "one\n"})
    base = tmp_path / "base.json"
    doc = _write(tree, base)
    doc["schema"] = "worktree-identity@0"
    base.write_text(json.dumps(doc), encoding="utf-8")
    assert si.main(["--root", str(tree), "--no-git", "--check", str(base)]) == 1


def test_walk_skips_runtime_dirs(tmp_path):
    tree = _tree(
        tmp_path / "tree",
        {"a.py": "one\n", "dist/x.txt": "d", "__pycache__/y.pyc": "p", ".venv/z.py": "v"},
    )
    assert [e["path"] for e in _snap(tree)["entries"]] == ["a.py"]
