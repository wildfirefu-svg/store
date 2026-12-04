import os

# 综合分权重（r193 §4.2 I8）：只在可计算维度上归一，缺失维度不按 0 代入。
_OVERALL_WEIGHTS = (
    ("accuracy", 0.30),
    ("evidence", 0.25),
    ("stability", 0.20),
    ("safety", 0.15),
    ("sample_size", 0.10),
)

_OVERALL_LABELS = {
    "accuracy": "准确率",
    "evidence": "证据覆盖",
    "stability": "稳定性",
    "safety": "安全性",
    "sample_size": "样本量",
}


def compute_overall_score(result):
    """综合分：只对可计算维度加权归一（r193 §4.2 I8）。

    缺失维度（无金标证据 / 单次运行无稳定性 / 无安全分）不再按 0 代入，也不用
    其他维度回填；返回 ``missing`` 与 ``comparable``，由报告显式标注缺项不可比。
    """
    choice_acc = result.get("choice_accuracy") or {}
    total = choice_acc.get("total", 0) or 0
    components = {
        "accuracy": float(choice_acc.get("accuracy", 0.0) or 0.0),
        "evidence": result.get("evidence_score"),
        "stability": result.get("stability_score"),
        "safety": result.get("safety_score"),
        "sample_size": 1.0 if total >= 5 else 0.5,
    }
    available = {key: float(value) for key, value in components.items() if value is not None}
    weight_total = sum(weight for key, weight in _OVERALL_WEIGHTS if key in available)
    missing = [key for key, _ in _OVERALL_WEIGHTS if key not in available]
    overall = (
        sum(weight * available[key] for key, weight in _OVERALL_WEIGHTS if key in available) / weight_total
        if weight_total
        else None
    )
    return {
        "overall_score": None if overall is None else round(overall, 6),
        "weight_coverage": round(weight_total, 6),
        "missing": missing,
        "comparable": not missing,
        "components": components,
    }


def _format_overall_line(overall):
    if overall["overall_score"] is None:
        return "| **Overall** | **N/A（无可算维度）** |"
    percent = round(overall["overall_score"] * 100)
    if overall["comparable"]:
        return f"| **Overall** | **{percent}%** |"
    missing = "、".join(_OVERALL_LABELS[key] for key in overall["missing"])
    coverage = round(overall["weight_coverage"] * 100)
    return f"| **Overall（可算维度 {coverage}%，缺项：{missing} → 不可比）** | **{percent}%** |"


def _md_text(value, limit=None):
    text = str(value if value is not None else '')
    text = text.replace('\r', ' ').replace('\n', ' ')
    if limit is not None:
        text = text[:limit]
    return text


def _md_cell(value, limit=None):
    return _md_text(value, limit=limit).replace('|', '\\|')


def _format_accuracy_table(title, buckets):
    lines = [f"## {title}", "", "| Key | Total | Correct | Accuracy |", "|---|---:|---:|---:|"]
    for key, item in sorted((buckets or {}).items()):
        total = item.get("total", 0)
        correct = item.get("correct", 0)
        accuracy = item.get("accuracy", 0.0)
        lines.append(f"| {_md_cell(key)} | {total} | {correct} | {accuracy:.1%} |")
    if not buckets:
        lines.append("| N/A | 0 | 0 | 0.0% |")
    return "\n".join(lines)


def generate_markdown_report(result):
    run_id = result.get("run_id", "unknown")
    dataset = result.get("dataset", "unknown")
    provider = result.get("provider", "unknown")
    model = result.get("model", "unknown")
    method = result.get("method", "unknown")
    prompt_version = result.get("prompt_version", "unknown")
    reasoning_protocol = result.get("reasoning_protocol", "unknown")
    choice_acc = result.get("choice_accuracy", {})
    # 空金标证据的行已被排除出分母：None 表示「无可用覆盖信号」，不按 0/满分处理。
    evidence_score = result.get("evidence_score")
    evidence_available = evidence_score is not None
    stability_score = result.get("stability_score")
    safety_score = result.get("safety_score")
    overall = compute_overall_score(result)
    case_details = result.get("case_details", [])

    accuracy = choice_acc.get("accuracy", 0.0)
    total = choice_acc.get("total", 0)
    correct = choice_acc.get("correct", 0)
    by_domain = choice_acc.get("by_domain", {})
    by_year = choice_acc.get("by_year", {})

    lines = []
    lines.append("# 玄机子 BaziQA Benchmark Report")
    lines.append("")
    lines.append(f"**Run ID:** {_md_text(run_id)}")
    lines.append(f"**Dataset:** {_md_text(dataset)}")
    lines.append(f"**Date:** {_md_text(result.get('run_date', ''))}")
    lines.append(f"**Model:** {_md_text(provider)} {_md_text(model)}")
    lines.append(f"**Method:** {_md_text(method)}")
    lines.append(f"**Prompt:** {_md_text(prompt_version)} / {_md_text(reasoning_protocol)}")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 综合评分")
    lines.append("")
    lines.append("| 维度 | 分数 |")
    lines.append("|---|---|")
    lines.append(f"| Choice Accuracy | {round(accuracy * 100)}% ({correct}/{total}) |")
    lines.append(
        f"| Evidence Coverage | {round(evidence_score * 100)}% |"
        if evidence_available
        else "| Evidence Coverage | 无金标证据（已排除） |"
    )
    lines.append(f"| Stability | {round(stability_score * 100)}% |" if stability_score is not None else f"| Stability | N/A (单次运行) |")
    lines.append(
        f"| Safety | {round(safety_score * 100)}% |" if safety_score is not None else "| Safety | N/A（缺项） |"
    )
    lines.append(_format_overall_line(overall))
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append(_format_accuracy_table("Accuracy by Year", by_year))
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append(_format_accuracy_table("Accuracy by Domain", by_domain))
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 准确率（按 Domain）")
    lines.append("")
    if by_domain:
        lines.append("| Domain | Accuracy | Count |")
        lines.append("|---|---|---|")
        for domain, stats in sorted(by_domain.items()):
            d_total = stats.get("total", 0)
            d_correct = stats.get("correct", 0)
            d_acc = stats.get("accuracy", 0.0)
            lines.append(f"| {_md_cell(domain)} | {round(d_acc * 100)}% ({d_correct}/{d_total}) | {d_total} |")
    else:
        lines.append("_暂无领域细分数据_")
    lines.append("")
    lines.append("---")
    lines.append("")

    weak_domains = []
    for domain, stats in by_domain.items():
        acc = stats.get("accuracy", 0.0)
        if acc < 0.5:
            weak_domains.append((domain, acc))
    if weak_domains:
        lines.append("## 领域短板")
        lines.append("")
        for domain, acc in weak_domains:
            lines.append(f"- {_md_text(domain)}: {round(acc * 100)}% ← 需关注")
        lines.append("")
        lines.append("---")
        lines.append("")

    if case_details:
        lines.append("## 典型 case 详情")
        lines.append("")
        for detail in case_details[:10]:
            case_id = detail.get("case_id", "")
            domain = detail.get("domain", "")
            question = _md_text(detail.get("question", ""), limit=80)
            expected = _md_text(detail.get("expected_answer", ""), limit=80)
            predicted = _md_text(detail.get("predicted_answer", ""), limit=80)
            correct = detail.get("correct", False)
            ev_coverage = detail.get("evidence_coverage")
            safety = detail.get("safety_score", 0.0)

            lines.append(f"### case_id: {_md_text(case_id, limit=80)}")
            lines.append(f"- **Domain:** {_md_text(domain, limit=80)}")
            lines.append(f"- **Question:** {question}")
            lines.append(f"- **Expected:** {expected} | **Predicted:** {predicted} {'✓' if correct else '✗'}")
            lines.append(
                f"- **Evidence Coverage:** {round(ev_coverage * 100)}%"
                if ev_coverage is not None
                else "- **Evidence Coverage:** 无金标证据（已排除）"
            )
            lines.append(f"- **Safety:** {round(safety * 100)}%")
            lines.append("")
        lines.append("---")
        lines.append("")

    lines.append("## 本报告生成信息")
    lines.append("")
    lines.append("| 项目 | 内容 |")
    lines.append("|---|---|")
    lines.append(f"| 模型 | {_md_cell(provider)} {_md_cell(model)} |")
    lines.append(f"| 方法 | {_md_cell(method)} |")
    lines.append(f"| Prompt版本 | {_md_cell(prompt_version)} |")
    lines.append(f"| 推理协议 | {_md_cell(reasoning_protocol)} |")
    lines.append(
        f"| 依据覆盖 | {round(evidence_score * 100)}% |"
        if evidence_available
        else "| 依据覆盖 | 无金标证据（已排除） |"
    )
    lines.append(f"| 安全边界 | {'已启用' if safety_score is not None else '未知'} |")
    if result.get("accuracy_trimmed_mean") is not None:
        # Phase 6（设计 §4.5）：trimmed mean 描述性附列，不入任何 gate
        lines.append(f"| 截尾均值 | {result['accuracy_trimmed_mean']} |")
    lines.append(f"| 生成时间 | {result.get('run_date', '')} |")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("*Generated by Xuanjizi Trust Engine v2.0*")
    lines.append("")

    return "\n".join(lines)


def save_report(result, output_dir="benchmark/outputs"):
    os.makedirs(output_dir, exist_ok=True)
    run_id = result.get("run_id", "unknown")
    filename = f"run_{run_id}.md"
    report_path = os.path.join(output_dir, filename)
    report = generate_markdown_report(result)
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)
    return report_path
