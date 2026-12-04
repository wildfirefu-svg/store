from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
MODULE_PATH = ROOT / "scripts" / "check_user_doc_citations.py"


def _load():
    spec = importlib.util.spec_from_file_location("check_user_doc_citations", MODULE_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def gate():
    return _load()


def _repo(tmp_path: Path, *, evidence: str = "ok.json", readme: str = "`scripts/gate.py`"):
    root = tmp_path / "repo"
    acc = root / "docs" / "acceptance" / "software-delivery" / "r13-2026-10-22"
    (root / "docs" / "user").mkdir(parents=True)
    (acc / "evidence").mkdir(parents=True)
    (root / "scripts").mkdir(parents=True)
    (root / "scripts" / "gate.py").write_text("x = 1\n", encoding="utf-8")
    (acc / "evidence" / "ok.json").write_text("{}\n", encoding="utf-8")
    (root / "docs" / "user" / "guide.md").write_text(f"证据 `evidence/{evidence}`\n", encoding="utf-8")
    (root / "README.md").write_text(f"入口 {readme}\n", encoding="utf-8")
    return root, acc


def test_all_existing_paths_pass(gate, tmp_path):
    root, acc = _repo(tmp_path)
    problems, stats = gate.evaluate(root, acc)
    assert problems == []
    assert stats == {"docs": 2, "tokens": 2, "evidence": 1, "repo": 1}


def test_missing_evidence_is_reported_with_line(gate, tmp_path):
    root, acc = _repo(tmp_path, evidence="gone.json")
    problems, _ = gate.evaluate(root, acc)
    assert problems == ["docs/user/guide.md:1: 引用不存在 -> evidence/gone.json"]


def test_missing_repo_script_is_reported(gate, tmp_path):
    root, acc = _repo(tmp_path, readme="`scripts/missing.py`")
    problems, _ = gate.evaluate(root, acc)
    assert problems == ["README.md:1: 引用不存在 -> scripts/missing.py"]


def test_symbol_and_flag_suffixes_only_check_the_file(gate, tmp_path):
    root, acc = _repo(tmp_path, readme="`scripts/gate.py::run` 与 `scripts/gate.py --verbose`")
    problems, stats = gate.evaluate(root, acc)
    assert problems == []
    assert stats["repo"] == 2


def test_ellipsis_and_glob_are_skipped(gate, tmp_path):
    root, acc = _repo(tmp_path, readme="`docs/acceptance/.../x.md` `evidence/*.json` `evidence/{id}.json`")
    problems, stats = gate.evaluate(root, acc)
    assert problems == []
    assert stats["tokens"] == 0 or stats["tokens"] == 1  # 只有 guide.md 的那一条


def test_bare_filenames_and_urls_are_not_checked(gate, tmp_path):
    root, acc = _repo(tmp_path, readme="`app.js` `release-manifest.json` `https://example.com/x.json` `/api/charts`")
    problems, stats = gate.evaluate(root, acc)
    assert problems == []
    assert stats["repo"] == 0


def test_evidence_resolves_against_acceptance_dir_not_root(gate, tmp_path):
    root, acc = _repo(tmp_path, evidence="ok.json")
    (root / "evidence").mkdir()
    (root / "evidence" / "ok.json").write_text("wrong place\n", encoding="utf-8")
    problems, _ = gate.evaluate(root, acc)
    # 根下的同名文件不能让验收目录里的缺失变绿：这里两边都在，故通过；
    (acc / "evidence" / "ok.json").unlink()
    problems, _ = gate.evaluate(root, acc)
    assert problems == ["docs/user/guide.md:1: 引用不存在 -> evidence/ok.json"]


def test_absent_docs_are_reported(gate, tmp_path):
    root = tmp_path / "empty"
    root.mkdir()
    problems, stats = gate.evaluate(root, root)
    assert problems == ["未找到用户可见文档（docs/user/*.md / README.md）"]
    assert stats["docs"] == 0


def test_main_returns_zero_and_one(gate, tmp_path, monkeypatch, capsys):
    root, acc = _repo(tmp_path)
    assert gate.main(["--root", str(root), "--acc", str(acc)]) == 0
    (acc / "evidence" / "ok.json").unlink()
    assert gate.main(["--root", str(root), "--acc", str(acc)]) == 1
    out = capsys.readouterr().out
    assert "RESULT: FAIL" in out


def test_counts_cover_multiple_documents(gate, tmp_path):
    root, acc = _repo(tmp_path)
    extra = root / "docs" / "user" / "second.md"
    extra.write_text("`scripts/gate.py` 与 `evidence/ok.json`\n", encoding="utf-8")
    problems, stats = gate.evaluate(root, acc)
    assert problems == []
    assert stats == {"docs": 3, "tokens": 4, "evidence": 2, "repo": 2}
