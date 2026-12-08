"""`scripts/check_protected_data.py` 的隔离反例（e483）。

受保护数据门的关键不是「能不能读 git」，而是「改了没账」与「账过期」必须被抓住。
这里用假 root（真文件 + 假 `head_reader`）把每条判据钉住，不依赖本仓库的真实工作树。
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest


def _module():
    path = Path(__file__).resolve().parents[1] / "scripts" / "check_protected_data.py"
    spec = importlib.util.spec_from_file_location("check_protected_data_under_test", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


HEADER = "| 路径 | 变化 | 依据 | 残留 |\n|---|---|---|---|"


def _doc(*rows: str) -> str:
    return "# 声明\n\n" + HEADER + "\n" + "\n".join(rows) + "\n"


def _root(tmp_path: Path, files: dict[str, bytes]) -> Path:
    for rel, data in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    return tmp_path


CASE_DB = b'{"cases": []}'


def _snapshot_payload(target: bytes = CASE_DB, **over) -> dict:
    import hashlib
    import json

    data = {
        "snapshot_of": "tests/case_db.json",
        "sha256": hashlib.sha256(target).hexdigest(),
        "bytes": len(target),
        "generated_by": "tests/build_case_db.py：calculate_four_pillars",
        "applicability": "仅回归/索引快照，不作当前口径基准",
        "drift": {"year_pillar": 0, "month_pillar": 0, "day_pillar": 0, "hour_pillar": 0},
    }
    data.update(over)
    return data


def _with_snapshot(files: dict[str, bytes]) -> dict[str, bytes]:
    out = dict(files)
    out.setdefault("tests/case_db.json", CASE_DB)
    if "tests/case_db.snapshot.json" not in out:
        import json

        out["tests/case_db.snapshot.json"] = json.dumps(
            _snapshot_payload(out["tests/case_db.json"]), ensure_ascii=False
        ).encode("utf-8")
    return out


def _evaluate(tmp_path: Path, files, heads, doc, changed, open_residues={"R-44"}, add_snapshot=True):
    mod = _module()
    root = _root(tmp_path, _with_snapshot(files) if add_snapshot else files)
    return mod.evaluate(
        root,
        changed=changed,
        head_reader=lambda path: heads.get(path),
        declarations_text=doc,
        open_residues=set(open_residues),
    )


def test_declared_change_passes(tmp_path):
    code, problems, facts = _evaluate(
        tmp_path,
        {"tests/test_charts.json": b'{"a": 2}'},
        {"tests/test_charts.json": b'{"a": 1}'},
        _doc("| tests/test_charts.json | content | 金标准集被改写，未裁定 | R-44 |"),
        ["tests/test_charts.json"],
    )
    assert (code, problems) == (0, [])
    assert facts == {"protected": 1, "declared": 1, "content": 1, "eol": 0}


def test_undeclared_change_fails(tmp_path):
    code, problems, _ = _evaluate(
        tmp_path,
        {"knowledge-base/solar_terms.json": b"[]"},
        {"knowledge-base/solar_terms.json": b"[1]"},
        _doc("| knowledge-base/bazi_kb.py | content | 无关的声明行占位内容 | R-44 |"),
        ["knowledge-base/solar_terms.json"],
    )
    assert code == 1
    assert any("solar_terms.json" in p and "没有任何声明" in p for p in problems)


def test_stale_declaration_fails(tmp_path):
    code, problems, _ = _evaluate(
        tmp_path,
        {"tests/test_charts.json": b"same"},
        {"tests/test_charts.json": b"same"},
        _doc("| tests/test_charts.json | content | 声明了但其实没改，属陈旧 | R-44 |"),
        ["tests/test_charts.json"],
    )
    assert code == 1
    assert any("陈旧声明" in p for p in problems)


def test_kind_mismatch_fails(tmp_path):
    code, problems, _ = _evaluate(
        tmp_path,
        {"tests/test_charts.json": b'{"a": 2}'},
        {"tests/test_charts.json": b'{"a": 1}'},
        _doc("| tests/test_charts.json | eol | 只改了行尾的说法并不成立 | R-44 |"),
        ["tests/test_charts.json"],
    )
    assert code == 1
    assert any("声明写 eol，实测 content" in p for p in problems)


def test_eol_only_change_can_be_declared_as_eol(tmp_path):
    code, problems, facts = _evaluate(
        tmp_path,
        {"tests/test_charts.json": b'{"a":\r\n1}'},
        {"tests/test_charts.json": b'{"a":\n1}'},
        _doc("| tests/test_charts.json | eol | 仅换行符差异，内容未变 | R-44 |"),
        ["tests/test_charts.json"],
    )
    assert (code, problems) == (0, [])
    assert facts["eol"] == 1


def test_residue_must_be_open(tmp_path):
    code, problems, _ = _evaluate(
        tmp_path,
        {"tests/test_charts.json": b"b"},
        {"tests/test_charts.json": b"a"},
        _doc("| tests/test_charts.json | content | 依据写清楚了但残留号错 | R-99 |"),
        ["tests/test_charts.json"],
    )
    assert code == 1
    assert any("R-99" in p and "不存在或已结案" in p for p in problems)


def test_resolved_residue_fails(tmp_path):
    code, problems, _ = _evaluate(
        tmp_path,
        {"tests/test_charts.json": b"b"},
        {"tests/test_charts.json": b"a"},
        _doc("| tests/test_charts.json | content | 挂了一条已经结案的残留 | R-44 |"),
        ["tests/test_charts.json"],
        open_residues=set(),
    )
    assert code == 1
    assert any("已结案" in p for p in problems)


def test_deleted_protected_file_fails(tmp_path):
    code, problems, _ = _evaluate(
        tmp_path,
        {},
        {"tests/test_charts.json": b"a"},
        _doc("| tests/test_charts.json | content | 声明了但文件已被删除 | R-44 |"),
        ["tests/test_charts.json"],
    )
    assert code == 1
    assert any("被删除" in p for p in problems)


def test_basis_too_short_fails(tmp_path):
    code, problems, _ = _evaluate(
        tmp_path,
        {"tests/test_charts.json": b"b"},
        {"tests/test_charts.json": b"a"},
        _doc("| tests/test_charts.json | content | 改了 | R-44 |"),
        ["tests/test_charts.json"],
    )
    assert code == 1
    assert any("依据太短" in p for p in problems)


def test_invalid_kind_fails(tmp_path):
    code, problems, _ = _evaluate(
        tmp_path,
        {"tests/test_charts.json": b"b"},
        {"tests/test_charts.json": b"a"},
        _doc("| tests/test_charts.json | rewritten | 变化类型不在词表里就算问题 | R-44 |"),
        ["tests/test_charts.json"],
    )
    assert code == 1
    assert any("变化类型只能是" in p for p in problems)


def test_duplicate_row_fails(tmp_path):
    code, problems, _ = _evaluate(
        tmp_path,
        {"tests/test_charts.json": b"b"},
        {"tests/test_charts.json": b"a"},
        _doc(
            "| tests/test_charts.json | content | 第一行声明写清楚了原因 | R-44 |",
            "| tests/test_charts.json | content | 同一个路径又写了一遍，重复 | R-44 |",
        ),
        ["tests/test_charts.json"],
    )
    assert code == 1
    assert any("重复行" in p for p in problems)


def test_missing_header_fails(tmp_path):
    code, problems, _ = _evaluate(
        tmp_path,
        {"tests/test_charts.json": b"b"},
        {"tests/test_charts.json": b"a"},
        "# 只有标题，没有表\n",
        ["tests/test_charts.json"],
    )
    assert code == 1
    assert any("缺少声明表表头" in p for p in problems)


def test_missing_declarations_file_fails(tmp_path):
    mod = _module()
    root = _root(tmp_path, {"tests/test_charts.json": b"b"})
    code, problems, _ = mod.evaluate(
        root,
        changed=["tests/test_charts.json"],
        head_reader=lambda path: b"a",
        declarations_text=None,
        open_residues={"R-44"},
    )
    assert code == 1
    assert any("缺少声明文件" in p for p in problems)


def test_matches_only_protected_patterns():
    mod = _module()
    assert mod._matches("knowledge-base/solar_terms.json")
    assert mod._matches("tests/test_charts.json")
    assert mod._matches("tests/case_db.json")
    assert mod._matches("data/cases.json")
    assert mod._matches("benchmark/datasets/x.jsonl")
    assert mod._matches("tests/fixtures/bazi_calculator_snapshots/e2e_zi_hour.json")
    assert not mod._matches("knowledge-base/bazi_kb.py")
    assert not mod._matches("data/nested/cases.json")
    assert not mod._matches("tests/fixtures/bazi_calculator_snapshots/regenerate.py")
    assert not mod._matches("scripts/check_protected_data.py")


def test_main_on_non_git_dir_fails_cleanly(tmp_path):
    mod = _module()
    empty = tmp_path / "not_a_repo"
    empty.mkdir()
    rc = mod.main([str(empty)])
    assert rc == 1


def test_no_changed_files_and_no_rows_passes(tmp_path):
    code, problems, facts = _evaluate(tmp_path, {}, {}, _doc(), [])
    assert (code, problems) == (0, [])
    assert facts == {"protected": 0, "declared": 0, "content": 0, "eol": 0}


@pytest.mark.parametrize("kind", ["content", "eol"])
def test_kind_tokens_are_the_documented_pair(kind):
    mod = _module()
    assert kind in mod.VALID_KINDS


def test_snapshot_manifest_binding_passes(tmp_path):
    code, problems, _ = _evaluate(
        tmp_path,
        {},
        {},
        _doc(""),
        [],
    )
    assert (code, problems) == (0, [])


def test_missing_snapshot_manifest_fails(tmp_path):
    import json

    manifest = json.dumps(_snapshot_payload(), ensure_ascii=False).encode("utf-8")
    files = {"tests/case_db.json": CASE_DB}
    _root(tmp_path, files)
    (tmp_path / "tests" / "case_db.snapshot.json").write_bytes(manifest)
    (tmp_path / "tests" / "case_db.snapshot.json").unlink()
    code, problems, _ = _evaluate(tmp_path, {}, {}, _doc(""), [], add_snapshot=False)
    assert code == 1
    assert any("缺少快照标注" in p for p in problems)


def test_snapshot_hash_mismatch_fails(tmp_path):
    import json

    files = {"tests/case_db.json": CASE_DB}
    manifest = json.dumps(
        _snapshot_payload(b'{"cases": ["stale"]}'), ensure_ascii=False
    ).encode("utf-8")
    files["tests/case_db.snapshot.json"] = manifest
    code, problems, _ = _evaluate(tmp_path, files, {}, _doc(""), [])
    assert code == 1
    assert any("sha256" in p for p in problems)


def test_snapshot_wrong_target_fails(tmp_path):
    import json

    files = {
        "tests/case_db.json": CASE_DB,
        "tests/case_db.snapshot.json": json.dumps(
            _snapshot_payload(snapshot_of="tests/other.json"), ensure_ascii=False
        ).encode("utf-8"),
    }
    code, problems, _ = _evaluate(tmp_path, files, {}, _doc(""), [])
    assert code == 1
    assert any("snapshot_of" in p for p in problems)


def test_snapshot_missing_field_fails(tmp_path):
    import json

    payload = _snapshot_payload()
    payload.pop("applicability")
    files = {
        "tests/case_db.json": CASE_DB,
        "tests/case_db.snapshot.json": json.dumps(payload, ensure_ascii=False).encode("utf-8"),
    }
    code, problems, _ = _evaluate(tmp_path, files, {}, _doc(""), [])
    assert code == 1
    assert any("缺少字段 applicability" in p for p in problems)


def test_snapshot_binding_ignores_line_endings(tmp_path):
    """同一数据集在 CRLF 检出与 LF 克隆里都要与同一条标注对得上（e702）。

    标注记的是内容身份：`tests/case_db.json` 在主工作树是 CRLF、在干净克隆里是 LF，
    按原始字节比对会克隆里报假红——那等于「标注绑定的是这台机器的检出」。
    """
    import hashlib
    import json

    crlf = b'{"cases": []}\r\n'
    norm = crlf.replace(b"\r\n", b"\n")
    assert hashlib.sha256(norm).hexdigest() != hashlib.sha256(crlf).hexdigest()
    files = {
        "tests/case_db.json": crlf,
        "tests/case_db.snapshot.json": json.dumps(
            _snapshot_payload(norm), ensure_ascii=False
        ).encode("utf-8"),
    }
    code, problems, _ = _evaluate(tmp_path, files, {}, _doc(""), [])
    assert (code, problems) == (0, [])
