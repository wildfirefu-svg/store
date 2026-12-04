"""`scripts/check_qs_evidence_index.py` 的负例与正例。

门本身只核「Q1–Q8 / S1–S10 的原始证据是否可追」（行在、引用 id 在台账、产物在盘）。
这些测试必须证明它**会拒绝**：缺行、重复行、越界编号、没引用 id、引用不存在的 id、
引用产物不在盘上的 id、以及指向不存在文件的证据路径。
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACCEPT = "docs/acceptance/software-delivery/r13-2026-10-22"


def _load():
    spec = importlib.util.spec_from_file_location(
        'check_qs_evidence_index', ROOT / 'scripts/check_qs_evidence_index.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


g = _load()
g_real = g.check


def _build(tmp_path, *, q_rows=None, s_rows=None, entries=None, drop_q=None,
           dup_q=None, no_id_q=None, extra_q=None, q_path_extra=None):
    acc = tmp_path / ACCEPT
    acc.mkdir(parents=True, exist_ok=True)
    q = q_rows if q_rows is not None else [f"| Q{i} 判据 | 说明 e100 |" for i in range(1, 9)]
    s = s_rows if s_rows is not None else [f"| S{i} | 说明 e100 |" for i in range(1, 11)]
    if drop_q:
        q = [r for r in q if not r.startswith(f"| {drop_q} ")]
    if dup_q:
        q = q + [next(r for r in q if r.startswith(f"| {dup_q} "))]
    if no_id_q:
        q = [("| " + no_id_q + " 判据 | 没有引用任何证据 |" if r.startswith(f"| {no_id_q} ") else r)
             for r in q]
    if extra_q:
        q = q + [f"| Q{extra_q} 越界 | 说明 e100 |"]
    if q_path_extra:
        q = [r.replace("说明 e100", f"说明 e100 见 `{q_path_extra}`") if r.startswith("| Q1 ")
             else r for r in q]
    (acc / "quality-gates.md").write_text("\n".join(q) + "\n", encoding="utf-8")
    (acc / "stability-evidence-map.md").write_text("\n".join(s) + "\n", encoding="utf-8")
    if entries is None:
        art = acc / "artifact.json"
        art.write_text("{}", encoding="utf-8")
        entries = [{"id": "e100", "title": "t", "artifacts": [
            {"path": str(art.relative_to(ROOT)) if art.is_relative_to(ROOT) else "x"}]}]
        # artifact 必须在仓库根下才可解析；改用 root 相对路径
        entries[0]["artifacts"][0]["path"] = (
            art.relative_to(tmp_path) if art.is_relative_to(tmp_path) else "artifact.json").as_posix()
    (acc / "evidence-index.json").write_text(
        json.dumps({"entries": entries}, ensure_ascii=False), encoding="utf-8")
    return tmp_path


def test_real_repository_passes():
    problems, facts = g.check()
    assert problems == []
    assert facts["q_rows"] == 8 and facts["s_rows"] == 10
    assert facts["ids_unknown"] == 0 and facts["ledger_entries"] > 400


def test_missing_q_row_fails(tmp_path):
    root = _build(tmp_path, drop_q="Q4")
    problems, _ = g.check(root)
    assert any("缺行" in p and "Q4" in p for p in problems)


def test_duplicate_q_row_fails(tmp_path):
    root = _build(tmp_path, dup_q="Q2")
    problems, _ = g.check(root)
    assert any("重复行" in p and "Q2" in p for p in problems)


def test_out_of_range_row_fails(tmp_path):
    root = _build(tmp_path, extra_q=9)
    problems, _ = g.check(root)
    assert any("越界编号" in p for p in problems)


def test_row_without_evidence_id_fails(tmp_path):
    root = _build(tmp_path, no_id_q="Q5")
    problems, _ = g.check(root)
    assert any("Q5 未引用任何证据 id" in p for p in problems)


def test_unknown_evidence_id_fails(tmp_path):
    root = _build(tmp_path, entries=[{"id": "e100", "title": "t",
                                      "artifacts": [{"path": "artifact.json"}]}])
    (root / ACCEPT / "artifact.json").write_text("{}", encoding="utf-8")
    (root / ACCEPT / "quality-gates.md").write_text(
        "\n".join([f"| Q{i} 判据 | 说明 e100 |" for i in range(1, 8)] +
                  ["| Q8 判据 | 说明 e999 |"]) + "\n", encoding="utf-8")
    problems, facts = g.check(root)
    assert any("不存在的证据 id" in p and "e999" in p for p in problems)
    assert facts["ids_unknown"] == 1


def test_evidence_with_no_artifact_on_disk_fails(tmp_path):
    root = _build(tmp_path, entries=[{"id": "e100", "title": "t",
                                      "artifacts": [{"path": "nope/missing.json"}]}])
    problems, _ = g.check(root)
    assert any("没有任何产物在盘上" in p for p in problems)


def test_evidence_path_in_row_must_exist(tmp_path):
    root = _build(tmp_path, q_path_extra="evidence/e404-raw/does-not-exist.json")
    problems, _ = g.check(root)
    assert any("引用的证据文件不存在" in p for p in problems)


def test_missing_s_row_fails(tmp_path):
    root = _build(tmp_path)
    acc = root / ACCEPT
    rows = [f"| S{i} | 说明 e100 |" for i in range(1, 10)]
    (acc / "stability-evidence-map.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    problems, _ = g.check(root)
    assert any("缺行" in p and "S10" in p for p in problems)


def test_entries_not_list_is_an_error(tmp_path):
    root = _build(tmp_path)
    (root / ACCEPT / "evidence-index.json").write_text('{"entries": 7}', encoding="utf-8")
    import pytest
    with pytest.raises(ValueError):
        g.check(root)


def test_json_out_written(tmp_path):
    out = tmp_path / "o.json"
    rc = g.main(["--json-out", str(out)])
    assert rc == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["q_rows"] == 8 and data["s_rows"] == 10 and data["problems"] == []


def test_main_reports_failure_with_exit_code(tmp_path, monkeypatch, capsys):
    root = _build(tmp_path, drop_q="Q1")
    monkeypatch.setattr(g, "check", lambda *a, **k: g_real(root))
    rc = g.main([])
    assert rc == 1
    assert "RESULT: FAIL" in capsys.readouterr().out
