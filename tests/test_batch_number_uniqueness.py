"""`scripts/check_batch_number_uniqueness.py` 的判据测试（e688）。

重点不是「台账当前没有重复」，而是这条门在出现新重复、声明失配、标题无 e-id 时真的会 FAIL。
"""

from __future__ import annotations

import importlib.util
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "check_batch_number_uniqueness", ROOT / "scripts" / "check_batch_number_uniqueness.py"
)
mod = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(mod)


@pytest.fixture()
def status(tmp_path: pathlib.Path) -> pathlib.Path:
    p = tmp_path / "status.md"
    p.write_text("", encoding="utf-8")
    return p


def _run(status: pathlib.Path, text: str) -> tuple[list[str], dict]:
    status.write_text(text, encoding="utf-8")
    return mod.check(status)


def test_clean_ledger_passes(status: pathlib.Path) -> None:
    problems, facts = _run(
        status,
        "## 第 1 批（e001，2026-01-01）\n\n## 第 2 批（e002，2026-01-02）\n",
    )
    assert problems == []
    assert (facts["headings"], facts["distinct"], facts["canonical"]) == (2, 2, 2)


def test_undeclared_duplicate_fails(status: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mod, "LEGACY_DUPLICATES", {})
    problems, _ = _run(status, "## 第 7 批（e100，2026-01-01）\n\n## 第 7 批（e101，2026-01-02）\n")
    assert len(problems) == 1 and "第 7 批出现 2 次" in problems[0]


def test_declared_duplicate_is_legacy_not_failure(status: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mod, "LEGACY_DUPLICATES", {7: ("e100", "e101")})
    problems, facts = _run(status, "## 第 7 批（e100，2026-01-01）\n\n## 第 7 批（e101，2026-01-02）\n")
    assert problems == []
    assert len(facts["legacy_duplicates"]) == 1


def test_declared_identity_mismatch_fails(status: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mod, "LEGACY_DUPLICATES", {7: ("e100", "e101")})
    problems, _ = _run(status, "## 第 7 批（e100，2026-01-01）\n\n## 第 7 批（e999，2026-01-02）\n")
    assert len(problems) == 1 and "与声明不符" in problems[0]


def test_declared_but_no_longer_duplicated_is_stale(status: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mod, "LEGACY_DUPLICATES", {7: ("e100", "e101")})
    problems, facts = _run(status, "## 第 7 批（e100，2026-01-01）\n")
    assert problems == []
    assert len(facts["stale_legacy"]) == 1


def test_heading_without_evidence_id_fails(status: pathlib.Path) -> None:
    problems, _ = _run(status, "## 第 9 批（待定）\n")
    assert len(problems) == 1 and "没有 e-id" in problems[0]


def test_unparseable_batch_heading_fails(status: pathlib.Path) -> None:
    problems, _ = _run(status, "## 第N批（e001，2026-01-01）\n")
    assert len(problems) == 1 and "解析不出批次号" in problems[0]


def test_real_ledger_has_no_undeclared_duplicates() -> None:
    problems, facts = mod.check(ROOT / "docs/acceptance/software-delivery/r13-2026-10-22/status.md")
    assert problems == []
    assert facts["distinct"] + len(facts["legacy_duplicates"]) == facts["headings"]
