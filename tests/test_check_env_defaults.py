"""`scripts/check_env_defaults.py` 的隔离夹具测试。"""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts import check_env_defaults as gate

ENV_HEADER = "# 示例配置\n"


def make_root(tmp_path: Path, code: str, env_text: str) -> Path:
    (tmp_path / "app.py").write_text(code, encoding="utf-8")
    (tmp_path / gate.ENV_FILE).write_text(env_text, encoding="utf-8")
    return tmp_path


def test_matching_defaults_pass(tmp_path: Path) -> None:
    root = make_root(
        tmp_path,
        'import os\nRATE = os.environ.get("BAZI_RATE", "1,2")\nDEBUG = os.environ.get("BAZI_DEBUG", "false")\n',
        ENV_HEADER + "# BAZI_RATE=1,2\n# BAZI_DEBUG=false\n",
    )
    problems, summary = gate.evaluate(root)
    assert problems == []
    assert "keys=2" in summary and "compared=2" in summary


def test_drift_is_reported_with_key_and_source(tmp_path: Path) -> None:
    root = make_root(
        tmp_path,
        'import os\nMODE = os.environ.get("BAZI_MODE", "auto")\n',
        ENV_HEADER + "# BAZI_MODE=chroma\n",
    )
    problems, _ = gate.evaluate(root)
    assert len(problems) == 1
    assert "BAZI_MODE" in problems[0]
    assert "auto" in problems[0] and "chroma" in problems[0]
    assert "app.py" in problems[0]


def test_wrapper_defaults_are_read(tmp_path: Path) -> None:
    root = make_root(
        tmp_path,
        'def _env_float(key, default):\n    return float(default)\n\nW = _env_float("BAZI_W", 1.5)\n',
        ENV_HEADER + "# BAZI_W=1.5\n",
    )
    problems, summary = gate.evaluate(root)
    assert problems == []
    assert "compared=1" in summary


def test_secret_placeholder_is_not_a_mismatch(tmp_path: Path) -> None:
    root = make_root(
        tmp_path,
        'import os\nKEY = os.environ.get("DEEPSEEK_API_KEY", "")\n',
        ENV_HEADER + "# DEEPSEEK_API_KEY=sk-your-deepseek-key-here\n",
    )
    problems, _ = gate.evaluate(root)
    assert problems == []


def test_non_literal_default_is_counted_unchecked(tmp_path: Path) -> None:
    root = make_root(
        tmp_path,
        'import os\nBASE = "/tmp"\nP = os.environ.get("BAZI_PATH", os.path.join(BASE, "db"))\n',
        ENV_HEADER + "# BAZI_PATH=/tmp/db\n",
    )
    problems, summary = gate.evaluate(root)
    assert problems == []
    assert "unchecked=1" in summary


def test_key_missing_from_example_is_unchecked_not_failure(tmp_path: Path) -> None:
    root = make_root(
        tmp_path,
        'import os\nX = os.environ.get("BAZI_ONLY_CODE", "1")\n',
        ENV_HEADER + "# BAZI_OTHER=1\n",
    )
    problems, summary = gate.evaluate(root)
    assert problems == []
    assert "unchecked=1" in summary


def test_bool_default_normalizes(tmp_path: Path) -> None:
    root = make_root(
        tmp_path,
        'def _env_bool(key, default):\n    return default\n\nB = _env_bool("BAZI_FLAG", True)\n',
        ENV_HEADER + "# BAZI_FLAG=true\n",
    )
    problems, _ = gate.evaluate(root)
    assert problems == []


def test_quotes_and_spaces_are_normalized(tmp_path: Path) -> None:
    root = make_root(
        tmp_path,
        'import os\nN = os.environ.get("BAZI_NAME", "xuanjizi")\n',
        ENV_HEADER + '# BAZI_NAME="xuanjizi"   \n',
    )
    problems, _ = gate.evaluate(root)
    assert problems == []


def test_missing_env_file_fails(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text('import os\nX = os.environ.get("A_B", "1")\n', encoding="utf-8")
    problems, _ = gate.evaluate(tmp_path)
    assert problems and gate.ENV_FILE in problems[0]


def test_lowercase_keys_are_ignored(tmp_path: Path) -> None:
    root = make_root(
        tmp_path,
        'import os\nX = os.environ.get("lower_case", "1")\n',
        ENV_HEADER + "# lower_case=2\n",
    )
    problems, summary = gate.evaluate(root)
    assert problems == []
    assert "keys=0" in summary


def test_commented_doc_line_counts(tmp_path: Path) -> None:
    root = make_root(
        tmp_path,
        'import os\nX = os.environ.get("BAZI_C", "5")\n',
        ENV_HEADER + "# BAZI_C=5\n",
    )
    problems, summary = gate.evaluate(root)
    assert problems == []
    assert "compared=1" in summary


@pytest.mark.parametrize("verdict,expected", [("clean", 0), ("drift", 1)])
def test_main_exit_codes(tmp_path: Path, verdict: str, expected: int) -> None:
    code = 'import os\nX = os.environ.get("BAZI_D", "a")\n'
    env = ENV_HEADER + ("# BAZI_D=a\n" if verdict == "clean" else "# BAZI_D=b\n")
    root = make_root(tmp_path, code, env)
    assert gate.main(["--root", str(root)]) == expected
