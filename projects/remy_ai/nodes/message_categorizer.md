---
project: remy_ai
covers: [src/nodes/message_categorizer.py, src/structured_outputs.py]
commit: 9f1eae5
taken: 2026-11-24
---

# message_categorizer

The router's input. An LLM classifier that labels the latest customer message with one `MessageCategory`, which `route_by_category` then reads. Registered as `NODES["categorize"]`.

## Behavior

1. Reads `state["current_message"]`.
2. Builds a history string with `helpers["build_recent_history"]` (last 6 messages, see `helpers/message_history.md`).
3. Runs `PromptTemplate(MESSAGE_CATEGORIZER_PROMPT) | ChatOpenAI(...).with_structured_output(CategorizerMessageOutput)`.
4. Writes `state["message_category"]` as the enum's string value.

`CategorizerMessageOutput` (`src/structured_outputs.py`) has one field, `category: MessageCategory`. The enum has eight values: `new_order`, `order_change`, `confirmation`, `customer_complaint`, `greeting`, `customer_feedback`, `decline`, `business_inquiry`.

## Adding a category

Update three things together, or the router and classifier drift apart: the `MessageCategory` enum, the list in `MESSAGE_CATEGORIZER_PROMPT` (`src/prompts.py`), and `route_by_category` in `main_graph.py`.

## Gotchas (do not copy this style)

- **It mutates and returns the whole state** instead of returning a partial update. New nodes should return `{"message_category": ...}`.
- **An empty `current_message` short-circuits:** it sets `current_message = "No message"` and returns without setting a category. The router then sees no category and sends the turn to `respond`. The second `if not body` check below it can never be reached.
- **The prompt gets the message object, not its text.** `current_message` holds a message object (see `nodes/add_message_node.md`) and goes straight into `{message}`. It most likely renders as the object's repr (`content='...' additional_kwargs=...`) instead of the plain text. Not verified; check before tuning the prompt.
- **`conversation_summary` is never populated.** The node asks for `state.get("conversation_summary")`, but that key is not in `MainState`, so the summary is always `None`.
- **The prompt has leftover wording from another project:** the `confirmation` and `decline` descriptions talk about appointments, and the `business_inquiry` line is wrapped in stray bold markup. The model copes, but the text should be cleaned up.
- **A new `ChatOpenAI` is created on every call**, and the model name `gpt-6-luna` is hard-coded here, in `respond_node` and in `rag_answer_node`.

## Tests

The categorizer itself has no dedicated test; the routing tests replace it with a fake via `monkeypatch.setitem(NODES, "categorize", ...)`.
