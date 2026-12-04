"""`scripts/check_affected_tests_map.py` 的隔离测试（不跑真实测试套件）。"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
GATE_PATH = PROJECT_ROOT / "scripts" / "check_affected_tests_map.py"


def _load_gate():
    spec = importlib.util.spec_from_file_location("check_affected_tests_map_under_test", GATE_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


gate = _load_gate()

MAP_TEMPLATE = '''"""fake mapping"""
EXPLICIT_MODULE_TESTS = {modules}
EXPLICIT_DIR_TESTS = {dirs}
FULL_SUITE_TRIGGERS = {triggers}
FALLBACK_SMOKE = {fallback}
NON_PYTEST_SCRIPTS = {non_pytest}
'''

DEFAULT_MAP = dict(
    modules='{"config": ["tests/test_config.py"]}',
    dirs='{"knowledge-base/": ["tests/test_kb.py"]}',
    triggers='{"pytest.ini"}',
    fallback='["tests/test_config.py"]',
    non_pytest='{"knowledge-base/": ["tests/report_script.py"]}',
)


def _repo(tmp_path: Path, *, map_text: str | None = None, **overrides) -> Path:
    root = tmp_path / "repo"
    (root / "scripts").mkdir(parents=True, exist_ok=True)
    (root / "tests").mkdir(parents=True, exist_ok=True)
    (root / "knowledge-base").mkdir(parents=True, exist_ok=True)
    (root / "config.py").write_text("x = 1\n", encoding="utf-8")
    (root / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
    for name in ("tests/test_config.py", "tests/test_kb.py", "tests/report_script.py"):
        (root / name).write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    values = dict(DEFAULT_MAP)
    values.update(overrides)
    text = map_text if map_text is not None else MAP_TEMPLATE.format(**values)
    (root / "scripts" / "affected_tests.py").write_text(text, encoding="utf-8")
    return root


def _counts(root: Path, mapping, *, zero: str | None = None, extra: dict[str, int] | None = None):
    counts = {name: 3 for name in gate.mapped_tests(mapping)}
    scripts = {item for files in (mapping.get("non_pytest") or {}).values() for item in files}
    for name in scripts:
        counts[name] = 0
    if zero:
        counts[zero] = 0
    if extra:
        counts.update(extra)
    return counts


def test_consistent_map_passes(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    mapping = gate.load_map(root / "scripts" / "affected_tests.py")
    assert gate.evaluate(root, mapping, _counts(root, mapping)) == []


def test_missing_mapped_test_reported(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    (root / "tests" / "test_kb.py").unlink()
    mapping = gate.load_map(root / "scripts" / "affected_tests.py")
    problems = gate.evaluate(root, mapping, _counts(root, mapping))
    assert any("tests/test_kb.py" in item for item in problems)


def test_zero_collected_node_reported(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    mapping = gate.load_map(root / "scripts" / "affected_tests.py")
    problems = gate.evaluate(root, mapping, _counts(root, mapping, zero="tests/test_kb.py"))
    assert any("0 个测试节点" in item for item in problems)


def test_module_without_source_reported(tmp_path: Path) -> None:
    root = _repo(tmp_path, modules='{"ghost": ["tests/test_config.py"]}')
    mapping = gate.load_map(root / "scripts" / "affected_tests.py")
    problems = gate.evaluate(root, mapping, _counts(root, mapping))
    assert any("ghost" in item for item in problems)


def test_unknown_marker_in_dir_map_reported(tmp_path: Path) -> None:
    root = _repo(tmp_path, dirs='{"knowledge-base/": ["SOMETHING"]}')
    mapping = gate.load_map(root / "scripts" / "affected_tests.py")
    problems = gate.evaluate(root, mapping, _counts(root, mapping))
    assert any("未知标记" in item for item in problems)


def test_full_suite_marker_is_allowed(tmp_path: Path) -> None:
    root = _repo(tmp_path, dirs='{"knowledge-base/": ["FULL_SUITE"]}')
    mapping = gate.load_map(root / "scripts" / "affected_tests.py")
    assert gate.evaluate(root, mapping, _counts(root, mapping)) == []


def test_empty_fallback_reported(tmp_path: Path) -> None:
    root = _repo(tmp_path, fallback="[]")
    mapping = gate.load_map(root / "scripts" / "affected_tests.py")
    problems = gate.evaluate(root, mapping, _counts(root, mapping))
    assert any("FALLBACK_SMOKE" in item for item in problems)


def test_missing_trigger_reported(tmp_path: Path) -> None:
    root = _repo(tmp_path, triggers='{"missing.ini"}')
    mapping = gate.load_map(root / "scripts" / "affected_tests.py")
    problems = gate.evaluate(root, mapping, _counts(root, mapping))
    assert any("missing.ini" in item for item in problems)


def test_missing_non_pytest_script_reported(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    (root / "tests" / "report_script.py").unlink()
    mapping = gate.load_map(root / "scripts" / "affected_tests.py")
    problems = gate.evaluate(root, mapping, _counts(root, mapping))
    assert any("report_script.py" in item for item in problems)


def test_file_listed_as_both_test_and_script_reported(tmp_path: Path) -> None:
    root = _repo(tmp_path, non_pytest='{"knowledge-base/": ["tests/test_kb.py"]}')
    mapping = gate.load_map(root / "scripts" / "affected_tests.py")
    problems = gate.evaluate(root, mapping, _counts(root, mapping))
    assert any("同时出现在" in item for item in problems)


def test_script_that_collects_nodes_reported(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    mapping = gate.load_map(root / "scripts" / "affected_tests.py")
    counts = _counts(root, mapping)
    counts["tests/report_script.py"] = 2
    problems = gate.evaluate(root, mapping, counts)
    assert any("应移回测试映射" in item for item in problems)


def test_missing_map_file_exits_nonzero(tmp_path: Path, capsys) -> None:
    root = _repo(tmp_path)
    (root / "scripts" / "affected_tests.py").unlink()
    assert gate.main(["--root", str(root)]) == 1
    assert "无法读取映射脚本" in capsys.readouterr().out


def test_no_collect_skips_collection(tmp_path: Path, monkeypatch, capsys) -> None:
    root = _repo(tmp_path)

    def boom(*_args, **_kwargs):
        raise AssertionError("--no-collect 不应该调用 pytest")

    monkeypatch.setattr(gate, "collect_counts", boom)
    assert gate.main(["--root", str(root), "--no-collect"]) == 0
    assert "RESULT: PASS" in capsys.readouterr().out


def test_failing_gate_exits_nonzero(tmp_path: Path, monkeypatch, capsys) -> None:
    root = _repo(tmp_path)
    monkeypatch.setattr(gate, "collect_counts", lambda *_a, **_k: ({}, []))
    assert gate.main(["--root", str(root)]) == 1
    assert "RESULT: FAIL" in capsys.readouterr().out


def test_real_repository_map_is_consistent() -> None:
    """真仓库：映射指向的文件都存在，且每个都还能收集到节点。"""
    mapping = gate.load_map(PROJECT_ROOT / "scripts" / "affected_tests.py")
    counts, collect_problems = gate.collect_counts(PROJECT_ROOT, gate.mapped_tests(mapping))
    assert collect_problems == []
    assert gate.evaluate(PROJECT_ROOT, mapping, counts) == []
    assert sum(counts.values()) > 0


def test_collection_error_in_mixed_batch_fails(tmp_path: Path) -> None:
    """e488 裁定 §3：混合批次里某个文件导入失败，不能被当成「本来就零节点」。"""
    root = _repo(tmp_path)
    (root / "tests" / "test_broken.py").write_text(
        "import definitely_missing_module_xyz  # noqa: F401\n", encoding="utf-8"
    )
    counts, problems = gate.collect_counts(
        root, ["tests/test_config.py", "tests/test_broken.py"], python=sys.executable
    )
    assert counts["tests/test_config.py"] == 1  # 正向文件仍有节点
    assert problems, "收集失败必须有诊断"
    joined = "\n".join(problems)
    assert "rc=" in joined
    assert "definitely_missing_module_xyz" in joined or "ImportError" in joined or "error" in joined.lower()


def test_collection_error_is_reported_by_evaluate(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    mapping = gate.load_map(root / "scripts" / "affected_tests.py")
    counts = {name: 1 for name in gate.mapped_tests(mapping)}
    problems = gate.evaluate(
        root, mapping, counts, collect_problems=["pytest 收集失败（rc=2）：boom"]
    )
    assert any("rc=2" in item for item in problems)


def test_empty_dir_mapping_is_rejected(tmp_path: Path) -> None:
    root = _repo(tmp_path, dirs='{"knowledge-base/": []}')
    mapping = gate.load_map(root / "scripts" / "affected_tests.py")
    problems = gate.check_static(root, mapping)
    assert any("空列表" in item for item in problems)


def test_zero_node_report_script_still_passes_static(tmp_path: Path) -> None:
    """非 pytest 脚本收集 0 节点是预期：只要它真收集不到节点，就不该报问题。"""
    root = _repo(tmp_path)
    mapping = gate.load_map(root / "scripts" / "affected_tests.py")
    counts = {name: 1 for name in gate.mapped_tests(mapping)}
    counts["tests/report_script.py"] = 0
    assert gate.evaluate(root, mapping, counts) == []


def test_mapped_tests_excludes_markers_and_scripts(tmp_path: Path) -> None:
    root = _repo(tmp_path, dirs='{"knowledge-base/": ["FULL_SUITE"]}')
    mapping = gate.load_map(root / "scripts" / "affected_tests.py")
    tests = gate.mapped_tests(mapping)
    assert "FULL_SUITE" not in tests
    assert "tests/report_script.py" not in tests
    assert "tests/test_kb.py" not in tests


@pytest.mark.parametrize("field", ["modules", "dirs"])
def test_empty_mapping_tables_reported(tmp_path: Path, field: str) -> None:
    overrides = {field: "{}"}
    root = _repo(tmp_path, **overrides)
    mapping = gate.load_map(root / "scripts" / "affected_tests.py")
    problems = gate.evaluate(root, mapping, _counts(root, mapping))
    assert problems
