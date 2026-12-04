"""清残脚本的路径身份守卫（r181 §6.2）：逃逸、绝对路径、禁区、归档保留都必须被拒。"""
from __future__ import annotations

import importlib.util
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("cleanup_residue", ROOT / "scripts/cleanup_residue.py")
mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(mod)

# r181 §6.2 给出的纯函数反例，全部必须被拒
ESCAPE_CASES = [
    "build/../docs/acceptance",
    "dist/../knowledge-base/bazi_kb.db",
    "build/../../outside",
    "build/../.git",
    "build/../.cache",
    "/etc/passwd",
    "C:/Windows",
    "\\server\share",
    "../outside",
    "",
]


def test_adjudication_escape_cases_rejected():
    for rel in ESCAPE_CASES:
        assert not mod.is_allowed(rel), rel
        ok, rej = mod.plan([rel])
        assert not ok and rej, rel


def test_guarded_and_root_targets_rejected():
    for rel in [".cache", ".cache/jpl/de440s.bsp", ".venv", "docs", "knowledge-base/x.json",
                "tests/a.py", ".git/config", ".tmp", "build", "dist"]:
        assert not mod.is_allowed(rel), rel


def test_keep_policy_and_named_subdir_allowed():
    assert not mod.is_allowed(".tmp/archive")
    assert not mod.is_allowed(".tmp/archive/old.bin")
    assert mod.is_allowed(".tmp/pytest-full-task8-rerun")
    assert mod.is_allowed("build/xuanjizi")


def test_plan_mixed_targets_rejects_whole_batch():
    ok, rej = mod.plan([".tmp/pytest-full-task8-rerun", "build/../docs"])
    assert [e["path"] for e in ok] == [".tmp/pytest-full-task8-rerun"]
    assert rej and rej[0]["reason"].startswith("parent traversal")


def test_apply_requires_confirm_and_deletes_nothing(tmp_path, capsys):
    target = ROOT / ".tmp" / "r181_guard_probe"
    target.mkdir(parents=True, exist_ok=True)
    (target / "x.txt").write_text("x", encoding="utf-8")
    try:
        rc = mod.main(["--targets", ".tmp/r181_guard_probe", "--apply"])
        assert rc == 2 and target.exists()
        assert "requires --confirm" in capsys.readouterr().err
    finally:
        shutil.rmtree(target, ignore_errors=True)


def test_apply_confirmed_deletes_named_subdir(tmp_path):
    target = ROOT / ".tmp" / "r181_del_probe"
    target.mkdir(parents=True, exist_ok=True)
    (target / "x.txt").write_text("x", encoding="utf-8")
    rc = mod.main(["--targets", ".tmp/r181_del_probe", "--apply", "--confirm"])
    assert rc == 0 and not target.exists()
