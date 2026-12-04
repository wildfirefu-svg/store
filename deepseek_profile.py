"""DeepSeek Flash limits verified against official API docs on 2026-10-31.

Context includes both input and output; max_tokens is a ceiling, not a quota.
Sources: https://api-docs.deepseek.com/quick_start/pricing/
https://api-docs.deepseek.com/api/create-chat-completion/
https://api-docs.deepseek.com/quick_start/agent_integrations/codex/
"""
from __future__ import annotations

FLASH_MODEL = "deepseek-flash"
FLASH_CONTEXT_TOKENS = 1048576
FLASH_MAX_OUTPUT_TOKENS = 393216
# Conservative peak, cache-miss USD / million tokens. Historical ledgers retain
# their original rates; these rates apply only to the new Flash profile.
FLASH_PRICE_IN = 0.3
FLASH_PRICE_OUT = 1.2


def flash_generation_settings() -> dict:
    return {"max_tokens": FLASH_MAX_OUTPUT_TOKENS, "thinking": {"type": "enabled"}}
