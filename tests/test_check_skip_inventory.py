from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GATE = ROOT / "scripts/check_skip_inventory.py"

HEADER = (
    "| 位置 | 跳过条件 | 被跳过的义务 | 替代覆盖 | 残留 |\n"
    "|---|---|---|---|---|\n"
)


def _acc(root: Path) -> Path:
    acc = root / "docs/acceptance/software-delivery/r13-2026-10-22"
    acc.mkdir(parents=True, exist_ok=True)
    return acc


def _site(root: Path, rel: str, func: str, cond: str = "'needs thing'") -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "import pytest\n\n\ndef " + func + "():\n    pytest.skip(" + cond + ")\n",
        encoding="utf-8",
    )


def _write(root: Path, rows: str, *, index_ids=("e1",), residues=None) -> None:
    acc = _acc(root)
    (acc / "tests-skip-inventory.md").write_text(
        "# 跳过点清单\n\n" + HEADER + rows, encoding="utf-8"
    )
    (acc / "evidence-index.json").write_text(
        json.dumps({"entries": [{"id": i} for i in index_ids]}, ensure_ascii=False), encoding="utf-8"
    )
    (acc / "residue-registry.json").write_text(
        json.dumps({"items": residues or [{"id": "R-41", "status": "open"}]}, ensure_ascii=False),
        encoding="utf-8",
    )


def run(root: Path) -> tuple[int, str]:
    # Windows：管道下子进程默认按 cp936 输出，本测试按 UTF-8 解码 → 中文断言必假失败。
    # 只对本子进程临时设 PYTHONIOENCODING，不改外层进程环境。
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    proc = subprocess.run(
        [sys.executable, str(GATE), "--root", str(root)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    return proc.returncode, proc.stdout + proc.stderr


def test_consistent_inventory_passes(tmp_path):
    _site(tmp_path, "tests/test_a.py", "test_one")
    _write(tmp_path, "| `tests/test_a.py::test_one` | needs thing | 某条义务 | 无 | R-41 |\n")
    code, out = run(tmp_path)
    assert code == 0, out
    assert "no_alternative=1" in out
    assert "RESULT: PASS" in out


def test_missing_row_for_site_fails(tmp_path):
    _site(tmp_path, "tests/test_a.py", "test_one")
    _write(tmp_path, "")
    code, out = run(tmp_path)
    assert code == 1
    assert "有跳过点但清单里没有这一行" in out


def test_stale_row_fails(tmp_path):
    _site(tmp_path, "tests/test_a.py", "test_one")
    _write(
        tmp_path,
        "| `tests/test_a.py::test_one` | needs thing | 某条义务 | 无 | R-41 |\n"
        "| `tests/test_a.py::test_gone` | needs thing | 某条义务 | 无 | R-41 |\n",
    )
    code, out = run(tmp_path)
    assert code == 1
    assert "没有对应的跳过点" in out


def test_two_sites_in_one_function_need_two_rows(tmp_path):
    path = tmp_path / "tests/test_a.py"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "import pytest\n\n\ndef test_one():\n    pytest.skip('a')\n    pytest.skip('b')\n",
        encoding="utf-8",
    )
    _write(tmp_path, "| `tests/test_a.py::test_one` | a | 某条义务 | 无 | R-41 |\n")
    code, out = run(tmp_path)
    assert code == 1, out
    assert "test_one#2" in out


def test_empty_condition_column_fails(tmp_path):
    _site(tmp_path, "tests/test_a.py", "test_one")
    _write(tmp_path, "| `tests/test_a.py::test_one` | -- | 某条义务 | 无 | R-41 |\n")
    code, out = run(tmp_path)
    assert code == 1
    assert "没写清" in out


def test_no_alternative_requires_open_residue(tmp_path):
    _site(tmp_path, "tests/test_a.py", "test_one")
    _write(tmp_path, "| `tests/test_a.py::test_one` | needs thing | 某条义务 | 无 | - |\n")
    code, out = run(tmp_path)
    assert code == 1
    assert "没点名残留号" in out


def test_resolved_residue_cannot_back_no_alternative(tmp_path):
    _site(tmp_path, "tests/test_a.py", "test_one")
    _write(
        tmp_path,
        "| `tests/test_a.py::test_one` | needs thing | 某条义务 | 无 | R-41 |\n",
        residues=[{"id": "R-41", "status": "resolved"}],
    )
    code, out = run(tmp_path)
    assert code == 1
    assert "已结案" in out


def test_unknown_residue_fails(tmp_path):
    _site(tmp_path, "tests/test_a.py", "test_one")
    _write(tmp_path, "| `tests/test_a.py::test_one` | needs thing | 某条义务 | 无 | R-99 |\n")
    code, out = run(tmp_path)
    assert code == 1
    assert "不在 residue-registry.json" in out


def test_path_replacement_must_exist(tmp_path):
    _site(tmp_path, "tests/test_a.py", "test_one")
    _write(tmp_path, "| `tests/test_a.py::test_one` | needs thing | 某条义务 | tests/test_b.py | - |\n")
    code, out = run(tmp_path)
    assert code == 1
    assert "替代覆盖路径不存在" in out


def test_evidence_replacement_must_be_in_ledger(tmp_path):
    _site(tmp_path, "tests/test_a.py", "test_one")
    _write(tmp_path, "| `tests/test_a.py::test_one` | needs thing | 某条义务 | e999 | - |\n")
    code, out = run(tmp_path)
    assert code == 1
    assert "不在证据台账里" in out


def test_alternative_with_residue_is_contradictory(tmp_path):
    _site(tmp_path, "tests/test_a.py", "test_one")
    _write(tmp_path, "| `tests/test_a.py::test_one` | needs thing | 某条义务 | e1 | R-41 |\n")
    code, out = run(tmp_path)
    assert code == 1
    assert "残留列应为" in out


def test_duplicate_row_fails(tmp_path):
    _site(tmp_path, "tests/test_a.py", "test_one")
    row = "| `tests/test_a.py::test_one` | needs thing | 某条义务 | 无 | R-41 |\n"
    _write(tmp_path, row + row)
    code, out = run(tmp_path)
    assert code == 1
    assert "重复行" in out


def test_short_row_fails(tmp_path):
    _site(tmp_path, "tests/test_a.py", "test_one")
    _write(tmp_path, "| `tests/test_a.py::test_one` | needs thing |\n")
    code, out = run(tmp_path)
    assert code == 1
    assert "列数不足" in out


def test_missing_inventory_file_fails(tmp_path):
    _site(tmp_path, "tests/test_a.py", "test_one")
    _acc(tmp_path)
    code, out = run(tmp_path)
    assert code == 1
    assert "清单不存在" in out


def test_real_repository_inventory_is_consistent():
    """本仓库自己的清单必须与磁盘一致（防「清单写着有、实际没有」）。"""
    acc = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22"
    assert (acc / "tests-skip-inventory.md").exists(), "仓库清单缺失：跳过点门的第一件事就是它存在"
    code, out = run(ROOT)
    assert code == 0, out
