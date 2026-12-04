"""`scripts/check_requirements_contract.py` 的隔离测试（e479）。"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load():
    path = ROOT / "scripts" / "check_requirements_contract.py"
    spec = importlib.util.spec_from_file_location("_req_contract", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["_req_contract"] = module
    spec.loader.exec_module(module)
    return module


gate = _load()


def _repo(tmp_path: Path, modules: dict[str, str], requirements: str, dev: str | None = None) -> Path:
    for name, body in modules.items():
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
    (tmp_path / "requirements.txt").write_text(requirements, encoding="utf-8")
    if dev is not None:
        (tmp_path / "requirements-dev.txt").write_text(dev, encoding="utf-8")
    return tmp_path


def test_consistent_repo_passes(tmp_path):
    root = _repo(
        tmp_path,
        {"app.py": "import fastapi\nimport yaml\nfrom fpdf import FPDF\n"},
        "fastapi==1.0\npyyaml>=6.0\nfpdf2==2.8.7\n",
    )
    problems, facts = gate.evaluate(root)
    assert problems == []
    assert facts["imports"] == 3
    assert facts["deps"] == 3


def test_missing_dependency_fails(tmp_path):
    root = _repo(tmp_path, {"app.py": "import fastapi\nimport requests\n"}, "fastapi==1.0\n")
    problems, _ = gate.evaluate(root)
    assert any("requests" in p and "未声明" in p for p in problems)


def test_unused_requirement_fails_without_tooling_allowlist(tmp_path):
    root = _repo(tmp_path, {"app.py": "import fastapi\n"}, "fastapi==1.0\nnumpy>=1.24\n")
    problems, _ = gate.evaluate(root)
    assert any("numpy" in p and "未导入" in p for p in problems)


def test_alias_mapping_and_normalization(tmp_path):
    root = _repo(
        tmp_path,
        {"app.py": "import sklearn\nimport sentence_transformers\nfrom PIL import Image\n"},
        "scikit-learn>=1.4\nsentence-transformers==2.7.*\npillow>=10\n",
    )
    problems, _ = gate.evaluate(root)
    assert problems == []


def test_extras_and_underscores_normalize(tmp_path):
    root = _repo(tmp_path, {"app.py": "import uvicorn\n"}, "uvicorn[standard]==0.48.0\n")
    problems, _ = gate.evaluate(root)
    assert problems == []


def test_comments_and_blank_lines_ignored(tmp_path):
    root = _repo(
        tmp_path,
        {"app.py": "import fastapi\n"},
        "# production deps\n\nfastapi==1.0  # web framework\n",
    )
    problems, _ = gate.evaluate(root)
    assert problems == []


def test_local_modules_and_packages_are_not_requirements(tmp_path):
    root = _repo(
        tmp_path,
        {
            "app.py": "import helper\nimport benchmark\nfrom analyzer import run\n",
            "helper.py": "",
            "analyzer.py": "",
            "benchmark/__init__.py": "",
        },
        "fastapi==1.0\n",
    )
    problems, facts = gate.evaluate(root)
    assert not any("helper" in p or "benchmark" in p or "analyzer" in p for p in problems)
    assert facts["imports"] == 0


def test_knowledge_base_modules_are_scanned(tmp_path):
    root = _repo(
        tmp_path,
        {"knowledge-base/kb.py": "def f():\n    import chromadb\n    return chromadb\n"},
        "",
    )
    problems, _ = gate.evaluate(root)
    assert any("chromadb" in p for p in problems)


def test_tmp_scripts_are_skipped(tmp_path):
    root = _repo(
        tmp_path,
        {".tmp_probe.py": "import requests\n", "tmp_scratch.py": "import requests\n"},
        "",
    )
    problems, facts = gate.evaluate(root)
    assert facts["imports"] == 0
    assert problems == []


def test_production_requirements_may_not_include_dev(tmp_path):
    root = _repo(tmp_path, {"app.py": "import fastapi\n"}, "-r requirements-dev.txt\nfastapi==1.0\n")
    problems, _ = gate.evaluate(root)
    assert any("不得反向包含开发依赖" in p for p in problems)


def test_unparseable_product_module_is_reported(tmp_path):
    root = _repo(tmp_path, {"broken.py": "def f(:\n"}, "")
    problems, _ = gate.evaluate(root)
    assert any("解析失败" in p for p in problems)


def test_missing_requirements_file(tmp_path):
    problems, facts = gate.evaluate(tmp_path)
    assert problems and "缺 requirements.txt" in problems[0]
    assert facts == {}


def test_main_exit_codes(tmp_path, capsys):
    good = _repo(tmp_path / "good", {"app.py": "import fastapi\n"}, "fastapi==1.0\n")
    assert gate.main(["--root", str(good)]) == 0
    assert "RESULT: PASS" in capsys.readouterr().out

    bad = _repo(tmp_path / "bad", {"app.py": "import requests\n"}, "")
    assert gate.main(["--root", str(bad)]) == 1
    assert "RESULT: FAIL" in capsys.readouterr().out
