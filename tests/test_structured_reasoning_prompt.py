from pathlib import Path


def test_structured_reasoning_prompt_contains_required_sections():
    text = Path("prompts/structured_reasoning_v1.md").read_text(encoding="utf-8")
    required = [
        "Xuanjizi-SRP-v1",
        "命盘基础扫描",
        "结构关系识别",
        "强弱与冲突定级",
        "领域映射",
        "事件映射",
        "用户可读表达",
        "不做绝对化预测",
    ]
    for item in required:
        assert item in text


def test_naming_prompt_discloses_kb_boundary():
    """R-15：取名提示词与系统提示词加载必须显式声明古籍歌诀暂不覆盖取名主题。"""
    import claude_api

    mode4 = Path("prompts/mode4_name.md").read_text(encoding="utf-8")
    srp = Path("prompts/structured_reasoning_v1.md").read_text(encoding="utf-8")
    for content in (mode4, srp):
        assert "暂不覆盖取名" in content
        assert "不强行引用无关" in content

    old_cache = claude_api._SYSTEM_PROMPT_CACHE
    try:
        claude_api._SYSTEM_PROMPT_CACHE = None
        sys_prompt = claude_api._load_system_prompt()
    finally:
        claude_api._SYSTEM_PROMPT_CACHE = old_cache

    assert "暂不覆盖取名" in sys_prompt
    assert "五格数理仅作参考项" in sys_prompt
