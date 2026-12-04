from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("mod", ROOT / "scripts/check_round_ledger_coverage.py")
mod = importlib.util.module_from_spec(_spec)
assert _spec and _spec.loader
_spec.loader.exec_module(mod)

GAP = "\n## 台账覆盖缺口（历史）\n\n- e009：未进批次台账，仅存在于证据索引\n\n## 下一节\n"


def _write(tmp_path: Path, body: str, gap: str | None, ids: list[str]) -> Path:
    # check() 用 root + 规范相对路径定位文件，夹具必须复刻真实布局
    base = tmp_path / mod.STATUS.relative_to(mod.ROOT).parent
    base.mkdir(parents=True, exist_ok=True)
    ledger = base / "evidence-index.json"
    ledger.write_text(
        json.dumps({"entries": [{"id": i, "title": f"t-{i}"} for i in ids]}, ensure_ascii=False), encoding="utf-8"
    )
    status = base / "status.md"
    status.write_text("# 状态\n\n" + body + (gap or ""), encoding="utf-8")
    return tmp_path


def _write_raw(tmp_path: Path, status_text: str, ledger_obj) -> Path:
    base = tmp_path / mod.STATUS.relative_to(mod.ROOT).parent
    base.mkdir(parents=True, exist_ok=True)
    (base / "evidence-index.json").write_text(json.dumps(ledger_obj, ensure_ascii=False), encoding="utf-8")
    (base / "status.md").write_text(status_text, encoding="utf-8")
    return tmp_path


def test_all_entries_in_body_pass(tmp_path):
    root = _write(tmp_path, "第 1 批（e001）\n第 2 批（e002）\n", None, ["e001", "e002"])
    problems, facts = mod.check(root)
    assert problems == []
    assert facts["exact"] == 2 and facts["gap"] == 0
    assert facts["sum_check"] == facts["unique"]


def test_empty_ledger_fails_not_slips_by(tmp_path):
    root = _write(tmp_path, "空\n", None, [])
    problems, _ = mod.check(root)
    assert problems and "解析不到任何条目" in problems[0]


def test_gap_heading_in_prose_is_not_a_section(tmp_path):
    # 正文里用反引号引用小节名，旧版 text.find 会把它当成真标题，导致缺口节被算进正文
    body = "第 1 批（e001）\n\n补记规则见 `## 台账覆盖缺口（历史）` 一节。\n"
    root = _write(tmp_path, body, None, ["e001", "e002"])
    problems, facts = mod.check(root)
    assert facts["gap_sections"] == 0
    assert facts["missing"] == ["e002"]
    assert any("缺少" in p for p in problems)


def test_real_heading_is_detected_even_when_prose_mentions_it(tmp_path):
    gap = "\n## 台账覆盖缺口（历史）\n\n- e002：未进批次台账，仅存在于证据索引\n"
    body = "第 1 批（e001）\n\n补记规则见 `## 台账覆盖缺口（历史）` 一节。\n" + gap
    root = _write(tmp_path, body, None, ["e001", "e002"])
    problems, facts = mod.check(root)
    assert problems == []
    assert facts["gap_sections"] == 1
    assert facts["gap"] == 1 and facts["missing"] == []


def test_duplicate_gap_headings_fail(tmp_path):
    gap = "\n## 台账覆盖缺口（历史）\n\n- e002：未进批次台账，仅存在于证据索引\n\n## 台账覆盖缺口（第二批）\n\n- e003：另一处重复登记\n"
    root = _write(tmp_path, "第 1 批（e001）\n", gap, ["e001", "e002", "e003"])
    problems, facts = mod.check(root)
    assert facts["gap_sections"] == 2
    assert any("必须恰好一处" in p for p in problems)


def test_level3_gap_heading_is_rejected_loudly(tmp_path):
    gap = "\n### 台账覆盖缺口\n\n- e002：未进批次台账，仅存在于证据索引\n"
    root = _write(tmp_path, "第 1 批（e001）\n", gap, ["e001", "e002"])
    problems, facts = mod.check(root)
    assert facts["gap_sections"] == 0
    assert any("形似缺口标题但不合法" in p for p in problems)


def test_malformed_ghost_declaration_fails(tmp_path):
    gap = "\n## 台账覆盖缺口（历史）\n\n- eBAD：这是非法的幽灵缺口记录\n"
    root = _write(tmp_path, "第 1 批（e001）\n", gap, ["e001"])
    problems, _ = mod.check(root)
    assert any("id 形态非法" in p for p in problems)


def test_declaration_without_colon_fails(tmp_path):
    gap = "\n## 台账覆盖缺口（历史）\n\n- e002 未进批次台账因为没有当时记录\n"
    root = _write(tmp_path, "第 1 批（e001）\n", gap, ["e001", "e002"])
    problems, _ = mod.check(root)
    assert any("缺少「id：理由」分隔" in p for p in problems)


def test_broken_index_row_does_not_shrink_denominator(tmp_path):
    status = "# 状态\n\n第 1 批（e01）\n"
    root = _write_raw(tmp_path, status, {"entries": [{"id": "e01"}, {"title": "missing id"}]})
    problems, facts = mod.check(root)
    assert any("缺少字符串 id" in p for p in problems)
    assert facts.get("entries", 0) in (0, 1)


def test_duplicate_index_ids_fail(tmp_path):
    root = _write_raw(
        tmp_path, "# 状态\n\n第 1 批（e01）\n", {"entries": [{"id": "e01"}, {"id": "e01"}, {"id": "e02"}]}
    )
    problems, facts = mod.check(root)
    assert any("id 重复" in p for p in problems)
    assert facts["unique"] == 2


def test_ledger_entries_not_a_list_fails(tmp_path):
    root = _write_raw(tmp_path, "# 状态\n\n第 1 批（e01）\n", {"entries": 417})
    problems, _ = mod.check(root)
    assert any("不是列表" in p for p in problems)


def test_uncovered_entry_fails(tmp_path):
    root = _write(
        tmp_path,
        "第 1 批（e001）\n",
        "\n## 台账覆盖缺口（历史）\n\n- e002：未进批次台账，仅存在于证据索引\n",
        ["e001", "e002", "e003"],
    )
    problems, facts = mod.check(root)
    assert facts["missing"] == ["e003"]
    assert any("既未进批次台账" in p for p in problems)


def test_gap_reason_too_short_fails(tmp_path):
    root = _write(tmp_path, "第 1 批（e001）\n", "\n## 台账覆盖缺口（历史）\n\n- e002：无\n", ["e001", "e002"])
    problems, _ = mod.check(root)
    assert any("理由过短" in p for p in problems)


def test_duplicate_gap_id_fails(tmp_path):
    gap = "\n## 台账覆盖缺口（历史）\n\n- e002：未进批次台账，仅存在于证据索引\n- e002：重复登记同一条\n"
    root = _write(tmp_path, "第 1 批（e001）\n", gap, ["e001", "e002"])
    problems, facts = mod.check(root)
    assert any("重复登记" in p for p in problems)
    assert facts["gap"] == 1


def test_ghost_gap_id_fails(tmp_path):
    root = _write(tmp_path, "第 1 批（e001）\n", "\n## 台账覆盖缺口（历史）\n\n- e999：不在证据索引里的缺口\n", ["e001"])
    problems, _ = mod.check(root)
    assert any("不在证据索引中" in p for p in problems)


def test_range_notation_covers_entries(tmp_path):
    root = _write(tmp_path, "第 9 批（e405–e407）\n", None, ["e405", "e406", "e407"])
    problems, facts = mod.check(root)
    assert problems == []
    assert facts["exact"] == 2 and facts["range_only"] == 1  # 端点被点名，只有中间那条靠区间


def test_overlap_between_range_and_gap_is_counted_once(tmp_path):
    gap = "\n## 台账覆盖缺口（历史）\n\n- e406：未进批次台账，仅存在于证据索引\n"
    root = _write(tmp_path, "第 9 批（e405–e407）\n", gap, ["e405", "e406", "e407"])
    problems, facts = mod.check(root)
    assert problems == []
    assert facts["overlap_range_gap"] == ["e406"]
    assert facts["sum_check"] == facts["unique"] == 3


def test_stale_gap_is_warning_not_failure(tmp_path):
    gap = "\n## 台账覆盖缺口（历史）\n\n- e002：未进批次台账，仅存在于证据索引\n"
    root = _write(tmp_path, "第 1 批（e001）\n第 2 批（e002）已补记\n", gap, ["e001", "e002"])
    problems, facts = mod.check(root)
    assert problems == []
    assert facts["stale_gap"] == ["e002"]


def test_main_writes_json_and_exit_code(tmp_path):
    root = _write(tmp_path, "第 1 批（e001）\n", None, ["e001", "e002"])
    out = tmp_path / "out.json"
    rc = mod.main(["--root", str(root), "--json-out", str(out)])
    assert rc == 2
    assert json.loads(out.read_text(encoding="utf-8"))["ok"] is False


def test_real_repository_passes():
    problems, facts = mod.check(ROOT)
    assert problems == [], problems
    assert facts["entries"] >= 419
    assert facts["sum_check"] == facts["unique"]
