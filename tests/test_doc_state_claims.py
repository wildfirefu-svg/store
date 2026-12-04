"""State-gate regressions use isolated evidence, never the live acceptance ledger."""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

SCRIPT = Path(__file__).with_name("check_doc_state_claims.py")
if not SCRIPT.is_file():
    SCRIPT = Path(__file__).resolve().parents[1] / "scripts/check_doc_state_claims.py"


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")


def identity(path, root):
    return {"path": path.relative_to(root).as_posix(),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


@pytest.fixture
def env(tmp_path):
    spec = importlib.util.spec_from_file_location("state_gate_under_test", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    root = tmp_path / "repo"
    acc = root / "acceptance"
    acc.mkdir(parents=True)
    mod.ROOT, mod.ACC = root, acc
    mod.DOC = acc / "readiness.md"
    mod.STATUS = acc / "status.md"
    checker_path = next(p for p in Path(__file__).resolve().parents
                        if (p / "scripts/check_ledger_consistency.py").is_file()) / "scripts/check_ledger_consistency.py"
    cspec = importlib.util.spec_from_file_location("fixture_ledger", checker_path)
    checker = importlib.util.module_from_spec(cspec)
    cspec.loader.exec_module(checker)
    checker.ROOT = root
    mod._load_checker = lambda: checker
    log = acc / "run.log"
    log.write_bytes(b"4 failed, 190 passed, 8 skipped, 7 deselected, 1 xfailed in 12.34s\r\n")
    receipt = acc / "run.json"
    result = dict(passed=190, failed=4, skipped=8, deselected=7, xfailed=1, errors=0, exit_code=1)
    put(receipt, {"id": "e1", "command": 'python -m pytest tests/ -m "not e2e" -q',
                  "result": result, "artifacts": [identity(log, root)]})
    put(acc / "evidence-index.json", {"entries": [
        {"id": "e1", "artifacts": [identity(receipt, root), identity(log, root)]}]})
    put(acc / "evidence-index-watermark.json", {"entries": 1, "max_id": "e1"})
    put(acc / "residue-registry.json", {"items": [{"id": "R1", "status": "open"}]})
    put(acc / "release-manifest.json", {"installer": {"build_id": "fixture-build"},
                                       "bundle": {"exe_sha256": "a" * 64}})
    put(acc / "fullsuite-baseline.json", {"schema_version": 1, "scope": "repository_non_e2e",
        "execution_status": "completed", "evidence_id": "e1", "receipt": identity(receipt, root)})
    (acc / "adjudication-index.md").write_text("[run](run.json)", encoding="utf-8")
    # Fixed schema, no call to production actual_state during fixture construction.
    state = dict(entries="1", residues_total="1", residues_open="1", links_checked="1",
                 delivery_build="fixture-build", delivery_payload_sha256="a" * 64,
                 latest_fullsuite_evidence="e1",
                 latest_fullsuite_numbers="190 passed / 4 failed / 8 skipped / 7 deselected / 1 xfailed / 0 errors")
    mod.DOC.write_text(mod.render_block(state), encoding="utf-8")
    mod.STATUS.write_text(
        "# 运行台账\n\n## 当前口径（不在此处手写数字）\n\n- 以机器状态块为准。\n",
        encoding="utf-8")
    return mod, acc, state


def test_matching_isolated_sources_pass(env):
    mod, _, state = env
    assert mod.actual_state() == state
    assert mod.main([]) == 0


@pytest.mark.parametrize("write", [False, True])
@pytest.mark.parametrize("bad", ["sha", "residue", "link", "duplicate_id"])
def test_bad_sources_fail_without_writing(env, write, bad):
    mod, acc, _ = env
    if bad == "sha":
        (acc / "run.log").write_bytes(b"changed")
    elif bad == "residue":
        put(acc / "residue-registry.json", {"items": [{"id": "R1", "status": "fake"}]})
    elif bad == "link":
        (acc / "adjudication-index.md").write_text("[broken](missing)", encoding="utf-8")
    else:
        p = acc / "evidence-index.json"
        data = json.loads(p.read_bytes())
        data["entries"].append(data["entries"][0])
        put(p, data)
    before = mod.DOC.read_bytes()
    assert mod.main(["--write"] if write else []) != 0
    assert mod.DOC.read_bytes() == before


def test_watermark_regression_blocks_state_refresh(env):
    """台账被截断到水位线以下时，状态推导必须失败，--write 不得改写 readiness。"""
    mod, acc, _ = env
    p = acc / "evidence-index.json"
    data = json.loads(p.read_bytes())
    put(acc / "evidence-index-watermark.json", {"entries": 2, "max_id": "e2"})
    before = mod.DOC.read_bytes()

    for argv in (["--write"], []):
        code = mod.main(argv)
        assert code != 0
        assert mod.DOC.read_bytes() == before
    assert data["entries"], "fixture 仍应保留原条目"


def test_corrupt_watermark_blocks_state_refresh(env):
    """水位线损坏时不得当作未知或 0 继续刷新状态。"""
    mod, acc, _ = env
    (acc / "evidence-index-watermark.json").write_text("[]", encoding="utf-8")
    before = mod.DOC.read_bytes()

    code = mod.main(["--write"])

    assert code == 2
    assert mod.DOC.read_bytes() == before


def test_watermark_drift_between_prepare_and_commit_aborts(env, monkeypatch):
    """准备与提交之间水位线变化 → 保留原件与候选，不替换 readiness。"""
    mod, acc, _ = env
    before = mod.DOC.read_bytes()
    original_snapshot = mod._snapshot
    calls = {"n": 0}

    def drifting():
        calls["n"] += 1
        if calls["n"] == 2:
            put(acc / "evidence-index-watermark.json", {"entries": 1, "max_id": "e1", "note": "drift"})
        return original_snapshot()

    monkeypatch.setattr(mod, "_snapshot", drifting)
    code = mod.main(["--write"])

    assert code == 2
    assert mod.DOC.read_bytes() == before


def test_historical_summary_cannot_select_baseline(env):
    mod, acc, _ = env
    p = acc / "evidence-index.json"
    data = json.loads(p.read_bytes())
    data["entries"].append({"id": "e999", "summary": "引用权威全量历史，prepared，尚未执行"})
    put(p, data)
    assert mod.actual_state()["latest_fullsuite_evidence"] == "e1"


@pytest.mark.parametrize('write', [False, True])
@pytest.mark.parametrize('missing', ['absent', 'empty', 'null'])
def test_unrelated_artifact_must_have_a_sha_even_when_counts_match(env, write, missing):
    mod, acc, state = env
    extra = acc / 'extra.txt'
    extra.write_bytes(b'not the baseline receipt')
    artifact = {'path': extra.relative_to(mod.ROOT).as_posix()}
    if missing != 'absent':
        artifact['sha256'] = '' if missing == 'empty' else None
    p = acc / 'evidence-index.json'
    idx = json.loads(p.read_bytes())
    idx['entries'].append({'id': 'e2', 'artifacts': [artifact]})
    put(p, idx)
    state['entries'] = '2'
    mod.DOC.write_text(mod.render_block(state), encoding='utf-8')
    before = mod.DOC.read_bytes()
    assert mod.main(['--write'] if write else []) != 0
    assert mod.DOC.read_bytes() == before


@pytest.mark.parametrize("damage", ["missing_pointer", "prepared", "missing_count", "count_conflict", "log_sha", "exit_code", "wrong_command", "echo_command", "python_c_command", "bool_count", "negative_count", "filtered_command", "missing_terminal", "extra_terminal", "unknown_outcome", "warning_only"])
def test_baseline_requires_complete_bound_receipt(env, damage):
    mod, acc, _ = env
    p = acc / "fullsuite-baseline.json"
    pointer = json.loads(p.read_bytes())
    receipt_path = acc / "run.json"
    receipt = json.loads(receipt_path.read_bytes())
    if damage == "missing_pointer":
        p.unlink()
    elif damage == "prepared":
        pointer["execution_status"] = "prepared"
        put(p, pointer)
    else:
        if damage == "missing_count":
            receipt["result"].pop("errors")
        elif damage == "count_conflict":
            receipt["result"]["passed"] += 1
        elif damage == "log_sha":
            receipt["artifacts"][0]["sha256"] = "b" * 64
        elif damage == "exit_code":
            receipt["result"]["exit_code"] = 0
        elif damage == "bool_count":
            receipt["result"]["errors"] = False
        elif damage == "negative_count":
            receipt["result"]["errors"] = -1
        elif damage == "filtered_command":
            receipt["command"] += " -k only_one"
        elif damage == "echo_command":
            receipt["command"] = 'echo -m pytest tests/ -m "not e2e" -q'
        elif damage == "python_c_command":
            receipt["command"] = 'python -c "print(1)" -m pytest tests/ -m "not e2e" -q'
        elif damage in ("missing_terminal", "extra_terminal", "unknown_outcome", "warning_only"):
            log = acc / "run.log"
            raw = log.read_bytes()
            if damage == "missing_terminal":
                raw += b"RUN CRASHED AFTER PARTIAL OUTPUT\r\n"
            elif damage == "extra_terminal":
                raw += raw
            elif damage == "unknown_outcome":
                raw = raw.replace(b"1 xfailed", b"1 invented")
            else:
                raw = b'1 warning in 0.01s\r\n'
                receipt['result'] = dict.fromkeys(receipt['result'], 0)
            log.write_bytes(raw)
            receipt["artifacts"][0] = identity(log, mod.ROOT)
        else:
            receipt["command"] = "python -m pytest tests/test_one.py -q"
        put(receipt_path, receipt)
        pointer["receipt"] = identity(receipt_path, mod.ROOT)
        put(p, pointer)
        # Keep outer identities valid: failure must come from receipt content.
        idx = json.loads((acc / "evidence-index.json").read_bytes())
        idx["entries"][0]["artifacts"][0] = identity(receipt_path, mod.ROOT)
        if damage in ("missing_terminal", "extra_terminal", "unknown_outcome", "warning_only"):
            idx["entries"][0]["artifacts"][1] = identity(acc / "run.log", mod.ROOT)
        put(acc / "evidence-index.json", idx)
    assert mod.main([]) != 0


@pytest.mark.parametrize("damage", ["missing", "twice", "reverse", "duplicate_key", "extra_key", "empty", "bad_sha"])
@pytest.mark.parametrize("write", [False, True])
def test_ambiguous_or_invalid_block_is_never_repaired(env, damage, write):
    mod, _, _ = env
    text = mod.DOC.read_text(encoding="utf-8")
    if damage == "missing":
        text = "# no state"
    elif damage == "twice":
        text += "\n" + text
    elif damage == "reverse":
        text = mod.BLOCK_END + text.replace(mod.BLOCK_END, "")
    elif damage == "duplicate_key":
        text = text.replace(mod.BLOCK_END, "- entries: 1\n" + mod.BLOCK_END)
    elif damage == "extra_key":
        text = text.replace(mod.BLOCK_END, "- invented: 1\n" + mod.BLOCK_END)
    elif damage == "empty":
        text = text.replace("- delivery_build: fixture-build", "- delivery_build: ")
    else:
        text = text.replace("a" * 64, "not-a-sha")
    mod.DOC.write_text(text, encoding="utf-8")
    before = mod.DOC.read_bytes()
    assert mod.main(["--write"] if write else []) != 0
    assert mod.DOC.read_bytes() == before


def test_drift_and_safe_write_preserve_bom_crlf_and_outside_bytes(env):
    mod, _, state = env
    block = mod.render_block(state).replace("- entries: 1", "- entries: 9").replace("\n", "\r\n")
    head, tail = b"\xef\xbb\xbf# outside\r\n\r\n", "\r\n尾部\r\n".encode("utf-8")
    mod.DOC.write_bytes(head + block.encode("utf-8") + tail)
    before = mod.DOC.read_bytes()
    assert mod.main([]) == 1
    assert mod.main(["--write"]) == 0
    assert mod.main([]) == 0
    after = mod.DOC.read_bytes()
    assert after.startswith(head) and after.endswith(tail)
    assert after.replace(b'- entries: 1', b'- entries: 9') == before
    folders = list((mod.DOC.parent / "state-write-receipts").iterdir())
    assert len(folders) == 1
    assert (folders[0] / "before.bin").read_bytes() == before


def test_encoding_failure_preserves_original(env, monkeypatch):
    mod, _, _ = env
    before = mod.DOC.read_bytes()
    monkeypatch.setattr(mod, "render_block", lambda _: "\ud800")
    assert mod.main(["--write"]) != 0
    assert mod.DOC.read_bytes() == before
    assert not (mod.DOC.parent / "state-write-receipts").exists()


def test_replace_failure_preserves_original(env, monkeypatch):
    mod, _, _ = env
    before = mod.DOC.read_bytes()
    monkeypatch.setattr(mod.os, "replace", lambda *_: (_ for _ in ()).throw(OSError("denied")))
    assert mod.main(["--write"]) != 0
    assert mod.DOC.read_bytes() == before


def test_concurrent_document_change_is_not_overwritten(env, monkeypatch):
    mod, _, _ = env
    original = mod._exclusive_write
    def change(path, raw):
        original(path, raw)
        if path.name == "candidate.bin":
            mod.DOC.write_bytes(b"concurrent writer")
    monkeypatch.setattr(mod, "_exclusive_write", change)
    assert mod.main(["--write"]) != 0
    assert mod.DOC.read_bytes() == b"concurrent writer"


def test_concurrent_source_change_is_not_written(env, monkeypatch):
    mod, acc, _ = env
    original = mod._exclusive_write
    before = mod.DOC.read_bytes()
    def change(path, raw):
        original(path, raw)
        if path.name == "candidate.bin":
            (acc / "run.log").write_bytes(b"changed after validation")
    monkeypatch.setattr(mod, "_exclusive_write", change)
    assert mod.main(["--write"]) != 0
    assert mod.DOC.read_bytes() == before


def test_active_sha_needs_explicit_registration(env):
    mod, acc, _ = env
    mod.DOC.write_bytes(mod.DOC.read_bytes().replace(b'- entries: 1', b'- entries: 9'))
    p = acc / "evidence-index.json"
    idx = json.loads(p.read_bytes())
    idx["entries"][0]["artifacts"].append(identity(mod.DOC, mod.ROOT))
    put(p, idx)
    assert mod.main(["--write"]) == 1
    assert mod.main([]) != 0


def test_status_pointer_only_passes(env):
    mod, _, _ = env
    assert mod.check_status_block() == f"{mod.STATUS.name}: 当前口径段无手写现状数字"


@pytest.mark.parametrize("body", [
    "- 台账：**397** 条\n",
    "- 水位线 397/e402\n",
    "- 十门 PASS\n",
    "- user_docs 38 claims\n",
])
def test_status_handwritten_state_numbers_fail(env, body):
    mod, _, _ = env
    mod.STATUS.write_text("## 当前口径\n\n" + body, encoding="utf-8")
    with pytest.raises(ValueError, match="机器状态块"):
        mod.check_status_block()
    assert mod.main([]) == 2


def test_status_section_must_be_unique(env):
    mod, _, _ = env
    mod.STATUS.write_text("## 当前口径\n\n- 无\n## 当前口径\n\n- 无\n", encoding="utf-8")
    with pytest.raises(ValueError, match="恰好一个"):
        mod.check_status_block()
    mod.STATUS.write_text("# 台账\n\n没有该小节。\n", encoding="utf-8")
    assert mod.main(["--write"]) == 2
    assert mod.DOC.read_text(encoding="utf-8").startswith("<!-- acceptance-state:start -->")


def test_doc_claim_count_matches_machine_state(env):
    mod, _acc, state = env
    note = mod.check_doc_claims("索引见 evidence-index.json 1 条。", state, mod.DOC)
    assert "1 处手写现状数字与机器状态一致" in note


def test_doc_claim_count_drift_fails(env):
    mod, _acc, state = env
    with pytest.raises(ValueError, match="条目数手写为 68"):
        mod.check_doc_claims("evidence-index.json 68 条", state, mod.DOC)


def test_doc_without_claim_is_allowed(env):
    mod, _acc, state = env
    assert "0 处" in mod.check_doc_claims("口径见机器状态块。", state, mod.DOC)
