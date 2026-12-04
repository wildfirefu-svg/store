"""Tests for scripts/check_quality_gates_numbers.py (QG rows + goal-11 matrix block)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load():
    spec = importlib.util.spec_from_file_location(
        "check_quality_gates_numbers", ROOT / "scripts" / "check_quality_gates_numbers.py"
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _fixture(tmp_path: Path) -> tuple[Path, Path, Path]:
    """Build a minimal acc dir + QG + matrix whose numbers all agree."""
    acc = tmp_path / "docs" / "acceptance" / "software-delivery" / "r13-test"
    (acc / "evidence").mkdir(parents=True)
    manifest = {
        "bundle": {"exe_sha256": "a" * 64, "exe_bytes": 1234567},
        "installer": {
            "sha256": "b" * 64,
            "test_variant_sha256": "c" * 64,
            "build_id": "20261105r999",
        },
    }
    (acc / "release-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (acc / "evidence" / "e1.json").write_text(
        json.dumps({"result": {"passed": 11, "failed": 2}}), encoding="utf-8"
    )
    baseline = {
        "evidence_id": "e1",
        "receipt": {"path": "docs/acceptance/software-delivery/r13-test/evidence/e1.json"},
    }
    (acc / "fullsuite-baseline.json").write_text(json.dumps(baseline), encoding="utf-8")
    (acc / "evidence-index.json").write_text(
        json.dumps({"entries": [
            {"id": "e1"},
            {"id": "e2"},
            {"id": "e354", "result": {"levels": {"literal": 10855, "chapter_confirmed": 116,
                                                 "locator": 13, "multi": 4, "unresolved": 322,
                                                 "total": 11310}}},
            {"id": "e355", "result": {"reproduced_values": {"rejected_nonempty": 56,
                                                            "false_reject_proxy_rate": 0.7273}}},
        ]}), encoding="utf-8"
    )
    (acc / "evidence" / "e310-q2-identity-supply.json").write_text(
        json.dumps({"identities": 4326, "non_overlapping": 4215}), encoding="utf-8"
    )
    (acc / "stability-obligation-assertion-map.md").write_text(
        "| 子句 | 内容 | 判定 | 依据 |\n"
        "| --- | --- | --- | --- |\n"
        "| S1-1 | 同条件重复请求 | C | `tests/test_x.py:1` | 进程内 |\n"
        "| S1-2 | 版本不可变 | C | `tests/test_x.py:2` | 进程内 |\n",
        encoding="utf-8",
    )
    (acc / "residue-registry.json").write_text(
        json.dumps(
            {
                "items": [
                    {"id": "R-01", "status": "resolved"},
                    {"id": "R-02", "status": "open"},
                    {"id": "R-03", "status": "open"},
                ]
            }
        ),
        encoding="utf-8",
    )
    qg = tmp_path / "quality-gates.md"
    qg.write_text(
        "| Q2 规则与依据 | 部分 | e310 盘点 4,326 身份 / 4,215 候选 |\n"
        "| Q3 引用与事实 | 部分 | 11,310/11,310 逐字；literal 10,855；unresolved 322 |\n"
        "| Q4 矛盾与不确定性 | 部分 | e355 非空阻断 56、代理误拒率 0.7273 |\n"
        "| Q5 稳定与复用 | 全 C | 映射表 2 个子句全部 C |\n"
        "| Q7 全量 | 部分 | e1 = 11 passed / 2 failed |\n"
        "| Q8 交付 | 部分 | r999 载荷 `aaaaaaaa…`（1,234,567 B）、default `bbbbbbbb…` / "
        "noreg `cccccccc…` |\n",
        encoding="utf-8",
    )
    matrix = tmp_path / "matrix.md"
    matrix.write_text(
        "# 交付矩阵\n\n## 0. 现行口径\n\n"
        "- entries: 2（末条 e2）\n"
        "- residues_total: 3\n"
        "- residues_open: 2\n"
        "- latest_fullsuite: e1 = 11 passed / 2 failed\n"
        "- delivery_build: 20261105r999\n"
        "- delivery_payload: aaaaaaaa…\n\n| # | 交付物 |\n",
        encoding="utf-8",
    )
    return acc, qg, matrix


def test_real_repository_bindings_hold():
    module = _load()
    assert module.check(module.ACC_DEFAULT, module.QG_DEFAULT) == []
    assert module.check_matrix(module.ACC_DEFAULT, module.ACC_DEFAULT / "goal-11-deliverable-matrix.md") == []


def test_pinned_baseline_mismatch_is_reported(tmp_path: Path):
    module = _load()
    acc, qg, matrix = _fixture(tmp_path)
    qg.write_text(
        qg.read_text(encoding="utf-8").replace("e1 = 11 passed / 2 failed", "e1 = 99 passed"),
        encoding="utf-8",
    )
    problems = module.check(acc, qg)
    assert any("Q7" in p and "计数" in p for p in problems)


def test_missing_pinned_evidence_id_is_reported(tmp_path: Path):
    module = _load()
    acc, qg, matrix = _fixture(tmp_path)
    qg.write_text(
        qg.read_text(encoding="utf-8").replace("| Q7 全量 | 部分 | e1", "| Q7 全量 | 部分 |"),
        encoding="utf-8",
    )
    problems = module.check(acc, qg)
    assert any("pinned baseline" in p for p in problems)


def test_manifest_change_breaks_q8_binding(tmp_path: Path):
    module = _load()
    acc, qg, matrix = _fixture(tmp_path)
    manifest = json.loads((acc / "release-manifest.json").read_text(encoding="utf-8"))
    manifest["installer"]["build_id"] = "20261105r1000"
    (acc / "release-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    problems = module.check(acc, qg)
    assert any("build id" in p for p in problems)


def test_retracted_conclusion_cannot_reappear(tmp_path: Path):
    module = _load()
    acc, qg, matrix = _fixture(tmp_path)
    qg.write_text(
        qg.read_text(encoding="utf-8").replace("| Q7 全量 | 部分 |", "| Q7 全量 | 部分 | 四个失败是同一漂移的四个症状"),
        encoding="utf-8",
    )
    problems = module.check(acc, qg)
    assert any("已撤回" in p for p in problems)


def test_matrix_stale_number_is_reported(tmp_path: Path):
    module = _load()
    acc, qg, matrix = _fixture(tmp_path)
    matrix.write_text(
        matrix.read_text(encoding="utf-8").replace("- residues_open: 2", "- residues_open: 1"),
        encoding="utf-8",
    )
    problems = module.check_matrix(acc, matrix)
    assert any("未关闭残余数" in p for p in problems)


def test_missing_source_returns_nonzero(tmp_path: Path, capsys):
    module = _load()
    acc, qg, matrix = _fixture(tmp_path)
    (acc / "release-manifest.json").unlink()
    assert module.main(["--acc-dir", str(acc), "--quality-gates", str(qg), "--matrix", str(matrix)]) == 1
    assert "无源可核" in capsys.readouterr().out


def _qrows_problems(module, acc: Path, qg: Path) -> list[str]:
    return module.check_q_rows(acc, qg.read_text(encoding="utf-8"))


def test_q2_identity_count_drift_is_reported(tmp_path: Path):
    module = _load()
    acc, qg, _matrix = _fixture(tmp_path)
    assert _qrows_problems(module, acc, qg) == []
    qg.write_text(qg.read_text(encoding="utf-8").replace("4,326", "4,300"), encoding="utf-8")
    assert any(p.startswith("Q2") for p in _qrows_problems(module, acc, qg))


def test_q2_missing_source_is_reported(tmp_path: Path):
    module = _load()
    acc, qg, _matrix = _fixture(tmp_path)
    (acc / "evidence" / "e310-q2-identity-supply.json").unlink()
    assert any("e310" in p for p in _qrows_problems(module, acc, qg))


def test_q3_levels_drift_is_reported(tmp_path: Path):
    module = _load()
    acc, qg, _matrix = _fixture(tmp_path)
    index = json.loads((acc / "evidence-index.json").read_text(encoding="utf-8"))
    index["entries"][2]["result"]["levels"]["literal"] = 10850
    (acc / "evidence-index.json").write_text(json.dumps(index), encoding="utf-8")
    assert any(p.startswith("Q3") for p in _qrows_problems(module, acc, qg))


def test_q4_proxy_rate_drift_is_reported(tmp_path: Path):
    module = _load()
    acc, qg, _matrix = _fixture(tmp_path)
    text = qg.read_text(encoding="utf-8").replace("0.7273", "0.7000")
    qg.write_text(text, encoding="utf-8")
    assert any(p.startswith("Q4") for p in _qrows_problems(module, acc, qg))


def test_q5_clause_count_drift_is_reported(tmp_path: Path):
    module = _load()
    acc, qg, _matrix = _fixture(tmp_path)
    qg.write_text(qg.read_text(encoding="utf-8").replace("2 个子句", "3 个子句"), encoding="utf-8")
    assert any(p.startswith("Q5") for p in _qrows_problems(module, acc, qg))
