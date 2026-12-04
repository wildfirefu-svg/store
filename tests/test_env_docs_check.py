from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "check_env_docs.py"


def _load():
    spec = importlib.util.spec_from_file_location("check_env_docs", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MOD = _load()

# 六个必需模块的占位内容：只有 config.py 由用例按需改写，其余保持「可解析、无变量」。
STUBS = {
    "config.py": "# config\n",
    "api_server.py": "# api\n",
    "mcp_server.py": "# mcp\n",
    "desktop_app.py": "# desktop\n",
    "claude_api.py": "# claude\n",
    "case_reranker.py": "# reranker\n",
}


def _fixture(tmp_path: Path, *, config_src: str, readme: str, env_example: str = "",
             user_doc: str = "", modules: dict[str, str] | None = None) -> Path:
    """建立声明范围内的六模块；modules 可整体替换或删减（用于输入完整性负例）。"""
    for name, src in (modules if modules is not None else {**STUBS, "config.py": config_src}).items():
        (tmp_path / name).write_text(src, encoding="utf-8")
    (tmp_path / "README.md").write_text(readme, encoding="utf-8")
    (tmp_path / ".env.example").write_text(env_example, encoding="utf-8")
    if user_doc:
        docs = tmp_path / "docs" / "user"
        docs.mkdir(parents=True)
        (docs / "quickstart.md").write_text(user_doc, encoding="utf-8")
    return tmp_path


def test_documented_var_passes(tmp_path):
    root = _fixture(tmp_path, config_src='import os\nX = os.environ.get("BAZI_API_HOST", "127.0.0.1")\n',
                    readme="| `BAZI_API_HOST` | 监听地址 |\n")
    missing, documented, used, problems = MOD.check(root)
    assert problems == []
    assert missing == []
    assert documented == ["BAZI_API_HOST"]
    assert used == {"BAZI_API_HOST": {"config.py"}}


def test_missing_var_is_reported(tmp_path):
    root = _fixture(tmp_path, config_src='import os\nX = os.environ.get("BAZI_SECRET_KNOB")\n',
                    readme="# 没有任何变量表\n")
    missing, documented, used, _ = MOD.check(root)
    assert missing == ["BAZI_SECRET_KNOB"]
    assert documented == []
    assert used["BAZI_SECRET_KNOB"] == {"config.py"}


def test_getenv_form_is_detected(tmp_path):
    root = _fixture(tmp_path, config_src='import os\nX = os.getenv("DEEPSEEK_REASONING_EFFORT")\n',
                    readme="DEEPSEEK_REASONING_EFFORT 见此处说明\n")
    missing, documented, _, problems = MOD.check(root)
    assert problems == []
    assert missing == []
    assert documented == ["DEEPSEEK_REASONING_EFFORT"]


def test_env_example_counts_as_documentation(tmp_path):
    root = _fixture(tmp_path, config_src='import os\nX = os.environ.get("BAZI_ONLY_IN_EXAMPLE")\n',
                    readme="无表\n", env_example="# BAZI_ONLY_IN_EXAMPLE=1\n")
    missing, documented, _, _ = MOD.check(root)
    assert missing == []
    assert documented == ["BAZI_ONLY_IN_EXAMPLE"]


def test_user_docs_count_as_documentation(tmp_path):
    root = _fixture(tmp_path, config_src='import os\nX = os.environ.get("BAZI_IN_USER_DOC")\n',
                    readme="无表\n", user_doc="设置 BAZI_IN_USER_DOC 可以调整行为。\n")
    missing, documented, _, _ = MOD.check(root)
    assert missing == []
    assert documented == ["BAZI_IN_USER_DOC"]


def test_whole_word_match_only(tmp_path):
    """子串命中不算：BAZI_HOST 不能因为文档里有 BAZI_API_HOST 而被判为已说明。"""
    root = _fixture(tmp_path, config_src='import os\nX = os.environ.get("BAZI_HOST")\n',
                    readme="只有 `BAZI_API_HOST` 这一行\n")
    missing, _, _, _ = MOD.check(root)
    assert missing == ["BAZI_HOST"]


def test_only_runtime_modules_are_scanned(tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "tool.py").write_text('import os\nos.environ.get("SCRIPT_ONLY_VAR")\n',
                                                  encoding="utf-8")
    _fixture(tmp_path, config_src='import os\nX = os.environ.get("BAZI_DOCUMENTED")\n',
             readme="`BAZI_DOCUMENTED`\n")
    missing, documented, used, problems = MOD.check(tmp_path)
    assert problems == []
    assert missing == []
    assert documented == ["BAZI_DOCUMENTED"]
    assert "SCRIPT_ONLY_VAR" not in used


def test_missing_one_module_is_an_input_problem(tmp_path):
    """少一个必需模块：不能因为「读到的那个模块没有变量」就 PASS。"""
    modules = {name: src for name, src in STUBS.items() if name != "mcp_server.py"}
    root = _fixture(tmp_path, config_src="", readme="\n", modules=modules)
    _, _, used, problems = MOD.check(root)
    assert used == {}
    assert len(problems) == 1
    assert "mcp_server.py" in problems[0]


def test_missing_all_modules_is_an_input_problem(tmp_path):
    root = _fixture(tmp_path, config_src="", readme="\n", modules={})
    _, _, used, problems = MOD.check(root)
    assert used == {}
    assert len(problems) == len(MOD.MODULES)


def test_empty_module_is_an_input_problem(tmp_path):
    root = _fixture(tmp_path, config_src="", readme="\n",
                    modules={**STUBS, "config.py": "   \n"})
    _, _, _, problems = MOD.check(root)
    assert any("config.py" in p and "为空" in p for p in problems), problems


def test_unparsable_module_is_an_input_problem(tmp_path):
    root = _fixture(tmp_path, config_src="", readme="\n",
                    modules={**STUBS, "config.py": "def broken(:\n"})
    _, _, _, problems = MOD.check(root)
    assert any("config.py" in p and "无法解析" in p for p in problems), problems


def test_cli_reports_failure(tmp_path):
    _fixture(tmp_path, config_src='import os\nX = os.environ.get("BAZI_UNDOCUMENTED")\n', readme="\n")
    proc = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT), "--root", str(tmp_path)],
                          capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 1
    assert "BAZI_UNDOCUMENTED" in proc.stdout
    assert "RESULT: FAIL" in proc.stdout


def test_cli_fails_when_a_module_is_missing(tmp_path):
    modules = {name: src for name, src in STUBS.items() if name != "claude_api.py"}
    _fixture(tmp_path, config_src="", readme="\n", modules=modules)
    proc = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT), "--root", str(tmp_path)],
                          capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 1
    assert "modules_read=5" in proc.stdout
    assert "claude_api.py" in proc.stdout
    assert "RESULT: FAIL" in proc.stdout


def test_cli_reports_success(tmp_path):
    _fixture(tmp_path, config_src='import os\nX = os.environ.get("BAZI_OK")\n', readme="`BAZI_OK`\n")
    proc = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT), "--root", str(tmp_path)],
                          capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 0
    assert "modules_read=6" in proc.stdout
    assert "RESULT: PASS" in proc.stdout


def test_real_repository_passes():
    missing, documented, used, problems = MOD.check(ROOT)
    assert problems == []
    assert missing == []
    assert len(documented) == len(used) > 0
