"""`scripts/check_env_contract.py` 的隔离夹具测试（e475）。

环境变量契约门要能抓住两类真实错误：代码读了但 `.env.example` 没写（用户发现不了），
以及 `.env.example` 写了但没人读（死配置）。两者都只在隔离仓库里能稳定构造。
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "scripts/check_env_contract.py"


def load():
    spec = importlib.util.spec_from_file_location("env_contract", MODULE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build(tmp_path: Path, modules: dict[str, str], env: str | None = "# A_KEY=1\n") -> Path:
    root = tmp_path / "repo"
    root.mkdir(parents=True, exist_ok=True)
    for name, body in modules.items():
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
    if env is not None:
        (root / ".env.example").write_text(env, encoding="utf-8")
    return root


def test_consistent_repo_passes(tmp_path):
    mod = load()
    root = build(
        tmp_path,
        {"config.py": 'import os\nKEY = os.environ.get("A_KEY")\n'},
        env="# A_KEY=1\n",
    )
    problems, counts = mod.evaluate(root)
    assert problems == []
    assert counts["code_keys"] == 1
    assert counts["documented_keys"] == 1


def test_code_key_missing_from_example_is_reported(tmp_path):
    mod = load()
    root = build(
        tmp_path,
        {"config.py": 'import os\nKEY = os.environ.get("NEW_KNOB", "x")\n'},
        env="# A_KEY=1\n",
    )
    problems, _ = mod.evaluate(root)
    assert any("NEW_KNOB" in p and "未记录" in p for p in problems)


def test_os_keys_are_allowlisted(tmp_path):
    mod = load()
    root = build(
        tmp_path,
        {"user_data.py": 'import os\nD = os.environ.get("LOCALAPPDATA")\nE = os.environ.get("XDG_DATA_HOME")\n'},
        env="",
    )
    problems, counts = mod.evaluate(root)
    assert [p for p in problems if "LOCALAPPDATA" in p or "XDG_DATA_HOME" in p] == []
    assert counts["os_keys"] == 2


def test_documented_but_unread_key_is_reported(tmp_path):
    mod = load()
    root = build(
        tmp_path,
        {"config.py": 'import os\nKEY = os.environ.get("A_KEY")\n'},
        env="# A_KEY=1\n# DEAD_KNOB=1\n",
    )
    problems, _ = mod.evaluate(root)
    assert any("DEAD_KNOB" in p and "死配置" in p for p in problems)


def test_helper_wrapper_reads_are_detected(tmp_path):
    mod = load()
    root = build(
        tmp_path,
        {"case_index.py": 'W = _env_float("WEIGHT_KNOB", 1.0)\nF = _env_enabled("FLAG_KNOB", True)\n'},
        env="# WEIGHT_KNOB=1.0\n",
    )
    problems, counts = mod.evaluate(root)
    assert counts["code_keys"] == 2
    assert any("FLAG_KNOB" in p for p in problems)


def test_missing_env_example_is_reported(tmp_path):
    mod = load()
    root = build(tmp_path, {"config.py": "X = 1\n"}, env=None)
    problems, _ = mod.evaluate(root)
    assert any(".env.example" in p for p in problems)


def test_tmp_and_scripts_modules_are_ignored(tmp_path):
    mod = load()
    root = build(
        tmp_path,
        {
            ".tmp_probe.py": 'import os\nX = os.environ.get("TMP_ONLY")\n',
            "tmp_gen.py": 'import os\nY = os.environ.get("TMP_ONLY")\n',
            "scripts/probe.py": 'import os\nZ = os.environ.get("SCRIPT_ONLY")\n',
        },
        env="",
    )
    problems, counts = mod.evaluate(root)
    assert counts["code_keys"] == 0
    assert problems == []


def test_hex_and_lowercase_literals_are_not_keys(tmp_path):
    mod = load()
    root = build(
        tmp_path,
        {"config.py": 'V = os.environ.get("lower_case")\nW = os.environ.get("A_KEY")\n'},
        env="# A_KEY=1\n",
    )
    problems, counts = mod.evaluate(root)
    assert counts["code_keys"] == 1
    assert problems == []


def test_main_returns_code_for_each_verdict(tmp_path, monkeypatch, capsys):
    mod = load()
    good = build(tmp_path / "good", {"config.py": 'import os\nK = os.environ.get("A_KEY")\n'})
    monkeypatch.setattr(mod, "ROOT", good)
    assert mod.main() == 0
    assert "RESULT: PASS" in capsys.readouterr().out

    bad = build(tmp_path / "bad", {"config.py": 'import os\nK = os.environ.get("OTHER")\n'})
    monkeypatch.setattr(mod, "ROOT", bad)
    assert mod.main() == 1
    assert "RESULT: FAIL" in capsys.readouterr().out
