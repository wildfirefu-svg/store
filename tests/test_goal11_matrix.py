from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("mod", ROOT / "scripts/check_goal11_matrix.py")
mod = importlib.util.module_from_spec(_spec)
assert _spec and _spec.loader
_spec.loader.exec_module(mod)

SEC0 = "## 0. 现行口径\n\n- residues_total: 56\n- residues_open: 20\n- latest_fullsuite: e323 = 3216\n- delivery_build: 20261105r126\n- delivery_payload: 491734fa…\n\n"
HEADER = "| # | 交付物 | 状态 | 实体 | 缺口 |\n|---|---|---|---|---|\n"


def _row(n: int, status: str, entity: str = "`docs/user/known-limitations.md`", gap: str = "缺干净机复核") -> str:
    return f"| {n} | 交付物 {n} | {status} | {entity} | {gap} |\n"


def _build(tmp_path: Path, rows: list[str], ids: list[str] | None = None) -> Path:
    base = tmp_path / mod.MATRIX.relative_to(mod.ROOT).parent
    base.mkdir(parents=True, exist_ok=True)
    (base / "goal-11-deliverable-matrix.md").write_text(SEC0 + HEADER + "".join(rows), encoding="utf-8")
    (tmp_path / "docs/user").mkdir(parents=True, exist_ok=True)
    (tmp_path / "docs/user/known-limitations.md").write_text("# KL\n", encoding="utf-8")
    (base / "evidence-index.json").write_text(
        json.dumps({"entries": [{"id": i} for i in (ids or [])]}, ensure_ascii=False), encoding="utf-8"
    )
    return tmp_path


def _all_rows(status: str = "部分") -> list[str]:
    return [_row(i, status) for i in range(1, 12)]


def test_eleven_rows_pass(tmp_path):
    problems, facts = mod.check(_build(tmp_path, _all_rows()))
    assert problems == []
    assert facts["rows"] == 11 and facts["status_counts"]["部分"] == 11


def test_missing_section_zero_fails(tmp_path):
    root = _build(tmp_path, _all_rows())
    m = root / mod.MATRIX.relative_to(mod.ROOT)
    m.write_text(m.read_text(encoding="utf-8").replace("## 0. 现行口径", "## 说明"), encoding="utf-8")
    problems, _ = mod.check(root)
    assert any("§0" in p for p in problems)


def test_row_count_must_be_eleven(tmp_path):
    problems, facts = mod.check(_build(tmp_path, _all_rows()[:10]))
    assert any("行数为 10" in p for p in problems)
    assert facts["rows"] == 10


def test_duplicate_number_fails(tmp_path):
    rows = _all_rows()[:10] + [_row(10, "部分")]
    problems, _ = mod.check(_build(tmp_path, rows))
    assert any("编号重复" in p for p in problems)


def test_missing_number_fails(tmp_path):
    rows = [_row(i, "部分") for i in range(1, 12) if i != 7] + [_row(12, "部分")]
    problems, _ = mod.check(_build(tmp_path, rows))
    assert any("缺少编号" in p and "7" in p for p in problems)


def test_illegal_status_word_fails(tmp_path):
    rows = _all_rows()
    rows[3] = _row(4, "差不多")
    problems, _ = mod.check(_build(tmp_path, rows))
    assert any("状态词非法" in p for p in problems)


def test_partial_requires_gap(tmp_path):
    rows = _all_rows()
    rows[2] = _row(3, "部分", gap="")
    problems, _ = mod.check(_build(tmp_path, rows))
    assert any("却沒写缺口" in p or "却没写缺口" in p for p in problems)


def test_present_requires_entity(tmp_path):
    rows = _all_rows()
    rows[7] = _row(8, "已具备", entity="")
    problems, _ = mod.check(_build(tmp_path, rows))
    assert any("实体列为空" in p for p in problems)


def test_missing_file_path_fails(tmp_path):
    rows = _all_rows()
    rows[0] = _row(1, "部分", entity="`docs/user/not-a-real-file.md`")
    problems, facts = mod.check(_build(tmp_path, rows))
    assert any("实体不存在" in p for p in problems)
    assert facts["paths_missing"] == ["docs/user/not-a-real-file.md"]


def test_evidence_id_must_be_in_ledger(tmp_path):
    rows = _all_rows()
    rows[2] = _row(3, "部分", entity="`evidence/e999`")
    problems, _ = mod.check(_build(tmp_path, rows, ids=["e001"]))
    assert any("实体不存在：evidence/e999" in p for p in problems)


def test_evidence_id_present_in_ledger_ok(tmp_path):
    rows = _all_rows()
    rows[2] = _row(3, "部分", entity="`evidence/e001`")
    problems, _ = mod.check(_build(tmp_path, rows, ids=["e001"]))
    assert problems == []


def test_four_column_row_fails(tmp_path):
    rows = _all_rows()
    rows[4] = "| 5 | 交付物 5 | 部分 | `docs/user/known-limitations.md` |\n"
    problems, _ = mod.check(_build(tmp_path, rows))
    assert any("行格式异常" in p for p in problems)


def test_main_json_and_exit_code(tmp_path):
    root = _build(tmp_path, _all_rows()[:9])
    out = tmp_path / "o.json"
    rc = mod.main(["--root", str(root), "--json-out", str(out)])
    assert rc == 2
    assert json.loads(out.read_text(encoding="utf-8"))["ok"] is False


def test_real_repository_passes():
    problems, facts = mod.check(ROOT)
    assert problems == [], problems
    assert facts["rows"] == 11
