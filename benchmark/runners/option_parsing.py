"""统一选项标签解析（r193 §4.2 I1/I4）。

数据集里的选项可能写成 ``A 升迁`` / ``A. 升迁`` / ``A、升迁`` / ``A) 升迁`` /
``A．升迁`` / ``A: 升迁`` / ``A：升迁`` / ``A,升迁``，也可能完全没有标签。
渲染、检索、shuffle 必须对同一组选项得到同一份「标签 → 正文」映射，否则重标号时
会按旧位置猜 gold，把答案绑到别的正文上（I4）。

只剩标签/标点（如 ``A)``）的输入没有可检索正文，必须显式标记为空，不能当作有内容
（I1 残余：``A)``/``A．``/``A:`` 曾仍能产出证据）。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

LABELS = ("A", "B", "C", "D")

# 标签后面可以是标点分隔（半角/全角）或纯空格。
_PREFIX_RE = re.compile(r"^(?P<label>[A-Da-d])(?:\s*[.、)．:：,，]\s*|[\s　]+)")
# 只有一个标签、后面没有正文（可带尾随标点）。
_BARE_LABEL_RE = re.compile(r"^(?P<label>[A-Da-d])\s*[.、)．:：,，]?\s*$")


@dataclass(frozen=True)
class ParsedOption:
    """单个选项的解析结果。``label`` 为原文声明的标签（大写），无标签为 None。"""

    label: str | None
    body: str
    rejected_reason: str | None = None

    @property
    def ok(self) -> bool:
        return self.rejected_reason is None


@dataclass(frozen=True)
class OptionSet:
    """一组选项的统一身份映射：identity = 原文标签（全无标签时退回位置字母）。"""

    parsed: tuple[ParsedOption, ...]
    identities: tuple[str, ...]
    label_source: str
    identity_to_index: dict[str, int] = field(default_factory=dict)


def parse_option(raw: object) -> ParsedOption:
    """解析单个选项。不支持的前缀形式不剥标签，交给调用方决定拒绝或原样呈现。"""
    text = str(raw if raw is not None else "").strip()
    if not text:
        return ParsedOption(None, "", "empty_body")

    match = _PREFIX_RE.match(text)
    if match:
        label = match.group("label").upper()
        body = text[match.end():].strip()
        if not body:
            return ParsedOption(label, "", "empty_body")
        return ParsedOption(label, body)

    bare = _BARE_LABEL_RE.match(text)
    if bare:
        return ParsedOption(bare.group("label").upper(), "", "empty_body")
    return ParsedOption(None, text)


def strip_label_prefix(raw: object) -> str:
    """只取正文；只剩标签/标点返回空串（不再回退成原串）。"""
    return parse_option(raw).body


def render_option(label: str, body: str) -> str:
    """按「一个标签 + 一个正文」渲染，正文自带标签已在上游剥掉。"""
    return f"{label}. {body}"


def resolve_options(options: list | tuple | None, *, strict: bool = True) -> OptionSet:
    """把一组选项解析成统一身份映射。

    strict=True（shuffle/置换/渲染等涉及 gold 身份的调用）：
    - 有标签/无标签混用、重复标签、标签超出 A–D、只剩标点的正文 → ``ValueError``；
    strict=False（检索/展示时的容错路径）：冲突输入退回位置字母，绝不猜 gold。
    """
    parsed = tuple(parse_option(item) for item in (options or ()))
    if not parsed:
        return OptionSet(parsed=parsed, identities=(), label_source="position")

    if strict:
        empty = [idx for idx, item in enumerate(parsed) if item.rejected_reason == "empty_body"]
        if empty:
            raise ValueError(f"option(s) at position {empty} have no body text")

    labeled = [item for item in parsed if item.label]
    if labeled and len(labeled) != len(parsed):
        if strict:
            raise ValueError("mixed labeled/unlabeled options cannot be assigned stable identities")
        labeled = []

    if labeled:
        labels = [item.label for item in parsed]
        if len(set(labels)) != len(labels) or not set(labels) <= set(LABELS):
            if strict:
                raise ValueError(f"unsupported option labels: {labels}")
        else:
            return OptionSet(
                parsed=parsed,
                identities=tuple(labels),
                label_source="text",
                identity_to_index={label: idx for idx, label in enumerate(labels)},
            )

    identities = tuple(
        LABELS[idx] if idx < len(LABELS) else chr(ord("A") + idx) for idx in range(len(parsed))
    )
    return OptionSet(
        parsed=parsed,
        identities=identities,
        label_source="position",
        identity_to_index={label: idx for idx, label in enumerate(identities)},
    )
