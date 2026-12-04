"""release-manifest 身份门禁的回归测试（e250 事故：重复字段未跟随重建）。

门禁必须能拦住「同一份清单里两个交付身份」和「声明与磁盘不符」，否则重建时漏改
installer.payload_exe_* / installer.test_variant_* 仍然会一路 PASS。
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("verify_release_manifest", ROOT / "scripts/verify_release_manifest.py")
mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(mod)

EXE_SHA = "a" * 64
EXE_BYTES = 100


def _manifest(**overrides):
    mf = {
        "bundle": {"exe_sha256": EXE_SHA, "exe_bytes": EXE_BYTES},
        "installer": {
            "sha256": "b" * 64,
            "payload_exe_sha256": EXE_SHA,
            "payload_exe_bytes": EXE_BYTES,
            "test_variant": {"sha256": "c" * 64, "bytes": 200},
            "test_variant_sha256": "c" * 64,
            "test_variant_bytes": 200,
        },
    }
    mf.update(overrides)
    return mf


def _run(mf):
    failures: list[str] = []
    mod.check_declared_identity(mf, EXE_SHA, EXE_BYTES, failures)
    return failures


def test_consistent_manifest_passes():
    assert _run(_manifest()) == []


def test_stale_payload_hash_is_rejected():
    """e250 原始缺陷：payload 字段停在旧版本，bundle 已更新。"""
    mf = _manifest()
    mf["installer"]["payload_exe_sha256"] = "d" * 64
    failures = _run(mf)
    assert len(failures) == 1
    assert "payload_exe_sha256" in failures[0]


def test_stale_payload_bytes_is_rejected():
    mf = _manifest()
    mf["installer"]["payload_exe_bytes"] = 99
    assert any("payload_exe_bytes" in f for f in _run(mf))


def test_variant_hash_self_contradiction_is_rejected():
    mf = _manifest()
    mf["installer"]["test_variant_sha256"] = "e" * 64
    failures = _run(mf)
    assert any("test_variant 哈希自相矛盾" in f for f in failures)


def test_variant_bytes_self_contradiction_is_rejected():
    mf = _manifest()
    mf["installer"]["test_variant_bytes"] = 201
    assert any("test_variant 字节数自相矛盾" in f for f in _run(mf))


def test_missing_variant_file_is_rejected():
    mf = _manifest()
    mf["installer"]["test_variant"]["path"] = "dist/installer/does-not-exist.exe"
    assert any("测试变体不存在" in f for f in _run(mf))


def test_fields_absent_are_tolerated():
    """历史清单可能没有这些重复字段；缺字段不应阻断，只校验存在者。"""
    mf = {"bundle": {"exe_sha256": EXE_SHA}, "installer": {"sha256": "b" * 64}}
    assert _run(mf) == []
