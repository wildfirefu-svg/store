"""身份清单门（e439）测试：比对规则 + 采集函数。

比对函数是纯字典比较，夹具直接构造「记录 vs 现状」；采集函数用 tmp 目录里的最小
`config.py` / `prompts/` / `dist/` 验证解析路径，不碰真仓库的载荷。
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


checker = _load("_check_identity", "scripts/check_identity_manifest.py")
builder = _load("_build_identity_manifest", "scripts/build_identity_manifest.py")


def _payload(candidate_sha: str = "c" * 64) -> dict:
    return {
        "published": {"exe_bytes": 62_011_457, "exe_sha256": "a" * 64},
        "candidate": {"path": "dist/XuanJiZi/XuanJiZi.exe", "bytes": 263_230_562, "sha256": candidate_sha},
        "installers": {"candidate_r128/x.exe": {"path": "dist/installer/x.exe", "bytes": 1, "sha256": "d" * 64}},
    }


def _lock(sha: str = "9" * 64, pinned: dict[str, str] | None = None) -> dict:
    return {
        "path": "requirements-lock.txt",
        "sha256": sha,
        "bytes": 10,
        "pinned": {"fastapi": "0.115.0", "numpy": "2.1.0"} if pinned is None else pinned,
    }


def _recorded() -> dict:
    return {
        "schema": "xuanjizi.identity/1",
        "source": {"git": {"head": "0" * 40}, "file_count": 10, "tree_sha256": "e" * 64},
        "runtime": {"python": "3.14.0", "platform": "Windows-11", "python_executable": "python.exe"},
        "dependencies": {"fastapi": "0.115.0", "numpy": "2.1.0"},
        "dependency_lock": _lock(),
        "knowledge": {"path": "knowledge-base/bazi_kb.db", "bytes": 5, "sha256": "f" * 64},
        "model_config": {
            "variables": {"DEEPSEEK_MODEL": {"env": "DEEPSEEK_MODEL", "default": "flash"}},
            "prompts": {"prompts/core_rules.md": {"bytes": 1, "sha256": "1" * 64}},
        },
        "payload": _payload(),
        "credentials": {"env_present": {}, "approved_real_calls": False, "billing_record": False},
    }


def _current() -> dict:
    cur = _recorded()
    cur.pop("credentials", None)
    cur["source"] = {"git": {"head": "0" * 40}, "file_count": 10, "tree_sha256": "e" * 64}
    return cur


def test_identical_manifest_passes():
    problems, warnings = checker.compare(_recorded(), _current())
    assert problems == []
    assert warnings == []


def test_missing_lock_in_manifest_fails():
    rec = _recorded()
    rec.pop("dependency_lock")
    problems, _ = checker.compare(rec, _current())
    assert any("dependency_lock" in p for p in problems)


def test_lock_file_missing_fails():
    cur = _current()
    cur["dependency_lock"] = None
    problems, _ = checker.compare(_recorded(), cur)
    assert any("requirements-lock.txt 缺失" in p for p in problems)


def test_lock_hash_drift_fails():
    cur = _current()
    cur["dependency_lock"] = _lock(sha="8" * 64)
    problems, _ = checker.compare(_recorded(), cur)
    assert any("锁文件哈希变化" in p for p in problems)


def test_lock_pin_drift_fails():
    cur = _current()
    cur["dependency_lock"] = _lock(pinned={"fastapi": "0.116.0", "numpy": "2.1.0"})
    problems, _ = checker.compare(_recorded(), cur)
    assert any("锁文件 pin 版本变化" in p for p in problems)


def test_lock_disagrees_with_installed_fails():
    rec = _recorded()
    rec["dependency_lock"] = _lock(pinned={"fastapi": "0.114.0", "numpy": "2.1.0"})
    cur = _current()
    cur["dependency_lock"] = _lock(pinned={"fastapi": "0.114.0", "numpy": "2.1.0"})
    problems, _ = checker.compare(rec, cur)
    assert any("锁文件与已安装版本不一致" in p for p in problems)


def test_added_dependency_fails():
    cur = _current()
    cur["dependencies"]["httpx"] = "0.27.0"
    problems, _ = checker.compare(_recorded(), cur)
    assert any("依赖新增" in p for p in problems)


def test_missing_dependency_fails():
    cur = _current()
    del cur["dependencies"]["numpy"]
    problems, _ = checker.compare(_recorded(), cur)
    assert any("依赖消失" in p for p in problems)


def test_dependency_version_drift_fails():
    cur = _current()
    cur["dependencies"]["fastapi"] = "0.116.0"
    problems, _ = checker.compare(_recorded(), cur)
    assert any("fastapi 0.115.0→0.116.0" in p for p in problems)


def test_python_version_drift_fails():
    cur = _current()
    cur["runtime"]["python"] = "3.15.0"
    problems, _ = checker.compare(_recorded(), cur)
    assert any("Python 版本变化" in p for p in problems)


def test_knowledge_drift_fails():
    cur = _current()
    cur["knowledge"] = dict(cur["knowledge"], sha256="9" * 64)
    problems, _ = checker.compare(_recorded(), cur)
    assert any("知识库身份变化" in p for p in problems)


def test_model_variable_drift_fails():
    cur = _current()
    cur["model_config"] = {
        "variables": {"DEEPSEEK_MODEL": {"env": "DEEPSEEK_MODEL", "default": "other"}},
        "prompts": dict(cur["model_config"]["prompts"]),
    }
    problems, _ = checker.compare(_recorded(), cur)
    assert any("模型变量" in p for p in problems)


def test_prompt_drift_fails():
    cur = _current()
    cur["model_config"] = {
        "variables": dict(cur["model_config"]["variables"]),
        "prompts": {"prompts/core_rules.md": {"bytes": 2, "sha256": "2" * 64}},
    }
    problems, _ = checker.compare(_recorded(), cur)
    assert any("提示词文件身份变化" in p for p in problems)


def test_candidate_payload_drift_fails():
    cur = _current()
    cur["payload"] = _payload(candidate_sha="3" * 64)
    problems, _ = checker.compare(_recorded(), cur)
    assert any("载荷 candidate 身份变化" in p for p in problems)


def test_installer_drift_fails():
    cur = _current()
    cur["payload"] = dict(_payload(), installers={})
    problems, _ = checker.compare(_recorded(), cur)
    assert any("安装器" in p for p in problems)


def test_candidate_without_sha_fails():
    rec = _recorded()
    rec["payload"] = _payload(candidate_sha="")
    problems, _ = checker.compare(rec, _current())
    assert any("candidate 没有记录 SHA-256" in p for p in problems)


def test_credential_claim_without_reference_fails():
    rec = _recorded()
    rec["credentials"] = {"approved_real_calls": True, "billing_record": False}
    problems, _ = checker.compare(rec, _current())
    assert any("approval_ref" in p for p in problems)


def test_bad_schema_fails():
    rec = _recorded()
    rec["schema"] = "xuanjizi.identity/0"
    problems, _ = checker.compare(rec, _current())
    assert any("schema" in p for p in problems)


def test_tree_and_head_drift_only_warns():
    cur = _current()
    cur["source"] = {"git": {"head": "1" * 40}, "file_count": 11, "tree_sha256": "8" * 64}
    problems, warnings = checker.compare(_recorded(), cur)
    assert problems == []
    assert any("git HEAD 变化" in w for w in warnings)
    assert any("全树身份变化" in w for w in warnings)


def test_missing_snapshot_only_warns():
    cur = _current()
    del cur["source"]
    problems, warnings = checker.compare(_recorded(), cur)
    assert problems == []
    assert any("未复算全树身份" in w for w in warnings)


def _fake_repo(tmp_path: Path) -> Path:
    (tmp_path / "config.py").write_text(
        'import os\n\nDEEPSEEK_MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-flash")\n'
        'ANTHROPIC_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-x")\n'
        'BAZI_API_PORT = 8000\n',
        encoding="utf-8",
    )
    prompts = tmp_path / "prompts"
    prompts.mkdir()
    (prompts / "core_rules.md").write_text("规则", encoding="utf-8")
    (prompts / "mode1_general.md").write_text("通用", encoding="utf-8")
    kb = tmp_path / "knowledge-base"
    kb.mkdir()
    (kb / "bazi_kb.db").write_bytes(b"fake-kb")
    return tmp_path


def test_model_config_parses_variables_and_prompts(tmp_path: Path):
    root = _fake_repo(tmp_path)
    mc = builder.model_config(root)
    assert mc["variables"] == {
        "DEEPSEEK_MODEL": {"env": "DEEPSEEK_MODEL", "default": "'deepseek-flash'"},
        "ANTHROPIC_MODEL": {"env": "ANTHROPIC_MODEL", "default": "'claude-x'"},
    }
    assert set(mc["prompts"]) == {"prompts/core_rules.md", "prompts/mode1_general.md"}


def test_payload_reads_candidate_and_installers(tmp_path: Path):
    """无清单时只读候选载荷；安装器身份不再写死文件名（e690 起跟随 release-manifest 具名声明）。"""
    root = tmp_path
    payload_dir = root / "dist/XuanJiZi"
    payload_dir.mkdir(parents=True)
    (payload_dir / "XuanJiZi.exe").write_bytes(b"candidate-exe")
    installer_dir = root / "dist/installer"
    installer_dir.mkdir(parents=True)
    (installer_dir / "XuanJiZi-Setup-0.1.0-20261117r128.exe").write_bytes(b"setup")
    block = builder.payload(root)
    assert block["candidate"]["bytes"] == len(b"candidate-exe")
    assert len(block["candidate"]["sha256"]) == 64
    assert block["installers"] == {}
    assert block["published"] == {}


def test_payload_installers_follow_manifest_declarations(tmp_path: Path):
    root = tmp_path
    installer_dir = root / "dist/installer"
    installer_dir.mkdir(parents=True)
    (installer_dir / "setup.exe").write_bytes(b"setup")
    (installer_dir / "setup-noreg.exe").write_bytes(b"setup-noreg")
    manifest = root / "docs/acceptance/software-delivery/r13-2026-10-22/release-manifest.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({
        "build": {"id": "20261204r134"},
        "bundle": {"exe_bytes": 13, "exe_sha256": "a" * 64},
        "installer": {"path": "dist/installer/setup.exe", "sha256": "b" * 64,
                      "test_variant": {"path": "dist/installer/setup-noreg.exe", "sha256": "c" * 64}},
    }), encoding="utf-8")
    block = builder.payload(root)
    assert block["published"]["exe_sha256"] == "a" * 64
    assert block["published"]["build"] == "20261204r134"
    assert set(block["installers"]) == {"released/setup.exe", "released_test_variant/setup-noreg.exe"}


def test_cli_writes_json_and_reports(tmp_path: Path, capsys):
    manifest = tmp_path / "m.json"
    manifest.write_text(json.dumps(_recorded(), ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "report.json"
    code = checker.main(
        ["--root", str(ROOT), "--manifest", str(manifest), "--json-out", str(out)]
    )
    assert code in (0, 2)
    assert out.is_file()
    assert "RESULT:" in capsys.readouterr().out


def test_cli_rejects_missing_manifest(tmp_path: Path):
    code = checker.main(["--root", str(ROOT), "--manifest", str(tmp_path / "nope.json")])
    assert code == 2
