"""Compose a system prompt that injects retrieved BaziQA cases into the base prompt."""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

from bazi_features import extract
from benchmark.runners.option_parsing import resolve_options
from case_index import CaseIndex

MAX_TOTAL_CHARS = 8000
MAX_FACT_PER_CASE = 5
MAX_FEWSHOT_EXAMPLES = 5
MAX_FEWSHOT_OPTION_CHARS = 60


def load_fewshot_examples(path: Any | None) -> list[dict[str, Any]]:
    """Load few-shot examples from a JSONL file.

    Supports two schemas:
    1. Legacy: question/options/answer (options is list[str], answer is "A"/"B"/...)
    2. APB: question/option_identities (each with id/text/is_answer) + reasoning +
       position_bias_guard. This schema is rendered via render_dynamic_fewshot.

    Returns at most MAX_FEWSHOT_EXAMPLES rows.
    """
    if path is None:
        return []
    p = Path(path)
    if not p.exists():
        return []
    out: list[dict[str, Any]] = []
    with p.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(row, dict):
                continue
            if not row.get("question"):
                continue
            has_legacy = bool(row.get("options")) and bool(row.get("answer"))
            has_apb = bool(row.get("option_identities"))
            if not has_legacy and not has_apb:
                continue
            out.append(row)
            if len(out) >= MAX_FEWSHOT_EXAMPLES:
                break
    return out


def _format_fewshot_example(idx: int, row: dict[str, Any]) -> str:
    person = row.get("person") or {}
    birth = person.get("birth") or {}
    gender = person.get("gender") or "?"
    year = birth.get("year") or "?"
    domain = row.get("domain") or "unknown"
    question = str(row.get("question") or "").strip()
    options = row.get("options") or []
    options_text_lines: list[str] = []
    for opt in options[:4]:
        text = str(opt).strip()
        if len(text) > MAX_FEWSHOT_OPTION_CHARS:
            text = text[: MAX_FEWSHOT_OPTION_CHARS - 1] + "…"
        options_text_lines.append(f"  {text}")
    options_text = "\n".join(options_text_lines)
    answer = str(row.get("answer") or "").strip().upper()[:1]
    return (
        f"### 示例 {idx}\n"
        f"命主：{year}年生 {gender}，问题领域：{domain}\n"
        f"题目：{question}\n"
        f"选项：\n{options_text}\n"
        f"标准答案：{answer}"
    )


def _format_case(idx: int, case: dict[str, Any]) -> str:
    facts = case.get("facts") or []
    bullets = "\n".join(f"  - {fact}" for fact in facts[:MAX_FACT_PER_CASE])
    name = case.get("name") or case.get("person_id") or f"案例{idx}"
    year = case.get("birth_year") or "?"
    gender = case.get("gender") or "?"
    domains = case.get("domains") or {}
    domain_text = "、".join(f"{k}:{v}" for k, v in sorted(domains.items())) or "unknown"
    reasons = case.get("match_reasons") or []
    reason_text = "、".join(str(r) for r in reasons) or "keyword_bm25"
    score_text = case.get("_score")
    return (
        f"## 案例 {idx}（仅供参考，非当前命主）\n"
        f"命主：{name}（出生 {year}，性别 {gender}）\n"
        f"命例领域：{domain_text}\n"
        f"匹配原因：{reason_text}；检索分：{score_text}\n"
        f"史实摘要：\n{bullets}".rstrip()
    )


def _format_option_evidence_item(item: dict[str, Any]) -> str:
    reasons = item.get("match_reasons") or []
    reason_text = "、".join(str(r) for r in reasons) or "unknown"
    return (
        f"  - {item.get('stance') or 'related'} evidence: "
        f"source={item.get('person_id') or item.get('case_id') or '?'}；"
        f"domain={item.get('source_domain') or 'unknown'}；"
        f"score={item.get('score')}；"
        f"匹配原因={reason_text}；"
        f"事实={item.get('fact_excerpt') or ''}"
    )


def _format_option_evidence_block(option_evidence: dict[str, list[dict[str, Any]]], options: list[str]) -> str:
    lines: list[str] = [
        "<选项证据>",
        "以下证据按当前题 A/B/C/D 选项分别检索，均来自其他命例，仅供参考，非当前命主，不得直接照搬历史结论。",
        "请按以下步骤推理：",
        "1. 先独立完成八字格局分析（强弱、用神、格局），不依赖检索证据",
        "2. 再逐项判断每个选项的证据支持强度：强支持 / 弱支持 / 无证据 / 弱反驳 / 强反驳",
        "3. 最后结合独立分析与证据参考，选出最可能的答案",
    ]
    # r193 §4.2 I3：渲染标签（位置 A–D）与检索身份（选项原文标签）必须分开映射。
    # 证据按身份绑定到承载该正文的位置，避免标签/位置混用与「A. A 升迁」双前缀。
    resolved = resolve_options(options, strict=False)
    for i, label in enumerate(["A", "B", "C", "D"]):
        if i < len(resolved.parsed):
            identity = resolved.identities[i]
            body = resolved.parsed[i].body or "（空选项）"
            items = option_evidence.get(identity) or []
        else:
            body = "（缺项）"
            items = []
        lines.append(f"{label}. {body}")
        if not items:
            lines.append("  - 暂无强证据")
        else:
            lines.extend(_format_option_evidence_item(item) for item in items)
    lines.extend([
        "</选项证据>",
        "输出格式：先写三阶段推理，再写四选项置信度（0-100分），最后必须输出：最终答案：X",
    ])
    return "\n".join(lines)


def _compose_prompt(base: str, fewshot_block: str, injection: str) -> str:
    parts: list[str] = []
    if fewshot_block:
        parts.append(fewshot_block)
    parts.append(base)
    if injection:
        parts.append(injection)
    full = "\n\n".join(parts).strip()
    if len(full) <= MAX_TOTAL_CHARS:
        return full
    overflow = len(full) - MAX_TOTAL_CHARS
    if overflow >= len(injection):
        return full[:MAX_TOTAL_CHARS]
    base_keep = max(0, len(base) - overflow - 4)
    truncated_base = base[:base_keep] + "..."
    rebuilt_parts: list[str] = []
    if fewshot_block:
        rebuilt_parts.append(fewshot_block)
    rebuilt_parts.append(truncated_base)
    if injection:
        rebuilt_parts.append(injection)
    return "\n\n".join(rebuilt_parts)[:MAX_TOTAL_CHARS]


def build_system_prompt(
    base_system: str,
    chart: dict[str, Any],
    case_index: CaseIndex,
    enable_rag: bool = True,
    k: int = 2,
    few_shot_examples: list[dict[str, Any]] | None = None,
    retrieval_mode: str = "legacy",
    question: str | None = None,
    options: list[str] | None = None,
    option_evidence_k: int = 2,
    exclude_case_id: str | None = None,
) -> str:
    base = str(base_system or "")

    fewshot_block = ""
    if few_shot_examples:
        formatted = []
        for i, row in enumerate(few_shot_examples[:MAX_FEWSHOT_EXAMPLES], 1):
            if row.get("option_identities"):
                seed = hash(row.get("id", str(i))) & 0xFFFFFFFF
                rendered = render_dynamic_fewshot(row, seed=seed)
                formatted.append(
                    f"### 示例 {i}\n"
                    f"领域：{row.get('domain', 'unknown')}\n"
                    f"{rendered['rendered']}\n"
                    f"位置偏差防护：{row.get('position_bias_guard', '答案由命理内容决定，与选项位置无关')}"
                )
            else:
                formatted.append(_format_fewshot_example(i, row))
        if formatted:
            fewshot_block = (
                "<示例题（few-shot）>\n"
                "下面是一些**与本题非同一命主**的样题与标准答案，用于示意选项匹配方式与位置偏差防护，不得直接照搬结论。\n\n"
                + "\n\n".join(formatted)
                + "\n</示例题（few-shot）>"
            )

    if not enable_rag:
        if not fewshot_block:
            return base
        full = f"{fewshot_block}\n\n{base}".strip()
        return full[:MAX_TOTAL_CHARS]

    features = extract(chart)
    if retrieval_mode in ("option_grounded", "option_grounded_hybrid"):
        option_list = list(options or [])
        query_question = str(question or chart.get("query_text") or "")
        structured = features.get("structured") or {}
        domain = chart.get("query_domain") or structured.get("query_domain")
        option_evidence = case_index.option_evidence(
            features,
            question=query_question,
            options=option_list,
            domain=domain,
            k_per_option=option_evidence_k,
            retrieval_mode=retrieval_mode,
            exclude_case_id=exclude_case_id,
        )
        injection = _format_option_evidence_block(option_evidence, option_list)
        return _compose_prompt(base, fewshot_block, injection)

    cases = case_index.top_k_cases(features, k=k)
    if exclude_case_id:
        cases = [c for c in cases if c.get("case_id") != exclude_case_id]
    if not cases:
        if not fewshot_block:
            return base
        return f"{fewshot_block}\n\n{base}".strip()[:MAX_TOTAL_CHARS]

    blocks: list[str] = []
    blocks.append(
        "<类似命例>\n以下命例**仅供参考，非当前命主**，不得直接照搬，需结合本盘自身格局。\n"
    )
    for i, case in enumerate(cases, 1):
        blocks.append(_format_case(i, case))
    blocks.append("</类似命例>")

    injection = "\n\n".join(blocks)
    return _compose_prompt(base, fewshot_block, injection)


_APB_INSTRUCTION = (
    "<抗位置偏差指令>\n"
    "1. 逐项阅读 A/B/C/D 四个选项的完整文本，先在心中复述每个选项的核心含义。\n"
    "2. 你的最终答案必须由选项内容决定，而非选项位置。选项顺序被打乱过，A 不比 B/C/D 更可能正确。\n"
    "3. 反 A 偏好检查：如果你即将选 A，先问自己——B、C、D 的文本内容是否也可能匹配你的推理结论？"
    "如果无法用 A 的具体文字说明排除 B/C/D，则 A 很可能是位置偏好而非内容判断，应重新选择。\n"
    "4. evidence 只辅助比较选项内容，不能直接抄标签。\n"
    "5. 输出前最后一步：默念你选的字母对应的选项文本，确认它确实与你第三阶段推理结论一致，而非因为该选项在 A 位。\n"
    "</抗位置偏差指令>"
)

_APB_INSTRUCTION_NO_EVIDENCE = (
    "<抗位置偏差指令>\n"
    "1. 逐项阅读 A/B/C/D 四个选项的完整文本，先在心中复述每个选项的核心含义。\n"
    "2. 你的最终答案必须由选项内容决定，而非选项位置。选项顺序被打乱过，A 不比 B/C/D 更可能正确。\n"
    "3. 反 A 偏好检查：如果你即将选 A，先问自己——B、C、D 的文本内容是否也可能匹配你的推理结论？"
    "如果无法用 A 的具体文字说明排除 B/C/D，则 A 很可能是位置偏好而非内容判断，应重新选择。\n"
    "4. 输出前最后一步：默念你选的字母对应的选项文本，确认它确实与你第三阶段推理结论一致，而非因为该选项在 A 位。\n"
    "</抗位置偏差指令>"
)


def format_apb_instruction_block(has_evidence: bool = True) -> str:
    """Return APB instruction block.

    Args:
        has_evidence: When False (e.g. MingLi direct_choice without --rag),
            omit the evidence-related clause to avoid confusing the model.
    """
    return _APB_INSTRUCTION if has_evidence else _APB_INSTRUCTION_NO_EVIDENCE


def select_fewshot_examples(
    examples: list[dict[str, Any]] | None,
    domain: str | None = None,
    limit: int = 1,
) -> list[dict[str, Any]]:
    if not examples:
        return []
    if limit is None or limit <= 0:
        return []
    filtered = [e for e in examples if (domain is None or e.get("domain") == domain)]
    return filtered[:limit]


def render_dynamic_fewshot(example: dict[str, Any], seed: int = 42, include_reasoning: bool = False) -> dict[str, Any]:
    options = example.get("option_identities") or []
    if len(options) != 4:
        raise ValueError(f"expected 4 option_identities, got {len(options)}")
    labels = ["A", "B", "C", "D"]
    rng = random.Random(seed)
    shuffled = labels[:]
    rng.shuffle(shuffled)
    label_map = {options[i]["id"]: shuffled[i] for i in range(4)}
    answer_opt = next((o for o in options if o.get("is_answer")), None)
    answer_label = label_map[answer_opt["id"]] if answer_opt else None
    label_to_text = {label_map[o["id"]]: o["text"] for o in options}
    lines = [f"题目：{example.get('question', '')}", "选项："]
    for lab in labels:
        lines.append(f"{lab}. {label_to_text[lab]}")
    if include_reasoning and example.get("reasoning"):
        lines.append(f"推理：{example.get('reasoning', '')}")
    lines.append(f"最终答案：{answer_label}")
    return {"label_map": label_map, "answer_label": answer_label, "rendered": "\n".join(lines)}
