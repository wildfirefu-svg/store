"""payload 清单门禁：载荷目录多一个、少一个、改一个都必须拦下（e373）。"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("verify_release_manifest", ROOT / "scripts/verify_release_manifest.py")
mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(mod)


def _payload(tmp_path: Path) -> Path:
    root = tmp_path / "payload"
    (root / "sub").mkdir(parents=True)
    (root / "XuanJiZi.exe").write_bytes(b"exe-bytes")
    (root / "sub" / "lib.dll").write_bytes(b"dll-bytes")
    return root


def _setup(tmp_path: Path) -> tuple[Path, Path, dict]:
    root = _payload(tmp_path)
    inv_path = tmp_path / "payload-inventory.json"
    inv = mod.write_payload_inventory(str(inv_path), str(root))
    manifest = {"bundle": {"inventory": {
        "path": "dist/payload-inventory.json",
        "files": inv["files"],
        "files_sha256": inv["files_sha256"],
    }}}
    return root, inv_path, manifest


def _check(root: Path, inv_path: Path, manifest: dict) -> list[str]:
    failures: list[str] = []
    mod.check_payload_inventory(manifest, failures, str(root), str(inv_path))
    return failures


def test_matching_inventory_passes(tmp_path):
    root, inv_path, mf = _setup(tmp_path)
    assert _check(root, inv_path, mf) == []


def test_extra_file_in_payload_is_rejected(tmp_path):
    root, inv_path, mf = _setup(tmp_path)
    (root / "leftover.tmp").write_bytes(b"stale")
    failures = _check(root, inv_path, mf)
    assert any("清单外文件" in f and "leftover.tmp" in f for f in failures)


def test_missing_file_is_rejected(tmp_path):
    root, inv_path, mf = _setup(tmp_path)
    (root / "sub" / "lib.dll").unlink()
    failures = _check(root, inv_path, mf)
    assert any("缺失" in f for f in failures)


def test_changed_content_is_rejected(tmp_path):
    root, inv_path, mf = _setup(tmp_path)
    (root / "XuanJiZi.exe").write_bytes(b"exe-bytes-tampered")
    failures = _check(root, inv_path, mf)
    assert any("与磁盘实测不符" in f for f in failures)


def test_absent_bundle_inventory_is_rejected(tmp_path):
    root, inv_path, _mf = _setup(tmp_path)
    failures = _check(root, inv_path, {"bundle": {}})
    assert any("inventory 缺失" in f for f in failures)


def test_manifest_declared_digest_mismatch_is_rejected(tmp_path):
    root, inv_path, mf = _setup(tmp_path)
    mf["bundle"]["inventory"]["files_sha256"] = "0" * 64
    failures = _check(root, inv_path, mf)
    assert any("payload 摘要" in f for f in failures)


def test_inventory_file_missing_is_rejected(tmp_path):
    root, inv_path, mf = _setup(tmp_path)
    inv_path.unlink()
    failures = _check(root, inv_path, mf)
    assert any("清单文件不存在" in f for f in failures)


def test_inventory_entries_are_sorted_and_hashed(tmp_path):
    root, inv_path, _mf = _setup(tmp_path)
    stored = json.loads(inv_path.read_text(encoding="utf-8"))
    paths = [e["path"] for e in stored["entries"]]
    assert paths == sorted(paths)
    assert stored["schema"] == "payload-inventory@1"
    assert stored["files"] == 2
