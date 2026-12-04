"""用户文档契约门禁的自检（机制可发现漂移，且不依赖活文档的当前内容）。"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MOD_PATH = ROOT / "scripts" / "check_user_docs_contract.py"


def _load():
    spec = importlib.util.spec_from_file_location("check_user_docs_contract", MOD_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_all_claims_pass_on_current_tree():
    module = _load()
    failures: list[str] = []
    for claim in module.CLAIMS:
        failures.extend(module.check_claim(claim))
    assert failures == []


def test_claim_ids_are_unique():
    module = _load()
    ids = [c[0] for c in module.CLAIMS]
    assert len(ids) == len(set(ids))
    assert len(ids) >= 20


def test_missing_doc_anchor_is_reported():
    module = _load()
    bad = (
        "synthetic.bad_anchor",
        "docs/user/quickstart.md",
        "这句话在 quickstart 里绝对不存在-XYZ",
        "config.py",
        'DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY"',
        "负例",
    )
    problems = module.check_claim(bad)
    assert any("找不到锚点" in p for p in problems)


def test_missing_code_literal_is_reported():
    module = _load()
    bad = (
        "synthetic.bad_literal",
        "docs/user/quickstart.md",
        "DEEPSEEK_API_KEY",
        "config.py",
        "这行代码在 config.py 里绝对不存在-XYZ",
        "负例",
    )
    problems = module.check_claim(bad)
    assert any("找不到证据" in p for p in problems)


def test_missing_files_are_reported():
    module = _load()
    bad_doc = ("synthetic.no_doc", "docs/user/nope-xyz.md", "x", "config.py", "", "负例")
    assert any("文档不存在" in p for p in module.check_claim(bad_doc))
    bad_code = ("synthetic.no_code", "docs/user/quickstart.md", "DEEPSEEK_API_KEY", "nope_xyz.py", "", "负例")
    assert any("代码不存在" in p for p in module.check_claim(bad_code))


def test_main_returns_zero_on_current_tree():
    module = _load()
    assert module.main() == 0


@pytest.mark.parametrize(
    ("anchor", "expected"),
    [
        ("%LOCALAPPDATA%\\XuanJiZi", True),
        ("%LOCALAPPDATA%\\\\XuanJiZi", False),
    ],
)
def test_windows_path_anchor_is_single_backslash(anchor, expected):
    """回归：文档里是单反斜杠 Windows 路径，双反斜杠锚点必须查不出来。"""

    module = _load()
    claim = (
        "synthetic.path_anchor",
        "docs/user/quickstart.md",
        anchor,
        "user_data.py",
        "APP_DIR_NAME = 'XuanJiZi'",
        "负例",
    )
    problems = module.check_claim(claim)
    missing = bool(problems)
    assert missing is (not expected)
