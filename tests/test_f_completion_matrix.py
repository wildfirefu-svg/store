from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("fmod", ROOT / "scripts/check_f_completion_matrix.py")
fmod = importlib.util.module_from_spec(_spec)
assert _spec and _spec.loader
_spec.loader.exec_module(fmod)

SEC0 = "## 0. 口径\n\n- 本表不构成验收\n\n"
HEADER = "| # | 功能 | 状态 | 可核证据 | 缺口 / 说明 |\n|---|---|---|---|---|\n"
TEST_OK = "`tests/test_f1_f11_f7.py`"


def _row(fid: str, status: str, evidence: str = TEST_OK, gap: str = "缺多入口一致性用例") -> str:
    return f"| {fid} | 功能 {fid} | {status} | {evidence} | {gap} |\n"


def _build(tmp_path: Path, rows: list[str], ids: list[str] | None = None) -> Path:
    base = tmp_path / fmod.MATRIX.relative_to(fmod.ROOT).parent
    base.mkdir(parents=True, exist_ok=True)
    (base / "f1-f11-completion-matrix.md").write_text(SEC0 + HEADER + "".join(rows), encoding="utf-8")
    tests = tmp_path / "tests"
    tests.mkdir(parents=True, exist_ok=True)
    (tests / "test_f1_f11_f7.py").write_text("# stub\n", encoding="utf-8")
    (base / "evidence-index.json").write_text(
        json.dumps({"entries": [{"id": i} for i in (ids if ids is not None else ["e430"])]}, ensure_ascii=False),
        encoding="utf-8",
    )
    return tmp_path


def _all_rows(status: str = "部分") -> list[str]:
    return [_row(f"F{i}", status) for i in range(1, 12)]


def test_all_rows_pass(tmp_path):
    problems, facts = fmod.check(_build(tmp_path, _all_rows()))
    assert problems == []
    assert facts["rows"] == 11 and facts["status_counts"]["部分"] == 11


def test_missing_section_zero_fails(tmp_path):
    root = _build(tmp_path, _all_rows())
    m = root / fmod.MATRIX.relative_to(fmod.ROOT)
    m.write_text(m.read_text(encoding="utf-8").replace("## 0. 口径", "## 说明"), encoding="utf-8")
    problems, _ = fmod.check(root)
    assert any("§0" in p for p in problems)


def test_row_count_must_be_eleven(tmp_path):
    problems, facts = fmod.check(_build(tmp_path, _all_rows()[:10]))
    assert any("行数为 10" in p for p in problems)
    assert facts["rows"] == 10


def test_duplicate_id_fails(tmp_path):
    rows = _all_rows()[:10] + [_row("F10", "部分")]
    problems, _ = fmod.check(_build(tmp_path, rows))
    assert any("编号重复" in p for p in problems)


def test_out_of_range_id_fails(tmp_path):
    rows = _all_rows()[:10] + [_row("F12", "部分")]
    problems, _ = fmod.check(_build(tmp_path, rows))
    assert any("越界编号" in p for p in problems)


def test_illegal_status_word_fails(tmp_path):
    rows = _all_rows()[:10] + [_row("F11", "已完成")]
    problems, _ = fmod.check(_build(tmp_path, rows))
    assert any("状态词非法" in p for p in problems)


def test_partial_without_gap_fails(tmp_path):
    rows = _all_rows()[:10] + [_row("F11", "部分", gap="")]
    problems, _ = fmod.check(_build(tmp_path, rows))
    assert any("没写缺口" in p for p in problems)


def test_present_row_without_test_file_fails(tmp_path):
    rows = _all_rows()[:10] + [_row("F11", "已有", evidence="（见接口层）")]
    problems, _ = fmod.check(_build(tmp_path, rows))
    assert any("没有引用任何测试文件" in p for p in problems)


def test_present_row_with_missing_test_file_fails(tmp_path):
    rows = _all_rows()[:10] + [_row("F11", "已有", evidence="`tests/test_not_here.py`")]
    problems, facts = fmod.check(_build(tmp_path, rows))
    assert any("测试文件不存在" in p for p in problems)
    assert facts["tests_missing"] == ["tests/test_not_here.py"]


def test_present_row_with_test_file_passes(tmp_path):
    rows = _all_rows()[:10] + [_row("F11", "已有")]
    problems, facts = fmod.check(_build(tmp_path, rows))
    assert problems == []
    assert facts["status_counts"] == {"已有": 1, "部分": 10, "缺失": 0}


def test_unknown_evidence_id_fails(tmp_path):
    rows = _all_rows()[:10] + [_row("F11", "部分", evidence="`evidence/e999`")]
    problems, facts = fmod.check(_build(tmp_path, rows))
    assert any("不在台账" in p for p in problems)
    assert facts["ids_unknown"] == ["evidence/e999"]


def test_ledger_entries_not_list_raises(tmp_path):
    root = _build(tmp_path, _all_rows())
    (root / fmod.LEDGER.relative_to(fmod.ROOT)).write_text(json.dumps({"entries": 12}), encoding="utf-8")
    try:
        fmod.check(root)
    except ValueError as exc:
        assert "entries" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("应抛 ValueError")


def test_main_fail_exit_code(tmp_path, capsys):
    root = _build(tmp_path, _all_rows()[:10])
    rc = fmod.main(["--root", str(root)])
    assert rc == 2
    assert "RESULT: FAIL" in capsys.readouterr().out


def test_main_json_out_and_pass(tmp_path):
    root = _build(tmp_path, _all_rows())
    out = tmp_path / "f.json"
    rc = fmod.main(["--root", str(root), "--json-out", str(out)])
    assert rc == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["ok"] is True and data["facts"]["rows"] == 11


def test_real_repository_passes():
    problems, facts = fmod.check()
    assert problems == []
    assert facts["rows"] == 11
    assert sum(facts["status_counts"].values()) == 11


def test_existing_status_with_suffix_rejected(tmp_path):
    """e438 裁定 §2 反例 4：`已有待判定` 不能因前缀匹配被放行。"""
    rows = _all_rows()[:10] + [_row("F11", "已有待判定", evidence=TEST_OK, gap="缺口说明足够长")]
    problems, _ = fmod.check(_build(tmp_path, rows))
    assert any("状态词非法" in p for p in problems)


def test_directory_reference_rejected(tmp_path):
    """e438 裁定 §2 反例 1：`tests/` 是目录，不能当作「已有」的证据。"""
    rows = _all_rows()[:10] + [_row("F11", "已有", evidence="`tests/`", gap="缺口说明足够长")]
    problems, facts = fmod.check(_build(tmp_path, rows))
    assert any("目录不是文件" in p for p in problems)
    assert facts["tests_missing"] == ["tests/"]


def test_parent_escape_reference_rejected(tmp_path):
    """e438 裁定 §2 反例 2：`tests/../api_server.py` 文本前缀像测试，实际逃出 tests/。"""
    root = _build(tmp_path, _all_rows()[:10] + [_row("F11", "已有", evidence="`tests/../api_server.py`", gap="缺口足够长")])
    (root / "api_server.py").write_text("# real app\n", encoding="utf-8")
    problems, _ = fmod.check(root)
    assert any("越界" in p for p in problems)


def _make_junction(link: Path, target: Path) -> bool:
    import subprocess
    r = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)],
                       capture_output=True, text=True)
    return r.returncode == 0 and link.exists()


def test_resolved_outside_tests_rejected(tmp_path):
    """符号链接/联结把解析结果带出 tests/ 也要拒绝。"""
    root = _build(tmp_path, _all_rows()[:10] + [_row("F11", "已有", evidence="`tests/test_link.py`", gap="缺口足够长")])
    outside = root / "elsewhere.py"
    outside.write_text("# outside\n", encoding="utf-8")
    link = root / "tests/test_link.py"
    try:
        link.symlink_to(outside)
    except (OSError, NotImplementedError):
        # R-42 实测：本机即使以 Administrator 运行也没有 SeCreateSymbolicLinkPrivilege
        # （os.symlink → WinError 1314），所以改成目录 junction：解析后同样落在 tests/
        # 之外，命中的还是同一条 realpath 拒绝分支（脚本第 113 行）。
        outside_dir = root / "elsewhere_pkg"
        outside_dir.mkdir(exist_ok=True)
        (outside_dir / "test_link.py").write_text("# outside\n", encoding="utf-8")
        root = _build(tmp_path, _all_rows()[:10] + [_row("F11", "已有", evidence="`tests/escape/test_link.py`", gap="缺口足够长")])
        if not _make_junction(root / "tests" / "escape", outside_dir):
            pytest.skip("本机既不能建符号链接也不能建 junction")
    problems, _ = fmod.check(root)
    assert any("不在仓库 tests/ 内" in p for p in problems)


def test_bare_evidence_id_validated(tmp_path):
    """e438 裁定 §2 反例 3：裸证据编号也要与台账核对。"""
    rows = _all_rows()[:10] + [_row("F11", "部分", evidence="`e999`", gap="缺口说明足够长")]
    problems, facts = fmod.check(_build(tmp_path, rows))
    assert any("不在台账" in p for p in problems)
    assert facts["ids_unknown"] == ["e999"]


def test_bare_evidence_id_in_ledger_passes(tmp_path):
    rows = _all_rows()[:10] + [_row("F11", "部分", evidence="`e430`", gap="缺口说明足够长")]
    problems, facts = fmod.check(_build(tmp_path, rows, ids=["e430"]))
    assert problems == []
    assert facts["ids_checked"] == 1


def test_node_suffix_on_test_reference_accepted(tmp_path):
    """`tests/test_f1_f11_f7.py::test_x` 这类节点写法仍算有效测试引用。"""
    rows = _all_rows()[:10] + [
        _row("F11", "已有", evidence="`tests/test_f1_f11_f7.py::test_something`", gap="缺口足够长")
    ]
    problems, _ = fmod.check(_build(tmp_path, rows))
    assert problems == []
