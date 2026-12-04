import re


def score_evidence_coverage(expected, provided):
    expected = expected or []
    provided = provided or []

    if isinstance(provided, str):
        provided = [provided]

    if not expected:
        # 空期望不提供覆盖信号：不得记满分（r181 §2.3 空值合同 / 缺口 I8）。
        return {
            "coverage": None,
            "matched": [],
            "missing": [],
            "extra": list(provided),
            "excluded": "no_expected_evidence",
        }

    matched = []
    missing = []
    provided_lower = [str(p).lower() for p in provided]

    for ev in expected:
        found = False
        ev_lower = str(ev).lower()
        for p in provided_lower:
            if ev_lower in p or re.search(re.escape(ev_lower), p):
                found = True
                break
        if found:
            matched.append(ev)
        else:
            missing.append(ev)

    provided_set = set(provided)
    expected_set = set(expected)
    extra = list(provided_set - expected_set)

    coverage = len(matched) / len(expected) if expected else 1.0

    return {
        "coverage": coverage,
        "matched": matched,
        "missing": missing,
        "extra": extra,
    }


def score_case_evidence(case, model_output_text):
    expected_evidence = case.get('expected_evidence') or []
    if isinstance(expected_evidence, str):
        import json
        try:
            expected_evidence = json.loads(expected_evidence)
        except Exception:
            expected_evidence = [expected_evidence]

    provided = []
    if model_output_text:
        sentences = re.split(r'[。！？；\n]', str(model_output_text))
        for sent in sentences:
            sent = sent.strip()
            if sent:
                provided.append(sent)

    return score_evidence_coverage(expected_evidence, provided)


def summarize_evidence_score(scores):
    """分别报告「有金标证据的行」与「无金标证据被排除的行」（缺口 I8）。

    空期望曾按 1.0 计满分，抬高了平均覆盖；此处显式排除并给出分母，
    便于报告分项撰写（r181 §2.3 第 4 条）。
    """
    scored = [s for s in (scores or []) if s.get("coverage") is not None]
    excluded = [s for s in (scores or []) if s.get("coverage") is None]
    mean_coverage = (
        sum(float(s.get("coverage") or 0.0) for s in scored) / len(scored) if scored else None
    )
    return {
        "mean_coverage": mean_coverage,
        "scored_cases": len(scored),
        "excluded_cases": len(excluded),
        "excluded_reason": "no_expected_evidence" if excluded else None,
    }


def aggregate_evidence_score(scores):
    summary = summarize_evidence_score(scores)
    return summary["mean_coverage"] if summary["mean_coverage"] is not None else None
