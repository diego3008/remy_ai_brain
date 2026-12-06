---
project: remy_ai
covers: [src/nodes/compact_context.py]
commit: 1f5f7d8
taken: 2026-11-30
---

# compact_context (should_compact)

Keeps the context window bounded. Runs on every new message, right after `soft_reset` and before `categorize`. Registered as `NODES["should_compact"]` (the function is `compact_context_node`).

## Behavior

1. Estimates the tokens of the summary plus all messages with `count_tokens_approximately`.
2. Below the limit (`COMPACT_AT_TOKENS = 12000`, minus a `PROMPT_TOKEN_ALLOWANCE` of 2000) it returns `{}`.
3. Over it, it keeps the last `KEEP_RECENT_MESSAGES = 6` messages, moving the cut back until the kept part starts at a user message.
4. It summarizes the older messages together with the previous summary (`ChatOpenAI`, `SUMMARY_PROMPT`), removes them with `RemoveMessage`, and stores the result in `conversation_summary`.

`conversation_summary` is a `MainState` key. The categorizer reads it through `build_recent_history`, and `respond_node` sends it as a system message ahead of the conversation.

## Safe on failure

It returns `{}` and keeps every message when: any older message has no id, the summarizer raises (logged), or the summary is empty. It never removes messages without a summary to replace them; it tries again next turn.

## Gotchas

- `SUMMARY_PROMPT` still has wording from another project (dates, times, services).
- The menu and RAG nodes answer one question and never read the history, so they do not use the summary.
- The model name is hard-coded, like in the other nodes (AI-2).
- Tests: `tests/test_compact_context.py` (a fake `_summarize`).
