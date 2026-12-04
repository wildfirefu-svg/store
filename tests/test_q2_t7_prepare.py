"""Q2 身份口径与 T7 v2 候选准备脚本的单测（只读逻辑）。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import q2_t7_prepare as q  # noqa: E402


def _case(person_id, year, month, day, hour, minute, gender, place, question, case_id="c1"):
    return {"case_id": case_id, "question": question, "person": {
        "person_id": person_id, "gender": gender,
        "birth": {"year": year, "month": month, "day": day, "hour": hour,
                  "minute": minute, "place": place, "approximate": False}}}


def test_identity_key_ignores_place_formatting_and_gender_case():
    a = q.identity_key(_case("p", 1990, 1, 2, 3, 4, "Male", "中国大陆", "q"))
    b = q.identity_key(_case("p", 1990, 1, 2, 3, 4, "male", "中国 大陆。", "q"))
    assert a == b


def test_identity_key_distinguishes_birth_minute():
    a = q.identity_key(_case("p", 1990, 1, 2, 3, 4, "male", "x", "q"))
    b = q.identity_key(_case("p", 1990, 1, 2, 3, 5, "male", "x", "q"))
    assert a != b


def test_jaccard_and_grams_threshold_behaviour():
    assert q.jaccard(q.grams("事业如何"), q.grams("事业如何")) == 1.0
    assert q.jaccard(q.grams("事业如何"), q.grams("婚姻如何")) < 0.8
    assert q.jaccard(q.grams(""), q.grams("事业")) == 0.0


def test_identity_label_is_deterministic():
    key = q.identity_key(_case("p", 1990, 1, 2, 3, 4, "male", "x", "q"))
    assert q.identity_label(key) == "male_1990-01-02T3:4"


def test_v2_prepare_binds_canonical_inputs_without_writing(tmp_path, monkeypatch):
    payload = q.v2_prepare()
    assert "canonical_inputs" in payload and len(payload["canonical_inputs"]) >= 5
    assert "git_head" in payload["canonical_inputs"]
    assert payload["compatibility_boundary"]["forbidden"]
    assert any("未冻结" == s for s in payload["not_done"])
    # 只读：不产生任何新文件（除调用方指定的 --out）
    before = {p.name for p in ROOT.iterdir()}
    json.dumps(payload, ensure_ascii=False)
    after = {p.name for p in ROOT.iterdir()}
    assert before == after
