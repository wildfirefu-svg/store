"""`scripts/check_delivery_checklist.py` 的行为测试。"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import check_delivery_checklist as gate  # noqa: E402

PUBLISHED = "a" * 64


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


SETUP_A = "setup-standard-bytes"
SETUP_B = "setup-noreg-bytes"
SETUP_A_PATH = "dist/installer/XuanJiZi-Setup-0.1.0-test.exe"
SETUP_B_PATH = "dist/installer/XuanJiZi-Setup-0.1.0-test-noreg.exe"


def _pack_text(sha_a: str, sha_b: str, python_header: str = "") -> str:
    return (
        "# 干净 Windows 操作包\n\n"
        + python_header
        + "## 9. 修订 v4\n\n"
        "| 文件 | 字节 | 用途 | SHA-256 |\n| --- | --- | --- | --- |\n"
        f"| `{SETUP_A_PATH}` | {len(SETUP_A)} B | 标准 | `{sha_a}` |\n"
        f"| `{SETUP_B_PATH}` | {len(SETUP_B)} B | 免注册 | `{sha_b}` |\n"
    )


def _fixture(tmp: Path, *, candidate_sha: str, rows: str | None = None, criteria: str | None = None,
             extra: str = "", published: str = PUBLISHED, ledger: str = '{"entries":[{"id":"e1"}]}',
             state: str = "（1 条，e1）；`residue-registry.json`（2 条 / open 1）；最近对表 2026-11-25（Round 9，e1）") -> dict:
    doc = tmp / "docs/checklist.md"
    rows = rows if rows is not None else (
        "| 1 | 安装产物 | **已有** | `dist/app.exe` | 未签名 |\n"
        "| 2 | 身份清单 | **部分** | `evidence/e1` | 缺锁文件 |\n"
        "| 3 | F 矩阵 | **缺失** | 无 | 矩阵不存在 |\n"
        "| 4 | Q/S 索引 | **部分** | `notes.md` | 人工未做 |\n"
        "| 5 | 评审 | **缺失** | 无 | 无人填写 |\n"
        "| 6 | 费用 | **缺失** | 无 | 无任何授权 |\n"
        "| 7 | 迁移 | **已有** | `notes.md` | 未在干净机重跑 |\n"
        "| 8 | 说明 | **已有** | `notes.md` | 只做字面量 |\n"
        "| 9 | 已知限制 | **已有** | `notes.md` | R-27 未进已发布产物 |\n"
        "| 10 | 问题结论 | **部分** | `evidence/e1` | 仍有 open |\n"
        "| 11 | 最终验收 | **缺失** | 无 | 无用户接受 |\n"
    )
    criteria = criteria if criteria is not None else (
        "| 1 | 判据一 | **未满足** |\n"
        "| 2 | 判据二 | **部分** |\n"
        "| 3 | 判据三 | **未满足** |\n"
        "| 4 | 判据四 | **部分** |\n"
        "| 5 | 判据五 | **未满足** |\n"
    )
    text = (
        "# 清单\n\n"
        f"> 已发布交付 **r126**（`{published}`）；当前候选（`{candidate_sha}`）。\n"
        f"> 台账：`evidence-index.json`{state}。\n\n"
        "## 1. 11 项提交物\n\n| # | 要求 | 状态 | 产物 | 缺口 |\n| --- | --- | --- | --- | --- |\n"
        + rows
        + "\n## 2. 5 条完成判据\n\n| # | 判据 | 现状 |\n| --- | --- | --- |\n"
        + criteria
        + extra
    )
    _write(doc, text)
    if not (tmp / "dist/app.exe").exists():
        _write(tmp / "dist/app.exe", "x")
    _write(tmp / "notes.md", "n")
    # 清单里点名的台账文件名本身也要存在，否则会被路径核对判成缺口
    _write(tmp / "evidence-index.json", "{}")
    _write(tmp / "residue-registry.json", "{}")
    _write(tmp / "evidence/e1-x.json", "{}")
    inst = tmp / "dist/installer"
    _write(inst / "XuanJiZi-Setup-0.1.0-test.exe", SETUP_A)
    _write(inst / "XuanJiZi-Setup-0.1.0-test-noreg.exe", SETUP_B)
    sha_a = hashlib.sha256(SETUP_A.encode()).hexdigest()
    sha_b = hashlib.sha256(SETUP_B.encode()).hexdigest()
    for name, rel, sha, size in (("manifest-a.json", SETUP_A_PATH, sha_a, len(SETUP_A)),
                                 ("manifest-b.json", SETUP_B_PATH, sha_b, len(SETUP_B))):
        _write(inst / name, json.dumps(
            {"setup": rel, "setup_sha256": sha, "setup_bytes": size}, ensure_ascii=False))
    pack = _write(
        tmp / "docs/acceptance/software-delivery/r13-2026-10-22/r-p11-clean-windows-operation-pack-20261027.md",
        _pack_text(sha_a, sha_b))
    manifest = _write(tmp / "manifest.json", json.dumps({"bundle": {"exe_sha256": published}}))
    ledger_path = _write(tmp / "ledger.json", ledger)
    registry = _write(tmp / "registry.json", json.dumps(
        {"items": [{"id": "R-1", "status": "open"}, {"id": "R-2", "status": "closed"}]}))
    return {
        "root": tmp,
        "doc": doc,
        "ledger": ledger_path,
        "manifest": manifest,
        "candidate_exe": tmp / "dist/app.exe",
        "registry": registry,
        "pack": pack,
    }


def _candidate_sha(tmp: Path) -> str:
    exe = tmp / "dist/app.exe"
    exe.parent.mkdir(parents=True, exist_ok=True)
    exe.write_bytes(b"payload")
    return hashlib.sha256(b"payload").hexdigest()


@pytest.fixture
def ok_case(tmp_path: Path) -> dict:
    return _fixture(tmp_path, candidate_sha=_candidate_sha(tmp_path))


def test_complete_checklist_passes(ok_case):
    problems, facts = gate.check(**ok_case)
    assert problems == []
    assert facts["items"] == 11 and facts["criteria"] == 5
    assert facts["status_counts"] == {"已有": 4, "部分": 3, "缺失": 4}
    assert facts["paths_missing"] == 0


def test_missing_row_fails(tmp_path):
    sha = _candidate_sha(tmp_path)
    rows = "| 1 | 安装产物 | **已有** | `dist/app.exe` | 未签名 |\n"
    case = _fixture(tmp_path, candidate_sha=sha, rows=rows)
    problems, _ = gate.check(**case)
    assert any("提交物行数=1" in p for p in problems)


def test_illegal_status_word_fails(tmp_path):
    sha = _candidate_sha(tmp_path)
    case = _fixture(tmp_path, candidate_sha=sha)
    case["doc"].write_text(case["doc"].read_text(encoding="utf-8").replace("**已有**", "**已完成**", 1),
                           encoding="utf-8")
    problems, _ = gate.check(**case)
    assert any("不在" in p for p in problems)


def test_partial_without_gap_fails(tmp_path):
    sha = _candidate_sha(tmp_path)
    case = _fixture(tmp_path, candidate_sha=sha)
    case["doc"].write_text(case["doc"].read_text(encoding="utf-8").replace("| 缺锁文件 |", "|  |", 1),
                           encoding="utf-8")
    problems, _ = gate.check(**case)
    assert any("没写缺口" in p for p in problems)


def test_present_without_path_fails(tmp_path):
    sha = _candidate_sha(tmp_path)
    case = _fixture(tmp_path, candidate_sha=sha)
    case["doc"].write_text(case["doc"].read_text(encoding="utf-8").replace("`dist/app.exe`", "构建目录", 1),
                           encoding="utf-8")
    problems, _ = gate.check(**case)
    assert any("没有可核路径" in p for p in problems)


def test_named_path_must_exist(tmp_path):
    sha = _candidate_sha(tmp_path)
    case = _fixture(tmp_path, candidate_sha=sha, extra="\n见 `scripts/nowhere.py`。\n")
    problems, facts = gate.check(**case)
    assert facts["paths_missing"] == 1
    assert any("scripts/nowhere.py" in p for p in problems)


def test_unknown_evidence_id_fails(tmp_path):
    sha = _candidate_sha(tmp_path)
    case = _fixture(tmp_path, candidate_sha=sha, extra="\n另见 `evidence/e999`。\n")
    problems, facts = gate.check(**case)
    assert facts["evidence_unknown"] == 1
    assert any("e999" in p for p in problems)


def test_published_sha_must_be_quoted(tmp_path):
    sha = _candidate_sha(tmp_path)
    case = _fixture(tmp_path, candidate_sha=sha)
    case["doc"].write_text(case["doc"].read_text(encoding="utf-8").replace(PUBLISHED, "b" * 64),
                           encoding="utf-8")
    problems, _ = gate.check(**case)
    assert any("已发布载荷" in p for p in problems)


def test_candidate_sha_must_be_quoted(tmp_path):
    sha = _candidate_sha(tmp_path)
    case = _fixture(tmp_path, candidate_sha="c" * 64)
    problems, _ = gate.check(**case)
    assert any("候选载荷" in p for p in problems)


def test_missing_candidate_payload_fails(tmp_path):
    sha = _candidate_sha(tmp_path)
    case = _fixture(tmp_path, candidate_sha=sha)
    case["candidate_exe"].unlink()
    problems, _ = gate.check(**case)
    assert any("候选载荷不存在" in p for p in problems)


def test_broken_ledger_fails(tmp_path):
    sha = _candidate_sha(tmp_path)
    case = _fixture(tmp_path, candidate_sha=sha, ledger='{"entries": 42}')
    problems, _ = gate.check(**case)
    assert any("非空列表" in p for p in problems)


def test_stale_entry_count_fails(tmp_path):
    sha = _candidate_sha(tmp_path)
    case = _fixture(tmp_path, candidate_sha=sha, state=(
        "（9 条，e1）；`residue-registry.json`（2 条 / open 1）；最近对表 2026-11-25（Round 9，e1）"))
    problems, _ = gate.check(**case)
    assert any("台账 9 条" in p for p in problems)


def test_stale_residue_counts_fail(tmp_path):
    sha = _candidate_sha(tmp_path)
    case = _fixture(tmp_path, candidate_sha=sha, state=(
        "（1 条，e1）；`residue-registry.json`（2 条 / open 0）；最近对表 2026-11-25（Round 9，e1）"))
    problems, _ = gate.check(**case)
    assert any("open 0" in p for p in problems)


def test_stale_round_table_fails(tmp_path):
    sha = _candidate_sha(tmp_path)
    case = _fixture(tmp_path, candidate_sha=sha, state=(
        "（1 条，e1）；`residue-registry.json`（2 条 / open 1）；最近对表 2026-11-01（Round 2，e7）"))
    problems, _ = gate.check(**case)
    assert any("对表停在 e7" in p for p in problems)


def test_missing_state_claims_fail(tmp_path):
    sha = _candidate_sha(tmp_path)
    case = _fixture(tmp_path, candidate_sha=sha, state="（1 条，e1）")
    problems, _ = gate.check(**case)
    assert any("没写残留现状" in p for p in problems)


def test_real_repository_passes():
    problems, facts = gate.check()
    assert problems == []
    assert facts["items"] == 11 and facts["criteria"] == 5
    assert facts["paths_missing"] == 0 and facts["evidence_unknown"] == 0


def test_pack_installers_ok(tmp_path: Path) -> None:
    problems, facts = gate.check(**_fixture(tmp_path, candidate_sha=_candidate_sha(tmp_path)))
    assert problems == []
    assert facts["pack_installers"] == 2


def test_pack_declared_sha_must_match_disk(tmp_path: Path) -> None:
    fx = _fixture(tmp_path, candidate_sha=_candidate_sha(tmp_path))
    text = fx["pack"].read_text(encoding="utf-8").replace(
        hashlib.sha256(SETUP_A.encode()).hexdigest(), "c" * 64)
    fx["pack"].write_text(text, encoding="utf-8")
    problems, _ = gate.check(**fx)
    assert any("安装器 SHA-256 与实际不符" in p for p in problems)


def test_pack_missing_installer_is_reported(tmp_path: Path) -> None:
    fx = _fixture(tmp_path, candidate_sha=_candidate_sha(tmp_path))
    (tmp_path / SETUP_B_PATH).unlink()
    problems, _ = gate.check(**fx)
    assert any("安装器不存在" in p for p in problems)


def test_pack_sidecar_manifest_must_agree(tmp_path: Path) -> None:
    fx = _fixture(tmp_path, candidate_sha=_candidate_sha(tmp_path))
    sidecar = tmp_path / "dist/installer/manifest-a.json"
    sidecar.write_text(json.dumps(
        {"setup": SETUP_A_PATH, "setup_sha256": "d" * 64, "setup_bytes": len(SETUP_A)}), encoding="utf-8")
    problems, _ = gate.check(**fx)
    assert any("setup_sha256 与操作包声明不一致" in p for p in problems)


def test_pack_requires_current_transport_section(tmp_path: Path) -> None:
    fx = _fixture(tmp_path, candidate_sha=_candidate_sha(tmp_path))
    fx["pack"].write_text("# 旧包\n\n| `dist/installer/old.exe` | 1 B | 旧 | `" + "e" * 64 + "` |\n",
                          encoding="utf-8")
    problems, _ = gate.check(**fx)
    assert any("修订 v4" in p for p in problems)
