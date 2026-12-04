from __future__ import annotations

import copy
import random
from typing import Any

from benchmark.runners.option_parsing import LABELS, render_option, resolve_options, strip_label_prefix


def _strip_prefix(option_text: str) -> str:
    """只取正文（统一选项解析，r193 §4.2 I1）。"""
    return strip_label_prefix(option_text)


def _relabel(option_body: str, new_label: str) -> str:
    return render_option(new_label, option_body)


def shuffle_options(row: dict[str, Any], seed: int | None) -> dict[str, Any]:
    """按「原标签 → 内容身份 → 新标签」重标号，不按旧位置猜 gold（I4）。"""
    if seed is None:
        raise ValueError("shuffle_options requires an explicit int seed for reproducibility")
    if not isinstance(seed, int):
        raise ValueError(f"shuffle_options seed must be int, got {type(seed).__name__}")

    original_options: list[str] = list(row.get("options") or [])
    original_answer: str = str(row.get("answer") or "")

    # strict：标签/位置不一致、重复标签、只剩标点的选项都直接拒绝，不猜 gold。
    resolved = resolve_options(original_options, strict=True)

    indices = list(range(len(original_options)))
    rng = random.Random(seed)
    rng.shuffle(indices)

    new_options: list[str] = []
    label_map: dict[str, str] = {}
    for new_pos, original_pos in enumerate(indices):
        new_label = LABELS[new_pos] if new_pos < len(LABELS) else chr(ord("A") + new_pos)
        new_options.append(render_option(new_label, resolved.parsed[original_pos].body))
        label_map[resolved.identities[original_pos]] = new_label

    new_answer = label_map.get(original_answer, original_answer)

    shuffled = copy.deepcopy(row)
    shuffled["options"] = new_options
    shuffled["answer"] = new_answer
    shuffled["answer_label_map"] = label_map
    shuffled["_original_options"] = list(original_options)
    shuffled["_original_answer"] = original_answer
    return shuffled


def unshuffle_predicted_answer(
    predicted: str | None,
    answer_label_map: dict[str, str],
) -> str | None:
    if predicted is None:
        return None
    reverse_map = {new: old for old, new in (answer_label_map or {}).items()}
    return reverse_map.get(predicted, predicted)
