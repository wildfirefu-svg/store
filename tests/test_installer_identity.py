"""`scripts/check_installer_identity.py` 的行为测试。"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import check_installer_identity as gate  # noqa: E402

INSTALLER_BYTES = b"installer-bytes-stand-in"
PAYLOAD_BYTES = b"payload-exe-stand-in"
OLD_PAYLOAD_BYTES = b"previous-payload-exe"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _write(path: Path, data: bytes) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def _write_json(path: Path, obj: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def _tree(tmp_path: Path, *, installer_sha: str | None = None, payload: bytes = PAYLOAD_BYTES) -> tuple[Path, Path]:
    """造一棵最小仓库根：已发布集 + 一份 manifest + 当前载荷 exe。"""
    _write(tmp_path / "dist/installer/Setup.exe", INSTALLER_BYTES)
    _write(tmp_path / "dist/XuanJiZi/XuanJiZi.exe", payload)
    _write_json(
        tmp_path / "dist/installer/manifest-20260101r1.json",
        {
            "setup": "dist/installer/Setup.exe",
            "setup_sha256": installer_sha or _sha(INSTALLER_BYTES),
            "setup_bytes": len(INSTALLER_BYTES),
            "app_exe_sha256": _sha(payload),
            "app_exe_bytes": len(payload),
            "build_id": "20260101r1",
            "variant": "default",
        },
    )
    release = _write_json(
        tmp_path / "release-manifest.json",
        {
            "installer": {"path": "dist/installer/Setup.exe", "sha256": _sha(INSTALLER_BYTES), "bytes": len(INSTALLER_BYTES)},
            "bundle": {
                "path": "dist/XuanJiZi/XuanJiZi.exe",
                "exe": "dist/XuanJiZi/XuanJiZi.exe",
                "exe_sha256": _sha(payload),
                "exe_bytes": len(payload),
            },
        },
    )
    return tmp_path, release


def _run(root: Path, release: Path) -> int:
    return gate.main(["--root", str(root), "--manifest", str(release)])


def test_passes_on_consistent_tree(tmp_path: Path, capsys) -> None:
    root, release = _tree(tmp_path)
    assert _run(root, release) == 0
    out = capsys.readouterr().out
    assert "RESULT: PASS (4 artifact(s) match their recorded sha256/bytes" in out
    assert "released=2 installer_manifests=1 current_payload=yes" in out


def test_fails_when_installer_sha_drifts(tmp_path: Path, capsys) -> None:
    root, release = _tree(tmp_path, installer_sha="0" * 64)
    assert _run(root, release) == 1
    out = capsys.readouterr().out
    assert "RESULT: FAIL" in out
    assert "manifest-20260101r1.json" in out


def test_fails_when_payload_exe_drifts(tmp_path: Path, capsys) -> None:
    root, release = _tree(tmp_path)
    # 新构建把载荷 exe 换掉，但清单里最新 manifest 仍指旧的那份。
    _write(root / "dist/XuanJiZi/XuanJiZi.exe", OLD_PAYLOAD_BYTES)
    assert _run(root, release) == 1
    out = capsys.readouterr().out
    assert "current_payload" in out


def test_skips_absent_setup_instead_of_failing(tmp_path: Path, capsys) -> None:
    root, release = _tree(tmp_path)
    # 旧构建目录被清理过：那份 manifest 在场、它指的安装器不在场，只记 skip。
    _write_json(
        root / "dist/installer/manifest-20251231r0.json",
        {
            "setup": "dist/installer/Setup-cleaned.exe",
            "setup_sha256": "a" * 64,
            "setup_bytes": 123,
            "build_id": "20251231r0",
            "variant": "default",
        },
    )
    assert _run(root, release) == 0
    out = capsys.readouterr().out
    assert "[skip] dist/installer/manifest-20251231r0.json" in out


def test_falls_back_to_preserved_copy(tmp_path: Path, capsys) -> None:
    root, release = _tree(tmp_path)
    # 工作副本被下一次构建覆盖（当前载荷换成了另一份），已发布那份退到保全目录。
    _write(root / "dist/preserved/r1/payload/XuanJiZi.exe", PAYLOAD_BYTES)
    _write(root / "dist/XuanJiZi/XuanJiZi.exe", OLD_PAYLOAD_BYTES)
    _write_json(
        root / "dist/installer/manifest-20260102r2.json",
        {
            "setup": "dist/installer/Setup.exe",
            "setup_sha256": _sha(INSTALLER_BYTES),
            "setup_bytes": len(INSTALLER_BYTES),
            "app_exe_sha256": _sha(OLD_PAYLOAD_BYTES),
            "app_exe_bytes": len(OLD_PAYLOAD_BYTES),
            "build_id": "20260102r2",
            "variant": "default",
        },
    )
    assert _run(root, release) == 0
    out = capsys.readouterr().out
    assert "-> dist/preserved/r1/payload/XuanJiZi.exe" in out


def test_json_out_records_each_decision(tmp_path: Path, capsys) -> None:
    root, release = _tree(tmp_path)
    out_path = tmp_path / "identity.json"
    assert gate.main(["--root", str(root), "--manifest", str(release), "--json-out", str(out_path)]) == 0
    report = json.loads(out_path.read_text(encoding="utf-8"))
    assert report["released"][0]["label"] == "installer"
    assert report["released"][0]["ok"] is True
    assert report["installer_manifests"][0]["present"] is True
    assert report["current_payload"]["ok"] is True
