"""`check_build_preflight.py` 的正反例（e428）。

正例用合成目录复刻真仓库的形状：`dist/XuanJiZi/` 里的现行载荷、`dist/preserved/<id>/` 的
保全副本与其清单、`dist/installer/` 的目标身份。反例逐条对应「额度会被白烧」的真实成因。
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

from scripts import check_build_preflight as gate

ROOT = Path(__file__).resolve().parent.parent
BUILD_ID = "20261117r127"
PAYLOAD = b"payload-v1"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _make_current_payload(root: Path, data: bytes = PAYLOAD) -> Path:
    path = root / "dist/XuanJiZi/XuanJiZi.exe"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def _build_preserved(root: Path, *, name: str = "r126-test", exe: bytes = PAYLOAD,
                     extra: dict[str, bytes] | None = None,
                     manifest: bytes = b"manifest-v1",
                     verification: dict | None = None) -> Path:
    base = root / "dist/preserved" / name
    copy = base / "payload"
    copy.mkdir(parents=True)
    files = {"XuanJiZi.exe": exe, **(extra or {"_internal/a.pyd": b"a" * 10})}
    payload = {}
    for rel, data in files.items():
        target = copy / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        payload[rel] = {"bytes": len(data), "sha256": _sha(data)}
    (base / "RELEASE_MANIFEST.txt").write_bytes(manifest)
    verify = {
        "ok": True,
        "payload_files": len(files),
        "payload_bytes": sum(len(d) for d in files.values()),
        "copied_files": len(files),
        "copied_bytes": sum(len(d) for d in files.values()),
        "missing": [],
        "extra": [],
        "mismatch": [],
        "RELEASE_MANIFEST.txt": {"bytes": len(manifest), "copy_sha256": _sha(manifest)},
    }
    verify.update(verification or {})
    (base / "preservation-inventory.json").write_text(
        json.dumps({"dest": str(base), "payload": payload, "verification": verify}),
        encoding="utf-8")
    return base


def _auth(root: Path, text: str = f"具名授权：{BUILD_ID} 允许 -y") -> Path:
    path = root / "docs/acceptance/auth.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _ready(root: Path) -> Path:
    _make_current_payload(root)
    _build_preserved(root)
    return _auth(root)


def test_valid_setup_passes(tmp_path: Path):
    auth = _ready(tmp_path)
    problems, facts = gate.check(tmp_path, BUILD_ID, "0.1.0", auth)
    assert problems == [], problems
    assert facts["preserved_matching"] == ["dist/preserved/r126-test"]
    assert facts["authorization"]["ref"] == "docs/acceptance/auth.md"
    assert gate.main(["--root", str(tmp_path), "--build-id", "20261117r127",
                      "--authorization-ref", str(auth)]) == 0


def test_missing_payload_fails(tmp_path: Path):
    problems, _ = gate.check(tmp_path, BUILD_ID, "0.1.0", None)
    assert any("现行载荷缺失" in p for p in problems)


def test_no_preservation_fails(tmp_path: Path):
    _make_current_payload(tmp_path)
    problems, _ = gate.check(tmp_path, BUILD_ID, "0.1.0", _auth(tmp_path))
    assert any("没有任何保全副本" in p for p in problems)


def test_nonempty_output_without_authorization_fails(tmp_path: Path):
    _make_current_payload(tmp_path)
    _build_preserved(tmp_path)
    problems, facts = gate.check(tmp_path, BUILD_ID, "0.1.0", None)
    assert facts["output_dir"]["files"] == 1
    assert len(problems) == 1 and "COLLECT" in problems[0], problems


def test_authorization_file_without_build_id_fails(tmp_path: Path):
    auth = _auth(tmp_path, "通用许可，未写明具体 build-id")
    _make_current_payload(tmp_path)
    _build_preserved(tmp_path)
    problems, _ = gate.check(tmp_path, BUILD_ID, "0.1.0", auth)
    assert any("没有写明本次 build-id" in p for p in problems)


def test_authorization_missing_file_fails(tmp_path: Path):
    _make_current_payload(tmp_path)
    _build_preserved(tmp_path)
    problems, _ = gate.check(tmp_path, BUILD_ID, "0.1.0", tmp_path / "docs/nope.md")
    assert any("授权文件不存在" in p for p in problems)


def test_authorization_outside_root_rejected(tmp_path: Path):
    outside = tmp_path.parent / f"{tmp_path.name}-outside-auth.md"
    outside.write_text(f"{BUILD_ID}", encoding="utf-8")
    _make_current_payload(tmp_path)
    _build_preserved(tmp_path)
    problems, _ = gate.check(tmp_path, BUILD_ID, "0.1.0", outside)
    assert any("越出 root" in p for p in problems)


def test_preservation_bytes_mismatch_fails(tmp_path: Path):
    _make_current_payload(tmp_path)
    base = _build_preserved(tmp_path)
    (base / "payload/_internal/a.pyd").unlink()
    problems, facts = gate.check(tmp_path, BUILD_ID, "0.1.0", _auth(tmp_path))
    assert facts["preserved_unusable"] and "清单不一致" in facts["preserved_unusable"][0]
    assert any("没有任何一份自查通过的完整保全副本" in p for p in problems)


def test_preservation_manifest_tampered_fails(tmp_path: Path):
    _make_current_payload(tmp_path)
    base = _build_preserved(tmp_path)
    (base / "RELEASE_MANIFEST.txt").write_bytes(b"manifest-tampered")
    problems, facts = gate.check(tmp_path, BUILD_ID, "0.1.0", _auth(tmp_path))
    assert any("RELEASE_MANIFEST.txt 与清单哈希不符" in item for item in facts["preserved_unusable"])
    assert any("没有任何一份自查通过的完整保全副本" in p for p in problems)


def test_preservation_of_other_payload_fails(tmp_path: Path):
    _make_current_payload(tmp_path, b"payload-v2")
    _build_preserved(tmp_path, exe=PAYLOAD)
    problems, facts = gate.check(tmp_path, BUILD_ID, "0.1.0", _auth(tmp_path))
    assert any("保全的是另一版载荷" in item for item in facts["preserved_unusable"])
    assert any("没有任何一份自查通过的完整保全副本" in p for p in problems)


def test_preservation_verification_not_ok_fails(tmp_path: Path):
    _make_current_payload(tmp_path)
    _build_preserved(tmp_path, verification={"ok": False})
    problems, facts = gate.check(tmp_path, BUILD_ID, "0.1.0", _auth(tmp_path))
    assert any("verification.ok 不为 true" in item for item in facts["preserved_unusable"])
    assert any("没有任何一份自查通过的完整保全副本" in p for p in problems)


def test_installer_target_already_exists_fails(tmp_path: Path):
    auth = _ready(tmp_path)
    target = tmp_path / "dist/installer" / f"XuanJiZi-Setup-0.1.0-{BUILD_ID}.exe"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(b"installer")
    problems, facts = gate.check(tmp_path, BUILD_ID, "0.1.0", auth)
    assert facts["installer_targets"][f"dist/installer/{target.name}"] == "exists"
    assert any("禁止同身份覆盖" in p for p in problems)


def test_build_id_equal_to_current_delivery_fails(tmp_path: Path):
    """现行交付身份从 release-manifest.json 动态读取（R-P11：硬编码 CURRENT_BUILD_ID 会随构建过期）。"""
    manifest = tmp_path / "docs/acceptance/software-delivery/r13-2026-10-22/release-manifest.json"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps({"installer": {"build_id": BUILD_ID}}), encoding="utf-8")
    problems, facts = gate.check(tmp_path, BUILD_ID, "0.1.0", None)
    assert any("同身份覆盖" in p for p in problems)
    assert facts["current_delivery_build_id"] == BUILD_ID


def test_missing_manifest_skips_same_id_check(tmp_path: Path):
    """release-manifest 不可读时跳过同号覆盖检查并如实记录，不拿过期常量拦错对象。"""
    problems, facts = gate.check(tmp_path, BUILD_ID, "0.1.0", None)
    assert facts["current_delivery_build_id"] is None
    assert facts["same_id_check"].startswith("skipped")
    assert not any("同身份覆盖" in p for p in problems)


def test_json_out_written(tmp_path: Path):
    auth = _ready(tmp_path)
    out = tmp_path / "report.json"
    assert gate.main(["--root", str(tmp_path), "--build-id", "20261117r127",
                      "--authorization-ref", str(auth),
                      "--json-out", str(out)]) == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["ok"] is True and data["build_id"] == BUILD_ID


def test_real_repository_is_self_consistent():
    """真仓库只断言**不变式**，不写死具体状态。

    输出目录里是哪一版载荷、保全副本是否覆盖它、`build/r128` 与安装器是否已存在，
    都随构建轮次变化；写死任一具体值都会在另一轮里误报（e437 实测踩到）。不变式是：
    有可复原副本 ⇔ 不报「没有任何可复原副本」；输出目录非空必报 COLLECT 阻塞。
    """
    problems, facts = gate.check(ROOT, BUILD_ID, "0.1.0", None)
    joined = " ".join(problems)
    assert facts["output_dir"]["state"] == "nonempty"
    assert "COLLECT" in joined, problems
    if facts["preserved_matching"]:
        assert "没有任何一份自查通过" not in joined
    else:
        assert "没有任何一份自查通过" in joined, problems
    assert facts["payload"]["sha256"], "载荷身份必须被记录"


def test_workpath_must_not_exist(tmp_path: Path):
    """裁定 §4：新 workpath 须事前不存在，否则会覆盖上一轮的构建工作现场。"""
    (tmp_path / "build/r128").mkdir(parents=True)
    problems, facts = gate.check(tmp_path, BUILD_ID, "0.1.0", None, Path("build/r128"))
    assert any("workpath 已存在" in p for p in problems)
    assert facts["workpath"] == {"path": "build/r128", "exists": True}


def test_workpath_escaping_root_rejected(tmp_path: Path):
    problems, _ = gate.check(tmp_path, BUILD_ID, "0.1.0", None, Path("../outside"))
    assert any("workpath 越出 root" in p for p in problems)


def test_output_dir_absolute_path_recorded(tmp_path: Path):
    """裁定 §4：副作用前记录绝对路径，供人工核对是否就是被授权的那个目录。"""
    _, facts = gate.check(tmp_path, BUILD_ID, "0.1.0", None)
    assert facts["output_abs"] == str((tmp_path / "dist/XuanJiZi").resolve())
    assert facts["payload_abs"] == str((tmp_path / "dist/XuanJiZi/XuanJiZi.exe").resolve())


# --- C4 树静默门（R-91 / R-92）：构建前已跟踪文件必须干净 -------------------

def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True,
                   capture_output=True, text=True, encoding="utf-8", errors="replace")


def _commit_all(root: Path) -> None:
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "preflight@test")
    _git(root, "config", "user.name", "preflight")
    _git(root, "config", "commit.gpgsign", "false")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "ready")


def test_clean_tracked_tree_passes(tmp_path: Path):
    auth = _ready(tmp_path)
    _commit_all(tmp_path)
    problems, facts = gate.check(tmp_path, BUILD_ID, "0.1.0", auth)
    assert problems == [], problems
    assert facts["git_tree"]["dirty_tracked_count"] == 0
    assert len(facts["git_tree"]["head"]) == 40


def test_dirty_tracked_file_fails(tmp_path: Path):
    auth = _ready(tmp_path)
    _commit_all(tmp_path)
    (tmp_path / "docs/acceptance/auth.md").write_text("改动后的授权文本", encoding="utf-8")
    problems, facts = gate.check(tmp_path, BUILD_ID, "0.1.0", auth)
    assert facts["git_tree"]["dirty_tracked_count"] == 1
    assert any("C4 树静默门" in p for p in problems), problems


def test_allow_dirty_is_explicit_and_recorded(tmp_path: Path):
    """排障开关必须显式传，且 facts 里留下 allow_dirty=True——不许静默放行。"""
    auth = _ready(tmp_path)
    _commit_all(tmp_path)
    with auth.open("a", encoding="utf-8") as fh:
        fh.write("\n（排障时的已跟踪改动）")
    problems, facts = gate.check(tmp_path, BUILD_ID, "0.1.0", auth, allow_dirty=True)
    assert problems == [], problems
    assert facts["git_tree"]["allow_dirty"] is True


def test_untracked_only_tree_is_not_blocked_but_policy_is_visible(tmp_path: Path):
    """现行口径只阻断已跟踪改动；未跟踪内容记在 facts 之外，不冒充「树是干净的」。"""
    auth = _ready(tmp_path)
    _commit_all(tmp_path)
    (tmp_path / "experiments/q3").mkdir(parents=True)
    (tmp_path / "experiments/q3/note.txt").write_text("untracked", encoding="utf-8")
    problems, facts = gate.check(tmp_path, BUILD_ID, "0.1.0", auth)
    assert problems == [], problems
    assert facts["git_tree"]["dirty_tracked_count"] == 0


def test_non_git_root_is_recorded_instead_of_blocking(tmp_path: Path):
    """合成目录 / 无 .git 的副本：如实记 not_a_git_repo，不算通过也不算失败。"""
    auth = _ready(tmp_path)
    problems, facts = gate.check(tmp_path, BUILD_ID, "0.1.0", auth)
    assert problems == [], problems
    assert facts["git_tree"] == {"state": "not_a_git_repo"}
