"""四书经典规则供给层（供给 A：内存只读，不建表、不导入 sqlite3）。

契约来源：
- ADJ-20261128-001：选位 0+1/1+1/2+1，「没有合格规则」与「新源故障」分别记录。
- ADJ-20261128-002：排除口径（甲）与同文合并（仅语义等价者按 rule_id 升序取首条）。
- ADJ-20261128-003：阈值按查询计算，合格候选不足 3 条即沿用既有结果；最多注入 1 条；
  匹配字段为释义＋原文，同一词在两处命中只计一次。

本模块是纯函数：不读取真实语料、不写盘、不发请求；规则集与词表由调用方注入。
"""

from __future__ import annotations

import json
import re
from typing import Any, Iterable, Mapping, Sequence

MIN_CANDIDATES = 3
MAX_INJECTED = 1
LINE_LIMIT = 240
_SEPARATOR = "\x00"

# 追加片段的固定形态：标题 + 歌诀 + 规则行。旧的「最多三条歌诀」在注入规则行时
# 收为两条，规则行占第三条的位置（ADJ-20261130-002：不在旧三条后另加第四条）。
GEJUE_HEADING = "## 相关经典歌诀（参考）"
LEGACY_GEJUE_LIMIT = 3
SUPPLY_GEJUE_LIMIT = 2

_WHITESPACE = re.compile(r"\s+")


def flatten(text: Any) -> str:
    """去掉全部空白，供正文比对与渲染使用。"""
    return _WHITESPACE.sub("", text or "")


def load_rules(path: Any) -> list:
    """读取 all_rules.json 形态的规则列表；不校验业务身份。"""
    with open(path, "r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, list):
        raise ValueError("rules payload must be a JSON list")
    return payload


def candidate_rows(
    rules: Iterable[Mapping[str, Any]],
    *,
    excluded_ids: Iterable[str] = (),
    exclude_bodies: Iterable[Any] = (),
) -> list:
    """准入筛选：去排除集、去排除正文、去缺字段、按去空白正文保守去重。

    `excluded_ids` 按规则 ID 排除（供给清单 `excluded_rule_ids` 成员）。
    `exclude_bodies` 按去空白正文排除：跨章重复的正文即便换了 ID 也不得入选，
    故正文级排除不依赖 ID 是否被重新分配。两者按并集生效。
    """
    excluded = {str(item) for item in excluded_ids}
    blocked = {flatten(item) for item in exclude_bodies}
    blocked.discard("")
    rows = []
    for rule in rules:
        if not isinstance(rule, Mapping):
            continue
        rule_id = str(rule.get("id") or "").strip()
        if not rule_id or rule_id in excluded:
            continue
        rule_text = flatten(rule.get("rule"))
        original_text = flatten(rule.get("original_text"))
        if not rule_text or not original_text or original_text in blocked:
            continue
        rows.append(
            {
                "rule_id": rule_id,
                "rule_text": rule_text,
                "original_text": original_text,
                "subject": flatten(rule.get("subject")),
                "condition": flatten(rule.get("condition")),
                "search_text": rule_text + _SEPARATOR + original_text,
            }
        )
    return dedupe_rows(rows)


def dedupe_rows(rows: Iterable[Mapping[str, Any]]) -> list:
    """同一 (释义, 原文, 主体, 条件) 视为同文组，按 rule_id 升序保留首条。

    主体与条件必须进键：文字相同而主体或条件不同的两条是两个不同判断，
    合并会把其中一条的主张嫁接到另一条上（ADJ-20261128-005③）。
    """
    kept: dict = {}
    for row in rows:
        key = (
            row["rule_text"],
            row["original_text"],
            row.get("subject", ""),
            row.get("condition", ""),
        )
        current = kept.get(key)
        if current is None or row["rule_id"] < current["rule_id"]:
            kept[key] = row
    return sorted(kept.values(), key=lambda item: item["rule_id"])


def score_rows(terms: Sequence[str], rows: Iterable[Mapping[str, Any]]) -> list:
    """按命中不同词数排序；同一词在释义与原文都出现只计一次。"""
    wanted = [term for term in dict.fromkeys(terms) if term]
    scored = []
    for row in rows:
        hits = [index for index, term in enumerate(wanted) if term in row["search_text"]]
        if not hits:
            continue
        scored.append((-len(hits), hits[0], row["rule_id"], hits, row))
    scored.sort(key=lambda item: (item[0], item[1], item[2]))
    return scored


def render_line(row: Mapping[str, Any]) -> str:
    """单行渲染；无换行、无分隔符冲突（由字段卫生实测保证）。"""
    return "- 释义：{rule} ｜ 原文：{original}".format(
        rule=row["rule_text"], original=row["original_text"]
    )


def select_rule(
    terms: Sequence[str],
    rows: Iterable[Mapping[str, Any]],
    *,
    min_candidates: int = MIN_CANDIDATES,
) -> dict:
    """按查询词选最多一条规则。

    返回 status：selected / no_eligible_rule / line_too_long。

    长度过滤发生在计数之前：只有能整行渲染（≤ LINE_LIMIT）的候选才计入
    candidate_count，第一名超长时跳过继续看后面的候选（ADJ-20261128-005①）。
    全部候选都超长时保留 line_too_long 以区分「有候选但都不可渲染」。
    未达阈值时 line 为 None，调用方沿用既有前三条。
    """
    scored = score_rows(terms, rows)
    eligible = [
        item for item in scored if len(render_line(item[4])) <= LINE_LIMIT
    ]
    result = {
        "status": "no_eligible_rule",
        "rule_id": None,
        "matched_terms": [],
        "candidate_count": len(eligible),
        "line": None,
        "candidate_rule_ids": [item[2] for item in eligible[:MAX_INJECTED]],
    }
    if scored and not eligible:
        result["status"] = "line_too_long"
        return result
    if len(eligible) < min_candidates:
        return result
    _, _, rule_id, hits, row = eligible[0]
    line = render_line(row)
    result["matched_terms"] = [terms[index] for index in hits]
    result["rule_id"] = rule_id
    result["candidate_rule_ids"] = [rule_id]
    result["status"] = "selected"
    result["line"] = line
    return result


def supply_state(result: Mapping[str, Any]) -> str:
    """把 select_rule 的 status 映射为供给身份状态。

    `selected` 表示选出并注入；`no_eligible_rule` 与 `line_too_long` 都属
    「供给已核验、最终合格数为 0」——即可信空，而不是故障。
    """
    if result.get("status") == "selected":
        return "selected"
    return "verified_empty"


def compose_fragment(gejue: Iterable[Any], line: Any = None) -> str:
    """拼装追加到提示词的片段（唯一权威拼法，注入与摘要共用同一串）。

    有关键词检索出的歌诀时，先放标题再放歌诀；有规则行时歌诀最多 2 条、
    规则行紧随其后（绝不出现第四条），无规则行时维持旧口径的最多 3 条。
    无任何内容时返回空串，调用方按「不追加」处理。
    """
    items = [str(item) for item in (gejue or ()) if item]
    limit = SUPPLY_GEJUE_LIMIT if line else LEGACY_GEJUE_LIMIT
    parts = ["- {0}".format(item) for item in items[:limit]]
    if line:
        parts.append(str(line))
    if not parts:
        return ""
    return "\n\n" + GEJUE_HEADING + "\n" + "\n".join(parts)
