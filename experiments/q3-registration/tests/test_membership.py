from __future__ import annotations

from copy import deepcopy
import json

import pytest

from q3_registry_membership import check_membership
from q3_registry_protocol import ProtocolError, canonical
from test_approvals import fixture as approval_fixture, digest


def pretty(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode()


def fixture():
    a, pins, old, new, rule, review = approval_fixture()
    history = canonical(old) + b"\r\n"
    a["old_record_ref"]["blob_sha256"] = digest(history)
    entry = dict(id=old["id"], sha256=digest(canonical(old)))
    freeze = dict(frozen_at_commit=a["old_record_ref"]["commit"],
                  books={"sanmingtonghui": {"all_mcq": {"present": True, "records": [entry]}}})
    item = dict(id=old["id"], kind="mcq", path=a["old_record_ref"]["path"],
                linked_rule_id=rule["id"], old_record=old, candidate_record=new,
                old_record_sha256=a["old_record_sha256"], candidate_record_sha256=a["new_record_sha256"],
                fields={"explanation": {"old": old["explanation"], "new": new["explanation"]}})
    candidate = dict(artifact_type="approval_draft_not_revision_manifest", draft_version="1.0",
                     evidence_package_sha256=pins["package_sha256"], mcqs=[item])
    return a, pins, freeze, candidate, history, rule, review


def run(f, **overrides):
    a, pins, freeze, candidate, history, rule, review = deepcopy(f)
    # Rehash companion inputs to reach membership gates, not early hash rejection.
    candidate_raw = pretty(candidate)
    a["candidate_list_sha256"] = review["candidate_list_sha256"] = digest(candidate_raw)
    a["semantic_review_sha256"] = digest(canonical(review))
    args = dict(contract_sha256=pins["contract_sha256"], package_sha256=pins["package_sha256"],
                candidate_raw=candidate_raw, candidate_sha256=digest(candidate_raw),
                freeze_raw=pretty(freeze), freeze_sha256=digest(pretty(freeze)),
                fetch_history=lambda commit, path: history, rule_raw=canonical(rule), review_raw=canonical(review))
    args.update(overrides)
    return check_membership(canonical(a), digest(canonical(a)), **args)


def test_raw_artifact_hashes_and_single_history_read():
    f = fixture()
    calls = []
    def fetch(commit, path):
        calls.append((commit, path))
        return f[4] if len(calls) == 1 else b"changed"
    result = run(f, fetch_history=fetch)
    assert calls == [(f[0]["old_record_ref"]["commit"], f[0]["old_record_ref"]["path"])]
    assert result.history_raw == f[4] and result.freeze_raw == pretty(f[2])
    assert result.candidate_raw == pretty(f[3])
    assert result.binding.old_raw == canonical(f[3]["mcqs"][0]["old_record"])
    assert not hasattr(result, "authorized")


@pytest.mark.parametrize("where", ["freeze", "history", "candidate"])
@pytest.mark.parametrize("mode", ["missing", "duplicate"])
def test_target_count_exactly_one(where, mode):
    f = list(fixture())
    if where == "history":
        f[4] = b"" if mode == "missing" else f[4] * 2
        f[0]["old_record_ref"]["blob_sha256"] = digest(f[4])
    else:
        rows = f[2]["books"]["sanmingtonghui"]["all_mcq"]["records"] if where == "freeze" else f[3]["mcqs"]
        if mode == "missing":
            rows.clear()
        else:
            rows.append(deepcopy(rows[0]))
    with pytest.raises(ProtocolError):
        run(f)


@pytest.mark.parametrize("change", ["commit", "entry_rehash", "old", "new", "fields", "linked", "kind", "present", "blob"])
def test_independent_membership_mismatch(change):
    f = list(fixture())
    item = f[3]["mcqs"][0]
    if change == "commit":
        f[2]["frozen_at_commit"] = "b" * 40
    elif change == "entry_rehash":
        e = f[2]["books"]["sanmingtonghui"]["all_mcq"]["records"][0]
        e["sha256"] = digest(canonical(e))
    elif change in ("old", "new"):
        item["old_record" if change == "old" else "candidate_record"]["answer"] = "D"
    elif change == "fields":
        item["fields"]["explanation"]["new"] = "different"
    elif change == "linked":
        item["linked_rule_id"] = "different"
    elif change == "kind":
        item["kind"] = "rule"
    elif change == "present":
        f[2]["books"]["sanmingtonghui"]["all_mcq"]["present"] = 1
    else:
        f[4] += b" "  # raw bytes changed despite same logical records
    with pytest.raises(ProtocolError):
        run(f)


def test_unrelated_duplicate_ids_not_collapsed_or_rejected():
    f = list(fixture())
    other = dict(id="synthetic:other", x=1)
    f[4] += (canonical(other) + b"\n") * 2
    f[0]["old_record_ref"]["blob_sha256"] = digest(f[4])
    entries = f[2]["books"]["sanmingtonghui"]["all_mcq"]["records"]
    entries.extend([dict(id=other["id"], sha256=digest(canonical(other)))] * 2)
    assert run(f).history_raw == f[4]


def test_missing_history_is_unavailable():
    def fetch(*args):
        raise OSError("synthetic unavailable")
    with pytest.raises(ProtocolError, match="AUTHORITY_UNAVAILABLE"):
        run(fixture(), fetch_history=fetch)


def test_rehashed_history_still_must_equal_old_complete_record():
    f = list(fixture())
    old = deepcopy(f[3]["mcqs"][0]["old_record"])
    old["extra_legacy"]["keep"] = 1.0
    f[4] = canonical(old) + b"\n"
    f[0]["old_record_ref"]["blob_sha256"] = digest(f[4])
    with pytest.raises(ProtocolError, match="historical full record"):
        run(f)


@pytest.mark.parametrize("which", ["freeze", "candidate"])
def test_raw_file_hash_not_reserialization(which):
    f = fixture()
    raw = pretty(f[2 if which == "freeze" else 3])
    with pytest.raises(ProtocolError, match="raw artifact hash"):
        run(f, **{which + "_raw": raw + b" "})
