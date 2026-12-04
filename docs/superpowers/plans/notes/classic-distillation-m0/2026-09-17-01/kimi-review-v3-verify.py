#!/usr/bin/env python3
"""kimi review v3: final-file mechanical verification (read-only, fail-closed).

Verifies the delivered files as they exist on disk:
  kimi-review-v3-export.json  — against the sealed sources (package-files.json,
                                anomalies.json, pending-approval-v1.json), live.
  kimi-review-v3-report.md    — against the export: id tokens, 64-hex values,
                                [start:end] coordinates, section structure.
  kimi-review-v3-coverage-supplement.md — against the export and the v3 file
                                hashes it binds: id tokens, hex values,
                                coordinates, KI registrations, per-section
                                verdicts and dimensions, combination boundary.
  kimi-review-v3-s-mapping-draft.json — S evidence mapping preparation:
                                bindings recomputed live; every git_text /
                                artifact_text evidence entry re-resolved from
                                pinned Git blobs / canonical candidate bytes
                                and slice-compared.
Writes nothing. Any mismatch is collected and exits non-zero.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
PIN = "8902635f5b33c37606cc0dd0ced60077af1dbbd4"
PACK_SHA = "fd8ffcf15f04312aabf363dca4f0cee7403a617bf56781825de439a8e39b8139"
ANOM_SHA = "d320ece7dff88d9b28ec7f257992bf3521a8f22cc8615fe0ce14ae46953b0098"
CAND_SHA = "13d10d3f43e194e07808659a0d83176ab64f85294829e491550344519964b723"
SUPERSEDED_SUPPLEMENT_SHAS = {
    "e8193d77e5cff645561fa26f333d3b3c7a7a2ebc050bbc8df6cbdc2af0e39250",  # v1
    "686bf6852a19667ab793d091f125d0992ffb20dbdb9dd68450d7a8c4d6dd3259",  # v2
}

RULE_IDS = ["smth_241_014", "smth_257_005", "smth_257_006", "smth_257_015",
            "smth_258_013", "smth_258_017", "smth_259_018", "smth_283_011",
            "smth_302_006"]
MCQ_IDS = ["smth_160_mcq_0005", "smth_258_mcq_0016", "smth_302_mcq_0006"]
HOLD_IDS = ["smth_160_005", "smth_257_004", "smth_296_014", "smth_367_035",
            "smth_381_004"]
ORDER = RULE_IDS + MCQ_IDS + HOLD_IDS
EXPECTED_VERDICT = {rid: "hold" for rid in ORDER}
EXPECTED_VERDICT.update({"smth_241_014": "pass", "smth_258_017": "pass",
                         "smth_258_mcq_0016": "pass"})
ERRATA_IDS = {"sm_259_018", "smth_302006", "sm_258_mcq_0016"}
PREFIX_TOKENS = {"smth_"}  # prose mentions of the id prefix, e.g. E2 erratum

failures: list[str] = []
checks = 0


def check(ok: bool, label: str) -> None:
    global checks
    checks += 1
    if not ok:
        failures.append(label)


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def canon(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")


def locate(raw: str, phrase: str) -> list[list[int]]:
    return [[i, i + len(phrase)] for i in range(len(raw)) if raw.startswith(phrase, i)]


def walk_strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from walk_strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from walk_strings(v)


def main() -> None:
    # --- live anchors ---
    check(sha((BASE / "package-files.json").read_bytes()) == PACK_SHA, "anchor package")
    anom_bytes = (BASE / "anomalies.json").read_bytes()
    check(sha(anom_bytes) == ANOM_SHA, "anchor anomalies")
    draft_bytes = (BASE / "pending-approval-v1.json").read_bytes()
    check(sha(draft_bytes) == CAND_SHA, "anchor candidate list")
    gen_sha = sha((BASE / "kimi-review-v3-export.py").read_bytes())

    rows = {r["id"]: r for r in json.loads(anom_bytes)["rows"]}
    draft = json.loads(draft_bytes)
    rule_cands = {c["id"]: c for c in draft["rules"]}
    mcq_cands = {c["id"]: c for c in draft["mcqs"]}
    holds = {h["id"]: h for h in draft["held_rules"]}
    linked_owner: dict[str, tuple[str, dict]] = {}
    for r in rows.values():
        for m in r["linked_mcqs"]:
            linked_owner[m["record"]["id"]] = (r["id"], m)

    # --- export file ---
    exp_bytes = (BASE / "kimi-review-v3-export.json").read_bytes()
    exp_sha = sha(exp_bytes)
    exp = json.loads(exp_bytes)
    check(exp.get("pin") == PIN, "export pin")
    check(draft.get("pin") == PIN, "draft pin")
    check(exp.get("evidence_package_sha256") == PACK_SHA, "export pack sha")
    check(exp.get("anomalies_sha256") == ANOM_SHA, "export anomalies sha")
    check(exp.get("candidate_list_sha256") == CAND_SHA, "export candidate sha")
    check(exp.get("generator_sha256") == gen_sha, "export generator sha")
    check(exp.get("reviewer") == {"actor_id": "kimi", "actor_kind": "ai_agent"}, "reviewer identity")

    # truncation guard: every hex-like string in the export is 40 (pin) or 64 chars
    hex_cells = 0
    ok_len = True
    for v in walk_strings(exp):
        if re.fullmatch(r"[0-9a-f]{16,}", v):
            hex_cells += 1
            if len(v) not in (40, 64):
                ok_len = False
                failures.append(f"hex cell length {len(v)}: {v[:24]}...")
    check(ok_len, "export hex cell lengths")
    export_hashes = {v for v in walk_strings(exp) if re.fullmatch(r"[0-9a-f]{64}", v)}

    items = exp.get("items", [])
    check(len(items) == 17, "item count")
    check([i.get("id") for i in items] == ORDER, "item order")

    record_cells = 0
    spans: set[tuple[int, int]] = set()
    for item in items:
        rid = item["id"]
        track = item.get("track")
        record_cells += 1  # old_record_sha256 always present
        if re.fullmatch(r"[0-9a-f]{64}", item.get("old_record_sha256", "")) is None:
            check(False, f"{rid} old hash format")
        if track == "R9":
            row, cand = rows[rid], rule_cands[rid]
            check(sha(canon(row["record"])) == row["record_sha256"] == cand["old_record_sha256"] == item["old_record_sha256"], f"{rid} old value chain")
            check(sha(canon(cand["candidate_record"])) == cand["candidate_record_sha256"] == item["candidate_record_sha256"], f"{rid} new value chain")
            record_cells += 1
            p = row["proposal"]
            raw = row["raw_text"]
            check(item["candidate_span"] == [p["start"], p["end"]] and raw[p["start"]:p["end"]] == p["new_value"], f"{rid} candidate span/slice")
            spans.add(tuple(item["candidate_span"]))
            check(item["old_original_text"] == cand["fields"]["original_text"]["old"], f"{rid} old excerpt text")
            check(item["candidate_original_text"] == cand["fields"]["original_text"]["new"], f"{rid} candidate excerpt text")
            check(item["candidate_original_text"] == p["new_value"], f"{rid} candidate excerpt == proposal")
            check(item["declared_chapter_index"] == row["chapter_index"], f"{rid} chapter")
            check(item["raw_path"] == row["raw_identity"]["path"] and item["raw_sha256"] == row["raw_identity"]["sha256"], f"{rid} raw identity")
            okp = True
            for ph, expected in item["evidence_phrases"].items():
                if locate(raw, ph) != expected:
                    okp = False
                for s, e in expected:
                    spans.add((s, e))
                    if raw[s:e] != ph:
                        okp = False
            check(okp and bool(item["evidence_phrases"]), f"{rid} evidence phrases")
            okl = True
            row_links = {m["record"]["id"]: m for m in row["linked_mcqs"]}
            for lm in item["linked_mcqs"]:
                m = row_links.get(lm["id"])
                if m is None or not (sha(canon(m["record"])) == m["record_sha256"] == lm["record_sha256"]) or m["jsonl_line_1based"] != lm["jsonl_line_1based"]:
                    okl = False
            check(okl and [lm["id"] for lm in item["linked_mcqs"]] == [m["record"]["id"] for m in row["linked_mcqs"]], f"{rid} linked mcqs")
        elif track == "Q3":
            cand = mcq_cands[rid]
            check(sha(canon(cand["old_record"])) == cand["old_record_sha256"] == item["old_record_sha256"], f"{rid} old value chain")
            check(sha(canon(cand["candidate_record"])) == cand["candidate_record_sha256"] == item["candidate_record_sha256"], f"{rid} new value chain")
            record_cells += 1
            owner = linked_owner.get(rid)
            check(owner is not None and owner[0] == cand["linked_rule_id"] and sha(canon(owner[1]["record"])) == item["old_record_sha256"] and owner[1]["jsonl_line_1based"] == cand["base_jsonl_line_1based"] == item["base_jsonl_line_1based"], f"{rid} cross-file linked record")
            check(item["linked_rule_id"] == cand["linked_rule_id"], f"{rid} linked rule id")
            check(item["linked_rule_old_sha256"] == rows[cand["linked_rule_id"]]["record_sha256"], f"{rid} linked rule old")
            exp_new = rule_cands[cand["linked_rule_id"]]["candidate_record_sha256"] if cand["linked_rule_id"] in rule_cands else None
            check(item["linked_rule_candidate_sha256"] == exp_new, f"{rid} linked rule candidate")
            check(item["replacement"] == cand["replacement"], f"{rid} replacement")
        elif track == "H5":
            row = rows[rid]
            check(holds[rid]["old_record_sha256"] == row["record_sha256"] == item["old_record_sha256"], f"{rid} old value chain")
            check(item["candidate_record_sha256"] is None, f"{rid} no candidate")
            check(sha(canon(row["record"])) == row["record_sha256"], f"{rid} anomalies internal hash")
            check(item["declared_chapter_index"] == row["chapter_index"], f"{rid} chapter")
            check(item["raw_path"] == row["raw_identity"]["path"] and item["raw_sha256"] == row["raw_identity"]["sha256"], f"{rid} raw identity")
            okp = True
            for ph, expected in item["evidence_phrases"].items():
                if locate(row["raw_text"], ph) != expected:
                    okp = False
                for s, e in expected:
                    spans.add((s, e))
                    if row["raw_text"][s:e] != ph:
                        okp = False
            check(okp and bool(item["evidence_phrases"]), f"{rid} evidence phrases")
            row_links = {m["record"]["id"]: m for m in row["linked_mcqs"]}
            okl = True
            for lm in item["linked_mcqs"]:
                m = row_links.get(lm["id"])
                if m is None or not (sha(canon(m["record"])) == m["record_sha256"] == lm["record_sha256"]) or m["jsonl_line_1based"] != lm["jsonl_line_1based"]:
                    okl = False
            check(okl and [lm["id"] for lm in item["linked_mcqs"]] == [m["record"]["id"] for m in row["linked_mcqs"]], f"{rid} linked mcqs")
        else:
            check(False, f"{rid} unknown track")
    check(record_cells == 29, "record hash cells == 29")

    # --- report file ---
    rep_bytes = (BASE / "kimi-review-v3-report.md").read_bytes()
    rep_sha = sha(rep_bytes)
    report = rep_bytes.decode("utf-8")
    check(b"\r" not in rep_bytes, "report no CR")

    legal_ids = set(ORDER)
    for item in items:
        for lm in item.get("linked_mcqs", []):
            legal_ids.add(lm["id"])
        if item.get("linked_rule_id"):
            legal_ids.add(item["linked_rule_id"])
    tokens = set(re.findall(r"\bsm\w*\b", report, re.ASCII))
    bad = tokens - legal_ids - ERRATA_IDS - PREFIX_TOKENS
    check(not bad, f"report id tokens legal (extra={sorted(bad)})")
    z0, z1 = report.index("## 勘误"), report.index("## 逐项结论")
    for eid in ERRATA_IDS:
        check(eid in report[z0:z1] and eid not in report[:z0] and eid not in report[z1:], f"{eid} confined to errata zone")

    long_hex = re.findall(r"\b[0-9a-f]{20,}\b", report, re.ASCII)
    ok_h = True
    for h in long_hex:
        if len(h) == 40 and h == PIN:
            continue
        if len(h) == 64 and h in (export_hashes | {PACK_SHA, ANOM_SHA, CAND_SHA, exp_sha}):
            continue
        ok_h = False
        failures.append(f"report hex not recognized (len={len(h)}): {h[:24]}...")
    check(ok_h, "report hex values known")
    for anchor in (PACK_SHA, ANOM_SHA, CAND_SHA, exp_sha):
        check(anchor in report, f"report carries anchor {anchor[:12]}...")

    coords = re.findall(r"\[(\d+):(\d+)\]", report)
    check(len(coords) > 0, "report cites coordinates")
    for a, b in coords:
        check((int(a), int(b)) in spans, f"coordinate [{a}:{b}] in export span set")

    sections = re.findall(r"\*\*(\d+)\. (sm\w+) — 结论：(pass|hold|fail)", report)
    check(len(sections) == 17, "17 item sections")
    check([int(n) for n, _, _ in sections] == list(range(1, 18)), "section numbering 1..17")
    check([rid for _, rid, _ in sections] == ORDER, "section ids match export order")
    for _, rid, verdict in sections:
        check(verdict == EXPECTED_VERDICT[rid], f"{rid} verdict {verdict}")
    tally = {"pass": 0, "hold": 0, "fail": 0}
    for _, _, v in sections:
        tally[v] += 1
    check(tally == {"pass": 3, "hold": 14, "fail": 0}, "verdict tally 3/14/0")

    # --- coverage supplement ---
    sup_bytes = (BASE / "kimi-review-v3-coverage-supplement.md").read_bytes()
    sup_sha = sha(sup_bytes)
    sup = sup_bytes.decode("utf-8")
    check(b"\r" not in sup_bytes, "supplement no CR")
    for bound in (exp_sha, rep_sha, gen_sha):
        check(bound in sup, f"supplement binds {bound[:12]}...")
    sup_tokens = set(re.findall(r"\bsm\w*\b", sup, re.ASCII))
    bad = sup_tokens - legal_ids - PREFIX_TOKENS
    check(not bad, f"supplement id tokens legal (extra={sorted(bad)})")
    known_sup = export_hashes | {PACK_SHA, ANOM_SHA, CAND_SHA, exp_sha, rep_sha, gen_sha,
                                 *SUPERSEDED_SUPPLEMENT_SHAS}
    ok_h = True
    for h in re.findall(r"\b[0-9a-f]{20,}\b", sup, re.ASCII):
        if len(h) == 40 and h == PIN:
            continue
        if len(h) == 64 and h in known_sup:
            continue
        ok_h = False
        failures.append(f"supplement hex not recognized (len={len(h)}): {h[:24]}...")
    check(ok_h, "supplement hex values known")
    sup_coords = re.findall(r"\[(\d+):(\d+)\]", sup)
    for a, b in sup_coords:
        check((int(a), int(b)) in spans, f"supplement coordinate [{a}:{b}] in span set")

    KI_REGISTER = ["KI-Q160-1", "KI-Q258-1", "KI-Q302-1", "KI-258-017-1", "KI-160-005-1",
                   "KI-257-004-1", "KI-296-014-1", "KI-296-014-2", "KI-367-035-1",
                   "KI-381-004-1", "KI-381-004-2"]
    for ki in KI_REGISTER:
        check(re.search(re.escape(ki) + r"[^\n]{0,120}?\*\*(resolved|unresolved)", sup) is not None,
              f"{ki} registered with disposition")

    EXPECTED_SUP = {
        10: ("fail", {"answer_declarations": "pass", "rule_support": "fail",
                      "condition_scope": "fail", "interpretation_scope": "fail"}),
        11: ("pass", {"answer_declarations": "pass", "rule_support": "pass",
                      "condition_scope": "pass", "interpretation_scope": "pass"}),
        12: ("hold", {"answer_declarations": "pass", "rule_support": "pass",
                      "condition_scope": "pass", "interpretation_scope": "hold"}),
        13: ("fail", {"摘录绑定": "pass", "规则命题": "pass", "条件范围": "fail", "关联题支持": "fail"}),
        14: ("hold", {"摘录绑定": "pass", "规则命题": "hold", "条件范围": "hold", "关联题支持": "hold"}),
        15: ("fail", {"摘录绑定": "fail", "规则命题": "hold", "条件范围": "hold", "关联题支持": "hold"}),
        16: ("fail", {"摘录绑定": "pass", "规则命题": "pass", "条件范围": "fail", "关联题支持": "不适用"}),
        17: ("hold", {"摘录绑定": "pass", "规则命题": "hold", "条件范围": "hold", "关联题支持": "hold"}),
    }
    heads = re.findall(r"### (\d+)\. (\w+)（结论 (?:候选级 )?(pass|hold|fail)", sup, re.ASCII)
    check([int(h[0]) for h in heads] == list(range(10, 18)), "supplement sections 10..17 ordered")
    for n_s, rid, verdict in heads:
        n = int(n_s)
        check(rid == ORDER[n - 1], f"supplement section {n} id")
        check(verdict == EXPECTED_SUP[n][0], f"supplement section {n} verdict")
    for n, (_, dims) in EXPECTED_SUP.items():
        m = re.search(rf"### {n}\. ", sup)
        if m is None:
            continue
        nxt = sup.find("### ", m.end())
        body = sup[m.start():nxt if nxt != -1 else len(sup)]
        for dim, v in dims.items():
            dm = re.search(re.escape(dim) + r"[ ：]*(?:\*\*)?(pass|hold|fail|不适用)", body)
            check(dm is not None and dm.group(1) == v, f"section {n} dimension {dim} == {v}")
    check("关联题支持 **不适用**" in sup, "item 16 linked-mcq dimension explicit n/a")
    check("组合 A" in sup and "组合 B" in sup and "组合 C" in sup, "item 6 combination boundary A/B/C")
    check("旧规则＋候选题" in sup and "候选规则＋候选题" in sup, "combination identities stated")
    check(re.search(r"组合 A（旧规则＋旧题）[^\n]*结论 \*\*fail\*\*", sup) is not None,
          "combination A verdict fail")
    check("条目 6 结论由 pass 更正为 hold" in sup, "item 6 verdict corrected to hold")
    check("{KI-Q258-1, KI-258-017-1}" in sup, "item 11 full KI set registered")
    check(items[5]["id"] == "smth_258_017" and items[10]["id"] == "smth_258_mcq_0016", "combination anchors fixed by order check")
    check(all(e in sup for e in ("E9", "E10", "E11", "E12")), "errata E9-E12 present")
    check("T17-v1 的任务范围与 KI 集合已确认" in sup, "authorization status statement")
    check("pass 2、hold 11、fail 4" in sup, "revised tally stated")

    # --- S evidence mapping draft ---
    mp_bytes = (BASE / "kimi-review-v3-s-mapping-draft.json").read_bytes()
    mp_sha = sha(mp_bytes)
    mp = json.loads(mp_bytes)
    check(b"\r" not in mp_bytes, "mapping no CR")
    check(mp.get("artifact_type") == "q3_s_evidence_mapping_draft", "mapping artifact type")
    bnd = mp.get("bindings", {})
    check(bnd.get("pin") == PIN and bnd.get("evidence_package_sha256") == PACK_SHA
          and bnd.get("anomalies_sha256") == ANOM_SHA and bnd.get("candidate_list_sha256") == CAND_SHA,
          "mapping sealed anchors")
    check(bnd.get("export_sha256") == exp_sha and bnd.get("report_sha256") == rep_sha
          and bnd.get("supplement_sha256") == sup_sha, "mapping v3 file bindings")
    contract_sha = sha((BASE / "2026-09-18-q3-mcq-revision-contract-draft.md").read_bytes())
    check(bnd.get("contract_draft_sha256") == contract_sha, "mapping contract binding")

    top = subprocess.run(["git", "--no-optional-locks", "-C", str(BASE), "rev-parse", "--show-toplevel"],
                         capture_output=True, check=True).stdout.decode().strip()

    def git_blob(path: str) -> bytes:
        p = subprocess.run(["git", "--no-optional-locks", "-C", top, "show", f"{PIN}:{path}"],
                           capture_output=True)
        if p.returncode != 0:
            raise ValueError("git show failed: " + path)
        return p.stdout

    recomputed_hex = {PACK_SHA, ANOM_SHA, CAND_SHA, exp_sha, rep_sha, sup_sha, contract_sha}
    snap_id = rows["smth_258_017"]["raw_identity"]["path"].split("/")[-3]
    recomputed_hex.add(snap_id)  # snapshot dir name inside the sealed raw_identity path
    cand_bytes = canon(mcq_cands["smth_258_mcq_0016"]["candidate_record"])
    subj = mp.get("subject", {})
    check(sha(cand_bytes) == subj.get("mcq_sha256"), "mapping candidate identity")
    recomputed_hex.add(sha(cand_bytes))
    blobs: dict[str, bytes] = {}
    rules_path = "knowledge_base/classic_texts/sanmingtonghui/all_rules.json"
    blobs[rules_path] = git_blob(rules_path)
    rule_rec = json.loads(blobs[rules_path].decode("utf-8"))[3585]
    check(sha(canon(rule_rec)) == subj.get("source_rule_sha256"), "mapping old rule identity (git)")
    check(sha(canon(rows["smth_258_017"]["record"])) == subj.get("source_rule_sha256"),
          "mapping old rule identity (anomalies)")
    recomputed_hex.add(subj.get("source_rule_sha256", ""))

    def resolve_entry(en: dict, label: str) -> None:
        if en.get("kind") == "git_text":
            check(set(en) == {"kind", "commit", "path", "bytes_sha256", "start", "end",
                              "expect", "note"}, f"{label} git_text keys")
            check(en.get("commit") == PIN, f"{label} commit")
            path = en.get("path", "")
            if path not in blobs:
                blobs[path] = git_blob(path)
            blob = blobs[path]
            check(sha(blob) == en.get("bytes_sha256"), f"{label} blob sha")
            recomputed_hex.add(sha(blob))
            text = blob.decode("utf-8")
        elif en.get("kind") == "artifact_text":
            check(set(en) == {"kind", "bytes_sha256", "start", "end", "expect", "note"},
                  f"{label} artifact_text keys")
            check(en.get("bytes_sha256") == sha(cand_bytes), f"{label} artifact sha")
            text = cand_bytes.decode("utf-8")
        else:
            check(False, f"{label} evidence kind")
            return
        s, e2 = en.get("start"), en.get("end")
        check(isinstance(s, int) and isinstance(e2, int)
              and not isinstance(s, bool) and not isinstance(e2, bool), f"{label} int coords")
        ok_bounds = isinstance(s, int) and isinstance(e2, int) and 0 <= s < e2 <= len(text)
        check(ok_bounds, f"{label} coord bounds")
        if ok_bounds:
            check(text[s:e2] == en.get("expect") and len(en.get("expect", "")) > 0,
                  f"{label} slice == expect")

    checks_obj = mp.get("checks", {})
    check(set(checks_obj) == {"answer_declarations", "rule_support", "condition_scope",
                              "interpretation_scope"}, "mapping checks key set")
    for cname, cbody in checks_obj.items():
        check(set(cbody) == {"result", "rationale", "evidence"}, f"{cname} keys")
        check(cbody.get("result") == "pass", f"{cname} result pass")
        check(isinstance(cbody.get("rationale"), str) and len(cbody["rationale"]) > 0,
              f"{cname} rationale nonempty")
        ev = cbody.get("evidence", [])
        check(len(ev) >= 1, f"{cname} evidence nonempty")
        for i, en in enumerate(ev):
            resolve_entry(en, f"{cname}[{i}]")
    ki = mp.get("known_issues", [])
    check([k.get("issue_id") for k in ki] == ["KI-Q258-1", "KI-258-017-1"], "mapping KI set/order")
    for k in ki:
        check(set(k) == {"issue_id", "disposition", "rationale", "evidence"}, f"{k.get('issue_id')} keys")
        check(k.get("disposition") == "resolved", f"{k.get('issue_id')} resolved")
        check(isinstance(k.get("rationale"), str) and len(k["rationale"]) > 0, f"{k.get('issue_id')} rationale")
        check(len(k.get("evidence", [])) >= 1, f"{k.get('issue_id')} evidence")
        for i, en in enumerate(k.get("evidence", [])):
            resolve_entry(en, f"{k.get('issue_id')}[{i}]")

    mp_text = mp_bytes.decode("utf-8")
    mp_ids = set(re.findall(r"\bsm\w*\b", mp_text, re.ASCII))
    check(mp_ids <= {"smth_258_mcq_0016", "smth_258_017"}, "mapping id tokens legal")
    ok_h = True
    for h in re.findall(r"\b[0-9a-f]{20,}\b", mp_text, re.ASCII):
        if len(h) == 40 and h == PIN:
            continue
        if len(h) == 64 and h in recomputed_hex:
            continue
        ok_h = False
        failures.append(f"mapping hex not recomputed (len={len(h)}): {h[:24]}...")
    check(ok_h, "mapping hex values recomputed")

    # --- S record (serialized by the ruling side; kimi verifies byte/content parity) ---
    s_name = "f31366d2ea56f2a1122888b9e96b87b1e9e50a49489c156d62fe34ccfd7489cb"
    s_bytes = (BASE / "reviews" / (s_name + ".json")).read_bytes()
    check(len(s_bytes) == 6211, "S byte length 6211")
    check(sha(s_bytes) == s_name, "H_S == filename stem")
    check(s_bytes == canon(json.loads(s_bytes)), "S bytes are exact canonical JSON, no trailing newline")
    S = json.loads(s_bytes)
    check(set(S) == {"schema_version", "record_type", "contract_sha256", "evidence_package_sha256",
                     "candidate_list_sha256", "mcq_id", "mcq_sha256", "source_rule_id",
                     "source_rule_sha256", "reviewer", "checks", "known_issues", "conclusion",
                     "limitations"}, "S top-level key set")
    check(S["schema_version"] == "1.0" and S["record_type"] == "q3_semantic_review", "S constants")
    check(S["contract_sha256"] == contract_sha, "S contract binding")
    check(S["evidence_package_sha256"] == PACK_SHA and S["candidate_list_sha256"] == CAND_SHA,
          "S sealed anchors")
    check(S["mcq_id"] == "smth_258_mcq_0016" and S["mcq_sha256"] == sha(cand_bytes), "S mcq identity")
    check(S["source_rule_id"] == "smth_258_017" and S["source_rule_sha256"] == sha(canon(rule_rec)),
          "S rule identity")
    check(S["reviewer"] == {"actor_id": "kimi", "actor_kind": "ai_agent", "role": "semantic_reviewer"},
          "S reviewer identity")
    check(S["conclusion"] == "pass", "S conclusion")
    check(S["limitations"] == mp["limitations"], "S limitations verbatim")
    SCHEMA_KEYS = {"kind", "commit", "path", "bytes_sha256", "start", "end"}
    for cname in ("answer_declarations", "rule_support", "condition_scope", "interpretation_scope"):
        sc, mc = S["checks"][cname], mp["checks"][cname]
        check(set(sc) == {"result", "rationale", "evidence"}, f"S {cname} keys")
        check(sc["result"] == mc["result"] and sc["rationale"] == mc["rationale"],
              f"S {cname} result/rationale verbatim")
        check(len(sc["evidence"]) == len(mc["evidence"]), f"S {cname} evidence count")
        for i, (se, me) in enumerate(zip(sc["evidence"], mc["evidence"])):
            check(set(se) <= SCHEMA_KEYS
                  and se == {kk: vv for kk, vv in me.items() if kk in SCHEMA_KEYS},
                  f"S {cname}[{i}] evidence == mapping minus annotations")
    check([k["issue_id"] for k in S["known_issues"]] == ["KI-Q258-1", "KI-258-017-1"], "S KI set/order")
    for k, mk in zip(S["known_issues"], mp["known_issues"]):
        check(set(k) == {"issue_id", "disposition", "rationale", "evidence"}, f"S {k['issue_id']} keys")
        check(k["disposition"] == mk["disposition"] and k["rationale"] == mk["rationale"],
              f"S {k['issue_id']} disposition/rationale verbatim")
        check(len(k["evidence"]) == len(mk["evidence"]), f"S {k['issue_id']} evidence count")
        for i, (se, me) in enumerate(zip(k["evidence"], mk["evidence"])):
            check(set(se) <= SCHEMA_KEYS
                  and se == {kk: vv for kk, vv in me.items() if kk in SCHEMA_KEYS},
                  f"S {k['issue_id']}[{i}] evidence == mapping minus annotations")
    ok_h = True
    for h in re.findall(r"\b[0-9a-f]{64}\b", s_bytes.decode("utf-8"), re.ASCII):
        if h not in recomputed_hex:
            ok_h = False
            failures.append(f"S hex not recomputed: {h[:24]}...")
    check(ok_h, "S hex values recomputed")

    print(json.dumps({
        "checks": checks, "failures": len(failures),
        "record_hash_cells": record_cells, "export_hex_cells": hex_cells,
        "span_set_size": len(spans), "report_coordinates": len(coords),
        "supplement_coordinates": len(sup_coords),
        "export_sha256": exp_sha, "report_sha256": rep_sha,
        "generator_sha256": gen_sha, "supplement_sha256": sup_sha,
        "mapping_sha256": mp_sha, "contract_draft_sha256": contract_sha,
        "s_sha256": sha(s_bytes),
    }, ensure_ascii=False, indent=2))
    for f in failures:
        print("FAIL:", f)
    if failures:
        sys.exit(1)
    print("ALL VERIFICATION CHECKS PASSED")


if __name__ == "__main__":
    main()
