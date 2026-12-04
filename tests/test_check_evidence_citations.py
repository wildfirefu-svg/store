from __future__ import annotations

import json
from pathlib import Path

import pytest

import scripts.check_evidence_citations as gate


def _acc(tmp_path: Path, docs: dict[str, str]) -> Path:
    acc = tmp_path / "docs" / "acceptance" / "software-delivery" / "r13-2026-10-22"
    acc.mkdir(parents=True, exist_ok=True)
    (acc / "evidence").mkdir(exist_ok=True)
    for name, body in docs.items():
        (acc / name).write_text(body, encoding="utf-8")
    for name in gate.LIVE_DOCS:
        if not (acc / name).exists():
            (acc / name).write_text("no citations here\n", encoding="utf-8")
    return acc


def _index(acc: Path, paths: list[str]) -> None:
    entries = [{"id": "e1", "artifacts": [{"path": p, "sha256": "0" * 64, "bytes": 1} for p in paths]}]
    (acc / "evidence-index.json").write_text(json.dumps({"entries": entries}, indent=2), encoding="utf-8")


def _evidence(acc: Path, rel: str) -> None:
    target = acc / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("x\n", encoding="utf-8")


def _run(tmp_path: Path, acc: Path) -> tuple[int, str]:
    import contextlib
    import io

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = gate.main(["--acc", str(acc), "--root", str(tmp_path)])
    return code, buf.getvalue()


def test_registered_citation_passes(tmp_path: Path) -> None:
    acc = _acc(tmp_path, {"status.md": "见 `evidence/e1-a.txt`\n"})
    _evidence(acc, "evidence/e1-a.txt")
    _index(acc, [str((acc / "evidence/e1-a.txt").relative_to(tmp_path).as_posix())])
    code, out = _run(tmp_path, acc)
    assert code == 0, out
    assert "unregistered=0" in out


def test_cited_but_unregistered_fails(tmp_path: Path) -> None:
    acc = _acc(tmp_path, {"status.md": "见 `evidence/e2-b.txt`\n"})
    _evidence(acc, "evidence/e2-b.txt")
    _index(acc, [])
    code, out = _run(tmp_path, acc)
    assert code == 1
    assert "unregistered=1" in out
    assert "e2-b.txt" in out


def test_citation_without_file_is_counted_not_forced(tmp_path: Path) -> None:
    # A command example such as --json-out evidence/e9-x.json is not a claim.
    acc = _acc(tmp_path, {"status.md": "--json-out evidence/e9-x.json\n"})
    _index(acc, [])
    code, out = _run(tmp_path, acc)
    assert code == 0, out
    assert "unresolved=1" in out


def test_glob_and_bare_dir_are_not_citations(tmp_path: Path) -> None:
    acc = _acc(tmp_path, {"status.md": "`evidence/e3-raw/gate-battery.*` 与 `evidence/e136`\n"})
    _index(acc, [])
    code, out = _run(tmp_path, acc)
    assert code == 0, out
    assert "citations=0" in out


def test_missing_live_document_is_a_problem(tmp_path: Path) -> None:
    acc = _acc(tmp_path, {})
    (acc / "status.md").unlink()
    _index(acc, [])
    code, out = _run(tmp_path, acc)
    assert code == 1
    assert "现存文档缺失" in out


def test_non_evidence_paths_ignored(tmp_path: Path) -> None:
    acc = _acc(tmp_path, {"status.md": "见 `docs/user/known-limitations.md` 与 `scripts/x.py`\n"})
    _index(acc, [])
    code, out = _run(tmp_path, acc)
    assert code == 0, out
    assert "citations=0" in out


def test_absolute_docs_prefix_citation(tmp_path: Path) -> None:
    acc = _acc(tmp_path, {"decisions.md": "见 docs/acceptance/software-delivery/r13-2026-10-22/evidence/e4-c.json\n"})
    _evidence(acc, "evidence/e4-c.json")
    _index(acc, [f"docs/acceptance/software-delivery/r13-2026-10-22/evidence/e4-c.json"])
    code, out = _run(tmp_path, acc)
    assert code == 0, out


def test_two_docs_citing_same_file_counted_once(tmp_path: Path) -> None:
    acc = _acc(tmp_path, {"status.md": "`evidence/e5-d.txt`\n", "decisions.md": "`evidence/e5-d.txt`\n"})
    _evidence(acc, "evidence/e5-d.txt")
    _index(acc, ["docs/acceptance/software-delivery/r13-2026-10-22/evidence/e5-d.txt"])
    code, out = _run(tmp_path, acc)
    assert code == 0, out
    assert "citations=2" in out


@pytest.mark.parametrize("doc", ["status.md", "decisions.md"])
def test_registration_is_per_path_not_per_document(tmp_path: Path, doc: str) -> None:
    acc = _acc(tmp_path, {doc: "`evidence/e6-e.log`\n"})
    _evidence(acc, "evidence/e6-e.log")
    _index(acc, ["docs/acceptance/software-delivery/r13-2026-10-22/evidence/other.log"])
    code, _ = _run(tmp_path, acc)
    assert code == 1
