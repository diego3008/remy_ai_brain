---
project: remy_ai
covers: [src/nodes/message_categorizer.py, src/structured_outputs.py]
commit: 629aac1
taken: 2026-12-04
---

# message_categorizer

The router's input. An LLM classifier that labels the latest customer message with one `MessageCategory`, which `route_by_category` then reads. Registered as `NODES["categorize"]`.

## Behavior

1. Reads `state["current_message"]`.
2. Builds a history string with `helpers["build_recent_history"]` (last 6 messages, plus `conversation_summary` when set, see `helpers/message_history.md`), and takes the text of `pending_question` (or `"None"`).
3. Runs `PromptTemplate(MESSAGE_CATEGORIZER_PROMPT) | ChatOpenAI(...).with_structured_output(CategorizerMessageOutput)` with `message`, `history` and `pending`. The prompt tells the model that, when a question is pending, a short reply such as a name, a number, yes or no answers it, and that it should not be called `unrelated` just for that.
4. Writes `state["message_category"]` as the enum's string value.
5. **If anything in steps 3 and 4 raises** (the LLM call, or an output without a `.value`), it logs the error (`logger.exception`) and writes `None`, which also overwrites the category left by the previous turn. The router sends `None` to `fallback`, so a model outage shows the fallback text instead of crashing the run.

`CategorizerMessageOutput` (`src/structured_outputs.py`) has one field, `category: MessageCategory`. The enum has eleven values: `new_order`, `order_change`, `order_inquiry`, `confirmation`, `customer_complaint`, `greeting`, `customer_feedback`, `decline`, `business_inquiry`, `menu_inquiry`, `unrelated`.

`menu_inquiry` is a customer asking to see the menu, whether a dish is available, or what it costs. `business_inquiry` is general information that rarely changes and has no numbers (hours, location, service, delivery). `unrelated` is a message with nothing to do with the restaurant, its food or the order (sports, news, general knowledge); the prompt says to use it only when no other category fits, and `route_by_category` sends it to `fallback` (`nodes/fallback_node.md`).

`order_inquiry` is a question about an order already placed (status, how long, what was in it); a report that it arrived wrong or very late stays `customer_complaint`. Two more rules are in the prompt: a bare yes that names no dish is always `confirmation`, never `new_order`; a cancellation is `order_change`, never `decline`. The two go together: adding only the first moved "cancela mi pedido" to `decline` in 9 of 15 runs.

## Adding a category

Update three things together, or the router and classifier drift apart: the `MessageCategory` enum, the list in `MESSAGE_CATEGORIZER_PROMPT` (`src/prompts.py`), and `route_by_category` in `main_graph.py`.

## Gotchas (do not copy this style)

- **It mutates and returns the whole state** instead of returning a partial update. New nodes should return `{"message_category": ...}`.
- **An empty `current_message` short-circuits:** it sets `current_message = "No message"` and returns without setting a category. The router then sees whatever category the previous turn left, or none (which goes to `fallback`). The second `if not body` check below it can never be reached.
- **The prompt gets the message object, not its text.** `current_message` holds a message object (see `nodes/add_message_node.md`) and goes straight into `{message}`. It most likely renders as the object's repr (`content='...' additional_kwargs=...`) instead of the plain text. Not verified; check before tuning the prompt.
- **`conversation_summary`** is now a `MainState` key written by `should_compact` (`nodes/compact_context.md`), so the summary reaches the prompt after a long conversation.
- **The prompt has leftover wording from another project:** the `confirmation` and `decline` descriptions talk about appointments, and the `business_inquiry` line is wrapped in stray bold markup. The model copes, but the text should be cleaned up.
- **A new `ChatOpenAI` is created on every call**, and the model name `gpt-6-luna` is hard-coded here, in `respond_node` and in `rag_answer_node`.

## Tests

The routing tests replace the categorizer with a fake via `monkeypatch.setitem(NODES, "categorize", ...)`. `tests/test_fallback.py` tests the exception guard by patching `message_categorizer` in the node's module. `tests/test_customer_flow_main.py` checks that the prompt receives the pending question. Real classification is only a manual check. M-AI-1 (15 messages, 15/15) and, with a name pending, 7 replies (7/7, 2026-11-30): "Ana" and "sí, a nombre de Ana" came back as `confirmation`, "Soy Carlos, hola" and "quiero dos hamburguesas" as `new_order` (none interrupting, so they reach the customer flow), and a menu question, an hours question and a complaint kept their own categories. `docs/brain-3/test-plan.md`. Later runs (2026-12-04), including failures, are in `evals/order_false_claims.json` in remy_ai; no script in the repo runs that file.
