"""`scripts/check_test_file_collection.py` 的隔离测试（不跑真实测试套件）。"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
GATE_PATH = PROJECT_ROOT / "scripts" / "check_test_file_collection.py"

MAP_TEMPLATE = """\"\"\"fake mapping\"\"\"
NON_PYTEST_SCRIPTS = {non_pytest}
"""

#: 夹具仓库把「本用例假设的声明表」落在仓库里，`_evaluate` 按同一份求值，
#: 避免用例在 `_repo(declared=…)` 里改表、求值时却回落到另一份默认表。
DECLARED_REL = ".declared.json"


def _load_gate():
    spec = importlib.util.spec_from_file_location("check_test_file_collection_under_test", GATE_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


gate = _load_gate()


def _repo(
    tmp_path: Path,
    *,
    declared: dict[str, dict[str, str]] | None = None,
    residues: dict[str, str] | None = None,
    non_pytest: str = '{"knowledge-base/": ["tests/test_script.py"]}',
    files: dict[str, str] | None = None,
) -> Path:
    root = tmp_path / "repo"
    (root / "tests").mkdir(parents=True, exist_ok=True)
    (root / "scripts").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "acceptance" / "software-delivery" / "r13-2026-10-22").mkdir(
        parents=True, exist_ok=True
    )
    layout = files if files is not None else {
        "tests/test_ok.py": "def test_ok():\n    assert True\n",
        "tests/test_script.py": "def run():\n    print('report')\n",
    }
    for name, text in layout.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    (root / "scripts" / "affected_tests.py").write_text(
        MAP_TEMPLATE.format(non_pytest=non_pytest), encoding="utf-8"
    )
    table = declared if declared is not None else {
        "tests/test_script.py": {"reason": "只有 run() 入口", "residue": "R-99"}
    }
    (root / DECLARED_REL).write_text(json.dumps(table, ensure_ascii=False), encoding="utf-8")
    registry = {
        "items": [
            {"id": key, "status": status} for key, status in (residues or {"R-99": "open"}).items()
        ]
    }
    (root / gate.REGISTRY_REL).write_text(
        json.dumps(registry, ensure_ascii=False), encoding="utf-8"
    )
    return root


def _counts(*, zero: str = "tests/test_script.py", nodes: int = 0) -> dict[str, int]:
    return {"tests/test_ok.py": 4, zero: nodes} if zero else {"tests/test_ok.py": 4}


def _evaluate(root: Path, counts: dict[str, int], *, declared: dict[str, dict[str, str]] | None = None, **kwargs):
    """按夹具仓库落盘的声明表求值；`kwargs` 可覆盖 residues / non_pytest。"""
    if declared is None:
        declared = json.loads((root / DECLARED_REL).read_text(encoding="utf-8"))
    kwargs.setdefault("residues", gate.load_residues(root, root / gate.REGISTRY_REL))
    kwargs.setdefault(
        "non_pytest", gate.load_non_pytest_scripts(root, root / "scripts" / "affected_tests.py")
    )
    return gate.evaluate(root, counts, declared=declared, **kwargs)


def test_consistent_declaration_passes(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    assert _evaluate(root, _counts()) == []


def test_undeclared_zero_node_file_reported(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    problems = _evaluate(root, _counts(), declared={})
    assert any("收集到 0 个测试节点且未在 ZERO_NODE_DECLARED 声明" in item for item in problems)


def test_declared_file_missing_reported(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    (root / "tests" / "test_script.py").unlink()
    problems = _evaluate(root, _counts())
    assert any("不存在：删掉这条声明" in item for item in problems)


def test_stale_declaration_reported(tmp_path: Path) -> None:
    """声明还在，但文件已经能被收集到 → 声明过期。"""
    root = _repo(tmp_path)
    problems = _evaluate(root, _counts(nodes=3))
    assert any("声明过期" in item for item in problems)


def test_declaration_without_reason_reported(tmp_path: Path) -> None:
    root = _repo(tmp_path, declared={"tests/test_script.py": {"reason": " ", "residue": "R-99"}})
    problems = _evaluate(root, _counts())
    assert any("缺少 reason" in item for item in problems)


def test_declaration_without_residue_reported(tmp_path: Path) -> None:
    root = _repo(tmp_path, declared={"tests/test_script.py": {"reason": "报告脚本"}})
    problems = _evaluate(root, _counts())
    assert any("缺少 residue" in item for item in problems)


def test_unknown_residue_reported(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    problems = _evaluate(root, _counts(), residues={"R-01": "open"})
    assert any("不在残留登记表里" in item for item in problems)


def test_closed_residue_reported(tmp_path: Path) -> None:
    """残留关掉了还留着声明 = 悄悄容忍永久不跑。"""
    root = _repo(tmp_path, residues={"R-99": "resolved"})
    problems = _evaluate(root, _counts())
    assert any("残留已关闭却仍以声明方式容忍" in item for item in problems)


def test_non_pytest_script_not_declared_reported(tmp_path: Path) -> None:
    root = _repo(tmp_path, declared={})
    problems = _evaluate(root, {"tests/test_ok.py": 4, "tests/test_script.py": 0})
    assert any("口径不一致" in item for item in problems)


def test_nested_and_underscore_test_files_are_discovered(tmp_path: Path) -> None:
    root = _repo(
        tmp_path,
        files={
            "tests/test_ok.py": "def test_ok():\n    assert True\n",
            "tests/sub/test_deep.py": "def test_deep():\n    assert True\n",
            "tests/thing_test.py": "def test_thing():\n    assert True\n",
            "tests/helper.py": "X = 1\n",
        },
        non_pytest="{}",
        declared={},
    )
    found = gate.discover_test_files(root)
    assert found == ["tests/sub/test_deep.py", "tests/test_ok.py", "tests/thing_test.py"]


def test_pycache_is_ignored(tmp_path: Path) -> None:
    root = _repo(tmp_path, non_pytest="{}", declared={})
    cache = root / "tests" / "__pycache__"
    cache.mkdir()
    (cache / "test_ghost.py").write_text("def test_ghost():\n    assert True\n", encoding="utf-8")
    assert "tests/__pycache__/test_ghost.py" not in gate.discover_test_files(root)


def test_empty_tests_dir_reported(tmp_path: Path) -> None:
    root = tmp_path / "empty"
    (root / "tests").mkdir(parents=True)
    problems = gate.evaluate(root, {})
    assert any("没有发现任何测试文件" in item for item in problems)


def test_collection_problems_are_passed_through(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    problems = _evaluate(root, _counts(), collect_problems=["pytest 收集失败（rc=2）：boom"])
    assert any("rc=2" in item for item in problems)


def test_no_collect_skips_pytest(tmp_path: Path, monkeypatch, capsys) -> None:
    root = _repo(tmp_path)

    def boom(*_args, **_kwargs):
        raise AssertionError("--no-collect 不应该调用 pytest")

    monkeypatch.setattr(gate, "collect_counts", boom)
    monkeypatch.setattr(gate, "ZERO_NODE_DECLARED", {})
    assert gate.main(["--root", str(root), "--no-collect"]) == 0
    assert "RESULT: PASS" in capsys.readouterr().out


def test_missing_map_file_exits_nonzero(tmp_path: Path, capsys) -> None:
    root = _repo(tmp_path)
    (root / "scripts" / "affected_tests.py").unlink()
    assert gate.main(["--root", str(root)]) == 1
    assert "无法读取测试映射" in capsys.readouterr().out


def test_missing_registry_exits_nonzero(tmp_path: Path, capsys) -> None:
    root = _repo(tmp_path)
    (root / gate.REGISTRY_REL).unlink()
    assert gate.main(["--root", str(root)]) == 1
    assert "读不到残留登记表" in capsys.readouterr().out


def test_failing_gate_exits_nonzero(tmp_path: Path, monkeypatch, capsys) -> None:
    root = _repo(tmp_path)
    monkeypatch.setattr(gate, "collect_counts", lambda *_a, **_k: ({"tests/test_ok.py": 1}, []))
    monkeypatch.setattr(gate, "ZERO_NODE_DECLARED", {})
    assert gate.main(["--root", str(root)]) == 1
    assert "RESULT: FAIL" in capsys.readouterr().out


def test_collection_error_in_synthetic_repo_is_reported(tmp_path: Path) -> None:
    """导入失败不能被当成「本来就零节点」，否则本门会把真错误当已声明放过。"""
    root = _repo(
        tmp_path,
        files={
            "tests/test_ok.py": "def test_ok():\n    assert True\n",
            "tests/test_broken.py": "import definitely_missing_module_xyz  # noqa: F401\n",
        },
        non_pytest="{}",
        declared={},
    )
    counts, problems = gate.collect_counts(root, python=sys.executable)
    assert counts.get("tests/test_ok.py") == 1
    assert problems, "收集失败必须有诊断"
    assert "rc=" in "\n".join(problems)


def test_real_repository_is_consistent() -> None:
    """真仓库：每个 tests/**/test_*.py 要么被收集，要么有挂 open 残留的声明。"""
    counts, collect_problems = gate.collect_counts(PROJECT_ROOT)
    assert collect_problems == []
    residues = gate.load_residues(PROJECT_ROOT, PROJECT_ROOT / gate.REGISTRY_REL)
    non_pytest = gate.load_non_pytest_scripts(PROJECT_ROOT, PROJECT_ROOT / gate.MAP_REL)
    assert gate.evaluate(PROJECT_ROOT, counts, residues=residues, non_pytest=non_pytest) == []
    assert sum(counts.values()) > 4000


def test_real_repository_declarations_match_actual_collection() -> None:
    """声明表与实际收集数一致：声明项 0 节点、非声明项 >0 节点。"""
    counts, _ = gate.collect_counts(PROJECT_ROOT)
    for name in gate.ZERO_NODE_DECLARED:
        assert counts.get(name, 0) == 0, f"{name} 现在能收集到节点，声明应删除"
    discovered = set(gate.discover_test_files(PROJECT_ROOT))
    zero = {name for name in discovered if counts.get(name, 0) == 0}
    assert zero == set(gate.ZERO_NODE_DECLARED), f"零节点文件与声明表不一致：{sorted(zero)}"
